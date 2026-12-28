"""Lo que se ve de cada página en Google: el título y el texto de abajo.

TITULOS va por id de producto: (nombre en el panel cuando se escribió, título). Usa las palabras con que se busca ("embutidora de
chorizo", "filtro de humedad") y el dato que hace elegir ese modelo. Si el nombre cambia en el panel, el título deja de valer y sale
el nombre nuevo, para no decir algo que ya no es. Google corta cerca de los 60 caracteres.
"""
import re

MARCA = " | EBTOOLS"
LARGO_TITULO, LARGO_TEXTO = 60, 156

# Por qué entrar acá y no en otro resultado. Todo esto está en la portada y en cada ficha: si cambia ahí, se cambia acá.
MOTIVOS = [
    "Importador directo: envío en 24 a 72 h, garantía y factura A o B.",
    "Envío en 24 a 72 h, con garantía y factura A o B.",
    "Envío a todo el país en 24 a 72 h.",
    "Envío en 24 a 72 h.",
]
# Lo que se gasta con el uso no lleva garantía legal: ahí no se promete.
SIN_GARANTIA = re.compile(r"^(?:clips?|cinta|pasta|kit de rollos)\b", re.I)
MOTIVOS_SIN_GARANTIA = [
    "Importador directo: envío en 24 a 72 h y factura A o B.",
    "Envío a todo el país en 24 a 72 h.",
]
COLA = re.compile(r"(?:\s*Importador directo,?)?\s*envíos a todo el país\.$", re.I)


def con_marca(titulo):
    """Google ya muestra "EBTOOLS" arriba del título: la marca va solo si no le saca lugar a lo que se busca."""
    t = titulo[:-len(MARCA)] if titulo.endswith(MARCA) else titulo
    return t + MARCA if len(t + MARCA) <= LARGO_TITULO else t


def con_motivos(texto, garantia=True, disponible=False):
    """El texto, entero, y atrás el motivo más completo que entre sin que Google lo corte.
    "Disponible" va escrito acá porque Google solo pone su cartelito verde si hay precio, y esta web no muestra precios."""
    t = COLA.sub("", texto.strip()).rstrip(" ,")
    t += "" if t.endswith((".", "…", "?")) else "."
    motivos = MOTIVOS if garantia else MOTIVOS_SIN_GARANTIA
    if disponible:
        motivos = ["Disponible. " + m for m in motivos] + motivos
    return next((f"{t} {m}" for m in motivos if len(t) + 1 + len(m) <= LARGO_TEXTO), t)


def texto(pid, nombre, corto):
    """El texto corto del panel. Las cuchillas dicen lo mismo para cada picadora: ahí va adelante para cuál es."""
    if pid in TEXTOS and de_producto(pid, nombre):
        return TEXTOS[pid]
    m = re.match(r"Cuchilla y Disco .*Picadora (N° \d+)", nombre)
    return f"Para picadora {m[1]}. {corto}" if m else corto


def de_producto(pid, nombre):
    """El título escrito a mano, si el producto se sigue llamando igual."""
    visto, titulo = TITULOS.get(pid, ("", ""))
    return titulo if visto == nombre else ""


# categoría -> (título, texto). {n} es la cantidad de productos.
CATEGORIAS = {
    "gastronomia": ("Máquinas para gastronomía, carnicería y chacinados", "Picadoras, embutidoras, cortadoras de fiambre, peladoras de papas y churreras: {n} productos."),
    "neumaticas": ("Herramientas neumáticas para taller, gomería y obra", "Llaves de impacto, amoladoras, lijadoras, pistolas de pintar y arenadoras: {n} productos."),
    "construccion": ("Revocadoras y abrochadoras para la construcción", "Revocadoras para pared y techo, y abrochadoras para paneles, cercos, jaulas y gaviones."),
    "agro": ("Herramientas de poda, injerto y atado de plantas", "Tijeras de podar, serruchos, pértigas, injertadoras y atadoras de tomates y vides."),
    "repuestos-de-compresor": ("Repuestos para compresor de aire: presostatos y válvulas", "Presostatos de 220 y 380 V, válvulas, filtros, reguladores, acoples y mangueras."),
    "clips": ("Clips para clipeadoras, abrochadoras y atadoras", "Clips para embutidos, bolsas, redes, paneles, jaulas y plantas, por caja."),
}

