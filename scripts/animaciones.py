"""Qué dibujo 3D animado va en cada producto y en cada paso. Los videos están en assets/3d/<clave>.mp4 (y su foto fija .webp).

HEROE: el producto trabajando, uno por producto. PASOS: por el dibujo y el título del paso de js/usos.js y js/guias.js;
si lleva '@tipo', vale solo para ese tipo de producto, y con '#clave', solo para los que tienen ese dibujo trabajando.
'*' es el dibujo del producto trabajando: 'aceitar-*' en la pinza es 'aceitar-pinza'. Así cada paso muestra la máquina de esa página y no otra.
Los pasos que ya tienen un video o una foto real no usan estos dibujos."""


def _varios(d):
    return {i: k for ks, k in d.items() for i in (ks if isinstance(ks, tuple) else (ks,))}


HEROE = _varios({
    (72, 74, 75, 99, 173, 174, 175, 176, 177, 187, 188, 189): "armar-cuchilla", (66, 67, 79): "picar", (164, 165): "picar-elec", (13, 84): "picar-32",
    5: "clipear", 54: "clipear-doble", 55: "clipear-aire", 14: "clipear-red", 56: "clipear-red-elec",
    (57, 58): "clip-cerrar", 161: "clipear-red", 61: "pinza-tripa", (154, 155, 159, 160): "anillo", (16, 143, 158): "atar",
    (10, 60, 63, 64, 65, 68, 70): "embutir", (77, 100, 101): "embutir-elec", 8: "embutir-horizontal", (73, 80, 89, 94): "churros", 76: "medidas-boquilla", 97: "manija-repuesto",
    11: "atar-embutido", 103: "atar-embutido-elec", (78, 85, 86): "mezclar", (88, 91, 92, 96): "mezclar-elec", (69, 95): "hamburguesa", 90: "tiernizar-elec", 102: "tiernizar",
    (12, 87, 172): "fiambre", (82, 83, 166, 167): "papas", (168, 169, 170, 171): "papas-roja", (7, 81): "bastones", 98: "cubetear", (9, 71): "multi", 93: "rallar",
    59: "exprimir-palanca", 62: "exprimir-limon", 104: "exprimir", (180, 181): "delantal-mangas", (182, 183): "delantal", 184: "mangas", 185: "delantal-entero", 186: "delantal-negro",
    1: "pinza", 2: "pinza-larga", 6: "pinza-tripa", 137: "pinza-roja", (4, 138, 140): "abrochar-aire", 139: "abrochar-aire-grande", (3, 134, 136): "revocar", 135: "revocar-techo",
    141: "encintar", 145: "pasta", (17, 142): "injertar", (146, 163): "navaja-doble", 151: "navaja-recta", 162: "navaja",
    18: "serruchar", 19: "serruchar-pertiga", (20, 144): "podar-altura", 15: "podar", 147: "podar-cerco", (148, 149, 150): "podar-yunque",
    25: "amolar", 28: "cortar-metal", (21, 131): "impacto", 29: "impacto-largo", (24, 122): "martillo", 117: "resorte", 30: "lijar", 132: "cizallar",
    (31, 123): "arenar", 124: "arenar-tolva", 34: "texturar", 32: "pintar-succion", 118: "pintar-succion-gris", 33: "pintar-gravedad", (126, 129): "pintar-acero", 127: "pintar-hvlp-azul", 133: "pintar-hvlp",
    26: "remachar", 120: "engrasar", (22, 116): "engrasar-aire", 27: "sopletear", (119, 128): "sopletear-largo", 115: "sopletear-deposito", 23: "kit-aire", 121: "kit-aire-succion",
    40: "inflar-dual", (52, 125): "inflar", (50, 110, 111, 112, 114): "manguera-espiral", 113: "manguera-naranja", 51: "manguera-desplegar", 109: "manguera-inflador", 36: "medir", 53: "medir-manguera",
    (43, 106): "antirretorno", 45: "manometro", 48: "valvula-seguridad", 49: "valvula-salida", 38: "lubricador", (39, 108): "acople", 107: "acople-triple",
    35: "filtro", 130: "filtro-doble", 37: "trampa-agua", (41, 46, 105): "presostato", 47: "presostato-base", 42: "regulador-caudal", 44: "regulador",
})

