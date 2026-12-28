"""Qué dibujo 3D animado va en cada producto y en cada paso. Los videos están en assets/3d/<clave>.mp4 (y su foto fija .webp).

HEROE: el producto trabajando, uno por producto. PASOS: por el dibujo y el título del paso de js/usos.js y js/guias.js;
si lleva '@tipo', vale solo para ese tipo de producto, y con '#clave', solo para los que tienen ese dibujo trabajando.
'*' es el dibujo del producto trabajando: 'aceitar-*' en la pinza es 'aceitar-pinza'. Así cada paso muestra la máquina de esa página y no otra.
Los pasos que ya tienen un video o una foto real no usan estos dibujos."""


def _varios(d):
    return {i: k for ks, k in d.items() for i in (ks if isinstance(ks, tuple) else (ks,))}


HEROE = _varios({
    (72, 74, 75, 99, 173, 174, 175, 176, 177, 187, 188, 189): "armar-cuchilla", (67, 79): "picar", 66: "picar-mesa", (84, 164, 165): "picar-inox", 13: "picar-32",
    5: "clipear", 54: "clipear-doble", 55: "clipear-aire", 14: "clipear-red", 56: "clipear-red-elec", 179: "clipear-tolva",
    (57, 58): "clip-cerrar", 161: "clipear-red", 61: "pinza-tripa", (154, 155, 159, 160): "anillo", (16, 143, 158): "atar",
    (10, 60, 63, 64, 65, 68, 70): "embutir", (77, 100, 101): "embutir-elec", 8: "embutir-horizontal", (73, 80, 89, 94): "churros", 76: "medidas-boquilla", 97: "manija-repuesto",
    11: "atar-embutido", 103: "atar-embutido-elec", (78, 85, 86): "mezclar", (88, 91, 92, 96): "mezclar-elec", (69, 95): "hamburguesa", 90: "tiernizar-elec", 102: "tiernizar",
    (12, 87, 172): "fiambre", (82, 83): "papas", (166, 167): "papas-ruedas", (168, 169, 170, 171): "papas-roja", (7, 81): "bastones", 98: "cubetear", (9, 71): "multi", 93: "rallar",
    59: "exprimir-palanca", 62: "exprimir-limon", 104: "exprimir", (180, 181): "delantal-mangas", (182, 183): "delantal", 184: "mangas", 185: "delantal-entero", 186: "delantal-negro",
    1: "pinza", 2: "pinza-larga", 6: "pinza-tripa", 137: "pinza-roja", (4, 138, 140): "abrochar-aire", 139: "abrochar-aire-grande", (3, 134): "revocar", 135: "revocar-techo", 136: "revocar-doble",
    141: "encintar", 145: "pasta", (17, 142): "injertar", (146, 163): "navaja-doble", 151: "navaja-recta", 162: "navaja",
    18: "serruchar", 19: "serruchar-pertiga", (20, 144): "podar-altura", 15: "podar", 147: "podar-cerco", (148, 149): "podar-larga", 150: "podar-yunque",
    25: "amolar", 28: "cortar-metal", (21, 131): "impacto", 29: "impacto-largo", (24, 122): "martillo", 117: "resorte", 30: "lijar", 132: "cizallar",
    (31, 123): "arenar", 124: "arenar-tolva", 34: "texturar", 32: "pintar-succion", 118: "pintar-succion-gris", 33: "pintar-gravedad", (126, 129): "pintar-acero", 127: "pintar-hvlp-azul", 133: "pintar-hvlp",
    26: "remachar", 120: "engrasar", (22, 116): "engrasar-aire", 27: "sopletear", (119, 128): "sopletear-largo", 115: "sopletear-deposito", 23: "kit-aire", 121: "kit-aire-succion",
    40: "inflar-dual", (52, 125): "inflar", (50, 110, 111, 112, 114): "manguera-espiral", 113: "manguera-naranja", 51: "manguera-desplegar", 109: "manguera-inflador", 36: "medir", 53: "medir-manguera",
    (43, 106): "antirretorno", 45: "manometro", 48: "valvula-seguridad", 49: "valvula-salida", 38: "lubricador", (39, 108): "acople", 107: "acople-triple",
    35: "filtro", 130: "filtro-doble", 37: "trampa-agua", (41, 46, 105): "presostato", 47: "presostato-base", 42: "regulador-caudal", 44: "regulador",
})

# el número que lleva grabado cada juego de cuchilla y disco: en los pasos va donde dice '%'
NUMERO = _varios({(187, 188, 189): "22", (72, 74, 75, 99): "32", (173, 174, 175, 176, 177): "42"})

