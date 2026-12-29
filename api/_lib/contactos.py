"""Consigue el WhatsApp, el mail y el teléfono de las empresas de las que solo se sabe el nombre y la ciudad (casi todas las de OpenStreetMap).

Mira la ficha de Google (vía Serper), la web de la empresa y lo que aparece publicado al buscarla.
Regla de oro: ante la duda no se guarda nada. Es peor escribirle a otra empresa que no escribirle a nadie.
"""
from concurrent.futures import ThreadPoolExecutor
import re

from . import cerebro, leads, sources, store, telefono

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


# Características telefónicas por provincia: sirven cuando la ficha de Google no trae la ciudad.
CARACTERISTICAS = {k: set(v.split()) for k, v in {
    "buenos-aires": "2202 348 11 220 221 222 223 2221 2223 2224 2225 2226 2227 2229 2241 2242 2243 2244 2245 2246 2252 2254 2255 2257 2261 2262 2264 2265 2266 2267 2268 2271 2272 2273 2274 "
                    "2281 2283 2284 2285 2286 2291 2292 2296 2297 230 2314 2316 2317 2320 2323 2324 2325 2326 2337 2342 2343 2344 2345 2346 2352 2353 2354 2355 2356 2357 2358 236 237 "
                    "2392 2393 2394 2395 2396 2473 2474 2475 2477 2478 249 291 2921 2922 2923 2924 2925 2926 2927 2928 2929 2932 2933 2935 2936 2982 2983 3327 3329 3388 3407 336 3461 3487 3489",
    "la-pampa": "2302 2331 2333 2334 2335 2338 2952 2953 2954", "mendoza": "260 261 263 2622 2624 2625 2626", "san-luis": "266 2651 2655 2656 2657 2658",
    "san-juan": "264 2646 2647 2648", "neuquen": "2972 299 294 2942 2948", "rio-negro": "294 298 299 2920 2931 2934 2940 2946", "chubut": "280 297 2945 2903",
    "santa-cruz": "297 2902 2962 2963 2966", "tierra-del-fuego": "2901 2964",
    "santa-fe": "341 342 3382 3400 3401 3402 3404 3405 3406 3408 3409 3460 3462 3464 3465 3466 3469 3471 3476 3482 3483 3491 3492 3493 3496 3497 3498",
    "cordoba": "2336 3387 3463 351 353 358 3385 3467 3468 3472 3521 3522 3524 3525 3532 3533 3537 3541 3542 3543 3544 3546 3547 3548 3549 3562 3563 3564 3571 3572 3573 3574 3575 3576 3582 3583 3584 3585",
    "entre-rios": "343 345 3435 3436 3437 3438 3442 3444 3445 3446 3447 3454 3455 3456 3458", "corrientes": "379 3756 3772 3773 3774 3775 3777 3781 3782 3786",
    "misiones": "376 3741 3743 3751 3754 3755 3757 3758", "chaco": "362 364 3721 3725 3731 3734 3735", "formosa": "370 3711 3715 3716 3717 3718",
    "santiago-del-estero": "385 3841 3843 3844 3845 3846 3854 3855 3856 3857 3858 3861", "tucuman": "3867 3869 381 3862 3863 3865 3891 3892 3894",
    "catamarca": "3832 383 3835 3837 3838", "la-rioja": "380 3821 3825 3826 3827", "salta": "3873 387 3868 3876 3877 3878", "jujuy": "3888 388 3884 3885 3886 3887"}.items()}


def _provincias_de(tel):
    d = re.sub(r"^(?:54)?9?0?", "", re.sub(r"\D", "", tel or ""))
    for n in (4, 3, 2):
        hit = {p for p, cs in CARACTERISTICAS.items() if d[:n] in cs}
        if hit:
            return hit
    return set()


def _ficha_es_de_ahi(lead, x, fuerte):
    if mismo_lugar(lead, "%s %s" % (x["title"], x["address"]), fuerte):
        return True
    # ficha con la calle y nada más ("Ameghino 778"): decide la característica del teléfono
    return "," not in x["address"] and bool(set(_lugares(lead)[1]) & _provincias_de(x["phone"]))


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
    return not host or leads.es_de(host, leads.DIRECTORY_HOSTS + leads.NO_EMPRESA)


def _mails_de(text, name, host):
    """Mails publicados al lado del nombre: de correo común o con el nombre de la empresa en el dominio (no los del directorio que la lista)."""
    out = []
    for e in leads.EMAIL_RE.findall(text or ""):
        e = e.strip(".").lower()
        dom = e.split("@")[1]
        if not leads.BAD_EMAIL.search(e) and (leads.CORREO_COMUN.search(e) or _host_propio(name, dom) or (host and dom == host and not _de_directorio(host))):
            out.append(e)
    return out