PASOS = {
    # proteger
    "anteojos|Anteojos y guantes": "anteojos-guantes", "anteojos|Anteojos y protección en los oídos": "anteojos-oidos", "anteojos|Anteojos, siempre": "anteojos-oidos", "anteojos|Ponete anteojos": "anteojos",
    "anteojos|Ponete anteojos y casco": "anteojos-casco", "anteojos|Tapate bien": "anteojos-mascara",
    "mano|Dedos lejos de la boca": "no-mano", "mano|Dedos lejos de la cuchilla": "no-mano-*", "mano|Dedos lejos de la rueda": "no-mano-*", "mano|Manos lejos del pistón": "no-mano-*", "mano|Nunca a una persona": "no-persona-*",
    "mano|Nunca metas la mano en marcha": "no-mano-*", "mano|Nunca metas los dedos": "no-mano-*", "mano|Lejos del fuego y con el motor frío": "lejos-fuego", "ojo|Lejos del fuego": "lejos-fuego", "ojo|Lejos de los cables": "lejos-cables-*",
    # luz
    "enchufe|Apagala y desenchufala": "desenchufar", "enchufe|Desenchufala antes de lavar": "desenchufar", "enchufe|Desenchufá la máquina": "desenchufar", "enchufe|Desenchufá la picadora": "desenchufar", "enchufe|Perilla en cero y desenchufala": "desenchufar",
    "enchufe|Todo apagado": "desenchufar", "enchufe|Cortá la luz y vaciá el tanque": "corte-luz", "mano|Que lo ponga un electricista": "*",
    # aire
    "aire|Aire limpio y seco": "filtro", "aire|Aire limpio, entre 2 y 3,5 bar": "filtro", "aire|Conectá el aire": "conectar-aire", "aire|Conectá y esperá que gire": "*", "aire|Conectá, esperá que gire y cortá": "*",
    "aire|Cortá el aire al terminar": "cortar-aire", "aire|Desconectá el aire": "cortar-aire", "aire|Desconectá el aire al terminar": "cortar-aire", "aire|Elegí el sentido y conectá": "conectar-aire", "aire|Enchufá la pieza al acople": "conectar-aire",
    "aire|Entre 50 y 70 PSI": "regulador", "aire|Sin presión en la línea": "cortar-linea", "aire|Vaciá el tanque": "vaciar-tanque", "aire|Conectala sin presión": "acople", "aire|Apretalo derecho en la válvula": "*", "aire|Apretá el pico en la válvula": "*",
    "cinta|Teflón en la rosca": "teflon", "cinta|Teflón y apretá": "teflon", "apretar|Apretá con llave": "apretar-llave", "apretar|Un lado en la manguera y otro en la herramienta": "apretar-llave", "agua|Probá con agua y jabón": "jabon",
    "ojo|Mirá la flecha": "flecha-*", "ojo|Mirá que sea la misma rosca": "misma-rosca", "agua|Vaciá el agua seguido": "purgar-*", "ojo|Cerca de la herramienta": "*", "aceite|Cargá aceite para neumáticas": "aceite-lubricador", "bien|Rellenalo antes de que se vacíe": "aceite-lubricador",
    "presion|Girá la perilla de a poco": "*", "presion|Inflá de a poco": "*", "presion|Leé el número": "*", "presion|Probá que corte solo": "*", "ojo|Con la rueda fría": "tapita", "ojo|Mirá la presión que lleva": "manometro", "bien|Poné la tapita": "tapita",
    "ojo|Revisala antes de usarla": "revisar-*", "mano|Desplegala sin nudos": "*", "caja|Soltá el aire y enrollala": "*", "caja|Soltá el aire y enrollala#manguera-desplegar": "manguera-enrollar",
    # aceite y grasa
    "aceite|Dos gotas de aceite por día": "aceite", "aceite|Una gota de aceite": "aceite", "aceite|Una gota de aceite@poda": "aceitar-*", "aceite|Una gota de aceite@pinza": "aceitar-*", "aceite|Una gota de aceite@clipeadora-manual": "aceitar-*",
    "aceite|Limpiá la savia y aceitá": "aceitar-*", "aceite|Limpiá y aceitá": "aceitar-*", "aceite|Secala y cerrala": "aceitar-*", "balde|Cargá la grasa": "cargar-grasa", "apretar|Encajá la punta derecha": "*", "apretar|Limpiá y encajá la punta": "*",
    "agua|Limpiá el alemite": "*", "bien|Limpiá lo que sobra": "*",
    # lavar
    "agua|Desarmá, lavá y secá": "lavar-piezas", "agua|Desarmá, lavá y secá@picadora-manual": "lavar-cuchilla", "agua|Desarmá, lavá y secá@mezcladora-manual": "lavar-paletas", "agua|Desarmá, lavá y secá@hamburguesas": "lavar-molde",
    "agua|Lavala antes de que se seque la masa": "lavar-piezas", "agua|Lavala apenas terminás": "lavar-revocadora", "agua|Lavala enseguida": "lavar-*", "agua|Lavala enseguida@cortadora-papas": "lavar-reja", "agua|Lavala enseguida@textura": "lavar-textura",
    "agua|Lavala y secala": "lavar-pinza", "agua|Lavalo al terminar": "*", "agua|Lavá la pistola de pintar": "lavar-pintar-gravedad", "agua|Lavá la pistola de pintar#kit-aire-succion": "lavar-pintar-succion-gris", "agua|Lavá y secá": "lavar-cuchilla", "agua|Lavá y secá#cubetear": "lavar-cubetear", "agua|Limpiala al terminar": "limpiar-*", "agua|Enjuagalo enseguida": "lavar-exprimidor", "agua|Enjuagalo enseguida#exprimir-limon": "lavar-exprimir-limon",
    "agua|Limpiá la hoja": "aceitar-*", "agua|Vaciala y limpiala": "limpiar-deposito", "agua|Desinfectala con alcohol": "desinfectar-*", "agua|Desinfectá la hoja": "desinfectar-*",
    # gastronomía
    "d:picadora|Primero la cuchilla, después el disco": "armar-cuchilla", "ojo|Usalas siempre en pareja": "cuchilla-gira", "carne|Carne en tiras y bien fría": "carne-tiras", "manija|Girá parejo": "*", "manija|Girá la manija": "*",
    "balde|Sumá los condimentos": "condimentar-*", "carne|Papel, carne y otro papel": "hamburguesa-poner", "carne|Poné la carne": "hamburguesa-poner", "manija|Bajá la palanca hasta el fondo": "*", "manija|Bajá la palanca hasta el fondo@hamburguesas": "hamburguesa-bajar",
    "bien|Subila y sacala con el papel": "hamburguesa-sacar", "carne|Poné el bife por arriba": "*", "carne|Soltá el bife por arriba": "*", "ojo|Pasalo dos veces": "*", "mano|Prendela y deslizá el carro": "*", "hilo|Poné el rollo de hilo en la rueda": "poner-hilo",
    "cuchilla|Poné la cuchilla y ajustala": "*", "manija|Poné la papa y bajá la palanca": "*", "cuchilla|Poné el disco": "*", "bien|Probá con poco": "*", "balde|Queso duro, pan seco o chocolate": "*", "cuchilla|Cortá la fruta al medio": "cortar-fruta",
    "manija|Ponela y bajá la palanca": "*", "bien|Sacá la cáscara": "*", "bolsa|Poné la tripa": "tripa", "caja|Guardalos secos": "guardar", "ojo|Que sea el de tu máquina": "*", "bien|Colgalo para secar": "*-secar", "mano|Ponételo sobre la ropa": "*-puesto",
    # construcción y agro
    "mano|Cerrá los mangos hasta el fondo": "*", "ojo|Mirá el anillo": "anillo", "ojo|A 5 o 10 cm y siempre moviendo": "*", "mano|Apretá una vez para tomar la cinta": "*", "cinta|Envolvé con cinta para injertos": "encintar", "cinta|Uní y encintá": "encintar",
    "cinta|Envolvé tirante": "*", "corte|Uní las dos partes": "injertar", "ojo|Revisalo": "*", "corte|Cortá las dos partes": "injertar-corte", "corte|Cortá alejándote del cuerpo": "*", "corte|Limpiá el corte": "pasta-corte", "balde|Cubrilo todo": "*", "caja|Cerrá bien el pote": "pasta-tapa",
    "corte|Cortá en diagonal": "*", "ojo|Mirá el grosor": "*", "corte|Cortá parado al costado": "cortar-costado-*", "apretar|Trabá bien el largo": "trabar-largo-*",
    # neumáticas
    "apretar|Poné el disco o la piedra": "poner-piedra", "apretar|Poné el tubo de impacto": "poner-tubo-*", "mano|Empezá la tuerca a mano": "*", "apretar|Poné el cincel": "cincel", "mano|Apoyá antes de apretar": "*", "mano|Trabajá sin forzar": "*",
    "apretar|Sacá el viejo": "*", "mano|Probá que trabe el cincel": "cincel", "apretar|Boquilla del mismo diámetro": "*", "mano|Remache hasta el fondo": "*", "balde|Arena seca y tamizada": "tamizar-arena", "ojo|Movela siempre": "*", "mano|Movela siempre": "*",
    "balde|Colá y diluí la pintura": "colar-pintura", "ojo|Probá en un cartón": "*", "mano|Pasadas parejas": "*", "balde|Cargá el material bien mezclado": "cargar-tolva", "mano|Usá una por vez": "*",
    "ojo|Fijate que sea la medida": "*", "apretar|Ponelo y ajustá": "*", "bien|Probá despacio": "*",
}


