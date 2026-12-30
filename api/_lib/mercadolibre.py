"""Las ventas de Mercado Libre, por su conexión oficial (OAuth). No se guarda ninguna contraseña.

La cuenta principal da permiso una vez (conectar -> Mercado Libre -> volver) y queda un permiso que se renueva solo. traer() pide lo nuevo cuando
alguien abre Ventas o Stock, y con el reloj de Vercel. Cada orden pagada entra como venta por despachar (ml_orden, en db/schema.sql); el stock baja al escanear.
Solo entran las ventas hechas desde que se conectó: ninguna de antes, aunque falte mandarla.
Lo que despacha Mercado Libre desde su depósito (Full) entra marcado: se cuenta como venta, pero no sale del nuestro ni hay que despacharlo.
También trae cuánto hay de cada publicación: de lo que todavía no se contó, el panel lo muestra como stock provisorio (stock_de_ml, en db/schema.sql).
Mientras la verificación con el QR está apagada nadie escanea: una venta se cierra sola cuando Mercado Libre dice que el paquete salió (salieron).
Qué sale con cada publicación lo dice una persona en el panel, leyendo lo que trae: ninguna se une sola."""
import base64
import hashlib
import hmac
import math
import re
import secrets
import time
import unicodedata
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from . import http, store
from .config import ML_APP_ID, ML_APP_SECRET

API = "https://api.mercadolibre.com"
PERMISO = "https://auth.mercadolibre.com.ar/authorization"
VUELTA = "https://www.ebtools.com.ar/panel"  # tiene que ser igual, letra por letra, a la de la aplicación en Mercado Libre
OPERADOR = "Ese usuario de Mercado Libre es un operador. El permiso lo tiene que dar la cuenta principal."


class Desconectada(RuntimeError):
    """El permiso ya no sirve: hay que volver a conectar."""


class Rechazo(RuntimeError):
    """Mercado Libre contestó que no. `status` dice por qué: 403 es que falta un permiso; 410, que dieron de baja esa forma de pedirlo."""
    def __init__(self, status, ruta):
        super().__init__("Mercado Libre contestó %s en %s" % (status, re.sub(r"\d+", "N", ruta)))
        self.status = status


class Aviso(RuntimeError):
    """Algo que puede resolver una persona: se muestra tal cual."""


def _ahora():
    return datetime.now(timezone.utc)


def cuenta():
    return store.one("ml_cuenta", [("id", "eq", 1)])


def estado(c=None):
    c = c or cuenta()
    return {"configurada": bool(ML_APP_ID and ML_APP_SECRET), "conectada": bool(c), **({"cuenta": c["nickname"], "desde": c["desde"], "sincronizado": c["sincronizado"] if store.parse_iso(c["sincronizado"]).year > 1971 else None, "error": c["error"]} if c else {})}


# =========================================================================== el permiso
def _b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _hmac(t):
    return hmac.new(ML_APP_SECRET.encode(), t.encode(), hashlib.sha256).digest()


def conectar(jefe):
    """La dirección de Mercado Libre donde la cuenta principal toca Permitir. `state` va firmado y atado a quien lo pidió: nadie puede colar otra cuenta."""
    if not (ML_APP_ID and ML_APP_SECRET):
        raise ValueError("Faltan ML_APP_ID y ML_APP_SECRET en Vercel.")
    base = "%s.%d.%s" % (secrets.token_urlsafe(12), int(time.time()) + 900, jefe["id"])
    return {"url": PERMISO + "?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": ML_APP_ID, "redirect_uri": VUELTA, "state": base + "." + _b64(_hmac("state|" + base)),
        "code_challenge": _b64(hashlib.sha256(_b64(_hmac("pkce|" + base)).encode()).digest()), "code_challenge_method": "S256"})}


