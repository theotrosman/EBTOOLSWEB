"""Textos de las páginas por tipo de producto (/categoria/<categoría>/<slug>).

La clave es la `key` de la subcategoría en Supabase. Una subcategoría sin texto acá igual
tiene su página, con un texto armado solo. Los datos salen de las fichas del catálogo:
si cambia un modelo, revisar que el texto siga siendo cierto.

Enlaces dentro del texto: [[s:key|texto]] tipo · [[p:12|texto]] producto · [[g:slug|texto]] guía ·
[[r:slug|texto]] rubro · [[c:key|texto]] categoría. Si el destino no existe, queda solo el texto.
"""

# Páginas de búsqueda que no son una subcategoría del panel: se arman por el nombre del producto.
EXTRA = [
    {"key": "churreras", "cat": "gastronomia", "label": "Churreras", "nombre": r"churr"},
    {"key": "cuchillas-y-discos", "cat": "gastronomia", "label": "Cuchillas y discos para picadora", "nombre": r"^cuchilla y disco"},
]

# Las otras palabras con que se busca cada cosa. Van en la página, a la vista: "También se busca como feteadora o cortafiambre."
OTROS_NOMBRES = {
    "embutidos": "máquina para embutidos, máquina para hacer chorizos o salchichera",
    "churreras": "máquina de hacer churros",
    "picadoras-de-carne-manuales-y-electricas": "máquina de picar carne o moledora",
    "cuchillas-y-discos": "repuestos de picadora o juego de corte",
    "cortadoras-de-fiambre": "feteadora, cortafiambre o máquina de cortar fiambre",
    "clipeadoras": "clipadora, engrampadora de embutidos o cerradora de bolsas",
    "pinzas-manuales": "engrampadora o grapadora de embutidos",
    "atadoras-de-embutidos": "atadora de chorizos o máquina de atar embutidos",
    "formador-de-hamburguesas": "máquina para hacer hamburguesas, hamburguesera o prensa de hamburguesas",
    "mezcladoras-de-carne": "amasadora de carne o mezcladora para chacinados",
    "peladoras-y-cortadoras-de-papas": "pelapapas industrial, cortapapas o corta papas bastón",
    "multiprocesadoras": "procesadora de verduras o cortadora de vegetales",
    "exprimidores-manuales": "exprimidor de naranjas o exprimidor manual",
    "tiernizadores": "ablandadora de carne o máquina para tiernizar milanesas",
    "delantales": "delantal de frigorífico o delantal impermeable",
    "revoque": "máquina de revocar, proyectora de revoque o tolva para revocar",
    "contencion": "engrampadora de gaviones",
    "abrochadoras": "engrampadora de alambre, grapadora o pinza para alambrar",
    "abrochadoras-neumaticas": "engrampadora o grapadora neumática de anillos",
    "poda": "podadora de mano o tijerón",
    "atado-injerto": "máquina para atar plantas o atadora de viñas",
    "serruchos-y-pertigas": "sierra de poda o serrucho para altura",
    "tijeras-de-poda-en-altura": "tijera telescópica o podadora de altura",
    "injertadora": "injertadora o navaja de injertar",
    "llaves-pistola-de-impacto": "pistola de impacto o llave neumática",
    "pistolas-para-pintar": "soplete para pintar, soplete HVLP o pistola de pintura",
    "pistolas-arenadoras": "soplete arenador o arenadora portátil",
    "martillos-demoledores": "martillo cincelador o martillo demoledor",
    "graseras-manuales-y-neumaticas": "grasera o bomba de engrase",
    "sopletes": "pistola de aire, sopladora o soplete para limpiar",
    "amoladoras": "turbineta neumática o mini amoladora",
    "kit-aire-comprimido": "juego de accesorios para compresor",
    "presostatos": "automático para compresor o llave de presión",
    "valvulas": "válvula check, válvula de retención o válvula de alivio",
    "reguladores-de-presion": "manorreductor, reductor de presión o reloj para compresor",
    "filtros": "separador de agua o filtro de humedad",
    "acoples": "enchufe rápido o conector de aire",
    "mangueras": "manguera de aire o manguera en espiral",
}

