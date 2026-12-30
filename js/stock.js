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
  let filas = new Map(), gente = [], vista = 'productos', busca = '', filtro = '', familia = '', hasta = POR_VEZ, borrados = false;
  let h = null;  // la hoja abierta: { p, modo, motivo, n, pedido, listo }

  const mueve = () => yo.admin || yo.permisos.includes('escaneo');
  const cuenta = () => yo.admin || yo.permisos.includes('conteo');
  const miles = n => Number(n).toLocaleString('es-AR');
  const cosas = (n, u) => `${miles(n)} ${u === 'caja' ? (Math.abs(n) === 1 ? 'caja' : 'cajas') : Math.abs(n) === 1 ? 'unidad' : 'unidades'}`;
  const cuando = iso => new Date(iso).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  const VACIA = { cantidad: null, unidad: 'unidad', minimo: null, contado: false, contado_at: null };
  /** Un producto puede no tener stock propio: un kit que se arma con otros (`lleva`), que alcanza hasta donde llega la parte que menos hay, o el mismo producto
      cargado dos veces, que es el otro. Si él mismo está en `lleva` sí tiene: solo viene con algo más. La base hace lo mismo al vender (partes_de, en db/schema.sql). */
  const propio = p => !p.lleva?.length || p.lleva.some(x => x.producto === p.id);
  const lleva = id => { const p = state.products.find(x => x.id === id); return p && !propio(p) ? p.lleva : []; };
  function fila(id) {
    const l = lleva(id); if (!l.length) return filas.get(id) || VACIA;
    if (l.length === 1 && l[0].unidades === 1) return filas.get(l[0].producto) || VACIA;
    const p = l.map(x => ({ ...(filas.get(x.producto) || VACIA), veces: x.unidades })), n = p.map(f => f.contado ? f.cantidad : f.provisorio), contado = p.every(f => f.contado);
    const para = n.every(x => x != null) ? Math.min(...p.map((f, i) => Math.floor(n[i] / f.veces))) : null;
    return { ...VACIA, contado, cantidad: contado ? para : null, provisorio: contado ? null : para };
  }
  const nombre = id => state.products.find(p => p.id === id)?.name || 'Un producto que ya no está';
  /** De dónde sale lo que no tiene stock propio. */
  const deDonde = l => l.length === 1 && l[0].unidades === 1 ? `Es lo mismo que ${nombre(l[0].producto)}` : `Se arma con ${l.length === 1 ? cosas(l[0].unidades, 'unidad') + ' de ' + nombre(l[0].producto) : l.length + ' productos'}`;
  const plano = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const fallo = e => /42883|42P01|42703|PGRST20[25]/.test(e.code || '') ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : e.code ? e.message : 'No hay internet.';

  // ---------- lista de productos ----------
  /** Lo que todavía no se contó puede traer el número de Mercado Libre. Es para tener una idea: no se suma ni se resta, y al contar desaparece. */
  const provisorio = f => !f.contado && f.provisorio != null;
  const enFull = f => f.en_full != null;
  const RAYO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13.5 2 4.5 13.5H11L9.5 22l10-12.5H13z"/></svg>';
  /** Lo que también se vende por Full tiene dos números, siempre juntos y en el mismo orden: lo nuestro, que se suma, se resta y se cuenta, y lo que tiene
      Mercado Libre en su depósito, que solo se muestra. `n`: cuánto hay nuestro, si no es lo que dice la fila. */
  function dos(f, n = f.contado ? f.cantidad : f.provisorio) {
    const abajo = n == null ? 'sin contar' : [f.unidad === 'caja' && (n === 1 ? 'caja' : 'cajas'), provisorio(f) && 'provisorio', f.vendido && `${miles(f.vendido)} por salir`].filter(Boolean).join(' · ');
    return `<span class="st-dos"><span class="nuestro${provisorio(f) ? ' prov' : f.contado && (!n || f.minimo && n <= f.minimo) ? ' poco' : ''}"><i>Nuestro${abajo ? `<small>${esc(abajo)}</small>` : ''}</i><strong>${n == null ? '—' : miles(n)}</strong></span><span class="full"><i>${RAYO}Full</i><strong>${miles(f.en_full)}</strong></span></span>`;
  }
  const FILTROS = [['', 'Todos', () => true], ['poco', 'Queda poco', f => f.contado && f.minimo && f.cantidad <= f.minimo], ['nada', 'Sin stock', f => f.contado && f.cantidad === 0], ['falta', 'Sin contar', f => !f.contado], ['prov', 'Provisorio', provisorio], ['full', 'En Full', enFull]];
  const orden = f => f.contado ? 2 : provisorio(f) ? 1 : 0;
  function pintarProductos() {
    const q = plano(busca).split(/\s+/).filter(Boolean);
    const hay = FILTROS.map(([k, t, si]) => [k, t, state.products.filter(p => (!k || propio(p)) && si(fila(p.id))).length]).filter(([k, , n]) => (k !== 'poco' && k !== 'nada' || mueve()) && (n || !k));
    if (!hay.some(([k]) => k === filtro)) filtro = '';
    $('st-pills').innerHTML = hay.map(([k, t, n]) => `<button type="button" class="pill${k === filtro ? ' on' : ''}${k === 'poco' || k === 'nada' ? ' ojo' : k === 'prov' || k === 'full' ? ' ' + k : ''}" data-f="${k}">${k === 'full' ? RAYO : ''}${t} <b>${n}</b></button>`).join('');
    const si = FILTROS.find(([k]) => k === filtro)[2];
    $('st-familia').hidden = !familia; $('st-familia').querySelector('span').textContent = familia && Usos.FAMILIAS[familia].nombre;
    const l = state.products.filter(p => (!filtro || propio(p)) && si(fila(p.id)) && (!familia || Usos.FAMILIAS[familia].es(p)) && q.every(x => plano(p.name).includes(x))).sort((a, b) => orden(fila(b.id)) - orden(fila(a.id)) || a.name.localeCompare(b.name, 'es'));
    const faltan = state.products.filter(p => propio(p) && !fila(p.id).contado).length;
    $('st-prov').hidden = !l.some(p => provisorio(fila(p.id)));
    $('st-prov').innerHTML = `<b>Stock provisorio</b><p>Los números en amarillo son los que dice Mercado Libre: todavía no se contaron. Cuando contás un producto, queda el número real.${l.some(p => enFull(fila(p.id))) ? ' En verde, lo que está en el depósito de Full: va aparte y no se cuenta.' : ''} <strong>${faltan === 1 ? 'Falta contar 1 producto' : `Faltan contar ${miles(faltan)} productos`}.</strong></p>`;
    $('st-lista').innerHTML = l.map(p => {
      const f = fila(p.id), poco = f.contado && f.minimo && f.cantidad <= f.minimo, l = lleva(p.id);
      return `<button type="button" class="st-item${enFull(f) ? ' con-full' : ''}" data-p="${p.id}"><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 160))}" alt="" loading="lazy">` : ''}</span><b>${esc(p.name)}${l.length ? `<small>${esc(deDonde(l))}</small>` : ''}</b>
        ${enFull(f) ? dos(f) : provisorio(f) ? `<span class="st-num prov"><strong>${miles(f.provisorio)}</strong>${esc(cosas(f.provisorio, f.unidad).split(' ')[1])}<em>Provisorio</em></span>` : !f.contado ? (l.length ? '' : '<span class="tag">Sin contar</span>') : mueve() ? `<span class="st-num${poco || !f.cantidad ? ' poco' : ''}"><strong>${miles(f.cantidad)}</strong>${esc(cosas(f.cantidad, f.unidad).split(' ')[1])}${f.vendido ? `<em>${miles(f.vendido)} por salir</em>` : ''}</span>` : `<span class="tag">${f.contado_at ? 'Contado ' + esc(relativeTime(f.contado_at)) : ''}</span>`}</button>`;
    }).join('') || '<div class="empty">No encontré ningún producto con eso.</div>';
  }

  // ---------- la hoja: sumar, restar o contar ----------
  const nuevoPedido = () => crypto.randomUUID();
  function abrirHoja(id) {
    const l = lleva(id);
    if (l.length === 1 && l[0].unidades === 1) return abrirHoja(l[0].producto);
    if (l.length) return abrirPartes(id);
    const p = state.products.find(x => x.id === id), f = fila(id);
    const modos = [...(mueve() && f.contado ? ['entro', 'salio'] : []), ...(cuenta() ? ['conteo'] : [])];
    h = { p, modos, modo: modos.includes('salio') ? 'salio' : modos[0] || '', motivo: 'venta', n: '', pedido: nuevoPedido() };
    pintarHoja();
    if (!$('st-hoja').open) $('st-hoja').showModal();
    $('st-n')?.focus();
  }
  /** Un kit no se suma, ni se resta, ni se cuenta: eso se hace con cada cosa que lleva. */
  function abrirPartes(id) {
    const p = state.products.find(x => x.id === id), d = $('st-hoja');
    h = { p, modos: [], modo: '' };
    d.className = 'st-hoja';
    d.innerHTML = `<div class="st-cab"><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 160))}" alt="">` : ''}</span><div><h3 id="st-hoja-t">${esc(p.name)}</h3><p>No tiene stock propio: cuando se vende, sale todo esto.</p></div><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>
      <div class="et-res st-partes">${lleva(id).map(x => { const o = state.products.find(y => y.id === x.producto), f = fila(x.producto); return o ? `<button type="button" data-parte="${o.id}"><span class="st-foto">${o.img ? `<img src="${esc(mini(o.img, 120))}" alt="">` : ''}</span><b>${esc(x.unidades)} × ${esc(o.name)}<small>${!mueve() ? '' : f.contado ? `Quedan ${esc(cosas(f.cantidad, f.unidad))}` : provisorio(f) ? `${esc(cosas(f.provisorio, f.unidad))}, provisorio` : 'Sin contar'}</small></b></button>` : ''; }).join('')}</div>`;
    if (!d.open) d.showModal();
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
    const f = fila(h.p.id), contando = h.modo === 'conteo' || !mueve();  // se cuenta sin ver cuánto dice, tampoco el provisorio
    return `<div class="st-cab"><span class="st-foto">${h.p.img ? `<img src="${esc(mini(h.p.img, 160))}" alt="">` : ''}</span><div><h3 id="st-hoja-t">${esc(h.p.name)}</h3>
      <p>${provisorio(f) ? `Todavía no se contó. El número en amarillo es de Mercado Libre${cuenta() ? ': contá lo que haya' : ''}.` : !f.contado ? 'Todavía no se contó' : contando ? 'Contá todo lo que haya, sin mirar el sistema' : enFull(f) ? 'Lo que sumes o restes cambia solo lo nuestro' : `Quedan <b>${esc(cosas(f.cantidad, f.unidad))}</b>${f.vendido ? `, ${miles(f.vendido)} ya ${f.vendido === 1 ? 'vendida' : 'vendidas'}` : ''}`}</p></div><button type="button" class="modal-x" data-h="cerrar" aria-label="Cerrar">×</button></div>${!enFull(f) ? '' : contando ? `<p class="st-aparte">${RAYO}<span>En Full hay <b>${miles(f.en_full)}</b> más. Los tiene Mercado Libre: no los cuentes.</span></p>` : dos(f)}`;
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
      : h.falta ? sb.rpc('stock_vender', { producto: h.p.id, cantidad: n, ...h.falta, nota, pedido: h.pedido })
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
    const u = fila(h.p.id).unidad, d = $('st-hoja'), sirve = v => v.falta >= n; h.abiertas = data.filter(sirve);
    d.className = 'st-hoja eligiendo ' + h.modo;
    d.innerHTML = `${cabeza()}<h3 class="st-pregunta">${vuelve ? '¿De qué venta vuelve?' : '¿De qué venta?'}</h3><p class="check-hint">${vuelve ? 'Vuelven' : 'Salen'} ${esc(cosas(n, u))}.</p>
      <div class="st-ventas">${data.sort((a, z) => sirve(z) - sirve(a)).map(v => `<button type="button" data-venta="${esc(v.id)}"${sirve(v) ? '' : ' disabled'}><span class="st-letra" aria-hidden="true">${esc(v.cliente.trim().charAt(0).toUpperCase())}</span><span><b>${esc(v.cliente)}</b><small>N.º ${esc(v.id)}${v.referencia ? ` · ${esc(v.referencia)}` : ''} · ${vuelve ? 'salieron' : 'faltan'} ${esc(cosas(v.falta, u))}</small></span>${Ventas.canal(v.canal)}</button>`).join('')
        || `<p class="st-aviso">${vuelve ? 'No hay ninguna venta de este producto que haya salido.' : 'No hay ninguna venta anotada con este producto.'}</p>`}</div>
      <p class="st-error" id="st-error" role="alert"></p>
      ${vuelve ? '<button type="button" class="btn-ghost" data-venta="0">No sé de cuál es</button>' : puede('ventas') ? '<button type="button" class="btn-ghost" data-h="nueva">+ Anotar una venta nueva</button>' : '<button type="button" class="btn-ghost" data-h="falta">+ No está: anotarla</button>'}${vuelve ? '' : Ventas.conectado() ? '<button type="button" class="btn-ghost" data-h="buscar">Buscar ventas nuevas de Mercado Libre</button>' : '<button type="button" class="btn-ghost" data-h="esMl">Es de Mercado Libre</button>'}<button type="button" class="enlace" data-h="volver">Cambiar la cantidad</button><button type="button" id="st-dale" hidden></button>`;
  }
  /** No estaba en la lista y quien escanea no tiene Ventas: la anota igual y la mercadería sale. Queda sin confirmar hasta que la miran en Ventas. */
  function pintarFalta() {
    const n = cosas(Number(h.n), fila(h.p.id).unidad);
    $('st-hoja').innerHTML = `${cabeza()}<h3 class="st-pregunta">¿A quién se le vendió?</h3><p class="check-hint">Salen ${esc(n)}. Queda marcada hasta que la confirmen en Ventas.</p>
      <label class="field"><span>Cliente</span><input id="st-cliente" type="text" maxlength="80" autocomplete="off" placeholder="Nombre o empresa"></label>
      <label class="field"><span>Número o referencia (si lo tenés)</span><input id="st-ref" type="text" maxlength="60" autocomplete="off"></label>
      <p class="st-error" id="st-error" role="alert"></p><button type="button" class="st-dale" id="st-dale" data-h="dalFalta">Anotarla y restar ${esc(n)}</button><button type="button" class="enlace" data-h="lista">Volver a la lista</button>`;
    $('st-cliente').focus();
  }
  function darFalta() {
    if (!h.dudoso) {
      const cliente = $('st-cliente').value.trim(), ya = h.abiertas.find(v => plano(v.cliente).trim() === plano(cliente));
      if (cliente.length < 2) { $('st-error').textContent = 'Poné a quién se le vendió.'; $('st-cliente').focus(); return; }
      if (ya && h.igual !== plano(cliente)) { h.igual = plano(cliente); $('st-error').textContent = `${ya.cliente} ya está en la lista, con la venta N.º ${ya.id}. Si es esa, volvé y elegila. Si es otra, tocá de nuevo.`; return; }
      h.falta = { cliente, referencia: $('st-ref').value.trim() }; h.ml = ''; h.venta = null;
    }
    dale();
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
    h.falta = null; h.venta = null; dale();
  }
  function conVenta(id) { h.ml = ''; h.falta = null; h.venta = id || null; $('st-hoja').querySelectorAll('[data-venta]').forEach(b => b.classList.toggle('si', b.dataset.venta === String(id))); dale(); }
  function pintarListo() {
    const r = h.listo, f = fila(h.p.id), conteo = h.modo === 'conteo', mal = conteo && !r.coincide;
    $('st-hoja').className = 'st-hoja listo' + (mal ? ' ojo' : '');
    const dif = r.cantidad, t = !conteo ? `${r.cantidad > 0 ? 'Sumaste' : 'Restaste'} ${cosas(Math.abs(r.cantidad), r.unidad)}` : mal ? 'No coincide con el sistema' : r.primero ? 'Primer conteo guardado' : 'Coincide justo';
    const s = !conteo ? `Quedan <b>${esc(cosas(r.despues, r.unidad))}</b>` : `Contaste <b>${esc(cosas(r.contado, r.unidad))}</b>${mal ? (dif === undefined ? '. Contá de nuevo para estar seguro.' : `: ${dif < 0 ? 'faltan' : 'sobran'} <b>${esc(cosas(Math.abs(dif), r.unidad))}</b>`) : ''}`;
    $('st-hoja').innerHTML = `<div class="st-listo"><span class="st-tilde">${dibujo(mal ? 'correccion' : 'conteo')}</span><h3 id="st-hoja-t">${esc(t)}</h3><p>${esc(h.p.name)}</p>${enFull(f) && !conteo ? '' : `<p>${s}</p>`}${enFull(f) ? dos({ ...f, contado: true, provisorio: null, vendido: 0 }, conteo ? r.contado : r.despues) : ''}${r.confirmar ? `<p class="st-aviso">Quedó anotada la venta N.º ${esc(r.venta)}, de ${esc(h.falta.cliente)}. Falta que la confirmen en Ventas.</p>` : ''}<small>Movimiento N.º ${esc(r.numero)} · ${esc(cuando(r.hora))}</small></div>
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
  const CANAL = { mercadolibre: 'Mercado Libre', directo: 'Particular', qr: 'Pedido por QR' };
  const ACCIONES = [['salio', 'Restó'], ['entro', 'Sumó'], ['conteo', 'Contó'], ['correccion', 'Deshizo']], REVISAR = [['sinventa', 'Salió sin venta'], ['nodio', 'Conteo que no dio'], ['hora', 'Fuera de hora'], ['foto', 'Con foto'], ['confirmar', 'Venta sin confirmar']];
  const vacio = () => ({ texto: '', rango: '', desde: '', hasta: '', quienes: [], acciones: [], motivos: [], canales: [], solo: [], min: '', max: '', producto: null, venta: null, orden: '' });
  let F = vacio(), marca = [];
  const dia8 = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`, haceDias = n => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() - n); return d; };
  const RANGOS = { hoy: ['Hoy', () => [haceDias(0), haceDias(0)]], ayer: ['Ayer', () => [haceDias(1), haceDias(1)]], semana: ['Últimos 7 días', () => [haceDias(6), haceDias(0)]], mes: ['Este mes', () => { const d = haceDias(0); d.setDate(1); return [d, haceDias(0)]; }] };
  /** En la caja también se puede escribir cuándo: "nico ayer", "rotura 12/01", "clips este mes". Lo que es fecha se separa de lo que se busca. */
  function leer(texto) {
    let t = ' ' + texto + ' ', de = null, cual = '';
    for (const [k, r] of [['hoy', /\s(de )?hoy(?=\s)/i], ['ayer', /\s(de )?ayer(?=\s)/i], ['semana', /\s(de )?(esta|la|[uú]ltima) semana(?=\s)/i], ['mes', /\s(de )?(este|el) mes(?=\s)/i]]) if (!de && r.test(t)) { cual = k; de = RANGOS[k][1]().map(dia8); t = t.replace(r, ' '); }
    const m = !de && /\s(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?(?=\s)/.exec(t);
    if (m) { const hoy = haceDias(0), d = new Date(m[3] ? Number(m[3].length === 2 ? '20' + m[3] : m[3]) : hoy.getFullYear(), m[2] - 1, m[1], 12); if (d.getDate() === Number(m[1]) && d.getMonth() === m[2] - 1) { if (!m[3] && d > hoy) d.setFullYear(d.getFullYear() - 1); de = [dia8(d), dia8(d)]; t = t.replace(m[0], ' '); } }
    return { texto: t.trim().replace(/\s+/g, ' '), fechas: de, rango: cual };
  }
  /** Lo buscado, resaltado. Compara sin tildes, letra por letra, para no correrse. */
  function resaltar(s) {
    s = String(s ?? ''); if (!marca.length) return esc(s);
    const letras = [...s], pl = letras.map(c => plano(c)[0] || ' ').join(''), si = letras.map(() => false);
    for (const w of marca) for (let i = pl.indexOf(w); i >= 0; i = pl.indexOf(w, i + 1)) si.fill(true, i, i + w.length);
    let r = ''; letras.forEach((c, i) => { if (si[i] && !si[i - 1]) r += '<mark>'; r += esc(c); if (si[i] && !si[i + 1]) r += '</mark>'; }); return r;
  }
  const enlace = (que, id, html) => `<button type="button" class="mo-ir" data-ir-a="${que}:${esc(id)}">${html}</button>`;
  /** La nota sin el "Venta N.º 12 · Cliente" que le pone la base, si eso ya se ve en el renglón de la venta. */
  const notaSola = m => { let t = m.nota || ''; if (!m.venta) return t; for (const x of [`Venta N.º ${m.venta.id}`, ` · ${m.venta.cliente}`]) if (t.startsWith(x)) t = t.slice(x.length); return t.replace(/^ · /, ''); };
  const renglon = (m, soloHora) => {
    const nota = notaSola(m), c = m.diferencia ?? m.cantidad, antes = m.tipo === 'conteo' && m.antes !== null ? m.despues - c : m.antes, motivo = m.tipo !== 'conteo' || m.motivo === 'primero' ? m.motivo : c ? (c < 0 ? 'falta' : 'sobra') : 'coincide', que = m.tipo === 'conteo' ? 'contó' : m.tipo === 'correccion' ? 'deshizo' : c > 0 ? 'sumó' : 'restó';
    const cuanto = m.tipo === 'conteo' ? cosas(m.despues, m.unidad) : m.tipo === 'correccion' ? `el N.º ${m.corrige}` : cosas(Math.abs(c), m.unidad);
    const clase = m.tipo === 'conteo' ? (motivo === 'falta' ? 'borro' : motivo === 'sobra' ? 'freno' : 'cambio') : m.tipo === 'correccion' ? 'freno' : c > 0 ? 'creo' : 'cambio';
    const por = m.tipo === 'conteo' ? { primero: 'primer conteo', coincide: 'coincide justo', falta: `faltan ${cosas(-c, m.unidad)}`, sobra: `sobran ${cosas(c, m.unidad)}` }[motivo] : m.tipo === 'correccion' ? (m.situacion === 'viejo' ? 'después se restableció' : '') : NOMBRES[m.motivo] || m.motivo;
    const v = m.venta, quienFue = yo.admin && soloHora ? enlace('persona', m.quien, resaltar(m.quien_nombre)) : `<b>${resaltar(m.quien_nombre)}</b>`, prod = soloHora ? enlace('producto', m.product_id, resaltar(m.producto)) : `<b>${resaltar(m.producto)}</b>`;
    return `<li class="${clase}">${Usuarios.cara(m.quien, m.quien_nombre, `<i>${dibujo(m.tipo)}</i>`)}<p>${quienFue} <em>${que}</em> ${esc(cuanto)} de ${prod}
      <small>${[por, nota].filter(Boolean).map(resaltar).join(' · ')}${por || nota ? ' · ' : ''}${antes === null ? '' : miles(antes) + ' → '}${miles(m.despues)}</small>${v ? `<span class="mo-venta">${enlace('venta', v.id, `Venta N.º ${esc(v.id)}`)} de <b>${resaltar(v.cliente)}</b><span class="ve-canal ${esc(v.canal)}">${esc(CANAL[v.canal] || v.canal)}</span>${v.confirmacion === 'pendiente' ? '<span class="tag warn">Sin confirmar</span>' : v.confirmacion === 'rechazada' ? '<span class="tag so-mal">No la reconocen</span>' : ''}</span>` : ''}${yo.admin && m.foto ? `<button type="button" class="enlace" data-foto="${esc(m.foto)}">Ver la foto</button>` : ''}</p><div><b>N.º ${esc(m.id)}</b><time datetime="${esc(m.created_at)}" title="${esc(cuando(m.created_at))}">${esc(soloHora ? new Date(m.created_at).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }) : cuando(m.created_at))}</time></div>${accion(m)}</li>`;
  };
  /** Quien administra puede borrar cualquiera, y volver a poner uno borrado o deshecho. */
  const accion = m => !yo.admin || !m.situacion || m.tipo === 'correccion' ? '' : m.situacion === 'activo' ? `<button type="button" class="icon-btn" data-borrar="${esc(m.id)}" data-cuando="${esc(m.created_at)}" aria-label="Borrar el movimiento N.º ${esc(m.id)}" title="Borrar">${dibujo('tacho')}</button>`
    : `<button type="button" class="btn-ghost st-reponer" data-reponer="${esc(m.id)}">Restablecer</button>`;
  /** Lo que se borró: el movimiento como era, quién lo sacó y cuándo. Lo restablecido también queda acá, para que no falte ningún número. */
  const borrado = (m, de) => `<li class="${m.tipo === 'borro' ? 'borro' : 'creo'}">${Usuarios.cara(m.quien, m.quien_nombre, `<i>${dibujo(m.tipo)}</i>`)}<p><b>${esc(m.quien_nombre)}</b> <em>${m.tipo === 'borro' ? 'borró' : 'restableció'}</em> el N.º ${esc(m.corrige)}
      <small>${de ? `${esc(de.quien_nombre)} ${de.tipo === 'conteo' ? 'contó' : de.cantidad > 0 ? 'sumó' : 'restó'} ${esc(cosas(de.tipo === 'conteo' ? de.despues : Math.abs(de.cantidad), de.unidad))} de ${esc(de.producto)}, ${esc(cuando(de.created_at))}` : esc(m.producto)}</small></p><div><b>N.º ${esc(m.id)}</b><time datetime="${esc(m.created_at)}">${esc(cuando(m.created_at))}</time></div>${m.tipo === 'borro' && m.situacion === 'activo' ? `<button type="button" class="btn-ghost st-reponer" data-reponer="${esc(m.corrige)}">Restablecer</button><button type="button" class="icon-btn" data-borrar="${esc(m.id)}" data-cuando="${esc(m.created_at)}" aria-label="Borrar para siempre el N.º ${esc(m.corrige)}" title="Borrar para siempre">${dibujo('tacho')}</button>` : ''}</li>`;
  const pedidos = new Map();  // el mismo pedido si se corta internet y se toca de nuevo
  async function sacar(b) {
    const reponer = !!b.dataset.reponer, id = Number(b.dataset.reponer || b.dataset.borrar), k = id + (reponer ? 'r' : 'b');
    b.disabled = true;
    if (!pedidos.has(k)) pedidos.set(k, nuevoPedido());
    const { data, error } = await sb.rpc('stock_borrar', { movimiento: id, reponer, pedido: pedidos.get(k) });
    b.disabled = false;
    if (error) return toast(error.code ? fallo(error) : 'No hay internet. Tocá de nuevo: no se anota dos veces.', true);
    pedidos.delete(k);
    toast(`${reponer ? 'Restablecido' : 'Borrado'}. ${data.despues === null ? 'Hay que contar el producto de nuevo' : data.cantidad ? `Ahora quedan ${cosas(data.despues, data.unidad)}` : 'La cantidad de ahora no cambia'}`);
    cargar();
  }
  /** El tacho: sacarlo de la cuenta y guardarlo, o borrarlo para siempre. En Borrados ya está afuera: solo queda lo segundo. */
  function borrar(b) {
    if (b.dataset.reponer) return sacar(b);
    const id = Number(b.dataset.borrar);
    Limpiar.abrir({ que: 'movimientos', filas: [{ id, created_at: b.dataset.cuando }], nota: borrados ? 'Se borra el movimiento y también la anotación de quién lo borró.' : 'El stock se corrige solo.', guardar: borrados ? null : () => sacar(b), listo: cargar });
  }
  /** Todos los que muestra la búsqueda. */
  async function limpiarEstos(b) {
    b.disabled = true; const { data, error } = await sb.rpc('movimientos_buscar', { f: pedido(), cuantos: 5000 }); b.disabled = false;
    if (error) return toast(fallo(error), true);
    Limpiar.abrir({ que: 'movimientos', filas: data.filas.filter(m => !borrados || (m.tipo === 'borro' && m.situacion === 'activo')), nota: borrados ? 'Se vacía Borrados. El stock no cambia.' : 'Son todos los que muestra la búsqueda de ahora. El stock se corrige solo; si se borran todos los conteos de un producto, hay que contarlo de nuevo.', listo: cargar });
  }
  /** Lo que se le pide a la base: lo escrito más los filtros. */
  function pedido() {
    const l = leer(F.texto), [desde, hasta_] = l.fechas || [F.desde, F.hasta], f = { texto: l.texto, borrados };
    if (desde) f.desde = desde; if (hasta_) f.hasta = hasta_;
    for (const k of ['quienes', 'acciones', 'motivos', 'canales', 'solo']) if (F[k].length) f[k] = F[k];
    for (const k of ['min', 'max']) if (F[k] !== '') f[k] = Number(F[k]);
    for (const k of ['producto', 'venta', 'orden']) if (F[k]) f[k] = F[k];
    return f;
  }
  const grupo = (titulo, k, l) => l.length ? `<fieldset><legend>${titulo}</legend><div>${l.map(([v, n]) => `<button type="button" class="pill${F[k].includes(v) ? ' on' : ''}" data-k="${k}" data-v="${esc(v)}" aria-pressed="${F[k].includes(v)}">${esc(n)}</button>`).join('')}</div></fieldset>` : '';
  function pintarFiltros() {
    const l = leer(F.texto), libre = !l.fechas && !F.desde && !F.hasta, rango = l.fechas ? l.rango : F.rango;  // la fecha escrita manda
    $('mo-rangos').innerHTML = `<button type="button" class="pill${libre ? ' on' : ''}" data-rango="">Todo</button>` + Object.entries(RANGOS).map(([k, [n]]) => `<button type="button" class="pill${rango === k ? ' on' : ''}" data-rango="${k}">${n}</button>`).join('') + `<button type="button" class="pill${!libre && !rango ? ' on' : ''}" data-rango="otro">Otras fechas</button>`;
    $('mo-panel').innerHTML = (yo.admin ? grupo('Quién', 'quienes', gente.map(u => [u.id, u.nombre])) : '') + grupo('Qué hizo', 'acciones', ACCIONES.filter(([k]) => yo.admin || k !== 'conteo')) + grupo('Por qué', 'motivos', [...MOTIVOS.salio, ...MOTIVOS.entro])
      + (yo.admin ? grupo('Venta de', 'canales', Object.entries(CANAL)) + grupo('Para revisar', 'solo', REVISAR) : '')
      + `<fieldset><legend>Entre qué fechas</legend><div class="mo-dos"><label>Desde<input type="date" id="mo-desde" value="${esc(F.desde)}"></label><label>Hasta<input type="date" id="mo-hasta" value="${esc(F.hasta)}"></label></div></fieldset>
      <fieldset><legend>Cantidad</legend><div class="mo-dos"><label>De<input id="mo-min" inputmode="numeric" maxlength="6" value="${esc(F.min)}"></label><label>A<input id="mo-max" inputmode="numeric" maxlength="6" value="${esc(F.max)}"></label></div></fieldset>
      <fieldset><legend>Ver primero</legend><div>${[['', 'Lo más nuevo'], ['viejo', 'Lo más viejo'], ['cantidad', 'Las cantidades más grandes']].map(([k, n]) => `<button type="button" class="pill${F.orden === k ? ' on' : ''}" data-orden="${k}" aria-pressed="${F.orden === k}">${n}</button>`).join('')}</div></fieldset>`;
    const de = Object.fromEntries([...gente.map(u => [u.id, u.nombre]), ...ACCIONES, ...MOTIVOS.salio, ...MOTIVOS.entro, ...Object.entries(CANAL), ...REVISAR]), corta = d => d.split('-').reverse().slice(0, 2).join('/'), puestos = [];
    for (const k of ['quienes', 'acciones', 'motivos', 'canales', 'solo']) for (const v of F[k]) puestos.push([k + ':' + v, de[v] || v]);
    if (F.producto) puestos.push(['producto', state.products.find(p => p.id === F.producto)?.name || 'Un producto']);
    if (F.venta) puestos.push(['venta', `Venta N.º ${F.venta}`]);
    if (!F.rango && (F.desde || F.hasta)) puestos.push(['fechas', F.desde === F.hasta ? corta(F.desde) : `${F.desde ? 'desde ' + corta(F.desde) : ''} ${F.hasta ? 'hasta ' + corta(F.hasta) : ''}`.trim()]);
    if (F.min !== '' || F.max !== '') puestos.push(['cantidad', `Cantidad ${F.min !== '' ? 'desde ' + F.min : ''} ${F.max !== '' ? 'hasta ' + F.max : ''}`.replace(/\s+/g, ' ').trim()]);
    $('mo-puestos').innerHTML = puestos.map(([k, n]) => `<button type="button" class="mo-puesto" data-quitar="${esc(k)}" aria-label="Sacar el filtro ${esc(n)}">${esc(n)}<span aria-hidden="true">×</span></button>`).join('') + (puestos.length || F.texto ? '<button type="button" class="enlace" data-quitar="todo">Limpiar todo</button>' : '');
    const n = puestos.length, g = $('mo-filtros').querySelector('b'); g.textContent = n || ''; g.hidden = !n;
  }
  /** Se movió algo de la búsqueda: se vuelve a la primera página. */
  const cambio = cosa => { Object.assign(F, cosa); hasta = POR_VEZ; pintarFiltros(); pintarMovimientos(); };
  let turno = 0;
  async function pintarMovimientos() {
    const t = ++turno, f = pedido(), { data, error } = await sb.rpc('movimientos_buscar', { f, cuantos: hasta });
    if (t !== turno) return;  // ya se escribió otra cosa
    marca = plano(f.texto).split(/[\s,;]+/).filter(w => w.length > 1);
    $('st-borrados').textContent = borrados ? 'Volver a los movimientos' : 'Ver borrados';
    $('mo-exportar').hidden = !yo.admin || borrados || !data?.total; $('mo-limpiar').hidden = !yo.admin || !data?.total;
    $('mo-limpiar').textContent = borrados ? 'Vaciar Borrados' : F.texto || $('mo-puestos').children.length || f.desde ? 'Borrar estos' : 'Borrar todos';
    if (error) { $('mo-cuenta').textContent = ''; $('st-mas').hidden = true; $('st-movs').innerHTML = `<p class="empty">${esc(fallo(error))}</p>`; return; }
    const { total, entro, salio, conteos, personas, productos } = data, uno = (n, a, b) => `<b>${miles(n)}</b> ${n === 1 ? a : b}`;
    $('mo-cuenta').innerHTML = !total ? '' : [uno(total, borrados ? 'borrado o restablecido' : 'movimiento', borrados ? 'borrados o restablecidos' : 'movimientos'), salio && uno(salio, 'salió', 'salieron'), entro && uno(entro, 'entró', 'entraron'), conteos && uno(conteos, 'conteo', 'conteos'), productos > 1 && uno(productos, 'producto', 'productos')].filter(Boolean).map(x => `<span>${x}</span>`).join('')
      + (yo.admin && personas.length > 1 ? `<span class="mo-gente">${personas.slice(0, 6).map(p => `<button type="button" data-ir-a="persona:${esc(p.id)}">${esc(p.nombre)} <b>${miles(p.n)}</b></button>`).join('')}</span>` : '');
    const hoy = dia8(new Date()), ayer = dia8(haceDias(1)), dias = [];
    for (const m of data.filas) { const d = dia8(new Date(m.created_at)); if (F.orden === 'cantidad') { if (!dias.length) dias.push(['', []]); } else if (dias.at(-1)?.[0] !== d) dias.push([d, []]); dias.at(-1)[1].push(m); }
    $('st-movs').innerHTML = dias.map(([d, l]) => `<section>${d ? `<h4>${d === hoy ? 'Hoy' : d === ayer ? 'Ayer' : esc(new Date(d + 'T12:00').toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long', ...(d.slice(0, 4) === hoy.slice(0, 4) ? {} : { year: 'numeric' }) }))}</h4>` : ''}<ul class="us-historial">${l.map(m => borrados ? borrado(m, m.de) : renglon(m, !!d)).join('')}</ul></section>`).join('')
      || `<p class="empty">${borrados && !F.texto ? 'No hay movimientos borrados.' : F.texto || $('mo-puestos').children.length || F.desde ? 'No hay ningún movimiento con eso. Probá con menos palabras o sacá un filtro.' : 'Todavía no hay movimientos.'}</p>`;
    $('st-mas').hidden = total <= data.filas.length;
  }
  /** Lo que se está viendo, en una planilla. Lo que empieza con =, +, - o @ va con un apóstrofo: así Excel no lo toma como una fórmula. */
  async function exportar(b) {
    b.disabled = true; const { data, error } = await sb.rpc('movimientos_buscar', { f: pedido(), cuantos: 5000 }); b.disabled = false;
    if (error) return toast(fallo(error), true);
    const celda = v => { let s = String(v ?? ''); if (/^[=+\-@\t\r]/.test(s) && !/^-?\d+$/.test(s)) s = "'" + s; return /[";\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; }, QUE = Object.fromEntries(ACCIONES);
    const filas_ = data.filas.map(m => { const d = new Date(m.created_at), c = m.diferencia ?? m.cantidad; return [m.id, d.toLocaleDateString('es-AR'), d.toLocaleTimeString('es-AR', { hour12: false }), m.quien_nombre, QUE[m.tipo] || m.tipo, c, m.unidad, m.producto, NOMBRES[m.motivo] || m.motivo, m.nota, m.venta?.id, m.venta?.cliente, m.venta && CANAL[m.venta.canal], m.antes, m.despues]; });
    const csv = '\ufeff' + [['N.º', 'Fecha', 'Hora', 'Quién', 'Qué hizo', 'Cantidad', 'Unidad', 'Producto', 'Por qué', 'Nota', 'Venta', 'Cliente', 'De dónde', 'Había', 'Quedó'], ...filas_].map(r => r.map(celda).join(';')).join('\r\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' })); a.download = `movimientos-${dia8(new Date())}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    if (data.total > data.filas.length) toast(`Van los primeros ${miles(data.filas.length)} de ${miles(data.total)}. Achicá las fechas para tener todos.`, true);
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
    if (visto?.total && visto.huella !== d.huella_vista) return mal(`Los movimientos hasta el N.º ${visto.total} no son los mismos que en tu última revisión. Si borraste registros desde otro equipo, es por eso.`);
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
  function verDia(d) { F = { ...vacio(), desde: d, hasta: d }; $('mo-texto').value = ''; hasta = POR_VEZ; ver('movimientos'); }
  function ver(v) {
    vista = v; borrados = false;
    document.querySelectorAll('#st-vistas button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
    ['productos', 'movimientos', 'baches'].forEach(k => { $('st-' + k).hidden = k !== v; });
    if (v === 'movimientos') { pintarFiltros(); pintarMovimientos(); }
    if (v === 'baches') pintarBaches();
  }
  async function abrir() {
    $('st-vistas').hidden = !mueve();
    document.querySelectorAll('#tab-stock [data-admin]').forEach(x => { x.hidden = !yo.admin; });
    $('st-intro').textContent = !mueve() ? 'Tocá un producto y poné cuántos hay.' : cuenta() ? 'Tocá un producto para sumar, restar o contar.' : 'Tocá un producto para sumar o restar.';
    if (yo.admin) gente = await Usuarios.cargarGente();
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
    $('st-vistas').addEventListener('click', e => { const b = e.target.closest('[data-v]'); if (b) ver(b.dataset.v); });
    let espera = 0; $('mo-texto').addEventListener('input', e => { clearTimeout(espera); espera = setTimeout(() => cambio({ texto: e.target.value.trim() }), 250); });
    $('mo-filtros').addEventListener('click', e => { const p = $('mo-panel'); p.hidden = !p.hidden; e.currentTarget.setAttribute('aria-expanded', String(!p.hidden)); });
    $('mo-rangos').addEventListener('click', e => { const b = e.target.closest('[data-rango]'); if (!b) return; const k = b.dataset.rango; if (k === 'otro') { $('mo-panel').hidden = false; $('mo-filtros').setAttribute('aria-expanded', 'true'); return $('mo-desde').focus(); } const [desde, hasta_] = k ? RANGOS[k][1]().map(dia8) : ['', '']; const { texto } = leer(F.texto); $('mo-texto').value = texto; cambio({ texto, rango: k, desde, hasta: hasta_ }); });
    $('mo-panel').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const { k, v, orden } = b.dataset; if (orden !== undefined) return cambio({ orden }); cambio({ [k]: F[k].includes(v) ? F[k].filter(x => x !== v) : [...F[k], v] }); $('mo-panel').querySelector(`[data-k="${k}"][data-v="${CSS.escape(v)}"]`)?.focus(); });
    $('mo-panel').addEventListener('change', e => { const n = e.target.value.replace(/\D/g, ''); ({ 'mo-desde': () => cambio({ rango: '', desde: e.target.value }), 'mo-hasta': () => cambio({ rango: '', hasta: e.target.value }), 'mo-min': () => cambio({ min: n }), 'mo-max': () => cambio({ max: n }) })[e.target.id]?.(); });
    $('mo-panel').addEventListener('submit', e => e.preventDefault());
    $('mo-puestos').addEventListener('click', e => { const b = e.target.closest('[data-quitar]'); if (!b) return; const [k, ...r] = b.dataset.quitar.split(':'), v = r.join(':'); if (k === 'todo') { $('mo-texto').value = ''; return cambio(vacio()); } cambio(k === 'fechas' ? { desde: '', hasta: '', rango: '' } : k === 'cantidad' ? { min: '', max: '' } : v ? { [k]: F[k].filter(x => x !== v) } : { [k]: null }); });
    $('st-movimientos').addEventListener('click', e => { const b = e.target.closest('[data-ir-a]'); if (!b) return; const [k, id] = b.dataset.irA.split(':'); cambio(k === 'persona' ? { quienes: [id] } : { [k]: Number(id) }); $('mo-puestos').scrollIntoView({ block: 'nearest' }); });
    $('mo-exportar').addEventListener('click', e => exportar(e.currentTarget));
    $('mo-limpiar').addEventListener('click', e => limpiarEstos(e.currentTarget));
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
    d.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('input') && $('st-dale') && !$('st-dale').disabled) { e.preventDefault(); $('st-dale').click(); } });
    d.addEventListener('change', e => { if (e.target.id === 'st-foto' && e.target.files[0]) sacada(e.target.files[0]); });
    d.addEventListener('close', () => { if (d.open) return; if (h?.fotoUrl) URL.revokeObjectURL(h.fotoUrl); h = null; });  // si ya se abrió otra, esa no se toca
    d.addEventListener('click', e => {
      if (e.target === d) return cerrarHoja();  // tocó afuera
      const b = e.target.closest('button'); if (!b || !h) return;
      const x = b.dataset;
      if (x.parte) return abrirHoja(Number(x.parte));
      if (x.k) return tecla(x.k);
      if (x.venta !== undefined) { if (h.dudoso && String(h.venta || 0) !== x.venta) return; return conVenta(Number(x.venta)); }
      if (x.modo) { if (h.dudoso) return; h.modo = x.modo; h.motivo = MOTIVOS[x.modo]?.[0][0] || ''; h.n = ''; pintarHoja(); $('st-n').focus(); return; }
      if (x.motivo) { if (h.dudoso) return; h.motivo = x.motivo; pintarHoja(); if (OBLIGA.includes(x.motivo)) $('st-nota').focus(); return; }
      if (x.unidad) { d.querySelectorAll('[data-unidad]').forEach(o => o.setAttribute('aria-pressed', String(o === b))); $('st-cambia').hidden = x.unidad === fila(h.p.id).unidad || !fila(h.p.id).contado; return; }
      const id = h.p.id;
      ({ cerrar: cerrarHoja, dale, camara: () => $('st-foto').click(), otra: () => { abrirHoja(id); h.modo = 'conteo'; pintarHoja(); $('st-n').focus(); }, deshacer: () => deshacer(b), ajustes: pintarAjustes, volver: () => { if (h.dudoso) return; h.venta = undefined; h.ml = ''; h.falta = null; pintarHoja(); }, esMl: () => { if (!h.dudoso) pintarMl(); }, dalMl: darMl, falta: () => { if (!h.dudoso) pintarFalta(); }, dalFalta: darFalta, lista: () => { if (h.dudoso) return; h.venta = undefined; h.falta = null; elegirVenta(); },
        buscar: async () => { const era = h; b.disabled = true; b.textContent = 'Buscando…'; await Ventas.traer(true); if (h === era) { h.venta = undefined; elegirVenta(); } },
        nueva: () => { const era = h; Ventas.anotar({ escaneando: true, items: [{ id, nombre: h.p.name, img: h.p.img, cantidad: Number(h.n) }] }, n => { if (h === era) conVenta(n); }); }, guardar: () => guardarAjustes(b),
        etiqueta: () => { cerrarHoja(); pestana('etiquetas').click(); Etiquetas.abrir(id); },
        movimientos: () => { cerrarHoja(); F = { ...vacio(), producto: id }; $('mo-texto').value = ''; hasta = POR_VEZ; ver('movimientos'); } })[x.h]?.();
    });
  });
  return { abrir, cerrarHoja, escaneado, verDia };
})();
