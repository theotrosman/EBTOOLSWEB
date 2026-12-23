"""Acceso con PIN: 3 intentos fallidos cada 4 horas por dispositivo.

El PIN vive solo en la variable de entorno PANEL_PIN (nunca en el código).
Al acertar se entrega un token firmado (HMAC) que vence a las SESSION_HOURS.
"""
import base64
import hashlib
import hmac
import json
import re
import time
from datetime import datetime, timedelta, timezone

from . import http, store
from .config import (CRON_SECRET, PANEL_ADMIN, PANEL_PIN, PIN_IP_MAX_TRIES, PIN_MAX_TRIES, PIN_WINDOW_H,
                     SESSION_HOURS, SESSION_SECRET, SUPABASE_PUBLIC_KEY, SUPABASE_SERVICE_KEY, SUPABASE_URL)


def _secret():
    s = SESSION_SECRET or hashlib.sha256(("prospector|" + PANEL_PIN + "|" + SUPABASE_SERVICE_KEY).encode()).hexdigest()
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
        if not hmac.compare_digest(sig, good):
            return False
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return data.get("exp", 0) > time.time()
    except Exception:
        return False


_panel = {}


def del_panel(token):
    """¿Es alguien que inició sesión en el panel? Lo confirma Supabase, y además tiene que ser una de las cuentas del panel."""
    if not token or not PANEL_ADMIN or not SUPABASE_URL or len(token) > 5000:
        return False
    k = hashlib.sha256(token.encode()).hexdigest()
    if _panel.get(k, 0) > time.time():
        return True
    try:
        r = http.get(SUPABASE_URL + "/auth/v1/user", headers={"apikey": SUPABASE_PUBLIC_KEY, "Authorization": "Bearer " + token}, timeout=8)
        ok = r.status == 200 and str(r.json().get("email") or "").lower() in PANEL_ADMIN
    except Exception:
        return False
    if ok:
        _panel.clear() if len(_panel) > 50 else None
        _panel[k] = time.time() + 600
    return ok


def is_cron(headers):
    auth = headers.get("authorization", "")
    return bool(CRON_SECRET) and hmac.compare_digest(auth, "Bearer " + CRON_SECRET)


def _ip_hash(ip):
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
    ok = hmac.compare_digest(str(pin or ""), PANEL_PIN)
    store.insert("pr_pin_attempts", {"device": device, "ip": _ip_hash(ip), "ok": ok, "created_at": store.now_iso()})
    if not ok:
        left, retry = _lock_info(device, ip)
        return 401, {"error": "PIN incorrecto.", "tries_left": 0 if retry else left, "retry_in": retry}
    store.delete("pr_pin_attempts", [("device", "eq", device), ("ok", "eq", False)])
    return 200, {"token": make_token(device), "hours": SESSION_HOURS}