PASOS = {
    # proteger
    "anteojos|Anteojos y guantes": "anteojos-guantes", "anteojos|Anteojos y protección en los oídos": "anteojos-oidos", "anteojos|Anteojos, siempre": "anteojos-oidos", "anteojos|Ponete anteojos": "anteojos",
    "anteojos|Ponete anteojos y casco": "anteojos-casco", "anteojos|Tapate bien": "anteojos-mascara",
    "mano|Dedos lejos de la boca": "no-mano-*", "mano|Dedos lejos de la cuchilla": "no-mano-*", "mano|Dedos lejos de la rueda": "no-mano-*", "mano|Manos lejos del pistón": "no-mano-*", "mano|Nunca a una persona": "no-persona-*",
    "mano|Nunca metas la mano en marcha": "no-mano-*", "mano|Nunca metas los dedos": "no-mano-*", "mano|Lejos del fuego y con el motor frío": "lejos-fuego", "ojo|Lejos del fuego": "lejos-fuego", "ojo|Lejos de los cables": "lejos-cables-*",
    # luz
    "enchufe|Apagala y desenchufala": "desenchufar", "enchufe|Desenchufala antes de lavar": "desenchufar", "enchufe|Desenchufá la máquina": "desenchufar", "enchufe|Desenchufá la picadora": "desenchufar", "enchufe|Perilla en cero y desenchufala": "desenchufar",
    "enchufe|Todo apagado": "desenchufar", "enchufe|Cortá la luz y vaciá el tanque": "corte-luz", "mano|Que lo ponga un electricista": "corte-luz",
    # aire
    "aire|Aire limpio y seco": "filtro", "aire|Aire limpio, entre 2 y 3,5 bar": "filtro", "aire|Conectá el aire": "conectar-aire", "aire|Recién ahora, conectá el aire": "conectar-aire", "aire|Conectá y esperá que gire": "*", "aire|Conectá, esperá que gire y cortá": "*",
    "aire|Cortá el aire al terminar": "cortar-aire", "aire|Desconectá el aire": "cortar-aire", "aire|Desconectá el aire al terminar": "cortar-aire", "aire|Elegí el sentido y conectá": "conectar-aire", "aire|Enchufá la pieza al acople": "conectar-aire",
    "aire|Entre 50 y 70 PSI": "regulador", "aire|Sin presión en la línea": "cortar-linea", "aire|Vaciá el tanque": "vaciar-tanque", "aire|Conectala sin presión": "acople", "aire|Apretalo derecho en la válvula": "*", "aire|Apretá el pico en la válvula": "*",
    "cinta|Teflón en la rosca": "teflon", "cinta|Teflón y apretá": "teflon", "apretar|Apretá con llave": "apretar-llave", "apretar|Enroscala en el inflador": "apretar-llave", "mano|Poné el pico y bajá la traba": "*", "apretar|Un lado en la manguera y otro en la herramienta": "apretar-llave", "agua|Probá con agua y jabón": "jabon",
    "ojo|Mirá la flecha": "flecha-*", "ojo|Mirá que sea la misma rosca": "misma-rosca", "agua|Vaciá el agua seguido": "purgar-*", "ojo|Cerca de la herramienta": "*", "aceite|Cargá aceite para neumáticas": "aceite-lubricador", "bien|Rellenalo antes de que se vacíe": "aceite-lubricador",
    "presion|Girá la perilla de a poco": "*", "presion|Inflá de a poco": "*", "presion|Leé el número": "*", "presion|Probá que corte solo": "*", "ojo|Con la rueda fría": "tapita", "ojo|Mirá la presión que lleva": "manometro", "bien|Poné la tapita": "tapita",
    "ojo|Revisala antes de usarla": "revisar-*", "mano|Desplegala sin nudos": "*", "caja|Soltá el aire y enrollala": "*", "caja|Soltá el aire y enrollala#manguera-desplegar": "manguera-enrollar",
    # aceite y grasa
    "aceite|Dos gotas de aceite por día": "aceitar-*", "aceite|Una gota de aceite": "aceitar-*", "aceite|Limpialo antes de guardarlo": "limpiar-*",
    "aceite|Limpiá la savia y aceitá": "aceitar-*", "aceite|Limpiá y aceitá": "aceitar-*", "aceite|Secala y cerrala": "aceitar-*", "balde|Cargá la grasa": "cargar-grasa", "apretar|Encajá la punta derecha": "*", "apretar|Limpiá y encajá la punta": "*",
    "agua|Limpiá el alemite": "limpiar-alemite", "bien|Limpiá lo que sobra": "limpiar-grasa",
    # lavar
    "agua|Desarmá, lavá y secá": "lavar-piezas", "agua|Desarmá, lavá y secá@picadora-manual": "lavar-cuchilla", "agua|Desarmá, lavá y secá@mezcladora-manual": "lavar-paletas", "agua|Desarmá, lavá y secá@hamburguesas": "lavar-molde",
    "agua|Lavala antes de que se seque la masa": "lavar-piezas", "agua|Lavala apenas terminás": "lavar-revocadora", "agua|Sacá los tapones del costado y lavala": "lavar-*", "agua|Lavala enseguida": "lavar-*", "agua|Lavala enseguida@cortadora-papas": "lavar-reja", "agua|Lavala enseguida@textura": "lavar-textura",
    "agua|Lavala y secala": "lavar-pinza", "agua|Lavalo al terminar": "*", "agua|Lavá la pistola de pintar": "lavar-pintar-gravedad", "agua|Lavá la pistola de pintar#kit-aire-succion": "lavar-pintar-succion-gris", "agua|Lavá y secá": "lavar-cuchilla", "agua|Lavá y secá#cubetear": "lavar-cubetear", "agua|Limpiala al terminar": "limpiar-*", "agua|Enjuagalo enseguida": "lavar-exprimidor", "agua|Enjuagalo enseguida#exprimir-limon": "lavar-exprimir-limon",
    "agua|Limpiá la hoja": "aceitar-*", "agua|Vaciala y limpiala": "limpiar-deposito", "agua|Desinfectala con alcohol": "desinfectar-*", "agua|Desinfectá la hoja": "desinfectar-*",
    # cargar clips
    "clip|Cargá los clips por arriba": "cargar-*", "clip|Cargá los clips por arriba#clip-cerrar": "cargar-clipear", "clip|Poné la pesa encima": "pesa-*", "clip|Poné la pesa encima#clip-cerrar": "pesa-clipear", "clip|Una pesa en cada riel": "pesa-*", "clip|Cargá el riel": "cargar-*",
    "clip|Sacá el empujador": "sacar-pinza-tripa", "clip|Meté la tira de clips": "meter-pinza-tripa", "clip|Volvé a poner el empujador": "poner-pinza-tripa", "mano|Meté las dos partes en la boca y apretá": "*",
    "clip|Meté la tira de clips por atrás": "cargar-*", "clip|Enganchá el empujador atrás": "empujador-*", "mano|Meté los dos alambres en la boca y gatillá": "*",
    # gastronomía
    "d:picadora|Primero la cuchilla, después el disco": "armar-*", "d:picadora|Primero la cuchilla, después el disco#picar": "armar-cuchilla", "d:picadora|Primero la cuchilla, después el disco#armar-cuchilla": "*",
    "apretar|Calzá el disco y ajustá la tuerca": "tuerca-*", "apretar|Calzá el disco y ajustá la tuerca#picar": "tuerca", "apretar|Calzá el disco y ajustá la tuerca#armar-cuchilla": "tuerca", "ojo|Fijate que sea tu número": "mirar-numero-%", "enchufe|Prendela": "prender-*",
    "apretar|Poné la boquilla": "boquilla-*", "balde|Subí el pistón y llenala": "llenar-*", "agua|Papas lavadas y agua corriendo": "agua-*", "balde|Dejá salir el agua": "desagote-*", "mano|Prendela y mirá cómo van": "pelar-*", "bien|Abrí la puerta y salen solas": "salir-*",
    "ojo|Usalas siempre en pareja": "cuchilla-gira", "carne|Carne en tiras y bien fría": "carne-tiras", "manija|Girá parejo": "*", "manija|Girá la manija": "*",
    "balde|Sumá los condimentos": "condimentar-*", "carne|Papel, carne y otro papel": "hamburguesa-poner", "carne|Poné la carne": "hamburguesa-poner", "manija|Bajá la palanca hasta el fondo": "*", "manija|Bajá la palanca hasta el fondo@hamburguesas": "hamburguesa-bajar",
    "bien|Subila y sacala con el papel": "hamburguesa-sacar", "carne|Poné el bife por arriba": "*", "carne|Soltá el bife por arriba": "*", "ojo|Pasalo dos veces": "*", "mano|Prendela y deslizá el carro": "*", "hilo|Poné el rollo de hilo en la rueda": "poner-hilo",
    "cuchilla|Poné la cuchilla y ajustala": "cuchilla-*", "manija|Poné la papa y bajá la palanca": "*", "cuchilla|Poné el disco": "disco-*", "bien|Probá con poco": "*", "balde|Queso duro, pan seco o chocolate": "*", "cuchilla|Cortá la fruta al medio": "cortar-fruta",
    "manija|Ponela y bajá la palanca": "*", "bien|Sacá la cáscara": "*", "bolsa|Poné la tripa": "tripa", "caja|Guardalos secos": "guardar", "ojo|Que sea el de tu máquina": "*", "bien|Colgalo para secar": "*-secar", "mano|Ponételo sobre la ropa": "*-puesto",
    # construcción y agro
    "mano|Cerrá los mangos hasta el fondo": "*", "ojo|Mirá el anillo": "anillo", "ojo|A 5 o 10 cm y siempre moviendo": "*", "cinta|Envolvé con cinta para injertos": "encintar", "cinta|Uní y encintá": "encintar", "cinta|Poné el rollo en el tambor": "rollo-*", "clip|Cargá los clips en el riel de metal": "clips-*", "mano|Metela en el tallo y cerrá una vez": "tomar-*", "mano|Abrí la mano": "abrir-*", "mano|Tirá para atrás y cerrá hasta el fondo": "cerrar-*",
    "cinta|Envolvé tirante": "*", "corte|Uní las dos partes": "unir-injerto", "ojo|Revisalo": "*", "corte|Cortá las dos partes": "injertar-corte", "corte|Cortá alejándote del cuerpo": "*", "corte|Limpiá el corte": "pasta-corte", "balde|Cubrilo todo": "*", "caja|Cerrá bien el pote": "pasta-tapa",
    "corte|Cortá en diagonal": "diagonal-*", "corte|Emparejá de a tramos": "*", "ojo|Mirá el grosor": "*", "corte|Cortá parado al costado": "cortar-costado-*", "apretar|Trabá bien el largo": "trabar-largo-*", "apretar|Trabá bien la pértiga": "trabar-largo-*", "mano|Estirá los dos mangos igual": "estirar-*", "corte|Abrila y poné la rama bien adentro": "abrir-*", "corte|Cerrá con los dos brazos": "*",
    # neumáticas
    "apretar|Poné el disco o la piedra": "poner-piedra", "apretar|Poné el tubo de impacto": "poner-tubo-*", "mano|Empezá la tuerca a mano": "tuerca-mano", "apretar|Poné el cincel": "cincel", "mano|Apoyá antes de apretar": "*", "mano|Trabajá sin forzar": "*",
    "apretar|Sacá el viejo": "*", "mano|Probá que trabe el cincel": "cincel", "apretar|Boquilla del mismo diámetro": "*", "mano|Remache hasta el fondo": "*", "balde|Arena seca y tamizada": "tamizar-arena", "ojo|Movela siempre": "*", "mano|Movela siempre": "*",
    "balde|Colá y diluí la pintura": "colar-pintura", "ojo|Probá en un cartón": "carton-*", "mano|Pasadas parejas": "*", "balde|Cargá el material bien mezclado": "cargar-tolva", "mano|Usá una por vez": "*",
    "ojo|Fijate que sea la medida": "*", "apretar|Ponelo y ajustá": "*", "bien|Probá despacio": "*",
}


