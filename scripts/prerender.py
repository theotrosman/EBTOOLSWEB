#!/usr/bin/env python3
"""EBTOOLS — Pre-render estático para buscadores e IAs.

Genera, a partir de lo que está cargado en Supabase:
  - /producto/<id>.html    una página por producto activo (HTML sin JS)
  - /categoria/<key>.html  una página por categoría con todos sus productos
  - /categoria/<key>/<tipo>.html  una por tipo de producto (textos en textos_tipos.py)
  - /equipamiento/ y /guias/      páginas por rubro y guías (textos en textos_guias.py)
  - /fotos/                copia propia de las fotos: el servidor de Supabase manda
                           "x-robots-tag: none" y Google no puede mostrarlas desde ahí
  - sitemap.xml            todas las URLs públicas, con sus fotos
  - llms.txt               resumen del negocio + catálogo completo para IAs
  - index.html             el bloque de links a categorías del footer

Solo usa la librería estándar de Python 3 (sin instalar nada).

Uso (Mac/Linux):   python3 scripts/prerender.py
Uso (Windows):     py scripts\\prerender.py

También lo corre la GitHub Action .github/workflows/prerender.yml todos los
días y cuando se dispara a mano, así no hace falta acordarse.
"""

import collections
import concurrent.futures
import difflib
import html
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from datetime import date

from ficha import ficha
import usar
import cuadritos
import titulos
from nombres import lindo, slug, tildes
from textos_guias import GUIAS, RUBROS
from textos_tipos import EXTRA, OTROS_NOMBRES, TIPOS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPA = "https://orrvqtrjvzksvgstkjle.supabase.co/rest/v1"
KEY = "sb_publishable_HdN7h-7jwukoaRFIDI6vWg_Nhg7Q1Z5"  # anon/publishable: pública por diseño
BASE = "https://www.ebtools.com.ar"  # con www: ebtools.com.ar redirige acá
WA = "5491171349389"
WA_PRETTY = "+54 9 11 7134-9389"
ML = "https://www.mercadolibre.com.ar/pagina/elbahiense"
IG = "https://www.instagram.com/Ebtools"
TODAY = date.today().isoformat()
YEAR = date.today().year

# Los cuatro cuadros de la portada se eligen en el panel (Portada). Esto es para los que nadie eligió: qué categorías van
# (en este orden) y con qué producto. Si alguna no existe o quedó vacía, se completa con las que más productos tienen.
HERO_CATS = ["gastronomia", "neumaticas", "construccion", "agro"]
HERO_IMG = {"gastronomia": 12, "neumaticas": 21, "construccion": 4, "agro": 16}


def render_img(url, width):
    """URL del endpoint de Supabase que achica la imagen (mismo que usa main.js)."""
    m = re.match(r"^(https://[^/]+\.supabase\.co/storage/v1/)object/(public/.+?)(\?.*)?$", url or "")
    if not m:
        return url
    return f"{m.group(1)}render/image/{m.group(2)}?width={width}&resize=contain&format=webp&quality=82"


def fuente_video(u):
    """Los videos propios van sin su dirección a la vista: los bots (Amazonbot-Video sobre todo) los bajaban enteros varias veces por día y
    se comían la cuota de descarga de Supabase. js/ficha.js arma la dirección cuando alguien llega al video."""
    m = re.match(r"^https://[^/]+\.supabase\.co/storage/v1/object/public/([^?#]+)", u)
    return f'data-video="{html.escape(m[1])}"' if m else f'src="{html.escape(u)}#t=0.1"'


def en_orden(items, campo=None, key=None):
    """Como se eligió en el panel (Orden): los que tienen lugar propio primero; el resto, como en todo el catálogo. Igual que enOrden en js/main.js."""
    sin_tilde = lambda s: unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore")
    return sorted(items, key=lambda p: (((p.get(campo) or {}).get(key) if campo else 0) or 10**9, p.get("sort") or 10**9, sin_tilde(p["name"])))


def cuadros_elegidos(prods, by_cat):
    """{lugar 0-3: (categoría, producto)} según el panel: featured_sort = lugar (1 a 4) * 100 + qué categoría del producto es.
    La misma cuenta está en js/panel.js y js/main.js."""
    out = {}
    for p in prods:
        v, suyas = (p.get("featured_sort") or 0) if p.get("featured") else 0, p.get("cats") or []
        lugar = v // 100 - 1
        if not 0 <= lugar <= 3 or not suyas or not p.get("img"):
            continue
        k = suyas[v % 100] if v % 100 < len(suyas) else suyas[0]
        if by_cat.get(k) and k not in [c for c, _ in out.values()]:
            out[lugar] = (k, p)
    return out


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
    "gastronomia": "Máquinas y herramientas para gastronomía y carnicerías: embutidoras, clipeadoras, atadoras de embutidos, picadoras de carne, cortadoras de fiambre, peladoras y cortadoras de papas, multiprocesadoras, tiernizadores y formadoras de hamburguesas, en versiones manuales, eléctricas e industriales.",
    "construccion": "Herramientas para la construcción: revocadoras neumáticas para proyectar mortero y yeso, y abrochadoras manuales y neumáticas para paneles, cercos, jaulas y gaviones.",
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
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def cut(s, n):
    s = clean(s)
    if len(s) <= n:
        return s
    s = s[: n - 1].rsplit(" ", 1)[0]
    return s.rstrip(" ,.;:-") + "…"


def gancho(p):
    """Lo que distingue a un producto, en una o dos frases: es lo primero que se lee en Google abajo del título."""
    short, descr = clean(p.get("short")), str(p.get("descr") or p.get("short") or "").strip()
    t = re.sub(r"¡[^!]{0,160}!+", " ", short if len(short) >= 40 else clean(descr))
    t = clean(re.sub(r"\s*[•●▪*]\s*|\s[-–]\s", ", ", t)).strip(" ,.-:!")
    t = t.capitalize() if sum(ch.isupper() for ch in t) > len(t) / 2 else t
    return cut(titulos.texto(p["id"], lindo(p["name"]), t), 120)


def wa_link(text):
    return f"https://wa.me/{WA}?text=" + urllib.parse.quote(text)


CAMBIOS = set()  # archivos cuyo contenido cambió en esta corrida
HECHOS = set()   # todos los que se generaron: lo que sobre en las carpetas generadas se borra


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
    HECHOS.add(rel)
    if leer(rel) == content:
        return
    CAMBIOS.add(rel)
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# ---------------------------------------------------------------- fotos
FOTOS = {}  # (id, n, tamaño) -> /fotos/archivo.webp (o .jpg, la de compartir)
PRINCIPALES = {}  # dirección de la página -> su foto
EN_JPG = {}  # /fotos/archivo.webp -> la misma en JPG
TAMANOS = {"g": (900, ""), "c": (400, "-chica")}


def fuentes(p):
    """La foto principal y las demás, sin repetir. (Hay fotos cargadas entre los videos.)"""
    vistas = [p.get("img")] + list(p.get("images") or []) + [u for u in p.get("videos") or [] if re.search(r"\.(?:png|jpe?g|webp)(?:\?|$)", str(u), re.I)]
    return [u for u in dict.fromkeys(vistas) if u and render_img(u, 1) != u][:12]


def para_compartir(carpeta, antes, indice):
    """La foto que se ve al mandar el link de un producto. En JPG, que lo aceptan todos (de WebP, WhatsApp no dice nada), y hecha con
    nuestra copia: antes era la original, y cada pasada del robot de Facebook bajaba 72 MB de Supabase."""
    try:
        from PIL import Image
    except ImportError:
        Image = None  # sin Pillow quedan las que ya estaban; las nuevas salen en WebP hasta la corrida de cada día
    for clave, g in [(k, d) for k, d in indice.items() if k.endswith(":0:g")]:
        nueva, dato = clave[:-1] + "j", {"origen": g["origen"], "archivo": g["archivo"][:-5] + ".jpg"}
        destino = os.path.join(carpeta, dato["archivo"])
        if antes.get(nueva) != dato or not os.path.exists(destino):
            if not Image:
                continue
            with Image.open(os.path.join(carpeta, g["archivo"])) as im:
                im = im.convert("RGBA")
                fondo = Image.new("RGB", im.size, "white")
                fondo.paste(im, mask=im.getchannel("A"))
                fondo.save(destino, "JPEG", quality=80, optimize=True, progressive=True)
        indice[nueva] = dato
        EN_JPG["/fotos/" + g["archivo"]] = "/fotos/" + dato["archivo"]


