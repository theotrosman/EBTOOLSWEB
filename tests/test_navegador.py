"""La web y el panel en un navegador de verdad, con un catálogo inventado en lugar de la base.

    pip install -r tests/requisitos.txt && playwright install chromium
    python3 -m unittest tests.test_navegador"""
import json
import os
import re
import subprocess
import sys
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
            if q.get("select", ["*"])[0] != "*":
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
        """Primero lo que se ve; la descripción llega después y sirve para buscar y para la vista rápida."""
        base = {**BUENO, "products": [producto(7, name="Picadora N° 22", descr="Boca de hierro fundido"), producto(8, name="Tijera de poda")]}
        p = self.abrir("/", base, espera=".product-card")
        expect(p.locator(".product-card")).to_have_count(2)
        p.wait_for_load_state("networkidle")
        pedidos = [q["select"][0].split(",") for t, q in self.pedidos if t == "products"]
        self.assertEqual([("descr" in s, "name" in s) for s in pedidos], [(False, True), (True, False)])
        p.fill("#search-input", "hierro fundido")
        expect(p.locator(".product-card:not(.sugerido) .product-name")).to_have_text(["Picadora N° 22"])
        p.click(".product-card .product-name")
        expect(p.locator("#modal-desc")).to_have_text("Boca de hierro fundido")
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
                    r = Axe().run(p, options={"runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}).response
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

    def test_el_panel_solo_sube_fotos_y_videos(self):
        p = self.panel()
        self.assertEqual(p.evaluate("Promise.all(['image/svg+xml', 'text/html', 'application/pdf', '', 'constructor'].map(type => subir(new File(['x'], 'foto.jpg', { type }))))"), [None] * 5)

    def test_iconos(self):
        p = self.panel()
        self.assertEqual(p.evaluate("Seguro.svg('<img src=x onerror=1>') + Seguro.svg('<svg') + Seguro.svg(null)"), "")
        limpio = p.evaluate("s => Seguro.svg(s)", TRAMPA["categories"][0]["icon"])
        self.assertNotRegex(limpio, "script|on[a-z]+=|foreign|img")
        self.assertIn("<path", limpio)


if __name__ == "__main__":
    unittest.main()