# los pasos que usan una parte del dibujo principal: (desde, hasta) y, si hace falta, lo que se lee en esa parte
_podar = (0, .32, [(0, "Tiene que entrar cómoda entre los filos")])
TRAMOS = {
    "aire|Apretalo derecho en la válvula": (0, .32), "presion|Leé el número": (.24, 1), "aire|Apretá el pico en la válvula": (0, .24), "presion|Inflá de a poco": (.2, 1),
    "apretar|Ponelo y ajustá": (0, .4), "bien|Probá despacio": (.38, 1), "ojo|Fijate que sea la medida": (0, .36, [(0, "El agujero tiene que ser igual al del viejo")]),
    "manija|Ponela y bajá la palanca": (0, .6), "bien|Sacá la cáscara": (.6, 1), "carne|Poné el bife por arriba": (0, .36), "manija|Girá la manija": (.26, 1), "ojo|Pasalo dos veces": (0, 1, [(0, "Girá el bife y pasalo otra vez")]),
    "mano|Desplegala sin nudos#manguera-espiral": (0, .52), "mano|Desplegala sin nudos#manguera-naranja": (0, .52), "caja|Soltá el aire y enrollala#manguera-espiral": (.5, 1), "caja|Soltá el aire y enrollala#manguera-naranja": (.5, 1),
    "ojo|Mirá el grosor": _podar, "ojo|Revisalo": (.76, 1, [(0, "Cuando prenda, aflojala")]), "apretar|Boquilla del mismo diámetro": (0, .38, [(0, "El remache entra justo en la boquilla")]),
    "apretar|Encajá la punta derecha": (0, .8), "balde|Queso duro, pan seco o chocolate": (0, .5), "mano|Poné el pico y bajá la traba": (.42, 1), "ojo|Que sea el de tu máquina": (0, 1, [(0, "Este es para las que usan clip 711")]),
}


def tramo(ver, titulo, h):
    """(desde, hasta, textos) si ese paso muestra solo una parte del dibujo h; None si lo muestra entero."""
    c = f"{ver}|{titulo}"
    r = TRAMOS.get(f"{c}#{h}") or TRAMOS.get(c)
    if not r:
        return None
    a, b = r[:2]
    f = [(d, t) for d, t in fases(h)]
    dentro = [x for k, x in enumerate(f) if x[0] < b - .02 and (f[k + 1][0] if k + 1 < len(f) else 1) > a + .02]
    return a, b, r[2] if len(r) > 2 else [(max(0, round((d - a) / (b - a), 3)), t) for d, t in dentro]


def heroe(i):
    return HEROE.get(int(i))


def paso(ver, titulo, tipo, i):
    """La clave del dibujo de ese paso, o None si el paso ya tiene video o foto real."""
    if ver[:2] in ("v:", "f:"):
        return None
    c, h = f"{ver}|{titulo}", heroe(i)
    k = PASOS.get(f"{c}#{h}") or PASOS.get(f"{c}@{tipo}") or PASOS.get(c)
    k = k and k.replace("%", NUMERO.get(int(i), "22"))
    return k.replace("*", h) if k and h else None if k and "*" in k else k


def usadas(guias):
    s = set()
    for g in guias:
        s.add(heroe(g["id"]))
        s |= {paso(p["ver"], p["titulo"], g["tipo"], g["id"]) for p in g["pasos"]}
    return s - {None}


