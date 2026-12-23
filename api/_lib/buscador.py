"""El buscador de la Agenda: mira el nombre, los datos y todo lo anotado. "compró embutidora" trae a los que compraron una embutidora.

Entiende algunas palabras (compró, respondió, WhatsApp, mail, llamada, interesado) y el resto lo busca en las notas. No usa IA.
"""
import re
import unicodedata

from . import registro, store

INTENCION = (
    (re.compile(r"^(compr(o|a|as|aron|ado|amos|aste|adores?)|vend(i|io|imos|ido)|ventas?)$"), ("compra",)),
    (re.compile(r"^(respond\w*|contest\w*|respuestas?)$"), ("respuesta",)),
    (re.compile(r"^(whats?apps?|wpp|wsp|wasap)$"), ("whatsapp",)),
    (re.compile(r"^(mails?|e-?mails?|correos?)$"), registro.GRUPOS["mails"]),
    (re.compile(r"^llam(adas?|e|amos)$"), ("llamada",)),
    (re.compile(r"^interes(ad[oa]s?|a|an)?$"), ("interesa",)),
)
VACIAS = set("el la los las un una unos unas de del que q a al y e o u en con por para se le les lo me nos te todos todas quien quienes cuales cliente clientes mando mande mandado me te nos mi mis tu tus su sus ya no si hay "
             "cuanto cuantos cuanta cuantas que cual como donde cuando porque son es fue fueron estan esta tengo tenes tiene tienen mostrame decime buscame dame lista empresa empresas contacto contactos tarjeta tarjetas "
             "hoy ayer alguien alguno alguna algun primero puedo hago hacer".split())


def _plano(t):
    return unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()


def _raiz(w):
    """Embutidoras, embutidora y embutidor se buscan igual."""
    w = re.sub(r"(es|as|os|s)$", "", w) if len(w) > 4 else w
    return re.sub(r"[aeo]$", "", w) if len(w) > 4 else w


def partir(q):
    """(tipos pedidos, raíces a encontrar)"""
    tipos, raices = [], []
    for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)?", _plano(q)):
        t = next((ts for rx, ts in INTENCION if rx.match(w)), None)
        if t:
            tipos.append(t)
        elif w not in VACIAS and (len(w) > 1 or w.isdigit()):
            raices.append(_raiz(w))
    return tipos, raices


def _tiene(texto, raiz):
    return re.search(r"(?<![a-z0-9])" + re.escape(raiz), texto) is not None


def _dicho(e):
    """Lo que vale la pena buscar de un renglón. De los mensajes nuestros, la nota: el texto completo es siempre parecido y traería a todos."""
    h, n = e["hecho"], e["nota"] or {}
    nuestro = h["tipo"] in ("mail", "seguimiento") or (h["tipo"] == "whatsapp" and str(n.get("texto") or "").startswith("Le mandaste el WhatsApp"))
    d = h.get("datos") or {}
    return " · ".join(str(x) for x in ([] if nuestro else [h.get("texto")]) + [n.get("texto"), h.get("asunto"), n.get("pide"), n.get("proximo"), ", ".join(d.get("productos") or [])] if x)


def _es(e, tipos):
    h, n = e["hecho"], e["nota"] or {}
    if tipos == ("interesa",):
        return n.get("interes") in ("alto", "medio") or (h.get("datos") or {}).get("resultado") == "interesa"
    return h["tipo"] in tipos


def buscar(q):
    """[(id de empresa, por qué apareció)] ordenado: primero lo que dijeron ellos o anotaste vos, después lo que mandó el bot."""
    q = (q or "").strip()
    tipos, raices = partir(q)
    filas, n = [], 0
    while n < 20:  # de a mil: es lo que entrega la base por consulta
        tanda = store.select("pr_leads", [("source", "neq", "Simulador")], order="id", desc=True, limit=1000, offset=n * 1000,
                             cols="id,name,city,province,types,email,phone,notes,agenda,tipo")
        filas += tanda
        n += 1
        if len(tanda) < 1000:
            break
    filas = [f for f in filas if f.get("agenda") or f.get("tipo") == "cliente"]
    por = {}
    for e in registro.vigentes(registro._todas()):
        if e["hecho"] and e["hecho"]["tipo"] not in ("abrio", "movida"):
            por.setdefault(e["hecho"]["lead_id"], []).append(e)
    plano_q, solo_num, out = _plano(q), re.sub(r"\D", "", q), []
    for f in filas:
        datos = _plano(" · ".join(str(f.get(k) or "") for k in ("name", "city", "province", "types", "email", "notes")))
        evs, mejor = por.get(f["id"]) or [], None
        if plano_q and plano_q in _plano(f["name"]):
            mejor = (0, None)
        elif len(solo_num) >= 6 and solo_num in re.sub(r"\D", "", f.get("phone") or ""):
            mejor = (0, None)
        elif not tipos and raices and all(_tiene(datos, r) for r in raices):
            en_nota = f.get("notes") and any(_tiene(_plano(f["notes"]), r) for r in raices)
            mejor = (1, {"tipo": "fija", "texto": f["notes"][:160]} if en_nota else None)
        if not mejor and (tipos or raices):
            for e in reversed(evs):  # el más nuevo primero
                dicho = _dicho(e)
                if all(_es(e, t) for t in tipos) and all(_tiene(_plano(dicho), r) or _tiene(datos, r) for r in raices) and (tipos or any(_tiene(_plano(dicho), r) for r in raices)):
                    rango = 1 if e["hecho"]["tipo"] == "compra" else 2 if e["hecho"]["quien"] != "bot" else 3
                    if not mejor or rango < mejor[0]:
                        texto = (e["nota"] or {}).get("texto") if e["hecho"]["quien"] == "bot" or not e["hecho"].get("texto") or e["hecho"]["tipo"] in ("compra", "whatsapp") else e["hecho"]["texto"]
                        mejor = (rango, {"tipo": e["hecho"]["tipo"], "at": e["hecho"]["at"], "texto": (texto or dicho)[:160]})
        if mejor:
            out.append((mejor[0], -(store.parse_iso(mejor[1]["at"]).timestamp() if mejor[1] and mejor[1].get("at") else 0), f["id"], mejor[1]))
    out.sort(key=lambda x: x[:3])
    return [(i, por_que) for _, _, i, por_que in out]