PROPIAS_JS = """/* EBTOOLS — qué fotos del catálogo ya tienen copia en /fotos. Lo escribe scripts/prerender.py: no tocar a mano.
   Las copias salen de este sitio y el navegador las guarda una semana; las de Supabase duran una hora y gastan la cuota.
   fotoPropia(url, ancho): la copia de esa foto de Supabase, o '' si es nueva y todavía no se copió, o si hace falta en otro tamaño. */
(function () {
  'use strict';
  var L = %s;
  var de = {}, hechas = {};
  Object.keys(L).forEach(function (b) { L[b].split(' ').forEach(function (u, n) { if (u !== '.') de[u] = [b, n]; }); });
  window.fotoPropia = function (url, ancho) {
    var m = /^(https:\\/\\/[^/]+\\.supabase\\.co\\/storage\\/v1\\/)object\\/(public\\/product-images\\/(?:[^?]*\\/)?([0-9a-f]{8})-[0-9a-f]{4}-[^/?]*)$/.exec(url || ''), f = m && de[m[3]];
    if (!f || ancho > 960 || (f[1] && ancho < 400)) return '';  // de las que no son la principal no hay copia chica
    // ?v: si cambian la foto, el archivo se llama igual y el navegador mostraría la anterior
    var r = '/fotos/' + f[0] + (f[1] ? '-' + (f[1] + 1) : ancho > 500 ? '' : '-chica') + '.webp?v=' + m[3];
    hechas[r] = m[1] + 'render/image/' + m[2] + '?width=' + ancho + '&resize=contain&format=webp&quality=80';
    return r;
  };
  // si la copia ya no está, va la de Supabase
  document.addEventListener('error', function (e) {
    var u = e.target.tagName === 'IMG' && hechas[e.target.getAttribute('src')];
    if (u) { e.stopImmediatePropagation(); e.target.removeAttribute('srcset'); e.target.src = u; }
  }, true);
})();
"""


def fotos_propias(indice):
    """js/fotos-propias.js: por cada nombre de archivo, el comienzo del nombre en Supabase de la foto 1, la 2, la 3… ('.' si de esa no hay)."""
    lista = {}
    for clave, d in sorted(indice.items(), key=lambda x: [int(y) for y in x[0].split(":")[:2]]):
        n, t = int(clave.split(":")[1]), clave[-1]
        m = re.fullmatch(r"([0-9a-f]{8})-[0-9a-f]{4}-.*", d["origen"].rsplit("/", 1)[-1])
        if t != "g" or not m or (n == 0 and indice.get(clave[:-1] + "c", {}).get("origen") != d["origen"]):
            continue
        fotos = lista.setdefault(d["archivo"][:-5].removesuffix(f"-{n + 1}" if n else ""), [])
        fotos += ["."] * (n - len(fotos)) + [m[1]]
    return PROPIAS_JS % json.dumps({k: " ".join(v) for k, v in lista.items()}, ensure_ascii=False, separators=(",", ":"))