# Los que en el panel tienen el mismo texto que otro producto
TEXTOS = {
    3: "Para revoques finos y gruesos, en paredes internas, externas y medianeras",
    134: "Reforzada y de acero inoxidable, para revoques finos y gruesos, internos y externos",
}

TITULOS = {
    1: ("Pinza Abrochadora para Paneles Diedra, Cassaforma y Concrehouse", "Pinza abrochadora para paneles de telgopor + 1.000 clips"),
    2: ("Pinza Abrochadora para Gaviones", "Pinza abrochadora para gaviones, cargador de 50 clips"),
    3: ("Revocadora Neumática de Pared", "Revocadora neumática de pared, revoque fino y grueso"),
    4: ("Abrochadora Neumática para Paneles Cassaforma y Concrehouse", "Abrochadora neumática para paneles, concertinas y jaulas"),
    5: ("Clipeadora Manual para Embutidos", "Clipeadora manual para embutidos de 50 a 120 mm"),
    6: ("Pinza Abrochadora para Tripa", "Pinza para tripa de salamín y chorizo + 1.000 clips"),
    7: ("Cortadora de Papas Bastón", "Cortadora de papas bastón de 8, 10 y 14 mm"),
    8: ("Embutidora Manual Horizontal 3 litros", "Embutidora manual horizontal 3 litros con 8 tubos"),
    9: ("Multiprocesadora Industrial 5 Discos", "Multiprocesadora industrial de 550 W con 5 discos"),
    10: ("Embutidora Manual 3 litros para Salchicha, Morcilla y Chorizo", "Embutidora de chorizo manual 3 litros con 4 boquillas"),
    11: ("Atadora de Embutidos Manual", "Atadora de embutidos manual de mesa, hasta 52 mm"),
    12: ("Cortadora de Fiambre Eléctrica 300 mm", "Cortadora de fiambre eléctrica 300 mm con afilador"),
    13: ("Picadora de Carne Eléctrica N° 32 con Discos de 6 y 8 mm", "Picadora de carne eléctrica N° 32 con discos de 6 y 8 mm"),
    14: ("Clipeadora para Bolsas y Redes", "Clipeadora manual para bolsas y redes + 2.000 clips"),
    15: ("Tijera de Poda Bypass con Filo de Titanio y Traba de Seguridad", "Tijera de podar bypass con filo de titanio y traba"),
    16: ("Atadora de Vides, Tomates y Hortalizas", "Atadora de tomates, vides y hortalizas con cinta"),
    17: ("Tijera Injertadora con Estuche y 3 Cuchillas de Corte", "Tijera injertadora U, V y Omega con estuche"),
    18: ("Serrucho de Poda Curvo para Altura", "Serrucho de poda curvo para altura, pértiga de 25 mm"),
    19: ("Pértiga de Acero 2.4 m", "Pértiga extensible de acero 2,4 m para poda y pintura"),
    20: ("Tijera de Poda y Recolección en Altura Extensible 1.6 m", "Tijera de poda en altura extensible hasta 1,68 m"),
    21: ("Llave de Impacto Neumática Bajo Torque 1/2 con 10 Tubos", "Llave de impacto neumática 1/2 con 10 tubos y maletín"),
    23: ("Kit 5 Piezas con Pistola de Pintar por Gravedad e Inflador", "Kit para compresor: pistola de pintar por gravedad y más"),
    24: ("Martillo Demoledor Neumático con Cinceles 190 mm", "Martillo neumático demoledor con 4 cinceles de 190 mm"),
    25: ("Amoladora Recta Neumática EBTOOLS 1/4 para Matricería", "Amoladora recta neumática 1/4 para matricería"),
    26: ("Remachadora Pop Neumática", "Remachadora pop neumática, hasta 800 remaches por hora"),
    27: ("Pistola de Sopletear Pico Corto", "Pistola de sopletear para compresor, pico corto"),
    28: ("Amoladora Cortadora Neumática para Disco de 3 Pulgadas", "Amoladora cortadora neumática de 3\", 20.000 rpm"),
    29: ("Llave de Impacto Neumática para Camión con Tubos", "Llave o pistola de impacto para camión, 2.200 Nm"),
    30: ("Lijadora Roto Orbital Neumática 150 mm con Manguera y Bolsa", "Lijadora roto orbital neumática 150 mm con manguera"),
    31: ("Pistola para Arenar Neumática con Manguera", "Pistola arenadora neumática con manguera de 95 cm"),
    32: ("Pistola de Pintar por Succión 1 litro, Boquilla 2,0 mm", "Pistola de pintar por succión 1 litro, pico 2,0 mm"),
    33: ("Pistola de Pintar por Gravedad con Acople Rápido", "Pistola de pintar por gravedad 600 cc con acople rápido"),
    34: ("Pistola con Tolva para Látex y Revestimiento Texturado 5 litros", "Pistola con tolva de 5 litros para látex y texturado"),
    35: ("Filtro para Compresor con Regulador y Manómetro 1/2", "Filtro regulador para compresor 1/2 con manómetro"),
    36: ("Manómetro Medidor de Presión para Neumáticos", "Manómetro para neumáticos de 0 a 90 PSI"),
    37: ("Filtro de Aire Trampa de Agua 1/4 para Compresor", "Filtro de humedad para compresor 1/4, trampa de agua"),
    38: ("Mini Lubricador para Línea de Aire", "Mini lubricador para línea de aire 1/4"),
    39: ("Kit Acople Rápido 1/4", "Kit de acoples rápidos 1/4 para compresor, 5 piezas"),
    40: ("Pico Dual para Inflar Cámaras y Cubiertas 15 cm", "Pico dual para inflar cámaras y cubiertas, 15 cm"),
    41: ("Presostato Automático 380 Volts Trifásico EBTOOLS - 3 a 10 HP", "Presostato trifásico 380 V, 4 vías, de 3 a 10 HP"),
    42: ("Regulador de Caudal de Aire 1/4 con Manómetro", "Regulador de aire 1/4 con manómetro, 0 a 140 PSI"),
    43: ("Válvula Antirretorno de Bronce Chica para Compresor", "Válvula antirretorno para compresor de 25 a 100 litros"),
    44: ("Regulador de Presión para Compresor con Manómetro", "Regulador de presión para compresor 1/4 con manómetro"),
    45: ("Manómetro de Repuesto para Compresor", "Manómetro para compresor 1/4, 50 mm, 140 PSI"),
    46: ("Presostato Automático EBTOOLS 4 Vías - 220 Volts", "Presostato 220 V para compresor, 4 vías, 175 PSI"),
    47: ("Base de Presostato con Regulador para Compresor", "Base de presostato con regulador y doble salida 1/4"),
    48: ("Válvula de Seguridad Calibrada 1/4 para Compresor", "Válvula de seguridad calibrada 1/4 para compresor"),
    49: ("Válvula de Salida de Aire 1/4 para Compresor", "Canilla de salida 1/4 para compresor, llave esférica"),
    50: ("Manguera 5 m para Compresor con Acople Rápido", "Manguera para compresor 5 m con acople rápido"),
    51: ("Manguera para Revocadoras Neumáticas, Terminales 1/2, PVC", "Manguera para revocadora de 10 o 15 m, terminales 1/2"),
    52: ("Pistola para Inflar con Manómetro y Acople", "Pistola para inflar neumáticos con manómetro y acople"),
    53: ("Manómetro Medidor de Presión para Neumáticos con Manguera", "Manómetro para neumáticos con manguera, 0 a 60 PSI"),
    54: ("Clipeadora Doble Manual", "Clipeadora doble manual para embutidos y bolsas"),
    55: ("Clipeadora Neumática con Mesa de Acero Inoxidable", "Clipeadora neumática con pedal y mesa de acero"),
    56: ("Clipeadora Eléctrica para Cerrado de Bolsas y Redes", "Clipeadora eléctrica para bolsas y redes + 2.000 clips"),
    57: ("Clips C506 para Clipeadora de Embutidos x 4400 u", "Clips C506 para clipeadora de embutidos x 4.400"),
    58: ("Clips C508 para Clipeadora de Embutidos x 4000 u", "Clips C508 para clipeadora de embutidos x 4.000"),
    60: ("Embutidora Manual 5 litros para Salchicha, Morcilla y Chorizo", "Embutidora de chorizo manual 5 litros, acero inoxidable"),
    61: ("Clips para Abrochadora de Tripa de Salamín", "Clips A-16 para abrochadora de tripa de salamín"),
    62: ("Exprimidor Manual de Limas y Limones Metálico Esmaltado", "Exprimidor manual de limas y limones, metálico"),
    63: ("Embutidora Manual 10 litros para Salchicha, Morcilla y Chorizo", "Embutidora de chorizo manual 10 litros, acero inoxidable"),
    64: ("Embutidora Manual 15 litros para Salchicha, Morcilla y Chorizo", "Embutidora de chorizo manual 15 litros, acero inoxidable"),
    66: ("Picadora de Carne N° 12 Manual de Mesa", "Picadora de carne manual N° 12 de mesa"),
    67: ("Picadora de Carne N° 22 Manual", "Picadora de carne manual N° 22 con disco de 5 mm"),
    70: ("Embutidora Manual 7 litros para Salchicha, Morcilla y Chorizo", "Embutidora de chorizo manual 7 litros, acero inoxidable"),
    71: ("Multiprocesadora Industrial 7 Discos", "Multiprocesadora industrial de 550 W con 7 discos"),
    72: ("Cuchilla y Disco Autoafilable para Picadora N° 32 - 8 mm", "Disco de 8 mm y cuchilla para picadora de carne N° 32"),
    73: ("Churrera Vertical 5 litros con 4 Boquillas", "Churrera 5 litros con 4 boquillas, una para rellenos"),
    74: ("Cuchilla y Disco Autoafilable para Picadora N° 32 - 6 mm", "Disco de 6 mm y cuchilla para picadora de carne N° 32"),
    75: ("Cuchilla y Disco Autoafilable para Picadora N° 32 - 10 mm", "Disco de 10 mm y cuchilla para picadora de carne N° 32"),
    76: ("4 Boquillas para Embutidora", "Boquillas para embutidora, juego de 4 intercambiables"),
    77: ("Embutidora Eléctrica 15 litros de Acero Inoxidable", "Embutidora eléctrica 15 litros con pedal, acero inoxidable"),
    78: ("Mezcladora de Carne Manual 40 litros", "Mezcladora de carne manual 40 litros, acero inoxidable"),
    79: ("Picadora de Carne N° 32 Manual", "Picadora de carne manual N° 32 con disco de 5 mm"),
    80: ("Churrera Vertical 3 litros con 4 Boquillas", "Churrera 3 litros con 4 boquillas, una para rellenos"),
    81: ("Cortadora de Papas Bastón y Cuña, 4 Cortes", "Cortadora de papas bastón y cuña con 4 cortes"),
    82: ("Peladora de Papas Industrial 10 kg", "Peladora de papas industrial 10 kg, lista en 3 minutos"),
    83: ("Peladora de Papas Industrial 15 kg", "Peladora de papas industrial 15 kg, lista en 3 minutos"),
    84: ("Picadora de Carne Eléctrica N° 32 con Discos de 6 y 8 mm, 3 HP", "Picadora de carne eléctrica N° 32 de 3 HP con 2 discos"),
    85: ("Mezcladora de Carne Manual 30 litros, 4 Paletas", "Mezcladora de carne manual 30 litros con 4 paletas"),
    86: ("Mezcladora de Carne Manual 20 litros, 4 Paletas", "Mezcladora de carne manual 20 litros con 4 paletas"),
    87: ("Cortadora de Fiambre Eléctrica 250 mm", "Cortadora de fiambre eléctrica 250 mm con afilador"),
    88: ("Mezcladora de Carne 60 litros Eléctrica y Manual", "Mezcladora de carne eléctrica 60 litros, 550 W"),
    89: ("Churrera Vertical 10 litros con 4 Boquillas", "Churrera 10 litros con 4 boquillas, una para rellenos"),
    90: ("Tiernizador de Carne Eléctrico", "Tiernizador de carne eléctrico para milanesas, 450 W"),
    91: ("Mezcladora de Carne 30 litros Eléctrica y Manual", "Mezcladora de carne eléctrica 30 litros, 550 W"),
    92: ("Mezcladora de Carne 40 litros Eléctrica y Manual", "Mezcladora de carne eléctrica 40 litros, 550 W"),
    93: ("Rallador de Queso, Chocolate y Pan", "Rallador eléctrico de queso, pan y chocolate, 550 W"),
    94: ("Churrera Vertical 15 litros", "Churrera manual 15 litros de acero inoxidable"),
    96: ("Mezcladora de Carne 50 litros Eléctrica y Manual", "Mezcladora de carne eléctrica 50 litros, 550 W"),
    97: ("Manija de Repuesto para Embutidora de 3, 5, 10 y 15 litros", "Manija de repuesto para embutidora de 3, 5, 10 y 15 litros"),
    98: ("Juego de Discos para Cubetear con Multiprocesadora", "Discos para cubetear 10 x 10 mm con multiprocesadora"),
    99: ("Cuchilla y Disco Autoafilable para Picadora N° 32 - 12 mm", "Disco de 12 mm y cuchilla para picadora de carne N° 32"),
    100: ("Embutidora Eléctrica 10 litros de Acero Inoxidable", "Embutidora eléctrica 10 litros con pedal, acero inoxidable"),
    101: ("Embutidora Eléctrica 25 litros de Acero Inoxidable", "Embutidora eléctrica 25 litros con pedal, acero inoxidable"),
    102: ("Tiernizador de Carne Manual de Acero Inoxidable", "Tiernizador de carne manual para milanesas y bifes"),
    103: ("Atadora de Embutidos Eléctrica", "Atadora de embutidos eléctrica con pedal y 3 hilos"),
    104: ("Exprimidor de Cítricos Manual Reforzado con Reductor de Fuerza", "Exprimidor de cítricos reforzado con reductor de fuerza"),
    105: ("Presostato Automático EBTOOLS 1 Vía - 220 Volts", "Presostato 220 V para compresor de hasta 3 HP, 1 vía"),
    106: ("Válvula Antirretorno para Compresor de 100 litros 3 HP", "Válvula antirretorno para compresor de hasta 150 litros"),
    107: ("Acople Rápido 1/4 Bifurcador Triple de 1 a 3 Acoples", "Acople rápido triple 1/4: una salida de aire para 3"),
    108: ("Acople Rápido 1/4 para Compresor", "Acople rápido hembra 1/4 para compresor"),
    109: ("Manguera de Repuesto para Inflador con Pico con Traba", "Manguera de repuesto para inflador, pico con traba"),
    110: ("Manguera Espiralada 15 m para Compresor con Acople Rápido 1/4", "Manguera espiralada para compresor 15 m, acoples rápidos"),
    111: ("Manguera Espiralada 15 m para Compresor, Acople Hembra 1/4", "Manguera espiralada para compresor 15 m, acoples hembra"),
    112: ("Manguera Espiralada 7,5 m para Compresor con Acople Rápido 1/4", "Manguera espiralada para compresor 7,5 m con acoples"),
    113: ("Manguera Espiralada 5 m para Compresor, Acople Hembra", "Manguera espiralada para compresor 5 m, acoples hembra"),
    114: ("Manguera Espiralada 15 m para Compresor, Rosca Macho 1/4", "Manguera espiralada para compresor 15 m, roscas macho"),
    115: ("Pistola para Sopletear con Depósito y Acople Rápido", "Pistola para limpiar motores con depósito de 750 cc"),
    116: ("Engrasadora Neumática 400 cc", "Engrasadora neumática 400 cc, alta y baja presión"),
    117: ("Resorte de Repuesto para Martillo Demoledor Neumático", "Resorte de repuesto para martillo neumático, 27 x 34 mm"),
    118: ("Pistola de Pintar por Succión 750 cc", "Pistola de pintar por succión 750 cc, pico 1,5 mm"),
    120: ("Engrasadora Manual 400 cc Profesional con Manguera Flexible", "Engrasadora manual 400 cc con manguera y dos picos"),
    121: ("Kit 5 Piezas con Pistola de Pintar por Succión e Inflador", "Kit para compresor: pistola de pintar por succión y más"),
    122: ("Martillo Demoledor Neumático con Cinceles 150 mm", "Martillo neumático demoledor con 4 cinceles de 150 mm"),
    123: ("Pistola para Arenar Neumática con Manguera y 3 Boquillas", "Pistola arenadora con manguera de 1,80 m y 3 boquillas"),
    124: ("Pistola Arenadora Neumática por Gravedad, Depósito Plástico", "Pistola arenadora neumática con depósito de 600 cc"),
    126: ("Pistola de Pintar por Gravedad para Retoques 200 cc", "Pistola de pintar para retoques 200 cc, pico 0,8 mm"),
    127: ("Pistola de Pintar HVLP por Gravedad con Acople Rápido", "Pistola de pintar HVLP 600 cc, pico 1,4 mm, con acople"),
    128: ("Pistola para Sopletear con Pico Corto, Largo y Acople Rápido", "Pistola de sopletear con 2 picos, de 10 a 90 PSI"),
    129: ("Pistola de Pintar por Gravedad, Tanque Metálico 400 cc", "Pistola de pintar por gravedad 400 cc, tanque metálico"),
    130: ("Filtro para Compresor con Regulador y Manómetro 1/4", "Filtro, regulador y lubricador para compresor 1/4"),
    131: ("Llave de Impacto Neumática para Gomería, Encastre 1/2", "Llave de impacto para gomería 1/2, 680 Nm"),
    132: ("Cizalla Cortachapa Neumática con Acople Rápido", "Cizalla cortachapa neumática, chapa de hasta 1,2 mm"),
    133: ("Pistola de Pintar HVLP por Gravedad, Tanque Plástico", "Pistola de pintar HVLP de aluminio con tanque de 600 cc"),
    134: ("Revocadora Neumática de Pared Reforzada de Acero Inoxidable", "Revocadora neumática de pared reforzada, 2 en 1"),
    135: ("Revocadora Neumática para Techos Reforzada", "Revocadora neumática para techos, reforzada, 4 salidas"),
    137: ("Pinza Abrochadora para Cercos y Alambrados con 2.500 Clips", "Pinza para alambrados, cercos y jaulas + 2.500 clips"),
    139: ("Abrochadora Neumática para Armado de Gaviones", "Abrochadora neumática para gaviones, cargador de 50 clips"),
    140: ("Abrochadora Neumática para Jaulas y Colchones", "Abrochadora neumática para jaulas, colchones y asientos"),
    141: ("Cinta Plástica Especial para Injertos", "Cinta para injertos, 3 rollos de 100 metros"),
    142: ("Tijera para Injertos con 3 Cuchillas Tipo U, V y Omega", "Tijera para injertar con 3 cuchillas: U, V y Omega"),
    143: ("Clips para Atadora, Caja de 10.000 u", "Clips para atadora de tomates y vides x 10.000"),
    144: ("Tijera de Poda y Recolección en Altura Extensible 3 m", "Tijera de poda en altura extensible hasta 3,10 m"),
    145: ("Pasta Cicatrizante Mastique para Injertos", "Pasta cicatrizante para poda e injertos, 180 g"),
    146: ("Navaja Doble para Injertar", "Navaja doble para injertar, acero inoxidable"),
    147: ("Tijera Extensible para Cercos Bypass", "Tijera para cercos extensible hasta 1,15 m"),
    148: ("Tijera Extensible 1 m, Corte 60 mm", "Tijerón de podar extensible 1 m, ramas de hasta 60 mm"),
    149: ("Tijera Extensible 1 m, 6 Posiciones, Corte 50 mm", "Tijerón de podar extensible 1 m, ramas de hasta 50 mm"),
    150: ("Tijera Extensible Yunque 1 m, 6 Posiciones, Corte 45 mm", "Tijerón de podar extensible 1 m, ramas de hasta 45 mm"),
    151: ("Navaja Injertadora Acero Inoxidable", "Navaja para injertar plegable de acero inoxidable"),
    154: ("Clips para Abrochadora de Paneles y Jaulas x 1.000 u", "Clips para abrochadora de paneles y jaulas x 1.000"),
    155: ("Clips para Engrampadora A-20 para Jaulas y Concertinas", "Clips A-20 para jaulas y concertinas x 1.000"),
    158: ("Kit de Rollos y Clips para Atadora de Vides y Hortalizas", "Cinta y clips para atadora de vides y hortalizas"),
    159: ("Clips para Abrochadoras Neumáticas", "Clips HR23 para abrochadora neumática x 10.000"),
    160: ("Clips Tipo C para Abrochadora de Cercos y Alambrados", "Clips tipo C para cercos y alambrados x 2.500"),
    161: ("Clips para Clipeadora de Bolsas y Redes", "Clips para clipeadora de bolsas y redes x 2.000"),
    162: ("Navaja para Injertar Punta Curva", "Navaja para injertar de punta curva, acero inoxidable"),
    163: ("Navaja para Injertar Doble Punta", "Navaja para injertar doble punta con descortezador"),
    164: ("Picadora de Carne Eléctrica N° 12 con Discos de 6 y 8 mm", "Picadora de carne eléctrica N° 12 de 1100 W con 2 discos"),
    165: ("Picadora de Carne Eléctrica N° 22 con Discos de 6 y 8 mm", "Picadora de carne eléctrica N° 22 de 1500 W con 2 discos"),
    166: ("Peladora de Papas Industrial 20 kg con Motor Directo", "Peladora de papas industrial 20 kg con motor directo"),
    167: ("Peladora de Papas Industrial 15 kg con Motor Directo", "Peladora de papas industrial 15 kg con motor directo"),
    168: ("Peladora de Papas Industrial 5 kg", "Peladora de papas industrial 5 kg, de bajo consumo de agua"),
    169: ("Peladora de Papas Industrial 10 kg con Interior de Acero Inoxidable", "Peladora de papas 10 kg con interior de acero inoxidable"),
    170: ("Peladora de Papas Industrial 20 kg", "Peladora de papas industrial 20 kg, bajo consumo de agua"),
    171: ("Peladora de Papas Industrial 15 kg con Interior de Acero Inoxidable", "Peladora de papas 15 kg con interior de acero inoxidable"),
    172: ("Cortadora de Fiambre Eléctrica 220 mm", "Cortadora de fiambre eléctrica 220 mm con afilador"),
    173: ("Cuchilla y Disco Autoafilable para Picadora N° 42 - 12 mm", "Disco de 12 mm y cuchilla para picadora de carne N° 42"),
    174: ("Cuchilla y Disco Autoafilable para Picadora N° 42 - 10 mm", "Disco de 10 mm y cuchilla para picadora de carne N° 42"),
    175: ("Cuchilla y Disco Autoafilable para Picadora N° 42 - 8 mm", "Disco de 8 mm y cuchilla para picadora de carne N° 42"),
    176: ("Cuchilla y Disco Autoafilable para Picadora N° 42 - 6 mm", "Disco de 6 mm y cuchilla para picadora de carne N° 42"),
    177: ("Cuchilla y Disco Autoafilable para Picadora N° 42 - 4,5 mm", "Disco de 4,5 mm y cuchilla para picadora de carne N° 42"),
    180: ("Delantal de Carnicero TPU con Mangas, Hombre", "Delantal de carnicero impermeable con mangas, hombre"),
    181: ("Delantal de Carnicero TPU con Mangas, Mujer", "Delantal de carnicero impermeable con mangas, mujer"),
    182: ("Delantal de Carnicero TPU, Hombre", "Delantal de carnicero impermeable de TPU, hombre"),
    183: ("Delantal de Carnicero TPU, Mujer", "Delantal de carnicero impermeable de TPU, mujer"),
    184: ("Mangas de Carnicero TPU 43 cm", "Mangas de carnicero impermeables de 43 cm"),
    185: ("Delantal de Carnicero TPU con Mangas y Espalda", "Delantal de carnicero impermeable con mangas y espalda"),
    186: ("Delantal TPU para Lavaderos y Lubricentros", "Delantal impermeable para lavaderos y lubricentros"),
    187: ("Cuchilla y Disco Autoafilable para Picadora N° 22 - 8 mm", "Disco de 8 mm y cuchilla para picadora de carne N° 22"),
    188: ("Cuchilla y Disco Autoafilable para Picadora N° 22 - 6 mm", "Disco de 6 mm y cuchilla para picadora de carne N° 22"),
    189: ("Cuchilla y Disco Autoafilable para Picadora N° 22 - 10 mm", "Disco de 10 mm y cuchilla para picadora de carne N° 22"),
}
