"""Consigue el mail y el teléfono de las empresas de las que solo se sabe el nombre y la ciudad (casi todas las de OpenStreetMap).

Mira la ficha de Google (vía Serper), la web de la empresa y lo que aparece publicado al buscarla.
Regla de oro: ante la duda no se guarda nada. Es peor escribirle a otra empresa que no escribirle a nadie.
"""
from concurrent.futures import ThreadPoolExecutor
import re

from . import cerebro, leads, sources, store

POR_DIA = 80       # empresas por día: cada una gasta 1 o 2 búsquedas de las gratis
POR_TAREA = 4      # se buscan de a 4 a la vez
VACIAS = set("de del la las el los y e en a al con por para su sus tu srl sa sas sh cia hnos hijos hermanos s r l siempre casa".split())
# Palabras de rubro: dicen a qué se dedica, no quién es.
RUBRO = set("distribuidora distribuidor distribuciones mayorista mayoristas minorista carniceria carnicerias carnes supermercado super autoservicio mercado almacen "
            "frigorifico matadero granja polleria pollos fiambreria fiambres quesos queseria chacinados embutidos fabrica industria industrias comercial comercio "
            "ferreteria ferretero herramientas maquinas maquinarias insumos equipamiento gastronomico gastronomia alimentos productos proveeduria deposito venta ventas "
            "tienda local negocio empresa grupo despensa kiosco maxikiosco bazar repuestos bolsas envases embalajes descartables papelera mayor sucursal".split())


def _palabras(text):
    return [w for w in leads.slugify(text or "", 400).split("-") if w]


def propias(name):
    """Lo que distingue a la empresa: de "Distribuidora Baudracco SA" queda "baudracco"."""
    return [w for w in dict.fromkeys(_palabras(name)) if len(w) > 1 and w not in VACIAS and w not in RUBRO]


def _titulo_es(name, titulo):
    """El nombre tiene que ser el título (o una parte), no estar perdido en una frase: "Hola, soy Pablo Angelani" no es la empresa Angelani."""
    return any(len(_palabras(x)) <= 8 and mismo_nombre(name, x) for x in re.split(r"\s+[|\-–—·•]+\s+|[|(:]", titulo or ""))


def _raiz(w):
    return w.rstrip("s")[:9]


