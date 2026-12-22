"""IA con Groq: sugerir búsquedas, analizar empresas, escribir mails e informe de competencia."""
import json
import random
import html
import re
import time

from . import catalog, cerebro, http, store
from .config import EJEMPLOS_MAIL, GROQ_API_KEY, GROQ_API_KEYS, GROQ_MODELS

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


def _chat(system, user, json_mode=True, temperature=0.3, max_tokens=2000, prefer=None, deadline_s=40, esfuerzo="low"):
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
    "saludo": ["Hola, ¿cómo andan?", "Buen día.", "Hola, gente de {n}.", "Buenas, ¿cómo va?"],
    "arranque": ["por algo concreto que ellos hacen o venden", "con una pregunta corta sobre cómo hacen hoy ese trabajo", "diciendo de entrada qué traemos y por qué les escribimos justo a ellos",
                 "por el trabajo manual que esa máquina les saca de encima"],
    "largo": ["muy corto: entre 30 y 45 palabras", "corto: entre 45 y 65 palabras", "medio: entre 65 y 85 palabras"],
    "cierre": ["con una pregunta sobre su trabajo que se contesta en una línea", "preguntando quién ve las compras", "ofreciendo mandar fotos y medidas"],
    "asunto": ["una pregunta corta sobre su trabajo", "el producto, en dos o tres palabras", "el trabajo que resuelve, en pocas palabras"],
}


class NoEncaja(Exception):
    """La empresa no tiene un motivo real para comprar esto: mejor no escribirle."""


# Frases de folleto: nadie habla así. Con más de una, el mail se rehace.
FOLLETO = re.compile(r"\b(?:ideal(?:es)? para|(?:les |le )?permit\w+|optimiz\w+|eficien\w+|soluci[oó]n\w*|sin complicaciones|cadena de suministro|se traduce\w*|experiencia|esencial\w*|fundamental\w*|es clave|"
                     r"diseñad[oa]s? para|pensad[oa]s? para|de (?:manera|forma) \w+|agiliz\w+|consistencia|acabado|a (?:su )?disposici[oó]n|no dud\w+|sin compromisos?|creemos que|potenci\w+|integr(?:ar|arla|arlas|ación)|"
                     r"alta calidad|profesional\w*|l[ií]der\w*|variedad|amplia gama|reduc\w+|mejor(?:ar|ando|a) (?:la|el|su|los|las)|simplific\w+|facilit\w+|colaborar|nos complace|nos dirigimos|esperamos que|"
                     r"importador(?:es)? directos?|herramientas industriales|productos? c[aá]rnicos|garantiz\w+|asegur\w+|apreciar[aá]n|valor agregado|necesidades)\b", re.I)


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
    faltan = [p for p in products if str(p["id"]) not in guardados][:8]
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
    """Escribe varias versiones, se queda con la que suena más a persona y la hace controlar por otra IA.
    Con estricto (envío automático), si la empresa no tiene un motivo real para comprar lanza NoEncaja en vez de escribirle igual."""
    recent = store.select("pr_emails", [], order="id", desc=True, limit=25, cols="id,subject,body")
    prods = products[:4]
    fichas = lindos(prods)
    best = None
    for _ in range(2):
        out = _versiones(lead, analysis, prods, fichas, kind, s, recent)
        if estricto and not out["encaja"]:
            raise NoEncaja(out["motivo"] or "no se ve para qué usaría estos productos")
        for v in out["versiones"]:
            v["nota"] = _puntaje(v, recent, kind)
            if best is None or v["nota"] < best["nota"]:
                best = dict(v, estilo_v=out["estilo_v"], wa_text=out["wa_text"], productos=out["productos"])
        if best and best["nota"] < 3:
            break
    if best is None:
        raise RuntimeError("La IA no logró escribir el mail. Probá de nuevo.")
    elegidos = [p for p in prods if p["id"] in best["productos"]] or prods
    try:
        best["subject"], best["body"], best["revisado"] = revisar(lead, analysis, elegidos + [p for p in prods if p not in elegidos], s, best["subject"], best["body"])
    except Exception:
        if estricto:  # en automático, sin control no hay mail: se reintenta más tarde
            raise
        best["revisado"] = False
    if len(best["body"].split()) < 12:
        raise RuntimeError("La IA no logró un mail sin datos inventados. Probá de nuevo.")
    return best


def _puntaje(v, recent, kind):
    """Cuánto le falta para sonar a persona: 0 es perfecto."""
    t, w = v["subject"] + " " + v["body"], len(v["body"].split())
    return (4 * len(PROMESAS.findall(t)) + 4 * len(TUTEO.findall(v["body"])) + 1.5 * len(FOLLETO.findall(t)) + 2 * len(PUBLI.findall(v["subject"]))
            + max(0, w - (55 if kind == "seguimiento" else 95)) * .1 + max(0, 22 - w) * .3
            + 8 * max(0, max([parecido(v["body"], r.get("body")) for r in recent] or [0]) - .25))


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


