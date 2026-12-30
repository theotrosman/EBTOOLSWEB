"""Las páginas publicadas: que no haya links rotos, textos legales que falten, datos mal armados ni claves a la vista."""
import html
import json
import re
import subprocess
import unittest
from html.parser import HTMLParser

from tests import RAIZ
import animaciones
import ficha
import usar
import nombres

PRIVADAS = {"panel.html", "404.html"}
PAGINAS = {str(p.relative_to(RAIZ)): p.read_text(encoding="utf-8") for d in ("", "producto", "categoria", "equipamiento", "guias")
           for p in (RAIZ / d).glob("**/*.html" if d else "*.html")}
PUBLICAS = {k: v for k, v in PAGINAS.items() if k not in PRIVADAS}
SITIO = "https://www.ebtools.com.ar"


class Lector(HTMLParser):
    def __init__(self, t):
        super().__init__()
        self.tags = []
        self.feed(t)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


LEIDAS = {k: Lector(v).tags for k, v in PAGINAS.items()}


def existe(ruta):
    p = RAIZ / ruta.lstrip("/")
    return ruta in ("", "/") or p.is_file() or p.with_name(p.name + ".html").is_file()


class Paginas(unittest.TestCase):

    def test_como_se_usa(self):
        """Los pasos de las fichas salen de los mismos archivos que la guía del QR, y cada dibujo que nombran existe."""
        g = usar.guias()
        self.assertGreater(len(g.generales), 50)
        self.assertGreater(len(g.propias), 100)
        titulos = {f"{x[0]}|{x[1]}" for pasos in [*g.generales.values(), *(p for p, _ in g.propias.values())] for x in pasos}
        for clave, dibujo in animaciones.PASOS.items():
            self.assertIn(re.split("[@#]", clave)[0], titulos, "ese paso ya no existe")
        dibujos = set(animaciones.HEROE.values()) | {k for k in animaciones.PASOS.values() if "*" not in k and "%" not in k} | {f"mirar-numero-{n}" for n in animaciones.NUMERO.values()}
        for k in dibujos:
            for f in (f"{k}.mp4", f"{k}.webp", f"{k}-mini.webp"):
                self.assertTrue((RAIZ / "assets/3d" / f).exists(), f)
        self.assertEqual(set(animaciones.HEROE.values()) - set(animaciones.TEXTO), set())

    def test_cada_paso_muestra_su_maquina(self):
        """Aceitar, lavar o desinfectar se ve con la máquina de esa ficha, no con la de otra."""
        ve = animaciones.paso
        self.assertEqual(ve("aceite", "Una gota de aceite", "pinza", 1), "aceitar-pinza")
        self.assertEqual(ve("aceite", "Una gota de aceite", "poda", 15), "aceitar-podar")
        self.assertEqual(ve("agua", "Vaciá el agua seguido", "filtro", 37), "purgar-trampa-agua")
        self.assertEqual(ve("agua", "Lavá la pistola de pintar", "kit-aire", 121), "lavar-pintar-succion-gris")
        self.assertEqual(ve("manija", "Girá la manija", "picadora-manual", 66), "picar-mesa")
        self.assertEqual(ve("clip", "Cargá los clips por arriba", "clipeadora-electrica", 179), "cargar-clipear-tolva")
        self.assertEqual(ve("ojo", "Fijate que sea tu número", "cuchilla-disco", 174), "mirar-numero-42")
        self.assertIsNone(ve("v:1-1", "Sacá el empujador", "pinza", 1))
        for f in sorted((RAIZ / "producto").glob("*.html")):
            i, h = f.stem, f.read_text(encoding="utf-8").split('id="como-se-usa"')[-1].split("</section>")[0]
            suyo = animaciones.heroe(i) if i.isdigit() else None
            for k in set(re.findall(r'data-v="/assets/3d/([\w-]+)\.mp4', h)) if suyo else ():
                for otro in set(animaciones.HEROE.values()):
                    if k.endswith("-" + otro) and k not in animaciones.PASOS.values() and k != suyo:
                        with self.subTest(f.name, dibujo=k):
                            self.assertTrue(suyo in k, f"{k} es de otra máquina")

    # los que comparten un video o una foto porque son la misma máquina en otra medida, o lo que se le pone a esa máquina
    MISMA = [{1, 154}, {3, 134, 135, 136}, {4, 159}, {5, 57, 58}, {6, 61}, {9, 71}, {12, 87, 172}, {14, 161}, {16, 143, 158}, {17, 142}, {10, 60, 63, 64, 65, 68, 70, 73, 76, 80, 89, 94}, {77, 100, 101},
             {13, 84, 164, 165}, {78, 85, 86}, {82, 83}, {166, 167}, {88, 91, 92, 96}, {137, 160}, {146, 163}]

    def test_insumos_que_existen(self):
        """Cada insumo que se sugiere en la guía del QR tiene que seguir en el catálogo."""
        t = (RAIZ / "js/usos.js").read_text(encoding="utf-8")
        lleva = re.search(r"const LLEVA = \{(.*?)\};", t, re.S)[1]
        ids = {int(n) for n in re.findall(r"\b(\d+): \[", lleva)} | {int(n) for l in re.findall(r"\[([\d, ]+)\]", lleva) for n in l.split(",")}
        self.assertGreater(len(ids), 60)
        self.assertEqual([i for i in sorted(ids) if not (RAIZ / f"producto/{i}.html").exists()], [])

    def test_ningun_video_de_otra_maquina(self):
        """Los videos y las fotos reales de los pasos son de ese producto o de uno igual."""
        for f in sorted((RAIZ / "producto").glob("*.html")):
            if not f.stem.isdigit():
                continue
            i, h = int(f.stem), f.read_text(encoding="utf-8").split('id="como-se-usa"')[-1].split("</section>")[0]
            for de in {int(a or b) for a, b in re.findall(r'/assets/guias/(\d+)-|/fotos/(\d+)-', h)} - {i}:
                with self.subTest(f.name, de=de):
                    self.assertTrue(any({i, de} <= m for m in self.MISMA), f"muestra algo del producto {de}")

    def test_fichas_con_dibujos(self):
        """Todas las fichas traen los pasos escritos en la página, y lo que muestran está en el sitio."""
        fichas = sorted((RAIZ / "producto").glob("*.html"))
        self.assertGreater(len(fichas), 100)
        for f in fichas:
            h = f.read_text(encoding="utf-8")
            with self.subTest(f.name):
                self.assertEqual(h.count('id="como-se-usa"'), 1)
                seccion = h.split('id="como-se-usa"')[1].split("</section>")[0]
                self.assertGreaterEqual(seccion.count("<li class="), 3)
                for ruta in set(re.findall(r'(?:src|data-[vp])="(/[^"]+)"', seccion)):
                    self.assertTrue((RAIZ / ruta.lstrip("/").split("?")[0]).exists(), ruta)
                self.assertNotIn("supabase", seccion)

    def test_textos_de_cada_momento(self):
        """Lo que se lee sobre el dibujo: corto, en orden y con tiempo para leerlo; y llega a la página."""
        for k in animaciones.FASES:
            f = animaciones.fases(k.rstrip("*"))
            with self.subTest(k):
                self.assertGreater(len(f), 1)
                cuando = [x[0] for x in f]
                self.assertEqual(cuando[0], 0)
                self.assertEqual(cuando, sorted(set(cuando)))
                self.assertLess(cuando[-1], 1)
                self.assertLessEqual(max(len(x[1]) for x in f), 46)
                self.assertGreaterEqual(animaciones.dura(k.rstrip("*"), 1), 1.5 * len(f))
        h = (RAIZ / "producto/16.html").read_text(encoding="utf-8")
        for _, texto in animaciones.fases("atar"):
            self.assertIn(html.escape(texto), h)

    def test_hay_paginas(self):
        self.assertGreater(len(PUBLICAS), 200)

    def test_links_internos(self):
        rotos = set()
        for pag, tags in LEIDAS.items():
            carpeta = pag.rpartition("/")[0]
            for tag, a in tags:
                for u in (a.get("href"), a.get("src")):
                    if u is None or re.match(r"(?:[a-z]+:|//|#|\?)", u) or tag == "base":
                        continue
                    u = html.unescape(u).split("#")[0].split("?")[0]
                    if u and not existe(u if u.startswith("/") else f"{carpeta}/{u}"):
                        rotos.add((pag, u))
        self.assertEqual(rotos, set())

    def test_titulo_descripcion_y_un_solo_h1(self):
        for pag, t in PUBLICAS.items():
            with self.subTest(pag):
                if pag != "producto.html":  # la arma el navegador
                    self.assertRegex(t, r"<title>[^<]{10,}</title>")
                    self.assertRegex(t, r'<meta name="description" content="[^"]{40,}')
                    self.assertEqual(sum(x == "h1" for x, _ in LEIDAS[pag]), 1)
                    self.assertIn('rel="canonical"', t)

    def test_accesibilidad_basica(self):
        for pag, tags in LEIDAS.items():
            ids = [a["id"] for _, a in tags if a.get("id")]
            with self.subTest(pag):
                self.assertIn(("html", "es"), [(x, (a.get("lang") or "")[:2]) for x, a in tags])
                self.assertEqual([a.get("src") for x, a in tags if x == "img" and "alt" not in a], [], "fotos sin alt")
                self.assertEqual({i for i in ids if ids.count(i) > 1}, set(), "id repetidos")

    def test_datos_estructurados(self):
        for pag, t in PUBLICAS.items():
            for x in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S):
                if x.strip():
                    with self.subTest(pag):
                        json.loads(x)

    def test_legales_en_todas(self):
        for pag, t in PUBLICAS.items():
            with self.subTest(pag):
                self.assertIn('class="btn-arrepentimiento" href="/arrepentimiento"', t)
                self.assertIn("El Bahiense S.A.I.C. · CUIT 30-53918840-9", t)
                if pag not in ("terminos.html", "privacidad.html", "arrepentimiento.html"):
                    self.assertNotIn("Enrique Martínez", t, "el domicilio va solo en los legales")

    def test_scripts_y_estilos_de_afuera(self):
        for pag, tags in LEIDAS.items():
            for tag, a in tags:
                if tag == "script" and (a.get("src") or "").startswith("http"):
                    with self.subTest(pag, src=a["src"]):
                        self.assertIn("integrity", a)
            self.assertNotRegex(PAGINAS[pag], r'(?:src|href)="http://', pag)

    def test_las_consultas_se_cuentan_en_todas(self):
        """Quien entra desde un mail puede terminar tocando WhatsApp en cualquier página."""
        for pag, t in PAGINAS.items():
            if "https://wa.me/" in t and pag not in ("panel.html", "arrepentimiento.html"):
                self.assertRegex(t, r'src="/?js/config\.js[^"]*"[\s\S]*src="/?js/analytics\.js', pag)

    def test_misma_version_en_todas(self):
        """Si un archivo cambia de ?v= en una página y no en otra, alguien ve la versión vieja."""
        vistas = {}
        for pag, t in PAGINAS.items():
            for archivo, v in re.findall(r'(?:src|href)="/?((?:js|css)/[\w-]+\.(?:js|css))\?v=(\d+)"', t):
                vistas.setdefault(archivo, {}).setdefault(v, pag)
        self.assertEqual({k: v for k, v in vistas.items() if len(v) > 1}, {})

    def test_productos_validos_para_google(self):
        """Un "Product" sin precio, reseñas ni puntaje es un error en Search Console, y la web no publica ninguno de los tres."""
        for pag, t in {**PAGINAS, "js/producto.js": (RAIZ / "js/producto.js").read_text(encoding="utf-8")}.items():
            self.assertNotRegex(t, r"""["']@type["']: ?["']Product["']""", pag)

    def test_como_se_ve_en_google(self):
        """Título y texto enteros, sin repetir entre páginas, y con un motivo para entrar que después esté en la página."""
        titulos, textos = {}, {}
        for pag, t in PUBLICAS.items():
            if 'content="noindex' in t:
                continue
            with self.subTest(pag):
                titulo = html.unescape(re.search(r"<title[^>]*>([^<]+)", t)[1])
                texto = html.unescape(re.search(r'<meta name="description"[^>]* content="([^"]*)"', t)[1])
                self.assertLessEqual(len(titulo), 68, titulo)
                self.assertLessEqual(len(texto), 160, texto)
                self.assertNotIn(titulo, titulos, titulos.get(titulo))
                self.assertNotIn(texto, textos, textos.get(texto))
                titulos[titulo] = textos[texto] = pag
                if pag.startswith("producto/"):
                    self.assertRegex(texto, r"24 a 72 h", texto)
                    self.assertIn("llega en 24 a 72 h", t)
                    if "garantía" in texto:
                        self.assertIn("Con garantía", t)
        self.assertRegex(PAGINAS["index.html"], r"24 a 72 horas")  # si cambia lo que se promete, cambia en scripts/titulos.py
        self.assertRegex(PAGINAS["index.html"], r"factura A y B")

    def test_cada_pagina_dice_cual_es_su_foto(self):
        """Google muestra la foto al lado del resultado si la página dice cuál es, y es la misma que la de compartir."""
        for pag, t in PUBLICAS.items():
            if pag != "index.html" and not re.match(r"(producto|categoria|equipamiento)/|(equipamiento|guias|catalogo)\.html", pag):
                continue
            with self.subTest(pag):
                foto = re.search(r'<meta property="og:image" content="([^"]+)', t)[1]
                principal = [n["primaryImageOfPage"]["url"] for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S) for n in json.loads(x).get("@graph", []) if "primaryImageOfPage" in n]
                self.assertEqual(principal, [foto])
                self.assertRegex(foto, r"\.jpg(\?v=\d+)?$")
                self.assertTrue((RAIZ / foto[len(SITIO) + 1:].split("?")[0]).exists(), foto)
                self.assertIn("max-image-preview:large", t)

    def test_la_portada_lleva_a_cada_tipo(self):
        """Sin un enlace desde la portada, Google dejaba esas páginas "descubiertas, sin indexar"."""
        for pag in PAGINAS:
            if pag.startswith("categoria/"):
                self.assertIn(f'href="/{pag[:-5]}"', PAGINAS["index.html"])

    def test_el_catalogo_muestra_todos_los_productos(self):
        """ChatGPT no ejecuta JavaScript: sin esta página no veía ninguna foto nuestra y mostraba las de otros vendedores."""
        cat, llms = PAGINAS["catalogo.html"], (RAIZ / "llms.txt").read_text(encoding="utf-8")
        for x in re.findall(r"<loc>https://www\.ebtools\.com\.ar(/producto/\d+)</loc>", (RAIZ / "sitemap.xml").read_text(encoding="utf-8")):
            self.assertRegex(cat, rf'<a class="card" href="{x}"><img src="/fotos/')
            self.assertRegex(llms, rf"{x}\).* Foto: {SITIO}/fotos/\S+\.jpg")
        self.assertIn('href="/catalogo"', PAGINAS["index.html"])

    def test_bing_sabe_que_la_web_es_nuestra(self):
        """Si se borra este archivo, Bing Webmaster Tools deja de mostrar los datos de la web."""
        self.assertRegex((RAIZ / "BingSiteAuth.xml").read_text(encoding="utf-8"), r"<user>[0-9A-F]{32}</user>")

    def test_videos_sin_direccion_a_la_vista(self):
        """Si la dirección está escrita en la página, los bots bajan los videos enteros y Supabase corta el servicio por exceso de descarga."""
        for pag, t in PAGINAS.items():
            self.assertNotRegex(t, r"supabase\.co[^\"'\s]*\.(?:mp4|webm|mov)", pag)

    def test_la_foto_para_compartir_es_liviana(self):
        """Con la foto original, cada pasada del robot de Facebook bajaba 72 MB de Supabase. Va la copia propia, y en JPG: es lo que WhatsApp muestra seguro."""
        for pag, t in PAGINAS.items():
            for u in re.findall(r"""<meta (?:property="og|name="twitter):image" content="([^"]+)""", t):
                self.assertNotIn("supabase.co", u, pag)
                if pag.startswith("producto/"):
                    self.assertRegex(u, rf"^{SITIO}/fotos/[\w-]+\.jpg$", pag)
                    f = RAIZ / u[len(SITIO) + 1:]
                    self.assertTrue(f.exists(), u)
                    self.assertLess(f.stat().st_size, 300_000, u)

    def test_el_panel_muestra_miniaturas(self):
        """Las fotos originales pesan hasta 1,8 MB: abrir Estadísticas bajaba 33 MB y se comía la cuota de Supabase. En el panel van con mini()."""
        for js in sorted((RAIZ / "js").glob("*.js")):
            self.assertEqual(re.findall(r"""src="\$\{esc\((?:prodImg\(|\w+\.img\b|val\b)[^}]*\}""", js.read_text(encoding="utf-8")), [], js.name)

    def test_todos_llevan_version(self):
        """El navegador los guarda un día: sin ?v= un cambio tarda en verse."""
        for pag, t in PAGINAS.items():
            self.assertEqual(re.findall(r'(?:src|href)="/?((?:js|css)/[\w-]+\.(?:js|css))"', t), [], pag)

    def test_mapa_del_sitio(self):
        mapa = re.findall(r"<loc>([^<]+)</loc>", (RAIZ / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertEqual(len(mapa), len(set(mapa)))
        for u in mapa:
            self.assertTrue(u.startswith(SITIO) and existe(u[len(SITIO):]), u)
        for u in ("terminos", "privacidad", "arrepentimiento"):
            self.assertIn(f"{SITIO}/{u}", mapa)


class Repo(unittest.TestCase):
    CLAVES = {"Google": r"AIza[0-9A-Za-z_-]{35}", "Groq": r"gsk_[0-9A-Za-z]{30,}", "Supabase": r"sb_secret_[\w-]{10,}", "GitHub": r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}",
              "Telegram": r"\b\d{9,10}:AA[\w-]{30,}", "clave privada": r"BEGIN [A-Z ]*PRIVATE KEY"}

    def test_direcciones_viejas(self):
        """Las de la web anterior llevan a una página que existe, y ninguna queda tapada por una regla de más arriba."""
        reglas = [r for r in json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))["redirects"] if "has" not in r]
        origenes = [r["source"] for r in reglas]
        self.assertEqual([o for o in origenes if origenes.count(o) > 1], [])
        self.assertEqual([r["source"] for r in reglas if ":" not in r["destination"] and not existe(r["destination"])], [])
        for n, o in enumerate(origenes):
            if o.endswith("/:resto*"):
                self.assertEqual([x for x in origenes[n + 1:] if x.startswith(o[:-7])], [], "van antes de " + o)

    def test_sin_claves_a_la_vista(self):
        archivos = subprocess.run(["git", "ls-files", "-z"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.split("\0")
        for f in filter(None, archivos):
            if f.endswith((".webp", ".png", ".jpg")) or f.startswith("tests/") or not (RAIZ / f).is_file():
                continue
            t = (RAIZ / f).read_text(encoding="utf-8", errors="ignore")
            for nombre, r in self.CLAVES.items():
                self.assertIsNone(re.search(r, t), f"{nombre} en {f}")

    def test_permisos_de_la_base(self):
        t = re.sub(r"--.*", "", (RAIZ / "db/schema.sql").read_text(encoding="utf-8"))
        cerradas = set(re.findall(r"'(\w+)'", re.search(r"foreach t in array array\[([^\]]*'admins'[^\]]*)\]", t)[1]))
        self.assertEqual(set(re.findall(r"create table if not exists (\w+)", t)), cerradas, "toda tabla nueva tiene que quedar cerrada")
        for regla in re.findall(r"create policy (.*?);", t.replace("'')", ")"), re.S):
            if re.search(r"for (?:all|insert|update|delete)\b", regla) and "analytics public insert" not in regla:
                self.assertRegex(regla, r"is_admin\(\)|puede\(")
            self.assertNotRegex(regla, r"on pr_|on %I.*pr_")


    def test_clips_de_las_guias(self):
        """Cada pedacito de video que nombra js/guias.js está con su foto, y no sobra ninguno."""
        usados = set(re.findall(r'"v:([\w-]+)\|', (RAIZ / "js/guias.js").read_text(encoding="utf-8")))
        self.assertGreater(len(usados), 50)
        estan = {(f.stem, f.suffix) for f in (RAIZ / "assets/guias").iterdir()}
        self.assertEqual(estan, {(u, s) for u in usados for s in (".mp4", ".jpg")})
        dibujos = set(re.findall(r"^    (\w+): '<|, (\w+): '<", (RAIZ / "js/q.js").read_text(encoding="utf-8"), re.M))
        iconos = set(re.findall(r'"([a-z]+)\|', (RAIZ / "js/guias.js").read_text(encoding="utf-8"))) | set(re.findall(r"'([a-z]+)\|[A-ZÁÉÍÓÚ¿]", (RAIZ / "js/usos.js").read_text(encoding="utf-8")))
        self.assertEqual(iconos - {x for d in dibujos for x in d}, set(), "un paso nombra un dibujo que no existe")

    def test_los_permisos_son_los_mismos_en_todos_lados(self):
        leer = lambda f: (RAIZ / f).read_text(encoding="utf-8")
        base = re.search(r"permisos <@ array\[([^\]]+)\]", leer("db/schema.sql"))[1]
        api = re.search(r"^PERMISOS = \(([^)]+)\)", leer("api/_lib/usuarios.py"), re.M)[1]
        panel = re.findall(r"^    \['(\w+)', '", re.search(r"const PERMISOS = \[(.*?)\n  \];", leer("js/usuarios.js"), re.S)[1], re.M)
        lista = lambda t: sorted(re.findall(r"\w+", t))
        self.assertEqual(lista(base), lista(api))
        self.assertEqual(lista(base), sorted(panel))


class Ficha(unittest.TestCase):
    def test_titulos_y_listas(self):
        """Un título suelto abre su parte, aunque no lleve dos puntos; y lo que cierra después de una lista no es un punto más."""
        intro, tabla, resto = ficha.ficha("Sirve para todo.\n\nVentajas Profesionales\n\n- Rápida\n- Pareja\n\nUso Fácil y Rápido\nCargá la mezcla, apretá la palanca y avanzá parejo por toda la pared, sin apuro y sin frenar en ningún momento.\n\n"
                                          "Características principales:\n\n3 Cuchillas para distintos cortes:\n\n8x8 mm\n\n10x10 mm\n\nGajo\n\nCuerpo firme\n\n¡No necesita mezclas especiales! Presión de trabajo: 3 a 6 bar\nPeso:25kg")
        self.assertIn("<h2>Ventajas profesionales</h2><ul><li>Rápida</li><li>Pareja</li></ul>", resto)
        self.assertIn("<h2>Uso fácil y rápido</h2><p>Cargá", resto)
        self.assertIn("<b>3 Cuchillas para distintos cortes:</b> 8x8 mm, 10x10 mm, Gajo</li><li>Cuerpo firme</li>", resto)
        self.assertIn("<td>3 a 6 bar</td>", tabla)
        self.assertIn("<td>25 kg</td>", tabla)

    def test_reparte_sin_perder(self):
        intro, tabla, resto = ficha.ficha("Rallador Industrial\n\nRalla queso en segundos, sin esfuerzo.\nCARACTERÍSTICAS\n- Peso: 18 kg\nPotencia 550 W\n• Fácil de limpiar\nIncluye 2 discos:\nFino: 3 mm\nGrueso: 8 mm", "Rallador Industrial")
        self.assertEqual(intro, "<p>Ralla queso en segundos, sin esfuerzo.</p>")
        self.assertEqual(re.findall(r"row\">(.*?)</th><td>(.*?)</td>", tabla), [("Peso", "18 kg"), ("Potencia", "550 W")])
        self.assertEqual(resto, "<h2>Características</h2><ul><li>Fácil de limpiar</li></ul><h2>Incluye 2 discos</h2><ul><li>Fino: 3 mm</li><li>Grueso: 8 mm</li></ul>")

    def test_no_deja_pasar_codigo(self):
        self.assertNotIn("<img", "".join(ficha.ficha("Hola.\nPeso: 1 <img src=x onerror=alert(1)>\nLargo: 2 <img>\n- <img src=x>")))


class Nombres(unittest.TestCase):
    def test_prolijar(self):
        for antes, despues in {"Peladora P/ Papas 10litros Electica": "Peladora para Papas 10 litros Eléctrica", "Martillo C/cinceles 190mm": "Martillo con Cinceles 190 mm",
                               "Picadora Carne Eléctrica N32 Discos De 6 Y 8mm": "Picadora de Carne Eléctrica N° 32 Discos de 6 y 8 mm"}.items():
            self.assertEqual(nombres.lindo(antes), despues)
            self.assertEqual(nombres.lindo(despues), despues, "prolijar dos veces no cambia nada")

    def test_slug(self):
        self.assertEqual(nombres.slug("Válvula N° 32 – Ø50"), "valvula-n-32-50")


if __name__ == "__main__":
    unittest.main()
