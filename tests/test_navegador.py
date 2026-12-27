"""La web y el panel en un navegador de verdad, con un catálogo inventado en lugar de la base.

    pip install -r tests/requisitos.txt && playwright install chromium
    python3 -m unittest tests.test_navegador"""
import base64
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

    def test_usuario_y_cuenta_compartida(self):
        p = self.con_sesion(self.JEFA)
        for usuario, pide in (("nico", "PIN de 6 números"), ("UsuarioEbtools", "Contraseña"), ("nico2", "PIN de 6 números"), ("a@b.com", "Contraseña")):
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
        self.yo = {**self.NICO, "permisos": ["escaneo", "conteo"]}
        p.reload()
        expect(p.locator("#sin-permisos h3")).to_have_text("Listo, Nico: tu usuario ya funciona")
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
                axe = lambda: [f"{v['id']}: {n['target'][0]}" for v in Axe().run(p, options={"runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}).response["violations"] for n in v["nodes"]]
                p.wait_for_timeout(400)
                self.assertEqual(axe(), [])
                p.click("#us-nuevo")
                p.wait_for_timeout(400)
                self.assertEqual(axe(), [])

    def test_iconos(self):
        p = self.panel()
        self.assertEqual(p.evaluate("Seguro.svg('<img src=x onerror=1>') + Seguro.svg('<svg') + Seguro.svg(null)"), "")
        limpio = p.evaluate("s => Seguro.svg(s)", TRAMPA["categories"][0]["icon"])
        self.assertNotRegex(limpio, "script|on[a-z]+=|foreign|img")
        self.assertIn("<path", limpio)


if __name__ == "__main__":
    unittest.main()
