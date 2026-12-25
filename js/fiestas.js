/* EBTOOLS — adornos de las fiestas: guirnalda de Navidad y, después, la de Año Nuevo.
   Cuelgan de la barra de arriba mientras se está al comienzo de la página y se guardan al bajar, así nunca tapan nada.
   Se prenden y se apagan solas (hora de Argentina): Navidad hasta el 27 de diciembre inclusive, Año Nuevo del 30 de diciembre al 3 de enero inclusive.
   Fuera de esas fechas este archivo no hace nada. Para ver la de Año Nuevo antes: ebtools.com.ar/?fiestas=2027 */
(function () {
  'use strict';
  var dia = function (d) { return Date.parse(d + 'T00:00:00-03:00'); }, HOY = Date.now();
  var ver = /[?&]fiestas=2027\b/.test(location.search);
  var ANIO = ver || (HOY >= dia('2026-12-30') && HOY < dia('2027-01-04'));
  var FIN = dia(ANIO ? '2027-01-04' : '2026-12-28');
  if (!ANIO && HOY >= FIN) return;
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
    '.nv-f{margin:0;padding:18px 5%;text-align:center;font-size:.9rem;font-weight:600;color:' + (ANIO ? '#a34a08' : '#2f5d46') + '}' +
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
  /* Año Nuevo: hilo dorado con destellos, estrellas y los cuadraditos del logo; el 2027 cuelga en el medio */
  var ORO = '#e3a72f', NARANJA = '#ff8a1f';
  function estrella(r) {
    for (var p = '', i = 0; i < 10; i++) { var q = i % 2 ? r * .45 : r, a = Math.PI * (i / 5 - .5); p += (i ? 'L' : 'M') + (q * Math.cos(a)).toFixed(1) + ' ' + (q * Math.sin(a)).toFixed(1); }
    return p + 'Z';
  }
  var DESTELLO = 'M0-6Q.9-.9 6 0 .9 .9 0 6-.9 .9-6 0-.9-.9 0-6Z', ROMBO = 'M0-4L4 0 0 4-4 0Z', ESTRELLA = estrella(5.6);
  /* [figura, color, largo del hilo] de cada colgante del tramo */
  var COLGANTES = [[DESTELLO, ORO, 4], [ROMBO, NARANJA, 7], [ESTRELLA, ORO, 5], [ROMBO, '#ffb901', 7], [DESTELLO, NARANJA, 4]];
  function estallido(x) {
    var r = [-75, -50, -25, 0, 25, 50, 75].map(function (g, i) { return '<g transform="rotate(' + g + ')"><path d="M0 4V' + (i % 2 ? 12 : 9) + '"/>' + (i % 2 ? '<circle cy="15" r="1.1" fill="' + NARANJA + '" stroke="none"/>' : '') + '</g>'; }).join('');
    return '<g transform="translate(' + x.toFixed(1) + ' 0)" stroke="' + ORO + '" stroke-width="1.5" stroke-linecap="round">' + r + '</g>';
  }
  function dibujarAnio(w) {
    var n = Math.max(3, Math.round(w / 210)); if (n % 2 === 0) n++;  // impar: así el 2027 queda justo en el medio
    var paso = w / n, chico = w < 600, comba = chico ? 18 : 30, hilo = '', cosas = '', k = 0;
    function colgar(x0, t, largo, que) {
      var x = x0 + paso * t, y = 2 * comba * t * (1 - t);
      hilo += 'M' + x.toFixed(1) + ' ' + y.toFixed(1) + 'v' + largo;
      cosas += '<g transform="translate(' + x.toFixed(1) + ' ' + (y + largo).toFixed(1) + ')">' + que + '</g>';
    }
    for (var i = 0; i < n; i++) {
      var x0 = i * paso, medio = i === (n - 1) / 2;
      hilo += 'M' + x0.toFixed(1) + ' 0Q' + (x0 + paso / 2).toFixed(1) + ' ' + comba + ' ' + (x0 + paso).toFixed(1) + ' 0';
      COLGANTES.forEach(function (c, j) {
        if (medio && j && j < 4) return;
        colgar(x0, (j + 1) / 6, c[2], '<path class="nv-l' + TURNO[k++ % 3] + '" d="' + c[0] + '" transform="translate(0 ' + (c[0] === ROMBO ? 4 : 5) + ')" fill="' + c[1] + '"/>');
      });
      if (medio) '2027'.split('').forEach(function (d, j) { colgar(x0, .5 + (j - 1.5) * (chico ? 12 : 15) / paso, chico ? 2 : 3, '<text y="' + (chico ? 10.5 : 13) + '" text-anchor="middle" font-family="Inter,Arial,sans-serif" font-size="' + (chico ? 13 : 17) + '" font-weight="800" fill="' + (j < 3 ? '#16181c' : '#f47b20') + '">' + d + '</text>'); });
      if (i) cosas += estallido(x0);
    }
    caja.innerHTML = '<svg width="' + w + '" height="34" viewBox="0 0 ' + w + ' 34"><path d="' + hilo + '" fill="none" stroke="#b98d3a" stroke-width="1"/>' + cosas + '</svg>';
  }
  function dibujar() {
    var w = barra.clientWidth; if (!w) return;
    if (ANIO) return dibujarAnio(w);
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
    f.className = 'nv-f'; f.textContent = (ANIO ? 'Feliz 2027' : 'Felices fiestas') + ' de parte de todo EBTOOLS.';
    pie.parentNode.insertBefore(f, pie);
  }
  /* si alguien deja la página abierta esa noche, se guarda igual */
  if (!ver && FIN - Date.now() < 86400000) setTimeout(function () { caja.remove(); document.querySelectorAll('.nv-f').forEach(function (x) { x.remove(); }); }, FIN - Date.now());
})();
