/* ===== EBTOOLS — INFORMES DE VENTAS =====
   Una planilla con las ventas de un día, una semana, un mes, un año o los días que se elijan. Se arma acá, con lo que hay en la base: no queda copia en
   ningún lado. Las de Mercado Libre están desde que se conectó la cuenta: las de antes no entraron nunca, y el informe lo dice con fecha y hora. */
const Informes = (() => {
  const TIPOS = [['dia', 'Día'], ['semana', 'Semana'], ['mes', 'Mes'], ['anio', 'Año']], CANAL = { mercadolibre: 'Mercado Libre', full: 'Mercado Libre Full', directo: 'Directa', qr: 'Pedido por QR' }, ESTADO = { pendiente: 'Por despachar', despachada: 'Despachada', cancelada: 'Cancelada' };
  let v = null, turno = 0;  // v: { tipo, desde, hasta }. Como en fechas.js, `hasta` es la medianoche siguiente al último día
  const miles = n => Number(n).toLocaleString('es-AR'), hora = d => d.toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit', hour12: false }), corta = d => d.toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric' });

  /** El día, la semana (de lunes a domingo), el mes o el año en el que cae `t`; y con `n`, el siguiente (1) o el anterior (-1). */
  function periodo(tipo, t, n = 0) {
    const d = new Date(t), a = d.getFullYear(), m = d.getMonth(), entre = (x, y) => ({ tipo, desde: x.getTime(), hasta: y.getTime() });
    if (tipo === 'anio') return entre(new Date(a + n, 0, 1), new Date(a + n + 1, 0, 1));
    if (tipo === 'mes') return entre(new Date(a, m + n, 1), new Date(a, m + n + 1, 1));
    const largo = tipo === 'semana' ? 7 : 1, dia = d.getDate() - (tipo === 'semana' ? (d.getDay() + 6) % 7 : 0) + n * largo;
    return entre(new Date(a, m, dia), new Date(a, m, dia + largo));
  }
  function nombre({ tipo, desde, hasta }) {
    if (tipo === 'anio') return 'Año ' + new Date(desde).getFullYear();
    return tipo === 'mes' ? `${Fechas.mayuscula(Fechas.escribir(desde, { month: 'long' }))} de ${new Date(desde).getFullYear()}` : Fechas.nombre(desde, hasta);
  }
  /** Desde cuándo hay ventas de Mercado Libre, con la hora: lo anota el servidor en el momento en que se conecta la cuenta. */
  function desdeMl() {
    const c = Ventas.cuenta(); if (!c?.desde) return '';
    const d = new Date(c.desde);
    return `Las ventas de Mercado Libre están desde el ${corta(d)} a las ${hora(d)}, cuando se conectó la cuenta ${c.cuenta}. Las anteriores no entran.`;
  }

  // ---------- la planilla ----------
  const COLUMNAS = 'id,created_at,canal,cliente,contacto,direccion,referencia,nota,estado,despachada_at,quien_nombre,confirmacion,venta_items(producto,cantidad,de),ml_lineas(cantidad,cancelada,precio,de_full,ml_publicaciones(titulo,product_id,unidades,ademas,ignorar))';
  async function traer({ desde, hasta }) {
    const l = [];
    for (;;) {
      const { data, error } = await sb.from('ventas').select(COLUMNAS).gte('created_at', new Date(desde).toISOString()).lt('created_at', new Date(hasta).toISOString()).order('id').range(l.length, l.length + 999);
      if (error) throw error;
      l.push(...data);
      if (data.length < 1000) return l;
    }
  }
  const cab = l => l.map(x => ({ v: x, como: 'cabeza' })), lineas = x => (x.ml_lineas || []).filter(l => !l.cancelada);
  /** Full es lo que despacha Mercado Libre desde su depósito. Un carrito con algo de cada uno cuenta como nuestro. */
  const deDonde = x => x.ml_lineas?.length && x.ml_lineas.every(l => l.de_full) ? 'full' : x.canal;
  const nuestro = id => state.products.find(p => p.id === id);
  /** Lo que lleva cada una que se vende de una publicación. Si dice un kit nuestro, las partes del kit (como partes_de, en db/schema.sql). */
  const trae = p => !p?.product_id ? [] : [{ producto: p.product_id, unidades: p.unidades || 1 }, ...(p.ademas || [])].flatMap(x => { const l = nuestro(x.producto)?.lleva || []; return l.length && !l.some(y => y.producto === x.producto) ? l.map(y => ({ producto: y.producto, unidades: y.unidades * x.unidades })) : [x]; });
  /** Lo que se vendió: [[producto, cuántos, con qué nombre]]. Lo que sale de nuestro depósito está en la venta. Lo de Full, y lo que no lleva stock, en la publicación. */
  function cosas(x) {
    const ml = lineas(x), titulo = l => l.ml_publicaciones?.titulo || 'Una publicación de Mercado Libre', titulos = [...new Set(ml.filter(l => !l.de_full).map(titulo))].join(' + ');
    return [...x.venta_items.map(i => [i.producto, i.cantidad, i.de || titulos]),
      ...ml.filter(l => l.de_full || !l.ml_publicaciones?.product_id).flatMap(l => { const c = l.de_full ? trae(l.ml_publicaciones) : []; return c.length ? c.map(y => [nuestro(y.producto)?.name || titulo(l), y.unidades * l.cantidad, titulo(l)]) : [[titulo(l), l.cantidad, titulo(l)]]; })];
  }
  const unidades = x => cosas(x).reduce((t, [, n]) => t + n, 0), plata = x => lineas(x).reduce((t, l) => t + (Number(l.precio) || 0) * l.cantidad, 0), suma = (l, f) => l.reduce((t, x) => t + f(x), 0);
  function hojas(todas, p) {
    const van = todas.filter(x => x.estado !== 'cancelada'), de = (l, c) => l.filter(x => deDonde(x) === c), full = todas.some(x => deDonde(x) === 'full'), canales = Object.keys(CANAL).filter(c => c !== 'full' || full), nombres = canales.map(c => CANAL[c]), ancho = canales.map(c => c === 'full' ? 19 : 15);
    const fila = (t, l, total) => { const ok = l.filter(x => x.estado !== 'cancelada'), n = x => total ? { v: x, como: 'negrita' } : x; return [n(t), n(ok.length), n(suma(ok, unidades)), n(ok.filter(x => x.estado === 'pendiente').length), n(l.length - ok.length), { v: suma(ok, plata) || null, como: total ? 'total' : 'plata' }]; };
    /** Suma lo que tiene la misma clave: [[clave, venta, cuántas, pesos]] -> [[clave, { ventas, n, pesos, c: { canal: cuántas } }]] */
    const juntar = (l, orden) => { const m = new Map(); for (const [k, x, n, pesos = 0] of l) { const f = m.get(k) || { ventas: new Set(), n: 0, pesos: 0, c: {} }; f.ventas.add(x.id); f.n += n; f.pesos += pesos; const c = deDonde(x); f.c[c] = (f.c[c] || 0) + n; m.set(k, f); } return [...m].sort(orden); };
    const masVendido = (a, b) => b[1].n - a[1].n || String(a[0]).localeCompare(b[0]), porCanal = f => canales.map(c => f.c[c] || null);
    const productos = juntar(van.flatMap(x => cosas(x).map(([q, n]) => [q, x, n])), masVendido), dias = juntar(van.map(x => [Fechas.dia(x.created_at), x, unidades(x), plata(x)]), (a, b) => a[0] - b[0]);
    const publicaciones = juntar(van.flatMap(x => lineas(x).map(l => [l.ml_publicaciones?.titulo || '', x, l.cantidad, (Number(l.precio) || 0) * l.cantidad])), masVendido);
    return [
      { nombre: 'Resumen', anchos: [24, 11, 11, 15, 12, 20], filas: [[{ v: 'Ventas: ' + nombre(p), como: 'titulo' }], [{ v: `Del ${corta(new Date(p.desde))} al ${corta(new Date(p.hasta - 1))}. Hecho el ${corta(new Date())} a las ${hora(new Date())}.`, como: 'gris' }], [{ v: desdeMl(), como: 'gris' }], [],
        cab(['De dónde', 'Ventas', 'Unidades', 'Por despachar', 'Canceladas', 'Vendido']), ...canales.map(c => fila(CANAL[c], de(todas, c))), fila('Total', todas, true),
        ...(full ? [[], [{ v: 'Full es lo que despacha Mercado Libre desde su depósito: se vendió, pero no resta de nuestro stock.', como: 'gris' }]] : []),
        ...(van.some(plata) ? [[], [{ v: 'Lo vendido en pesos es solo de Mercado Libre, sin descontar comisiones ni envíos: en las ventas anotadas no se carga el precio.', como: 'gris' }]] : [])] },
      { nombre: 'Productos', anchos: [58, 11, ...ancho, 11], fija: 1, filas: [cab(['Producto', 'Unidades', ...nombres, 'Ventas']), ...productos.map(([k, f]) => [k, f.n, ...porCanal(f), f.ventas.size])] },
      ...(dias.length > 1 ? [{ nombre: 'Día por día', anchos: [13, 11, 11, ...ancho, 16], fija: 1, filas: [cab(['Fecha', 'Ventas', 'Unidades', ...nombres, 'Mercado Libre $']), ...dias.map(([k, f]) => [new Date(k), f.ventas.size, f.n, ...porCanal(f), { v: f.pesos || null, como: 'plata' }])] }] : []),
      ...(publicaciones.length ? [{ nombre: 'Publicaciones', anchos: [70, 11, 11, 16], fija: 1, filas: [cab(['Publicación de Mercado Libre', 'Vendidas', 'Ventas', 'Vendido']), ...publicaciones.map(([k, f]) => [k, f.n, f.ventas.size, { v: f.pesos || null, como: 'plata' }])] }] : []),
      { nombre: 'Venta por venta', anchos: [8, 12, 8, 19, 26, 52, 10, 52, 15, 12, 14, 22, 18, 26, 26, 18], fija: 1, filas: [cab(['N.º', 'Fecha', 'Hora', 'De dónde', 'Cliente', 'Producto', 'Cantidad', 'Vendido como', 'Estado', 'Salió', 'Vendido', 'Número o referencia', 'Contacto', 'Dirección', 'Nota', 'La anotó']),
        ...todas.flatMap(x => { const c = cosas(x), f = new Date(x.created_at); return (c.length ? c : [['', null]]).map(([q, n, como], i) => [x.id, f, { v: f, como: 'hora' }, CANAL[deDonde(x)], x.cliente, q, n, como, ESTADO[x.estado] + ({ pendiente: ', sin confirmar', rechazada: ', no la reconocen' }[x.confirmacion] || ''), x.despachada_at && new Date(x.despachada_at), { v: (!i && x.estado !== 'cancelada' && plata(x)) || null, como: 'plata' }, x.referencia, x.contacto, x.direccion, x.nota, x.quien_nombre]); })] },
    ];
  }

  // ---------- la pantalla ----------
  const flecha = d => `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
  function pintar() {
    const futuro = v.hasta > Date.now();
    $('in-tipos').innerHTML = TIPOS.map(([k, t]) => `<button type="button" data-tipo="${k}" aria-pressed="${v.tipo === k}">${t}</button>`).join('');
    $('in-cual').innerHTML = `<button type="button" class="icon-btn" data-mover="-1" aria-label="Anterior"${v.tipo === 'varios' ? ' disabled' : ''}>${flecha('M15 18l-6-6 6-6')}</button><button type="button" id="in-fecha" aria-haspopup="dialog"><b>${esc(nombre(v))}</b><small>Tocá para elegir otra fecha</small></button><button type="button" class="icon-btn" data-mover="1" aria-label="Siguiente"${futuro || v.tipo === 'varios' ? ' disabled' : ''}>${flecha('M9 18l6-6-6-6')}</button>`;
    contar();
  }
  async function contar() {
    const t = ++turno, b = $('in-bajar'); b.disabled = true; $('in-cuantas').textContent = 'Contando…';
    const { count, error } = await sb.from('ventas').select('id', { count: 'exact', head: true }).gte('created_at', new Date(v.desde).toISOString()).lt('created_at', new Date(v.hasta).toISOString());
    if (t !== turno) return;
    $('in-cuantas').innerHTML = error ? 'No hay internet. Probá de nuevo.' : !count ? 'No hay ventas en esa fecha.' : `<b>${miles(count)}</b> ${count === 1 ? 'venta' : 'ventas'}`;
    b.disabled = !count;
  }
  async function bajar() {
    const b = $('in-bajar'), p = v; b.disabled = true; b.textContent = 'Armando la planilla…';
    try {
      const d = new Date(p.desde), iso = t => { const x = new Date(t); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; };
      Planilla.bajar('ventas-' + ({ anio: d.getFullYear(), mes: iso(d).slice(0, 7), dia: iso(d) }[p.tipo] || `${iso(d)}-al-${iso(p.hasta - 1)}`), hojas(await traer(p), p));
    } catch (e) { toast(/42703|PGRST20/.test(e.code || '') ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : e.code ? e.message : 'No hay internet. Probá de nuevo.', true); }
    b.disabled = false; b.textContent = 'Descargar Excel';
  }
  async function abrir() {
    v ||= periodo('mes', Date.now());
    const d = $('in-hoja');
    d.innerHTML = `<div class="ve-tit"><h3 id="in-t">Informe de ventas</h3><button type="button" class="modal-x" data-cerrar aria-label="Cerrar">×</button></div>
      <div class="st-modos" id="in-tipos" role="group" aria-label="De cuánto tiempo"></div><div class="in-cual" id="in-cual"></div><p class="in-cuantas" id="in-cuantas" aria-live="polite"></p>
      <button type="button" class="btn-primary has-changes" id="in-bajar">Descargar Excel</button><p class="check-hint">Trae un resumen, lo que se vendió de cada producto, cada día y cada venta con su detalle.</p><p class="in-desde" id="in-desde" hidden></p>`;
    pintar(); d.showModal();
    if (!Ventas.cuenta()) await Ventas.traer();
    const t = $('in-desde'); if (t) { t.textContent = desdeMl(); t.hidden = !t.textContent; }
  }
  document.addEventListener('DOMContentLoaded', () => {
    $('ve-informe').addEventListener('click', abrir);
    const d = $('in-hoja');
    d.addEventListener('click', async e => {
      const b = e.target.closest('button'); if (e.target === d) return d.close(); if (!b) return;
      if ('cerrar' in b.dataset) return d.close();
      if (b.dataset.tipo) { v = periodo(b.dataset.tipo, Math.min(v.hasta - 1, Date.now())); return pintar(); }
      if (b.dataset.mover) { v = periodo(v.tipo, v.desde, Number(b.dataset.mover)); return pintar(); }
      if (b.id === 'in-bajar') return bajar();
      const r = await Fechas.elegir({ desde: v.desde, hasta: Math.min(v.hasta, Fechas.sumar(Fechas.dia(Date.now()), 1)), varios: v.tipo === 'varios', boton: b });
      if (r) { v = Fechas.cuantos(r.desde, r.hasta) > 1 ? { tipo: 'varios', ...r } : periodo(v.tipo === 'varios' ? 'dia' : v.tipo, r.desde); pintar(); }
    });
  });
  return { abrir };
})();
