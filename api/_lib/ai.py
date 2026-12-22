"""IA con Groq: sugerir búsquedas, analizar empresas, escribir mails e informe de competencia."""
import json
import re
import time

from . import catalog, cerebro, http, store
from .config import GROQ_API_KEY, GROQ_API_KEYS, GROQ_MODELS

URL = "https://api.groq.com/openai/v1/chat/completions"
_last = [0.0]
_cooldown = {}  # (modelo, clave) -> hasta cuándo no usarla (llegó a su límite)
MIN_GAP = 2.0  # segundos entre llamadas (plan gratis de Groq)


def available():
    return bool(GROQ_API_KEY)


def _slots(prefer):
    """Cada combinación modelo + clave tiene su propio cupo en Groq: las vamos rotando."""
    order = list(GROQ_MODELS)
    if prefer in order:
        order.remove(prefer)
        order.insert(0, prefer)
    slots = [(m, k) for k in GROQ_API_KEYS for m in order]  # agota todos los modelos de la clave principal antes de pasar a la siguiente
    now = time.time()
    return [x for x in slots if _cooldown.get(x, 0) <= now] or slots


def _chat(system, user, json_mode=True, temperature=0.3, max_tokens=2000, prefer=None, deadline_s=40):
    if not available():
        raise RuntimeError("Falta GROQ_API_KEY en Vercel.")
    t0, err = time.time(), ""
    for rnd in range(2):
        for model, key in _slots(prefer):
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
                body["reasoning_effort"] = "low"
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
    raise RuntimeError("Groq no respondió: " + err)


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
              "software o no es de Argentina, es \"descartar\". Respondé SOLO JSON.")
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
    "saludo": ["Hola, equipo de {n}", "Buen día, gente de {n}", "Hola, ¿cómo andan?", "Hola a todos en {n}", "Buenas, ¿cómo están?"],
    "arranque": ["con una pregunta concreta sobre su trabajo", "contando en una oración por qué les escribís a ellos", "por el problema que resuelve el producto",
                 "presentándote en media oración y yendo al grano", "por el producto y para qué sirve en su rubro", "por lo que más les puede convenir de comprarle a un importador directo"],
    "largo": ["muy corto: entre 35 y 55 palabras, 1 o 2 párrafos", "corto: entre 60 y 85 palabras, 2 párrafos", "medio: entre 90 y 125 palabras, 3 párrafos"],
    "cierre": ["con una pregunta fácil de contestar en una línea", "ofreciendo mandarles más información si les sirve", "invitando a escribirnos por WhatsApp",
               "preguntando quién se ocupa de las compras", "dejando la puerta abierta, sin pedir nada concreto"],
    "asunto": ["una pregunta corta", "el producto y para qué les sirve", "que nombre a la empresa o a su rubro", "simple y bien concreto, como entre conocidos", "que cuente el beneficio principal sin exagerar"],
}


def _trigramas(t):
    w = re.findall(r"\w+", (t or "").lower())
    return {tuple(w[i:i + 3]) for i in range(len(w) - 2)}


def parecido(a, b):
    """0 = nada que ver, 1 = el mismo texto (qué parte de las frases de 3 palabras se repite)."""
    a, b = _trigramas(a), _trigramas(b)
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


# Cosas que la IA no puede saber y a veces afirma igual: stock, plazos, descuentos, garantías, ahorros, otros clientes, porcentajes o precios.
PROMESAS = re.compile(r"\bstock\b|\bdisponibilidad\b|\b(?:siempre|inmediat\w+) disponibles?\b|\bdisponibles? (?:siempre|de inmediato)\b|\bpermanente|\bde inmediato\b|\ben el acto\b|\botr[oa]s (?:plantas|empresas|clientes|frigor|carnicer|distribuid|locales|colegas)|\b(?:nuestros|muchos|varios) clientes\b|\bconsumo energ|\bahorr|\bdescuent|\bbonific|\bgarant[ií]|\bgratis\b|\bsin cargo\b|\d ?%|\$ ?\d|\b\d+ ?(?:hs?|horas|d[ií]as)\b", re.I)


# muletillas que deja el corrector: ", tal como indica su ficha técnica"
FICHA = re.compile(r",?\s*(?:que cumplen? con|tal como|seg[uú]n|como)\s[^.,;\n]*\bfichas?\b[^.,;\n]*", re.I)


# Palabras de folleto: en el asunto son lo primero que mira Gmail para mandarlo a Promociones
PUBLI = re.compile(r"\b(?:ofert|promo|descuent|precio|mayorist|gratis|oportunidad|exclusiv|eficien|soluci|optimi|potenci|calidad|importador|profesional|l[ií]der|r[aá]pid|m[aá]xim|mejor)\w*|[!¡%$]", re.I)


