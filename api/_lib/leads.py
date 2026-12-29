"""Empresas (leads): alta sin duplicados y enriquecimiento leyendo su web pública."""
from concurrent.futures import ThreadPoolExecutor
import html as htmllib
import re
import unicodedata
import urllib.parse

from . import ajeno, http, store, telefono

FIELDS = ("name", "source", "source_ref", "search_id", "address", "city", "province", "phone", "email", "emails",
          "whatsapp", "instagram", "website", "maps_url", "rating", "reviews", "types", "rubro_fuente", "cuit", "foto_ref")
DIRECTORY_HOSTS = ("paginasamarillas.", "guiaindustrial", "cylex", "infoisinfo", "dateas.", "empresite", "guialocal", "argentina.gob.ar",
                   "cronista.", "lanacion.", "clarin.", "infobae.", "argentino.com.ar", "scribd.", "yumpu.", "boletinoficial", "youtube.", "wikipedia.", "tiktok.", "twitter.", "x.com")
SOCIAL = ("facebook.", "instagram.", "linktr.ee", "wa.me", "wa.link", "walink.", "bit.ly", "tinyurl.", "beacons.ai", "linkin.bio", "acortar.", "whatsapp.", "mercadolibre.", "google.", "business.site", "linkedin.")


# Sitios que aparecen al buscar pero no son la web de una empresa que pueda comprar
NO_EMPRESA = ("tripadvisor.", "evisos.", "studocu.", "viapais.", "moodyslocal.", "buscador", "direccionario.", "revenuebase.", "restaurantguru.", "pedidosya.", "rappi.",
              "computrabajo.", "zonajobs.", "bumeran.", "indeed.", "jooble.", "issuu.", "prezi.", "slideshare.", "academia.edu", "researchgate.", "scielo.", "booking.", "foursquare.",
              "yelp.", "waze.", "mapcarta.", "cybo.", "wanderlog.", "perfil.", "pagina12.", "lavoz.", "losandes.", "infocampo.", "agrofy", "olx.", "trovit.", "mitula.", "nosis.",
              "cuitonline.", "amazon.", "alibaba.", "aliexpress.", "pinterest.", "reddit.", "medium.", "blogspot.", "wordpress.com", "change.org", "infocasas.", "zonaprop.", "argenprop.")
AFUERA = set("es cl mx pe uy br py bo ec ve cr pa gt do hn sv ni cu pr us uk ca it fr de pt nl be ch at se no dk pl ro ru cn jp in au nz za eu".split())


def es_de(host, lista):
    """¿El dominio es de uno de esos sitios? Compara desde el comienzo de un tramo: "x.com" es Twitter, "aceroinox.com.ar" no."""
    return any(re.search(r"(?:^|\.)" + re.escape(h), host or "") for h in lista)


def de_afuera(lead):
    """Web, mail o teléfono de otro país: no se le escribe."""
    hosts = [domain_of(lead.get("website") or ""), (lead.get("email") or "").rpartition("@")[2].lower()]
    hosts = [h for h in hosts if not re.match(r"(hotmail|yahoo|outlook|live|gmail|msn|icloud)\.", h)]  # un hotmail.es puede ser de cualquiera
    tel = re.sub(r"[^\d+]", "", lead.get("phone") or "")
    return any(h.rpartition(".")[2] in AFUERA or h.endswith(".com.co") for h in hosts if h) or (tel.startswith("+") and not tel.startswith("+54"))


def slugify(text, maxlen=40):
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:maxlen].strip("-") or "empresa"


def domain_of(url):
    if not url:
        return ""
    if "://" not in url:
        url = "http://" + url
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    return "" if es_de(host, SOCIAL) else host


def dedupe_key(lead):
    d = domain_of(lead.get("website", ""))
    if d:
        return "web:" + d
    if lead.get("email"):
        return "mail:" + lead["email"].lower()
    tel = re.sub(r"\D", "", lead.get("phone") or "")
    if lead.get("source") == "Celular" and len(tel) >= 8:
        return "tel:" + tel[-10:]  # en un celu hay varios "Juan": los distingue el número, no el nombre
    return "name:%s|%s" % (slugify(lead.get("name", "")), slugify(lead.get("city", "") or lead.get("province", "") or "ar"))


def token(lead):
    """Lo que viaja en los links del mail (?m=...). Termina en el id para cruzar estadísticas."""
    return "%s-%s" % (slugify(lead["name"], 32), lead["id"])


def lead_id_from_token(tok):
    m = re.search(r"-(\d+)$", tok or "")
    return int(m.group(1)) if m else None


