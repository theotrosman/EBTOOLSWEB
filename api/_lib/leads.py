"""Empresas (leads): alta sin duplicados y enriquecimiento leyendo su web pública."""
import html as htmllib
import re
import unicodedata
import urllib.parse

from . import http, store

FIELDS = ("name", "source", "source_ref", "search_id", "address", "city", "province", "phone", "email", "emails",
          "whatsapp", "instagram", "website", "maps_url", "rating", "reviews", "types", "rubro_fuente", "cuit", "foto_ref")
DIRECTORY_HOSTS = ("paginasamarillas.", "guiaindustrial", "cylex", "infoisinfo", "dateas.", "empresite", "guialocal", "argentina.gob.ar",
                   "cronista.", "lanacion.", "clarin.", "infobae.", "youtube.", "wikipedia.", "tiktok.", "twitter.", "x.com")
SOCIAL = ("facebook.", "instagram.", "linktr.ee", "wa.me", "whatsapp.", "mercadolibre.", "google.", "business.site", "linkedin.")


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
    return "" if any(s in host for s in SOCIAL) else host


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
    for lead in items:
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
            nuevas += store.db().insert("pr_leads", rows)
        except RuntimeError:  # otra tarea insertó alguna recién: van de a una
            nuevas += [lead for lead, is_new in (upsert(todo[k]) for k in news) if is_new]
    return nuevas


# =========================================================================== enriquecer
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "es-AR,es;q=0.9", "Accept": "text/html,*/*"}
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
BAD_EMAIL = re.compile(r"\.(png|jpe?g|gif|webp|svg|css|js)$|sentry|wixpress|example\.|dominio\.|domain\.|@2x|u00|noreply|no-reply|\.wix", re.I)
HREF_RE = re.compile(r"""href\s*=\s*["']([^"'#]+)""", re.I)
CONTACT_HINTS = ("contacto", "contact", "nosotros", "empresa", "quienes", "about")


def _text(page):
    page = re.sub(r"(?is)<(script|style|noscript|svg|head)[^>]*>.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def _best_email(emails, website):
    if not emails:
        return ""
    dom = domain_of(website)
    prefs = ("ventas", "comercial", "info", "contacto", "administracion", "compras")
    return sorted(emails, key=lambda e: (0 if dom and e.split("@")[1].endswith(dom) else 1,
                                         next((i for i, p in enumerate(prefs) if e.startswith(p)), 9)))[0]


def scrape(website, budget_pages=3):
    base = website.strip()
    if not base:
        return {}
    if not base.startswith("http"):
        base = "http://" + base
    queue, seen, emails, texts = [base], set(), set(), []
    wa = ig = og = ""
    while queue and len(seen) < budget_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if not http.allowed(url):
            continue
        try:
            r = http.get(url, headers=UA, timeout=10, verify=False, max_bytes=800_000)
        except Exception:
            continue
        if r.status >= 400:
            continue
        page = r.text
        for e in EMAIL_RE.findall(page) + re.findall(r"mailto:([^\"'?>\s]+)", page, re.I):
            e = urllib.parse.unquote(e).strip(".").lower()
            if not BAD_EMAIL.search(e) and len(e) < 80:
                emails.add(e)
        for href in HREF_RE.findall(page):
            if not wa and ("wa.me/" in href or "api.whatsapp.com" in href):
                wa = htmllib.unescape(href)
            if not ig and "instagram.com/" in href and "/p/" not in href:
                ig = href
            if len(seen) == 1:
                full = urllib.parse.urljoin(url, href)
                if urllib.parse.urlparse(full).netloc == urllib.parse.urlparse(url).netloc and any(h in full.lower() for h in CONTACT_HINTS):
                    queue.append(full)
        if not og:
            m = re.search(r"""(?is)<meta[^>]+property=["']og:image["'][^>]+content=["']([^"']+)""", page) or \
                re.search(r"""(?is)<meta[^>]+content=["']([^"']+)["'][^>]+property=["']og:image["']""", page)
            if m:
                og = urllib.parse.urljoin(url, htmllib.unescape(m.group(1).strip()))
        title = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
        desc = re.search(r"""(?is)<meta[^>]+name=["']description["'][^>]+content=["']([^"']*)""", page)
        texts.append(" ".join(x for x in ((title.group(1).strip() if title else ""), (desc.group(1) if desc else ""), _text(page)[:2500]) if x))
    em = sorted(emails)
    return {"emails": em, "email": _best_email(em, website), "whatsapp": wa, "instagram": ig, "foto_web": og if og.startswith("http") else "",
            "site_text": " | ".join(texts)[:6000]}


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
        for k in ("whatsapp", "instagram", "site_text"):
            if info.get(k) and not lead.get(k):
                fields[k] = info[k]
        if info.get("foto_web") and not lead.get("foto"):
            fields["foto"] = info["foto_web"]
        if not info.get("site_text"):
            fields["site_text"] = "(la web no respondió)"
    if lead.get("status") == "nuevo":
        fields["status"] = "enriquecido"
    return store.update_id("pr_leads", lead["id"], fields) if fields else lead