def _hechos(lead, analysis, products, s):
    n, fichas = s["negocio"], store.get_kv("productos_lindos") or {}
    linea = lambda p: "- %s: %s. %s" % (lindo(p, fichas)["nombre"], lindo(p, fichas)["linea"].rstrip("."), (p.get("short") or "")[:160])
    return "NOSOTROS: %s\n%s\nPRODUCTOS:\n%s\nELLOS: %s, %s. Rubro: %s. %s\nDe su web: %s" % (
        n["nombre"], n["descripcion"], "\n".join(map(linea, products)),
        lead["name"], lead.get("city") or lead.get("province") or "Argentina", analysis.get("rubro") or lead.get("types") or "",
        analysis.get("resumen") or "", web_limpia(lead.get("site_text")) or "(sin web)")


def revisar(lead, analysis, products, s, subject, body):
    """Segunda IA: compara el mail con los datos reales. Si está bien no lo toca (corregir de más lo deja duro);
    si encuentra algo, lo corrige una vez y vuelve a mirar. Devuelve (asunto, cuerpo, ok). Sin cupo de IA lanza error."""
    hechos = _hechos(lead, analysis, products, s)
    juzgar = """HECHOS:
%s

MAIL
Asunto: %s
%s

¿Afirma como cierto algo CONCRETO que es FALSO o que no se puede saber por los HECHOS? Solo esto:
- stock, disponibilidad, plazos, precios con número, descuentos, garantías
- otros clientes nuestros, experiencia, visitas, charlas o tratos previos
- un dato sobre ELLOS (qué hacen, qué venden) que no figura
- algo que el producto no hace
NO cuentan: preguntas, invitaciones a responder, ofrecer fotos o información, ni el estilo.
Además, ¿hay alguna frase mal escrita o que no se entienda?
JSON: {"graves": ["frase exacta"], "raras": ["frase exacta"]}  (listas vacías si no hay)"""
    corregir = """HECHOS:
%s

MAIL
Asunto: %s
%s

Tiene estos problemas:
%s

Arreglá SOLO eso y dejá el resto igual, palabra por palabra. Tiene que sonar como lo escribiría una persona: oraciones cortas y palabras comunes. A ellos siempre de "ustedes" y nosotros en plural ("somos", "traemos").
JSON: {"asunto": "...", "cuerpo": "mail completo, párrafos separados por una línea en blanco"}"""
    ok = False
    for vuelta in range(3):
        v = _json("Sos un verificador de datos. Marcás solo lo que está mal de verdad. Respondé SOLO JSON.", juzgar % (hechos, subject, body),
                  temperature=0, max_tokens=900, prefer="openai/gpt-oss-120b")
        graves = [str(g).strip() for g in v.get("graves") or [] if str(g).strip()]
        raras = [str(g).strip() for g in v.get("raras") or [] if str(g).strip()]
        folleto = sorted({m.group(0).lower() for m in FOLLETO.finditer(body)})
        prob = (["Afirma algo que no sabemos: " + g for g in graves] + (["No se entiende: " + g for g in raras] if vuelta == 0 else [])
                + (["Tutea o habla en singular: " + ", ".join(sorted({m.group(0) for m in TUTEO.finditer(body)}))] if TUTEO.search(body) else [])
                + (["Promete algo: " + ", ".join(sorted({m.group(0) for m in PROMESAS.finditer(body)}))] if PROMESAS.search(body) else [])
                + (["Suena a folleto: " + ", ".join(folleto)] if len(folleto) > 1 else []))
        if not prob:
            ok = True
            break
        if vuelta == 2:
            break
        out = _json("Corregís mails de una empresa argentina tocando lo mínimo. Respondé SOLO JSON.", corregir % (hechos, subject, body, "\n".join("- " + x for x in prob)),
                    temperature=0.2, max_tokens=1500, prefer="openai/gpt-oss-120b")
        new = FICHA.sub("", (out.get("cuerpo") or "").strip())
        if len(new.split()) >= 15:
            subject, body = (out.get("asunto") or subject).strip()[:90], new
    subject = asunto_limpio(subject, products, lead, s["negocio"]["nombre"])
    subject, body = sin_tipeos(subject, products, lead), sin_tipeos(body, products, lead)
    return subject, body, ok and len(body.split()) >= 20


