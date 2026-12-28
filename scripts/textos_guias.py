"""Guías (/guias/<slug>) y páginas por rubro (/equipamiento/<slug>).

Los enlaces se escriben igual que en textos_tipos.py. `cuerpo` es HTML propio (no viene de afuera).
Cada guía contesta una pregunta que la gente escribe en Google: la respuesta va en el primer párrafo.
Al corregir una guía, cambiar también su `fecha`.
"""

GUIAS = [
    {
        "slug": "que-picadora-de-carne-comprar",
        "h1": "Qué picadora de carne comprar: N° 12, 22 o 32",
        "title": "Picadora de carne N° 12, 22 o 32: cuál comprar | EBTOOLS",
        "meta": "Qué significa el número de una picadora de carne, cuál conviene para casa, rotisería o carnicería, y qué discos usar. Guía con medidas.",
        "corto": "Qué significa el número y cuál conviene según cuánto picás.",
        "fecha": "2026-12-24", "tipos": ["picadoras-de-carne-manuales-y-electricas", "cuchillas-y-discos"],
        "cuerpo": """
<p class="resumen">Para casa o una cocina chica alcanza con una N° 12. Para una rotisería, una hamburguesería o una carnicería de barrio, la N° 22. Para una carnicería con mucho mostrador o una fábrica de chacinados, la N° 32.</p>
<h2>Qué significa el número</h2>
<p>El número no es una marca ni un modelo. Es la medida estándar de la boca, y define el diámetro del disco. A mayor número, más carne pasa por minuto y más potencia necesita el motor.</p>
<div class="tabla"><table><thead><tr><th>Número</th><th>Disco aproximado</th><th>Uso habitual</th></tr></thead><tbody>
<tr><td>N° 12</td><td>70 mm</td><td>Casa, cocina chica, emprendimiento</td></tr>
<tr><td>N° 22</td><td>82 mm</td><td>Rotisería, hamburguesería, carnicería de barrio</td></tr>
<tr><td>N° 32</td><td>100 mm</td><td>Carnicería con mucho movimiento, chacinados</td></tr>
<tr><td>N° 42</td><td>130 mm</td><td>Frigorífico y producción industrial</td></tr>
</tbody></table></div>
<h2>Eléctrica o manual</h2>
<p>La manual se fija a la mesa y pica a manija. Es la opción más económica y funciona sin luz, pero cansa cuando son varios kilos. Tenemos manuales [[p:66|N° 12]], [[p:67|N° 22]] y [[p:79|N° 32]].</p>
<p>Si picás todos los días, conviene una eléctrica. La [[p:164|N° 12]] tiene 1.100 W, la [[p:165|N° 22]] 1.500 W y la [[p:84|N° 32]] 3 HP. Las tres trabajan con transmisión por engranaje.</p>
<h2>Qué mirar antes de comprar</h2>
<ul>
<li><b>Los kilos de la hora pico.</b> Elegí por el momento de más trabajo, no por el promedio del día.</li>
<li><b>Los discos incluidos.</b> Las eléctricas nuestras traen de 6 y 8 mm. Para otros granos, mirá [[g:que-disco-de-picadora-usar|qué disco usar]].</li>
<li><b>Los repuestos.</b> El disco y la cuchilla se gastan. Fijate que se consigan para tu número: tenemos [[s:cuchillas-y-discos|juegos para N° 22, 32 y 42]].</li>
<li><b>La instalación eléctrica.</b> Una N° 32 pide una línea acorde a su potencia. Consultalo con tu electricista.</li>
</ul>
<h2>Para que dure</h2>
<p>Pasá la carne bien fría y cortada en tiras, sin nervios largos ni huesos. No la hagas girar vacía: el disco y la cuchilla se lubrican con la misma carne y en seco se gastan. Desarmala y lavala después de cada uso, con la máquina desenchufada.</p>
""",
    },
    {
        "slug": "que-disco-de-picadora-usar",
        "h1": "Qué disco de picadora usar: medidas y para qué sirve cada una",
        "title": "Disco de picadora de carne: medidas y usos | EBTOOLS",
        "meta": "Disco de 4,5, 6, 8, 10 o 12 mm: cuál va para carne de mostrador, chorizo, hamburguesa o salame, y cómo saber si tu picadora es N° 22, 32 o 42.",
        "corto": "De 4,5 a 12 mm: cuál va para mostrador, chorizo o hamburguesa.",
        "fecha": "2026-12-24", "tipos": ["cuchillas-y-discos", "picadoras-de-carne-manuales-y-electricas"],
        "cuerpo": """
<p class="resumen">Para carne de mostrador se usa el disco de 6 mm. Para chorizo y hamburguesa, el de 8 mm. Para chorizo de grano grueso y para grasa, 10 o 12 mm. Para picado fino, 4,5 mm.</p>
<h2>Medidas y usos</h2>
<div class="tabla"><table><thead><tr><th>Agujero</th><th>Para qué se usa</th></tr></thead><tbody>
<tr><td>4,5 mm</td><td>Picado fino: rellenos, salchicha, segunda pasada</td></tr>
<tr><td>6 mm</td><td>Carne picada de mostrador</td></tr>
<tr><td>8 mm</td><td>Chorizo y hamburguesa</td></tr>
<tr><td>10 mm</td><td>Chorizo de grano grueso y grasa</td></tr>
<tr><td>12 mm</td><td>Chorizo de grano grueso, grasa y primera pasada</td></tr>
</tbody></table></div>
<h2>Cómo saber qué número es tu picadora</h2>
<p>Buscá el número grabado en la boca o en el cuerpo. Si no se lee, medí el diámetro del disco: cerca de 70 mm es N° 12, cerca de 82 mm es N° 22, cerca de 100 mm es N° 32 y cerca de 130 mm es N° 42. Medí también el agujero del centro, porque puede cambiar entre marcas.</p>
<h2>Por qué se cambian juntos el disco y la cuchilla</h2>
<p>La cuchilla corta apoyada contra la cara del disco. Con el uso, las dos piezas se asientan entre sí. Si ponés una cuchilla nueva contra un disco gastado no apoya bien, y la carne sale aplastada y caliente. Por eso los vendemos en [[s:cuchillas-y-discos|juegos de disco y cuchilla]].</p>
<h2>Señales de que ya no cortan</h2>
<ul>
<li>La carne sale pastosa o se calienta.</li>
<li>Los nervios se enroscan en la cuchilla.</li>
<li>La máquina hace más fuerza que antes con la misma carne.</li>
</ul>
<p>Antes de cambiarlos, revisá que la cuchilla no esté puesta al revés: el lado plano, el del filo, va contra el disco. Es el error más común al armarla. Hacelo siempre con la máquina desenchufada.</p>
<h2>Qué significa autoafilable</h2>
<p>Que el roce entre las dos piezas mantiene el filo mientras trabajan. Alarga la vida del juego, aunque igual se gasta. Para que funcione, la tuerca tiene que ir firme y la máquina no tiene que girar vacía.</p>
""",
    },
    {
        "slug": "que-cortadora-de-fiambre-comprar",
        "h1": "Qué cortadora de fiambre comprar: 220, 250 o 300 mm",
        "title": "Cortadora de fiambre 220, 250 o 300 mm: cuál elegir | EBTOOLS",
        "meta": "Cómo elegir una cortadora de fiambre según el tamaño de las piezas y las horas de uso, y cómo cuidar el disco. Guía para comercios y casas.",
        "corto": "Cómo elegir el disco según las piezas que cortás.",
        "fecha": "2026-12-24", "tipos": ["cortadoras-de-fiambre"],
        "cuerpo": """
<p class="resumen">Para una casa o un local que corta poco alcanza con disco de 220 mm. Para un almacén o una rotisería, 250 mm. Para una fiambrería que corta jamón cocido y quesos grandes todo el día, 300 mm.</p>
<h2>Qué cambia con el tamaño del disco</h2>
<p>El diámetro define la altura máxima de la pieza que entra. Esa altura siempre es bastante menor que el disco, porque una parte queda tapada por la protección y el eje. Con un disco chico, un jamón grande se tiene que cortar al medio antes.</p>
<div class="tabla"><table><thead><tr><th>Disco</th><th>Piezas</th><th>Dónde se usa</th></tr></thead><tbody>
<tr><td>[[p:172|220 mm]]</td><td>Salames, lomitos y quesos medianos</td><td>Casa, cafetería, cocina de restaurante</td></tr>
<tr><td>[[p:87|250 mm]]</td><td>Jamones y quesos de barra</td><td>Almacén, rotisería, sandwichería</td></tr>
<tr><td>[[p:12|300 mm]]</td><td>Piezas grandes enteras</td><td>Fiambrería, supermercado, uso intensivo</td></tr>
</tbody></table></div>
<h2>Tres datos para decidir</h2>
<ul>
<li><b>La pieza más grande que vas a cortar.</b> Medila y consultá la altura de corte del modelo.</li>
<li><b>Las horas de uso.</b> Si la máquina trabaja todo el día, conviene ir a la medida mayor.</li>
<li><b>El lugar en el mostrador.</b> Además del apoyo, contá el recorrido del carro.</li>
</ul>
<h2>Limpieza</h2>
<p>Se limpia todos los días y cada vez que se cambia de queso a fiambre. Desenchufala, llevá la regulación de espesor a cero para que el filo quede cubierto, y desmontá el plato, el empujador y el portafiambre. El disco se limpia desde el centro hacia afuera y con guante anticorte.</p>
<h2>Cuándo afilar</h2>
<p>Cuando la feta sale rota, con flecos, o hay que empujar más de lo normal. Son pasadas cortas: afilar de más gasta el disco y lo achica. Si después de afilar sigue cortando mal, puede ser momento de cambiarlo.</p>
""",
    },
    {
        "slug": "que-embutidora-comprar",
        "h1": "Qué embutidora comprar: litros, manual o eléctrica",
        "title": "Qué embutidora comprar: litros, manual o eléctrica | EBTOOLS",
        "meta": "Cuántos kilos entran en una embutidora de 3, 5, 10, 15 o 25 litros, cuándo conviene la eléctrica y qué pico usar para chorizo, salchicha o morcilla.",
        "corto": "Cuántos kilos entran por carga y cuándo conviene la eléctrica.",
        "fecha": "2026-12-24", "tipos": ["embutidos", "mezcladoras-de-carne", "atadoras-de-embutidos"],
        "cuerpo": """
<p class="resumen">Calculá un kilo de mezcla por litro. Si hacés hasta 10 kilos por vez, una manual de 3 a 7 litros alcanza. Entre 10 y 30 kilos, una manual de 10 o 15. Si embutís todos los días, una eléctrica de 10 a 25 litros con pedal.</p>
<h2>Cuántas cargas vas a hacer</h2>
<p>Lo que cansa no es embutir, es parar para recargar. Dividí los kilos que hacés por tanda por los litros de la máquina: si da más de cuatro o cinco cargas, te conviene un tamaño más grande.</p>
<div class="tabla"><table><thead><tr><th>Capacidad</th><th>Mezcla por carga</th><th>Uso</th></tr></thead><tbody>
<tr><td>3 litros</td><td>unos 3 kg</td><td>Casa y pruebas</td></tr>
<tr><td>5 a 7 litros</td><td>unos 5 a 7 kg</td><td>Emprendimiento, carneada chica</td></tr>
<tr><td>10 a 15 litros</td><td>unos 10 a 15 kg</td><td>Carnicería, producción semanal</td></tr>
<tr><td>25 litros</td><td>unos 25 kg</td><td>Fábrica de chacinados</td></tr>
</tbody></table></div>
<h2>Manual o eléctrica</h2>
<p>En la manual una mano gira la manija y la otra guía la tripa, así que muchas veces se trabaja de a dos. La [[p:100|eléctrica]] se maneja con un pedal y deja las dos manos libres: una sola persona embute y acomoda.</p>
<h2>Qué pico usar</h2>
<p>El pico tiene que entrar holgado en la tripa. Si entra forzado, la rompe. Los finos, de 15 a 19 mm, son para salchicha y chorizo de copetín. Los de 22 a 25 mm, para chorizo y morcilla.</p>
<h2>Cómo evitar el aire</h2>
<ul>
<li>Cargá la mezcla de a poco y apretala contra el fondo del cilindro.</li>
<li>Avanzá el pistón hasta que la mezcla asome por el pico antes de poner la tripa.</li>
<li>Si queda una burbuja, pinchala con una aguja fina.</li>
</ul>
<h2>Con qué se completa el equipo</h2>
<p>Una [[s:mezcladoras-de-carne|mezcladora]] reparte parejo los condimentos y una [[s:atadoras-de-embutidos|atadora]] hace todos los chorizos del mismo largo. Para fiambres y piezas grandes se usa una [[s:clipeadoras|clipeadora]].</p>
""",
    },
    {
        "slug": "que-peladora-de-papas-comprar",
        "h1": "Qué peladora de papas industrial comprar",
        "title": "Peladora de papas industrial: qué tamaño elegir | EBTOOLS",
        "meta": "Cuántos kilos por hora pela una máquina de 5, 10, 15 o 20 kg, cómo calcular la que necesitás y qué tener en cuenta para instalarla.",
        "corto": "Cuántos kilos por hora rinde cada tamaño.",
        "fecha": "2026-12-24", "tipos": ["peladoras-y-cortadoras-de-papas"],
        "cuerpo": """
<p class="resumen">Contá los kilos de papa que usás por día y elegí una máquina que los pele en menos de media hora. Para una rotisería o un bar suele alcanzar con 5 o 10 kg por ciclo. Para comedores, casas de papas fritas y catering, 15 o 20 kg.</p>
<h2>Cuánto pela cada tamaño</h2>
<p>Cada ciclo, contando la carga, el pelado y la descarga, lleva entre 2 y 4 minutos según el modelo. Tomando 4 minutos, que es el caso más lento:</p>
<div class="tabla"><table><thead><tr><th>Capacidad por ciclo</th><th>Kilos por hora</th><th>Tiempo para 100 kg</th></tr></thead><tbody>
<tr><td>5 kg</td><td>75 kg</td><td>1 hora 20 min</td></tr>
<tr><td>10 kg</td><td>150 kg</td><td>40 min</td></tr>
<tr><td>15 kg</td><td>225 kg</td><td>unos 27 min</td></tr>
<tr><td>20 kg</td><td>300 kg</td><td>20 min</td></tr>
</tbody></table></div>
<h2>Motor directo o correa</h2>
<p>En los modelos de [[p:166|motor directo]] la fuerza pasa por una caja reductora y no hay correa que patine o se corte. Trabajan más rápido y tienen menos mantenimiento.</p>
<h2>Qué prever para instalarla</h2>
<ul>
<li>Una toma de agua, porque la máquina lava la papa mientras la pela.</li>
<li>Un desagüe con rejilla o trampa, porque la cáscara sale con el agua.</li>
<li>Un toma con descarga a tierra. Es una máquina que trabaja con agua.</li>
<li>Lugar para que la puerta de descarga caiga sobre un cajón o una batea.</li>
</ul>
<h2>Cómo desperdiciar menos papa</h2>
<p>Usá papas de tamaño parejo y no la llenes de más: si no giran bien, unas quedan sin pelar y otras se gastan. Cortá el ciclo apenas salió la cáscara y terminá los ojos a cuchillo.</p>
<p>Después de pelarlas, una [[p:7|cortadora de bastón]] las deja listas para freír, con cortes de 8, 10 y 14 mm.</p>
""",
    },
    {
        "slug": "que-presostato-lleva-mi-compresor",
        "h1": "Qué presostato lleva mi compresor",
        "title": "Qué presostato lleva mi compresor: 220 o 380, vías | EBTOOLS",
        "meta": "Cómo elegir el presostato de un compresor de aire: 220 V o 380 V, 1 vía o 4 vías, potencia y presión. Qué hace y cómo se cambia.",
        "corto": "220 o 380 V, 1 o 4 vías: cómo identificar el tuyo.",
        "fecha": "2026-12-24", "tipos": ["presostatos", "valvulas"],
        "cuerpo": """
<p class="resumen">Mirá dos cosas: la tensión del motor (220 V monofásico o 380 V trifásico) y cuántas roscas tiene el presostato que vas a cambiar (1 o 4). Con eso y la potencia en HP ya podés pedir el correcto.</p>
<h2>Qué hace el presostato</h2>
<p>Es la llave automática del compresor. Prende el motor cuando la presión del tanque baja hasta un mínimo y lo apaga cuando llega al máximo. Al apagarlo suelta un poco de aire del caño, y ese soplido corto es normal: le saca carga al motor para que arranque bien la próxima vez.</p>
<h2>1. La tensión</h2>
<ul>
<li><b>220 V:</b> compresores hogareños y de taller, con enchufe común. Tenemos de [[p:105|1 vía]] y de [[p:46|4 vías]], para motores de hasta 3 HP.</li>
<li><b>380 V:</b> compresores trifásicos. Llevan un [[p:41|presostato trifásico]].</li>
</ul>
<h2>2. Las vías</h2>
<p>Las vías son las roscas de la base. El de 1 vía solo se conecta al tanque, y el manómetro y la salida de aire van en otra pieza, la [[p:47|base con regulador]]. El de 4 vías tiene todo en el mismo cuerpo: tanque, manómetro, salida de aire y válvula de seguridad.</p>
<h2>3. La presión</h2>
<p>El máximo del presostato no puede superar el del tanque, que figura en la chapa del compresor. Los nuestros llegan a 175 PSI (12 bar).</p>
<h2>Cómo cambiarlo</h2>
<ol>
<li>Desenchufá el compresor y vaciá el tanque hasta que el manómetro marque cero.</li>
<li>Sacá una foto de los cables antes de desconectarlos.</li>
<li>Desenroscá el viejo y limpiá la rosca.</li>
<li>Poné cinta de teflón en la rosca nueva, sin tapar el agujero.</li>
<li>Conectá los cables como en la foto, cargá el tanque y buscá pérdidas con agua y jabón.</li>
</ol>
<p>Si no trabajás con electricidad, dejalo en manos de un técnico. Y nunca anules la [[p:48|válvula de seguridad]]: es la que evita que el tanque explote si el presostato no corta.</p>
""",
    },
    {
        "slug": "compresor-pierde-aire-por-el-presostato",
        "h1": "El compresor pierde aire por el presostato: causa y solución",
        "title": "Compresor pierde aire por el presostato: causa y solución",
        "meta": "¿Es la válvula o el presostato? Hacé esta prueba con el compresor desenchufado y sabelo antes de comprar un repuesto. Cómo cambiarla en 5 pasos.",
        "corto": "Casi siempre es la válvula antirretorno. Cómo comprobarlo.",
        "fecha": "2026-12-24", "tipos": ["valvulas", "presostatos"],
        "cuerpo": """
<p class="resumen">Si pierde aire por el presostato con el motor parado, lo más probable es que falle la válvula antirretorno, no el presostato. Si pierde solo con el motor en marcha, la falla suele estar en la válvula de descarga del presostato.</p>
<h2>Qué es normal y qué no</h2>
<p>Un soplido corto cuando el motor se apaga es normal: el presostato vacía el caño para que el motor arranque sin carga. Si el aire sigue saliendo, hay una falla.</p>
<h2>Pierde con el motor parado</h2>
<p>La [[s:valvulas|válvula antirretorno]] está en la entrada del tanque. Deja entrar el aire y no lo deja volver. Cuando se ensucia o se gasta, el aire del tanque vuelve por el caño y sale por la descarga del presostato, así que parece que la pérdida está ahí.</p>
<p>Para comprobarlo, desenchufá el compresor con el tanque cargado y escuchá. Si el aire sale por la descarga del presostato y la presión baja, es la antirretorno.</p>
<h2>Pierde con el motor en marcha</h2>
<p>La válvula chica que tiene el presostato para descargar el caño quedó abierta. Puede ser suciedad o desgaste. Si limpiándola no cierra, se cambia el [[s:presostatos|presostato]].</p>
<h2>Pierde por la unión</h2>
<p>Pasá agua con jabón por las roscas. Si hace burbujas, hay que desarmar, limpiar y volver a poner teflón.</p>
<h2>Cómo cambiar la antirretorno</h2>
<ol>
<li>Desenchufá el compresor y vaciá el tanque por completo. No aflojes nada con presión adentro.</li>
<li>Dejalo enfriar: el caño que viene del cabezal quema.</li>
<li>Desconectá el caño del cabezal y el cañito que va al presostato.</li>
<li>Desenroscá la válvula y compará las roscas con la nueva: la del tanque, la del cabezal y la del presostato.</li>
<li>Armá con teflón y controlá las pérdidas con agua y jabón.</li>
</ol>
<p>Hay una [[p:43|chica de bronce]] y una para compresores de [[p:106|hasta 150 litros]]. Si dudás con la rosca, mandanos una foto de la tuya por WhatsApp.</p>
""",
    },
    {
        "slug": "sale-agua-del-compresor",
        "h1": "Por qué sale agua del compresor y cómo evitarla",
        "title": "Por qué sale agua del compresor y cómo evitarla | EBTOOLS",
        "meta": "El agua del compresor es humedad del aire que se condensa al comprimirse. Cómo purgar el tanque, dónde poner el filtro y cómo cuidar pistolas y herramientas.",
        "corto": "De dónde sale, cómo purgar y dónde poner el filtro.",
        "fecha": "2026-12-24", "tipos": ["filtros", "reguladores-de-presion"],
        "cuerpo": """
<p class="resumen">Es la humedad del ambiente. Al comprimir el aire, el agua que trae se condensa y queda en el tanque. No es una falla: se resuelve purgando el tanque todos los días y poniendo un filtro cerca de la herramienta.</p>
<h2>Por qué importa</h2>
<ul>
<li>En pintura, cada gota deja un cráter o una mancha.</li>
<li>En las herramientas lava el aceite y oxida las piezas de adentro.</li>
<li>En el tanque oxida la chapa desde adentro. Es la razón más seria, porque un tanque picado puede romperse con presión.</li>
</ul>
<h2>Purgar el tanque</h2>
<p>Abajo del tanque hay un grifo. Al terminar el día, con poca presión, abrilo hasta que deje de salir agua. En días húmedos o con uso intenso, hacelo más de una vez.</p>
<h2>Poner un filtro</h2>
<p>El filtro hace girar el aire, el agua cae al vaso y se saca por la purga. Va lo más cerca posible de la herramienta y lejos del compresor, porque el aire se enfría en el recorrido y ahí termina de condensar.</p>
<ul>
<li>Para una pistola de pintar o un aerógrafo, una [[p:37|trampa de agua de 1/4]].</li>
<li>Para un puesto de trabajo, una [[p:130|unidad de 1/4]] con regulador y manómetro.</li>
<li>Para una línea con más caudal, una [[p:35|unidad de 1/2]].</li>
</ul>
<h2>Otros detalles que ayudan</h2>
<ul>
<li>Poné el compresor en un lugar fresco y ventilado.</li>
<li>Si tenés cañería fija, dale caída y sacá las bajadas desde arriba del caño, así el agua sigue de largo.</li>
<li>El filtro común saca gotas, no vapor. Para trabajos muy exigentes se suma un secador de aire.</li>
</ul>
<h2>Y el aceite</h2>
<p>El aire seco también necesita aceite en las herramientas que giran o golpean. Un [[p:38|mini lubricador]] en la línea lo dosifica solo. No lo pongas en la manguera que usás para pintar.</p>
""",
    },
    {
        "slug": "revocadora-neumatica-que-compresor-necesita",
        "h1": "Revocadora neumática: cómo funciona y qué compresor necesita",
        "title": "Revocadora neumática: qué compresor necesita | EBTOOLS",
        "meta": "Una revocadora neumática trabaja con un compresor de 200 litros y 2 a 3 HP, entre 3 y 6 bar. Cómo se usa, qué mezcla lleva y cuál va para techo.",
        "corto": "Compresor, presión, mezcla y diferencia entre pared y techo.",
        "fecha": "2026-12-24", "tipos": ["revoque"],
        "cuerpo": """
<p class="resumen">Necesita un compresor de 200 litros y 2 a 3 HP, con regulador de presión, trabajando entre 3 y 6 bar. Con un tanque más chico funciona de a ratos, porque hay que esperar que recupere presión.</p>
<h2>Cómo funciona</h2>
<p>Es una tolva de acero con mango. Se carga hundiéndola en el balde o la batea, se apoya cerca de la pared y se abre el aire. Cada salida tiene un chorro de aire detrás que empuja la mezcla y la proyecta. El material pega con fuerza y queda con buena adherencia.</p>
<h2>Datos de trabajo</h2>
<div class="tabla"><table><tbody>
<tr><td>Compresor</td><td>200 litros, 2 a 3 HP según el modelo</td></tr>
<tr><td>Presión</td><td>3 a 6 bar</td></tr>
<tr><td>Distancia a la pared</td><td>5 a 10 cm</td></tr>
<tr><td>Salidas</td><td>4, de 18 mm</td></tr>
<tr><td>Mezcla</td><td>La de siempre, sin aditivos especiales</td></tr>
</tbody></table></div>
<h2>Pared, techo o doble</h2>
<p>Cambia el ángulo de las salidas. La de [[p:134|pared]] tira hacia adelante y la de [[p:135|techo]] hacia arriba. Si hacés las dos cosas, hay una [[p:136|doble]] que sirve para pared y cielorraso.</p>
<h2>Cómo trabajar</h2>
<ol>
<li>Mojá la pared y colocá las fajas o reglas.</li>
<li>Colá la arena. Una piedra más grande que la salida la tapa.</li>
<li>Hacé la mezcla más bien blanda, que caiga de la cuchara sin chorrear.</li>
<li>Regulá la presión probando en un sector. Con mucha presión salpica y con poca se cae.</li>
<li>Pasá la regla y terminá a mano como siempre.</li>
</ol>
<p>Usá antiparras y guantes: el material rebota y el cemento irrita.</p>
<h2>Limpieza</h2>
<p>Lavala apenas terminás y también en las pausas largas. Con la mezcla fraguada adentro es muy difícil destaparla. Los modelos reforzados tienen tapones laterales que se sacan para limpiar los conductos.</p>
""",
    },
    {
        "slug": "pistola-de-pintar-gravedad-succion-o-hvlp",
        "h1": "Pistola de pintar: gravedad, succión o HVLP",
        "title": "Pistola de pintar: gravedad, succión o HVLP | EBTOOLS",
        "meta": "Diferencias entre pistolas de pintar por gravedad, succión y HVLP, qué pico usar para cada pintura y qué compresor hace falta.",
        "corto": "Diferencias, qué pico usar y qué compresor hace falta.",
        "fecha": "2026-12-24", "tipos": ["pistolas-para-pintar", "filtros"],
        "cuerpo": """
<p class="resumen">Para chapa y muebles, gravedad o HVLP. Para superficies grandes con pintura más espesa, succión. Para látex y revestimiento texturado, una con tolva. HVLP quiere decir alto volumen y baja presión, y es la que menos pintura desperdicia.</p>
<h2>Las diferencias</h2>
<ul>
<li><b>Gravedad.</b> El vaso va arriba y la pintura baja sola. Aprovecha hasta el final del vaso y trabaja con menos aire. Es la más usada en chapa y pintura.</li>
<li><b>Succión.</b> El vaso va abajo y el aire chupa la pintura. Suele cargar más y se apoya en cualquier lado, así que rinde en portones, rejas y superficies grandes.</li>
<li><b>HVLP.</b> Usa mucho aire a poca presión. Hace menos niebla y más pintura queda en la pieza. A cambio pide un compresor con buen caudal.</li>
</ul>
<h2>Qué pico usar</h2>
<div class="tabla"><table><thead><tr><th>Pico</th><th>Para qué</th></tr></thead><tbody>
<tr><td>0,8 mm</td><td>[[p:126|Retoques]] y trabajos finos</td></tr>
<tr><td>1,3 a 1,5 mm</td><td>Esmaltes, bases y barnices bien diluidos ([[p:127|HVLP de 1,4 mm]])</td></tr>
<tr><td>1,8 a 2,0 mm</td><td>Fondos, antióxidos y pinturas espesas ([[p:32|succión de 2,0 mm]])</td></tr>
<tr><td>4,5 mm</td><td>Látex, texturado y salpicrete ([[p:34|con tolva de 5 litros]])</td></tr>
</tbody></table></div>
<h2>Qué compresor hace falta</h2>
<p>Mirá el consumo de aire de la pistola en litros por minuto y compralo con lo que entrega el compresor, no con el tamaño del tanque. La de tolva, por ejemplo, gasta 240 litros por minuto y se usa con compresores de 50 litros o más.</p>
<h2>Para que quede bien</h2>
<ul>
<li>Diluí según indica el fabricante de la pintura y colala.</li>
<li>Poné un [[p:42|regulador]] en la pistola y un [[p:37|filtro de agua]] en la línea.</li>
<li>Mantené la pistola a unos 15 a 20 cm, siempre perpendicular, moviendo el brazo y no la muñeca.</li>
<li>Pisá cada pasada con la anterior hasta la mitad.</li>
<li>Limpiala enseguida: la pintura seca en el pico es la falla más común.</li>
</ul>
<p>Pintá con máscara para vapores y en un lugar ventilado, lejos del fuego.</p>
""",
    },
    {
        "slug": "que-llave-de-impacto-comprar",
        "h1": "Qué llave de impacto neumática comprar: auto, gomería o camión",
        "title": "Llave de impacto neumática: auto, gomería o camión | EBTOOLS",
        "meta": "Qué torque y qué compresor necesita una llave de impacto neumática para autos, gomería o camiones. Comparación de modelos con datos.",
        "corto": "Torque y compresor según el trabajo.",
        "fecha": "2026-12-24", "tipos": ["llaves-pistola-de-impacto", "mangueras", "acoples"],
        "cuerpo": """
<p class="resumen">Para armado y mecánica liviana alcanza con una de bajo torque. Para gomería de autos y camionetas, una de 1/2 pulgada con unos 680 Nm. Para camiones, una de más de 2.000 Nm.</p>
<h2>Comparación</h2>
<div class="tabla"><table><thead><tr><th></th><th>[[p:21|Bajo torque]]</th><th>[[p:131|Gomería]]</th><th>[[p:29|Camión]]</th></tr></thead><tbody>
<tr><td>Uso</td><td>Motos, autos, industria liviana</td><td>Autos y camionetas, uso intensivo</td><td>Camiones y maquinaria</td></tr>
<tr><td>Torque máximo</td><td>4 posiciones de regulación</td><td>680 Nm</td><td>2.200 Nm</td></tr>
<tr><td>Consumo de aire</td><td>consultar</td><td>227 l/min</td><td>14 CFM (unos 400 l/min)</td></tr>
<tr><td>Incluye</td><td>10 tubos y maletín</td><td>según publicación</td><td>Tubos de 30 y 32 mm y estuche</td></tr>
</tbody></table></div>
<p>La de bajo torque no es apta para gomería: no afloja tuercas de rueda apretadas y se arruina forzándola.</p>
<h2>El compresor y la manguera</h2>
<p>Si la llave “no tiene fuerza”, la mayoría de las veces le falta aire. Para la de gomería recomendamos un compresor de 3 HP o más y una manguera de 10 mm interior. Una espiralada de 5 mm frena el paso del aire y le quita torque.</p>
<p>La presión de trabajo se mide con la llave funcionando, no con la herramienta quieta. Si el manómetro se cae al apretar el gatillo, falta caudal.</p>
<h2>Cuidados</h2>
<ul>
<li>Unas gotas de aceite para herramientas neumáticas en la entrada de aire, todos los días.</li>
<li>Un [[s:filtros|filtro]] en la línea, para que no entre agua.</li>
<li>Tubos de impacto, que son negros y de pared gruesa. Los cromados comunes se pueden partir.</li>
<li>Antiparras y protección para los oídos.</li>
</ul>
<h2>El apriete final</h2>
<p>La llave de impacto sirve para aflojar y para acercar la tuerca. El apriete final de una rueda se hace con torquímetro, con el valor que indica el fabricante del vehículo.</p>
""",
    },
    {
        "slug": "que-es-un-gavion",
        "h1": "Qué es un gavión, para qué sirve y cómo se arma",
        "title": "Qué es un gavión, para qué sirve y cómo se arma | EBTOOLS",
        "meta": "Un gavión es una caja de malla de alambre rellena con piedra que se usa para contener suelos y proteger márgenes. Cómo se arma y se cierra paso a paso.",
        "corto": "Para qué se usa y cómo se arma y se cierra.",
        "fecha": "2026-12-24", "tipos": ["contencion"],
        "cuerpo": """
<p class="resumen">Un gavión es una caja de malla de alambre galvanizado que se llena con piedra. Se usa para hacer muros de contención, frenar la erosión y proteger márgenes de ríos y canales.</p>
<h2>Por qué se usa</h2>
<ul>
<li><b>Drena.</b> El agua pasa entre las piedras y no empuja el muro desde atrás.</li>
<li><b>Se adapta.</b> Si el terreno se mueve un poco, el gavión se deforma sin quebrarse.</li>
<li><b>Es simple.</b> Se arma en el lugar, con piedra de la zona y sin esperar que fragüe nada.</li>
</ul>
<h2>Cómo se arma</h2>
<ol>
<li>Nivelá y compactá la base.</li>
<li>Desplegá la malla, levantá los costados y uní las aristas.</li>
<li>Unite la caja a las de al lado antes de llenarla, así todo el muro trabaja junto.</li>
<li>Llená por capas de unos 30 cm. Acomodá a mano las piedras de las caras que se ven.</li>
<li>Poné tensores de alambre entre las caras opuestas en cada capa, para que no se panceen.</li>
<li>Cerrá la tapa y uní todo el borde.</li>
</ol>
<p>La piedra tiene que ser más grande que la abertura de la malla y no deshacerse con el agua. Un muro de contención lleva cálculo: la altura, la base y el drenaje los define un profesional.</p>
<h2>Atar con alambre o abrochar</h2>
<p>Las uniones se pueden hacer a mano, pasando alambre, o con clips. En una obra grande la unión es buena parte del trabajo, y ahí la abrochadora cambia el tiempo: cada clip es un apretón.</p>
<ul>
<li>La [[p:2|pinza manual]] mide 70 cm, usa clips de 3 mm y carga 50 por vez. No necesita aire ni electricidad.</li>
<li>La [[p:139|abrochadora neumática]] hace lo mismo con un gatillo y un compresor.</li>
</ul>
<p>Las dos cierran el clip en un anillo de 13 mm. Los clips tienen protección contra la corrosión, igual que la malla.</p>
""",
    },
    {
        "slug": "tijera-de-podar-bypass-o-yunque",
        "h1": "Tijera de podar bypass o yunque: cuál conviene",
        "title": "Tijera de podar bypass o yunque: diferencias | EBTOOLS",
        "meta": "La tijera bypass hace un corte limpio en ramas verdes y la de yunque corta ramas más gruesas con menos fuerza. Cuál usar en viña, frutales y jardín.",
        "corto": "Corte limpio o más fuerza: cuál va para cada rama.",
        "fecha": "2026-12-24", "tipos": ["poda", "tijeras-de-poda-en-altura", "serruchos-y-pertigas"],
        "cuerpo": """
<p class="resumen">Bypass para ramas verdes y finas, donde importa que el corte cicatrice bien. Yunque para ramas más gruesas, donde importa cortar con menos fuerza. Para poda de viña y frutales, la de mano conviene que sea bypass.</p>
<h2>La diferencia</h2>
<p>La <b>bypass</b> tiene dos hojas que se cruzan, como una tijera común. El corte es limpio y aplasta poco, así la planta cicatriza mejor.</p>
<p>La <b>yunque</b> tiene una sola hoja que baja sobre una base plana. Reparte la fuerza y corta más grosor, pero aplasta algo la rama.</p>
<h2>Cuál usar según la rama</h2>
<div class="tabla"><table><thead><tr><th>Rama</th><th>Herramienta</th></tr></thead><tbody>
<tr><td>Brotes y ramas finas</td><td>[[p:15|Tijera de mano bypass]]</td></tr>
<tr><td>Hasta 45 o 50 mm</td><td>Tijerón de yunque extensible, de [[p:150|45 mm]] o [[p:149|50 mm]]</td></tr>
<tr><td>Más gruesas</td><td>[[p:18|Serrucho curvo]]</td></tr>
<tr><td>Altas y finas, hasta 18 mm</td><td>[[p:144|Tijera en altura]], desde el piso</td></tr>
<tr><td>Cercos y arbustos</td><td>[[p:147|Tijera para cercos]] extensible</td></tr>
</tbody></table></div>
<p>Los tijerones que vendemos son para madera verde. En ramas secas o muy duras se marca la hoja: para eso va el serrucho.</p>
<h2>Cómo hacer un buen corte</h2>
<ul>
<li>Cortá en bisel, medio centímetro arriba de una yema y con la inclinación para el lado contrario.</li>
<li>En la bypass, poné la hoja que corta del lado de la planta. Así lo aplastado queda en la parte que se descarta.</li>
<li>No gires la tijera para terminar el corte. Si no pasa, usá una herramienta más grande.</li>
</ul>
<h2>Cuidado de la tijera</h2>
<p>Pasale alcohol al 70 % entre planta y planta para no llevar enfermedades. Al terminar, limpiá la savia, secala y poné una gota de aceite en el eje. En los cortes grandes se puede aplicar [[p:145|pasta cicatrizante]].</p>
""",
    },
    {
        "slug": "cuanto-aire-necesita-cada-herramienta-neumatica",
        "h1": "Cuánto aire necesita cada herramienta neumática",
        "title": "Qué compresor necesita cada herramienta neumática | EBTOOLS",
        "meta": "Tabla con el consumo y la presión de llaves de impacto, amoladoras, lijadoras, pistolas y más, y cómo saber si tu compresor alcanza.",
        "corto": "Tabla de consumo y presión, y cómo saber si tu compresor alcanza.",
        "fecha": "2026-12-25", "tipos": ["llaves-pistola-de-impacto", "amoladoras", "pistolas-para-pintar", "kit-aire-comprimido"],
        "cuerpo": """
<p class="resumen">Mirá dos datos: los litros por minuto que consume la herramienta y los que entrega tu compresor. El compresor tiene que entregar más de lo que la herramienta gasta, con un margen de alrededor del 30 %. El tamaño del tanque ayuda en trabajos cortos, pero no fabrica aire.</p>
<h2>Consumo de cada herramienta</h2>
<p>Son los datos de los modelos que vendemos. 1 CFM equivale a unos 28 litros por minuto.</p>
<div class="tabla"><table><thead><tr><th>Herramienta</th><th>Consumo</th><th>Presión</th><th>Uso</th></tr></thead><tbody>
<tr><td>[[p:30|Lijadora roto orbital]]</td><td>4 CFM (113 l/min)</td><td>90 PSI</td><td>Continuo</td></tr>
<tr><td>[[p:25|Amoladora recta]]</td><td>4 CFM (113 l/min)</td><td>90 PSI</td><td>Continuo</td></tr>
<tr><td>[[p:116|Engrasadora]]</td><td>150 l/min</td><td>30 a 150 PSI</td><td>Por golpes</td></tr>
<tr><td>[[p:132|Cizalla cortachapa]]</td><td>6 CFM (170 l/min)</td><td>90 PSI</td><td>Continuo</td></tr>
<tr><td>[[p:127|Pistola HVLP]]</td><td>119 a 201 l/min</td><td>29 a 51 PSI</td><td>Continuo</td></tr>
<tr><td>[[p:124|Pistola arenadora]]</td><td>7 CFM (198 l/min)</td><td>90 PSI</td><td>Continuo</td></tr>
<tr><td>[[p:131|Llave de impacto de gomería]]</td><td>8 CFM (227 l/min)</td><td>90 PSI</td><td>Por golpes</td></tr>
<tr><td>[[p:34|Pistola con tolva]]</td><td>240 l/min</td><td>50 a 70 PSI</td><td>Continuo</td></tr>
<tr><td>[[p:29|Llave de impacto para camión]]</td><td>14 CFM (396 l/min)</td><td>90 a 115 PSI</td><td>Por golpes</td></tr>
<tr><td>[[p:28|Amoladora de corte de 3"]]</td><td>16 CFM (453 l/min)</td><td>90 PSI</td><td>Continuo</td></tr>
</tbody></table></div>
<h2>Uso continuo o por golpes</h2>
<p>Una llave de impacto trabaja unos segundos y descansa. Ahí el tanque alcanza a recuperar presión. Una amoladora o una lijadora gastan todo el tiempo: si el compresor entrega menos de lo que piden, la presión cae y la herramienta pierde fuerza, por más grande que sea el tanque.</p>
<h2>Cuidado con el dato del compresor</h2>
<p>Muchos compresores publican el aire <b>aspirado</b>, que es mayor que el que de verdad sale por la manguera. Buscá el caudal <b>entregado</b> o efectivo. Si solo figura el aspirado, contá con bastante menos.</p>
<h2>Si la herramienta no rinde</h2>
<ul>
<li><b>Medí la presión con la herramienta funcionando</b>, no en reposo. Si baja mucho, falta caudal.</li>
<li><b>Revisá la manguera.</b> Una muy fina o muy larga frena el aire. Lo explicamos en [[g:que-manguera-y-acople-lleva-mi-compresor|qué manguera y acople lleva tu compresor]].</li>
<li><b>Buscá pérdidas</b> con agua y jabón en los acoples.</li>
<li><b>Lubricala.</b> En [[g:como-lubricar-herramientas-neumaticas|esta guía]] contamos cómo y cada cuánto.</li>
</ul>
""",
    },
    {
        "slug": "que-manguera-y-acople-lleva-mi-compresor",
        "h1": "Qué manguera y acople lleva tu compresor",
        "title": "Qué manguera y acople lleva mi compresor de aire | EBTOOLS",
        "meta": "Acople tipo americano, roscas de 1/4, manguera espiralada o recta y qué diámetro interior usar para que la herramienta no pierda fuerza.",
        "corto": "Tipo americano, roscas de 1/4 y qué diámetro usar.",
        "fecha": "2026-12-25", "tipos": ["acoples", "mangueras"],
        "cuerpo": """
<p class="resumen">En la Argentina lo más común es el acople rápido tipo americano con rosca de 1/4". Para sopletear, inflar o retocar alcanza con una manguera de 5 mm de diámetro interior. Para llaves de impacto, amoladoras y martillos conviene una de 8 a 10 mm, porque una más fina frena el aire.</p>
<h2>Cómo reconocer el acople</h2>
<p>El acople rápido tiene dos partes. La hembra lleva el anillo que se corre y va del lado del compresor, porque cierra el paso cuando desconectás. El macho es la punta y va en cada herramienta. Hay varios sistemas que se parecen pero no encajan entre sí, así que no mezcles tipos: si el macho entra flojo o pierde, son de sistemas distintos.</p>
<h2>Rosca macho o rosca hembra</h2>
<p>Además de ser macho o hembra como acople, cada pieza tiene una rosca del otro lado. Fijate cómo termina la herramienta:</p>
<ul>
<li>Si la herramienta tiene la rosca por dentro, necesitás un acople con <b>rosca macho</b>.</li>
<li>Si la rosca sobresale, necesitás uno con <b>rosca hembra</b>.</li>
</ul>
<p>El [[p:39|kit de acoples de 1/4"]] trae de los dos tipos. En todas las roscas poné cinta de teflón, en el sentido en que se enrosca, sin tapar el agujero.</p>
<h2>Espiralada o recta</h2>
<p>La espiralada se recoge sola y no queda en el piso: es cómoda en un banco de trabajo. La recta tiene menos resistencia al paso del aire y va mejor para distancias largas y herramientas que gastan mucho.</p>
<div class="tabla"><table><thead><tr><th>Trabajo</th><th>Manguera</th></tr></thead><tbody>
<tr><td>Inflar, sopletear, retocar pintura</td><td>[[s:mangueras|Espiralada]] de 5 mm interior</td></tr>
<tr><td>Llave de impacto, martillo, amoladora</td><td>Recta de 8 a 10 mm interior</td></tr>
<tr><td>Revocadora</td><td>[[p:51|Reforzada de 10 x 16 mm]] con terminales de 1/2"</td></tr>
</tbody></table></div>
<h2>Varias herramientas a la vez</h2>
<p>Un [[p:107|bifurcador]] convierte una salida en tres. Sirve para tener todo conectado, pero el aire es el mismo: para usar dos herramientas juntas, el compresor tiene que cubrir la suma de los consumos.</p>
<h2>Antes de desconectar</h2>
<p>Cortá el aire, descargá la presión apretando el gatillo y recién ahí soltá el acople. Con presión, la manguera puede pegar un latigazo.</p>
""",
    },
    {
        "slug": "como-lubricar-herramientas-neumaticas",
        "h1": "Cómo lubricar herramientas neumáticas y cada cuánto",
        "title": "Cómo lubricar herramientas neumáticas y cada cuánto | EBTOOLS",
        "meta": "Cuántas gotas de aceite poner, cuándo conviene un lubricador de línea, en qué orden van filtro, regulador y lubricador, y qué no se lubrica.",
        "corto": "Unas gotas antes de usarla, o un lubricador en la línea.",
        "fecha": "2026-12-25", "tipos": ["filtros", "llaves-pistola-de-impacto", "amoladoras"],
        "cuerpo": """
<p class="resumen">Poné unas gotas de aceite para herramientas neumáticas en la entrada de aire antes de empezar a trabajar, y otra vez si la usás varias horas. Si la herramienta trabaja todo el día, conviene un lubricador en la línea, que lo hace solo.</p>
<h2>Por qué hace falta</h2>
<p>Adentro de una llave o una amoladora hay un motor con paletas que giran a miles de vueltas. El aire comprimido trae humedad, y sin aceite esas piezas se oxidan y se gastan. Una herramienta seca pierde fuerza de a poco, y muchas veces se la cambia cuando solo le faltaba aceite.</p>
<h2>A mano, paso a paso</h2>
<ol>
<li>Cortá el aire y desconectá la manguera.</li>
<li>Poné de 3 a 5 gotas en la entrada de aire.</li>
<li>Conectá y hacela funcionar unos segundos, sin carga, para que el aceite se reparta.</li>
<li>Va a salir algo de aceite por el escape. Apuntalo hacia un trapo.</li>
</ol>
<p>Usá aceite liviano para herramientas neumáticas. El de motor es más espeso, tiene aditivos y puede pegotear las paletas.</p>
<h2>Con lubricador de línea</h2>
<p>El [[p:38|mini lubricador]] suma aceite en neblina al aire. Tiene un depósito de 30 ml y un tornillo para regular la dosis. Si el escape larga una niebla visible, está dando de más.</p>
<h2>En qué orden se arma</h2>
<p>Desde el compresor hacia la herramienta: primero el <b>filtro</b>, después el <b>regulador</b> y al final el <b>lubricador</b>. Así el aire llega seco, a la presión justa y recién ahí toma aceite. Hay [[p:130|unidades]] que traen las funciones juntas.</p>
<h2>Qué no se lubrica</h2>
<ul>
<li><b>Las pistolas de pintar.</b> El aceite en el aire deja cráteres en la pintura. Usá una manguera aparte, que nunca haya pasado por un lubricador.</li>
<li><b>Las pistolas para inflar y sopletear</b>, porque el aceite termina en lo que estás limpiando.</li>
</ul>
<p>En una engrasadora lo que se lubrica es el cabezal, no la grasa. Seguí el manual.</p>
""",
    },
    {
        "slug": "que-clip-lleva-cada-abrochadora",
        "h1": "Qué clip lleva cada abrochadora, clipeadora y atadora",
        "title": "Qué clip lleva cada abrochadora o clipeadora | EBTOOLS",
        "meta": "Tabla para saber qué clip comprar según tu pinza, abrochadora neumática, clipeadora de embutidos o atadora de plantas, con medidas y cantidades.",
        "corto": "Tabla para no equivocarse de clip.",
        "fecha": "2026-12-25", "tipos": ["abrochadoras", "abrochadoras-neumaticas", "clipeadoras", "atado-injerto"],
        "cuerpo": """
<p class="resumen">Cada herramienta usa un solo tipo de clip. Uno parecido puede entrar en el cargador y trabarse o cerrar mal. Buscá tu herramienta en la tabla y, si no estás seguro, mandanos una foto del clip por WhatsApp.</p>
<h2>Tabla de clips</h2>
<div class="tabla"><table><thead><tr><th>Herramienta</th><th>Clip</th><th>Cierre o medida</th><th>Caja</th></tr></thead><tbody>
<tr><td>[[p:1|Pinza para paneles de telgopor y malla]]</td><td>[[p:154|Para paneles y jaulas]]</td><td>4,7 mm</td><td>1.000</td></tr>
<tr><td>[[p:4|Abrochadora neumática para paneles]]</td><td>[[p:159|HR23]]</td><td>4,7 mm</td><td>10.000</td></tr>
<tr><td>[[p:137|Pinza para cercos y alambrados]]</td><td>[[p:160|Tipo C, en tiras de 50]]</td><td>8 mm</td><td>2.500</td></tr>
<tr><td>Engrampadora A-20 para jaulas y concertinas</td><td>[[p:155|A-20]]</td><td>7 mm interior</td><td>1.000</td></tr>
<tr><td>[[p:139|Abrochadora de gaviones]]</td><td>Clip de alambre de 3 mm, en tiras de 50</td><td>13 mm interior</td><td>1.600</td></tr>
<tr><td>[[p:6|Pinza A-16 para tripa]]</td><td>[[p:61|A-16]]</td><td>4,7 mm</td><td>Consultar</td></tr>
<tr><td>[[p:5|Clipeadora de embutidos]]</td><td>[[p:57|C506]]</td><td>Patitas de 11,5 mm</td><td>4.400</td></tr>
<tr><td>[[p:14|Clipeadora de bolsas y redes]]</td><td>[[p:161|Para bolsas y redes]]</td><td>11 x 7 x 1,5 mm</td><td>2.000</td></tr>
<tr><td>[[p:16|Atadora de vides y tomates]]</td><td>[[p:143|Para atadora]]</td><td>Van con cinta</td><td>10.000</td></tr>
</tbody></table></div>
<h2>Cómo identificar un clip que no tiene caja</h2>
<ul>
<li><b>Mirá la forma.</b> Los de abrochadora cierran en anillo. Los de clipeadora tienen forma de U.</li>
<li><b>Medí el alambre</b> con un calibre.</li>
<li><b>Medí el ancho y el largo de las patas</b> antes de cerrarlo.</li>
<li><b>Fijate cómo viene.</b> Suelto, en tiras de 50 o en rollo.</li>
</ul>
<h2>Si el clip no cierra bien</h2>
<p>Revisá primero el material: si el alambre o la malla son más gruesos de lo que admite el anillo, no va a cerrar aunque el clip sea el correcto. Después limpiá el cargador. En una neumática, controlá que la presión esté dentro de lo indicado: con poco aire queda abierto.</p>
<h2>Cuántos comprar</h2>
<p>Hacé una prueba en un metro de trabajo, contá los clips y multiplicá. Sumá un 10 % por los que se pierden o se doblan. En obra conviene tener una caja de más: es barata al lado de una jornada parada.</p>
""",
    },
    {
        "slug": "que-clipeadora-comprar",
        "h1": "Qué clipeadora comprar: manual, neumática o eléctrica",
        "title": "Qué clipeadora comprar: manual, neumática o eléctrica | EBTOOLS",
        "meta": "Diferencias entre clipeadoras manuales, neumáticas y eléctricas para embutidos, bolsas y redes, y cuál conviene según lo que cerrás por día.",
        "corto": "Según qué cerrás y cuántas unidades hacés por día.",
        "fecha": "2026-12-25", "tipos": ["clipeadoras", "pinzas-manuales"],
        "cuerpo": """
<p class="resumen">Primero definí qué vas a cerrar: para bolsas y redes se usa una clipeadora distinta que para embutidos. Después mirá la cantidad. Si cerrás de a ratos, alcanza una manual. Si es tu trabajo de todos los días, conviene una neumática o una eléctrica.</p>
<h2>Según lo que cerrás</h2>
<div class="tabla"><table><thead><tr><th>Qué cerrás</th><th>Modelo</th><th>Cómo trabaja</th></tr></thead><tbody>
<tr><td>Chorizo, salamín y salchicha</td><td>[[p:6|Pinza para tripa]]</td><td>A mano, un clip por vez</td></tr>
<tr><td>Embutidos de 50 a 120 mm de diámetro</td><td>[[p:5|Clipeadora manual]]</td><td>A palanca, sobre la mesa</td></tr>
<tr><td>Embutidos, bolsas de hielo y de red, con dos clips</td><td>[[p:54|Clipeadora doble manual]]</td><td>A palanca, sobre la mesa</td></tr>
<tr><td>Embutidos y envases flexibles, en cantidad</td><td>[[p:55|Clipeadora neumática con mesa]]</td><td>Con pedal, las dos manos libres</td></tr>
<tr><td>Bolsas y redes de verdura, fruta o alimentos</td><td>[[p:14|Manual]] o [[p:56|eléctrica]]</td><td>A mano o con motor</td></tr>
<tr><td>Bolsas que se dosifican y se cortan</td><td>[[p:179|Doble eléctrica con tolva]]</td><td>Pone 2 clips y corta en la misma acción</td></tr>
</tbody></table></div>
<h2>Uno o dos clips</h2>
<p>Con un clip cerrás una punta. Con dos clips y un corte en el medio, terminás una pieza y dejás empezada la siguiente. Si hacés tiras largas de embutido, el doble clip ahorra la mitad de los movimientos.</p>
<h2>Cuándo pasar de la manual</h2>
<ul>
<li>Cuando una persona dedica horas seguidas solo a cerrar.</li>
<li>Cuando el cierre sale distinto a la mañana que a la tarde: es cansancio.</li>
<li>Cuando la embutidora espera a la clipeadora.</li>
</ul>
<p>La neumática necesita un compresor. Si no tenés, la eléctrica se enchufa y listo.</p>
<h2>El clip importa tanto como la máquina</h2>
<p>Cada clipeadora usa su medida. Antes de comprar una caja, mirá [[g:que-clip-lleva-cada-abrochadora|qué clip lleva cada una]]. Para un cierre hermético, la tripa o la bolsa tiene que estar limpia y seca en la zona del clip, y bien fruncida.</p>
""",
    },
    {
        "slug": "que-mezcladora-de-carne-comprar",
        "h1": "Qué mezcladora de carne comprar: litros, manual o eléctrica",
        "title": "Qué mezcladora de carne comprar: 20 a 60 litros | EBTOOLS",
        "meta": "Cuántos kilos entran en una mezcladora de 20, 30, 40, 50 o 60 litros, cuándo conviene con motor y cómo mezclar para que el chorizo ligue bien.",
        "corto": "Cuántos kilos entran por carga y cuándo sumar el motor.",
        "fecha": "2026-12-25", "tipos": ["mezcladoras-de-carne", "embutidos"],
        "cuerpo": """
<p class="resumen">Calculá que la mezcla ocupe como mucho tres cuartos de la batea: una de 20 litros trabaja cómoda con unos 15 kilos y una de 60, con unos 45. Hasta 15 o 20 kilos se mezcla bien a mano. De ahí para arriba, conviene el motor.</p>
<h2>Cuántos kilos entran</h2>
<div class="tabla"><table><thead><tr><th>Capacidad</th><th>Mezcla por carga</th><th>Modelos</th></tr></thead><tbody>
<tr><td>20 litros</td><td>unos 15 kg</td><td>[[p:86|Manual]]</td></tr>
<tr><td>30 litros</td><td>unos 22 kg</td><td>[[p:85|Manual]] o [[p:91|con motor]]</td></tr>
<tr><td>40 litros</td><td>unos 30 kg</td><td>[[p:78|Manual]] o [[p:92|con motor]]</td></tr>
<tr><td>50 litros</td><td>unos 37 kg</td><td>[[p:96|Con motor]]</td></tr>
<tr><td>60 litros</td><td>unos 45 kg</td><td>[[p:88|Con motor]]</td></tr>
</tbody></table></div>
<p>Es una referencia: una masa seca pesa y se comporta distinto que una con mucho líquido. Tampoco conviene cargarla de menos, porque las paletas giran sin levantar la mezcla.</p>
<h2>Manual o con motor</h2>
<p>Las que traen motor de 550 W también se pueden usar a mano: el motor es externo y se acopla. Es una buena opción si hoy producís poco y pensás crecer, o si algún día te quedás sin luz a mitad de una tanda.</p>
<h2>Cómo mezclar para que ligue</h2>
<ol>
<li>Trabajá con la carne bien fría. Si se calienta, la grasa se unta y el chorizo queda seco.</li>
<li>Poné primero la carne con la sal y mezclá hasta que se ponga pegajosa: es la señal de que va a ligar.</li>
<li>Sumá los condimentos disueltos en el líquido frío, así se reparten parejo.</li>
<li>Agregá el tocino al final y mezclá lo justo.</li>
</ol>
<h2>Limpieza</h2>
<p>Los ejes se desmontan. Sacalos y lavá batea y paletas apenas terminás, antes de que la grasa se endurezca. Desenchufá el motor y retiralo antes de mojar la máquina.</p>
<h2>Qué sigue después</h2>
<p>La mezcla pasa a la [[s:embutidos|embutidora]]. Para que ninguna de las dos máquinas espere, mirá [[g:que-embutidora-comprar|qué embutidora comprar]].</p>
""",
    },
    {
        "slug": "que-formadora-de-hamburguesas-comprar",
        "h1": "Qué formadora de hamburguesas comprar: 100 o 150 mm",
        "title": "Formadora de hamburguesas de 100 o 150 mm: cuál elegir | EBTOOLS",
        "meta": "Cuántos gramos lleva una hamburguesa de 100 o 150 mm según el espesor, qué medida va con cada pan y cómo formar sin que la carne se pegue.",
        "corto": "Gramos según diámetro y espesor, y cuál va con cada pan.",
        "fecha": "2026-12-25", "tipos": ["formador-de-hamburguesas", "picadoras-de-carne-manuales-y-electricas"],
        "cuerpo": """
<p class="resumen">Para el pan común de hamburguesa, el molde de 100 mm. Para sándwiches grandes o al plato, el de 150 mm. Si vendés los dos tamaños, hay una formadora doble que trae ambos.</p>
<h2>Cuántos gramos entran</h2>
<p>El molde define el diámetro. El peso lo decidís vos con la cantidad de carne, que cambia el espesor:</p>
<div class="tabla"><table><thead><tr><th>Espesor</th><th>Molde de 100 mm</th><th>Molde de 150 mm</th></tr></thead><tbody>
<tr><td>1 cm</td><td>unos 80 g</td><td>unos 180 g</td></tr>
<tr><td>1,5 cm</td><td>unos 120 g</td><td>unos 270 g</td></tr>
<tr><td>2 cm</td><td>unos 160 g</td><td>unos 350 g</td></tr>
</tbody></table></div>
<p>La carne se achica al cocinarse, así que elegí un pan apenas más chico que el molde.</p>
<h2>Qué modelo conviene</h2>
<ul>
<li>[[p:69|Formadora de 100 mm]]: para el que vende una sola medida.</li>
<li>[[p:95|Formadora doble de 100 y 150 mm]]: para tener dos productos en la carta con una sola máquina.</li>
</ul>
<p>Con las dos se pueden formar más de 100 hamburguesas por hora.</p>
<h2>Cómo formar sin problemas</h2>
<ol>
<li><b>Pesá las bolitas antes.</b> Es lo que hace que todas salgan iguales y sepas el costo.</li>
<li><b>Usá la carne fría.</b> Tibia se pega y se desarma.</li>
<li><b>Poné un separador de papel o film</b> abajo y arriba. Además sirve para apilarlas.</li>
<li><b>Bajá la palanca una sola vez, con firmeza.</b> Si apretás muchas veces queda dura.</li>
</ol>
<h2>Qué picado usar</h2>
<p>El disco de 8 mm da una hamburguesa con textura. El de 6 mm, una más lisa. Está explicado en [[g:que-disco-de-picadora-usar|qué disco de picadora usar]].</p>
""",
    },
    {
        "slug": "que-churrera-comprar",
        "h1": "Qué churrera comprar y cuántos churros rinde",
        "title": "Qué churrera comprar: 3, 5, 10 o 15 litros | EBTOOLS",
        "meta": "Cuántos churros salen de una churrera de 3, 5, 10 o 15 litros, qué boquilla usar, y por qué conviene la estrellada para freír con seguridad.",
        "corto": "Cuántos churros salen por carga y qué boquilla usar.",
        "fecha": "2026-12-25", "tipos": ["churreras"],
        "cuerpo": """
<p class="resumen">Para probar recetas o vender en ferias chicas alcanza una de 3 o 5 litros. Para un local o un puesto de temporada, una de 10 o 15, que evita parar a recargar cuando hay cola.</p>
<h2>Cuánto rinde cada tamaño</h2>
<p>Un litro de cilindro lleva alrededor de un kilo de masa. Si cada churro usa unos 50 gramos, la cuenta da así:</p>
<div class="tabla"><table><thead><tr><th>Churrera</th><th>Masa por carga</th><th>Churros por carga</th></tr></thead><tbody>
<tr><td>[[p:80|3 litros]]</td><td>unos 3 kg</td><td>unos 60</td></tr>
<tr><td>[[p:73|5 litros]]</td><td>unos 5 kg</td><td>unos 100</td></tr>
<tr><td>[[p:89|10 litros]]</td><td>unos 10 kg</td><td>unos 200</td></tr>
<tr><td>[[p:94|15 litros]]</td><td>unos 15 kg</td><td>unos 300</td></tr>
</tbody></table></div>
<p>Pesá uno de los tuyos y rehacé la cuenta: el tamaño cambia mucho de una receta a otra.</p>
<h2>Por qué la boquilla es estrellada</h2>
<p>No es solo por la forma. Las estrías hacen que la masa se cocine pareja y dejan salir el vapor. Una masa lisa y gruesa puede cerrar por fuera con el vapor adentro y <b>reventar en el aceite caliente</b>. Usá siempre boquilla estrellada para freír.</p>
<h2>Churros rellenos</h2>
<p>Estas churreras traen una boquilla para hacerlos huecos. Se fríen primero y se rellenan después, cuando están tibios: si están calientes, el dulce de leche se afloja y se cae.</p>
<h2>Cómo cargarla</h2>
<ul>
<li>Dejá descansar la masa unos minutos para que baje la temperatura.</li>
<li>Cargala de a poco y apretala, así no quedan bolsas de aire. El aire atrapado corta el churro y salpica en el aceite.</li>
<li>Usá el avance lento de la manija para que salga parejo, y el otro para volver a cargar.</li>
</ul>
<h2>También sirve para embutir</h2>
<p>Por dentro es una embutidora vertical. Los modelos de [[p:65|3 litros]] y [[p:68|5 litros]] que traen los dos juegos de boquillas hacen churros y chorizos con la misma máquina, lavándola bien entre un uso y otro.</p>
""",
    },
    {
        "slug": "que-corte-de-papas-usar",
        "h1": "Papas fritas: qué corte usar, de 8, 10 o 14 mm",
        "title": "Papas bastón de 8, 10 o 14 mm: qué corte usar | EBTOOLS",
        "meta": "Diferencias entre cortar las papas en bastones de 8, 10 o 14 mm o en cuñas, cómo se fríe cada una y qué cortadora de papas conviene.",
        "corto": "Más finas y crocantes, o más gruesas y cremosas.",
        "fecha": "2026-12-25", "tipos": ["peladoras-y-cortadoras-de-papas", "multiprocesadoras"],
        "cuerpo": """
<p class="resumen">El de 8 mm da papas finas y crocantes, que salen rápido. El de 10 mm es el clásico de bar y rotisería. El de 14 mm queda cremoso por dentro y aguanta mejor el delivery. La cuña es para papas rústicas, con cáscara.</p>
<h2>Comparación</h2>
<div class="tabla"><table><thead><tr><th>Corte</th><th>Cómo queda</th><th>Para qué va bien</th></tr></thead><tbody>
<tr><td>8 mm</td><td>Crocante, se enfría rápido</td><td>Hamburguesería, porción al momento</td></tr>
<tr><td>10 mm</td><td>Equilibrada</td><td>Bar, rotisería, guarnición</td></tr>
<tr><td>14 mm</td><td>Dorada afuera y cremosa adentro</td><td>Papas con salsa, delivery</td></tr>
<tr><td>Cuña</td><td>Rústica</td><td>Al horno o fritas con cáscara</td></tr>
</tbody></table></div>
<h2>Qué cortadora conviene</h2>
<p>La [[p:7|cortadora de 3 cuchillas]] hace los tres bastones. La de [[p:81|4 cortes]] suma la cuña. Las cuchillas se cambian, así que con una sola máquina podés tener varios productos en la carta.</p>
<h2>Cómo freír para que queden crocantes</h2>
<ol>
<li><b>Lavá los bastones</b> en agua fría hasta que salga clara. Eso saca el almidón que las pega.</li>
<li><b>Secalas muy bien.</b> El agua baja la temperatura y salpica.</li>
<li><b>Primera fritura a unos 150 °C</b>, hasta que estén tiernas y sin color. Escurrilas y dejalas enfriar.</li>
<li><b>Segunda fritura a unos 180 °C</b>, hasta que doren.</li>
</ol>
<p>Cuanto más grueso el bastón, más tarda la primera fritura. La segunda es corta en todos.</p>
<h2>Consejos para cortar</h2>
<ul>
<li>Apoyá la papa parada para que los bastones salgan largos. Si es muy grande, partila al medio.</li>
<li>Bajá la palanca de un golpe firme, no de a poco.</li>
<li>Para cambiar o lavar la cuchilla, tomala por el marco.</li>
</ul>
<h2>Si pelás muchos kilos</h2>
<p>Cuando pelar a mano se lleva la mañana, mirá [[g:que-peladora-de-papas-comprar|qué peladora de papas conviene]]. La máquina pela, y con la cortadora terminás en minutos.</p>
""",
    },
    {
        "slug": "injertos-corte-u-v-u-omega",
        "h1": "Injertos: cuándo usar corte en U, en V u omega",
        "title": "Tijera de injertar: corte en U, V u omega | EBTOOLS",
        "meta": "Diferencias entre los cortes de injerto en U, V y omega, cómo injertar con tijera paso a paso y cómo proteger la unión para que prenda.",
        "corto": "Diferencias entre los tres cortes y cómo hacerlo paso a paso.",
        "fecha": "2026-12-25", "tipos": ["injertadora", "poda"],
        "cuerpo": """
<p class="resumen">El corte omega traba las dos partes como un rompecabezas y es el más usado en vid. El corte en V es el más simple y sirve para la mayoría de los frutales. El corte en U da más contacto en varas finas y tiernas. En los tres, lo que decide si prende es que las cortezas coincidan.</p>
<h2>Los tres cortes</h2>
<div class="tabla"><table><thead><tr><th>Corte</th><th>Ventaja</th><th>Para qué se usa</th></tr></thead><tbody>
<tr><td>Omega</td><td>Queda trabado, casi no se mueve</td><td>Vid y varas de madera del año</td></tr>
<tr><td>V</td><td>Simple y fácil de repetir</td><td>Frutales en general</td></tr>
<tr><td>U</td><td>Mucha superficie de contacto</td><td>Varas finas y tiernas</td></tr>
</tbody></table></div>
<p>La [[p:17|tijera injertadora]] trae las tres cuchillas, un estuche y las herramientas para cambiarlas.</p>
<h2>Cuándo injertar</h2>
<p>El injerto de púa se hace cuando la planta está por brotar, entre fines del invierno y el comienzo de la primavera. La vara que se injerta tiene que estar todavía dormida: se corta en invierno y se guarda húmeda y en frío.</p>
<h2>Paso a paso</h2>
<ol>
<li><b>Elegí dos varas del mismo grosor.</b> Es lo más importante. Si no son iguales, hacé coincidir la corteza de un solo lado.</li>
<li><b>Desinfectá la cuchilla</b> con alcohol, y repetilo al pasar de una planta a otra.</li>
<li><b>Hacé los dos cortes</b> con la misma cuchilla, de un solo movimiento.</li>
<li><b>Encastrá enseguida</b>, sin tocar la zona cortada. No tiene que quedar luz entre las partes.</li>
<li><b>Atá firme</b> con [[p:141|cinta para injertos]].</li>
<li><b>Sellá</b> la unión y la punta de la vara con [[p:145|pasta cicatrizante]], para que no se seque ni entre agua.</li>
</ol>
<h2>Por qué falla un injerto</h2>
<ul>
<li>Las cortezas no coincidieron.</li>
<li>La vara se secó antes de unirla.</li>
<li>La atadura quedó floja y se movió con el viento.</li>
<li>Las plantas no son compatibles: se injerta entre especies emparentadas.</li>
</ul>
<h2>Cuidado de la tijera</h2>
<p>No la uses en madera seca o vieja, porque marca el filo. Limpiala, secala y guardala con una gota de aceite. Para trabajos de yema o de corteza se usa una [[p:146|navaja de injertar]].</p>
""",
    },
    {
        "slug": "como-usar-una-pistola-arenadora",
        "h1": "Cómo usar una pistola arenadora y qué abrasivo ponerle",
        "title": "Pistola arenadora: cómo se usa y qué abrasivo lleva | EBTOOLS",
        "meta": "Para qué sirve una pistola arenadora, qué compresor necesita, qué abrasivo usar y por qué no conviene la arena común. Con cuidados de seguridad.",
        "corto": "Compresor, abrasivo y los cuidados que no se negocian.",
        "fecha": "2026-12-25", "tipos": ["pistolas-arenadoras", "filtros"],
        "cuerpo": """
<p class="resumen">Una pistola arenadora saca óxido, pintura vieja y carbón proyectando un abrasivo con aire, y también sirve para grabar vidrio. Necesita unos 200 litros por minuto a 90 PSI. No uses arena común: el polvo de sílice que larga enferma los pulmones.</p>
<h2>Succión o gravedad</h2>
<ul>
<li><b>De succión:</b> aspira el abrasivo con una manguera desde un balde o una bolsa. Permite trabajar más tiempo sin recargar. Son la de [[p:31|manguera de 95 cm]] y la de [[p:123|manguera de 1,80 m con 3 boquillas]].</li>
<li><b>De gravedad:</b> lleva el [[p:124|depósito arriba]], de 600 cc. Es más cómoda para retoques y piezas chicas.</li>
</ul>
<h2>Qué abrasivo usar</h2>
<div class="tabla"><table><thead><tr><th>Abrasivo</th><th>Para qué</th></tr></thead><tbody>
<tr><td>Óxido de aluminio</td><td>Óxido y pintura en acero, grabado de vidrio</td></tr>
<tr><td>Granate</td><td>Limpieza general, con menos polvo</td></tr>
<tr><td>Microesferas de vidrio</td><td>Aluminio y piezas que no se tienen que marcar</td></tr>
<tr><td>Bicarbonato</td><td>Superficies delicadas</td></tr>
</tbody></table></div>
<p>El grano tiene que pasar holgado por la boquilla, estar seco y tamizado. La mayoría de los atascos son por humedad o por grano sucio.</p>
<h2>El compresor</h2>
<p>El arenado es un trabajo continuo. Con un compresor chico vas a trabajar de a ratos, esperando que recupere. Poné siempre un [[p:37|filtro trampa de agua]]: con aire húmedo el abrasivo se apelmaza. En [[g:cuanto-aire-necesita-cada-herramienta-neumatica|esta tabla]] podés comparar consumos.</p>
<h2>Cómo trabajar</h2>
<ol>
<li>Desengrasá la pieza y tapá con cinta lo que no quieras arenar.</li>
<li>Probá en un pedazo de descarte para ajustar presión y distancia.</li>
<li>Mantené la pistola a unos 15 o 20 cm, inclinada y siempre en movimiento.</li>
<li>Pintá o protegé el metal el mismo día: recién arenado se oxida muy rápido.</li>
</ol>
<h2>Seguridad</h2>
<ul>
<li>Usá respirador con filtro para polvo, antiparras cerradas, guantes y ropa que cubra.</li>
<li>Trabajá al aire libre o en una cabina, lejos de otras personas.</li>
<li>Si la pintura es vieja puede tener plomo. En ese caso no la arenes en seco.</li>
<li>Nunca apuntes a la piel: el chorro lastima.</li>
</ul>
""",
    },
    {
        "slug": "atadora-de-plantas-como-funciona",
        "h1": "Atadora de vides y tomates: cómo funciona y cuánto rinde",
        "title": "Atadora de vides y tomates: cómo funciona y cuánto rinde | EBTOOLS",
        "meta": "Cómo se usa una atadora de plantas, qué cinta y clips lleva, cuántas ataduras salen de cada rollo y cuándo conviene frente a atar a mano.",
        "corto": "Cinta, clips y cuántas ataduras salen de un rollo.",
        "fecha": "2026-12-25", "tipos": ["atado-injerto", "poda"],
        "cuerpo": """
<p class="resumen">La atadora rodea el tallo con una cinta, la corta y la cierra con un clip en un solo movimiento. Con una mano libre para acomodar la planta, una persona hace el trabajo de varias atando con totora. Se usa en vid, tomate, pimiento, berenjena, kiwi y chaucha.</p>
<h2>Cómo se usa</h2>
<ol>
<li>Cerrá un poco la pinza para enganchar la punta de la cinta.</li>
<li>Abrila y pasala por detrás del tallo y del alambre o tutor.</li>
<li>Apretá hasta el fondo: pone el clip y corta la cinta.</li>
</ol>
<p>Dejá la atadura floja, como para que entre un dedo. El tallo engorda durante la temporada y una cinta ajustada lo estrangula.</p>
<h2>Cuánto rinde un rollo</h2>
<p>Los [[p:158|rollos]] son de 50 metros. La cantidad de ataduras depende de la vuelta que des:</p>
<div class="tabla"><table><thead><tr><th>Cinta por atadura</th><th>Ataduras por rollo</th><th>Con 20 rollos</th></tr></thead><tbody>
<tr><td>10 cm</td><td>unas 500</td><td>unas 10.000</td></tr>
<tr><td>15 cm</td><td>unas 330</td><td>unas 6.600</td></tr>
<tr><td>20 cm</td><td>unas 250</td><td>unas 5.000</td></tr>
</tbody></table></div>
<p>Cada atadura lleva un clip. La [[p:143|caja de clips]] trae 10.000, así que con ataduras de 10 cm una caja alcanza justo para un tubo de 20 rollos.</p>
<h2>Qué pasa con la cinta después</h2>
<p>La cinta se degrada con el sol, entre 6 y 12 meses según la zona. Alcanza para la temporada. De todos modos, juntá los restos que queden en el suelo al terminar la cosecha.</p>
<h2>Cuándo conviene</h2>
<p>Si atás unas pocas plantas en casa, el hilo alcanza. La [[p:16|atadora]] se paga sola cuando hay cientos de plantas y varias pasadas por temporada, como en un viñedo o un invernadero de tomate.</p>
<h2>Si se traba</h2>
<ul>
<li>Limpiá los restos de cinta y savia de la zona de corte.</li>
<li>Revisá que los clips estén bien alineados en el cargador.</li>
<li>Usá cinta y clips de la medida indicada: los más gruesos la fuerzan.</li>
</ul>
<p>Antes de atar, conviene podar. En [[g:tijera-de-podar-bypass-o-yunque|esta guía]] explicamos qué tijera va para cada rama.</p>
""",
    },
]


