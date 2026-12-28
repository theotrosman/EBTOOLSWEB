"""Ordena la descripción de un producto: texto, tabla de datos técnicos y listas.

No inventa ni cambia datos: solo reparte los renglones que ya están escritos en el panel.
  "Peso: 18 kg"                 -> fila de la tabla
  "Características principales:" -> título de lo que sigue
  "- Fácil de limpiar"          -> punto de una lista
"""
import difflib
import html
import re

VINETA = re.compile(r"^\s*(?:[-–—•●▪■◦*·►▶»✔✓✅☑]\ufe0f?)+\s*")
MEDIDA = r"(?:Alto|Altura|Ancho|Largo(?: máximo| mínimo| total| de la hoja)?|Profundidad|Espesor|Di[aá]metro(?: [a-záéíóú]+){0,4}|Medidas?)"
CLAVE = re.compile(r"^(" + MEDIDA + r"|Potencia|Peso(?: neto| bruto| aproximado)?|Velocidad(?: libre| de rotación| máxima)?|Consumo de aire|Entrada de aire|"
                   r"Presión(?: de trabajo| máxima| de aire)?|Capacidad|Voltaje|Tensión|Torque máximo|Manguera de aire)\s+(?=[\d½¼¾⅜])(.{1,60})$", re.I)
TITULOS = {"características", "características principales", "beneficios", "beneficios principales", "detalles", "medidas", "aplicaciones", "incluye", "usos",
           "usos recomendados", "ventajas", "especificaciones", "especificaciones técnicas", "información técnica", "datos técnicos", "contenido", "recomendado para"}
TECNICOS = re.compile(r"^(datos|información|especificaciones|características|detalles|medidas|acerca de)\b", re.I)
SIN_DATO = re.compile(r"^(incluye|ideal|usos|aplicaciones|importante|nota|atención|recordá|ventajas|perfecta|recomendad[oa]s? para|kit|contenido)\b", re.I)
# sin un número en el valor, solo entra a la tabla lo que de verdad es una ficha técnica ("Potente motor: rendimiento constante" no)
FICHA = re.compile(r"^(material|materiales|color|marca|modelo|tipo|sistema|mango|uso|encastre|entrada|salida|alimentaci[oó]n|voltaje|tensi[oó]n|motor|funcionamiento|accionamiento|"
                   r"embrague|terminales|rosca|conexi[oó]n|cuerpo|estructura|hoja|cuchillas?|disco|origen|terminaci[oó]n|acabado|regulaci[oó]n|transmisi[oó]n|dep[oó]sito|compatib\w+|tama[nñ]o|formato|presentaci[oó]n)\b", re.I)
GENERAL = re.compile(r"^(potencia|peso|voltaje|tensi[oó]n|velocidad|consumo)\b", re.I)  # siempre son de la máquina, estén donde estén
CON_ADJETIVO = re.compile(r"^(características|ventajas|beneficios|especificaciones|datos|aplicaciones|usos|detalles) (profesionales|técnic[ao]s|principales|generales|recomendad[ao]s|destacad[ao]s|clave)$", re.I)
UNIDAD = re.compile(r"(?<=\d)(?=(?:kg|cm|mm|bar|psi|hp|rpm|lts|litros)\b)", re.I)
e = lambda s: html.escape(s, quote=True)