def upsert(lead):
    """Inserta o completa una existente. Devuelve (lead, es_nueva)."""
    lead = ajeno.ficha(lead)
    if not (lead.get("name") or "").strip():
        return None, False
    key = dedupe_key(lead)
    ex = store.one("pr_leads", [("dedupe_key", "eq", key)])
    if ex:
        fill = {k: lead[k] for k in FIELDS if lead.get(k) not in (None, "") and not ex.get(k)}
        return (store.update_id("pr_leads", ex["id"], fill) if fill else ex), False
    row = {k: lead.get(k) for k in FIELDS if lead.get(k) not in (None, "")}
    row.setdefault("source", "Manual")
    row.update(dedupe_key=key, status="nuevo", created_at=store.now_iso(), updated_at=store.now_iso(), do_not_contact=False)
    try:
        return store.insert("pr_leads", row), True
    except RuntimeError:  # carrera con otra tarea que la insertó recién
        return store.one("pr_leads", [("dedupe_key", "eq", key)]), False


def upsert_many(items):
    """Como upsert pero de a tandas (una lectura y una escritura cada 60). Devuelve las nuevas."""
    todo, nuevas = {}, []
    for lead in map(ajeno.ficha, items):
        if (lead.get("name") or "").strip():
            prev = todo.setdefault(dedupe_key(lead), {})
            prev.update({k: lead[k] for k in FIELDS if lead.get(k) not in (None, "") and not prev.get(k)})
    keys = list(todo)
    for i in range(0, len(keys), 60):
        part = keys[i:i + 60]
        old = {r["dedupe_key"]: r for r in store.select("pr_leads", [("dedupe_key", "in", part)])}
        for k in part:
            fill = {f: v for f, v in todo[k].items() if f != "source" and not old[k].get(f)} if k in old else None
            if fill:
                store.update_id("pr_leads", old[k]["id"], fill)
        news = [k for k in part if k not in old]
        if not news:
            continue
        cols = {f for k in news for f in todo[k]}  # la API pide que todas las filas traigan las mismas columnas
        now = store.now_iso()
        rows = [dict({f: todo[k].get(f) for f in cols}, source=todo[k].get("source") or "Manual", dedupe_key=k, status="nuevo",
                     created_at=now, updated_at=now, do_not_contact=False) for k in news]
        try:
            nuevas += store.insert_varias("pr_leads", rows)
        except RuntimeError:  # otra tarea insertó alguna recién: van de a una
            nuevas += [lead for lead, is_new in (upsert(todo[k]) for k in news) if is_new]
    return nuevas


# =========================================================================== enriquecer
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "es-AR,es;q=0.9", "Accept": "text/html,*/*"}
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]{1,64}@[a-zA-Z0-9.-]{1,120}\.[a-zA-Z]{2,24}")  # con topes: sin ellos, una web hecha a propósito cuelga la lectura
BAD_EMAIL = re.compile(r"\.(png|jpe?g|gif|webp|svg|css|js)$|sentry|wixpress|example\.|dominio\.|domain\.|@2x|u00|noreply|no-reply|\.wix", re.I)
HREF_RE = re.compile(r"""href\s*=\s*["']([^"'#]+)""", re.I)
CONTACT_HINTS = ("contacto", "contact", "nosotros", "empresa", "quienes", "about")


_ABRE = re.compile(r"<(!--|(?:script|style|noscript|svg|head|template)\b)", re.I)


def _sin_codigo(page):
    """Saca scripts, estilos y comentarios en una sola pasada. Lo que no se ve en la página tampoco lo lee la IA."""
    low, out, pos = page.lower(), [], 0
    if len(low) != len(page):  # hay letras que cambian de largo al pasar a minúscula
        low = page
    while True:
        m = _ABRE.search(page, pos)
        if not m:
            return "".join(out) + page[pos:]
        out += [page[pos:m.start()], " "]
        cierra = "-->" if m.group(1) == "!--" else "</" + m.group(1).lower()
        fin = low.find(cierra, m.end())
        if fin < 0:  # nunca cierra: el navegador tampoco mostraría lo que sigue
            return "".join(out) if m.group(1).lower() != "head" else "".join(out) + page[m.end():]
        pos = low.find(">", fin) + 1 or len(page)


def _text(page):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^<>]*>", " ", _sin_codigo(page)))).strip()


CORREO_COMUN = re.compile(r"@(gmail|hotmail|outlook|live|yahoo|icloud|fibertel|speedy|arnet|ciudad|uolsinectis|sinectis)\.", re.I)
_mx = {}