def _pedir_token(**datos):
    r = http.request("POST", API + "/oauth/token", form={"client_id": ML_APP_ID, "client_secret": ML_APP_SECRET, **datos}, headers={"Accept": "application/json"}, timeout=20)
    try:
        j = r.json()
    except ValueError:
        j = {}
    if r.status == 200 and j.get("access_token"):
        return j
    e = str(j.get("error") or "")[:60]
    if "operator" in e or "operator" in str(j.get("message") or ""):
        raise ValueError(OPERADOR)
    if r.status in (400, 401) and e in ("invalid_grant", "invalid_token", "unauthorized_client"):
        raise Desconectada("Mercado Libre pide volver a dar el permiso (%s)." % e)
    raise RuntimeError("Mercado Libre no dio el permiso (%s %s)." % (r.status, e))  # nunca la respuesta entera: puede traer claves


def volver(b, jefe):
    """La vuelta de Mercado Libre: cambia el código por el permiso y lo guarda."""
    state, code = str(b.get("state") or ""), str(b.get("code") or "")
    base, _, firma = state.rpartition(".")
    partes = base.split(".")
    if not ML_APP_SECRET or len(partes) != 3 or not hmac.compare_digest(firma.encode(), _b64(_hmac("state|" + base)).encode()) or partes[2] != str(jefe["id"]) or not partes[1].isdigit() or int(partes[1]) < time.time():
        raise ValueError("Ese permiso ya venció. Tocá Conectar Mercado Libre de nuevo.")
    if not re.fullmatch(r"[\w-]{10,200}", code):
        raise ValueError("Mercado Libre no mandó el permiso. Probá de nuevo.")
    try:
        t = _pedir_token(grant_type="authorization_code", code=code, redirect_uri=VUELTA, code_verifier=_b64(_hmac("pkce|" + base)))
    except Desconectada:
        raise ValueError("Ese permiso ya se usó o venció. Tocá Conectar Mercado Libre de nuevo.")
    if not t.get("refresh_token"):
        raise ValueError("A la aplicación de Mercado Libre le falta el acceso sin conexión (offline_access). Activalo ahí y conectá de nuevo.")
    yo = http.get(API + "/users/me", headers={"Authorization": "Bearer " + t["access_token"]}, timeout=15)
    nick = str((yo.json() if yo.status == 200 else {}).get("nickname") or "")[:80]
    antes, ahora = cuenta(), store.now_iso()
    if antes and int(antes["user_id"]) != int(t["user_id"]):
        raise ValueError("Ya está conectada la cuenta %s. Para usar otra, primero desconectala." % antes["nickname"])
    fila = {"id": 1, "user_id": int(t["user_id"]), "nickname": nick, "error": None, "conecto": jefe.get("nombre") or "", **_claves(t)}
    store.upsert("ml_cuenta", {**fila, **({} if antes else {"desde": ahora})}, "id")
    _anotar(jefe, "creó" if not antes else "cambió", nick)
    return estado()


def desconectar(jefe):
    c = cuenta()
    if c:
        try:  # también se le avisa a Mercado Libre; si no contesta, igual se borra de acá
            http.request("DELETE", API + "/users/%s/applications/%s" % (c["user_id"], ML_APP_ID), headers={"Authorization": "Bearer " + c["access_token"]}, timeout=10)
        except Exception:
            pass
        store.delete("ml_cuenta", [("id", "eq", 1)])
        _anotar(jefe, "borró", c["nickname"])
    return estado()


def _anotar(jefe, accion, nick):
    store.insert("panel_historial", {"quien": jefe["id"], "quien_nombre": jefe.get("nombre") or "", "accion": accion, "cosa": "ml_cuenta", "cosa_id": "1", "nombre": nick})


def _claves(t):
    return {"access_token": t["access_token"], "refresh_token": t["refresh_token"], "vence": (_ahora() + timedelta(seconds=int(t.get("expires_in") or 21600))).isoformat(timespec="seconds"), "candado": "1970-01-01T00:00:00+00:00"}