def _plano(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


def _oracion(s):
    """GRITADO -> Normal. Respeta siglas y números en lo que no está todo en mayúsculas."""
    letras = re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", "", s)
    if len(letras) > 3 and sum(c.isupper() for c in letras) > (.8 if len(letras) > 24 else .99) * len(letras):
        s = s.lower()
        s = re.sub(r"[a-záéíóúñ]", lambda m: m[0].upper(), s, count=1)
        for w in ("EBTOOLS", "Argentina", "HVLP", "PSI", "HP"):
            s = re.sub(rf"\b{w}\b", w, s, flags=re.I)
    return s


def _clave(k):
    """Entrada de Aire -> Entrada de aire (sin tocar siglas)."""
    return k[0].upper() + " ".join(w if re.search(r"[A-ZÁÉÍÓÚ]{2}|°", w) else w.lower() for w in _oracion(k)[1:].split(" "))


def _titulo(t, vineta):
    """El título que abre una parte, o None."""
    sin = t.rstrip(":").strip()
    if t.endswith(":") and len(t) <= 75 and ". " not in t:
        return _oracion(sin)
    if CON_ADJETIVO.match(sin):
        return _clave(sin)
    if _plano(sin) in TITULOS or re.match(r"^¿[^?]{3,48}\?$", t):
        return _oracion(sin)
    letras = re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", "", t)
    if not vineta and 4 <= len(letras) and len(t) <= 48 and letras == letras.upper() and not re.search(r"\d|!", t):
        return _oracion(sin)
    return None


def _dato(t):
    """("Peso", "18 kg") o None."""
    m = re.match(r"^((?:[^:.;¡!¿?]|\.(?=\s?[a-z):])){2,42}):\s*(\S.{0,88})$", t)
    if m and len(m[1].split()) <= 7 and not SIN_DATO.match(m[1]) and (re.search(r"\d", m[2]) or (FICHA.match(m[1]) and len(m[2]) <= 64)):
        return _clave(m[1].strip()), m[2].strip().rstrip(".") if not re.search(r"\w\.\w*\.$", m[2]) else m[2].strip()
    m = CLAVE.match(t)
    return (_clave(m[1]), m[2].strip().rstrip(".")) if m else None


def _repite(t, nombre):
    """¿Ese primer renglón es el nombre otra vez? "Picadora N°32 – Profesional y resistente" también."""
    if not nombre or not set(re.findall(r"\d+", t)) <= set(re.findall(r"\d+", nombre)):
        return False
    corto = re.split(r"\s+[–—|]\s+", t)[0]
    if any(len(x) <= len(nombre) + 22 and difflib.SequenceMatcher(None, _plano(x), _plano(nombre)).ratio() > .72 for x in (t, corto)):
        return True
    suyas = set(_plano(nombre).split()); ps = [w for w in _plano(corto).replace(" lts", " litros").split() if w not in ("ebtools", "de", "y", "con", "para")]
    return len(t) <= 100 and len(ps) >= 3 and sum(w in suyas for w in ps) >= .85 * len(ps)


def _abre(t, sigue, pegado):
    """Un renglón corto y sin punto es el título de lo que viene si abajo hay una lista, o un párrafo pegado."""
    if len(t) > 60 or t[-1] in ".!?:;," or re.search(r"\d", t) or not sigue:
        return False
    return bool(len(t) <= 45 and VINETA.match(sigue) or pegado and len(sigue) > 95 and sigue[-1] in ".!")


def _trozos(r):
    """Un renglón con varias cosas pegadas, en partes: "¡No necesita mezclas! Presión de trabajo: 3 a 6 bar"."""
    ts = [x.strip().rstrip(".") for x in re.split(r"\.\s+(?=[A-ZÁÉÍÓÚ])", r)]
    if len(ts) > 1 and all(CLAVE.match(x) for x in ts):
        return ts
    m = re.match(r"^(.+?[.!])\s+([A-ZÁÉÍÓÚ][^:.!]{2,40}: .+)$", r)
    if m and _dato(re.split(r"\.\s+(?=[A-ZÁÉÍÓÚ])", m[2])[0]):
        return [m[1], *_trozos(m[2])]
    m = re.match(r"^([^:.]{2,42}: \d[^.]{0,20})\.\s+([A-ZÁÉÍÓÚ][^:]+)$", r)  # "Diámetro del alambre: 3 mm. Los clips son galvanizados"
    return [m[1], m[2]] if m and _dato(m[1]) else [r]


def partes(descr, nombre=""):
    """[{titulo, bloques: [("p", txt) | ("li", txt) | ("dato", (k, v))]}]"""
    secciones, hueco = [{"titulo": None, "b": []}], True
    crudos = [r.strip() for r in str(descr or "").replace("\r", "").replace("\u00a0", " ").replace("\t", " ").split("\n")]
    renglones = []
    for r in crudos:
        renglones += _trozos(r)
    primero = True
    saltar, antes = 0, False  # antes: si el renglón anterior tenía guion o punto
    for n, r in enumerate(renglones):
        t = VINETA.sub("", r).strip()
        if saltar and t:
            saltar -= 1
            continue
        if not t:
            hueco = hueco or not r
            continue
        vineta, s = bool(VINETA.match(r)), secciones[-1]
        if primero:
            primero = False
            if _repite(t, nombre):
                para = re.search(r"\s[–—|]\s+(ideal para .+)$", t, re.I)  # repite el nombre, que ya está arriba; lo que agrega queda
                if para:
                    s["b"].append(("p", _clave(para[1]) + "."))
                continue
        tit, dato = _titulo(t, vineta), _dato(t)
        sigue = next((x for x in renglones[n + 1:] if x), "")
        en_lista = s["titulo"] and s["b"] and s["b"][-1][0] == "li" and not antes  # punto de una lista sin guiones
        if not tit and not dato and not vineta and hueco and not en_lista and _abre(t, sigue, n + 1 < len(renglones) and bool(renglones[n + 1])):
            tit = _clave(t)
        # "Incluye 2 discos de acero:" y abajo "1 disco de 6 mm", "1 disco de 8 mm": es un punto solo, no otro título
        if t.endswith(":") and s["titulo"] and not dato:
            medidas, cuantos = [], int((re.search(r"\d+", t) or [0])[0])
            for x in renglones[n + 1:]:
                y = VINETA.sub("", x).strip()
                cabe = re.match(r"\d", y) and len(y) <= 48 or 0 < len(medidas) < cuantos and len(y) <= 20 and ":" not in y
                if y and not (cabe and y[-1] not in ".:!"):
                    break
                medidas += [y] if y else []
            if medidas and re.search(r"\d", t):
                s["b"].append(("li", f"{t} {', '.join(medidas)}"))
                saltar, hueco = len(medidas), False
                continue
        if tit and not dato:
            secciones.append({"titulo": tit, "b": []})
        elif dato:
            s["b"].append(("dato", dato))
        elif not vineta and antes and hueco and len(t) > 45 and t[-1] in ".!":
            s["b"].append(("p", t))  # lo que cierra después de una lista
        elif vineta or (s["titulo"] and len(t) <= 150 and not (hueco and len(t) > 95 and t.endswith("."))) or (len(t) <= 90 and t[-1] not in ".!?:"):
            s["b"].append(("li", _oracion(t[:-1] if t[-1] == "." and not re.search(r"\. |\.\.$|\b\w{1,5}\.$", t) else t)))
        else:
            s["b"].append(("p", _oracion(t)))
        hueco, antes = False, vineta
    # un renglón suelto entre párrafos no es una lista
    for s in secciones:
        if not s["titulo"] and sum(k == "li" for k, _ in s["b"]) == 1:
            s["b"] = [("p", v) if k == "li" else (k, v) for k, v in s["b"]]
        if len(s["b"]) == 1 and s["b"][0][0] == "li" and len(s["b"][0][1]) > 70:
            s["b"] = [("p", s["b"][0][1].rstrip(".") + ".")]
        # en una lista de renglones largos y cortos, los largos también son puntos
        puntos = [n for n, (k, _) in enumerate(s["b"]) if k == "li"]
        if s["titulo"] and puntos:
            s["b"] = [("li", v) if k == "p" and len(v) <= 190 and (n < puntos[-1] or re.match(r"^[^:.]{3,45}: ", v)) else (k, v) for n, (k, v) in enumerate(s["b"])]
    return [s for s in secciones if s["b"] or s["titulo"]]


def _valor(v):
    """"35cm" -> "35 cm" · "80x 40" -> "80 x 40"."""
    return re.sub(r"(?<=\d)\s*x\s*(?=\d)", " x ", UNIDAD.sub(" ", v))


def _tabla(filas):
    return '<table class="datos">' + "".join(f"<tr><th scope=\"row\">{e(k)}</th><td>{e(_valor(v))}</td></tr>" for k, v in filas) + "</table>"


def _punto(v):
    """"Mango reforzado: explicación larga" -> lo primero en negrita."""
    m = re.match(r"^([^:.¿?]{3,45}:)\s+(.{12,})$", v)
    return f"<li><b>{e(m[1])}</b> {e(m[2])}</li>" if m else f"<li>{e(v)}</li>"


def _bloques(bs):
    out, i = "", 0
    while i < len(bs):
        k, j = bs[i][0], i
        while j < len(bs) and bs[j][0] == k:
            j += 1
        vs = [v for _, v in bs[i:j]]
        out += _tabla(vs) if k == "dato" else "<ul>" + "".join(map(_punto, vs)) + "</ul>" if k == "li" else "".join(f"<p>{e(v)}</p>" for v in vs)
        i = j
    return out


def ficha(descr, nombre=""):
    """(intro, tabla, resto) en HTML. La tabla junta los datos técnicos, salvo que haya nombres repetidos (dos medidas de dos piezas)."""
    ss = partes(descr, nombre)
    for s in ss:  # "Incluye 5 discos: rallar: 3 mm" es una lista, no un dato de la máquina
        if s["titulo"] and not TECNICOS.match(s["titulo"]):
            s["b"] = [("li", f"{v[0]}: {v[1]}") if k == "dato" and not GENERAL.match(v[0]) else (k, v) for k, v in s["b"]]
    filas = [v for s in ss for k, v in s["b"] if k == "dato"]
    unicas = list(dict.fromkeys(filas))
    juntar = len(unicas) >= 2 and len({_plano(k) for k, _ in unicas}) == len(unicas)
    if juntar:
        for s in ss:
            s["b"] = [b for b in s["b"] if b[0] != "dato"]
    else:
        for s in ss:
            if sum(k == "dato" for k, _ in s["b"]) == 1:
                s["b"] = [("li", f"{v[0]}: {v[1]}") if k == "dato" else (k, v) for k, v in s["b"]]
    intro = resto = ""
    for n, s in enumerate(ss):
        if juntar and not s["b"]:
            continue  # los datos de esa parte ya están en la tabla
        h = (f"<h2>{e(s['titulo'])}</h2>" if s["titulo"] else "") + _bloques(s["b"])
        if n == 0 and not s["titulo"]:
            intro = h
        else:
            resto += h
    return intro, (_tabla(unicas) if juntar else ""), resto