def mismo_nombre(name, titulo):
    p, t = propias(name), set(_palabras(titulo))
    if not p:
        return False
    hits = sum(w in t for w in p)
    if hits < (len(p) if len(p) <= 2 else -(-len(p) * 2 // 3)):
        return False
    rubro = {_raiz(w) for w in _palabras(name) if w in RUBRO}
    # con una sola palabra propia ("Carnicería Andrés") además tiene que coincidir el rubro
    return len(p) > 1 or not rubro or bool(rubro & {_raiz(w) for w in t})


def _lugares(lead):
    limpio = lambda x: re.sub(r"^(municipio|partido|departamento|comuna|ciudad|localidad)-(de-)?(la-|el-|los-|las-)?", "", leads.slugify(x or "", 80)) if x else ""
    c, p = limpio(lead.get("city")), limpio(lead.get("province"))
    if "autonoma" in c or c == "caba" or "autonoma" in p or p == "caba":
        return ["caba", "capital-federal", "autonoma-de-buenos-aires"], []
    return [c] if c else [], [p] if p else []


def mismo_lugar(lead, text, fuerte=False):
    """La ciudad tiene que figurar. La provincia sola alcanza si no hay ciudad cargada o si el nombre es bien distintivo (fuerte)."""
    ciudad, prov = _lugares(lead)
    t = "-%s-" % leads.slugify(text or "", 9000)
    en = lambda xs: any("-%s-" % x in t for x in xs)
    if ciudad:
        return en(ciudad) or (fuerte and en(prov))
    return en(prov)  # sin ciudad ni provincia no hay forma de saber si es la misma: no


def _host_propio(name, host):
    """baudracco.com.ar o distribuidorabaudracco.com.ar sí; correoargentino.com.ar no es "Argentino"."""
    stem = re.sub(r"[^a-z0-9]", "", (host or "").split(".")[0])
    p = [w for w in propias(name) if len(w) > 2]
    if not p or not all(w in stem for w in p[:2]) or max(map(len, p[:2])) < 4:
        return False
    for w in p + sorted(RUBRO, key=len, reverse=True):
        stem = stem.replace(w, "")
    return len(stem) <= 3


def _de_directorio(host):
    return not host or any(h in host for h in leads.DIRECTORY_HOSTS)


def _mails_de(text, name, host):
    """Mails publicados al lado del nombre: de correo común o con el nombre de la empresa en el dominio (no los del directorio que la lista)."""
    out = []
    for e in leads.EMAIL_RE.findall(text or ""):
        e = e.strip(".").lower()
        dom = e.split("@")[1]
        if not leads.BAD_EMAIL.search(e) and (leads.CORREO_COMUN.search(e) or _host_propio(name, dom) or (host and dom == host and not _de_directorio(host))):
            out.append(e)
    return out


def _sirve(emails, web, ciudad=""):
    resto = list(dict.fromkeys(emails))
    if ciudad:  # una cadena publica un mail por sucursal: primero el de su ciudad
        junto = ciudad.replace("-", "")
        resto = [e for e in resto if junto in re.sub(r"[^a-z]", "", e.split("@")[0])][:1] + resto
        if leads._best_email(resto[:1], web) and junto in re.sub(r"[^a-z]", "", resto[0].split("@")[0]) and leads.mail_existe(resto[0]):
            return resto[0]
    while resto:
        e = leads._best_email(resto, web)
        if not e:
            return ""
        if leads.mail_existe(e):
            return e
        resto = [x for x in resto if x != e]
    return ""


def buscar(lead, vistos=None):
    """Devuelve solo los datos nuevos que encontró (y 'pistas' para poder ver de dónde salió cada uno)."""
    name, out, pistas = lead["name"], {}, []
    zona = lead.get("city") or lead.get("province") or ""
    zona = re.sub(r"^(Municipio|Partido|Departamento|Comuna) (de )?", "", zona)
    vistos = [] if vistos is None else vistos  # lo que devolvió Google, para entender por qué no encontró
    web = lead.get("website") if leads.domain_of(lead.get("website") or "") else ""
    fuerte = len(propias(name)) > 1
    ciudad = (_lugares(lead)[0] or [""])[0]
    dom = leads.domain_of(web)
    if propias(name) and not (web and lead.get("phone")):
        for x in sources.lugares("%s %s" % (name, zona)):
            vistos.append("%s · %s · %s · %s" % (x["title"], x["address"], x["phone"], x["website"]))
            suya = dom and leads.domain_of(x["website"]) == dom  # la ficha lleva a la misma web: es ella, esté donde esté
            if suya or (mismo_nombre(name, x["title"]) and mismo_lugar(lead, x["address"], fuerte)):
                pistas.append("Google: %s · %s" % (x["title"], x["address"]))
                out.update({k: v for k, v in (("phone", x["phone"]), ("address", x["address"])) if v and not lead.get(k)})
                if x["website"] and not web:
                    x["website"] = re.sub(r"[?#].*", "", x["website"])  # sin el rastreo de Facebook
                    if leads.domain_of(x["website"]) and not _de_directorio(leads.domain_of(x["website"])):
                        web = out["website"] = x["website"]
                    elif "instagram.com/" in x["website"] and not lead.get("instagram"):
                        out["instagram"] = x["website"]
                break

    def leer(url):
        try:
            return leads.scrape(url)
        except Exception:
            return {}

    def tomar(info):
        for k in ("whatsapp", "instagram", "phone", "site_text"):
            if info.get(k) and not lead.get(k) and not out.get(k):
                out[k] = info[k]
        if info.get("foto_web") and not lead.get("foto"):
            out["foto"] = info["foto_web"]
        if info.get("emails"):
            out["emails"] = info["emails"]

    if out.get("website"):
        tomar(leer(web))
    mail = _sirve(out.get("emails") or lead.get("emails") or [], web, ciudad)
    if mail:
        pistas.append("Su web: " + leads.domain_of(web))
    elif propias(name):
        hallados = []
        for x in sources.web("%s %s mail contacto" % (name, zona), lead.get("province") or "Argentina", 10, contactos=True):
            host, text = leads.domain_of(x["url"]), "%s %s" % (x["title"], x["snippet"])
            vistos.append("%s · %s" % (x["url"], text[:300]))
            suyo = (host == dom if dom else _host_propio(name, host)) and not _de_directorio(host)
            if not (_titulo_es(name, x["title"]) or suyo):
                continue
            aca = mismo_lugar(lead, text, fuerte) or bool(dom and (host == dom or re.search(r"(?<![\w-])" + re.escape(dom), text.lower())))
            if aca:
                hallados += _mails_de(text, name, host)
            if suyo and not web:  # apareció su web: vale si adentro nombra su ciudad
                info = leer(x["url"])
                if aca or mismo_lugar(lead, info.get("site_text"), fuerte):
                    web = out["website"] = "https://" + host
                    tomar(info)
                    hallados = (info.get("emails") or []) + hallados
            if hallados:
                pistas.append("Publicado en %s: %s" % (host or x["url"].split("/")[2], x["title"][:80]))
                break
        # un mail publicado al lado de su nombre vale aunque no sea del dominio de su web
        mail = _sirve(hallados, web, ciudad) or _sirve(hallados, "", ciudad)
    if mail:
        out["email"] = mail
    return out, pistas


def procesar(lead_id, guardar=True, vistos=None):
    lead = store.one("pr_leads", [("id", "eq", lead_id)])
    if not lead or lead.get("email"):
        return {}, []
    out, pistas = buscar(lead, vistos)
    if not guardar:
        return out, pistas
    f = dict(out, last_error=None if out.get("email") else "Busqué su mail en Google y no está publicado" + (": tenés el teléfono" if out.get("phone") or lead.get("phone") else ""))
    if out.get("site_text") and lead.get("status") == "analizado":
        f["status"] = "enriquecido"  # ahora que hay web, la IA la vuelve a mirar antes de escribirle
    store.update_id("pr_leads", lead_id, f)
    if out.get("email"):
        store.log("Conseguí el mail de %s" % lead["name"])
    return out, pistas


def procesar_varias(ids):
    """Devuelve las que hay que volver a analizar porque ahora se conoce su web."""
    def una(i):
        try:
            return i, procesar(i)[0], None
        except Exception as e:
            return i, {}, e
    rows = list(ThreadPoolExecutor(POR_TAREA).map(una, ids))
    for _, _, e in rows:
        if isinstance(e, sources.SinCupo):
            raise e
    malas = [e for _, _, e in rows if e]
    if len(malas) == len(rows) and malas:
        raise malas[0]
    return [{"id": i} for i, out, _ in rows if out.get("site_text")]


def ya_buscadas():
    rows = store.select("pr_tasks", [("kind", "eq", "contacto"), ("status", "neq", "cancelada")], order="id", desc=True, limit=1000, cols="payload")
    return {i for t in rows for i in (t.get("payload") or {}).get("lead_ids") or []}


def falta(r, hechas):
    return not r.get("email") and r.get("agenda") != "no" and r.get("source") not in ("Celular", "Simulador") and r["id"] not in hechas \
        and bool(propias(r.get("name")) or leads.domain_of(r.get("website") or ""))


def elegir(s, n):
    """Las mejores que todavía no se buscaron. Cada empresa se busca una sola vez."""
    hechas = ya_buscadas()
    rows = store.select("pr_leads", [("tipo", "eq", "cliente"), ("score", "gte", int(s["envio"]["score_minimo"])), ("status", "eq", "analizado"),
                                     ("do_not_contact", "eq", False)], order="score", desc=True, limit=1000, cols="id,name,email,website,source,agenda")
    return [r["id"] for r in rows if falta(r, hechas)][:n]


def disponible():
    return sources.web_available() and not cerebro.reciente("web_caido", hours=24) and sources.web_uso()["c"] < POR_DIA * 2
