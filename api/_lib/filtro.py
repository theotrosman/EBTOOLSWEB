"""Competencia: el que ya vende las mismas máquinas no es un cliente, por más que el rubro se parezca.

Se mira con pruebas y no por el nombre del rubro: qué líneas nuestras aparecen en su web y, antes de escribirle,
qué encuentra Google adentro de su sitio (la portada muchas veces no muestra el catálogo).
"""
import html
import re

from . import leads, sources, store
from .config import COMPITE, COMPITE_NUCLEO

IMPORTA = re.compile(r"\b(?:importadores?|importadora|importamos|importaci[oó]n directa|fabricantes? de (?:m[aá]quinas|maquinarias?|equipos|herramientas)|fabricamos (?:m[aá]quinas|maquinarias?|equipos|herramientas)|representantes? (?:oficial|exclusiv)\w*)", re.I)


def lineas_en(text):
    t = html.unescape(text or "")
    return [k for k, rx in COMPITE.items() if re.search(rx, t, re.I)]


def veredicto(lineas, text):
    """'' si no compite; si compite, por qué."""
    if not lineas:
        return ""
    lista = ", ".join(lineas[:4])
    if any(k in COMPITE_NUCLEO for k in lineas):
        return "ya vende " + lista
    if len(lineas) >= 3:
        return "ya vende las mismas máquinas: " + lista
    if IMPORTA.search(html.unescape(text or "")):
        return "importa o fabrica y ya vende " + lista
    return ""


def por_su_web(lead):
    """Con lo que ya se leyó de su sitio: no gasta nada."""
    return veredicto(lineas_en(lead.get("site_text")), lead.get("site_text"))


def adentro_de_su_sitio(lead):
    """Le pregunta a Google qué máquinas tiene publicadas en su propio sitio. Gasta una búsqueda y se hace una sola vez por empresa."""
    dom = leads.domain_of(lead.get("website") or "")
    if not dom or not sources.web_available():
        return ""
    hechos = store.get_kv("filtro_sitios") or {}
    if dom not in hechos:
        xs = sources.web("site:%s (%s)" % (dom, " OR ".join('"%s"' % k if " " in k else k for k in COMPITE)), None, 10, contactos=True, crudo=True)
        # solo títulos y direcciones de su sitio: el resumen de Google a veces trae palabras de otro lado
        hechos = dict(store.get_kv("filtro_sitios") or {}, **{dom: lineas_en(" · ".join("%s %s" % (x["title"], re.sub(r"[-_/+]", " ", x["url"])) for x in xs if leads.domain_of(x["url"]).endswith(dom)))})
        store.set_kv("filtro_sitios", dict(list(hechos.items())[-600:]))
    return veredicto(sorted(set(hechos[dom]) | set(lineas_en(lead.get("site_text")))), lead.get("site_text"))


def marcar(lead, por):
    """Pasa a Competencia y no se le escribe nunca más de forma automática."""
    store.update_id("pr_leads", lead["id"], {"tipo": "competidor", "score": 0, "last_error": ("Competencia: %s" % por)[:300]})
    store.update("pr_emails", [("lead_id", "eq", lead["id"]), ("status", "in", ["borrador", "aprobado"])], {"status": "cancelado", "error": "Es competencia"})
    store.log("%s es competencia (%s): no le escribo" % (lead["name"], por))


def repasar():
    """Pasa el filtro por todas las que hoy figuran como clientes. Devuelve las que salieron."""
    fuera = []
    for l in store.select("pr_leads", [("tipo", "eq", "cliente"), ("source", "neq", "Celular"), ("source", "neq", "Simulador")], order="score", desc=True, limit=1000, cols="id,name,website,site_text"):
        por = por_su_web(l)
        if por:
            marcar(l, por)
            fuera.append({"id": l["id"], "name": l["name"], "por": por})
    return fuera
