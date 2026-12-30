"""La web y el panel en un navegador de verdad, con un catálogo inventado en lugar de la base.

    pip install -r tests/requisitos.txt && playwright install chromium
    python3 -m unittest tests.test_navegador"""
import base64
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from urllib.parse import parse_qs, unquote, urlsplit

from tests import RAIZ

try:
    from axe_playwright_python.sync_playwright import Axe
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    if os.environ.get("CI"):
        raise
    raise unittest.SkipTest("falta Playwright (ver tests/requisitos.txt)")

PUERTO = os.environ.get("PUERTO_PRUEBAS", "8791")
WEB = f"http://localhost:{PUERTO}"
FOTO = "https://orrvqtrjvzksvgstkjle.supabase.co/storage/v1/object/public/product-images/products/prueba.jpg"
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/></svg>'
PIXEL = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000" "1f15c4890000000d49444154789c6360606060000000050001a5f645400000000049454e44ae426082")


def producto(i, **k):
    return {"id": i, "name": f"Producto {i}", "slug": f"producto-{i}", "cats": ["gastronomia"], "subcats": ["picadoras"], "img": FOTO, "images": [], "videos": [], "related_ids": [], "short": "Corta",
            "descr": "Uno\nDos", "featured": False, "featured_sort": 0, "badge": "", "badge_color": "green", "badge_enabled": False, "availability": "available", "sort": i, "cat_order": {},
            "subcat_order": {}, "active": True, **k}


BUENO = {"categories": [{"key": "gastronomia", "label": "Gastronomía", "icon": SVG, "sort": 1}, {"key": "agro", "label": "Agro", "icon": SVG, "sort": 2}],
         "subcategories": [{"key": "picadoras", "cat": "gastronomia", "label": "Picadoras", "sort": 1}],
         "products": [producto(7, name="Picadora N° 22"), producto(8, name="Tijera de poda", cats=["agro"], subcats=[])], "banner": []}

MALO = "<img src=x onerror=window.__x=1>\"'><script>window.__x=2</script>"
TRAMPA = {"categories": [{"key": "gastronomia", "label": MALO, "sort": 1, "icon": '<svg xmlns="http://www.w3.org/2000/svg" onload="window.__x=3"><script>window.__x=4</script>'
                          '<foreignObject><img xmlns="http://www.w3.org/1999/xhtml" src="x" onerror="window.__x=5"/></foreignObject><path d="M0 0h9" onclick="window.__x=6"/></svg>'},
                         {"key": "x');window.__x=7;//", "label": "clave", "icon": MALO, "sort": 2}],
          "subcategories": [{"key": "picadoras", "cat": "gastronomia", "label": MALO, "sort": 1}],
          "products": [producto(7, name=MALO, short=MALO, descr=MALO, badge=MALO, badge_enabled=True, badge_color="red;x", availability=MALO, img=FOTO + "?a'),window.__x=8,('",
                                images=["javascript:window.__x=9", "data:text/html,x"], videos=["javascript:window.__x=10//youtu.be/aaaaaaaaaaa"])],
          "banner": [{"id": 1, "text": MALO, "active": True}]}


