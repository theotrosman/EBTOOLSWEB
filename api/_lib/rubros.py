"""A quién buscar: cada rubro trae sus búsquedas y los productos que mejor le van.

La lista base está en config.RUBROS y desde el panel se suman o se apagan rubros. Lo de los productos es un punto de partida
para la IA: si la web de la empresa muestra que le sirve otra cosa, elige otra cosa.
"""
from . import catalog, store
from .config import RUBROS


def _partir(q):
    """"distribuidor gastronómico mercado central | Buenos Aires" -> (búsqueda, provincia fija). Sin barra, va rotando por todas."""
    t, _, z = q.partition("|")
    return t.strip(), z.strip()


def todos():
    apagados = set(store.get_kv("rubros_apagados") or [])
    propios = [dict(r, propio=True) for r in store.get_kv("rubros_propios") or []]
    return [dict(r, activo=r["rubro"] not in apagados, buscar=[_partir(q) for q in r["buscar"]]) for r in propios + RUBROS]


def consultas():
    """{búsqueda: provincia fija o ''} de los rubros prendidos."""
    return {q: z for r in todos() if r["activo"] for q, z in r["buscar"]}


def apagadas():
    """Búsquedas de rubros apagados: no se usan aunque también estén escritas en Ajustes."""
    si = consultas()
    return {q for r in todos() if not r["activo"] for q, _ in r["buscar"] if q not in si}


def de(consulta):
    return next((r for r in todos() if any(q == consulta for q, _ in r["buscar"])), None) if consulta else None


def productos(r, por_linea=3, tope=12):
    """Los productos del catálogo que corresponden: por id (los que eligió la IA) o por línea (subcategoría)."""
    if r.get("ids"):
        return catalog.by_ids(r["ids"])[:tope]
    ps, out = catalog.products(), []
    for linea in r.get("productos") or []:
        k = linea.lower()
        out += [p for p in ps if k in (p.get("subcategoria") or "").lower() or k in (p.get("categoria") or "").lower()][:por_linea]
    return list({p["id"]: p for p in out}.values())[:tope]


def objetivo(consulta):
    """Lo que la IA tiene que evaluar en una empresa que salió de una búsqueda de rubro ('' si no salió de ninguna)."""
    r = de(consulta)
    if not r:
        return ""
    ps = "; ".join("%s %s" % (p["id"], p["name"][:44]) for p in productos(r))
    return ("Empresas que puedan USAR en su trabajo o REVENDER alguno de nuestros productos. Esta salió de buscar \"%s\" (rubro: %s).%s" % (
        consulta, r["rubro"], " A ese rubro suelen servirle: %s. Es una guía: elegí los que de verdad le sirvan según lo que hace, sean de esa lista o de otra línea del catálogo." % ps if ps else ""))


def agregar(texto, s):
    from . import ai
    r = ai.rubro_nuevo(texto, s)
    ya = {q for q in consultas()}
    r["buscar"] = [q for q in r["buscar"] if q not in ya]
    if not r["buscar"]:
        raise ValueError("Eso ya lo está buscando.")
    propios = [x for x in store.get_kv("rubros_propios") or [] if x["rubro"].lower() != r["rubro"].lower()]
    store.set_kv("rubros_propios", ([r] + propios)[:40])
    store.log("Sumé un rubro para buscar: %s" % r["rubro"])
    return r


def prender(rubro, si):
    ap = [x for x in store.get_kv("rubros_apagados") or [] if x != rubro]
    store.set_kv("rubros_apagados", ap if si else ap + [rubro])


def borrar(rubro):
    store.set_kv("rubros_propios", [x for x in store.get_kv("rubros_propios") or [] if x["rubro"] != rubro])
