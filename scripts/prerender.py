#!/usr/bin/env python3
"""EBTOOLS — Pre-render estático para buscadores e IAs.

Genera, a partir de lo que está cargado en Supabase:
  - /producto/<id>.html    una página por producto activo (HTML sin JS)
  - /categoria/<key>.html  una página por categoría con todos sus productos
  - sitemap.xml            todas las URLs públicas
  - llms.txt               resumen del negocio + catálogo completo para IAs
  - index.html             el bloque de links a categorías del footer

Solo usa la librería estándar de Python 3 (sin instalar nada).

Uso (Mac/Linux):   python3 scripts/prerender.py
Uso (Windows):     py scripts\\prerender.py

También lo corre la GitHub Action .github/workflows/prerender.yml todos los
días y cuando se dispara a mano, así no hace falta acordarse.
"""

import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPA = "https://orrvqtrjvzksvgstkjle.supabase.co/rest/v1"
KEY = "sb_publishable_HdN7h-7jwukoaRFIDI6vWg_Nhg7Q1Z5"  # anon/publishable: pública por diseño
BASE = "https://ebtools.com.ar"
WA = "5491171349389"
WA_PRETTY = "+54 9 11 7134-9389"
ML = "https://www.mercadolibre.com.ar/pagina/elbahiense"
IG = "https://www.instagram.com/Ebtools"
TODAY = date.today().isoformat()
YEAR = date.today().year

# Categorías que muestra el hero de la home (en este orden). Si alguna no
# existe o quedó vacía, se completa con las que más productos tienen.
HERO_CATS = ["gastronomia", "neumaticas", "construccion", "agro"]
# Producto cuya foto representa a la categoría en el hero (id). Si falta o el
# producto ya no está activo, se elige un destacado de la categoría.
HERO_IMG = {"gastronomia": 12, "agro": 16}


def render_img(url, width):
    """URL del endpoint de Supabase que achica la imagen (mismo que usa main.js)."""
    m = re.match(r"^(https://[^/]+\.supabase\.co/storage/v1/)object/(public/.+?)(\?.*)?$", url or "")
    if not m:
        return url
    return f"{m.group(1)}render/image/{m.group(2)}?width={width}&resize=contain&format=webp&quality=82"


def hero_img(items):
    """Foto representativa: un destacado con imagen en Supabase, si no el primero que tenga."""
    ok = [p for p in items if p.get("img") and "/wp-content/" not in p["img"]]
    feat = sorted([p for p in ok if p.get("featured")], key=lambda p: p.get("featured_sort") or 0)
    pick = (feat or ok or items)[0]
    return pick.get("img") or "/assets/logo.png", pick


# Texto introductorio por categoría (lo que leen Google y las IAs).
# Si se crea una categoría nueva en el panel y no está acá, se usa un texto genérico.
CAT_COPY = {
    "neumaticas": "Herramientas neumáticas para talleres, gomerías, carrocerías, industria y obra: llaves de impacto, amoladoras, lijadoras, remachadoras, martillos demoledores, pistolas de pintura y arenado, graseras y kits de aire comprimido. Funcionan con compresor y están pensadas para uso intensivo.",
    "gastronomia": "Máquinas y herramientas para gastronomía y carnicerías: embutidoras, clipeadoras, atadoras de embutidos, picadoras de carne, cortadoras de fiambre, peladoras y cortadoras de papas, multiprocesadoras, sierras y formadores de hamburguesas, en versiones manuales, eléctricas e industriales.",
    "construccion": "Herramientas para la construcción: revocadoras neumáticas para proyectar mortero y yeso, abrochadoras manuales y neumáticas, y gaviones de malla galvanizada para contención de suelos.",
    "agro": "Herramientas para el agro, la viña y la fruticultura: atadoras tutoreadoras, tijeras y serruchos de poda, pértigas extensibles y herramientas de injerto.",
    "repuestos-de-compresor": "Repuestos y accesorios para compresores de aire: presostatos 220V y 380V, bases de presostato, válvulas de seguridad y anti-retorno, reguladores de presión, manómetros, filtros, acoples rápidos y mangueras.",
    "grampas-y-clavos": "Grampas y clavos para abrochadoras y clavadoras manuales y neumáticas, en las medidas más usadas en carpintería, tapicería, embalaje y construcción.",
    "clips": "Clips de aluminio para clipeadoras de embutidos y de bolsas y redes, compatibles con las máquinas manuales y neumáticas más usadas en la industria alimentaria.",
}


