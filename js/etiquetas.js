/* ===== EBTOOLS — ETIQUETAS =====
   Se elige un producto (o una familia, como todos los clips), qué dice el sticker y el tamaño, y se imprime.
   La etiqueta es un dibujo en milímetros y tiene dos estilos: a color, con la foto en el medio del QR, para lo que ve el cliente
   (imprenta o impresora color), y en negro, para las impresoras de etiquetas térmicas, que no hacen otro color. */
const Etiquetas = (() => {
  const TAMANOS = ['50x25', '50x30', '60x40', '60x60', '80x50', '80x80', '100x50', '100x100', '100x150'], NARANJA = '#F47B20', TINTA = '#16181c';
  const TIPOS = { uso: ['¿Cómo se usa?', 'Cómo se usa', 'Para pegar en la máquina'], insumos: ['¿Te faltan insumos?', 'Pedir más', 'Para pegar en la caja'] };
  let elegido = null, tipo = 'uso', estilo = 'color', fotos = new Map(), w = 50, h = 25, copias = 1, busca = '', cuales = 'uno';
  const lienzo = document.createElement('canvas').getContext('2d');
  const ancho = (t, fs, peso) => { lienzo.font = `${peso} 100px Inter, system-ui, sans-serif`; return lienzo.measureText(t).width / 100 * fs * 1.03; };
  const plano = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

  /** La letra más grande con la que el texto entra en ese lugar, y cómo queda partido. */
  function entra(texto, an, al, peso, max, min = 1.6, corta = true) {
    for (let fs = max; ; fs -= .2) {
      const ren = []; let r = '';
      for (const p of texto.split(/\s+/)) { if (r && ancho(r + ' ' + p, fs, peso) > an) { ren.push(r); r = p; } else r = r ? r + ' ' + p : p; }
      ren.push(r);
      const cabe = ren.length * fs * 1.14 <= al && ren.every(x => ancho(x, fs, peso) <= an);
      if (cabe) return { fs, ren };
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

  function datos() {
    const e = elegido, f = e.familia && Usos.FAMILIAS[e.familia], p = e.p, codigo = e.familia || p.id, propio = p && Usos.esInsumo(p), clip = p ? Usos.tipo(p) === 'clips' : e.familia === 'clips';
    const sigla = p ? (/\b(C50\d|HR23|A-?\d{2}|N° \d+)\b/i.exec(p.name + ' ' + (p.short || '')) || [])[1] || '' : '';
    const k = p && Usos.corto(p);
    return { nombre: f ? f.nombre : p.name, sigla, clip, corto: k, foto: fotos.get(p ? p.id : e.familia) || '', url: Usos.link(codigo, tipo === 'insumos' && !propio && !f),
      titulo: clip && tipo === 'insumos' ? '¿Es tu última caja de clips?' : TIPOS[tipo][0],
      pie: tipo === 'insumos' ? 'Escaneá y pedí más' : tipo === 'uso' ? 'Escaneá y mirá cómo' : '' };
  }
  /** El QR mide un número justo de puntos de la impresora (8 por milímetro), para que los bordes salgan nítidos. */
  function qr(url, lado) { const m = QR.matriz(url), u = Math.max(.125, Math.floor(lado / m.length * 8) / 8); return { u, lado: u * m.length, en: (x, y) => `<path transform="translate(${x.toFixed(3)} ${y.toFixed(3)}) scale(${u})" d="${QR.trazo(m)}"/>` }; }
  /** El logo, con las letras en el color que haga falta. Mide `al` de alto; devuelve también el ancho. */
  let LOGO = null;
  async function cargarLogo() {
    if (LOGO) return;
    const x = new DOMParser().parseFromString(await (await fetch('/assets/logo-ebtools.svg')).text(), 'image/svg+xml');
    LOGO = [...x.querySelectorAll('path')].map(q => [q.getAttribute('fill'), q.getAttribute('d')]);
  }
  const logo = (x, y, al, letra, soloDibujo) => `<g transform="translate(${x.toFixed(2)} ${y.toFixed(2)}) scale(${(al / 300).toFixed(5)})">${(LOGO || []).slice(0, soloDibujo ? 4 : 9).map(([c, q]) => `<path fill="${c === '#0a0a0a' ? letra : c}" fill-rule="evenodd" d="${q}"/>`).join('')}</g>`;
  const LARGO_LOGO = 1461 / 300;
  /** La foto del producto como dato, para que también salga al imprimir y al descargar. Fondo blanco y cuadrada. */
  async function cargarFoto(clave, p) {
    if (fotos.has(clave) || !p?.img) return;
    try {
      const b = await createImageBitmap(await (await fetch(mini(p.img, 500))).blob()), n = 500, cv = document.createElement('canvas'), x = cv.getContext('2d', { willReadFrequently: true });
      // las fotos traen mucho borde blanco: se busca dónde está el producto y se agranda eso
      cv.width = b.width; cv.height = b.height; x.fillStyle = '#fff'; x.fillRect(0, 0, b.width, b.height); x.drawImage(b, 0, 0);
      const q = x.getImageData(0, 0, b.width, b.height).data; let x1 = b.width, y1 = b.height, x2 = 0, y2 = 0;
      for (let i = 0; i < q.length; i += 4) if (q[i] < 238 || q[i + 1] < 238 || q[i + 2] < 238) { const c = i / 4 % b.width, r = Math.floor(i / 4 / b.width); if (c < x1) x1 = c; if (c > x2) x2 = c; if (r < y1) y1 = r; if (r > y2) y2 = r; }
      if (x2 <= x1 || y2 <= y1) { x1 = y1 = 0; x2 = b.width - 1; y2 = b.height - 1; }
      const an = x2 - x1 + 1, al = y2 - y1 + 1, k = n / Math.max(an, al);
      cv.width = cv.height = n; x.fillStyle = '#fff'; x.fillRect(0, 0, n, n); x.drawImage(b, x1, y1, an, al, (n - an * k) / 2, (n - al * k) / 2, an * k, al * k);
      fotos.set(clave, cv.toDataURL('image/png'));
    } catch (_) { /* sin la foto queda el dibujo del logo */ }
  }
  const redondo = (x, y, an, al, r, color) => `<rect x="${x.toFixed(2)}" y="${y.toFixed(2)}" width="${an.toFixed(2)}" height="${al.toFixed(2)}" rx="${r.toFixed(2)}" fill="${color}"/>`;
  /** Placa blanca con el QR de puntas redondeadas y la foto en el medio. */
  function placa(d, x, y, lado) {
    const m = QR.matriz(d.url, 'Q'), n = m.length, hueco = Math.round(n * .24) | 1, borde = lado * .07, u = (lado - borde * 2) / n, q = QR.lindo(m, hueco), g = hueco * u, c0 = lado / 2 - g / 2, f = g * .94;
    return { u, s: redondo(x, y, lado, lado, lado * .075, '#fff') + `<g transform="translate(${(x + borde).toFixed(3)} ${(y + borde).toFixed(3)}) scale(${u.toFixed(5)})" fill="${TINTA}"><path d="${q.puntos}"/><path fill-rule="evenodd" d="${q.marcos}"/><path fill="#a8500c" d="${q.centros}"/></g>`
      + (d.foto ? `<image x="${(x + c0 + (g - f) / 2).toFixed(3)}" y="${(y + c0 + (g - f) / 2).toFixed(3)}" width="${f.toFixed(3)}" height="${f.toFixed(3)}" href="${d.foto}"/>` : logo(x + c0 + g * .12, y + c0 + g * .12, g * .76, TINTA, true)) };
  }
  function aColor(d) {
    const pedir = tipo === 'insumos', fondo = pedir ? NARANJA : TINTA, tinta = pedir ? TINTA : '#fff', titulo = d.titulo, pie = pedir ? (d.clip ? 'Escaneá para no quedarte sin' : 'Escaneá y pedí por WhatsApp') : 'Escaneá y mirá la guía de uso';
    /** Título, QR y pie, uno abajo del otro, adentro de una columna. */
    const columna = (x0, an, conLogo) => {
      const m = Math.min(an, h) * .06, g = m * .7, T = h * (h > an * 1.2 ? .17 : .19), F = h * .085, L = conLogo ? h * .085 : 0, lado = Math.min(an - m * 2, h - m * 2 - T - F - g * 2 - (L ? L + g : 0)), sobra = h - m * 2 - T - lado - F - g * 2 - (L ? L + g : 0), y = m + sobra / 2;
      const t = entra(titulo, an - m * 2, T, 900, T * .62), q = placa(d, x0 + (an - lado) / 2, y + T + g, lado), p = entra(pie, an - m * 2, F, 800, F * .8, 1.2, false);
      let s = redondo(x0, 0, an, h, 0, fondo) + letras(t, x0 + an / 2, y + (T - alto(t)) / 2, 900, tinta, 'middle') + q.s + letras(p, x0 + an / 2, y + T + g * 2 + lado + (F - alto(p)) / 2, 800, tinta, 'middle');
      if (L) { const la = L * LARGO_LOGO * .62, yl = h - m - L; s += pedir ? redondo(x0 + an / 2 - la / 2 - L * .45, yl, la + L * .9, L, L * .3, '#fff') + logo(x0 + an / 2 - la / 2, yl + L * .19, L * .62, TINTA) : logo(x0 + an / 2 - la / 2, yl + L * .19, L * .62, '#fff'); }
      return { s, u: q.u };
    };
    if (w < h * 1.25) return columna(0, w, true);
    // apaisada: a la izquierda qué es, como en la caja; a la derecha, el QR
    const pw = Math.min(h * .95, w * .5), an = w - pw, m = h * .08, b = columna(an, pw, false), k = d.corto, la = h * .15; let s = redondo(0, 0, w, h, 0, '#fff') + b.s + logo(m, m, la, TINTA);
    const caja = d.clip && k, franja = h * .15, y1 = m + la + h * .06;
    if (caja) {
      const t = entra(('Clips ' + k.para).toUpperCase(), an - m * 2, franja * .86, 800, franja * .5, 1.1); s += redondo(0, y1, an, franja, 0, NARANJA) + letras(t, m, y1 + (franja - alto(t)) / 2, 800, TINTA);
      const y2 = y1 + franja + h * .04, al = h - y2 - m, sig = k.sigla ? entra(k.sigla, (an - m * 2) * (k.trae ? .66 : 1), al, 900, al * .82) : null, cu = k.trae.replace('Caja de ', '');
      if (sig) s += letras(sig, m, y2 + (al - alto(sig)) / 2, 900, TINTA);
      if (cu) { const c1 = entra(cu, (an - m * 2) * (sig ? .32 : .9), al * .5, 900, al * (sig ? .34 : .5)), c2 = entra('unidades', (an - m * 2) * (sig ? .32 : .9), al * .3, 600, al * .2), x = sig ? an - m : m, an_ = sig ? 'end' : 'start', yc = y2 + (al - alto(c1) - alto(c2)) / 2; s += letras(c1, x, yc, 900, TINTA, an_) + letras(c2, x, yc + alto(c1), 600, '#444', an_); }
    } else {
      const nom = entra(d.nombre, an - m * 2, h * .3, 800, h * .115), yn = h - m - alto(nom), lf = Math.min(an - m * 2, yn - y1 - h * .02);
      s += (d.foto ? `<image x="${((an - lf) / 2).toFixed(2)}" y="${(y1 - h * .02).toFixed(2)}" width="${lf.toFixed(2)}" height="${lf.toFixed(2)}" href="${d.foto}"/>` : '') + letras(nom, m, yn, 800, TINTA);
    }
    return { s, u: b.u };
  }
  function dibujar() {
    textos = [];
    const d0 = datos(), atributos = `xmlns="http://www.w3.org/2000/svg" width="${w}mm" height="${h}mm" viewBox="0 0 ${w} ${h}"`;
    const r = estilo === 'color' ? aColor(d0) : enNegro(d0);
    return { modulo: r.u, formas: `<svg ${atributos}>${r.s}</svg>`, textos, svg: `<svg ${atributos} font-family="Inter, system-ui, sans-serif" style="font-variation-settings:'opsz' 32" text-rendering="geometricPrecision">${r.s}${enSvg(textos)}</svg>` };
  }
  function enNegro(d) {
    const a = Math.max(1.5, Math.min(w, h) * .055), ap = w >= h * 1.25; let s = '', q;
    if (ap) {
      q = qr(d.url, h - a * 2); const qx = w - a - q.lado, an = qx - a * 2.6;
      s += q.en(qx, (h - q.lado) / 2);
      if (d.titulo) {
        const franja = h * .56, t = entra(d.titulo, an - a * 1.6, franja - a * 1.4, 900, h * .3);
        s += `<rect x="${a}" y="${a}" width="${an}" height="${franja}" rx="${a * .8}"/>${letras(t, a * 1.8, a + (franja - alto(t)) / 2, 900, '#fff')}`;
        const pie = entra(d.pie, an, h * .13, 800, h * .115, 1.6, false), nom = entra(d.nombre, an, h - franja - a * 3.2 - alto(pie), 600, h * .1);
        s += letras(pie, a, a * 1.7 + franja, 800, '#000') + letras(nom, a, a * 2 + franja + alto(pie), 600, '#000');
      } else {
        const sig = d.sigla ? entra(d.sigla, an, h * .36, 900, h * .36) : null, y = a + (sig ? alto(sig) + a * .4 : 0), nom = entra(d.nombre, an, h - y - a * 2 - h * .11, 700, h * .17);
        s += (sig ? letras(sig, a, a, 900, '#000') : '') + letras(nom, a, y, 700, '#000') + letras(entra('EBTOOLS', an, h * .11, 900, h * .1), a, h - a - h * .115, 900, '#000');
      }
    } else {
      const cab = d.titulo || d.sigla || 'EBTOOLS', franja = h * (h > w * 1.2 ? .2 : .19), pieAl = h * (h > w * 1.2 ? .2 : .17), t = entra(cab, w - a * 4, franja - a * 1.2, 900, franja * .62);
      q = qr(d.url, Math.min(w - a * 4, h - franja - pieAl - a * 4));
      s += `<rect x="${a}" y="${a}" width="${w - a * 2}" height="${franja}" rx="${a * .7}"/>${letras(t, w / 2, a + (franja - alto(t)) / 2, 900, '#fff', 'middle')}`;
      s += q.en((w - q.lado) / 2, a + franja + (h - franja - pieAl - a * 2 - q.lado) / 2);
      const pie = d.pie ? entra(d.pie, w - a * 2, pieAl * .42, 800, pieAl * .36, 1.6, false) : null, y0 = h - a - pieAl, nom = entra(d.nombre, w - a * 2, pieAl - (pie ? alto(pie) : 0), 600, pieAl * .3);
      s += (pie ? letras(pie, w / 2, y0, 800, '#000', 'middle') : '') + letras(nom, w / 2, y0 + (pie ? alto(pie) : 0), 600, '#000', 'middle');
    }
    return { u: q.u, s: `<g shape-rendering="crispEdges">${s}</g>` };
  }

  // ---------- pantalla ----------
  const llave = () => estilo === 'color' ? 'et_tamano_color' : 'et_tamano';
  const guardar = () => localStorage.setItem(llave(), `${w}x${h}`);
  /** Cada estilo recuerda su medida: la de la impresora de etiquetas no es la del sticker a color. */
  function medida() { const g = localStorage.getItem(llave()) || ''; [w, h] = (/^\d+x\d+$/.test(g) ? g : llave() === 'et_tamano' ? '50x25' : elegido?.p && Usos.esInsumo(elegido.p) ? '100x50' : '60x60').split('x').map(Number); }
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
    await Promise.all([document.fonts?.load('900 20px Inter').catch(() => {}), cargarLogo().catch(() => {}), cargarFoto(p.id, p)]);
    const era = [elegido, tipo, estilo, w, h]; [elegido, tipo, estilo, w, h] = [{ p }, 'uso', 'color', 60, 60];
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
    $('et-negro').checked = estilo === 'negro';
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
    const p = e.p || state.products.find(x => Usos.FAMILIAS[e.familia].es(x) && x.img);
    await Promise.all([document.fonts?.load('900 20px Inter').catch(() => {}), cargarLogo().catch(() => {}), cargarFoto(e.p ? p.id : e.familia, p)]);
    if (elegido === e) pintar();
  }
  function abrir(id) {
    estilo = localStorage.getItem('et_estilo') === 'negro' ? 'negro' : 'color';
    const p = typeof id === 'number' && state.products.find(x => x.id === id);
    if (p) return elegir({ p });
    pintar();
  }
  document.addEventListener('DOMContentLoaded', () => {
    $('et-buscar').addEventListener('input', e => { busca = e.target.value; pintarBusqueda(); });
    $('et-elegir').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.c) { cuales = b.dataset.c; pintar(); } if (b.dataset.f) { tipo = b.dataset.f === 'clips' ? 'insumos' : 'uso'; elegir({ familia: b.dataset.f }); } if (b.dataset.p) elegir({ p: state.products.find(p => p.id === Number(b.dataset.p)) }); });
    $('et-otro').addEventListener('click', () => { elegido = null; pintar(); window.scrollTo(0, 0); });
    $('et-tipos').addEventListener('click', e => { const b = e.target.closest('[data-t]'); if (b) { tipo = b.dataset.t; pintar(); } });
    $('et-negro').addEventListener('change', e => { estilo = e.target.checked ? 'negro' : 'color'; localStorage.setItem('et_estilo', estilo); pintar(); });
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
  return { abrir, imagen, _probar: async (e, t, s, an, al, familia) => { elegido = e; tipo = t; estilo = s; w = an; h = al; const p = e.p || familia; await cargarLogo(); await cargarFoto(e.p ? p.id : e.familia, p); return dibujar(); } };
})();
