"""De dónde salen las empresas:
  - Google Maps (Places API oficial, necesita GOOGLE_MAPS_API_KEY)
  - OpenStreetMap (gratis, sin clave)
  - Archivos CSV/Excel importados (Claves, BDAR, Index, Nuevos Negocios, cámaras...)
"""
import math
import re
import threading
import time
import urllib.parse
import unicodedata
from datetime import datetime, timedelta, timezone

from . import http, store, telefono
from .config import BRAVE_SEARCH_API_KEY, GOOGLE_MAPS_API_KEY, GOOGLE_TOPE_MES, SERPER_API_KEY

PROVINCIAS = ["Buenos Aires", "Ciudad Autónoma de Buenos Aires", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes",
              "Entre Ríos", "Formosa", "Jujuy", "La Pampa", "La Rioja", "Mendoza", "Misiones", "Neuquén", "Río Negro",
              "Salta", "San Juan", "San Luis", "Santa Cruz", "Santa Fe", "Santiago del Estero", "Tierra del Fuego", "Tucumán"]
# Google devuelve 10 negocios por consulta: preguntando ciudad por ciudad aparecen los que en la provincia entera quedan tapados.
CIUDADES = {k: v.split(", ") for k, v in {
    "Buenos Aires": "La Matanza, Mar del Plata, La Plata, Bahía Blanca, Quilmes, Lanús, Morón, San Martín, Tandil, Pilar, Lomas de Zamora, Avellaneda, San Justo, Junín, Pergamino, Olavarría, "
                    "Luján, Campana, Moreno, Merlo, Tigre, Berazategui, Florencio Varela, Ezeiza, Necochea, Azul, Chivilcoy, Mercedes, San Nicolás, Tres Arroyos",
    "Ciudad Autónoma de Buenos Aires": "Mataderos, Liniers, Barracas, Villa Lugano, Flores, Palermo, Parque Patricios, Villa Crespo, Balvanera, Pompeya, Belgrano, Villa Devoto",
    "Córdoba": "Córdoba capital, Río Cuarto, Villa María, San Francisco, Colonia Caroya, Jesús María, Oncativo, Río Tercero, Villa Carlos Paz, Bell Ville, Marcos Juárez, Alta Gracia",
    "Santa Fe": "Rosario, Santa Fe capital, Rafaela, Venado Tuerto, Reconquista, Villa Gobernador Gálvez, Santo Tomé, Casilda, Esperanza, San Lorenzo, Cañada de Gómez, Sunchales",
    "Entre Ríos": "Paraná, Concordia, Gualeguaychú, Concepción del Uruguay, Gualeguay, Villaguay, Chajarí, Crespo", "Mendoza": "Mendoza capital, San Rafael, Godoy Cruz, Guaymallén, Maipú, Luján de Cuyo, San Martín, Tunuyán",
    "Tucumán": "San Miguel de Tucumán, Yerba Buena, Concepción, Tafí Viejo, Banda del Río Salí", "Salta": "Salta capital, Orán, Tartagal, Metán, Cafayate", "Jujuy": "San Salvador de Jujuy, Palpalá, San Pedro de Jujuy, Perico",
    "Catamarca": "San Fernando del Valle de Catamarca, Andalgalá, Tinogasta", "La Rioja": "La Rioja capital, Chilecito, Aimogasta", "San Juan": "San Juan capital, Rawson, Pocito, Caucete",
    "San Luis": "San Luis capital, Villa Mercedes, Merlo", "Chaco": "Resistencia, Presidencia Roque Sáenz Peña, Villa Ángela, Charata", "Corrientes": "Corrientes capital, Goya, Paso de los Libres, Mercedes, Curuzú Cuatiá",
    "Misiones": "Posadas, Oberá, Eldorado, Puerto Iguazú, Apóstoles", "Formosa": "Formosa capital, Clorinda", "Santiago del Estero": "Santiago del Estero capital, La Banda, Termas de Río Hondo, Añatuya",
    "La Pampa": "Santa Rosa, General Pico, General Acha", "Neuquén": "Neuquén capital, Cutral Có, Zapala, San Martín de los Andes, Centenario", "Río Negro": "Bariloche, General Roca, Cipolletti, Viedma, Villa Regina",
    "Chubut": "Comodoro Rivadavia, Trelew, Puerto Madryn, Esquel, Rawson", "Santa Cruz": "Río Gallegos, Caleta Olivia, El Calafate, Pico Truncado", "Tierra del Fuego": "Ushuaia, Río Grande"}.items()}


