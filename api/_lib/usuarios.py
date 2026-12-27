"""Las cuentas del panel: entrar con usuario y PIN, y manejarlas (eso solo quien administra: lo controla router.py).

El PIN no se guarda ni se anota en ningún lado. A Supabase Auth va una contraseña larga que sale del PIN y de un secreto del servidor (_clave).
Supabase Auth pide un mail por cuenta y la gente entra con un usuario, así que se arma uno que no existe: nico@panel.ebtools.com.ar.
Quién es cada uno y qué puede hacer está en panel_usuarios (db/schema.sql)."""
import hashlib
import hmac
import math
import re
import secrets
import unicodedata
from datetime import datetime, timedelta, timezone

from . import ajeno, http, store
from .config import SUPABASE_PUBLIC_KEY, SUPABASE_SERVICE_KEY, SUPABASE_URL

DOMINIO = "panel.ebtools.com.ar"  # el mismo que en js/panel.js
PERMISOS = ("catalogo", "web", "compra", "estadisticas", "prospeccion", "conteo", "escaneo", "pedidos", "ventas")  # los mismos que en db/schema.sql y js/usuarios.js
SIEMPRE = "876000h"  # cien años: así se bloquea una cuenta en Supabase Auth
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def _cuentas(metodo, ruta, cuerpo=None):
    if not SUPABASE_SERVICE_KEY:
        raise ValueError("Falta SUPABASE_SERVICE_ROLE_KEY en Vercel: sin eso no se pueden manejar cuentas.")
    # Supabase rechaza la clave secreta si el pedido parece de un navegador: hay que decir que es un servidor (igual que en store.py)
    h = {"apikey": SUPABASE_SERVICE_KEY, "User-Agent": "ebtools-prospector-server/1.0"}
    if not SUPABASE_SERVICE_KEY.startswith("sb_"):  # las claves nuevas van solo en apikey (igual que en store.py)
        h["Authorization"] = "Bearer " + SUPABASE_SERVICE_KEY
    r = http.request(metodo, SUPABASE_URL + "/auth/v1/admin/users" + ruta, json_body=cuerpo, headers=h, timeout=15)
    if r.status < 300:
        return r.json() or {}
    try:
        e = r.json() or {}
    except ValueError:
        e = {}
    codigo = str(e.get("error_code") or e.get("code") or "")
    if codigo in ("email_exists", "user_already_exists"):
        raise ValueError("Ya hay alguien con ese usuario. Probá con otro.")
    raise RuntimeError("Supabase Auth %s: %s" % (r.status, codigo or "sin detalle"))


def usuario_ok(t):
    """"Nicolás " -> "nicolas". Sin tildes, espacios ni símbolos: se escribe igual en cualquier teclado."""
    t = unicodedata.normalize("NFD", str(t or ""))
    t = re.sub(r"\s", "", "".join(c for c in t if not unicodedata.combining(c))).lower()
    if not re.fullmatch(r"[a-z0-9]{3,30}", t):
        raise ValueError("El usuario lleva de 3 a 30 letras o números, sin espacios ni símbolos.")
    return t


def pin_ok(p):
    p = str(p or "")
    if not re.fullmatch(r"[0-9]{6}", p):
        raise ValueError("El PIN lleva 6 números.")
    pasos = {(int(b) - int(a)) % 10 for a, b in zip(p, p[1:])}
    if pasos in ({0}, {1}, {9}) or p == p[:2] * 3 or p == p[:3] * 2:  # 111111, 123456, 654321, 121212, 123123
        raise ValueError("Ese PIN es de los primeros que alguien probaría. Elegí otro.")
    return p


def _clave(id_, pin):
    """La contraseña que ve Supabase Auth: larga, distinta para cada persona e imposible de sacar sin el secreto del servidor.
    Si fuera el PIN a secas, cualquiera podría probar el millón de PIN directo contra Supabase, sin pasar por el bloqueo de entrar()."""
    secreto = store.get_kv("secreto_usuarios")
    if not secreto:
        store.set_kv("secreto_usuarios", "s-" + secrets.token_hex(32))
        secreto = store.get_kv("secreto_usuarios")
    return "Aa1!" + hmac.new(secreto.encode(), ("%s|%s" % (id_, pin)).encode(), hashlib.sha256).hexdigest()


# =========================================================================== entrar
CORTO, TOPE_CORTO = timedelta(minutes=15), 5   # 5 errores seguidos: 15 minutos sin poder probar
LARGO, TOPE_LARGO = timedelta(hours=24), 20    # y nunca más de 20 por día: probar el millón de PIN llevaría más de cien años
TOPE_IP = 40                                   # por conexión y por día, entre todos los usuarios