def _renovar(c):
    """El permiso dura 6 horas y se renueva con uno que sirve una sola vez: lo hace uno solo (candado) y los demás esperan a que termine."""
    if not store.update("ml_cuenta", [("id", "eq", 1), ("candado", "lt", store.ago_iso(seconds=60))], {"candado": store.now_iso()}):
        for _ in range(6):
            time.sleep(1)
            otra = cuenta()
            if otra and otra["access_token"] != c["access_token"]:
                return otra
        raise RuntimeError("Otra persona está renovando el permiso de Mercado Libre. Probá en un minuto.")
    fresca = cuenta()
    if fresca["access_token"] != c["access_token"]:  # alguien lo renovó justo antes de que tomáramos el candado
        store.update("ml_cuenta", [("id", "eq", 1)], {"candado": "1970-01-01T00:00:00+00:00"})
        return fresca
    nuevas = _claves(_pedir_token(grant_type="refresh_token", refresh_token=c["refresh_token"]))
    for intento in range(4):  # el permiso viejo ya no sirve: el nuevo no se puede perder
        try:
            return store.update("ml_cuenta", [("id", "eq", 1)], nuevas)[0]
        except Exception:
            if intento == 3:
                raise
            time.sleep(1)


class _Cliente:
    def __init__(self, c):
        self.c = c

    def get(self, ruta, params=None, headers=None):
        if store.parse_iso(self.c["vence"]) < _ahora() + timedelta(minutes=5):
            self.c = _renovar(self.c)
        for vez in (1, 2):
            r = http.get(API + ruta + ("?" + urllib.parse.urlencode(params) if params else ""), headers={"Authorization": "Bearer " + self.c["access_token"], "Accept": "application/json", **(headers or {})}, timeout=20)
            if r.status == 401 and vez == 1:
                self.c = _renovar(self.c)
                continue
            if r.status >= 300:
                raise Rechazo(r.status, ruta)
            return r.json()


# =========================================================================== traer lo nuevo
def traer(espera=45, presupuesto=25):
    """Lo que cambió desde la última vez. Si alguien lo pidió hace menos de `espera` segundos, no se vuelve a pedir."""
    c = cuenta()
    if not c or not store.update("ml_cuenta", [("id", "eq", 1), ("sincronizado", "lt", store.ago_iso(seconds=espera))], {"sincronizado": store.now_iso()}):
        return estado(c)
    fin, ml, fallas = time.time() + presupuesto, _Cliente(c), []

    def parte(que, f, *a):
        """Que falle una parte no frena a las demás, y se dice cuál fue."""
        try:
            return f(*a)
        except Desconectada:
            raise
        except Aviso as e:
            fallas.append(str(e))
        except Exception as e:
            fallas.append("Mercado Libre no deja ver %s: a la aplicación le falta ese permiso. Activalo allá y volvé a conectar." % que if getattr(e, "status", 0) == 403 else "No se pudieron traer %s. Se vuelve a intentar solo." % que)
            store.log("Mercado Libre, %s: %s" % (que, str(e)[:200]), "warn")

    try:
        if store.parse_iso(c["publicado"]) < _ahora() - timedelta(hours=6) or not c.get("con_stock", True) or not c.get("con_full", True):
            parte("las publicaciones", _publicaciones, ml, fin)
        r = parte("las ventas", _ordenes, ml, c, fin) or {}
        if r.get("tocadas") and "con_stock" in c:  # cada venta cambia lo que queda
            parte("las publicaciones", _actualizar, ml, r.pop("tocadas"))
        r.pop("tocadas", None)
        parte("las ventas", _salieron, ml, c, fin)
        store.update("ml_cuenta", [("id", "eq", 1)], {"error": " ".join(dict.fromkeys(fallas)) or None})
        return {**estado(), **r}
    except Desconectada as e:
        store.update("ml_cuenta", [("id", "eq", 1)], {"error": str(e), "candado": "1970-01-01T00:00:00+00:00"})
        return estado()