def mail_existe(addr):
    """¿El dominio recibe correo? Se pregunta por DNS: evita rebotes, que es lo que más daña la cuenta. Ante la duda, sí."""
    dom = (addr or "").split("@")[-1].lower()
    if dom not in _mx:
        try:
            r = http.get("https://dns.google/resolve?" + urllib.parse.urlencode({"name": dom, "type": "MX"}), timeout=6)
            d = r.json() if r.status == 200 else {}
            mx = [a["data"].split()[-1] for a in d.get("Answer") or [] if a.get("type") == 15]
            _mx[dom] = True if d.get("Status") not in (0, 3) else any(x != "." for x in mx)
        except Exception:
            return True
    return _mx[dom]


def mail_valido(lead):
    """El mail de la empresa si sirve; si no, otro de los que tenía. Devuelve '' si ninguno recibe correo."""
    for e in [lead.get("email")] + [x for x in lead.get("emails") or [] if x == _best_email([x], lead.get("website") or "")]:
        if e and mail_existe(e):
            return e
    return ""


def _best_email(emails, website):
    if not emails:
        return ""
    dom = domain_of(website)
    # solo los del dominio propio o de correo común: el resto suele ser de quien hizo la página
    raiz = lambda d: ".".join(d.split(".")[-3:] if re.search(r"\.(com|net|org|gob|edu)\.\w\w$", d) else d.split(".")[-2:])
    emails = [e for e in emails if CORREO_COMUN.search(e) or not dom or raiz(e.split("@")[1]) == raiz(dom)]
    if not emails:
        return ""
    prefs = ("ventas", "comercial", "info", "contacto", "administracion", "compras")
    return sorted(emails, key=lambda e: (0 if dom and e.split("@")[1].endswith(dom) else 1,
                                         next((i for i, p in enumerate(prefs) if e.startswith(p)), 9)))[0]


# Títulos de página que no son el nombre de nadie: con uno de estos no se le puede escribir a la empresa.
NO_ES_NOMBRE = re.compile(r"^\W*(?:(?:sobre|acerca de|qui[eé]nes somos|conoc[eé]\w*)\b.*|(?:la |nuestra )?empresa|nosotros|inicio|home|index|contacto\w*|bienvenid\w*|"
                          r"productos?|servicios|tienda|cat[aá]logo|proveedores\b.*|insumos para\b.*|producci[oó]n de\b.*|industria (?:de|del|frigor)\b.*|"
                          r"venta de\b.*|mayoristas? de\b.*|sin t[ií]tulo|untitled)\W*$", re.I)


def nombre_ok(name):
    name = (name or "").strip()
    return 2 < len(name) <= 70 and not NO_ES_NOMBRE.match(name)


def nombre_de_titulo(title, host):
    """De "Sobre nosotros | Distribuidora Cingolani" se queda con la parte que coincide con el dominio; si ninguna, usa el dominio."""
    flat = lambda t: slugify(t, 80).replace("-", "")
    stem = flat(re.sub(r"^www\.", "", host or "").split(".")[0])
    best, score = "", 0
    for part in re.split(r"\s+[|\-–—:·»]+\s+|:\s+", title or ""):
        f = flat(part)
        words = [w for w in slugify(part, 80).split("-") if len(w) > 3 and w in stem]
        sc = 100 if f and (f in stem or stem in f) and len(f) > 3 else sum(map(len, words))
        if sc > score and nombre_ok(part):
            best, score = part.strip()[:70], sc
    return best or stem.capitalize()


def _cf_email(code):
    """Mails que Cloudflare esconde en la página (data-cfemail)."""
    try:
        k = int(code[:2], 16)
        return "".join(chr(int(code[i:i + 2], 16) ^ k) for i in range(2, len(code), 2))
    except ValueError:
        return ""


def _fetch(url):
    try:
        u = urllib.parse.urlsplit(url)
        if not u.netloc.isascii():  # dominios con ñ o tildes
            url = u._replace(netloc=u.netloc.encode("idna").decode()).geturl()
        if not http.allowed(url):
            return ""
        r = http.visitar(url, headers=UA, timeout=9)
        return r.text if r.status < 400 else ""
    except Exception:
        return ""


