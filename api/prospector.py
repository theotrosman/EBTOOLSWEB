"""Función serverless de Vercel: /api/prospector?a=<accion>  (ver api/_lib/router.py)."""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import router  # noqa: E402

MAX_CUERPO = 4_000_000  # lo que ocupa la planilla más grande que se sube


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self._go("GET")

    def do_POST(self):
        self._go("POST")

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def _go(self, method):
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        try:
            n = int(self.headers.get("content-length") or 0)
        except ValueError:
            n = -1
        if not 0 <= n <= MAX_CUERPO:
            return self._responder(413, {"error": "Es demasiado grande."})
        try:
            body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        except (ValueError, RecursionError):
            body = {}
        headers = {k.lower(): v for k, v in self.headers.items()}
        ip = (headers.get("x-forwarded-for") or "").split(",")[0].strip() or (self.client_address or [""])[0]
        self._responder(*router.handle(method, q, body if isinstance(body, dict) else {}, headers, ip))

    def _responder(self, status, payload):
        out = json.dumps(payload, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass
