"""Cliente HTTP mínimo (solo librería estándar: cero dependencias en Vercel)."""
import gzip
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

_UNVERIFIED = ssl._create_unverified_context()


class Resp:
    def __init__(self, status, headers, body):
        self.status, self.headers, self.body = status, headers, body

    @property
    def text(self):
        ctype = self.headers.get("content-type", "")
        enc = "utf-8"
        if "charset=" in ctype:
            enc = ctype.split("charset=")[-1].split(";")[0].strip() or "utf-8"
        try:
            return self.body.decode(enc, errors="replace")
        except LookupError:
            return self.body.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.body or b"null")


def _error(url, e):
    return RuntimeError("No se pudo conectar con %s (%s)" % (urllib.parse.urlparse(url).netloc.rpartition("@")[2], getattr(e, "reason", e)))


def _abrir(cab, body):
    """Lo que vino comprimido (solo si se pidió, ver store.py) se entrega como si no lo hubiera estado."""
    return gzip.decompress(body) if body and cab.get("content-encoding") == "gzip" else body


def request(method, url, json_body=None, form=None, headers=None, timeout=30, verify=True, max_bytes=None):
    """Para los servicios que usamos nosotros (Supabase, Groq, Google…). Las páginas de terceros se leen con visitar()."""
    if not re.match(r"https?://", url or "", re.I):  # urllib también abriría file:// y ftp://
        raise RuntimeError("Dirección no válida")
    h = dict(headers or {})
    h.setdefault("User-Agent", "Mozilla/5.0 (compatible; EBTOOLS-prospector/1.0)")
    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode()
        h.setdefault("Content-Type", "application/json")
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
        h.setdefault("Content-Type", "application/x-www-form-urlencoded")
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    ctx = None if verify else _UNVERIFIED
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            body = r.read(max_bytes) if max_bytes else r.read()
            cab = {k.lower(): v for k, v in r.headers.items()}
            return Resp(r.status, cab, _abrir(cab, body))
    except urllib.error.HTTPError as e:
        cab = {k.lower(): v for k, v in (e.headers or {}).items()}
        return Resp(e.code, cab, _abrir(cab, e.read(max_bytes or 2_000_000) or b""))
    except urllib.error.URLError as e:
        raise _error(url, e)


# =========================================================================== páginas de terceros
# La dirección la escribió otro: puede apuntar a la red interna del servidor en vez de a internet. Se resuelve el nombre una vez,
# se comprueba que sea una IP pública y se conecta a esa misma IP (si no, podría cambiar entre el control y la visita). En cada redirección, de nuevo.
class Prohibida(RuntimeError):
    """La dirección no es de una página pública."""


_NAT64 = ipaddress.ip_network("64:ff9b::/96")


def _publica(ip):
    ip = ipaddress.ip_address(ip.split("%")[0])
    v4 = getattr(ip, "ipv4_mapped", None) or getattr(ip, "sixtofour", None)
    if v4 is None and ip.version == 6 and ip in _NAT64:
        v4 = ipaddress.ip_address(int(ip) & 0xFFFFFFFF)
    if v4 is not None:
        ip = v4
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local or ip.is_private or ip.is_unspecified)


def _ip_publica(host, port):
    try:
        ips = list(dict.fromkeys(x[4][0] for x in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
    except (OSError, UnicodeError) as e:
        raise RuntimeError("No se pudo encontrar %s" % host) from e
    if not ips or not all(map(_publica, ips)):
        raise Prohibida("Esa dirección no es de una página pública")
    return next((i for i in ips if ":" not in i), ips[0])


class _Con(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.create_connection((_ip_publica(self.host, self.port), self.port), self.timeout)


class _ConSegura(http.client.HTTPSConnection):
    def connect(self):
        crudo = socket.create_connection((_ip_publica(self.host, self.port), self.port), self.timeout)
        self.sock = self._context.wrap_socket(crudo, server_hostname=self.host)


def _revisar(url):
    try:
        u = urllib.parse.urlsplit(url)
        port = u.port
    except ValueError:
        raise Prohibida("Dirección no válida")
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password or port not in (None, 80, 443, 8080, 8443):
        raise Prohibida("Esa dirección no es de una página pública")
    return u


def comprobar(url):
    """Avisa enseguida, con un mensaje claro, si la dirección no es la de una página pública."""
    u = _revisar(url)
    _ip_publica(u.hostname, u.port or (443 if u.scheme == "https" else 80))


class _H(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_Con, req)


class _HS(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_ConSegura, req, context=self._context)


class _Redir(urllib.request.HTTPRedirectHandler):
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _revisar(newurl)
        return super().redirect_request(req, fp, 307 if code == 308 else code, msg, headers, newurl)

    http_error_308 = urllib.request.HTTPRedirectHandler.http_error_302  # las versiones viejas de Python no lo traen


_afuera = urllib.request.OpenerDirector()
for _h in (urllib.request.UnknownHandler, urllib.request.HTTPDefaultErrorHandler, _Redir, urllib.request.HTTPErrorProcessor):
    _afuera.add_handler(_h())
_afuera.add_handler(_H())
_afuera.add_handler(_HS(context=_UNVERIFIED))  # solo se leen datos públicos: muchas pymes tienen el certificado vencido


def visitar(url, headers=None, timeout=10, max_bytes=800_000):
    """Lee una página de un tercero. Nunca llega a la red interna, corta a los max_bytes y a los `timeout` segundos en total."""
    _revisar(url)
    req = urllib.request.Request(url, headers=dict({"User-Agent": "Mozilla/5.0 (compatible; EBTOOLS-prospector/1.0)"}, **(headers or {})))
    fin = time.monotonic() + timeout

    def leer(r):
        partes, n = [], 0
        while n < max_bytes and time.monotonic() < fin:  # un sitio que manda de a un byte no nos deja colgados
            x = r.read1(min(65536, max_bytes - n)) if hasattr(r, "read1") else r.read(max_bytes - n)
            if not x:
                break
            partes.append(x)
            n += len(x)
        return b"".join(partes)
    try:
        with _afuera.open(req, timeout=timeout) as r:
            return Resp(r.status, {k.lower(): v for k, v in r.headers.items()}, leer(r))
    except urllib.error.HTTPError as e:
        return Resp(e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, b"")
    except urllib.error.URLError as e:
        raise e.reason if isinstance(e.reason, Prohibida) else _error(url, e)


def get(url, **kw):
    return request("GET", url, **kw)


def post(url, **kw):
    return request("POST", url, **kw)


# ---------- robots.txt: solo leemos páginas que lo permiten ----------
import urllib.robotparser  # noqa: E402

_robots = {}
BOT_UA = "prospector-ar"


def allowed(url):
    try:
        u = urllib.parse.urlparse(url)
        base = "%s://%s" % (u.scheme or "http", u.netloc)
        rp = _robots.get(base)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            r = visitar(base + "/robots.txt", timeout=6, max_bytes=200_000)
            rp.parse(r.text.splitlines() if r.status == 200 else [])
            _robots[base] = rp
        return rp.can_fetch(BOT_UA, url)
    except Prohibida:
        return False
    except Exception:
        return True  # sin robots.txt legible = sin restricciones declaradas
