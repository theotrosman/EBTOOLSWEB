"""IA con Groq: sugerir búsquedas, analizar empresas, escribir mails e informe de competencia."""
import json
import random
import html
import re
import time

from . import catalog, cerebro, http, store
from .config import FICHAS, GIRO, LINEAS, GROQ_API_KEY, GROQ_API_KEYS, GROQ_MODELS

URL = "https://api.groq.com/openai/v1/chat/completions"
_last = [0.0]
_cooldown = {}  # (modelo, clave) -> hasta cuándo no usarla (llegó a su límite)
MIN_GAP = 2.0  # segundos entre llamadas (plan gratis de Groq)


def available():
    return bool(GROQ_API_KEY)


def _slots(prefer, solo=False):
    """Cada combinación modelo + clave tiene su propio cupo en Groq: las vamos rotando."""
    if solo and prefer in GROQ_MODELS:  # para escribir, mejor esperar cupo que conformarse con un modelo más flojo
        return [(prefer, k) for k in GROQ_API_KEYS if _cooldown.get((prefer, k), 0) <= time.time()]
    order = list(GROQ_MODELS)
    if prefer in order:
        order.remove(prefer)
        order.insert(0, prefer)
    slots = [(m, k) for k in GROQ_API_KEYS for m in order]  # agota todos los modelos de la clave principal antes de pasar a la siguiente
    now = time.time()
    return [x for x in slots if _cooldown.get(x, 0) <= now] or slots