# escribe una empresa a otra: ni tuteo ni una persona suelta que "es importador"
TUTEO = re.compile(r"\b(?:tu|tus|te|vos|ti|contigo|soy|me|mi|mis|escribinos|contanos|avisanos|llamanos|(?:presentar|contar|mostrar|ofrecer|acercar|escribir|enviar|pasar)te)\b", re.I)


def asunto_limpio(subject, products, lead, negocio):
    if not PUBLI.search(subject) and not PROMESAS.search(subject):
        return subject
    p = products[0] if products else {}
    linea = (p.get("subcategoria") or p.get("categoria") or "").split(",")[0].split(" Manuales")[0].strip()
    return ("%s para %s" % (linea, lead["name"]) if linea else "%s y %s" % (negocio, lead["name"]))[:90]


def sin_promesas(text):
    """Saca las oraciones que prometen algo de eso; el resto del mail queda igual."""
    paras = []
    for para in (text or "").split("\n\n"):
        keep = [x for x in re.split(r"(?<=[.!?])\s+", para) if not PROMESAS.search(x)]
        if keep:
            paras.append(" ".join(keep) if len(keep) < len(re.split(r"(?<=[.!?])\s+", para)) else para)
    return "\n\n".join(paras)


def write_email(lead, analysis, products, kind, s, estricto=False):
    """Escribe con una combinación sorteada de saludo, arranque, largo, cierre y asunto. Si igual sale parecido a uno
    de los últimos 25, lo escribe de nuevo con otra combinación. Al final lo controla una segunda IA."""
    recent = store.select("pr_emails", [], order="id", desc=True, limit=25, cols="id,subject,body")
    best = None
    for _ in range(2):
        out = _write_once(lead, analysis, products, kind, s, recent)
        out["parecido"] = max([parecido(out["body"], r.get("body")) for r in recent] or [0.0])
        out["promete"] = bool(PROMESAS.search(out["subject"] + " " + out["body"]))
        if best is None or (out["promete"], out["parecido"]) < (best["promete"], best["parecido"]):
            best = out
        if best["parecido"] <= 0.25 and not best["promete"]:
            break
    if best["promete"]:
        best["body"] = sin_promesas(best["body"])
        if PROMESAS.search(best["subject"]):
            best["subject"] = "%s para %s" % (s["negocio"]["nombre"], lead["name"])
    try:
        best["subject"], best["body"], best["revisado"] = revisar(lead, analysis, products, s, best["subject"], best["body"])
    except Exception:
        if estricto:  # en automático, sin control no hay mail: se reintenta más tarde
            raise
        best["revisado"] = False
    if len(best["body"].split()) < 12:
        raise RuntimeError("La IA no logró un mail sin datos inventados. Probá de nuevo.")
    return best


# el catálogo suele venir sin tildes y la IA lo copia tal cual
TILDES = [(re.compile(r"(?<!\w)(%s)(?=[oa]s?(?!\w))" % a, re.I), i, v) for a, i, v in (
    ("electric", 2, "é"), ("neumatic", 4, "á"), ("hidraulic", 4, "á"), ("automatic", 5, "á"), ("mecanic", 3, "á"), ("plastic", 2, "á"), ("practic", 2, "á"))]


def con_tildes(text):
    for rx, i, v in TILDES:
        text = rx.sub(lambda m: m.group(1)[:i] + (v.upper() if m.group(1).isupper() else v) + m.group(1)[i + 1:], text)
    return text


def sin_tipeos(text, products, lead):
    """'Clapeadoras' -> 'Clipeadoras': corrige una letra cambiada en las palabras de tus propios productos."""
    text = con_tildes(text or "")
    words = lambda t: set(re.findall(r"[a-záéíóúñü]{8,}", con_tildes(t or "").lower()))
    vocab = words(" ".join("%s %s" % (p["name"], p.get("short") or "") for p in products))
    vocab |= {w + "s" for w in vocab if w[-1] in "aeo"}
    propias = words(lead.get("name"))

    def fix(m):
        w = m.group(0)
        lo = w.lower()
        if lo in vocab or lo in propias:
            return w
        for v in sorted(vocab):
            if len(v) == len(lo):
                dif = [i for i in range(len(v)) if v[i] != lo[i]]
                if len(dif) == 1 and dif[0] < len(v) - 3 and v[dif[0]] not in "áéíóú" and lo[dif[0]] not in "áéíóú":  # las últimas letras cambian por género o número: no es error
                    return v.upper() if w.isupper() else v.capitalize() if w[0].isupper() else v
        return w
    return re.sub(r"[A-Za-zÁÉÍÓÚÑÜáéíóúñü]{8,}", fix, text)


