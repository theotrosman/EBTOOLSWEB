"""¿Ese teléfono es un celular? Lo dice la numeración oficial de ENACOM (numeracion.txt), no una suposición: por el número solo no se puede saber,
hay fijos que empiezan con 2, 3, 5 o 6 y celulares que empiezan con 4."""
import re
import urllib.parse
from functools import lru_cache
from pathlib import Path


def _abrir(t):
    """'31:012 60' es 310, 311, 312 y 60."""
    out = set()
    for x in t.split():
        base, dos, fin = x.partition(":")
        out |= {base + c for c in fin} if dos else {x}
    return out


@lru_cache(maxsize=1)
def _plan():
    filas = (Path(__file__).parent / "numeracion.txt").read_text(encoding="utf-8").splitlines()
    return {a: (_abrir(m), _abrir(f)) for a, m, f in (x.split("|") for x in filas if x[:1].isdigit())}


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
    w = _de_link(link)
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
