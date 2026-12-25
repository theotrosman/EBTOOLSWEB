/* EBTOOLS — fotos de productos: que todas se vean del mismo tamaño, sobre el mismo fondo, y qué se muestra mientras cargan.
   1. Encuadre: cada foto viene con distinto aire alrededor. Acá se busca dónde está el producto y se lo agranda y centra hasta llenar su lugar.
      No corta el producto ni toca el archivo: es solo cómo se muestra, así que sirve también para las que se carguen después.
   2. Carga: marca la caja con .cargando y titilan los cuatro cuadrados del logo (el dibujo está en css/chrome.css).
      Las tarjetas del catálogo de la portada (.product-img-wrap) se marcan solas desde main.js con .img-loaded. */
(function () {
  'use strict';

  /* ---------- encuadre ---------- */
  // cajas que recortan lo que sobra; en las otras, la caja es la misma foto y se recorta con clip-path
  var MARCOS = '.product-img-wrap, .modal-img-side, .hero-cat-img, .ph, .gallery-thumb:not(.gallery-thumb--yt), .mini button, .visor-foto, .visor-minis button, .carousel-slide:not(.carousel-slide--yt)';
  var SOLAS = '.card img, .related-card img, .cat-fotos img';
  var AIRE = .08, TOPE = 2.4, LADO = 96;  // margen alrededor del producto, cuánto se agranda como mucho y en qué tamaño se analiza
  var tela = document.createElement('canvas').getContext('2d', { willReadFrequently: true });

  /** Desde dónde y hasta dónde hay algo. Una mota o una raya finita, separada del resto, es suciedad de la foto y no cuenta. */
  function tramo(v) {
    var n = v.length, hay = function (i) { return i >= 0 && i < n && v[i] >= 2; };
    function punta(i, paso) {
      while (i >= 0 && i < n) {
        if (!hay(i)) { i += paso; continue; }
        var k = i; while (hay(k)) k += paso;
        if (Math.abs(k - i) > 2 || hay(k + paso) || hay(k + 2 * paso)) return i;
        i = k;
      }
      return -1;
    }
    var a = punta(0, 1), b = punta(n - 1, -1);
    return a < 0 || b < a ? null : [a / n, (b + 1) / n];
  }

  /** Dónde está el producto en la foto (fracciones de 0 a 1) y cuánto aclarar para que el fondo quede blanco. null si no se puede leer. */
  function analizar(img) {
    var e = LADO / Math.max(img.naturalWidth, img.naturalHeight), w = Math.max(4, Math.round(img.naturalWidth * e)), h = Math.max(4, Math.round(img.naturalHeight * e)), d, x, y, k;
    tela.canvas.width = w; tela.canvas.height = h;
    tela.fillStyle = '#fff'; tela.fillRect(0, 0, w, h); tela.drawImage(img, 0, 0, w, h);
    try { d = tela.getImageData(0, 0, w, h).data; } catch (_) { return null; }  // foto de otro sitio que no deja leerla
    var borde = [];
    for (y = 0; y < h; y++) for (x = 0; x < w; x++) if (y < 2 || x < 2 || y >= h - 2 || x >= w - 2) { k = (y * w + x) * 4; borde.push([d[k], d[k + 1], d[k + 2]]); }
    var orden = function (a, b) { return a - b; };
    var fondo = [0, 1, 2].map(function (c) { return borde.map(function (p) { return p[c]; }).sort(orden)[borde.length >> 1]; });
    var lejos = function (r, g, b) { return Math.max(Math.abs(r - fondo[0]), Math.abs(g - fondo[1]), Math.abs(b - fondo[2])) >= 22; };
    var parejo = borde.filter(function (p) { return !lejos(p[0], p[1], p[2]); }).length / borde.length;
    if (parejo < .5 || Math.min.apply(null, fondo) < 215) return { escena: true };  // foto con ambiente: no hay fondo para sacar
    var filas = new Uint16Array(h), cols = new Uint16Array(w);
    for (y = 0; y < h; y++) for (x = 0; x < w; x++) { k = (y * w + x) * 4; if (lejos(d[k], d[k + 1], d[k + 2])) { filas[y]++; cols[x]++; } }
    var tx = tramo(cols), ty = tramo(filas), claros = borde.map(function (p) { return Math.min(p[0], p[1], p[2]); }).sort(orden);
    if (!tx || !ty) return null;
    return { x0: tx[0], x1: tx[1], y0: ty[0], y1: ty[1], luz: Math.min(1.12, 255 / Math.max(1, claros[Math.floor(claros.length * .1)])), casi: Math.min.apply(null, fondo) < 253 };
  }

  function encuadrar(img) {
    var marco = img.closest && img.closest(MARCOS), sola = !marco && img.matches(SOLAS);
    if ((!marco && !sola) || !img.complete || !img.naturalWidth) return;
    var src = img.currentSrc || img.src;
    if (img._src !== src) { img._src = src; img._info = analizar(img); ver.observe(img); }
    var f = img._info, s = img.style;
    s.scale = s.translate = s.clipPath = s.filter = s.objectFit = s.padding = '';
    if (!f) return;
    var iw = img.offsetWidth, ih = img.offsetHeight, bw = sola ? iw : marco.clientWidth, bh = sola ? ih : marco.clientHeight;
    if (!iw || !ih || !bw || !bh) return;  // todavía no se ve: cuando tenga tamaño avisa el ResizeObserver
    var c = getComputedStyle(img), pl = parseFloat(c.paddingLeft), pt = parseFloat(c.paddingTop), cw = iw - pl - parseFloat(c.paddingRight), ch = ih - pt - parseFloat(c.paddingBottom);
    var prop = img.naturalWidth / img.naturalHeight;
    if (f.escena) { if (!img.closest('.visor-foto') && Math.abs(Math.log(prop / (bw / bh))) < .45) { s.objectFit = 'cover'; s.padding = '0'; } return; }
    // la foto tal como la dibuja object-fit: contain, y adentro el producto (todo medido desde la esquina de la caja)
    var ox = sola ? 0 : img.offsetLeft, oy = sola ? 0 : img.offsetTop, fw = Math.min(cw, ch * prop), fh = fw / prop;
    var fx = ox + pl + (cw - fw) / 2, fy = oy + pt + (ch - fh) / 2, pw = (f.x1 - f.x0) * fw, ph = (f.y1 - f.y0) * fh;
    var aire = Math.min(bw, bh) * (img.closest('.cat-fotos') ? .02 : AIRE);
    var z = Math.max(1, Math.min(TOPE, (bw - 2 * aire) / pw, (bh - 2 * aire) / ph));
    var mx = ox + iw / 2, my = oy + ih / 2;  // scale crece desde el centro de la foto
    var tx = bw / 2 - mx - z * (fx + (f.x0 + f.x1) / 2 * fw - mx), ty = bh / 2 - my - z * (fy + (f.y0 + f.y1) / 2 * fh - my);
    s.scale = z.toFixed(4); s.translate = (tx / iw * 100).toFixed(2) + '% ' + (ty / ih * 100).toFixed(2) + '%';
    if (f.casi) s.filter = 'brightness(' + f.luz.toFixed(3) + ')';  // fondo gris clarito: a blanco, como las demás
    if (sola) {
      var iz = Math.max(0, mx - (mx + tx) / z), ar = Math.max(0, my - (my + ty) / z), de = Math.max(0, iw - iz - iw / z), ab = Math.max(0, ih - ar - ih / z);
      s.clipPath = 'inset(' + [ar / ih, de / iw, ab / ih, iz / iw].map(function (n) { return (n * 100).toFixed(2) + '%'; }).join(' ') + ')';
    }
  }
  var ver = new ResizeObserver(function (l) { l.forEach(function (x) { encuadrar(x.target); }); });

  /* ---------- carga ---------- */
  var CAJAS = '.ph, .visor-foto, .card, .related-card, .modal-img-side, .carousel-slide:not(.carousel-slide--yt):not(.carousel-slide--vid)';
  function marcar(img, cargando) {
    var caja = img.closest && img.closest(CAJAS);
    if (caja) caja.classList.toggle('cargando', cargando);
  }
  function mirar(img) {
    var falta = !!img.getAttribute('src') && !img.complete;
    if (!falta) encuadrar(img);
    marcar(img, falta);
  }
  function revisar(n) {
    if (n.nodeType !== 1) return;
    if (n.tagName === 'IMG') mirar(n); else n.querySelectorAll('img').forEach(mirar);
  }
  // primero se encuadra y recién después se muestra: nunca se ve el salto
  document.addEventListener('load', function (e) { if (e.target.tagName === 'IMG') { encuadrar(e.target); marcar(e.target, false); } }, true);
  document.addEventListener('error', function (e) { if (e.target.tagName === 'IMG') marcar(e.target, false); }, true);
  // fotos que se agregan o cambian después: catálogo, galería, vista rápida
  new MutationObserver(function (cambios) {
    cambios.forEach(function (c) { if (c.type === 'attributes') { if (c.target.tagName === 'IMG') mirar(c.target); } else c.addedNodes.forEach(revisar); });
  }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['src'] });
  revisar(document.body);
})();