def _espera(usuario, ip, mio):
    """Cuánto falta para poder probar de nuevo (0 = ya). Cuenta los errores anteriores a este intento, así cien juntos no dan cien oportunidades."""
    ahora = datetime.now(timezone.utc)
    base = [("ok", "eq", False), ("created_at", "gte", (ahora - LARGO).isoformat()), ("id", "lt", mio)]
    fechas = lambda col, v: [store.parse_iso(x["created_at"]) for x in store.select("panel_intentos", [(col, "eq", v), *base], order="id")]
    suyos, de_ip = fechas("usuario", usuario), fechas("ip", ip)
    hasta = [f[-tope] + dura for f, tope, dura in ((suyos, TOPE_CORTO, CORTO), (suyos, TOPE_LARGO, LARGO), (de_ip, TOPE_IP, LARGO)) if len(f) >= tope]
    return max([0, *((h - ahora).total_seconds() for h in hasta)])


def entrar(b, ip, aparte=""):
    """Usuario y PIN -> una sesión de Supabase, que el panel guarda en el dispositivo. Devuelve (código, respuesta).
    `aparte`: los errores se cuentan en otra lista, así quien prueba números en la entrada no le frena el respaldo a quien administra."""
    mal = 401, {"error": "Usuario o PIN incorrectos."}
    try:
        usuario = usuario_ok(b.get("usuario"))
    except ValueError:
        return mal
    pin, cuenta = str(b.get("pin") or "")[:20], aparte + usuario
    # se anota como error ANTES de probar; si después entra, se borra
    mio = store.insert("panel_intentos", {"usuario": cuenta, "ip": ip, "ok": False, "created_at": datetime.now(timezone.utc).isoformat()})["id"]
    falta = _espera(cuenta, ip, mio)
    if falta:
        store.delete("panel_intentos", [("id", "eq", mio)])  # insistir mientras está bloqueado no alarga el bloqueo
        m = math.ceil(falta / 60)
        return 429, {"error": "Demasiados intentos. Probá de nuevo en %s." % ("%d minuto%s" % (m, "" if m == 1 else "s") if m < 90 else "%d horas" % math.ceil(m / 60))}
    fila = store.one("panel_usuarios", [("usuario", "eq", usuario)])
    # aunque el usuario no exista se le pregunta igual a Supabase: que tarde lo mismo y no se pueda averiguar quién trabaja acá
    r = http.request("POST", SUPABASE_URL + "/auth/v1/token?grant_type=password", headers={"apikey": SUPABASE_PUBLIC_KEY}, timeout=15,
                     json_body={"email": "%s@%s" % (usuario, DOMINIO), "password": _clave(fila["id"] if fila else "nadie", pin)})
    if r.status == 429 or r.status >= 500:
        store.delete("panel_intentos", [("id", "eq", mio)])
        return 503, {"error": "No se pudo entrar. Probá de nuevo en un minuto."}
    if r.status != 200 or not fila:
        if fila and len(store.select("panel_intentos", [("usuario", "eq", cuenta), ("ok", "eq", False), ("created_at", "gte", store.ago_iso(minutes=15))])) == TOPE_CORTO:
            _anotar({"id": None, "nombre": "El panel"}, "frenó", fila, "frenado")
        return mal
    if not fila["activo"]:
        return 403, {"error": "Tu usuario está desactivado. Hablá con quien administra el panel."}
    _perdonar(cuenta)
    store.delete("panel_intentos", [("created_at", "lt", store.ago_iso(days=2))])
    s = r.json()
    return 200, {"access_token": s["access_token"], "refresh_token": s["refresh_token"]}


def respaldo(quien, pin, ip):
    """Pone el panel en pausa y empieza el respaldo, después de confirmar el PIN de quien lo pide: con la sesión abierta no alcanza.
    Cuenta los errores igual que al entrar."""
    fila = store.one("panel_usuarios", [("id", "eq", quien["id"])])
    if not fila:
        return 403, {"error": "Entrá con tu usuario y tu PIN para hacer esto."}
    st, r = entrar({"usuario": fila["usuario"], "pin": pin}, ip, "respaldo ")
    if st != 200:
        return st, {"error": "Ese no es tu PIN."} if st == 401 else r
    return 200, store.rpc("respaldo_nuevo", quien_=quien["id"])  # cierra todas las sesiones, también la que se acaba de abrir para controlar el PIN


def _perdonar(usuario):
    store.delete("panel_intentos", [("usuario", "eq", usuario)])


