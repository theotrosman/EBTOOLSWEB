"""Prolija los nombres que vienen de las publicaciones ("Peladora P/ Papas 10litros Electica").
Solo cambia cómo se ven en las páginas para buscadores: en el panel y en la base quedan igual."""
import re
import unicodedata

PALABRAS = {
    "electrica": "Eléctrica", "electricas": "Eléctricas", "electrico": "Eléctrico", "electica": "Eléctrica",
    "neumatica": "Neumática", "neumaticas": "Neumáticas", "neumatico": "Neumático", "neumaticos": "Neumáticos",
    "presion": "Presión", "valvula": "Válvula", "valvulas": "Válvulas", "rapido": "Rápido", "rapidos": "Rápidos",
    "automatico": "Automático", "trifasico": "Trifásico", "manometro": "Manómetro", "metalico": "Metálico",
    "plastico": "Plástico", "plastica": "Plástica", "succion": "Succión", "dosificacion": "Dosificación",
    "carniceria": "Carnicería", "gomeria": "Gomería", "matriceria": "Matricería", "citricos": "Cítricos",
    "camara": "Cámara", "pertiga": "Pértiga", "pertigas": "Pértigas", "recoleccion": "Recolección",
    "vias": "Vías", "deposito": "Depósito", "baston": "Bastón",
    "hvlp": "HVLP", "tpu": "TPU", "pvc": "PVC", "ebtools": "EBTOOLS", "inox": "Inoxidable",
    "incluid": "Incluido", "univers": "Universal", "flex": "Flexible", "enc": "Encastre", "p": "para", "c": "con",
}
ARREGLOS = [
    (r"^picadora carne", "Picadora de Carne"), (r"^peladora papa\b", "Peladora de Papas"), (r"^mezcladora carne", "Mezcladora de Carne"),
    (r"\bcasaforma\b", "Cassaforma"), (r"(\d)\.(\d)(?= mm)", r"\1,\2"), (r"\bnm enc\b", "Encastre"), (r"disco de 3$", "Disco de 3 pulgadas"),
]
CHICAS = {"de", "del", "para", "con", "y", "a", "o", "en", "la", "el", "los", "las", "por", "sin", "e"}


def lindo(nombre):
    n = re.sub(r"\s+", " ", str(nombre or "")).strip()
    n = re.sub(r"\b[Pp]/\s*", "para ", n)
    n = re.sub(r"\b[Cc]/\s*", "con ", n)
    n = re.sub(r"\bN\s*°?\s*(?=\d)", "N° ", n)
    n = re.sub(r"(\d)\s*(?:litros?|lts?)\b", r"\1 litros", n, flags=re.I)
    n = re.sub(r"(\d)\s*l\b", r"\1 litros", n, flags=re.I)
    n = re.sub(r"\b1 litros\b", "1 litro", n)
    n = re.sub(r"(?<=\d)\s*(mm|kg|cc|cm|hp)\b", lambda m: " " + {"hp": "HP"}.get(m[1].lower(), m[1].lower()), n, flags=re.I)
    n = re.sub(r"(?<=\d)\s*m(?:ts)?\b\.?", " m", n, flags=re.I)
    n = re.sub(r"\s*,\s*(?=[^\d\s])", ", ", n)
    n = re.sub(r"(?<=\s)-(?=\d)|(?<=[A-Za-z])-(?=\s)", lambda m: "- " if n[m.start() - 1] == " " else " -", n)
    for a, b in ARREGLOS:
        n = re.sub(a, b, n, flags=re.I)
    n = re.sub(r"(?<=[a-záéíóúñ])/(?=[a-záéíóúñ])", " / ", n)

    def palabra(m):
        w = m[0]
        b = w.lower()
        if b in PALABRAS and len(b) > 1:
            return PALABRAS[b]
        if m.start() and b in CHICAS and not re.match(r"-\d", n[m.end():]):
            return b
        if m.start() and w.islower() and len(w) > 3 and b not in ("litros", "litro"):
            return w[0].upper() + w[1:]
        return w
    n = re.sub(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]+", palabra, n)
    return re.sub(r"\s+", " ", n).strip(" ,.-–")


def tildes(texto):
    """Solo repone las tildes que faltan ("Sierras Electricas"); el resto queda como vino."""
    return re.sub(r"[A-Za-z]{5,}", lambda m: PALABRAS.get(m[0].lower(), m[0]) if m[0][0].isupper() else m[0], str(texto or ""))


def slug(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower().replace("°", " ").replace("ø", " "))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s)).strip("-")