# lo que se ve en el primer dibujo, contado en una o dos frases
TEXTO = {
    "armar-cuchilla": "El orden es siempre el mismo: primero la cuchilla, con el filo para afuera, después el disco y al final la tuerca. La cuchilla gira apoyada contra el disco y corta la carne justo cuando entra en los agujeros.",
    "picar": "La manija hace girar el sinfín, que lleva la carne hasta la cuchilla. Sale picada por los agujeros del disco, del grosor que elijas.",
    "picar-mesa": "Se agarra al borde de la mesa. La manija hace girar el sinfín, que lleva la carne hasta la cuchilla, y sale picada por los agujeros del disco.",
    "picar-inox": "Ponés la carne en la bandeja y la bajás con el empujador. El motor mueve el sinfín y la carne sale picada, pareja, por el disco.",
    "picar-32": "Ponés la carne en la bandeja y la bajás con el empujador. El motor mueve el sinfín y la carne sale picada, pareja, por el disco.",
    "clipear": "La punta va en la boca y la palanca baja de una sola vez. El clip se enrosca alrededor y queda cerrado.",
    "clipear-doble": "Con cada bajada de palanca pone dos clips juntos. Se corta por el medio y quedan cerradas las dos puntas.",
    "clipear-aire": "Pisás el pedal y el aire hace la fuerza: te quedan las dos manos libres para acomodar la punta.",
    "clipear-red": "Juntás la punta de la red o la bolsa en la ranura, bajás la palanca y el clip la cierra.",
    "clipear-red-elec": "Apoyás la punta de la red o la bolsa en la boca y la máquina pone el clip.",
    "clipear-tolva": "Lo que cargás en la tolva baja por el caño y cae adentro de la red. Llevás la red a la boca y la máquina pone dos clips y corta por el medio.",
    "clip-cerrar": "La máquina empuja el clip alrededor de la punta y dobla las dos patitas. Queda enroscado y no se corre.",
    "pinza-tripa": "La punta de la tripa va adentro de la boca. Al apretar, el clip se cierra en redondo alrededor.",
    "anillo": "El clip entra abierto, con los dos alambres adentro. Al apretar se cierra en redondo y los deja unidos.",
    "atar": "Son dos apretones. Con el primero agarra la cinta; al abrir, sale estirada. Tirás para atrás para que abrace el tallo y, con el segundo, la abrocha y la corta.",
    "embutir": "La manija baja el pistón de a poco y la carne sale por la boquilla, directo a la tripa. Acá el cilindro está cortado para que veas lo que pasa adentro.",
    "embutir-elec": "Pisás el pedal y el pistón baja solo: te quedan las dos manos para acompañar la tripa. Acá el cilindro está cortado para que veas lo que pasa adentro.",
    "embutir-horizontal": "La manija empuja el pistón y la carne sale por el tubo, directo a la tripa. Acá el cilindro está cortado para que veas lo que pasa adentro.",
    "churros": "La manija baja el pistón y la masa sale con forma de estrella. Cortás cada churro del largo que quieras.",
    "medidas-boquilla": "Cada boquilla es para un grosor de tripa. Tiene que entrar justa: ni forzada ni floja.",
    "manija-repuesto": "Calza en el eje y hace girar los engranajes que suben y bajan el pistón.",
    "atar-embutido": "El embutido pasa por el medio del carretel. Con cada vuelta de manija, el hilo gira alrededor y lo ata.",
    "atar-embutido-elec": "El embutido pasa por el medio del carretel. Pisás el pedal y el hilo gira alrededor y lo ata.",
    "mezclar": "Las paletas levantan la carne del fondo y la dan vuelta. Girando para los dos lados queda más pareja.",
    "mezclar-elec": "El motor mueve las paletas, que levantan la carne del fondo y la dan vuelta hasta que queda pareja.",
    "hamburguesa": "Papel, carne y palanca: baja la placa, aprieta y sale una hamburguesa redonda y pareja, lista para apilar.",
    "tiernizar-elec": "El bife entra por arriba y pasa solo entre los dos rodillos de cuchillas, que le cortan las fibras. Sale por abajo.",
    "tiernizar": "Girás la manija y los dos rodillos de cuchillas llevan el bife para abajo, cortándole las fibras.",
    "fiambre": "El carro va y viene contra la cuchilla. En cada pasada corta una feta, que cae del otro lado.",
    "papas": "El fondo gira y las papas se van pelando mientras corre el agua. Cuando están, abrís la puerta y salen solas.",
    "papas-ruedas": "El fondo gira y las papas se van pelando mientras corre el agua. Cuando están, abrís la puerta y salen solas. Tiene ruedas con traba para moverla.",
    "papas-roja": "El fondo gira y las papas se van pelando mientras corre el agua. Cuando están, abrís la traba roja y salen solas por la rampa.",
    "bastones": "Bajás la palanca y el empujador pasa la papa entera por la cuchilla. Salen todos los bastones de una vez.",
    "cubetear": "Arriba, el disco con la hoja corta la rodaja. Abajo, la rejilla la divide: salen cubos parejos.",
    "multi": "Lo que cortás va por el tubo, bajás el empujador y el disco lo rebana. Sale cortado por abajo.",
    "rallar": "El trozo cae por la boca, lo apretás con la palanca y sale rallado al recipiente de abajo.",
    "exprimir": "La media fruta va boca abajo sobre el cono. Bajás la palanca y el jugo cae directo al vaso.",
    "exprimir-palanca": "La media fruta va boca abajo sobre el cono. Bajás la palanca y el jugo queda en el vaso de acero.",
    "exprimir-limon": "La mitad va con el corte para abajo, del lado de los agujeros. Apretás los mangos y cae el jugo.",
    "delantal": "El TPU no deja pasar el agua ni la grasa: resbalan y el delantal se limpia enseguida.",
    "delantal-mangas": "El TPU no deja pasar el agua ni la grasa: resbalan. Con las mangas también cubrís los brazos.",
    "delantal-entero": "Cubre el frente, los brazos y la espalda. El TPU no deja pasar el agua ni la grasa: resbalan.",
    "delantal-negro": "El TPU no deja pasar el agua: resbala y el delantal se limpia enseguida.",
    "mangas": "Cubren los brazos y ajustan con elástico en las dos puntas. El agua y la grasa resbalan.",
    "pinza": "Los dos alambres van adentro de la boca. Apretás y el clip se cierra en redondo: quedan unidos.",
    "pinza-roja": "Los dos alambres van adentro de la boca. Apretás y el clip se cierra en redondo: quedan unidos.",
    "pinza-larga": "Los mangos largos multiplican la fuerza: el clip se cierra en redondo sobre los dos alambres.",
    "abrochar-aire": "Apoyás la boca con los dos alambres adentro y apretás el gatillo. Un anillo por disparo.",
    "abrochar-aire-grande": "La agarrás con las dos manos, apoyás la boca con los dos alambres adentro y apretás el gatillo. Un anillo por disparo.",
    "revocar": "El aire empuja la mezcla por las cuatro salidas contra la pared. Vas de abajo para arriba, siempre a la misma distancia.",
    "revocar-techo": "Las salidas apuntan para arriba y la boca queda inclinada, para que la mezcla no se vuelque mientras avanzás.",
    "revocar-doble": "El aire empuja la mezcla por las cuatro salidas. Derecha revoca la pared; con las salidas para arriba, el techo.",
    "encintar": "La cinta se envuelve tirante alrededor de la unión y la deja cubierta, sin que entre aire ni agua.",
    "pasta": "Una capa pareja sobre el corte lo deja cubierto mientras la planta cicatriza.",
    "injertar": "Las dos partes se cortan con la misma cuchilla: una entra en la otra y calzan justo, corteza con corteza.",
    "navaja": "Se abre, corta de una sola pasada y se guarda cerrada en el mango.", "navaja-doble": "Tiene dos hojas, una curva y una recta. Abrís la que vas a usar y la otra queda guardada en el mango.", "navaja-recta": "Se abre, corta de una sola pasada y se guarda cerrada en el mango.",
    "serruchar": "El filo curvo acompaña la forma de la rama y va cortando en cada ida y vuelta.",
    "serruchar-pertiga": "El serrucho o la tijera van en la punta de la pértiga: cortás ramas altas parado en el piso.",
    "podar-altura": "Llevás la punta hasta la rama y accionás desde abajo. No hace falta subirse a una escalera.",
    "podar": "La hoja pasa al lado del gancho, como una tijera: el corte queda limpio.",
    "podar-cerco": "Las dos hojas largas emparejan el cerco de a tramos. Los mangos se estiran para llegar más lejos.",
    "podar-larga": "La hoja pasa al lado del gancho y los mangos largos multiplican la fuerza: corta ramas gruesas de una vez.",
    "podar-yunque": "La hoja baja contra el apoyo y los mangos largos multiplican la fuerza: corta ramas gruesas de una vez.",
    "amolar": "El aire hace girar la piedra. La pasás apoyada, sin apretar, y rebaja soldaduras y bordes.",
    "cortar-metal": "El disco gira y corta el metal derecho. La tapa de metal queda de tu lado y frena las chispas.",
    "impacto": "El tubo calza en la tuerca y los golpes de giro la ajustan o la aflojan en segundos.", "impacto-largo": "El eje largo llega a las tuercas de adentro de la rueda, sin que la carcasa toque la llanta.",
    "martillo": "El aire hace golpear el cincel muchas veces por segundo. Apoyás la punta y va rompiendo de a poco.",
    "resorte": "Se enrosca en la punta del martillo y sujeta el cincel para que no se salga.",
    "lijar": "El plato gira y vibra a la vez, para no dejar marcas. El polvo se va por la manguera a la bolsa.",
    "cizallar": "La hoja del medio sube y baja entre las dos de afuera y va abriendo la chapa a medida que avanzás.",
    "arenar": "El aire levanta la arena por la manguera y la tira contra el metal: saca el óxido y la pintura vieja.", "arenar-tolva": "La arena baja sola de la tolva y el aire la tira contra el metal: saca el óxido y la pintura vieja.",
    "texturar": "El material baja de la tolva y el aire lo tira contra la pared. Según el pico, el salpicado queda más fino o más grueso.",
    "pintar-succion": "El aire chupa la pintura del vaso de abajo y la pulveriza. Vas en pasadas parejas, siempre a la misma distancia.", "pintar-succion-gris": "El aire chupa la pintura del vaso de abajo y la pulveriza. Vas en pasadas parejas, siempre a la misma distancia.",
    "pintar-gravedad": "La pintura baja sola del vaso de arriba y el aire la pulveriza. Vas en pasadas parejas, siempre a la misma distancia.", "pintar-acero": "La pintura baja sola del vaso de arriba y el aire la pulveriza. Vas en pasadas parejas, siempre a la misma distancia.",
    "pintar-hvlp-azul": "Trabaja con mucho aire y poca presión: más pintura en la pieza y menos en el ambiente.", "pintar-hvlp": "Trabaja con mucho aire y poca presión: más pintura en la pieza y menos en el ambiente.",
    "remachar": "El remache va en la punta. Lo metés en el agujero, apretás el gatillo y el aire tira del clavo hasta que las chapas quedan unidas.",
    "engrasar": "La punta calza en el alemite y cada bombeo mete grasa nueva. Cuando asoma por los costados, está.", "engrasar-aire": "La punta calza en el alemite, apretás el gatillo y el aire mete la grasa. Cuando asoma por los costados, está.",
    "sopletear": "Un chorro de aire que saca polvo, viruta y suciedad de donde la mano no llega.", "sopletear-largo": "El pico largo lleva el aire hasta los rincones: saca polvo y viruta de donde la mano no llega.",
    "sopletear-deposito": "El aire chupa el líquido del depósito rojo y lo pulveriza: ablanda la grasa y la saca.",
    "kit-aire": "Las cinco piezas usan el mismo acople: enchufás una, la usás y la cambiás por la siguiente.", "kit-aire-succion": "Las cinco piezas usan el mismo acople: enchufás una, la usás y la cambiás por la siguiente.",
    "inflar": "El pico va en la válvula, apretás el gatillo y ves subir la presión en el manómetro.", "inflar-dual": "La cabeza tiene dos bocas, para llegar a la válvula de adentro y a la de afuera en ruedas duales.",
    "medir": "Lo apoyás derecho en la válvula y la aguja marca la presión.", "medir-manguera": "El pico queda agarrado a la válvula y leés la presión cómodo, desde la otra punta de la manguera.",
    "manguera-espiral": "Se estira cuando te alejás y vuelve sola cuando te acercás: no queda tirada por el piso.", "manguera-naranja": "Se estira cuando te alejás y vuelve sola cuando te acercás: no queda tirada por el piso.",
    "manguera-desplegar": "Se desenrolla entera antes de usarla, sin nudos, y se guarda enrollada.", "manguera-inflador": "Un lado se enrosca en el inflador y el otro queda trabado en la válvula de la rueda.",
    "antirretorno": "Deja pasar el aire hacia el tanque. Cuando el compresor para, el resorte la cierra y el aire no vuelve.", "manometro": "La aguja marca la presión que hay en ese momento en el tanque o en la línea.",
    "valvula-seguridad": "Si la presión sube de más, se abre sola y larga el aire. Cuando baja, se vuelve a cerrar.", "valvula-salida": "Con la manija en línea con el caño, pasa el aire. Cruzada, lo corta.",
    "lubricador": "El aire pasa y se lleva gotitas de aceite hasta la herramienta, que trabaja siempre lubricada.",
    "acople": "Empujás y queda conectado. Para soltarlo, corrés el anillo dorado hacia atrás.", "acople-triple": "De una sola salida del compresor sacás tres mangueras. Cada una se conecta empujando.",
    "filtro": "El aire entra, deja el agua en el vaso y sale más limpio. Con la perilla de arriba elegís la presión.", "filtro-doble": "El primer vaso junta el agua y regula la presión. El segundo le suma aceite al aire para las herramientas.",
    "trampa-agua": "Va justo antes de la pistola: el aire deja el agua en el vaso antes de llegar a la pintura.", "presostato": "Prende el compresor cuando falta aire y lo apaga cuando el tanque llega a la presión justa.",
    "presostato-base": "Reparte el aire en dos salidas y, con la perilla roja, elegís la presión.", "regulador-caudal": "Girás el tornillo para dejar pasar más o menos aire y lo ves en el manómetro.", "regulador": "Girás la perilla y el manómetro te muestra a qué presión sale el aire.",
}