# =========================================================================== manejar cuentas
def _anotar(jefe, accion, fila, detalle=""):
    store.insert("panel_historial", {"created_at": store.now_iso(), "quien": jefe["id"], "quien_nombre": jefe.get("nombre") or "", "accion": accion,
                                     "cosa": "panel_usuarios", "cosa_id": fila["id"], "nombre": fila["nombre"], "detalle": detalle})


def _detalle(cambios, pin):
    """Qué se cambió, con el valor nuevo cuando importa: "permisos:web+compra,activo:no,pin". Lo traduce js/usuarios.js."""
    como = lambda k, v: k + ":" + ("si" if v else "no") if isinstance(v, bool) else k + ":" + "+".join(v) if isinstance(v, list) else k
    return ",".join([*(como(k, v) for k, v in cambios.items()), *(["pin"] if pin else [])])


def _publico(f):
    return {"id": f["id"], "usuario": f["usuario"], "nombre": f["nombre"], "es_admin": bool(f["es_admin"]), "permisos": f["permisos"] or [], "activo": bool(f["activo"])}


def guardar(b, jefe):
    """Crea una cuenta (sin id) o cambia una que ya está. `jefe` es quien lo pide: ya se sabe que administra."""
    nombre = ajeno.renglon(b.get("nombre"), 60)
    if not nombre:
        raise ValueError("Falta el nombre y apellido.")
    usuario, es_admin = usuario_ok(b.get("usuario")), b.get("es_admin") is True
    pedidos = b.get("permisos") if isinstance(b.get("permisos"), list) else []
    datos = {"usuario": usuario, "nombre": nombre, "es_admin": es_admin, "permisos": [p for p in PERMISOS if p in pedidos], "activo": b.get("activo") is not False}
    pin = pin_ok(b["pin"]) if b.get("pin") else None
    otro = store.one("panel_usuarios", [("usuario", "eq", usuario)])
    if otro and otro["id"] != b.get("id"):
        raise ValueError("Ya hay alguien con ese usuario. Probá con otro.")
    return _cambiar(str(b["id"]), datos, pin, jefe) if b.get("id") else _crear(datos, pin, jefe)


def _crear(datos, pin, jefe):
    if not pin:
        raise ValueError("Falta el PIN.")
    id_ = _cuentas("POST", "", {"email": "%s@%s" % (datos["usuario"], DOMINIO), "password": secrets.token_urlsafe(32), "email_confirm": True})["id"]
    try:
        _cuentas("PUT", "/" + id_, {"password": _clave(id_, pin)})  # recién ahora se sabe el id, que va adentro de la clave
        fila = store.insert("panel_usuarios", dict(datos, id=id_, activo=True, created_at=store.now_iso()))
    except Exception:
        _cuentas("DELETE", "/" + id_)  # que no quede una cuenta sin dueño ocupando el usuario
        raise
    _anotar(jefe, "creó", fila, "es_admin:si" if datos["es_admin"] else "permisos:" + "+".join(datos["permisos"]))
    return _publico(fila)


def _cambiar(id_, datos, pin, jefe):
    antes = store.one("panel_usuarios", [("id", "eq", id_)]) if UUID.fullmatch(id_) else None
    if not antes:
        raise ValueError("Esa persona ya no está.")
    if id_ == jefe["id"] and not (datos["es_admin"] and datos["activo"]):
        raise ValueError("No podés desactivarte ni dejar de administrar vos mismo: te quedarías afuera.")
    cambios = {k: v for k, v in datos.items() if (bool(antes[k]) if isinstance(v, bool) else antes[k] or type(v)()) != v}
    cuenta = {}
    if "usuario" in cambios:
        cuenta.update(email="%s@%s" % (datos["usuario"], DOMINIO), email_confirm=True)
    if pin:
        cuenta["password"] = _clave(id_, pin)
    if "activo" in cambios:
        cuenta["ban_duration"] = "none" if datos["activo"] else SIEMPRE
    fila = antes
    if cambios.get("activo") is False:  # primero se corta el acceso a los datos, que vale en el acto, y después la cuenta
        fila = store.update_id("panel_usuarios", id_, {"activo": False})
    if cuenta:
        _cuentas("PUT", "/" + id_, cuenta)
    if cambios:
        fila = store.update_id("panel_usuarios", id_, cambios)
    if pin:
        _perdonar(antes["usuario"])  # con un PIN nuevo se levanta el bloqueo
    if cambios or pin:
        _anotar(jefe, "cambió", fila, _detalle(cambios, pin))
    return _publico(fila)