def _celular_de(text, lead):
    """Un celular publicado al lado de su nombre, con la característica de su provincia (si no, puede ser el del directorio que la lista)."""
    ciudad, prov = _lugares(lead)
    zona = set(prov) or ({"buenos-aires"} if "caba" in ciudad else set())
    return next((n for n in telefono.en_texto(text, sueltos=True) if not zona or zona & _provincias_de(n)), "")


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

    def celular():
        return telefono.whatsapp(out.get("phone") or lead.get("phone"), out.get("whatsapp") or lead.get("whatsapp"))

    if propias(name) and not (web and lead.get("phone")) and lead.get("source") != "Google Maps":  # si vino de una ficha, ya se leyó
        for x in sources.lugares("%s %s" % (name, zona)):
            vistos.append("%s · %s · %s · %s" % (x["title"], x["address"], x["phone"], x["website"]))
            suya = dom and leads.domain_of(x["website"]) == dom  # la ficha lleva a la misma web: es ella, esté donde esté
            if suya or (mismo_nombre(name, x["title"]) and _ficha_es_de_ahi(lead, x, fuerte)):
                pistas.append("Google: %s · %s" % (x["title"], x["address"]))
                out.update({k: v for k, v in (("phone", x["phone"]), ("address", x["address"])) if v and not lead.get(k)})
                if not celular() and telefono.whatsapp(x["phone"]):  # tenía cargado el fijo y la ficha trae el celular
                    out["whatsapp"] = "https://wa.me/" + telefono.whatsapp(x["phone"])
                # si solo coincide la característica y el nombre es común ("El Abuelo"), alcanza para el teléfono pero no para escribirle
                firme = suya or fuerte or mismo_lugar(lead, "%s %s" % (x["title"], x["address"]))
                link = re.sub(r"[?#].*", "", x["website"])  # sin el rastreo de Facebook
                if re.search(r"//(wa\.me|wa\.link|walink\.|api\.whatsapp)", link):
                    out.update({} if lead.get("whatsapp") else {"whatsapp": x["website"]})
                elif "instagram.com/" in link:
                    out.update({} if lead.get("instagram") else {"instagram": link})
                elif not web and firme and not _de_directorio(leads.domain_of(link)):
                    web = out["website"] = link
                break

    def leer(url):
        try:
            return leads.scrape(url)
        except Exception:
            return {}

    def tomar(info):
        for k in ("instagram", "phone", "site_text"):
            if info.get(k) and not lead.get(k) and not out.get(k):
                out[k] = info[k]
        if info.get("whatsapp") and not celular():
            out["whatsapp"] = info["whatsapp"]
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
        for x in sources.web('"%s" %s whatsapp email' % (name.replace('"', ""), zona), lead.get("province") or "Argentina", 10, para="c"):
            host, text = leads.domain_of(x["url"]), "%s %s" % (x["title"], x["snippet"])
            vistos.append("%s · %s" % (x["url"], text[:300]))
            suyo = (host == dom if dom else _host_propio(name, host)) and not _de_directorio(host)
            if not (_titulo_es(name, x["title"]) or suyo):
                continue
            aca = mismo_lugar(lead, text, fuerte) or bool(dom and (host == dom or re.search(r"(?<![\w-])" + re.escape(dom), text.lower())))
            if aca and not celular():
                n = _celular_de(text, lead)
                if n:
                    out["whatsapp"] = "https://wa.me/" + n
                    pistas.append("WhatsApp publicado en %s: %s" % (host, x["title"][:80]))
            if hallados:  # ya tiene el mail: sigue mirando estos mismos resultados solo por el celular
                continue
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
                if celular():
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
    f = dict(out, last_error=None if out.get("email") else "Busqué su mail en Google y no está publicado" + (": tenés el teléfono" if any(x.get(k) for x in (out, lead) for k in ("phone", "whatsapp")) else ""))
    if out.get("site_text") and lead.get("status") == "analizado":
        f["status"] = "enriquecido"  # ahora que hay web, la IA la vuelve a mirar antes de escribirle
    store.update_id("pr_leads", lead_id, f)
    wa = telefono.whatsapp(out.get("phone"), out.get("whatsapp")) and not telefono.whatsapp(lead.get("phone"), lead.get("whatsapp"))
    if wa or out.get("email"):
        store.log("Conseguí el %s de %s" % (" y el ".join(x for x in ("WhatsApp" if wa else "", "mail" if out.get("email") else "") if x), lead["name"]))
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
    """Las mejores que todavía no se buscaron, primero las que no tienen ni celular. Cada empresa se busca una sola vez."""
    hechas = ya_buscadas()
    rows = store.select("pr_leads", [("tipo", "eq", "cliente"), ("score", "gte", int(s["envio"]["score_minimo"])), ("status", "eq", "analizado"),
                                     ("do_not_contact", "eq", False)], order="score", desc=True, limit=1000, cols="id,name,email,phone,whatsapp,website,source,agenda")
    return [r["id"] for r in sorted((r for r in rows if falta(r, hechas)), key=lambda r: bool(telefono.whatsapp(r.get("phone"), r.get("whatsapp"))))][:n]


def disponible():
    return sources.web_available() and not cerebro.reciente("web_caido", hours=24)


def alcanza_para():
    """Cuántas empresas más se pueden buscar solas hoy: cada una gasta hasta dos búsquedas."""
    return max(0, -(-(sources.web_cupo(80, "c") - sources.web_uso()["c"]) // 2))
