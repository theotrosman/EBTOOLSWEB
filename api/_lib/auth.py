"""Acceso con PIN: 3 intentos fallidos cada 4 horas por dispositivo.

El PIN vive solo en la variable de entorno PANEL_PIN (nunca en el código).
Al acertar se entrega un token firmado (HMAC) que vence a las SESSION_HOURS.
"""
import base64
import hashlib
import hmac
import ipaddress
import json
import re
import time
from datetime import datetime, timedelta, timezone

from . import http, store
from .config import (CRON_SECRET, PANEL_PIN, PIN_IP_MAX_TRIES, PIN_MAX_TRIES, PIN_WINDOW_H,
                     SESSION_HOURS, SESSION_SECRET, SUPABASE_PUBLIC_KEY, SUPABASE_SERVICE_KEY, SUPABASE_URL)


def _secret():
    """Firma de las sesiones. Lleva el PIN adentro: si lo cambiás, todas las sesiones abiertas dejan de servir en el acto."""
    if SESSION_SECRET:
        return hashlib.sha256(("sesion|" + SESSION_SECRET + "|" + PANEL_PIN).encode()).digest()
    s = hashlib.sha256(("prospector|" + PANEL_PIN + "|" + SUPABASE_SERVICE_KEY).encode()).hexdigest()
    return s.encode()


def _b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def make_token(device):
    payload = _b64(json.dumps({"d": device, "exp": int(time.time()) + SESSION_HOURS * 3600}).encode())
    sig = _b64(hmac.new(_secret(), payload.encode(), hashlib.sha256).digest())
    return payload + "." + sig


def check_token(token):
    try:
        payload, sig = token.split(".", 1)
        good = _b64(hmac.new(_secret(), payload.encode(), hashlib.sha256).digest())
        if not PANEL_PIN or not hmac.compare_digest(sig.encode(), good.encode()):
            return False
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return data.get("exp", 0) > time.time() and data["exp"] - SESSION_HOURS * 3600 >= _estado["corte"]
    except Exception:
        return False


def yo(token, en_pausa=False):
    """Quién es y qué puede hacer, con su sesión del panel. Lo contesta la base (panel_yo, en db/schema.sql): None si no es nadie o está desactivado.
    Con el panel en pausa también es None, salvo que se pida con `en_pausa`."""
    if not token or not SUPABASE_URL or len(token) > 5000:
        return None
    try:
        r = http.request("POST", SUPABASE_URL + "/rest/v1/rpc/panel_yo", json_body={}, timeout=8,
                         headers={"apikey": SUPABASE_PUBLIC_KEY, "Authorization": "Bearer " + token})
        u = r.json() if r.status == 200 else None
    except Exception:
        return None
    return u if isinstance(u, dict) and u.get("activo") is True and (en_pausa or not u.get("pausa")) and u.get("id") else None


_estado = {"hasta": 0.0, "pausa": False, "corte": 0.0}


def pausa():
    """¿El panel está en pausa? Prospección entra con su propio PIN, así que las reglas de la base no la frenan: se mira acá.
    De paso trae la hora de corte: las sesiones de antes de la última pausa no valen más (check_token)."""
    if _estado["hasta"] > time.time():
        return False
    try:
        e = store.rpc("respaldo_estado") or {}
        _estado.update(pausa=e.get("pausa") is True, corte=float(e.get("corte") or 0))
    except Exception:  # la base todavía no lo tiene, o no contesta: ahí tampoco anda lo demás
        _estado["pausa"] = False
    _estado["hasta"] = 0.0 if _estado["pausa"] else time.time() + 10  # para no preguntarlo en cada toque
    return _estado["pausa"]


_panel = {}


def del_panel(token):
    """¿Es alguien que inició sesión en el panel? Lo confirma Supabase, y además tiene que ser una de las cuentas del panel."""
    if not token or not SUPABASE_URL or len(token) > 5000:
        return False
    k = hashlib.sha256(token.encode()).hexdigest()
    if _panel.get(k, 0) > time.time():
        return True
    try:
        ok = bool(yo(token))
    except Exception:
        return False
    if ok:
        _panel.clear() if len(_panel) > 50 else None
        _panel[k] = time.time() + 600
    return ok


