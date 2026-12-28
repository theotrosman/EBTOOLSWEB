/* ===== EBTOOLS — GUÍAS DE USO E INSUMOS =====
   Lo que ve un cliente cuando escanea el QR (q.html). Estos pasos son generales, por tipo de producto:
   los usan los que no tienen su guía propia en js/guias.js. Medidas, fotos y video salen del catálogo. Cambiar un texto acá lo cambia en todos los de ese tipo.
   Cada paso: 'dibujo|título|detalle'. Los dibujos están en js/q.js. */
const Usos = (() => {
  const AIRE = ['anteojos|Ponete anteojos|Y protección en los oídos si es ruidosa.', 'aceite|Una gota de aceite|En la entrada de aire, antes de empezar.', 'aire|Conectá el aire|Con la presión que dice la ficha, nunca de más.'];
  const CORTAR_AIRE = 'aire|Cortá el aire al terminar|Y siempre antes de cambiar una pieza o destrabarla.';
  const LAVAR_E = 'enchufe|Desenchufala para limpiar|Lavá las piezas que salen. Al motor, solo un trapo.';
  const GUIAS = {
    'picadora-manual': ['mesa|Fijala a la mesa|Que no se mueva al girar la manija.', 'cuchilla|Cuchilla y disco|El filo de la cuchilla va contra el disco. Ajustá la tuerca.', 'carne|Carne en tiras|Bien fría y sin hueso.', 'manija|Girá la manija|Nunca empujes con los dedos.', 'agua|Lavá y secá|Secá bien la cuchilla y el disco para que no se oxiden.'],
    'picadora-electrica': ['cuchilla|Cuchilla y disco|Con la máquina desenchufada. El filo va contra el disco.', 'enchufe|Enchufala y prendela|Tiene que girar parejo.', 'carne|Carne en tiras|Bien fría y sin hueso.', 'mano|Nunca con los dedos|Empujá siempre con un empujador.', LAVAR_E],
    'cuchilla-disco': ['ojo|Mirá el número|Está grabado en la boca de tu picadora: tiene que ser el mismo.', 'enchufe|Desenchufá la picadora|Siempre, antes de abrirla.', 'cuchilla|Primero la cuchilla|El filo va contra el disco. Después, el disco.', 'apretar|Ajustá la tuerca|Firme, a mano.', 'agua|Lavá y secá|Guardalos secos para que no se oxiden.'],
    'clipeadora-manual': ['clip|Cargá los clips|Todos para el mismo lado, sin forzar.', 'bolsa|Juntá la punta|Apretá la tripa o la bolsa y ponela en la ranura.', 'manija|Bajá la palanca|Hasta el fondo, de una sola vez.', 'ojo|Mirá el cierre|Tiene que quedar firme y no correrse.', 'agua|Limpiala al terminar|Sacá restos y secala.'],
    'clipeadora-electrica': ['clip|Cargá los clips|Con la máquina desenchufada.', 'enchufe|Enchufala y prendela|Probá primero con una bolsa vacía.', 'bolsa|Poné la punta|Juntá la bolsa y acercala a la boca.', 'mano|Dedos afuera|Alejá las manos de la boca antes de accionar.', LAVAR_E],
    'clipeadora-neumatica': ['clip|Cargá los clips|Con el aire cortado.', 'aire|Conectá el aire|Con la presión que dice la ficha.', 'bolsa|Poné la punta|Juntá la tripa o la bolsa y ponela en la boca.', 'mano|Dedos afuera|Alejá las manos antes de accionar.', CORTAR_AIRE],
    clips: ['ojo|Que sea el de tu máquina|Uno parecido puede trabarse o cerrar mal.', 'clip|Cargalos sin forzar|Todos para el mismo lado.', 'bien|Probá un cierre|Tiene que quedar firme.', 'caja|Guardalos secos|En su caja, lejos de la humedad.'],
    'embutidora-manual': ['mesa|Apoyala firme|Que no se mueva al girar la manija.', 'carne|Cargá el cilindro|Apretá la carne para que no quede aire.', 'boquilla|Poné la boquilla y la tripa|Elegí la medida según el embutido.', 'manija|Girá despacio|Acompañá la tripa con la otra mano.', 'agua|Desarmá, lavá y secá|Todas las piezas que tocan la carne.'],
    'embutidora-electrica': ['carne|Cargá el cilindro|Apretá la carne para que no quede aire.', 'boquilla|Poné la boquilla y la tripa|Elegí la medida según el embutido.', 'enchufe|Prendela en velocidad baja|Subila cuando le agarres la mano.', 'mano|Manos lejos del pistón|Mientras esté en marcha.', LAVAR_E],
    churrera: ['mesa|Apoyala firme|Que no se mueva al girar la manija.', 'balde|Cargá la masa|Apretala para que no quede aire.', 'boquilla|Poné la boquilla|Ajustala bien antes de empezar.', 'manija|Girá despacio|Cortá el churro a la medida que quieras.', 'agua|Desarmá, lavá y secá|Antes de que se seque la masa.'],
    boquillas: ['ojo|Elegí la medida|Tiene que ir justa con la tripa.', 'apretar|Ajustala bien|Que no pierda por los costados.', 'bolsa|Poné la tripa|Subila toda y dejá la punta libre.', 'agua|Lavá y secá|Apenas terminás.'],
    'atadora-embutidos': ['hilo|Pasá el hilo|Seguí el recorrido y dejalo tirante.', 'carne|Poné el embutido|Derecho y sin aire adentro.', 'manija|Atá|Avanzá parejo, sin tironear.', 'ojo|Mirá la primera|Si queda floja, tensá el hilo.', 'agua|Limpiala al terminar|Sacá restos de hilo y de carne.'],
    'mezcladora-manual': ['mesa|Apoyala firme|En un lugar parejo.', 'carne|Cargala sin llenarla|Dejá lugar para que se mueva la carne.', 'balde|Sumá los condimentos|Repartidos por arriba.', 'manija|Girá para los dos lados|Hasta que quede pareja.', 'agua|Lavá y secá|Las paletas también.'],
    'mezcladora-electrica': ['carne|Cargala sin llenarla|Con la máquina apagada.', 'balde|Sumá los condimentos|Repartidos por arriba.', 'enchufe|Cerrá la tapa y prendé|Hasta que quede pareja.', 'mano|Nunca metas la mano|Si está en marcha. Apagala primero.', LAVAR_E],
    hamburguesas: ['bolsa|Poné un papel abajo|Así no se pega.', 'carne|Poné la carne|Siempre la misma cantidad.', 'manija|Bajá la palanca|Hasta que quede pareja.', 'bien|Sacala con el papel|Y apilalas así.', 'agua|Lavá y secá|Apenas terminás.'],
    'tiernizador-manual': ['mesa|Fijalo a la mesa|Que no se mueva.', 'carne|Carne sin hueso|En bifes que entren cómodos.', 'manija|Girá la manija|Pasala una o dos veces.', 'mano|Dedos lejos de las cuchillas|También al limpiarlo.', 'agua|Lavá y secá|Las cuchillas cortan: con cepillo.'],
    'tiernizador-electrico': ['carne|Carne sin hueso|En bifes que entren cómodos.', 'enchufe|Cerrá la tapa y prendé|Nunca sin la tapa puesta.', 'carne|Soltá el bife por arriba|Sale solo por abajo.', 'mano|Nunca metas los dedos|Si se traba, desenchufalo primero.', LAVAR_E],
    fiambre: ['mesa|Apoyala firme|En una mesada pareja y seca.', 'ojo|Elegí el grosor|Con la perilla, antes de prenderla.', 'enchufe|Prendé y deslizá el carro|Parejo y sin apretar.', 'mano|Usá siempre el protector|Nunca empujes el fiambre con la mano.', 'enchufe|Perilla en cero y desenchufá|Recién ahí, limpiá la cuchilla del centro para afuera.'],
    'peladora-papas': ['agua|Conectá el agua|Y poné un balde o el desagüe.', 'balde|Cargá las papas lavadas|Sin pasarte de los kilos de tu máquina.', 'enchufe|Cerrá la tapa y prendé|Mirá cada tanto cómo van.', 'bien|Abrí la puerta y sacalas|Con la máquina apagada.', LAVAR_E],
    'cortadora-papas': ['mesa|Apoyala firme|Que no se mueva.', 'cuchilla|Poné la cuchilla|Del corte que quieras, bien ajustada.', 'manija|Poné la papa y bajá la palanca|De un solo movimiento.', 'mano|Dedos lejos de la cuchilla|También al lavarla.', 'agua|Lavá y secá|El almidón seco traba la cuchilla.'],
    multiprocesadora: ['cuchilla|Poné el disco|Con la máquina desenchufada.', 'enchufe|Cerrá la tapa y prendé|No arranca si está mal cerrada.', 'balde|Cargá por la boca|Empujá siempre con el empujador.', 'mano|Nunca con la mano|Ni para destrabar: desenchufala primero.', LAVAR_E],
    discos: ['enchufe|Desenchufá la máquina|Siempre, antes de cambiarlos.', 'cuchilla|Poné el disco|Tiene que quedar bien asentado.', 'bien|Probá con poco|Y mirá el corte.', 'agua|Lavá y secá|Con cepillo: cortan.'],
    rallador: ['mesa|Apoyalo firme|Que no se mueva.', 'balde|Cargá trozos|Que entren cómodos por la boca.', 'mano|Empujá con la palanca|Nunca con los dedos.', 'agua|Limpialo en seco primero|Con cepillo. Después lavá y secá.'],
    exprimidor: ['cuchilla|Cortá la fruta al medio|', 'manija|Ponela y bajá la palanca|Hasta el fondo, sin golpear.', 'bien|Sacá la cáscara|Y seguí con la otra mitad.', 'agua|Enjuagalo enseguida|El jugo seco es ácido y mancha.'],
    delantal: ['mano|Ponételo sobre la ropa|Ajustá las tiras a tu medida.', 'agua|Lavalo al terminar|Con agua y detergente.', 'bien|Colgalo para secar|A la sombra.', 'ojo|Lejos del fuego|Y no lo planches.'],
    pinza: ['clip|Cargá los clips|Los que le corresponden, sin forzar.', 'ojo|Juntá las dos partes|Las dos tienen que quedar adentro de la boca.', 'mano|Apretá hasta el fondo|El anillo tiene que quedar cerrado.', 'bien|Probá que no se corra|Si queda abierto, repetilo.', 'aceite|Una gota de aceite|Cada tanto, en la articulación.'],
    'abrochadora-neumatica': [AIRE[0], AIRE[1], 'clip|Cargá los clips|Con el aire cortado.', 'aire|Conectá y apoyá la boca|Las dos partes adentro. Recién ahí, apretá el gatillo.', CORTAR_AIRE],
    revocadora: ['anteojos|Anteojos y guantes|El material salpica.', 'balde|Mezcla sin piedras|Ni muy seca ni muy líquida.', 'aire|Conectá el aire|Con el compresor que pide la ficha.', 'ojo|Cargá y tirá parejo|Siempre a la misma distancia de la pared.', 'agua|Lavala enseguida|Antes de que fragüe la mezcla.'],
    atadora: ['cinta|Poné la cinta|Y pasala hasta la punta.', 'clip|Cargá los clips|Sin forzar.', 'mano|Rodeá la planta|Apretá una vez para tomar la cinta y abrí.', 'bien|Apretá hasta el fondo|Abrocha y corta sola.', 'agua|Limpiala|Sacá restos de cinta y savia.'],
    injertadora: ['cuchilla|Elegí la cuchilla|U, V u Omega, bien ajustada.', 'agua|Desinfectala|Antes de cada planta.', 'corte|Cortá las dos partes|Del mismo grosor, para que encajen.', 'cinta|Uní y encintá|Que no entre aire ni agua.', 'mano|Guardala cerrada|En su estuche, seca.'],
    navaja: ['agua|Desinfectá la hoja|Antes de cada planta.', 'corte|Cortá alejándote del cuerpo|Un solo corte, limpio.', 'cinta|Uní y encintá|Que no entre aire ni agua.', 'aceite|Secala y cerrala|Con una gota de aceite en la hoja.'],
    'cinta-injerto': ['corte|Uní las dos partes|Que encajen bien.', 'cinta|Envolvé tirante|De abajo para arriba, sin dejar huecos.', 'ojo|Revisalo|Cuando prenda, aflojá o sacá la cinta.'],
    pasta: ['corte|Limpiá el corte|Tiene que estar parejo.', 'balde|Cubrilo todo|Con una capa pareja.', 'caja|Cerrá bien el pote|Para que no se seque.'],
    poda: ['ojo|Mirá el grosor|No cortes ramas más gruesas que las que admite.', 'corte|Cortá en diagonal|Y sin girar la tijera.', 'agua|Limpiá la hoja|Sacale la savia después de usarla.', 'aceite|Una gota de aceite|En la articulación. Guardala cerrada.'],
    altura: ['anteojos|Ponete anteojos y casco|Las ramas caen para tu lado.', 'ojo|Lejos de los cables|Nunca la uses cerca de la luz.', 'apretar|Trabá bien el largo|Antes de levantarla.', 'corte|Cortá parado al costado|Nunca abajo de la rama.', 'aceite|Limpiá y aceitá|La hoja y la articulación.'],
    amoladora: [AIRE[0], 'apretar|Poné el disco o la piedra|Con el aire cortado y bien ajustado.', AIRE[1], 'aire|Conectá y esperá que gire|Apoyala sin apretar.', CORTAR_AIRE],
    impacto: [AIRE[0], AIRE[1], 'apretar|Poné el tubo de impacto|De la medida justa y bien calzado.', 'aire|Elegí el sentido y conectá|Empezá las tuercas a mano.', CORTAR_AIRE],
    martillo: [AIRE[0], 'apretar|Poné el cincel|Con el aire cortado y el resorte bien ajustado.', AIRE[1], 'mano|Apoyá antes de apretar|Nunca lo dispares en el aire.', CORTAR_AIRE],
    resorte: ['aire|Desconectá el aire|Siempre, antes de cambiarlo.', 'apretar|Sacá el viejo|Y enroscá el nuevo hasta el fondo.', 'mano|Probá que trabe el cincel|No tiene que salirse.'],
    herramienta: [...AIRE, 'mano|Trabajá sin forzar|Dejá que la herramienta haga la fuerza.', CORTAR_AIRE],
    arenar: ['anteojos|Tapate bien|Anteojos cerrados, guantes y máscara para polvo.', 'balde|Arena seca y tamizada|Húmeda se traba.', 'aire|Conectá el aire|Con el compresor que pide la ficha.', 'ojo|Movela siempre|A la misma distancia, sin quedarte en un punto.', CORTAR_AIRE],
    pintar: ['balde|Colá y diluí la pintura|Como dice la lata.', 'aire|Aire limpio y seco|Usá un filtro y arrancá con poca presión.', 'ojo|Probá en un cartón|Ajustá la pintura y el abanico.', 'mano|Pasadas parejas|A la misma distancia y cruzadas.', 'agua|Lavala enseguida|Si se seca adentro, se tapa.'],
    textura: ['balde|Cargá la tolva|Con el material bien mezclado.', 'aire|Conectá el aire|Y arrancá con poca presión.', 'ojo|Probá en un cartón|Hasta que salga parejo.', 'agua|Lavala enseguida|Con agua y el aire puesto.'],
    remachar: [AIRE[0], AIRE[1], 'apretar|Boquilla del mismo diámetro|Que el remache.', 'mano|Remache hasta el fondo|Apoyá derecho y apretá el gatillo.', CORTAR_AIRE],
    engrasar: ['balde|Cargá la grasa|Sin dejar burbujas de aire.', 'agua|Limpiá el alemite|Si no, le metés tierra.', 'apretar|Encajá la punta derecha|Y dale hasta que asome grasa nueva.', 'bien|Limpiá lo que sobra|'],
    'engrasar-aire': ['balde|Cargá la grasa|Con el aire cortado y sin burbujas.', 'aire|Conectá el aire|Con la presión que dice la ficha.', 'apretar|Limpiá y encajá la punta|Dale hasta que asome grasa nueva.', CORTAR_AIRE],
    sopletear: ['anteojos|Ponete anteojos|Siempre: vuela todo.', 'aire|Conectá el aire|Y probá con un toque corto.', 'mano|Nunca a una persona|Ni para limpiar la ropa.', CORTAR_AIRE],
    'kit-aire': ['anteojos|Ponete anteojos|Con cualquiera de las piezas.', 'aire|Enchufá la pieza al acople|Tiene que hacer clic.', 'mano|Usá una por vez|Y soltá el aire antes de cambiarla.', 'agua|Lavá la pistola de pintar|Apenas terminás.'],
    inflar: ['ojo|Mirá la presión que lleva|Está escrita en el auto o en la cubierta.', 'aire|Apretá el pico en la válvula|Que no se escape aire.', 'presion|Inflá de a poco|Y mirá el manómetro.', 'bien|Poné la tapita|'],
    medir: ['ojo|Con la rueda fría|Así la medida es la correcta.', 'aire|Apretalo derecho en la válvula|Que no se escape aire.', 'presion|Leé el número|Y comparalo con el que lleva tu rueda.'],
    acople: ['aire|Sin presión en la línea|Cortá el aire antes de ponerlo.', 'cinta|Teflón en la rosca|Tres vueltas, en el sentido de la rosca.', 'apretar|Apretá con llave|Firme, sin pasarte.', 'agua|Probá con agua y jabón|Si hace burbujas, pierde.'],
    manguera: ['ojo|Revisala antes de usarla|Que no tenga cortes ni globos.', 'aire|Conectala sin presión|Tiene que hacer clic o quedar bien roscada.', 'mano|Desplegala sin nudos|Y que no la pise nadie.', 'caja|Soltá el aire y enrollala|Lejos del sol.'],
    filtro: ['aire|Sin presión en la línea|Cortá el aire antes de ponerlo.', 'ojo|Mirá la flecha|El aire va para ese lado.', 'cinta|Teflón y apretá|El vaso queda para abajo.', 'agua|Vaciá el agua seguido|Antes de que llegue al filtro.'],
    regulador: ['aire|Sin presión en la línea|Cortá el aire antes de ponerlo.', 'ojo|Mirá la flecha|El aire va para ese lado.', 'presion|Girá la perilla de a poco|Mirando el manómetro.', 'agua|Probá con agua y jabón|Si hace burbujas, pierde.'],
    lubricador: ['aire|Sin presión en la línea|Cortá el aire antes de ponerlo.', 'aceite|Cargá aceite para neumáticas|No uses aceite de motor.', 'ojo|Cerca de la herramienta|Y después del filtro.', 'bien|Fijate que baje el aceite|Rellenalo antes de que se vacíe.'],
    presostato: ['enchufe|Cortá la luz y vaciá el tanque|Antes de tocar nada.', 'mano|Que lo ponga un electricista|Lleva corriente: no improvises.', 'cinta|Teflón y apretá|Firme, sin pasarte.', 'presion|Probá que corte solo|Si no corta, apagalo y consultanos.'],
    valvula: ['aire|Vaciá el tanque|Sin nada de presión.', 'ojo|Mirá que sea la misma rosca|Y para qué lado va.', 'cinta|Teflón y apretá|Firme, sin pasarte.', 'agua|Probá con agua y jabón|Si hace burbujas, pierde.'],
    repuesto: ['ojo|Fijate que sea la medida|Comparalo con el que sacás.', 'enchufe|Todo apagado|Antes de cambiarlo.', 'apretar|Ponelo y ajustá|Firme, sin forzar.', 'bien|Probá despacio|Antes de trabajar.'],
    general: ['ojo|Revisalo antes de usarlo|Que no le falte nada.', 'mano|Usalo para lo que es|Y con las manos secas.', 'agua|Limpialo al terminar|Y guardalo seco.'],
  };
  // en orden: gana la primera que coincide con el nombre
  const TIPOS = [[/^kit de rollos/i, 'atadora'], [/^clips/i, 'clips'], [/^cuchilla y disco/i, 'cuchilla-disco'], [/^picadora.*el[eé]ctrica/i, 'picadora-electrica'], [/^picadora/i, 'picadora-manual'],
    [/^clipeadora.*neum/i, 'clipeadora-neumatica'], [/^clipeadora.*el[eé]ctrica/i, 'clipeadora-electrica'], [/^clipeadora/i, 'clipeadora-manual'], [/boquillas? para embut/i, 'boquillas'], [/^resorte/i, 'resorte'], [/^manija/i, 'repuesto'],
    [/^embutidora.*el[eé]ctrica/i, 'embutidora-electrica'], [/^embutidora/i, 'embutidora-manual'], [/^churrera/i, 'churrera'], [/^atadora de embut/i, 'atadora-embutidos'], [/^mezcladora.*el[eé]ctrica/i, 'mezcladora-electrica'], [/^mezcladora/i, 'mezcladora-manual'],
    [/^formadora/i, 'hamburguesas'], [/^tiernizador.*el[eé]ctrico/i, 'tiernizador-electrico'], [/^tiernizador/i, 'tiernizador-manual'], [/^cortadora de fiambre/i, 'fiambre'], [/^peladora/i, 'peladora-papas'], [/^cortadora de papas/i, 'cortadora-papas'],
    [/^juego de discos/i, 'discos'], [/^multiproc/i, 'multiprocesadora'], [/^rallador/i, 'rallador'], [/^exprimidor/i, 'exprimidor'], [/^(delantal|mangas)/i, 'delantal'], [/^pinza abroch/i, 'pinza'], [/^abrochadora neum/i, 'abrochadora-neumatica'],
    [/^revocadora/i, 'revocadora'], [/^atadora/i, 'atadora'], [/^cinta.*injert/i, 'cinta-injerto'], [/^pasta/i, 'pasta'], [/^tijera.*injert/i, 'injertadora'], [/^navaja/i, 'navaja'], [/altura|^p[eé]rtiga/i, 'altura'], [/^tijera/i, 'poda'],
    [/^amoladora/i, 'amoladora'], [/^llave de impacto/i, 'impacto'], [/^martillo/i, 'martillo'], [/^(lijadora|cizalla)/i, 'herramienta'], [/aren/i, 'arenar'], [/tolva/i, 'textura'], [/^pistola de pintar/i, 'pintar'], [/^remachadora/i, 'remachar'],
    [/^engrasadora manual/i, 'engrasar'], [/^engrasadora/i, 'engrasar-aire'], [/sopletear/i, 'sopletear'], [/^kit 5/i, 'kit-aire'], [/inflar/i, 'inflar'], [/^manguera/i, 'manguera'], [/^man[oó]metro medidor/i, 'medir'], [/^man[oó]metro/i, 'valvula'],
    [/^mini lubric/i, 'lubricador'], [/acople r[aá]pido/i, 'acople'], [/^filtro/i, 'filtro'], [/presostato/i, 'presostato'], [/^regulador/i, 'regulador'], [/^v[aá]lvula/i, 'valvula']];
  const tipo = p => (TIPOS.find(([r]) => r.test(p.name)) || [0, 'general'])[1];
  /** La guía de esa máquina (js/guias.js) o, si no tiene una propia, la general de su tipo: { pasos, datos, fallas, propia }. */
  function guia(p) {
    const g = window.GUIAS?.(p.id);
    return g ? { ...g, propia: true } : { pasos: GUIAS[tipo(p)].map(x => { const [ver, titulo, detalle] = x.split('|'); return { ver, titulo, detalle }; }), datos: [], fallas: [] };
  }
  /** Cómo se cuenta cada insumo, y cuántas piezas trae cada uno: 3 cajas son 13.200 clips. */
  const NOMBRES = { clips: ['caja', 'cajas'], 'cuchilla-disco': ['juego', 'juegos'], boquillas: ['juego', 'juegos'], discos: ['juego', 'juegos'], 'cinta-injerto': ['pack', 'packs'], pasta: ['pote', 'potes'], manguera: ['manguera', 'mangueras'], resorte: ['resorte', 'resortes'] };
  const cosas = (p, n) => (p.id === 158 ? ['kit', 'kits'] : NOMBRES[tipo(p)] || ['unidad', 'unidades'])[n === 1 ? 0 : 1];
  const TRAE = { 61: 1000 };  // lo que no dice el nombre pero sí la caja
  function trae(p) {
    if (tipo(p) === 'clips') { const n = TRAE[p.id] || Number((corto(p).trae || '').replace(/\D/g, '')); return n ? [n, 'clips'] : null; }
    return { 141: [3, 'rollos'], 158: [20, 'rollos y sus clips'], 76: [4, 'boquillas'] }[p.id] || null;
  }

  // ---------- qué insumo lleva cada uno: solo lo confirmado por la ficha, la foto o la caja. Un clip parecido entra y se traba: ante la duda, va en PIDE ----------
  const LLEVA = { 1: [154], 4: [159], 5: [57], 54: [57], 6: [61], 14: [161], 56: [161], 137: [160], 16: [143, 158], 9: [98], 71: [98], 24: [117, 38], 122: [117, 38], 17: [141, 145], 142: [141, 145], 3: [51], 134: [51], 135: [51], 136: [51],
    10: [76, 97], 60: [76, 97], 63: [76, 97], 64: [76, 97], 70: [76], 8: [76], 77: [76], 100: [76], 101: [76],
    65: [76, 97], 68: [76, 97], 73: [76, 97], 80: [76, 97], 89: [76, 97], 94: [76, 97],  // las churreras son la misma máquina: misma manija y mismas boquillas
    146: [141, 145], 151: [141, 145], 162: [141, 145], 163: [141, 145], 15: [145], 18: [145], 20: [145], 144: [145], 148: [145], 149: [145], 150: [145], 105: [47],
    21: [38], 25: [38], 26: [38], 28: [38], 30: [38], 131: [38], 132: [38],  // entrada de aire de 1/4, como el lubricador
    23: [37], 121: [37], 32: [37], 33: [37], 118: [37], 126: [37], 127: [37], 129: [37], 133: [37], 27: [37], 115: [37], 119: [37], 128: [37] };
  /** Lo que lleva y no se puede pedir de un toque: no tiene ficha propia, o falta confirmar cuál es. [qué, aclaración] */
  const CUAL = 'Hay varios parecidos: te confirmamos cuál es el de tu máquina.';
  const PIDE = { 2: ['clips para gaviones', 'Vienen en tiras de 50.'], 139: ['clips para gaviones', 'Vienen en cajas de 1.600.'], 15: ['hoja o resorte de repuesto', ''], 55: ['clips', CUAL], 179: ['clips', CUAL], 138: ['clips', CUAL], 140: ['clips', CUAL],
    66: ['cuchilla y disco N° 12', ''], 164: ['cuchilla y disco N° 12', ''], 11: ['hilo para atar', ''], 103: ['hilo para atar', ''] };
  const pide = p => PIDE[p.id] || null;
  /** Lo que no es una máquina y se vuelve a comprar igual: se ofrece otro del mismo. */
  const seRepone = p => ['acople', 'manguera', 'filtro', 'regulador', 'lubricador', 'presostato', 'valvula', 'delantal'].includes(tipo(p));
  const numero = p => (/N° (\d+)/.exec(p.name) || [])[1];
  // ---------- nombres cortos: en la caja dice C506, no el nombre entero ----------
  const SIGLA = /\b(C50\d|HR23|A-?\d{2}|tipo C)\b/i;
  function corto(p) {
    const mm = tipo(p) === 'cuchilla-disco' && /([\d,]+) mm/.exec(p.name);
    if (mm) return { sigla: mm[1] + ' mm', para: `Cuchilla y disco N° ${numero(p)}`, trae: '', orden: parseFloat(mm[1].replace(',', '.')) };
    const c = SIGLA.exec(p.name) || SIGLA.exec(p.short || ''), para = /para (?:la )?(.+?)(?: x [\d.]+ u|, caja.*)?$/i.exec(p.name);
    const u = /([\d.]{4,}) (?:clips|u\b|unidades)/i.exec(p.name + ' ' + (p.short || ''));
    return { sigla: c ? c[1].replace(/^tipo/i, 'Tipo') : '', para: para ? 'Para ' + para[1].toLowerCase() : p.name, trae: u ? `Caja de ${Number(u[1].replace(/\./g, '')).toLocaleString('es-AR')}` : '' };
  }
  const esInsumo = p => ['clips', 'cuchilla-disco', 'boquillas', 'discos', 'repuesto', 'resorte', 'cinta-injerto', 'pasta'].includes(tipo(p)) || p.id === 158 || p.id === 51;
  function insumos(p, todos) {
    if (esInsumo(p)) return [p];
    if (/^picadora/i.test(p.name)) return todos.filter(x => tipo(x) === 'cuchilla-disco' && numero(x) === numero(p));
    const l = (LLEVA[p.id] || []).map(i => todos.find(x => x.id === i)).filter(Boolean);
    return l.length || !seRepone(p) ? l : [p];
  }
  /** La máquina que usa ese insumo, para elegir por la foto de la máquina. */
  const maquinasDe = (id, todos) => todos.filter(p => (LLEVA[p.id] || []).includes(id));

  // ---------- un QR para toda una familia: el cliente elige el suyo ----------
  const FAMILIAS = {
    clips: { nombre: 'Clips', titulo: '¿Qué clip usás?', ayuda: 'Fijate en la caja, o elegí tu máquina.', sticker: '¿Te quedás sin clips?', es: p => tipo(p) === 'clips' },
    picadoras: { nombre: 'Picadoras', titulo: '¿Qué picadora tenés?', ayuda: 'El número está grabado en la boca.', sticker: '¿Cómo se usa?', es: p => /^picadora/i.test(p.name), porNumero: true },
    clipeadoras: { nombre: 'Clipeadoras', titulo: '¿Qué clipeadora tenés?', ayuda: 'Elegí la que se parece a la tuya.', sticker: '¿Cómo se usa?', es: p => /^clipeadora/i.test(p.name) },
    abrochadoras: { nombre: 'Abrochadoras', titulo: '¿Qué abrochadora tenés?', ayuda: 'Elegí la que se parece a la tuya.', sticker: '¿Cómo se usa?', es: p => /^(pinza abroch|abrochadora)/i.test(p.name) },
    embutidoras: { nombre: 'Embutidoras', titulo: '¿Qué embutidora tenés?', ayuda: 'Elegí la que se parece a la tuya.', sticker: '¿Cómo se usa?', es: p => /^embutidora/i.test(p.name) },
    atadoras: { nombre: 'Atadoras', titulo: '¿Qué atadora tenés?', ayuda: 'Elegí la que se parece a la tuya.', sticker: '¿Cómo se usa?', es: p => /^atadora/i.test(p.name) },
  };
  // productos que se unieron con otro (los mismos que redirige vercel.json): su sticker tiene que seguir andando
  const MOVIDOS = { 152: 57, 153: 58, 156: 143, 157: 61, 178: 177 };
  /** Lo que hay adentro de un QR nuestro: { id } o { familia }, y `insumos` si es el sticker para pedir. null si no es nuestro. */
  function leer(texto) {
    const m = /^(?:https?:\/\/(?:www\.)?ebtools\.com\.ar)?\/q\/([a-z0-9-]+)(\/insumos)?\/?(?:[?#].*)?$/i.exec(String(texto || '').trim());
    if (!m) return null;
    const c = m[1].toLowerCase(), pedir = !!m[2];
    return /^\d{1,9}$/.test(c) ? { id: MOVIDOS[c] || Number(c), insumos: pedir } : Object.hasOwn(FAMILIAS, c) ? { familia: c, insumos: pedir } : null;
  }
  const link = (codigo, pedir) => `https://www.ebtools.com.ar/q/${codigo}${pedir ? '/insumos' : ''}`;
  return { tipo, corto, guia, cosas, trae, insumos, pide, esInsumo, maquinasDe, numero, FAMILIAS, GUIAS, leer, link };
})();
