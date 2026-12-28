"""Catálogo: se lee DIRECTO de las tablas products / categories / subcategories del
mismo Supabase del sitio. Siempre actualizado, sin copias ni APIs intermedias."""
import re
import time

from . import http
from .config import SUPABASE_PUBLIC_KEY, SUPABASE_SERVICE_KEY, SUPABASE_URL

_cache = {"t": 0, "data": []}
TTL = 300  # 5 min en memoria (dentro de la misma función caliente)


def _clean(text, n=220):
    t = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", t).strip()[:n]


def _get(path):
    key = SUPABASE_SERVICE_KEY or SUPABASE_PUBLIC_KEY
    h = {"apikey": key, "User-Agent": "ebtools-prospector-server/1.0"} if key.startswith("sb_") else {"apikey": key, "Authorization": "Bearer " + key, "User-Agent": "ebtools-prospector-server/1.0"}
    r = http.get(SUPABASE_URL + "/rest/v1/" + path, headers=dict(h, **{"Accept-Encoding": "gzip"}))
    if r.status >= 300:
        raise RuntimeError("Catálogo: Supabase %s" % r.status)
    return r.json() or []


def products(force=False):
    if not force and _cache["data"] and time.time() - _cache["t"] < TTL:
        return _cache["data"]
    cats = {c["key"]: c["label"] for c in _get("categories?select=key,label")}
    subs = {s["key"]: s["label"] for s in _get("subcategories?select=key,label")}
    rows = _get("products?select=id,name,cats,subcats,img,images,short,descr,availability&active=eq.true&order=sort.asc")
    out = []
    for p in rows:
        out.append({
            "id": p["id"],
            "name": p["name"],
            "img": p.get("img") or "",
            "images": [i for i in (p.get("images") or []) if i][:4],
            "categoria": ", ".join(cats.get(k, k) for k in (p.get("cats") or [])),
            "subcategoria": ", ".join(subs.get(k, k) for k in (p.get("subcats") or [])),
            "short": _clean(p.get("short") or p.get("descr") or "", 160),
            "disponible": (p.get("availability") or "available") == "available",
        })
    _cache.update(t=time.time(), data=out)
    return out


def by_ids(ids):
    idx = {str(p["id"]): p for p in products()}
    return [idx[str(i)] for i in ids or [] if str(i) in idx]


def compact_for_ai(limit=400):
    """Catálogo agrupado por línea (id nombre; id nombre...). Corto a propósito: Groq gratis
    permite ~8000 tokens por minuto, así que cada análisis tiene que ser liviano."""
    groups = {}
    for p in products()[:limit]:
        key = p["subcategoria"] or p["categoria"] or "Otros"
        name = p["name"] if len(p["name"]) <= 36 else p["name"][:34].rstrip() + "…"
        groups.setdefault(key, []).append("%s %s%s" % (p["id"], name, "" if p["disponible"] else " (sin stock)"))
    return "\n".join("%s: %s" % (k, "; ".join(v)) for k, v in groups.items())
