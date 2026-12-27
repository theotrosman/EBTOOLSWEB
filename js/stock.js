/* ===== EBTOOLS — STOCK =====
   Cuánto hay de cada producto, sumar, restar y contar. Todo pasa por funciones de la base (db/schema.sql, STOCK), que controlan
   el permiso, hacen la cuenta y anotan el movimiento: acá no se calcula ni se guarda nada, solo se muestra.
   Permiso "escaneo": suma y resta. Permiso "conteo": cuenta, sin ver cuánto espera el sistema. */
const Stock = (() => {
  const MOTIVOS = {
    entro: [['compra', 'Llegó mercadería'], ['devolucion', 'Devolución']],
    salio: [['venta', 'Venta'], ['rotura', 'Rotura'], ['muestra', 'Muestra'], ['interno', 'Uso interno']],
  };
  const NOTAS = { compra: '¿De qué compra? (si querés)', devolucion: '¿Quién lo devolvió? (si querés)', venta: 'Nota (si querés)', rotura: '¿Cómo se rompió?', muestra: '¿Para quién es?', interno: '¿Para qué se usa?' };
  const OBLIGA = ['rotura', 'muestra', 'interno'];
  const NOMBRES = Object.fromEntries([...MOTIVOS.entro, ...MOTIVOS.salio].map(([k, t]) => [k, t.toLowerCase()]));
  const DIBUJOS = {
    entro: '<path d="M12 5v14M5 12h14"/>', salio: '<path d="M5 12h14"/>', conteo: '<path d="m5 12 5 5L20 7"/>', correccion: '<path d="M9 14 4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3"/>',
    camara: '<path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/>',
    borrar: '<path d="M21 5H9l-7 7 7 7h12zM17 9l-6 6M11 9l6 6"/>', tacho: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5"/>', borro: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>', repuso: '<path d="M4 12a8 8 0 1 0 3-6.2L4 8M4 3v5h5"/>',
  };
  const dibujo = k => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${DIBUJOS[k]}</svg>`;
  const POR_VEZ = 40;
  let filas = new Map(), gente = [], vista = 'productos', busca = '', filtro = '', familia = '', deProducto = null, quien = '', dia = '', hasta = POR_VEZ, borrados = false;
  let h = null;  // la hoja abierta: { p, modo, motivo, n, pedido, listo }

  const mueve = () => yo.admin || yo.permisos.includes('escaneo');
  const cuenta = () => yo.admin || yo.permisos.includes('conteo');
  const miles = n => Number(n).toLocaleString('es-AR');
  const cosas = (n, u) => `${miles(n)} ${u === 'caja' ? (Math.abs(n) === 1 ? 'caja' : 'cajas') : Math.abs(n) === 1 ? 'unidad' : 'unidades'}`;
  const cuando = iso => new Date(iso).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  const fila = id => filas.get(id) || { cantidad: null, unidad: 'unidad', minimo: null, contado: false, contado_at: null };
  const plano = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const fallo = e => /42883|42P01|42703|PGRST20[25]/.test(e.code || '') ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : e.code ? e.message : 'No hay internet.';

  // ---------- lista de productos ----------
  const FILTROS = [['', 'Todos', () => true], ['poco', 'Queda poco', f => f.contado && f.minimo && f.cantidad <= f.minimo], ['nada', 'Sin stock', f => f.contado && f.cantidad === 0], ['falta', 'Sin contar', f => !f.contado]];
  function pintarProductos() {
    const q = plano(busca).split(/\s+/).filter(Boolean);
    const hay = FILTROS.map(([k, t, si]) => [k, t, state.products.filter(p => si(fila(p.id))).length]).filter(([k, , n]) => (k !== 'poco' && k !== 'nada' || mueve()) && (n || !k));
    if (!hay.some(([k]) => k === filtro)) filtro = '';
    $('st-pills').innerHTML = hay.map(([k, t, n]) => `<button type="button" class="pill${k === filtro ? ' on' : ''}${k === 'poco' || k === 'nada' ? ' ojo' : ''}" data-f="${k}">${t} <b>${n}</b></button>`).join('');
    const si = FILTROS.find(([k]) => k === filtro)[2];
    $('st-familia').hidden = !familia; $('st-familia').querySelector('span').textContent = familia && Usos.FAMILIAS[familia].nombre;
    const l = state.products.filter(p => si(fila(p.id)) && (!familia || Usos.FAMILIAS[familia].es(p)) && q.every(x => plano(p.name).includes(x))).sort((a, b) => fila(b.id).contado - fila(a.id).contado || a.name.localeCompare(b.name, 'es'));
    $('st-lista').innerHTML = l.map(p => {
      const f = fila(p.id), poco = f.contado && f.minimo && f.cantidad <= f.minimo;
      return `<button type="button" class="st-item" data-p="${p.id}"><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 160))}" alt="" loading="lazy">` : ''}</span><b>${esc(p.name)}</b>
        ${!f.contado ? '<span class="tag">Sin contar</span>' : mueve() ? `<span class="st-num${poco || !f.cantidad ? ' poco' : ''}"><strong>${miles(f.cantidad)}</strong>${esc(cosas(f.cantidad, f.unidad).split(' ')[1])}${f.vendido ? `<em>${miles(f.vendido)} por salir</em>` : ''}</span>` : `<span class="tag">${f.contado_at ? 'Contado ' + esc(relativeTime(f.contado_at)) : ''}</span>`}</button>`;
    }).join('') || '<div class="empty">No encontré ningún producto con eso.</div>';
  }

  // ---------- la hoja: sumar, restar o contar ----------
  const nuevoPedido = () => crypto.randomUUID();
  function abrirHoja(id) {
    const p = state.products.find(x => x.id === id), f = fila(id);
    const modos = [...(mueve() && f.contado ? ['entro', 'salio'] : []), ...(cuenta() ? ['conteo'] : [])];
    h = { p, modos, modo: modos.includes('salio') ? 'salio' : modos[0] || '', motivo: 'venta', n: '', pedido: nuevoPedido() };
    pintarHoja();
    if (!$('st-hoja').open) $('st-hoja').showModal();
    $('st-n')?.focus();
  }
  /** Lo que leyó la cámara. Devuelve qué decir si no sirve; si sirve, abre el producto. */
  function escaneado(texto) {
    const r = Usos.leer(texto);
    if (!r) return 'Ese código no es de EBTOOLS';
    if (r.familia) { familia = r.familia; filtro = ''; busca = $('st-buscar').value = ''; ver('productos'); pintarProductos(); toast('Este código es de todos: elegí cuál'); return ''; }
    if (!state.products.some(p => p.id === r.id)) return 'Ese producto ya no está en el catálogo';
    abrirHoja(r.id);
    return '';
  }
  const cerrarHoja = () => { $('st-hoja').close(); h = null; };
  const TITULO = { entro: 'Entró', salio: 'Salió', conteo: 'Contar' };
  function cabeza() {
    const f = fila(h.p.id);
    return `<div class="st-cab"><span class="st-foto">${h.p.img ? `<img src="${esc(mini(h.p.img, 160))}" alt="">` : ''}</span><div><h3 id="st-hoja-t">${esc(h.p.name)}</h3>
      <p>${!f.contado ? 'Todavía no se contó' : h.modo === 'conteo' || !mueve() ? 'Contá todo lo que haya, sin mirar el sistema' : `Quedan <b>${esc(cosas(f.cantidad, f.unidad))}</b>${f.vendido ? `, ${miles(f.vendido)} ya ${f.vendido === 1 ? 'vendida' : 'vendidas'}` : ''}`}</p></div><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>`;
  }
  function pintarHoja() {
    const f = fila(h.p.id), d = $('st-hoja');
    d.className = 'st-hoja ' + h.modo;
    if (!h.modo) { d.innerHTML = `${cabeza()}<p class="st-aviso">Hay que contar este producto antes de sumar o restar. Pedile a alguien que pueda contar.</p>`; return; }
    d.innerHTML = `${cabeza()}
      ${h.modos.length > 1 ? `<div class="st-modos" role="group" aria-label="Qué vas a hacer">${h.modos.map(m => `<button type="button" class="${m}" data-modo="${m}" aria-pressed="${m === h.modo}">${dibujo(m)}${TITULO[m]}</button>`).join('')}</div>` : ''}
      <div class="st-cuanto"><label for="st-n">${h.modo === 'conteo' ? `¿Cuántas ${f.unidad === 'caja' ? 'cajas' : 'unidades'} hay?` : `¿Cuántas ${f.unidad === 'caja' ? 'cajas' : 'unidades'}?`}</label><input id="st-n" type="text" inputmode="none" autocomplete="off" placeholder="0" maxlength="7" value="${h.n ? miles(h.n) : ''}"><p id="st-queda" aria-live="polite"></p></div>
      ${h.modo === 'conteo' ? '' : `<div class="st-motivos" role="group" aria-label="Motivo">${MOTIVOS[h.modo].map(([k, t]) => `<button type="button" data-motivo="${k}" aria-pressed="${k === h.motivo}">${t}</button>`).join('')}</div>
      <input id="st-nota" type="text" maxlength="200" autocomplete="off" placeholder="${NOTAS[h.motivo]}" aria-label="${NOTAS[h.motivo]}" value="${esc(h.nota || '')}">${h.motivo === 'rotura' ? cajaFoto() : ''}`}
      <div class="teclado" role="group" aria-label="Números">${[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => `<button type="button" data-k="${n}">${n}</button>`).join('')}<button type="button" class="chica" data-k="00">00</button><button type="button" data-k="0">0</button><button type="button" class="chica" data-k="borrar" aria-label="Borrar el último número">${dibujo('borrar')}</button></div>
      <p class="st-error" id="st-error" role="alert"></p>
      <button type="button" class="st-dale" id="st-dale" data-h="dale"></button>
      ${yo.admin ? `<div class="st-pie"><button type="button" class="enlace" data-h="movimientos">Movimientos</button><button type="button" class="enlace" data-h="etiqueta">Etiqueta</button><button type="button" class="enlace" data-h="ajustes">Cómo se cuenta</button></div>` : ''}`;
    pintarCuenta();
  }
  /** Una rotura va con foto: se saca en el momento y solo la ve quien administra. */
  const cajaFoto = () => `<div class="st-rota">${h.foto ? `<img src="${h.fotoUrl}" alt="La foto que sacaste"><span><b>Foto lista</b><button type="button" class="enlace" data-h="camara">Sacar otra</button></span>` : `<button type="button" data-h="camara">${dibujo('camara')}<span><b>Sacarle una foto</b><small>Sin la foto no se puede restar</small></span></button>`}<input type="file" id="st-foto" accept="image/*" capture="environment" hidden></div>`;
  async function sacada(file) {
    const era = h;
    try {
      const b = await createImageBitmap(file, { imageOrientation: 'from-image' }), k = Math.min(1, 1100 / Math.max(b.width, b.height)), c = Object.assign(document.createElement('canvas'), { width: Math.round(b.width * k), height: Math.round(b.height * k) });
      c.getContext('2d').drawImage(b, 0, 0, c.width, c.height);
      const f = await new Promise(ok => c.toBlob(ok, 'image/jpeg', .74)); if (!f) throw new Error();
      if (h !== era) return;
      if (h.subida) { h.pedido = nuevoPedido(); h.subida = false; }  // la otra ya quedó guardada con el número anterior
      if (h.fotoUrl) URL.revokeObjectURL(h.fotoUrl);
      h.foto = f; h.fotoUrl = URL.createObjectURL(f); pintarHoja();
    } catch (_) { $('st-error').textContent = 'No se pudo leer esa foto. Sacá otra.'; }
  }
  function pintarCuenta() {
    const f = fila(h.p.id), n = Number(h.n || 0), b = $('st-dale'), i = $('st-n');
    i.value = h.n ? miles(h.n) : '';
    const queda = f.cantidad + (h.modo === 'entro' ? n : -n), falta = h.modo === 'salio' && queda < 0;
    $('st-queda').innerHTML = h.modo === 'conteo' || !n ? '' : falta ? `No alcanza: quedan ${miles(f.cantidad)}` : `${miles(f.cantidad)} → <b>${miles(queda)}</b>`;
    $('st-queda').classList.toggle('mal', falta);
    b.textContent = h.modo === 'conteo' ? (h.n === '' ? 'Poné cuántas hay' : `Hay ${cosas(n, f.unidad)}`) : !n ? 'Poné la cantidad' : `${h.modo === 'entro' ? 'Sumar' : 'Restar'} ${cosas(n, f.unidad)}`;
    b.disabled = h.modo === 'conteo' ? h.n === '' : !n || falta;
  }
  function tecla(k) {
    if (h.dudoso) return;
    const v = k === 'borrar' ? h.n.slice(0, -1) : h.n + k;
    h.n = v.replace(/\D/g, '').slice(0, 6).replace(/^0+(?=\d)/, '');
    if (h.modo !== 'conteo' && h.n === '0') h.n = '';
    $('st-error').textContent = '';
    pintarCuenta();
  }
  async function dale() {
    const n = Number(h.n), nota = [h.ml, (h.nota || '').trim()].filter(Boolean).join(' · '), yaEra = h;
    if (h.modo !== 'conteo' && OBLIGA.includes(h.motivo) && nota.length < 3) { $('st-error').textContent = 'Contá qué pasó: queda en el registro.'; $('st-nota').focus(); return; }
    const rota = h.modo === 'salio' && h.motivo === 'rotura';
    if (rota && !h.foto) { $('st-error').textContent = 'Falta la foto de lo que se rompió.'; return; }
    if (['venta', 'devolucion'].includes(h.motivo) && h.modo !== 'conteo' && h.venta === undefined) return elegirVenta();
    $('st-dale').disabled = true; $('st-hoja').classList.add('esperando');
    if (rota && !h.subida) {
      const { error: e } = await sb.storage.from('roturas').upload(h.pedido + '.jpg', h.foto, { contentType: 'image/jpeg' });
      if (h !== yaEra) return;
      if (e && !/exist|duplicate/i.test(e.message)) { $('st-dale').disabled = false; $('st-hoja').classList.remove('esperando'); $('st-error').textContent = /bucket/i.test(e.message) ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : 'No se pudo subir la foto. Fijate si hay internet y tocá de nuevo.'; return; }
      h.subida = true;
    }
    const { data, error } = await (h.modo === 'conteo' ? sb.rpc('stock_contar', { producto: h.p.id, contado: n, nota: '', pedido: h.pedido })
      : sb.rpc('stock_mover', { producto: h.p.id, cantidad: n, motivo: h.motivo, nota, pedido: h.pedido, ...(h.venta ? { venta: h.venta } : {}), ...(rota ? { foto: h.pedido + '.jpg' } : {}) }));
    if (h !== yaEra) return cargar();  // cerró la hoja mientras tanto
    $('st-hoja').classList.remove('esperando');
    if (error) {
      $('st-dale').disabled = false;
      // sin respuesta no se sabe si llegó: se deja todo igual para mandar el mismo pedido, que la base anota una sola vez
      h.dudoso = !error.code; if (!h.dudoso) h.venta = undefined; $('st-hoja').classList.toggle('dudoso', h.dudoso);
      $('st-error').textContent = h.dudoso ? 'Se cortó internet y no se sabe si se guardó. Tocá de nuevo: no se anota dos veces.' : fallo(error);
      return;
    }
    navigator.vibrate?.(40);
    h.listo = data;
    pintarListo();
    cargar();
  }
  /** Después de la cantidad, como en el depósito: ¿de qué venta es? Si es una devolución, ¿de cuál vuelve? */
  async function elegirVenta() {
    const yaEra = h, n = Number(h.n), vuelve = h.motivo === 'devolucion', b = $('st-dale');
    b.disabled = true;
    const { data, error } = await sb.rpc('ventas_para', { producto: h.p.id, vuelve });
    if (h !== yaEra) return;
    b.disabled = false;
    if (error) { $('st-error').textContent = fallo(error); return; }
    const u = fila(h.p.id).unidad, d = $('st-hoja'), sirve = v => v.falta >= n;
    d.className = 'st-hoja eligiendo ' + h.modo;
    d.innerHTML = `${cabeza()}<h3 class="st-pregunta">${vuelve ? '¿De qué venta vuelve?' : '¿De qué venta?'}</h3><p class="check-hint">${vuelve ? 'Vuelven' : 'Salen'} ${esc(cosas(n, u))}.</p>
      <div class="st-ventas">${data.sort((a, z) => sirve(z) - sirve(a)).map(v => `<button type="button" data-venta="${esc(v.id)}"${sirve(v) ? '' : ' disabled'}><span class="st-letra" aria-hidden="true">${esc(v.cliente.trim().charAt(0).toUpperCase())}</span><span><b>${esc(v.cliente)}</b><small>N.º ${esc(v.id)}${v.referencia ? ` · ${esc(v.referencia)}` : ''} · ${vuelve ? 'salieron' : 'faltan'} ${esc(cosas(v.falta, u))}</small></span>${Ventas.canal(v.canal)}</button>`).join('')
        || `<p class="st-aviso">${vuelve ? 'No hay ninguna venta de este producto que haya salido.' : `No hay ninguna venta anotada con este producto.${puede('ventas') ? '' : ' Pedí que la anoten en Ventas y volvé a escanear.'}`}</p>`}</div>
      <p class="st-error" id="st-error" role="alert"></p>
      ${vuelve ? '<button type="button" class="btn-ghost" data-venta="0">No sé de cuál es</button>' : puede('ventas') ? '<button type="button" class="btn-ghost" data-h="nueva">+ Anotar una venta nueva</button>' : ''}${vuelve ? '' : Ventas.conectado() ? '<button type="button" class="btn-ghost" data-h="buscar">Buscar ventas nuevas de Mercado Libre</button>' : '<button type="button" class="btn-ghost" data-h="esMl">Es de Mercado Libre</button>'}<button type="button" class="enlace" data-h="volver">Cambiar la cantidad</button><button type="button" id="st-dale" hidden></button>`;
  }
  /** Mientras la cuenta no está conectada, sus ventas no están en la lista: sale con el número de la etiqueta del envío, para poder buscarla después. */
  function pintarMl() {
    const n = cosas(Number(h.n), fila(h.p.id).unidad);
    $('st-hoja').innerHTML = `${cabeza()}<h3 class="st-pregunta">Venta de Mercado Libre</h3><p class="check-hint">Salen ${esc(n)}.</p>
      <label class="field"><span>Número de venta o comprador</span><input id="st-ml" type="text" maxlength="60" autocomplete="off" placeholder="Está en la etiqueta del envío"></label>
      <p class="st-error" id="st-error" role="alert"></p><button type="button" class="st-dale" id="st-dale" data-h="dalMl">Restar ${esc(n)}</button><button type="button" class="enlace" data-h="volver">Volver</button>`;
    $('st-ml').focus();
  }
  function darMl() {
    if (!h.dudoso) h.ml = $('st-ml').value.trim();
    if (h.ml.length < 3) { $('st-error').textContent = 'Poné el número de venta o el nombre de quien compró.'; $('st-ml').focus(); return; }
    h.venta = null; dale();
  }
  function conVenta(id) { h.ml = ''; h.venta = id || null; $('st-hoja').querySelectorAll('[data-venta]').forEach(b => b.classList.toggle('si', b.dataset.venta === String(id))); dale(); }
  function pintarListo() {
    const r = h.listo, conteo = h.modo === 'conteo', mal = conteo && !r.coincide;
    $('st-hoja').className = 'st-hoja listo' + (mal ? ' ojo' : '');
    const dif = r.cantidad, t = !conteo ? `${r.cantidad > 0 ? 'Sumaste' : 'Restaste'} ${cosas(Math.abs(r.cantidad), r.unidad)}` : mal ? 'No coincide con el sistema' : r.primero ? 'Primer conteo guardado' : 'Coincide justo';
    const s = !conteo ? `Quedan <b>${esc(cosas(r.despues, r.unidad))}</b>` : `Contaste <b>${esc(cosas(r.contado, r.unidad))}</b>${mal ? (dif === undefined ? '. Contá de nuevo para estar seguro.' : `: ${dif < 0 ? 'faltan' : 'sobran'} <b>${esc(cosas(Math.abs(dif), r.unidad))}</b>`) : ''}`;
    $('st-hoja').innerHTML = `<div class="st-listo"><span class="st-tilde">${dibujo(mal ? 'correccion' : 'conteo')}</span><h3 id="st-hoja-t">${esc(t)}</h3><p>${esc(h.p.name)}</p><p>${s}</p><small>Movimiento N.º ${esc(r.numero)} · ${esc(cuando(r.hora))}</small></div>
      <p class="st-error" id="st-error" role="alert"></p>
      <button type="button" class="btn-primary" data-h="cerrar">Listo</button>
      ${conteo ? (mal ? '<button type="button" class="btn-ghost" data-h="otra">Contar de nuevo</button>' : '') : '<button type="button" class="btn-ghost" data-h="deshacer">Me equivoqué, deshacer</button>'}`;
    $('st-hoja').querySelector('.btn-primary').focus();
  }
  async function deshacer(b) {
    b.disabled = true;
    h.pedidoAtras ||= nuevoPedido();
    const { data, error } = await sb.rpc('stock_deshacer', { movimiento: h.listo.numero, pedido: h.pedidoAtras });
    b.disabled = false;
    if (error) { $('st-error').textContent = error.code ? fallo(error) : 'No hay internet. Tocá de nuevo: no se anota dos veces.'; return; }
    cerrarHoja();
    toast(`Deshecho. Quedó anotado con el N.º ${data.numero}`);
    cargar();
  }
  function pintarAjustes() {
    const f = fila(h.p.id);
    $('st-hoja').className = 'st-hoja';
    $('st-hoja').innerHTML = `${cabeza()}<div class="st-modos" role="group" aria-label="Cómo se cuenta">${[['unidad', 'Por unidad'], ['caja', 'Por caja']].map(([k, t]) => `<button type="button" data-unidad="${k}" aria-pressed="${k === f.unidad}">${t}</button>`).join('')}</div>
      <p class="check-hint" id="st-cambia" hidden>La cantidad de ahora deja de valer: hay que contarlo de nuevo.</p>
      <label class="field"><span>Avisar cuando queden</span><input id="st-min" type="text" inputmode="numeric" maxlength="6" value="${f.minimo || ''}" placeholder="Sin aviso"></label>
      <p class="st-error" id="st-error" role="alert"></p><button type="button" class="btn-primary" data-h="guardar">Guardar</button><button type="button" class="btn-ghost" data-h="volver">Volver</button>`;
  }
  async function guardarAjustes(b) {
    const unidad = $('st-hoja').querySelector('[data-unidad][aria-pressed=true]').dataset.unidad, minimo = Number($('st-min').value.replace(/\D/g, '')) || null;
    b.disabled = true;
    const { error } = await sb.rpc('stock_ajustar', { producto: h.p.id, unidad, minimo });
    b.disabled = false;
    if (error) { $('st-error').textContent = fallo(error); return; }
    const id = h.p.id;
    await cargar(); toast('Listo, guardado'); abrirHoja(id);
  }

  /** La foto de una rotura está guardada aparte y no es pública: se pide una dirección que vence. */
  async function verFoto(b) {
    b.disabled = true;
    const { data, error } = await sb.storage.from('roturas').createSignedUrl(b.dataset.foto, 300);
    if (error) { b.disabled = false; return toast('No se pudo abrir la foto.', true); }
    const i = Object.assign(new Image(), { src: data.signedUrl, alt: 'Foto de la rotura', className: 'st-prueba' }); b.replaceWith(i);
  }

  // ---------- conteo sorpresa ----------
  /** Lo que le tocó contar a esta persona. Arriba de todo, y nunca dice cuánto tendría que haber. */
  async function pintarSorpresa() {
    if (!cuenta() || yo.admin) return;
    const { data } = await sb.rpc('sorpresa_mia'), c = $('st-sorpresa'); c.hidden = !data?.length; if (c.hidden) return;
    const faltan = data.filter(i => !i.listo).length, de = id => state.products.find(p => p.id === id);
    c.innerHTML = `<h3>Te toca contar ${data.length === 1 ? 'este producto' : `estos ${data.length} productos`}</h3><p>${faltan === data.length ? 'Andá, contá lo que hay y ponelo. No mires el sistema.' : faltan === 1 ? 'Te falta uno.' : `Te faltan ${faltan}.`}</p><ul>${data.map(i => { const p = de(i.id); return p ? `<li${i.listo ? ' class="si"' : ''}><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 160))}" alt="">` : ''}</span><b>${esc(p.name)}</b>${i.listo ? `<span class="so-ok" role="img" aria-label="Contado">${dibujo("conteo")}</span>` : `<button type="button" class="btn-primary" data-contar="${p.id}">Contar</button>`}</li>` : ''; }).join('')}</ul>`;
  }

  // ---------- movimientos ----------
  const renglon = m => {
    const c = m.diferencia ?? m.cantidad, antes = m.tipo === 'conteo' && m.antes !== null ? m.despues - c : m.antes, motivo = m.tipo !== 'conteo' || m.motivo === 'primero' ? m.motivo : c ? (c < 0 ? 'falta' : 'sobra') : 'coincide', que = m.tipo === 'conteo' ? 'contó' : m.tipo === 'correccion' ? 'deshizo' : c > 0 ? 'sumó' : 'restó';
    const cuanto = m.tipo === 'conteo' ? cosas(m.despues, m.unidad) : m.tipo === 'correccion' ? `el N.º ${m.corrige}` : cosas(Math.abs(c), m.unidad);
    const clase = m.tipo === 'conteo' ? (motivo === 'falta' ? 'borro' : motivo === 'sobra' ? 'freno' : 'cambio') : m.tipo === 'correccion' ? 'freno' : c > 0 ? 'creo' : 'cambio';
    const por = m.tipo === 'conteo' ? { primero: 'primer conteo', coincide: 'coincide justo', falta: `faltan ${cosas(-c, m.unidad)}`, sobra: `sobran ${cosas(c, m.unidad)}` }[motivo] : m.tipo === 'correccion' ? (m.situacion === 'viejo' ? 'después se restableció' : '') : NOMBRES[m.motivo] || m.motivo;
    return `<li class="${clase}">${Usuarios.cara(m.quien, m.quien_nombre, `<i>${dibujo(m.tipo)}</i>`)}<p><b>${esc(m.quien_nombre)}</b> <em>${que}</em> ${esc(cuanto)} de <b>${esc(m.producto)}</b>
      <small>${esc([por, m.nota].filter(Boolean).join(' · '))}${por || m.nota ? ' · ' : ''}${antes === null ? '' : miles(antes) + ' → '}${miles(m.despues)}</small>${yo.admin && m.foto ? `<button type="button" class="enlace" data-foto="${esc(m.foto)}">Ver la foto</button>` : ''}</p><div><b>N.º ${esc(m.id)}</b><time datetime="${esc(m.created_at)}">${esc(cuando(m.created_at))}</time></div>${accion(m)}</li>`;
  };
  /** Quien administra puede borrar cualquiera, y volver a poner uno borrado o deshecho. */
  const accion = m => !yo.admin || !m.situacion || m.tipo === 'correccion' ? '' : m.situacion === 'activo' ? `<button type="button" class="icon-btn" data-borrar="${esc(m.id)}" aria-label="Borrar el movimiento N.º ${esc(m.id)}" title="Borrar">${dibujo('tacho')}</button>`
    : `<button type="button" class="btn-ghost st-reponer" data-reponer="${esc(m.id)}">Restablecer</button>`;
  /** Lo que se borró: el movimiento como era, quién lo sacó y cuándo. Lo restablecido también queda acá, para que no falte ningún número. */
  const borrado = (m, de) => `<li class="${m.tipo === 'borro' ? 'borro' : 'creo'}">${Usuarios.cara(m.quien, m.quien_nombre, `<i>${dibujo(m.tipo)}</i>`)}<p><b>${esc(m.quien_nombre)}</b> <em>${m.tipo === 'borro' ? 'borró' : 'restableció'}</em> el N.º ${esc(m.corrige)}
      <small>${de ? `${esc(de.quien_nombre)} ${de.tipo === 'conteo' ? 'contó' : de.cantidad > 0 ? 'sumó' : 'restó'} ${esc(cosas(de.tipo === 'conteo' ? de.despues : Math.abs(de.cantidad), de.unidad))} de ${esc(de.producto)}, ${esc(cuando(de.created_at))}` : esc(m.producto)}</small></p><div><b>N.º ${esc(m.id)}</b><time datetime="${esc(m.created_at)}">${esc(cuando(m.created_at))}</time></div>${m.tipo === 'borro' && m.situacion === 'activo' ? `<button type="button" class="btn-ghost st-reponer" data-reponer="${esc(m.corrige)}">Restablecer</button>` : ''}</li>`;
  const pedidos = new Map();  // el mismo pedido si se corta internet y se toca de nuevo
  async function borrar(b) {
    const reponer = !!b.dataset.reponer, id = Number(b.dataset.reponer || b.dataset.borrar), k = id + (reponer ? 'r' : 'b');
    if (!reponer && !confirm(`¿Borrar el movimiento N.º ${id}? El stock se corrige solo y lo podés restablecer desde Borrados.`)) return;
    b.disabled = true;
    if (!pedidos.has(k)) pedidos.set(k, nuevoPedido());
    const { data, error } = await sb.rpc('stock_borrar', { movimiento: id, reponer, pedido: pedidos.get(k) });
    b.disabled = false;
    if (error) return toast(error.code ? fallo(error) : 'No hay internet. Tocá de nuevo: no se anota dos veces.', true);
    pedidos.delete(k);
    toast(`${reponer ? 'Restablecido' : 'Borrado'}. ${data.despues === null ? 'Hay que contar el producto de nuevo' : data.cantidad ? `Ahora quedan ${cosas(data.despues, data.unidad)}` : 'La cantidad de ahora no cambia'}`);
    cargar();
  }
  async function pintarMovimientos() {
    let q = sb.from('stock_movimientos').select(yo.admin ? '*,situacion,diferencia' : '*,situacion').order('id', { ascending: false }).limit(hasta + 1);
    q = borrados ? q.in('tipo', ['borro', 'repuso']) : q.in('tipo', ['entro', 'salio', 'conteo', 'correccion']).neq('situacion', 'borrado');
    if (deProducto) q = q.eq('product_id', deProducto);
    if (quien) q = q.eq('quien', quien);
    if (dia) { const d = new Date(dia + 'T00:00'), m = new Date(d); m.setDate(m.getDate() + 1); q = q.gte('created_at', d.toISOString()).lt('created_at', m.toISOString()); }
    const { data, error } = await q;
    let de = new Map();
    if (borrados && data?.length) de = new Map(((await sb.from('stock_movimientos').select('*').in('id', [...new Set(data.map(m => m.corrige))])).data || []).map(m => [m.id, m]));
    $('st-borrados').textContent = borrados ? 'Volver a los movimientos' : 'Ver borrados';
    $('st-solo').hidden = !deProducto;
    $('st-solo').querySelector('span').textContent = deProducto ? 'Solo ' + (state.products.find(p => p.id === deProducto)?.name || '') : '';
    $('st-movs').innerHTML = error ? `<li class="empty">${esc(fallo(error))}</li>` : data.slice(0, hasta).map(m => borrados ? borrado(m, de.get(m.corrige)) : renglon(m)).join('') || `<li class="empty">${borrados ? 'No hay movimientos borrados.' : deProducto || quien || dia ? 'No hay movimientos con eso.' : 'Todavía no hay movimientos.'}</li>`;
    $('st-mas').hidden = !data || data.length <= hasta;
  }

  // ---------- baches: conteos que no dieron ----------
  async function pintarBaches() {
    const { data, error } = await sb.from('stock_movimientos').select('*,situacion,diferencia').eq('tipo', 'conteo').neq('situacion', 'borrado').neq('diferencia', 0).order('id', { ascending: false }).limit(100);
    $('st-baches').innerHTML = error ? `<div class="empty">${esc(fallo(error))}</div>` : data.map(m => `<article class="st-bache${m.diferencia < 0 ? '' : ' sobra'}">
      <header><strong>${m.diferencia < 0 ? 'Faltan' : 'Sobran'} ${esc(cosas(Math.abs(m.diferencia), m.unidad))}</strong><span>N.º ${esc(m.id)}</span></header>
      <h3>${esc(m.producto)}</h3><p>Tenía que haber ${esc(miles(m.despues - m.diferencia))} y había ${esc(miles(m.despues))}. Contó ${esc(m.quien_nombre)}, ${esc(cuando(m.created_at))}.</p>
      <button type="button" class="btn-ghost" data-bache="${esc(m.id)}" data-de="${esc(m.product_id)}">Quién lo movió antes</button><div hidden></div></article>`).join('') || '<div class="caja st-bien"><p>No hay diferencias: todos los conteos dieron bien.</p></div>';
  }
  /** Entre el conteo que dio mal y el anterior: ahí está el faltante. */
  async function abrirBache(b) {
    const caja = b.nextElementSibling;
    if (!caja.hidden) { caja.hidden = true; b.textContent = 'Quién lo movió antes'; return; }
    b.disabled = true;
    const { data, error } = await sb.from('stock_movimientos').select('*,situacion,diferencia').in('tipo', ['entro', 'salio', 'conteo', 'correccion']).neq('situacion', 'borrado').eq('product_id', Number(b.dataset.de)).lt('id', Number(b.dataset.bache)).order('id', { ascending: false }).limit(300);
    b.disabled = false;
    if (error) return toast(fallo(error), true);
    const k = data.findIndex(m => m.tipo === 'conteo'), entre = k < 0 ? data : data.slice(0, k), por = new Map();
    entre.forEach(m => por.set(m.quien_nombre, (por.get(m.quien_nombre) || 0) + 1));
    caja.innerHTML = `<p>${entre.length ? `Desde el conteo anterior${k < 0 ? '' : ` (${esc(cuando(data[k].created_at))})`} lo ${por.size === 1 ? 'movió' : 'movieron'}: ${[...por].sort((x, y) => y[1] - x[1]).map(([n, c]) => `<b>${esc(n)}</b> ${c} ${c === 1 ? 'vez' : 'veces'}`).join(', ')}.` : 'Nadie anotó movimientos desde el conteo anterior: lo que falta salió sin registrarse.'}</p>${entre.length ? `<ul class="us-historial">${entre.map(renglon).join('')}</ul>` : ''}`;
    caja.hidden = false; b.textContent = 'Ocultar';
  }

  async function revisar() {
    const b = $('st-revisar'), r = $('st-revision');
    let visto = null;
    try { visto = JSON.parse(localStorage.getItem('st_revisado')); } catch (_) { /* nunca se revisó acá */ }
    b.disabled = true; r.hidden = true;
    const { data: d, error } = await sb.rpc('stock_revisar', { visto: visto?.total || 0 });
    b.disabled = false; r.hidden = false;
    const mal = t => { r.className = 'us-revision mal'; r.textContent = t; };
    if (error) return mal(fallo(error));
    if (!d.ok) return mal({ falta: `Falta el movimiento N.º ${d.numero}: alguien lo borró desde la base.`, tocado: `El movimiento N.º ${d.numero} fue cambiado desde la base: no coincide con lo que se anotó.`,
      cuenta: `La cuenta del movimiento N.º ${d.numero} no sigue a la del anterior de ese producto.`, cantidad: `La cantidad de ${d.producto} fue cambiada desde la base: no coincide con su último movimiento.` }[d.que]);
    if (visto?.total > d.total) return mal(`Faltan movimientos del final: la última vez había ${visto.total} y ahora hay ${d.total}.`);
    if (visto?.total && visto.huella !== d.huella_vista) return mal(`Los movimientos hasta el N.º ${visto.total} no son los mismos que en tu última revisión.`);
    localStorage.setItem('st_revisado', JSON.stringify({ total: d.total, huella: d.huella }));
    r.className = 'us-revision'; r.textContent = d.total ? `Está completo: ${d.total} movimiento${d.total === 1 ? '' : 's'}, sin faltantes ni cambios, y las cuentas cierran.` : 'Todavía no hay movimientos.';
  }

  // ---------- abrir ----------
  async function cargar() {
    const { data, error } = await sb.rpc('stock_lista');
    if (error) { $('st-lista').innerHTML = `<div class="empty">${esc(fallo(error))}</div>`; return; }
    filas = new Map(data.map(f => [f.product_id, f]));
    pintarProductos(); pintarSorpresa();
    if (vista === 'movimientos') await pintarMovimientos();
    if (vista === 'baches') await pintarBaches();
  }
  /** Desde un resumen: los movimientos de ese día. */
  function verDia(d) { dia = $('st-dia').value = d; quien = ''; deProducto = null; hasta = POR_VEZ; ver('movimientos'); }
  function ver(v) {
    vista = v; borrados = false;
    document.querySelectorAll('#st-vistas button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
    ['productos', 'movimientos', 'baches'].forEach(k => { $('st-' + k).hidden = k !== v; });
    if (v === 'movimientos') pintarMovimientos();
    if (v === 'baches') pintarBaches();
  }
  async function abrir() {
    $('st-vistas').hidden = !mueve();
    document.querySelectorAll('#tab-stock [data-admin]').forEach(x => { x.hidden = !yo.admin; });
    $('st-intro').textContent = !mueve() ? 'Tocá un producto y poné cuántos hay.' : cuenta() ? 'Tocá un producto para sumar, restar o contar.' : 'Tocá un producto para sumar o restar.';
    if (yo.admin) {
      gente = await Usuarios.cargarGente();
      $('st-quien').innerHTML = '<option value="">Todos</option>' + gente.map(u => `<option value="${esc(u.id)}"${u.id === quien ? ' selected' : ''}>${esc(u.nombre)}</option>`).join('');
    }
    await cargar();
    if (mueve()) Ventas.traer();  // que las de Mercado Libre ya estén cuando escaneen
  }

  document.addEventListener('DOMContentLoaded', () => {
    $('st-escanear').addEventListener('click', () => Escaner.abrir(escaneado));
    $('st-sorpresa').addEventListener('click', e => { const b = e.target.closest('[data-contar]'); if (!b) return; abrirHoja(Number(b.dataset.contar)); h.modo = 'conteo'; h.motivo = ''; pintarHoja(); $('st-n').focus(); });
    $('tab-stock').addEventListener('click', e => { const b = e.target.closest('[data-foto]'); if (b) verFoto(b); });
    $('st-familia').addEventListener('click', () => { familia = ''; pintarProductos(); });
    $('st-buscar').addEventListener('input', e => { busca = e.target.value; pintarProductos(); });
    $('st-pills').addEventListener('click', e => { const b = e.target.closest('[data-f]'); if (b) { filtro = b.dataset.f; pintarProductos(); } });
    $('st-lista').addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (b) abrirHoja(Number(b.dataset.p)); });
    $('st-vistas').addEventListener('click', e => { const b = e.target.closest('[data-v]'); if (b) { deProducto = null; ver(b.dataset.v); } });
    $('st-quien').addEventListener('change', e => { quien = e.target.value; hasta = POR_VEZ; pintarMovimientos(); });
    $('st-dia').addEventListener('change', e => { dia = e.target.value; hasta = POR_VEZ; pintarMovimientos(); });
    $('st-solo').addEventListener('click', () => { deProducto = null; hasta = POR_VEZ; pintarMovimientos(); });
    $('st-mas').addEventListener('click', () => { hasta += POR_VEZ; pintarMovimientos(); });
    $('st-revisar').addEventListener('click', revisar);
    $('st-borrados').addEventListener('click', () => { borrados = !borrados; hasta = POR_VEZ; pintarMovimientos(); });
    $('st-movs').addEventListener('click', e => { const b = e.target.closest('[data-borrar],[data-reponer]'); if (b) borrar(b); });
    $('st-baches').addEventListener('click', e => { const b = e.target.closest('[data-bache]'); if (b) return abrirBache(b); const x = e.target.closest('[data-borrar],[data-reponer]'); if (x) borrar(x); });
    const d = $('st-hoja');
    d.addEventListener('input', e => {
      if (e.target.id === 'st-n') { h.n = e.target.value.replace(/\D/g, '').slice(0, 6); tecla(''); }
      if (e.target.id === 'st-nota') { h.nota = e.target.value; $('st-error').textContent = ''; }
    });
    d.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('input') && $('st-dale') && !$('st-dale').disabled) { e.preventDefault(); dale(); } });
    d.addEventListener('change', e => { if (e.target.id === 'st-foto' && e.target.files[0]) sacada(e.target.files[0]); });
    d.addEventListener('close', () => { if (h?.fotoUrl) URL.revokeObjectURL(h.fotoUrl); h = null; });
    d.addEventListener('click', e => {
      if (e.target === d) return cerrarHoja();  // tocó afuera
      const b = e.target.closest('button'); if (!b || !h) return;
      const x = b.dataset;
      if (x.k) return tecla(x.k);
      if (x.venta !== undefined) { if (h.dudoso && String(h.venta || 0) !== x.venta) return; return conVenta(Number(x.venta)); }
      if (x.modo) { if (h.dudoso) return; h.modo = x.modo; h.motivo = MOTIVOS[x.modo]?.[0][0] || ''; h.n = ''; pintarHoja(); $('st-n').focus(); return; }
      if (x.motivo) { if (h.dudoso) return; h.motivo = x.motivo; pintarHoja(); if (OBLIGA.includes(x.motivo)) $('st-nota').focus(); return; }
      if (x.unidad) { d.querySelectorAll('[data-unidad]').forEach(o => o.setAttribute('aria-pressed', String(o === b))); $('st-cambia').hidden = x.unidad === fila(h.p.id).unidad || !fila(h.p.id).contado; return; }
      const id = h.p.id;
      ({ cerrar: cerrarHoja, dale, camara: () => $('st-foto').click(), otra: () => { abrirHoja(id); h.modo = 'conteo'; pintarHoja(); $('st-n').focus(); }, deshacer: () => deshacer(b), ajustes: pintarAjustes, volver: () => { if (h.dudoso) return; h.venta = undefined; h.ml = ''; pintarHoja(); }, esMl: () => { if (!h.dudoso) pintarMl(); }, dalMl: darMl,
        buscar: async () => { const era = h; b.disabled = true; b.textContent = 'Buscando…'; await Ventas.traer(true); if (h === era) { h.venta = undefined; elegirVenta(); } },
        nueva: () => { const era = h; Ventas.anotar({ items: [{ id, nombre: h.p.name, img: h.p.img, cantidad: Number(h.n) }] }, n => { if (h === era) conVenta(n); }); }, guardar: () => guardarAjustes(b),
        etiqueta: () => { cerrarHoja(); pestana('etiquetas').click(); Etiquetas.abrir(id); },
        movimientos: () => { cerrarHoja(); deProducto = id; hasta = POR_VEZ; ver('movimientos'); } })[x.h]?.();
    });
  });
  return { abrir, cerrarHoja, escaneado, verDia };
})();