# lo que hay que hacer en cada momento del dibujo: (desde qué parte del video, texto). Se ve sobre el video mientras anda. Con '*' al final, vale para todos los que empiezan así
FASES = {
    # clips y ataduras
    "abrochar-aire*": [(0, "Los dos alambres, adentro de la boca"), (.2, "Apretá el gatillo"), (.34, "El clip los deja unidos"), (.54, "Y seguí con el próximo")],
    "pinza": [(0, "Los dos alambres, adentro de la boca"), (.2, "Apretá hasta el fondo"), (.34, "El clip los deja unidos"), (.54, "Y seguí con el próximo")], "pinza-larga": "pinza", "pinza-roja": "pinza",
    "pinza-tripa": [(0, "Meté la punta en la boca"), (.32, "Apretá hasta el fondo"), (.64, "El clip queda cerrado")],
    "anillo": [(0, "El clip entra abierto"), (.34, "Se cierra en redondo"), (.66, "Los alambres quedan unidos")],
    "clip-cerrar": [(0, "El clip baja sobre la punta"), (.3, "Se enrosca alrededor"), (.66, "Queda cerrado y no se corre")],
    "clipear": [(0, "Poné la punta en la boca"), (.28, "Bajá la palanca hasta el fondo"), (.54, "Subí la palanca"), (.74, "Sacalo: ya quedó cerrado")],
    "clipear-doble": [(0, "Poné la punta en la boca"), (.28, "Bajá la palanca: pone dos clips"), (.54, "Subí la palanca"), (.74, "Se corta entre los dos clips")],
    "clipear-aire": [(0, "Poné la punta en la boca"), (.31, "Pisá el pedal"), (.56, "Soltalo: ya quedó cerrado")],
    "clipear-red": [(0, "Juntá la red y metela en la ranura"), (.3, "Bajá la palanca hasta el fondo"), (.56, "Subila: ya quedó cerrada")],
    "clipear-red-elec": [(0, "Apoyá la red hasta el fondo de la boca"), (.32, "Dispara sola"), (.56, "Ya quedó cerrada")],
    "clipear-tolva": [(0, "Cargá por la tolva: cae adentro de la red"), (.38, "Llevá la red a la boca"), (.57, "Pone los dos clips y corta"), (.8, "Sale una bolsa y ya empieza la otra")],
    "cargar-clipear": [(0, "Las patitas de los clips abrazan el riel"), (.5, "Dejala bajar hasta el fondo")], "cargar-clipear-aire": "cargar-clipear",
    "cargar-clipear-red": [(0, "Sacá el tope"), (.22, "Meté la tira de clips"), (.64, "Bajá el tope hasta que apoye")],
    "cargar-clipear-tolva": [(0, "Una tira en este riel"), (.42, "Otra en el de al lado")], "pesa-clipear-tolva": [(0, "Una pesa en este riel"), (.42, "Otra en el de al lado")],
    "cargar-abrochar-aire": [(0, "La primera tira, por atrás"), (.46, "La segunda, detrás de la primera")],
    "empujador-abrochar-aire*": [(0, "Metelo por atrás"), (.48, "Enganchalo: tiene que apretar los clips")],
    "sacar-pinza-tripa": [(0, "Subilo por el riel"), (.48, "Sacalo para el costado")], "meter-pinza-tripa": [(0, "Con las patitas para arriba"), (.55, "Hasta abajo de todo")], "poner-pinza-tripa": [(0, "Apoyalo en la punta del riel"), (.4, "Bajalo hasta que trabe")],
    "atar": [(0, "Meté el tallo adentro de la boca"), (.16, "Cerrá: agarra la cinta"), (.3, "Abrí: la cinta sale estirada"), (.45, "Tirá para atrás: abraza el tallo"), (.6, "Cerrá hasta el fondo: abrocha y corta"), (.78, "Abrí y listo: quedó atado")],
    "tomar-atar": [(0, "Meté el tallo adentro de la boca"), (.5, "Cerrá: agarra la cinta")], "abrir-atar": [(0, "Abrí la mano"), (.6, "La cinta queda estirada")], "cerrar-atar": [(0, "Tirá para atrás"), (.3, "Cerrá hasta el fondo"), (.6, "Abrí y salí: quedó atado")],
    "rollo-atar": [(0, "Abrí el tambor"), (.17, "Poné el rollo"), (.39, "Cerrá la tapa"), (.51, "Pasá la cinta hasta la punta")], "clips-atar": [(0, "Tirá el empujador para atrás"), (.27, "Poné la tira en el riel"), (.55, "Soltá el empujador despacio")],
    "atar-embutido": [(0, "Avanzá el embutido"), (.22, "Una vuelta de manija: lo ata"), (.5, "Avanzá lo mismo que antes"), (.72, "Y otra vuelta")], "atar-embutido-elec": [(0, "Avanzá el embutido"), (.22, "Pisá el pedal: lo ata"), (.5, "Avanzá lo mismo que antes"), (.72, "Y pisá otra vez")],
    "poner-hilo": [(0, "Poné el rollo en la rueda"), (.28, "Cerrala con la tapa"), (.54, "Bajala a su lugar"), (.78, "Dejá la punta tirante")],
    # gastronomía
    "armar-*": [(0, "Primero la cuchilla, con el filo para afuera"), (.25, "Después el disco"), (.45, "Y al final la tuerca"), (.71, "Así queda armada")], "tuerca*": [(0, "Enroscala a mano"), (.64, "Firme, sin forzar")],
    "mirar-numero-*": [(0, "Mirá el número de tu picadora"), (.34, "En el disco tiene que decir el mismo")], "prender-picar-32": [(0, "Girá la perilla"), (.44, "Ya está andando")],
    "picar": [(0, "Echá la carne en tiras"), (.3, "Girá la manija, parejo"), (.64, "Sale picada por el disco")], "picar-mesa": "picar", "picar-32": [(0, "Poné la carne en la bandeja"), (.3, "Bajala con el empujador"), (.64, "Sale picada por el disco")], "picar-inox": "picar-32",
    "embutir": [(0, "Girá la manija despacio"), (.3, "El pistón baja y empuja la carne"), (.64, "Acompañá la tripa con la otra mano")], "embutir-horizontal": "embutir", "embutir-elec": [(0, "Pisá el pedal"), (.3, "El pistón baja solo"), (.64, "Acompañá la tripa con las dos manos")],
    "boquilla-embutir-elec": [(0, "Apoyá la boquilla en la salida"), (.32, "Pasale la tuerca por arriba"), (.48, "Enroscala firme")], "llenar-embutir-elec": [(0, "Volcá el cilindro para tu lado"), (.24, "Cargá y apretá bien la carne"), (.78, "Volvé a pararlo")],
    "tripa": [(0, "Subila toda, fruncida"), (.68, "Dejá la punta libre")], "churros": [(0, "Girá la manija despacio"), (.35, "La masa sale con forma"), (.68, "Cortá del largo que quieras")], "manija-repuesto": [(0, "Calzala en el eje"), (.38, "Al girarla, baja el pistón")],
    "medidas-boquilla": [(0, "38 mm"), (.25, "25 mm"), (.5, "19 mm"), (.75, "16 mm")],
    "mezclar": [(0, "Girá para un lado"), (.25, "Ahora para el otro"), (.75, "Y seguí hasta que quede pareja")], "mezclar-elec": [(0, "Las paletas levantan la carne del fondo"), (.5, "Y la dan vuelta hasta que queda pareja")],
    "hamburguesa": [(0, "Papel, carne y otro papel"), (.26, "Girá la placa y ponela encima"), (.38, "Bajá la palanca hasta el fondo"), (.55, "Subila"), (.7, "Sacala con el papel")], "hamburguesa-poner": [(0, "Un papel en el molde"), (.22, "La carne"), (.57, "Otro papel arriba"), (.78, "La placa, encima")],
    "hamburguesa-bajar": [(0, "Bajá la palanca"), (.44, "Mantenela un segundo"), (.68, "Subila")], "hamburguesa-sacar": [(0, "Corré la placa"), (.26, "Sacá el papel de arriba"), (.44, "Levantala con el de abajo")],
    "tiernizar": [(0, "Soltá el bife por arriba"), (.28, "Girá la manija"), (.6, "Sale por abajo")], "tiernizar-elec": [(0, "Soltá el bife por arriba"), (.3, "Pasa solo entre las cuchillas"), (.6, "Sale por abajo")],
    "fiambre": [(0, "Deslizá el carro, parejo"), (.5, "En cada pasada corta una feta")], "bastones": [(0, "Poné la papa"), (.26, "Bajá la palanca de una sola vez"), (.5, "Salen todos los bastones juntos")],
    "multi": [(0, "Meté la verdura por el caño"), (.28, "Bajala con el empujador"), (.52, "Sale cortada por abajo")], "cubetear": [(0, "El disco de arriba corta la rodaja"), (.5, "La rejilla de abajo la hace cubos")], "rallar": [(0, "Poné el queso por la boca"), (.3, "Apretalo con la palanca"), (.56, "Sale rallado al recipiente")],
    "exprimir": [(0, "Media fruta, boca abajo"), (.28, "Bajá la palanca"), (.52, "El jugo cae en el vaso"), (.78, "Subila y sacá la cáscara")], "exprimir-palanca": "exprimir", "exprimir-limon": [(0, "El corte, para el lado de los agujeros"), (.3, "Cerrá y apretá los mangos"), (.8, "Abrilo y sacá la cáscara")], "cortar-fruta": [(0, "Cortala al medio"), (.52, "Dos mitades, listas para exprimir")],
    "papas*": [(0, "Papas lavadas y agua corriendo"), (.2, "El fondo gira y las pela"), (.6, "Abrí la puerta"), (.74, "Salen solas")], "agua-papas-*": [(0, "Con el agua corriendo"), (.3, "Cargá las papas lavadas")], "salir-papas-*": [(0, "Abrí la puerta"), (.32, "Salen solas al canasto")],
    # ropa
    "delantal-puesto": [(0, "Colgalo del cuello"), (.35, "Atalo en la cintura")], "delantal-negro-puesto": "delantal-puesto", "delantal-mangas-puesto": [(0, "Colgalo del cuello"), (.35, "Atalo y ponete las mangas")], "delantal-entero-puesto": [(0, "Pasá los brazos por las mangas"), (.35, "Atalo en la cintura")], "mangas-puesto": [(0, "Una manga"), (.32, "Y la otra")],
    "anteojos-casco": [(0, "Los anteojos"), (.34, "Y el casco")], "anteojos-guantes": [(0, "Los anteojos"), (.3, "Y los guantes")], "anteojos-mascara": [(0, "Los anteojos"), (.32, "Y la máscara")], "anteojos-oidos": [(0, "Los anteojos"), (.28, "Y los protectores de oídos")],
    # construcción y agro
    "revocar": [(0, "Empezá abajo, a 5 o 10 cm de la pared"), (.12, "Subí largando la mezcla"), (.32, "Volvé abajo y seguí al lado")], "revocar-techo": [(0, "Las salidas, para el techo"), (.24, "Avanzá parejo, sin frenar")], "revocar-doble": [(0, "Derecha: para la pared"), (.5, "Para arriba: para el techo")],
    "injertar": [(0, "Poné la rama en la ranura"), (.18, "Apretá los mangos hasta el fondo"), (.36, "Corta con forma"), (.55, "Las dos partes calzan justo")], "injertar-corte": [(0, "Poné la rama en la ranura"), (.32, "Apretá los mangos hasta el fondo"), (.64, "Queda cortada con forma")], "unir-injerto": [(0, "Encajá una en la otra"), (.5, "Corteza con corteza, sin huecos")],
    "encintar": [(0, "Empezá abajo del corte"), (.3, "Subí con la cinta bien tirante"), (.76, "Que no quede nada al aire")], "pasta": [(0, "Cargá el pincel"), (.28, "Cubrí todo el corte"), (.78, "Que no quede nada al aire")],
    "navaja*": [(0, "Abrila hasta que trabe"), (.22, "Apoyá el filo en la rama"), (.4, "Cortá de una sola pasada"), (.68, "El corte queda limpio")],
    "podar": [(0, "La rama, bien adentro"), (.32, "Cerrá de una sola vez"), (.56, "El corte queda limpio")], "podar-larga": "podar", "podar-yunque": "podar", "podar-altura": [(0, "Llevá la punta hasta la rama"), (.34, "Accionala desde abajo"), (.58, "Y la rama cae")], "podar-cerco": [(0, "Apoyala a la altura que querés"), (.3, "Abrí y cerrá mientras avanzás")],
    "estirar-podar-*": [(0, "Apretá la traba y tirá"), (.5, "Soltala: tiene que quedar trabada")], "abrir-podar-*": [(0, "Abrila del todo"), (.28, "La rama, bien cerca del eje")],
    "serruchar": [(0, "Apoyá los dientes en la rama"), (.14, "Ida y vuelta, sin apretar"), (.8, "Cuidado cuando cae la rama")], "serruchar-pertiga": "serruchar", "cortar-costado-*": [(0, "Parate al costado"), (.52, "Así la rama cae lejos tuyo")], "trabar-largo-*": [(0, "Estirá hasta el largo que necesitás"), (.48, "Trabala antes de levantarla")],
    "limpiar-serruchar": [(0, "Una gota de aceite en el trapo"), (.6, "Repasá la hoja de punta a punta")],
    "cuchilla-bastones": [(0, "El filo, para el lado de la papa"), (.42, "Ajustá las dos mariposas")], "disco-cubetear": [(0, "Primero la rejilla"), (.42, "Después el disco de corte"), (.74, "Bien asentado, sin juego")], "diagonal-podar": [(0, "Poné la tijera en diagonal"), (.32, "Cerrá de una sola vez"), (.56, "El corte queda inclinado")],
    "carton-*": [(0, "Primero, en un cartón"), (.5, "Ajustá hasta que salga parejo")], "tuerca-mano": [(0, "Apoyala derecha en la rosca"), (.26, "Dale las primeras vueltas a mano")],
    # aceite
    "aceitar-pinza*": [(0, "Limpiala"), (.14, "La gota va justo en el eje"), (.68, "Abrila y cerrala para que entre")], "aceitar-podar*": "aceitar-pinza*", "aceitar-navaja*": [(0, "Limpiá la hoja"), (.14, "La gota va donde gira la hoja"), (.68, "Cerrala con cuidado")], "aceitar-clipear-red": [(0, "Limpiala"), (.14, "La gota va en el eje de la palanca"), (.68, "Movela para que entre")],
    "aceitar-abrochar-aire*": [(0, "Dala vuelta, con el aire desconectado"), (.14, "Dos gotas en la entrada de aire"), (.74, "Conectá: el aire las reparte")], "aceitar-*": [(0, "Dala vuelta, con el aire desconectado"), (.14, "Una gota en la entrada de aire"), (.66, "Conectá: el aire la reparte")],
    "aceite-lubricador": [(0, "Sacá el tornillo"), (.2, "Echale aceite para neumáticas"), (.82, "Volvé a poner el tornillo")],
    # neumáticas
    "conectar-aire": [(0, "Empujá la manguera"), (.4, "Hasta que haga clic")], "cortar-aire": [(0, "Corré el anillo dorado"), (.3, "Agarrala fuerte: sale con presión")], "acople": [(0, "Empujá hasta que haga clic"), (.32, "Quedó conectado"), (.5, "Para soltar, corré el anillo dorado")], "acople-triple": [(0, "Conectás una manguera"), (.27, "Después, otra"), (.49, "Y la tercera"), (.72, "Las tres salen de la misma toma")],
    "amolar": [(0, "Pasala apoyada, sin apretar"), (.5, "Va rebajando la soldadura")], "cortar-metal": [(0, "Apoyalo cuando ya está girando"), (.24, "Cortá derecho, sin apretar")], "cizallar": [(0, "Entrá por el borde de la chapa"), (.3, "Avanzá derecho, sin forzar")], "lijar": [(0, "Apoyá el plato entero"), (.5, "Movela siempre, sin apretar")],
    "impacto*": [(0, "Calzá el tubo en la tuerca"), (.14, "Apretá el gatillo"), (.42, "Pasá a otra tuerca"), (.64, "Y ajustala igual")], "martillo": [(0, "Apoyá la punta antes de apretar"), (.5, "Va rompiendo de a poco")], "cincel": [(0, "Meté el cincel"), (.36, "Enroscá el resorte"), (.76, "Tiene que quedar trabado")], "resorte": [(0, "Apoyalo en la punta"), (.3, "Enroscalo hasta el fondo"), (.72, "Sujeta el cincel")], "poner-piedra": [(0, "Meté la punta en el eje"), (.36, "Ajustala con la llave")],
    "remachar": [(0, "Meté el remache en el agujero"), (.36, "Apretá el gatillo"), (.58, "Las chapas quedan unidas")], "arenar*": [(0, "Movela siempre, sin parar"), (.5, "Saca el óxido y la pintura vieja")], "pintar-*": [(0, "Siempre a la misma distancia"), (.35, "Pasadas parejas, sin frenar"), (.68, "Cada pasada pisa un poco la anterior")], "texturar": [(0, "Siempre a la misma distancia"), (.5, "Movela siempre, sin frenar")],
    "sopletear": [(0, "Apretá el gatillo"), (.4, "Llevá la suciedad para afuera")], "sopletear-largo": "sopletear", "sopletear-deposito": [(0, "Apretá el gatillo"), (.3, "El líquido ablanda la grasa"), (.68, "Y el aire la saca")], "limpiar-deposito": [(0, "Un poco de solvente limpio"), (.6, "Y repasalo con un trapo")],
    "kit-aire*": [(0, "Pistola de pintar"), (.1, "Pistola de sopletear"), (.3, "Pistola de limpieza"), (.52, "Pistola para inflar"), (.74, "Manguera espiral"), (.9, "Pistola de pintar")],
    "engrasar": [(0, "Encajá la punta en el alemite"), (.24, "Bombeá con la palanca"), (.68, "Cuando asoma la grasa, está")], "engrasar-aire": [(0, "Encajá la punta en el alemite"), (.24, "Apretá el gatillo"), (.68, "Cuando asoma la grasa, está")],
    "inflar": [(0, "Apretá el pico en la válvula"), (.2, "Apretá el gatillo"), (.45, "Mirá subir la presión"), (.82, "Soltá cuando llega a la que necesitás")], "inflar-dual": [(0, "Apretá el pico en la válvula"), (.22, "Pasa el aire y la rueda sube")], "medir": [(0, "Apoyalo derecho en la válvula"), (.26, "La aguja marca la presión")], "medir-manguera": [(0, "Poné el pico en la válvula"), (.26, "Leé la presión en la aguja")], "tapita": [(0, "Apoyala derecha"), (.3, "Enroscala a mano")],
    "manguera-inflador": [(0, "Enroscá esta punta en el inflador"), (.44, "Poné el pico en la válvula"), (.61, "Bajá la traba"), (.75, "Queda agarrado solo")], "manguera-espiral": [(0, "Se estira cuando te alejás"), (.5, "Vuelve sola cuando te acercás")], "manguera-naranja": "manguera-espiral", "manguera-desplegar": [(0, "Desenrollala entera"), (.6, "Sin nudos ni dobleces")],
    "teflon": [(0, "Para el lado que enrosca"), (.35, "Tres vueltas, bien tirante"), (.8, "Lista para enroscar")], "jabon": [(0, "Pasale agua con jabón"), (.44, "Si hace burbujas, pierde aire")], "misma-rosca": [(0, "Compará las dos roscas"), (.6, "Si es la misma, entra a mano")],
    # compresor
    "antirretorno": [(0, "El compresor empuja: se abre"), (.56, "El compresor para: se cierra")], "valvula-salida": [(0, "Cruzada: no pasa aire"), (.2, "En línea con el caño: pasa"), (.8, "Cruzada: lo corta")], "valvula-seguridad": [(0, "Sube la presión"), (.44, "Se abre sola y larga el aire"), (.82, "Se vuelve a cerrar")], "manometro": [(0, "Sube la presión del tanque"), (.56, "Baja cuando usás el aire")],
    "filtro": [(0, "Entra aire con agua"), (.35, "El agua queda en el vaso"), (.7, "Y sale más seco")], "filtro-doble": [(0, "El primer vaso junta el agua"), (.5, "El segundo le suma aceite al aire")], "trampa-agua": [(0, "Entra aire con agua"), (.35, "El agua queda en el vaso"), (.7, "Y sale más seco")], "purgar-filtro*": [(0, "Empujá la traba de abajo"), (.3, "Sale el agua"), (.8, "Soltala")], "purgar-trampa-agua": [(0, "Abrí la traba de abajo"), (.3, "Sale el agua"), (.8, "Volvé a cerrarla")],
    "lubricador": [(0, "Entra el aire"), (.4, "Y se lleva gotitas de aceite")], "regulador": [(0, "Girá la perilla de a poco"), (.6, "Frená en la presión que necesitás")], "regulador-caudal": [(0, "Para un lado, pasa más aire"), (.56, "Para el otro, menos")], "presostato": [(0, "El tanque se carga"), (.55, "Llega a la presión: corta solo"), (.68, "Baja la presión: vuelve a prender")], "presostato-base": [(0, "Girá la perilla roja"), (.4, "Sale aire por las dos salidas")],
    "cortar-linea": [(0, "Cerrá la llave"), (.36, "Esperá que la aguja llegue a cero")], "vaciar-tanque": [(0, "Abrí la purga de abajo"), (.6, "Esperá que la aguja llegue a cero")],
}