def _ordenes(ml, c, fin):
    empezo, desde = store.now_iso(), store.parse_iso(c["desde"])
    # las de Full al principio no entraban: la primera vez se pide todo de nuevo, y lo que ya está no se repite
    pedir = (store.parse_iso(c["hasta"]) - timedelta(minutes=15)) if c["hasta"] and c.get("con_full", True) else desde
    salto, cuentas, mala = 0, {"nuevas": 0, "tocadas": set()}, None
    while time.time() < fin:
        j = ml.get("/orders/search", {"seller": c["user_id"], "order.date_last_updated.from": pedir.strftime("%Y-%m-%dT%H:%M:%S.000-00:00"), "sort": "date_asc", "limit": 50, "offset": salto})
        lote = j.get("results") or []
        ya = {str(x["orden"]): bool(x["cancelada"]) for x in store.select("ml_lineas", [("orden", "in", [str(o["id"]) for o in lote])])} if lote else {}
        for o in lote:
            if time.time() > fin:
                return cuentas  # sigue la próxima vez: lo que ya entró no se repite
            try:
                _orden(ml, o, ya, desde, cuentas, "con_full" in c)
            except Desconectada:
                raise
            except Exception as e:  # una que falla no frena a las demás
                mala = e
        salto += 50
        if not lote or salto >= int((j.get("paging") or {}).get("total") or 0):
            if mala:  # no se da por traído: la próxima vez se pide de nuevo desde el mismo lugar, y lo que ya entró no se repite
                raise mala
            store.update("ml_cuenta", [("id", "eq", 1)], {"hasta": empezo, **({"con_full": True} if "con_full" in c else {})})
            break
    return cuentas


def _orden(ml, o, ya, desde, cuentas, con_full=True):
    id_, tags = str(o["id"]), o.get("tags") or []
    cancela = o.get("status") in ("cancelled", "invalid") or "fraud_risk_detected" in tags
    publicaciones = {str(x["item"]["id"]) for x in o.get("order_items") or [] if (x.get("item") or {}).get("id")}
    if id_ in ya:
        if ya[id_] != cancela:
            store.rpc("ml_orden", o={"orden": id_, "pack": str(o.get("pack_id") or ""), "cancelada": cancela})
            cuentas["tocadas"] |= publicaciones
        return
    if cancela or o.get("status") != "paid" or store.parse_iso(o["date_created"]) < desde:  # las de antes de conectar no entran nunca
        return
    envio, de_full = (o.get("shipping") or {}).get("id"), False
    if envio:
        try:
            s = ml.get("/shipments/%s" % int(envio), headers={"x-format-new": "true"})
        except Rechazo as e:
            if e.status not in (403, 404, 410):
                raise
            s = {}  # ese envío no se puede ver: la venta entra igual
        de_full = ((s.get("logistic") or {}).get("type") or s.get("logistic_type")) == "fulfillment"
        if de_full and not con_full:
            return  # la base todavía no las distingue: entrarían como si salieran del nuestro
    items = [{"item": str(x["item"]["id"]), "variante": str(x["item"].get("variation_id") or ""), "titulo": _titulo(x["item"].get("title"), x["item"].get("variation_attributes")), "cantidad": int(x["quantity"]), "precio": x.get("unit_price"),
              "sku": str(x["item"].get("seller_sku") or x["item"].get("seller_custom_field") or "")} for x in o.get("order_items") or []]
    if items and store.rpc("ml_orden", o={"orden": id_, "pack": str(o.get("pack_id") or ""), "fecha": o["date_created"], "cliente": str((o.get("buyer") or {}).get("nickname") or ""), "cancelada": False, "de_full": de_full, "envio": str(envio or "-"), "items": items}) == "nueva":
        cuentas["nuevas"] += 1
        cuentas["tocadas"] |= publicaciones


SALIO = {"shipped", "delivered", "not_delivered"}


def salieron():
    """Al prender la verificación: cuáles ya salieron, preguntado en el momento. Si Mercado Libre no contesta, quedan por despachar."""
    c = cuenta()
    try:
        if c:
            _salieron(_Cliente(c), c, time.time() + 40, ya=True)
    except Exception as e:
        store.log("Mercado Libre, qué salió: %s" % str(e)[:200], "warn")
    return estado()


