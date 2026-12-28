/* EBTOOLS — "Cómo se usa" de cada ficha: el dibujo 3D (o el video real) grande, y los pasos que avanzan solos.
   Los pasos ya vienen escritos en la página (scripts/usar.py): esto solo los hace andar. */
window.Usar = function (s) {
  'use strict';
  var esc = s.querySelector('.escena'), lista = s.querySelector('.pasos'), ps = [].slice.call(lista.children);
  var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches, ancho = matchMedia('(min-width: 881px) and (min-height: 501px)');
  var i = 0, solo = !quieto, visto = false, empezo = false, capa = esc.querySelector('.capa'), vid = null, reloj = 0, proximo = null, moviendo = 0;
  s.classList.add('viva');
  // qué hacer en cada momento, escrito sobre el dibujo mientras anda
  var dice = document.createElement('p'); dice.className = 'dice'; dice.setAttribute('aria-hidden', 'true'); esc.appendChild(dice);
  function decir(v, c, f, r) {
    var ya = -1;
    dice.innerHTML = '<i></i>'.repeat(f.length) + '<span></span>';
    (function mira() {
      if (capa !== c) return;
      var t = v.duration ? (v.currentTime / v.duration - r[0]) / (r[1] - r[0]) : 0, n = 0;
      f.forEach(function (x, k) { if (t >= x[0]) n = k; });
      if (n !== ya) {
        ya = n; dice.lastChild.textContent = f[n][1]; dice.lastChild.style.animation = 'none'; void dice.offsetWidth; dice.lastChild.style.animation = '';
        [].forEach.call(dice.querySelectorAll('i'), function (o, k) { o.className = k <= n ? 'ya' : ''; });
      }
      requestAnimationFrame(mira);
    })();
  }

  /* ---------- el escenario ---------- */
  function mostrar(n) {
    var p = ps[n], d = p.dataset, c = document.createElement('div'), v = null, listo = false, r = d.r ? d.r.split(',').map(Number) : [0, 1];
    c.className = 'capa ' + (d.t === '3d' ? 'd3' : d.t === 'clip' ? 'clip real' : d.t);
    c.style.setProperty('--p', 'url(' + d.p + ')');
    if (d.v && !quieto) {
      v = document.createElement('video');
      v.muted = true; v.playsInline = true; v.setAttribute('playsinline', ''); v.preload = 'auto'; v.poster = d.p; v.src = d.v; v.setAttribute('aria-hidden', 'true');
      c.appendChild(v);
    } else {
      var im = document.createElement('img'); im.src = d.p; im.alt = ''; c.appendChild(im);
    }
    capa = c; vid = v; clearTimeout(reloj); esc.classList.remove('tocar'); s.classList.remove('pausa');
    esc.insertBefore(c, esc.firstChild);
    function dura() { return (v.duration || 3.4) * (r[1] - r[0]); }
    function fin() { if (capa !== c || v.seeking) return; if (solo) return sigue(); v.currentTime = r[0] * v.duration; barra(p, dura()); andar(v); }
    function entrar() {
      if (listo || capa !== c) return;
      listo = true;
      if (d.t === 'foto' && !sobreBlanco(c.firstChild)) c.classList.add('real');
      s.style.setProperty('--f', d.f);
      c.classList.add('on');
      dice.classList.toggle('on', !!(v && d.c)); if (v && d.c) decir(v, c, JSON.parse(d.c), r);
      // se van todas las de antes, también las que no llegaron a cargar: si no, la primera foto queda tapando
      [].slice.call(esc.querySelectorAll('.capa')).forEach(function (o) { if (o !== c) { o.classList.remove('on'); setTimeout(function () { o.remove(); }, 420); } });
      barra(p, v ? dura() : 4.4);
      if (v) { if (visto) andar(v); } else if (solo && visto) reloj = setTimeout(sigue, 4400);
    }
    if (v) {
      // algunos pasos muestran solo una parte del dibujo principal
      if (r[0]) { v.addEventListener('loadedmetadata', function () { v.currentTime = r[0] * v.duration; }); v.addEventListener('seeked', entrar); } else v.addEventListener('loadeddata', entrar);
      v.addEventListener('error', entrar); v.addEventListener('ended', fin);
      if (r[1] < 1) v.addEventListener('timeupdate', function () { if (v.duration && v.currentTime >= r[1] * v.duration) fin(); });
    } else { var f = c.firstChild; if (f.complete && f.naturalWidth) entrar(); else { f.onload = f.onerror = entrar; } }
    setTimeout(entrar, 1500);  // con mala señal, igual se ve la foto fija
    // el que sigue se va bajando mientras se mira este
    var q = ps[(n + 1) % ps.length].dataset.v;
    if (q && !quieto && visto) { proximo = document.createElement('video'); proximo.muted = true; proximo.preload = 'auto'; proximo.src = q; }
  }
  /* ¿la foto es de producto, sobre fondo blanco? Se mira el borde, en chiquito */
  function sobreBlanco(im) {
    try {
      var N = 12, t = document.createElement('canvas'), x = t.getContext('2d'), claros = 0, total = 0;
      t.width = t.height = N; x.drawImage(im, 0, 0, N, N);
      var q = x.getImageData(0, 0, N, N).data;
      for (var f = 0; f < N; f++) for (var g = 0; g < N; g++) if (!f || !g || f === N - 1 || g === N - 1) { var k = (f * N + g) * 4; total++; if (Math.min(q[k], q[k + 1], q[k + 2]) > 236) claros++; }
      return claros > total * .6;
    } catch (e) { return true; }
  }
  function andar(v) { var r = v.play(); if (r && r.catch) r.catch(function () { esc.classList.add('tocar'); }); }
  function barra(p, seg) { p.style.setProperty('--d', (seg || 3.4) + 's'); p.classList.remove('corre'); void p.offsetWidth; if (visto && !quieto) p.classList.add('corre'); }
  function sigue() { if (solo && visto) ir((i + 1) % ps.length, true); }

  /* ---------- los pasos ---------- */
  function ir(n, propio) {
    if (!propio) solo = false;
    ps[i].classList.remove('ya', 'corre'); ps[i].firstChild.removeAttribute('aria-current');
    i = n;
    ps[i].classList.add('ya'); ps[i].firstChild.setAttribute('aria-current', 'step');
    mostrar(i);
    if (!ancho.matches) acercar(ps[i]);
  }
  function acercar(p) {
    var x = p.offsetLeft - (lista.clientWidth - p.offsetWidth) / 2;
    if (Math.abs(lista.scrollLeft - x) < 8) return;
    moviendo = Date.now(); lista.scrollTo({ left: x, behavior: quieto ? 'auto' : 'smooth' });
  }
  ps.forEach(function (p, n) { p.addEventListener('click', function () { if (n !== i || solo) { if (n === i) { solo = false; return; } ir(n); } }); });
  // en el celular se pasan con el dedo, como fotos
  var espera;
  lista.addEventListener('scroll', function () {
    if (ancho.matches || Date.now() - moviendo < 700) return;
    clearTimeout(espera);
    espera = setTimeout(function () {
      var m = lista.scrollLeft + lista.clientWidth / 2, n = 0, menor = 1e9;
      ps.forEach(function (p, k) { var d = Math.abs(p.offsetLeft + p.offsetWidth / 2 - m); if (d < menor) { menor = d; n = k; } });
      if (n !== i) ir(n);
    }, 90);
  }, { passive: true });
  lista.addEventListener('touchstart', function () { solo = false; }, { passive: true });
  ps[0].classList.add('ya'); ps[0].firstChild.setAttribute('aria-current', 'step');

  /* ---------- solo anda mientras se ve ---------- */
  new IntersectionObserver(function (es) {
    visto = es[es.length - 1].isIntersecting;
    if (visto && !empezo) { empezo = true; mostrar(i); return; }
    if (vid) { if (visto) { if (!s.classList.contains('pausa')) andar(vid); ps[i].classList.add('corre'); } else { vid.pause(); ps[i].classList.remove('corre'); } }
    else if (empezo) { clearTimeout(reloj); if (visto && solo) reloj = setTimeout(sigue, 4400); }
  }, { threshold: .25 }).observe(esc);
  // tocarlo lo frena, para mirar tranquilo; otra vez, y sigue
  esc.addEventListener('click', function () { if (!vid) return; var p = !vid.paused; esc.classList.toggle('tocar', p); s.classList.toggle('pausa', p); if (p) vid.pause(); else vid.play(); });
};
if (document.getElementById('como-se-usa')) window.Usar(document.getElementById('como-se-usa'));
