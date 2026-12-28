/* ===== EBTOOLS — ETIQUETAS =====
   Se elige un producto (o una familia, como todos los clips), qué dice el sticker y el tamaño, y se imprime.
   La etiqueta es un dibujo en milímetros, con el código adentro de un dibujo del producto (js/escenas.js). Lo normal es en negro, para la impresora
   de etiquetas térmica, que no hace otro color; también puede ir con fondo de color, para la imprenta. */
const Etiquetas = (() => {
  const TAMANOS = ['50x25', '50x30', '60x40', '60x60', '80x50', '80x80', '100x50', '100x100', '100x150'], NARANJA = '#F47B20', AMARILLO = '#FFB901', TINTA_COLOR = '#16181c';
  let TINTA = TINTA_COLOR;  // en la térmica, negro puro
  // la pregunta, según qué se termina
  const FALTA = { clips: '¿Es tu última caja de clips?', 'cuchilla-disco': '¿Ya no corta bien?', 'cinta-injerto': '¿Se te termina la cinta?', pasta: '¿Te queda poca pasta?', resorte: '¿Se venció el resorte?', repuesto: '¿Necesitás otra?' };
  const TIPOS = { uso: ['¿Cómo se usa?', 'Cómo se usa', 'Para pegar en la máquina'], insumos: ['¿Te faltan insumos?', 'Pedir más', 'Para pegar en la caja'] };
  let elegido = null, tipo = 'uso', estilo = 'negro', fotos = new Map(), w = 50, h = 25, copias = 1, busca = '', cuales = 'uno';
  const lienzo = document.createElement('canvas').getContext('2d');
  const ancho = (t, fs, peso) => { lienzo.font = `${peso} 100px Inter, system-ui, sans-serif`; return lienzo.measureText(t).width / 100 * fs * 1.03; };
  const plano = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

  /** Los mismos renglones, pero parejos: que no quede una palabra sola abajo. */
  function parejo(texto, fs, peso, ren) {
    if (ren.length < 2) return ren; let bien = ren, tope = Math.max(...ren.map(x => ancho(x, fs, peso)));
    for (;;) { tope -= fs * .15; const l = []; let r = ''; for (const p of texto.split(/\s+/)) { if (r && ancho(r + ' ' + p, fs, peso) > tope) { l.push(r); r = p; } else r = r ? r + ' ' + p : p; } l.push(r); if (l.length > ren.length || l.some(x => ancho(x, fs, peso) > tope)) return bien; bien = l; }
  }
  /** La letra más grande con la que el texto entra en ese lugar, y cómo queda partido. */
  function entra(texto, an, al, peso, max, min = 1.6, corta = true) {
    for (let fs = max; ; fs -= .2) {
      const ren = []; let r = '';
      for (const p of texto.split(/\s+/)) { if (r && ancho(r + ' ' + p, fs, peso) > an) { ren.push(r); r = p; } else r = r ? r + ' ' + p : p; }
      ren.push(r);
      const cabe = ren.length * fs * 1.14 <= al && ren.every(x => ancho(x, fs, peso) <= an);
      if (cabe) return { fs, ren: parejo(texto, fs, peso, ren) };
      if (fs <= min) {  // ni en lo más chico que se lee: se corta con puntos suspensivos
        const n = Math.floor(al / (fs * 1.14)); if (n < 1 || !corta) return { fs, ren: [] };
        if (ren.length > n) { let u = ren[n - 1]; while (u && ancho(u + '…', fs, peso) > an) u = u.slice(0, -1); return { fs, ren: [...ren.slice(0, n - 1), u.trim() + '…'] }; }
        return { fs, ren };
      }
    }
  }
  let textos = [];
  const letras = (t, x, y, peso, color, ancla = 'start') => { t.ren.forEach((r, i) => textos.push({ r, x, y: y + t.fs * (.86 + i * 1.14), fs: t.fs, peso, color, ancla })); return ''; };
  const enSvg = l => l.map(a => `<text x="${a.x.toFixed(2)}" y="${a.y.toFixed(2)}" font-size="${a.fs.toFixed(2)}" font-weight="${a.peso}" fill="${a.color}" text-anchor="${a.ancla}">${esc(a.r)}</text>`).join('');
  const alto = t => t.ren.length * t.fs * 1.14;

  /** El nombre sin los detalles del final: "Cortadora de Fiambre Eléctrica 300 mm con Afilador" → "Cortadora de Fiambre Eléctrica 300 mm". */
  function enCorto(n) { let r = n; for (const c of [/,.*$/, / con .*$/i, / x [\d.]+ u$/i, / para .*$/i]) if (r.length > (c.source.startsWith(' para') ? 48 : 34)) r = r.replace(c, ''); return r; }
  function datos() {
    const e = elegido, f = e.familia && Usos.FAMILIAS[e.familia], p = e.p, codigo = e.familia || p.id, propio = p && Usos.esInsumo(p), clip = p ? Usos.tipo(p) === 'clips' : e.familia === 'clips';
    const sigla = p ? (/\b(C50\d|HR23|A-?\d{2}|N° \d+)\b/i.exec(p.name + ' ' + (p.short || '')) || [])[1] || '' : '';
    const k = p && Usos.corto(p);
    return { nombre: f ? f.nombre : enCorto(p.name), sigla, clip, corto: k, escena: Escenas.de(p, e.familia), url: Usos.link(codigo, tipo === 'insumos' && !propio && !f),
      titulo: tipo === 'insumos' ? FALTA[p ? Usos.tipo(p) : e.familia] || TIPOS.insumos[0] : TIPOS[tipo][0], pie: tipo === 'insumos' ? 'Escaneá y pedí más' : 'Escaneá y mirá cómo' };
  }
  /** El logo, con las letras en el color que haga falta. Mide `al` de alto; devuelve también el ancho. */
  let LOGO = null;
  async function cargarLogo() {
    if (LOGO) return;
    const x = new DOMParser().parseFromString(await (await fetch('/assets/logo-ebtools.svg')).text(), 'image/svg+xml');
    LOGO = [...x.querySelectorAll('path')].map(q => [q.getAttribute('fill'), q.getAttribute('d')]);
  }
  const logo = (x, y, al, letra, soloDibujo) => `<g transform="translate(${x.toFixed(2)} ${y.toFixed(2)}) scale(${(al / 300).toFixed(5)})">${(LOGO || []).slice(0, soloDibujo ? 4 : 9).map(([c, q]) => `<path fill="${c === '#0a0a0a' || estilo === 'negro' ? letra : c}" fill-rule="evenodd" d="${q}"/>`).join('')}</g>`;
  const LARGO_LOGO = 1461 / 300;
  /** La escena en 3D como dato, para que también salga al imprimir y al descargar. */
  async function cargarEscena(e) {
    const x = Escenas.de(e.p, e.familia), k = x?.src; if (!x || fotos.has(k)) return;
    try { const b = await (await fetch(x.src)).blob(); fotos.set(k, await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(b); })); } catch (_) { /* sin la escena, va el código solo */ }
  }
  const redondo = (x, y, an, al, r, color) => `<rect x="${x.toFixed(2)}" y="${y.toFixed(2)}" width="${an.toFixed(2)}" height="${al.toFixed(2)}" rx="${r.toFixed(2)}" fill="${color}"/>`;
  /** El código, sin fondo: va arriba de algo blanco. A color, con puntas redondeadas y el logo en el medio. En negro, cuadraditos justos de a
      puntos de la impresora térmica (8 por milímetro) y sin hueco, que se lee mejor. Si con menos corrección entra en menos cuadraditos, conviene: salen más grandes. */
  function codigo(url, x, y, lado) {
    if (estilo === 'negro') { const q = QR.matriz(url), c = QR.matriz(url, 'M'), m = c.length < q.length ? c : q, u = Math.max(.125, Math.floor(lado / m.length * 8) / 8), d = (lado - u * m.length) / 2, a8 = v => Math.round(v * 8) / 8; return { u, s: `<path shape-rendering="crispEdges" transform="translate(${a8(x + d)} ${a8(y + d)}) scale(${u})" d="${QR.trazo(m)}"/>` }; }
    const m = QR.matriz(url, 'Q'), n = m.length, hueco = Math.round(n * .2) | 1, u = lado / n, q = QR.lindo(m, hueco), g = hueco * u, c0 = (lado - g) / 2;
    return { u, s: `<g transform="translate(${x.toFixed(3)} ${y.toFixed(3)}) scale(${u.toFixed(5)})" fill="${TINTA}"><path d="${q.puntos}"/><path fill-rule="evenodd" d="${q.marcos}"/><path fill="#a8500c" d="${q.centros}"/></g>` + logo(x + c0 + g * .1, y + c0 + g * .1, g * .8, TINTA, true) };
  }
  const placa = (d, x, y, lado) => { const b = lado * (estilo === 'negro' ? .03 : .07), q = codigo(d.url, x + b, y + b, lado - b * 2); return { u: q.u, s: redondo(x, y, lado, lado, lado * .075, '#fff') + q.s }; };
  /** El producto con su código puesto. Si en esa medida el código queda muy chico para leerlo, o no hay escena, va el código solo y grande. */
  function escena(d, x, y, lado) {
    const e = d.escena, img = e && fotos.get(e.src), l = e && e.qr[2] / 100 * lado, b = l * (estilo === 'negro' ? .035 : .065);
    const q = img && codigo(d.url, x + e.qr[0] / 100 * lado + b, y + e.qr[1] / 100 * lado + b, l - b * 2);
    if (!q || q.u < .4) { const m = lado * .06; return placa(d, x + m, y + m, lado - m * 2); }
    return { u: q.u, s: `<image x="${x.toFixed(3)}" y="${y.toFixed(3)}" width="${lado.toFixed(3)}" height="${lado.toFixed(3)}" href="${img}"/>` + q.s };
  }
  function componer(d) {
    const negro = estilo === 'negro', fondo = negro ? '#fff' : tipo === 'insumos' ? NARANJA : AMARILLO, sigue = '#fff';
    if (w < h * 1.25) {  // cuadrada o parada: la pregunta, el producto y qué hacer
      const m = Math.min(w, h) * .055, B = Math.min(h * .125, w * .15), T = Math.min(h * .15, w * .17), lado = Math.min(w - m, h - B - T - m), libre = h - B - T - m - lado, nom = libre > h * .07 ? entra(d.nombre, w - m * 2, Math.min(libre * .8, h * .09), 700, h * .042) : null, an = nom ? alto(nom) : 0, y = m + (libre - an) / 2;
      const t = entra(d.titulo, w - m * 2, T, 900, T * .76), e = escena(d, (w - lado) / 2, y + T + an, lado), conLogo = w >= 55, la = B * .36, p = entra(d.pie, w - m * (conLogo ? 3 : 2) - (conLogo ? la * LARGO_LOGO : 0), B * .8, 800, B * .4, 1.2, false);
      return { u: e.u, s: redondo(0, 0, w, h, 0, fondo) + letras(t, w / 2, y + (T - alto(t)) / 2, 900, TINTA, 'middle') + (nom ? letras(nom, w / 2, y + T, 700, TINTA, 'middle') : '') + e.s + redondo(0, h - B, w, B + .1, 0, TINTA)
        + letras(p, conLogo ? m : w / 2, h - B + (B - alto(p)) / 2, 800, sigue, conLogo ? 'start' : 'middle') + (conLogo ? logo(w - m - la * LARGO_LOGO, h - B + (B - la) / 2, la, '#fff') : '') };
    }
    // apaisada: a la izquierda qué es, como en la caja; a la derecha, el producto en 3D
    const pw = Math.min(h, w * .56), an = w - pw, m = Math.min(h * .08, an * .07), util = an - m * 2, la = Math.min(h * .14, util / LARGO_LOGO), B = h * .2, e = escena(d, an + pw * .01, (h - pw * .98) / 2, pw * .98), p = entra(d.pie, util, B * .84, 800, B * .42, 1.2, false);
    const y1 = m + la + h * .055, y2 = h - B - h * .045, k = d.corto; let s = redondo(0, 0, w, h, 0, '#fff') + redondo(an, 0, pw, h, 0, fondo) + e.s + logo(m, m, la, TINTA) + redondo(0, h - B, an, B + .1, 0, TINTA) + letras(p, m, h - B + (B - alto(p)) / 2, 800, sigue);
    if (k && (k.sigla || k.trae) && y2 - y1 > 14) {  // una caja: para qué es, el código grande y cuántos trae
      const F = (y2 - y1) * .3, z = y1 + F + h * .03, al = y2 - z, t = entra(d.clip ? 'Clips ' + k.para.toLowerCase() : k.para, util, F * .86, 800, F * .46, 1.1), cu = k.trae.replace('Caja de ', ''), sig = k.sigla ? entra(k.sigla, util * (cu ? .6 : 1), al, 900, al * .8) : null;
      s += redondo(0, y1, an, F, 0, negro ? TINTA : fondo) + letras(t, m, y1 + (F - alto(t)) / 2, 800, negro ? '#fff' : TINTA);
      if (sig) s += letras(sig, m, z + (al - alto(sig)) / 2, 900, TINTA);
      if (cu) { const wc = util * (sig ? .36 : 1), c1 = entra(cu, wc, al * .5, 900, al * (sig ? .36 : .5)), c2 = entra('unidades', wc, al * .3, 600, al * .2), x = sig ? an - m : m, an_ = sig ? 'end' : 'start', yc = z + (al - alto(c1) - alto(c2)) / 2; s += letras(c1, x, yc, 900, TINTA, an_) + letras(c2, x, yc + alto(c1), 600, '#444', an_); }
    } else {
      const al = y2 - y1, nom = al > 9 ? entra(d.nombre, util, al * .4, 600, h * .07, 1.5) : null, an_ = nom ? alto(nom) : 0, t = entra(d.titulo, util, al - an_ - (nom ? h * .02 : 0), 900, h * .19), y0 = y1 + (al - an_ - alto(t) - (nom ? h * .02 : 0)) / 2;
      s += letras(t, m, y0, 900, TINTA) + (nom ? letras(nom, m, y0 + alto(t) + h * .02, 600, '#444') : '');
    }
    return { u: e.u, s };
  }
  function dibujar() {
    textos = []; TINTA = estilo === 'negro' ? '#000' : TINTA_COLOR;
    const d0 = datos(), atributos = `xmlns="http://www.w3.org/2000/svg" width="${w}mm" height="${h}mm" viewBox="0 0 ${w} ${h}"`;
    const r = componer(d0);
    return { modulo: r.u, formas: `<svg ${atributos}>${r.s}</svg>`, textos, svg: `<svg ${atributos} font-family="Inter, system-ui, sans-serif" style="font-variation-settings:'opsz' 32" text-rendering="geometricPrecision">${r.s}${enSvg(textos)}</svg>` };
  }
  // ---------- pantalla ----------
  const llave = () => estilo === 'color' ? 'et_tamano_color' : 'et_tamano';
  const guardar = () => localStorage.setItem(llave(), `${w}x${h}`);
  /** Cada estilo recuerda su medida: la de la impresora de etiquetas no es la del sticker a color. */
  function medida() { const g = localStorage.getItem(llave()) || ''; [w, h] = (/^\d+x\d+$/.test(g) ? g : elegido?.p && Usos.esInsumo(elegido.p) || elegido?.familia === 'clips' ? '100x50' : '60x60').split('x').map(Number); }
  function pintarBusqueda() {
    const q = plano(busca).split(/\s+/).filter(Boolean), l = state.products.filter(p => q.every(x => plano(p.name).includes(x))).sort((a, b) => a.name.localeCompare(b.name, 'es'));
    $('et-res').innerHTML = l.map(p => `<button type="button" class="st-item" data-p="${p.id}"><span class="st-foto">${p.img ? `<img src="${esc(mini(p.img, 160))}" alt="" loading="lazy">` : ''}</span><b>${esc(p.name)}</b></button>`).join('') || '<p class="empty">No encontré ningún producto con eso.</p>';
  }
  function pintarFamilias() {
    $('et-familias').innerHTML = '<p>Un solo sticker para toda la familia: el cliente lo escanea y elige el suyo. Sirve para el local o para la caja de los clips.</p><div class="et-fams">' + Object.entries(Usos.FAMILIAS).map(([k, f]) => {
      const l = state.products.filter(f.es), con = l.filter(p => p.img).slice(0, 3);
      return `<button type="button" data-f="${k}"><span>${con.map(p => `<img src="${esc(mini(p.img, 200))}" alt="" loading="lazy">`).join('')}</span><b>${esc(f.nombre)}</b><small>${l.length} ${l.length === 1 ? 'modelo' : 'modelos'}</small></button>`; }).join('') + '</div>';
  }
  /** El sticker de ejemplo de arriba: uno de verdad, para que se entienda qué sale. */
  async function pintarMuestra() {
    const p = state.products.find(x => /^picadora/i.test(x.name) && x.img) || state.products.find(x => x.img); if (!p || $('et-muestra').firstChild) return;
    await Promise.all([document.fonts?.load('900 20px Inter').catch(() => {}), cargarLogo().catch(() => {}), cargarEscena({ p })]);
    const era = [elegido, tipo, estilo, w, h]; [elegido, tipo, estilo, w, h] = [{ p }, 'uso', 'negro', 60, 60];
    const svg = dibujar().svg; [elegido, tipo, estilo, w, h] = era;
    $('et-muestra').innerHTML = svg.replace(/width="[^"]+" height="[^"]+"/, 'width="132"');
  }
  function pintar() {
    const hay = !!elegido;
    $('et-elegir').hidden = hay; $('et-armar').hidden = $('et-otro').hidden = !hay;
    if (!hay) {
      $('et-cuales').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.c === cuales)));
      $('et-uno').hidden = cuales !== 'uno'; $('et-familias').hidden = cuales === 'uno';
      pintarMuestra(); return cuales === 'uno' ? pintarBusqueda() : pintarFamilias();
    }
    const p = elegido.p, propio = p && Usos.esInsumo(p), tipos = elegido.familia ? (elegido.familia === 'clips' ? ['insumos'] : ['uso']) : propio ? ['insumos'] : ['uso', 'insumos'];
    if (!tipos.includes(tipo)) tipo = tipos[0];
    medida();
    const d = datos(), e = dibujar();
    $('et-color').checked = estilo === 'color';
    $('et-tipos').hidden = tipos.length < 2;
    $('et-nombre').textContent = d.nombre;
    $('et-tipos').innerHTML = tipos.map(k => `<button type="button" data-t="${k}" aria-pressed="${k === tipo}"><b>${TIPOS[k][1]}</b><small>${TIPOS[k][2]}</small></button>`).join('');
    const actual = `${w}x${h}`;
    $('et-tam').innerHTML = [...TAMANOS, ...(TAMANOS.includes(actual) ? [] : [actual])].map(t => `<option value="${t}"${t === actual ? ' selected' : ''}>${t.replace('x', ' × ')} mm</option>`).join('') + '<option value="otra">Otra medida…</option>';
    $('et-copias').value = copias; pintarBoton();
    $('et-ver').innerHTML = e.svg.replace(/width="[^"]+" height="[^"]+"/, `width="${Math.round(Math.min(420, w / h * 340))}"`);
    $('et-chico').hidden = e.modulo >= .375;
    $('et-cliente').href = d.url.replace('https://www.ebtools.com.ar', '');
    $('et-que').textContent = elegido.familia ? 'El cliente lo escanea y elige el suyo.' : `El cliente lo escanea y ${tipo === 'uso' ? 've cómo se usa' : 'pide más'}. Ustedes, desde Stock, mueven este producto.`;
  }
  const pintarBoton = () => { $('et-imprimir').textContent = copias === 1 ? 'Imprimir 1 sticker' : `Imprimir ${copias} stickers`; };
  function imprimir() {
    const n = Math.min(500, Math.max(1, copias)), e = dibujar(), caja = document.createElement('div'), est = document.createElement('style');
    caja.id = 'impresion'; caja.innerHTML = Array(n).fill(e.svg).join('');
    est.textContent = `@page{size:${w}mm ${h}mm;margin:0}@media print{html,body{background:#fff!important;margin:0!important;padding:0!important}body>*:not(#impresion){display:none!important}#impresion svg{display:block;width:${w}mm;height:${h}mm;break-after:page;break-inside:avoid}#impresion svg:last-child{break-after:auto}}@media screen{#impresion{display:none}}`;
    document.head.append(est); document.body.append(caja);
    const fin = () => { est.remove(); caja.remove(); };
    window.addEventListener('afterprint', fin, { once: true });
    window.print();
  }
  /** Imagen lista para la imprenta: 600 puntos por pulgada. Las letras se dibujan aparte porque un SVG suelto no trae la tipografía. */
  async function imagen() {
    const e = dibujar(), k = 600 / 25.4, cv = document.createElement('canvas'), x = cv.getContext('2d'), im = new Image();
    cv.width = Math.round(w * k); cv.height = Math.round(h * k);
    im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(e.formas); await im.decode();
    x.fillStyle = '#fff'; x.fillRect(0, 0, cv.width, cv.height); x.drawImage(im, 0, 0, cv.width, cv.height);
    e.textos.forEach(a => { x.font = `${a.peso} ${a.fs * k}px Inter, system-ui, sans-serif`; x.fillStyle = a.color; x.textAlign = a.ancla === 'middle' ? 'center' : a.ancla === 'end' ? 'right' : 'left'; x.fillText(a.r, a.x * k, a.y * k); });
    return cv;
  }
  async function bajar() {
    const blob = await new Promise(async ok => (await imagen()).toBlob(ok, 'image/png')), a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = `sticker-${slugify(datos().nombre).slice(0, 50)}-${w}x${h}mm.png`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  async function elegir(e) {
    elegido = e; copias = 1; pintar(); window.scrollTo(0, 0);
    await Promise.all([document.fonts?.load('900 20px Inter').catch(() => {}), cargarLogo().catch(() => {}), cargarEscena(e)]);
    if (elegido === e) pintar();
  }
  function abrir(id) {
    estilo = localStorage.getItem('et_estilo') === 'color' ? 'color' : 'negro';
    const p = typeof id === 'number' && state.products.find(x => x.id === id);
    if (p) return elegir({ p });
    pintar();
  }
  document.addEventListener('DOMContentLoaded', () => {
    $('et-buscar').addEventListener('input', e => { busca = e.target.value; pintarBusqueda(); });
    $('et-elegir').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.c) { cuales = b.dataset.c; pintar(); } if (b.dataset.f) { tipo = b.dataset.f === 'clips' ? 'insumos' : 'uso'; elegir({ familia: b.dataset.f }); } if (b.dataset.p) elegir({ p: state.products.find(p => p.id === Number(b.dataset.p)) }); });
    $('et-otro').addEventListener('click', () => { elegido = null; pintar(); window.scrollTo(0, 0); });
    $('et-tipos').addEventListener('click', e => { const b = e.target.closest('[data-t]'); if (b) { tipo = b.dataset.t; pintar(); } });
    $('et-color').addEventListener('change', e => { estilo = e.target.checked ? 'color' : 'negro'; localStorage.setItem('et_estilo', estilo); pintar(); });
    $('et-tam').addEventListener('change', e => {
      if (e.target.value !== 'otra') [w, h] = e.target.value.split('x').map(Number);
      else { const m = /(\d+)\D+(\d+)/.exec(prompt('Ancho y alto en milímetros. Por ejemplo: 57 x 32') || ''); if (m && [m[1], m[2]].every(n => n >= 15 && n <= 300)) [w, h] = [Number(m[1]), Number(m[2])]; else if (m) toast('Entre 15 y 300 milímetros', true); }
      guardar(); pintar();
    });
    $('et-copias').addEventListener('input', e => { copias = Number(e.target.value.replace(/\D/g, '')) || 1; pintarBoton(); });
    $('et-menos').addEventListener('click', () => { copias = Math.max(1, copias - 1); $('et-copias').value = copias; pintarBoton(); });
    $('et-mas').addEventListener('click', () => { copias = Math.min(500, copias + 1); $('et-copias').value = copias; pintarBoton(); });
    $('et-imprimir').addEventListener('click', imprimir);
    $('et-bajar').addEventListener('click', bajar);
  });
  return { abrir, imagen, _probar: async (e, t, s, an, al) => { elegido = e; tipo = t; estilo = s; w = an; h = al; await cargarLogo(); await cargarEscena(e); return { ...dibujar(), datos: datos() }; } };
})();