def _salieron(ml, c, fin, ya=False):
    """Con la verificación apagada nadie escanea lo que sale: se le pregunta a Mercado Libre por cada venta que sigue por despachar, como mucho cada media hora."""
    if "salidas" not in c or not ya and store.parse_iso(c["salidas"]) > _ahora() - timedelta(minutes=30):
        return
    faltan = store.rpc("ml_por_salir") or []  # con la verificación prendida no hay ninguna

    def mirar(x):
        if time.time() > fin - 2:
            return None
        try:
            envio = x["envio"] or str((ml.get("/orders/%s" % x["orden"]).get("shipping") or {}).get("id") or "")  # las que entraron antes de guardar el envío
            s = ml.get("/shipments/%s" % int(envio), headers={"x-format-new": "true"}) if envio else {}
        except Desconectada:
            raise
        except Exception:
            return None  # no se pudo ver: queda por despachar hasta la próxima, o alguien la cierra a mano
        if s.get("status") in SALIO:
            return {"venta": x["venta"], "cuando": (s.get("status_history") or {}).get("date_shipped") or s.get("last_updated")}

    with ThreadPoolExecutor(6) as hilos:
        salio = [x for x in hilos.map(mirar, faltan) if x]
    if salio:
        store.rpc("ml_salio", lista=salio)
    store.update("ml_cuenta", [("id", "eq", 1)], {"salidas": store.now_iso()})


def _titulo(t, atributos):
    v = ", ".join(str(a.get("value_name") or "") for a in atributos or [] if a.get("value_name"))
    return (str(t or "") + (" (%s)" % v if v else ""))[:200]


def _no_esta(ml):
    """La cerraron, o esa variante ya no existe: lo que decía no vale más."""
    return {"stock": None, "activa": False, **({"en_full": None} if "con_full" in ml.c else {})}


CAMPOS = ("id", "title", "secure_thumbnail", "thumbnail", "seller_custom_field", "variations", "status", "available_quantity", "shipping", "inventory_id")


def _detalle(ml, ids):
    """Los datos de hasta 20 publicaciones. Desde fines de 2026 es /items/bulk: /items?ids= ya no existe (contesta 410)."""
    j = ml.get("/items/bulk", {"ids": ",".join(ids), "attributes": ",".join(["status_code"] + ["body." + k for k in CAMPOS])})
    if not isinstance(j, list) or not all(isinstance(x, dict) and "status_code" in x for x in j):
        raise RuntimeError("Mercado Libre cambió el formato de /items/bulk")  # si no, parecería una cuenta sin publicaciones
    return [x["body"] for x in j if x["status_code"] == 200 and (x.get("body") or {}).get("id")]


def _filas(b, con_stock, con_full):
    """Una publicación, con cada variante aparte."""
    foto = str(b.get("secure_thumbnail") or b.get("thumbnail") or "").replace("http://", "https://")
    full = (b.get("shipping") or {}).get("logistic_type") == "fulfillment"  # está en el depósito de Mercado Libre, no en el nuestro
    for v in b.get("variations") or [{}]:
        fila = {"item": str(b["id"]), "variante": str(v.get("id") or ""), "titulo": _titulo(b.get("title"), v.get("attribute_combinations")), "foto": foto if foto.startswith("https://") else "",
                "sku": str(v.get("seller_custom_field") or b.get("seller_custom_field") or "")[:80]}
        if con_stock:
            hay = v.get("available_quantity") if v else b.get("available_quantity")
            fila.update(stock=int(hay) if hay is not None and not full else None, activa=b.get("status") == "active")
            if con_full:
                fila.update(en_full=int(hay) if hay is not None and full else None, inventario=str(v.get("inventory_id") or b.get("inventory_id") or "") if full else "")
        yield fila


def _actualizar(ml, items):
    """Las publicaciones que se acaban de vender o cancelar, para que el stock provisorio no espere a la próxima vuelta."""
    items = sorted(items)
    for i in range(0, len(items), 20):
        lote = _detalle(ml, items[i:i + 20])
        cerradas = [str(b["id"]) for b in lote if b.get("status") == "closed"]
        if cerradas:
            store.update("ml_publicaciones", [("item", "in", cerradas)], _no_esta(ml))
        filas = [f for b in lote if b.get("status") != "closed" for f in _filas(b, True, "con_full" in ml.c)]
        if filas:
            store.upsert("ml_publicaciones", filas, "item,variante")


