#!/usr/bin/env python3
"""Avisa a los buscadores qué páginas cambiaron (IndexNow: Bing, y de ahí ChatGPT, Copilot, DuckDuckGo y Yahoo).
Google no usa IndexNow: se entera por el sitemap. Es gratis y sin cuenta; la clave es pública por diseño.

  python3 scripts/avisar.py          las que cambiaron hoy
  python3 scripts/avisar.py --todo   todas
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "www.ebtools.com.ar"
CLAVE = next(f[:-4] for f in os.listdir(ROOT) if re.fullmatch(r"[0-9a-f]{32}\.txt", f))


def sitemap(texto):
    return dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", texto))


def main():
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
        aca = f.read()
    urls = [u for u, d in sitemap(aca).items() if "--todo" in sys.argv or d == date.today().isoformat()]
    if not urls:
        return print("No cambió ninguna página hoy.")
    for _ in range(12):  # espera a que Vercel termine de publicar
        try:
            with urllib.request.urlopen(f"https://{HOST}/sitemap.xml", timeout=20) as r:
                if r.read().decode("utf-8") == aca:
                    break
        except OSError:
            pass
        time.sleep(10)
    else:
        return print("El sitio todavía no se actualizó: no aviso.")
    datos = json.dumps({"host": HOST, "key": CLAVE, "keyLocation": f"https://{HOST}/{CLAVE}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=datos, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"Avisadas {len(urls)} páginas (respuesta {r.status}).")
    except urllib.error.HTTPError as ex:
        print(f"IndexNow respondió {ex.code}: {ex.read()[:200]!r}")  # no es grave: el sitemap sigue estando


if __name__ == "__main__":
    main()