TIPOS = {
    # ------------------------------------------------------------ gastronomía
    "embutidos": {
        "slug": "embutidoras",
        "h1": "Embutidoras de chorizos, salchichas y morcillas",
        "title": "Embutidoras de chorizo manuales y eléctricas, 3 a 25 litros",
        "meta": "Embutidoras de acero inoxidable para chorizos, salchichas y morcillas: manuales de 3 a 15 litros y eléctricas de hasta 25. Envíos a todo el país.",
        "intro": [
            "Embutidoras de acero inoxidable para carnicerías, fábricas de chacinados y producción casera. Hay manuales de 3 a 15 litros, para trabajar por tandas, y eléctricas de 10, 15 y 25 litros con pedal, para producir todos los días con las dos manos libres.",
            "Como referencia, cada litro de cilindro lleva cerca de un kilo de mezcla. Si dudás entre dos tamaños, en la guía [[g:que-embutidora-comprar|qué embutidora comprar]] está cómo calcularlo.",
        ],
        "faq": [
            ("¿Qué embutidora conviene para empezar?", "Para uso casero o un emprendimiento chico alcanza con una manual de 3 a 7 litros. Si vas a embutir más de 20 kilos por día, conviene pasar a una eléctrica con pedal."),
            ("¿Con qué picos vienen?", "Traen varios picos para distintos embutidos. La cantidad y las medidas cambian según el modelo y figuran en cada ficha."),
            ("¿Sirven también para hacer churros?", "Algunos modelos verticales vienen con boquillas para churros. Están en la página de churreras."),
        ],
        "guia": "que-embutidora-comprar",
    },
    "churreras": {
        "slug": "churreras",
        "h1": "Churreras manuales",
        "title": "Churreras manuales de 3 a 15 litros con boquillas | EBTOOLS",
        "meta": "Churreras manuales verticales de acero inoxidable, de 3, 5, 10 y 15 litros, con boquillas para churros. También sirven para embutir. Envíos a todo el país.",
        "intro": [
            "Churreras verticales de acero inoxidable para churrerías, panaderías, puestos y emprendimientos. El pistón empuja la masa con presión pareja, así el churro sale del mismo grosor de principio a fin.",
            "Vienen con boquillas intercambiables y la misma máquina sirve para embutir. La de 3 litros va bien para uso familiar o eventos chicos. Las de 10 y 15 litros están pensadas para vender todos los días.",
        ],
        "faq": [
            ("¿Qué tamaño de churrera necesito?", "Para casa o eventos chicos, 3 litros. Para un puesto o una panadería que hace varias tandas, 5 o 10. Para producción diaria, 15 litros, porque se recarga menos veces."),
            ("¿La misma máquina hace chorizos?", "Sí. Son embutidoras verticales que además traen boquillas para churros."),
            ("¿De qué material son?", "De acero inoxidable de grado alimenticio, que se desarma para lavar."),
        ],
    },
    "picadoras-de-carne-manuales-y-electricas": {
        "slug": "picadoras-de-carne",
        "h1": "Picadoras de carne eléctricas y manuales",
        "title": "Picadoras de carne eléctricas y manuales N° 12, 22 y 32",
        "meta": "Picadoras de carne N° 12, 22 y 32 para carnicerías y gastronomía, eléctricas y manuales, con discos y cuchillas de repuesto. Envíos a todo el país.",
        "intro": [
            "Picadoras de carne para carnicerías, hamburgueserías, fábricas de chacinados y casas. Las eléctricas N° 12, 22 y 32 vienen con discos de 6 y 8 mm y cuchilla de acero inoxidable. Las manuales se fijan a la mesa y no necesitan electricidad.",
            "El número indica el tamaño de la boca: cuanto más alto, más grande el disco y más carne pasa por minuto. También tenemos [[s:cuchillas-y-discos|cuchillas y discos de repuesto]] N° 22, 32 y 42.",
        ],
        "faq": [
            ("¿Qué significa el número de una picadora?", "Es la medida estándar de la boca y del disco. Una N° 12 lleva un disco de unos 70 mm de diámetro, una N° 22 de unos 82 mm y una N° 32 de unos 100 mm."),
            ("¿Cuál necesito para una carnicería?", "Para mostrador se usan la N° 22 y la N° 32. La N° 12 va bien para casas y cocinas que pican poco."),
            ("¿Venden los discos y las cuchillas por separado?", "Sí, en juegos de disco y cuchilla para picadoras N° 22, 32 y 42, con distintas medidas de agujero."),
        ],
        "guia": "que-picadora-de-carne-comprar",
    },
    "cuchillas-y-discos": {
        "slug": "cuchillas-y-discos-para-picadora",
        "h1": "Repuestos para picadora de carne: discos y cuchillas",
        "title": "Discos y cuchillas para picadora de carne N° 22, 32 y 42 | EBTOOLS",
        "meta": "Juegos de disco y cuchilla autoafilables para picadora de carne N° 22, 32 y 42, de 4,5 a 12 mm, en acero inoxidable. Envíos a todo el país.",
        "intro": [
            "Juegos de disco y cuchilla de acero inoxidable, autoafilables, para picadoras de carne N° 22, 32 y 42. Se venden juntos porque trabajan apoyados uno contra el otro: un disco gastado arruina una cuchilla nueva, y al revés.",
            "Para pedir el correcto hacen falta dos datos: el número de la picadora, que suele estar grabado en la boca, y el tamaño del agujero. En la guía [[g:que-disco-de-picadora-usar|qué disco de picadora usar]] está para qué sirve cada medida.",
        ],
        "faq": [
            ("¿Tienen repuestos para una picadora N° 32?", "Sí: juegos de disco y cuchilla autoafilables, de acero inoxidable, de 6, 8, 10 y 12 mm. También hay para N° 22 y N° 42."),
            ("¿Sirven para mi marca de picadora?", "Lo que manda es el número de la picadora. Fijate también el agujero del centro del disco, porque puede cambiar entre marcas. Si dudás, mandanos una foto por WhatsApp y te decimos."),
            ("¿Qué disco uso para carne de mostrador?", "El de 6 mm es el habitual para picada de mostrador."),
            ("¿Y para chorizo o hamburguesa?", "El de 8 mm. Para chorizo con grano grueso y para grasa, 10 o 12 mm."),
            ("¿Cómo sé qué número es mi picadora?", "Suele estar grabado en el cuerpo o en la boca. Si no se lee, medí el diámetro del disco: cerca de 82 mm es N° 22, cerca de 100 mm es N° 32 y cerca de 130 mm es N° 42."),
        ],
        "guia": "que-disco-de-picadora-usar",
    },
    "cortadoras-de-fiambre": {
        "slug": "cortadoras-de-fiambre",
        "h1": "Cortadoras de fiambre eléctricas",
        "title": "Cortadoras de fiambre (feteadoras) de 220, 250 y 300 mm",
        "meta": "Cortadoras de fiambre eléctricas con disco de 220, 250 y 300 mm, de acero inoxidable, para fiambrerías, almacenes y restaurantes. Envíos a todo el país.",
        "intro": [
            "Cortadoras de fiambre eléctricas para fiambrerías, almacenes, supermercados, rotiserías y restaurantes. Tienen cuerpo de acero inoxidable, patas y manijas de aluminio, y el plato, el empujador y el portafiambre se desmontan para limpiar.",
            "La medida es el diámetro del disco. A mayor disco, piezas más grandes se pueden cortar enteras. La de 220 mm es para piezas medianas y las de 250 y 300 mm para jamones, quesos y uso intensivo.",
        ],
        "faq": [
            ("¿Qué disco conviene para una fiambrería?", "El de 300 mm es el más cómodo para jamón cocido y quesos de barra grandes. El de 250 mm alcanza para almacenes y rotiserías con menos movimiento."),
            ("¿Se puede desarmar para limpiar?", "Sí. El portafiambre, el empujador y el plato son desmontables."),
            ("¿El avance es manual o automático?", "En estos modelos el carro se mueve a mano."),
        ],
        "guia": "que-cortadora-de-fiambre-comprar",
    },
    "clipeadoras": {
        "slug": "clipeadoras",
        "h1": "Clipeadoras para embutidos, bolsas y redes",
        "title": "Clipeadoras para embutidos, bolsas y redes",
        "meta": "Clipeadoras para cerrar embutidos, bolsas y redes: manuales, dobles, neumáticas con mesa y eléctricas. También clips C506 y C508. Envíos a todo el país.",
        "intro": [
            "Clipeadoras para cerrar embutidos, bolsas de hielo, bolsas de alimentos y redes con clips de aluminio. Las manuales no necesitan energía, las neumáticas trabajan con compresor y pedal, y las eléctricas se enchufan a 220 V.",
            "Las clipeadoras dobles colocan los dos clips en la misma acción, para separar una pieza de la siguiente. También tenemos los [[c:clips|clips de repuesto]] C506 y C508.",
        ],
        "faq": [
            ("¿Qué clip lleva mi clipeadora?", "Depende de la máquina: el modelo suele estar en la placa o en el manual. Si no lo encontrás, mandanos una foto de la máquina y del clip por WhatsApp y lo identificamos."),
            ("¿Qué diferencia hay entre una clipeadora simple y una doble?", "La simple pone un clip y cierra un extremo. La doble pone dos clips juntos, así queda cerrado el final de una pieza y el comienzo de la siguiente."),
            ("¿Sirven para bolsas de hielo?", "Sí, hay modelos para bolsas y redes además de los de embutidos."),
        ],
    },
    "pinzas-manuales": {
        "slug": "pinzas-para-tripa",
        "h1": "Pinzas abrochadoras para tripa",
        "title": "Pinzas abrochadoras para tripa de salamín y chorizo | EBTOOLS",
        "meta": "Pinza abrochadora de acero inoxidable para cerrar tripas de salamín, salchicha y chorizo, y clips de repuesto. Envíos a todo el país.",
        "intro": [
            "Pinzas manuales de acero inoxidable para cerrar tripas de salamín, salchicha y chorizo. Son la opción simple para quien produce por tandas y todavía no necesita una [[s:clipeadoras|clipeadora]].",
            "La pinza viene con una caja de 1.000 clips y los repuestos se venden aparte.",
        ],
    },
    "atadoras-de-embutidos": {
        "slug": "atadoras-de-embutidos",
        "h1": "Atadoras de chorizos y embutidos",
        "title": "Atadoras de chorizos y salchichas, manual y eléctrica | EBTOOLS",
        "meta": "Atadoras de embutidos de mesa, manual y eléctrica, para atar chorizos y salchichas con hilo de algodón. Envíos a todo el país.",
        "intro": [
            "Máquinas de mesa que atan chorizos y salchichas con hilo de algodón, con el mismo largo en cada pieza. Reemplazan el atado a mano, que es lo que más tiempo se lleva después de embutir.",
            "La manual trabaja con embutidos de 15 a 52 mm de diámetro y de 20 a 280 mm de largo. La eléctrica sirve para tripa natural o artificial y está pensada para producción continua.",
        ],
        "faq": [
            ("¿Sirven para tripa natural?", "La eléctrica está indicada para tripa natural y artificial. Para la manual, consultanos según el embutido que hagas."),
            ("¿Se puede elegir el largo del chorizo?", "Sí. En la manual el largo va de 20 a 280 mm."),
        ],
    },
    "formador-de-hamburguesas": {
        "slug": "formadoras-de-hamburguesas",
        "h1": "Formadoras de hamburguesas",
        "title": "Formadoras de hamburguesas de 100 y 150 mm | EBTOOLS",
        "meta": "Formadoras de hamburguesas manuales de acero inoxidable, de 100 mm y doble de 100 y 150 mm. Más de 100 por hora. Envíos a todo el país.",
        "intro": [
            "Prensas manuales a palanca para hacer hamburguesas parejas, del mismo tamaño y peso. Con una se arman más de 100 por hora sin usar electricidad.",
            "Hay una de 100 mm de diámetro y una doble, de 100 y 150 mm, para locales que venden dos tamaños. Combinan con una [[s:picadoras-de-carne-manuales-y-electricas|picadora]] y una [[s:mezcladoras-de-carne|mezcladora]] para tener toda la preparación en el local.",
        ],
        "faq": [
            ("¿Qué medida es la hamburguesa clásica?", "La de 100 mm es la medida más común para pan de hamburguesa estándar. La de 150 mm es para panes grandes."),
            ("¿Necesita electricidad?", "No, funciona a palanca."),
        ],
    },
    "mezcladoras-de-carne": {
        "slug": "mezcladoras-de-carne",
        "h1": "Mezcladoras de carne",
        "title": "Mezcladoras de carne manuales y eléctricas, 20 a 60 litros",
        "meta": "Mezcladoras de carne de acero inoxidable de 20 a 60 litros, manuales y eléctricas, para chacinados y hamburguesas. Envíos a todo el país.",
        "intro": [
            "Mezcladoras de acero inoxidable con paletas internas, para unir carne, grasa y condimentos de manera pareja. Se usan en carnicerías, fábricas de chacinados y hamburgueserías.",
            "Van de 20 a 60 litros. Varias funcionan de las dos maneras, eléctrica y manual, así se puede seguir trabajando si se corta la luz.",
        ],
        "faq": [
            ("¿Qué tamaño necesito?", "Una mezcladora rinde mejor sin llenarla del todo. Elegí un tamaño algo mayor que la tanda que preparás habitualmente."),
            ("¿Para qué se usa además de chorizos?", "Para hamburguesas, albóndigas, rellenos y cualquier preparación donde el condimento tenga que quedar repartido parejo."),
        ],
    },
    "peladoras-y-cortadoras-de-papas": {
        "slug": "peladoras-y-cortadoras-de-papas",
        "h1": "Peladoras de papas industriales y cortadoras de bastón",
        "title": "Peladoras de papas industriales de 5 a 20 kg y cortadoras",
        "meta": "Peladoras de papas industriales de 5, 10, 15 y 20 kg por ciclo y cortadoras de papas bastón con cuchillas de 8, 10 y 14 mm. Envíos a todo el país.",
        "intro": [
            "Peladoras de papas para restaurantes, rotiserías, comedores, hoteles y casas de comida. Pelan de 5 a 20 kg por ciclo, y cada ciclo lleva entre 2 y 4 minutos contando la carga y la descarga.",
            "Las cortadoras de bastón son manuales, con cuerpo de aluminio y cuchillas intercambiables de 8, 10 y 14 mm. Hay una que además corta en cuña.",
        ],
        "faq": [
            ("¿Cuántas papas pela por hora?", "Con 15 kg por ciclo y 3 a 4 minutos por ciclo, son entre 225 y 300 kg por hora de trabajo continuo."),
            ("¿Qué bastón es el de la papa frita clásica?", "El de 10 x 10 mm es el más usado. El de 8 mm queda más crocante y el de 14 mm es para papa rústica."),
            ("¿Necesitan conexión de agua?", "Los modelos con inyección de agua lavan la papa mientras la pelan y se conectan a la red. Consultanos por la instalación del modelo que te interese."),
        ],
        "guia": "que-peladora-de-papas-comprar",
    },
    "multiprocesadoras": {
        "slug": "multiprocesadoras-industriales",
        "h1": "Multiprocesadoras industriales de verduras",
        "title": "Multiprocesadoras industriales de 5 y 7 discos | EBTOOLS",
        "meta": "Multiprocesadoras industriales de 550 W con 5 y 7 discos para cortar y rallar verduras, quesos y más. También discos para cubetear. Envíos a todo el país.",
        "intro": [
            "Procesadoras de verduras de 550 W para restaurantes, rotiserías, viandas y comedores. Cortan en rodajas y rallan verduras, hortalizas, quesos y chocolate cambiando el disco.",
            "Vienen con 5 o 7 discos y tienen traba de seguridad. También se vende por separado el juego de discos para cubetear de 10 x 10 mm.",
        ],
        "faq": [
            ("¿Corta en cubos?", "Con el juego de discos para cubetear, que se vende aparte, corta cubos de 10 x 10 mm."),
            ("¿Qué diferencia hay entre la de 5 y la de 7 discos?", "La cantidad de cortes incluidos. Las dos tienen motor de 550 W."),
        ],
    },
    "exprimidores-manuales": {
        "slug": "exprimidores-de-citricos",
        "h1": "Exprimidores de cítricos a palanca",
        "title": "Exprimidores de cítricos a palanca | EBTOOLS",
        "meta": "Exprimidores de cítricos manuales a palanca, de acero inoxidable y reforzados con reductor de fuerza, para bares y casas. Envíos a todo el país.",
        "intro": [
            "Exprimidores manuales a palanca para bares, cafeterías, barras de tragos y casas. Sacan el jugo de naranjas, pomelos y limones de una sola bajada y no dependen de un motor.",
            "Para un bar que exprime todo el día conviene el reforzado de fundición de acero, que tiene un reductor para hacer menos fuerza.",
        ],
    },
    "tiernizadores": {
        "slug": "tiernizadores-de-carne",
        "h1": "Tiernizadores de carne",
        "title": "Tiernizadores de carne para milanesas, manual y eléctrico | EBTOOLS",
        "meta": "Tiernizadores de carne con rodillos de cuchillas, manual y eléctrico, para milanesas y bifes más tiernos. Acero inoxidable. Envíos a todo el país.",
        "intro": [
            "Tiernizadores con rodillos de cuchillas que cortan las fibras de la carne sin deshacer el bife. Se usan en carnicerías, rotiserías y casas de comida para milanesas, bifes y cortes duros.",
            "Hay uno manual a manija y uno eléctrico para cuando se pasan muchos kilos por día. La carne tiernizada también toma mejor el adobo.",
        ],
        "faq": [
            ("¿Qué cortes se pueden pasar?", "Bifes sin hueso para milanesa y cortes duros como nalga, bola de lomo o paleta."),
            ("¿Conviene el manual o el eléctrico?", "El manual alcanza para casas y poca cantidad. Para una carnicería o una rotisería que prepara milanesas todos los días conviene el eléctrico."),
        ],
    },
    "delantales": {
        "slug": "delantales-de-carnicero",
        "h1": "Delantales impermeables para carnicería",
        "title": "Delantales impermeables para carnicero y lavadero, en TPU",
        "meta": "Delantales impermeables de TPU para carnicería, frigorífico, lavadero y lubricentro, con y sin mangas, en talles de hombre y mujer. Envíos a todo el país.",
        "intro": [
            "Delantales de TPU de 0,3 mm, impermeables y resistentes a grasas y aceites. Son livianos, se limpian con agua y no se endurecen con el frío ni con el uso.",
            "Hay modelos con y sin mangas, de 120 x 90 cm y 110 x 80 cm, y uno negro para lavaderos y lubricentros. Las mangas también se venden sueltas.",
        ],
        "faq": [
            ("¿Qué es el TPU?", "Poliuretano termoplástico: un material flexible e impermeable que resiste agua, grasas y aceites."),
            ("¿Qué medida elijo?", "120 x 90 cm es la medida de hombre y 110 x 80 cm la de mujer."),
        ],
    },
    # ------------------------------------------------------------ construcción
    "revoque": {
        "slug": "revocadoras-neumaticas",
        "h1": "Revocadoras neumáticas",
        "title": "Revocadoras neumáticas para revoque fino y grueso",
        "meta": "Revocadoras neumáticas de acero inoxidable para pared y techo, con 4 salidas de 18 mm. Funcionan con compresor de 200 litros. Envíos a todo el país.",
        "intro": [
            "Revocadoras neumáticas para proyectar revoque fino, grueso y mortero en paredes, medianeras y cielorrasos. Se cargan directo del balde y no necesitan mezclas especiales.",
            "Tienen tolva de acero inoxidable y 4 salidas de 18 mm. Trabajan con un compresor de 200 litros y 2 a 3 HP, a una presión de 3 a 6 bar. Cómo elegir el compresor está en la guía [[g:revocadora-neumatica-que-compresor-necesita|qué compresor necesita una revocadora]].",
        ],
        "faq": [
            ("¿Qué compresor necesita?", "Recomendamos uno de 200 litros y 2 a 3 HP, según el modelo, con regulador de presión para que el espesor quede parejo."),
            ("¿La de pared sirve para techo?", "Conviene usar la de cada superficie, porque cambia el ángulo de salida. Si hacés las dos cosas, hay un modelo doble para pared y techo."),
            ("¿Qué mezcla lleva?", "La misma mezcla de revoque que se aplica a mano, bien batida y sin piedras que tapen las salidas."),
        ],
        "guia": "revocadora-neumatica-que-compresor-necesita",
    },
    "contencion": {
        "slug": "abrochadoras-para-gaviones",
        "h1": "Abrochadoras para gaviones",
        "title": "Abrochadoras para armar y cerrar gaviones | EBTOOLS",
        "meta": "Abrochadoras manuales y neumáticas para armar y cerrar gaviones, con clips galvanizados de 3 mm. Envíos a todo el país.",
        "intro": [
            "Abrochadoras para armar gaviones y cerrar sus tapas con clips de alambre de 3 mm, en lugar de atar a mano con alambre. Hay una pinza manual y una neumática para obras grandes.",
            "Las dos usan clips con baño anticorrosivo y cargador de 50. Si es tu primera obra, la guía [[g:que-es-un-gavion|qué es un gavión y cómo se arma]] explica el proceso.",
        ],
        "guia": "que-es-un-gavion",
    },
    "abrochadoras": {
        "slug": "abrochadoras-manuales",
        "h1": "Abrochadoras manuales para paneles, cercos y alambrados",
        "title": "Pinzas abrochadoras para paneles y alambrados | EBTOOLS",
        "meta": "Pinzas abrochadoras manuales para paneles de telgopor y malla, cercos, alambrados y jaulas, con clips incluidos. Envíos a todo el país.",
        "intro": [
            "Pinzas para unir alambre con clips en lugar de atar a mano. Una es para paneles de telgopor y malla tipo Cassaforma, Diedra o Concrehouse. La otra es para cercos, alambrados, invernaderos, jaulas y bolsas de hielo.",
            "Las dos vienen con clips incluidos y los repuestos se venden aparte.",
        ],
    },
    "abrochadoras-neumaticas": {
        "slug": "abrochadoras-neumaticas",
        "h1": "Abrochadoras neumáticas para paneles, jaulas y colchones",
        "title": "Abrochadoras neumáticas para paneles, jaulas y colchones | EBTOOLS",
        "meta": "Abrochadoras neumáticas de anillos para paneles de construcción, jaulas, concertinas y fábricas de colchones. Trabajan a 5-6 bar. Envíos a todo el país.",
        "intro": [
            "Abrochadoras de anillos para paneles de construcción, colocación de concertinas, armado de jaulas, fábricas de colchones y cierre de bolsas. Trabajan con aire comprimido a 5 o 6 bar y cargan 100 anillos.",
            "Hay un modelo estándar y uno de pico largo para llegar a lugares de difícil acceso.",
        ],
        "faq": [
            ("¿Qué compresor hace falta?", "Gastan poco aire, cerca de medio litro por golpe, así que funcionan con un compresor chico que mantenga de 5 a 6 bar."),
            ("¿Venden los clips?", "Sí, en cajas de 10.000 unidades."),
        ],
    },
    # ------------------------------------------------------------ agro
    "poda": {
        "slug": "tijeras-de-podar",
        "h1": "Tijeras de podar y tijerones extensibles",
        "title": "Tijeras de podar de mano y extensibles | EBTOOLS",
        "meta": "Tijeras de podar bypass de mano, tijerones extensibles de yunque hasta 1 metro y tijeras para cercos. Envíos a todo el país.",
        "intro": [
            "Tijeras de podar para viñas, frutales, jardines y mantenimiento. Las de mano son tipo bypass, con filo con baño de titanio y traba de seguridad. Los tijerones de yunque se extienden de 69 cm a 1 metro y cortan ramas de hasta 45 o 50 mm.",
            "Si no sabés cuál te conviene, en la guía [[g:tijera-de-podar-bypass-o-yunque|bypass o yunque]] está la diferencia. Para ramas altas, mirá las [[s:tijeras-de-poda-en-altura|tijeras de poda en altura]].",
        ],
        "guia": "tijera-de-podar-bypass-o-yunque",
    },
    "atado-injerto": {
        "slug": "atadoras-de-vides-y-tomates",
        "h1": "Atadoras de vides, tomates y hortalizas",
        "title": "Atadora de tomates, vides y hortalizas con cinta y clips | EBTOOLS",
        "meta": "Atadora manual para tutorar tomates, vides, kiwis y hortalizas con cinta y clips, y cajas de 10.000 clips de repuesto. Envíos a todo el país.",
        "intro": [
            "Atadora manual para sujetar plantas a la guía o al alambre con cinta y clip. Se usa en tomate, vid, berenjena, kiwi, chaucha y ají. Abre, abraza el tallo y cierra en un solo movimiento.",
            "Con esta herramienta una persona hace el trabajo de unas cuatro atando con totora. Los clips de repuesto vienen en cajas de 10.000.",
        ],
    },
    "serruchos-y-pertigas": {
        "slug": "serruchos-y-pertigas",
        "h1": "Serruchos de poda y pértigas",
        "title": "Serruchos de poda curvos y pértigas extensibles | EBTOOLS",
        "meta": "Serrucho de poda curvo para ramas altas y pértiga de acero extensible hasta 2,45 m. Envíos a todo el país.",
        "intro": [
            "Serrucho curvo de poda con punta en gancho, para usar solo o montado en una pértiga de 25 mm, y pértiga de acero que se extiende de 1,40 a 2,45 metros. Juntos permiten cortar ramas altas desde el piso, sin escalera.",
        ],
    },
    "tijeras-de-poda-en-altura": {
        "slug": "tijeras-de-poda-en-altura",
        "h1": "Tijeras de poda en altura",
        "title": "Tijeras de poda en altura extensibles hasta 3 metros | EBTOOLS",
        "meta": "Tijeras extensibles de aluminio para podar y cosechar en altura, de 1,68 m y 3,10 m. Envíos a todo el país.",
        "intro": [
            "Tijeras extensibles de aluminio para podar y cosechar desde el piso. Una llega a 1,68 metros y la otra a 3,10. Las dos se traban en cinco largos y cortan ramas de hasta 18 mm.",
        ],
    },
    "injertadora": {
        "slug": "herramientas-para-injertar",
        "h1": "Herramientas para injertar",
        "title": "Tijeras y navajas para injertar, cinta y pasta | EBTOOLS",
        "meta": "Tijeras injertadoras con cuchillas U, V y Omega, navajas para injertar, cinta y pasta cicatrizante. Envíos a todo el país.",
        "intro": [
            "Todo para injertar vid, frutales y ornamentales: tijeras injertadoras con cuchillas U, V y Omega, navajas de acero inoxidable, cinta plástica y pasta cicatrizante.",
            "La tijera hace el mismo corte en la púa y en el pie, así las dos partes encajan. La cinta sostiene la unión y la pasta protege el corte.",
        ],
        "faq": [
            ("¿Qué corte conviene, Omega, U o V?", "El Omega traba las dos partes y es muy usado en vid. El U y el V son más simples y sirven para frutales y ornamentales."),
            ("¿Se puede usar en madera seca?", "No. Las tijeras injertadoras son para madera verde; en madera seca o vieja se arruina el filo."),
        ],
    },
    # ------------------------------------------------------------ neumáticas
    "llaves-pistola-de-impacto": {
        "slug": "llaves-de-impacto-neumaticas",
        "h1": "Llaves de impacto neumáticas",
        "title": "Llaves y pistolas de impacto para gomería y camión",
        "meta": "Llaves de impacto neumáticas de 1/2 para industria y gomería, y para camiones con 2.200 Nm. Con tubos y estuche según el modelo. Envíos a todo el país.",
        "intro": [
            "Llaves de impacto neumáticas para talleres, gomerías, industrias y transporte. Hay una de bajo torque para trabajos livianos, una de 1/2 pulgada y 680 Nm para gomería, y una para camiones de 2.200 Nm con tubos de 30 y 32 mm.",
            "Cada una pide un compresor distinto. En la guía [[g:que-llave-de-impacto-comprar|qué llave de impacto comprar]] están los datos para elegir.",
        ],
        "faq": [
            ("¿Cuál sirve para una gomería?", "La de 1/2 pulgada con doble martillo y 680 Nm, pensada para autos y camionetas en uso intensivo. La de bajo torque no es apta para gomería."),
            ("¿Qué compresor necesito?", "Para la de gomería recomendamos 3 HP o más y una manguera de 10 mm interior."),
        ],
        "guia": "que-llave-de-impacto-comprar",
    },
    "pistolas-para-pintar": {
        "slug": "pistolas-para-pintar",
        "h1": "Pistolas para pintar con compresor",
        "title": "Pistolas para pintar por gravedad, succión y HVLP | EBTOOLS",
        "meta": "Pistolas para pintar con compresor: gravedad, succión, HVLP, para retoques y con tolva para revestimientos. Envíos a todo el país.",
        "intro": [
            "Pistolas para pintar con compresor, para talleres de chapa y pintura, carpinterías, herrerías y obra. Hay de gravedad, de succión, HVLP, una de retoques con pico de 0,8 mm y una con tolva de 5 litros para látex y revestimiento texturado.",
            "Qué pico y qué sistema usar para cada trabajo está en la guía [[g:pistola-de-pintar-gravedad-succion-o-hvlp|gravedad, succión o HVLP]].",
        ],
        "faq": [
            ("¿Qué significa HVLP?", "Alto volumen y baja presión, por sus siglas en inglés. Pinta con menos niebla y desperdicia menos pintura."),
            ("¿Qué compresor necesito?", "Depende de la pistola. La de tolva consume 240 litros por minuto y pide un compresor de 50 litros o más. La de retoques y las de gravedad gastan menos."),
        ],
        "guia": "pistola-de-pintar-gravedad-succion-o-hvlp",
    },
    "pistolas-arenadoras": {
        "slug": "pistolas-arenadoras",
        "h1": "Pistolas arenadoras",
        "title": "Pistolas arenadoras neumáticas para compresor",
        "meta": "Pistolas arenadoras neumáticas con manguera o con depósito, para sacar óxido y pintura vieja y grabar vidrio. Envíos a todo el país.",
        "intro": [
            "Pistolas arenadoras para sacar óxido, pintura vieja y carbón, y para grabar vidrio. Hay modelos con manguera, que aspiran el abrasivo de un recipiente, y uno con depósito, más cómodo para piezas chicas.",
            "Se conectan al compresor. Al usarlas hay que trabajar con máscara para polvo, antiparras y guantes, y en un lugar ventilado.",
        ],
    },
    "martillos-demoledores": {
        "slug": "martillos-neumaticos",
        "h1": "Martillos neumáticos",
        "title": "Martillos neumáticos con cinceles de 150 y 190 mm | EBTOOLS",
        "meta": "Martillos neumáticos con juego de 4 cinceles y estuche, y resortes de repuesto, para chapa, demolición liviana y soldaduras. Envíos a todo el país.",
        "intro": [
            "Martillos neumáticos de mano con cinceles de 150 y 190 mm, para cortar chapa, sacar soldaduras y remaches, picar revoque y hacer demolición liviana. También tenemos el resorte de repuesto.",
            "Trabajan a 90 PSI con entrada de 1/4. Unas gotas de aceite en la entrada de aire antes de usarlos alargan la vida de la herramienta.",
        ],
    },
    "graseras-manuales-y-neumaticas": {
        "slug": "engrasadoras",
        "h1": "Engrasadoras neumáticas y manuales",
        "title": "Engrasadoras neumáticas y manuales de 400 cc | EBTOOLS",
        "meta": "Engrasadoras neumáticas y manuales de 400 cc para talleres, campo, camiones y maquinaria. Con pico flexible según el modelo. Envíos a todo el país.",
        "intro": [
            "Engrasadoras de 400 cc para talleres, campo, camiones y mantenimiento de fábrica. Hay manuales a palanca, neumáticas y una que funciona de las dos maneras.",
            "La neumática trabaja con entrada de 1/4 y ahorra esfuerzo cuando hay que engrasar muchos puntos seguidos.",
        ],
    },
    "sopletes": {
        "slug": "pistolas-para-sopletear",
        "h1": "Pistolas para sopletear",
        "title": "Pistolas para sopletear, pico corto y largo | EBTOOLS",
        "meta": "Pistolas de sopletear con aire comprimido, de pico corto y largo, con acople rápido. Envíos a todo el país.",
        "intro": [
            "Pistolas de aire para sopletear piezas, filtros, máquinas y mesas de trabajo. El pico corto es el de uso general y el largo llega a rincones y agujeros profundos. Hay un modelo que trae los dos.",
            "Varias vienen con acople rápido de 1/4 tipo americano, el más usado en Argentina.",
        ],
    },
    "amoladoras": {
        "slug": "amoladoras-neumaticas",
        "h1": "Amoladoras neumáticas",
        "title": "Amoladoras neumáticas recta y cortadora de 3 pulgadas | EBTOOLS",
        "meta": "Amoladora recta neumática de 1/4 para matricería y amoladora cortadora para disco de 3 pulgadas. Envíos a todo el país.",
        "intro": [
            "Amoladoras neumáticas compactas para taller y matricería. La recta usa puntas de 1/4 para rebajar y terminar en lugares chicos. La cortadora lleva disco de 3 pulgadas, gira a 20.000 rpm y pesa 770 gramos.",
            "Las dos trabajan a 90 PSI con entrada de 1/4.",
        ],
    },
    "kit-aire-comprimido": {
        "slug": "kits-para-compresor",
        "h1": "Kits de accesorios para compresor",
        "title": "Kits de 5 piezas para compresor de aire | EBTOOLS",
        "meta": "Kits de 5 accesorios para compresor: pistola de pintar, inflador, manguera y pistola de limpieza. Envíos a todo el país.",
        "intro": [
            "Kits de 5 piezas para empezar a usar un compresor: pistola de pintar, pistola de limpieza, inflador y manguera espiralada con acoples rápidos. Uno trae la pistola de pintar por gravedad y el otro por succión.",
        ],
    },
    # ------------------------------------------------------------ repuestos de compresor
    "presostatos": {
        "slug": "presostatos-para-compresor",
        "h1": "Presostatos para compresor",
        "title": "Presostatos para compresor 220 V y 380 V, 1 y 4 vías",
        "meta": "Presostatos automáticos para compresor de aire: 220 V de 1 y 4 vías y 380 V trifásico. Hasta 175 PSI. Envíos a todo el país.",
        "intro": [
            "Presostatos automáticos para compresores de aire. El presostato arranca el motor cuando baja la presión del tanque y lo corta cuando llega al máximo. Hay de 220 V, de 1 y de 4 vías, y uno trifásico de 380 V.",
            "Son universales. Para pedir el correcto alcanza con mirar la tensión del motor y cuántas roscas tiene el que vas a cambiar: está explicado en la guía [[g:que-presostato-lleva-mi-compresor|qué presostato lleva mi compresor]].",
        ],
        "faq": [
            ("¿Qué diferencia hay entre 1 vía y 4 vías?", "El de 1 vía tiene una sola conexión, la del tanque. El de 4 vías suma salidas para manómetro, salida de aire y válvula de seguridad en el mismo cuerpo."),
            ("¿Sirve para cualquier marca?", "Sí, son universales. Hay que respetar la tensión, la potencia del motor y la cantidad de vías."),
            ("Mi compresor pierde aire por el presostato, ¿lo tengo que cambiar?", "No siempre. Si pierde con el motor parado, muchas veces la falla está en la válvula antirretorno."),
        ],
        "guia": "que-presostato-lleva-mi-compresor",
    },
    "valvulas": {
        "slug": "valvulas-para-compresor",
        "h1": "Válvulas para compresor",
        "title": "Válvulas antirretorno y de seguridad para compresor | EBTOOLS",
        "meta": "Válvulas antirretorno de bronce, de seguridad de 1/4 y canillas de salida para compresores de aire de 25 a 150 litros. Envíos a todo el país.",
        "intro": [
            "Válvulas de repuesto para compresores de aire: antirretorno de bronce, de seguridad calibrada con rosca de 1/4 y canilla de salida.",
            "La antirretorno deja pasar el aire hacia el tanque y no lo deja volver. Cuando falla, el compresor [[g:compresor-pierde-aire-por-el-presostato|pierde aire por el presostato]] con el motor parado. La de seguridad libera presión si el presostato no corta y nunca se tiene que anular.",
        ],
        "guia": "compresor-pierde-aire-por-el-presostato",
    },
    "reguladores-de-presion": {
        "slug": "reguladores-y-manometros",
        "h1": "Reguladores de presión y manómetros",
        "title": "Reguladores de presión y manómetros para compresor | EBTOOLS",
        "meta": "Reguladores de presión de 1/4 con manómetro, manómetros y pistolas para inflar neumáticos. Envíos a todo el país.",
        "intro": [
            "Reguladores de 1/4 con manómetro, manómetros sueltos y pistolas para inflar. El regulador fija la presión que llega a la herramienta: sin él, una pistola de pintar recibe toda la presión del tanque y el acabado sale mal.",
            "Para inflar neumáticos hay pistolas con manómetro incorporado, para gomerías, talleres y estaciones de servicio.",
        ],
    },
    "filtros": {
        "slug": "filtros-para-compresor",
        "h1": "Filtros de aire para compresor",
        "title": "Filtros de humedad y trampas de agua para compresor",
        "meta": "Filtros y trampas de agua para compresor, de 1/4 y 1/2, con regulador y manómetro. Protegen pistolas y herramientas. Envíos a todo el país.",
        "intro": [
            "Filtros que separan el agua y las partículas del aire comprimido antes de que lleguen a la pistola o a la herramienta. Hay una trampa de agua de 1/4 con purga y unidades de 1/4 y 1/2 que suman regulador y manómetro.",
            "El agua se forma sola al comprimir el aire. Por qué pasa y cómo sacarla está en la guía [[g:sale-agua-del-compresor|sale agua del compresor]].",
        ],
        "guia": "sale-agua-del-compresor",
    },
    "acoples": {
        "slug": "acoples-rapidos",
        "h1": "Acoples rápidos de 1/4 para compresor",
        "title": "Acoples rápidos de 1/4 para compresor | EBTOOLS",
        "meta": "Acoples rápidos de 1/4 tipo americano para compresor y herramientas neumáticas, en kit y triple. Envíos a todo el país.",
        "intro": [
            "Acoples rápidos de 1/4 tipo americano, los más usados en Argentina, para cambiar de herramienta sin llave. El kit trae un acople hembra y cuatro machos, y el triple saca tres salidas de una sola línea.",
        ],
        "faq": [
            ("¿Qué medida de acople necesito?", "La mayoría de las herramientas neumáticas de taller usa rosca de 1/4. Si tenés dudas, mandanos una foto de la conexión por WhatsApp."),
            ("¿Qué es el tipo americano?", "Es la forma del pico que entra en el acople. Un macho americano no traba bien en una hembra de otro sistema, así que hay que usar todos del mismo tipo."),
        ],
    },
    "mangueras": {
        "slug": "mangueras-para-compresor",
        "h1": "Mangueras espiraladas para compresor",
        "title": "Mangueras para compresor espiraladas de 5 a 15 m",
        "meta": "Mangueras espiraladas para compresor de 5, 7,5 y 15 metros, con acople rápido o rosca de 1/4. Envíos a todo el país.",
        "intro": [
            "Mangueras espiraladas para compresor de 5, 7,5 y 15 metros, de 5 mm interior y 8 mm exterior. Vuelven solas a su lugar y no quedan tiradas en el piso del taller.",
            "Vienen con acople rápido tipo americano o con rosca de 1/4. Para herramientas que gastan mucho aire, como una llave de impacto de gomería, conviene una manguera de mayor diámetro.",
        ],
    },
}
