/* EBTOOLS — "Cómo se usa" de cada ficha: el dibujo 3D (o el video real) grande, y los pasos que avanzan solos.
   Los pasos ya vienen escritos en la página (scripts/usar.py): esto solo los hace andar. */
(function () {
'use strict';
/* Dos videos que se turnan, siempre los mismos. Con el ahorro de batería el celular no los deja arrancar solos y pide un toque
   por cada uno: así, con un toque en cualquier parte de la página, quedan habilitados los dos para toda la guía. */
var par = [0, 1].map(function () {
  var v = document.createElement('video');
  v.muted = v.defaultMuted = true; v.playsInline = true; v.setAttribute('playsinline', ''); v.preload = 'auto'; v.setAttribute('aria-hidden', 'true');
  return v;
}), frenado = null, toque = 0;
function habilitar() {
  par.forEach(function (v) {
    if (!v.paused) return;
    var q = v.play(); if (q && q.catch) q.catch(function () {});
    if (v !== frenado) v.pause(); else toque = Date.now();
  });
}
document.addEventListener('click', habilitar, { capture: true, once: true });
['click', 'touchend'].forEach(function (t) { document.addEventListener(t, function () { if (frenado) habilitar(); }, true); });
/* El video deja su lugar en la capa vieja a la foto fija, para usarlo en otra */
function soltar(v) {
  v.onloadedmetadata = v.onloadeddata = v.onseeked = v.onended = v.ontimeupdate = v.onplaying = v.onerror = null;
  sacarDibujo(v, true);
  if (!v.parentNode) return;
  var im = document.createElement('img'); im.alt = ''; im.src = v.poster; im.style.gridArea = '1/1'; v.parentNode.replaceChild(im, v);
}
/* Trae el video como archivo, con lo que dura (está escrito al principio) */
function traer(u) {
  return fetch(u).then(function (q) { if (!q.ok) throw new Error(q.status); return q.arrayBuffer(); }).then(function (a) {
    var b = new Uint8Array(a), d = new DataView(a), i = 0;
    while (i < b.length - 40 && !(b[i] === 109 && b[i + 1] === 118 && b[i + 2] === 104 && b[i + 3] === 100)) i++;  // "mvhd"
    return { url: URL.createObjectURL(new Blob([a], { type: 'video/mp4' })), dura: d.getUint32(i + 20) / d.getUint32(i + 16) || 5 };
  });
}
/* El iPhone con ahorro de batería no arranca videos sin un toque, pero sí mueve el mismo archivo puesto como imagen */
function sacarDibujo(v, yendose) {
  var o = v.dibujo; v.dibujo = null; v.style.visibility = '';
  if (o) { if (!yendose) o.im.remove(); setTimeout(function () { URL.revokeObjectURL(o.im.src); }, 1000); }
}
function cargar(v, u) { if (v.u !== u || v.error) { v.u = u; v.src = u; } }

window.Usar = function (s) {
  var esc = s.querySelector('.escena'), lista = s.querySelector('.pasos'), ps = [].slice.call(lista.children);
  var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches, ancho = matchMedia('(min-width: 881px) and (min-height: 501px)');
  var i = 0, solo = true, visto = false, empezo = false, capa = esc.querySelector('.capa'), vid = null, reloj = 0, moviendo = 0;
  s.classList.add('viva'); par.forEach(soltar);
  // qué hacer en cada momento, escrito sobre el dibujo mientras anda
  var dice = document.createElement('p'); dice.className = 'dice'; dice.setAttribute('aria-hidden', 'true'); esc.appendChild(dice);
  function decir(v, c, f, r) {
    var ya = -1;
    dice.innerHTML = '<i></i>'.repeat(f.length) + '<span></span>';
    (function mira() {
      if (capa !== c) return;
      var o = v.dibujo, t = ((o ? (Date.now() - o.desde) / 1000 / o.dura % 1 : v.duration ? v.currentTime / v.duration : r[0]) - r[0]) / (r[1] - r[0]), n = 0;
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
    var p = ps[n], d = p.dataset, c = document.createElement('div'), v = null, listo = false, otra = false, r = d.r ? d.r.split(',').map(Number) : [0, 1];
    c.className = 'capa ' + (d.t === '3d' ? 'd3' : d.t === 'clip' ? 'clip real' : d.t);
    c.style.setProperty('--p', 'url(' + d.p + ')');
    if (d.v) {
      // el que no se está viendo; mejor si ya tiene bajado este paso, o si no quedó en una capa que se está yendo
      v = par.filter(function (x) { return x !== vid; }).sort(function (a, b) { return (b.u === d.v) - (a.u === d.v) || !!a.parentNode - !!b.parentNode; })[0];
      soltar(v); v.pause(); v.poster = d.p; cargar(v, d.v); c.appendChild(v);
    } else {
      var im = document.createElement('img'); im.src = d.p; im.alt = ''; c.appendChild(im);
    }
    capa = c; vid = v; frenado = null; clearTimeout(reloj); esc.classList.remove('tocar', 'chico'); s.classList.remove('pausa');
    esc.insertBefore(c, esc.firstChild);
    function dura() { return (v.duration || 3.4) * (r[1] - r[0]); }
    function fin() { if (capa !== c || !listo || v.seeking) return; if (solo) return sigue(); v.currentTime = r[0] * v.duration; barra(p, dura()); andar(v); }
    function entrar() {
      if (listo || capa !== c) return;
      listo = true;
      if (d.t === 'foto' && !sobreBlanco(c.firstChild)) c.classList.add('real');
      s.style.setProperty('--f', d.f);
      c.classList.add('on');
      dice.classList.toggle('on', !!(v && d.c)); if (v && d.c) decir(v, c, JSON.parse(d.c), r);
      // se van todas las de antes, también las que no llegaron a cargar: si no, la primera foto queda tapando
      [].slice.call(esc.querySelectorAll('.capa')).forEach(function (o) { if (o !== c) { o.classList.remove('on'); setTimeout(function () { o.remove(); }, 420); } });
      setTimeout(function () { if (capa === c) adelantar(n); }, 450);
      if (!v) return foto();
      barra(p, dura());
      if (visto && v.paused) andar(v, entrar);
    }
    function foto() { barra(p, 4.4); clearTimeout(reloj); if (solo && visto) reloj = setTimeout(sigue, 4400); }
    if (v) {
      // algunos pasos muestran solo una parte del dibujo principal
      var ubicar = function () {
        var x = r[0] * v.duration;
        if (Math.abs(v.currentTime - x) > .05) { v.onseeked = entrar; v.currentTime = x; } else if (v.readyState > 1) entrar(); else v.onloadeddata = entrar;
      };
      v.onended = fin;
      v.onplaying = function () {
        if (capa !== c || s.classList.contains('pausa')) return;
        frenado = null;
        if (v.dibujo) { sacarDibujo(v); clearTimeout(reloj); }
        if (esc.classList.contains('tocar')) { esc.classList.remove('tocar', 'chico'); barra(p, dura()); }
      };
      if (r[1] < 1) v.ontimeupdate = function () { if (v.duration && v.currentTime >= r[1] * v.duration) fin(); };
      v.onerror = function () {  // no llegó: lo pide de otra forma y, si tampoco, queda la foto y sigue con los otros pasos
        if (capa !== c) return;
        if (otra) return rendirse();
        otra = true;
        setTimeout(function () { traer(d.v).then(function (a) { if (capa !== c) return; v.src = a.url; if (visto) andar(v, entrar); }).catch(rendirse); }, 600);
      };
      var rendirse = function () { if (capa !== c) return; entrar(); vid = null; dice.classList.remove('on'); foto(); };
      v.solito = function () {  // sin el toque: el mismo dibujo entero, puesto como imagen
        if (v.dibujo) return ronda();
        traer(d.v).then(function (a) {
          var im = new Image(); im.alt = ''; im.style.gridArea = v.style.gridArea = '1/1';
          im.onload = function () {
            if (capa !== c || frenado !== v || v.dibujo) return;
            v.dibujo = { im: im, dura: a.dura, desde: Date.now() }; c.appendChild(im); v.style.visibility = 'hidden';
            esc.classList.add('chico'); ronda();
          };
          im.src = a.url;  // si no es Safari no la abre, y queda el botón
        }).catch(function () {});
      };
      var ronda = function () {
        var falta = v.dibujo.dura - (Date.now() - v.dibujo.desde) / 1000 % v.dibujo.dura;
        clearTimeout(reloj); barra(p, falta); if (solo && visto) reloj = setTimeout(sigue, falta * 1000);
      };
      if (v.readyState) ubicar(); else v.onloadedmetadata = ubicar;
      if (visto) andar(v, entrar);  // el iPhone recién lo baja cuando se le pide que ande
    } else { var f = c.firstChild; if (f.complete && f.naturalWidth) entrar(); else { f.onload = f.onerror = entrar; } }
    setTimeout(entrar, 1500);  // con mala señal, igual se ve la foto fija
  }
  /* el que sigue se va bajando mientras se mira este */
  function adelantar(n) {
    var u = ps[(n + 1) % ps.length].dataset.v, o = par[0] === vid ? par[1] : par[0];
    if (u && visto && !o.parentNode) { soltar(o); cargar(o, u); }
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
  function andar(v, frenada) {
    var q = v.play(); if (!q || !q.catch) return;
    q.catch(function (e) {
      if (vid !== v || e.name !== 'NotAllowedError') return;
      if (frenada) frenada();
      frenado = v; esc.classList.add('tocar'); ps[i].classList.remove('corre'); if (v.solito) v.solito();
    });
  }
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
    if (vid) { if (visto) { seguir(); if (!quieto) ps[i].classList.add('corre'); } else { vid.pause(); clearTimeout(reloj); ps[i].classList.remove('corre'); } }
    else if (empezo) { clearTimeout(reloj); if (visto && solo) reloj = setTimeout(sigue, 4400); }
  }, { threshold: .25 }).observe(esc);
  function seguir() { if (vid && visto && s.isConnected && !document.hidden && !s.classList.contains('pausa')) andar(vid); }
  // al volver de otra aplicación el celular los deja frenados
  document.addEventListener('visibilitychange', seguir); window.addEventListener('pageshow', seguir);
  // tocarlo lo frena, para mirar tranquilo; otra vez, y sigue. El toque que lo puso en marcha no cuenta
  esc.addEventListener('click', function () { if (!vid || Date.now() - toque < 700) return; var p = !vid.paused; esc.classList.toggle('tocar', p); s.classList.toggle('pausa', p); if (p) vid.pause(); else vid.play(); });
};
if (document.getElementById('como-se-usa')) window.Usar(document.getElementById('como-se-usa'));
})();