# =========================================================================== Google Maps
PLACES_URL = "https://places.googleapis.com/v1/places:searchText"
PLACES_FIELDS = ",".join([
    "places.id", "places.displayName", "places.formattedAddress", "places.addressComponents",
    "places.nationalPhoneNumber", "places.internationalPhoneNumber", "places.websiteUri", "places.googleMapsUri",
    "places.types", "places.primaryTypeDisplayName", "places.rating", "places.userRatingCount",
    "places.businessStatus", "places.photos", "nextPageToken"])


def _component(place, kind):
    for c in place.get("addressComponents") or []:
        if kind in (c.get("types") or []):
            return c.get("longText") or ""
    return ""


_CUPO = threading.Lock()


class SinCupo(RuntimeError):
    pass


def google_uso():
    """Pedidos de este mes. Google cuenta los meses con la hora de California."""
    mes = (datetime.now(timezone.utc) - timedelta(hours=8)).strftime("%Y-%m")
    uso = store.get_kv("google_uso") or {}
    return uso if uso.get("mes") == mes else {"mes": mes, "busquedas": 0, "fotos": 0}


def _google_cupo(tipo):
    """Anota el pedido ANTES de hacerlo y corta al llegar al tope: así nunca se pasa del límite gratis."""
    with _CUPO:
        uso = google_uso()
        if uso[tipo] >= GOOGLE_TOPE_MES:
            raise SinCupo("Google Maps llegó al tope gratis de este mes (%s). Vuelve solo el mes que viene." % GOOGLE_TOPE_MES)
        uso[tipo] += 1
        store.set_kv("google_uso", uso)


def google_photo(ref, width=480):
    """Convierte la referencia de foto de Places en una URL pública (sin exponer la clave)."""
    if not (ref and GOOGLE_MAPS_API_KEY):
        return ""
    try:
        _google_cupo("fotos")
    except SinCupo:
        return ""
    r = http.get("https://places.googleapis.com/v1/%s/media?maxWidthPx=%d&skipHttpRedirect=true&key=%s" % (ref, width, GOOGLE_MAPS_API_KEY), timeout=15)
    return (r.json() or {}).get("photoUri", "") if r.status == 200 else ""


def google(query, zone, max_results=40):
    if not GOOGLE_MAPS_API_KEY:
        raise RuntimeError("Falta GOOGLE_MAPS_API_KEY (Ajustes → Fuentes explica cómo sacarla).")
    where = "Argentina" if not zone or zone.lower() == "argentina" else zone + ", Argentina"
    body = {"textQuery": "%s en %s" % (query, where), "languageCode": "es", "regionCode": "AR", "pageSize": 20}
    headers = {"X-Goog-Api-Key": GOOGLE_MAPS_API_KEY, "X-Goog-FieldMask": PLACES_FIELDS}
    out = []
    while len(out) < max_results:
        try:
            _google_cupo("busquedas")
        except SinCupo:
            if out:
                break
            raise
        r = http.post(PLACES_URL, json_body=body, headers=headers, timeout=30)
        if r.status != 200:
            raise RuntimeError("Google Maps %s: %s" % (r.status, r.text[:200]))
        data = r.json()
        for p in data.get("places") or []:
            if p.get("businessStatus") == "CLOSED_PERMANENTLY":
                continue
            out.append({
                "name": (p.get("displayName") or {}).get("text", ""),
                "source": "Google Maps", "source_ref": p.get("id"),
                "address": p.get("formattedAddress", ""),
                "city": _component(p, "locality") or _component(p, "administrative_area_level_2"),
                "province": _component(p, "administrative_area_level_1"),
                "phone": p.get("internationalPhoneNumber") or p.get("nationalPhoneNumber") or "",
                "website": p.get("websiteUri", ""), "maps_url": p.get("googleMapsUri", ""),
                "rating": p.get("rating"), "reviews": p.get("userRatingCount"),
                "types": (p.get("primaryTypeDisplayName") or {}).get("text") or ", ".join((p.get("types") or [])[:3]),
                "rubro_fuente": query,
                "foto_ref": ((p.get("photos") or [{}])[0] or {}).get("name", ""),
            })
        token = data.get("nextPageToken")
        if not token:
            break
        body = dict(body, pageToken=token)
        time.sleep(1.2)
    return out[:max_results]