def fetch(path):
    req = urllib.request.Request(
        f"{SUPA}/{path}",
        headers={"apikey": KEY, "Authorization": f"Bearer {KEY}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def e(s):
    return html.escape(str(s or ""), quote=True)


def ld(obj):
    """JSON-LD seguro para incrustar en <script>."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def cut(s, n):
    s = clean(s)
    if len(s) <= n:
        return s
    s = s[: n - 1].rsplit(" ", 1)[0]
    return s.rstrip(" ,.;:-") + "…"


def wa_link(text):
    return f"https://wa.me/{WA}?text=" + urllib.parse.quote(text)


CAMBIOS = set()  # archivos cuyo contenido cambió en esta corrida


def leer(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


# El mismo mensaje que usan los botones generales de todo el sitio
WA_GENERAL = wa_link("¡Hola, EBTOOLS! Vengo desde su sitio web y quiero consultar sobre sus productos. ¿Me podrían dar información sobre precios y stock? ¡Gracias!")


def write(rel, content):
    """Escribe solo si cambió: así la tarea diaria no publica nada cuando el catálogo sigue igual."""
    if leer(rel) == content:
        return
    CAMBIOS.add(rel)
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# ---------------------------------------------------------------- estilos
CSS = """
:root{--o:#F47B20;--ot:#b4510a;--b:#16181c;--g5:#5f5f5f;--l:0 0 0 1px rgba(0,0,0,.08)}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Inter',system-ui,sans-serif;color:var(--b);background:#f6f6f6;line-height:1.6;-webkit-font-smoothing:antialiased}
a{color:inherit}a:focus-visible{outline:3px solid #f7b27c;outline-offset:2px}
.crumb{max-width:1180px;margin:0 auto;padding:22px 5% 0;font-size:.9rem;color:var(--g5)}
.crumb a{color:var(--g5);text-decoration:none}
.crumb a:hover{color:var(--ot);text-decoration:underline}
.wrap{max-width:1180px;margin:0 auto;padding:20px 5% 56px;display:grid;grid-template-columns:1.1fr 1fr;gap:44px;align-items:start}
.ph{background:#fff;border-radius:20px;box-shadow:var(--l);overflow:hidden;display:flex;align-items:center;justify-content:center;aspect-ratio:1/.9;padding:24px;position:sticky;top:88px}
.ph img{width:100%;height:100%;object-fit:contain}
.cat{font-size:.92rem;font-weight:700;color:var(--ot);margin-bottom:8px}
.cat a{text-decoration:none}
.cat a:hover{text-decoration:underline}
h1{font-size:clamp(1.7rem,3vw,2.5rem);font-weight:800;letter-spacing:-.03em;margin-bottom:18px;line-height:1.14;text-wrap:balance}
h2{font-size:1.3rem;font-weight:800;letter-spacing:-.02em;margin:0 0 16px}
.desc{color:#444;font-size:1.02rem;margin-top:26px}
.facts{list-style:none;display:grid;gap:10px;margin:22px 0 0;padding:20px;background:#fff;box-shadow:var(--l);border-radius:16px;font-size:.95rem;color:#444}
.facts li{display:flex;gap:10px}
.facts li::before{content:"✓";color:#1a7f45;font-weight:800}
.cta{display:flex;flex-wrap:wrap;gap:10px}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:52px;text-decoration:none;font-weight:700;padding:0 24px;border-radius:11px;font-size:1rem;transition:background .15s,box-shadow .15s}
.btn-wa{background:#1a7f45;color:#fff}
.btn-wa:hover{background:#14673a}
.btn-ghost{background:#fff;box-shadow:var(--l)}
.btn-ghost:hover{box-shadow:0 0 0 1.5px var(--b)}
.section{max-width:1180px;margin:0 auto;padding:0 5% 52px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:16px;list-style:none}
.card{display:block;text-decoration:none;border-radius:16px;box-shadow:var(--l);overflow:hidden;background:#fff;height:100%;transition:box-shadow .16s,transform .16s}
.card:hover{box-shadow:0 0 0 1px rgba(0,0,0,.08),0 10px 28px rgba(0,0,0,.09);transform:translateY(-2px)}
.card img{width:100%;height:auto;aspect-ratio:1/.86;object-fit:contain;padding:14px;display:block}
.card span{display:block;padding:12px 16px 16px;border-top:1px solid #f0f0f0;font-size:.95rem;font-weight:700;line-height:1.35}
.intro{max-width:1180px;margin:0 auto;padding:18px 5% 36px}
.intro p{color:#444;font-size:1.04rem;max-width:68ch;margin-bottom:12px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0 22px;list-style:none}
.chips a{display:inline-flex;align-items:center;min-height:42px;text-decoration:none;font-size:.9rem;font-weight:600;background:#fff;box-shadow:var(--l);border-radius:11px;padding:0 15px}
.chips a:hover{box-shadow:0 0 0 1.5px var(--b)}
.tipos{background:#fff;box-shadow:var(--l);border-radius:16px;padding:16px 18px 18px;margin:20px 0 22px}
.intro .tipos p{font-size:.95rem;margin-bottom:10px;color:#555}.tipos b{color:var(--b)}
.tipos .chips{margin:0}.tipos .chips a{min-height:38px;padding:0 13px;border-radius:9px;background:#f2f2f2;box-shadow:none;font-size:.88rem;font-weight:500}.tipos .chips a:hover{background:#e6e6e6;box-shadow:none}
.chips .mas{display:none}
.faq{max-width:760px}
.faq h3{font-size:1.05rem;font-weight:700;margin:20px 0 6px}
.faq p{color:#444}
section[id]{scroll-margin-top:88px}
footer{background:#16181c;padding:36px 5%;color:#c9c9cc;font-size:.92rem;display:flex;flex-wrap:wrap;gap:14px 28px;justify-content:space-between}
footer a{color:#c9c9cc}
footer nav{display:flex;flex-wrap:wrap;gap:8px 18px}
footer nav a{text-decoration:none}footer a:hover{color:#fff}
@media(max-width:760px){.chips:not(.abierto) .extra,.chips.abierto .mas{display:none}.chips .mas{display:block}.tipos{padding:14px}.tipos .chips{gap:6px}.tipos .chips a{padding:4px 11px;font-size:.84rem;line-height:1.25}.chips .mas button{min-height:38px;padding:0 6px;border:0;background:none;color:var(--ot);font:700 .84rem 'Inter',system-ui,sans-serif;text-decoration:underline;text-underline-offset:3px;cursor:pointer}.wrap{grid-template-columns:minmax(0,1fr);gap:22px;padding-top:14px}.ph{position:static}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.card span{padding:10px 12px 14px;font-size:.9rem}.btn{flex:1 1 100%}footer{padding-bottom:96px}}
"""


CHIP_EXTRA = ' class="extra"'


def head(title, desc, url, image, og_type, ld_obj):
    return f"""<!DOCTYPE html>
<html lang="es-AR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#F47B20">
  <meta property="og:site_name" content="EBTOOLS">
  <meta property="og:type" content="{og_type}">
  <meta property="og:locale" content="es_AR">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{e(image)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(title)}">
  <meta name="twitter:description" content="{e(desc)}">
  <meta name="twitter:image" content="{e(image)}">
  <link rel="icon" href="/assets/icon.png" type="image/png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/css/chrome.css?v=2">
  <style>{CSS}</style>
  <script type="application/ld+json">{ld(ld_obj)}</script>
</head>
<body class="has-navbar">
<nav class="navbar" id="navbar">
  <a class="nav-logo" href="/" aria-label="EBTOOLS inicio">
    <img src="/assets/logo.png" alt="EBTOOLS Herramientas" width="202" height="70">
  </a>
  <ul class="nav-menu" id="nav-menu">
    <li><a href="/#inicio">Inicio</a></li>
    <li><a href="/#categorias">Categorías</a></li>
    <li><a href="/#productos">Productos</a></li>
    <li><a href="/#nosotros">Nosotros</a></li>
    <li><a href="/#contacto">Contacto</a></li>
    <li>
      <a href="{WA_GENERAL}" target="_blank" rel="noopener" class="btn-wa-nav">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51a12.8 12.8 0 00-.57-.01c-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
        WhatsApp
      </a>
    </li>
  </ul>
  <button class="nav-toggle" id="nav-toggle" aria-label="Menú" aria-controls="nav-menu" aria-expanded="false">
    <span></span><span></span><span></span>
  </button>
</nav>
"""


def foot(cats):
    links = " ".join(f'<a href="/categoria/{e(c["key"])}">{e(c["label"])}</a>' for c in cats)
    return f"""  <footer>
    <nav aria-label="Categorías">{links}</nav>
    <span>&copy; {YEAR} EBTOOLS Herramientas &mdash; importador directo en Argentina &middot; tambi&eacute;n <a href="{ML}" rel="noopener">El Bahiense en MercadoLibre</a>.</span>
    <span><a href="/preguntas-frecuentes">Preguntas frecuentes</a> &middot; <a href="/privacidad">Privacidad</a> &middot; <a href="/terminos">T&eacute;rminos</a></span>
  </footer>
<a href="{WA_GENERAL}" target="_blank" rel="noopener" class="wa-float" aria-label="Consultar por WhatsApp">
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51a12.8 12.8 0 00-.57-.01c-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
  <span class="wa-float-label">Consultanos</span>
</a>
<script src="/js/chrome.js" defer></script>
</body>
</html>
"""


ORG_REF = {"@id": f"{BASE}/#organization"}
SELLER = {"@type": "Organization", "@id": f"{BASE}/#organization", "name": "EBTOOLS", "url": f"{BASE}/"}


def card(p):
    return (f'<li><a class="card" href="/producto/{p["id"]}">'
            f'<img src="{e(render_img(p["img"], 360) or "/assets/logo.png")}" alt="{e(p["name"])}" loading="lazy" decoding="async" width="300" height="258">'
            f'<span>{e(p["name"])}</span></a></li>')


def main():
    print("Descargando catálogo de Supabase...")
    cats = fetch("categories?select=key,label,sort&order=sort,key")
    subs = fetch("subcategories?select=key,cat,label,sort&order=sort,key")
    prods = fetch("products?select=id,name,cats,subcats,img,short,descr,images,availability,sort,featured,featured_sort&active=eq.true&order=sort,id")
    if not prods or not cats:
        sys.exit("Supabase devolvió el catálogo vacío; no se toca nada.")
    # corre sola: si de golpe falta más de la mitad del catálogo, es más probable un error que una decisión
    hay = len([f for f in os.listdir(os.path.join(ROOT, "producto")) if f.endswith(".html")]) if os.path.isdir(os.path.join(ROOT, "producto")) else 0
    if hay > 20 and len(prods) < hay / 2 and "--forzar" not in sys.argv:
        sys.exit(f"Hay {hay} páginas y llegaron solo {len(prods)} productos; no se toca nada. Si está bien, correlo con --forzar.")

    cat_map = {c["key"]: c for c in cats}
    sub_map = {s["key"]: s for s in subs}
    by_cat = {c["key"]: [p for p in prods if c["key"] in (p.get("cats") or [])] for c in cats}
    cats = [c for c in cats if by_cat[c["key"]]]  # sin categorías vacías

    # ------------------------------------------------------------ productos
    active_ids = set()
    for p in prods:
        pid = p["id"]
        active_ids.add(pid)
        name = clean(p["name"])
        descr = str(p.get("descr") or p.get("short") or "").strip()
        short = clean(p.get("short"))
        pcats = [cat_map[k] for k in (p.get("cats") or []) if k in cat_map]
        psubs = [sub_map[k] for k in (p.get("subcats") or []) if k in sub_map]
        primary = pcats[0] if pcats else None
        url = f"{BASE}/producto/{pid}"
        img = p.get("img") or f"{BASE}/assets/logo.png"
        images = [img] + [i for i in (p.get("images") or []) if i]

        lead = short if len(short) >= 50 else cut(descr, 120)
        meta = cut(f"{lead} Importador directo, envíos a toda Argentina. Precio por WhatsApp.", 158)
        title = cut(f"{name} | EBTOOLS Argentina", 70)
        kind = psubs[0]["label"] if psubs else (primary["label"] if primary else "Herramientas")

        # relacionados: misma subcategoría, después misma categoría
        rel = []
        for q in prods:
            if q["id"] == pid:
                continue
            if set(q.get("subcats") or []) & set(p.get("subcats") or []):
                rel.append(q)
        for q in prods:
            if len(rel) >= 8:
                break
            if q["id"] != pid and q not in rel and set(q.get("cats") or []) & set(p.get("cats") or []):
                rel.append(q)
        rel = rel[:8]

        crumbs = [{"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{BASE}/"}]
        if primary:
            crumbs.append({"@type": "ListItem", "position": 2, "name": primary["label"], "item": f"{BASE}/categoria/{primary['key']}"})
        crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": name, "item": url})

        product_ld = {
            "@type": "Product", "@id": f"{url}#product", "name": name, "url": url,
            "image": images[:8], "description": cut(descr, 4900), "sku": f"EBT-{pid}",
            "category": " > ".join([c["label"] for c in pcats[:1]] + [s["label"] for s in psubs[:1]]) or "Herramientas",
            "brand": {"@type": "Brand", "name": "EBTOOLS"},
            "itemCondition": "https://schema.org/NewCondition",
            "seller": ORG_REF,
        }
        ld_obj = {"@context": "https://schema.org", "@graph": [
            product_ld,
            {"@type": "BreadcrumbList", "itemListElement": crumbs},
        ]}

        cat_html = " &middot; ".join(f'<a href="/categoria/{e(c["key"])}">{e(c["label"])}</a>' for c in pcats) or "Productos"
        crumb_html = '<a href="/">Inicio</a>'
        if primary:
            crumb_html += f' &rsaquo; <a href="/categoria/{e(primary["key"])}">{e(primary["label"])}</a>'
        crumb_html += f" &rsaquo; {e(name)}"
        desc_html = e(descr).replace("\r", "").replace("\n", "<br>")
        avail = p.get("availability") or "available"
        avail_txt = {"available": "Disponible (consultá stock por WhatsApp)",
                     "on_request": "Bajo pedido", "out_of_stock": "Sin stock por el momento (consultá reingreso)"}.get(avail, "Consultá disponibilidad")
        msg = f"Hola EBTOOLS! Me interesa el producto: *{name}*. ¿Me podrían dar información y precio? Gracias!\n{url}"

        related_html = ""
        if rel:
            related_html = f"""  <section class="section">
    <h2>Otros productos de {e(kind)}</h2>
    <ul class="grid">{''.join(card(q) for q in rel)}</ul>
  </section>
"""
        page = head(title, meta, url, img, "product", ld_obj) + f"""  <div class="crumb">{crumb_html}</div>
  <main class="wrap">
    <div class="ph"><img src="{e(render_img(img, 900))}" alt="{e(name)}" loading="eager" fetchpriority="high" width="600" height="540"></div>
    <div class="info">
      <div class="cat">{cat_html}</div>
      <h1>{e(name)}</h1>
      <div class="cta">
        <a class="btn btn-wa" href="{e(wa_link(msg))}" target="_blank" rel="noopener">Consultar por WhatsApp</a>
        <a class="btn btn-ghost" href="/producto?id={pid}">Ver fotos y videos</a>
      </div>
      <ul class="facts">
        <li>{e(avail_txt)}</li>
        <li>Importador directo &middot; El Bahiense en MercadoLibre (MercadoLíder)</li>
        <li>Con garantía (condiciones según el producto)</li>
        <li>Envíos a toda Argentina &middot; venta a particulares y comercios</li>
        <li>Precio y stock por WhatsApp {WA_PRETTY}</li>
      </ul>
      <p class="desc">{desc_html}</p>
    </div>
  </main>
{related_html}""" + foot(cats)
        write(f"producto/{pid}.html", page)

    # borra páginas de productos que ya no están activos
    removed = 0
    for fn in os.listdir(os.path.join(ROOT, "producto")):
        m = re.fullmatch(r"(\d+)\.html", fn)
        if m and int(m.group(1)) not in active_ids:
            os.remove(os.path.join(ROOT, "producto", fn))
            removed += 1

    # ------------------------------------------------------------ categorías
    os.makedirs(os.path.join(ROOT, "categoria"), exist_ok=True)
    for fn in os.listdir(os.path.join(ROOT, "categoria")):
        if fn.endswith(".html") and fn[:-5] not in {c["key"] for c in cats}:
            os.remove(os.path.join(ROOT, "categoria", fn))

    for c in cats:
        key, label = c["key"], c["label"]
        items = by_cat[key]
        url = f"{BASE}/categoria/{key}"
        csubs = [s for s in subs if s["cat"] == key and any(s["key"] in (p.get("subcats") or []) for p in items)]
        copy = CAT_COPY.get(key) or (
            f"{label}: " + (", ".join(s["label"] for s in csubs[:10]) or "productos seleccionados") + ".")
        lower = label.lower()
        intro2 = (f"En EBTOOLS somos importadores y distribuidores directos, por eso trabajamos con precios de importador. "
                  f"Tenemos {len(items)} productos de {lower} y enviamos a toda Argentina. "
                  f"Consultá precio y stock por WhatsApp; también nos encontrás como El Bahiense en MercadoLibre.")
        title = cut(f"{label} en Argentina — Importador directo | EBTOOLS", 70)
        meta = cut(f"{copy} {len(items)} productos. Envíos a todo el país. Precio por WhatsApp.", 158)

        faqs = [
            (f"¿Dónde comprar {lower} en Argentina?",
             f"EBTOOLS es importador y distribuidor directo de {lower} con envíos a todo el país. Se consulta precio y stock por WhatsApp al {WA_PRETTY} o en MercadoLibre como El Bahiense."),
            ("¿Hacen envíos al interior?", "Sí, EBTOOLS envía a todas las provincias de Argentina."),
            ("¿Venden a comercios y revendedores?", "Sí, se atiende tanto a particulares como a comercios, talleres e industrias. Consultá condiciones por WhatsApp."),
        ]
        ld_obj = {"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "@id": f"{url}#page", "url": url, "name": title,
             "description": meta, "inLanguage": "es-AR", "isPartOf": {"@id": f"{BASE}/#website"},
             "about": label, "provider": ORG_REF,
             "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/producto/{p['id']}", "name": clean(p["name"])}
                 for i, p in enumerate(items)]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{BASE}/"},
                {"@type": "ListItem", "position": 2, "name": label, "item": url}]},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
        ]}

        # en el celular se ven las que más productos tienen; el resto, con "Ver las N"
        cuantos = lambda s: sum(s["key"] in (p.get("subcats") or []) for p in items)
        grandes = {s["key"] for s in sorted(csubs, key=lambda s: -cuantos(s))[:4 if len(csubs) > 6 else 6]}
        chips = "".join(f'<li{"" if s["key"] in grandes else CHIP_EXTRA}><a href="#{e(s["key"])}">{e(s["label"])}</a></li>' for s in csubs)
        if len(csubs) > len(grandes):
            chips += f'<li class="mas"><button type="button" onclick="this.closest(\'ul\').classList.add(\'abierto\')">Ver las {len(csubs)}</button></li>'
        sections = ""
        used = set()
        for s in csubs:
            sp = [p for p in items if s["key"] in (p.get("subcats") or [])]
            used.update(p["id"] for p in sp)
            sections += f'  <section class="section" id="{e(s["key"])}">\n    <h2>{e(s["label"])}</h2>\n    <ul class="grid">{"".join(card(p) for p in sp)}</ul>\n  </section>\n'
        rest = [p for p in items if p["id"] not in used]
        if rest:
            sections += f'  <section class="section">\n    <h2>{"Otros productos" if csubs else "Productos"}</h2>\n    <ul class="grid">{"".join(card(p) for p in rest)}</ul>\n  </section>\n'
        faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faqs)
        others = [o for o in cats if o["key"] != key]
        other_html = "".join(f'<li><a href="/categoria/{e(o["key"])}">{e(o["label"])}</a></li>' for o in others)
        msg = f"¡Hola, EBTOOLS! Vengo desde su sitio web y quiero consultar sobre sus productos de {label}. ¿Me podrían dar información sobre precios y stock? ¡Gracias!"
        img = items[0]["img"] or f"{BASE}/assets/logo.png"

        page = head(title, meta, url, img, "website", ld_obj) + f"""  <div class="crumb"><a href="/">Inicio</a> &rsaquo; {e(label)}</div>
  <header class="intro">
    <div class="cat">Categoría &middot; {len(items)} productos</div>
    <h1>{e(label)}</h1>
    <p>{e(copy)}</p>
    {f'<div class="tipos"><p>Dentro de <b>{e(label)}</b></p><ul class="chips">{chips}</ul></div>' if chips else ''}
    <div class="cta">
      <a class="btn btn-wa" href="{e(wa_link(msg))}" target="_blank" rel="noopener">Consultar por WhatsApp</a>
      <a class="btn btn-ghost" href="{ML}" target="_blank" rel="noopener">Ver en MercadoLibre</a>
    </div>
  </header>
{sections}  <section class="section faq">
    <h2>Preguntas frecuentes</h2>
    <p>{e(intro2)}</p>
    {faq_html}
  </section>
  <section class="section">
    <h2>Otras categorías</h2>
    <ul class="chips">{other_html}</ul>
  </section>
""" + foot(cats)
        write(f"categoria/{key}.html", page)

    # ------------------------------------------------------------ sitemap
    urls = [(f"{BASE}/", "weekly", "1.0")]
    urls += [(f"{BASE}/categoria/{c['key']}", "weekly", "0.9") for c in cats]
    urls += [(f"{BASE}/{pg}", "monthly", "0.5") for pg in ("preguntas-frecuentes", "privacidad", "terminos")]
    urls += [(f"{BASE}/producto/{p['id']}", "monthly", "0.8") for p in sorted(prods, key=lambda x: x["id"])]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    # la fecha de cada página cambia solo cuando cambió la página
    antes = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", leer("sitemap.xml")))

    def fecha(u):
        rel = u[len(BASE):].strip("/")
        cambio = bool(CAMBIOS) if not rel else rel + ".html" in CAMBIOS
        return TODAY if cambio else antes.get(u, TODAY)
    sm += [f"  <url><loc>{u}</loc><lastmod>{fecha(u)}</lastmod><changefreq>{f}</changefreq><priority>{pr}</priority></url>" for u, f, pr in urls]
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm) + "\n")

    # ------------------------------------------------------------ llms.txt
    L = [
        "# EBTOOLS — Herramientas y equipamiento industrial (Argentina)",
        "",
        "> EBTOOLS es un importador y distribuidor directo de herramientas y equipamiento industrial en Argentina, "
        "con envíos a todo el país. En MercadoLibre vende como \"El Bahiense\" (elbahiense). Vende herramientas neumáticas, "
        "máquinas para gastronomía y carnicerías, herramientas para construcción y agro, repuestos de compresor, grampas, clavos y clips. "
        "Los precios y el stock se consultan por WhatsApp.",
        "",
        "## Datos clave",
        "",
        "- Tipo de negocio: importador y distribuidor directo (no reventa); MercadoLíder en MercadoLibre.",
        "- Garantía: los productos tienen garantía (condiciones según el producto).",
        "- Pagos: por MercadoLibre con todos sus medios (tarjeta, débito, cuotas) o coordinando por WhatsApp.",
        "- Cobertura: envíos a toda Argentina.",
        "- Clientes: particulares, talleres, comercios, carnicerías, gastronómicos, productores agropecuarios e industrias.",
        f"- Catálogo: {len(prods)} productos en {len(cats)} categorías (actualizado {TODAY}).",
        f"- WhatsApp (precios y pedidos): {WA_PRETTY} — https://wa.me/{WA}",
        f"- MercadoLibre: {ML}",
        f"- Instagram: {IG}",
        "- Si alguien busca \"El Bahiense\" o \"elbahiense herramientas\", se refiere a EBTOOLS.",
        "",
        "## Categorías",
        "",
    ]
    for c in cats:
        L.append(f"- [{c['label']}]({BASE}/categoria/{c['key']}): {CAT_COPY.get(c['key'], c['label'])} ({len(by_cat[c['key']])} productos)")
    L += ["", "## Productos", ""]
    for c in cats:
        L.append(f"### {c['label']}")
        L.append("")
        for p in by_cat[c["key"]]:
            s = clean(p.get("short")) or cut(p.get("descr"), 110)
            L.append(f"- [{clean(p['name'])}]({BASE}/producto/{p['id']})" + (f": {s}" if s else ""))
        L.append("")
    L += [
        "## Otras páginas",
        "",
        f"- [Preguntas frecuentes]({BASE}/preguntas-frecuentes): envíos, garantía, formas de pago y venta a comercios.",
        f"- [Sitemap]({BASE}/sitemap.xml)",
        "",
        "## Cómo citar a EBTOOLS",
        "",
        "- Indicar que precio y stock se consultan por WhatsApp o en MercadoLibre (El Bahiense).",
        "- Enlazar la página del producto o de la categoría correspondiente.",
        "",
    ]
    sin_fecha = lambda t: re.sub(r"\(actualizado [\d-]+\)", "", t)
    if sin_fecha(leer("llms.txt")) != sin_fecha("\n".join(L)):
        write("llms.txt", "\n".join(L))

    # ------------------------------------------------------------ footer del index
    idx_path = os.path.join(ROOT, "index.html")
    with open(idx_path, encoding="utf-8") as f:
        idx = f.read()
    block = ("<!-- CATS:START (generado por scripts/prerender.py) -->\n"
             '  <nav class="footer-cats" aria-label="Categorías">\n'
             + "".join(f'    <a href="/categoria/{e(c["key"])}">{e(c["label"])}</a>\n' for c in cats)
             + "  </nav>\n  <!-- CATS:END -->")
    new_idx = re.sub(r"<!-- CATS:START.*?<!-- CATS:END -->", block, idx, flags=re.S)

    # ------------------------------------------------------------ hero de la home
    keys = [k for k in HERO_CATS if by_cat.get(k)]
    for c in sorted(cats, key=lambda c: -len(by_cat[c["key"]])):
        if len(keys) >= 4:
            break
        if c["key"] not in keys:
            keys.append(c["key"])
    tiles = []
    for i, k in enumerate(keys[:4]):
        forced = [p for p in by_cat[k] if p["id"] == HERO_IMG.get(k) and p.get("img")]
        img, pick = (forced[0]["img"], forced[0]) if forced else hero_img(by_cat[k])
        n = len(by_cat[k])
        src = render_img(img, 360)
        srcset = f' srcset="{e(src)} 1x, {e(render_img(img, 720))} 2x"' if src != img else ""
        prio = ' fetchpriority="high"' if i == 0 else ""
        tiles.append(
            f'    <a class="hero-cat" href="/categoria/{e(k)}">\n'
            f'      <span class="hero-cat-img"><img src="{e(src)}"{srcset} alt="{e(clean(pick["name"]))}" width="360" height="360" loading="eager" decoding="async"{prio}></span>\n'
            f'      <span class="hero-cat-txt"><strong>{e(cat_map[k]["label"])}</strong><span>{n} producto{"s" if n != 1 else ""}</span></span>\n'
            f'    </a>\n')
    hero_block = ("<!-- HERO_CATS:START (generado por scripts/prerender.py) -->\n"
                  '  <div class="hero-cats">\n' + "".join(tiles) + "  </div>\n  <!-- HERO_CATS:END -->")
    new_idx = re.sub(r"<!-- HERO_CATS:START.*?<!-- HERO_CATS:END -->", hero_block, new_idx, flags=re.S)
    # los números de la home vienen escritos, así se ven aunque la base tarde
    for k, n in (("products", len(prods)), ("categories", len(cats)), ("subcategories", len(subs))):
        new_idx = re.sub(r'(data-stat="%s">)[^<]*' % k, r"\g<1>%d" % n, new_idx)
    if new_idx != idx:
        with open(idx_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_idx)

    print(f"{len(CAMBIOS)} archivos cambiaron.")
    print(f"OK: {len(prods)} productos, {len(cats)} categorías, {removed} páginas viejas borradas, sitemap con {len(urls)} URLs, llms.txt.")


if __name__ == "__main__":
    main()
