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
        "h1": "El compresor pierde aire por el presostato: qué revisar",
        "title": "Compresor que pierde aire por el presostato: causas | EBTOOLS",
        "meta": "Si el compresor pierde aire por el presostato con el motor parado, casi siempre es la válvula antirretorno. Cómo comprobarlo y qué cambiar.",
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
]


# Cada rubro es una lista de bloques: (título, texto, [tipos o ids de producto que se muestran]).
RUBROS = [
    {
        "slug": "carnicerias", "label": "Carnicerías",
        "h1": "Equipamiento para carnicerías",
        "title": "Equipamiento y máquinas para carnicerías | EBTOOLS",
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
        "title": "Máquinas para chacinados y embutidos | EBTOOLS",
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
        "title": "Equipamiento para hamburgueserías | EBTOOLS",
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
        "title": "Equipamiento para restaurantes y rotiserías | EBTOOLS",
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
        "title": "Equipamiento para fiambrerías y almacenes | EBTOOLS",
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
        "title": "Churreras y máquinas para churrerías | EBTOOLS",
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
