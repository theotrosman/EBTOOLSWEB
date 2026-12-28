"""Las fotos chicas de la portada (rubros, máquinas y guías), emparejadas: sin el blanco de los costados y todas del mismo tamaño a la vista.

FOTO dice qué foto del producto va en cada una ('id:número de foto'). Si se cambia una, correr `python3 scripts/cuadritos.py`
(hace falta Pillow) y después `python3 scripts/prerender.py`. La que no está acá sale con la foto del primer producto."""
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = "assets/cuadritos"
ANCHO, ALTO = 400, 300

FOTO = {
    # rubros
    "carnicerias": "84:0", "fabricas-de-chacinados": "64:0", "hamburgueserias": "95:0", "restaurantes-y-rotiserias": "82:0", "fiambrerias-y-almacenes": "87:0",
    "churrerias-y-panaderias": "68:0", "gomerias-y-talleres": "131:0", "chapa-y-pintura": "127:0", "vinedos-y-frutales": "16:0", "construccion-y-obra": "134:0",
    # máquinas y herramientas: la última parte de la dirección de cada página
    "churreras": "94:0", "cuchillas-y-discos-para-picadora": "188:0", "embutidoras": "10:0", "clipeadoras": "5:0", "pinzas-para-tripa": "6:0", "atadoras-de-embutidos": "11:0",
    "formadoras-de-hamburguesas": "69:0", "picadoras-de-carne": "13:0", "multiprocesadoras-industriales": "9:0", "peladoras-y-cortadoras-de-papas": "171:0", "mezcladoras-de-carne": "78:0",
    "cortadoras-de-fiambre": "12:0", "exprimidores-de-citricos": "59:1", "tiernizadores-de-carne": "90:0", "delantales-de-carnicero": "185:0",
    "kits-para-compresor": "121:0", "pistolas-para-sopletear": "115:0", "martillos-neumaticos": "24:0", "pistolas-para-pintar": "33:0", "engrasadoras": "116:0",
    "llaves-de-impacto-neumaticas": "21:0", "pistolas-arenadoras": "124:0", "amoladoras-neumaticas": "28:0",
    "mangueras-para-compresor": "113:0", "valvulas-para-compresor": "49:0", "presostatos-para-compresor": "105:0", "acoples-rapidos": "107:0", "reguladores-y-manometros": "44:0", "filtros-para-compresor": "130:0",
    "tijeras-de-podar": "15:3", "atadoras-de-vides-y-tomates": "16:1", "serruchos-y-pertigas": "18:0", "herramientas-para-injertar": "142:0", "tijeras-de-poda-en-altura": "144:3",
    "abrochadoras-manuales": "137:1", "revocadoras-neumaticas": "3:0", "abrochadoras-para-gaviones": "139:0", "abrochadoras-neumaticas": "4:0",
    # guías
    "que-picadora-de-carne-comprar": "67:0", "que-disco-de-picadora-usar": "189:0", "que-cortadora-de-fiambre-comprar": "172:0", "que-presostato-lleva-mi-compresor": "46:0",
    "revocadora-neumatica-que-compresor-necesita": "136:0", "pistola-de-pintar-gravedad-succion-o-hvlp": "129:0",
}


def ruta(clave):
    """La dirección del cuadrito, o None si esa no tiene."""
    r = f"{CARPETA}/{FOTO[clave].replace(':', '-')}.webp" if clave in FOTO else None
    return "/" + r if r and os.path.exists(os.path.join(RAIZ, r)) else None


def emparejar(im):
    """Fondo bien blanco, recortada al producto y a escala: lo compacto no queda gigante al lado de lo finito."""
    from PIL import Image, ImageChops, ImageDraw
    fondo = Image.new("RGBA", im.size, "white")
    fondo.alpha_composite(im.convert("RGBA"))
    im = fondo.convert("RGB")
    w, h = im.size
    for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)):
        p = im.getpixel((x, y))
        if p != (255, 255, 255) and min(p) > 224 and max(p) - min(p) < 12:
            ImageDraw.floodfill(im, (x, y), (255, 255, 255), thresh=14)
    caja = ImageChops.difference(im, Image.new("RGB", im.size, "white")).convert("L").point(lambda v: 255 if v > 20 else 0).getbbox()
    im = im.crop(caja)
    w, h = im.size
    k = min(ANCHO * .94 / w, ALTO * .94 / h, (.52 * ANCHO * ALTO / (w * h)) ** .5)
    im = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    o = Image.new("RGB", (ANCHO, ALTO), "white")
    o.paste(im, ((ANCHO - im.width) // 2, (ALTO - im.height) // 2))
    return o


def main():
    from PIL import Image
    with open(os.path.join(RAIZ, "fotos/indice.json"), encoding="utf-8") as f:
        indice = json.load(f)
    os.makedirs(os.path.join(RAIZ, CARPETA), exist_ok=True)
    van = set()
    for k in sorted(set(FOTO.values())):
        d = f"{CARPETA}/{k.replace(':', '-')}.webp"
        emparejar(Image.open(os.path.join(RAIZ, "fotos", indice[k + ":g"]["archivo"]))).save(os.path.join(RAIZ, d), quality=84, method=6)
        van.add(os.path.basename(d))
    for viejo in set(os.listdir(os.path.join(RAIZ, CARPETA))) - van:
        os.remove(os.path.join(RAIZ, CARPETA, viejo))
    print(f"{len(van)} cuadritos, {sum(os.path.getsize(os.path.join(RAIZ, CARPETA, v)) for v in van) // 1024} KB en total")


if __name__ == "__main__":
    main()
