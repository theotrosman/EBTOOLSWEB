/* EBTOOLS — fotos a pantalla completa. Lo usan la ficha, la vista rápida de la portada y las páginas de producto fijas.
   EBVisor.abrir({ fotos: [{ src, chica }], indice, nombre, origen, alCambiar })
     src: la dirección de la foto (si es de Supabase, se pide en grande); chica: una que ya esté cargada, para mostrar algo enseguida; mini: la miniatura.
     origen(): la caja desde donde crece la foto y a donde vuelve; alCambiar(i): qué foto se está viendo.
   EBVisor.boton(caja, abrir): el botón de ampliar, y la foto de la caja también abre.
   Se maneja con el dedo (pasar, pellizcar, doble toque, bajar para cerrar), con el mouse (clic para acercar) y con el teclado. */
(function () {
  'use strict';

  var ACERCAR = 2.2, TOPE = 4, SUAVE = 'cubic-bezier(.23, 1, .32, 1)';
  var quieto = matchMedia('(prefers-reduced-motion: reduce)');
  var icono = function (d) { return '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>'; };
  var AMPLIAR = icono('<path d="M15 4h5v5M9 20H4v-5M20 4l-6 6M4 20l6-6"/>');
  var LUPA = icono('<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2M8.5 11h5"/><path class="visor-mas" d="M11 8.5v5"/>');

  var caja, pista, minis, cuenta, titulo, lupa, op = {}, i = 0, cerrando = false;
  var z = 1, x = 0, y = 0;  // acercamiento de la foto que se está viendo

  function grande(url, ancho) {
    var m = /^(https:\/\/[^/]+\.supabase\.co\/storage\/v1\/)object\/(public\/.+?)(\?.*)?$/.exec(url || '');
    return m ? m[1] + 'render/image/' + m[2] + '?width=' + ancho + '&resize=contain&format=webp&quality=85' : url;
  }
  function imagen(url, alt) {
    var img = new Image();
    if (/^https:\/\/[^/]+\.supabase\.co\//.test(url)) img.crossOrigin = 'anonymous';  // para que js/fotos.js pueda encuadrarla
    img.alt = alt; img.draggable = false; img.src = url;
    return img;
  }

  function armar() {
    caja = document.createElement('dialog');
    caja.className = 'visor'; caja.tabIndex = -1;
    caja.innerHTML =
      '<div class="visor-barra"><p class="visor-titulo"></p><p class="visor-cuenta" aria-live="polite"></p>' +
      '<button type="button" class="visor-boton visor-lupa" aria-label="Acercar" aria-pressed="false">' + LUPA + '</button>' +
      '<button type="button" class="visor-boton visor-cerrar" aria-label="Cerrar">' + icono('<path d="M6 6l12 12M18 6L6 18"/>') + '</button></div>' +
      '<div class="visor-fondo"><div class="visor-pista"></div>' +
      '<button type="button" class="visor-boton visor-flecha visor-flecha--izq" aria-label="Foto anterior">' + icono('<path d="M15 18l-6-6 6-6"/>') + '</button>' +
      '<button type="button" class="visor-boton visor-flecha visor-flecha--der" aria-label="Foto siguiente">' + icono('<path d="M9 18l6-6-6-6"/>') + '</button></div>' +
      '<div class="visor-minis"></div>';
    document.body.appendChild(caja);
    var q = function (s) { return caja.querySelector(s); };
    pista = q('.visor-pista'); minis = q('.visor-minis'); cuenta = q('.visor-cuenta'); titulo = q('.visor-titulo'); lupa = q('.visor-lupa');
    q('.visor-cerrar').onclick = cerrar;
    q('.visor-flecha--izq').onclick = function () { ir(i - 1); };
    q('.visor-flecha--der').onclick = function () { ir(i + 1); };
    lupa.onclick = function () { acercar(z > 1 ? 1 : ACERCAR, 0, 0); };
    minis.onclick = function (e) { var b = e.target.closest('button'); if (b) ir([].indexOf.call(minis.children, b)); };
    caja.addEventListener('cancel', function (e) { e.preventDefault(); cerrar(); });
    caja.addEventListener('keydown', function (e) {
      e.stopPropagation();  // que las flechas y Escape no muevan también lo que está atrás
      if (e.key === 'ArrowLeft') ir(i - 1); else if (e.key === 'ArrowRight') ir(i + 1);
      else if (e.key === '+') acercar(Math.min(TOPE, z * 1.5)); else if (e.key === '-') acercar(z / 1.5);
    });
    gestos(q('.visor-fondo'));
  }

  /* ---------- qué foto se ve ---------- */
  function cargar(n) {
    var lado = pista.children[n], f = op.fotos[n];
    if (!lado || lado._lista) return;
    lado._lista = true;
    var hueco = lado.firstChild, alt = op.nombre + ', foto ' + (n + 1), url = grande(f.src, 1600);
    var primera = imagen(f.chica || url, alt);
    hueco.appendChild(primera);
    if (!f.chica || f.chica === url) return;
    var buena = imagen(url, alt);  // la de más calidad reemplaza a la otra recién cuando está entera
    buena.onload = function () { if (primera.parentNode) primera.replaceWith(buena); };
  }
  function ir(n, sinMover) {
    var total = op.fotos.length;
    n = (n + total) % total;
    acercar(1);
    i = n;
    pista.classList.toggle('visor-pista--fija', !!sinMover);
    pista.style.transform = 'translateX(' + (-100 * i) + '%)';
    [i, i + 1, i - 1].forEach(cargar);
    [].forEach.call(pista.children, function (l, k) { l.inert = k !== i; });
    [].forEach.call(minis.children, function (b, k) {
      if (k === i) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
    });
    var m = minis.children[i];
    if (m) minis.scrollTo({ left: m.offsetLeft - (minis.clientWidth - m.offsetWidth) / 2, behavior: sinMover || quieto.matches ? 'auto' : 'smooth' });
    cuenta.textContent = total > 1 ? (i + 1) + ' de ' + total : '';
    if (op.alCambiar && !sinMover) op.alCambiar(i);
  }

  /* ---------- acercar ---------- */
  var foto = function () { return pista.children[i].firstChild; };
  function mover(nx, ny, clase) {
    var f = foto(), mx = (z - 1) * f.offsetWidth / 2, my = (z - 1) * f.offsetHeight / 2;
    x = Math.max(-mx, Math.min(mx, nx)); y = Math.max(-my, Math.min(my, ny));
    f.className = 'visor-foto' + (clase ? ' ' + clase : '');
    f.style.transform = z > 1 ? 'translate(' + x + 'px,' + y + 'px) scale(' + z + ')' : '';
  }
  /** Acerca dejando quieto el punto (px, py), medido desde el centro de la foto. */
  function acercar(nz, px, py, clase) {
    var antes = z;
    px = px || 0; py = py || 0;
    z = nz < 1.05 ? 1 : nz;
    mover(px - (px - x) * z / antes, py - (py - y) * z / antes, clase);
    caja.classList.toggle('visor--cerca', z > 1);
    lupa.setAttribute('aria-pressed', z > 1);
    lupa.setAttribute('aria-label', z > 1 ? 'Alejar' : 'Acercar');
  }

  function gestos(fondo) {
    var dedos = new Map(), ini = null, toque = 0;
    var punto = function (e) { var r = fondo.getBoundingClientRect(); return { x: e.clientX - r.left - r.width / 2, y: e.clientY - r.top - r.height / 2 }; };
    var par = function () { var p = Array.from(dedos.values()); return { d: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y), x: (p[0].x + p[1].x) / 2, y: (p[0].y + p[1].y) / 2 }; };
    function empezar(modo) {
      var p = Array.from(dedos.values())[0];
      ini = { modo: modo, x: p.x, y: p.y, fx: x, fy: y, z: z, t: Date.now(), par: modo === 'pellizco' ? par() : null };
    }
    fondo.addEventListener('pointerdown', function (e) {
      if (e.target.closest('button') || e.button || cerrando) return;
      dedos.set(e.pointerId, punto(e));
      if (e.pointerType !== 'mouse') fondo.setPointerCapture(e.pointerId);
      empezar(dedos.size === 2 ? 'pellizco' : 'toque');
    });
    fondo.addEventListener('pointermove', function (e) {
      var p = punto(e);
      if (e.pointerType === 'mouse') { if (z > 1) mover(p.x * (1 - z), p.y * (1 - z), 'visor-foto--sigue'); return; }  // con el mouse, la foto acompaña al puntero
      if (!dedos.has(e.pointerId) || !ini) return;
      dedos.set(e.pointerId, p);
      if (ini.modo === 'pellizco') {
        if (dedos.size < 2) return;
        var a = par(), nz = Math.max(1, Math.min(TOPE, ini.z * a.d / ini.par.d));
        z = nz; mover(a.x - (ini.par.x - ini.fx) * nz / ini.z, a.y - (ini.par.y - ini.fy) * nz / ini.z, 'visor-foto--dedo');
        return;
      }
      var dx = p.x - ini.x, dy = p.y - ini.y;
      if (ini.modo === 'toque' && Math.hypot(dx, dy) > 8) ini.modo = z > 1 ? 'arrastre' : Math.abs(dx) > Math.abs(dy) ? 'pasar' : 'bajar';
      if (ini.modo === 'arrastre') mover(ini.fx + dx, ini.fy + dy, 'visor-foto--dedo');
      if (ini.modo === 'pasar') {
        if (op.fotos.length < 2 || (dx > 0 && !i) || (dx < 0 && i === op.fotos.length - 1)) dx /= 4;  // en las puntas ofrece resistencia
        pista.classList.add('visor-pista--fija');
        pista.style.transform = 'translateX(calc(' + (-100 * i) + '% + ' + dx + 'px))';
      }
      if (ini.modo === 'bajar') { pista.classList.add('visor-pista--fija'); pista.style.transform = 'translate(' + (-100 * i) + '%,' + Math.max(0, dy) + 'px)'; caja.style.setProperty('--velo', 1 - Math.min(.5, Math.max(0, dy) / 500)); }
    });
    function soltar(e) {
      if (!dedos.has(e.pointerId)) return;
      var p = punto(e), modo = ini && ini.modo, dx = p.x - (ini ? ini.x : 0), dy = p.y - (ini ? ini.y : 0), rapido = Math.abs(dx) / Math.max(1, Date.now() - (ini ? ini.t : 0)) > .4;
      dedos.delete(e.pointerId);
      if (modo === 'pellizco') { if (dedos.size) empezar('toque'); else ini = null; acercar(z, 0, 0); return; }
      ini = null;
      if (e.type === 'pointercancel') { ir(i); return; }
      if (modo === 'pasar') {
        var paso = Math.abs(dx) > 60 || rapido ? (dx < 0 ? 1 : -1) : 0;
        ir(i + paso >= 0 && i + paso < op.fotos.length ? i + paso : i);
      } else if (modo === 'bajar') { if (dy > 90) cerrar(); else { caja.style.removeProperty('--velo'); ir(i); } }
      else if (modo === 'toque') {
        if (e.pointerType === 'mouse') acercar(z > 1 ? 1 : ACERCAR, p.x, p.y);
        else if (Date.now() - toque < 320) { toque = 0; acercar(z > 1 ? 1 : ACERCAR, p.x, p.y); } else toque = Date.now();
      }
    }
    fondo.addEventListener('pointerup', soltar);
    fondo.addEventListener('pointercancel', soltar);
    fondo.addEventListener('wheel', function (e) {  // pellizco en el panel táctil de una notebook
      if (!e.ctrlKey) return;
      e.preventDefault();
      var p = punto(e);
      acercar(Math.max(1, Math.min(TOPE, z * Math.exp(-e.deltaY / 120))), p.x, p.y, 'visor-foto--sigue');
    }, { passive: false });
  }

  /* ---------- abrir y cerrar ---------- */
  /** La foto crece desde su lugar en la página, y al cerrar vuelve ahí. */
  function volar(abre) {
    var o = op.origen && op.origen(), r = o && o.getBoundingClientRect(), f = pista.parentNode.getBoundingClientRect();
    var visible = r && r.width && r.bottom > 0 && r.top < innerHeight;
    var lejos = visible ? 'translate(' + (r.left + r.width / 2 - f.left - f.width / 2) + 'px,' + (r.top + r.height / 2 - f.top - f.height / 2) + 'px) scale(' + Math.min(r.width, r.height) / Math.min(f.width, f.height) + ')' : 'scale(.96)';
    var cuadros = [{ transform: lejos }, { transform: 'none' }], t = { duration: abre ? 320 : 240, easing: SUAVE, fill: abre ? 'none' : 'forwards' };
    return pista.parentNode.animate(abre ? cuadros : cuadros.reverse(), t);
  }
  function abrir(opciones) {
    if (!opciones.fotos.length || (caja && caja.open)) return;
    if (!caja) armar();
    op = opciones; z = 1; x = y = 0; cerrando = false;
    titulo.textContent = op.nombre || '';
    caja.setAttribute('aria-label', 'Fotos de ' + (op.nombre || 'el producto'));
    caja.style.removeProperty('--velo');
    caja.classList.remove('visor--cerca', 'visor--sale');
    caja.classList.toggle('visor--una', op.fotos.length < 2);
    pista.innerHTML = op.fotos.map(function () { return '<div class="visor-lado"><div class="visor-foto"></div></div>'; }).join('');
    minis.innerHTML = '';
    if (op.fotos.length > 1) op.fotos.forEach(function (f, n) {
      var b = document.createElement('button');
      b.type = 'button'; b.setAttribute('aria-label', 'Foto ' + (n + 1));
      b.appendChild(imagen(f.mini || grande(f.src, 160), ''));
      minis.appendChild(b);
    });
    caja.showModal();
    caja.focus();  // el foco va al visor entero: las flechas andan enseguida y no queda un botón marcado
    ir(op.indice || 0, true);
    if (!quieto.matches) volar(true);
  }
  function cerrar() {
    if (cerrando) return;
    cerrando = true;
    var fin = function () { caja.close(); pista.innerHTML = minis.innerHTML = ''; if (op.alCerrar) op.alCerrar(); };
    acercar(1);
    if (quieto.matches) return fin();
    caja.classList.add('visor--sale');
    var vuelo = volar(false);
    setTimeout(function () { fin(); vuelo.cancel(); }, 230);
  }

  function boton(marco, alAbrir) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'visor-boton visor-ampliar'; b.innerHTML = AMPLIAR;
    b.setAttribute('aria-label', 'Ver las fotos en pantalla completa');
    b.onclick = alAbrir;
    marco.appendChild(b);
    marco.classList.add('visor-abre');
    marco.addEventListener('click', function (e) { if (e.target.tagName === 'IMG' && !e.target.closest('button, .carousel-slide--yt')) alAbrir(); });
  }

  window.EBVisor = { abrir: abrir, boton: boton };

  /* ---------- páginas de producto fijas ---------- */
  var principal = document.getElementById('foto');
  if (principal) {
    var botones = [].slice.call(document.querySelectorAll('.mini button'));
    var fotos = (botones.length ? botones.map(function (b) { return b.firstChild; }) : [principal]).map(function (im) { return { src: im.dataset.grande || im.getAttribute('src'), chica: im.getAttribute('src'), mini: im.getAttribute('src') }; });
    boton(principal.parentNode, function () {
      abrir({
        fotos: fotos, nombre: principal.alt, origen: function () { return principal.parentNode; },
        indice: Math.max(0, fotos.findIndex(function (f) { return f.chica === principal.getAttribute('src') || new URL(f.chica, location).href === principal.src; })),
        alCambiar: function (n) { principal.src = fotos[n].chica; }
      });
    });
  }
})();