def heroe(i):
    return HEROE.get(int(i))


def paso(ver, titulo, tipo, i):
    """La clave del dibujo de ese paso, o None si el paso ya tiene video o foto real."""
    if ver[:2] in ("v:", "f:"):
        return None
    c, h = f"{ver}|{titulo}", heroe(i)
    k = PASOS.get(f"{c}#{h}") or PASOS.get(f"{c}@{tipo}") or PASOS.get(c)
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
    "picar-elec": "Ponés la carne en la bandeja y la bajás con el empujador. El motor mueve el sinfín y la carne sale picada, pareja, por el disco.",
    "picar-32": "Ponés la carne en la bandeja y la bajás con el empujador. El motor mueve el sinfín y la carne sale picada, pareja, por el disco.",
    "clipear": "La punta va en la boca y la palanca baja de una sola vez. El clip se enrosca alrededor y queda cerrado.",
    "clipear-doble": "Con cada bajada de palanca pone dos clips juntos. Se corta por el medio y quedan cerradas las dos puntas.",
    "clipear-aire": "Pisás el pedal y el aire hace la fuerza: te quedan las dos manos libres para acomodar la punta.",
    "clipear-red": "Juntás la punta de la red o la bolsa en la ranura, bajás la palanca y el clip la cierra.",
    "clipear-red-elec": "Apoyás la punta de la red o la bolsa en la boca y la máquina pone el clip.",
    "clip-cerrar": "La máquina empuja el clip alrededor de la punta y dobla las dos patitas. Queda enroscado y no se corre.",
    "pinza-tripa": "La punta de la tripa va adentro de la boca. Al apretar, el clip se cierra en redondo alrededor.",
    "anillo": "El clip entra abierto, con los dos alambres adentro. Al apretar se cierra en redondo y los deja unidos.",
    "atar": "La cinta queda estirada en la boca. La pasás por atrás del tallo y el alambre, apretás, y la atadora abrocha y corta sola.",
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
    "encintar": "La cinta se envuelve tirante alrededor de la unión y la deja cubierta, sin que entre aire ni agua.",
    "pasta": "Una capa pareja sobre el corte lo deja cubierto mientras la planta cicatriza.",
    "injertar": "Las dos partes se cortan con la misma cuchilla: una entra en la otra y calzan justo, corteza con corteza.",
    "navaja": "Se abre, corta de una sola pasada y se guarda cerrada en el mango.", "navaja-doble": "Tiene dos hojas, una curva y una recta. Abrís la que vas a usar y la otra queda guardada en el mango.", "navaja-recta": "Se abre, corta de una sola pasada y se guarda cerrada en el mango.",
    "serruchar": "El filo curvo acompaña la forma de la rama y va cortando en cada ida y vuelta.",
    "serruchar-pertiga": "El serrucho o la tijera van en la punta de la pértiga: cortás ramas altas parado en el piso.",
    "podar-altura": "Llevás la punta hasta la rama y accionás desde abajo. No hace falta subirse a una escalera.",
    "podar": "La hoja pasa al lado del gancho, como una tijera: el corte queda limpio.",
    "podar-cerco": "Las dos hojas largas emparejan el cerco de a tramos. Los mangos se estiran para llegar más lejos.",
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

