"""Servidor local para probar el sitio + /api/prospector sin Vercel.

    python3 scripts/dev_server.py        ->  http://localhost:8787/panel

Lee el .env de la raíz. Sin SUPABASE_SERVICE_ROLE_KEY usa una base SQLite local (.local/).
"""
import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "api"))
from _lib import router  # noqa: E402


# las mismas cabeceras de seguridad que en Vercel, para enterarse acá si algo queda bloqueado
CABECERAS = [(h["key"], h["value"].replace("; upgrade-insecure-requests", "")) for h in json.load(open(os.path.join(ROOT, "vercel.json"), encoding="utf-8"))["headers"][0]["headers"]]


class Dev(SimpleHTTPRequestHandler):
    def end_headers(self):
        for k, v in CABECERAS:
            self.send_header(k, v)
        super().end_headers()

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def _api(self):
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        n = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        headers = {k.lower(): v for k, v in self.headers.items()}
        status, payload = router.handle(self.command, q, body, headers, self.client_address[0])
        out = json.dumps(payload, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):
        p = urlparse(self.path).path
        if p.startswith("/api/prospector"):
            return self._api()
        if p == "/__prospector":  # solo local: la pestaña Prospección sin el login del panel
            html = (b'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Prospeccion (dev)</title>'
                    b'<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&display=swap" rel="stylesheet">'
                    b'<link rel="stylesheet" href="/css/panel.css"></head><body style="padding:24px;max-width:1440px;margin:0 auto">'
                    b'<div id="pr-root"></div><script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>'
                    b'<script src="/js/guia.js"></script><script src="/js/prospector-gate.js"></script><script>PRGate.open()</script></body></html>')
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if p.startswith("/api/_lib") or p.startswith("/.env") or p.startswith("/.local"):
            self.send_error(404)
            return
        q = parse_qs(urlparse(self.path).query)
        if p == "/producto" and q.get("id", [""])[0].isdigit():  # igual que la redirección de vercel.json
            self.send_response(308)
            self.send_header("Location", f"/producto/{q['id'][0]}?{urlparse(self.path).query}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if p.startswith("/q/"):  # igual que en vercel.json: todos los QR abren la misma página
            self.path = p = "/q.html"
        if "." not in os.path.basename(p) and p != "/" and os.path.exists(os.path.join(ROOT, p.lstrip("/") + ".html")):
            self.path = p + ".html" + (("?" + urlparse(self.path).query) if urlparse(self.path).query else "")
        if "." not in os.path.basename(p) and p != "/" and not self.path.split("?")[0].endswith(".html") and not os.path.isdir(os.path.join(ROOT, p.lstrip("/"))):
            with open(os.path.join(ROOT, "404.html"), "rb") as f:
                pagina = f.read()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(pagina)))
            self.end_headers()
            self.wfile.write(pagina)
            return
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path.startswith("/api/prospector"):
            return self._api()
        self.send_error(404)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8787"))
    print("http://localhost:%d/panel" % port)
    ThreadingHTTPServer(("127.0.0.1", port), Dev).serve_forever()