# Cada rubro es una lista de bloques: (título, texto, [tipos o ids de producto que se muestran]).
RUBROS = [
    {
        "slug": "carnicerias", "label": "Carnicerías",
        "h1": "Equipamiento para carnicerías",
        "title": "Máquinas para carnicería: picadoras, embutidoras y más",
        "meta": "Máquinas para carnicerías: picadoras, embutidoras, tiernizadores, cortadoras de fiambre, formadoras y delantales. Importador directo, envíos a todo el país.",
        "intro": "Las máquinas que usa una carnicería de todos los días, desde la picada de mostrador hasta los elaborados que dejan más margen: milanesas, hamburguesas y chorizos propios. Vendemos por unidad y armamos presupuestos por equipamiento completo.",
        "bloques": [
            ("Para picar", "La picadora es la primera compra. Para mostrador, una N° 22 o una N° 32, con un juego de disco y cuchilla de repuesto para no parar cuando se gasta.", ["picadoras-de-carne-manuales-y-electricas", "cuchillas-y-discos"]),
            ("Para milanesas y hamburguesas", "Un tiernizador deja parejos los cortes más duros. Con una formadora salen más de 100 hamburguesas por hora del mismo tamaño.", ["tiernizadores", "formador-de-hamburguesas"]),
            ("Para chorizo propio", "Mezcladora, embutidora y atadora. Se puede empezar con una embutidora manual y sumar el resto cuando crece la venta.", ["mezcladoras-de-carne", "embutidos"]),
            ("Fiambre y ropa de trabajo", "Cortadora de fiambre para sumar mostrador y delantales impermeables que se lavan con agua.", ["cortadoras-de-fiambre", "delantales"]),
        ],
        "guias": ["que-picadora-de-carne-comprar", "que-disco-de-picadora-usar", "que-embutidora-comprar"],
    },
    {
        "slug": "fabricas-de-chacinados", "label": "Fábricas de chacinados",
        "h1": "Máquinas para fábricas de chacinados y embutidos",
        "title": "Máquinas para hacer embutidos, chorizos y salchichas",
        "meta": "Mezcladoras, embutidoras eléctricas, atadoras, clipeadoras y clips para fábricas de chacinados y embutidos. Importador directo, envíos a todo el país.",
        "intro": "Equipos para cada paso de la producción de chorizos, salames, morcillas y salchichas: picar, mezclar, embutir, atar y cerrar. También los insumos que se reponen todo el tiempo, como clips, discos y cuchillas.",
        "bloques": [
            ("Mezclar y embutir", "Mezcladoras de hasta 60 litros y embutidoras eléctricas de hasta 25 litros con pedal, para trabajar con las dos manos libres.", ["mezcladoras-de-carne", "embutidos"]),
            ("Atar y cerrar", "Atadoras para chorizo y salchicha, y clipeadoras manuales, neumáticas y eléctricas para piezas y bolsas.", ["atadoras-de-embutidos", "clipeadoras"]),
            ("Insumos y repuestos", "Clips para tripa y para clipeadora, y juegos de disco y cuchilla de 4,5 a 12 mm.", ["pinzas-manuales", "cuchillas-y-discos"]),
        ],
        "guias": ["que-embutidora-comprar", "que-disco-de-picadora-usar"],
    },
    {
        "slug": "hamburgueserias", "label": "Hamburgueserías",
        "h1": "Equipamiento para hamburgueserías",
        "title": "Máquinas para hamburguesería: formadoras y picadoras",
        "meta": "Formadoras de hamburguesas, picadoras, mezcladoras, peladoras de papas y cortadoras de bastón para hamburgueserías y food trucks. Envíos a todo el país.",
        "intro": "Lo que necesita una hamburguesería para hacer su propio medallón y sus papas: picar, mezclar, formar, pelar y cortar. Hacerlo en el local baja el costo y permite tener una receta propia.",
        "bloques": [
            ("El medallón", "Picadora con disco de 8 mm, mezcladora para integrar la grasa y formadora de 100 o 150 mm para que todos salgan iguales.", ["formador-de-hamburguesas", "picadoras-de-carne-manuales-y-electricas", "mezcladoras-de-carne"]),
            ("Las papas", "Peladora según los kilos que vendés por día y cortadora de bastón de 8, 10 o 14 mm.", ["peladoras-y-cortadoras-de-papas"]),
            ("Verduras, fiambres y quesos", "Multiprocesadora para cebolla, tomate y lechuga, y cortadora para el queso y la panceta.", ["multiprocesadoras", "cortadoras-de-fiambre"]),
        ],
        "guias": ["que-picadora-de-carne-comprar", "que-peladora-de-papas-comprar"],
    },
    {
        "slug": "restaurantes-y-rotiserias", "label": "Restaurantes y rotiserías",
        "h1": "Equipamiento para restaurantes y rotiserías",
        "title": "Máquinas para restaurantes, rotiserías y comedores",
        "meta": "Peladoras de papas, multiprocesadoras, picadoras, ralladores, tiernizadores y exprimidores para restaurantes, rotiserías y comedores. Envíos a todo el país.",
        "intro": "Máquinas que sacan horas de preparación en la cocina: pelar, cortar, rallar, picar y tiernizar. Sirven para restaurantes, rotiserías, viandas, comedores y catering.",
        "bloques": [
            ("Papas y verduras", "Una peladora hace en minutos lo que a mano lleva una hora. La multiprocesadora corta y ralla con 5 o 7 discos.", ["peladoras-y-cortadoras-de-papas", "multiprocesadoras"]),
            ("Carnes", "Picadora, tiernizador para milanesas y cortadora para fiambre y piezas cocidas.", ["picadoras-de-carne-manuales-y-electricas", "tiernizadores", "cortadoras-de-fiambre"]),
            ("Queso, pan y jugos", "Rallador de 550 W para queso, pan y chocolate, y exprimidores a palanca para la barra.", ["ralladores", "exprimidores-manuales"]),
        ],
        "guias": ["que-peladora-de-papas-comprar", "que-cortadora-de-fiambre-comprar"],
    },
    {
        "slug": "fiambrerias-y-almacenes", "label": "Fiambrerías y almacenes",
        "h1": "Equipamiento para fiambrerías y almacenes",
        "title": "Cortadoras y máquinas para fiambrerías y almacenes",
        "meta": "Cortadoras de fiambre de 220, 250 y 300 mm, ralladores de queso y clipeadoras para fiambrerías, almacenes y supermercados. Envíos a todo el país.",
        "intro": "Equipos de mostrador para fiambrerías, almacenes, dietéticas y supermercados: cortar fiambre y queso, rallar en el momento y cerrar bolsas.",
        "bloques": [
            ("Cortar", "Cortadoras con disco de 220, 250 y 300 mm. Para jamón cocido y queso de barra grande, la de 300 es la más cómoda.", ["cortadoras-de-fiambre"]),
            ("Rallar y envasar", "Rallador eléctrico para vender queso y pan rallado propio, y clipeadoras para cerrar bolsas.", ["ralladores", "clipeadoras"]),
        ],
        "guias": ["que-cortadora-de-fiambre-comprar"],
    },
    {
        "slug": "churrerias-y-panaderias", "label": "Churrerías y panaderías",
        "h1": "Máquinas para churrerías y panaderías",
        "title": "Churreras y máquinas para churrerías y panaderías",
        "meta": "Churreras manuales de 3 a 15 litros con boquillas, ralladores de pan y exprimidores para churrerías, panaderías y puestos. Envíos a todo el país.",
        "intro": "Churreras de acero inoxidable para vender en local, feria o temporada, y máquinas para sumar otros productos, como pan rallado y jugo exprimido.",
        "bloques": [
            ("Churreras", "Verticales, con boquillas intercambiables. De 3 litros para empezar y de 10 o 15 para vender todos los días.", ["churreras"]),
            ("Para sumar en el local", "Rallador para el pan del día anterior y exprimidor a palanca para jugos.", ["ralladores", "exprimidores-manuales"]),
        ],
        "guias": [],
    },
    {
        "slug": "gomerias-y-talleres", "label": "Gomerías y talleres mecánicos",
        "h1": "Herramientas neumáticas para gomerías y talleres",
        "title": "Herramientas para gomerías y talleres mecánicos | EBTOOLS",
        "meta": "Llaves de impacto, infladores con manómetro, engrasadoras, acoples y mangueras para gomerías y talleres. Importador directo, envíos a todo el país.",
        "intro": "Herramientas neumáticas para gomerías de autos y camiones, talleres mecánicos y lubricentros, y los repuestos para que el compresor no pare.",
        "bloques": [
            ("Aflojar y ajustar", "Llave de 1/2 pulgada y 680 Nm para autos y camionetas, y de 2.200 Nm para camiones.", ["llaves-pistola-de-impacto"]),
            ("Inflar, engrasar y limpiar", "Pistolas de inflar con manómetro, engrasadoras de 400 cc y pistolas de sopletear.", ["reguladores-de-presion", "graseras-manuales-y-neumaticas", "sopletes"]),
            ("Línea de aire", "Mangueras, acoples, filtros y presostatos.", ["mangueras", "acoples", "presostatos"]),
        ],
        "guias": ["que-llave-de-impacto-comprar", "compresor-pierde-aire-por-el-presostato", "que-presostato-lleva-mi-compresor"],
    },
    {
        "slug": "chapa-y-pintura", "label": "Chapa y pintura",
        "h1": "Herramientas para chapa y pintura",
        "title": "Herramientas para talleres de chapa y pintura | EBTOOLS",
        "meta": "Pistolas de pintar HVLP y por gravedad, arenadoras, lijadora roto orbital, martillos neumáticos y filtros para chapa y pintura. Envíos a todo el país.",
        "intro": "Herramientas neumáticas para cada etapa del trabajo de chapa: cortar, sacar óxido, lijar y pintar, con el filtro y el regulador que hacen falta para que el acabado salga limpio.",
        "bloques": [
            ("Cortar y preparar", "Arenadoras para el óxido, lijadora roto orbital de 150 mm, cizalla y martillos con cinceles.", ["pistolas-arenadoras", "lijadoras", "cizalla", "martillos-demoledores"]),
            ("Pintar", "HVLP, gravedad, succión y una de retoques con pico de 0,8 mm.", ["pistolas-para-pintar"]),
            ("Aire limpio", "Filtros con trampa de agua y reguladores, para pintar sin cráteres.", ["filtros"]),
        ],
        "guias": ["pistola-de-pintar-gravedad-succion-o-hvlp", "sale-agua-del-compresor"],
    },
    {
        "slug": "vinedos-y-frutales", "label": "Viñedos, frutales y huertas",
        "h1": "Herramientas para viñedos, frutales y huertas",
        "title": "Herramientas para viñedos, frutales y huertas | EBTOOLS",
        "meta": "Tijeras de podar, tijerones, atadoras de vides y tomates, tijeras injertadoras y poda en altura. Importador directo, envíos a todo el país.",
        "intro": "Herramientas manuales para viña, frutales, tomate y huerta: podar, atar, injertar y trabajar en altura sin escalera. Tienen repuestos e insumos para toda la temporada.",
        "bloques": [
            ("Podar", "Tijeras de mano, tijerones extensibles y herramientas para ramas altas.", ["poda", "tijeras-de-poda-en-altura", "serruchos-y-pertigas"]),
            ("Atar y tutorar", "Atadora con cinta y clips para vid, tomate y hortalizas.", ["atado-injerto"]),
            ("Injertar", "Tijeras con corte Omega, U y V, navajas, cinta y pasta cicatrizante.", ["injertadora"]),
        ],
        "guias": ["tijera-de-podar-bypass-o-yunque"],
    },
    {
        "slug": "construccion-y-obra", "label": "Construcción y obra",
        "h1": "Herramientas para construcción y obra",
        "title": "Revocadoras y herramientas neumáticas para obra | EBTOOLS",
        "meta": "Revocadoras neumáticas, abrochadoras para paneles y gaviones, y martillos neumáticos para obra. Importador directo, envíos a todo el país.",
        "intro": "Herramientas que acortan los trabajos más largos de la obra: revocar, unir mallas y paneles, y armar gaviones. Todas funcionan a mano o con un compresor.",
        "bloques": [
            ("Revocar", "Revocadoras para pared, para techo y dobles, de acero inoxidable.", ["revoque"]),
            ("Unir paneles, mallas y gaviones", "Abrochadoras manuales y neumáticas para paneles de telgopor, cercos, concertinas y gaviones.", ["abrochadoras", "abrochadoras-neumaticas", "contencion"]),
            ("Picar", "Martillos neumáticos de mano con cinceles.", ["martillos-demoledores"]),
        ],
        "guias": ["revocadora-neumatica-que-compresor-necesita", "que-es-un-gavion"],
    },
]
