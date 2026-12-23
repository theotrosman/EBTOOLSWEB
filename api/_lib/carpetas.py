"""Carpetas de la Agenda. Como las de papel: tienen un nombre, y cada tarjeta está en una sola (o en ninguna).

Se guardan aparte de las empresas (kv 'carpetas' y 'carpetas_de'), así no hace falta tocar la base ni se pierden al volver a analizar.
"""
import secrets

from . import store

COLORES = ("#F2A33A", "#5B9BD5", "#6BB58A", "#D9798B", "#9B86C9", "#C9A66B", "#5FB3B3", "#8A929C")


def _de():
    return store.get_kv("carpetas_de") or {}  # {"id de empresa": "id de carpeta"}


def todas():
    n = {}
    for c in _de().values():
        n[c] = n.get(c, 0) + 1
    return [dict(c, n=n.get(c["id"], 0)) for c in store.get_kv("carpetas") or []]


def de(lead_id):
    return _de().get(str(lead_id))


def ids(carpeta):
    return [int(k) for k, v in _de().items() if v == carpeta]


def guardar(nombre, cid=None):
    """Crea una carpeta o le cambia el nombre. Si ya hay una que se llama igual, es esa."""
    nombre = " ".join((nombre or "").split())[:40]
    if not nombre:
        raise ValueError("Ponele un nombre a la carpeta.")
    cs = store.get_kv("carpetas") or []
    igual = next((c for c in cs if c["nombre"].lower() == nombre.lower() and c["id"] != cid), None)
    if cid:
        if igual:
            raise ValueError("Ya hay una carpeta que se llama %s." % igual["nombre"])
        cs = [dict(c, nombre=nombre) if c["id"] == cid else c for c in cs]
    elif igual:
        return igual["id"]
    else:
        usados = [c["color"] for c in cs]
        cid = "c" + secrets.token_hex(4)
        cs = cs + [{"id": cid, "nombre": nombre, "color": min(COLORES, key=lambda x: (usados.count(x), COLORES.index(x)))}]
    store.set_kv("carpetas", cs)
    return cid


def borrar(cid):
    """Se va la carpeta; las tarjetas quedan donde estaban."""
    store.set_kv("carpetas", [c for c in store.get_kv("carpetas") or [] if c["id"] != cid])
    store.set_kv("carpetas_de", {k: v for k, v in _de().items() if v != cid})


def meter(lead_id, cid):
    d = _de()
    d.pop(str(lead_id), None)
    if cid:
        if not any(c["id"] == cid for c in store.get_kv("carpetas") or []):
            raise ValueError("Esa carpeta ya no existe.")
        d[str(lead_id)] = cid
    store.set_kv("carpetas_de", d)