def revisar(lead, analysis, products, s, subject, body):
    """Segunda IA: compara el mail con los datos reales, saca lo que no tenga respaldo y dice si quedó en condiciones.
    Devuelve (asunto, cuerpo, ok). Si no hay cupo de IA, lanza error: nadie lo revisó."""
    n = s["negocio"]
    hechos = "NOSOTROS: %s\n%s\nPRODUCTOS:\n%s\nELLOS: %s, %s. Rubro: %s. %s\nDe su web: %s" % (
        n["nombre"], n["descripcion"], "\n".join("- %s: %s" % (p["name"], p.get("short") or p.get("categoria")) for p in products),
        lead["name"], lead.get("city") or lead.get("province") or "Argentina", analysis.get("rubro") or lead.get("types") or "",
        analysis.get("resumen") or "", (lead.get("site_text") or "(sin web)")[:1500])
    corregir = """HECHOS:
%s

MAIL
Asunto: %s
%s

Devolvé el mismo mail, corregido:
1. Sacá lo que afirme algo que no esté en los HECHOS: stock, repuestos, plazos, ahorros, resultados, otros clientes, experiencia, trato previo o datos de ellos.
2. Arreglá errores y frases que no se entiendan. Español rioplatense: a ellos siempre de "ustedes" (escríbannos, nunca "escribinos" ni "tu") y nosotros siempre en plural ("somos", "tenemos", nunca "soy" ni "me"). El asunto tiene que ser algo que una persona diría. Si algo suena a folleto ("alta eficiencia", "soluciones", "les ofrecemos", "a precio de importador"), decilo como lo diría una persona.
3. No agregues nada nuevo ni cambies lo que está bien. Mantené el saludo y los párrafos. NUNCA menciones "fichas", "hechos" ni que algo está comprobado.
JSON: {"asunto": "...", "cuerpo": "mail completo, párrafos separados por una línea en blanco"}"""
    juzgar = """HECHOS:
%s

MAIL
Asunto: %s
%s

¿Afirma como cierto algo CONCRETO y FALSO o que no se puede saber por los HECHOS, de esta lista?
- stock, disponibilidad, plazos, precios con número, descuentos, garantías
- otros clientes, experiencia, visitas, charlas o tratos previos
- un dato sobre ELLOS (qué hacen, qué tienen, cuánto producen) que no figura
- una función que el producto no tiene
NO cuentan: opiniones o beneficios generales ("ayuda a trabajar más rápido"), ofrecer precios mayoristas, preguntas, invitaciones a responder ni el estilo.
JSON: {"graves": ["frase exacta"]}  (lista vacía si no hay)"""
    for _ in range(2):
        out = _json("Corregís mails comerciales de una empresa argentina. Respondé SOLO JSON.", corregir % (hechos, subject, body),
                    temperature=0, max_tokens=1500, prefer="openai/gpt-oss-120b")
        new = sin_promesas(FICHA.sub("", (out.get("cuerpo") or "").strip()))
        if len(new.split()) >= 15:
            subject, body = (out.get("asunto") or subject).strip()[:90], new
        v = _json("Sos un verificador de datos. Marcás solo lo grave, no el estilo. Respondé SOLO JSON.", juzgar % (hechos, subject, body),
                  temperature=0, max_tokens=700, prefer="openai/gpt-oss-120b")
        graves = [g for g in v.get("graves") or [] if str(g).strip()] + (["(tutea o habla en singular)"] if TUTEO.search(body) else [])
        if not graves:
            break
        # lo que el verificador señaló con frase exacta se saca; el resto se vuelve a corregir
        paras = [" ".join(x for x in re.split(r"(?<=[.!?])\s+", para) if not any(str(g).strip(' ".') in x for g in graves)) for para in body.split("\n\n")]
        body = "\n\n".join(x for x in paras if x.strip())
    subject = asunto_limpio(subject, products, lead, n["nombre"])
    subject, body = sin_tipeos(subject, products, lead), sin_tipeos(body, products, lead)
    return subject, body, not graves and len(body.split()) >= 20