def is_cron(headers):
    auth = headers.get("authorization", "")
    return bool(CRON_SECRET) and hmac.compare_digest(auth.encode(), ("Bearer " + CRON_SECRET).encode())


def _ip_hash(ip):
    if ":" in (ip or "") and "." not in ip:  # en IPv6 cada casa tiene millones de direcciones: cuenta la red, no la dirección
        try:
            ip = str(ipaddress.ip_network(ip + "/64", strict=False))
        except ValueError:
            pass
    return hashlib.sha256(("ip|" + (ip or "")).encode()).hexdigest()[:24]


def _clean_device(device):
    d = re.sub(r"[^a-zA-Z0-9-]", "", device or "")[:64]
    return d if len(d) >= 8 else ""


def _lock_info(device, ip):
    since = store.ago_iso(hours=PIN_WINDOW_H)
    dev_fails = store.select("pr_pin_attempts", [("device", "eq", device), ("ok", "eq", False), ("created_at", "gte", since)],
                             order="created_at") if device else []
    ip_fails = store.select("pr_pin_attempts", [("ip", "eq", _ip_hash(ip)), ("ok", "eq", False), ("created_at", "gte", since)],
                            order="created_at")
    left = PIN_MAX_TRIES - len(dev_fails)
    blocked_by = dev_fails if left <= 0 else (ip_fails if len(ip_fails) >= PIN_IP_MAX_TRIES else None)
    retry = 0
    if blocked_by:
        first = store.parse_iso(blocked_by[-PIN_MAX_TRIES if blocked_by is dev_fails else -PIN_IP_MAX_TRIES]["created_at"])
        retry = max(0, int((first + timedelta(hours=PIN_WINDOW_H) - datetime.now(timezone.utc)).total_seconds()))
    return max(left, 0), retry


def _de_mas(device, ip, mio):
    """¿Este intento llegó después de haber gastado los permitidos? Cuenta los anteriores por número, así da igual si llegaron todos a la vez."""
    since = store.ago_iso(hours=PIN_WINDOW_H)
    antes = lambda col, v: store.count("pr_pin_attempts", [(col, "eq", v), ("ok", "eq", False), ("created_at", "gte", since), ("id", "lt", mio)])
    return antes("device", device) >= PIN_MAX_TRIES or antes("ip", _ip_hash(ip)) >= PIN_IP_MAX_TRIES


def status(device, ip):
    device = _clean_device(device)
    left, retry = _lock_info(device, ip)
    return {"configured": bool(PANEL_PIN), "tries_left": left if not retry else 0, "retry_in": retry,
            "max_tries": PIN_MAX_TRIES, "window_hours": PIN_WINDOW_H}


def login(pin, device, ip):
    device = _clean_device(device)
    if not PANEL_PIN:
        return 503, {"error": "Falta configurar PANEL_PIN en Vercel."}
    if not device:
        return 400, {"error": "Dispositivo no identificado."}
    left, retry = _lock_info(device, ip)
    if retry:
        return 429, {"error": "Demasiados intentos.", "retry_in": retry, "tries_left": 0}
    # El intento se anota como fallido ANTES de mirar el PIN y se cuenta después: mandar cien juntos no da cien oportunidades.
    mio = store.insert("pr_pin_attempts", {"device": device, "ip": _ip_hash(ip), "ok": False, "created_at": store.now_iso()})
    if _de_mas(device, ip, mio["id"]):
        return 429, dict(zip(("tries_left", "retry_in"), _lock_info(device, ip)), error="Demasiados intentos.", tries_left=0)
    ok = hmac.compare_digest(str(pin or "")[:64].encode(), PANEL_PIN.encode())
    if not ok:
        left, retry = _lock_info(device, ip)
        if retry:
            store.log("Alguien erró el PIN varias veces: ese dispositivo quedó bloqueado %s horas" % PIN_WINDOW_H, "warn")
        return 401, {"error": "PIN incorrecto.", "tries_left": 0 if retry else left, "retry_in": retry}
    store.update_id("pr_pin_attempts", mio["id"], {"ok": True})
    store.delete("pr_pin_attempts", [("device", "eq", device), ("ok", "eq", False)])
    return 200, {"token": make_token(device), "hours": SESSION_HOURS}