def scrape(website, budget_pages=4):
    """Lee la portada y, a la vez, las páginas de contacto/nosotros."""
    base = website.strip()
    if not base:
        return {}
    if not base.startswith("http"):
        base = "http://" + base
    home = _fetch(base)
    site, more = urllib.parse.urlparse(base).netloc.replace("www.", ""), []
    for href in HREF_RE.findall(home):
        full = urllib.parse.urljoin(base, htmllib.unescape(href))
        u = urllib.parse.urlparse(full)
        if u.scheme.startswith("http") and u.netloc.replace("www.", "") == site and full not in more and full != base \
                and any(h in u.path.lower() for h in CONTACT_HINTS):
            more.append(full)
    more.sort(key=lambda x: 0 if "contact" in x.lower() else 1)  # donde suele estar el mail
    if home and not any("contact" in x.lower() for x in more):
        more.insert(0, urllib.parse.urljoin(base, "/contacto"))
    more = more[:budget_pages - 1]
    pages = [home] + (list(ThreadPoolExecutor(3).map(_fetch, more)) if more else [])
    emails, texts, wa, ig, og, tels = set(), [], "", "", "", []
    for url, page in zip([base] + more, pages):
        if not page:
            continue
        found = EMAIL_RE.findall(page) + re.findall(r"mailto:([^\"'?>\s]{3,120})", page, re.I) + [_cf_email(c) for c in re.findall(r"(?:data-cfemail=[\"']|email-protection#)([0-9a-f]{10,200})", page, re.I)]
        for e in found:
            e = urllib.parse.unquote(e).strip(".").lower()
            if EMAIL_RE.fullmatch(e) and not BAD_EMAIL.search(e) and len(e) < 80:
                emails.add(e)
        for href in HREF_RE.findall(page):
            if not wa and ("wa.me/" in href or "api.whatsapp.com" in href):
                wa = ajeno.link(htmllib.unescape(href))
            if not ig and "instagram.com/" in href and "/p/" not in href:
                ig = ajeno.link(htmllib.unescape(href))
            if href.lower().startswith("tel:") and 8 <= len(re.sub(r"\D", "", href)) <= 14:
                tels.append(urllib.parse.unquote(href[4:]).strip())
        if not og:
            m = re.search(r"""(?is)<meta\b[^<>]{1,300}property=["']og:image["'][^<>]{1,300}content=["']([^"'<>]{1,1500})""", page) or \
                re.search(r"""(?is)<meta\b[^<>]{1,300}content=["']([^"'<>]{1,1500})["'][^<>]{1,300}property=["']og:image["']""", page)
            if m:
                og = urllib.parse.urljoin(url, htmllib.unescape(m.group(1).strip()))
        title = re.search(r"(?is)<title\b[^<>]{0,200}>([^<]{0,400})", page)
        desc = re.search(r"""(?is)<meta\b[^<>]{1,300}name=["']description["'][^<>]{1,300}content=["']([^"'<>]{0,600})""", page)
        texts.append(" ".join(x for x in ((title.group(1).strip() if title else ""), (desc.group(1) if desc else ""), _text(page)[:2500]) if x))
    em = sorted(emails)
    # su celular: el del botón o link de WhatsApp; si no hay, el que escribieron como celular; si no, el que ponen para llamar
    num = next(iter(telefono.en_pagina(" ".join(pages)) or telefono.en_texto(" | ".join(texts)) or [x for x in map(telefono.whatsapp, tels) if x]), "")
    return {"emails": em, "email": _best_email(em, website), "whatsapp": "https://wa.me/" + num if num else "" if telefono.whatsapp("", wa) else wa, "instagram": ig, "phone": tels[0] if tels else "",
            "foto_web": ajeno.link(og), "site_text": ajeno.visible(" | ".join(texts), 6000)}


def enrich(lead):
    fields = {}
    if lead.get("website") and not lead.get("site_text"):
        try:
            info = scrape(lead["website"])
        except Exception as e:
            info, fields["last_error"] = {}, ("Web: %s" % e)[:300]
        if info.get("emails"):
            fields["emails"] = info["emails"]
        if info.get("email") and not lead.get("email"):
            fields["email"] = info["email"]
        for k in ("instagram", "phone", "site_text"):
            if info.get(k) and not lead.get(k):
                fields[k] = info[k]
        if info.get("whatsapp") and not telefono.whatsapp("", lead.get("whatsapp")):  # el que tenía no traía el número
            fields["whatsapp"] = info["whatsapp"]
        if info.get("foto_web") and not lead.get("foto"):
            fields["foto"] = info["foto_web"]
        if not info.get("site_text"):
            fields["site_text"] = "(la web no respondió)"
    if lead.get("status") == "nuevo":
        fields["status"] = "enriquecido"
    return store.update_id("pr_leads", lead["id"], fields) if fields else lead