def _publicaciones(ml, fin):
    """Todas las publicaciones de la cuenta: así quedan unidas antes de la primera venta."""
    ids, sigue, entero = [], None, False
    con_stock = "con_stock" in ml.c  # si la base no está actualizada, se trae lo de siempre
    while time.time() < fin - 8:
        j = ml.get("/users/%s/items/search" % ml.c["user_id"], {"search_type": "scan", "limit": 100, **({"scroll_id": sigue} if sigue else {})})
        ids += j.get("results") or []
        sigue = j.get("scroll_id")
        if not j.get("results") or not sigue:
            entero = True
            break
    ids = list(dict.fromkeys(map(str, ids)))
    if entero and not ids:
        raise Aviso("En la cuenta %s no hay publicaciones. ¿Es la cuenta de la tienda?" % ml.c["nickname"])
    filas, tandas = [], [ids[i:i + 20] for i in range(0, len(ids), 20)]
    with ThreadPoolExecutor(6) as hilos:  # de a varias: una cuenta con muchas publicaciones no entra en el tiempo que hay
        for lote in hilos.map(lambda x: _detalle(ml, x) if time.time() < fin - 5 else None, tandas):
            if lote is None:
                entero = False
                continue
            for b in lote:
                if b.get("status") != "closed":
                    filas += _filas(b, con_stock, "con_full" in ml.c)
    for i in range(0, len(filas), 200):
        store.upsert("ml_publicaciones", filas[i:i + 200], "item,variante")
    if entero and con_stock:
        hoy = {(f["item"], f["variante"]) for f in filas}
        for donde in ("stock", *(("en_full",) if "con_full" in ml.c else ())):
            for x in list(store.todas("ml_publicaciones", [(donde, "gte", 0)], "item", "item,variante")):
                if (x["item"], x["variante"]) not in hoy:
                    store.update("ml_publicaciones", [("item", "eq", x["item"]), ("variante", "eq", x["variante"])], _no_esta(ml))
    if entero:
        store.update("ml_cuenta", [("id", "eq", 1)], {"publicado": store.now_iso(), **({"con_stock": True} if con_stock else {})})


# =========================================================================== qué producto es cada publicación
VACIAS = set("de del la el los las un una para por con sin y o a en al tipo marca nuevo nueva original profesional premium oferta ebtools eb tools envio gratis u unidades x su lt lts litro litros mm cm kg kilos cc n nro numero hp w watts v volts".split())
UNIDAD = {"litro": "l", "litros": "l", "lts": "l", "lt": "l", "l": "l", "mm": "mm", "cm": "cm", "mts": "m", "mt": "m", "metros": "m", "metro": "m", "m": "m", "kg": "kg", "kilos": "kg", "kilo": "kg", "kgs": "kg", "cc": "cc", "cm3": "cc", "ml": "cc",
          "hp": "hp", "w": "w", "watts": "w", "v": "v", "volts": "v", "u": "u", "un": "u", "uds": "u", "unidades": "u", "clips": "u", "bar": "bar", "psi": "psi", "discos": "discos", "paletas": "paletas", "boquillas": "boquillas", "\"": "pulg", "pulgadas": "pulg"}
_MEDIDA = re.compile(r"(\d+(?:[.,]\d+)?(?:/\d+)?)\s*(%s)(?![a-z0-9])" % "|".join(sorted(map(re.escape, UNIDAD), key=len, reverse=True)))


IGUALES = {"churrer": "embutidor", "grap": "clip", "gramp": "clip", "broch": "clip", "engrampador": "abrochador", "grapador": "abrochador", "triturador": "picador", "moledor": "picador", "prensa": "formador", "slicer": "cortador", "sopl": "pistol", "soplet": "pistol"}
SUELTAS = {"kit", "jueg", "set", "maquin", "mini", "bas", "combo", "pack", "caj", "repuest", "herramient", "equip", "gran", "super", "acer", "inox", "inoxidabl", "industrial", "comercial", "carnic"}  # no dicen qué es
ANDA = {"manual", "electric", "neumatic"}  # cómo funciona: si los dos lo dicen y no coincide, no es


def _raiz(p):
    p = re.sub(r"(?:es|s|as|os|a|o)$", "", p) if len(p) > 4 else p
    p = re.sub(r"(?:ic)$", "ic", p[:-1] if len(p) > 5 and p[-1] in "ao" else p)
    return IGUALES.get(p, p)


