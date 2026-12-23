/* EBTOOLS — guirnalda de las fiestas.
   Cuelga de la barra de arriba mientras se está al comienzo de la página y se guarda al bajar, así nunca tapa nada.
   Se apaga sola al terminar el 27 de diciembre (hora de Argentina). Después de esa fecha este archivo no hace nada. */
(function () {
  'use strict';
  var FIN = Date.parse('2026-12-28T00:00:00-03:00');
  if (Date.now() >= FIN) return;
  var barra = document.getElementById('navbar');
  if (!barra) return;

  var css = document.createElement('style');
  css.textContent =
    '.nv{position:absolute;left:0;right:0;top:100%;height:34px;overflow:hidden;pointer-events:none;transition:opacity .35s ease,transform .35s ease}' +
    '.nv svg{display:block}' +
    '.navbar.scrolled .nv,.nav-menu.open~.nv{opacity:0;transform:translateY(-8px)}' +
    /* donde el texto arranca pegado a la barra se le hace lugar, para no taparlo */
    'body.nv-aire::before,body:has(#site-banner:not([style*="none"]))::before{content:"";display:block;height:26px}' +
    '.nv-l{animation:nv-luz 4.5s ease-in-out infinite}.nv-l.b{animation-delay:-1.5s}.nv-l.c{animation-delay:-3s}' +
    '@keyframes nv-luz{0%,100%{opacity:1}50%{opacity:.5}}' +
    '.nv-f{margin:0;padding:18px 5%;text-align:center;font-size:.9rem;font-weight:600;color:#2f5d46}' +
    '@media(prefers-reduced-motion:reduce){.nv,.nv-l{animation:none;transition:none}}' +
    '@media print{.nv,.nv-f{display:none}}';
  document.head.appendChild(css);

  var LUZ = ['#f3b64c', '#b9432f', '#f3b64c', '#3f7a5a'], TURNO = ['', ' b', ' c'];
  var caja = document.createElement('div');
  caja.className = 'nv'; caja.setAttribute('aria-hidden', 'true');
  barra.appendChild(caja);
  if (!document.querySelector('.hero')) document.body.classList.add('nv-aire');

  /* Una ramita de pino donde el cable se engancha a la barra */
  function rama(x) {
    var h = [-62, -40, -20, 0, 20, 40, 62].map(function (g) { return '<path d="M0 -1V' + (11 - Math.abs(g) / 16).toFixed(1) + '" transform="rotate(' + g + ')"/>'; }).join('');
    return '<g transform="translate(' + x.toFixed(1) + ' 0)"><g stroke="#2f5d46" stroke-width="2" stroke-linecap="round">' + h + '</g><circle cx="-2.6" cy="2.6" r="2" fill="#b9432f"/><circle cx="2.4" cy="3.4" r="2" fill="#b9432f"/></g>';
  }
  function dibujar() {
    var w = barra.clientWidth; if (!w) return;
    var n = Math.max(2, Math.round(w / 210)), paso = w / n, cable = '', luces = '', ramas = '', k = 0;
    for (var i = 0; i < n; i++) {
      var x0 = i * paso;
      cable += 'M' + x0.toFixed(1) + ' 0Q' + (x0 + paso / 2).toFixed(1) + ' 30 ' + (x0 + paso).toFixed(1) + ' 0';
      for (var j = 1; j <= 5; j++) {
        var t = j / 6, x = x0 + paso * t, y = 60 * t * (1 - t);
        luces += '<g transform="translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')"><path d="M-1.6 0h3.2v3h-3.2z" fill="#3b4a42"/><path class="nv-l' + TURNO[k % 3] + '" d="M0 3c2.6 1.4 3.4 3.4 2.7 5.4C2.2 10 1 11.4 0 12.4-1 11.4-2.2 10-2.7 8.4-3.4 6.4-2.6 4.4 0 3z" fill="' + LUZ[k % 4] + '"/></g>';
        k++;
      }
      if (i) ramas += rama(x0);
    }
    caja.innerHTML = '<svg width="' + w + '" height="34" viewBox="0 0 ' + w + ' 34"><path d="' + cable + '" fill="none" stroke="#3b4a42" stroke-width="1.2"/>' + luces + ramas + '</svg>';
  }
  var espera;
  dibujar();
  window.addEventListener('resize', function () { clearTimeout(espera); espera = setTimeout(dibujar, 150); });

  var pie = document.querySelector('footer');
  if (pie) {
    var f = document.createElement('p');
    f.className = 'nv-f'; f.textContent = 'Felices fiestas de parte de todo EBTOOLS.';
    pie.parentNode.insertBefore(f, pie);
  }
  /* si alguien deja la página abierta esa noche, se guarda igual */
  if (FIN - Date.now() < 86400000) setTimeout(function () { caja.remove(); document.querySelectorAll('.nv-f').forEach(function (x) { x.remove(); }); }, FIN - Date.now());
})();
