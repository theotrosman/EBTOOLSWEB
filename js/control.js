/* ===== EBTOOLS — CONTROL =====
   Solo para quien administra. Resúmenes: uno por día, se arman solos en la base (resumen_armar en db/schema.sql) y dicen qué no cuadra.
   Conteo sorpresa: cada tantos días propone qué contar y quién; a esa persona le aparece en Stock. */
const Control = (() => {
  const $ = id => document.getElementById(id), miles = n => Number(n).toLocaleString('es-AR');
  const cosas = (n, u) => `${miles(n)} ${u === 'caja' ? (Math.abs(n) === 1 ? 'caja' : 'cajas') : Math.abs(n) === 1 ? 'unidad' : 'unidades'}`;
  const NOMBRE = { compra: 'llegó mercadería', devolucion: 'devolución', venta: 'venta', rotura: 'rotura', muestra: 'muestra', interno: 'uso interno' };
  const D = { mal: '<path d="M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.700 3h17a2 2 0 0 0 1.700-3L13.700 3.900a2 2 0 0 0-3.400 0z"/>', bien: '<path d="m5 12 5 5L20 7"/>', reloj: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', cuenta: '<path d="M9 4H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-3M9 3h6v4H9zM8.500 14l2.500 2.500 4.500-5"/>' };
  const dibujo = k => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${D[k]}</svg>`;
  const fallo = e => /42883|42P01|42703|PGRST20[25]/.test(e.code || '') ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : e.code ? e.message : 'No hay internet. Probá de nuevo.';
  const vacio = t => `<div class="caja us-vacio"><p>${esc(t)}</p></div>`;
  // los días vienen como 2026-01-12: se leen al mediodía para que el huso no los corra
  const fecha = d => new Date(d + 'T12:00:00'), escrito = (d, op) => { const t = fecha(d).toLocaleDateString('es-AR', op); return t[0].toUpperCase() + t.slice(1); };
  const largo = d => escrito(d, { weekday: 'long', day: 'numeric', month: 'long' });
  const entre = (a, b) => Math.round((fecha(b) - fecha(a)) / 864e5);
  let res = null, solo = false, sor = null, idea = null, semilla = 0, quien = '', fuera = new Set();

  // ---------- resúmenes ----------
  const rojos = r => r.raro.filter(x => x.nivel === 'rojo'), nada = r => !r.datos.entro.length && !r.datos.salio.length && !r.datos.conteos.hechos && !r.raro.length;
  function razones(l, clase, titulo) {
    return l.length ? `<div class="re-raro ${clase}"><h4>${clase === 'mal' ? dibujo('mal') : ''}${titulo}</h4><ul>${l.map(x => `<li><b>${esc(x.que)}</b><p>${esc(x.detalle)}</p>${x.tipo === 'confirmar' && puede('ventas') ? '<button type="button" class="enlace" data-ventas-ir>Verla en Ventas</button>' : ''}</li>`).join('')}</ul></div>` : '';
  }
  const renglones = l => `<ul class="re-lista">${l.map(x => `<li><strong>${esc(cosas(x.cantidad, x.unidad))}</strong><span>${esc(x.producto)}</span>${x.motivo ? `<em class="${esc(x.motivo)}">${esc(NOMBRE[x.motivo] || x.motivo)}</em>` : ''}</li>`).join('')}</ul>`;
  const suma = l => l.reduce((t, x) => t + x.cantidad, 0);
  function detalle(d) {
    const bloque = (t, html) => html ? `<section><h5>${t}</h5>${html}</section>` : '';
    return `<div class="re-detalle">${bloque('Salió', d.salio.length && renglones(d.salio))}${bloque('Entró', d.entro.length && renglones(d.entro))}${bloque('Quién', d.personas.length && `<ul class="re-gente">${d.personas.map(p => `<li>${Usuarios.cara(p.id, p.nombre)}<b>${esc(p.nombre)}</b><span>${[p.movio && `${p.movio} ${p.movio === 1 ? 'movimiento' : 'movimientos'}`, p.conto && `${p.conto} ${p.conto === 1 ? 'conteo' : 'conteos'}`].filter(Boolean).join(' · ')}</span></li>`).join('')}</ul>`)}${bloque('Queda poco', d.poco.length && renglones(d.poco))}</div>`;
  }
  function dia(r, hoy) {
    const mal = rojos(r), ojo = r.raro.filter(x => x.nivel !== 'rojo'), d = r.datos, nuevo = !hoy && !r.visto_at;
    const sello = mal.length ? `<span class="re-sello mal">${dibujo('mal')}Algo no cuadra</span>` : nada(r) ? '<span class="re-sello">Sin movimiento</span>' : `<span class="re-sello bien">${dibujo('bien')}Todo cuadra</span>`;
    const cifra = (n, t) => `<div><strong>${miles(n)}</strong><span>${t}</span></div>`;
    return `<article class="re-dia${mal.length ? ' mal' : ''}${nada(r) ? ' vacio' : ''}"><header><div><small>${hoy ? 'Hoy, hasta ahora' : nuevo ? 'Nuevo' : ''}</small><h3>${esc(largo(r.dia))}</h3></div>${sello}</header>
      ${razones(mal, 'mal', mal.length === 1 ? 'Esto no cuadra' : `${mal.length} cosas no cuadran`)}${razones(ojo, 'ojo', 'Para tener en cuenta')}
      ${nada(r) ? '' : `<div class="re-cifras">${cifra(suma(d.salio), 'salieron')}${cifra(suma(d.entro), 'entraron')}${cifra(d.conteos.hechos, d.conteos.hechos === 1 ? 'producto contado' : 'productos contados')}${cifra(d.ventas.anotadas, d.ventas.anotadas === 1 ? 'venta anotada' : 'ventas anotadas')}</div>
      <details${hoy ? ' open' : ''}><summary>Ver el detalle</summary>${detalle(d)}<button type="button" class="btn-ghost" data-movs="${esc(r.dia)}">Ver los movimientos de ese día</button></details>`}</article>`;
  }
  function pintarResumenes() {
    const malos = res.dias.filter(r => rojos(r).length), l = solo ? malos : res.dias, c = res.control;
    $('re-filtro').innerHTML = `<button type="button" class="pill${solo ? '' : ' on'}" data-solo="">Todos</button><button type="button" class="pill${malos.length ? ' rojo' : ''}${solo ? ' on' : ''}" data-solo="1">Algo no cuadra <b>${malos.length}</b></button>`;
    $('re-lista').innerHTML = (solo ? '' : dia(res.hoy, true)) + l.map(r => dia(r)).join('') || vacio('No hay ningún día en el que algo no cuadre.');
    $('re-mas').hidden = solo || res.dias.length >= res.hay;
    const f = $('re-horario').elements; f.abre.value = c.abre.slice(0, 5); f.cierra.value = c.cierra.slice(0, 5); f.domingos.checked = c.domingos;
    $('re-hora').textContent = `Fuera de hora: antes de las ${c.abre.slice(0, 5)}, después de las ${c.cierra.slice(0, 5)}${c.domingos ? '' : ' o un domingo'}`;
  }
  let cuantos = 30;
  async function abrirResumenes() {
    const [{ data, error }] = await Promise.all([sb.rpc('resumenes_ver', { cuantos }), Usuarios.cargarGente()]);
    if (error) { $('re-lista').innerHTML = vacio(fallo(error)); return; }
    res = data; pintarResumenes();
    if (data.dias.some(r => !r.visto_at)) { await sb.rpc('resumenes_vistos'); avisar(); }  // ya los vio: se apaga el aviso
  }
  async function guardarHorario(f) {
    const b = f.querySelector('button'), e = f.elements; b.disabled = true;
    const { error } = await sb.rpc('control_guardar', { abre_: e.abre.value, cierra_: e.cierra.value, domingos_: e.domingos.checked, cada_: res.control.cada });
    b.disabled = false;
    if (error) return toast(fallo(error), true);
    toast('Guardado. Vale desde el resumen de hoy'); f.closest('details').open = false; abrirResumenes();
  }

  // ---------- conteo sorpresa ----------
  const img = id => state.products.find(p => p.id === id)?.img, foto = id => `<span class="st-foto">${img(id) ? `<img src="${esc(mini(img(id), 160))}" alt="" loading="lazy">` : ''}</span>`;
  const porque = p => [p.movs ? `se movió ${p.movs} ${p.movs === 1 ? 'vez' : 'veces'}${p.mas ? `, sobre todo ${p.mas}` : ''}` : 'no se movió', p.sin_venta && `${p.sin_venta} sin venta`, p.dias ? `hace ${p.dias} ${p.dias === 1 ? 'día' : 'días'} que no se cuenta` : 'se contó hoy'].filter(Boolean).join(' · ');
  const salioItem = i => !i.listo ? '<span class="tag">Falta contar</span>' : !i.dif ? `<span class="tag so-bien">${dibujo('bien')}Coincide</span>` : `<span class="tag so-mal">${i.dif < 0 ? 'Faltan' : 'Sobran'} ${esc(cosas(Math.abs(i.dif), i.unidad))}</span>`;
  const lista = its => `<ul class="so-items">${its.map(i => `<li>${foto(i.id)}<b>${esc(i.producto)}</b>${salioItem(i)}</li>`).join('')}</ul>`;
  function propuesta() {
    const ps = idea.productos.filter(p => !fuera.has(p.id));
    return `<h3>Qué contar</h3><p class="check-hint">Los elegí por lo que más se movió, lo que salió sin venta y lo que hace mucho que no se cuenta.</p>
      <ul class="so-items">${ps.map(p => `<li>${foto(p.id)}<div><b>${esc(p.producto)}</b><small>${esc(porque(p))}</small></div><button type="button" class="icon-btn danger" data-sacar="${p.id}" aria-label="Sacar ${esc(p.producto)}">×</button></li>`).join('')}</ul>
      <button type="button" class="btn-ghost" data-so="otros">Elegir otros</button>
      <h3>Quién cuenta</h3><div class="so-gente">${idea.personas.map((p, k) => `<button type="button" data-quien="${esc(p.id)}" aria-pressed="${p.id === quien}">${Usuarios.cara(p.id, p.nombre)}<span><b>${esc(p.nombre)}</b><small>${p.movio ? `Movió esto ${p.movio} ${p.movio === 1 ? 'vez' : 'veces'}` : 'No movió nada de esto'}${k === 0 ? ' · conviene' : ''}</small></span></button>`).join('') || '<p class="st-aviso">Nadie tiene el permiso Conteo. Dáselo a alguien en Usuarios.</p>'}</div>
      <p class="st-error" id="so-error" role="alert"></p><button type="button" class="btn-primary has-changes so-dale" data-so="mandar"${ps.length && quien ? '' : ' disabled'}>Mandar a contar ${ps.length} ${ps.length === 1 ? 'producto' : 'productos'}</button>
      <p class="check-hint">Le aparece en Stock, sin decirle cuánto tendría que haber.</p>`;
  }
  function pintarSorpresa() {
    const abierta = sor.rondas.find(r => !r.cerrado), faltan = sor.toca ? entre(sor.hoy, sor.toca) : null, van = sor.cada - Math.max(0, faltan ?? sor.cada);
    let h;
    if (abierta) {
      const listos = abierta.items.filter(i => i.listo).length;
      h = `<div class="so-caja"><header><span class="so-dibujo">${dibujo('reloj')}</span><div><h3>${esc(abierta.persona)} está contando</h3><p>${listos} de ${abierta.items.length}. Lo mandaste ${esc(relativeTime(abierta.creado))}.</p></div></header><div class="so-barra" role="progressbar" aria-valuemin="0" aria-valuemax="${abierta.items.length}" aria-valuenow="${listos}" aria-label="Contados"><i style="width:${listos / abierta.items.length * 100}%"></i></div>${lista(abierta.items)}<button type="button" class="enlace" data-so="cancelar">Cancelar este conteo</button></div>`;
    } else if (faltan === null) h = `<div class="so-caja"><header><span class="so-dibujo">${dibujo('cuenta')}</span><div><h3>Primero hay que contar el depósito</h3><p>A los ${sor.cada} días del primer conteo te aviso que toca el sorpresa.</p></div></header></div>`;
    else {
      const toca = faltan <= 0;
      h = `<div class="so-caja${toca ? ' toca' : ''}"><header><span class="so-dibujo">${dibujo(toca ? 'mal' : 'cuenta')}</span><div><h3>${toca ? 'Hoy toca conteo sorpresa' : `El próximo es el ${esc(largo(sor.toca).toLowerCase())}`}</h3><p>${toca ? (faltan < 0 ? `Tocaba hace ${-faltan} ${faltan === -1 ? 'día' : 'días'}.` : 'Que lo haga en un momento cualquiera, sin avisar antes.') : `Faltan ${faltan} ${faltan === 1 ? 'día' : 'días'}. Ese día te aviso al entrar al panel.`}</p></div></header>
        <div class="so-dias" aria-hidden="true">${Array.from({ length: sor.cada }, (_, k) => `<i${k < van ? ' class="si"' : ''}></i>`).join('')}</div>${idea ? propuesta() : `<button type="button" class="${toca ? 'btn-primary has-changes' : 'btn-ghost'}" data-so="armar">${toca ? 'Armar el conteo' : 'Hacer uno ahora'}</button>`}</div>`;
    }
    const antes = sor.rondas.filter(r => r.cerrado);
    $('so-cuerpo').innerHTML = h + (antes.length ? `<h3 class="so-antes">Los anteriores</h3>${antes.map(r => { const mal = r.items.filter(i => i.dif); return `<details class="re-dia so-ronda${mal.length ? ' mal' : ''}"><summary><div><h3>${esc(largo(r.creado.slice(0, 10)))}</h3><small>${esc(r.persona)} contó ${r.items.length}</small></div>${mal.length ? `<span class="re-sello mal">${dibujo('mal')}${mal.length === 1 ? '1 no dio' : `${mal.length} no dieron`}</span>` : `<span class="re-sello bien">${dibujo('bien')}Todo dio bien</span>`}</summary>${lista(r.items)}</details>`; }).join('')}` : '');
    $('so-cada').elements.cada.value = sor.cada;
  }
  async function abrirSorpresa() {
    const [{ data, error }] = await Promise.all([sb.rpc('sorpresa_ver'), Usuarios.cargarGente()]);
    if (error) { $('so-cuerpo').innerHTML = vacio(fallo(error)); return; }
    sor = data; if (sor.rondas.some(r => !r.cerrado)) idea = null; pintarSorpresa();
    await sb.rpc('sorpresa_vista'); avisar();
  }
  async function armar(b) {
    b.disabled = true;
    const { data, error } = await sb.rpc('sorpresa_proponer', { semilla });
    b.disabled = false;
    if (error) return toast(fallo(error), true);
    if (!data.productos.length) return toast('Todavía no hay productos contados.', true);
    idea = data; fuera = new Set(); quien = data.personas[0]?.id || ''; pintarSorpresa();
  }
  async function mandar(b) {
    b.disabled = true;
    const { error } = await sb.rpc('sorpresa_mandar', { productos: idea.productos.filter(p => !fuera.has(p.id)).map(p => p.id), persona: quien });
    if (error) { b.disabled = false; $('so-error').textContent = fallo(error); return; }
    toast(`Listo: le aparece a ${idea.personas.find(p => p.id === quien).nombre} en Stock`); idea = null; abrirSorpresa();
  }
  async function guardarCada(f) {
    const { data: r, error: e } = await sb.rpc('resumenes_ver', { cuantos: 1 }), c = r?.control;
    const { error } = e ? { error: e } : await sb.rpc('control_guardar', { abre_: c.abre, cierra_: c.cierra, domingos_: c.domingos, cada_: Number(f.elements.cada.value) || 0 });
    if (error) return toast(fallo(error), true);
    toast('Guardado'); abrirSorpresa();
  }

  // ---------- avisos ----------
  /** Al entrar al panel y cada cinco minutos: qué hay para mirar. Queda en el menú y, si es importante, en una franja arriba de todo. */
  let reloj = 0, tapado = '';
  async function avisar() {
    if (!yo.admin) return;
    const { data: a, error } = await sb.rpc('control_avisos'); if (error) return;
    const globo = (k, n) => document.querySelectorAll(`[data-globo=${k}]`).forEach(x => { x.textContent = n || ''; x.hidden = !n; });
    globo('resumenes', a.rojos); globo('sorpresa', a.toca || a.terminado ? 1 : 0);
    const que = a.rojos ? ['resumenes', a.rojos === 1 ? `Algo no cuadra: ${a.que}` : `Algo no cuadra en ${a.rojos} días. Lo último: ${a.que}`] : a.toca ? ['sorpresa', 'Hoy toca conteo sorpresa'] : a.terminado ? ['sorpresa', `${a.terminado} terminó el conteo sorpresa`] : null;
    const f = $('franja'); f.hidden = !que || tapado === que[1] || tabActiva() === que[0]; if (f.hidden) return;
    f.className = 'franja' + (que[0] === 'resumenes' ? ' mal' : ''); f.dataset.ir = que[0]; f.dataset.que = que[1];
    f.innerHTML = `${dibujo(que[0] === 'resumenes' ? 'mal' : 'cuenta')}<p>${esc(que[1])}</p><button type="button" class="btn-ghost" data-f="ver">Ver</button><button type="button" class="modal-x" data-f="tapar" aria-label="Cerrar el aviso">×</button>`;
  }
  function vigilar() { if (!yo.admin) return; avisar(); clearInterval(reloj); reloj = setInterval(() => { if (!document.hidden) avisar(); }, 300000); }

  document.addEventListener('DOMContentLoaded', () => {
    $('franja').addEventListener('click', e => { const b = e.target.closest('[data-f]'); if (!b) return; const f = $('franja'); if (b.dataset.f === 'tapar') tapado = f.dataset.que; else pestana(f.dataset.ir)?.click(); f.hidden = true; });
    $('re-filtro').addEventListener('click', e => { const b = e.target.closest('[data-solo]'); if (b && res) { solo = !!b.dataset.solo; pintarResumenes(); } });
    $('re-lista').addEventListener('click', e => { if (e.target.closest('[data-ventas-ir]')) return pestana('ventas')?.click(); const b = e.target.closest('[data-movs]'); if (b) { pestana('stock').click(); Stock.verDia(b.dataset.movs); } });
    $('re-mas').addEventListener('click', () => { cuantos += 30; abrirResumenes(); });
    $('re-horario').addEventListener('submit', e => { e.preventDefault(); guardarHorario(e.target); });
    $('so-cada').addEventListener('submit', e => { e.preventDefault(); guardarCada(e.target); });
    $('so-cuerpo').addEventListener('click', async e => {
      const b = e.target.closest('button'); if (!b) return; const x = b.dataset;
      if (x.sacar) { fuera.add(Number(x.sacar)); return pintarSorpresa(); }
      if (x.quien) { quien = x.quien; return pintarSorpresa(); }
      if (x.so === 'armar') return armar(b);
      if (x.so === 'otros') { semilla++; return armar(b); }
      if (x.so === 'mandar') return mandar(b);
      if (x.so === 'cancelar' && confirm('¿Cancelar este conteo? Lo que ya contó queda anotado igual.')) { const { error } = await sb.rpc('sorpresa_cancelar'); if (error) return toast(fallo(error), true); abrirSorpresa(); }
    });
  });
  return { abrirResumenes, abrirSorpresa, vigilar };
})();
