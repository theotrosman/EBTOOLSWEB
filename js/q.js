/* ===== EBTOOLS — LO QUE SE VE AL ESCANEAR UN QR =====
   /q/57 el producto · /q/57/insumos directo a pedir · /q/clips el cliente elige el suyo · /q todas las guías.
   Los textos y qué insumo lleva cada uno están en js/usos.js; nombres, fotos, videos y medidas salen del catálogo. */
(() => {
  const CFG = window.EBTOOLS_CONFIG, WA = '5491171349389', caja = document.getElementById('q');
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const D = {
    mesa: '<path d="M3 9h18M5 9v11M19 9v11M9 9V5h6v4"/>', cuchilla: '<circle cx="12" cy="12" r="9"/><path d="M12 3c2 4 2 5 0 9 4-2 5-2 9 0-4 2-5 2-9 0 2 4 2 5 0 9-2-4-2-5 0-9-4 2-5 2-9 0 4-2 5-2 9 0-2-4-2-5 0-9z"/>',
    carne: '<path d="M14 4c4 0 7 3 7 6 0 5-5 10-11 10-4 0-7-2-7-5s3-3 5-5 2-6 6-6z"/><circle cx="15" cy="9" r="2"/>', manija: '<circle cx="8" cy="15" r="5"/><path d="M8 15 18 5M16 3l5 5"/>', agua: '<path d="M12 3s7 7.5 7 12a7 7 0 0 1-14 0c0-4.500 7-12 7-12zM9 16a3 3 0 0 0 3 3"/>',
    enchufe: '<path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4"/>', mano: '<path d="M12 3 2 20h20zM12 10v4M12 17h.01"/>', ojo: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    apretar: '<path d="M14.700 6.300a4 4 0 0 0-5.400 5.400l-6 6 3 3 6-6a4 4 0 0 0 5.400-5.400l-2.700 2.700-2.300-.700-.700-2.300z"/>', clip: '<path d="M7 20V9a5 5 0 0 1 10 0v11"/>', bolsa: '<path d="M9 3h6l-1.500 5h-3zM10.500 8C6 10 4 13 4 16a5 5 0 0 0 5 5h6a5 5 0 0 0 5-5c0-3-2-6-6.500-8"/>',
    aire: '<path d="M3 8h11a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h7a2.500 2.500 0 1 1-2.500 2.500"/>', bien: '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>', caja: '<path d="m3 8 9-5 9 5v8l-9 5-9-5zM3 8l9 5 9-5M12 13v8"/>', boquilla: '<path d="M4 6h5l11 4v4L9 18H4zM9 6v12"/>',
    balde: '<path d="M4 8h16l-2 13H6zM4 8a8 5 0 0 1 16 0"/>', hilo: '<path d="M6 3h12M6 21h12M8 3v18M16 3v18M8 8l8 2M8 12l8 2M8 16l8 2"/>', aceite: '<path d="M3 11h9l3 4v5H3zM12 11l7-5 2 2-6 6M6 11V8h4"/>', anteojos: '<circle cx="6.500" cy="14" r="3.500"/><circle cx="17.500" cy="14" r="3.500"/><path d="M10 14a2 2 0 0 1 4 0M3 13 5 6M21 13l-2-7"/>',
    cinta: '<circle cx="10" cy="12" r="7"/><circle cx="10" cy="12" r="2.500"/><path d="M10 19h11"/>', corte: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.100 15.900M14.500 14.500 20 20M8.100 8.100 12 12"/>', presion: '<path d="M4 18a9 9 0 1 1 16 0M12 14l4-5"/><circle cx="12" cy="14" r="1"/>',
    play: '<path d="M7 4.500v15l12-7.500z" fill="currentColor"/>', wa: '<path d="M21 11.500a8.500 8.500 0 0 1-12.700 7.400L3 21l2.100-5.300A8.500 8.500 0 1 1 21 11.500z"/>', flecha: '<path d="m15 6-6 6 6 6"/>',
  };
  const dibujo = k => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${D[k] || D.bien}</svg>`;
  const mini = (url, ancho) => { const m = /^(https:\/\/[^/]+\.supabase\.co\/storage\/v1\/)object\/(public\/.+?)(\?.*)?$/.exec(url || ''); return m && !/\.(gif|svg)$/i.test(m[2]) ? `${m[1]}render/image/${m[2]}?width=${ancho}&resize=contain&format=webp&quality=78` : /^https:\/\//.test(url || '') ? url : ''; };
  const foto = (p, ancho = 360) => { const u = mini(p.img, ancho); return u ? `<img src="${esc(u)}" alt="" loading="lazy">` : ''; };
  const wa = t => `https://wa.me/${WA}?text=${encodeURIComponent(t)}`;
  const guardar = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) { /* navegación privada */ } };
  const leer = k => { try { return JSON.parse(localStorage.getItem(k)) || {}; } catch (_) { return {}; } };
  const api = (ruta, op = {}) => fetch(CFG.SUPABASE_URL + '/rest/v1/' + ruta, { ...op, headers: { apikey: CFG.SUPABASE_ANON_KEY, 'Content-Type': 'application/json' }, signal: AbortSignal.timeout?.(12000) });

  let todos = [], codigo = '', lista = [], cant = new Map(), modo = 'insumo', pedidoId = '', pasos = [], paso = 0, junto = leer('q_junto').si === true;
  const de = id => todos.find(p => p.id === Number(id));

  const corto = Usos.corto;
  const plural = (p, n) => Usos.tipo(p) === 'clips' ? (n === 1 ? 'caja' : 'cajas') : n === 1 ? 'unidad' : 'unidades';
  const volver = (t, href) => `<a class="q-volver" href="${href}">‹ ${esc(t)}</a>`;
  const ayuda = t => `<a class="q-wa claro" href="${esc(wa(t))}">${dibujo('wa')}No sé cuál es: mandar una foto</a>`;
  function mostrar(html, titulo) { caja.innerHTML = html; if (titulo) document.title = titulo + ' | EBTOOLS'; }

  // ---------- elegir ----------
  const carta = (p, href, b, sub, sigla) => `<a class="q-carta" href="${href}"><span class="foto">${foto(p)}</span><b${sigla ? ' class="codigo"' : ''}>${esc(b)}</b><span>${esc(sub)}</span></a>`;
  function verFamilia(clave) {
    const f = Usos.FAMILIAS[clave], ps = todos.filter(f.es), n = new URLSearchParams(location.search).get('n');
    const cabeza = `<h1>${esc(f.titulo)}</h1><p class="q-sub">${esc(f.ayuda)}</p>`;
    if (clave === 'clips') {
      const maq = todos.filter(p => Usos.insumos(p, todos).some(x => Usos.tipo(x) === 'clips') && !Usos.esInsumo(p));
      mostrar(`${cabeza}<div class="q-modos" role="group" aria-label="Cómo elegir"><button type="button" data-modo="insumo" aria-pressed="${modo === 'insumo'}">Por el clip</button><button type="button" data-modo="maquina" aria-pressed="${modo === 'maquina'}">Por mi máquina</button></div>
        <div class="q-grilla">${modo === 'insumo' ? ps.sort((a, b) => !!corto(b).sigla - !!corto(a).sigla).map(p => { const c = corto(p); return carta(p, `/q/${p.id}`, c.sigla || c.para, c.sigla ? c.para : c.trae, c.sigla); }).join('') : maq.map(p => carta(p, `/q/${p.id}/insumos`, p.name, '')).join('')}</div>${ayuda('¡Hola, EBTOOLS! Necesito clips y no sé cuál es el mío. Les mando una foto.')}`, f.nombre);
      return;
    }
    if (f.porNumero && !n) {
      const insumos = todos.filter(p => Usos.tipo(p) === 'cuchilla-disco'), ns = [...new Set([...ps, ...insumos].map(Usos.numero).filter(Boolean))].sort((a, b) => a - b);
      mostrar(`${cabeza}<div class="q-nums">${ns.map(x => `<button type="button" data-n="${x}">N°<b>${x}</b></button>`).join('')}</div>${ayuda('¡Hola, EBTOOLS! No sé qué número es mi picadora. Les mando una foto.')}`, f.nombre);
      return;
    }
    const suyas = n ? ps.filter(p => Usos.numero(p) === n) : ps, discos = n ? todos.filter(p => Usos.tipo(p) === 'cuchilla-disco' && Usos.numero(p) === n) : [];
    if (n) mostrar(`${volver('Elegir otro número', `/q/${clave}`)}<h1>Picadora N° ${esc(n)}</h1><p class="q-sub">${suyas.length ? '¿Cuál es la tuya?' : 'Estos son sus repuestos.'}</p><div class="q-grilla">${suyas.map(p => carta(p, `/q/${p.id}`, /el[eé]ctrica/i.test(p.name) ? 'Eléctrica' : 'Manual', (/, (\d+ HP)/.exec(p.name) || [])[1] || '')).join('')}</div>
      ${discos.length ? '<h2>Pedir cuchilla y disco</h2>' + pedir(discos) : ayuda(`¡Hola, EBTOOLS! Necesito cuchilla y disco para una picadora N° ${n}.`).replace('No sé cuál es: mandar una foto', 'Pedir cuchilla y disco')}`, `Picadora N° ${n}`);
    else mostrar(`${cabeza}<div class="q-grilla">${suyas.map(p => carta(p, `/q/${p.id}`, p.name, '')).join('')}</div>${ayuda('¡Hola, EBTOOLS! No sé qué modelo es mi máquina. Les mando una foto.')}`, f.nombre);
  }
  function verInicio(aviso) {
    const F = Usos.FAMILIAS;
    mostrar(`<h1>${aviso ? 'No encontramos ese código' : '¿Qué tenés?'}</h1><p class="q-sub">${aviso ? 'Elegí tu máquina acá abajo o escribinos.' : 'Elegí y te mostramos cómo se usa y qué insumos lleva.'}</p>
      <div class="q-grilla">${Object.keys(F).map(k => { const p = todos.find(x => F[k].es(x) && x.img); return p ? carta(p, `/q/${k}`, F[k].nombre, '') : ''; }).join('')}</div>${ayuda('¡Hola, EBTOOLS! Escaneé un código y no encontré mi producto. Les mando una foto.')}`, 'Guías de uso');
  }

  // ---------- un producto ----------
  const yt = u => (/(?:youtu\.be\/|youtube(?:-nocookie)?\.com\/(?:watch\?(?:.*&)?v=|embed\/|shorts\/))([\w-]{11})/.exec(u || '') || [])[1];
  function video(p) {
    const u = (p.videos || []).find(x => yt(x) || /^https:\/\/\S+\.(mp4|webm|mov)(\?|$)/i.test(x)); if (!u) return '';
    const id = yt(u);
    return id ? `<button type="button" class="q-video" data-yt="${id}" aria-label="Ver el video"><img src="https://i.ytimg.com/vi/${id}/hqdefault.jpg" alt=""><span>${dibujo('play')}Ver el video</span></button>` : `<div class="q-video"><video src="${esc(u)}" controls playsinline preload="metadata"></video></div>`;
  }
  const guia = p => `${video(p)}<h2>Paso a paso</h2><div id="q-tuto">${tutorial(p)}</div>${fotos(p)}${datos(p)}`;
  /** Las demás fotos del catálogo, para mirar de cerca. */
  function fotos(p) {
    const l = [...new Set([p.img, ...(p.images || [])])].filter(u => /^https:\/\//.test(u || '')).slice(0, 8);
    return l.length < 2 ? '' : `<h2>Fotos</h2><div class="q-fotos">${l.map((u, i) => `<a href="${esc(mini(u, 1400))}" target="_blank" rel="noopener" aria-label="Agrandar la foto ${i + 1}"><img src="${esc(mini(u, 420))}" alt="" loading="lazy"></a>`).join('')}</div>`;
  }
  /** De a un paso, grande y con los números arriba para saltar al que haga falta; o todos juntos, para mirarlos de una. */
  function tutorial(p) {
    if (p) { pasos = Usos.pasos(p); paso = 0; }
    const ojo = x => x.dibujo === 'mano' || x.dibujo === 'anteojos', x = pasos[paso], n = pasos.length;
    const modos = `<div class="q-modos" role="group" aria-label="Cómo verlo"><button type="button" data-junto="no" aria-pressed="${!junto}">De a un paso</button><button type="button" data-junto="si" aria-pressed="${junto}">Ver todo junto</button></div>`;
    if (junto) return `${modos}<ol class="q-pasos">${pasos.map((y, i) => `<li${ojo(y) ? ' class="ojo"' : ''}><span class="dib">${dibujo(y.dibujo)}<i>${i + 1}</i></span><div><b>${esc(y.titulo)}</b>${y.detalle ? `<p>${esc(y.detalle)}</p>` : ''}</div></li>`).join('')}</ol>`;
    return `${modos}<div class="q-saltar" role="group" aria-label="Ir a un paso">${pasos.map((y, i) => `<button type="button" data-paso="${i}" aria-label="Paso ${i + 1}: ${esc(y.titulo)}"${i === paso ? ' aria-current="step"' : ''}${i < paso ? ' class="hecho"' : ''}>${dibujo(y.dibujo)}<b>${i + 1}</b></button>`).join('')}</div>
      <div class="q-paso${ojo(x) ? ' ojo' : ''}" id="q-paso" aria-live="polite"><span class="dib">${dibujo(x.dibujo)}</span><small>Paso ${paso + 1} de ${n}</small><h3>${esc(x.titulo)}</h3><p>${esc(x.detalle)}</p></div>
      <div class="q-mover"><button type="button" data-paso="${paso - 1}"${paso ? '' : ' disabled'}>Anterior</button>${paso < n - 1 ? `<button type="button" class="si" data-paso="${paso + 1}">Siguiente</button>` : '<button type="button" class="si" data-paso="0">Empezar de nuevo</button>'}</div>`;
  }
  function irA(n) { if (n < 0 || n >= pasos.length) return; paso = n; document.getElementById('q-tuto').innerHTML = tutorial(); }
  function datos(p) {
    const l = String(p.descr || '').split('\n').map(x => /^\W*([A-ZÁÉÍÓÚ][^:.]{2,34}):\s*([^:]{1,60})$/.exec(x.trim())).filter(m => m && !/importante|nota|atenci|incluye|ideal/i.test(m[1])).slice(0, 14);
    return l.length ? `<details class="q-datos"><summary>Medidas y datos</summary><dl>${l.map(m => `<div><dt>${esc(m[1])}</dt><dd>${esc(m[2].replace(/\.$/, ''))}</dd></div>`).join('')}</dl></details>` : '';
  }
  function verProducto(p, aPedir) {
    const ins = Usos.insumos(p, todos), propio = Usos.esInsumo(p), c = corto(p), clip = Usos.tipo(p) === 'clips';
    const cabeza = `<div class="q-prod">${foto(p, 240)}<div><h1>${esc(p.name)}</h1></div></div>`;
    if (propio) return mostrar(`${clip ? volver('No es este, ver todos los clips', '/q/clips') : ''}<h1>${clip ? 'Pedí más clips' : 'Pedí más'}</h1><p class="q-sub">${esc([c.sigla, c.para].filter(Boolean).join(' · '))}</p>${pedir([p])}<h2>Cómo se usa</h2>${guia(p).replace('<h2>Paso a paso</h2>', '')}`, p.name);
    const sinDato = `<p class="q-sub" style="margin:18px 0 0">Decinos qué te falta y te respondemos con lo que lleva tu máquina.</p><a class="q-wa" href="${esc(wa(`¡Hola, EBTOOLS! Tengo esta máquina: ${p.name}. Necesito pedir insumos o repuestos.`))}">${dibujo('wa')}Preguntar por WhatsApp</a>`;
    mostrar(`${cabeza}<div class="q-modos" role="group" aria-label="Qué querés ver"><button type="button" data-ver="guia" aria-pressed="${!aPedir}">Cómo se usa</button><button type="button" data-ver="pedir" aria-pressed="${!!aPedir}">Pedir insumos</button></div>
      <div id="q-guia"${aPedir ? ' hidden' : ''}>${guia(p)}</div><div id="q-pedir"${aPedir ? '' : ' hidden'}>${ins.length ? pedir(ins) : sinDato}</div>`, p.name);
  }

  // ---------- pedir ----------
  function pedir(ps) {
    ps = [...ps].sort((a, b) => (corto(a).orden || 0) - (corto(b).orden || 0));
    lista = ps; cant = new Map(ps.map(p => [p.id, ps.length === 1 ? 1 : 0])); pedidoId = '';
    const d = leer('q_datos'), uno = ps.length === 1;
    const cuantos = p => `<div class="q-cuantos"><button type="button" data-menos="${p.id}" aria-label="Una menos">−</button><input data-n="${p.id}" inputmode="numeric" maxlength="4" value="${cant.get(p.id)}" aria-label="Cantidad de ${esc(p.name)}"><button type="button" class="mas" data-mas="${p.id}" aria-label="Una más">+</button></div>`;
    return `<div style="margin-top:16px">${ps.map(p => `<div class="q-item${uno ? ' q-uno si' : ''}" data-item="${p.id}">${foto(p, uno ? 480 : 160)}${uno ? '' : corto(p).orden ? `<b><strong>${esc(corto(p).sigla)}</strong>${esc(corto(p).para)}</b>` : `<b>${esc(p.name)}</b>`}${cuantos(p)}${uno ? `<small data-que="${p.id}">${plural(p, 1)}${corto(p).trae && Usos.tipo(p) === 'clips' ? ` ${esc(corto(p).trae.replace('Caja ', ''))} clips` : ''}</small>` : ''}</div>`).join('')}</div>
      <h2>Tus datos</h2><form class="q-form" id="q-form" novalidate>
        <label>Nombre<input name="nombre" autocomplete="name" maxlength="80" value="${esc(d.nombre)}"></label>
        <label>WhatsApp o teléfono<input name="contacto" type="tel" autocomplete="tel" maxlength="80" value="${esc(d.contacto)}"></label>
        <label>Dirección<input name="direccion" autocomplete="street-address" maxlength="160" value="${esc(d.direccion)}" placeholder="Calle, número y localidad"></label>
        <p class="q-error" id="q-error" role="alert"></p>
        <button class="q-wa">${dibujo('wa')}Pedir por WhatsApp</button>
        <small>Se abre WhatsApp con el mensaje listo: solo tocás enviar. Usamos tus datos para preparar el pedido. <a href="/privacidad">Privacidad</a></small>
      </form>`;
  }
  function pintarCant(id) {
    const n = cant.get(id), i = caja.querySelector(`input[data-n="${id}"]`), q = caja.querySelector(`[data-que="${id}"]`);
    if (document.activeElement !== i) i.value = n;
    if (q) q.firstChild.textContent = q.textContent.replace(/^\S+/, plural(de(id), n));
    caja.querySelector(`[data-item="${id}"]`).classList.toggle('si', n > 0);
  }
  async function mandar(f) {
    const v = k => f.elements[k].value.trim(), items = lista.filter(p => cant.get(p.id) > 0), err = document.getElementById('q-error'), b = f.querySelector('button');
    const falta = !items.length ? 'Elegí cuántas querés, con el botón +.' : v('nombre').length < 2 ? ['nombre', 'Falta tu nombre.'] : v('contacto').replace(/\D/g, '').length < 6 && !/^\S+@\S+\.\S+$/.test(v('contacto')) ? ['contacto', 'Falta un teléfono para responderte.'] : v('direccion').length < 4 ? ['direccion', 'Falta la dirección de entrega.'] : '';
    err.textContent = Array.isArray(falta) ? falta[1] : falta;
    if (falta) { if (Array.isArray(falta)) f.elements[falta[0]].focus(); return; }
    b.disabled = true; guardar('q_datos', { nombre: v('nombre'), contacto: v('contacto'), direccion: v('direccion') });
    pedidoId ||= crypto.randomUUID();
    let numero = '';
    try {
      const r = await api('rpc/pedido_crear', { method: 'POST', body: JSON.stringify({ codigo, items: items.map(p => ({ id: p.id, cantidad: cant.get(p.id) })), nombre: v('nombre'), contacto: v('contacto'), direccion: v('direccion'), pedido: pedidoId }) }), j = await r.json();
      if (r.ok) numero = j; else if (j.code === 'P0001') { err.textContent = j.message + '.'; b.disabled = false; return; }
    } catch (_) { /* sin guardar en el panel, igual llega por WhatsApp */ }
    const link = wa(`¡Hola, EBTOOLS! Quiero pedir:\n${items.map(p => `• ${cant.get(p.id)} ${plural(p, cant.get(p.id))} de ${p.name}`).join('\n')}\n\nNombre: ${v('nombre')}\nContacto: ${v('contacto')}\nDirección: ${v('direccion')}${numero ? `\n\nPedido N.º ${numero}` : ''}`);
    mostrar(`<div class="q-listo"><span class="tilde">${dibujo('bien')}</span><h1>${numero ? `Tu pedido es el N.º ${esc(numero)}` : 'Falta un paso'}</h1><p class="q-sub">${numero ? 'Ya nos llegó. Mandanos el mensaje por WhatsApp y te confirmamos.' : 'Mandanos el mensaje por WhatsApp y te confirmamos el pedido.'}</p><a class="q-wa" href="${esc(link)}">${dibujo('wa')}Abrir WhatsApp</a></div>`, 'Pedido');
    scrollTo(0, 0); location.href = link;
  }

  // ---------- toques ----------
  caja.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; const x = b.dataset;
    if (x.paso) { const sig = b.classList.contains('si'); irA(Number(x.paso)); (sig ? caja.querySelector('.q-mover .si') : caja.querySelector(`.q-saltar [data-paso="${paso}"]`))?.focus({ preventScroll: true }); return; }
    if (x.junto) { junto = x.junto === 'si'; guardar('q_junto', { si: junto }); document.getElementById('q-tuto').innerHTML = tutorial(); return; }
    if (x.modo) { modo = x.modo; verFamilia('clips'); }
    if (x.n && b.closest('.q-nums')) { history.pushState(null, '', '?n=' + x.n); rutear(); }
    if (x.ver) { caja.querySelectorAll('[data-ver]').forEach(o => o.setAttribute('aria-pressed', String(o === b))); document.getElementById('q-guia').hidden = x.ver !== 'guia'; document.getElementById('q-pedir').hidden = x.ver !== 'pedir'; }
    if (x.yt) { const d = document.createElement('div'); d.className = 'q-video'; d.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${x.yt}?autoplay=1&playsinline=1&rel=0" title="Video" allow="autoplay; fullscreen" allowfullscreen></iframe>`; b.replaceWith(d); }
    const id = Number(x.mas || x.menos); if (id) { cant.set(id, Math.min(9999, Math.max(lista.length === 1 ? 1 : 0, cant.get(id) + (x.mas ? 1 : -1)))); pintarCant(id); }
  });
  // también se pasa deslizando el dedo
  let x0 = null;
  caja.addEventListener('touchstart', e => { x0 = e.target.closest('#q-paso') ? e.touches[0].clientX : null; }, { passive: true });
  caja.addEventListener('touchend', e => { if (x0 === null) return; const d = e.changedTouches[0].clientX - x0; x0 = null; if (Math.abs(d) > 50) irA(paso + (d < 0 ? 1 : -1)); }, { passive: true });
  caja.addEventListener('input', e => { const id = e.target.matches('input[data-n]') && Number(e.target.dataset.n); if (id && lista.length) { e.target.value = e.target.value.replace(/\D/g, ''); cant.set(id, Number(e.target.value) || 0); pintarCant(id); } });
  caja.addEventListener('focusout', e => { const id = e.target.matches('input[data-n]') && Number(e.target.dataset.n); if (id && lista.length) { if (lista.length === 1 && !cant.get(id)) cant.set(id, 1); e.target.value = cant.get(id); pintarCant(id); } });
  caja.addEventListener('submit', e => { e.preventDefault(); mandar(e.target); });

  async function rutear() {
    const r = Usos.leer(location.pathname);
    codigo = location.pathname.replace(/^\/q\/?/, '').toLowerCase();
    scrollTo(0, 0);
    if (!r) return verInicio(!!codigo);
    if (r.familia) return verFamilia(r.familia);
    const p = de(r.id); if (!p) return verInicio(true);
    if (p.descr === undefined) try { const x = (await (await api(`products?select=descr,images&id=eq.${p.id}`)).json())[0] || {}; p.descr = x.descr || ''; p.images = x.images || []; } catch (_) { p.descr = ''; }
    verProducto(p, r.insumos);
  }
  async function empezar() {
    try {
      const r = await api('products?select=id,name,short,img,videos&active=eq.true&order=sort'); if (!r.ok) throw new Error(r.status);
      todos = await r.json();
    } catch (_) {
      return mostrar(`<h1>No hay buena señal</h1><p class="q-sub">No pudimos cargar la guía. Probá de nuevo o escribinos.</p><button type="button" class="q-wa" onclick="location.reload()">Probar de nuevo</button><a class="q-wa claro" href="${esc(wa('¡Hola, EBTOOLS! Escaneé un código y no me cargó la guía.'))}">${dibujo('wa')}Escribir por WhatsApp</a>`);
    }
    await rutear();
  }
  window.addEventListener('popstate', rutear);
  empezar();
})();