# =========================================================================== OpenStreetMap
OVERPASS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://overpass-api.de/api/interpreter"]
OSM_HEADERS = {"User-Agent": "prospector-ar/1.0 (+https://www.ebtools.com.ar)", "Accept": "application/json,*/*"}
ISO_PROV = {"buenos aires": "B", "ciudad autonoma de buenos aires": "C", "caba": "C", "capital federal": "C", "catamarca": "K",
            "chaco": "H", "chubut": "U", "cordoba": "X", "corrientes": "W", "entre rios": "E", "formosa": "P", "jujuy": "Y",
            "la pampa": "L", "la rioja": "F", "mendoza": "M", "misiones": "N", "neuquen": "Q", "rio negro": "R", "salta": "A",
            "san juan": "J", "san luis": "D", "santa cruz": "Z", "santa fe": "S", "santiago del estero": "G",
            "tierra del fuego": "V", "tucuman": "T"}


def _strip(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().strip()


PHOTON = "https://photon.komoot.io/api/"
NOMINATIM = "https://nominatim.openstreetmap.org"
_BBOX = {"argentina": "-73.6,-55.1,-53.6,-21.7"}
_SKIP_KEYS = {"place", "highway", "boundary", "landuse", "natural", "railway", "route", "waterway", "building"}


def _bbox(zone):
    """Rectángulo de la provincia (oeste,sur,este,norte), pedido una vez a Nominatim y guardado."""
    z = _strip(zone or "") or "argentina"
    if z in _BBOX:
        return _BBOX[z]
    from . import store
    cached = store.get_kv("bbox:" + z)
    if cached:
        _BBOX[z] = cached
        return cached
    code = ISO_PROV.get(z)
    name = {"C": "Ciudad Autónoma de Buenos Aires", "B": "Provincia de Buenos Aires"}.get(code) or ("Provincia de " + zone if code else zone)
    r = http.get(NOMINATIM + "/search?" + urllib.parse.urlencode({"q": name + ", Argentina", "format": "jsonv2", "limit": 1}),
                 headers=OSM_HEADERS, timeout=10)
    d = r.json() if r.status == 200 else []
    if not d:
        raise RuntimeError("No encontré la zona %s en el mapa" % zone)
    s_, n_, w_, e_ = d[0]["boundingbox"]
    _BBOX[z] = "%s,%s,%s,%s" % (w_, s_, e_, n_)
    store.set_kv("bbox:" + z, _BBOX[z])
    return _BBOX[z]


def _photon(keywords, zone, max_results):
    """Busca comercios por palabra en OpenStreetMap (Photon) y completa teléfono/web/mail con Nominatim."""
    bbox = _bbox(zone)
    hits = {}
    for kw in [k for k in keywords if k.strip()][:4]:
        r = http.get(PHOTON + "?" + urllib.parse.urlencode({"q": kw, "limit": 50, "bbox": bbox}), headers=OSM_HEADERS, timeout=12)
        if r.status != 200:
            continue
        for f in r.json().get("features", []):
            pr = f.get("properties") or {}
            generic = _strip(pr.get("name") or "") in {_strip(k) for k in keywords}  # "Mayorista" a secas: no es un nombre
            if pr.get("name") and not generic and pr.get("countrycode", "AR") == "AR" and pr.get("osm_key") not in _SKIP_KEYS:
                hits.setdefault("%s%s" % (pr["osm_type"], pr["osm_id"]), f)
    hits = dict(list(hits.items())[:max_results])
    if not hits:
        return []
    details = {}
    ids = list(hits)
    for i in range(0, len(ids), 50):
        try:
            r = http.get(NOMINATIM + "/lookup?" + urllib.parse.urlencode({"osm_ids": ",".join(ids[i:i + 50]), "format": "jsonv2",
                                                                           "extratags": 1, "addressdetails": 1}),
                         headers=OSM_HEADERS, timeout=15)
            for d in (r.json() if r.status == 200 else []):
                details["%s%s" % (d.get("osm_type", "")[:1].upper(), d.get("osm_id"))] = d
        except Exception:
            pass  # sin detalles igual sirven nombre y ubicación
    out = []
    zs = _strip(zone or "")
    for key, f in hits.items():
        pr, d = f["properties"], details.get(key) or {}
        t, a = d.get("extratags") or {}, d.get("address") or {}
        state = _strip(a.get("state") or pr.get("state") or "")
        if zs and zs != "argentina" and state and zs not in state and state not in zs:
            continue  # el rectángulo de la provincia toma pedazos de las vecinas
        lon, lat = (f.get("geometry") or {}).get("coordinates") or [None, None]
        out.append({
            "name": pr["name"], "source": "OpenStreetMap",
            "source_ref": "%s/%s" % ({"N": "node", "W": "way", "R": "relation"}.get(pr["osm_type"], pr["osm_type"]), pr["osm_id"]),
            "address": " ".join(x for x in (a.get("road") or pr.get("street"), a.get("house_number") or pr.get("housenumber")) if x),
            "city": a.get("city") or a.get("town") or a.get("village") or pr.get("city") or "",
            "province": a.get("state") or pr.get("state") or "",
            "phone": t.get("contact:phone") or t.get("phone") or t.get("contact:mobile") or "", "whatsapp": _osm_wa(t),
            "email": (t.get("contact:email") or t.get("email") or "").lower(),
            "website": t.get("contact:website") or t.get("website") or "",
            "maps_url": "https://www.google.com/maps/search/?api=1&query=%s,%s" % (lat, lon) if lat else "",
            "types": pr.get("osm_value") or "", "rubro_fuente": ", ".join(keywords[:3]),
        })
    return out


def osm(keywords, zone, max_results=120):
    """OpenStreetMap: primero Photon (rápido); si no responde, Overpass (sus servidores públicos suelen estar saturados)."""
    try:
        found = _photon(keywords, zone, max_results)
        if found:
            return found
    except Exception:
        pass
    return _overpass(keywords, zone, max_results)


def _overpass(keywords, zone, max_results=120):
    words = [re.escape(_strip(k)) for k in keywords if _strip(k)]
    rx = "|".join(words) or "mayorista"
    z = _strip(zone or "")
    if not z or z == "argentina":
        area = 'area["ISO3166-1"="AR"][admin_level=2]->.z;'
    elif z in ISO_PROV:
        area = 'area["ISO3166-2"="AR-%s"]->.z;' % ISO_PROV[z]
    else:
        area = 'area["boundary"="administrative"]["name"="%s"]->.z;' % (zone or "").replace('"', "")
    # Filtrar primero por tipo de comercio (usa el índice de Overpass) y después por nombre: mucho más rápido.
    # Mayoristas/distribuidores: además de buscar por nombre, traer los comercios marcados como venta mayorista.
    extra = 'nwr["shop"="wholesale"](area.z);' if re.search(r"mayor|distrib|wholesale", rx) else ""
    q = ('[out:json][timeout:25];%s(nwr["shop"]["name"~"%s",i](area.z);nwr["craft"]["name"~"%s",i](area.z);%s);out center tags %d;'
         % (area, rx, rx, extra, max_results))
    last, t0 = "", time.time()
    for ep in OVERPASS:
        left = 32 - (time.time() - t0)
        if left < 5:
            break
        try:
            r = http.post(ep, form={"data": q}, headers=OSM_HEADERS, timeout=min(22, left))
        except Exception as e:
            last = str(e)
            continue
        if r.status == 200 and r.body[:1] == b"{":
            return [_osm_lead(e, keywords) for e in r.json().get("elements", []) if (e.get("tags") or {}).get("name")]
        last = "%s %s" % (r.status, r.text[:80])
    raise RuntimeError("OpenStreetMap no respondió (%s)" % last)


def _osm_wa(t):
    """El WhatsApp que cargaron en el mapa o, si no, el celular (el teléfono principal suele ser el fijo)."""
    return t.get("contact:whatsapp") or t.get("whatsapp") or telefono.whatsapp(t.get("contact:mobile") or t.get("mobile"))


def _osm_lead(e, keywords):
    t = e.get("tags") or {}
    lat = e.get("lat") or (e.get("center") or {}).get("lat")
    lon = e.get("lon") or (e.get("center") or {}).get("lon")
    return {
        "name": t.get("name"), "source": "OpenStreetMap", "source_ref": "%s/%s" % (e.get("type"), e.get("id")),
        "address": " ".join(x for x in (t.get("addr:street"), t.get("addr:housenumber")) if x),
        "city": t.get("addr:city", ""), "province": t.get("addr:province") or t.get("addr:state", ""),
        "phone": t.get("contact:phone") or t.get("phone", ""), "whatsapp": _osm_wa(t),
        "email": (t.get("contact:email") or t.get("email") or "").lower(),
        "website": t.get("contact:website") or t.get("website", ""),
        "maps_url": "https://www.google.com/maps/search/?api=1&query=%s,%s" % (lat, lon) if lat else "",
        "types": t.get("shop") or t.get("craft") or t.get("industrial") or t.get("office") or "",
        "rubro_fuente": ", ".join(keywords[:3]),
    }


# =========================================================================== Importar archivos
SYNONYMS = {
    "name": ["razon social", "razonsocial", "empresa", "nombre", "nombre fantasia", "denominacion", "compania", "cliente", "name", "company",
             "establecimiento", "nombre establecimiento", "titular", "firma", "nombre comercial"],
    "email": ["email", "e mail", "mail", "correo", "correo electronico"],
    "phone": ["telefono", "tel", "telefonos", "celular", "phone", "movil", "whatsapp"],
    "website": ["web", "sitio", "sitio web", "pagina", "pagina web", "website", "url", "www"],
    "address": ["direccion", "domicilio", "calle", "address"],
    "city": ["localidad", "ciudad", "partido", "city", "municipio"],
    "province": ["provincia", "prov", "estado", "region", "province"],
    "rubro_fuente": ["rubro", "actividad", "sector", "categoria", "industria", "ciiu", "clae", "descripcion actividad"],
    "cuit": ["cuit", "cuil", "nro cuit", "tax id"],
}


def _norm(s):
    return re.sub(r"[^a-z0-9 ]+", " ", _strip(str(s or ""))).strip()


def map_columns(headers):
    mapping, normed = {}, [_norm(h) for h in headers]
    for field, syns in SYNONYMS.items():
        for i, h in enumerate(normed):
            if field != "cuit" and re.search(r"\b(id|codigo|cod|nro|numero|tipo)\b", h):
                continue  # columnas de códigos, no de datos
            if (h in syns or any(h.startswith(s + " ") or h == s for s in syns)) and i not in mapping.values():
                mapping[field] = i
                break
    return mapping


def parse_table(table, source_label):
    """table = lista de filas (lista de strings), la arma el navegador desde CSV/Excel."""
    table = [[str(c or "").strip() for c in r] for r in table if any(str(c or "").strip() for c in r)]
    if not table:
        return [], {}
    head = 0
    for i, r in enumerate(table[:10]):
        if len(map_columns(r)) >= 2:
            head = i
            break
    headers = table[head]
    mapping = map_columns(headers)
    mapping.setdefault("name", 0)
    leads = []
    for r in table[head + 1:]:
        def g(f):
            i = mapping.get(f)
            v = r[i] if i is not None and i < len(r) else ""
            return "" if re.match(r"^\W*(sin dato|s/d|n/?a|null|none|-)\W*$", v, re.I) else v
        if not g("name"):
            continue
        email = re.split(r"[;,\s/]+", g("email").lower())[0] if g("email") else ""
        leads.append({"name": g("name"), "source": source_label or "Importado", "email": email if "@" in email else "",
                      "phone": g("phone"), "website": g("website"), "address": g("address"), "city": g("city"),
                      "province": g("province"), "rubro_fuente": g("rubro_fuente"), "cuit": g("cuit")})
    return leads, {f: headers[i] for f, i in mapping.items() if i < len(headers)}


# =========================================================================== Búsqueda web
def web_available():
    return bool(BRAVE_SEARCH_API_KEY or SERPER_API_KEY)


def web_uso():
    dia = store.local_now().strftime("%Y-%m-%d")
    uso = store.get_kv("web_uso") or {}
    hoy = uso.get("dia") == dia
    return {"dia": dia, **{k: uso.get(k, 0) if hoy else 0 for k in "ncf"}, "total": uso.get("total", 0)}


def _contar(n, para):
    """Lo gastado hoy, según para qué: n = empresas nuevas; c = el mail de una empresa; f = filtros, antes de escribirle. total: lo gastado del cupo gratis."""
    with _CUPO:
        uso = web_uso()
        store.set_kv("web_uso", dict(uso, **{para: uso[para] + n, "total": uso["total"] + n}))


CUPO_GRATIS = 2500  # lo que regala Serper, una sola vez y sin tarjeta: al terminarse deja de buscar, no cobra
RESERVA = 300       # no se gastan en buscar: quedan para los filtros, que miran a cada empresa antes de escribirle
DIAS_CUPO = 45      # por día se gasta una parte de lo que queda por encima de la reserva: cada vez menos, y nunca la toca
PARTE = {"n": .75, "c": .25}  # encontrar empresas nuevas rinde mucho más que buscar de a una el mail que falta


def web_quedan():
    """Búsquedas gratis que quedan (se pregunta una vez por hora; si no contesta, sale de lo gastado)."""
    v = store.get_kv("web_saldo") or {}
    if v.get("at") and store.parse_iso(v["at"]) > store.parse_iso(store.ago_iso(minutes=60)):
        return v["n"]
    n = max(0, CUPO_GRATIS - web_uso()["total"])
    if SERPER_API_KEY:
        try:
            n = int(http.get("https://google.serper.dev/account", headers={"X-API-KEY": SERPER_API_KEY}, timeout=6).json()["balance"])
        except Exception:
            pass
    store.set_kv("web_saldo", {"n": n, "at": store.now_iso()})
    return n


def web_cupo(tope, para):
    """Cuánto se puede gastar hoy en buscar empresas (n) o contactos (c). Los filtros no tienen tope: son los que cuidan a quién se le escribe."""
    return min(tope, math.ceil(max(0, web_quedan() - RESERVA) / DIAS_CUPO * PARTE[para])) if SERPER_API_KEY else tope


def _serper(path, body, para):
    r = http.post("https://google.serper.dev/" + path, json_body=dict(body, gl="ar", hl="es"), headers={"X-API-KEY": SERPER_API_KEY}, timeout=25)
    if r.status != 200:
        _web_fallo(r.status, r.text)
    d = r.json()
    if int(d.get("credits") or 1) > 1:  # más de 10 resultados cuesta doble
        _contar(int(d["credits"]) - 1, para)
    return d


def lugares(query):
    """Fichas de Google Maps a través de Serper: teléfono, dirección y web. Sale del mismo cupo gratis, sin usar la API de Google."""
    if not SERPER_API_KEY:
        return []
    _contar(1, "c")
    return [{"title": x.get("title") or "", "address": x.get("address") or "", "phone": x.get("phoneNumber") or "", "website": x.get("website") or ""}
            for x in _serper("places", {"q": query}, "c").get("places") or []]


NO_CLIENTE = re.compile(r"escuela|colegio|universidad|instituto|municip|gobierno|hospital|cl[ií]nica|iglesia|museo|parque|plaza|parada|cajero|banco|hotel|hostal|inmobiliaria|abogad|sindicato|asociaci[oó]n|"
                        r"farmacia|peluquer|gimnasio|estacionamiento", re.I)


def _nombre_ficha(t):
    """"COMERCIAL COLON | FERRETERÍA INDUSTRIAL" -> "Comercial Colon": va en el saludo del mail."""
    t = re.split(r"\s*[|•·]\s*|\s+[/–—-]\s+", t.strip())[0].strip() or t.strip()
    if t.isupper() and len(t) > 5:
        t = " ".join(w.lower() if w in ("DE", "DEL", "LA", "LAS", "LOS", "EL", "Y", "E") and i else w if re.fullmatch(r"(S\.?R\.?L|S\.?A\.?S?|[B-DF-HJ-NP-TV-Z]{2,4})\.?", w) else w.capitalize() for i, w in enumerate(t.split()))
    return t[:90]


def _provincia(partes, tel, zona):
    """La que dice la dirección; si no la nombra, la de la característica del teléfono; si no, la que se buscó."""
    for x in reversed(partes):
        x = _norm(x)
        if "autonoma" in x or x == "caba":
            return "Ciudad Autónoma de Buenos Aires"
        hit = [p for p in PROVINCIAS if x == _norm(p) or x.endswith(" provincia de " + _norm(p)) or x == "provincia de " + _norm(p)]
        if hit:
            return hit[0]
    from . import contactos, leads as L
    por_tel = [p for p in PROVINCIAS if L.slugify(p) in contactos._provincias_de(tel)]
    if len(por_tel) == 1 and zona != "Ciudad Autónoma de Buenos Aires":
        return por_tel[0]
    return zona if zona in PROVINCIAS else None


def _ficha(x, query, zona, ciudad):
    """Una ficha de Google Maps como empresa, o None si no puede ser cliente."""
    dire, tel, link = x.get("address") or "", x.get("phoneNumber") or "", re.sub(r"[?#].*", "", x.get("website") or "")
    if not x.get("title") or NO_CLIENTE.search(x.get("category") or ""):
        return None
    partes = [p.strip() for p in dire.split(",")][1:]
    prov = _provincia([re.sub(r"^[A-Z]?\d{4}[A-Z]{0,3}\s+", "", p) for p in partes], tel, zona)
    # "S2000 Rosario, Santa Fe" o "San Juan 455, Rosario": la ciudad es lo último que no es la provincia ni el país
    loc = next((p for p in (re.sub(r"^[A-Z]?\d{4}[A-Z]{0,3}\s+", "", p) for p in reversed(partes)) if p and not re.search(r"\d", p) and _norm(p) != "argentina" and _norm(p).replace("provincia de ", "") not in map(_norm, PROVINCIAS)), "")
    if prov == "Ciudad Autónoma de Buenos Aires":
        loc = "CABA"
    elif not loc and prov == zona:
        loc = re.sub(r" capital$", "", ciudad)
    lead = {"name": _nombre_ficha(x["title"]), "source": "Google Maps", "source_ref": str(x.get("cid") or x.get("placeId") or "") or None, "address": dire,
            "city": loc, "province": prov, "phone": tel, "rating": x.get("rating"),
            "reviews": x.get("ratingCount"), "types": x.get("category") or "", "rubro_fuente": query,
            "maps_url": "https://www.google.com/maps?cid=%s" % x["cid"] if x.get("cid") else ""}
    if re.search(r"//(wa\.me|wa\.link|walink\.|api\.whatsapp)", link):
        lead["whatsapp"] = x["website"]
    elif "instagram.com/" in link:
        lead["instagram"] = link
    elif "facebook.com" not in link:
        lead["website"] = link
    from . import leads as L
    return None if L.de_afuera(lead) or (lead.get("website") and L.es_de(L.domain_of(link), L.NO_EMPRESA)) else lead


def fichas(query, zona, ciudad="", pagina=1, max_results=10):
    """Negocios de verdad desde las fichas de Google Maps, a través de Serper: teléfono, web, rubro y dirección. 10 por consulta, del cupo gratis."""
    donde = ", ".join(x for x in (ciudad, zona if zona and zona.lower() != "argentina" else "Argentina") if x)
    out = []
    for n in range(pagina, pagina + max(1, -(-max_results // 10))):
        _contar(1, "n")
        ps = _serper("places", {"q": "%s en %s" % (query, donde), "page": n}, "n").get("places") or []
        out += [f for f in (_ficha(x, query, zona, ciudad) for x in ps) if f]
        if len(ps) < 10:
            break
    return out[:max_results]


def _web_fallo(status, text):
    if status in (402, 403) or re.search(r"credit|quota|limit", text, re.I):
        store.set_kv("web_caido", store.now_iso())
        raise SinCupo("Se acabaron las búsquedas web gratis (%s)." % status)
    raise RuntimeError("Búsqueda web %s: %s" % (status, text[:150]))


def web(query, zone, max_results=20, para="n", crudo=False, pagina=1):
    """Busca en la web y devuelve resultados crudos (título, url, texto). Brave o Serper (Google). En Serper, más de 10 resultados cuesta doble."""
    q = query if crudo else "%s %s" % (query, zone if zone and zone.lower() != "argentina" else "Argentina")
    out = []
    _contar(1, para)
    if SERPER_API_KEY:
        out = [{"title": x.get("title", ""), "url": x.get("link", ""), "snippet": x.get("snippet", "")}
               for x in _serper("search", dict({"q": q, "num": min(max_results, 20)}, **({"page": pagina} if pagina > 1 else {})), para).get("organic", [])]
    elif BRAVE_SEARCH_API_KEY:
        r = http.get("https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode(
            {"q": q, "country": "AR", "search_lang": "es", "count": min(max_results, 20)}),
            headers={"X-Subscription-Token": BRAVE_SEARCH_API_KEY, "Accept": "application/json"}, timeout=25)
        if r.status != 200:
            _web_fallo(r.status, r.text)
        out = [{"title": x.get("title", ""), "url": x.get("url", ""), "snippet": re.sub(r"<[^>]+>", "", x.get("description", ""))}
               for x in (r.json().get("web") or {}).get("results", [])]
    else:
        raise RuntimeError("Falta BRAVE_SEARCH_API_KEY o SERPER_API_KEY para la búsqueda web.")
    return out[:max_results]


DIRECTORY_HINT = re.compile(r"socios|asociados|directorio|listado|gu[ií]a de|empresas (adheridas|asociadas)|proveedores de|c[aá]mara", re.I)


def web_to_leads(results, query):
    """Separa resultados: empresas (van directo) y directorios/listados (se leen con IA después)."""
    from . import leads as L
    companies, directories = [], []
    for x in results:
        url, title = x["url"], x["title"]
        host = L.domain_of(url)
        if not host:
            continue
        if L.es_de(host, L.NO_EMPRESA) or L.de_afuera({"website": host}):
            continue
        if re.search(r"\.(gob|gov|edu|mil|int|ai)(\.|$)", host):  # organismos y universidades
            continue
        if DIRECTORY_HINT.search(title + " " + x["snippet"]) or L.es_de(host, L.DIRECTORY_HOSTS):
            directories.append(url)
            continue
        if re.search(r"\.org(\.|$)", host):  # una cámara sirve si lista a sus socios; ella no compra
            continue
        companies.append({"name": L.nombre_de_titulo(title, host), "source": "Web", "website": "https://" + host, "rubro_fuente": query,
                          "types": x["snippet"][:120]})
    return companies, directories[:3]


# =========================================================================== Datos abiertos
CKAN = "https://datos.gob.ar/api/3/action/package_search"


def datos_abiertos(keyword, max_rows=300, zone=None, budget_s=30):
    """Busca datasets públicos (datos.gob.ar) que sean listados de empresas/establecimientos y los importa.
    Corta a los budget_s segundos (Vercel corta la función a los 60) y, si hay zona, deja solo esa provincia."""
    t0 = time.time()
    zs = [_strip(z) for z in (zone if isinstance(zone, list) else [zone]) if z]
    zs = [] if "argentina" in zs else zs
    r = http.get(CKAN + "?" + urllib.parse.urlencode({"q": keyword, "rows": 6}), timeout=12)
    if r.status != 200:
        raise RuntimeError("datos.gob.ar %s" % r.status)
    kw = _strip(keyword)
    found = []
    for pkg in r.json()["result"]["results"]:
        title_match = kw[:5] in _strip(pkg.get("title", "") + " " + pkg.get("notes", ""))
        for res in pkg.get("resources") or []:
            if (res.get("format") or "").upper() != "CSV" or not res.get("url"):
                continue
            left = budget_s - (time.time() - t0)
            if left < 4:
                return found[:max_rows]
            try:
                f = http.visitar(res["url"], timeout=min(15, left), max_bytes=4_000_000)
            except Exception:
                continue
            if f.status != 200:
                continue
            text = f.body.decode("utf-8", "ignore") if b"\xc3" in f.body[:20000] else f.body.decode("latin-1", "ignore")
            first = text.split("\n", 1)[0]
            delim = max([",", ";", "\t", "|"], key=first.count)
            import csv as _csv
            rows = list(_csv.reader(text.splitlines()[:20000], delimiter=delim))
            if not rows:
                continue
            mapping = map_columns(rows[0])
            if "name" not in mapping or not ({"city", "province", "address"} & set(mapping)):
                continue  # no es un listado de empresas
            leads_, _ = parse_table(rows, "datos.gob.ar")
            if not title_match:
                leads_ = [l for l in leads_ if kw[:5] in _strip(" ".join(str(v) for v in l.values()))]
            if zs:
                leads_ = [l for l in leads_ if any(z in _strip("%s %s" % (l.get("province", ""), l.get("city", ""))) for z in zs)]
            for l in leads_[:max_rows]:
                l["rubro_fuente"] = (l.get("rubro_fuente") or pkg.get("title", ""))[:120]
            found += leads_[:max_rows]
            break  # un recurso por dataset alcanza
        if len(found) >= max_rows:
            break
    return found[:max_rows]


# =========================================================================== Páginas de directorios / cámaras
def from_page(url):
    """Lee una página pública (socios de una cámara, directorio, listado) y la IA extrae las empresas."""
    from . import ai, leads as L
    http.comprobar(url)
    if not http.allowed(url):
        raise RuntimeError("La página no permite lectura automática (robots.txt).")
    r = http.visitar(url, headers=L.UA, timeout=20, max_bytes=1_500_000)
    if r.status >= 400:
        raise RuntimeError("La página respondió %s" % r.status)
    page = r.text
    links = " ".join(sorted({h for h in L.HREF_RE.findall(page) if h.startswith("http") and L.domain_of(h) and L.domain_of(h) != L.domain_of(url)})[:150])
    text = L._text(page)[:9000]
    out = ai.extract_companies(text, links, url)
    for c in out:
        c["source"] = "Directorio: " + (L.domain_of(url) or url)[:40]
    return out
