/* ===== EBTOOLS — PEDIDOS =====
   Lo que piden los clientes desde el QR (q.html). Llegan solos; atenderlos pasa por pedido_atender (db/schema.sql). */
const Pedidos = (() => {
  const ESTADOS = [['nuevo', 'Nuevos'], ['tomado', 'En curso'], ['cerrado', 'Vendidos'], ['descartado', 'Descartados']];
  let estado = 'nuevo', reloj = 0, lista = [];
  const tel = c => { let n = String(c).replace(/\D/g, '').replace(/^0+/, ''); if (n.length < 8) return ''; if (n.startsWith('549')) return n; if (n.startsWith('54')) return '549' + n.slice(2); n = n.replace(/^(\d{2,4})15(\d{6,8})$/, (t, a, b) => (a + b).length === 10 ? a + b : t); return n.length === 8 ? '54911' + n : n.length === 10 ? '549' + n : n; };
  const cosa = (i, n) => `${n} × ${i.nombre}`;
  async function contar() {
    if (!puede('pedidos')) return;
    const { count, error } = await sb.from('pedidos').select('id', { count: 'exact', head: true }).eq('estado', 'nuevo');
    document.querySelectorAll('[data-pedidos]').forEach(x => { x.textContent = error || !count ? '' : count; x.hidden = error || !count; });
  }
  async function abrir() {
    contar();
    const { data, error } = await sb.from('pedidos').select('id,created_at,items,nombre,contacto,direccion,estado,atendio,atendido_at').eq('estado', estado).order('id', { ascending: false }).limit(100);
    $('pe-estados').innerHTML = ESTADOS.map(([k, t]) => `<button type="button" class="pill${k === estado ? ' on' : ''}" data-e="${k}">${t}</button>`).join('');
    if (error) { $('pe-lista').innerHTML = `<div class="caja us-vacio"><p>${/42P01|PGRST205/.test(error.code) ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : 'No se pudo cargar. Fijate si hay internet y probá de nuevo.'}</p></div>`; return; }
    lista = data;
    $('pe-lista').innerHTML = data.map(p => {
      const n = tel(p.contacto), msj = `¡Hola ${p.nombre.split(' ')[0]}! Soy ${yo.nombre.split(' ')[0]}, de EBTOOLS. Recibimos tu pedido N.º ${p.id}: ${p.items.map(i => cosa(i, i.cantidad)).join(', ')}.`;
      const b = (e, t, c) => `<button type="button" class="${c}" data-id="${p.id}" data-a="${e}">${t}</button>`;
      return `<article class="pe-item"><header><b>${esc(p.nombre)}</b><span>N.º ${esc(p.id)} · ${esc(relativeTime(p.created_at))}</span></header>
        <ul>${p.items.map(i => `<li><strong>${esc(i.cantidad)}</strong> ${esc(i.nombre)}</li>`).join('')}</ul>
        <p>${esc(p.contacto)}${p.direccion ? `<br>${esc(p.direccion)}` : ''}${p.atendio ? `<br><small>${esc({ tomado: 'Lo tomó', cerrado: 'Lo cerró', descartado: 'Lo descartó' }[p.estado] || '')} ${esc(p.atendio)}, ${esc(relativeTime(p.atendido_at))}</small>` : ''}</p>
        <div>${n ? `<a class="btn-primary" href="https://wa.me/${n}?text=${encodeURIComponent(msj)}" target="_blank" rel="noopener">Responder</a>` : ''}${p.estado === 'nuevo' ? b('tomado', 'Lo tomo yo', 'btn-ghost') : ''}${p.estado === 'nuevo' || p.estado === 'tomado' ? (puede('ventas') ? `<button type="button" class="btn-ghost" data-venta="${p.id}">Anotar venta</button>` : b('cerrado', 'Vendido', 'btn-ghost')) + b('descartado', 'Descartar', 'enlace') : b('nuevo', 'Volver a nuevos', 'enlace')}${yo.admin ? `<button type="button" class="enlace" data-limpiar="${p.id}">Borrar para siempre</button>` : ''}</div></article>`;
    }).join('') || `<div class="caja us-vacio"><p>${estado === 'nuevo' ? 'No hay pedidos nuevos. Cuando un cliente escanee el QR y pida, aparece acá.' : 'No hay ninguno.'}</p></div>`;
  }
  async function atender(b) {
    b.disabled = true;
    const { error } = await sb.rpc('pedido_atender', { numero: Number(b.dataset.id), nuevo: b.dataset.a });
    if (error) { b.disabled = false; toast(error.code ? error.message : 'No hay internet. Probá de nuevo.', true); return; }
    toast({ tomado: 'Quedó a tu nombre, en En curso', cerrado: 'Anotado como vendido', descartado: 'Descartado', nuevo: 'Volvió a nuevos' }[b.dataset.a]);
    abrir();
  }
  document.addEventListener('DOMContentLoaded', () => {
    $('pe-estados').addEventListener('click', e => { const b = e.target.closest('[data-e]'); if (b) { estado = b.dataset.e; abrir(); } });
    $('pe-lista').addEventListener('click', e => {
      const b = e.target.closest('button'), p = b?.dataset.venta && lista.find(x => x.id === Number(b.dataset.venta));
      if (p) Ventas.anotar({ canal: 'qr', cliente: p.nombre, contacto: p.contacto, direccion: p.direccion, pedido: p.id, items: p.items.map(i => ({ id: i.id, nombre: i.nombre, img: state.products.find(x => x.id === i.id)?.img, cantidad: i.cantidad })) },
        (n, salio) => { toast(`Quedó como venta N.º ${n}. ${salio ? 'Ya está despachada' : 'Falta que salga'}`); abrir(); });
      else if (b?.dataset.limpiar) Limpiar.abrir({ que: 'pedidos', filas: [lista.find(x => x.id === Number(b.dataset.limpiar))], listo: abrir });
      else if (b?.dataset.a) atender(b);
    });
  });
  /** Al entrar al panel: avisa cuántos nuevos hay y cuántas ventas falta confirmar, y lo mira cada dos minutos mientras la pantalla está a la vista. */
  function vigilar() { const mirar = () => { contar(); Ventas.contar(); }; mirar(); clearInterval(reloj); reloj = setInterval(() => { if (!document.hidden) mirar(); }, 120000); }
  return { abrir, vigilar, tel };
})();