def bajar_fotos(prods):
    """Guarda en /fotos una copia de cada foto. Solo baja las nuevas o las que cambiaron."""
    carpeta = os.path.join(ROOT, "fotos")
    os.makedirs(carpeta, exist_ok=True)
    antes = json.loads(leer("fotos/indice.json") or "{}")
    indice, pedidos = {}, []
    for p in prods:
        for n, u in enumerate(fuentes(p)):
            for t in ("g", "c") if n == 0 else ("g",):
                clave = f"{p['id']}:{n}:{t}"
                viejo = antes.get(clave)
                archivo = viejo["archivo"] if viejo else f"{p['id']}-{slug(lindo(p['name']))[:70].strip('-')}{f'-{n + 1}' if n else ''}{TAMANOS[t][1]}.webp"
                if viejo and viejo["origen"] == u and os.path.exists(os.path.join(carpeta, archivo)):
                    indice[clave] = viejo
                else:
                    pedidos.append((clave, u, archivo, TAMANOS[t][0] if n == 0 else 700))

    def bajar(x):
        clave, u, archivo, ancho = x
        for _ in range(3):
            try:
                req = urllib.request.Request(render_img(u, ancho), headers={"Accept": "image/webp"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    datos = r.read()
                if datos[:4] == b"RIFF" and datos[8:12] == b"WEBP" and len(datos) < 900_000:
                    with open(os.path.join(carpeta, archivo), "wb") as f:
                        f.write(datos)
                    return clave, {"origen": u, "archivo": archivo}
            except OSError:
                pass
        return clave, None  # esa foto sigue saliendo de Supabase hasta la próxima corrida

    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        for clave, dato in ex.map(bajar, pedidos):
            if dato:
                indice[clave] = dato
    para_compartir(carpeta, antes, indice)
    for clave, d in indice.items():
        i, n, t = clave.split(":")
        FOTOS[(int(i), int(n), t)] = "/fotos/" + d["archivo"]
    usados = {d["archivo"] for d in indice.values()} | {"indice.json"}
    for fn in os.listdir(carpeta):
        if fn not in usados and fn.endswith((".webp", ".jpg")):
            os.remove(os.path.join(carpeta, fn))
    write("fotos/indice.json", json.dumps(dict(sorted(indice.items())), ensure_ascii=False, indent=0) + "\n")
    write("js/fotos-propias.js", fotos_propias(indice))
    print(f"Fotos: {len(indice)} propias, {len(pedidos)} bajadas ahora.")


def foto(p, n=0, t="g"):
    """Dirección de la foto en este sitio; si todavía no se pudo copiar, la de Supabase."""
    return FOTOS.get((p["id"], n, t)) or render_img((fuentes(p) or [p.get("img")])[n] or "/assets/logo.png", TAMANOS[t][0])


def absoluta(u):
    return BASE + u if u.startswith("/") else u


def principal(u):
    """La foto de la página, para Google y para cuando se comparte: tiene que ser la misma en los dos lados, así Google no duda cuál mostrar."""
    return absoluta(EN_JPG.get(u, u))


def foto_ld(u, nombre=""):
    return {"primaryImageOfPage": {"@type": "ImageObject", "url": principal(u), **({"caption": nombre, "creditText": "EBTOOLS"} if nombre else {})}}


def con_ebtools(nombre):
    return nombre if "EBTOOLS" in nombre else f"{nombre} - EBTOOLS"


# ---------------------------------------------------------------- estilos
CSS = """
:root{--o:#F47B20;--ot:#b4510a;--b:#16181c;--g5:#5f5f5f;--l:0 0 0 1px rgba(0,0,0,.08)}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Inter',system-ui,sans-serif;color:var(--b);background:#f6f6f6;line-height:1.6;-webkit-font-smoothing:antialiased}
a{color:inherit}a:focus-visible{outline:3px solid #f7b27c;outline-offset:2px}
.crumb{max-width:1180px;margin:0 auto;padding:22px 5% 0;font-size:.9rem;color:var(--g5)}
.crumb:has(+.doc){max-width:760px}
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
.facts li::before{content:"";flex:none;width:9px;height:9px;margin:.5em 3px 0;background:#ff9728;rotate:43deg}.facts li:nth-child(even)::before{background:#ffb901}.facts li:nth-child(4n+3)::before{background:#ff7314}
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
.fotos{position:sticky;top:88px}.fotos .ph{position:relative;top:0}
.mini{display:flex;gap:10px;margin-top:12px;list-style:none}
.mini button{width:76px;height:76px;padding:6px;border:0;border-radius:12px;background:#fff;box-shadow:var(--l);cursor:pointer}
.mini button:hover,.mini button:focus-visible{box-shadow:0 0 0 2px var(--o)}
.mini img{width:100%;height:100%;object-fit:contain;display:block}
h2 .todos{font-size:.95rem;font-weight:600;letter-spacing:0;color:var(--ot);margin-left:12px;text-decoration:none;white-space:nowrap}h2 .todos:hover{text-decoration:underline}
h2 a{text-decoration:none}h2 a:hover{text-decoration:underline}
.sub{color:#444;max-width:68ch;margin:-6px 0 18px}
.intro p a,.doc p a,.doc li a,.doc td a,.sub a{color:var(--ot);text-underline-offset:3px}
.guia{display:block;max-width:680px;text-decoration:none;background:#fff;box-shadow:var(--l);border-radius:16px;padding:16px 18px;height:100%}
.guia:hover{box-shadow:0 0 0 1.5px var(--b)}
.guia b{display:block;line-height:1.35}.guia span{display:block;color:var(--g5);font-size:.93rem;margin-top:4px}
.lista{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:14px;list-style:none}
.doc{max-width:760px;margin:0 auto;padding:18px 5% 44px}
.doc p,.doc ul,.doc ol{color:#333;font-size:1.06rem;margin-bottom:16px}.doc ul,.doc ol{padding-left:22px}.doc li{margin-bottom:8px}
.doc h2{font-size:1.4rem;margin:34px 0 12px}
.doc .resumen{background:#fff;box-shadow:var(--l);border-radius:16px;padding:18px 20px;font-size:1.1rem;color:var(--b)}
.doc .fecha{color:var(--g5);font-size:.9rem;margin:-8px 0 18px}
.tabla{overflow-x:auto;margin:0 0 18px;background:#fff;box-shadow:var(--l);border-radius:16px}
.tabla table{width:100%;border-collapse:collapse;font-size:.98rem}.tabla th,.tabla td{text-align:left;padding:11px 16px;border-top:1px solid #eee;vertical-align:top}.tabla thead th{border-top:0;color:var(--g5);font-size:.88rem}
footer{background:#16181c;padding:36px 5%;color:#c9c9cc;font-size:.92rem;display:flex;flex-wrap:wrap;gap:14px 28px;justify-content:space-between}
footer a{color:#c9c9cc}
footer nav{display:flex;flex-wrap:wrap;gap:8px 18px}
footer nav a{text-decoration:none}footer a:hover{color:#fff}
.ver-tipo{margin-top:16px}.corta-tipo li:nth-child(n+5){display:none}
@media(min-width:761px) and (max-width:986px){.corta-tipo li:nth-child(5),.corta-tipo li:nth-child(6){display:list-item}}
@media(max-width:760px){.chips:not(.abierto) .extra,.chips.abierto .mas{display:none}.chips .mas{display:block}.tipos{padding:14px}.tipos .chips{gap:6px}.tipos .chips a{padding:4px 11px;font-size:.84rem;line-height:1.25}.chips .mas button{min-height:38px;padding:0 6px;border:0;background:none;color:var(--ot);font:700 .84rem 'Inter',system-ui,sans-serif;text-decoration:underline;text-underline-offset:3px;cursor:pointer}.wrap{grid-template-columns:minmax(0,1fr);gap:22px;padding-top:14px}.ph,.fotos{position:static}.doc{padding-top:12px}.tabla th,.tabla td{padding:10px 12px}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.card span{padding:10px 12px 14px;font-size:.9rem}.btn{flex:1 1 100%}footer{padding-bottom:96px}}
"""


PLAY = '<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15l12.5-7.5z"/></svg>'
CUENTA_JS = "".join(f'\n<script src="/js/{a}" defer></script>' for a in ("config.js?v=21", "analytics.js?v=26"))  # en todas: una consulta puede salir de cualquier página
FICHA_JS = CUENTA_JS + "".join(f'\n<script src="/js/{a}" defer></script>' for a in ("consulta.js?v=3", "visor.js?v=2", "ficha.js?v=2", "usar.js?v=6"))
CHIP_EXTRA = ' class="extra"'


def head(title, desc, url, image, og_type, ld_obj, extra=""):
    title = titulos.con_marca(title)
    PRINCIPALES[url] = image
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
  <link rel="stylesheet" href="/css/chrome.css?v=10">
  <style>{CSS}</style>{extra}
  <script type="application/ld+json">{ld(ld_obj)}</script>
</head>
<body class="has-navbar">
<nav class="navbar" id="navbar">
  <a class="nav-logo" href="/" aria-label="EBTOOLS inicio">
    <img src="/assets/logo-ebtools.svg" alt="EBTOOLS Herramientas" width="175" height="36">
  </a>
  <ul class="nav-menu" id="nav-menu">
    <li><a href="/#inicio">Inicio</a></li>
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
  <a class="nav-buscar" href="/#buscar" aria-label="Buscar productos"><svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg></a>
  <button class="nav-toggle" id="nav-toggle" aria-label="Menú" aria-controls="nav-menu" aria-expanded="false">
    <span></span><span></span><span></span>
  </button>
</nav>
"""


def foot(cats, extra=CUENTA_JS):
    links = " ".join(f'<a href="/categoria/{e(c["key"])}">{e(c["label"])}</a>' for c in cats)
    return f"""  <footer>
    <nav aria-label="Categorías">{links}</nav>
    <nav aria-label="Por rubro">{" ".join(f'<a href="/equipamiento/{x["slug"]}">{e(x["label"])}</a>' for x in RUBROS)}</nav>
    <span>&copy; {YEAR} EBTOOLS Herramientas &mdash; importador directo en Argentina &middot; tambi&eacute;n <a href="{ML}" rel="noopener">El Bahiense en MercadoLibre</a>.</span>
    <span><a href="/catalogo">Todos los productos</a> &middot; <a href="/guias">Guías</a> &middot; <a href="/preguntas-frecuentes">Preguntas frecuentes</a> &middot; <a href="/privacidad">Privacidad</a> &middot; <a href="/terminos">T&eacute;rminos</a></span>
  <div class="pie-legal">
    <a class="btn-arrepentimiento" href="/arrepentimiento">Botón de arrepentimiento</a>
    <span>El Bahiense S.A.I.C. · CUIT 30-53918840-9</span>
    <span>Dirección General de Defensa y Protección al Consumidor. Para consultas y/o denuncias, <a href="https://buenosaires.gob.ar/tramites/denuncia-online-defensa-al-consumidor" target="_blank" rel="noopener">ingrese aquí</a>.</span>
  </div>
  </footer>
<a href="{WA_GENERAL}" target="_blank" rel="noopener" class="wa-float" aria-label="Consultanos por WhatsApp">
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51a12.8 12.8 0 00-.57-.01c-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
  <span class="wa-float-label">Consultanos</span>
</a>
<script src="/js/fotos.js?v=3" defer></script>{extra}
<script src="/js/chrome.js?v=1" defer></script>
</body>
</html>
"""


ORG_REF = {"@id": f"{BASE}/#organization"}
SELLER = {"@type": "Organization", "@id": f"{BASE}/#organization", "name": "EBTOOLS", "url": f"{BASE}/"}


def card(p):
    return (f'<li><a class="card" href="/producto/{p["id"]}">'
            f'<img src="{e(foto(p, 0, "c"))}" alt="{e(lindo(p["name"]))}" loading="lazy" decoding="async" width="300" height="258">'
            f'<span>{e(lindo(p["name"]))}</span></a></li>')


def por_numero(items):
    """Los discos y cuchillas ordenados como se piden: primero el número de la picadora y después el agujero."""
    juegos = {}
    for p in items:
        m = re.search(r"N° (\d+) - ([\d,]+) mm", lindo(p["name"]))
        if m:
            juegos.setdefault(int(m[1]), []).append((float(m[2].replace(",", ".")), m[2], p["id"]))
    diametro = {22: "82 mm", 32: "100 mm", 42: "130 mm"}  # los mismos de la guía qué disco de picadora usar
    filas = "".join(f'<tr><td>N° {n}</td><td>{"cerca de " + diametro[n] if n in diametro else "—"}</td><td>{", ".join(f"""<a href="/producto/{i}">{t}&nbsp;mm</a>""" for _, t, i in sorted(js))}</td></tr>'
                    for n, js in sorted(juegos.items()))
    return (f'  <section class="section">\n    <h2>Elegí por el número de tu picadora</h2>\n    <div class="tabla"><table><thead><tr><th>Picadora</th><th>Diámetro del disco</th>'
            f'<th>Agujeros que hay</th></tr></thead><tbody>{filas}</tbody></table></div>\n  </section>\n') if filas else ""


def migas(*pasos):
    """Ruta de la página: (texto, url) de cada paso; el último va sin enlace."""
    pasos = [("Inicio", "/")] + list(pasos)
    h = " &rsaquo; ".join(e(n) if i == len(pasos) - 1 else f'<a href="{u}">{e(n)}</a>' for i, (n, u) in enumerate(pasos))
    j = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(pasos)]}
    return f'  <div class="crumb">{h}</div>\n', j


def faq_ld(faqs):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}


def faq_seccion(faqs, antes=""):
    return ('  <section class="section faq">\n    <h2>Preguntas frecuentes</h2>\n    ' + antes
            + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faqs) + "\n  </section>\n")


def boton_wa(tema):
    msg = f"¡Hola, EBTOOLS! Vengo desde su sitio web y quiero consultar sobre {tema}. ¿Me podrían dar información sobre precios y stock? ¡Gracias!"
    return (f'<div class="cta">\n      <a class="btn btn-wa" href="{e(wa_link(msg))}" target="_blank" rel="noopener">Consultar por WhatsApp</a>\n'
            f'      <a class="btn btn-ghost" href="{ML}" target="_blank" rel="noopener">Ver en MercadoLibre</a>\n    </div>')


def tarjeta_guia(g):
    return f'<a class="guia" href="/guias/{g["slug"]}"><b>{e(g["h1"])}</b><span>{e(g["corto"])}</span></a>'


# Cuchillas, clips, boquillas y demás van después de las máquinas
ACCESORIO = re.compile(r"^(cuchilla y disco|clips|manija|\d+ boquillas|resorte|juego de discos|manguera para revocadoras|manguera de repuesto|repuesto|cinta|mastique|pasta|mangas|kit de rollos)", re.I)


def maquinas_primero(ps):
    return sorted(ps, key=lambda p: bool(ACCESORIO.match(p["name"].strip())))


def main():
    print("Descargando catálogo de Supabase...")
    cats = fetch("categories?select=key,label,sort&order=sort,key")
    subs = fetch("subcategories?select=key,cat,label,sort&order=sort,key")
    prods = fetch("products?select=id,name,cats,subcats,img,short,descr,images,videos,availability,sort,cat_order,subcat_order,featured,featured_sort&active=eq.true&order=sort,id")
    for p in prods:  # la marca de las cuchillas no se nombra
        p["descr"] = re.sub(r"(autoafilables) Salvador\b", r"\1", p.get("descr") or "")
    if not prods or not cats:
        sys.exit("Supabase devolvió el catálogo vacío; no se toca nada.")
    # corre sola: si de golpe falta más de la mitad del catálogo, es más probable un error que una decisión
    hay = len([f for f in os.listdir(os.path.join(ROOT, "producto")) if f.endswith(".html")]) if os.path.isdir(os.path.join(ROOT, "producto")) else 0
    if hay > 20 and len(prods) < hay / 2 and "--forzar" not in sys.argv:
        sys.exit(f"Hay {hay} páginas y llegaron solo {len(prods)} productos; no se toca nada. Si está bien, correlo con --forzar.")

    for s in subs:
        s["label"] = tildes(s["label"])
    cat_map = {c["key"]: c for c in cats}
    sub_map = {s["key"]: s for s in subs}
    prods = en_orden(prods)
    by_cat = {c["key"]: en_orden([p for p in prods if c["key"] in (p.get("cats") or [])], "cat_order", c["key"]) for c in cats}
    cats = [c for c in cats if by_cat[c["key"]]]  # sin categorías vacías
    bajar_fotos(prods)

    # ------------------------------------------------------------ tipos de producto
    tipos = {}  # key -> todo lo de su página
    for x in EXTRA:
        ps = [p for p in by_cat.get(x["cat"], []) if re.search(x["nombre"], p["name"].strip(), re.I)]
        tipos[x["key"]] = {"key": x["key"], "cat": x["cat"], "label": x["label"], "items": ps, "extra": True}
    for s in subs:
        if s["cat"] in by_cat:
            tipos[s["key"]] = {"key": s["key"], "cat": s["cat"], "label": s["label"], "extra": False,
                               "items": en_orden([p for p in by_cat[s["cat"]] if s["key"] in (p.get("subcats") or [])], "subcat_order", s["key"])}
    for k, x in tipos.items():
        x["txt"] = TIPOS.get(k, {})
        x["slug"] = x["txt"].get("slug") or slug(x["label"])
        x["nombre"] = x["label"] if x["extra"] else x["txt"].get("h1", x["label"]).split(" para ")[0].split(" de chorizos")[0]
        # con un solo producto la página sería igual a la del producto
        x["url"] = f"/categoria/{x['cat']}/{x['slug']}" if len(x["items"]) > 1 else f"/producto/{x['items'][0]['id']}" if x["items"] else ""
    tipos = {k: x for k, x in tipos.items() if x["items"]}
    con_pagina = {k: x for k, x in tipos.items() if len(x["items"]) > 1}
    guias = {g["slug"]: g for g in GUIAS}
    por_id = {p["id"]: p for p in prods}

    def enlaces(texto):
        """[[s:key|texto]] y compañía -> enlace, si el destino existe."""
        def uno(m):
            tipo, a, txt = m.groups()
            url = {"s": lambda: tipos.get(a, {}).get("url"), "p": lambda: int(a) in por_id and f"/producto/{a}",
                   "g": lambda: a in guias and f"/guias/{a}", "r": lambda: any(x["slug"] == a for x in RUBROS) and f"/equipamiento/{a}",
                   "c": lambda: a in cat_map and by_cat.get(a) and f"/categoria/{a}"}[tipo]()
            return f'<a href="{url}">{txt}</a>' if url else txt
        return re.sub(r"\[\[([spgrc]):([^|\]]+)\|([^\]]+)\]\]", uno, texto)

    def tipo_de(p):
        """El tipo más específico que tiene página propia."""
        propios = [x for x in con_pagina.values() if p in x["items"]]
        return next((x for x in propios if x["extra"]), None) or next((x for k in (p.get("subcats") or []) for x in propios if x["key"] == k), None)

    # el mismo producto cargado dos veces: Google tiene que ver uno solo
    plano = lambda p: re.sub(r"\W+", " ", str(p.get("descr") or "").lower()).strip()
    repetido, gemelos = {}, {}
    for p in sorted(prods, key=lambda p: (not plano(p), p["id"])):
        k = re.sub(r"\W+", " ", lindo(p["name"]).lower())
        igual = next((q for q in gemelos.get(k, []) if not plano(p) or difflib.SequenceMatcher(None, plano(p), plano(q)).ratio() > .95), None)
        if igual:
            repetido[p["id"]] = igual["id"]
        else:
            gemelos.setdefault(k, []).append(p)
    mellizos = {p["id"] for ps in gemelos.values() if len(ps) > 1 for p in ps}

    # las fotos que usan las guías, por su ruta en el catálogo: (grande, chica)
    por_ruta = {}
    for q in prods:
        for n, u in enumerate(fuentes(q)):
            if (q["id"], n, "g") in FOTOS and "/public/" in u:
                por_ruta.setdefault(u.split("/public/")[1], (foto(q, n), FOTOS.get((q["id"], n, "c")) or foto(q, n)))
    foto_de = lambda ruta: por_ruta.get(ruta)

    # ------------------------------------------------------------ productos
    active_ids = set()
    ganchos = collections.Counter(gancho(p) for p in prods)
    for p in prods:
        pid = p["id"]
        active_ids.add(pid)
        name = lindo(p["name"])
        tipo = tipo_de(p)
        descr = str(p.get("descr") or p.get("short") or "").strip()
        short = clean(p.get("short"))
        pcats = [cat_map[k] for k in (p.get("cats") or []) if k in cat_map]
        psubs = [sub_map[k] for k in (p.get("subcats") or []) if k in sub_map]
        primary = pcats[0] if pcats else None
        url = f"{BASE}/producto/{repetido.get(pid, pid)}"
        img = p.get("img") or f"{BASE}/assets/logo.png"
        fotos_p = [foto(p, n) for n in range(len(fuentes(p)))] or [img]
        images = [absoluta(u) for u in fotos_p]
        grandes_p = [render_img(u, 1600) for u in fuentes(p)] or [img]  # para verlas a pantalla completa (js/visor.js)

        # el nombre ya está en el título: va adelante solo si otro producto tiene el mismo texto
        lead, garantia = gancho(p), not titulos.SIN_GARANTIA.match(name)
        meta = titulos.con_motivos(lead if lead and ganchos[lead] == 1 else cut(f"{name}. {lead}", 120), garantia, (p.get("availability") or "available") == "available")
        cola = f" (EBT-{pid})" if pid in mellizos else ""
        title = titulos.de_producto(pid, name) or cut(name, 68 - len(cola)) + cola
        kind = tipo["nombre"] if tipo else psubs[0]["label"] if psubs else (primary["label"] if primary else "Herramientas")

        # relacionados: los del mismo tipo; si son pocos, se suman de la categoría y el título lo dice
        tipos_p, cats_p = set(p.get("subcats") or []), set(p.get("cats") or [])
        rel = [q for q in prods if q["id"] != pid and tipos_p & set(q.get("subcats") or [])]
        mismo_tipo = len(rel) >= 3
        if not mismo_tipo:
            rel += [q for q in prods if q["id"] != pid and q not in rel and cats_p & set(q.get("cats") or [])]
        medidas_html, hermanos = usar.elegir(p, prods, lambda q: foto(q, 0, "c"))
        titulo_va, van = usar.guias().con_que_va(p, prods)
        van = [q for q in van if q["id"] != pid and q["id"] not in hermanos][:8]
        ya = hermanos | {q["id"] for q in van}
        mio = usar.guias().tipo(p)  # primero los que son lo mismo; después, los demás de la categoría
        rel = sorted((q for q in rel if q["id"] not in ya), key=lambda q: usar.guias().tipo(q) != mio)[:8]
        va_html = f'  <section class="section">\n    <h2>{e(titulo_va)}</h2>\n    <ul class="grid">{"".join(card(q) for q in van)}</ul>\n  </section>\n' if van else ""
        usar_html = usar.seccion(p, prods, foto_de, name)

        pasos = [(cat_map[tipo["cat"]]["label"], f"/categoria/{tipo['cat']}"), (tipo["nombre"], tipo["url"])] if tipo else (
            [(primary["label"], f"/categoria/{primary['key']}")] if primary else [])
        crumb_html, crumb_ld = migas(*pasos, (name, url[len(BASE):]))

        # No va como "Product": Google lo da por inválido si no tiene precio, reseñas o puntaje, y acá no se publican.
        ficha_ld = {
            "@type": "ItemPage", "@id": f"{url}#page", "url": url, "name": name, "description": cut(descr, 4900), "inLanguage": "es-AR",
            "image": images[:8], **foto_ld(fotos_p[0], con_ebtools(name)),
            "keywords": ", ".join([c["label"] for c in pcats[:1]] + [s["label"] for s in psubs[:1]]) or "Herramientas",
            "about": {"@type": "Thing", "name": name, "identifier": f"EBT-{pid}"},
            "isPartOf": {"@id": f"{BASE}/#website"}, "publisher": SELLER,
        }
        ld_obj = {"@context": "https://schema.org", "@graph": [
            ficha_ld,
            crumb_ld,
        ]}

        cat_html = " &middot; ".join(f'<a href="/categoria/{e(c["key"])}">{e(c["label"])}</a>' for c in pcats) or "Productos"
        if tipo:
            cat_html = f'<a href="{tipo["url"]}">{e(tipo["nombre"])}</a>'
        avail = p.get("availability") or "available"
        avail_txt = {"available": "Disponible (consultá stock por WhatsApp)",
                     "on_request": "Bajo pedido", "out_of_stock": "Sin stock por el momento (consultá reingreso)"}.get(avail, "Consultá disponibilidad")
        msg = f"Hola EBTOOLS! Me interesa el producto: *{name}*. ¿Me podrían dar información y precio? Gracias!\n{BASE}/producto/{pid}"
        guia = guias.get((tipo or {}).get("txt", {}).get("guia"))
        guia_html = f'<div style="margin-top:22px">{tarjeta_guia(guia)}</div>' if guia else ""
        intro, tabla, resto = ficha(descr, name)
        tabla = f'<div class="ficha-datos"><h2>Datos técnicos</h2>{tabla}</div>' if tabla else ""
        texto = f'<div class="ficha-texto">{intro}{resto}</div>' if intro or resto else ""
        detalle = f'  <section class="section ficha{"" if tabla and texto else " ficha-sola"}">\n    {tabla}\n    {texto}\n  </section>\n' if tabla or texto else ""

        # galería: fotos y después videos. Se pasa con el dedo sin JavaScript; js/ficha.js le suma flechas, miniaturas y pantalla completa
        videos = [u for u in p.get("videos") or [] if re.search(r"\.(?:mp4|webm|mov)(?:\?|$)", str(u), re.I)]
        yts = [m[1] for u in p.get("videos") or [] if (m := re.search(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})", str(u)))]
        tira = "".join(f'<li class="ph"><img src="{e(u)}" data-grande="{e(grandes_p[n])}" alt="{e(name + f", foto {n + 1}" if n else con_ebtools(name))}" {"fetchpriority=" + chr(34) + "high" + chr(34) if n == 0 else "loading=" + chr(34) + "lazy" + chr(34)} decoding="async" width="600" height="540"></li>' for n, u in enumerate(fotos_p))
        tira += "".join(f'<li class="ph ph-video"><video {fuente_video(u)} preload="none" controls playsinline aria-label="Video de {e(name)}"></video></li>' for u in videos)
        tira += "".join(f'<li class="ph ph-video"><button type="button" class="yt" data-yt="{y}" aria-label="Ver el video de {e(name)}"><img src="https://i.ytimg.com/vi/{y}/hqdefault.jpg" alt="" loading="lazy" decoding="async" width="480" height="360">{PLAY}</button></li>' for y in yts)
        total = len(fotos_p) + len(videos) + len(yts)
        mini = "".join(f'<li><button type="button" aria-label="Foto {n + 1}"><img src="{e(u)}" alt="" loading="lazy" decoding="async" width="64" height="64"></button></li>' for n, u in enumerate(fotos_p))
        mini += "".join(f'<li><button type="button" class="mini-video" aria-label="Video{f" {n + 1}" if n else ""}">{PLAY}</button></li>' for n in range(len(videos) + len(yts)))

        related_html = ""
        if rel:
            titulo_rel = (f'Más {e(kind[0].lower() + kind[1:])}<a class="todos" href="{tipo["url"]}">Ver todos</a>' if tipo else f"Otros productos de {e(kind)}") if mismo_tipo else (
                f'Otros productos de {e(primary["label"])}<a class="todos" href="/categoria/{e(primary["key"])}">Ver todos</a>' if primary else "Otros productos")
            related_html = f"""  <section class="section">
    <h2>{titulo_rel}</h2>
    <ul class="grid">{''.join(card(q) for q in rel)}</ul>
  </section>
"""
        page = head(title, meta, url, principal(fotos_p[0]), "product", ld_obj, '\n  <link rel="stylesheet" href="/css/ficha.css?v=4">\n  <link rel="stylesheet" href="/css/usar.css?v=3">') + crumb_html + f"""  <main class="wrap" id="ficha" data-id="{pid}" data-nombre="{e(name)}">
    <div class="fotos">
      <div class="marco">
        <ul class="tira" id="tira" tabindex="0" aria-label="Fotos y videos">{tira}</ul>
        {f'<span class="cuenta" aria-hidden="true">1 / {total}</span>' if total > 1 else ''}
      </div>
      {f'<ul class="mini">{mini}</ul>' if total > 1 else ''}
    </div>
    <div class="info">
      <div class="cat">{cat_html}</div>
      <h1>{e(name)}</h1>
      {f'<p class="corta">{e(short)}</p>' if short else ''}
      <div class="cta">
        <a class="btn btn-wa" href="{e(wa_link(msg))}" target="_blank" rel="noopener">Consultar por WhatsApp</a>
        <button type="button" class="btn btn-ghost" data-consult-id="{pid}" hidden>+ Agregar a mi consulta</button>
      </div>
      <a class="opiniones" href="{ML}" target="_blank" rel="noopener">
        <span class="opiniones-ml"><img src="/assets/mercadolibre.png" alt="" width="134" height="34" loading="lazy" decoding="async"></span>
        <span class="opiniones-txt"><b>Ver opiniones en MercadoLibre</b><span>Tienda El Bahiense · MercadoLíder</span></span>
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg>
      </a>
      <ul class="facts">
        <li>{e(avail_txt)}</li>
        <li>Importador directo</li>
        <li>Envío a todo el país: llega en 24 a 72 h, según la zona</li>
        <li>{"Con garantía (condiciones según el producto) y factura" if garantia else "Factura"} A o B</li>
        <li>Venta a particulares y comercios</li>
        <li>Precio y stock por WhatsApp {WA_PRETTY}</li>
      </ul>
      {guia_html}
    </div>
  </main>
{usar_html}{medidas_html}{detalle}{va_html}{related_html}""" + foot(cats, FICHA_JS)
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

    def pagina(rel, title, meta, img, og, grafo, cuerpo):
        write(rel + ".html", head(title, meta, f"{BASE}/{rel}", principal(img), og, {"@context": "https://schema.org", "@graph": grafo}) + cuerpo + foot(cats))

    def coleccion(rel, title, meta, about, items):
        url = f"{BASE}/{rel}"
        return {"@type": "CollectionPage", "@id": f"{url}#page", "url": url, "name": title, "description": meta, "inLanguage": "es-AR",
                "isPartOf": {"@id": f"{BASE}/#website"}, "about": about, "provider": ORG_REF, **foto_ld(foto(items[0])),
                "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/producto/{p['id']}", "name": lindo(p["name"])} for i, p in enumerate(items)]}}
    unicos = lambda ps: [p for p in ps if p["id"] not in repetido]

    # ------------------------------------------------------------ una página por tipo
    for k, x in con_pagina.items():
        txt, items, c = x["txt"], maquinas_primero(unicos(x["items"])), cat_map[x["cat"]]
        rel = x["url"].strip("/")
        h1 = txt.get("h1") or x["label"]
        title = txt.get("title") or cut(f"{x['label']} en Argentina | EBTOOLS", 68)
        meta = titulos.con_motivos(txt.get("meta") or f"{h1}: {len(items)} modelos para comparar.")
        intro = txt.get("intro") or [f"{h1} en EBTOOLS, importador directo. Tenemos {len(items)} modelos y enviamos a todo el país. Consultá precio y stock por WhatsApp."]
        maq = [p for p in items if not ACCESORIO.match(p["name"].strip())]
        acc = [p for p in items if ACCESORIO.match(p["name"].strip())]
        secciones = f'  <section class="section">\n    <ul class="grid">{"".join(card(p) for p in maq or acc)}</ul>\n  </section>\n'
        if maq and acc:
            secciones += f'  <section class="section">\n    <h2>Repuestos y accesorios</h2>\n    <ul class="grid">{"".join(card(p) for p in acc)}</ul>\n  </section>\n'
        if k == "cuchillas-y-discos":
            secciones = por_numero(items) + secciones
        faqs = txt.get("faq") or []
        g = guias.get(txt.get("guia"))
        hermanos = [y for y in con_pagina.values() if y["cat"] == x["cat"] and y is not x]
        rubros = [r for r in RUBROS if any(k in b[2] for b in r["bloques"])]
        miga, miga_ld = migas((c["label"], f"/categoria/{x['cat']}"), (x["nombre"], x["url"]))
        pagina(rel, title, meta, foto(items[0]), "website",
               [coleccion(rel, title, meta, h1, items), miga_ld] + ([faq_ld(faqs)] if faqs else []),
               miga + f"""  <header class="intro">
    <div class="cat"><a href="/categoria/{x['cat']}">{e(c['label'])}</a></div>
    <h1>{e(h1)}</h1>
    {"".join(f"<p>{enlaces(i)}</p>" for i in intro)}{f"<p>También se busca como {e(OTROS_NOMBRES[k])}.</p>" if k in OTROS_NOMBRES else ""}
    {boton_wa(x['nombre'][0].lower() + x['nombre'][1:])}
  </header>
{secciones}"""
               + (f'  <section class="section">\n    <h2>Antes de elegir</h2>\n    {tarjeta_guia(g)}\n  </section>\n' if g else "")
               + (faq_seccion(faqs) if faqs else "")
               + (f'  <section class="section">\n    <h2>Más en {e(c["label"])}</h2>\n    <ul class="chips">{"".join(f"""<li><a href="{y["url"]}">{e(y["nombre"])}</a></li>""" for y in hermanos)}</ul>\n  </section>\n' if hermanos else "")
               + (f'  <section class="section">\n    <h2>Se usa en</h2>\n    <ul class="chips">{"".join(f"""<li><a href="/equipamiento/{r["slug"]}">{e(r["label"])}</a></li>""" for r in rubros)}</ul>\n  </section>\n' if rubros else ""))

    # ------------------------------------------------------------ una página por rubro
    for r in RUBROS:
        rel, vistos, bloques = f"equipamiento/{r['slug']}", [], ""
        for titulo, texto, claves in r["bloques"]:
            xs = [tipos[k] for k in claves if k in tipos]
            if not xs:
                continue
            cupo, muestra = max(2, 8 // len(xs)), []
            for x in xs:
                muestra += [p for p in maquinas_primero(unicos(x["items"])) if p not in vistos and p not in muestra][:cupo]
            vistos += muestra
            cuenta = lambda x: f" ({len(unicos(x['items']))})" if len(x["items"]) > 1 else ""
            chips = "".join(f'<li><a href="{x["url"]}">{e(x["nombre"])}{cuenta(x)}</a></li>' for x in xs)
            bloques += (f'  <section class="section">\n    <h2>{e(titulo)}</h2>\n    <p class="sub">{enlaces(texto)}</p>\n'
                        f'    <ul class="grid">{"".join(card(p) for p in muestra)}</ul>\n    <ul class="chips">{chips}</ul>\n  </section>\n')
        gs = [guias[g] for g in r["guias"] if g in guias]
        miga, miga_ld = migas(("Equipamiento por rubro", "/equipamiento"), (r["label"], "/" + rel))
        meta = titulos.con_motivos(r["meta"])
        pagina(rel, r["title"], meta, foto(vistos[0]), "website", [coleccion(rel, r["title"], meta, r["h1"], vistos), miga_ld],
               miga + f"""  <header class="intro">
    <div class="cat"><a href="/equipamiento">Equipamiento por rubro</a></div>
    <h1>{e(r['h1'])}</h1>
    <p>{enlaces(r['intro'])}</p>
    {boton_wa("equipamiento para " + r['label'].lower())}
  </header>
{bloques}"""
               + (f'  <section class="section">\n    <h2>Guías para elegir</h2>\n    <ul class="lista">{"".join(f"<li>{tarjeta_guia(g)}</li>" for g in gs)}</ul>\n  </section>\n' if gs else "")
               + f'  <section class="section">\n    <h2>Otros rubros</h2>\n    <ul class="chips">{"".join(f"""<li><a href="/equipamiento/{o["slug"]}">{e(o["label"])}</a></li>""" for o in RUBROS if o is not r)}</ul>\n  </section>\n')

    # ------------------------------------------------------------ guías
    for g in GUIAS:
        rel, xs = f"guias/{g['slug']}", [tipos[k] for k in g["tipos"] if k in tipos]
        muestra = []
        for x in xs:
            muestra += [p for p in maquinas_primero(unicos(x["items"])) if p not in muestra][:max(2, 8 // len(xs))]
        img = foto(muestra[0])
        miga, miga_ld = migas(("Guías", "/guias"), (g["h1"], "/" + rel))
        art = {"@type": "Article", "@id": f"{BASE}/{rel}#article", "headline": cut(g["h1"], 108), "description": g["meta"], "image": [absoluta(img)],
               "datePublished": g["fecha"], "dateModified": g.get("cambio", g["fecha"]), "inLanguage": "es-AR", "author": SELLER, "publisher": SELLER,
               "mainEntityOfPage": f"{BASE}/{rel}", "about": [x["nombre"] for x in xs]}
        otras = [o for o in GUIAS if o is not g]
        otras = sorted(otras, key=lambda o: not set(o["tipos"]) & set(g["tipos"]))[:4]
        a, m, d = g.get("cambio", g["fecha"]).split("-")
        pagina(rel, g["title"], g["meta"], img, "article", [art, miga_ld], miga + f"""  <article class="doc">
    <h1>{e(g['h1'])}</h1>
    <p class="fecha">Actualizada el {int(d)}/{int(m)}/{a}</p>
{re.sub(r'(?<=<td>)([^<]{1,8})(?=</td>)', lambda m: m[1].replace(' ', '&nbsp;'), enlaces(g['cuerpo'])).strip()}
    <h2>¿Te ayudamos a elegir?</h2>
    <p>Contanos qué necesitás y te decimos qué modelo te sirve, con precio y stock.</p>
    {boton_wa(xs[0]['nombre'][0].lower() + xs[0]['nombre'][1:])}
  </article>
  <section class="section">
    <h2>Productos de esta guía</h2>
    <ul class="grid">{"".join(card(p) for p in muestra)}</ul>
    <ul class="chips">{"".join(f'<li><a href="{x["url"]}">{e(x["nombre"])}</a></li>' for x in xs)}</ul>
  </section>
  <section class="section">
    <h2>Otras guías</h2>
    <ul class="lista">{"".join(f"<li>{tarjeta_guia(o)}</li>" for o in otras)}</ul>
  </section>
""")

    # ------------------------------------------------------------ catálogo entero, con fotos
    # la portada arma los productos en el navegador: quien no ejecuta JavaScript (ChatGPT, por ejemplo) no veía ninguna foto nuestra
    miga, miga_ld = migas(("Todos los productos", "/catalogo"))
    vistos, grupos = set(), []
    for c in sorted(cats, key=lambda c: -len(by_cat[c["key"]])):
        ps = [p for p in unicos(by_cat[c["key"]]) if p["id"] not in vistos]
        vistos |= {p["id"] for p in ps}
        if ps:
            grupos.append((c, ps))
    todos = [p for _, ps in grupos for p in ps]
    t_, m_ = f"Los {len(todos)} productos de EBTOOLS, con fotos", "Todas las máquinas y herramientas de EBTOOLS, con su foto. Importador directo en Argentina. En MercadoLibre, la tienda oficial es El Bahiense."
    lista = coleccion("catalogo", t_, m_, "Productos de EBTOOLS", todos)
    for x, p in zip(lista["mainEntity"]["itemListElement"], todos):
        x["image"] = principal(foto(p))
    pagina("catalogo", t_, m_, foto(por_id.get(12) or prods[0]), "website", [lista | foto_ld(foto(por_id.get(12) or prods[0])), miga_ld],
        miga + f"""  <header class="intro">
    <h1>Todos los productos</h1>
    <p>Los {len(todos)} productos de EBTOOLS. Tocá uno para ver los datos técnicos, más fotos y cómo se usa.</p>
    <p>En MercadoLibre, nuestra tienda oficial es <a href="{ML}" rel="noopener">El Bahiense</a>. Lo que publican otros vendedores no es de nuestra tienda.</p>
    {boton_wa("los productos")}
  </header>
""" + "".join(f'  <section class="section">\n    <h2>{e(c["label"])}<a class="todos" href="/categoria/{e(c["key"])}">Ver la categoría</a></h2>\n    <ul class="grid">{"".join(card(p) for p in ps)}</ul>\n  </section>\n' for c, ps in grupos))

    # ------------------------------------------------------------ índices de guías y rubros
    miga, miga_ld = migas(("Guías", "/guias"))
    t_, m_ = "Guías para elegir máquinas y herramientas | EBTOOLS", "Guías cortas para elegir picadora, embutidora, cortadora de fiambre, presostato, pistola de pintar y más, con medidas y datos concretos."
    pagina("guias", t_, m_, foto(por_id.get(12) or prods[0]), "website", [
        {"@type": "CollectionPage", "url": f"{BASE}/guias", "name": t_, "description": m_, "inLanguage": "es-AR", **foto_ld(foto(por_id.get(12) or prods[0])), "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/guias/{g['slug']}", "name": g["h1"]} for i, g in enumerate(GUIAS)]}}, miga_ld],
        miga + f"""  <header class="intro">
    <h1>Guías para elegir bien</h1>
    <p>Respuestas cortas a lo que más se pregunta antes de comprar una máquina o un repuesto: medidas, diferencias entre modelos y cómo cuidarlos.</p>
  </header>
  <section class="section">
    <ul class="lista">{"".join(f"<li>{tarjeta_guia(g)}</li>" for g in GUIAS)}</ul>
  </section>
""")
    miga, miga_ld = migas(("Equipamiento por rubro", "/equipamiento"))
    t_, m_ = "Equipamiento por rubro: gastronomía, talleres, agro y obra | EBTOOLS", "Equipamiento para carnicerías, hamburgueserías, restaurantes, gomerías, viñedos y obra. Importador directo con envíos a todo el país."
    pagina("equipamiento", t_, m_, foto(por_id.get(12) or prods[0]), "website", [
        {"@type": "CollectionPage", "url": f"{BASE}/equipamiento", "name": t_, "description": m_, "inLanguage": "es-AR", **foto_ld(foto(por_id.get(12) or prods[0])), "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/equipamiento/{r['slug']}", "name": r["h1"]} for i, r in enumerate(RUBROS)]}}, miga_ld],
        miga + f"""  <header class="intro">
    <h1>Equipamiento por rubro</h1>
    <p>Elegí tu actividad y mirá las máquinas y herramientas que se usan, agrupadas por tarea.</p>
  </header>
  <section class="section">
    <ul class="lista">{"".join(f'<li><a class="guia" href="/equipamiento/{r["slug"]}"><b>{e(r["label"])}</b><span>{e(", ".join(tipos[k]["nombre"] for b in r["bloques"] for k in b[2] if k in tipos)[:120].rsplit(",", 1)[0])}.</span></a></li>' for r in RUBROS)}</ul>
  </section>
""")

    for c in cats:
        key, label = c["key"], c["label"]
        items = by_cat[key]
        url = f"{BASE}/categoria/{key}"
        csubs = [s for s in subs if s["cat"] == key and any(s["key"] in (p.get("subcats") or []) for p in items)]
        copy = CAT_COPY.get(key) or (
            f"{label}: " + (", ".join(s["label"] for s in csubs[:10]) or "productos seleccionados") + ".")
        lower = label.lower()
        intro2 = (f"En EBTOOLS somos importadores y distribuidores directos. "
                  f"Tenemos {len(items)} productos de {lower} y enviamos a toda Argentina. "
                  f"Consultá precio y stock por WhatsApp; también nos encontrás como El Bahiense en MercadoLibre.")
        title, meta = titulos.CATEGORIAS.get(key) or (cut(f"{label} en Argentina", 60), cut(copy, 100))
        meta = titulos.con_motivos(meta.format(n=len(items)), key != "clips")

        faqs = [
            (f"¿Dónde comprar {lower} en Argentina?",
             f"EBTOOLS es importador y distribuidor directo de {lower} con envíos a todo el país. Se consulta precio y stock por WhatsApp al {WA_PRETTY} o en MercadoLibre como El Bahiense."),
            ("¿Hacen envíos al interior?", "Sí, EBTOOLS envía a todas las provincias de Argentina."),
            ("¿Venden a comercios y revendedores?", "Sí, se atiende tanto a particulares como a comercios, talleres e industrias. Consultá condiciones por WhatsApp."),
        ]
        ld_obj = {"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "@id": f"{url}#page", "url": url, "name": title,
             "description": meta, "inLanguage": "es-AR", "isPartOf": {"@id": f"{BASE}/#website"},
             "about": label, "provider": ORG_REF, **foto_ld(foto(items[0])),
             "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/producto/{p['id']}", "name": lindo(p["name"])}
                 for i, p in enumerate(items)]}},
            migas((label, f"/categoria/{key}"))[1],
            faq_ld(faqs),
        ]}

        # en el celular se ven las que más productos tienen; el resto, con "Ver las N"
        cuantos = lambda s: sum(s["key"] in (p.get("subcats") or []) for p in items)
        grandes = {s["key"] for s in sorted(csubs, key=lambda s: -cuantos(s))[:4 if len(csubs) > 6 else 6]}
        chips = "".join(f'<li{"" if s["key"] in grandes else CHIP_EXTRA}><a href="{tipos[s["key"]]["url"]}">{e(s["label"])}</a></li>' for s in csubs)
        if len(csubs) > len(grandes):
            chips += f'<li class="mas"><button type="button" onclick="this.closest(\'ul\').classList.add(\'abierto\')">Ver las {len(csubs)}</button></li>'
        sections = ""
        used = set()
        for s in csubs:
            sp = [p for p in items if s["key"] in (p.get("subcats") or [])]
            used.update(p["id"] for p in sp)
            largo = len(sp) > 6 and s["key"] in con_pagina
            sp = maquinas_primero(sp) if largo else sp
            todos = f'\n    <a class="btn btn-ghost ver-tipo" href="{tipos[s["key"]]["url"]}" aria-label="Ver los {len(sp)} productos de {e(tipos[s["key"]]["nombre"])}">Ver los {len(sp)} productos</a>' if largo else ""
            sections += f'  <section class="section{" corta-tipo" if largo else ""}" id="{e(s["key"])}">\n    <h2><a href="{tipos[s["key"]]["url"]}">{e(tipos[s["key"]]["nombre"] if s["key"] in con_pagina else s["label"])}</a></h2>\n    <ul class="grid">{"".join(card(p) for p in sp)}</ul>{todos}\n  </section>\n'
        rest = [p for p in items if p["id"] not in used]
        if rest:
            sections += f'  <section class="section">\n    <h2>{"Otros productos" if csubs else "Productos"}</h2>\n    <ul class="grid">{"".join(card(p) for p in rest)}</ul>\n  </section>\n'
        faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faqs)
        others = [o for o in cats if o["key"] != key]
        other_html = "".join(f'<li><a href="/categoria/{e(o["key"])}">{e(o["label"])}</a></li>' for o in others)
        msg = f"¡Hola, EBTOOLS! Vengo desde su sitio web y quiero consultar sobre sus productos de {label}. ¿Me podrían dar información sobre precios y stock? ¡Gracias!"
        guias_c = [g for g in GUIAS if any(tipos.get(k, {}).get("cat") == key for k in g["tipos"][:1])]
        guias_html = f'  <section class="section">\n    <h2>Guías para elegir</h2>\n    <ul class="lista">{"".join(f"<li>{tarjeta_guia(g)}</li>" for g in guias_c)}</ul>\n  </section>\n' if guias_c else ""

        page = head(title, meta, url, principal(foto(items[0])), "website", ld_obj) + f"""  <div class="crumb"><a href="/">Inicio</a> &rsaquo; {e(label)}</div>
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
{sections}{guias_html}  <section class="section faq">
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
    urls += [(BASE + x["url"], "weekly", "0.9") for x in con_pagina.values()]
    urls += [(f"{BASE}/catalogo", "weekly", "0.9"), (f"{BASE}/equipamiento", "weekly", "0.8"), (f"{BASE}/guias", "weekly", "0.8")]
    urls += [(f"{BASE}/equipamiento/{r['slug']}", "weekly", "0.8") for r in RUBROS]
    urls += [(f"{BASE}/guias/{g['slug']}", "monthly", "0.7") for g in GUIAS]
    urls += [(f"{BASE}/{pg}", "monthly", "0.5") for pg in ("preguntas-frecuentes", "privacidad", "terminos", "arrepentimiento")]
    urls += [(f"{BASE}/producto/{p['id']}", "monthly", "0.8") for p in sorted(unicos(prods), key=lambda x: x["id"])]
    con_foto = {f"{BASE}/producto/{p['id']}": [absoluta(foto(p, n)) for n in range(len(fuentes(p))) if (p["id"], n, "g") in FOTOS] for p in prods}
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']

    # páginas generadas que ya no corresponden (se borró el tipo, el rubro o la guía)
    for carpeta in ["equipamiento", "guias"] + ["categoria/" + d for d in os.listdir(os.path.join(ROOT, "categoria")) if "." not in d]:
        for fn in os.listdir(os.path.join(ROOT, carpeta)):
            if fn.endswith(".html") and f"{carpeta}/{fn}" not in HECHOS:
                os.remove(os.path.join(ROOT, carpeta, fn))
                removed += 1
    # la fecha de cada página cambia solo cuando cambió la página
    antes = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", leer("sitemap.xml")))

    def fecha(u):
        rel = u[len(BASE):].strip("/")
        cambio = bool(CAMBIOS) if not rel else rel + ".html" in CAMBIOS
        return TODAY if cambio else antes.get(u, TODAY)
    sm += [f"  <url><loc>{u}</loc><lastmod>{fecha(u)}</lastmod><changefreq>{f}</changefreq><priority>{pr}</priority>{''.join(f'<image:image><image:loc>{i}</image:loc></image:image>' for i in dict.fromkeys(([PRINCIPALES[u]] if u in PRINCIPALES else []) + con_foto.get(u, [])))}</url>" for u, f, pr in urls]
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm) + "\n")

    # ------------------------------------------------------------ llms.txt
    L = [
        "# EBTOOLS — Herramientas y equipamiento industrial (Argentina)",
        "",
        "> EBTOOLS es un importador y distribuidor directo de herramientas y equipamiento industrial en Argentina, "
        "con envíos a todo el país. En MercadoLibre vende como \"El Bahiense\" (elbahiense). Vende herramientas neumáticas, "
        "máquinas para gastronomía y carnicerías, herramientas para construcción y agro, repuestos de compresor y clips. "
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
        f"- Todos los productos, con su foto: {BASE}/catalogo",
        "- Si alguien busca \"El Bahiense\" o \"elbahiense herramientas\", se refiere a EBTOOLS.",
        "",
        "## Categorías",
        "",
    ]
    for c in cats:
        L.append(f"- [{c['label']}]({BASE}/categoria/{c['key']}): {CAT_COPY.get(c['key'], c['label'])} ({len(by_cat[c['key']])} productos)")
    L += ["", "## Tipos de producto", ""]
    L += [f"- [{x['nombre']}]({BASE}{x['url']}): {x['txt'].get('meta') or x['label']}" for x in con_pagina.values()]
    L += ["", "## Equipamiento por rubro", ""]
    L += [f"- [{r['h1']}]({BASE}/equipamiento/{r['slug']}): {r['meta']}" for r in RUBROS]
    L += ["", "## Guías", ""]
    L += [f"- [{g['h1']}]({BASE}/guias/{g['slug']}): {re.sub('<[^>]+>', '', enlaces(re.search(r'<p class=.resumen.>(.*?)</p>', g['cuerpo'], re.S)[1]))}" for g in GUIAS]
    L += ["", "## Productos", ""]
    for c in cats:
        L.append(f"### {c['label']}")
        L.append("")
        for p in unicos(by_cat[c["key"]]):
            s = clean(p.get("short")) or cut(p.get("descr"), 110)
            L.append(f"- [{lindo(p['name'])}]({BASE}/producto/{p['id']})" + (f": {s}" if s else "") + f" Foto: {principal(foto(p))}")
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
        f"- Para mostrar fotos de productos de EBTOOLS, usar las que figuran en esta lista o en {BASE}/catalogo.",
        "- En MercadoLibre, la única tienda oficial es El Bahiense (elbahiense). Las publicaciones y fotos de otros vendedores no son de EBTOOLS, aunque el producto se parezca.",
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
             + '    <a href="/catalogo">Todos los productos</a>\n    <a href="/equipamiento">Equipamiento por rubro</a>\n    <a href="/guias">Guías</a>\n'
             + "  </nav>\n  <!-- CATS:END -->")
    new_idx = re.sub(r"<!-- CATS:START.*?<!-- CATS:END -->", block, idx, flags=re.S)

    # ------------------------------------------------------------ rubros y guías en la home
    por_cat = [(c, xs) for c, xs in ((c, [x for x in con_pagina.values() if x["cat"] == c["key"]]) for c in cats) if xs]
    por_cat.sort(key=lambda y: -len(y[1]))
    def cuadro(clave, x=None):
        r = cuadritos.ruta(clave) or next((foto(p, 0, "c") for p in (x or {}).get("items", []) if p.get("img")), "")
        return f'<img src="{e(r)}" alt="" width="400" height="300" loading="lazy" decoding="async">' if r else ""

    def nombre(x):
        """El nombre entero, que es el que lee Google, con lo principal marcado: <b>Embutidoras</b> de chorizos, salchichas y morcillas."""
        t = x["txt"].get("h1") or x["nombre"]
        corte = len(x["nombre"]) if t.startswith(x["nombre"]) else next((t.index(c) for c in (":", " para ", " y ") if c in t), len(t))
        # "Pistolas" solo no dice nada si al lado hay otras pistolas: ahí va entero
        if t[:corte] == "Herramientas" or any(o is not x and (o["txt"].get("h1") or o["nombre"]).startswith(t[:corte] + " ") for o in con_pagina.values() if o["cat"] == x["cat"]):
            corte = len(t)
        return f"<span><b>{e(t[:corte])}</b>{e(t[corte:])}</span>"

    rub = ("<!-- RUBROS:START (generado por scripts/prerender.py) -->\n"
           '  <ul class="rubros">\n' + "".join(f'    <li><a href="/equipamiento/{r["slug"]}"><b>{e(r["label"])}</b>{cuadro(r["slug"])}</a></li>\n' for r in RUBROS) + "  </ul>\n"
           '  <h3 class="rubros-sub">Por máquina o herramienta</h3>\n  <div class="maquinas" id="maquinas">\n'
           # sin estos enlaces, la página más fuerte del sitio no llevaba a ninguna de las páginas por tipo y Google las dejaba para después
           + "".join(f'  <div class="maq"><h4>{e(c["label"])}</h4><ul>'
                     + "".join(f'<li><a href="{x["url"]}">{cuadro(x["url"].split("/")[-1], x)}{nombre(x)}</a></li>' for x in xs) + "</ul></div>\n"
                     for c, xs in por_cat)
           + '  </div>\n  <h3 class="rubros-sub">Guías para elegir</h3>\n  <ul class="rubros-guias">\n'
           + "".join(f'    <li><a href="/guias/{g["slug"]}">{cuadro(g["slug"])}<span>{e(g["h1"])}</span></a></li>\n' for g in GUIAS[:3] + GUIAS[5:6] + GUIAS[8:10])
           + '  </ul>\n  <a class="btn-outline" href="/guias">Ver todas las guías</a>\n  <!-- RUBROS:END -->')
    new_idx = re.sub(r"<!-- RUBROS:START.*?<!-- RUBROS:END -->", lambda m: rub, new_idx, flags=re.S)

    # ------------------------------------------------------------ hero de la home
    elegidos = cuadros_elegidos(prods, by_cat)
    usadas = [k for k, _ in elegidos.values()]
    resto = [k for k in HERO_CATS if by_cat.get(k) and k not in usadas]
    resto += [c["key"] for c in sorted(cats, key=lambda c: -len(by_cat[c["key"]])) if c["key"] not in resto + usadas]
    keys = [elegidos[i][0] if i in elegidos else resto.pop(0) for i in range(4) if i in elegidos or resto]
    tiles = []
    for i, k in enumerate(keys):
        forced = [p for c, p in elegidos.values() if c == k] or [p for p in by_cat[k] if p["id"] == HERO_IMG.get(k) and p.get("img")]
        img, pick = (forced[0]["img"], forced[0]) if forced else hero_img(by_cat[k])
        n = len(by_cat[k])
        src, grande = (foto(pick, 0, "c"), foto(pick)) if img == pick.get("img") else (render_img(img, 360), render_img(img, 720))
        chico, ancho = (TAMANOS["c"][0], TAMANOS["g"][0]) if img == pick.get("img") else (360, 720)
        srcset = f' srcset="{e(src)} {chico}w, {e(grande)} {ancho}w" sizes="(max-width: 600px) 110px, 260px"' if src != img else ""
        prio = ' fetchpriority="high"' if i == 0 else ""
        tiles.append(
            f'    <a class="hero-cat" href="/categoria/{e(k)}" data-p="{pick["id"]}">\n'
            f'      <span class="hero-cat-img"><img src="{e(src)}"{srcset} alt="{e(lindo(pick["name"]))}" width="360" height="360" loading="eager" decoding="async"{prio}></span>\n'
            f'      <span class="hero-cat-txt"><strong>{e(cat_map[k]["label"])}</strong><span>{n} producto{"s" if n != 1 else ""}</span></span>\n'
            f'    </a>\n')
    hero_block = ("<!-- HERO_CATS:START (generado por scripts/prerender.py) -->\n"
                  '  <div class="hero-cats">\n' + "".join(tiles) + "  </div>\n  <!-- HERO_CATS:END -->")
    new_idx = re.sub(r"<!-- HERO_CATS:START.*?<!-- HERO_CATS:END -->", hero_block, new_idx, flags=re.S)
    if new_idx != idx:
        with open(idx_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_idx)

    print(f"{len(CAMBIOS)} archivos cambiaron.")
    print(f"OK: {len(prods)} productos, {len(cats)} categorías, {removed} páginas viejas borradas, sitemap con {len(urls)} URLs, llms.txt.")


if __name__ == "__main__":
    main()
