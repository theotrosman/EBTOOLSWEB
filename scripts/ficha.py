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
e = lambda s: html.escape(s, quote=True)


def _plano(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


def _oracion(s):
    """GRITADO -> Normal. Respeta siglas y números en lo que no está todo en mayúsculas."""
    letras = re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", "", s)
    if len(letras) > 3 and letras == letras.upper():
        s = s.lower()
        s = re.sub(r"[a-záéíóúñ]", lambda m: m[0].upper(), s, count=1)
        s = re.sub(r"\bebtools\b", "EBTOOLS", s, flags=re.I)
    return s


def _clave(k):
    """Entrada de Aire -> Entrada de aire (sin tocar siglas)."""
    return k[0].upper() + " ".join(w if re.search(r"[A-ZÁÉÍÓÚ]{2}|°", w) else w.lower() for w in _oracion(k)[1:].split(" "))


def _titulo(t, vineta):
    """El título que abre una parte, o None."""
    sin = t.rstrip(":").strip()
    if t.endswith(":") and len(t) <= 75 and ". " not in t:
        return _oracion(sin)
    if _plano(sin) in TITULOS or re.match(r"^¿[^?]{3,48}\?$", t):
        return _oracion(sin)
    letras = re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", "", t)
    if not vineta and 4 <= len(letras) and len(t) <= 48 and letras == letras.upper() and not re.search(r"\d|!", t):
        return _oracion(sin)
    return None


def _dato(t):
    """("Peso", "18 kg") o None."""
    m = re.match(r"^([^:.;¡!¿?]{2,42}):\s*(\S.{0,88})$", t)
    if m and len(m[1].split()) <= 6 and not SIN_DATO.match(m[1]) and (re.search(r"\d", m[2]) or (FICHA.match(m[1]) and len(m[2]) <= 64)):
        return _clave(m[1].strip()), m[2].strip().rstrip(".") if not re.search(r"\w\.\w*\.$", m[2]) else m[2].strip()
    m = CLAVE.match(t)
    return (_clave(m[1]), m[2].strip().rstrip(".")) if m else None


def partes(descr, nombre=""):
    """[{titulo, bloques: [("p", txt) | ("li", txt) | ("dato", (k, v))]}]"""
    secciones, hueco = [{"titulo": None, "b": []}], True
    crudos = [r.strip() for r in str(descr or "").replace("\r", "").replace("\u00a0", " ").replace("\t", " ").split("\n")]
    renglones = []
    for r in crudos:
        trozos = [x.strip().rstrip(".") for x in re.split(r"\.\s+(?=[A-ZÁÉÍÓÚ])", r)]
        renglones += trozos if len(trozos) > 1 and all(CLAVE.match(x) for x in trozos) else [r]
    primero = True
    for r in renglones:
        t = VINETA.sub("", r).strip()
        if not t:
            hueco = hueco or not r
            continue
        vineta, s = bool(VINETA.match(r)), secciones[-1]
        if primero:
            primero = False
            if nombre and set(re.findall(r"\d+", t)) <= set(re.findall(r"\d+", nombre)) and len(t) <= len(nombre) + 22 and difflib.SequenceMatcher(None, _plano(t), _plano(nombre)).ratio() > .72:
                continue  # repite el nombre, que ya está arriba
        tit, dato = _titulo(t, vineta), _dato(t)
        if tit and not dato:
            secciones.append({"titulo": tit, "b": []})
        elif dato:
            s["b"].append(("dato", dato))
        elif vineta or (s["titulo"] and len(t) <= 150 and not (hueco and len(t) > 95 and t.endswith("."))) or (len(t) <= 90 and t[-1] not in ".!?:"):
            s["b"].append(("li", t))
        else:
            s["b"].append(("p", t))
        hueco = False
    # un renglón suelto entre párrafos no es una lista
    for s in secciones:
        if not s["titulo"] and sum(k == "li" for k, _ in s["b"]) == 1:
            s["b"] = [("p", v) if k == "li" else (k, v) for k, v in s["b"]]
        # en una lista de renglones largos y cortos, los largos también son puntos
        puntos = [n for n, (k, _) in enumerate(s["b"]) if k == "li"]
        if s["titulo"] and puntos:
            s["b"] = [("li", v) if k == "p" and len(v) <= 190 and (n < puntos[-1] or re.match(r"^[^:.]{3,45}: ", v)) else (k, v) for n, (k, v) in enumerate(s["b"])]
    return [s for s in secciones if s["b"] or s["titulo"]]


def _tabla(filas):
    return '<table class="datos">' + "".join(f"<tr><th scope=\"row\">{e(k)}</th><td>{e(v)}</td></tr>" for k, v in filas) + "</table>"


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
