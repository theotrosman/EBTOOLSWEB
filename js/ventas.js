/* ===== EBTOOLS — VENTAS =====
   Se anota qué se vendió y a quién. Eso no resta stock: la venta queda por despachar hasta que alguien escanea lo que sale
   y elige de qué venta es (js/stock.js). Mientras la verificación con el QR está apagada no se escanea nada: se dice si ya salió.
   Todo pasa por funciones de la base (db/schema.sql, VENTAS).
   Las de Mercado Libre entran solas (api/_lib/mercadolibre.py), y se cierran solas cuando allá dicen que salieron. De cada publicación
   una persona dice, una sola vez, qué sale del depósito: un producto o, si es un kit, todo lo que trae. */
const Ventas = (() => {
  const CANALES = { directo: 'Directa', mercadolibre: 'Mercado Libre', qr: 'Pedido por QR' };
  const ESTADOS = [['pendiente', 'Por despachar'], ['despachada', 'Despachadas'], ['cancelada', 'Canceladas']];
  let estado = 'pendiente', busca = '', sinConfirmar = 0, lista = [], ml = null, unir = null, f = null, sueltas = 0;  // f: la venta que se está anotando. sueltas: publicaciones que nadie dijo qué son
  let qr = null;  // ¿hay que escanear lo que sale? null: no se sabe, y queda todo como si hiciera falta
  const plano = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const canal = c => `<span class="ve-canal ${c}">${CANALES[c] || c}</span>`;
  const fallo = e => /42883|42P01|PGRST20[025]/.test(e.code || '') ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : e.code ? e.message : 'No hay internet. Probá de nuevo.';

  // ---------- Mercado Libre ----------
  async function pedir(a, datos = {}) {
    const { data } = await sb.auth.getSession();
    const r = await fetch('/api/prospector?a=' + a, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Panel': data.session?.access_token || '' }, body: JSON.stringify(datos) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || 'No se pudo. Probá de nuevo.');
    return j;
  }
  function pintarMl(yendo) {
    const c = $('ve-ml'), hace = ml?.sincronizado && relativeTime(ml.sincronizado);
    c.hidden = !ml; if (c.hidden) return;
    c.innerHTML = `${canal('mercadolibre')}<p>${!ml.conectada ? 'Se está por conectar. Sus ventas van a entrar solas: <b>no hace falta anotarlas</b>.' : `<b>${esc(ml.cuenta)}</b> ${yendo ? 'Buscando ventas nuevas…' : ml.error ? `<br><em>${esc(ml.error)}</em>` : hace ? 'Actualizado ' + esc(hace) : ''}`}</p>
      ${!ml.conectada && !(ml.configurada && yo?.admin) ? '' : !ml.conectada ? '<button type="button" class="btn-primary" data-ml="conectar">Conectar Mercado Libre</button>' : `${yo.admin && ml.error && /permiso/.test(ml.error) ? '<button type="button" class="btn-primary" data-ml="conectar">Volver a conectar</button>' : ''}<button type="button" class="btn-ghost" data-ml="unir">Publicaciones${sueltas ? ` <b>${sueltas} sin unir</b>` : ''}</button><button type="button" class="btn-ghost" data-ml="traer"${yendo ? ' disabled' : ''}>Actualizar</button>`}`;
  }
  /** Pide lo nuevo. El servidor no lo busca dos veces en menos de un minuto, así que se puede llamar al abrir cualquier pantalla. */
  async function traer(avisar) {
    if (ml?.conectada) pintarMl(true);
    try {
      ml = await pedir('ml_traer');
      if (ml.nuevas) toast(ml.nuevas === 1 ? 'Entró 1 venta de Mercado Libre' : `Entraron ${ml.nuevas} ventas de Mercado Libre`); else if (avisar) toast(ml.error || 'No hay ventas nuevas', !!ml.error);
    } catch (e) { if (avisar) toast(e.message || 'No hay internet.', true); }
    pintarMl();
    return ml;
  }
  async function conectar(b) {
    b.disabled = true;
    try { location.href = (await pedir('ml_conectar')).url; } catch (e) { b.disabled = false; toast(e.message, true); }
  }
  /** Mercado Libre vuelve a /panel?code=…&state=…: se guarda el permiso y se limpia la dirección. */
  async function volver() {
    const q = new URLSearchParams(location.search);
    if (!q.get('state') || !(q.get('code') || q.get('error'))) return;
    history.replaceState(null, '', '/panel#ventas');
    pestana('ventas')?.click();
    if (!q.get('code')) return toast('No se dio el permiso en Mercado Libre.', true);
    try { ml = await pedir('ml_volver', { code: q.get('code'), state: q.get('state') }); pintarMl(); toast(`Conectado con ${ml.cuenta}. Traigo las ventas…`); await traer(); cargar(); } catch (e) { toast(e.message, true); }
  }

  // ---------- verificación con el QR ----------
  /** La prende y la apaga quien administra, y vale para todas las ventas: las de Mercado Libre y las que se anotan. */
  async function verQr() {
    const { data, error } = await sb.rpc('qr_ver');
    if (!error) qr = typeof data === 'boolean' ? data : null;  // sin internet, queda lo que se sabía
    pintarQr();
  }
  function pintarQr() {
    $('ve-intro').textContent = `Anotá lo que se vende. ${qr === false ? 'Lo de Mercado Libre entra solo, y se cierra solo cuando sale.' : 'El stock baja cuando lo escanean al salir y eligen la venta.'}`;
    pintarGuardar();
    $('ve-qr').hidden = qr === null || !yo.admin; $('ve-informe').hidden = !yo.admin;
    $('ve-llave').setAttribute('aria-checked', String(!!qr));
    $('ve-qr-e').textContent = qr ? 'Prendida' : 'Apagada'; $('ve-qr-e').classList.toggle('so-bien', !!qr);
    $('ve-qr-p').textContent = qr ? 'Todo lo que sale se escanea: las ventas de Mercado Libre y las que se anotan.' : 'Nadie tiene que escanear lo que sale, y ninguna venta se marca como sospechosa. Prendela cuando el stock esté contado.';
  }
  async function tocarQr() {
    const b = $('ve-llave');
    if (qr) { if (confirm('¿Apagar la verificación? Desde ahora nadie tiene que escanear lo que sale.')) guardarQr(false, false, [b]); return; }
    // lo de Mercado Libre no se pregunta: se mira allá qué ya salió. Lo que no se pueda ver queda por despachar
    const d = $('ve-hoja'), n = c => Number(c).toLocaleString('es-AR'), hoja = x => { d.innerHTML = `<div class="ve-tit"><h3 id="ve-hoja-t">Prender la verificación</h3><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>${x}`; };
    hoja('<p class="check-hint" id="ve-mirando">Me fijo qué ya salió…</p>'); d.classList.add('li-hoja'); d.showModal();
    if (ml?.conectada) await pedir('ml_salieron').catch(() => {});
    const quedan = () => sb.from('ventas').select('id', { count: 'exact', head: true }).eq('estado', 'pendiente');
    const [de, a] = await Promise.all([quedan().eq('canal', 'mercadolibre'), quedan().neq('canal', 'mercadolibre')]);
    if (!d.open || !$('ve-mirando')) return;  // la cerró mientras tanto
    if (de.error || a.error) { d.close(); return toast(fallo(de.error || a.error), true); }
    const una = a.count === 1;
    hoja(`<p class="ve-dice">Desde ahora hay que escanear todo lo que sale: las ventas de Mercado Libre y las que se anotan.</p>
      ${de.count ? `<p class="ve-dice">De Mercado Libre ${de.count === 1 ? 'queda <b>1 venta</b> que todavía no salió: se escanea cuando salga' : `quedan <b>${n(de.count)} ventas</b> que todavía no salieron: se escanean cuando salgan`}.</p>` : ''}
      ${a.count ? `<div class="ve-quedan"><b>${una ? 'Hay 1 venta anotada por despachar. ¿Ya salió?' : `Hay ${n(a.count)} ventas anotadas por despachar. ¿Ya salieron?`}</b><p>Si ya ${una ? 'salió, pasa' : 'salieron, pasan'} a Despachadas. Si todavía ${una ? 'está acá, se escanea cuando salga' : 'están acá, se escanean cuando salgan'}.</p></div>` : ''}
      <p class="st-error" id="ve-error" role="alert"></p>
      ${a.count ? `<button type="button" class="btn-primary has-changes" data-prender="si">Sí, ya ${una ? 'salió' : 'salieron'}</button><button type="button" class="btn-ghost" data-prender="no">No, todavía ${una ? 'está' : 'están'} acá</button>` : '<button type="button" class="btn-primary has-changes" data-prender="no">Prender</button>'}`);
  }
  async function guardarQr(prendida, salieron, botones) {
    botones.forEach(b => { b.disabled = true; });
    const { data, error } = await sb.rpc('qr_guardar', { prendida, salieron });
    botones.forEach(b => { b.disabled = false; });
    const d = $('ve-hoja');
    if (error) { if (d.open) $('ve-error').textContent = fallo(error); else toast(fallo(error), true); return; }
    qr = prendida; pintarQr(); if (d.open) d.close();
    toast(!prendida ? 'Verificación apagada' : !data ? 'Verificación prendida' : `Verificación prendida. ${data === 1 ? 'Una venta pasó' : `${Number(data).toLocaleString('es-AR')} ventas pasaron`} a Despachadas`);
    estado = 'pendiente'; cargar();
  }

  // ---------- qué sale del depósito con cada publicación ----------
  /** Lo arma siempre una persona: el título no dice cuántas cajas trae ni con qué insumos viene. [{ producto, unidades }], y un kit lleva varios. */
  const trae = p => p.product_id ? [{ producto: p.product_id, unidades: p.unidades || 1 }, ...(p.ademas || [])] : [];
  const nuestro = id => state.products.find(x => x.id === id), nombre = id => nuestro(id)?.name || 'Un producto que ya no está';
  /** Lo que sale, un renglón por producto. */
  const dicho = p => p.ignorar ? ['No lleva stock'] : trae(p).map((x, i, l) => `${l.length > 1 || x.unidades > 1 ? x.unidades + ' × ' : ''}${nombre(x.producto)}`);
  async function abrirUnir(item, variante) {
    const d = $('ve-hoja'); d.innerHTML = '<div class="ve-tit"><h3 id="ve-hoja-t">Publicaciones de Mercado Libre</h3><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div><p class="check-hint">Un segundo…</p>';
    if (!d.open) d.showModal();
    try {
      const [{ publicaciones }, { data, error }] = await Promise.all([pedir('ml_dudosas'), sb.from('ml_publicaciones').select('*').or('product_id.not.is.null,ignorar.is.true').order('titulo')]);
      if (error) throw new Error(fallo(error));
      unir = { faltan: publicaciones, unidas: data, ver: publicaciones.length ? 'faltan' : 'unidas', q: '', trae: [], textos: {} };
      const i = unir.faltan.findIndex(p => p.item === item && p.variante === (variante || '')); if (i > 0) unir.faltan.unshift(unir.faltan.splice(i, 1)[0]);
      pintarUnir();
    } catch (e) { d.querySelector('.check-hint').textContent = e.message; }
  }
  const fotoMl = p => `<span class="st-foto">${/^https:\/\//.test(p.foto || '') ? `<img src="${esc(p.foto)}" alt="" loading="lazy" referrerpolicy="no-referrer">` : ''}</span>`;
  const opcion = p => `<button type="button" data-es="${p.id}"><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 160))}" alt="">` : ''}</span><b>${esc(p.name)}</b></button>`;
  const buscados = texto => { const q = plano(texto).split(/\s+/).filter(Boolean); return q.length ? state.products.filter(p => q.every(x => plano(p.name).includes(x))).slice(0, 6) : null; };
  /** Qué más hay que agarrar: las partes de un kit del catálogo, o lo que viene con una máquina. Lo suma la base al guardar. */
  const partes = id => { const l = nuestro(id)?.lleva || [], otras = l.filter(x => x.producto !== id); return !otras.length || l.length < 2 ? '' : (otras.length < l.length ? 'Viene con: ' : 'Sale: ') + otras.map(x => (x.unidades > 1 ? x.unidades + ' × ' : '') + nombre(x.producto)).join(', '); };
  /** No tiene stock propio: es un kit, o está cargado dos veces. En una publicación se elige cada cosa que trae, así que solo hace falta decir las partes de esos. */
  const ajeno = id => { const l = nuestro(id)?.lleva || []; return l.length > 0 && !l.some(x => x.producto === id); }, otroKit = id => ajeno(id) ? partes(id) : '';
  const linea = (img, nombre, cuantos, n, abajo = '') => `<div class="ve-linea"><span class="st-foto">${img ? `<img src="${esc(mini(img, 120))}" alt="">` : ''}</span><b>${esc(nombre)}${abajo ? `<small>${esc(abajo)}</small>` : ''}</b><div><button type="button" class="icon-btn" data-menos="${n}" aria-label="Una menos">−</button><input data-n="${n}" inputmode="numeric" maxlength="6" value="${cuantos || ''}" aria-label="Cantidad de ${esc(nombre)}"><button type="button" class="icon-btn" data-mas="${n}" aria-label="Una más">+</button></div></div>`;
  function pintarUnir() {
    const u = unir, p = u.faltan[0];
    $('ve-hoja').innerHTML = `<div class="ve-tit"><h3 id="ve-hoja-t">Publicaciones de Mercado Libre</h3><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>
      <div class="st-modos" role="group" aria-label="Cuáles ver"><button type="button" data-ver="faltan" aria-pressed="${u.ver === 'faltan'}">Faltan unir (${u.faltan.length})</button><button type="button" data-ver="unidas" aria-pressed="${u.ver === 'unidas'}">Unidas (${u.unidas.length})</button></div>
      ${u.ver === 'unidas' ? `<input id="ve-filtro" type="search" autocomplete="off" placeholder="Buscar una publicación o un producto" aria-label="Buscar una publicación o un producto" value="${esc(u.q)}"><div class="ve-unidas" id="ve-unidas"></div>${yo.admin ? '<button type="button" class="enlace" data-h="desconectar">Desconectar Mercado Libre</button>' : ''}`
      : !p ? '<p class="st-aviso">Están todas unidas: de cada venta que entra ya se sabe qué tiene que salir.</p>'
      : `<div class="ve-pub">${fotoMl(p)}<b>${esc(p.titulo)}</b></div><div class="ve-texto" id="ve-texto" role="region" aria-label="Lo que dice la publicación" tabindex="0" hidden></div>
        <div><p class="st-pregunta">¿Qué sale del depósito?</p><p class="check-hint">Con cada una que se vende. Si es un kit o viene con insumos, agregá todo lo que trae.</p></div>
        <div id="ve-trae"></div><div class="et-res" id="ve-opciones"></div>
        <input id="ve-otro" type="search" autocomplete="off" placeholder="Buscar un producto" aria-label="Buscar un producto"><div class="et-res" id="ve-res"></div>
        <p class="st-error" id="ve-error" role="alert"></p><button type="button" class="btn-primary has-changes" data-h="unir">Guardar</button><button type="button" class="btn-ghost" data-h="sinstock">No lleva stock</button><button type="button" class="enlace" data-h="saltear">Verla después</button>`}`;
    if (u.ver === 'unidas') pintarUnidas(); else if (p) { pintarTrae(); leerTexto(p); }
  }
  function pintarTrae() {
    const ya = unir.trae.map(x => x.producto);
    $('ve-trae').innerHTML = unir.trae.map((x, n) => linea(nuestro(x.producto)?.img, nombre(x.producto), x.unidades, n, otroKit(x.producto))).join('');
    $('ve-opciones').innerHTML = (unir.faltan[0].parecidos || []).filter(id => !ya.includes(id)).map(nuestro).filter(Boolean).map(opcion).join('');
    $('ve-hoja').querySelector('[data-h=unir]').disabled = !ya.length;
  }
  /** El texto de la publicación, tal como está allá: ahí dice cuántas cajas trae. Si no se puede traer, se une igual. */
  async function leerTexto(p) {
    const u = unir;
    if (!(p.item in u.textos)) { const r = await pedir('ml_dice', { items: [p.item] }).catch(() => null); u.textos[p.item] = r?.dice?.[p.item] || ''; }
    const c = $('ve-texto'); if (!c || unir !== u || u.faltan[0] !== p) return;
    c.textContent = u.textos[p.item]; c.hidden = !c.textContent;
  }
  function pintarUnidas() {
    const q = plano(unir.q).split(/\s+/).filter(Boolean);
    $('ve-unidas').innerHTML = unir.unidas.filter(p => { const t = plano(p.titulo + ' ' + dicho(p).join(' ')); return q.every(x => t.includes(x)); }).map(p => `<div>${fotoMl(p)}<p><b>${esc(p.titulo)}</b>${dicho(p).map(x => `<small>${esc(x)}</small>`).join('')}</p><button type="button" class="btn-ghost" data-cambiar="${esc(p.item)}" data-variante="${esc(p.variante)}">Cambiar</button></div>`).join('') || '<p class="check-hint">No encontré ninguna.</p>';
  }
  async function guardarTrae(b, nada) {
    const p = unir.faltan[0], l = nada ? [] : unir.trae.filter(x => x.unidades > 0), como = { product_id: l[0]?.producto || null, unidades: l[0]?.unidades || 1, ademas: l.slice(1), ignorar: !l.length };
    if (!nada && !l.length) { $('ve-error').textContent = 'Agregá qué sale.'; return; }
    b.disabled = true;
    const { error } = await sb.rpc('ml_vincular', { lista: [{ item: p.item, variante: p.variante, producto: como.product_id, unidades: como.unidades, ademas: como.ademas, ignorar: como.ignorar }] });
    b.disabled = false;
    if (error) { $('ve-error').textContent = fallo(error); return; }
    unir.faltan.shift(); unir.unidas = unir.unidas.filter(x => x.item !== p.item || x.variante !== p.variante).concat({ ...p, ...como, vinculo: yo.nombre }); unir.trae = [];
    sueltas = unir.faltan.length; pintarMl(); pintarUnir(); cargar();
  }
  async function contarSueltas() {
    const { count, error } = await sb.from('ml_publicaciones').select('item', { count: 'exact', head: true }).is('product_id', null).is('ignorar', false);
    if (!error) { sueltas = count || 0; pintarMl(); }
  }

  // ---------- lista ----------
  /** Las que anotó quien escaneaba porque no estaban: alguien de Ventas dice si existen. Se cuentan en el menú, como los pedidos. */
  async function contar() {
    if (!puede('ventas')) return;
    const { count, error } = await sb.from('ventas').select('id', { count: 'exact', head: true }).eq('confirmacion', 'pendiente').neq('estado', 'cancelada');
    sinConfirmar = error ? 0 : count || 0;
    document.querySelectorAll('[data-ventas]').forEach(x => { x.textContent = sinConfirmar || ''; x.hidden = !sinConfirmar; });
  }
  const MARCA = { pendiente: '<span class="tag warn">Sin confirmar</span>', rechazada: '<span class="tag so-mal">No la reconocen</span>' };
  function decidir(v) {
    if (!MARCA[v.confirmacion] || v.estado === 'cancelada') return '';
    if (v.quien === yo.id && !yo.admin) return '<p class="check-hint">La anotaste vos: la confirma otra persona.</p>';
    return `<div><button type="button" class="${v.confirmacion === 'pendiente' ? 'btn-primary' : 'btn-ghost'}" data-confirmar="${esc(v.id)}">Confirmar</button>${v.confirmacion === 'pendiente' ? `<button type="button" class="enlace" data-rechazar="${esc(v.id)}">Esta venta no existe</button>` : ''}</div>`;
  }
  function pintar() {
    $('ve-estados').innerHTML = [...(sinConfirmar || estado === 'confirmar' ? [['confirmar', `Por confirmar${sinConfirmar ? ` (${sinConfirmar})` : ''}`]] : []), ...ESTADOS].map(([k, t]) => `<button type="button" class="pill${k === estado ? ' on' : ''}" data-e="${k}">${t}</button>`).join('');
    const q = plano(busca).split(/\s+/).filter(Boolean), l = lista.filter(v => { const t = plano(`${v.id} ${v.cliente} ${v.referencia} ${v.venta_items.map(i => i.producto).join(' ')} ${(v.ml_lineas || []).map(i => i.ml_publicaciones?.titulo).join(' ')}`); return q.every(x => t.includes(x)); });
    $('ve-lista').innerHTML = l.map(v => {
      const afuera = v.venta_items.reduce((t, i) => t + i.despachado - i.devuelto, 0), salio = v.venta_items.reduce((t, i) => t + i.despachado, 0), deAlla = (v.ml_lineas || []).filter(l => !l.cancelada && l.ml_publicaciones), sinUnir = deAlla.filter(l => !l.de_full && !l.ml_publicaciones.product_id && !l.ml_publicaciones.ignorar);
      // de un kit salen varias cosas: se dice con qué nombre se vendió
      const kits = deAlla.filter(l => !l.de_full && (l.ml_publicaciones.ademas?.length || l.ml_publicaciones.unidades > 1 || ajeno(l.ml_publicaciones.product_id)));
      // las de Mercado Libre se cierran solas. A mano, solo si no va por su envío o si pasaron días y no avisó
      const sinEnvio = (v.ml_lineas || []).some(l => l.envio === '-'), vieja = Date.now() - new Date(v.created_at) > 5 * 864e5;
      return `<article class="pe-item ve-item"><header><b>${esc(v.cliente)}</b><span>N.º ${esc(v.id)}</span></header><div>${canal(v.canal)}${MARCA[v.confirmacion] || ''}${v.referencia ? `<small>${esc(v.referencia)}</small>` : ''}</div>${v.aviso ? `<p class="st-aviso">${esc(v.aviso)}</p>` : ''}
        ${kits.map(l => `<p class="ve-kit">${esc(l.cantidad)} × ${esc(l.ml_publicaciones.titulo)}</p>`).join('')}<ul>${v.venta_items.map(i => { const falta = i.cantidad - i.despachado, solo = v.estado === 'despachada' && !i.despachado; return `<li class="${solo ? 'solo' : falta ? '' : 'ya'}"><span><strong>${esc(i.cantidad)}</strong> ${esc(i.producto)}${i.de ? `<em>De: ${esc(i.de)}</em>` : ''}</span><i style="--va:${solo ? 100 : Math.round(i.despachado / i.cantidad * 100)}%"></i><small>${solo ? 'Salió sin escanear' : !i.despachado ? 'Falta que salga' : falta ? `Salieron ${esc(i.despachado)}, faltan ${esc(falta)}` : 'Salió todo'}${i.devuelto ? ` · volvieron ${esc(i.devuelto)}` : ''}</small></li>`; }).join('')}${sinUnir.map(l => `<li class="suelta"><span><strong>${esc(l.cantidad)}</strong> ${esc(l.ml_publicaciones.titulo)}</span><button type="button" class="btn-ghost" data-unir="${esc(l.item)}" data-variante="${esc(l.variante)}">¿Qué producto es?</button></li>`).join('')}${deAlla.filter(l => l.de_full).map(l => `<li class="full"><span><strong>${esc(l.cantidad)}</strong> ${esc(l.ml_publicaciones.titulo)}</span><small>Full: la despacha Mercado Libre de su depósito</small></li>`).join('')}</ul>
        <p>${[v.contacto, v.direccion, v.nota].filter(Boolean).map(esc).join('<br>')}${v.contacto || v.direccion || v.nota ? '<br>' : ''}<small>${v.ml_id ? 'Entró sola' : 'La anotó ' + esc(v.quien_nombre) + (v.confirmacion ? ' al escanear' : '')}, ${esc(fullTimestamp(v.created_at))}${v.confirmo ? `<br>${v.confirmacion === 'confirmada' ? 'La confirmó' : 'No la reconoce'} ${esc(v.confirmo)}, ${esc(fullTimestamp(v.confirmada_at))}` : ''}</small></p>${decidir(v)}
        ${v.estado === 'pendiente' ? `<div>${qr === false && !salio && (!v.ml_id || sinEnvio || vieja) ? `<button type="button" class="btn-primary" data-id="${esc(v.id)}" data-a="despachada" data-ya>Ya salió</button>` : ''}${!salio && !v.ml_id ? `<button type="button" class="btn-ghost" data-corregir="${esc(v.id)}">Corregir</button>` : afuera ? `<button type="button" class="btn-ghost" data-id="${esc(v.id)}" data-a="despachada">Terminar así</button>` : ''}${afuera ? '' : `<button type="button" class="enlace" data-id="${esc(v.id)}" data-a="cancelada">Cancelar venta</button>`}</div>${qr === false && !salio && v.ml_id ? `<p><small>${sinEnvio ? 'No va por Mercado Envíos: cuando salga, tocá Ya salió.' : 'Se cierra sola cuando Mercado Libre avisa que salió.'}</small></p>` : ''}` : ''}${yo.admin && !v.ml_id ? `<div><button type="button" class="enlace" data-limpiar="${esc(v.id)}">Borrar para siempre</button></div>` : ''}</article>`;
    }).join('') || `<div class="caja us-vacio"><p>${busca ? 'No encontré ninguna venta con eso.' : estado === 'confirmar' ? 'No queda ninguna por confirmar.' : estado === 'pendiente' ? `No hay ventas por despachar. Tocá Anotar venta${qr === false ? '' : ' y, cuando salga la mercadería, escaneala en Stock'}.` : 'No hay ninguna.'}</p></div>`;
  }
  async function cargar() {
    const de = sb.from('ventas').select('*,venta_items(*),ml_lineas(*,ml_publicaciones(titulo,product_id,ignorar,unidades,ademas))'), pedida = estado;
    const { data, error } = await (estado === 'confirmar' ? de.eq('confirmacion', 'pendiente').neq('estado', 'cancelada') : estado === 'pendiente' ? de.or('estado.eq.pendiente,aviso.not.is.null') : de.eq('estado', estado)).order('id', { ascending: false }).limit(200);
    if (pedida !== estado) return;  // tocó otra mientras cargaba
    if (error) { lista = []; pintar(); $('ve-lista').innerHTML = `<div class="caja us-vacio"><p>${esc(fallo(error))}</p></div>`; return; }
    lista = data; pintar();
  }
  async function cambiar(id, nuevo) {
    const { error } = await sb.rpc('venta_cambiar', { numero: id, nuevo });
    if (error) { toast(fallo(error), true); return false; }
    return true;
  }

  // ---------- anotar ----------
  /** `d` trae lo que ya se sabe: de un pedido, de una venta a corregir o del producto que se está escaneando (`escaneando`). `listo(id, salio)` se llama al guardar. */
  function anotar(d = {}, listo) {
    f = { canal: 'directo', cliente: '', contacto: '', direccion: '', referencia: '', nota: '', items: [], ...d, clave: crypto.randomUUID(), listo };
    pintarForm();
    if (!$('ve-hoja').open) $('ve-hoja').showModal();
    $('ve-cliente').focus();
    if (qr === null) verQr();  // desde Pedidos o Stock se puede anotar sin haber pasado por acá
  }
  const campo = (k, t, mas = '') => `<label class="field"><span>${t}</span><input id="ve-${k}" data-c="${k}" value="${esc(f[k])}" autocomplete="off" ${mas}></label>`;
  /** Confirmar es mirar los datos que puso quien escaneaba y completar lo que falte. */
  function abrirConfirmar(id) {
    const v = lista.find(x => x.id === id); if (!v) return;
    f = { cliente: v.cliente, contacto: v.contacto, referencia: v.referencia, items: [], confirma: id };
    $('ve-hoja').innerHTML = `<div class="ve-tit"><h3 id="ve-hoja-t">Confirmar la venta N.º ${esc(id)}</h3><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>
      <p class="check-hint">${v.venta_items.map(i => `${esc(i.cantidad)} × ${esc(i.producto)}`).join(', ')}. La anotó ${esc(v.quien_nombre)} al escanear.</p>
      ${campo('cliente', 'Cliente', 'maxlength="80"')}${campo('contacto', 'WhatsApp o teléfono (si querés)', 'maxlength="80" type="tel"')}${campo('referencia', 'Número o referencia (si querés)', 'maxlength="60"')}
      <p class="st-error" id="ve-error" role="alert"></p><button type="button" class="btn-primary has-changes" data-h="confirmar">Confirmar venta</button>`;
    if (!$('ve-hoja').open) $('ve-hoja').showModal();
    $('ve-hoja').querySelector('.btn-primary').focus();
  }
  async function resolver(b, id, bien) {
    b.disabled = true;
    const { error } = await sb.rpc('venta_confirmar', { numero: id, bien, ...(bien ? { cliente: f.cliente, contacto: f.contacto, referencia: f.referencia } : {}) });
    b.disabled = false;
    if (error) { if (bien) $('ve-error').textContent = fallo(error); else toast(fallo(error), true); return; }
    if (bien) $('ve-hoja').close();
    toast(bien ? `Venta N.º ${id} confirmada` : 'Queda en rojo en el resumen de hoy');
    await contar(); if (!sinConfirmar && estado === 'confirmar') estado = 'pendiente';
    cargar();
  }
  function pintarForm() {
    $('ve-hoja').innerHTML = `<div class="ve-tit"><h3 id="ve-hoja-t">${f.corrige ? `Corregir la venta N.º ${esc(f.corrige)}` : 'Anotar venta'}</h3><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>
      ${f.canal === 'directo' ? '' : `<p>${canal(f.canal)}</p>`}
      ${campo('cliente', 'Cliente', 'maxlength="80" placeholder="Nombre o empresa"')}
      <div class="field"><label for="ve-buscar">Qué se vendió</label><div id="ve-items"></div><input id="ve-buscar" type="search" autocomplete="off" placeholder="${f.items.length ? 'Agregar otro producto' : 'Buscar un producto'}"><div class="et-res" id="ve-res"></div></div>
      ${campo('referencia', f.canal === 'mercadolibre' ? 'Número de venta de Mercado Libre' : 'Número o referencia (si querés)', 'maxlength="60"')}
      <details class="ve-mas"${f.contacto || f.direccion || f.nota ? ' open' : ''}><summary>Contacto, dirección y notas</summary>${campo('contacto', 'WhatsApp o teléfono', 'maxlength="80" type="tel"')}${campo('direccion', 'Dirección', 'maxlength="160"')}${campo('nota', 'Nota', 'maxlength="300"')}</details>
      <p class="st-error" id="ve-error" role="alert"></p><div class="ve-guardar" id="ve-guardar"></div>`;
    pintarItems(); pintarGuardar();
  }
  /** Con la verificación apagada se dice ahí mismo si ya salió. Quien está escaneando no: la venta se cierra con ese escaneo. */
  function pintarGuardar() {
    const c = $('ve-guardar'); if (!c || !f) return;
    c.innerHTML = qr === false && !f.escaneando ? '<button type="button" class="btn-primary has-changes" data-h="salio">Guardar: ya salió</button><button type="button" class="btn-ghost" data-h="guardar">Guardar: sale después</button>'
      : `<button type="button" class="btn-primary has-changes" data-h="guardar">Guardar venta</button><p class="check-hint">Todavía no resta stock: eso pasa cuando la escanean al salir.</p>`;
  }
  function pintarItems() {
    $('ve-items').innerHTML = f.items.map((i, n) => linea(i.img, i.nombre, i.cantidad, n, partes(i.id))).join('');
  }
  function buscar() {
    const l = buscados($('ve-buscar').value);
    $('ve-res').innerHTML = !l ? '' : l.map(p => `<button type="button" data-p="${p.id}"><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 120))}" alt="">` : ''}</span><b>${esc(p.name)}</b></button>`).join('') || '<p class="check-hint">No encontré ningún producto con eso.</p>';
  }
  function sumar(id, cantidad = 1) {
    const p = state.products.find(x => x.id === id), ya = f.items.find(i => i.id === id); if (!p) return;
    if (ya) ya.cantidad += cantidad; else f.items.push({ id, nombre: p.name, img: p.img, cantidad });
  }
  async function guardar(salio) {
    const items = f.items.filter(i => i.cantidad > 0), falta = f.cliente.trim().length < 2 ? ['Falta el nombre del cliente.', 've-cliente'] : !items.length ? ['Agregá qué se vendió.', 've-buscar'] : null;
    $('ve-error').textContent = falta ? falta[0] : '';
    if (falta) { $(falta[1]).focus(); return; }
    const traba = si => $('ve-guardar').querySelectorAll('button').forEach(x => { x.disabled = si; });
    traba(true);
    if (f.corrige && !await cambiar(f.corrige, 'cancelada')) { traba(false); return; }  // se cancela la vieja y se anota de nuevo: quedan las dos en el historial
    const corregida = f.corrige; f.corrige = null;
    const { data, error } = await sb.rpc('venta_crear', { canal: f.canal, cliente: f.cliente, contacto: f.contacto, direccion: f.direccion, referencia: f.referencia, nota: f.nota, items: items.map(i => ({ id: i.id, cantidad: i.cantidad })), pedido_qr: f.pedido || null, clave: f.clave });
    if (error) { traba(false); $('ve-error').textContent = error.code ? fallo(error) : 'Se cortó internet y no se sabe si se guardó. Tocá de nuevo: no se anota dos veces.'; return; }
    const ya = salio && await cambiar(data, 'despachada'), listo = f.listo; $('ve-hoja').close();  // si eso falla, queda anotada y por despachar
    if (listo) return listo(data, ya);
    if (ya || !salio) toast(`${corregida ? `Corregida: ahora es la N.º ${data}` : `Venta N.º ${data} anotada`}${ya ? ' y despachada' : corregida ? '' : '. Falta que salga'}`);
    if ($('tab-ventas').classList.contains('active')) { estado = ya ? 'despachada' : 'pendiente'; cargar(); }
  }
  function corregir(id) {
    const v = lista.find(x => x.id === id); if (!v) return;
    anotar({ canal: v.canal, cliente: v.cliente, contacto: v.contacto, direccion: v.direccion, referencia: v.referencia, nota: v.nota, corrige: id, items: v.venta_items.map(i => ({ id: i.product_id, nombre: i.producto, img: state.products.find(p => p.id === i.product_id)?.img, cantidad: i.cantidad })) });
  }

  document.addEventListener('DOMContentLoaded', () => {
    $('ve-nueva').addEventListener('click', () => anotar());
    $('ve-buscador').addEventListener('input', e => { busca = e.target.value; pintar(); });
    $('ve-estados').addEventListener('click', e => { const b = e.target.closest('[data-e]'); if (b) { estado = b.dataset.e; cargar(); } });
    $('ve-lista').addEventListener('click', async e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.unir) return abrirUnir(b.dataset.unir, b.dataset.variante);
      if (b.dataset.corregir) return corregir(Number(b.dataset.corregir));
      if (b.dataset.limpiar) return Limpiar.abrir({ que: 'ventas', filas: [lista.find(x => x.id === Number(b.dataset.limpiar))], nota: 'Se borra con sus movimientos: si ya había salido mercadería, el stock vuelve a como estaba.', listo: () => { contar(); cargar(); } });
      if (b.dataset.confirmar) return abrirConfirmar(Number(b.dataset.confirmar));
      if (b.dataset.rechazar) { if (confirm('¿Esta venta no existe? La mercadería ya salió: queda en rojo en el resumen de hoy, con quién la anotó.')) resolver(b, Number(b.dataset.rechazar), false); return; }
      const cancelar = b.dataset.a === 'cancelada', ya = 'ya' in b.dataset;
      if (!confirm(cancelar ? '¿Cancelar esta venta? Queda anotada como cancelada.' : ya ? '¿Ya salió esta venta? Pasa a Despachadas.' : '¿Darla por terminada? Lo que falta no va a salir.')) return;
      b.disabled = true;
      if (await cambiar(Number(b.dataset.id), b.dataset.a)) { toast(cancelar ? 'Venta cancelada' : ya ? 'Listo: pasó a Despachadas' : 'Venta terminada'); cargar(); } else b.disabled = false;
    });
    $('ve-ml').addEventListener('click', async e => {
      const b = e.target.closest('[data-ml]'); if (!b) return;
      if (b.dataset.ml === 'conectar') return conectar(b);
      if (b.dataset.ml === 'unir') return abrirUnir();
      const r = await traer(true); if (r?.nuevas) cargar();
    });
    $('ve-llave').addEventListener('click', tocarQr);
    const d = $('ve-hoja');
    d.addEventListener('close', () => { unir = null; d.classList.remove('li-hoja'); });
    d.addEventListener('input', e => {
      const x = e.target;
      if (unir) {
        if (x.id === 've-filtro') { unir.q = x.value; pintarUnidas(); }
        if (x.dataset.n) { x.value = x.value.replace(/\D/g, '').slice(0, 3); unir.trae[x.dataset.n].unidades = Number(x.value) || 0; }
        if (x.id === 've-otro') { const l = buscados(x.value); $('ve-res').innerHTML = !l ? '' : l.map(opcion).join('') || '<p class="check-hint">No encontré ningún producto con eso.</p>'; }
        return;
      }
      if (x.id === 've-buscar') return buscar();
      if (x.dataset.c) f[x.dataset.c] = x.value;
      if (x.dataset.n) { x.value = x.value.replace(/\D/g, ''); f.items[x.dataset.n].cantidad = Number(x.value) || 0; }
      $('ve-error').textContent = '';
    });
    d.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return; const x = b.dataset;
      if (x.h === 'cerrar') return d.close();
      if (x.prender) return guardarQr(true, x.prender === 'si', [...d.querySelectorAll('[data-prender]')]);
      if (unir) {
        if (x.es) { const id = Number(x.es), ya = unir.trae.find(i => i.producto === id); if (ya) ya.unidades++; else unir.trae.push({ producto: id, unidades: 1 }); $('ve-otro').value = ''; $('ve-res').innerHTML = ''; $('ve-error').textContent = ''; return pintarTrae(); }
        if (x.mas) { unir.trae[x.mas].unidades++; return pintarTrae(); }
        if (x.menos) { if (--unir.trae[x.menos].unidades < 1) unir.trae.splice(x.menos, 1); return pintarTrae(); }
        if (x.h === 'unir' || x.h === 'sinstock') return guardarTrae(b, x.h === 'sinstock');
        if (x.ver) { unir.ver = x.ver; return pintarUnir(); }
        if (x.h === 'saltear') { unir.faltan.push(unir.faltan.shift()); unir.trae = []; return pintarUnir(); }
        if (x.cambiar) { const i = unir.unidas.findIndex(p => p.item === x.cambiar && p.variante === x.variante), p = unir.unidas.splice(i, 1)[0]; unir.faltan.unshift({ ...p, parecidos: [] }); unir.trae = trae(p).map(i => ({ ...i })); unir.ver = 'faltan'; return pintarUnir(); }
        if (x.h === 'desconectar' && confirm('¿Desconectar Mercado Libre? Dejan de entrar ventas; las que ya están, quedan.')) { b.disabled = true; pedir('ml_desconectar').then(r => { ml = r; pintarMl(); d.close(); toast('Mercado Libre desconectado'); }, er => { b.disabled = false; toast(er.message, true); }); }
        return;
      }
      if (x.h === 'guardar' || x.h === 'salio') guardar(x.h === 'salio');
      if (x.h === 'confirmar') { if (f.cliente.trim().length < 2) { $('ve-error').textContent = 'Falta el nombre del cliente.'; $('ve-cliente').focus(); } else resolver(b, f.confirma, true); }
      if (x.p) { sumar(Number(x.p)); $('ve-buscar').value = ''; $('ve-buscar').placeholder = 'Agregar otro producto'; buscar(); pintarItems(); const i = [...$('ve-items').querySelectorAll('input')].pop(); i.focus(); i.select(); }
      if (x.mas) { f.items[x.mas].cantidad++; pintarItems(); }
      if (x.menos) { if (--f.items[x.menos].cantidad < 1) f.items.splice(x.menos, 1); pintarItems(); }
    });
  });
  /** Primero lo que hay que confirmar o lo que ya está; las de Mercado Libre aparecen solas cuando llegan. */
  async function abrir() { await Promise.all([contar(), verQr(), contarSueltas()]); estado = sinConfirmar ? 'confirmar' : estado === 'confirmar' ? 'pendiente' : estado; cargar(); const r = await traer(); if (r?.nuevas && $('tab-ventas').classList.contains('active')) cargar(); }
  return { abrir, contar, traer, volver, conectado: () => !!ml?.conectada, cuenta: () => ml, anotar, canal, cerrarHoja: () => $('ve-hoja').close() };
})();