def _versiones(lead, analysis, products, fichas, kind, s, recent):
    n = s["negocio"]
    estilo_v = cerebro.elegir_estilo(VARIANTES)  # casi al azar al principio; con el tiempo, más de lo que recibe respuestas
    v = {k: VARIANTES[k][i] for k, i in estilo_v.items()}
    muestras = "\n---\n".join("Para: %s\nAsunto: %s\n%s" % e for e in random.sample(EJEMPLOS_MAIL, min(3, len(EJEMPLOS_MAIL))))
    web = web_limpia(lead.get("site_text"))
    usados = "; ".join('"%s"' % (r.get("subject") or "") for r in recent[:8])
    system = ("Trabajás en %s y les escribís a posibles clientes, de a uno. Escribís como habla la gente en Argentina: oraciones cortas, palabras comunes, amable y al grano. "
              "Nunca sonás a folleto. Respondé SOLO JSON." % n["nombre"])
    user = """Así escribimos. Copiá el tono y la forma, no el contenido:
---
%s
---

AHORA LE ESCRIBÍS A: %s (%s)
Rubro: %s
Qué hacen: %s
De su web: %s

NOSOTROS: %s. %s
PRODUCTOS QUE LES PODRÍAN SERVIR (hablá de uno, o de dos si van juntos):
%s

1) ¿ENCAJA? ¿Esta empresa usaría alguno de estos productos en SU trabajo, o se lo revendería a los clientes que ya tiene? Tiene que salir de lo que hace, sin forzarlo. Una distribuidora de bebidas, por ejemplo, no tiene motivo para comprar una máquina de embutidos.

2) Escribí 3 versiones bien distintas entre sí%s:
- Saludo corto, por ejemplo "%s". Sin nombre de persona.
- Que se note que saben a quién le escriben: nombrá algo concreto que hacen o venden%s.
- Decí qué traemos y qué hace en ese trabajo, con verbos simples (cierra, pela, corta, pica). Nada de adjetivos.
- Arrancá %s. Cerrá %s.
- Largo %s, en 2 o 3 párrafos cortos.
- Asunto: %s. De 2 a 5 palabras, solo la primera en mayúscula.
- A ellos de "ustedes"; nosotros en plural ("traemos", "somos"). Sin firma, links, listas ni signos de exclamación.
- PROHIBIDO: precios, stock, plazos, descuentos, garantías, ahorros, otros clientes, o cualquier dato que no figure arriba.
- PROHIBIDO sonar así: "ideal para", "les permite", "soluciones", "eficiencia", "optimizar", "reducir tiempos", "facilitar", "de forma rápida", "creemos que", "quedamos a disposición", "sin compromiso", "importador directo".%s

JSON: {"encaja": true/false, "motivo": "por qué sí o por qué no, una oración", "productos": [id de los que nombrás, el principal primero],
"versiones": [{"asunto": "...", "cuerpo": "párrafos separados por una línea en blanco"}, {...}, {...}],
"wa_texto": "mensaje corto que ELLOS nos mandarían por WhatsApp, en primera persona, con el nombre de su empresa y lo que les interesó"}""" % (
        muestras, lead["name"], lead.get("city") or lead.get("province") or "Argentina", analysis.get("rubro") or lead.get("types") or "", analysis.get("resumen") or "",
        web or "(no tienen web: no digas que la vieron)", n["nombre"], n["descripcion"],
        "\n".join("- id %s: %s. %s" % (p["id"], fichas[p["id"]]["nombre"], fichas[p["id"]]["linea"]) for p in products) or "- (contá en general qué traemos para su rubro)",
        ". Es el SEGUNDO mail: no contestaron el primero. Entre 20 y 40 palabras, sin reprochar ni insistir" if kind == "seguimiento" else "",
        v["saludo"].format(n=lead["name"]), "" if web else ", sin inventar", v["arranque"], v["cierre"], v["largo"], v["asunto"],
        "\n- No repitas estos asuntos: %s" % usados if usados else "")
    out = _json(system, user, temperature=0.8, max_tokens=2600, prefer="openai/gpt-oss-120b", esfuerzo="medium")
    ids = {str(p["id"]): p["id"] for p in products}
    ver = [{"subject": str(x.get("asunto") or "").strip().rstrip(".")[:90], "body": str(x.get("cuerpo") or "").strip()} for x in out.get("versiones") or [] if isinstance(x, dict)]
    return {"encaja": out.get("encaja") is not False, "motivo": str(out.get("motivo") or "").strip()[:200], "estilo_v": estilo_v,
            "versiones": [x for x in ver if x["subject"] and len(x["body"].split()) >= 12],
            "productos": [ids[str(i)] for i in out.get("productos") or [] if str(i) in ids],
            "wa_text": (str(out.get("wa_texto") or "").strip() or "Hola %s! Soy de %s, recibí su mail y quiero consultar." % (n["nombre"], lead["name"]))[:600]}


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
