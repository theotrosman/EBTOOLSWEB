"""¿Ese teléfono es un celular? Lo dice la numeración oficial de ENACOM (numeracion.py), no una suposición: por el número solo no se puede saber,
hay fijos que empiezan con 2, 3, 5 o 6 y celulares que empiezan con 4."""
import re
import urllib.parse
from functools import lru_cache

from .numeracion import LISTADO


def _abrir(t):
    """'31:012 60' es 310, 311, 312 y 60."""
    out = set()
    for x in t.split():
        base, dos, fin = x.partition(":")
        out |= {base + c for c in fin} if dos else {x}
    return out


@lru_cache(maxsize=1)
def _plan():
    return {a: (_abrir(m), _abrir(f)) for a, m, f in (x.split("|") for x in LISTADO.split("\n") if x)}


def _tipo(area, resto):
    for tipo, comienzos in zip(("celular", "fijo"), _plan()[area]):
        if any(resto[:n] in comienzos for n in range(1, 7)):
            return tipo
    return ""


def _uno(tel):
    """(número nacional de 10 cifras, 'celular' | 'fijo' | '')"""
    d = re.sub(r"\D", "", tel or "").lstrip("0")
    d = (d[2:] if d.startswith("54") and len(d) > 11 else d).lstrip("0")
    marcado = len(d) == 11 and d[0] == "9"  # con el 9 adelante o el 15 en el medio, lo publicaron como celular
    d = d[1:].lstrip("0") if marcado else d
    if len(d) == 10 and d.startswith("15"):  # "15 5555-5555": ninguna característica empieza con 15 y solo el 11 tiene 8 cifras
        d, marcado = "11" + d[2:], True
    elif len(d) == 8 and not d.startswith("15"):
        d = "11" + d
    quizas = ("", "")
    for n in (4, 3, 2):  # 3584 y 358 existen las dos: vale la que tenga ese número asignado
        area, resto = d[:n], d[n:]
        if area not in _plan():
            continue
        quince = len(resto) == 12 - n and resto.startswith("15")
        resto = resto[2:] if quince else resto
        if n + len(resto) != 10:
            continue
        tipo = _tipo(area, resto)
        if tipo:
            return area + resto, tipo
        if (marcado or quince) and not quizas[0]:
            quizas = (area + resto, "celular")  # todavía no figura en el listado, pero ellos dicen que es celular
    return quizas


# Donde una web deja su WhatsApp: el link (también adentro de un botón o de un script) o el número al lado de la palabra
_LINK = re.compile(r"""(?:wa\.me/|whatsapp(?:\.com|:/)/send/?\?(?:[^"'<>\s]{0,200}&(?:amp;)?)?phone=)(?:%2B|\+)?(\d[\d().-]{7,20})""", re.I)
_BOTON = re.compile(r"""(?:data-(?:phone|telephone|number|whatsapp)|["']?(?:telephone|whatsapp_?number)["']?|&quot;telephone&quot;)\s{0,3}[=:]\s{0,3}(?:["']|&quot;)\+?(\d[\d ().-]{7,20})""", re.I)
_ESCRITO = re.compile(r"\b(?:whats?\s?app|wh?ats[aá]p|wsp|wpp|cel(?:ular(?:es)?)?|m[oó]vil)\b[^\d@]{0,25}(\+?\(?\d[\d ().-]{6,20}\d)", re.I)
_SUELTO = re.compile(r"(?<![\d.,$/-])(\+?\(?\d[\d ().-]{8,20}\d)(?![\d/-])")
_DE_OTRO = re.compile(r"(?:dise[ñn]o|desarrollo) (?:y \w+ )?web|(?:dise[ñn]ad[oa]|desarrollad[oa]|cread[oa]|hech[oa]|realizad[oa]) por|sitio (?:web )?por|(?:powered|developed|designed) by", re.I)


def en_pagina(page):
    """Los celulares que una web publica como suyos, primero el que más repite. Saltea el de quien le hizo la página."""
    n, page = {}, page or ""
    for rx, peso in ((_LINK, 100), (_BOTON, 1)):
        for m in rx.finditer(page):
            cerca = re.sub(r"<[^<>]*>", " ", page[max(0, m.start() - 200):m.end() + 160])
            w = whatsapp("", m.group(1)) if rx is _LINK else whatsapp(m.group(1))
            if w and not _DE_OTRO.search(re.sub(r"\s+", " ", cerca)):
                n[w] = n.get(w, 0) + peso
    return sorted(n, key=n.get, reverse=True)


def en_texto(text, sueltos=False):
    """Los celulares de un texto: los que dicen WhatsApp o celular y, con sueltos, cualquiera que la numeración diga que es celular."""
    text = text or ""
    xs = [m.group(1) for rx in ((_ESCRITO, _SUELTO) if sueltos else (_ESCRITO,)) for m in rx.finditer(text) if not _DE_OTRO.search(text[max(0, m.start() - 80):m.start()])]
    return list(dict.fromkeys(w for w in map(whatsapp, xs) if w))


def _de_link(link):
    """El número de un link de WhatsApp. Si lo publican ellos vale aunque sea un fijo: WhatsApp Business se puede poner en uno."""
    m = re.search(r"(?:wa\.me/|phone=)\s*\+?([\d\s().-]{8,24})", urllib.parse.unquote_plus(link or ""))
    d = re.sub(r"\D", "", m.group(1)) if m else ""
    if len(d) < 8:
        return ""
    n, tipo = _uno(d)
    if tipo == "celular":
        return "549" + n
    return d if len(d) > 10 and d[0] != "0" else "54" + n if n else ""


def whatsapp(tel, link=""):
    """El número listo para wa.me, o '' si es un fijo, está mal escrito o no se sabe. Si publican varios, el primero que sea celular."""
    w = _de_link("wa.me/" + link if re.fullmatch(r"\s*[\d+() .-]{8,40}", link or "") else link)  # a veces viene el número pelado
    if w:
        return w
    tel = str(tel or "")
    if re.match(r"\s*(\+|00)(?!\s*54)", tel):  # de otro país: tal cual
        d = re.sub(r"\D", "", tel).lstrip("0")
        return d if 10 <= len(d) <= 15 else ""
    for x in re.split(r"[/|;,]|\s[yo]\s", tel):
        n, tipo = _uno(x)
        if tipo == "celular":
            return "549" + n
    return ""
