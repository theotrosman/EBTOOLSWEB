/* ===== EBTOOLS — LOS INSUMOS EN 3D =====
   Lo que se ve al pedir (js/q.js): cada insumo dibujado como es de verdad, que se apila a medida que se suma y se va cuando se resta.
   Son dibujos SVG en perspectiva isométrica: x va para la derecha, y para la izquierda y z para arriba, en centímetros más o menos.
   Para un insumo nuevo alcanza con agregarlo en MODELOS; si no está, sale una caja con el logo. */
window.Pila = (() => {
  const C = .8660254, S = .5, r = n => Math.round(n * 100) / 100;
  const X = (x, y) => r((x - y) * C), Y = (x, y, z) => r((x + y) * S - z), P = (x, y, z) => X(x, y) + ' ' + Y(x, y, z);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  // cada cara del cuerpo: adentro se dibuja plano, en centímetros, desde la esquina de arriba a la izquierda
  const frente = (d, h, s) => `<g transform="matrix(${C} ${S} 0 1 ${X(0, d)} ${Y(0, d, h)})">${s}</g>`;
  const costado = (w, d, h, s) => `<g transform="matrix(${C} ${-S} 0 1 ${X(w, d)} ${Y(w, d, h)})">${s}</g>`;
  const tapa = (h, s, x = 0, y = 0) => `<g transform="matrix(${C} ${S} ${-C} ${S} ${X(x, y)} ${Y(x, y, h)})">${s}</g>`;
  const rec = (x, y, w, h, f, rx = 0, mas = '') => `<rect x="${r(x)}" y="${r(y)}" width="${r(w)}" height="${r(h)}" fill="${f}"${rx ? ` rx="${rx}"` : ''} ${mas}/>`;
  const txt = (t, x, y, fs, f = '#16181c', peso = 800, ancla = 'start') => `<text x="${r(x)}" y="${r(y)}" font-size="${fs}" font-weight="${peso}" fill="${f}" text-anchor="${ancla}">${esc(t)}</text>`;
  const logo = (x, y, al) => `<g transform="translate(${r(x)} ${r(y)}) scale(${(al / 300).toFixed(5)})"><path fill="#ff9728" d="M80.1 60L165.7 139.8L85.9 225.4L.3 145.7Z"/><path fill="#ffb901" d="M175.3.5L241.200 61.700L179.700 127.500L113.900 66.200Z"/><path fill="#ff7314" d="M197.900 135.400L263.600 196.800L202.200 262.500L136.400 201.200Z"/><path fill="#ffb901" d="M123.500 213.300L167.900 254.800L126.500 299.200L82 257.700Z"/></g>`;

  // ---------- cuerpos ----------
  const CARTON = { a: '#e2bd8b', b: '#cb9f68', c: '#a87b47' }, BLANCA = { a: '#ffffff', b: '#f0eeea', c: '#cfcbc4' };
  function caja(w, d, h, k, caras = {}) {
    const cinta = Math.min(d * .24, 2.4), raya = 'stroke="rgba(0,0,0,.16)" stroke-width=".12" fill="none"';
    return { w, d, h, s: `<path fill="${k.a}" d="M${P(0, 0, h)}L${P(w, 0, h)}L${P(w, d, h)}L${P(0, d, h)}Z"/><path fill="${k.b}" d="M${P(0, d, h)}L${P(w, d, h)}L${P(w, d, 0)}L${P(0, d, 0)}Z"/><path fill="${k.c}" d="M${P(w, d, h)}L${P(w, 0, h)}L${P(w, 0, 0)}L${P(w, d, 0)}Z"/>
      ${tapa(h, caras.tapa ?? `<path ${raya} d="M0 ${r(d / 2)}H${w}"/>${rec(0, (d - cinta) / 2, w, cinta, 'rgba(255,255,255,.34)')}`)}${frente(d, h, (caras.frente || '') + rec(0, h - .9, w, .9, 'rgba(0,0,0,.07)'))}${costado(w, d, h, (caras.tapa === undefined ? rec((d - cinta) / 2, 0, cinta, h * .3, 'rgba(255,255,255,.2)') : '') + (caras.costado || '') + rec(0, h - .9, d, .9, 'rgba(0,0,0,.09)'))}
      <path fill="none" stroke="rgba(255,255,255,.65)" stroke-width=".16" stroke-linejoin="round" d="M${P(0, d, h)}L${P(w, d, h)}L${P(w, 0, h)}M${P(w, d, h)}L${P(w, d, .2)}"/>` };
  }
  /** La etiqueta de EBTOOLS como la que viene en la caja: logo, tira naranja con el código y cuántos trae. */
  function etiqueta(x, y, w, h, sigla, trae, linea = '') {
    const m = h * .09, L = h * .24, t = h * .34, fs = Math.min(t * .84, (w - m * 3) / Math.max(3, sigla.length) * 1.65), fe = Math.min(L * .66, (w - m * 2 - L * 1.05) / 4.7);
    return rec(x, y, w, h, '#fff', .3, 'stroke="rgba(0,0,0,.12)" stroke-width=".08"') + logo(x + m, y + m, L) + txt('EBTOOLS', x + m + L * 1.05, y + m + L * .5 + fe * .36, r(fe), '#16181c', 700)
      + rec(x, y + m * 1.5 + L, w, t, '#f58a34') + txt(sigla, x + m, y + m * 1.5 + L + t * .5 + fs * .35, r(fs), '#16181c', 900) + txt(trae, x + m, y + h - m * 1.25, r(Math.min(h * .14, w * .13)), '#333', 700) + (linea ? txt(linea, x + w - m, y + h - m * 1.25, r(h * .14), '#333', 700, 'end') : '');
  }
  /** El broche dibujado, como en la etiqueta. */
  const broche = (x, y, w, h) => `<path fill="none" stroke="#8d9299" stroke-width="${r(w * .2)}" d="M${r(x)} ${r(y + h)}V${r(y)}H${r(x + w)}V${r(y + h)}"/>`;
  /** Un cilindro parado. `bandas` son líneas a distintas alturas; `arriba` se dibuja en la cara de arriba, con centro en 0. */
  function cilindro(cx, cy, rad, z0, h, lado, arriba, extra = '') {
    const rx = rad * 1.2247, ry = rad * .7071, x = X(cx, cy), y0 = Y(cx, cy, z0), y1 = Y(cx, cy, z0 + h);
    return `<path fill="${lado}" d="M${r(x - rx)} ${y1}V${y0}A${r(rx)} ${r(ry)} 0 0 0 ${r(x + rx)} ${y0}V${y1}Z"/><ellipse cx="${x}" cy="${y1}" rx="${r(rx)}" ry="${r(ry)}" fill="${arriba}"/>${extra}`;
  }
  const arco = (cx, cy, rad, z, color, g) => { const rx = rad * 1.2247, ry = rad * .7071, x = X(cx, cy), y = Y(cx, cy, z); return `<path fill="none" stroke="${color}" stroke-width="${g}" d="M${r(x - rx)} ${y}A${r(rx)} ${r(ry)} 0 0 0 ${r(x + rx)} ${y}"/>`; };

  // ---------- los insumos ----------
  /** La cuchilla y el disco de la picadora, con los agujeros a escala: así se ve la diferencia entre 4,5 y 12 mm. */
  function cuchillaDisco(mm, num) {
    const R = { 12: 3.5, 22: 4.1, 32: 5, 42: 6.500 }[num] || 5, h = 1, D = 14.5, c = R + .7, b = D - R * .8 - .6, a = mm / 20, paso = mm / 10 * 1.32; let ag = '';
    for (let f = -14; f <= 14; f++) for (let q = -14; q <= 14; q++) { const x = (q + (f & 1) / 2) * paso, y = f * paso * .866, l = Math.hypot(x, y); if (l + a < R * .9 && l - a > R * .2) ag += `<circle cx="${r(x)}" cy="${r(y)}" r="${r(a)}"/>`; }
    const e = R * .2, ala = `M${r(-e * 1.1)} ${r(-e * .5)}C${r(-e * 1.7)} ${r(-e * 2.2)} ${r(-e * .9)} ${r(-e * 3.7)} ${r(e * 1.5)} ${r(-e * 4.1)}C${r(e * .4)} ${r(-e * 3.1)} ${r(e * .5)} ${r(-e * 2)} ${r(e * 1.1)} ${r(-e * 1.1)}Z`, cruz = [0, 90, 180, 270].map(g => `<path transform="rotate(${g})" d="${ala}"/>`).join('');
    const hoja = (z, f) => tapa(z, `<g transform="translate(${r(b)} ${r(b)}) rotate(8)" fill="${f}">${cruz}<circle r="${r(e * 1.35)}"/></g>`);
    return { w: D, d: D, h: 2.2, s: `${caja(D, D, .35, { a: '#d8232a', b: '#b0161d', c: '#8d1016' }, { tapa: '' }).s}${cilindro(c, c, R, .35, h, 'url(#p-acero)', '#d9dce0')}${tapa(.35 + h, `<g transform="translate(${c} ${c})"><circle r="${r(R * .97)}" fill="url(#p-disco)"/><g fill="#2c2f34">${ag}</g></g>`)}
      ${hoja(.4, 'rgba(60,0,0,.35)')}${hoja(.9, '#6d727a')}${hoja(1.300, '#9298a0')}${hoja(1.700, 'url(#p-hoja)')}${tapa(1.700, `<rect x="${r(b - e * .7)}" y="${r(b - e * .7)}" width="${r(e * 1.4)}" height="${r(e * 1.4)}" fill="#8d1016" transform="rotate(8 ${r(b)} ${r(b)})"/>`)}` };
  }
  function rollos(n, rad, alto, color, oscuro, D = rad * 2) {
    const c = D / 2; let s = '';
    for (let i = 0; i < n; i++) s += cilindro(c, c, rad, i * alto, alto * .94, `url(#${oscuro})`, color, arco(c, c, rad, i * alto + alto * .47, 'rgba(255,255,255,.22)', .18));
    const z = n * alto - alto * .06;
    return { w: D, d: D, h: n * alto, s: s + tapa(z, `<g transform="translate(${c} ${c})"><g fill="none" stroke="rgba(0,0,0,.13)" stroke-width=".1"><circle r="${r(rad * .86)}"/><circle r="${r(rad * .74)}"/><circle r="${r(rad * .62)}"/></g><circle r="${r(rad * .46)}" fill="#cbbfa9"/><circle r="${r(rad * .33)}" fill="#6b6253"/></g>`) };
  }
  const azul = () => caja(17, 6, 4.6, { a: '#f2c230', b: '#1f62b5', c: '#174c8f' }, { tapa: rec(0, 2.100, 17, 1.800, '#e0ad18') + txt('STAPLES 604C', 8.500, 3.500, 1.300, '#fff', 700, 'middle'), frente: rec(0, 0, 17, .7, '#f2c230') + rec(0, .7, 17, .55, '#fff') + rec(0, 3.700, 17, .9, '#f2c230') + txt('604C', .8, 3.150, 1.700, '#fff', 900) + txt('10.000', 16.200, 2.950, 1.350, '#fff', 800, 'end'), costado: rec(0, 0, 6, .7, '#dcae22') + rec(0, 3.700, 6, .9, '#dcae22') });
  const blanca = (w, d, h, sigla, trae, linea) => caja(w, d, h, BLANCA, { frente: etiqueta(w * .09, h * .1, w * .82, h * .76, sigla, trae, linea) });
  const kraft = sigla => caja(24, 9, 9, CARTON, { frente: etiqueta(5.500, .9, 13, 7, sigla, sigla === 'C506' ? '4.400 clips' : '4.000 clips') + broche(1.700, 3, 2, 2.600) + broche(20.300, 3, 2, 2.600) });
  const boquilla = (x, rad, h) => cilindro(x, 5, rad * 1.7, 0, .5, 'url(#p-acero)', '#c9cdd2') + `<path fill="url(#p-acero)" d="M${r(X(x, 5) - rad * 2)} ${Y(x, 5, .5)}L${r(X(x, 5) - rad * 1.2247)} ${Y(x, 5, 2)}H${r(X(x, 5) + rad * 1.2247)}L${r(X(x, 5) + rad * 2)} ${Y(x, 5, .5)}Z"/>` + cilindro(x, 5, rad, 1.500, h, 'url(#p-acero)', '#eef0f2') + cilindro(x, 5, rad * .78, 1.500 + h, 0, 'none', '#3a3e44');
  const trazo = (d, g, c1, c2) => `<path d="${d}" fill="none" stroke="${c1}" stroke-width="${g}" stroke-linecap="round" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="${c2}" stroke-width="${r(g * .45)}" stroke-linecap="round" stroke-linejoin="round" transform="translate(-${r(g * .12)} -${r(g * .14)})"/>`;
  const MODELOS = {
    57: () => kraft('C506'), 58: () => kraft('C508'),
    61: () => blanca(8, 6, 9, 'A-16', '1.000 clips'), 154: () => blanca(8, 6, 9, 'A-16', '1.000 clips'), 155: () => blanca(8, 6, 9, 'A-20', '1.000 clips'),
    159: () => blanca(16, 11, 11, 'HR23', '10.000 clips'), 160: () => blanca(15, 9, 9, 'Tipo C', '2.500 clips', '8 mm'),
    161: () => blanca(11, 8, 11, 'Clips 711', '2.000 clips'),
    143: azul,
    158: () => { const t = rollos(10, 4.300, 1.250, '#7fd3b4', 'p-verdeagua', 9), b = azul(); return { w: 19, d: 17, h: 12.5, s: `<g transform="translate(${X(6, 0)} ${Y(6, 0, 0)})">${t.s}</g><g transform="translate(${X(1, 10.500)} ${Y(1, 10.500, 0)})">${b.s}</g>` }; },
    141: () => rollos(3, 5, 3.200, '#1f8a56', 'p-verde', 10.5),
    145: () => { const c = 4.4; return { w: 8.8, d: 8.8, h: 9.5, s: `${cilindro(c, c, 4.200, 0, 7.200, 'url(#p-pote)', '#fff')}<path fill="#2f9e4f" d="M${r(X(c, c) - 5.140)} ${Y(c, c, 2.400)}A5.144 2.970 0 0 0 ${r(X(c, c) + 5.140)} ${Y(c, c, 2.400)}V${Y(c, c, 1)}A5.144 2.970 0 0 1 ${r(X(c, c) - 5.140)} ${Y(c, c, 1)}Z"/><circle cx="${r(X(c, c) - 3)}" cy="${r(Y(c, c, 5) + 2.300)}" r="1.500" fill="#f2b01e"/><circle cx="${r(X(c, c) - 3)}" cy="${r(Y(c, c, 5) + 2.300)}" r=".6" fill="#a8500c"/>${txt('MASTIQUE', X(c, c) - 1.150, r(Y(c, c, 5) + 2.900), .95, '#1c6b34', 900)}${txt('180 g', X(c, c) - 1.150, r(Y(c, c, 5) + 4.100), .9, '#444', 700)}${cilindro(c, c, 4.400, 7.200, 1.700, 'url(#p-verde)', '#3fb868', arco(c, c, 4.400, 7.700, 'rgba(255,255,255,.35)', .18))}` }; },
    76: () => ({ w: 22, d: 10, h: 17, s: boquilla(3.500, 1.900, 14) + boquilla(9, 1.250, 14) + boquilla(14, .95, 14) + boquilla(18.500, .8, 14) }),
    98: () => { const c = 8, g = Array.from({ length: 8 }, (_, i) => Array.from({ length: 5 }, (_, j) => `<rect x="${r(-4 + i)}" y="${r(-6 + j)}" width=".78" height=".78"/>`).join('')).join(''); return { w: 16, d: 16, h: 4.5, s: cilindro(c, c, 7.800, 0, 1, 'url(#p-acero)', '#cfd3d8') + tapa(1, `<g transform="translate(${c} ${c})"><circle r="7.600" fill="url(#p-disco)"/><g fill="#33373c">${g}</g><circle r="1.400" fill="#33373c"/></g>`) + cilindro(c, c, 7.800, 3, .9, 'url(#p-acero)', '#d9dce0') + tapa(3.900, `<g transform="translate(${c} ${c})"><circle r="7.600" fill="url(#p-disco)"/><path d="M1.500 -.5L7.200 -1.300V.8L1.500 1.200Z" fill="#33373c"/><circle r="1.600" fill="#eceef0" stroke="#8b9098" stroke-width=".25"/><circle r=".7" fill="#33373c"/></g>`) }; },
    97: () => ({ w: 16, d: 8, h: 14, s: trazo(`M${P(2, 4, 2)}L${P(5, 4, 3.500)}L${P(9, 4, 12)}`, 1.700, '#7c828a', '#e6e9ec') + `<circle cx="${X(2, 4)}" cy="${Y(2, 4, 2)}" r="1.700" fill="url(#p-acero)"/><circle cx="${X(2, 4)}" cy="${Y(2, 4, 2)}" r=".8" fill="#2c2f34"/>` + trazo(`M${P(9.400, 4, 12)}L${P(14.500, 4, 12.600)}`, 2.500, '#191b1f', '#4a4f57') }),
    117: () => { let s = ''; for (let i = 0; i < 7; i++) { const x = X(5, 5), y = Y(5, 5, 1 + i * 1.1); s += `<ellipse cx="${x}" cy="${y}" rx="4.200" ry="2.400" fill="none" stroke="#17191d" stroke-width="1.050"/><path d="M${r(x - 4.2)} ${y}A4.200 2.400 0 0 0 ${r(x + 1)} ${r(y + 2.33)}" fill="none" stroke="#6a7078" stroke-width=".3" transform="translate(0 -.2)"/>`; } return { w: 10, d: 10, h: 12, s: s + trazo(`M${P(5, 1.600, 7.800)}L${P(5, 3.600, 11)}L${P(9.500, 4, 12.500)}`, 1.050, '#17191d', '#6a7078') }; },
    51: () => { let s = ''; for (let i = 0; i < 4; i++) { const x = X(10, 10), y = Y(10, 10, 1.2 + i * 2); s += `<ellipse cx="${x}" cy="${y}" rx="9" ry="5.200" fill="none" stroke="#b98a07" stroke-width="2.500"/><ellipse cx="${x}" cy="${r(y - .3)}" rx="9" ry="5.200" fill="none" stroke="#f2c21a" stroke-width="1.800"/><ellipse cx="${x}" cy="${r(y - .6)}" rx="9" ry="5.200" fill="none" stroke="#ffe27a" stroke-width=".4"/>`; } return { w: 20, d: 20, h: 10, s: s + `<g transform="translate(${r(X(10, 10) + 6)} ${r(Y(10, 10, 8) + 4)}) rotate(24)">${rec(0, -1.200, 1.600, 2.400, '#c99a3a', .2)}${rec(1.600, -1.600, 3, 3.200, 'url(#p-acero)', .3)}${rec(4.600, -1.100, 1.800, 2.200, '#9aa0a8', .2)}</g>` }; },
  };
  const hechos = new Map();
  function modelo(p) {
    if (!hechos.has(p.id)) {
      const c = Usos.corto(p), mm = Usos.tipo(p) === 'cuchilla-disco' && c.orden;
      hechos.set(p.id, mm ? cuchillaDisco(mm, Usos.numero(p)) : MODELOS[p.id] ? MODELOS[p.id]() : Usos.tipo(p) === 'clips' ? blanca(12, 9, 9, c.sigla || 'Clips', c.trae.replace('Caja de ', '') + ' clips') : caja(14, 11, 10, CARTON, { frente: logo(2, 2.200, 5) + txt('EBTOOLS', 6.800, 5.500, 1.350, '#3b2a14', 800) }));
    }
    return hechos.get(p.id);
  }
  const degrade = (id, l, v) => `<linearGradient id="${id}"${v ? ' x2="0" y2="1"' : ''}>${l.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient>`;
  const DEFS = degrade('p-acero', [[0, '#8b9098'], [.22, '#e9ebee'], [.5, '#b4b9bf'], [.78, '#f4f5f6'], [1, '#7c828a']]) + degrade('p-disco', [[0, '#eef0f2'], [.5, '#c3c7cc'], [1, '#e6e8ea']], true) + degrade('p-hoja', [[0, '#fff'], [.6, '#c9cdd2'], [1, '#eef0f2']]) + degrade('p-verde', [[0, '#0f5a35'], [.3, '#2a9c64'], [.7, '#1b7a4b'], [1, '#0b4427']])
    + degrade('p-verdeagua', [[0, '#3f9d7c'], [.3, '#8fe0c3'], [.7, '#5dbd9b'], [1, '#2f7f63']]) + degrade('p-pote', [[0, '#c9ccc9'], [.25, '#fff'], [.7, '#f1f3f1'], [1, '#b9bdb9']]) + '<filter id="p-sombra" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="1.1"/></filter>';

  /** Un insumo solo, quieto: para las tarjetas. */
  function uno(p) {
    const m = modelo(p), x0 = X(0, m.d), x1 = X(m.w, 0), y0 = Y(0, 0, m.h) - 1.5, y1 = Y(m.w, m.d, 0), a = Math.max(x1 - x0, (y1 - y0) * 1.02) + 2;
    return `<svg viewBox="${r((x0 + x1 - a) / 2)} ${r((y0 + y1 - a) / 2)} ${r(a)} ${r(a)}" font-family="Inter,system-ui,sans-serif" aria-hidden="true"><defs>${DEFS}</defs>${sombra(m, 0, 0)}${m.s}</svg>`;
  }
  const sombra = (m, x, y) => `<path fill="rgba(40,25,10,.26)" filter="url(#p-sombra)" d="M${P(x - .3, y - .3, 0)}L${P(x + m.w + 1.4, y - .3, 0)}L${P(x + m.w + 1.4, y + m.d + 1.4, 0)}L${P(x - .3, y + m.d + 1.4, 0)}Z"/>`;

  // ---------- la pila ----------
  /** El orden en que se van poniendo: para arriba primero y después para los costados, siempre apoyados en algo y sin que la pila quede flaca. */
  const ordenes = new Map();
  function orden(m, tope) {
    const k = [m.w, m.d, m.h, tope].join(); if (ordenes.has(k)) return ordenes.get(k);
    const l = [];
    for (let i = 0; i < 6; i++) for (let j = 0; j < 8; j++) for (let z = 0; z < 6; z++) l.push({ i, j, z, c: Math.max((z + 1) * m.h * 1.05, (i + 1) * m.w, (j + 1) * m.d * 1.1) });
    l.sort((a, b) => a.c - b.c || a.i - b.i || a.j - b.j || a.z - b.z);
    ordenes.set(k, l.slice(0, tope)); return ordenes.get(k);
  }
  const VW = 360, VH = 250, AIRE = .4;
  /** Una escena adentro de `el`. `poner([[producto, cantidad]…])` la lleva a esas cantidades, con lo que cae y lo que se va. */
  function escena(el, ps) {
    const tope = ps.length === 1 ? 60 : 24, id = 'm' + Math.random().toString(36).slice(2, 7);
    el.innerHTML = `<svg viewBox="0 0 ${VW} ${VH}" font-family="Inter,system-ui,sans-serif" aria-hidden="true"><defs>${DEFS}${ps.map(p => `<g id="${id}-${p.id}">${modelo(p).s}</g>`).join('')}</defs><g class="p-camara">${ps.map(() => '<g class="p-grupo"><g class="p-sombras"></g><g class="p-cosas"></g></g>').join('')}</g></svg><span class="p-mas" hidden></span>`;
    const camara = el.querySelector('.p-camara'), grupos = [...el.querySelectorAll('.p-grupo')], puestos = ps.map(() => new Map());
    const mover = (g, x, y, k = 1) => { g.style.transform = `translate(${r(x)}px,${r(y)}px) scale(${k.toFixed(4)})`; };
    return function poner(cantidades) {
      let x = 0, alto = 0, bajo = 0, sobra = 0;
      const cuales = ps.map((p, n) => { const c = cantidades[n]; sobra += Math.max(0, c - tope); return Math.min(tope, c); }), hay = cuales.some(Boolean);
      ps.forEach((p, n) => {
        const m = modelo(p), ya = puestos[n], van = orden(m, tope).slice(0, cuales[n]), quedan = new Set(van.map(c => c.i + '.' + c.j + '.' + c.z)), cosas = grupos[n].querySelector('.p-cosas');
        for (const [k, g] of ya) if (!quedan.has(k)) { ya.delete(k); g.classList.add('p-sale'); setTimeout(() => g.remove(), 200); }
        let nuevos = 0; const total = van.filter(c => !ya.has(c.i + '.' + c.j + '.' + c.z)).length, paso = Math.min(70, 700 / Math.max(1, total));
        van.forEach(c => {
          const k = c.i + '.' + c.j + '.' + c.z; if (ya.has(k)) return;
          const g = document.createElementNS('http://www.w3.org/2000/svg', 'g'), px = c.i * (m.w + AIRE), py = c.j * (m.d + AIRE);
          g.innerHTML = `<g class="p-cae" style="animation-delay:${Math.round(nuevos++ * paso)}ms"><use href="#${id}-${p.id}"/></g>`;
          g.setAttribute('transform', `translate(${X(px, py)} ${Y(px, py, c.z * m.h)})`); g.orden = c.i + c.j + c.z;
          cosas.insertBefore(g, [...cosas.children].find(o => o.orden > g.orden) || null); ya.set(k, g);  // de atrás para adelante
        });
        grupos[n].querySelector('.p-sombras').innerHTML = van.filter(c => !c.z).map(c => sombra(m, c.i * (m.w + AIRE), c.j * (m.d + AIRE))).join('');
        // cuánto ocupa este grupo, para ponerlos uno al lado del otro y acercar o alejar la cámara
        let x0 = 0, x1 = 0, y0 = 0, y1 = 0;
        van.forEach((c, i) => { const a = c.i * (m.w + AIRE), b = c.j * (m.d + AIRE), z = c.z * m.h, v = [X(a, b + m.d), X(a + m.w, b), Y(a, b, z + m.h), Y(a + m.w, b + m.d, z)]; if (!i) [x0, x1, y0, y1] = v; else { x0 = Math.min(x0, v[0]); x1 = Math.max(x1, v[1]); y0 = Math.min(y0, v[2]); y1 = Math.max(y1, v[3]); } });
        if (van.length) { mover(grupos[n], x - x0, -y1); x += x1 - x0 + 3; alto = Math.min(alto, y0 - y1); }
      });
      if (hay) {
        const an = x - 3, al = bajo - alto, k = Math.min(VW * .84 / an, VH * .84 / al, VH * .58 / modelo(ps[cuales.findIndex(Boolean)]).h, 11);
        mover(camara, (VW - an * k) / 2, VH / 2 + al * k / 2, k);
      }
      const mas = el.querySelector('.p-mas'); mas.hidden = !sobra; mas.textContent = `y ${sobra.toLocaleString('es-AR')} más`;
      el.classList.toggle('p-vacia', !hay);
    };
  }
  return { escena, uno, modelo };
})();
