/* EBTOOLS — página fija de cada producto: galería, lista de consulta y estadísticas. El contenido ya viene escrito en la página. */
(function () {
  'use strict';
  var ficha = document.getElementById('ficha'), tira = document.getElementById('tira');
  if (!ficha || !tira) return;
  var id = Number(ficha.dataset.id), nombre = ficha.dataset.nombre;

  /* ---------- estadísticas ---------- */
  window.__EB_PRODUCT_ID = id;
  if (window.EBTrack) window.EBTrack.productView(id, { meta: { source: 'page', name: nombre } });
  var q = new URLSearchParams(location.search);
  if (q.has('id')) {  // viene de un link viejo: /producto?id=N
    q.delete('id');
    history.replaceState(history.state, '', location.pathname + (String(q) ? '?' + q : '') + location.hash);
  }

  /* ---------- lista de consulta y WhatsApp ---------- */
  var sumar = ficha.querySelector('[data-consult-id]'), wa = ficha.querySelector('.btn-wa'), flota = document.querySelector('.wa-float');
  if (sumar && window.EBConsulta) {
    sumar.hidden = false;
    sumar.addEventListener('click', function () { window.EBConsulta.toggle(id, nombre); });
    window.EBConsulta.sync();
  }
  if (wa && flota) flota.href = wa.href;  // el botón flotante también pregunta por este producto

  /* ---------- galería ---------- */
  var lados = [].slice.call(tira.children), marco = tira.parentNode, cuenta = marco.querySelector('.cuenta');
  var minis = [].slice.call(ficha.querySelectorAll('.mini button')), i = 0;
  var suave = function () { return matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'; };
  function ir(n, modo) { tira.scrollTo({ left: lados[n].offsetLeft - tira.offsetLeft, behavior: modo || suave() }); }
  function ver(n) {
    i = n;
    if (cuenta) cuenta.textContent = (n + 1) + ' / ' + lados.length;
    lados.forEach(function (l, k) {
      l.classList.toggle('vista', k === n);
      var v = l.querySelector('video');
      if (v && k === n) {
        // la dirección se arma recién acá, para que los bots no se bajen los videos (ver fuente_video en scripts/prerender.py)
        if (v.dataset.video && !v.src) v.src = window.EBTOOLS_CONFIG.SUPABASE_URL + '/storage/v1/object/public/' + v.dataset.video + '#t=0.1';
        v.preload = 'metadata';
      } else if (v && !v.paused) v.pause();
    });
    minis.forEach(function (b, k) {
      if (k === n) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
      if (k === n) { var u = b.closest('.mini'); u.scrollTo({ left: b.offsetLeft - u.offsetLeft - (u.clientWidth - b.offsetWidth) / 2, behavior: suave() }); }
    });
  }
  var espera;
  tira.addEventListener('scroll', function () {
    cancelAnimationFrame(espera);
    espera = requestAnimationFrame(function () { var n = Math.round(tira.scrollLeft / tira.clientWidth); if (n !== i && lados[n]) ver(n); });
  }, { passive: true });
  minis.forEach(function (b, n) { b.addEventListener('click', function () { ir(n); }); });
  if (lados.length > 1) {
    [['ant', 'Anterior', 'M15 18l-6-6 6-6', -1], ['sig', 'Siguiente', 'M9 18l6-6-6-6', 1]].forEach(function (f) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'flecha ' + f[0]; b.setAttribute('aria-label', f[1]);
      b.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + f[2] + '"/></svg>';
      b.addEventListener('click', function () { ir((i + f[3] + lados.length) % lados.length); });
      marco.appendChild(b);
    });
  }
  ver(0);

  tira.addEventListener('click', function (e) {
    var b = e.target.closest('.yt');
    if (!b) return;
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + b.dataset.yt + '?autoplay=1&rel=0';
    f.title = 'Video de ' + nombre; f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen = true;
    var caja = document.createElement('div'); caja.className = 'yt'; caja.appendChild(f); b.replaceWith(caja);
  });

  /* ---------- fotos a pantalla completa (js/visor.js) ---------- */
  var fotos = lados.filter(function (l) { return !l.classList.contains('ph-video'); }).map(function (l) {
    var im = l.querySelector('img'), chica = im.getAttribute('src');
    return { src: im.dataset.grande || chica, chica: chica, mini: chica };
  });
  if (fotos.length && window.EBVisor) {
    window.EBVisor.boton(marco, function () {
      window.EBVisor.abrir({ fotos: fotos, nombre: nombre, indice: i < fotos.length ? i : 0, origen: function () { return marco; }, alCambiar: function (n) { ir(n, 'auto'); } });
    });
  }
})();