class Navegador(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.servidor = subprocess.Popen([sys.executable, str(RAIZ / "scripts/dev_server.py")], env={**os.environ, "PORT": PUERTO}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cls.addClassCleanup(cls.servidor.kill)
        for _ in range(50):
            try:
                urllib.request.urlopen(WEB + "/robots.txt", timeout=1).close()
                break
            except OSError:
                time.sleep(.2)
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.chrome = cls.pw.chromium.launch()
        cls.addClassCleanup(cls.chrome.close)

    def abrir(self, ruta="/", base=BUENO, ancho=1280, alto=900, espera=None):
        """Una página nueva con la base simulada. `base=None`: la base no responde."""
        ctx = self.chrome.new_context(viewport={"width": ancho, "height": alto}, reduced_motion="reduce")
        self.addCleanup(ctx.close)
        p = ctx.new_page()
        p.set_default_timeout(15000)
        self.fallas, self.pedidos = [], []
        p.on("pageerror", lambda e: self.fallas.append(str(e)))
        p.on("console", lambda m: self.fallas.append(m.text) if m.type == "error" and "Content Security Policy" in m.text else None)

        def datos(ruta_):
            tabla = re.search(r"/rest/v1/(\w+)", ruta_.request.url)[1]
            if base is None:
                return ruta_.abort()
            q = parse_qs(urlsplit(ruta_.request.url).query)
            self.pedidos.append((tabla, q))
            filas = base.get(tabla, [])
            if "id" in q and tabla == "products":
                filas = [f for f in filas if f"eq.{f['id']}" == q["id"][0]]
            if not q.get("select", ["*"])[0].startswith("*"):
                filas = [{c: f.get(c) for c in q["select"][0].split(",")} for f in filas]
            uno = "vnd.pgrst.object" in (ruta_.request.headers.get("accept") or "")
            ruta_.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps((filas[0] if filas else None) if uno else filas))
        p.route("**/*.supabase.co/storage/**", lambda r: r.fulfill(status=200, content_type="image/png", headers={"access-control-allow-origin": "*"}, body=PIXEL))
        p.route("**/*.supabase.co/rest/**", datos)
        p.route(re.compile(r"ipwho\.is|ipapi\.co|mercadolibre|google\.com/maps"), lambda r: r.abort())
        p.goto(WEB + ruta, wait_until="domcontentloaded")
        if espera:
            p.wait_for_selector(espera)
        return p

    def sin_fallas(self):
        self.assertEqual(self.fallas, [])

    # ---------- la web ----------
    def test_inicio_buscar_y_filtrar(self):
        p = self.abrir(espera=".product-card")
        expect(p.locator(".product-card")).to_have_count(2)  # las escritas en la página se cambian por las de la base
        p.fill("#search-input", "picadora")
        expect(p.locator(".product-card")).to_have_count(1)
        p.fill("#search-input", "")
        expect(p.locator(".product-card")).to_have_count(2)
        p.click(".filter-pill[data-cat=agro]")
        expect(p.locator(".product-card .product-name")).to_have_text(["Tijera de poda"])
        self.sin_fallas()

    def test_buscador(self):
        base = {**BUENO, "products": [producto(1, name="Pinza Abrochadora para Gaviones", cats=["agro"], subcats=[]), producto(2, name="Cuchilla y Disco para Picadora N° 22 - 6 mm"), producto(3, name="Picadora de Carne N° 22 Manual"),
                                      producto(4, name="Picadora de Carne N° 32 Manual"), producto(5, name="Cortadora de Fiambre Eléctrica 300 mm", subcats=[]), producto(6, name="Formadora de Hamburguesas 100 mm", subcats=[])]}
        p = self.abrir("/", base, espera=".product-card")
        expect(p.locator(".product-card")).to_have_count(6)
        nombres, ofrecidos = p.locator(".product-card:not(.sugerido) .product-name"), p.locator(".sugerido .product-name")
        for texto, esperado in {
            "picadora 22": ["Picadora de Carne N° 22 Manual", "Cuchilla y Disco para Picadora N° 22 - 6 mm"], "22 PICADORAS": ["Picadora de Carne N° 22 Manual", "Cuchilla y Disco para Picadora N° 22 - 6 mm"],
            "moledora de carne n32": ["Picadora de Carne N° 32 Manual"], "feteadora": ["Cortadora de Fiambre Eléctrica 300 mm"],
            "máquina para hacer hamburguesas": ["Formadora de Hamburguesas 100 mm"], "hambugruesas": ["Formadora de Hamburguesas 100 mm"],
        }.items():
            with self.subTest(texto):
                p.fill("#search-input", texto)
                expect(nombres).to_have_text(esperado)
        p.evaluate("scrollTo(0, 0)")
        p.click(".nav-buscar")
        expect(p.locator("#search-input")).to_be_focused()
        expect(p.locator("#search-input")).to_be_in_viewport()
        p.goto(WEB + "/preguntas-frecuentes")
        p.click(".nav-buscar")
        p.wait_for_selector(".product-card")
        expect(p.locator("#search-input")).to_be_focused()
        # pocos resultados: se completa con otros del mismo tipo
        p.fill("#search-input", "picadora 32")
        expect(nombres).to_have_text(["Picadora de Carne N° 32 Manual"])
        expect(ofrecidos).to_have_text(["Cuchilla y Disco para Picadora N° 22 - 6 mm", "Picadora de Carne N° 22 Manual"])
        # no está: lo más cercano a lo que se busca, y nunca una pantalla vacía
        p.fill("#search-input", "freidora <b>")
        expect(p.locator(".no-results b")).to_have_text('Por ahora no tenemos "freidora <b>"')
        self.assertIn("freidora <b>", unquote(p.get_attribute(".no-results a", "href")))
        expect(ofrecidos).to_have_text(["Formadora de Hamburguesas 100 mm"])
        p.fill("#search-input", "notebook")
        expect(ofrecidos).to_have_count(1)  # no se entiende qué busca: uno de cada tipo
        p.fill("#search-input", "")
        p.click(".filter-pill[data-cat=agro]")
        p.fill("#search-input", "picadora n 22")
        expect(p.locator(".no-results")).to_contain_text("Pero sí en otras categorías")
        expect(ofrecidos).to_have_text(["Picadora de Carne N° 22 Manual", "Cuchilla y Disco para Picadora N° 22 - 6 mm"])
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
        self.sin_fallas()

    def test_portada_liviana(self):
        """Primero lo que se ve. Las descripciones de todos se bajan recién cuando alguien busca; la de uno, al abrirlo."""
        base = {**BUENO, "products": [producto(7, name="Picadora N° 22", descr="Boca de hierro fundido"), producto(8, name="Tijera de poda")]}
        p = self.abrir("/", base, espera=".product-card")
        expect(p.locator(".product-card")).to_have_count(2)
        p.wait_for_load_state("networkidle")
        pedidos = lambda: [q["select"][0].split(",") for t, q in self.pedidos if t == "products"]
        self.assertEqual([("descr" in s, "name" in s) for s in pedidos()], [(False, True)], "sin buscar, solo el catálogo")
        p.click(".product-card .product-name")
        expect(p.locator("#modal-desc")).to_have_text("Boca de hierro fundido")
        self.assertEqual((pedidos()[1:], [q["id"] for t, q in self.pedidos if "id" in q and t == "products"]), ([["descr", "images"]], [["eq.7"]]))
        p.keyboard.press("Escape")
        p.fill("#search-input", "hierro fundido")
        expect(p.locator(".product-card:not(.sugerido) .product-name")).to_have_text(["Picadora N° 22"])
        p.click(".product-card .product-name")
        expect(p.locator("#modal-desc")).to_have_text("Boca de hierro fundido")
        self.sin_fallas()

    def test_portada_no_baja_lo_que_no_se_ve(self):
        """Las fotos del catálogo salen de nuestra copia, y las de las solapas cerradas no se piden."""
        d = json.loads((RAIZ / "fotos/indice.json").read_text(encoding="utf-8"))["13:0:c"]
        nueva = d["origen"].rsplit("/", 1)[0] + "/00000000-0000-4000-8000-000000000000.jpg"
        base = {**BUENO, "products": [producto(7, name="Con copia", img=d["origen"]), producto(8, name="Nueva", img=nueva)]}
        for ancho, solapa in ((390, 6), (1280, 99)):
            with self.subTest(ancho=ancho):
                p = self.abrir("/", base, ancho=ancho, espera=".product-card")
                fotos = p.locator(".product-card img")
                self.assertTrue(fotos.nth(0).get_attribute("src").startswith("/fotos/" + d["archivo"] + "?v="))
                self.assertIn("/render/image/", fotos.nth(1).get_attribute("src"))
                p.evaluate("document.getElementById('maquinas').scrollIntoView()")
                p.wait_for_load_state("networkidle")
                bajadas = p.evaluate("""() => { const b = new Set(performance.getEntriesByType('resource').map(r => new URL(r.name).pathname));
                    return [...document.querySelectorAll('.maq')].map(m => [...m.querySelectorAll('img')].filter(i => b.has(i.getAttribute('src'))).length); }""")
                self.assertTrue(0 < bajadas[0] <= solapa and not any(bajadas[1:]), bajadas)
        # si la copia desapareció, se ve la de Supabase
        p.route("**/fotos/*?v=*", lambda r: r.fulfill(status=404))
        p.evaluate("u => { const i = document.createElement('img'); i.id = 'sin'; i.src = fotoPropia(u, 900); document.body.append(i); }", d["origen"])
        expect(p.locator("#sin")).to_have_attribute("src", re.compile(r"/render/image/public/.*width=900"))
        self.sin_fallas()

    def test_relacionados_del_mismo_tipo(self):
        base = {**BUENO, "products": [producto(7), producto(8, name="Delantal", subcats=[]), producto(9, name="Otra picadora"), producto(10, name="Pala", cats=["agro"], subcats=[])]}
        p = self.abrir("/producto?nuevo=7", base, espera=".related-card")
        expect(p.locator("#related-grid .related-card-name")).to_have_text(["Otra picadora", "Delantal"])

    def test_ficha(self):
        p = self.abrir("/producto?nuevo=7", espera="#product-name:has-text('Picadora')")
        self.assertIn("Picadora N° 22", p.title())
        self.assertEqual(p.locator("#product-desc br").count(), 1)
        self.sin_fallas()

    def test_ficha_opiniones_del_ancho_de_los_botones(self):
        for ruta, espera, botones in (("/producto/3", None, ".cta"), ("/producto?nuevo=7", "#product-name:has-text('Picadora')", "#product-wa-btn")):
            for ancho in (1280, 820, 390):
                with self.subTest(ruta, ancho=ancho):
                    p = self.abrir(ruta, ancho=ancho, espera=espera)
                    boton, tarjeta = p.locator(botones).bounding_box(timeout=3000), p.locator(".opiniones").bounding_box(timeout=3000)
                    self.assertAlmostEqual(tarjeta["x"], boton["x"], delta=1)
                    self.assertAlmostEqual(tarjeta["width"], boton["width"], delta=1)

    def test_ficha_pide_solo_lo_suyo(self):
        base = {**BUENO, "products": BUENO["products"] + [producto(9, name="Picadora N° 32"), producto(10, name="Destacado", featured=True)]}
        p = self.abrir("/producto?nuevo=7", base, espera="#product-name:has-text('Picadora')")
        expect(p.locator("#related-grid .related-card-name")).to_have_text(["Picadora N° 32", "Destacado"])
        enteros = [q for t, q in self.pedidos if t == "products" and q["select"] == ["*"]]
        self.assertEqual([q["id"] for q in enteros], [["eq.7"]], "la ficha no tiene que bajar el catálogo entero")
        p = self.abrir("/producto?nuevo=99999", base, espera="#sin-producto:visible")
        expect(p.locator("#related-grid .related-card-name")).to_have_text(["Destacado"])

    def test_fotos_en_pantalla_completa(self):
        """En la ficha, la vista rápida y la página fija; con mouse, teclado y sin romper la accesibilidad."""
        fotos = [FOTO.replace("prueba", f"prueba{n}") for n in (2, 3)]
        base = {**BUENO, "products": [producto(7, name="Picadora N° 22", images=fotos, videos=["https://youtu.be/aaaaaaaaaaa"])]}
        for ruta, espera, ancho in (("/producto?nuevo=7", "#product-name:has-text('Picadora')", 1280), ("/producto?nuevo=7", "#product-name:has-text('Picadora')", 390), ("/producto/82", None, 390), ("/", ".product-card", 1280)):
            with self.subTest(ruta, ancho=ancho):
                p = self.abrir(ruta, base, ancho=ancho, espera=espera)
                if ruta == "/":
                    expect(p.locator(".product-card")).to_have_count(1)
                    p.click(".product-card .product-name")
                total = p.locator(".tira > li:not(.ph-video)").count() or 3  # la página fija es de un producto de verdad
                p.click(".visor-ampliar:visible")
                visor, cuenta = p.locator("dialog.visor"), p.locator(".visor-cuenta")
                expect(visor).to_be_visible()
                expect(cuenta).to_have_text(f"1 de {total}")  # el video no entra
                p.keyboard.press("ArrowRight")
                expect(cuenta).to_have_text(f"2 de {total}")
                p.click(".visor-lupa")
                expect(p.locator(".visor-lupa")).to_have_attribute("aria-label", "Alejar")
                p.click(".visor-minis button:nth-child(3)")
                expect(cuenta).to_have_text(f"3 de {total}")
                expect(p.locator(".visor-lupa")).to_have_attribute("aria-label", "Acercar")
                self.assertLessEqual(p.evaluate("document.querySelector('.visor').scrollWidth - innerWidth"), 0)
                r = Axe().run(p, context=".visor", options={"preload": False, "runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}).response
                self.assertEqual([f"{v['id']}: {n['target'][0]}" for v in r["violations"] for n in v["nodes"]], [])
                p.keyboard.press("Escape")
                expect(visor).to_be_hidden()
                if "?" in ruta:
                    expect(p.locator("#carousel-counter")).to_have_text("3 / 4")
                if ruta == "/":
                    expect(p.locator("#modal-overlay")).to_have_class("modal-overlay open")
                self.sin_fallas()

    def test_producto_que_no_existe(self):
        p = self.abrir("/producto?nuevo=99999", espera="#sin-producto:visible")
        self.assertIn("noindex", p.get_attribute("meta[name=robots]", "content"))

        p = self.abrir("/producto/99999", espera="#sin-producto:visible")  # sin página fija: 404.html lo busca en la base
        self.assertTrue(p.url.endswith("/producto?nuevo=99999"), p.url)

    def test_pagina_fija_de_producto(self):
        for ancho in (1280, 390):
            with self.subTest(ancho=ancho):
                p = self.abrir("/producto?id=5&m=abc&c=nov", ancho=ancho, espera="#ficha .visor-ampliar")
                self.assertTrue(p.url.split("?")[0].endswith("/producto/5"), p.url)
                self.assertNotIn("id=", p.url)
                self.assertGreater(p.locator(".datos tr").count(), 3)
                total = p.locator(".tira > li").count()
                expect(p.locator(".cuenta")).to_have_text(f"1 / {total}")
                p.click(".mini li:nth-child(2) button")
                expect(p.locator(".cuenta")).to_have_text(f"2 / {total}")
                if ancho > 760:
                    p.click(".flecha.sig")
                    expect(p.locator(".cuenta")).to_have_text(f"3 / {total}")
                p.click(".cta [data-consult-id]")
                expect(p.locator(".consult-bar")).to_have_class(re.compile("visible"))
                self.assertIn("/producto/5", unquote(p.get_attribute(".wa-float", "href")))
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.sin_fallas()

    def test_ficha_como_se_usa(self):
        """Los pasos se tocan, avanzan y cambian el dibujo."""
        for ancho in (1280, 390):
            with self.subTest(ancho=ancho):
                p = self.abrir("/producto/188", ancho=ancho, espera="#como-se-usa.viva")
                p.locator("#como-se-usa .escena").scroll_into_view_if_needed()
                expect(p.locator(".pasos li.ya")).to_contain_text("Así trabaja")
                p.locator(".pasos li").nth(2).locator("button").click()
                expect(p.locator(".pasos li.ya")).to_contain_text("Desenchufá")
                expect(p.locator(".pasos [aria-current=step]")).to_have_count(1)
                expect(p.locator(".escena .capa.on")).to_have_count(1)
                # tocar varios seguidos, sin esperar a que cargue ninguno: queda solo el último, sin nada tapándolo
                p.evaluate("document.querySelectorAll('.pasos button').forEach((b, k) => k && k < 4 && b.click())")
                expect(p.locator(".escena .capa")).to_have_count(1)
                expect(p.locator(".pasos li").nth(3)).to_have_class(re.compile("ya"))
                p.locator(".pasos li").first.locator("button").click()
                self.assertEqual(p.locator(".tam .este").count(), 1)
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.sin_fallas()

    def test_datos_maliciosos_no_se_ejecutan(self):
        for ruta, espera in (("/", ".product-card"), ("/producto?nuevo=7", "#product-name:not(:empty)")):
            with self.subTest(ruta):
                p = self.abrir(ruta, TRAMPA, espera=espera)
                p.wait_for_timeout(700)
                p.evaluate("document.querySelectorAll('.filter-pill path').forEach(x => x.dispatchEvent(new MouseEvent('click', {bubbles: true})))")
                self.assertIsNone(p.evaluate("window.__x ?? null"))

    def test_si_la_base_no_responde(self):
        p = self.abrir("/", None, espera="#products-grid .no-results")
        self.assertGreaterEqual(p.locator("#products-grid .no-results a[href^='/categoria/']").count(), 5)
        p = self.abrir("/producto?id=7", None)
        p.wait_for_url("**/producto/7")

    def test_arrepentimiento(self):
        p = self.abrir("/arrepentimiento")
        p.evaluate("window.open = u => { window.__abrio = u; return null; }")
        p.click("button[value=wa]")
        self.assertTrue(p.is_visible("#arrep-error"))
        self.assertIsNone(p.evaluate("window.__abrio ?? null"))
        for k, v in {"nombre": "Ana & Cía #1", "contacto": "ana@ejemplo.com", "producto": "Picadora"}.items():
            p.fill(f"[name={k}]", v)
        p.click("button[value=wa]")
        texto = p.evaluate("new URL(window.__abrio).searchParams.get('text')")
        self.assertRegex(texto, r"derecho de arrepentimiento[\s\S]*ARR-\d{8}-\w{4}[\s\S]*Ana & Cía #1")
        self.sin_fallas()

    def test_nada_se_sale_de_la_pantalla(self):
        for ancho in (360, 768, 1280):
            for ruta in ("/", "/producto?nuevo=7", "/producto/7", "/categoria/gastronomia", "/guias", "/equipamiento", "/preguntas-frecuentes", "/terminos", "/privacidad", "/arrepentimiento"):
                with self.subTest(ruta, ancho=ancho):
                    p = self.abrir(ruta, ancho=ancho)
                    p.wait_for_load_state("load")
                    self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_accesibilidad(self):
        """Contraste, etiquetas, orden de títulos y teclado, con las reglas de axe (WCAG 2 AA)."""
        for ancho in (390, 1280):
            for ruta, espera in (("/", ".product-card"), ("/producto?nuevo=7", "#product-name:not(:empty)"), ("/producto/7", None), ("/categoria/gastronomia", None), ("/guias", None), ("/equipamiento", None),
                                 ("/preguntas-frecuentes", None), ("/terminos", None), ("/privacidad", None), ("/arrepentimiento", None), ("/404", None), ("/panel", None)):
                with self.subTest(ruta, ancho=ancho):
                    p = self.abrir(ruta, ancho=ancho, espera=espera)
                    p.wait_for_timeout(900)  # que terminen las apariciones: a media transparencia el contraste da mal
                    r = Axe().run(p, options={"preload": False, "runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}).response
                    self.assertEqual([f"{v['id']}: {n['target'][0]} {(n['any'] or [{}])[0].get('message', '')[:150]}" for v in r["violations"] for n in v["nodes"][:12]], [])

    # ---------- el panel ----------
    def panel(self):
        p = self.abrir("/panel")
        p.wait_for_load_state("load")
        p.evaluate("d => { state.cats = d.categories; state.subcats = d.subcategories; state.products = d.products; }", BUENO)
        return p

    def test_el_panel_frena_datos_invalidos(self):
        p = self.panel()
        p.evaluate("newProduct()")
        def probar(**campos):
            return p.evaluate("""c => { const f = $('modal-form'); $('modal-msg').textContent = '';
              for (const [k, v] of Object.entries({ name: 'Algo', img: '', short: '', descr: '', ...c })) f.elements[k].value = v;
              const r = collectProduct(); return [r, $('modal-msg').textContent]; }""", campos)
        self.assertIn("obligatorio", probar(name="  ")[1])
        for malo in ("javascript:alert(1)", "data:text/html,x", "foto.jpg", "https://usuario:clave@x.com/a.jpg"):
            self.assertIn("no es válido", probar(img=malo)[1], malo)
        self.assertIn("muy largo", probar(short="x" * 301)[1])
        bien = probar(name=" Pico\u202e  de\u200b prueba ", img="http://ejemplo.com/a.jpg", descr="Uno\r\nDos\x00")[0]
        self.assertEqual((bien["name"], bien["slug"], bien["img"], bien["descr"]), ("Pico de prueba", "pico-de-prueba", "https://ejemplo.com/a.jpg", "Uno\nDos"))

    def test_el_panel_deja_los_ocultos_al_final(self):
        """Se ordene como se ordene, primero lo que está en la web. Y a un oculto no se le pide que esté completo."""
        p = self.panel()
        p.evaluate("""() => { const [a, b] = state.products; state.products = [{ ...a, id: 1, name: 'Aaa oculto', active: false, subcats: [], descr: '', short: '', img: '', sort: 0, created_at: '2026-12-30T10:00:00Z', updated_at: '2026-12-30T10:00:00Z' },
          { ...a, created_at: '2026-01-01T10:00:00Z', updated_at: '2026-02-01T10:00:00Z' }, { ...b, created_at: '2026-01-02T10:00:00Z', updated_at: '2026-01-02T10:00:00Z' }]; }""")
        for orden, primero in (("recent", "Picadora N° 22"), ("new", "Tijera de poda"), ("name", "Picadora N° 22"), ("sort", "Picadora N° 22")):
            with self.subTest(orden):
                nombres = p.evaluate("k => { state.psort = k; renderProducts(); return [...document.querySelectorAll('.p-nom')].map(x => x.textContent); }", orden)
                self.assertEqual((nombres[0], nombres[-1]), (primero, "Aaa oculto"))
        self.assertEqual(p.evaluate("[...document.querySelectorAll('#product-pills .pill')].map(x => x.textContent)"), ["Todos3", "Ocultos1", "Sin subcategoría1"])

    def test_el_panel_solo_sube_fotos_y_videos(self):
        p = self.panel()
        self.assertEqual(p.evaluate("Promise.all(['image/svg+xml', 'text/html', 'application/pdf', '', 'constructor'].map(type => subir(new File(['x'], 'foto.jpg', { type }))))"), [None] * 5)

    # ---------- estadísticas ----------
    def visitas(self):
        """Ayer entraron tres personas (una consultó), anteayer una y hace diez días dos. Siempre al mediodía, para que no dependa de la hora."""
        hoy, filas = datetime.datetime.now().astimezone().replace(hour=12, minute=0, second=0, microsecond=0), []
        for dias, quienes in ((10, "de"), (2, "a"), (1, "abc")):
            for n, q in enumerate(quienes):
                for i, (tipo, x) in enumerate([("session_start", {"meta": {"device": "mobile", "source": MALO, "new_visitor": True}}), ("geo", {"meta": {"cc": "AR", "country": "Argentina", "region": MALO, "city": "Rosario"}}), ("pageview", {}),
                                               ("search", {"query": MALO, "meta": {"results": 0}}), ("product_view", {"product_id": 7})] + ([("whatsapp_click", {"product_id": 7})] if q == "c" else [])):
                    filas.append({"id": len(filas) + 1, "created_at": (hoy - datetime.timedelta(days=dias) + datetime.timedelta(minutes=n * 9, seconds=i * 20)).isoformat(), "session_id": f"s{dias}{q}", "visitor_id": q,
                                  "type": tipo, "path": "inicio", "product_id": None, "query": None, "meta": {}, **x})
        robot = {"session_id": "robot", "visitor_id": "robot", "type": "page_time", "path": "inicio", "product_id": None, "query": None, "meta": {"seconds": 6, "scroll": 0}}  # avisa que se va sin haber entrado: no cuenta
        return filas + [{**robot, "id": len(filas) + 1, "created_at": (hoy - datetime.timedelta(days=1)).isoformat()}]

    def elegir_dia(self, p, hace):
        d = p.evaluate("n => Fechas.sumar(Fechas.dia(Date.now()), -n)", hace)
        if not p.locator(f".cal [data-dia='{d}']").count():
            p.click(".cal [data-mes='-1']")
        p.click(f".cal [data-dia='{d}']")

    def test_estadisticas_de_una_fecha(self):
        for ancho in (360, 1280):
            with self.subTest(ancho=ancho):
                p = self.con_sesion(self.JEFA, {"analytics_events": self.visitas()}, ancho=ancho)
                self.entrar(p, "jefa")
                expect(p.locator("#admin-view")).to_be_visible()
                p.evaluate("document.querySelector('[data-tab=estadisticas]').click()")
                numero, dif = lambda k: p.locator(f"#stats-kpis [data-k={k}] strong"), lambda k: p.locator(f"#stats-kpis [data-k={k}] .es-dif")
                expect(numero("sessions")).to_have_text("4")
                expect(numero("visitors")).to_have_text("3")
                expect(p.locator("#stats-compara")).to_contain_text("No hay datos anteriores")
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                bajadas = lambda: len([t for t, q in self.pedidos if t == "analytics_events"])
                antes = bajadas()

                p.click("#stats-fecha")
                expect(p.locator(".cal [data-modo=uno]")).to_have_attribute("aria-pressed", "true")
                self.elegir_dia(p, 1)
                expect(p.locator(".cal")).to_have_count(0)
                expect(p.locator("#stats-periodo")).to_contain_text("Ayer, ")
                expect(numero("visitors")).to_have_text("3")
                expect(dif("visitors")).to_contain_text("antes 1")
                expect(numero("wa")).to_have_text("1")
                expect(p.locator("#stats-hours-card")).to_be_hidden()
                expect(p.locator("#stats-serie-t")).to_have_text("Personas por hora")
                p.click("#stats-antes")
                expect(numero("visitors")).to_have_text("1")
                self.assertEqual(bajadas(), antes, "lo que ya se bajó no se vuelve a pedir")

                p.click("#stats-fecha")
                p.click(".cal [data-modo=varios]")
                self.elegir_dia(p, 1)
                self.elegir_dia(p, 10)  # al revés también vale
                expect(numero("sessions")).to_have_text("6")
                expect(p.locator("#stats-periodo")).to_contain_text("Del ")
                p.click("#stats-kpis [data-k=wa]")
                expect(p.locator("#stats-serie-t")).to_have_text("Consultas por WhatsApp por día")
                p.click("#stats-fecha")
                p.keyboard.press("Escape")
                expect(p.locator(".cal")).to_have_count(0)
                expect(numero("sessions")).to_have_text("6")

                self.assertIsNone(p.evaluate("window.__x ?? null"))
                self.sin_fallas()  # antes de axe, que pide las tipografías por su cuenta y la CSP lo frena
                axe = lambda: [f"{v['id']}: {n['target'][0]}" for v in Axe().run(p, options={"preload": False, "runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}).response["violations"] for n in v["nodes"]]
                for parte in ("productos", "personas", "recorridos", "resumen"):
                    p.click(f"#stats-partes [data-parte={parte}]")
                    expect(p.locator(f"#stats-body > [data-parte={parte}]")).to_be_visible()
                    self.assertEqual(axe(), [], parte)
                p.click("#stats-fecha")
                expect(p.locator(".cal")).to_be_visible()
                self.assertEqual(axe(), [], "calendario")

    def test_una_visita_termina_a_los_30_minutos(self):
        """Una pestaña que queda abierta no es una visita de horas, y cerrarla al otro día no es volver a entrar."""
        r = self.panel().evaluate("""() => {
            const e = (min, type, meta = {}) => ({ created_at: new Date(Date.UTC(2026, 0, 5, 12, min)).toISOString(), session_id: 's', visitor_id: 'v', type, meta });
            const visitas = l => buildSessions(l).map(s => [s.events.length, (new Date(s.end) - new Date(s.start)) / 60000, s.meta.source, s.meta.new_visitor]);
            const entra = [e(0, 'session_start', { source: 'Google', new_visitor: true }), e(0, 'pageview'), e(29, 'product_view')];
            return [visitas([...entra, e(58, 'page_time', { seconds: 3480 })]), visitas([...entra, e(2000, 'page_time', { seconds: 120000 })]), visitas([...entra, e(60, 'pageview'), e(65, 'whatsapp_click')]), visitas([e(0, 'page_time')])];
        }""")
        self.assertEqual(r, [[[4, 58, "Google", True]], [[3, 29, "Google", True]], [[3, 29, "Google", True], [2, 5, "Google", False]], []])

    def test_estadisticas_sin_internet(self):
        p = self.con_sesion(self.JEFA, {"analytics_events": self.visitas()})
        cortado = lambda r: r.abort()
        p.route("**/rest/v1/analytics_events*", cortado)
        self.entrar(p, "jefa")
        expect(p.locator("#admin-view")).to_be_visible()
        p.evaluate("document.querySelector('[data-tab=estadisticas]').click()")
        expect(p.locator("#stats-error")).to_contain_text("No se pudieron cargar")
        p.unroute("**/rest/v1/analytics_events*", cortado)
        p.click("#stats-error button")
        expect(p.locator("#stats-kpis [data-k=sessions] strong")).to_have_text("4")
        expect(p.locator("#stats-error")).to_be_hidden()

    def test_visitas_desde_mails(self):
        """Cuenta lo que consultan ya adentro de la web y cuando vuelven otro día, y separa lo que tocan en el mail."""
        hoy, filas = datetime.datetime.now().astimezone().replace(hour=12, minute=0, second=0, microsecond=0) - datetime.timedelta(days=2), []

        def pasa(quien, visita, minuto, tipo, producto=None, **meta):
            filas.append({"id": len(filas) + 1, "created_at": (hoy + datetime.timedelta(minutes=minuto)).isoformat(), "visitor_id": quien, "session_id": visita, "type": tipo, "path": "x", "product_id": producto, "query": None, "meta": meta})
        pasa("ana", "a1", 0, "mail_click", 7, lead="embutidos-norte-12", campaign="verano", landing="producto")
        pasa("ana", "a1", 0, "geo", isp="Telecom", city="Rosario", region="Santa Fe")
        pasa("ana", "a1", 1, "product_view", 7)
        pasa("ana", "a2", 1440, "whatsapp_click", None, where="catalogo")
        pasa("ana", "a2", 1440, "consult_list", None, ids=[7, 8])
        pasa("beto", "b1", 5, "mail_click", None, lead=MALO, landing=MALO)
        pasa("robot", "r1", 6, "mail_click", 7, lead="embutidos-norte-12", landing="producto")
        pasa("robot", "r1", 6, "geo", isp="Microsoft Azure")
        pasa("caro", "c1", 9, "mail_click", None, lead="carnes-sur-3", landing="whatsapp", action="whatsapp")
        pasa("caro", "c1", 9, "whatsapp_click", 8, where="mail", products=[8])
        for ancho in (390, 1280):
            with self.subTest(ancho=ancho):
                p = self.con_sesion(self.JEFA, ancho=ancho)

                def eventos(r):
                    q = {k: v[0] for k, v in parse_qs(urlsplit(r.request.url).query).items()}
                    tipos = re.findall(r"\w+", q.get("type", "").split(".", 1)[-1])
                    r.fulfill(status=200, content_type="application/json", headers=self.CORS, body=json.dumps([f for f in filas if f["type"] in tipos and ("visitor_id" not in q or f["visitor_id"] in q["visitor_id"])]))
                p.route("**/rest/v1/analytics_events*", eventos)
                self.entrar(p, "jefa")
                expect(p.locator("#admin-view")).to_be_visible()
                p.evaluate("document.querySelector('[data-tab=mail]').click()")
                expect(p.locator("#mail-kpis .kpi")).to_have_text([re.compile(t) for t in ("Veces que entraron3", "Empresas3", "Productos vistos1", "Consultaron desde la web1", "Consultaron desde el mail1", "Empresas que consultaron2 de 3")])
                expect(p.locator("#mail-kpis .check-hint")).to_contain_text("No se cuentan 1 entrada automática")
                expect(p.locator("#mail-wa-leads")).to_contain_text("Embutidos Norte")
                expect(p.locator("#mail-wa-products")).to_contain_text("Tijera de poda")
                expect(p.locator("#mail-recent tbody tr")).to_have_count(3)
                expect(p.locator("#mail-recent tbody tr").first).to_contain_text("Consultó desde el mail")
                expect(p.locator("#mail-recent tbody tr").last).to_contain_text(re.compile(r"Vio 1 producto\s*Consultó desde la web el \d+/\d+\s*Picadora N° 22 · Tijera de poda"))
                self.assertEqual(self.axe(p), [])
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.assertIsNone(p.evaluate("window.__x || null"))
                self.sin_fallas()

    def test_consulta_desde_otra_pagina(self):
        """Entra a un producto desde el mail, pasa a la categoría y toca WhatsApp ahí: se anota en el momento y con el mismo código."""
        ctx = self.chrome.new_context(user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1", viewport={"width": 390, "height": 800})
        self.addCleanup(ctx.close)
        ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', { get: () => false })")
        p, llego = ctx.new_page(), []

        def anotar(r):
            if r.request.method == "POST":
                llego.extend(json.loads(r.request.post_data))
            r.fulfill(status=200, content_type="application/json", headers=self.CORS, body="[]")
        ctx.route("**/*.supabase.co/**", anotar)
        ctx.route(re.compile(r"ipwho\.is|ipapi\.co|wa\.me|whatsapp\.com|mercadolibre"), lambda r: r.abort())
        web = f"http://web.localhost:{PUERTO}"  # en localhost no se cuenta nada
        p.goto(web + "/producto/7?m=embutidos-norte-12&c=verano")
        for _ in range(40):
            if any(e["type"] == "mail_click" for e in llego):
                break
            p.wait_for_timeout(100)
        entrada = next(e for e in llego if e["type"] == "mail_click")
        self.assertEqual((entrada["product_id"], entrada["meta"]["lead"]), (7, "embutidos-norte-12"))
        for ruta in ("/categoria/gastronomia", "/catalogo", "/preguntas-frecuentes"):
            with self.subTest(ruta):
                p.goto(web + ruta)
                p.wait_for_load_state("load")
                antes = len(llego)
                p.evaluate("document.querySelector('.wa-float').addEventListener('click', e => e.preventDefault()); document.querySelector('.wa-float').click()")
                p.wait_for_timeout(300)
                nuevos = [e for e in llego[antes:] if e["type"] == "whatsapp_click"]
                self.assertEqual([(e["visitor_id"], e["meta"]["where"]) for e in nuevos], [(entrada["visitor_id"], ruta[1:])])

    # ---------- usuarios ----------
    NICO = {"id": "00000000-0000-4000-8000-000000000002", "usuario": "nico", "nombre": "Nico", "admin": False, "permisos": ["compra"], "activo": True}
    JEFA = {**NICO, "id": "00000000-0000-4000-8000-000000000001", "usuario": "jefa", "nombre": "Jefa", "admin": True, "permisos": []}

    def con_sesion(self, yo, base=None, ancho=1280):
        """El panel con Supabase Auth de mentira. `self.red` = False: se corta internet."""
        p = self.abrir("/panel", base={**BUENO, **(base or {})}, ancho=ancho)
        self.yo, self.red, self.entradas, self.enviados = yo, True, [], []
        cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*"}

        def responder(r, cuerpo, status=200):
            if r.request.method == "OPTIONS":
                return r.fulfill(status=200, headers=cors)
            return r.fulfill(status=status, content_type="application/json", headers=cors, body=json.dumps(cuerpo)) if self.red else r.abort()

        # vence en 30 segundos, menos de lo que Supabase deja pasar antes de renovar: al volver a abrir, el panel tiene que renovarla solo
        parte = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
        token = lambda: ".".join([parte({"alg": "HS256"}), parte({"sub": self.NICO["id"], "exp": int(time.time()) + 30}), "firma"])

        def cuenta(r):
            if r.request.url.endswith("/user"):
                return responder(r, {"id": self.NICO["id"], "email": "x@x.com"})
            responder(r, {"access_token": token(), "refresh_token": "r", "token_type": "bearer", "expires_in": 30, "expires_at": int(time.time()) + 30, "user": {"id": self.NICO["id"], "email": "x@x.com"}})
        p.route("**/auth/v1/**", cuenta)
        p.route("**/rest/v1/rpc/panel_yo", lambda r: responder(r, self.yo))

        def entrar(r):
            self.entradas.append(r.request.post_data_json)
            bien = r.request.post_data_json["pin"] == "482913"
            responder(r, {"access_token": token(), "refresh_token": "r"} if bien else {"error": "Usuario o PIN incorrectos."}, 200 if bien else 401)
        p.route("**/api/prospector?a=entrar", entrar)

        def api(r):
            self.enviados.append((r.request.headers.get("x-panel"), r.request.post_data_json))
            b = r.request.post_data_json
            responder(r, {**{k: b[k] for k in ("usuario", "nombre", "es_admin", "permisos", "activo")}, "id": b.get("id") or "nueva"})
        p.route("**/api/prospector?a=usuario_guardar", api)
        ui = RAIZ / "api/_lib/ui"
        p.route("**/api/prospector?a=respaldo_ui", lambda r: responder(r, {k: (ui / ("respaldo." + k)).read_text(encoding="utf-8") for k in ("js", "css")} if self.yo.get("admin") or self.yo.get("reanuda") else {"error": "x"}, 200 if self.yo.get("admin") or self.yo.get("reanuda") else 404))
        return p

    def entrar(self, p, usuario="Nico", pin="482913"):
        p.fill("#login-user", usuario)
        for n in pin:  # como en el celular: tocando los números; con el sexto entra solo
            p.click(f"#teclado [data-k='{n}']")

    def pestanas(self, p):
        return p.eval_on_selector_all(".admin-tabs .tab", "l => l.map(x => x.dataset.tab)")

    def test_cada_uno_ve_solo_lo_suyo(self):
        p = self.con_sesion(self.NICO)
        self.entrar(p)
        expect(p.locator("#tab-compra")).to_be_visible()
        self.assertEqual(self.entradas, [{"usuario": "Nico", "pin": "482913"}])
        self.assertEqual(self.pestanas(p), ["compra"])
        self.assertEqual(p.locator("#admin-user").inner_text(), "Nico")
        p.goto(WEB + "/panel#usuarios")
        p.reload()
        expect(p.locator("#tab-compra")).to_be_visible()
        expect(p.locator("#tab-usuarios")).to_be_hidden()
        self.sin_fallas()

    def test_usuario_y_llave_de_repuesto(self):
        p = self.con_sesion(self.JEFA)
        for usuario, pide in (("nico", "PIN de 6 números"), ("UsuarioEbtools", "PIN de 6 números"), ("nico2", "PIN de 6 números"), ("a@b.com", "Contraseña")):
            p.fill("#login-user", usuario)
            self.assertEqual((p.inner_text("#login-pass-t"), p.is_visible("#teclado"), p.is_visible("#login-btn")), (pide, "PIN" in pide, "PIN" not in pide), usuario)
        self.entrar(p, pin="111111")
        expect(p.locator("#login-error")).to_have_text("Usuario o PIN incorrectos. Son 6 números, de a dos.")
        self.assertEqual(p.input_value("#login-pass"), "", "se vacía para probar de nuevo")

    def test_teclado_del_pin(self):
        p = self.con_sesion(self.NICO, ancho=360)
        casas = lambda: p.eval_on_selector_all("#login-form .pin-casas i", "l => l.map(x => x.dataset.n || '_').join('')")
        tocar = lambda k: p.click(f"#teclado [data-k='{k}']")
        for k in "482":
            tocar(k)
        self.assertEqual(p.inner_text("#login-cuenta"), "3 de 6")
        p.wait_for_timeout(900)
        self.assertEqual(casas(), "•••___", "se tapan como en el celular")
        tocar("ver")
        self.assertEqual(casas(), "482___")
        tocar("borrar")
        self.assertEqual(casas(), "48____")
        p.focus("#login-pass")
        p.keyboard.type("2x9 13")  # con el teclado de la computadora: solo entran números
        self.assertEqual(casas(), "482913")
        expect(p.locator("#login-error")).to_have_text("Escribí tu usuario.")
        self.assertEqual(self.entradas, [])
        tocar("5")
        self.assertEqual(casas(), "482913", "nunca más de seis")
        p.fill("#login-user", "nico")
        p.keyboard.press("Tab")
        expect(p.locator("#tab-compra")).to_be_visible()
        self.assertEqual(self.entradas, [{"usuario": "nico", "pin": "482913"}])
        p.click("#logout-btn") if p.is_visible("#logout-btn") else p.evaluate("document.querySelector('#logout-btn').click()")
        expect(p.locator("#login-user")).to_have_value("nico")
        self.sin_fallas()

    def test_la_sesion_queda_abierta(self):
        p = self.con_sesion(self.NICO)
        self.entrar(p)
        expect(p.locator("#tab-compra")).to_be_visible()
        p.reload()
        expect(p.locator("#tab-compra")).to_be_visible()
        self.assertEqual(len(self.entradas), 1, "no volvió a pedir el PIN")
        self.red = False
        p.reload()
        expect(p.locator("#login-error")).to_contain_text("sigue abierta", timeout=45000)
        expect(p.locator("#login-user")).to_be_hidden()
        self.red = True
        expect(p.locator("#tab-compra")).to_be_visible(timeout=45000)
        p.click("#logout-btn")
        expect(p.locator("#login-user")).to_be_visible()
        self.assertEqual(p.evaluate("Object.keys(localStorage).filter(k => k.startsWith('sb-'))"), [])

    def test_desactivado_o_sin_permisos(self):
        p = self.con_sesion({"id": "x", "activo": False})
        self.entrar(p)
        expect(p.locator("#login-error")).to_contain_text("desactivado")
        expect(p.locator("#admin-view")).to_be_hidden()
        self.yo = {**self.NICO, "permisos": []}
        self.entrar(p)
        expect(p.locator("#sin-permisos")).to_be_visible()
        self.assertEqual(self.pestanas(p), [])
        self.sin_fallas()

    def test_crear_y_cambiar_usuarios(self):
        gente = [{"id": self.JEFA["id"], "usuario": "jefa", "nombre": "Jefa", "es_admin": True, "permisos": [], "activo": True, "visto_at": None},
                 {"id": self.NICO["id"], "usuario": "nico", "nombre": MALO, "es_admin": False, "permisos": ["compra"], "activo": True, "visto_at": None}]
        hist = [{"id": 41, "created_at": "2026-01-01T10:00:05Z", "quien": "x", "quien_nombre": MALO, "accion": "cambió", "cosa": "products", "nombre": MALO, "detalle": "name,featured,featured_sort"}]
        p = self.con_sesion(self.JEFA, {"panel_usuarios": gente, "panel_historial": hist})
        self.entrar(p, "jefa")
        p.click(".admin-tabs [data-tab=usuarios]")
        expect(p.locator(".us-item")).to_have_count(2)
        expect(p.locator("#us-historial small")).to_have_text("nombre, portada")
        self.assertRegex(p.inner_text("#us-historial li div"), r"N\.º 41\s+01/01/2026, \d\d:00:05")
        self.assertEqual(p.evaluate("['permisos:web+compra,activo:no', 'permisos:', 'es_admin:si,pin'].map(Usuarios.cambios)"),
                         ["permisos: Cómo se ve la web + Detalle de compra, desactivado: no puede entrar", "permisos: ninguno", "administra todo, PIN"])
        p.click("#us-nuevo")
        p.fill("[name=nombre]", "Martín Gómez")
        self.assertEqual(p.input_value("[name=usuario]"), "martin")
        pin = p.input_value("[name=pin]")
        self.assertRegex(pin, r"^\d{6}$")
        self.assertNotIn(pin, re.sub(r"\s", "", p.evaluate("document.body.innerText")))
        p.check("[name=permisos][value=catalogo]")
        p.check("[name=permisos][value=escaneo]")
        p.click("#modal-save")
        expect(p.locator("#modal-title")).to_have_text("Pasale estos datos a Martín Gómez")
        sesion, b = self.enviados[0]
        self.assertEqual((sesion, b["usuario"], b["pin"], b["es_admin"], b["permisos"]), (sesion, "martin", pin, False, ["escaneo", "catalogo"]))
        self.assertRegex(sesion, r"\.firma$")
        self.assertNotIn(pin, p.evaluate("document.body.innerText"), "el PIN no tiene que llegarle al bot")
        p.click("#modal-cancel")
        p.click(f".us-item[data-u='{self.JEFA['id']}']")
        expect(p.locator("[name=es_admin]")).to_be_hidden()
        self.assertEqual(p.locator("[name=activo]").count(), 0, "nadie se desactiva solo")
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_revisar_faltantes(self):
        p = self.con_sesion(self.JEFA)
        contesta = {}
        p.route("**/rest/v1/rpc/historial_revisar", lambda r: r.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"}, body=json.dumps(contesta)))
        self.entrar(p, "jefa")
        p.click(".admin-tabs [data-tab=usuarios]")
        for dice, texto in (({"ok": True, "total": 12, "huella": "aa", "huella_vista": None}, "Está completo: 12"), ({"ok": True, "total": 15, "huella": "bb", "huella_vista": "aa"}, "Está completo: 15"),
                            ({"ok": False, "numero": 7, "que": "falta"}, "Falta el movimiento N.º 7"), ({"ok": False, "numero": 7, "que": "tocado"}, "N.º 7 fue cambiado"),
                            ({"ok": True, "total": 14, "huella": "cc", "huella_vista": None}, "había 15 y ahora hay 14"), ({"ok": True, "total": 16, "huella": "dd", "huella_vista": "zz"}, "no son los mismos")):
            contesta.clear()
            contesta.update(dice)
            p.click("#us-revisar")
            expect(p.locator("#us-revision")).to_contain_text(texto)
        self.sin_fallas()

    def test_pin_sugerido(self):
        p = self.con_sesion(self.JEFA)
        pines = p.evaluate("Array.from({ length: 2000 }, Usuarios.pinNuevo)")
        self.assertEqual([x for x in pines if not re.fullmatch(r"\d{6}", x) or len(set(x)) < 4], [])
        self.assertGreater(len(set(pines)), 1950)

    def test_usuarios_foto_de_perfil(self):
        """Cada uno pone la suya: se achica antes de mandarla y aparece donde estaban las iniciales. Si en la ficha hay otra cosa, quedan las iniciales."""
        gente = [{**{k: q[k] for k in ("id", "usuario", "nombre", "permisos", "activo")}, "es_admin": q["admin"], "visto_at": None, "created_at": "2026-01-01T10:00:00Z", "foto": f} for q, f in ((self.JEFA, None), (self.NICO, 'x" onerror="window.__x=1'))]
        for ancho in (1280, 390):
            with self.subTest(ancho=ancho):
                p = self.deposito("todo", base={"panel_usuarios": gente}, ancho=ancho)
                if ancho < 600:
                    p.click("#barra-mas")
                    p.wait_for_timeout(400)
                expect(p.locator("#mi-cara .us-cara")).to_have_text("J")
                expect(p.get_by_role("button", name="Jefa Poner foto")).to_be_visible()
                self.assertEqual(self.axe(p), [])
                p.click("#mi-cara")
                self.assertEqual(p.locator("[data-c=sacar]").count(), 0)
                p.set_input_files("#cara-foto", {"name": "nota.txt", "mimeType": "text/plain", "buffer": b"hola"})
                expect(p.locator("#cara-hoja .st-error")).to_have_text("No se pudo leer esa foto. Probá con otra.")
                p.set_input_files("#cara-foto", {"name": "gato.png", "mimeType": "image/png", "buffer": PIXEL})
                expect(p.locator("#cara-hoja")).to_be_hidden()
                expect(p.locator("#mi-cara .us-cara img")).to_have_attribute("src", re.compile(r"^data:image/jpeg;base64,/9j/"))
                guardadas = [d["dato"] for n, d in self.llamadas if n == "mi_foto"]
                self.assertEqual((len(guardadas), len(guardadas[0]) < 40000), (1, True))
                p.evaluate("abrirMenu(false); document.querySelector('[data-tab=usuarios]').click()")
                expect(p.locator(".us-item")).to_have_count(2)
                self.assertEqual(p.locator(".us-item .us-cara img").count(), 1)
                expect(p.locator(".us-item", has_text="Nico").locator(".us-cara")).to_have_text("N")
                p.evaluate("document.querySelector('#mi-cara').click()")
                p.wait_for_timeout(200)
                self.assertEqual(self.axe(p), [])
                p.click("[data-c=sacar]")
                expect(p.locator("#cara-hoja")).to_be_hidden()
                self.assertEqual([d["dato"] for n, d in self.llamadas if n == "mi_foto"][-1], "")
                self.assertEqual(p.locator("#mi-cara img, .us-item .us-cara img").count(), 0)
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.assertIsNone(p.evaluate("window.__x || null"))
                self.sin_fallas()

    def test_usuarios_en_el_celular(self):
        gente = [{"id": str(i), "usuario": "u" * 30, "nombre": "Nombre larguísimo " * 3, "es_admin": False, "permisos": ["compra", "catalogo", "web", "estadisticas", "prospeccion"], "activo": i < 2, "visto_at": None} for i in range(3)]
        hist = [{"id": 1, "created_at": "2026-01-01T10:00:00Z", "quien": "x", "quien_nombre": "Nombre larguísimo " * 3, "accion": "cambió", "cosa": "products", "nombre": "Producto " * 12, "detalle": "name,descr"}]
        for ancho in (360, 1280):
            with self.subTest(ancho=ancho):
                p = self.con_sesion(self.JEFA, {"panel_usuarios": gente, "panel_historial": hist}, ancho=ancho)
                self.entrar(p, "jefa")
                expect(p.locator("#admin-view")).to_be_visible()
                p.evaluate("document.querySelector('[data-tab=usuarios]').click()")
                expect(p.locator(".us-item")).to_have_count(3)
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                axe = lambda: [f"{v['id']}: {n['target'][0]}" for v in Axe().run(p, options={"preload": False, "runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}).response["violations"] for n in v["nodes"]]
                p.wait_for_timeout(400)
                self.assertEqual(axe(), [])
                p.click("#us-nuevo")
                p.wait_for_timeout(400)
                self.assertEqual(axe(), [])

    # ---------- stock, etiquetas y pedidos ----------
    CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-expose-headers": "*"}

    def deposito(self, permisos, stock=(), base=None, ancho=390, pestana="stock", contesta=None, fondo=None):
        """Entra al panel con esos permisos. Lo que se le pide a la base queda en self.llamadas; `self.cortes` = cuántas veces se corta internet."""
        yo = self.JEFA if permisos == "todo" else {**self.NICO, "permisos": permisos}
        p = self.con_sesion(yo, base, ancho=ancho)
        self.llamadas, self.cortes, self.contesta, self.buscado, self.movs = [], 0, {**(contesta or {})}, [], {"vivos": [], "borrados": []}
        self.fondo = {"control_avisos": {"rojos": 0, "que": None, "toca": False, "terminado": None}, "en_pausa": False, "sorpresa_mia": None, "qr_ver": True, **(fondo or {})}

        def rpc(r):
            nombre = r.request.url.split("/rpc/")[1]
            if r.request.method == "OPTIONS":
                return r.fulfill(status=200, headers=self.CORS)
            if nombre == "stock_lista":
                return r.fulfill(status=200, content_type="application/json", headers=self.CORS, body=json.dumps(list(stock)))
            if nombre == "movimientos_buscar":
                b = r.request.post_data_json
                self.buscado.append(b)
                l = self.movs["borrados" if b["f"]["borrados"] else "vivos"]
                gente = {m["quien"]: m["quien_nombre"] for m in l}
                return r.fulfill(status=200, content_type="application/json", headers=self.CORS, body=json.dumps({
                    "total": len(l), "entro": sum(m["cantidad"] for m in l if m["tipo"] == "entro"), "salio": -sum(m["cantidad"] for m in l if m["tipo"] == "salio"), "conteos": sum(m["tipo"] == "conteo" for m in l),
                    "personas": [{"id": k, "nombre": n, "n": sum(m["quien"] == k for m in l)} for k, n in gente.items()], "productos": len({m["product_id"] for m in l}), "filas": l[:b["cuantos"]]}))
            if nombre in ("control_avisos", "en_pausa", "sorpresa_mia", "qr_ver"):  # las pide solo, de fondo
                return r.fulfill(status=200, content_type="application/json", headers=self.CORS, body=json.dumps(self.fondo.get(nombre)))
            self.llamadas.append((nombre, r.request.post_data_json))
            if self.cortes:
                self.cortes -= 1
                return r.abort()
            st, cuerpo = self.contesta.get(nombre, (200, None))
            r.fulfill(status=st, content_type="application/json", headers=self.CORS, body=json.dumps(cuerpo))
        p.route(re.compile(r"/rpc/(stock_|movimientos_|pedido_|venta|resumenes_|control_|sorpresa_|respaldo_|en_pausa|limpiar|qr_|mi_foto)"), rpc)
        self.entrar(p)
        expect(p.locator("#admin-view")).to_be_visible()
        p.evaluate("k => document.querySelector(`.admin-tabs [data-tab=${k}]`).click()", pestana)
        return p

    HAY = [{"product_id": 7, "cantidad": 240, "unidad": "caja", "minimo": 300, "contado": True, "contado_at": "2026-01-01T10:00:00Z"}]
    ciega = [{**HAY[0], "cantidad": None, "minimo": None}]

    def axe(self, p):
        p.wait_for_timeout(400)
        return [f"{v['id']}: {n['target'][0]}" for v in Axe().run(p, options={"preload": False, "runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}).response["violations"] for n in v["nodes"]]

    def test_stock_provisorio(self):
        """Lo que no se contó muestra en amarillo lo que dice Mercado Libre. Es para tener una idea: no se suma ni se resta, y al contar no se dice el número."""
        sin = {"cantidad": None, "unidad": "unidad", "minimo": None, "contado": False, "contado_at": None, "vendido": 0}
        base = {"products": [producto(7, name="Picadora N° 22"), producto(8, name="Tijera"), producto(9, name="Atadora"), producto(10, name="Boquilla"), producto(11, name="Acople")]}
        hay = [{**self.HAY[0], "minimo": None, "provisorio": None}, {"product_id": 8, **sin, "provisorio": 1240}, {"product_id": 9, **sin, "provisorio": 0}, {"product_id": 10, **sin, "provisorio": None}]
        for ancho in (1280, 390):
            with self.subTest(ancho=ancho):
                p = self.deposito("todo", hay, base=base, ancho=ancho)
                nombres, cartel = p.locator(".st-item > b"), p.locator("#st-prov")
                expect(nombres).to_have_text(["Picadora N° 22", "Atadora", "Tijera", "Acople", "Boquilla"])  # contados, provisorios, y los que no tienen ningún número
                expect(p.locator(".st-item[data-p='8'] .st-num.prov")).to_have_text("1.240unidadesProvisorio")
                expect(p.locator(".st-item[data-p='9'] .st-num.prov")).to_have_text("0unidadesProvisorio")
                expect(p.locator(".st-item .tag")).to_have_text(["Sin contar", "Sin contar"])
                expect(p.locator("#st-pills .pill")).to_have_text(["Todos 5", "Sin contar 4", "Provisorio 2"])
                expect(cartel).to_contain_text("Los números en amarillo son los que dice Mercado Libre")
                expect(cartel.locator("strong")).to_have_text("Faltan contar 4 productos.")
                self.assertEqual(self.axe(p), [])
                p.click("[data-f=falta]")
                expect(nombres).to_have_text(["Atadora", "Tijera", "Acople", "Boquilla"])  # con número provisorio o sin nada: falta contarlos
                expect(cartel).to_be_visible()
                p.click("[data-f=prov]")
                expect(nombres).to_have_text(["Atadora", "Tijera"])
                expect(cartel).to_be_visible()
                self.assertEqual(self.axe(p), [])
                p.click(".st-item[data-p='8']")
                expect(p.locator("#st-hoja .st-cab p")).to_have_text("Todavía no se contó. El número en amarillo es de Mercado Libre: contá lo que haya.")
                self.assertNotIn("240", p.inner_text("#st-hoja"), "se cuenta sin saber cuánto dice")
                self.assertEqual(p.locator("[data-modo]").count(), 0, "no se suma ni se resta hasta contarlo")
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.sin_fallas()
        self.contesta["stock_contar"] = (200, {"numero": 9, "hora": "2026-01-01T10:00:00Z", "contado": 5, "unidad": "unidad", "coincide": True, "primero": True, "cantidad": 0, "antes": None})
        hay[1] = {**hay[1], "cantidad": 5, "contado": True, "contado_at": "2026-01-01T10:00:00Z", "provisorio": None}
        p.click("#st-hoja [data-k='5']")
        p.click("#st-dale")
        expect(p.locator("#st-hoja-t")).to_have_text("Primer conteo guardado")
        p.click("#st-hoja button:has-text('Listo')")
        expect(p.locator(".st-item > b")).to_have_text(["Atadora"])  # la que se contó deja de ser provisoria
        p.click("#st-pills [data-f='']")
        expect(p.locator(".st-item[data-p='8'] .st-num")).to_have_text("5unidades")
        expect(p.locator("#st-prov strong")).to_have_text("Faltan contar 3 productos.")
        self.sin_fallas()

    def test_stock_de_kits_repetidos_y_full(self):
        """Lo que se arma con otros alcanza hasta donde llega la parte que menos hay, y no se toca: se cuenta cada parte. Lo que está en Full se dice aparte."""
        sin = {"cantidad": None, "unidad": "unidad", "minimo": None, "contado": False, "contado_at": None, "vendido": 0, "provisorio": None, "en_full": None}
        parte = lambda p, n=1: {"producto": p, "unidades": n}
        base = {"products": [producto(7, name="Picadora"), producto(8, name="Tijera"), producto(9, name="Kit " + MALO, lleva=[parte(7), parte(8, 2)]), producto(10, name="Picadora repetida", lleva=[parte(7)]),
                             producto(11, name="Exprimidor"), producto(12, name="Kit sin datos", lleva=[parte(8), parte(13)]), producto(13, name="Mangas", lleva=[parte(13), parte(8)])]}  # las mangas tienen stock propio: solo vienen con algo
        hay = [{**self.HAY[0], "minimo": None, "provisorio": None, "en_full": 5}, {"product_id": 8, **sin, "provisorio": 13, "en_full": 4}, {"product_id": 11, **sin, "en_full": 1030}]
        for ancho in (1280, 390):
            with self.subTest(ancho=ancho):
                p = self.deposito("todo", hay, base=base, ancho=ancho)
                uno = lambda i: p.locator(f".st-item[data-p='{i}']")
                expect(uno(9).locator(".st-num.prov")).to_have_text("6unidadesProvisorio")  # 240 picadoras, pero solo 13 tijeras y lleva dos
                expect(uno(9).locator("b small")).to_have_text("Se arma con 2 productos")
                expect(uno(10).locator(".st-dos > span")).to_have_text(["Nuestrocajas240", "Full5"])
                expect(uno(10).locator("b small")).to_have_text("Es lo mismo que Picadora")
                expect(uno(11).locator(".st-dos > span")).to_have_text(["Nuestrosin contar—", "Full1.030"])
                expect(uno(8).locator(".st-dos > span")).to_have_text(["Nuestroprovisorio13", "Full4"])
                uno(8).click()
                expect(p.locator("#st-hoja .st-aparte")).to_have_text("En Full hay 4 más. Los tiene Mercado Libre: no los cuentes.")
                self.assertNotIn("13", p.inner_text("#st-hoja"), "se cuenta sin saber cuánto dice")
                p.click("#st-hoja [data-h=cerrar]")
                expect(uno(12)).to_have_text(re.compile(r"^\s*Kit sin datosSe arma con 2 productos\s*$"))
                expect(p.locator("#st-pills .pill")).to_have_text(["Todos 7", "Sin contar 3", "Provisorio 1", "En Full 3"])
                expect(p.locator("#st-prov")).to_contain_text("En verde, lo que está en el depósito de Full: va aparte y no se cuenta. Faltan contar 3 productos.")
                self.assertEqual(self.axe(p), [])
                uno(9).click()
                expect(p.locator("#st-hoja .st-cab p")).to_have_text("No tiene stock propio: cuando se vende, sale todo esto.")
                expect(p.locator("#st-hoja [data-parte] b")).to_have_text(["1 × PicadoraQuedan 240 cajas", "2 × Tijera13 unidades, provisorio"])
                self.assertEqual(p.locator("#st-n, #st-dale").count(), 0, "un kit no se suma, ni se resta, ni se cuenta")
                self.assertEqual(self.axe(p), [])
                p.click("#st-hoja [data-parte='7']")
                expect(p.locator("#st-hoja-t")).to_have_text("Picadora")
                expect(p.locator("#st-hoja .st-cab p")).to_have_text("Lo que sumes o restes cambia solo lo nuestro")
                expect(p.locator("#st-hoja .st-dos > span")).to_have_text(["Nuestrocajas240", "Full5"])
                p.click("#st-hoja [data-modo=conteo]")
                expect(p.locator("#st-hoja .st-aparte")).to_have_text("En Full hay 5 más. Los tiene Mercado Libre: no los cuentes.")
                self.assertEqual(p.locator("#st-hoja .st-dos").count(), 0, "se cuenta sin mirar cuánto dice el sistema")
                self.assertEqual(self.axe(p), [])
                p.click("#st-hoja [data-modo=entro]")
                self.contesta["stock_mover"] = (200, {"numero": 12, "hora": "2026-01-01T10:00:00Z", "cantidad": 10, "antes": 240, "despues": 250, "unidad": "caja"})
                p.keyboard.type("10")
                p.click("#st-dale")
                expect(p.locator("#st-hoja .st-listo .st-dos > span")).to_have_text(["Nuestrocajas250", "Full5"])  # sumar no toca lo de Full
                self.assertEqual(self.axe(p), [])
                p.click("#st-hoja .btn-primary")
                p.click("#st-pills [data-f=full]")
                expect(p.locator(".st-item > b")).to_have_text(["Picadora", "Tijera", "Exprimidor"])
                p.click("#st-pills [data-f='']")
                p.click(".st-item[data-p='7']")
                p.click("#st-hoja [data-h=cerrar]")
                self.assertEqual(p.evaluate("Stock.escaneado('https://www.ebtools.com.ar/q/10')"), "")
                expect(p.locator("#st-hoja-t")).to_have_text("Picadora")  # el sticker del repetido abre el que se cuenta
                p.click("#st-hoja [data-h=cerrar]")
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.assertIsNone(p.evaluate("window.__x || null"))
                self.sin_fallas()

    def test_stock_provisorio_para_quien_no_cuenta(self):
        """Quien solo escanea ve el número pero no puede contar; a quien solo cuenta no le llega; y con la base sin actualizar queda como antes."""
        fila = {"product_id": 7, "cantidad": None, "unidad": "unidad", "minimo": None, "contado": False, "contado_at": None, "vendido": 0}
        p = self.deposito(["escaneo"], [{**fila, "provisorio": 12}])
        expect(p.locator(".st-item[data-p='7'] .prov strong")).to_have_text("12")
        p.click(".st-item[data-p='7']")
        expect(p.locator("#st-hoja .st-cab p")).to_have_text("Todavía no se contó. El número en amarillo es de Mercado Libre.")
        expect(p.locator("#st-hoja .st-aviso")).to_contain_text("Pedile a alguien que pueda contar")
        for permisos, stock in ((["conteo"], [{**fila, "provisorio": None}]), ("todo", [fila])):
            p = self.deposito(permisos, stock)
            expect(p.locator(".st-item .tag")).to_have_text(["Sin contar", "Sin contar"])
            self.assertEqual(p.locator("[data-f=prov], .prov").count(), 0)
            expect(p.locator("#st-prov")).to_be_hidden()
            p.click(".st-item[data-p='7']")
            expect(p.locator("#st-hoja .st-cab p")).to_have_text("Todavía no se contó")
            self.sin_fallas()

    def quedan(self, p, n):
        """Cuántas ventas dice la base que están por despachar: n["ml"] de Mercado Libre y n["anotadas"]. Y de qué se le pregunta al servidor, en self.servidor."""
        self.servidor = []
        p.route(re.compile(r"/rest/v1/ventas[?]select=id&"), lambda r: r.fulfill(status=200, headers={**self.CORS, "content-range": "0-0/%d" % (0 if "estado=eq.pendiente" not in r.request.url else n["ml" if "canal=eq.mercadolibre" in r.request.url else "anotadas"])}))
        p.route(re.compile(r"/api/prospector[?]a=ml_"), lambda r: (self.servidor.append(r.request.url.split("a=")[1]), r.fulfill(status=200, content_type="application/json", body=json.dumps({"configurada": True, "conectada": True, "cuenta": "EBTOOLS", "sincronizado": None, "error": None, "desde": "2026-01-05T17:42:10Z"})))[1])

    def test_verificacion_con_el_qr(self):
        """El interruptor es de quien administra y vale para todas las ventas. Al prenderlo mira en Mercado Libre qué ya salió, y pregunta solo por las anotadas."""
        for ancho in (1280, 390):
            with self.subTest(ancho=ancho):
                p, n = self.deposito("todo", base={"ventas": [self.VENTA]}, pestana="ventas", fondo={"qr_ver": False}, ancho=ancho), {"ml": 3, "anotadas": 1200}
                self.quedan(p, n)
                p.evaluate("Ventas.traer()")
                llave, hoja = p.locator("#ve-llave"), p.locator("#ve-hoja")
                expect(p.locator("#ve-ml")).to_contain_text("EBTOOLS")
                expect(llave).to_have_attribute("aria-checked", "false")
                expect(p.locator("#ve-qr")).to_contain_text("Nadie tiene que escanear lo que sale")
                self.assertGreaterEqual(min(llave.bounding_box()[k] for k in ("width", "height")), 44)
                self.assertEqual(self.axe(p), [])
                llave.click()
                expect(hoja).to_contain_text("Hay 1.200 ventas anotadas por despachar. ¿Ya salieron?")
                expect(hoja).to_contain_text("De Mercado Libre quedan 3 ventas que todavía no salieron")
                self.assertEqual(self.servidor[-1], "ml_salieron", "primero se fija allá qué ya salió")
                self.assertEqual(self.axe(p), [])
                p.click("#ve-hoja [data-h=cerrar]")
                self.assertEqual(self.llamadas, [], "cerrar no cambia nada")
                llave.click()
                self.cortes = 1
                p.click("[data-prender=si]")
                expect(p.locator("#ve-error")).to_contain_text("No hay internet")
                expect(llave).to_have_attribute("aria-checked", "false")
                self.contesta["qr_guardar"] = (200, 1200)
                p.click("[data-prender=si]")
                expect(p.locator("#toast")).to_have_text("Verificación prendida. 1.200 ventas pasaron a Despachadas")
                self.assertEqual(self.llamadas[-1], ("qr_guardar", {"prendida": True, "salieron": True}))
                expect(hoja).to_be_hidden()
                expect(llave).to_have_attribute("aria-checked", "true")
                expect(p.locator("#ve-qr")).to_contain_text("las ventas de Mercado Libre y las que se anotan")
                self.assertEqual(self.axe(p), [])
                # se apaga, y con una sola por despachar que sigue acá
                p.once("dialog", lambda d: d.dismiss())
                llave.click()
                self.assertEqual(len(self.llamadas), 2, "si se arrepiente no se apaga")
                p.once("dialog", lambda d: d.accept())
                self.contesta["qr_guardar"] = (200, 0)
                n.update(ml=0, anotadas=1)
                llave.click()
                expect(p.locator("#toast")).to_have_text("Verificación apagada")
                self.assertEqual(self.llamadas[-1], ("qr_guardar", {"prendida": False, "salieron": False}))
                llave.press("Space")
                expect(hoja).to_contain_text("Hay 1 venta anotada por despachar. ¿Ya salió?")
                self.assertNotIn("De Mercado Libre", hoja.inner_text())
                p.click("[data-prender=no]")
                expect(p.locator("#toast")).to_have_text("Verificación prendida")
                self.assertEqual(self.llamadas[-1], ("qr_guardar", {"prendida": True, "salieron": False}))
                # si solo quedan de Mercado Libre, no hay nada que preguntar
                p.once("dialog", lambda d: d.accept())
                n.update(ml=1, anotadas=0)
                llave.click()
                expect(llave).to_have_attribute("aria-checked", "false")
                llave.click()
                expect(p.locator("[data-prender]")).to_have_text(["Prender"])
                expect(hoja).to_contain_text("De Mercado Libre queda 1 venta que todavía no salió")
                self.assertNotIn("anotada", hoja.inner_text())
                p.click("[data-prender]")
                expect(llave).to_have_attribute("aria-checked", "true")
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.assertIsNone(p.evaluate("window.__x || null"))
                self.sin_fallas()

    def test_ya_salio(self):
        """Con la verificación apagada no se escanea. Lo de Mercado Libre se cierra solo; de lo anotado se dice si ya salió, al anotarlo o después."""
        ahora = datetime.datetime.now(datetime.timezone.utc)
        venta = lambda i, salio=0, envio=None, dias=0, **k: {**self.VENTA, "id": i, "canal": "mercadolibre" if envio else "directo", "cliente": "Luis", "contacto": "", "direccion": "", "nota": "", "referencia": "", "ml_id": envio and "2000",
                                                             "created_at": (ahora - datetime.timedelta(days=dias)).isoformat(), "ml_lineas": [{"orden": "1", "item": "MLA1", "variante": "", "cantidad": 5, "cancelada": False, "envio": envio, "ml_publicaciones": {"titulo": "x", "product_id": 7, "ignorar": False}}] if envio else [],
                                                             "venta_items": [{"product_id": 7, "producto": "Picadora", "cantidad": 5, "despachado": salio, "devuelto": 0}], **k}
        base = {"ventas": [venta(31), venta(32, envio="77"), venta(33, 2), venta(34, estado="despachada"), venta(35, 5, estado="despachada"), venta(36, envio="-"), venta(37, envio="78", dias=6)]}
        p = self.deposito(["ventas"], base=base, pestana="ventas", fondo={"qr_ver": False})
        botones = lambda i: p.locator(".ve-item").nth(i).locator("button").all_inner_texts()
        expect(p.locator(".ve-item")).to_have_count(7)
        self.assertEqual([botones(i) for i in range(7)], [["Ya salió", "Corregir", "Cancelar venta"], ["Cancelar venta"], ["Terminar así"], [], [], ["Ya salió", "Cancelar venta"], ["Ya salió", "Cancelar venta"]],
                         "las de Mercado Libre se cierran solas; a mano, si no van por su envío o si pasaron días y no avisó")
        self.assertEqual(p.locator(".ve-item", has_text="Se cierra sola cuando Mercado Libre avisa que salió.").count(), 2)
        expect(p.locator(".ve-item").nth(5)).to_contain_text("No va por Mercado Envíos: cuando salga, tocá Ya salió.")
        expect(p.locator(".ve-item li small")).to_have_text(["Falta que salga", "Falta que salga", "Salieron 2, faltan 3", "Salió sin escanear", "Salió todo", "Falta que salga", "Falta que salga"])
        expect(p.locator("#ve-qr")).to_be_hidden()  # la prende quien administra
        expect(p.locator("#ve-intro")).to_contain_text("se cierra solo cuando sale")
        self.assertNotIn("escane", p.inner_text("#ve-intro"))
        self.assertEqual(self.axe(p), [])
        dichos, self.contesta["venta_cambiar"] = [], (200, None)
        p.on("dialog", lambda d: (dichos.append(d.message), d.accept()))
        p.click(".ve-item [data-id='31'][data-ya]")
        expect(p.locator("#toast")).to_have_text("Listo: pasó a Despachadas")
        self.assertEqual((dichos, self.llamadas[-1]), (["¿Ya salió esta venta? Pasa a Despachadas."], ("venta_cambiar", {"numero": 31, "nuevo": "despachada"})))

        def anotar(como):
            p.click("#ve-nueva")
            p.fill("#ve-cliente", "Luis")
            p.fill("#ve-buscar", "picad")
            p.click("#ve-res [data-p='7']")
            expect(p.locator("#ve-guardar button")).to_have_text(["Guardar: ya salió", "Guardar: sale después"])
            p.click(f"#ve-guardar [data-h={como}]")
        self.contesta["venta_crear"] = (200, 40)
        anotar("salio")
        expect(p.locator("#toast")).to_have_text("Venta N.º 40 anotada y despachada")
        self.assertEqual([x[0] for x in self.llamadas[-2:]] + [self.llamadas[-1][1]], ["venta_crear", "venta_cambiar", {"numero": 40, "nuevo": "despachada"}])
        expect(p.locator("#ve-estados .on")).to_have_text("Despachadas")
        anotar("guardar")
        expect(p.locator("#toast")).to_have_text("Venta N.º 40 anotada. Falta que salga")
        self.assertEqual(self.llamadas[-1][0], "venta_crear", "sale después: queda por despachar")
        expect(p.locator("#ve-estados .on")).to_have_text("Por despachar")
        self.contesta["venta_cambiar"] = (400, {"code": "P0001", "message": "No se pudo cerrar"})
        anotar("salio")
        expect(p.locator("#toast")).to_have_text("No se pudo cerrar")
        expect(p.locator("#ve-hoja")).to_be_hidden()  # quedó anotada, y por despachar
        self.sin_fallas()
        # prendida, o con la base sin actualizar, todo sigue como siempre
        for qr in (True, None):
            p = self.deposito("todo", base=base, pestana="ventas", fondo={"qr_ver": qr})
            expect(p.locator(".ve-item")).to_have_count(7)
            self.assertEqual(p.locator("[data-ya]").count(), 0)
            expect(p.locator("#ve-intro")).to_contain_text("cuando lo escanean al salir")
            (expect(p.locator("#ve-qr")).to_be_visible if qr else expect(p.locator("#ve-qr")).to_be_hidden)()
            self.sin_fallas()

    def test_restar_stock(self):
        p = self.deposito(["escaneo"], self.HAY)
        expect(p.locator(".st-item[data-p='7'] .st-num")).to_have_text("240cajas")
        p.click(".st-item[data-p='7']")
        self.assertEqual(p.locator("[data-modo]").count(), 2, "sin permiso de conteo no aparece Contar")
        for k in ("9", "9", "9"):
            p.click(f"#st-hoja [data-k='{k}']")
        expect(p.locator("#st-queda")).to_have_text("No alcanza: quedan 240")
        self.assertTrue(p.is_disabled("#st-dale"))
        for k in ("borrar", "borrar", "borrar", "5", "0"):
            p.click(f"#st-hoja [data-k='{k}']")
        expect(p.locator("#st-dale")).to_have_text("Restar 50 cajas")
        p.click("[data-motivo=rotura]")
        p.click("#st-dale")
        expect(p.locator("#st-error")).to_contain_text("Contá qué pasó")
        self.assertEqual(self.llamadas, [])
        p.fill("#st-nota", "se cayó")
        p.click("#st-dale")
        expect(p.locator("#st-error")).to_have_text("Falta la foto de lo que se rompió.")
        subidas = []
        p.route("**/storage/v1/object/roturas/**", lambda r: subidas.append((r.request.method, r.request.url.split("/roturas/")[1], r.request.headers.get("content-type"))) or r.fulfill(
            status=200, content_type="application/json", headers=self.CORS, body='{"Key":"roturas/x.jpg"}'))
        p.set_input_files("#st-foto", str(RAIZ / "assets/icon.png"))
        expect(p.locator(".st-rota")).to_contain_text("Foto lista")
        self.assertEqual(p.input_value("#st-nota"), "se cayó", "sacar la foto no borra lo que ya puso")
        self.cortes = 1
        p.click("#st-dale")
        expect(p.locator("#st-error")).to_contain_text("no se anota dos veces")
        self.contesta["stock_mover"] = (200, {"numero": 7, "hora": "2026-01-01T10:00:00Z", "cantidad": -50, "antes": 240, "despues": 190, "unidad": "caja"})
        p.click("#st-dale")
        expect(p.locator("#st-hoja-t")).to_have_text("Restaste 50 cajas")
        (_, a), (_, b) = self.llamadas
        self.assertEqual(a, b, "al reintentar va el mismo pedido, para que se anote una sola vez")
        self.assertEqual({k: a[k] for k in ("producto", "cantidad", "motivo", "nota")}, {"producto": 7, "cantidad": 50, "motivo": "rotura", "nota": "se cayó"})
        self.assertEqual(a["foto"], a["pedido"] + ".jpg")
        self.assertEqual([x[:2] for x in subidas if x[0] == "POST"], [("POST", a["foto"])], "la foto se sube una sola vez, aunque haya que reintentar")
        self.contesta["stock_deshacer"] = (200, {"numero": 8})
        p.click("[data-h=deshacer]")
        expect(p.locator("#toast")).to_contain_text("N.º 8")
        self.assertEqual(self.llamadas[-1][1]["movimiento"], 7)
        self.sin_fallas()

    VENTA = {"id": 31, "created_at": "2026-01-01T10:00:00Z", "canal": "mercadolibre", "cliente": MALO, "contacto": MALO, "direccion": MALO, "referencia": MALO, "nota": MALO, "estado": "pendiente", "quien_nombre": MALO,
             "venta_items": [{"product_id": 7, "producto": MALO, "cantidad": 50, "despachado": 0, "devuelto": 0}]}

    def test_escanear_y_elegir_la_venta(self):
        """Lo que sale por una venta tiene que decir de cuál es, y las que no alcanzan no se pueden tocar."""
        p = self.deposito(["escaneo"], [{**self.HAY[0], "vendido": 50}])
        expect(p.locator(".st-item[data-p='7'] .st-num em")).to_have_text("50 por salir")
        p.click(".st-item[data-p='7']")
        for k in "50":
            p.click(f"#st-hoja [data-k='{k}']")
        v = lambda i, falta: {"id": i, "created_at": "2026-01-01T10:00:00Z", "canal": "mercadolibre", "cliente": MALO, "referencia": MALO, "falta": falta}
        self.contesta["ventas_para"] = (200, [v(30, 20), v(31, 50)])
        self.contesta["stock_mover"] = (200, {"numero": 7, "hora": "2026-01-01T10:00:00Z", "cantidad": -50, "antes": 240, "despues": 190, "unidad": "caja"})
        p.click("#st-dale")
        expect(p.locator(".st-pregunta")).to_have_text("¿De qué venta?")
        self.assertEqual([b.get_attribute("data-venta") for b in p.locator(".st-ventas button").all()], ["31", "30"], "primero las que alcanzan")
        self.assertTrue(p.is_disabled("[data-venta='30']"))
        self.assertEqual(p.locator("[data-h=nueva]").count(), 0, "sin permiso de ventas no puede anotar una")
        self.cortes = 1
        p.click("[data-venta='31']")
        expect(p.locator("#st-error")).to_contain_text("no se anota dos veces")
        p.click("[data-venta='31']")
        expect(p.locator("#st-hoja-t")).to_have_text("Restaste 50 cajas")
        a, b = [c for n, c in self.llamadas if n == "stock_mover"]
        self.assertEqual((a, a["venta"], a["motivo"]), (b, 31, "venta"))
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_escanear_una_venta_que_no_esta(self):
        """Quien no tiene Ventas la anota ahí mismo y la mercadería sale: queda sin confirmar."""
        p = self.deposito(["escaneo"], self.HAY)
        p.click(".st-item[data-p='7']")
        p.click("#st-hoja [data-k='5']")
        self.contesta["ventas_para"] = (200, [{"id": 31, "created_at": "2026-01-01T10:00:00Z", "canal": "directo", "cliente": "Carnicería López", "referencia": "", "falta": 5}])
        self.contesta["stock_vender"] = (200, {"numero": 7, "hora": "2026-01-01T10:00:00Z", "cantidad": -5, "antes": 240, "despues": 235, "unidad": "caja", "venta": 32, "confirmar": True})
        p.click("#st-dale")
        p.click("[data-h=falta]")
        p.click("#st-dale")
        expect(p.locator("#st-error")).to_have_text("Poné a quién se le vendió.")
        p.fill("#st-cliente", " carniceria lopez")
        p.keyboard.press("Enter")
        expect(p.locator("#st-error")).to_contain_text("ya está en la lista, con la venta N.º 31")
        p.click("[data-h=lista]")
        p.click("[data-h=falta]")
        self.assertEqual([n for n, _ in self.llamadas if n.startswith("stock_")], [], "todavía no salió nada")
        p.fill("#st-cliente", MALO)
        p.fill("#st-ref", " 0012 ")
        self.cortes = 1
        p.click("#st-dale")
        expect(p.locator("#st-error")).to_contain_text("no se anota dos veces")
        p.click("[data-h=lista]")
        p.click("#st-dale")
        expect(p.locator("#st-hoja-t")).to_have_text("Restaste 5 cajas")
        expect(p.locator(".st-listo .st-aviso")).to_contain_text("Falta que la confirmen en Ventas")
        a, b = [c for n, c in self.llamadas if n == "stock_vender"]
        self.assertEqual((a, a["producto"], a["cantidad"], a["cliente"], a["referencia"]), (b, 7, 5, MALO, "0012"))
        self.assertEqual([n for n, _ in self.llamadas if n == "stock_mover"], [])
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_anotar_y_confirmar(self):
        """Lo que anotaron al escanear se cuenta en el menú, y alguien de Ventas dice si existe."""
        venta = lambda i, **k: {**self.VENTA, "id": i, "canal": "directo", "cliente": "Luis", "contacto": "", "referencia": "", "estado": "despachada", "confirmacion": "pendiente", "confirmo": "", "confirmada_at": None, "quien": "otra", **k}
        base = {"ventas": [venta(33), venta(32, cliente=MALO), venta(34, quien=self.NICO["id"])]}
        p = self.deposito(["ventas"], base=base, pestana="ventas")
        cuantas = [2]
        p.route(re.compile(r"/rest/v1/ventas[?]select=id&"), lambda r: r.fulfill(status=200, headers={**self.CORS, "access-control-expose-headers": "content-range", "content-range": "0-0/%d" % cuantas[0]}))
        p.evaluate("Ventas.abrir()")
        expect(p.locator(".admin-tabs [data-ventas]")).to_have_text("2")
        expect(p.locator("#ve-estados .on")).to_have_text("Por confirmar (2)")
        q = [q for t, q in self.pedidos if t == "ventas"][-1]
        self.assertEqual((q["confirmacion"], q["estado"]), (["eq.pendiente"], ["neq.cancelada"]))
        expect(p.locator(".ve-item .tag").first).to_have_text("Sin confirmar")
        self.assertEqual(p.locator("[data-confirmar='34']").count(), 0, "la suya la confirma otra persona")
        p.click("[data-confirmar='32']")
        self.assertEqual(p.input_value("#ve-cliente"), MALO)
        p.fill("#ve-cliente", "")
        p.click("[data-h=confirmar]")
        expect(p.locator("#ve-error")).to_have_text("Falta el nombre del cliente.")
        p.fill("#ve-cliente", "Luis Pérez")
        p.fill("#ve-contacto", "11 5555 0142")
        self.cortes = 1
        p.click("[data-h=confirmar]")
        expect(p.locator("#ve-error")).to_contain_text("No hay internet")
        cuantas[0] = 1
        p.click("[data-h=confirmar]")
        expect(p.locator("#toast")).to_have_text("Venta N.º 32 confirmada")
        self.assertEqual(self.llamadas[-1], ("venta_confirmar", {"numero": 32, "bien": True, "cliente": "Luis Pérez", "contacto": "11 5555 0142", "referencia": ""}))
        expect(p.locator(".admin-tabs [data-ventas]")).to_have_text("1")
        cuantas[0] = 0
        p.on("dialog", lambda d: d.accept())
        p.click("[data-rechazar='33']")
        expect(p.locator("#toast")).to_contain_text("en rojo en el resumen")
        self.assertEqual(self.llamadas[-1], ("venta_confirmar", {"numero": 33, "bien": False}))
        expect(p.locator(".admin-tabs [data-ventas]")).to_be_hidden()
        expect(p.locator("#ve-estados .on")).to_have_text("Por despachar")
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_restar_una_de_mercado_libre(self):
        """Mientras la cuenta no está conectada, sale con el número de la etiqueta del envío."""
        p = self.deposito(["escaneo"], self.HAY)
        p.click(".st-item[data-p='7']")
        p.click("#st-hoja [data-k='2']")
        self.contesta["ventas_para"] = (200, [])
        self.contesta["stock_mover"] = (200, {"numero": 7, "hora": "2026-01-01T10:00:00Z", "cantidad": -2, "antes": 240, "despues": 238, "unidad": "caja"})
        p.click("#st-dale")
        self.assertEqual(p.locator("[data-h=buscar]").count(), 0)
        p.click("[data-h=esMl]")
        p.click("#st-dale")
        expect(p.locator("#st-error")).to_contain_text("Poné el número de venta")
        p.fill("#st-ml", " 2000012345 ")
        self.cortes = 1
        p.click("#st-dale")
        expect(p.locator("#st-error")).to_contain_text("no se anota dos veces")
        p.click("#st-dale")
        expect(p.locator("#st-hoja-t")).to_have_text("Restaste 2 cajas")
        a, b = [c for n, c in self.llamadas if n == "stock_mover"]
        self.assertEqual((a, a["motivo"], a["nota"], "venta" in a), (b, "venta", "2000012345", False))
        self.sin_fallas()

    def test_ventas_de_full_y_de_kits(self):
        """Las de Full ya salieron, y no de acá. De un kit se ve con qué nombre se vendió y todo lo que hay que despachar."""
        venta = lambda i, items, lineas=(), **k: {**self.VENTA, "id": i, "cliente": "Luis", "contacto": "", "direccion": "", "nota": "", "referencia": "", "canal": "mercadolibre" if lineas else "directo", "ml_id": lineas and "2000", "ml_lineas": list(lineas),
                                                  "venta_items": [{"product_id": p, "producto": q, "cantidad": n, "despachado": 0, "devuelto": 0, "de": de} for p, q, n, de in items], **k}
        linea = lambda titulo, n=1, full=False, **k: {"orden": "1", "item": "MLA1", "variante": "", "cantidad": n, "cancelada": False, "envio": "7", "de_full": full, "ml_publicaciones": {"titulo": titulo, "product_id": 7, "ignorar": False, "unidades": 1, "ademas": [], **k}}
        base = {"products": [producto(7, name="Picadora"), producto(8, name="Tijera", lleva=[{"producto": 8, "unidades": 1}, {"producto": 7, "unidades": 3}]), producto(9, name="Kit de los dos", lleva=[{"producto": 7, "unidades": 1}, {"producto": 8, "unidades": 2}])],
                "ventas": [venta(41, [], [linea("Todo de Full " + MALO, 3, True, product_id=None)], estado="despachada"), venta(42, [(7, "Picadora", 2, ""), (8, "Tijera", 4, "")], [linea("Kit " + MALO, 2, ademas=[{"producto": 8, "unidades": 2}]), linea("Mangas", 1, True)]),
                           venta(43, [(7, "Picadora", 1, "Kit de los dos")]), venta(44, [(7, "Picadora", 1, "")], [linea("Una sola")]),
                           venta(45, [(7, "Picadora", 1, "")], [linea("La repetida", product_id=10)])]}
        base["products"].append(producto(10, name="Picadora repetida", lleva=[{"producto": 7, "unidades": 1}]))
        for ancho in (1280, 390):
            with self.subTest(ancho=ancho):
                p = self.deposito(["ventas"], base=base, pestana="ventas", ancho=ancho, fondo={"qr_ver": False})
                v = lambda n: p.locator(".ve-item").nth(n)
                expect(p.locator(".ve-item")).to_have_count(5)
                expect(v(0).locator("li")).to_have_text(["3 Todo de Full " + MALO + "Full: la despacha Mercado Libre de su depósito"])
                self.assertEqual(v(0).locator("button").count(), 0, "no hay nada que hacer: ni despacharla, ni decir qué producto es")
                expect(v(1).locator(".ve-kit")).to_have_text(["2 × Kit " + MALO])
                expect(v(1).locator("li")).to_have_text([re.compile("^2 PicadoraFalta que salga"), re.compile("^4 TijeraFalta que salga"), re.compile("^1 MangasFull: ")])
                expect(v(2).locator("li")).to_have_text(re.compile("^1 PicadoraDe: Kit de los dosFalta que salga"))
                self.assertEqual(v(3).locator(".ve-kit").count(), 0, "si es una sola cosa no hace falta repetirlo")
                expect(v(4).locator(".ve-kit")).to_have_text("1 × La repetida")
                self.assertEqual(self.axe(p), [])
                p.click("#ve-nueva")
                p.fill("#ve-buscar", "kit")
                p.click("#ve-res [data-p='9']")
                expect(p.locator("#ve-items b")).to_have_text("Kit de los dosSale: Picadora, 2 × Tijera")
                p.fill("#ve-buscar", "tijera")
                p.click("#ve-res [data-p='8']")
                expect(p.locator("#ve-items b")).to_have_text(["Kit de los dosSale: Picadora, 2 × Tijera", "TijeraViene con: 3 × Picadora"])
                self.assertEqual(self.axe(p), [])
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.assertIsNone(p.evaluate("window.__x || null"))
                self.sin_fallas()

    def test_anotar_una_venta(self):
        p = self.deposito(["ventas"], base={"ventas": [self.VENTA]}, pestana="ventas")
        self.assertEqual(self.pestanas(p), ["ventas"])
        expect(p.locator(".ve-item li small")).to_have_text("Falta que salga")
        p.click("#ve-nueva")
        p.click("[data-h=guardar]")
        expect(p.locator("#ve-error")).to_have_text("Falta el nombre del cliente.")
        self.assertNotIn("Mercado Libre", p.inner_text("#ve-hoja"), "esas entran solas")
        p.fill("#ve-cliente", "Luis")
        p.click("[data-h=guardar]")
        expect(p.locator("#ve-error")).to_have_text("Agregá qué se vendió.")
        p.fill("#ve-buscar", "picadora 22")
        p.click("#ve-res button")
        p.fill("#ve-items input", "12")
        p.click("#ve-items [data-mas]")
        self.cortes = 1
        p.click("[data-h=guardar]")
        expect(p.locator("#ve-error")).to_contain_text("no se anota dos veces")
        self.contesta["venta_crear"] = (200, 32)
        p.click("[data-h=guardar]")
        expect(p.locator("#toast")).to_contain_text("N.º 32")
        (_, a), (_, b) = self.llamadas
        self.assertEqual((a, a["canal"], a["cliente"], a["items"]), (b, "directo", "Luis", [{"id": 7, "cantidad": 13}]))
        p.on("dialog", lambda d: d.accept())
        self.contesta["venta_cambiar"] = (200, None)
        p.click("[data-a=cancelada]")
        expect(p.locator("#toast")).to_have_text("Venta cancelada")
        self.assertEqual(self.llamadas[-1], ("venta_cambiar", {"numero": 31, "nuevo": "cancelada"}))
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def planilla(self, archivo):
        """Un .xlsx, como lo ve Excel: { hoja: [[celda, ...], ...] }."""
        import zipfile
        from xml.etree import ElementTree
        ns, z = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}, zipfile.ZipFile(archivo)
        self.assertIsNone(z.testzip())
        hojas = [h.get("name") for h in ElementTree.fromstring(z.read("xl/workbook.xml")).iter("{%s}sheet" % ns["m"])]
        for n in z.namelist():
            ElementTree.fromstring(z.read(n))  # todo XML bien formado
        valor = lambda c: "".join(x.text or "" for x in c.iter("{%s}t" % ns["m"])) if c.get("t") == "inlineStr" else None if c.find("m:v", ns) is None else float(c.find("m:v", ns).text)
        return {h: [[valor(c) for c in f] for f in ElementTree.fromstring(z.read("xl/worksheets/sheet%d.xml" % (i + 1))).iter("{%s}row" % ns["m"])] for i, h in enumerate(hojas)}

    def test_informe_de_ventas(self):
        """Un Excel de un día, una semana, un mes, un año o los días que se elijan. Dice desde qué fecha y hora hay ventas de Mercado Libre."""
        cosa = lambda q, n: {"producto": q, "cantidad": n}
        linea = lambda q, n, precio, id_=None, cancelada=False, full=False, **k: {"cantidad": n, "cancelada": cancelada, "precio": precio, "de_full": full, "ml_publicaciones": {"titulo": q, "product_id": id_, "unidades": 1, "ademas": [], "ignorar": False, **k}}
        venta = lambda i, canal, dia, cosas=(), lineas=(), **k: {"id": i, "created_at": "2026-01-%02dT15:30:00Z" % dia, "canal": canal, "cliente": "Luis", "contacto": "", "direccion": "", "referencia": "", "nota": "", "estado": "despachada",
                                                                 "despachada_at": "2026-01-%02dT18:00:00Z" % dia, "quien_nombre": "Ana", "confirmacion": None, "venta_items": list(cosas), "ml_lineas": list(lineas), **k}
        ventas = [venta(1, "mercadolibre", 6, [cosa("Clipeadora", 1), cosa("Clips", 2)], [linea("Clipeadora + 2 cajas", 1, 90000.5, 5)]),
                  venta(2, "directo", 6, [cosa("Clips", 3)], cliente="=1+1 " + MALO, nota="Con \x0b control & \"comillas\"", estado="pendiente", despachada_at=None),
                  venta(3, "mercadolibre", 7, [], [linea("Conservadora", 2, 1000), linea("Otra", 9, 500, cancelada=True)]),
                  venta(4, "qr", 7, [cosa("Clips", 50)], estado="cancelada", despachada_at=None),
                  venta(5, "mercadolibre", 7, [], [linea("Combo de Full", 2, 700, 9, full=True, ademas=[{"producto": 8, "unidades": 3}])]),
                  venta(6, "directo", 7, [{**cosa("Clips", 1), "de": "Kit anotado"}])]
        base_ = {"products": [producto(7, name="Clips"), producto(8, name="Tijera", lleva=[{"producto": 8, "unidades": 1}, {"producto": 7, "unidades": 1}]), producto(9, name="Kit", lleva=[{"producto": 7, "unidades": 2}, {"producto": 8, "unidades": 1}])]}
        pedidas = []

        def base(r):
            if r.request.method == "HEAD":
                return r.fulfill(status=200, headers={**self.CORS, "content-range": "0-0/%d" % len(ventas)})
            pedidas.append(parse_qs(urlsplit(r.request.url).query))
            r.fulfill(status=200, headers=self.CORS, content_type="application/json", body=json.dumps(ventas))
        for ancho in (1280, 390):
            with self.subTest(ancho=ancho):
                p = self.deposito("todo", base=base_, pestana="ventas", ancho=ancho)
                self.quedan(p, {"ml": 0, "anotadas": 0})
                p.route(re.compile(r"/rest/v1/ventas[?]select=id[&%,]"), base)
                p.clock.set_fixed_time("2026-01-08T15:00:00Z")
                p.click("#ve-informe")
                hoja, fecha, cuantas = p.locator("#in-hoja"), p.locator("#in-fecha b"), p.locator("#in-cuantas")
                expect(fecha).to_have_text("Enero de 2026")
                expect(cuantas).to_have_text("6 ventas")
                expect(p.locator("#in-desde")).to_have_text(re.compile(r"^Las ventas de Mercado Libre están desde el 05/01/2026 a las \d\d:42, cuando se conectó la cuenta EBTOOLS\. Las anteriores no entran\.$"))
                expect(p.locator("[data-mover='1']")).to_be_disabled()  # todavía no hay nada más adelante
                self.assertEqual(self.axe(p), [])
                p.click("[data-mover='-1']")
                expect(fecha).to_have_text("Diciembre de 2025")
                p.click("[data-mover='1']")
                for tipo, nombre in (("anio", "Año 2026"), ("semana", "Del 5 al 11 de enero"), ("dia", "Jueves 8 de enero")):
                    p.click(f"[data-tipo={tipo}]")
                    expect(fecha).to_have_text(nombre)
                p.click("[data-mover='-1']")
                expect(fecha).to_have_text("Miércoles 7 de enero")
                p.click("#in-fecha")
                p.click(".cal [data-modo=varios]")
                p.click(".cal .cal-dias button:text-is('6')")
                p.click(".cal .cal-dias button:text-is('7')")
                expect(fecha).to_have_text("Del 6 al 7 de enero")
                expect(cuantas).to_have_text("6 ventas")
                with p.expect_download() as baja:
                    p.click("#in-bajar")
                self.assertEqual(baja.value.suggested_filename, "ventas-2026-01-06-al-2026-01-07.xlsx")
                desde, hasta = (datetime.datetime.fromisoformat(x.split(".", 1)[1].replace("Z", "+00:00")) for x in pedidas[-1]["created_at"])
                self.assertEqual((hasta - desde).days, 2)
                h = self.planilla(baja.value.path())
                self.assertEqual(list(h), ["Resumen", "Productos", "Día por día", "Publicaciones", "Venta por venta"])
                self.assertEqual(h["Resumen"][0], ["Ventas: Del 6 al 7 de enero"])
                self.assertIn("están desde el 05/01/2026", h["Resumen"][2][0])
                self.assertEqual(h["Resumen"][5:10], [["Mercado Libre", 2, 5, 0, 0, 92000.5], ["Mercado Libre Full", 1, 12, 0, 0, 1400], ["Directa", 2, 4, 1, 0, None], ["Pedido por QR", 0, 0, 0, 1, None], ["Total", 5, 21, 1, 1, 93400.5]])
                self.assertIn("no resta de nuestro stock", h["Resumen"][11][0])
                self.assertEqual(h["Productos"][1:], [["Clips", 10, 2, 4, 4, 4], ["Tijera", 8, 8, 1], ["Conservadora", 2, 2, 1], ["Clipeadora", 1, 1, 1]], "un kit cuenta cada cosa que trae, y lo cancelado no cuenta")
                self.assertEqual([f[1:3] for f in h["Día por día"][1:]], [[2, 6], [3, 15]])
                self.assertEqual(h["Publicaciones"][1:], [["Combo de Full", 2, 1, 1400], ["Conservadora", 2, 1, 2000], ["Clipeadora + 2 cajas", 1, 1, 90000.5]])
                detalle = h["Venta por venta"]
                self.assertEqual([(f[0], f[-1]) for f in detalle[1:]], [(1, "Ana"), (1, "Ana"), (2, "Ana"), (3, "Ana"), (4, "Ana"), (5, "Ana"), (5, "Ana"), (5, "Ana"), (6, "Ana")])
                self.assertEqual([f[3:8] for f in detalle[1:3] + detalle[6:]], [["Mercado Libre", "Luis", "Clipeadora", 1, "Clipeadora + 2 cajas"], ["Mercado Libre", "Luis", "Clips", 2, "Clipeadora + 2 cajas"],
                                 ["Mercado Libre Full", "Luis", "Clips", 4, "Combo de Full"], ["Mercado Libre Full", "Luis", "Tijera", 2, "Combo de Full"], ["Mercado Libre Full", "Luis", "Tijera", 6, "Combo de Full"], ["Directa", "Luis", "Clips", 1, "Kit anotado"]], "con qué nombre se vendió cada cosa")
                self.assertEqual(len({f[1] for f in detalle[1:]}), 2)
                texto = json.dumps(detalle, ensure_ascii=False)
                self.assertIn("=1+1 <img src=x", texto, "va como texto: Excel no lo calcula")
                self.assertIn('Con  control & \\"comillas\\"', texto)
                expect(p.locator("#in-bajar")).to_have_text("Descargar Excel")
                p.click("#in-hoja [data-cerrar]")
                expect(hoja).to_be_hidden()
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.assertIsNone(p.evaluate("window.__x || null"))
                self.sin_fallas()
        # es de quien administra
        p = self.deposito(["ventas"], pestana="ventas")
        expect(p.locator("#ve-nueva")).to_be_visible()
        expect(p.locator("#ve-informe")).to_be_hidden()

    def test_mercado_libre(self):
        """Conectar, que entren las ventas y decir qué producto es una publicación."""
        ml = {**self.VENTA, "ml_id": "2000", "aviso": MALO, "venta_items": [], "ml_lineas": [{"orden": "1", "item": "MLA1", "variante": "", "cantidad": 2, "cancelada": False, "ml_publicaciones": {"titulo": MALO, "product_id": None, "ignorar": False}}]}
        pub = {"item": "MLA1", "variante": "", "titulo": MALO, "foto": "javascript:alert(1)", "sku": ""}
        resp = {"ml_traer": {"configurada": True, "conectada": False}, "ml_dudosas": {"publicaciones": [{**pub, "parecidos": [7]}]}, "ml_dice": {"dice": {"MLA1": "INCLUYE DOS CAJAS " + MALO}}, "ml_volver": {"configurada": True, "conectada": True, "cuenta": MALO, "sincronizado": None, "error": None}}
        p = self.deposito("todo", base={"ventas": [ml], "ml_publicaciones": []}, pestana="ventas")
        pedidos = []
        p.route(re.compile(r"/api/prospector[?]a=ml_"), lambda r: (pedidos.append((r.request.url.split("a=")[1], r.request.post_data_json)), r.fulfill(status=200, content_type="application/json", body=json.dumps(resp[r.request.url.split("a=")[1]]))))
        p.route(re.compile(r"/rpc/ml_vincular"), lambda r: r.fulfill(status=200, headers=self.CORS) if r.request.method == "OPTIONS" else (pedidos.append(("vincular", r.request.post_data_json)), r.fulfill(status=200, headers=self.CORS, content_type="application/json", body="1")))
        resp["ml_traer"]["configurada"] = False
        p.evaluate("Ventas.traer()")
        expect(p.locator("#ve-ml p")).to_contain_text("no hace falta anotarlas")
        self.assertEqual(p.locator("#ve-ml button").count(), 0)
        resp["ml_traer"]["configurada"] = True
        p.evaluate("Ventas.abrir()")
        expect(p.locator("[data-ml=conectar]")).to_have_text("Conectar Mercado Libre")
        # vuelve de Mercado Libre con el permiso en la dirección
        resp["ml_traer"] = {**resp["ml_volver"], "nuevas": 1}
        p.evaluate("history.replaceState(null, '', '/panel?code=TG-1234567890&state=abc'); Ventas.volver()")
        expect(p.locator("[data-ml=unir]")).to_be_visible()
        self.assertIn(("ml_volver", {"code": "TG-1234567890", "state": "abc"}), pedidos)
        self.assertNotIn("code=", p.url, "el código no queda en la dirección")
        self.assertEqual(p.locator("[data-corregir]").count(), 0, "las que entran solas no se corrigen a mano")
        # un kit: se agrega todo lo que trae, cada cosa con su cantidad
        p.click("[data-unir]")
        expect(p.locator("#ve-texto")).to_have_text("INCLUYE DOS CAJAS " + MALO)
        self.assertIn(("ml_dice", {"items": ["MLA1"]}), pedidos)
        guardar = p.locator("#ve-hoja [data-h=unir]")
        expect(guardar).to_be_disabled()
        p.click("#ve-opciones [data-es='7']")
        expect(p.locator("#ve-opciones button")).to_have_count(0)
        p.fill("#ve-otro", "tijera")
        p.click("#ve-res [data-es='8']")
        p.click("#ve-trae [data-mas='1']")
        expect(p.locator("#ve-trae b")).to_have_text(["Picadora N° 22", "Tijera de poda"])
        expect(p.locator("#ve-trae [data-n='1']")).to_have_value("2")
        self.assertEqual(self.axe(p), [])
        guardar.click()
        expect(p.locator("#ve-hoja .st-aviso")).to_contain_text("todas unidas")
        self.assertEqual(pedidos[-1], ("vincular", {"lista": [{"item": "MLA1", "variante": "", "producto": 7, "unidades": 1, "ademas": [{"producto": 8, "unidades": 2}], "ignorar": False}]}))
        p.click("[data-ver=unidas]")
        expect(p.locator("#ve-unidas small")).to_have_text(["1 × Picadora N° 22", "2 × Tijera de poda"])
        p.fill("#ve-filtro", "tijera")
        expect(p.locator("#ve-unidas > div")).to_have_count(1)  # se encuentra por cualquier cosa que traiga
        p.click("[data-cambiar]")
        expect(p.locator("#ve-trae b")).to_have_text(["Picadora N° 22", "Tijera de poda"])
        p.click("#ve-trae [data-menos='0']")
        expect(p.locator("#ve-trae b")).to_have_text(["Tijera de poda"])
        p.fill("#ve-trae [data-n='0']", "0")
        guardar.click()
        expect(p.locator("#ve-error")).to_have_text("Agregá qué sale.")
        p.click("[data-h=sinstock]")
        expect(p.locator("#ve-hoja .st-aviso")).to_contain_text("todas unidas")
        self.assertEqual(pedidos[-1][1]["lista"][0], {"item": "MLA1", "variante": "", "producto": None, "unidades": 1, "ademas": [], "ignorar": True})
        p.click("[data-ver=unidas]")
        expect(p.locator("#ve-unidas")).to_contain_text("No encontré ninguna")  # el filtro queda puesto, para seguir revisando
        p.fill("#ve-filtro", "no lleva")
        expect(p.locator("#ve-unidas small")).to_contain_text("No lleva stock")
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    DIA = {"dia": "2026-01-12", "visto_at": None, "raro": [], "datos": {"entro": [{"producto": MALO, "cantidad": 40, "unidad": "caja", "motivo": "compra"}], "salio": [{"producto": "Clips", "cantidad": 3, "unidad": "unidad", "motivo": "rotura"}],
           "conteos": {"hechos": 1, "mal": 0}, "personas": [{"id": NICO["id"], "nombre": MALO, "movio": 2, "conto": 1}], "ventas": {"anotadas": 2, "salieron": 1}, "pedidos": 0, "poco": []}}
    NADA = {"dia": "2026-01-10", "visto_at": "2026-01-11T10:00:00Z", "raro": [], "datos": {"entro": [], "salio": [], "conteos": {"hechos": 0, "mal": 0}, "personas": [], "ventas": {"anotadas": 0, "salieron": 0}, "pedidos": 0, "poco": []}}
    ROJO = {**DIA, "dia": "2026-01-11", "raro": [{"nivel": "rojo", "tipo": "conteo", "que": "Faltan 7 unidades de " + MALO, "detalle": MALO, "producto": 7}, {"nivel": "ojo", "tipo": "pedidos", "que": "Hay un pedido sin responder", "detalle": "x"}]}

    def test_resumenes(self):
        r = {"hoy": self.DIA, "dias": [self.ROJO, self.NADA], "hay": 2, "control": {"abre": "07:00:00", "cierra": "20:00:00", "domingos": False, "cada": 15}}
        p = self.deposito("todo", self.HAY, contesta={"resumenes_ver": (200, r)}, fondo={"control_avisos": {"rojos": 1, "que": MALO, "toca": True, "terminado": None}})
        expect(p.locator("#franja")).to_contain_text("Algo no cuadra")
        self.assertEqual(p.locator("#barra [data-ir]").evaluate_all("l => l.map(b => b.dataset.ir).includes('resumenes') && !l.some(b => b.dataset.ir === 'productos')"), True)
        p.click("#franja [data-f=ver]")
        expect(p.locator(".re-dia")).to_have_count(3)
        expect(p.locator("#franja")).to_be_hidden()
        expect(p.locator(".re-dia.mal")).to_have_count(1)
        expect(p.locator(".re-dia.mal")).to_contain_text("Algo no cuadra")
        expect(p.locator(".re-dia.mal")).to_contain_text("Faltan 7 unidades")
        expect(p.locator(".re-dia").first).to_contain_text("Todo cuadra")
        expect(p.locator(".re-dia").last).to_contain_text("Sin movimiento")
        self.assertIn(("resumenes_vistos", {}), self.llamadas)
        p.click("#re-filtro [data-solo='1']")
        expect(p.locator(".re-dia")).to_have_count(1)
        p.click("#re-hora")
        p.fill("#re-horario [name=cierra]", "18:30")
        p.click("#re-horario button")
        expect(p.locator("#toast")).to_contain_text("Guardado")
        self.assertIn(("control_guardar", {"abre_": "07:00", "cierra_": "18:30", "domingos_": False, "cada_": 15}), self.llamadas)
        p.click(".re-dia.mal details summary")
        self.buscado.clear()
        p.click(".re-dia.mal [data-movs]")
        expect(p.locator("#mo-puestos")).to_contain_text("11/01")
        expect(p.locator("#st-movs")).not_to_be_empty()
        self.assertEqual((self.buscado[-1]["f"]["desde"], self.buscado[-1]["f"]["hasta"]), ("2026-01-11", "2026-01-11"))
        self.sin_fallas()

    def test_sorpresa_armar_y_mandar(self):
        nada = {"toca": "2026-01-10", "hoy": "2026-01-12", "cada": 15, "rondas": []}
        idea = {"productos": [{"id": 7, "producto": MALO, "movs": 9, "sin_venta": 3, "dias": 20, "mas": "Nico"}, {"id": 8, "producto": "Clips", "movs": 0, "sin_venta": 0, "dias": 0, "mas": None}],
                "personas": [{"id": self.NICO["id"], "nombre": "Nico", "movio": 0}, {"id": self.JEFA["id"], "nombre": "Otra", "movio": 4}]}
        p = self.deposito("todo", self.HAY, pestana="sorpresa", contesta={"sorpresa_ver": (200, nada), "sorpresa_proponer": (200, idea), "sorpresa_mandar": (200, 1)})
        expect(p.locator("#so-cuerpo")).to_contain_text("Hoy toca conteo sorpresa")
        p.click("[data-so=armar]")
        expect(p.locator(".so-items li")).to_have_count(2)
        expect(p.locator("[data-quien][aria-pressed=true]")).to_contain_text("Nico")
        p.click("[data-sacar='8']")
        ronda = {"id": 1, "creado": "2026-01-12T12:00:00Z", "cerrado": None, "persona": "Nico", "persona_id": self.NICO["id"], "items": [{"id": 7, "producto": MALO, "listo": False, "unidad": None, "habia": None, "dif": None}]}
        self.contesta["sorpresa_ver"] = (200, {**nada, "rondas": [ronda]})
        p.click("[data-so=mandar]")
        expect(p.locator("#so-cuerpo")).to_contain_text("Nico está contando")
        self.assertIn(("sorpresa_mandar", {"productos": [7], "persona": self.NICO["id"]}), self.llamadas)
        self.contesta["sorpresa_ver"] = (200, {**nada, "toca": "2026-01-27", "rondas": [{**ronda, "cerrado": "2026-01-12T13:00:00Z", "items": [{**ronda["items"][0], "listo": True, "unidad": "caja", "habia": 5, "dif": -2}]}]})
        p.evaluate("Control.abrirSorpresa()")
        expect(p.locator(".so-ronda.mal")).to_contain_text("1 no dio")
        p.click(".so-ronda summary")
        expect(p.locator(".so-ronda .so-mal")).to_have_text("Faltan 2 cajas")
        expect(p.locator("#so-cuerpo")).to_contain_text("Faltan 15 días")
        self.sin_fallas()

    def test_sorpresa_de_quien_cuenta(self):
        p = self.deposito(["conteo"], self.ciega, fondo={"sorpresa_mia": [{"id": 7, "listo": False}]})
        expect(p.locator("#st-sorpresa")).to_contain_text("Te toca contar este producto")
        self.assertEqual(p.locator("#franja").is_visible(), False)
        p.click("#st-sorpresa [data-contar]")
        expect(p.locator("#st-hoja")).to_be_visible()
        p.click("#st-hoja [data-k='5']")
        self.contesta["stock_contar"] = (200, {"numero": 4, "coincide": True, "primero": False, "contado": 5, "unidad": "caja", "hora": "2026-01-01T10:00:00Z"})
        self.fondo["sorpresa_mia"] = [{"id": 7, "listo": True}]
        p.click("#st-dale")
        expect(p.locator("#st-sorpresa .si")).to_have_count(1)
        self.sin_fallas()

    def test_respaldo(self):
        datos = {"products": [{"id": 7, "name": MALO}], "stock": [{"product_id": 7, "cantidad": n} for n in range(2003)]}
        p = self.deposito("todo", self.HAY, ancho=1280)
        pines, pasos, faltan = [], [], []
        def nuevo(r):
            pines.append(r.request.post_data_json["pin"])
            bien = pines[-1] == "482913"
            if bien:
                pasos.append("pausa")
                self.yo = {**self.JEFA, "admin": False, "pausa": True, "reanuda": True}
            r.fulfill(status=200 if bien else 401, content_type="application/json", body=json.dumps(
                {"clave": "k%d" % len(pines), "cuando": "2026-01-12T12:00:00Z", "quien": "Jefa", "tablas": [{"tabla": k, "filas": len(v)} for k, v in datos.items()]} if bien else {"error": "Ese no es tu PIN."}))
        def leer(r):
            if r.request.method == "OPTIONS":
                return r.fulfill(status=200, headers=self.CORS)
            b = r.request.post_data_json
            pasos.append((b["clave"], b["tabla"], b["salto"]))
            filas = datos[b["tabla"]][b["salto"]:b["salto"] + 2000]
            r.fulfill(status=200, content_type="application/json", headers=self.CORS, body=json.dumps(filas[:-1] if faltan and b["tabla"] == "stock" else filas))
        p.route("**/api/prospector?a=respaldo_nuevo", nuevo)
        p.route("**/rpc/respaldo_datos", leer)
        self.assertNotIn("Apagar todo", urllib.request.urlopen(WEB + "/panel").read().decode(), "no está en los archivos públicos")
        p.click(".admin-tabs [data-tab=respaldo]")
        p.click("#rp-boton")
        self.assertTrue(p.is_disabled("[data-rp=apagar]"))
        p.fill("#rp-pin", "111222")
        p.click("[data-rp=apagar]")
        expect(p.locator("#rp-error")).to_have_text("Ese no es tu PIN.")
        self.assertEqual(pasos, [])
        # si falta un renglón lo dice, y se puede bajar de nuevo con el PIN
        faltan.append(1)
        p.fill("#rp-pin", "482913")
        p.click("[data-rp=apagar]")
        expect(p.locator("#rp-bajada")).to_contain_text("no se terminó de bajar")
        self.assertEqual(pasos[0], "pausa", "primero se apaga, después se baja")
        expect(p.locator("#admin-view")).to_be_hidden()
        faltan.clear()
        p.click("#rp-otra")
        p.fill("#rp-pin", "482913")
        with p.expect_download() as d:
            p.click("[data-rp=apagar]")
        expect(p.locator("#rp-bajada")).to_contain_text("Completo: 2.004 datos")
        self.assertEqual(pasos[-3:], [("k3", "products", 0), ("k3", "stock", 0), ("k3", "stock", 2000)])
        self.assertRegex(d.value.suggested_filename, r"^EBTOOLS copia del panel 2026-01-12 .*\.html$")
        with open(d.value.path(), encoding="utf-8") as f:
            texto = f.read()
        # el archivo se puede leer sin internet
        q, fallas = p.context.new_page(), []
        q.on("pageerror", lambda e: fallas.append(str(e)))
        q.set_content(texto)
        q.click("summary >> text=Stock")
        expect(q.locator("tbody tr")).to_have_count(2003)
        expect(q.locator("td").first).to_have_text(MALO)
        self.assertEqual(fallas, [])
        q.close()
        # y sirve para volver, desde cero
        p.reload()
        p.set_input_files("#rp-copia", str(RAIZ / "robots.txt"))
        expect(p.locator("#rp-mal")).to_contain_text("no es una copia")
        p.set_input_files("#rp-copia", {"name": "copia.html", "mimeType": "text/html", "buffer": texto.encode()})
        self.yo = {**self.JEFA, "solo": True}
        p.click("[data-rp=prender][data-todos='']")
        expect(p.locator("#login-user")).to_be_visible()
        self.assertIn(("respaldo_reanudar", {"clave": "k3", "para_todos": False}), self.llamadas)
        self.entrar(p)
        expect(p.locator("#rp-solo")).to_contain_text("solo para vos")
        p.on("dialog", lambda d: d.accept())
        p.click("#rp-solo button")
        expect(p.locator("#rp-solo")).to_have_count(0)
        self.assertIn("respaldo_abrir", [x[0] for x in self.llamadas])
        self.sin_fallas()

    def test_en_pausa_para_los_demas(self):
        p = self.deposito(["escaneo"], self.HAY)
        expect(p.locator(".admin-tabs [data-tab=respaldo]")).to_have_count(0)
        self.yo, self.fondo["en_pausa"] = {**self.NICO, "permisos": [], "pausa": True, "reanuda": False}, True
        p.evaluate("mirarPausa()")
        expect(p.locator("#login-error")).to_contain_text("sin conexión")
        expect(p.locator("#admin-view")).to_be_hidden()
        expect(p.locator("#login-user")).to_be_hidden()
        self.assertNotRegex(p.content(), "(?i)apagado|archivo de la copia", "no se cuenta quién ni por qué")
        self.sin_fallas()

    def test_borrar_y_restablecer_movimientos(self):
        m = lambda i, tipo, **k: {"id": i, "created_at": "2026-01-01T10:00:00Z", "product_id": 7, "producto": MALO, "tipo": tipo, "motivo": "rotura", "cantidad": -5, "antes": 100, "despues": 95, "unidad": "caja", "nota": MALO, "corrige": None,
                                  "quien": "x", "quien_nombre": MALO, "situacion": "activo", "diferencia": None, **k}
        p = self.deposito("todo", self.HAY, ancho=1280)
        self.movs["vivos"] = [m(4, "salio", situacion="deshecho"), m(3, "salio")]
        p.click("[data-v=movimientos]")
        expect(p.locator("[data-borrar]")).to_have_count(1)
        expect(p.locator("[data-reponer='4']")).to_have_text("Restablecer")
        self.cortes = 1
        p.click("[data-borrar='3']")
        expect(p.locator("#li-t")).to_have_text("¿Borrar el movimiento N.º 3?")
        p.click("[data-l=guardar]")
        expect(p.locator("#toast")).to_contain_text("no se anota dos veces")
        self.contesta["stock_borrar"] = (200, {"numero": 9, "cantidad": 5, "antes": 95, "despues": 100, "unidad": "caja"})
        p.click("[data-borrar='3']")
        p.click("[data-l=guardar]")
        expect(p.locator("#toast")).to_have_text("Borrado. Ahora quedan 100 cajas")
        (_, a), (_, b) = self.llamadas
        self.assertEqual((a, a["movimiento"], a["reponer"]), (b, 3, False))
        self.movs["borrados"] = [m(9, "borro", corrige=3, de={"producto": MALO, "quien_nombre": MALO, "tipo": "salio", "cantidad": -5, "despues": 95, "unidad": "caja", "created_at": "2026-01-01T10:00:00Z"})]
        p.click("#st-borrados")
        expect(p.locator("#st-movs li").first).to_contain_text("borró el N.º 3")
        p.click("[data-reponer='3']")
        expect(p.locator("#toast")).to_contain_text("Restablecido")
        self.assertTrue(self.llamadas[-1][1]["reponer"])
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_borrar_para_siempre(self):
        """Quien administra saca las pruebas: de a una, o todas las que muestra la búsqueda escribiendo cuántas son."""
        p = self.deposito("todo", self.HAY, ancho=1280)
        self.movs["vivos"] = [self.mov(i, created_at="2026-01-01T10:00:0%dZ" % i) for i in (5, 4, 3)]
        borradas = []
        p.route("**/storage/v1/object/roturas", lambda r: (borradas.append(r.request.post_data_json), r.fulfill(status=200, headers=self.CORS, content_type="application/json", body="[]"))[1])
        p.evaluate("localStorage.setItem('st_revisado', '{\"total\":5}')")
        p.click("[data-v=movimientos]")
        p.click("[data-borrar='4']")
        self.contesta["limpiar"] = (400, {"code": "P0001", "message": "La lista cambió " + MALO})
        p.click("[data-l=borrar]")
        expect(p.locator("#li-error")).to_contain_text("La lista cambió")
        self.contesta["limpiar"] = (200, {"borrados": 1, "fotos": ["a.jpg"]})
        p.click("[data-l=borrar]")
        expect(p.locator("#toast")).to_have_text("Borrado para siempre")
        self.assertEqual(self.llamadas[-1], ("limpiar", {"que": "movimientos", "ids": [4], "visto": "2026-01-01T10:00:04Z"}))
        self.assertEqual((borradas, p.evaluate("localStorage.getItem('st_revisado')")), ([{"prefixes": ["a.jpg"]}], None))
        # todas
        expect(p.locator("#mo-limpiar")).to_have_text("Borrar todos")
        p.fill("#mo-texto", "clips")
        expect(p.locator("#mo-limpiar")).to_have_text("Borrar estos")
        p.click("#mo-limpiar")
        expect(p.locator("#li-t")).to_have_text("¿Borrar 3 movimientos?")
        self.assertEqual(p.locator("[data-l=guardar]").count(), 0)
        p.fill("#li-n", "2")
        self.assertTrue(p.is_disabled("[data-l=borrar]"))
        p.fill("#li-n", "3")
        self.contesta["limpiar"] = (200, {"borrados": 3, "fotos": []})
        p.keyboard.press("Enter")
        expect(p.locator("#toast")).to_have_text("Se borraron 3")
        self.assertEqual(self.llamadas[-1][1], {"que": "movimientos", "ids": [5, 4, 3], "visto": "2026-01-01T10:00:05Z"})
        # en Borrados, solo lo que sigue borrado
        self.movs["borrados"] = [self.mov(9, "borro", corrige=3, de=self.mov(3)), self.mov(8, "repuso", corrige=5, de=self.mov(5))]
        p.click("#st-borrados")
        expect(p.locator("#st-movs [data-borrar]")).to_have_count(1)
        p.click("#mo-limpiar")
        expect(p.locator("#li-t")).to_have_text("¿Borrar el movimiento N.º 9?")
        p.click("[data-l=cerrar]")
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_borrar_ventas_pedidos_e_historial(self):
        cuando = "2026-01-01T10:00:00Z"
        pedido = {"id": 12, "created_at": cuando, "items": [], "nombre": MALO, "contacto": "11 5555 0142", "direccion": "", "estado": "nuevo", "atendio": "", "atendido_at": None}
        renglon = lambda i: {"id": i, "created_at": cuando, "quien": None, "quien_nombre": MALO, "accion": "creó", "cosa": "ventas", "cosa_id": "31", "nombre": MALO, "detalle": ""}
        base = {"ventas": [{**self.VENTA, "canal": "directo"}, {**self.VENTA, "id": 30, "ml_id": "2000"}], "pedidos": [pedido], "panel_historial": [renglon(8), renglon(7)], "panel_usuarios": []}
        p = self.deposito("todo", self.HAY, base, ancho=1280, pestana="ventas", contesta={"limpiar": (200, {"borrados": 1, "fotos": []})})
        ir = lambda k: p.evaluate("k => document.querySelector(`.admin-tabs [data-tab=${k}]`).click()", k)
        expect(p.locator("#ve-lista .ve-item")).to_have_count(2)
        self.assertEqual(p.locator("#ve-lista [data-limpiar]").count(), 1, "las de Mercado Libre volverían a entrar")
        for pestana, boton, que, id_ in (("ventas", "#ve-lista [data-limpiar='31']", "ventas", 31), ("pedidos", "#pe-lista [data-limpiar='12']", "pedidos", 12), ("usuarios", "#us-historial [data-limpiar='7']", "historial", 7)):
            ir(pestana)
            p.click(boton)
            p.click("[data-l=borrar]")
            expect(p.locator("#li-hoja")).to_be_hidden()
            self.assertEqual(self.llamadas[-1], ("limpiar", {"que": que, "ids": [id_], "visto": cuando}))
        p.click("#us-limpiar")
        expect(p.locator("#li-t")).to_have_text("¿Borrar 2 renglones del historial?")
        p.fill("#li-n", "2")
        p.click("[data-l=borrar]")
        expect(p.locator("#toast")).to_have_text("Se borraron 2")
        self.assertEqual(self.llamadas[-1][1]["ids"], [8, 7])
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_un_empleado_no_borra(self):
        p = self.deposito(["escaneo"], self.HAY)
        self.movs["vivos"] = [self.mov(3, "salio", motivo="rotura")]
        p.click("[data-v=movimientos]")
        expect(p.locator("#st-movs li")).to_have_count(1)
        self.assertEqual(p.locator("[data-borrar]").count(), 0)
        self.assertFalse(p.is_visible("#st-borrados"))
        p.click("#mo-filtros")
        self.assertEqual(p.locator("#mo-panel legend").all_inner_texts(), ["Qué hizo", "Por qué", "Entre qué fechas", "Cantidad", "Ver primero"], "sin quién, sin revisar y sin conteos")
        self.assertEqual(p.locator("#mo-panel [data-v=conteo]").count(), 0)
        self.assertFalse(p.is_visible("#mo-exportar") or p.is_visible("#mo-limpiar"))

    @staticmethod
    def mov(i, tipo="salio", **k):
        return {"id": i, "created_at": "2026-01-01T10:00:00Z", "product_id": 7, "producto": "Clips E 510", "tipo": tipo, "motivo": "venta", "cantidad": -5 if tipo == "salio" else 5, "antes": 100, "despues": 95, "unidad": "caja", "nota": "", "corrige": None,
                "quien": "00000000-0000-4000-8000-000000000001", "quien_nombre": "Nico Peréz", "situacion": "activo", "diferencia": None, "venta": None, "de": None, **k}

    def test_baches_buscar_movimientos(self):
        hoy = datetime.date.today()
        venta = {"id": 41, "cliente": "Carnicería Lópéz " + MALO, "canal": "directo", "referencia": ""}
        p = self.deposito("todo", self.HAY, ancho=1280)
        self.movs["vivos"] = [self.mov(9, venta=venta, nota="Venta N.º 41 · %s · =HYPERLINK(1)" % venta["cliente"], created_at=hoy.isoformat() + "T15:00:00Z"), self.mov(8, "entro", motivo="compra", nota="=2+2", quien="00000000-0000-4000-8000-000000000002", quien_nombre="Lucas")]
        p.click("[data-v=movimientos]")
        expect(p.locator("#st-movs h4").first).to_have_text("Hoy")
        expect(p.locator("#mo-cuenta")).to_contain_text("2 movimientos")
        expect(p.locator(".mo-venta")).to_contain_text("Carnicería Lópéz")
        expect(p.locator("#st-movs li small").first).to_have_text("venta · =HYPERLINK(1) · 100 → 95")  # el cliente no se repite
        ultimo = lambda: self.buscado[-1]["f"]

        def espera(cond):
            for _ in range(60):
                if cond():
                    return
                p.wait_for_timeout(50)
            self.fail("no se pidió: %s" % ultimo())

        # se escribe como se habla: lo que es fecha se separa
        p.fill("#mo-texto", "lopez nico hoy")
        espera(lambda: ultimo()["texto"] == "lopez nico")
        self.assertEqual(ultimo(), {"texto": "lopez nico", "borrados": False, "desde": hoy.isoformat(), "hasta": hoy.isoformat()})
        expect(p.locator("mark", has_text="Lópéz")).to_have_count(1)
        expect(p.locator("mark", has_text="Nico").first).to_be_visible()
        expect(p.locator("#mo-rangos .on")).to_have_text("Hoy")
        p.click("#mo-rangos [data-rango=ayer]")
        expect(p.locator("#mo-texto")).to_have_value("lopez nico")
        espera(lambda: ultimo()["desde"] == (hoy - datetime.timedelta(days=1)).isoformat())
        p.click("#mo-rangos [data-rango='']")
        p.fill("#mo-texto", "rotura 5/1/2026")
        espera(lambda: ultimo()["texto"] == "rotura")
        self.assertEqual((ultimo()["desde"], ultimo()["hasta"]), ("2026-01-05", "2026-01-05"))
        p.fill("#mo-texto", "")
        espera(lambda: "desde" not in ultimo())
        # filtros: se suman, se ven y se sacan de a uno
        p.click("#mo-filtros")
        p.click("#mo-panel [data-v=salio]")
        p.click("#mo-panel [data-v=sinventa]")
        p.fill("#mo-min", "3")
        p.press("#mo-min", "Tab")
        espera(lambda: "min" in ultimo())
        self.assertEqual(ultimo(), {"texto": "", "borrados": False, "acciones": ["salio"], "solo": ["sinventa"], "min": 3})
        expect(p.locator("#mo-puestos [data-quitar]")).to_have_count(4)
        p.click("[data-quitar='acciones:salio']")
        espera(lambda: "acciones" not in ultimo())
        p.click("[data-quitar=todo]")
        espera(lambda: ultimo() == {"texto": "", "borrados": False})
        expect(p.locator("#mo-puestos [data-quitar]")).to_have_count(0)
        # tocar un nombre, un producto o una venta en la lista filtra por eso
        for que, sale in (("venta:41", {"venta": 41}), ("producto:7", {"producto": 7}), ("persona:00000000-0000-4000-8000-000000000002", {"quienes": ["00000000-0000-4000-8000-000000000002"]})):
            p.locator(f"#st-movs [data-ir-a='{que}']").first.click()
            espera(lambda: set(sale) <= set(ultimo()))
            self.assertEqual({k: ultimo()[k] for k in sale}, sale)
        # la planilla: lo que parece una fórmula va como texto
        with p.expect_download() as d:
            p.click("#mo-exportar")
        with open(d.value.path(), encoding="utf-8-sig") as f:
            filas = f.read().splitlines()
        self.assertEqual(len(filas), 3)
        self.assertIn("=HYPERLINK(1)", filas[1])
        self.assertIn(";'=2+2;", filas[2])
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def tabla(self, p, nombre, filas):
        p.route(f"**/rest/v1/{nombre}*", lambda r: r.fulfill(status=200, content_type="application/json", headers=self.CORS, body=json.dumps(filas)))

    def test_contar_a_ciegas(self):
        p = self.deposito(["conteo"], self.ciega)
        self.assertEqual(self.pestanas(p), ["stock"])
        self.assertFalse(p.is_visible("#st-vistas"))
        p.click(".st-item[data-p='7']")
        for k in "235":
            p.click(f"#st-hoja [data-k='{k}']")
        self.contesta["stock_contar"] = (200, {"numero": 9, "hora": "2026-01-01T10:00:00Z", "contado": 235, "unidad": "caja", "coincide": False, "primero": False})
        p.click("#st-dale")
        expect(p.locator("#st-hoja-t")).to_have_text("No coincide con el sistema")
        self.assertNotIn("240", p.inner_text("body"), "no se le dice cuánto esperaba el sistema")
        p.click("[data-h=otra]")
        expect(p.locator("#st-dale")).to_have_text("Poné cuántas hay")
        self.sin_fallas()

    def test_baches(self):
        m = lambda i, tipo, c, a, d, quien="Nico": {"id": i, "created_at": "2026-01-01T10:00:00Z", "product_id": 7, "producto": MALO, "tipo": tipo, "motivo": {"conteo": "falta"}.get(tipo, "venta"), "cantidad": c, "antes": a, "despues": d,
                                                    "unidad": "caja", "nota": MALO, "corrige": None, "quien": "x", "quien_nombre": quien, "situacion": "activo", "diferencia": c if tipo == "conteo" else None}
        p = self.deposito("todo", self.HAY, {"stock_movimientos": [m(6, "conteo", -5, 190, 185)]})
        self.movs["vivos"] = [m(6, "conteo", -5, 190, 185)]
        p.click("[data-v=baches]")
        expect(p.locator(".st-bache strong")).to_have_text("Faltan 5 cajas")
        p.route("**/rest/v1/stock_movimientos*", lambda r: r.fulfill(status=200, content_type="application/json", headers=self.CORS, body=json.dumps([m(5, "salio", -10, 200, 190), m(4, "salio", -40, 240, 200, "Lucas"), m(3, "salio", -10, 250, 240), m(2, "conteo", -1, 251, 250), m(1, "salio", -1, 252, 251)])))
        p.click("[data-bache]")
        expect(p.locator(".st-bache div p").first).to_contain_text("lo movieron: Nico 2 veces, Lucas 1 vez.")
        self.assertEqual(p.locator(".st-bache li").count(), 3, "solo lo que pasó después del conteo anterior")
        self.contesta["stock_revisar"] = (200, {"ok": False, "que": "cantidad", "producto": "Clips"})
        p.click("[data-v=movimientos]")
        p.click("#st-revisar")
        expect(p.locator("#st-revision")).to_contain_text("La cantidad de Clips fue cambiada desde la base")
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_escanear_con_la_camara(self):
        """Una cámara falsa que muestra una etiqueta nuestra: tiene que abrir ese producto."""
        p = self.abrir("/panel")
        m = p.evaluate("QR.matriz(Usos.link(8, true))")
        lado, an, al = 9, 640, 480
        x0, y0 = (an - len(m) * lado) // 2, (al - len(m) * lado) // 2
        luz = bytearray(b"\xeb" * (an * al))
        for y, fila in enumerate(m):
            for x, negro in enumerate(fila):
                if negro:
                    for k in range(lado):
                        i = (y0 + y * lado + k) * an + x0 + x * lado
                        luz[i:i + lado] = b"\x10" * lado
        with tempfile.NamedTemporaryFile(suffix=".y4m") as f:
            f.write(b"YUV4MPEG2 W%d H%d F10:1 Ip A1:1 C420\n" % (an, al) + (b"FRAME\n" + bytes(luz) + b"\x80" * (an * al // 2)) * 5)
            f.flush()
            normal = self.chrome
            type(self).chrome = self.pw.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--use-file-for-fake-video-capture=" + f.name])
            try:
                p = self.deposito(["escaneo"], [{**self.HAY[0], "product_id": 8}])
                p.click("#st-escanear")
                expect(p.locator("#st-hoja-t")).to_have_text("Tijera de poda", timeout=20000)
                self.assertFalse(p.evaluate("document.getElementById('escaner').open"))
                self.assertIsNone(p.evaluate("document.querySelector('#escaner video').srcObject?.active || null"), "la cámara queda apagada")
                self.sin_fallas()
            finally:
                self.chrome.close()
                type(self).chrome = normal

    def test_que_codigos_acepta(self):
        p = self.deposito(["escaneo"], self.HAY)
        dice = lambda t: p.evaluate("t => Stock.escaneado(t)", t)
        self.assertEqual(dice("https://malo.com/q/7"), "Ese código no es de EBTOOLS")
        self.assertEqual(dice("javascript:alert(1)"), "Ese código no es de EBTOOLS")
        self.assertEqual(dice("https://www.ebtools.com.ar/q/constructor"), "Ese código no es de EBTOOLS")
        self.assertIn("ya no está", dice("https://www.ebtools.com.ar/q/9999"))
        self.assertEqual(dice("https://www.ebtools.com.ar/q/7/insumos"), "")
        expect(p.locator("#st-hoja-t")).to_have_text("Picadora N° 22")

    def test_imprimir_etiquetas(self):
        p = self.deposito("todo", ancho=1280, pestana="etiquetas")
        p.fill("#et-buscar", "picadora")
        p.click("#et-res button")
        self.assertFalse(p.is_checked("#et-color"), "de fábrica, para la impresora de etiquetas: blanco y negro")
        p.check("#et-color")
        p.click("#et-otro")
        p.click("#et-res button")
        self.assertFalse(p.is_checked("#et-color"), "arranca siempre apagado, aunque recién se haya usado")
        p.select_option("#et-tam", "60x40")
        p.fill("#et-copias", "3")
        expect(p.locator("#et-imprimir")).to_have_text("Imprimir 3 stickers")
        p.evaluate("window.print = () => {}")
        p.click("#et-imprimir")
        hojas = [tuple(round(float(x) / 72 * 25.4) for x in m) for m in re.findall(rb"/MediaBox\s*\[0 0 ([\d.]+) ([\d.]+)\]", p.pdf(prefer_css_page_size=True))]
        self.assertEqual(hojas, [(60, 40)] * 3)
        p.evaluate("dispatchEvent(new Event('afterprint'))")
        self.assertEqual(p.locator("#impresion").count(), 0)
        p.click("#et-otro")
        p.click("[data-c=familia]")
        p.click("[data-f=clips]")
        self.assertEqual(p.get_attribute("#et-cliente", "href"), "/q/clips")
        self.sin_fallas()

    def test_los_stickers_de_clips(self):
        """En todas las medidas preguntan si es la última caja y dicen qué hacer, y ninguna letra se pisa con otra ni se sale."""
        p = self.deposito("todo", base={"products": self.CLIPS["products"]}, ancho=1280, pestana="etiquetas")
        r = p.evaluate("""async () => {
            const mal = [], letra = [];
            for (const e of [...state.products.map(p => ({ p })), { familia: 'clips' }]) for (const m of ['50x25', '50x30', '57x32', '60x40', '60x60', '80x50', '80x80', '100x50', '100x100', '100x150']) {
                const [w, h] = m.split('x').map(Number), clip = e.familia || Usos.tipo(e.p) === 'clips', ins = clip || Usos.esInsumo(e.p), d = document.createElement('div');
                d.innerHTML = (await Etiquetas._probar(e, ins ? 'insumos' : 'uso', 'negro', w, h)).svg; document.body.append(d);
                const l = [...d.querySelectorAll('text')].map(t => { const f = +t.getAttribute('font-size'), x = +t.getAttribute('x'), y = +t.getAttribute('y'), a = t.getComputedTextLength(), k = { start: 0, middle: .5, end: 1 }[t.getAttribute('text-anchor')]; letra.push(f); return { r: t.textContent, x0: x - a * k, x1: x + a * (1 - k), y0: y - f * .727, y1: y + f * .1 }; });
                const todo = l.map(x => x.r).join(' '), que = `${e.familia || e.p.id} ${m}: `;
                if (clip && !(todo.includes('¿Es tu última caja de clips?') && todo.includes('Escaneá y pedí más'))) mal.push(que + todo);
                l.forEach((a, i) => { if (a.x0 < 0 || a.x1 > w || a.y0 < 0 || a.y1 > h) mal.push(que + 'se sale ' + a.r); l.slice(i + 1).forEach(b => { if (a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1) mal.push(que + a.r + ' pisa ' + b.r); }); });
                d.remove();
            }
            return { mal, chica: Math.min(...letra) }; }""")
        self.assertEqual(r["mal"], [])
        self.assertGreaterEqual(r["chica"], 1.45, "más chico, la impresora de etiquetas no lo escribe")
        self.sin_fallas()

    def test_los_stickers_se_leen(self):
        """La imagen que se descarga, leída con jsQR (el mismo lector que usa el panel en iPhone), también de lejos y algo fuera de foco."""
        p = self.deposito("todo", ancho=1280, pestana="etiquetas")
        p.add_script_tag(url="https://cdn.jsdelivr.net/npm/jsqr@1.4.0/dist/jsQR.js")
        leer = """async ([id, familia, medida, tipo, estilo]) => {
            localStorage.setItem('et_tamano', medida); localStorage.setItem('et_tamano_color', medida);
            Etiquetas.abrir(); document.getElementById('et-otro').click();
            if (familia) document.querySelector('[data-c=familia]').click(), document.querySelector(`[data-f=${familia}]`).click(); else await Etiquetas.abrir(id);
            await new Promise(r => setTimeout(r, 400)); if (estilo === 'color') document.getElementById('et-color').click(); document.querySelector(`#et-tipos [data-t=${tipo}]`)?.click();
            const im = await Etiquetas.imagen(), out = [];
            for (const [lado, foco] of [[1000, 0], [330, 0], [700, 1.5]]) { const c = document.createElement('canvas'), x = c.getContext('2d'), k = lado / Math.max(im.width, im.height); c.width = c.height = 1060; x.fillStyle = '#999'; x.fillRect(0, 0, 1060, 1060); if (foco) x.filter = `blur(${foco}px)`;
              x.drawImage(im, 530 - im.width * k / 2, 530 - im.height * k / 2, im.width * k, im.height * k); out.push(jsQR(x.getImageData(0, 0, 1060, 1060).data, 1060, 1060)?.data || ''); }
            return out; }"""
        for caso, dice in (((7, None, "60x60", "uso", "color"), "7"), ((7, None, "100x50", "insumos", "color"), "7/insumos"), ((None, "clips", "60x80", "insumos", "color"), "clips"), ((None, "picadoras", "80x80", "uso", "color"), "picadoras"),
                           ((7, None, "60x60", "uso", "negro"), "7"), ((7, None, "100x50", "insumos", "negro"), "7/insumos"), ((None, "picadoras", "60x80", "uso", "negro"), "picadoras"), ((7, None, "50x25", "uso", "negro"), "7"), ((7, None, "50x30", "insumos", "negro"), "7/insumos")):
            with self.subTest(caso):
                self.assertEqual(p.evaluate(leer, list(caso)), ["https://www.ebtools.com.ar/q/" + dice] * 3)

    def test_atender_pedidos(self):
        pedido = {"id": 12, "created_at": "2026-01-01T10:00:00Z", "items": [{"id": 7, "nombre": MALO, "cantidad": 3}], "nombre": MALO, "contacto": "011 15 5555-0142", "direccion": MALO, "estado": "nuevo", "atendio": "", "atendido_at": None}
        p = self.deposito(["pedidos"], base={"pedidos": [pedido]}, pestana="pedidos")
        self.assertRegex(p.get_attribute(".pe-item a", "href"), r"^https://wa\.me/5491155550142\?text=")
        p.click("[data-a=tomado]")
        expect(p.locator("#toast")).to_contain_text("a tu nombre")
        self.assertEqual(self.llamadas, [("pedido_atender", {"numero": 12, "nuevo": "tomado"})])
        self.assertEqual(p.locator("[data-venta]").count(), 0, "sin permiso de ventas se cierra con Vendido")
        self.assertIsNone(p.evaluate("window.__x || null"))
        self.sin_fallas()

    def test_de_pedido_a_venta(self):
        pedido = {"id": 12, "created_at": "2026-01-01T10:00:00Z", "items": [{"id": 7, "nombre": "Picadora", "cantidad": 3}], "nombre": "Luis", "contacto": "11", "direccion": "Calle 1", "estado": "tomado", "atendio": "Nico", "atendido_at": None}
        p = self.deposito(["pedidos", "ventas"], base={"pedidos": [pedido]}, pestana="pedidos")
        p.click("[data-venta='12']")
        self.contesta["venta_crear"] = (200, 40)
        p.click("[data-h=guardar]")
        expect(p.locator("#toast")).to_contain_text("venta N.º 40")
        c = self.llamadas[-1][1]
        self.assertEqual([c[k] for k in ("canal", "cliente", "contacto", "direccion", "pedido_qr", "items")], ["qr", "Luis", "11", "Calle 1", 12, [{"id": 7, "cantidad": 3}]])
        self.sin_fallas()

    # ---------- lo que ve el cliente al escanear ----------
    CLIPS = {**BUENO, "products": [producto(57, name="Clips C506 para Clipeadora de Embutidos x 4400 u", cats=["clips"]), producto(161, name="Clips para Clipeadora de Bolsas y Redes", cats=["clips"]),
                                   producto(5, name="Clipeadora Manual para Embutidos"), producto(165, name="Picadora de Carne Eléctrica N° 22"), producto(188, name="Cuchilla y Disco Autoafilable para Picadora N° 22 - 6 mm"), producto(189, name="Cuchilla y Disco Autoafilable para Picadora N° 22 - 10 mm")]}

    def test_pedir_clips(self):
        p = self.abrir("/q/clips", base=self.CLIPS, ancho=390)
        p.click("[data-modo=maquina]")
        p.click("text=Clipeadora Manual para Embutidos")
        p.wait_for_url("**/q/5/insumos")
        expect(p.locator("#q-total")).to_have_text("1 caja4.400 clips C506")
        p.click("[data-mas='57']")
        p.click("[data-mas='57']")
        expect(p.locator("#q-total")).to_have_text("3 cajas13.200 clips C506")
        expect(p.locator("#q-pila .p-cosas > g")).to_have_count(3)
        p.click("[data-cuantas='10']")
        expect(p.locator("#q-pila .p-cosas > g")).to_have_count(10)
        p.fill("input[data-n='57']", "75")
        expect(p.locator("#q-pila .p-mas")).to_have_text("y 15 más")
        p.click("[data-cuantas='3']")
        expect(p.locator("#q-pila .p-cosas > g")).to_have_count(3)
        self.assertFalse(p.is_visible("[name=nombre]"), "primero cuántas, después los datos")
        self.assertFalse(p.is_visible("#q-animada"), "la guía no va abajo del pedido: tiene su botón")
        origen = p.url.split("/q/")[0]
        expect(p.locator("[data-h=seguir]")).to_have_text("Pedir 3 cajas")
        p.click("[data-h=seguir]")
        expect(p.locator("#q-resumen p")).to_have_text("3 cajas13.200 clips C506")
        expect(p.locator("#q-resumen .p-cosas > g")).to_have_count(3)
        self.assertEqual([p.is_visible(x) for x in ("#q-pila", ".q-prod", "[data-ver=guia]", "[name=nombre]")], [False, False, False, True], "los datos son otra pantalla")
        p.go_back()
        expect(p.locator("#q-total")).to_have_text("3 cajas13.200 clips C506")
        self.assertFalse(p.is_visible("[name=nombre]"))
        p.click("[data-h=seguir]")
        p.click("[data-h=cantidad]")
        expect(p.locator("#q-pila")).to_be_visible()
        p.click("[data-h=seguir]")
        p.click(".q-barra .q-wa")
        expect(p.locator("#q-error")).to_have_text("Falta tu nombre.")
        p.fill("[name=nombre]", "Luis")
        expect(p.locator("#q-error")).to_be_hidden()  # al corregirlo se va
        # el aviso dice qué pasa con el teléfono y sale pegado al campo
        for tel, dice in (("", "Poné tu WhatsApp"), ("+11111", "está incompleto"), ("1111111111", "no parece un teléfono"), ("no tengo", "no parece un teléfono"), ("5" * 16, "no parece un teléfono")):
            p.fill("[name=contacto]", tel)
            p.click(".q-barra .q-wa")
            expect(p.locator("label:has([name=contacto]) #q-error")).to_contain_text(dice)
            expect(p.locator("[name=contacto]")).to_be_focused()
        p.fill("[name=contacto]", "11 5555 0142")
        p.click(".q-barra .q-wa")
        expect(p.locator("label:has([name=direccion]) #q-error")).to_have_text("Falta la dirección de entrega.")
        p.fill("[name=direccion]", "San Martín 1234")
        mandado, wa = [], []
        p.route("**/rpc/pedido_crear", lambda r: r.fulfill(status=200, headers=self.CORS) if r.request.method == "OPTIONS" else (mandado.append(r.request.post_data_json), r.fulfill(status=200, content_type="application/json", headers=self.CORS, body="12")))
        p.route("https://wa.me/**", lambda r: (wa.append(unquote(r.request.url)), r.fulfill(status=200, content_type="text/html", body="WhatsApp")))
        p.click(".q-barra .q-wa")
        p.wait_for_url("https://wa.me/**")
        self.assertEqual((mandado[0]["items"], mandado[0]["codigo"], mandado[0]["nombre"]), ([{"id": 57, "cantidad": 3}], "5/insumos", "Luis"))
        for x in ("5491171349389", "• 3 cajas de Clips C506", "Nombre: Luis", "Dirección: San Martín 1234"):
            self.assertIn(x, wa[0])
        self.assertNotRegex(wa[0], "N.º|Pedido", "el número es interno: el cliente no lo ve")
        # la segunda vez no escribe nada: ve sus datos y con un toque está
        p.goto(origen + "/q/57/insumos")
        expect(p.locator("#q-quien")).to_contain_text("San Martín 1234")
        self.assertFalse(p.is_visible("[name=nombre]"))
        expect(p.locator("h1").first).to_have_text("Clips C506")
        p.click("[data-ver=guia]")
        expect(p.locator("#q-animada .pasos li").first).to_be_visible()
        self.assertFalse(p.is_visible(".q-barra"))
        p.click("[data-ver=pedir]")
        p.click("[data-h=cambiar]")
        self.assertEqual(p.input_value("[name=direccion]"), "San Martín 1234")
        p.click("[data-h=cantidad]")
        expect(p.locator("#q-quien")).to_be_visible()
        p.click(".q-barra .q-wa")
        p.wait_for_url("https://wa.me/**")
        self.assertIn("• 1 caja de Clips C506", wa[1])
        self.assertNotEqual(mandado[0]["pedido"], mandado[1]["pedido"])
        self.sin_fallas()

    def test_guia_qr_animada(self):
        """Al escanear se ven los mismos pasos animados que en la página del producto, y andan igual."""
        for ancho in (390, 1280):
            with self.subTest(ancho=ancho):
                p = self.abrir("/q/57", base=self.CLIPS, ancho=ancho)
                p.click("[data-ver=guia]")
                pasos = p.locator("#q-animada .usar.viva .pasos li")
                expect(pasos.first).to_contain_text("Así trabaja")
                expect(p.locator("#q-tuto")).to_have_count(0)
                pasos.nth(2).locator("button").click()
                expect(pasos.nth(2)).to_have_class(re.compile("ya"))
                expect(p.locator(".escena .capa")).to_have_count(1)
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.sin_fallas()

    def test_pasos_explicados(self):
        """Sobre el dibujo se va leyendo qué hacer en cada momento; si se toca, frena, y si se vuelve a tocar, sigue."""
        for ancho in (390, 1280):
            with self.subTest(ancho=ancho):
                p = self.abrir("/producto/16", base=self.CLIPS, ancho=ancho)
                p.emulate_media(reduced_motion="no-preference")
                p.reload()
                p.locator("#como-se-usa .escena").scroll_into_view_if_needed()
                dice = p.locator("#como-se-usa .dice.on")
                expect(dice).to_have_text("Meté el tallo adentro de la boca")
                expect(dice).to_have_text("Cerrá: agarra la cinta", timeout=9000)
                p.locator("#como-se-usa .escena").click(position={"x": 60, "y": 60})
                self.assertTrue(p.evaluate("document.querySelector('.escena .capa.on video').paused"))
                p.locator("#como-se-usa .escena").click(position={"x": 60, "y": 60})
                self.assertFalse(p.evaluate("document.querySelector('.escena .capa.on video').paused"))
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.sin_fallas()

    def test_pasos_siempre_animados(self):
        """Con "reducir movimiento" puesto andan igual. Si el celular frena los videos (ahorro de batería), hay un botón y un solo toque alcanza para toda la guía."""
        anda = "() => { const v = document.querySelector('.escena .capa.on video'); return !!v && !v.paused && v.currentTime > .2; }"
        for ruta in ("/producto/16", "/q/5"):
            with self.subTest(ruta):
                p = self.abrir(ruta, base=self.CLIPS, ancho=390)  # abrir() ya pide menos movimiento
                p.locator("#como-se-usa .escena").scroll_into_view_if_needed()
                p.wait_for_function(anda)

                p.add_init_script("""(() => { const P = HTMLMediaElement.prototype.play, ok = new WeakSet(); let toque = false;
                    addEventListener('click', () => { toque = true; setTimeout(() => toque = false, 0); }, true);
                    HTMLMediaElement.prototype.play = function () { if (toque) ok.add(this); return ok.has(this) ? P.call(this) : Promise.reject(new DOMException('', 'NotAllowedError')); }; })()""")
                p.reload()
                p.locator("#como-se-usa .escena").scroll_into_view_if_needed()
                expect(p.locator(".escena.tocar")).to_have_count(1)
                p.locator("#como-se-usa .escena").click(position={"x": 60, "y": 60})
                p.wait_for_function(anda)
                expect(p.locator(".escena.tocar")).to_have_count(0)
                expect(p.locator(".pasos li").nth(1)).to_have_class(re.compile("ya"), timeout=12000)  # pasa solo al que sigue
                p.wait_for_function(anda)
                expect(p.locator(".escena.tocar")).to_have_count(0)
                self.sin_fallas()

    def test_pasos_si_rechaza_el_video(self):
        """Si el servidor no le da el video al reproductor, la página lo pide por su cuenta. Si tampoco llega, queda la foto y pasa al siguiente."""
        p = self.abrir("/producto/16", base=self.CLIPS, ancho=390)
        p.route("**/assets/3d/*.mp4*", lambda q: q.fallback() if q.request.resource_type == "fetch" else q.fulfill(status=403, body=""))
        p.reload()
        p.locator("#como-se-usa .escena").scroll_into_view_if_needed()
        p.wait_for_function("() => { const v = document.querySelector('.escena .capa.on video'); return !!v && v.src.startsWith('blob:') && !v.paused && v.currentTime > .2; }")
        p.route("**/assets/3d/*.mp4*", lambda q: q.fulfill(status=403, body=""))
        p.reload()
        p.locator("#como-se-usa .escena").scroll_into_view_if_needed()
        expect(p.locator(".pasos li").nth(1)).to_have_class(re.compile("ya"), timeout=12000)
        self.sin_fallas()

    def test_pasos_en_cualquier_pantalla(self):
        """Al escanear, el dibujo y el cartel con qué hacer entran sin bajar; nada se pisa ni se sale, tampoco acostado, en tablet o con la letra grande."""
        p = self.abrir("/q/5", base=self.CLIPS, ancho=360)
        p.emulate_media(reduced_motion="no-preference")
        p.reload()
        expect(p.locator("#como-se-usa .dice.on")).to_be_visible(timeout=9000)
        medir = """() => { const r = q => document.querySelector(q).getBoundingClientRect(), d = r('.dice'), l = r('.pasos li'), e = r('.escena');
          return { abajo: d.bottom + scrollY - innerHeight, alto: Math.max(d.bottom, e.bottom) - e.top - innerHeight, pisa: d.bottom > l.top + 1 && d.right > l.left && d.left < l.right, sale: document.documentElement.scrollWidth - innerWidth, borde: Math.min(d.left, innerWidth - d.right) }; }"""
        for ancho, alto, letra in ((320, 454, 100), (360, 560, 100), (375, 553, 100), (430, 740, 100), (360, 640, 135), (768, 1024, 100), (844, 390, 100), (640, 300, 100), (932, 430, 100)):
            with self.subTest(ancho=ancho, alto=alto, letra=letra):
                p.set_viewport_size({"width": ancho, "height": alto})
                p.evaluate("l => { document.documentElement.style.fontSize = l + '%'; }", letra)
                p.wait_for_timeout(120)
                m = p.evaluate(medir)
                self.assertFalse(m["pisa"], m)
                self.assertLessEqual(m["sale"], 0, m)
                self.assertGreaterEqual(m["borde"], 0, m)
                self.assertLessEqual(m["alto"], 0, m)
                if ancho < 640:
                    self.assertLessEqual(m["abajo"], 0, m)
        self.sin_fallas()

    def test_como_se_usa_sin_nada_encima(self):
        """En el celular, el botón flotante de WhatsApp se corre mientras se mira la guía, y después vuelve."""
        p = self.abrir("/producto/16", base=self.CLIPS, ancho=360)
        flota = p.locator(".wa-float")
        p.locator("#como-se-usa .escena").scroll_into_view_if_needed()
        expect(flota).to_be_hidden()
        p.evaluate("scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' })")
        expect(flota).to_be_visible()
        self.sin_fallas()

    def test_portada_por_maquina(self):
        """Una solapa por categoría, con las flechas del teclado también; en el celular se ven seis y un botón para el resto."""
        for ancho in (360, 1280):
            with self.subTest(ancho=ancho):
                p = self.abrir("/", ancho=ancho, espera=".maq-solapas")
                solapas, cartas = p.locator(".maq-solapas button"), p.locator(".maq:not([hidden]) li:visible")
                self.assertGreaterEqual(solapas.count(), 5)
                total = p.locator(".maq").first.locator("li").count()
                expect(cartas).to_have_count(min(total, 6) if ancho < 641 else total)
                if ancho < 641:
                    p.click(".maq:not([hidden]) .maq-mas")
                    expect(cartas).to_have_count(total)
                solapas.nth(0).focus()
                p.keyboard.press("ArrowRight")
                expect(solapas.nth(1)).to_have_attribute("aria-selected", "true")
                expect(p.locator(".maq").nth(0)).to_be_hidden()
                expect(p.locator(".maq").nth(1)).to_be_visible()
                p.locator(".rubros-guias").scroll_into_view_if_needed()
                p.wait_for_timeout(500)
                self.assertEqual(p.evaluate("[...document.querySelectorAll('.rubros-section img')].filter(i => i.complete && !i.naturalWidth).length"), 0)
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.sin_fallas()

    def test_pedir_insumos_de_cada_maquina(self):
        """Cada máquina ofrece lo que lleva. Si no está confirmado cuál es, lo nombra y pregunta: nunca un clip parecido."""
        base = {**BUENO, "products": [producto(i, name=n) for i, n in (
            (54, "Clipeadora Doble Manual"), (57, "Clips C506 para Clipeadora de Embutidos x 4400 u"), (58, "Clips C508 para Clipeadora de Embutidos x 4000 u"), (140, "Abrochadora Neumática para Jaulas y Colchones"),
            (159, "Clips para Abrochadoras Neumáticas"), (139, "Abrochadora Neumática para Armado de Gaviones"), (15, "Tijera de Poda Bypass"), (145, "Pasta Cicatrizante Mastique para Injertos"), (43, "Válvula Antirretorno de Bronce"), (12, "Cortadora de Fiambre Eléctrica 300 mm"))]}
        for i, ofrece, pregunta in ((54, [57], "Necesito insumos o repuestos."), (140, [], "Necesito clips."), (139, [], "Necesito clips para gaviones."), (15, [145], "Necesito hoja o resorte de repuesto."), (43, [43], "Necesito insumos o repuestos."), (12, [], "Necesito insumos o repuestos.")):
            with self.subTest(i):
                p = self.abrir(f"/q/{i}/insumos", base=base, ancho=360)
                expect(p.locator("#q-pedir")).to_be_visible()
                self.assertEqual(p.eval_on_selector_all("#q-pedir input[data-n]", "l => l.map(x => +x.dataset.n)"), ofrece)
                self.assertIn(pregunta, unquote(p.locator("#q-pedir > a.q-wa").get_attribute("href")))
                self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                self.sin_fallas()

    def test_tutorial_por_pasos(self):
        """Si los pasos animados no llegan, queda la guía de siempre."""
        p = self.abrir("/q/picadoras", base=self.CLIPS, ancho=390)
        p.route("**/producto/*", lambda r: r.abort())
        p.click("[data-n='22']")
        p.click("text=Eléctrica")
        titulo = p.locator("#q-paso h3")
        expect(titulo).to_have_text("Es una N° 22")
        p.click(".q-mover .si")
        expect(titulo).to_have_text("Primero la cuchilla, después el disco")
        expect(p.locator(".q-ver.dibujada svg")).to_be_visible()
        p.click(".q-saltar [data-paso='5']")
        expect(titulo).to_have_text("Empujá siempre con el empujador")
        p.click("[data-junto=si]")
        expect(p.locator(".q-pasos li")).to_have_count(7)
        p.reload()
        expect(p.locator(".q-pasos li")).to_have_count(7)
        p.click("text=Aplasta en vez de picar")
        expect(p.locator("details[open] p")).to_contain_text("al revés")
        p.click("[data-ver=pedir]")
        expect(p.locator("#q-total")).to_contain_text("Tocá +")
        p.click("[data-h=seguir]")
        expect(p.locator("#q-error")).to_contain_text("Elegí cuántas")
        p.click("[data-mas='188']")
        expect(p.locator("#q-total")).to_have_text("1 juegode 6 mm")
        self.sin_fallas()

    def test_todas_las_guias_se_ven(self):
        """Cada guía propia: pasos completos y ningún dibujo que no exista. Y cada insumo, con su modelo en 3D."""
        p = self.abrir("/q/5", base=self.CLIPS, ancho=390)
        mal = p.evaluate("""() => { const mal = [];
            for (let id = 1; id < 400; id++) { const g = GUIAS(id); if (!g) continue;
              if (g.pasos.length < 3) mal.push([id, 'pocos pasos']);
              g.pasos.forEach(x => { if (!x.titulo || x.detalle === undefined || !/^(v:|f:.+[.](jpe?g|png|webp)$|d:picadora$|[a-z]+$)/i.test(x.ver)) mal.push([id, x.ver, x.titulo]); });
              g.fallas.forEach(f => { if (f.length !== 2 || !f[1]) mal.push([id, f]); }); }
            return mal; }""")
        self.assertEqual(mal, [])
        self.assertIsNone(p.evaluate("GUIAS('constructor')"))

    def test_qr_que_no_existe_o_sin_internet(self):
        for ruta in ("/q/99999", "/q/constructor", "/q/<b>x"):
            p = self.abrir(ruta, base=self.CLIPS)
            expect(p.locator("h1")).to_have_text("No encontramos ese código")
        p = self.abrir("/q/57", base=None)
        expect(p.locator("h1")).to_have_text("No hay buena señal")
        p = self.abrir("/q/7", base=TRAMPA)
        expect(p.locator("#q-tuto, #como-se-usa").first).to_be_visible()
        self.assertIsNone(p.evaluate("window.__x || null"))

    def test_deposito_y_guias_accesibles(self):
        axe = lambda p: [f"{v['id']}: {n['target'][0]} {(n['any'] or [{}])[0].get('message', '')[:110]}" for v in Axe().run(p, options={"preload": False, "runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}).response["violations"] for n in v["nodes"][:8]]
        p = self.deposito("todo", self.HAY)
        for paso in ("0", "document.querySelector('.st-item').click()", "document.getElementById('st-hoja').close(), document.querySelector('[data-tab=etiquetas]').click(), Etiquetas.abrir(7)", "document.querySelector('[data-tab=pedidos]').click()"):
            p.evaluate(paso)
            p.wait_for_timeout(350)
            self.assertEqual((axe(p), p.evaluate("document.documentElement.scrollWidth - innerWidth")), ([], 0), paso)
        for ruta in ("/q", "/q/clips", "/q/57", "/q/165", "/q/165/insumos", "/q/picadoras?n=22"):
            with self.subTest(ruta):
                p = self.abrir(ruta, base=self.CLIPS, ancho=360, espera="#q .q-carta, #q .q-prod, #q form")
                self.assertEqual((axe(p), p.evaluate("document.documentElement.scrollWidth - innerWidth")), ([], 0))

    def test_iconos(self):
        p = self.panel()
        self.assertEqual(p.evaluate("Seguro.svg('<img src=x onerror=1>') + Seguro.svg('<svg') + Seguro.svg(null)"), "")
        limpio = p.evaluate("s => Seguro.svg(s)", TRAMPA["categories"][0]["icon"])
        self.assertNotRegex(limpio, "script|on[a-z]+=|foreign|img")
        self.assertIn("<path", limpio)


if __name__ == "__main__":
    unittest.main()
