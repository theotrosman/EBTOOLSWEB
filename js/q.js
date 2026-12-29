/* ===== EBTOOLS — LO QUE SE VE AL ESCANEAR UN QR =====
   /q/57 el producto · /q/57/insumos directo a pedir · /q/clips el cliente elige el suyo · /q todas las guías.
   La guía de cada máquina está en js/guias.js, qué insumo lleva cada una en js/usos.js y los dibujos en 3D en js/pila.js.
   Nombres, fotos, videos y medidas salen del catálogo. */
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
  const mini = (url, ancho) => { const m = /^(https:\/\/[^/]+\.supabase\.co\/storage\/v1\/)object\/(public\/.+?)(\?.*)?$/.exec(url || ''); return m && !/\.(gif|svg)$/i.test(m[2]) ? window.fotoPropia?.(url, ancho) || `${m[1]}render/image/${m[2]}?width=${ancho}&resize=contain&format=webp&quality=78` : /^https:\/\//.test(url || '') ? url : ''; };
  const foto = (p, ancho = 360) => { const u = mini(p.img, ancho); return u ? `<img src="${esc(u)}" alt="" loading="lazy">` : ''; };
  const wa = t => `https://wa.me/${WA}?text=${encodeURIComponent(t)}`;
  const guardar = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) { /* navegación privada */ } };
  const leer = k => { try { return JSON.parse(localStorage.getItem(k)) || {}; } catch (_) { return {}; } };
  const api = (ruta, op = {}) => fetch(CFG.SUPABASE_URL + '/rest/v1/' + ruta, { ...op, headers: { apikey: CFG.SUPABASE_ANON_KEY, 'Content-Type': 'application/json' }, signal: AbortSignal.timeout?.(12000) });

  let todos = [], codigo = '', lista = [], cant = new Map(), modo = 'insumo', pedidoId = '', pasos = [], paso = 0, poner = null, listos = false, junto = leer('q_junto').si === true;
  const de = id => todos.find(p => p.id === Number(id));

  const corto = Usos.corto;
  const plural = Usos.cosas, miles = n => Number(n).toLocaleString('es-AR');
  const volver = (t, href) => `<a class="q-volver" href="${href}">‹ ${esc(t)}</a>`;
  const ayuda = t => `<a class="q-wa claro" href="${esc(wa(t))}">${dibujo('wa')}No sé cuál es: mandar una foto</a>`;
  function mostrar(html, titulo) { caja.innerHTML = html; prender(); if (titulo) document.title = titulo + ' | EBTOOLS'; }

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
  function guia(p) {
    const g = Usos.guia(p); pasos = g.pasos; paso = 0;
    setTimeout(animar, 0, p.id);
    return `${g.propia ? '' : video(p)}<div id="q-animada" class="espera">${g.datos.length ? `<ul class="q-ficha">${g.datos.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}<h2>Paso a paso</h2><div id="q-tuto">${tutorial()}</div></div>
      ${g.fallas.length ? `<h2>Si algo no anda</h2><div class="q-fallas">${g.fallas.map(([que, hacer]) => `<details><summary>${esc(que)}</summary><p>${esc(hacer)}</p></details>`).join('')}</div><a class="q-wa claro" href="${esc(wa(`¡Hola, EBTOOLS! Tengo una duda con mi ${p.name}.`))}">${dibujo('wa')}Preguntarnos por WhatsApp</a>` : ''}
      ${g.propia && video(p) ? `<h2>El video entero</h2>${video(p)}` : ''}${fotos(p)}${datos(p)}`;
  }
  /** Los pasos animados son los mismos de la página del producto: se traen de ahí. Si no llegan, quedan los de siempre. */
  async function animar(id) {
    const aca = document.getElementById('q-animada'); if (!aca) return;
    try {
      const r = await fetch(`/producto/${id}`, { signal: AbortSignal.timeout?.(6000) });
      const s = r.ok && new DOMParser().parseFromString(await r.text(), 'text/html').getElementById('como-se-usa');
      if (s && aca.isConnected) { aca.replaceChildren(document.adoptNode(s)); Usar(s); }
    } catch { /* sin señal: queda la guía de siempre */ }
    aca.classList.remove('espera');
  }
  /** Las demás fotos del catálogo, para mirar de cerca. */
  function fotos(p) {
    const l = [...new Set([p.img, ...(p.images || [])])].filter(u => /^https:\/\//.test(u || '')).slice(0, 8);
    return l.length < 2 ? '' : `<h2>Fotos</h2><div class="q-fotos">${l.map((u, i) => `<a href="${esc(mini(u, 1400))}" target="_blank" rel="noopener" aria-label="Agrandar la foto ${i + 1}"><img src="${esc(mini(u, 420))}" alt="" loading="lazy"></a>`).join('')}</div>`;
  }
  // ---------- los pasos ----------
  const GRANDES = {
    // la boca de la picadora desarmada, en el orden en que va cada cosa
    picadora: () => {
      const elipse = (x, rx, ry, f, mas = '') => `<ellipse cx="${x}" cy="118" rx="${rx}" ry="${ry}" fill="${f}" ${mas}/>`, num = (n, x) => `<circle cx="${x}" cy="222" r="13" fill="#16181c"/><text x="${x}" y="227" text-anchor="middle" font-size="15" font-weight="800" fill="#fff">${n}</text>`;
      let ag = ''; for (let i = -4; i <= 4; i++) for (let j = -7; j <= 7; j++) { const x = i * 13 + (j & 1 ? 6.5 : 0), y = j * 11; const l = Math.hypot(x, y); if (l < 62 && l > 15) ag += `<circle cx="${x}" cy="${y}" r="4.200"/>`; }
      const ala = '<path d="M-9 -8C-20 -26 -14 -52 8 -64C2 -46 3 -26 11 -11Z"/>', cruz = [0, 90, 180, 270].map(g => `<g transform="rotate(${g})">${ala}</g>`).join('');
      return `<svg viewBox="0 0 400 260" font-family="Inter,system-ui,sans-serif" role="img" aria-label="Orden para armar la boca: primero la cuchilla con el lado plano para afuera, después el disco y al final la tuerca"><defs><linearGradient id="gm" x2="0" y2="1"><stop offset="0" stop-color="#f7f8f9"/><stop offset=".45" stop-color="#c6cad0"/><stop offset="1" stop-color="#8b9098"/></linearGradient></defs>
        <path d="M20 118H385" stroke="#e5700f" stroke-width="2" stroke-dasharray="5 6"/>
        <path d="M8 50H78V186H8Z" fill="url(#gm)"/>${elipse(78, 24, 68, '#aeb3ba')}${elipse(78, 19, 56, '#4a4f57')}<path d="M62 112H112V124H62Z" fill="url(#gm)"/><rect x="104" y="111" width="10" height="14" fill="#9298a0"/>
        <g transform="translate(163 118) scale(.42 1)"><g fill="#7c828a" transform="translate(-22 0)">${cruz}<circle r="17"/></g><g fill="url(#gm)" stroke="#e5700f" stroke-width="3.500" stroke-linejoin="round">${cruz}</g><circle r="17" fill="#dfe2e5"/><rect x="-8" y="-8" width="16" height="16" fill="#33373c"/></g>
        <path d="M232 50V186H243V50Z" fill="#8b9098"/>${elipse(232, 28, 68, '#8b9098')}${elipse(243, 28, 68, 'url(#gm)')}<g transform="translate(243 118) scale(.41 1)" fill="#33373c">${ag}<circle r="9"/></g><path d="M238 46h10v12h-10z" fill="#33373c"/>
        <path d="M322 40V196H346V40Z" fill="url(#gm)"/>${elipse(322, 32, 78, '#8b9098')}${elipse(346, 32, 78, 'url(#gm)')}${elipse(346, 25, 62, '#fff')}${elipse(346, 25, 62, 'none', 'stroke="#8b9098" stroke-width="2"')}
        <path d="M212 20h34m0 0-9-7m9 7-9 7" fill="none" stroke="#a8500c" stroke-width="3.500" stroke-linecap="round" stroke-linejoin="round"/><text x="203" y="25" text-anchor="end" font-size="15" font-weight="800" fill="#a8500c">El filo, para este lado</text>
        ${num(1, 158)}${num(2, 243)}${num(3, 338)}<g font-size="14" font-weight="700" fill="#16181c" text-anchor="middle"><text x="158" y="253">Cuchilla</text><text x="243" y="253">Disco</text><text x="338" y="253">Tuerca</text></g></svg>`;
    },
  };
  /** Lo que se ve en un paso: un pedacito del video de esa máquina, una foto, un dibujo grande o un dibujito. */
  const clip = k => `/assets/guias/${k}`, deCatalogo = (k, an) => mini(`${CFG.SUPABASE_URL}/storage/v1/object/public/${k}`, an);
  function medio(x, chico) {
    const [t, k] = [x.ver.slice(0, 2), x.ver.slice(2)];
    if (t === 'v:') return chico ? `<img src="${clip(k)}.jpg" alt="" loading="lazy">` : `<div class="q-ver${/^11-/.test(k) ? ' ancho' : ''}"><video src="${clip(k)}.mp4" poster="${clip(k)}.jpg" muted loop playsinline preload="none" aria-label="Video de este paso"></video></div>`;
    if (t === 'f:') return chico ? `<img src="${esc(deCatalogo(k, 120))}" alt="" loading="lazy">` : `<div class="q-ver foto"><img src="${esc(deCatalogo(k, 800))}" alt="${esc(x.titulo)}"></div>`;
    if (t === 'd:') return chico ? dibujo('cuchilla') : `<div class="q-ver dibujada">${GRANDES[k]()}</div>`;
    return chico ? dibujo(x.ver) : `<div class="q-ver icono">${dibujo(x.ver)}</div>`;
  }
  /** Los videos andan solos mientras se ven, y paran al salir de la pantalla. Si alguien pidió menos movimiento, se tocan. */
  const quieto = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const mira = 'IntersectionObserver' in window ? new IntersectionObserver(l => l.forEach(({ target: v, isIntersecting: si }) => si ? v.play().catch(e => { if (e.name === 'NotAllowedError') v.controls = true; }) : v.pause()), { threshold: .35 }) : null;
  function prender() {
    mira?.disconnect();
    caja.querySelectorAll('.q-ver video').forEach(v => { v.muted = true; if (quieto || !mira) v.controls = true; else mira.observe(v); });
    caja.querySelectorAll('.q-ver img').forEach(i => { i.onerror = () => { i.closest('.q-ver').hidden = true; }; });
    const a = caja.querySelector('.q-saltar [aria-current]'); if (a) a.parentNode.scrollLeft = a.offsetLeft - a.parentNode.clientWidth / 2 + a.clientWidth / 2;
  }
  /** De a un paso, grande y con los números arriba para saltar al que haga falta; o todos juntos, para mirarlos de una. */
  function tutorial() {
    const ojo = x => x.ver === 'mano' || x.ver === 'anteojos', x = pasos[paso], n = pasos.length;
    const modos = `<div class="q-modos" role="group" aria-label="Cómo verlo"><button type="button" data-junto="no" aria-pressed="${!junto}">De a un paso</button><button type="button" data-junto="si" aria-pressed="${junto}">Ver todo junto</button></div>`;
    if (junto) return `${modos}<ol class="q-pasos">${pasos.map((y, i) => `<li${ojo(y) ? ' class="ojo"' : ''}>${medio(y)}<div><i>${i + 1}</i><span><b>${esc(y.titulo)}</b>${y.detalle ? `<p>${esc(y.detalle)}</p>` : ''}</span></div></li>`).join('')}</ol>`;
    return `${modos}<div class="q-saltar" role="group" aria-label="Ir a un paso">${pasos.map((y, i) => `<button type="button" data-paso="${i}" aria-label="Paso ${i + 1}: ${esc(y.titulo)}"${i === paso ? ' aria-current="step"' : ''}${i < paso ? ' class="hecho"' : ''}><span>${medio(y, true)}</span><b>${i + 1}</b></button>`).join('')}</div>
      <div class="q-paso${ojo(x) ? ' ojo' : ''}" id="q-paso" aria-live="polite">${medio(x)}<div><small>Paso ${paso + 1} de ${n}</small><h3>${esc(x.titulo)}</h3><p>${esc(x.detalle)}</p></div></div>
      <div class="q-mover"><button type="button" data-paso="${paso - 1}"${paso ? '' : ' disabled'}>Anterior</button>${paso < n - 1 ? `<button type="button" class="si" data-paso="${paso + 1}">Siguiente</button>` : '<button type="button" class="si" data-paso="0">Empezar de nuevo</button>'}</div>`;
  }
  function irA(n) { if (n < 0 || n >= pasos.length) return; paso = n; document.getElementById('q-tuto').innerHTML = tutorial(); prender(); }
  function datos(p) {
    const l = String(p.descr || '').split('\n').map(x => /^\W*([A-ZÁÉÍÓÚ][^:.]{2,34}):\s*([^:]{1,60})$/.exec(x.trim())).filter(m => m && !/importante|nota|atenci|incluye|ideal/i.test(m[1])).slice(0, 14);
    return l.length ? `<details class="q-datos"><summary>Medidas y datos</summary><dl>${l.map(m => `<div><dt>${esc(m[1])}</dt><dd>${esc(m[2].replace(/\.$/, ''))}</dd></div>`).join('')}</dl></details>` : '';
  }
  function verProducto(p, aPedir) {
    const ins = Usos.insumos(p, todos), propio = Usos.esInsumo(p), c = corto(p), clip = Usos.tipo(p) === 'clips';
    listos = false; const cabeza = `<div class="q-prod">${foto(p, 240)}<div><h1>${esc(p.name)}</h1></div></div>`;
    // pedir y la guía son dos pantallas: una abajo de la otra, parecía que el pedido seguía en la guía
    const solapas = (l, cual) => `<div class="q-modos" role="group" aria-label="Qué querés hacer">${l.map(([k, t]) => `<button type="button" data-ver="${k}" aria-pressed="${k === cual}">${t}</button>`).join('')}</div>`;
    if (propio) return mostrar(`${clip ? volver('No es este, ver todos los clips', '/q/clips') : ''}${clip && c.sigla ? `<h1>Clips ${esc(c.sigla)}</h1><p class="q-sub">${esc(c.para)}</p>` : cabeza}${solapas([['pedir', 'Pedir más'], ['guia', 'Cómo se usa']], 'pedir')}
      <div id="q-pedir">${pedir([p])}</div><div id="q-guia" hidden>${guia(p)}</div>`, p.name);
    // lo que lleva y no tiene ficha se nombra, para que el mensaje ya salga con lo que necesita
    const falta = Usos.pide(p), otro = ins[0] === p, que = falta ? falta[0] : 'insumos o repuestos';
    const preguntar = (texto, claro) => `<a class="q-wa${claro ? ' claro' : ''}" href="${esc(wa(`¡Hola, EBTOOLS! Tengo ${otro ? 'esto' : 'esta máquina'}: ${p.name}. Necesito ${que}.`))}">${dibujo('wa')}${esc(texto)}</a>`;
    const sinDato = falta ? `<h2>${esc(que[0].toUpperCase() + que.slice(1))}</h2><p class="q-sub">${esc(falta[1] || 'Decinos cuántos necesitás y te pasamos precio.')}</p>${preguntar('Pedir por WhatsApp')}`
      : `<p class="q-sub" style="margin:18px 0 0">Decinos qué te falta y te respondemos con lo que lleva tu máquina.</p>${preguntar('Preguntar por WhatsApp')}`;
    const conDato = () => pedir(ins) + preguntar(falta ? `También necesito ${que}` : 'Necesito otra cosa', true);
    mostrar(`${cabeza}${solapas([['guia', 'Cómo se usa'], ['pedir', otro ? 'Pedir más' : 'Pedir insumos']], aPedir ? 'pedir' : 'guia')}
      <div id="q-guia"${aPedir ? ' hidden' : ''}>${guia(p)}</div><div id="q-pedir"${aPedir ? '' : ' hidden'}>${ins.length ? conDato() : sinDato}</div>`, p.name);
  }

  // ---------- pedir ----------
  /** Elegir cuántas (con la pila que crece) y, después, los datos. Quien ya pidió no los vuelve a escribir: con un toque está. */
  function pedir(ps) {
    ps = [...ps].sort((a, b) => (corto(a).orden || 0) - (corto(b).orden || 0));
    lista = ps; cant = new Map(ps.map(p => [p.id, ps.length === 1 ? 1 : 0])); pedidoId = ''; poner = null;
    const d = leer('q_datos'), uno = ps.length === 1; listos = !!(d.nombre && d.contacto && d.direccion);
    const cuantos = p => `<div class="q-cuantos"><button type="button" data-menos="${p.id}" aria-label="Una menos">−</button><input data-n="${p.id}" inputmode="numeric" maxlength="4" value="${cant.get(p.id)}" aria-label="Cantidad de ${esc(p.name)}"><button type="button" class="mas" data-mas="${p.id}" aria-label="Una más">+</button></div>`;
    const sirve = p => (/ideal para ([^.]+)/i.exec(p.short || '') || [])[1] || '';
    setTimeout(pintar);
    return `<div class="q-pedido"><div id="q-elegir"><div class="q-mesa"><div class="pila" id="q-pila"></div><p class="q-total" id="q-total" aria-live="polite"></p></div>
      ${uno ? `${cuantos(ps[0])}<div class="q-rapido" role="group" aria-label="Cantidades rápidas">${[1, 3, 5, 10, 20].map(n => `<button type="button" data-cuantas="${n}">${n}</button>`).join('')}</div>`
        : `<div class="q-items">${ps.map(p => { const c = corto(p); return `<div class="q-item" data-item="${p.id}"><div class="q-mini">${Pila.uno(p)}</div><b>${c.orden ? `<strong>${esc(c.sigla)}</strong>${esc(sirve(p) ? sirve(p)[0].toUpperCase() + sirve(p).slice(1) : c.para)}` : esc(p.name)}</b>${cuantos(p)}</div>`; }).join('')}</div>`}</div>
      <form class="q-form" id="q-form" novalidate>
        <div class="q-quien" id="q-quien"${listos ? '' : ' hidden'}><div><small>Te lo mandamos a</small><b>${esc(d.nombre)}</b><span>${esc(d.direccion)}<br>${esc(d.contacto)}</span></div><button type="button" data-h="cambiar">Cambiar</button></div>
        <div id="q-campos" hidden><button type="button" class="q-volver" data-h="cantidad">‹ Cambiar la cantidad</button><h1 tabindex="-1">¿A dónde te lo mandamos?</h1><div class="q-resumen" id="q-resumen"></div>
          <label>Nombre<input name="nombre" autocomplete="name" maxlength="80" value="${esc(d.nombre)}"></label>
          <label>WhatsApp o teléfono<input name="contacto" type="tel" autocomplete="tel" maxlength="80" value="${esc(d.contacto)}"></label>
          <label>Dirección<input name="direccion" autocomplete="street-address" maxlength="160" value="${esc(d.direccion)}" placeholder="Calle, número y localidad"></label>
          <small>Usamos tus datos para preparar el pedido y quedan guardados en este celular para la próxima. <a href="/privacidad">Privacidad</a></small></div>
        <p class="q-error" id="q-error" role="alert"></p>
        <div class="q-barra" id="q-barra"></div><p class="q-despues" id="q-despues" hidden>Se abre WhatsApp con el pedido ya escrito: solo tenés que tocar enviar.</p>
      </form></div>`;
  }
  function pintar(id) {
    const el = document.getElementById('q-pila'); if (!el || !enDatos && !el.clientWidth) return;  // todavía no está a la vista
    if (!enDatos) { poner ||= Pila.escena(el, lista); poner(lista.map(p => cant.get(p.id))); }
    const hay = lista.filter(p => cant.get(p.id) > 0), uno = lista.length === 1;
    // "de clips C506", "de 6 mm", "de rollos y clips": corto, para que entre en un renglón
    const que = (p, n) => { const s = corto(p).sigla, b = p.name.split(/ para |,/)[0].replace(/^(kit|juego|\d+) (de )?/i, '').toLowerCase(), u = plural(p, 1); return b.startsWith(u) ? b.slice(u.length) : 'de ' + (corto(p).orden ? s : [b, s].filter(Boolean).join(' ')); };
    const renglon = p => { const n = cant.get(p.id), t = Usos.trae(p); return `<strong>${miles(n)} ${plural(p, n)}</strong>${`<span>${uno && t ? `${miles(n * t[0])} ${esc([t[1], corto(p).sigla].filter(Boolean).join(' '))}` : esc(que(p, n))}</span>`}`; };
    document.getElementById('q-total').innerHTML = hay.length ? hay.map(p => `<span class="q-suma">${renglon(p)}</span>`).join('') : '<span class="q-suma"><strong>Tocá + en lo que necesitás</strong></span>';
    lista.forEach(p => { const i = caja.querySelector(`input[data-n="${p.id}"]`), n = cant.get(p.id); if (document.activeElement !== i) i.value = n; caja.querySelector(`[data-item="${p.id}"]`)?.classList.toggle('si', n > 0); });
    caja.querySelectorAll('[data-cuantas]').forEach(b => b.setAttribute('aria-pressed', String(Number(b.dataset.cuantas) === cant.get(lista[0].id))));
    // el botón dice qué se está pidiendo, no "Seguir": así se entiende qué pasa al tocarlo
    const cuanto = hay.length === 1 ? `${miles(cant.get(hay[0].id))} ${plural(hay[0], cant.get(hay[0].id))}` : hay.length ? `${hay.length} productos` : '';
    if (!enDatos) document.getElementById('q-barra').innerHTML = listos ? `<button class="q-wa">${dibujo('wa')}${cuanto ? `Pedir ${esc(cuanto)}` : 'Elegí qué necesitás'}</button>` : `<button type="button" class="q-wa seguir${cuanto ? '' : ' nada'}" data-h="seguir">${cuanto ? `Pedir ${esc(cuanto)}` : 'Elegí qué necesitás'}</button>`;
    document.getElementById('q-despues').hidden = !enDatos && !listos;
    if (enDatos) document.getElementById('q-resumen').innerHTML = hay.slice(0, 3).map(p => `<div>${hay.length === 1 ? '<div class="pila"></div>' : `<span class="q-mini">${Pila.uno(p)}</span>`}<p>${renglon(p)}</p></div>`).join('') + (hay.length > 3 ? `<small>y ${hay.length - 3} más</small>` : '');
    const chica = enDatos && document.querySelector('#q-resumen .pila'); if (chica) Pila.escena(chica, hay)([cant.get(hay[0].id)]);  // la misma pila que armó, en chico
    if (id) { document.getElementById('q-error').textContent = ''; navigator.vibrate?.(8); }
  }
  const FALTA = 'Elegí cuántas querés, con el botón +.';
  /** Los datos son otra pantalla: queda el resumen de lo que se pide y nada más. Se vuelve con el botón de arriba o con el del celular. */
  let enDatos = false;
  function pantallaDatos(si) {
    enDatos = si;
    const f = document.getElementById('q-form'); if (!f) return;
    document.getElementById('q-elegir').classList.toggle('q-fuera', si);
    for (let n = f.closest('.q-pedido'); n !== caja; n = n.parentNode) [...n.parentNode.children].forEach(x => x !== n && x.classList.toggle('q-fuera', si));
    document.getElementById('q-campos').hidden = !si; if (si) document.getElementById('q-quien').hidden = true;
    document.getElementById('q-error').textContent = '';
    if (si) document.getElementById('q-barra').innerHTML = `<button class="q-wa">${dibujo('wa')}Pedir por WhatsApp</button>`;
    pintar(); scrollTo(0, 0);
  }
  function seguir(campo) {
    if (!lista.some(p => cant.get(p.id) > 0)) { document.getElementById('q-error').textContent = FALTA; return; }
    history.pushState(null, '', location.pathname + location.search + '#datos'); pantallaDatos(true);
    (campo ? caja.querySelector(`[name=${campo}]`) : caja.querySelector('#q-campos h1')).focus({ preventScroll: true });
  }
  /** Qué tiene mal el teléfono, o '' si sirve para responder. No es lo mismo que falte, que esté por la mitad o que no sea un número. */
  function telMal(v) {
    const n = v.replace(/\D/g, '');
    if (!v) return 'Poné tu WhatsApp o teléfono, así te respondemos.';
    if (/^\S+@\S+\.\S+$/.test(v)) return '';
    if (!n || n.length > 15 || n.length > 7 && /^(\d)\1+$/.test(n)) return 'Revisá ese número: no parece un teléfono.';
    return n.length < 8 ? 'Ese número está incompleto. Ponelo con la característica, por ejemplo 11 2345 6789.' : '';
  }
  /** El aviso va pegado al campo que hay que corregir; si no es de un campo, arriba del botón. */
  function avisar(texto, campo) {
    const err = document.getElementById('q-error'), f = document.getElementById('q-form');
    f.querySelectorAll('[aria-invalid]').forEach(x => x.removeAttribute('aria-invalid'));
    if (campo) { campo.after(err); campo.setAttribute('aria-invalid', 'true'); campo.focus({ preventScroll: true }); campo.closest('label').scrollIntoView({ block: 'center', behavior: 'smooth' }); } else document.getElementById('q-barra').before(err);
    err.textContent = texto;
  }
  async function mandar(f) {
    const v = k => f.elements[k].value.trim(), items = lista.filter(p => cant.get(p.id) > 0), b = f.querySelector('.q-wa'), tel = telMal(v('contacto'));
    if (!listos && !enDatos) return seguir();
    const falta = !items.length ? FALTA : v('nombre').length < 2 ? ['nombre', 'Falta tu nombre.'] : tel ? ['contacto', tel] : v('direccion').length < 4 ? ['direccion', 'Falta la dirección de entrega.'] : '';
    if (Array.isArray(falta)) { if (!enDatos) seguir(falta[0]); return avisar(falta[1], f.elements[falta[0]]); }
    avisar(falta); if (falta) return;
    b.disabled = true; guardar('q_datos', { nombre: v('nombre'), contacto: v('contacto'), direccion: v('direccion') });
    pedidoId ||= crypto.randomUUID();
    let llego = false;
    try {
      const r = await api('rpc/pedido_crear', { method: 'POST', body: JSON.stringify({ codigo, items: items.map(p => ({ id: p.id, cantidad: cant.get(p.id) })), nombre: v('nombre'), contacto: v('contacto'), direccion: v('direccion'), pedido: pedidoId }) }), j = await r.json();
      if (r.ok) llego = true; else if (j.code === 'P0001') { avisar(j.message + '.'); b.disabled = false; return; }
    } catch (_) { /* sin guardar en el panel, igual llega por WhatsApp */ }
    const link = wa(`¡Hola, EBTOOLS! Quiero pedir:\n${items.map(p => `• ${cant.get(p.id)} ${plural(p, cant.get(p.id))}${/^(unidad|resorte|manguera)/.test(plural(p, 2)) && !/^unidad/.test(plural(p, 2)) ? ':' : ' de'} ${p.name}`).join('\n')}\n\nNombre: ${v('nombre')}\nContacto: ${v('contacto')}\nDirección: ${v('direccion')}`);
    const pila = items.length === lista.length || items.length < 4 ? items : items.slice(0, 3), n = pila.map(p => cant.get(p.id));
    mostrar(`<div class="q-listo"><div class="pila" id="q-pila"></div><h1>${llego ? `¡Listo, ${esc(v('nombre').split(' ')[0])}!` : 'Falta un toque'}</h1><p class="q-sub">${llego ? 'Ya tenemos tu pedido.' : ''} Se abre WhatsApp con todo escrito: tocá enviar y te confirmamos.</p><a class="q-wa" href="${esc(link)}">${dibujo('wa')}Abrir WhatsApp</a></div>`, 'Pedido');
    Pila.escena(document.getElementById('q-pila'), pila)(n); enDatos = false;
    scrollTo(0, 0); location.href = link;
  }

  // ---------- toques ----------
  caja.addEventListener('input', e => { if (e.target.matches('#q-form [aria-invalid]')) avisar(''); });  // lo está corrigiendo
  caja.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; const x = b.dataset;
    if (x.paso) { const sig = b.classList.contains('si'); irA(Number(x.paso)); (sig ? caja.querySelector('.q-mover .si') : caja.querySelector(`.q-saltar [data-paso="${paso}"]`))?.focus({ preventScroll: true }); return; }
    if (x.junto) { junto = x.junto === 'si'; guardar('q_junto', { si: junto }); document.getElementById('q-tuto').innerHTML = tutorial(); prender(); return; }
    if (x.modo) { modo = x.modo; verFamilia('clips'); }
    if (x.n && b.closest('.q-nums')) { history.pushState(null, '', '?n=' + x.n); rutear(); }
    if (x.ver) { caja.querySelectorAll('[data-ver]').forEach(o => o.setAttribute('aria-pressed', String(o === b))); document.getElementById('q-guia').hidden = x.ver !== 'guia'; document.getElementById('q-pedir').hidden = x.ver !== 'pedir'; if (x.ver === 'pedir') pintar(); prender(); }
    if (x.yt) { const d = document.createElement('div'); d.className = 'q-video'; d.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${x.yt}?autoplay=1&playsinline=1&rel=0" title="Video" allow="autoplay; fullscreen" allowfullscreen></iframe>`; b.replaceWith(d); }
    const id = Number(x.mas || x.menos); if (id) { cant.set(id, Math.min(9999, Math.max(lista.length === 1 ? 1 : 0, cant.get(id) + (x.mas ? 1 : -1)))); pintar(id); }
    if (x.cuantas) { cant.set(lista[0].id, Number(x.cuantas)); pintar(lista[0].id); }
    if (x.h === 'seguir') seguir();
    if (x.h === 'cambiar') seguir('nombre');
    if (x.h === 'cantidad') history.back();
  });
  // también se pasa deslizando el dedo
  let x0 = null;
  caja.addEventListener('touchstart', e => { x0 = e.target.closest('#q-paso') ? e.touches[0].clientX : null; }, { passive: true });
  caja.addEventListener('touchend', e => { if (x0 === null) return; const d = e.changedTouches[0].clientX - x0; x0 = null; if (Math.abs(d) > 50) irA(paso + (d < 0 ? 1 : -1)); }, { passive: true });
  caja.addEventListener('input', e => { const id = e.target.matches('input[data-n]') && Number(e.target.dataset.n); if (id && lista.length) { e.target.value = e.target.value.replace(/\D/g, ''); cant.set(id, Number(e.target.value) || 0); pintar(id); } });
  caja.addEventListener('focusout', e => { const id = e.target.matches('input[data-n]') && Number(e.target.dataset.n); if (id && lista.length) { if (lista.length === 1 && !cant.get(id)) cant.set(id, 1); e.target.value = cant.get(id); pintar(id); } });
  caja.addEventListener('submit', e => { e.preventDefault(); mandar(e.target); });

  async function rutear() {
    const r = Usos.leer(location.pathname);
    codigo = location.pathname.replace(/^\/q\/?/, '').toLowerCase();
    scrollTo(0, 0); enDatos = false;
    if (location.hash === '#datos') history.replaceState(null, '', location.pathname + location.search);  // recargó en los datos: se empieza por la cantidad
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
  window.addEventListener('popstate', () => {
    if (!enDatos || location.hash === '#datos') return rutear();
    const d = leer('q_datos'); pantallaDatos(false); document.getElementById('q-quien').hidden = !(listos && d.nombre);
  });
  empezar();
})();
