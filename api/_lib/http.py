"""Cliente HTTP mínimo (solo librería estándar: cero dependencias en Vercel)."""
import json
import ssl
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


def request(method, url, json_body=None, form=None, headers=None, timeout=30, verify=True, max_bytes=None):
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
            return Resp(r.status, {k.lower(): v for k, v in r.headers.items()}, body)
    except urllib.error.HTTPError as e:
        return Resp(e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, e.read() or b"")
    except urllib.error.URLError as e:
        raise RuntimeError("No se pudo conectar con %s (%s)" % (urllib.parse.urlparse(url).netloc, getattr(e, "reason", e)))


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
            r = request("GET", base + "/robots.txt", timeout=6, verify=False, max_bytes=200_000)
            rp.parse(r.text.splitlines() if r.status == 200 else [])
            _robots[base] = rp
        return rp.can_fetch(BOT_UA, url)
    except Exception:
        return True  # sin robots.txt legible = sin restricciones declaradas