# el color de fondo de cada video, para que se funda con la página; el que no está acá es amarillo
NARANJA = {"aceite-lubricador", "amolar", "anillo", "anteojos", "anteojos-casco", "anteojos-guantes", "anteojos-mascara", "anteojos-oidos", "armar-cuchilla", "cargar-grasa", "cargar-tolva", "churros", "cincel", "clip-cerrar", "conectar-aire", "cortar-linea", "cortar-metal", "cubetear", "delantal", "delantal-entero", "delantal-mangas", "encintar", "exprimir-limon", "hamburguesa-poner", "hamburguesa-sacar", "injertar-corte", "jabon", "limpiar-deposito", "mangas", "manguera-desplegar", "manguera-enrollar", "manguera-espiral", "manguera-inflador", "no-mano", "poner-hilo", "poner-piedra", "tapita", "teflon", "tripa", "vaciar-tanque"}
CREMA = {"cortar-aire", "corte-luz", "desenchufar", "lejos-fuego", "medidas-boquilla", "misma-rosca"}


def fondo(k):
    b = k.removesuffix("-puesto").removesuffix("-secar")
    return "naranja" if b in NARANJA or k.startswith(("lavar-", "desinfectar-", "no-persona-", "condimentar-", "poner-tubo-", "purgar-")) else "crema" if k in CREMA or k.startswith(("flecha-", "lejos-cables-", "revisar-")) else "amarillo"