def fases(k):
    """Los textos de cada momento de un dibujo: [(desde, texto), …]; vacío si se entiende solo."""
    f = FASES.get(k) or next((FASES[p] for p in sorted(FASES, key=len, reverse=True) if p.endswith("*") and k.startswith(p[:-1])), [])
    return FASES[f] if isinstance(f, str) else f


def dura(k, seg):
    """Cuánto tiene que durar el video para que se lleguen a leer los textos."""
    n = len(fases(k))
    return max(seg, round(1.5 * n + .4, 1)) if n > 1 else seg


# el color de fondo de cada video, para que se funda con la página; el que no está acá es amarillo
NARANJA = {"amolar", "anillo", "anteojos", "anteojos-casco", "anteojos-guantes", "anteojos-mascara", "anteojos-oidos", "armar-cuchilla", "cargar-grasa", "cargar-tolva", "churros", "cincel", "clip-cerrar", "conectar-aire", "cortar-linea", "cortar-metal", "cubetear", "delantal", "delantal-entero", "delantal-mangas", "encintar", "exprimir-limon", "hamburguesa-poner", "hamburguesa-sacar", "injertar-corte", "jabon", "limpiar-deposito", "mangas", "manguera-desplegar", "manguera-enrollar", "manguera-espiral", "manguera-inflador", "poner-hilo", "poner-piedra", "tapita", "teflon", "tripa", "vaciar-tanque"}
CREMA = {"aceite-lubricador", "rollo-atar", "tomar-atar", "cerrar-atar", "cortar-aire", "corte-luz", "desenchufar", "lejos-fuego", "medidas-boquilla", "misma-rosca"}


def fondo(k):
    b = k.removesuffix("-puesto").removesuffix("-secar")
    return "naranja" if b in NARANJA or k.startswith(("lavar-", "desinfectar-", "no-persona-", "condimentar-", "poner-tubo-", "purgar-", "agua-", "armar-", "cargar-clipear", "cargar-abrochar", "desagote-", "estirar-", "cuchilla-bastones", "diagonal-", "limpiar-alemite", "llenar-", "salir-", "sacar-pinza", "poner-pinza")) else "crema" if k in CREMA or k.startswith(("flecha-", "lejos-cables-", "revisar-", "tuerca", "carton-")) else "amarillo"
