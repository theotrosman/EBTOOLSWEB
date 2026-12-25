/* EBTOOLS — mientras una foto de producto carga, los cuatro cuadrados del logo titilan en su lugar.
   Este archivo solo marca la caja de la foto con .cargando; el dibujo y la marca de agua están en css/chrome.css.
   Las tarjetas del catálogo de la portada (.product-img-wrap) se marcan solas desde main.js con .img-loaded. */
(function () {
  'use strict';
  var CAJAS = '.ph, .card, .related-card, .modal-img-side, .carousel-slide:not(.carousel-slide--yt):not(.carousel-slide--vid)';
  function marcar(img, cargando) {
    var caja = img.closest && img.closest(CAJAS);
    if (caja) caja.classList.toggle('cargando', cargando);
  }
  function mirar(img) { marcar(img, !!img.getAttribute('src') && !img.complete); }
  function revisar(n) {
    if (n.nodeType !== 1) return;
    if (n.tagName === 'IMG') mirar(n); else n.querySelectorAll('img').forEach(mirar);
  }
  ['load', 'error'].forEach(function (t) {
    document.addEventListener(t, function (e) { if (e.target.tagName === 'IMG') marcar(e.target, false); }, true);
  });
  // fotos que se agregan o cambian después: catálogo, galería, vista rápida
  new MutationObserver(function (cambios) {
    cambios.forEach(function (c) { if (c.type === 'attributes') { if (c.target.tagName === 'IMG') mirar(c.target); } else c.addedNodes.forEach(revisar); });
  }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['src'] });
  revisar(document.body);
})();