def _chat(system, user, json_mode=True, temperature=0.3, max_tokens=2000, prefer=None, deadline_s=40, esfuerzo="low", solo=False):
    if not available():
        raise RuntimeError("Falta GROQ_API_KEY en Vercel.")
    t0, err = time.time(), ""
    for rnd in range(2):
        for model, key in _slots(prefer, solo):
            if time.time() - t0 > deadline_s:
                break
            wait = MIN_GAP - (time.time() - _last[0])
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
            body = {"model": model, "temperature": temperature, "max_tokens": max_tokens,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
            if json_mode:
                body["response_format"] = {"type": "json_object"}
            if model.startswith("openai/gpt-oss"):
                body["reasoning_effort"] = esfuerzo
            try:
                r = http.post(URL, json_body=body, headers={"Authorization": "Bearer " + key}, timeout=45)
            except Exception as e:
                err = str(e)
                continue
            if r.status == 429:
                err = "límite de Groq alcanzado"
                ra = float(r.headers.get("retry-after") or 20)
                _cooldown[(model, key)] = time.time() + min(max(ra, 5), 3600)
                continue
            if r.status in (401, 403):
                err = "clave de Groq inválida o bloqueada (%s)" % r.status
                _cooldown[(model, key)] = time.time() + 3600
                continue
            if r.status >= 400:
                err = "%s %s: %s" % (model, r.status, r.text[:200])
                continue
            content = r.json()["choices"][0]["message"].get("content") or ""
            if content.strip():
                return content
            err = "%s devolvió vacío" % model
        if rnd == 0 and time.time() - t0 < deadline_s - 12:
            time.sleep(8)
    raise RuntimeError("Groq no respondió: " + (err or "límite de Groq alcanzado"))


def _json(system, user, **kw):
    raw = _chat(system, user, json_mode=True, **kw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return json.loads(raw[raw.find("{"):raw.rfind("}") + 1])


def _negocio(s):
    n = s["negocio"]
    return "Empresa: %s (%s).\n%s" % (n["nombre"], n["web"], n["descripcion"])


def suggest(objetivo, s):
    system = "Sos experto en prospección B2B en Argentina. Pensás cómo figuran las empresas en Google Maps. Respondé SOLO JSON."
    user = """%s

Objetivo de búsqueda: "%s"

Catálogo (línea: id producto; id producto...):
%s

JSON con:
- "consultas": 6 a 10 búsquedas cortas para Google Maps que encuentren a estos clientes. Variá sinónimos argentinos (distribuidora, mayorista, insumos, proveedor...).
- "palabras_clave": 4 a 8 raíces sin tildes para buscar por nombre en OpenStreetMap (ej "frigorif", "chacinad").
- "competencia": 3 a 5 búsquedas para encontrar COMPETIDORES directos (importadores/distribuidores de lo mismo que vendemos).
- "productos_foco": ids del catálogo que más le sirven a este cliente (máx 8).
- "perfil": 1-2 oraciones con el cliente ideal.""" % (_negocio(s), objetivo, catalog.compact_for_ai(250))
    out = _json(system, user, temperature=0.4)
    out.setdefault("consultas", [objetivo])
    out.setdefault("palabras_clave", objetivo.split()[:3])
    out.setdefault("competencia", [])
    out.setdefault("productos_foco", [])
    return out


def analyze(lead, objetivo, s):
    system = ("Sos analista comercial B2B en Argentina. Evaluás si una empresa es buen cliente potencial o es competencia. "
              "Sos estricto: sin evidencia, bajá el puntaje. NUNCA inventes datos: no afirmes a qué sector vende, qué productos "
              "tiene o no tiene, ni su tamaño, si no está en los datos. Si solo tenés el nombre y el tipo de comercio, decilo "
              "(\"por el nombre parece…\") y razoná solo con eso. Si la web es una revista, blog, nota, portal, marketplace, cámara, "
              "software o no es de Argentina, es \"descartar\". Si vende, importa o fabrica máquinas o herramientas como las del catálogo, "
              "es \"competidor\", aunque además venda insumos. Respondé SOLO JSON.")
    datos = {k: lead.get(k) for k in ("name", "types", "rubro_fuente", "address", "city", "province", "website", "rating", "reviews", "source")}
    user = """NUESTRA EMPRESA:
%s

OBJETIVO: %s

CATÁLOGO (línea: id producto; id producto...):
%s

EMPRESA:
%s
Texto de su web: %s

JSON:
{"nombre": "nombre comercial de la empresa tal como figura en su web (nunca el título de una sección, un producto ni una nota); null si no se ve",
 "tipo": "cliente" | "competidor" | "descartar",
 "score": 0-100 (probabilidad de que nos compre; competidor = 0),
 "rubro": "rubro concreto",
 "es_mayorista": true/false,
 "resumen": "qué hace, 1-2 oraciones",
 "por_que": "por qué nos compraría o no, concreto",
 "productos": [hasta 4 ids del catálogo, del más al menos relevante],
 "angulo": "gancho comercial para el mail",
 "nota": "2-3 oraciones para el vendedor, en primera persona: por qué elegiste esta empresa y qué productos le mandarías (por NOMBRE, sin números ni ids entre paréntesis) y por qué",
 "whatsapp_msg": "mensaje corto y natural que NOSOTROS (%s) le mandaríamos por WhatsApp para abrir la charla. Sin links, sin precios y SIN huecos para completar tipo [Tu Nombre]",
 "competencia": {"vende_lo_mismo": true/false, "productos_similares": ["..."], "fortalezas": "...", "notas": "precios, marcas, alcance"}}""" % (
        _negocio(s), objetivo or "clientes que puedan usar o revender nuestros productos", catalog.compact_for_ai(),
        json.dumps(datos, ensure_ascii=False), (lead.get("site_text") or "(sin web)")[:2200], s["negocio"]["nombre"])
    out = _json(system, user, temperature=0.2, prefer="openai/gpt-oss-20b")
    valid = {str(p["id"]) for p in catalog.products()}
    out["productos"] = [int(p) if str(p).isdigit() else p for p in (out.get("productos") or []) if str(p) in valid][:4]
    try:
        out["score"] = max(0, min(100, int(out.get("score") or 0)))
    except (TypeError, ValueError):
        out["score"] = 0
    if out.get("tipo") not in ("cliente", "competidor", "descartar"):
        out["tipo"] = "cliente" if out["score"] >= 40 else "descartar"
    if out["tipo"] == "competidor":
        out["score"] = 0
    if not lead.get("site_text") and not lead.get("website") and not lead.get("reviews"):
        out["score"] = min(out["score"], 65)  # sin web ni reseñas sabemos poco: que no pase a los que sí tienen evidencia
    return clean_analysis(out)


_IDS_RE = re.compile(r"\s*\((?:(?:ids?|modelos?|productos?|n[°º]?|#)\s*)?\d{1,5}(?:\s*(?:,|y|e)\s*\d{1,5})*\)", re.I)


def clean_analysis(a):
    """Saca de la nota y del WhatsApp los huecos tipo [Tu Nombre] y los ids del catálogo tipo (179)."""
    if isinstance(a, dict):
        for k in ("nota", "whatsapp_msg"):
            if a.get(k):
                a[k] = _IDS_RE.sub("", re.sub(r"\s*\[[^\]]{2,30}\]", "", str(a[k]))).strip()
    return a


VARIANTES = {
    "saludo": ["Buen día:", "Estimados:", "Buen día, equipo de {n}:", "Estimado equipo de {n}:"],
    "arranque": ["presentándonos y después lo que vimos de ellos", "explicando de entrada por qué les escribimos", "por lo que ellos hacen, según su sitio web"],
    "largo": ["corto: qué es y qué modelos hay", "medio: con un dato comercial más"],
    "cierre": ["ofreciendo precios y pidiendo con quién coordinar", "preguntando quién está a cargo de las compras", "quedando a disposición"],
    "asunto": ["el producto y el nombre de la empresa", "nuestro nombre y el producto", "presentación de la empresa"],
}


class Compite(Exception):
    """Vende lo mismo que nosotros, o es un proveedor más grande: es competencia."""


class NoEncaja(Exception):
    """La empresa no tiene un motivo real para comprar esto: mejor no escribirle."""


def web_limpia(text, n=1300):
    """Lo que dice su web sin carteles repetidos: los sitios suelen traer el mismo anuncio diez veces."""
    vistos, out = set(), []
    for x in re.split(r"[|\n✕•🔥🚛]+|(?<=[.!?])\s+|\s{2,}", html.unescape(text or "")):
        x = x.strip(" -–·")
        k = x.lower()
        if len(x) > 3 and k not in vistos and not re.search(r"medios de pago|env[ií]os? gratis|saltar al contenido|ir al contenido|cookies|iniciar sesi[oó]n|carrito", k):
            vistos.add(k)
            out.append(x)
    return ". ".join(out)[:n]


def lindos(products):
    """Nombre corto y una línea que explica qué hace cada producto. El título del catálogo está hecho para buscadores, no para leerlo.
    Se escribe una sola vez por producto y queda guardado: {id: {nombre, linea}}"""
    guardados = store.get_kv("productos_lindos") or {}
    faltan = [p for p in products if p["id"] not in FICHAS and str(p["id"]) not in guardados][:8]
    if faltan:
        try:
            out = _json("Redactás fichas cortas de productos. No inventás nada. Respondé SOLO JSON.", """%s

Para cada producto:
- nombre: cómo lo nombraría un vendedor, 2 a 6 palabras, solo la primera letra en mayúscula, sin marca, con tildes y sin errores de tipeo. Respetá si es manual, neumática o eléctrica y la medida si figura.
- linea: qué hace, en 6 a 14 palabras comunes, empezando con un verbo ("Cierra...", "Pela..."). Solo lo que figura acá; nada de "ideal", "profesional" ni adjetivos de venta.
JSON: {"productos": [{"id": 1, "nombre": "...", "linea": "..."}]}""" % "\n".join("id %s: %s. %s (%s)" % (p["id"], p["name"], p.get("short") or "", p.get("subcategoria") or p.get("categoria") or "") for p in faltan),
                        temperature=0, max_tokens=1200, prefer="openai/gpt-oss-120b")
            ids = {str(p["id"]) for p in faltan}
            nuevos = {str(x["id"]): {"nombre": con_tildes(str(x["nombre"]).strip())[:60], "linea": con_tildes(str(x["linea"]).strip())[:130]}
                      for x in out.get("productos") or [] if str(x.get("id")) in ids and x.get("nombre") and x.get("linea")}
            if nuevos:
                guardados = dict(store.get_kv("productos_lindos") or {}, **nuevos)
                store.set_kv("productos_lindos", guardados)
        except (RuntimeError, ValueError, KeyError, TypeError):
            pass  # sin cupo de IA queda el nombre del catálogo, emprolijado
    return {p["id"]: lindo(p, guardados) for p in products}


def lindo(p, guardados=None):
    if p["id"] in FICHAS:
        return dict(zip(("nombre", "linea"), FICHAS[p["id"]]))
    g = (guardados if guardados is not None else store.get_kv("productos_lindos") or {}).get(str(p["id"]))
    if g:
        return g
    n = con_tildes(re.split(r"\s+(?:para|p/|\+)", p["name"], flags=re.I)[0].strip())
    return {"nombre": (n[:1].upper() + n[1:].lower())[:60], "linea": con_tildes(p.get("short") or p.get("subcategoria") or "")[:110]}




def _trigramas(t):
    w = re.findall(r"\w+", (t or "").lower())
    return {tuple(w[i:i + 3]) for i in range(len(w) - 2)}


def parecido(a, b):
    """0 = nada que ver, 1 = el mismo texto (qué parte de las frases de 3 palabras se repite)."""
    a, b = _trigramas(a), _trigramas(b)
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


# Cosas que la IA no puede saber y a veces afirma igual: stock, plazos, descuentos, garantías, ahorros, otros clientes, porcentajes o precios.
PROMESAS = re.compile(r"\bstock\b|\bdisponibilidad\b|\b(?:siempre|inmediat\w+) disponibles?\b|\bdisponibles? (?:siempre|de inmediato)\b|\bpermanente|\bde inmediato\b|\ben el acto\b|\botr[oa]s (?:plantas|empresas|clientes|frigor|carnicer|distribuid|locales|colegas)|\b(?:nuestros|muchos|varios) clientes\b|\bconsumo energ|\bahorr|\bdescuent|\bbonific|\bgarant[ií]|\bgratis\b|\bsin cargo\b|\d ?%|\$ ?\d|\b\d+ ?(?:hs?|horas|d[ií]as)\b", re.I)


# escribe una empresa a otra: ni tuteo ni una persona suelta que "es importador"
TUTEO = re.compile(r"\b(?:tu|tus|te|vos|ti|contigo|soy|me|mi|mis|escribinos|contanos|avisanos|llamanos|(?:presentar|contar|mostrar|ofrecer|acercar|escribir|enviar|pasar)te)\b", re.I)


MEJOR = "openai/gpt-oss-120b"


def write_email(lead, analysis, products, kind, s, estricto=False):
    """La IA decide si hay un motivo real para escribirle, con qué producto y qué se puede nombrar de ellos. El texto está escrito a mano
    (config.LINEAS) y se arma con combinaciones sorteadas: cuando lo escribía la IA quedaba duro y agregaba cosas que no eran.
    Con estricto (envío automático), si no hay un motivo claro lanza NoEncaja en vez de escribirle igual."""
    recent = store.select("pr_emails", [], order="id", desc=True, limit=25, cols="id,subject,body")
    prods = products[:4]
    fichas = lindos(prods)
    plan = _plan(lead, analysis, prods, fichas, s, estricto)
    if estricto and plan["compite"]:
        raise Compite(plan["motivo"] or "vende equipos como los nuestros")
    if estricto and plan["encaja"] != "si":
        raise NoEncaja(plan["motivo"] or "no se ve para qué usaría estos productos")
    usa = [p for i in plan["productos"] for p in prods if p["id"] == i][:2] or prods[:1]
    if not usa:
        raise RuntimeError("La IA no encontró un producto para ofrecerle. Volvé a analizar la empresa.")
    return _armar(lead, plan, usa, fichas, kind, s, recent)


def _linea(p):
    sub = (p.get("subcategoria") or "").lower()
    return next((v for k, v in LINEAS.items() if k.lower() in sub), None) or {"que": sub or (p.get("categoria") or "herramientas").lower(), "giro": GIRO, "hace": [""], "modelos": "", "vende": ""}


# "Vimos que venden tripas y especias para embutidos": un verbo en plural y poco más
DE_ELLOS = re.compile(r"^(?:venden|hacen|fabrican|elaboran|producen|distribuyen|abastecen|equipan|importan|exportan|preparan|procesan|faenan|reparten|cultivan|cosechan|atienden|trabajan|reparan|arreglan|ofrecen|envasan|tienen|cocinan|arman|proveen|comercializan)\b[^.;:()\"]{6,110}$", re.I)


def _armar(lead, plan, products, fichas, kind, s, recent):
    neg, revende, linea = s["negocio"]["nombre"], plan["relacion"] == "revende", _linea(products[0])
    ellos = plan["de_ellos"].strip().rstrip(".")
    ellos = ellos[:1].lower() + ellos[1:] if DE_ELLOS.match(ellos) else ""
    hay_web = bool(web_limpia(lead.get("site_text")))
    for rx, pid in linea.get("segun") or []:  # el producto de la línea que va con lo que ellos hacen
        if re.search(rx, ellos, re.I):
            products = catalog.by_ids([pid]) or products
            break
    corto = re.sub(r"[ ,]+(?:S\.?\s?R\.?\s?L|S\.?\s?A\.?(?:\s?S)?|S\.?\s?H)\.?$", "", lead["name"], flags=re.I)
    que, giro = linea["que"], linea["giro"]
    precios = "precios mayoristas" if revende else "precios"
    usados = {(r.get("subject") or "").lower() for r in recent[:12]}
    unir = lambda *xs: " ".join(x for x in xs if x)
    best = None
    for _ in range(12):  # sortea varias combinaciones y se queda con la menos parecida a los últimos mails
        v = cerebro.elegir_estilo(VARIANTES)
        saludo = VARIANTES["saludo"][v["saludo"]].format(n=corto)
        if kind == "seguimiento":
            cuerpo = [saludo, random.choice(["Días atrás les escribimos para presentarles nuestra línea de %s y quisiéramos saber si pudieron verlo." % que,
                                             "Nos comunicamos nuevamente por nuestra línea de %s, que les presentamos días atrás." % que]),
                      random.choice(["Si les resulta de interés, con gusto les enviamos precios, fotos y medidas. En caso contrario, les agradecemos que nos lo indiquen y no volveremos a escribirles.",
                                     "Quedamos a disposición para enviarles precios y más información. Si no fuera de su interés, basta con que nos lo indiquen."])]
        else:
            motivo = random.choice(["complementar lo que hoy ofrecen a sus clientes", "sumarse a su catálogo", "acompañar los productos que ya comercializan"] if revende
                                   else ["resultarles útil en su trabajo", "serles de utilidad en el día a día"])
            if not ellos:
                uno = "Nos comunicamos de %s, %s. Queremos presentarles nuestra línea de %s." % (neg, giro, que)
            elif v["arranque"] == 1:
                uno = "Les escribimos porque vimos que %s, y consideramos que nuestra línea de %s puede %s. En %s somos %s." % (ellos, que, motivo, neg, giro)
            elif v["arranque"] == 2 and hay_web:
                uno = "Visitamos su sitio web y vimos que %s. Somos %s, %s, y queremos presentarles nuestra línea de %s, que puede %s." % (ellos, neg, giro, que, motivo)
            else:
                uno = "Nos comunicamos de %s, %s. Vimos que %s y consideramos que nuestra línea de %s puede %s." % (neg, giro, ellos, que, motivo)
            dos = unir(random.choice(linea["hace"]), linea["modelos"], linea["vende"] if revende and v["largo"] == 1 else "")
            tres = ["Si les resulta de interés, con gusto les enviamos %s, fotos y medidas. ¿Podrían indicarnos con quién coordinarlo?" % precios,
                    "¿Podrían indicarnos quién está a cargo de las compras? Con gusto le enviamos %s y toda la información." % precios,
                    "Quedamos a disposición para enviarles %s, fotos y medidas, y para responder cualquier consulta." % precios][v["cierre"]]
            cuerpo = [saludo, uno, dos, tres]
        asunto = [que[:1].upper() + que[1:] + ("" if " para " in que else " para " + corto), "%s: %s" % (neg, que), "Presentación de %s: %s" % (neg, que)][v["asunto"]]
        m = {"subject": asunto[:90], "body": "\n\n".join(x for x in cuerpo + ["Saludos cordiales,"] if x), "estilo_v": v}
        m["repite"] = max([parecido(m["body"], x.get("body")) for x in recent] or [0]) + (.2 if asunto.lower() in usados else 0)
        if best is None or m["repite"] < best["repite"]:
            best = m
    limpio = not PROMESAS.search(best["body"]) and not TUTEO.search(best["body"])
    return {"subject": best["subject"], "body": best["body"], "estilo_v": best["estilo_v"], "productos": [x["id"] for x in products],
            "wa_text": "Hola %s! Soy de %s. Recibí su mail y quiero consultar por %s." % (neg, lead["name"], lindo(products[0])["nombre"].lower()),
            "revisado": limpio and bool(ellos or not hay_web or kind == "seguimiento")}


def _consta(frase, lead, analysis):
    """Lo que se dice de ellos tiene que estar en su web o en sus datos: si la mayoría de las palabras no aparece, no se usa."""
    raiz = lambda t: {w[:5] for w in re.findall(r"[a-záéíóúñü]{5,}", (t or "").lower())}
    palabras = raiz(" ".join(frase.split()[1:]))  # sin el verbo
    hay = raiz(" ".join(str(x or "") for x in (html.unescape(lead.get("site_text") or ""), lead.get("name"), lead.get("types"), analysis.get("rubro"), analysis.get("resumen"))))
    return frase if palabras and len(palabras & hay) >= .6 * len(palabras) else ""


def _plan(lead, analysis, products, fichas, s, estricto):
    """¿Hay un motivo de verdad para escribirle? Cuál, con qué producto, y qué cosa concreta de ellos se puede nombrar."""
    n = s["negocio"]
    out = _json("Sos un vendedor con mucha experiencia y no te gusta hacer perder el tiempo a nadie. Respondé SOLO JSON.", """Vendemos (%s):
%s

EMPRESA: %s (%s)
Rubro: %s
Qué hacen: %s
De su web: %s

¿Tiene sentido ofrecerles alguno de estos productos? Pensalo así:
- Lo USARÍAN: hacen con sus manos o en su planta el trabajo que hace la máquina (un frigorífico cierra embutidos; una rotisería corta fiambre).
- Lo REVENDERÍAN: hoy les venden insumos, envases, utensilios o herramientas de mano a los que hacen ese trabajo, pero NO máquinas como estas. Con eso alcanza para "si": una casa que vende tripas y especias, un bazar gastronómico, una ferretería de barrio.
- COMPITEN: ya venden, importan o fabrican máquinas o equipos como estos (aunque también vendan insumos), o son un proveedor claramente más grande que nosotros en lo mismo. A esos nunca se les ofrece. Un cliente grande que los USARÍA, como un frigorífico, no compite.
- NO encaja si solo comparten el tema: una distribuidora de bebidas, un exportador de parrillas y carbón, un supermercado que vende productos envasados, un restaurante que no elabora embutidos.
"si" es solo cuando está claro por lo que figura arriba; si hay que suponer, "dudoso".

JSON: {"compite": true | false, "encaja": "si" | "dudoso" | "no",
"motivo": "una oración corta: por qué sí o por qué no",
"productos": [id del producto que mejor va con lo que ellos hacen o venden (si trabajan con embutidos, el de embutidos y no el de bolsas); 2 ids solo si van juntos, la máquina y su insumo],
"relacion": "usa" si lo usarían ellos, "revende" si se lo venderían a otros,
"de_ellos": "completa la frase 'Vimos que ...' con lo que hacen o venden que tiene que ver con estos productos. Empieza con un verbo en plural (venden, hacen, fabrican, elaboran, distribuyen, abastecen), 4 a 13 palabras, todo en minúscula, como lo diría alguien hablando, sin nombre de la empresa, sin adjetivos y sin nada que no esté arriba. Ejemplo: venden tripas, hilos y cuchillos para carnicerías",
"uso": "en qué momento de SU trabajo o de SUS ventas entra el producto, en una oración simple"}""" % (
        n["nombre"], "\n".join("- id %s: %s. %s" % (p["id"], fichas[p["id"]]["nombre"], fichas[p["id"]]["linea"]) for p in products),
        lead["name"], lead.get("city") or lead.get("province") or "Argentina", analysis.get("rubro") or lead.get("types") or "", analysis.get("resumen") or "",
        web_limpia(lead.get("site_text"), 1800) or "(no tiene)"), temperature=0, max_tokens=1600, prefer=MEJOR, esfuerzo="medium", solo=estricto)
    ids = {str(p["id"]): p["id"] for p in products}
    e = str(out.get("encaja") or "").lower().replace("í", "i")
    txt = lambda k: "" if str(out.get(k) or "").lower() in ("", "null", "none") else str(out[k]).strip()[:260]
    return {"compite": out.get("compite") is True, "encaja": e if e in ("si", "no") else "dudoso", "motivo": txt("motivo"), "productos": [ids[str(i)] for i in out.get("productos") or [] if str(i) in ids],
            "de_ellos": _consta(txt("de_ellos"), lead, analysis), "uso": txt("uso"), "relacion": "revende" if "revend" in txt("relacion").lower() else "usa"}


# el catálogo suele venir sin tildes y la IA lo copia tal cual
TILDES = [(re.compile(r"(?<!\w)(%s)(?=[oa]s?(?!\w))" % a, re.I), i, v) for a, i, v in (
    ("electric", 2, "é"), ("neumatic", 4, "á"), ("hidraulic", 4, "á"), ("automatic", 5, "á"), ("mecanic", 3, "á"), ("plastic", 2, "á"), ("practic", 2, "á"))]


def con_tildes(text):
    for rx, i, v in TILDES:
        text = rx.sub(lambda m: m.group(1)[:i] + (v.upper() if m.group(1).isupper() else v) + m.group(1)[i + 1:], text)
    return text


def nuevas_busquedas(s, buenas, usadas):
    out = _json("Sos experto en prospección B2B en Argentina. Respondé SOLO JSON.", """%s

Buscamos: %s
Búsquedas que mejor anduvieron: %s
Ya usadas (no repetir ni hacer variantes mínimas): %s

Proponé 6 búsquedas nuevas para Google, de 3 a 6 palabras, que encuentren webs de EMPRESAS argentinas que comprarían o revenderían estos productos.
Pensá en rubros vecinos, tipos de comercio y formas en que se llaman a sí mismas. Sin nombres de provincias ni marcas.
JSON: {"consultas": ["..."]}""" % (_negocio(s), s["recoleccion"].get("objetivo") or "", "; ".join(buenas) or "(todavía ninguna)", "; ".join(usadas)), temperature=0.8, max_tokens=500)
    return [str(q).strip().lower()[:70] for q in out.get("consultas") or [] if 2 <= len(str(q).split()) <= 8][:6]


def rubro_nuevo(texto, s):
    """De una idea suelta ("sushi", "empresas tipo Palta Sagrada") arma un rubro: nombre, búsquedas y productos."""
    out = _json("Sos experto en prospección B2B en Argentina. Respondé SOLO JSON.", """%s

CATÁLOGO (línea: id producto; id producto...):
%s

El dueño quiere buscar clientes de este tipo: "%s"

JSON:
{"rubro": "nombre corto del rubro, 1 a 4 palabras",
 "buscar": [5 búsquedas para Google, de 2 a 6 palabras, como se llaman a sí mismas esas empresas en Argentina, sin provincias ni marcas],
 "productos": [hasta 8 ids del catálogo que ese rubro usaría en su trabajo o revendería, del más al menos útil; vacío si ninguno les sirve]}""" % (
        _negocio(s), catalog.compact_for_ai(), str(texto).strip()[:200]), temperature=0.4, max_tokens=700)
    qs = list(dict.fromkeys(str(q).split("|")[0].strip().lower()[:70] for q in out.get("buscar") or [] if 1 <= len(str(q).split()) <= 8))[:6]
    if not qs:
        raise RuntimeError("La IA no entendió ese rubro. Probá escribirlo de otra forma.")
    valid = {str(p["id"]): p["id"] for p in catalog.products()}
    return {"rubro": str(out.get("rubro") or texto).strip()[:40], "buscar": qs, "ids": [valid[str(i)] for i in out.get("productos") or [] if str(i) in valid][:8]}


def competitor_report(competitors, s):
    system = "Sos consultor de inteligencia competitiva en Argentina. Escribís en markdown claro, breve y accionable."
    data = []
    for c in competitors[:60]:
        a = c.get("analysis") or {}
        comp = a.get("competencia") or {}
        data.append({"empresa": c["name"], "zona": c.get("city") or c.get("province"), "web": c.get("website"),
                     "rating": c.get("rating"), "reseñas": c.get("reviews"), "resumen": a.get("resumen"),
                     "similares": comp.get("productos_similares"), "fortalezas": comp.get("fortalezas"), "notas": comp.get("notas")})
    user = """%s

Competidores detectados:
%s

Informe en markdown con:
## Panorama
## Competidores más fuertes (tabla: empresa | zona | qué venden parecido | fortaleza)
## Dónde están flojos
## Zonas con menos competencia
## 5 acciones concretas para esta semana""" % (_negocio(s), json.dumps(data, ensure_ascii=False))
    return _chat(system, user, json_mode=False, temperature=0.4, max_tokens=3000)


def reply_draft(message, lead, s):
    """Arma la respuesta a un mensaje que mandó un cliente (simulador / respuestas reales)."""
    n = s["negocio"]
    system = "Sos vendedor de %s. Respondés consultas B2B en tono %s, concreto y útil. Respondé SOLO JSON." % (n["nombre"], n.get("tono", "cercano"))
    user = """Nosotros: %s

Catálogo (línea: id producto; id producto...):
%s

Cliente: %s
Mensaje que nos mandó:
\"\"\"%s\"\"\"

JSON: {"respuesta": "texto de la respuesta, sin firma", "productos": [ids del catálogo que conviene mostrarle, máx 4],
       "intencion": "qué quiere el cliente en pocas palabras", "siguiente_paso": "qué conviene hacer después"}""" % (
        n["descripcion"], catalog.compact_for_ai(), (lead or {}).get("name") or "desconocido", message[:4000])
    out = _json(system, user, temperature=0.4, max_tokens=1200)
    valid = {str(p["id"]) for p in catalog.products()}
    out["productos"] = [p for p in (out.get("productos") or []) if str(p) in valid][:4]
    return out


def extract_companies(text, links, url):
    system = "Extraés empresas de páginas web argentinas (directorios, listas de socios, guías). Solo datos que estén en el texto. Respondé SOLO JSON."
    user = """Página: %s
Texto:
\"\"\"%s\"\"\"
Links externos de la página: %s

JSON: {"empresas": [{"name": "...", "website": "url si aparece", "phone": "", "email": "", "city": "", "province": "", "rubro": ""}]}
Máximo 60. No inventes datos: si algo no figura, dejalo vacío. No incluyas a la entidad dueña de la página.""" % (url, text, links[:3000])
    out = _json(system, user, temperature=0, max_tokens=3500)
    res = []
    for e in (out.get("empresas") or [])[:60]:
        if not (e.get("name") or "").strip():
            continue
        res.append({"name": e["name"].strip()[:90], "website": (e.get("website") or "").strip(), "phone": (e.get("phone") or "").strip(),
                    "email": (e.get("email") or "").strip().lower(), "city": (e.get("city") or "").strip(),
                    "province": (e.get("province") or "").strip(), "rubro_fuente": (e.get("rubro") or "").strip()})
    return res