def _leer(t):
    """Un título en palabras y medidas: ["picador", "carn", "electric"] en orden, y {("n", 22.0), ("mm", 6.0)}."""
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if not unicodedata.combining(c)).replace("°", " ").replace("º", " ")
    t = re.sub(r"(\d)\.(\d{3})(?!\d)", r"\1\2", t)  # 4.400 -> 4400
    med = {("n", float(n)) for n in re.findall(r"\b(?:n|nro|numero|num)\.?\s*(\d{1,3})\b", t)}
    for n, u in _MEDIDA.findall(t):
        med.add((UNIDAD[u], n if "/" in n else float(n.replace(",", "."))))
    codigos = ["#" + re.sub(r"^u(?=5)", "c", re.sub(r"\W", "", x)) for x in re.findall(r"\b(?:[ucar]|hr|sr)-?\d{2,3}\b|\b711\b|\b604c\b", t)]
    return [_raiz(p) for p in re.findall(r"[a-z]{2,}", t) if p not in VACIAS] + codigos, med


def parecido(publicaciones, productos):
    """Para cada publicación, sus tres productos más parecidos, el mejor primero. Es solo para ofrecerlos: qué sale con cada una lo dice una persona, porque
    el título no alcanza (cuántas cajas trae, si viene con insumos) y unirla mal descuadra el stock."""
    leidos = {p["id"]: _leer(p["name"]) for p in productos}
    primera = lambda l: next((x for x in l if x not in SUELTAS), "")
    tipos = {i: primera(l) for i, (l, _) in leidos.items()}
    conocidos, juntas = set(tipos.values()), {i: set(l) | m for i, (l, m) in leidos.items()}
    veces = {}
    for x in (x for s in juntas.values() for x in s):
        veces[x] = veces.get(x, 0) + 1
    pesa = lambda s: sum(math.log(1 + len(leidos) / veces.get(x, 1)) for x in s)

    def choca(id_, pal, med):
        l, m = leidos[id_]
        if ANDA & set(l) and ANDA & pal and not ANDA & set(l) & pal:
            return True
        return any(not {v for u, v in m if u == uni} & suyas for uni in {u for u, _ in m} for suyas in [{v for u, v in med if u == uni}] if suyas)

    out = {}
    for pub in publicaciones:
        l, med = _leer(pub["titulo"])
        pal, tipo = set(l), next((x for x in l if x in conocidos), "")
        dice = pal | med
        puntos = {i: pesa(s & dice) / (pesa(s) + .35 * pesa({x for x in pal - s if x in veces})) + (.15 if tipos[i] == tipo else 0) for i, s in juntas.items() if s & dice and not choca(i, pal, med)}
        out[(pub["item"], pub["variante"])] = [i for i in sorted(puntos, key=lambda i: -puntos[i])[:3] if puntos[i] > .2]
    return out


def dudosas():
    """Las que falta decir qué son, cada una con los productos más parecidos primero: para la pantalla."""
    faltan = store.select("ml_publicaciones", [("product_id", "is", None), ("ignorar", "eq", False)], limit=1000)
    r = parecido(faltan, store.select("products", [("active", "eq", True)], cols="id,name", limit=2000)) if faltan else {}
    return {"publicaciones": [{**{k: p[k] for k in ("item", "variante", "titulo", "foto", "sku")}, "parecidos": r[(p["item"], p["variante"])]} for p in faltan]}


def dice(items):
    """Lo que dice adentro cada publicación, sin la parte de pagos y envíos: ahí está cuántas cajas trae o con qué insumos viene."""
    items, c = [x for x in items if re.fullmatch(r"MLA\d{5,15}", str(x))][:20] if isinstance(items, list) else [], cuenta()
    if not items or not c:
        return {"dice": {}}
    ml = _Cliente(c)

    def una(i):
        try:
            todo = str(ml.get("/items/%s/description" % i).get("plain_text") or "").strip()
        except Desconectada:
            raise
        except Exception:
            return i, ""  # sin el texto se puede unir igual
        return i, (re.split(r"(?i)-{8,}|somos ebt|envio flex|opciones de (?:pago|env)", todo)[0].strip() or todo)[:1500]

    with ThreadPoolExecutor(5) as p:
        return {"dice": {i: x for i, x in p.map(una, items) if x}}
