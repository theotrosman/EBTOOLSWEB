"""Las partes visuales de cada ficha: "Cómo se usa" con dibujos 3D animados y videos reales, qué medida elegir y con qué va.

Los pasos salen de js/usos.js y js/guias.js (los mismos que ve el que escanea el QR): se cambian ahí, una sola vez.
Qué dibujo lleva cada paso, en scripts/animaciones.py."""
import html
import json
import os
import re

import animaciones as anim

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
e = lambda s: html.escape(str(s or ""), quote=True)
COLOR = {"naranja": "#f0862b", "amarillo": "#f5b71e", "crema": "#eedcc0"}  # el mismo de los bordes del video
TITULO = {"cuchilla-disco": "Cómo se cambian", "clips": "Cómo se cargan", "boquillas": "Cómo se ponen", "discos": "Cómo se ponen", "delantal": "Cómo se cuida", "cinta-injerto": "Cómo se pone", "pasta": "Cómo se aplica",
          "resorte": "Cómo se cambia", "repuesto": "Cómo se cambia", "acople": "Cómo se instala", "filtro": "Cómo se instala", "regulador": "Cómo se instala", "lubricador": "Cómo se instala", "presostato": "Cómo se instala", "valvula": "Cómo se instala"}


def _leer(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def _cadenas(s):
    return [x.replace("\\'", "'") for x in re.findall(r"'((?:[^'\\]|\\.)*)'", s)]


class Guias:
    """Lee los pasos de los dos archivos de la web, sin duplicarlos."""

    def __init__(self):
        u, g = _leer("js/usos.js"), _leer("js/guias.js")
        self.aire = _cadenas(re.search(r"const AIRE = \[(.*?)\];", u, re.S)[1])
        fijas = {n: _cadenas(re.search(rf"const {n} = (.*?);\n", u)[1])[0] for n in ("CORTAR_AIRE", "LAVAR_E")}
        bloque = re.search(r"const GUIAS = \{\n(.*?)\n  \};", u, re.S)[1]
        self.generales = {}
        for tipo, cuerpo in re.findall(r"^\s+'?([\w-]+)'?: \[(.*)\],?$", bloque, re.M):
            pasos = []
            for m in re.finditer(r"'((?:[^'\\]|\\.)*)'|(\.\.\.AIRE)|AIRE\[(\d)\]|(CORTAR_AIRE|LAVAR_E)", cuerpo):
                pasos += [m[1].replace("\\'", "'")] if m[1] is not None else self.aire if m[2] else [self.aire[int(m[3])]] if m[3] else [fijas[m[4]]]
            self.generales[tipo] = [p.split("|") for p in pasos]
        self.tipos = [(re.compile(a, re.I if i else 0), k) for a, i, k in re.findall(r"\[/((?:[^/\\]|\\.)+)/(i?), '([\w-]+)'\]", re.search(r"const TIPOS = \[(.*?)\]\];", u, re.S)[0])]
        self.lleva = {int(k): json.loads(v) for k, v in re.findall(r"(\d+): (\[[\d, ]+\])", re.search(r"const LLEVA = \{(.*?)\};", u, re.S)[1])}
        frases = json.loads("[" + re.search(r"const T = \[\n(.*?),?\n  \];", g, re.S)[1] + "]")
        propias = json.loads("[" + re.search(r"const G = \[\n(.*?),?\n  \];", g, re.S)[1] + "]")
        de = json.loads(re.sub(r"(\d+):", r'"\1":', "{" + re.search(r"const DE = \{(.*?)\};", g, re.S)[1] + "}"))
        self.propias = {int(i): ([frases[n].split("|") for n in propias[k][0]], propias[k][1]) for i, k in de.items()}

    def tipo(self, p):
        return next((k for r, k in self.tipos if r.search(p["name"])), "general")

    def de(self, p):
        """(pasos, datos): los propios de esa máquina o los generales de su tipo."""
        return self.propias.get(p["id"]) or (self.generales.get(self.tipo(p), self.generales["general"]), [])

    # ---------- con qué va ----------
    def es_insumo(self, p):
        return self.tipo(p) in ("clips", "cuchilla-disco", "boquillas", "discos", "repuesto", "resorte", "cinta-injerto", "pasta") or p["id"] in (158, 51)

    def con_que_va(self, p, prods):
        por = {q["id"]: q for q in prods}
        if self.tipo(p) == "cuchilla-disco":
            return "Picadoras que lo usan", [q for q in prods if q["name"].lower().startswith("picadora") and numero(q) == numero(p)]
        if q := [x for x in prods if p["id"] in self.lleva.get(x["id"], [])]:
            return "Va con", q
        if p["name"].lower().startswith("picadora"):
            return f"Cuchillas y discos para tu N° {numero(p)}", sorted((q for q in prods if self.tipo(q) == "cuchilla-disco" and numero(q) == numero(p)), key=medida)
        return "Repuestos y accesorios que le van", [por[i] for i in self.lleva.get(p["id"], []) if i in por]


GUIAS = None


def guias():
    global GUIAS
    GUIAS = GUIAS or Guias()
    return GUIAS


def numero(p):
    m = re.search(r"N° (\d+)", p["name"])
    return m[1] if m else ""


def medida(p):
    m = re.search(r"([\d,.]+) mm", p["name"])
    return float(m[1].replace(",", ".")) if m else 0


# ---------------------------------------------------------------- cómo se usa
def _heroe(p, tipo, prods):
    """El dibujo del producto trabajando. Uno nuevo toma el de otro de su mismo tipo."""
    return anim.heroe(p["id"]) or next((anim.heroe(q["id"]) for q in prods if p["id"] not in guias().propias and guias().tipo(q) == tipo and anim.heroe(q["id"])), None)


V = 3  # subirlo cuando se rehacen dibujos que ya estaban publicados: si no, el que ya entró sigue viendo los viejos


def _hay(rel):
    return os.path.exists(os.path.join(ROOT, rel.lstrip("/")))


def seccion(p, prods, foto_de, nombre):
    """La sección entera. foto_de(ruta) devuelve la copia propia de una foto del catálogo."""
    g = guias()
    tipo, (pasos, datos) = g.tipo(p), g.de(p)
    heroe = _heroe(p, tipo, prods)
    filas = []

    def fila(clase, titulo, detalle, media, dice=(), parte=""):
        t, src, tapa, mini, color = media
        dice = f' data-c="{e(json.dumps(dice, ensure_ascii=False, separators=(",", ":")))}"' if dice else ""
        filas.append(f'<li class="{clase}" data-t="{t}"{f" data-v={chr(34)}{src}{chr(34)}" if src else ""} data-p="{tapa}" data-f="{color}"{dice}{parte}><button type="button"><span class="pm"><img src="{mini}" alt="" loading="lazy" decoding="async" width="104" height="78"></span><b>{e(titulo)}</b></button>'
                     f'{f"<p>{e(detalle)}</p>" if detalle else ""}</li>')

    def dibujo(k):
        return ("3d", *(f"/assets/3d/{k}{fin}?v={V}" for fin in (".mp4", ".webp", "-mini.webp")), COLOR[anim.fondo(k)])

    if heroe and _hay(f"/assets/3d/{heroe}.mp4"):
        fila("pt", "Así trabaja", anim.TEXTO.get(heroe, ""), dibujo(heroe), anim.fases(heroe))
    for paso in pasos:
        ver, titulo, detalle = (paso + ["", ""])[:3]
        if ver.startswith("v:"):
            c = f"/assets/guias/{ver[2:]}"
            media = ("clip", c + ".mp4", c + ".jpg", c + ".jpg", COLOR["crema"])
        elif ver.startswith("f:"):
            f = foto_de(ver[2:])
            if not f:
                continue
            media = ("foto", "", f[0], f[1], COLOR["crema"])
        dice, parte = (), ""
        if ver[:2] not in ("v:", "f:"):
            k = anim.paso(ver, titulo, tipo, p["id"]) or heroe
            if not k or not _hay(f"/assets/3d/{k}.mp4"):
                continue
            media, dice = dibujo(k), anim.fases(k)
            r = k == heroe and anim.tramo(ver, titulo, heroe)
            if r:
                dice, parte = r[2], f' data-r="{r[0]},{r[1]}"'
        fila("p", titulo, detalle, media, dice, parte)
    if len(filas) < 2:
        return ""
    prim = re.search(r'data-t="(\w+)".*?data-p="([^"]+)" data-f="([^"]+)"', filas[0])
    chips = f'<ul class="usar-datos">{"".join(f"<li>{e(d)}</li>" for d in datos)}</ul>' if datos else ""
    return f"""  <section class="usar" id="como-se-usa" aria-labelledby="usar-t" style="--f:{prim[3]}">
    <div class="usar-in">
      <div class="usar-cab"><h2 id="usar-t">{TITULO.get(tipo, "Cómo se usa")}</h2>{chips}</div>
      <div class="escena"><div class="capa on {prim[1] if prim[1] != "3d" else "d3"}"><img src="{prim[2]}" alt="{e(nombre)}: {TITULO.get(tipo, "Cómo se usa").lower()}" loading="lazy" decoding="async" width="800" height="600"></div></div>
      <ol class="pasos">{"".join(filas)}</ol>
    </div>
  </section>
"""


# ---------------------------------------------------------------- qué medida elegir
FAMILIA = {  # tipo -> (cómo se lee la medida en el nombre, unidad, título)
    "cuchilla-disco": (r"([\d,]+) mm", "mm", "Qué medida elegir para tu N° {n}"),
    "picadora-manual": (r"N° (\d+)", "N°", "Qué número elegir"), "picadora-electrica": (r"N° (\d+)", "N°", "Qué número elegir"),
    "embutidora-manual": (r"(\d+) litros", "litros", "Qué capacidad elegir"), "embutidora-electrica": (r"(\d+) litros", "litros", "Qué capacidad elegir"), "churrera": (r"(\d+) litros", "litros", "Qué capacidad elegir"),
    "mezcladora-manual": (r"(\d+) litros", "litros", "Qué capacidad elegir"), "mezcladora-electrica": (r"(\d+) litros", "litros", "Qué capacidad elegir"),
    "fiambre": (r"(\d+) mm", "mm", "Qué cuchilla elegir"), "peladora-papas": (r"(\d+) kg", "kg", "Cuántos kilos por tanda"),
}


def familia(p, prods):
    """[(producto, número, unidad)] de los hermanos que se eligen por medida, de menor a mayor, y el título."""
    g = guias()
    tipo = g.tipo(p)
    if tipo not in FAMILIA:
        return [], ""
    patron, unidad, titulo = FAMILIA[tipo]
    val = lambda q: (m := re.search(patron, q["name"])) and float(m[1].replace(",", "."))
    fam = [(q, val(q), unidad) for q in prods if g.tipo(q) == tipo and val(q) and (tipo != "cuchilla-disco" or numero(q) == numero(p))]
    fam.sort(key=lambda x: (x[1], x[0]["id"]))
    return (fam, titulo.format(n=numero(p))) if val(p) and len({v for _, v, _ in fam}) > 1 else ([], "")


def elegir(p, prods, foto):
    fam, titulo = familia(p, prods)
    if not fam:
        return "", set()
    mayor = max(v for _, v, _ in fam)
    li = []
    for q, v, u in fam:
        texto = str(q.get("short") or "").strip()
        if u == "mm" and "Ideal" in texto:
            texto = texto[texto.index("Ideal"):]
        n = f"{v:g}".replace(".", ",")
        disco = f"/assets/3d/disco-{numero(q)}-{n.replace(',', '_')}.webp"
        src = disco if _hay(disco) else foto(q)
        esc = 1 if src == disco else round(.66 + .34 * (v / mayor) ** (.5 if u in ("litros", "kg") else 1), 3)
        cifra = f"<b>N° {n}</b>" if u == "N°" else f"<b>{n}<small> {u}</small></b>"
        dentro = f'<span class="tam-ph"><img src="{e(src)}" alt="" style="--e:{esc}" loading="lazy" decoding="async" width="260" height="220"></span>{cifra}<span class="tam-t">{e(texto)}</span>'
        li.append(f'<li class="este" aria-current="true">{dentro}<i>El que estás viendo</i></li>' if q["id"] == p["id"] else f'<li><a href="/producto/{q["id"]}">{dentro}</a></li>')
    return f"""  <section class="section">
    <h2>{titulo}</h2>
    <ul class="tam">{"".join(li)}</ul>
  </section>
""", {q["id"] for q, _, _ in fam}