def _write_once(lead, analysis, products, kind, s, recent):
    n = s["negocio"]
    system = ("Escribís mails comerciales B2B en tono %s. Cortos, humanos, concretos, sin emojis ni frases de marketing vacías. "
              "Respondé SOLO JSON." % n.get("tono", "cercano y profesional"))
    prods = "\n".join("- %s: %s" % (p["name"], p.get("short") or p.get("categoria")) for p in products)
    estilo_v = cerebro.elegir_estilo(VARIANTES)  # casi al azar al principio; con el tiempo, más de lo que recibe respuestas
    v = {k: VARIANTES[k][i] for k, i in estilo_v.items()}
    usados = "; ".join('"%s…"' % " ".join((r.get("body") or "").split()[:12]) for r in recent[:6])
    asuntos = "; ".join('"%s"' % (r.get("subject") or "") for r in recent[:8])
    estilo = """Saludo: "%s", sin inventar el nombre de una persona.
- Arrancá %s.
- Largo %s.
- Cerrá %s.
- Asunto: %s. Sin verbos en imperativo ("optimiza", "descubre", "potencia").%s""" % (v["saludo"].format(n=lead["name"]), v["arranque"], v["largo"], v["cierre"], v["asunto"],
                       "\n- No repitas frases ni asuntos de los últimos mails. Asuntos usados: %s. Comienzos usados: %s" % (asuntos, usados) if recent else "")
    extra = ("Es un SEGUIMIENTO: no respondieron el primer mail. Muy breve (3-4 oraciones), sin insistir de más."
             if kind == "seguimiento" else "Es el PRIMER contacto.")
    user = """Mail de %s para %s (%s). %s

Nosotros: %s
Ellos: %s Rubro: %s
Gancho: %s
Productos que se muestran debajo del texto con foto y link (NO pongas links vos):
%s

Reglas:
- %s
- Explicá por qué esos productos les sirven a ELLOS.
- No firmes. Afirmá SOLO lo que figura arriba. PROHIBIDO mencionar stock, disponibilidad, plazos, descuentos, garantías, ahorros, otros clientes, porcentajes o precios con número.
- Tratalos de "ustedes" en tono rioplatense (escríbannos, cuéntennos), nunca de usted.
- Que se lea como un mail de una persona a otra y no como un folleto: sin "les ofrecemos", "alta eficiencia", "soluciones", "precio de importador", "oferta", "calidad", ni signos de exclamación, listas o mayúsculas.

JSON: {"asunto": "2 a 6 palabras, como le pondrías a un mail para un conocido del rubro. Sin precio, mayorista, oferta, mejor, calidad ni exclamaciones",
       "cuerpo": "texto del mail, párrafos separados por una línea en blanco",
       "wa_texto": "mensaje corto que ELLOS nos mandarían por WhatsApp al tocar el botón, en primera persona, con el nombre de su empresa y los productos"}""" % (
        n["nombre"], lead["name"], lead.get("city") or lead.get("province") or "Argentina", extra, n["descripcion"],
        analysis.get("resumen", ""), analysis.get("rubro", lead.get("types") or ""), analysis.get("angulo", ""), prods, estilo)
    if s["envio"].get("estilo") == "personal":
        user = """Escribí un mail de %s para %s (%s), como lo escribiría a mano alguien del equipo. %s

Nosotros: %s
Ellos: %s Rubro: %s
Producto del que hablar (el link va aparte, NO lo pongas):
%s

Reglas:
- %s
- Nada de listas, mayúsculas, signos de exclamación ni negritas.
- Nada de frases hechas: "espero que se encuentren bien", "me pongo en contacto", "líderes", "soluciones", "optimizar", "potenciar", "calidad y confianza".
- Hablá en plural por %s ("traemos", "tenemos"). No inventes nombres de personas, visitas, charlas previas ni conocidos en común.
- Afirmá solo lo que figura acá: nada de precios, descuentos, stock, plazos, ahorros ni otros clientes.
- Tratalos de "ustedes" en tono rioplatense. No firmes.

JSON: {"asunto": "3 a 6 palabras, como un asunto normal entre personas, sin gancho publicitario ni el nombre completo del producto",
       "cuerpo": "saludo corto en su línea y después el texto, párrafos separados por una línea en blanco",
       "wa_texto": ""}""" % (n["nombre"], lead["name"], lead.get("city") or lead.get("province") or "Argentina", extra, n["descripcion"],
                             analysis.get("resumen", ""), analysis.get("rubro", lead.get("types") or ""), prods or "- (contá en general qué traemos para su rubro)",
                             estilo, n["nombre"])
    out = _json(system, user, temperature=0.75, max_tokens=1200)
    return {
        "estilo_v": estilo_v,
        "subject": (out.get("asunto") or "%s para %s" % (n["nombre"], lead["name"]))[:90],
        "body": (out.get("cuerpo") or "").strip(),
        "wa_text": (out.get("wa_texto") or "Hola %s! Soy de %s, recibí su mail y quiero consultar." % (n["nombre"], lead["name"])).strip()[:600],
    }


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
