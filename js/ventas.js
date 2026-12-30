/* ===== EBTOOLS — VENTAS =====
   Se anota qué se vendió y a quién. Eso no resta stock: la venta queda por despachar hasta que alguien escanea lo que sale
   y elige de qué venta es (js/stock.js). Mientras la verificación con el QR está apagada no se escanea nada: cuando sale, se toca Ya salió.
   Todo pasa por funciones de la base (db/schema.sql, VENTAS).
   Las de Mercado Libre entran solas (api/_lib/mercadolibre.py) y cada publicación se une una vez con su producto. */
const Ventas = (() => {
  const CANALES = { directo: 'Directa', mercadolibre: 'Mercado Libre', qr: 'Pedido por QR' };
  const ESTADOS = [['pendiente', 'Por despachar'], ['despachada', 'Despachadas'], ['cancelada', 'Canceladas']];
  let estado = 'pendiente', busca = '', sinConfirmar = 0, lista = [], ml = null, unir = null, f = null;  // f: la venta que se está anotando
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
      ${!ml.conectada && !(ml.configurada && yo?.admin) ? '' : !ml.conectada ? '<button type="button" class="btn-primary" data-ml="conectar">Conectar Mercado Libre</button>' : `${yo.admin && ml.error && /permiso/.test(ml.error) ? '<button type="button" class="btn-primary" data-ml="conectar">Volver a conectar</button>' : ''}<button type="button" class="btn-ghost" data-ml="unir">Publicaciones</button><button type="button" class="btn-ghost" data-ml="traer"${yendo ? ' disabled' : ''}>Actualizar</button>`}`;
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
  const alSalir = () => qr === false ? 'Todavía no salió: cuando salga, tocá Ya salió en la lista.' : 'Todavía no resta stock: eso pasa cuando la escanean al salir.';
  function pintarQr() {
    $('ve-intro').textContent = `Anotá lo que se vende. ${qr === false ? 'Cuando la mercadería sale, tocá Ya salió.' : 'El stock baja cuando lo escanean al salir y eligen la venta.'}`;
    if ($('ve-pie')) $('ve-pie').textContent = alSalir();
    $('ve-qr').hidden = qr === null || !yo.admin;
    $('ve-llave').setAttribute('aria-checked', String(!!qr));
    $('ve-qr-e').textContent = qr ? 'Prendida' : 'Apagada'; $('ve-qr-e').classList.toggle('so-bien', !!qr);
    $('ve-qr-p').textContent = qr ? 'Todo lo que sale se escanea: las ventas de Mercado Libre y las que se anotan.' : 'Nadie tiene que escanear lo que sale, y ninguna venta se marca como sospechosa. Prendela cuando el stock esté contado.';
  }
  async function tocarQr() {
    const b = $('ve-llave');
    if (qr) { if (confirm('¿Apagar la verificación? Desde ahora nadie tiene que escanear lo que sale.')) guardarQr(false, false, [b]); return; }
    b.disabled = true;
    const { count, error } = await sb.from('ventas').select('id', { count: 'exact', head: true }).eq('estado', 'pendiente');
    b.disabled = false;
    if (error) return toast(fallo(error), true);
    $('ve-hoja').innerHTML = `<div class="ve-tit"><h3 id="ve-hoja-t">Prender la verificación</h3><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>
      <p class="ve-dice">Desde ahora hay que escanear todo lo que sale: las ventas de Mercado Libre y las que se anotan.</p>
      ${count ? `<div class="ve-quedan"><b>${count === 1 ? 'Hay 1 venta por despachar. ¿Ya salió?' : `Hay ${Number(count).toLocaleString('es-AR')} ventas por despachar. ¿Ya salieron?`}</b><p>Si ya ${count === 1 ? 'salió, pasa' : 'salieron, pasan'} a Despachadas. Si todavía ${count === 1 ? 'está acá, se escanea cuando salga' : 'están acá, se escanean cuando salgan'}.</p></div>` : ''}
      <p class="st-error" id="ve-error" role="alert"></p>
      ${count ? `<button type="button" class="btn-primary has-changes" data-prender="si">Sí, ya ${count === 1 ? 'salió' : 'salieron'}</button><button type="button" class="btn-ghost" data-prender="no">No, todavía ${count === 1 ? 'está' : 'están'} acá</button>` : '<button type="button" class="btn-primary has-changes" data-prender="no">Prender</button>'}`;
    $('ve-hoja').classList.add('li-hoja'); $('ve-hoja').showModal();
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

  // ---------- a qué producto corresponde cada publicación ----------
  async function abrirUnir(item, variante) {
    const d = $('ve-hoja'); d.innerHTML = '<div class="ve-tit"><h3 id="ve-hoja-t">Publicaciones de Mercado Libre</h3><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div><p class="check-hint">Un segundo…</p>';
    if (!d.open) d.showModal();
    try {
      const [{ publicaciones }, { data, error }] = await Promise.all([pedir('ml_dudosas'), sb.from('ml_publicaciones').select('*').or('product_id.not.is.null,ignorar.is.true').order('titulo')]);
      if (error) throw new Error(fallo(error));
      unir = { faltan: publicaciones, unidas: data, ver: publicaciones.length ? 'faltan' : 'unidas', q: '', unidades: 1 };
      const i = unir.faltan.findIndex(p => p.item === item && p.variante === (variante || '')); if (i > 0) unir.faltan.unshift(unir.faltan.splice(i, 1)[0]);
      pintarUnir();
    } catch (e) { d.querySelector('.check-hint').textContent = e.message; }
  }
  const fotoMl = p => `<span class="st-foto">${/^https:\/\//.test(p.foto || '') ? `<img src="${esc(p.foto)}" alt="" referrerpolicy="no-referrer">` : ''}</span>`;
  const opcion = p => `<button type="button" data-es="${p.id}"><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 160))}" alt="">` : ''}</span><b>${esc(p.name)}</b></button>`;
  function pintarUnir() {
    const u = unir, p = u.faltan[0], de = id => state.products.find(x => x.id === id);
    $('ve-hoja').innerHTML = `<div class="ve-tit"><h3 id="ve-hoja-t">Publicaciones de Mercado Libre</h3><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>
      <div class="st-modos" role="group" aria-label="Cuáles ver"><button type="button" data-ver="faltan" aria-pressed="${u.ver === 'faltan'}">Faltan unir (${u.faltan.length})</button><button type="button" data-ver="unidas" aria-pressed="${u.ver === 'unidas'}">Unidas (${u.unidas.length})</button></div>
      ${u.ver === 'unidas' ? `<input id="ve-filtro" type="search" autocomplete="off" placeholder="Buscar una publicación" aria-label="Buscar una publicación" value="${esc(u.q)}"><div class="ve-unidas" id="ve-unidas"></div>${yo.admin ? '<button type="button" class="enlace" data-h="desconectar">Desconectar Mercado Libre</button>' : ''}`
      : !p ? '<p class="st-aviso">Están todas unidas: cada venta que entra ya sabe qué producto es.</p>'
      : `<p class="check-hint">En Mercado Libre</p><div class="ve-pub">${fotoMl(p)}<b>${esc(p.titulo)}</b></div>
        <label class="ve-cada">Cada venta trae <input id="ve-unidades" inputmode="numeric" maxlength="3" value="${u.unidades}"> del depósito</label><p class="st-pregunta">¿Qué producto es?</p>
        <div class="et-res" id="ve-opciones">${p.parecidos.map(de).filter(Boolean).map(opcion).join('')}</div>
        <input id="ve-otro" type="search" autocomplete="off" placeholder="Es otro: buscarlo" aria-label="Buscar otro producto"><div class="et-res" id="ve-res"></div>
        <p class="st-error" id="ve-error" role="alert"></p><button type="button" class="btn-ghost" data-es="">No sale de nuestro depósito</button><button type="button" class="enlace" data-h="saltear">Verla después</button>`}`;
    if (u.ver === 'unidas') pintarUnidas();
  }
  function pintarUnidas() {
    const q = plano(unir.q).split(/\s+/).filter(Boolean);
    $('ve-unidas').innerHTML = unir.unidas.filter(p => { const t = plano(p.titulo + ' ' + (state.products.find(x => x.id === p.product_id)?.name || '')); return q.every(x => t.includes(x)); }).slice(0, 80).map(p => `<div>${fotoMl(p)}<p><b>${esc(p.titulo)}</b><small>${p.ignorar ? 'No sale del depósito' : `${p.unidades > 1 ? p.unidades + ' × ' : ''}${esc(state.products.find(x => x.id === p.product_id)?.name || 'Un producto que ya no está')}`}${p.vinculo ? ' · ' + esc(p.vinculo) : ''}</small></p><button type="button" class="btn-ghost" data-cambiar="${esc(p.item)}" data-variante="${esc(p.variante)}">Cambiar</button></div>`).join('') || '<p class="check-hint">No encontré ninguna.</p>';
  }
  async function elegir(b) {
    const p = unir.faltan[0], id = Number(b.dataset.es) || null, unidades = Math.min(1000, Math.max(1, Number($('ve-unidades').value) || 1));
    b.disabled = true;
    const { error } = await sb.rpc('ml_vincular', { lista: [{ item: p.item, variante: p.variante, producto: id, unidades, ignorar: !id }] });
    b.disabled = false;
    if (error) { $('ve-error').textContent = fallo(error); return; }
    unir.faltan.shift(); unir.unidas = unir.unidas.filter(x => x.item !== p.item || x.variante !== p.variante).concat({ ...p, product_id: id, unidades, ignorar: !id, vinculo: yo.nombre }); unir.unidades = 1;
    pintarUnir(); cargar();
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
      const afuera = v.venta_items.reduce((t, i) => t + i.despachado - i.devuelto, 0), salio = v.venta_items.reduce((t, i) => t + i.despachado, 0), sueltas = (v.ml_lineas || []).filter(l => !l.cancelada && l.ml_publicaciones && !l.ml_publicaciones.product_id && !l.ml_publicaciones.ignorar);
      return `<article class="pe-item ve-item"><header><b>${esc(v.cliente)}</b><span>N.º ${esc(v.id)}</span></header><div>${canal(v.canal)}${MARCA[v.confirmacion] || ''}${v.referencia ? `<small>${esc(v.referencia)}</small>` : ''}</div>${v.aviso ? `<p class="st-aviso">${esc(v.aviso)}</p>` : ''}
        <ul>${v.venta_items.map(i => { const falta = i.cantidad - i.despachado, solo = v.estado === 'despachada' && !i.despachado; return `<li class="${solo ? 'solo' : falta ? '' : 'ya'}"><span><strong>${esc(i.cantidad)}</strong> ${esc(i.producto)}</span><i style="--va:${solo ? 100 : Math.round(i.despachado / i.cantidad * 100)}%"></i><small>${solo ? 'Salió sin escanear' : !i.despachado ? 'Falta que salga' : falta ? `Salieron ${esc(i.despachado)}, faltan ${esc(falta)}` : 'Salió todo'}${i.devuelto ? ` · volvieron ${esc(i.devuelto)}` : ''}</small></li>`; }).join('')}${sueltas.map(l => `<li class="suelta"><span><strong>${esc(l.cantidad)}</strong> ${esc(l.ml_publicaciones.titulo)}</span><button type="button" class="btn-ghost" data-unir="${esc(l.item)}" data-variante="${esc(l.variante)}">¿Qué producto es?</button></li>`).join('')}</ul>
        <p>${[v.contacto, v.direccion, v.nota].filter(Boolean).map(esc).join('<br>')}${v.contacto || v.direccion || v.nota ? '<br>' : ''}<small>${v.ml_id ? 'Entró sola' : 'La anotó ' + esc(v.quien_nombre) + (v.confirmacion ? ' al escanear' : '')}, ${esc(fullTimestamp(v.created_at))}${v.confirmo ? `<br>${v.confirmacion === 'confirmada' ? 'La confirmó' : 'No la reconoce'} ${esc(v.confirmo)}, ${esc(fullTimestamp(v.confirmada_at))}` : ''}</small></p>${decidir(v)}
        ${v.estado === 'pendiente' ? `<div>${qr === false && !salio ? `<button type="button" class="btn-primary" data-id="${esc(v.id)}" data-a="despachada" data-ya>Ya salió</button>` : ''}${!salio && !v.ml_id ? `<button type="button" class="btn-ghost" data-corregir="${esc(v.id)}">Corregir</button>` : afuera ? `<button type="button" class="btn-ghost" data-id="${esc(v.id)}" data-a="despachada">Terminar así</button>` : ''}${afuera ? '' : `<button type="button" class="enlace" data-id="${esc(v.id)}" data-a="cancelada">Cancelar venta</button>`}</div>${qr === false && !salio && v.ml_id ? '<p><small>Se cierra sola cuando Mercado Libre avisa que salió.</small></p>' : ''}` : ''}${yo.admin && !v.ml_id ? `<div><button type="button" class="enlace" data-limpiar="${esc(v.id)}">Borrar para siempre</button></div>` : ''}</article>`;
    }).join('') || `<div class="caja us-vacio"><p>${busca ? 'No encontré ninguna venta con eso.' : estado === 'confirmar' ? 'No queda ninguna por confirmar.' : estado === 'pendiente' ? `No hay ventas por despachar. Tocá Anotar venta y, cuando salga la mercadería, ${qr === false ? 'tocá Ya salió' : 'escaneala en Stock'}.` : 'No hay ninguna.'}</p></div>`;
  }
  async function cargar() {
    const de = sb.from('ventas').select('*,venta_items(*),ml_lineas(*,ml_publicaciones(titulo,product_id,ignorar))'), pedida = estado;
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
  /** `d` trae lo que ya se sabe: de un pedido, de una venta a corregir o del producto que se está escaneando. `listo(id)` se llama al guardar. */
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
      <p class="st-error" id="ve-error" role="alert"></p><button type="button" class="btn-primary has-changes" data-h="guardar">Guardar venta</button><p class="check-hint" id="ve-pie">${alSalir()}</p>`;
    pintarItems();
  }
  function pintarItems() {
    $('ve-items').innerHTML = f.items.map((i, n) => `<div class="ve-linea"><span class="st-foto">${i.img ? `<img src="${esc(mini(i.img, 120))}" alt="">` : ''}</span><b>${esc(i.nombre)}</b><div><button type="button" class="icon-btn" data-menos="${n}" aria-label="Una menos">−</button><input data-n="${n}" inputmode="numeric" maxlength="6" value="${i.cantidad || ''}" aria-label="Cantidad de ${esc(i.nombre)}"><button type="button" class="icon-btn" data-mas="${n}" aria-label="Una más">+</button></div></div>`).join('');
  }
  function buscar() {
    const q = plano($('ve-buscar').value).split(/\s+/).filter(Boolean);
    $('ve-res').innerHTML = !q.length ? '' : state.products.filter(p => q.every(x => plano(p.name).includes(x))).slice(0, 6).map(p => `<button type="button" data-p="${p.id}"><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 120))}" alt="">` : ''}</span><b>${esc(p.name)}</b></button>`).join('') || '<p class="check-hint">No encontré ningún producto con eso.</p>';
  }
  function sumar(id, cantidad = 1) {
    const p = state.products.find(x => x.id === id), ya = f.items.find(i => i.id === id); if (!p) return;
    if (ya) ya.cantidad += cantidad; else f.items.push({ id, nombre: p.name, img: p.img, cantidad });
  }
  async function guardar(b) {
    const items = f.items.filter(i => i.cantidad > 0), falta = f.cliente.trim().length < 2 ? ['Falta el nombre del cliente.', 've-cliente'] : !items.length ? ['Agregá qué se vendió.', 've-buscar'] : null;
    $('ve-error').textContent = falta ? falta[0] : '';
    if (falta) { $(falta[1]).focus(); return; }
    b.disabled = true;
    if (f.corrige && !await cambiar(f.corrige, 'cancelada')) { b.disabled = false; return; }  // se cancela la vieja y se anota de nuevo: quedan las dos en el historial
    const corregida = f.corrige; f.corrige = null;
    const { data, error } = await sb.rpc('venta_crear', { canal: f.canal, cliente: f.cliente, contacto: f.contacto, direccion: f.direccion, referencia: f.referencia, nota: f.nota, items: items.map(i => ({ id: i.id, cantidad: i.cantidad })), pedido_qr: f.pedido || null, clave: f.clave });
    b.disabled = false;
    if (error) { $('ve-error').textContent = error.code ? fallo(error) : 'Se cortó internet y no se sabe si se guardó. Tocá de nuevo: no se anota dos veces.'; return; }
    const listo = f.listo; $('ve-hoja').close();
    if (listo) return listo(data);
    toast(corregida ? `Corregida: ahora es la N.º ${data}` : `Venta N.º ${data} anotada. Falta que salga`);
    if ($('tab-ventas').classList.contains('active')) { estado = 'pendiente'; cargar(); }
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
        if (x.id === 've-unidades') { x.value = x.value.replace(/\D/g, ''); unir.unidades = x.value; }
        if (x.id === 've-otro') { const q = plano(x.value).split(/\s+/).filter(Boolean); $('ve-res').innerHTML = !q.length ? '' : state.products.filter(p => q.every(t => plano(p.name).includes(t))).slice(0, 6).map(opcion).join('') || '<p class="check-hint">No encontré ningún producto con eso.</p>'; }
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
        if (x.es !== undefined) return elegir(b);
        if (x.ver) { unir.ver = x.ver; return pintarUnir(); }
        if (x.h === 'saltear') { unir.faltan.push(unir.faltan.shift()); return pintarUnir(); }
        if (x.cambiar) { const i = unir.unidas.findIndex(p => p.item === x.cambiar && p.variante === x.variante), p = unir.unidas.splice(i, 1)[0]; unir.faltan.unshift({ ...p, parecidos: p.product_id ? [p.product_id] : [] }); unir.unidades = p.unidades; unir.ver = 'faltan'; return pintarUnir(); }
        if (x.h === 'desconectar' && confirm('¿Desconectar Mercado Libre? Dejan de entrar ventas; las que ya están, quedan.')) { b.disabled = true; pedir('ml_desconectar').then(r => { ml = r; pintarMl(); d.close(); toast('Mercado Libre desconectado'); }, er => { b.disabled = false; toast(er.message, true); }); }
        return;
      }
      if (x.h === 'guardar') guardar(b);
      if (x.h === 'confirmar') { if (f.cliente.trim().length < 2) { $('ve-error').textContent = 'Falta el nombre del cliente.'; $('ve-cliente').focus(); } else resolver(b, f.confirma, true); }
      if (x.p) { sumar(Number(x.p)); $('ve-buscar').value = ''; $('ve-buscar').placeholder = 'Agregar otro producto'; buscar(); pintarItems(); const i = [...$('ve-items').querySelectorAll('input')].pop(); i.focus(); i.select(); }
      if (x.mas) { f.items[x.mas].cantidad++; pintarItems(); }
      if (x.menos) { if (--f.items[x.menos].cantidad < 1) f.items.splice(x.menos, 1); pintarItems(); }
    });
  });
  /** Primero lo que hay que confirmar o lo que ya está; las de Mercado Libre aparecen solas cuando llegan. */
  async function abrir() { await Promise.all([contar(), verQr()]); estado = sinConfirmar ? 'confirmar' : estado === 'confirmar' ? 'pendiente' : estado; cargar(); const r = await traer(); if (r?.nuevas && $('tab-ventas').classList.contains('active')) cargar(); }
  return { abrir, contar, traer, volver, conectado: () => !!ml?.conectada, anotar, canal, cerrarHoja: () => $('ve-hoja').close() };
})();
