/* EBTOOLS — "Cómo se usa" de cada ficha: el dibujo 3D (o el video real) grande, y los pasos que avanzan solos.
   Los pasos ya vienen escritos en la página (scripts/usar.py): esto solo los hace andar. */
window.Usar = function (s) {
  'use strict';
  var esc = s.querySelector('.escena'), lista = s.querySelector('.pasos'), ps = [].slice.call(lista.children);
  var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches, ancho = matchMedia('(min-width: 881px)');
  var i = 0, solo = !quieto, visto = false, empezo = false, capa = esc.querySelector('.capa'), vid = null, reloj = 0, proximo = null, moviendo = 0;
  s.classList.add('viva');

  /* ---------- el escenario ---------- */
  function mostrar(n) {
    var p = ps[n], d = p.dataset, c = document.createElement('div'), v = null, listo = false;
    c.className = 'capa ' + (d.t === '3d' ? 'd3' : d.t === 'clip' ? 'clip real' : d.t);
    c.style.setProperty('--p', 'url(' + d.p + ')');
    if (d.v && !quieto) {
      v = document.createElement('video');
      v.muted = true; v.playsInline = true; v.setAttribute('playsinline', ''); v.preload = 'auto'; v.poster = d.p; v.src = d.v; v.setAttribute('aria-hidden', 'true');
      c.appendChild(v);
    } else {
      var im = document.createElement('img'); im.src = d.p; im.alt = ''; c.appendChild(im);
    }
    capa = c; vid = v; clearTimeout(reloj);
    esc.insertBefore(c, esc.firstChild);
    function entrar() {
      if (listo || capa !== c) return;
      listo = true;
      if (d.t === 'foto' && !sobreBlanco(c.firstChild)) c.classList.add('real');
      s.style.setProperty('--f', d.f);
      c.classList.add('on');
      // se van todas las de antes, también las que no llegaron a cargar: si no, la primera foto queda tapando
      [].slice.call(esc.querySelectorAll('.capa')).forEach(function (o) { if (o !== c) { o.classList.remove('on'); setTimeout(function () { o.remove(); }, 420); } });
      barra(p, v ? v.duration || 3.4 : 4.4);
      if (v) { if (visto) andar(v); } else if (solo && visto) reloj = setTimeout(sigue, 4400);
    }
    if (v) {
      v.addEventListener('loadeddata', entrar); v.addEventListener('error', entrar);
      v.addEventListener('ended', function () { if (capa !== c) return; if (solo) sigue(); else { barra(p, v.duration); andar(v); } });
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
    girar(false);
    ps[i].classList.remove('ya', 'corre'); ps[i].firstChild.removeAttribute('aria-current');
    i = n;
    ps[i].classList.add('ya'); ps[i].firstChild.setAttribute('aria-current', 'step');
    esc.classList.toggle('otro', i > 0);  // el que se gira es el del producto, no el de los pasos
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
    if (vid) { if (visto) { andar(vid); ps[i].classList.add('corre'); } else { vid.pause(); ps[i].classList.remove('corre'); } }
    else if (empezo) { clearTimeout(reloj); if (visto && solo) reloj = setTimeout(sigue, 4400); }
  }, { threshold: .25 }).observe(esc);
  esc.addEventListener('click', function () { if (esc.classList.contains('tocar') && vid) { esc.classList.remove('tocar'); vid.play(); } });

  /* ---------- girarlo con el dedo ---------- */
  var hoja = esc.dataset.giro, giro = null, boton = null, COL = 5, FIL = 4, cuadro = 10;
  function pintar() { giro.style.backgroundPosition = (cuadro % COL) / (COL - 1) * 100 + '% ' + Math.floor(cuadro / COL) / (FIL - 1) * 100 + '%'; giro.setAttribute('aria-valuenow', cuadro); }
  function girar(si) {
    if (!boton || (si && i)) return;
    esc.classList.toggle('girando', !!si); boton.setAttribute('aria-pressed', si ? 'true' : 'false');
    boton.lastChild.textContent = si ? 'Listo' : 'Girar';
    if (si) {
      solo = false; if (vid) vid.pause(); s.style.setProperty('--f', ps[0].dataset.f);
      if (!giro) {
        giro = document.createElement('div'); giro.className = 'giro'; giro.tabIndex = 0;
        giro.setAttribute('role', 'slider'); giro.setAttribute('aria-label', 'Girar el dibujo'); giro.setAttribute('aria-valuemin', 0); giro.setAttribute('aria-valuemax', COL * FIL - 1);
        giro.style.backgroundImage = 'url(' + hoja + ')'; esc.appendChild(giro);
        var x0 = null, c0 = 0, mover = function (d) { cuadro = Math.max(0, Math.min(COL * FIL - 1, d)); pintar(); };
        giro.addEventListener('pointerdown', function (e) { x0 = e.clientX; c0 = cuadro; giro.setPointerCapture(e.pointerId); });
        giro.addEventListener('pointermove', function (e) { if (x0 !== null) mover(c0 + Math.round((e.clientX - x0) / esc.clientWidth * 30)); });
        ['pointerup', 'pointercancel'].forEach(function (t) { giro.addEventListener(t, function () { x0 = null; }); });
        giro.addEventListener('keydown', function (e) { var k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (k) { e.preventDefault(); mover(cuadro + k); } });
      }
      cuadro = 10; pintar(); giro.focus({ preventScroll: true });
      // un vaivén corto muestra que se puede girar
      if (!quieto) [11, 12, 13, 12, 11, 10, 9, 8, 9, 10].forEach(function (c, k) { setTimeout(function () { if (esc.classList.contains('girando') && document.activeElement === giro) { cuadro = c; pintar(); } }, 260 + k * 70); });
    } else if (vid && visto) { s.style.setProperty('--f', ps[i].dataset.f); andar(vid); }
  }
  if (hoja) {
    boton = document.createElement('button'); boton.type = 'button'; boton.className = 'girar';
    boton.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2.200 6.600"/><path d="M20 5v6h-6"/></svg><span>Girar</span>';
    boton.addEventListener('click', function (e) { e.stopPropagation(); girar(!esc.classList.contains('girando')); });
    esc.appendChild(boton);
  }
};
if (document.getElementById('como-se-usa')) window.Usar(document.getElementById('como-se-usa'));
