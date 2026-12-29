/* ===== EBTOOLS — INICIO Y CATÁLOGO ===== */

/* ─── TEXT FORMATTING ─── */
/* Preserva saltos de línea del editor en la descripción del producto.
   Escapa HTML para evitar XSS y convierte \n en <br>. */
function descToHtml(text) {
  return String(text ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\n/g, '<br>');
}

/* ─── BADGE COLOR MAP ─── */
const BADGE_COLORS = {
  green: '#22c55e', red: '#ef4444', yellow: '#f59e0b',
  orange: '#f47b20', blue: '#3b82f6', black: '#0f0f0f',
};

/* ─── IMAGE OPTIMIZATION ─── */
/**
 * Supabase Image Transform — requires the Pro plan ("image transformations" add-on).
 * When enabled, images are served as WebP at reduced dimensions via the
 * render/image CDN endpoint. On free/starter plans the endpoint returns 404,
 * causing a double-fetch per image (shimmer → 404 → fallback load).
 * Keep this FALSE until you've confirmed your plan supports it.
 */
const USE_IMG_TRANSFORM = true;

/* Pide la foto de manera que js/fotos.js pueda leerla para encuadrarla (Supabase lo permite; otros sitios, no siempre). */
const cors = url => /^https:\/\/[^/]+\.supabase\.co\//.test(url || '') ? ' crossorigin="anonymous"' : '';

/**
 * Converts a Supabase Storage "object" URL to the "render/image" endpoint
 * so Supabase CDN handles resize + WebP conversion before the browser ever
 * requests the bytes. External (non-Supabase) URLs are returned unchanged.
 *
 * Before: .../storage/v1/object/public/bucket/path.jpg
 * After:  .../storage/v1/render/image/public/bucket/path.jpg?width=480&resize=contain&format=webp&quality=82
 *
 * `resize=contain` is REQUIRED: without it, Supabase's render endpoint returns
 * the requested width but keeps the ORIGINAL height (e.g. a 1200×1200 square
 * comes back as 640×1200), which squishes every product photo. `contain` makes
 * it scale proportionally to fit within width×width — never distorted, never cropped.
 */
function optimizeImgUrl(url, width = 480, quality = 82) {
  if (!url || !USE_IMG_TRANSFORM) return url;
  const propia = window.fotoPropia?.(url, width);
  if (propia) return propia;
  const m = url.match(/^(https:\/\/[^/]+\.supabase\.co\/storage\/v1\/)object\/(public\/.+?)(\?.*)?$/);
  if (!m) return url; // external URL — no transformation available
  return `${m[1]}render/image/${m[2]}?width=${width}&resize=contain&format=webp&quality=${quality}`;
}

/** srcset for Supabase images (empty string when transforms off or external URL). Las copias propias van por ancho: con el sizes de la tarjeta,
    el celular usa la chica (8 KB) y la grande queda para las pantallas de compu de alta definición. */
function imgSrcset(url, baseWidth = 480, quality = 82) {
  if (!USE_IMG_TRANSFORM) return '';
  const u1x = optimizeImgUrl(url, baseWidth, quality);
  if (u1x === url) return ''; // not a Supabase URL
  const u2x = optimizeImgUrl(url, baseWidth * 2, quality);
  return u1x.startsWith('/') ? `${u1x} ${baseWidth}w, ${u2x} ${baseWidth * 2}w` : `${u1x} 1x, ${u2x} 2x`;
}

/**
 * After injecting card HTML via innerHTML, browsers may not fire `onload`
 * for images already in cache. This helper marks any already-complete image
 * wrap immediately so the skeleton shimmer hides without waiting for onload.
 */
function markLoadedImages(container) {
  container.querySelectorAll('.product-img-wrap img').forEach(img => {
    if (img.complete && img.naturalWidth > 0) {
      img.closest('.product-img-wrap')?.classList.add('img-loaded');
    }
  });
}

/* ─── AVAILABILITY ─── */
const AVAIL = {
  available:    { label: 'Disponible',  color: '#22c55e' },
  out_of_stock: { label: 'Sin stock',   color: '#ef4444' },
  on_request:   { label: 'Bajo pedido', color: '#f59e0b' },
};

/* ─── ROTATING ACCENT WORDS ─── */

/* ─── NAVBAR ─── */
function initNavbar() {
  const navbar  = document.querySelector('.navbar');
  const toggle  = document.getElementById('nav-toggle');
  const menu    = document.getElementById('nav-menu');

  window.addEventListener('scroll', () => {
    navbar.classList.toggle('scrolled', window.scrollY > 30);
  }, { passive: true });

  toggle?.addEventListener('click', () => {
    menu.classList.toggle('open');
  });
  document.querySelectorAll('.nav-menu a').forEach(a => {
    a.addEventListener('click', () => menu.classList.remove('open'));
  });
}

/* ─── TÍTULO QUE VA CAMBIANDO ───
   La primera frase está escrita en index.html (la leen Google y quien no tiene JavaScript). Las demás ocupan el mismo lugar, así nada salta.
   El movimiento es todo CSS; acá solo se elige cuál se ve. */
const FRASES_HERO = ['Stock en Buenos Aires.', 'Más de 10.000 ventas.', 'Asesoramiento técnico.'];  // cortas: tienen que entrar en un renglón del celular
/** "Por máquina o herramienta": una solapa por categoría. En el celular se ven seis y un botón para el resto. */
function initMaquinas() {
  const caja = document.getElementById('maquinas'); if (!caja) return;
  const ps = [...caja.querySelectorAll('.maq')], barra = document.createElement('div');
  barra.className = 'maq-solapas'; barra.setAttribute('role', 'tablist'); barra.setAttribute('aria-label', 'Categorías');
  const bs = ps.map((p, i) => {
    const b = document.createElement('button'), n = p.querySelectorAll('li').length;
    b.type = 'button'; b.id = `maq-s${i}`; b.textContent = p.querySelector('h4').textContent;
    b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', p.id = `maq-${i}`);
    p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', b.id);
    if (n > 6) {
      const mas = document.createElement('button'); mas.type = 'button'; mas.className = 'maq-mas'; mas.textContent = `Ver las ${n}`;
      mas.addEventListener('click', () => { p.classList.remove('corta'); p.querySelectorAll('li a')[6].focus({ preventScroll: true }); });
      p.classList.add('corta'); p.append(mas);
    }
    barra.append(b); return b;
  });
  const marcar = () => {  // la marca naranja, justo abajo de la elegida
    const b = bs.find((x) => x.tabIndex === 0); if (!b) return;
    barra.style.setProperty('--x', `${b.offsetLeft}px`); barra.style.setProperty('--w', b.offsetWidth / 100);
    barra.classList.toggle('viene', barra.scrollLeft > 8);
    barra.classList.toggle('sigue', barra.scrollLeft + barra.clientWidth < barra.scrollWidth - 8);
  };
  const ver = (i, foco) => {
    ps.forEach((p, k) => { p.hidden = k !== i; });
    bs.forEach((b, k) => { b.setAttribute('aria-selected', k === i); b.tabIndex = k === i ? 0 : -1; });
    marcar();
    if (foco) { bs[i].focus({ preventScroll: true }); barra.scrollTo({ left: bs[i].offsetLeft - (barra.clientWidth - bs[i].offsetWidth) / 2, behavior: 'smooth' }); }
  };
  barra.addEventListener('click', (ev) => { const i = bs.indexOf(ev.target); if (i >= 0) ver(i, true); });
  barra.addEventListener('keydown', (ev) => {
    const d = { ArrowRight: 1, ArrowLeft: -1 }[ev.key]; if (!d) return;
    ev.preventDefault(); ver((bs.indexOf(document.activeElement) + d + bs.length) % bs.length, true);
  });
  barra.addEventListener('scroll', marcar, { passive: true });
  window.addEventListener('resize', marcar); document.fonts?.ready.then(marcar);
  caja.classList.add('con-solapas'); caja.prepend(barra); ver(0);
}

function initHeroFrases() {
  const el = document.querySelector('.hero-title .hl');
  if (!el || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  el.innerHTML = [el.textContent.trim(), ...FRASES_HERO].map((f, i) => `<span${i ? ' aria-hidden="true"' : ' class="on"'}>${f}</span>`).join('');
  const frases = [...el.children];
  let i = 0, aLaVista = true;
  new IntersectionObserver(([e]) => { aLaVista = e.isIntersecting; }).observe(el);
  setInterval(() => {
    if (!aLaVista || document.hidden) return;  // nadie lo está mirando: no gasta nada
    frases[i].className = 'sale';
    i = (i + 1) % frases.length;
    frases[i].className = 'on';
  }, 3200);
}

/* ─── MAPA DE ENVÍOS: las provincias se prenden de a una ─── */
function initMapa() {
  const mapa = document.getElementById('mapa');
  if (!mapa) return;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return void mapa.classList.add('quieto');  // todas prendidas, sin movimiento
  const provincias = [...mapa.querySelectorAll('[data-p]')], nombre = document.getElementById('mapa-n');
  let i = -1, aLaVista = false;
  const paso = () => {
    if (!aLaVista || document.hidden) return;
    provincias[i]?.classList.remove('on');
    i = (i + 1) % provincias.length;
    provincias[i].classList.add('on');
    nombre.textContent = provincias[i].dataset.p;
  };
  new IntersectionObserver(([e]) => { const antes = aLaVista; aLaVista = e.isIntersecting; if (aLaVista && !antes) paso(); }, { threshold: .25 }).observe(mapa);
  setInterval(paso, 1300);
}

const categoriasConProductos = () => CATEGORIES.filter(c => PRODUCTS.some(p => productHasCat(p, c.key)));
/** Ordena como se eligió en el panel: los que tienen lugar propio (valor > 0) primero; el resto, como en todo el catálogo. */
function enOrden(list, valor) {
  const v = p => valor(p) || Infinity, s = p => p.sort || Infinity;
  const menor = (a, b) => (a === b ? 0 : a - b);  // Infinity - Infinity no es 0
  return [...list].sort((a, b) => menor(v(a), v(b)) || menor(s(a), s(b)) || a.name.localeCompare(b.name, 'es'));
}

/* ─── PORTADA: los cuatro cuadros de arriba ───
   Vienen escritos en index.html (scripts/prerender.py los rehace una vez por día). Si en el panel eligieron otra cosa, se cambia acá en el momento.
   featured_sort = lugar (1 a 4) × 100 + qué categoría del producto es. Es la misma cuenta que en js/panel.js. */
function renderPortada() {
  const cuadros = document.querySelectorAll('.hero-cat');
  PRODUCTS.forEach(p => {
    const v = (p.featured && p.featured_sort) || 0, a = cuadros[Math.floor(v / 100) - 1];
    if (!a || !p.img) return;
    const suyas = productCats(p), cat = CATEGORIES.find(c => c.key === (suyas[v % 100] || suyas[0]));
    if (!cat) return;
    const href = `/categoria/${cat.key}`;
    if (a.dataset.p === String(p.id) && a.getAttribute('href') === href) return;
    a.href = href; a.dataset.p = p.id;
    a.querySelector('strong').textContent = cat.label;
    const img = a.querySelector('img');
    if (cors(p.img)) img.crossOrigin = 'anonymous';
    img.srcset = imgSrcset(p.img, 360); img.src = optimizeImgUrl(p.img, 360); img.alt = p.name;
  });
  cuadros.forEach(a => {
    const n = PRODUCTS.filter(p => productHasCat(p, a.getAttribute('href').split('/').pop())).length;
    if (n) a.querySelector('.hero-cat-txt > span').textContent = `${n} producto${n === 1 ? '' : 's'}`;
  });
}

/* ─── PRODUCTS ─── */
let currentCat    = 'all';
let currentSubcat = 'all';
let searchQuery   = '';
let _fuzzyActive  = false;  // true when showing approximate results
// Fewer products on small screens = fewer image requests on first paint.
// Mobile (< 480): 2-col grid → 8 = 4 rows.  Tablet: 3-col → 12.  Desktop: 4-col → 16.
const PAGE_SIZE  = window.innerWidth < 480 ? 8 : window.innerWidth < 768 ? 12 : 16;
let visibleCount = PAGE_SIZE;

const WA_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51a12.8 12.8 0 00-.57-.01c-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>`;

// Valor de orden del producto para el contexto de filtrado activo.
function contextOrderVal(p) {
  if (currentCat !== 'all' && currentSubcat !== 'all') {
    return (p.subcat_order && p.subcat_order[currentSubcat]) || 0;
  }
  if (currentCat !== 'all') {
    return (p.cat_order && p.cat_order[currentCat]) || 0;
  }
  return p.sort || 0;
}

const camposDeBusqueda = p => ({ nombre: p.name, tipos: [...productSubcats(p).map(getSubcatLabel), ...productCatLabels(p)].join(' '), corta: p.short, larga: p.desc });
function getFiltered() {
  let list = currentCat === 'all' ? PRODUCTS : PRODUCTS.filter(p => productHasCat(p, currentCat));
  if (currentCat !== 'all' && currentSubcat !== 'all') {
    list = list.filter(p => productHasSubcat(p, currentSubcat));
  }
  _fuzzyActive = false;
  if (searchQuery) {  // buscando manda el parecido (js/buscar.js); a igual parecido, el orden de siempre
    const r = EBBuscar.buscar(enOrden(list, contextOrderVal), searchQuery, camposDeBusqueda);
    _fuzzyActive = r.aproximado;
    return r.lista;
  }
  // Orden por importancia según el contexto activo:
  //   subcategoría activa → subcat_order[sub]
  //   categoría activa    → cat_order[cat]
  //   vista general       → sort
  // Los que tienen orden explícito (>0) van primero, ascendente; el resto
  // sigue el orden de todo el catálogo.
  return enOrden(list, contextOrderVal);
}

const CHEVRON_DOWN = `<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg>`;

/**
 * Product card image failed to load. If it was requesting the optimized
 * (transformed) version, retry once with the original URL — the transform
 * endpoint can fail even when the source image is fine. If that also fails
 * (e.g. a dead legacy URL), mark the wrap so CSS shows a placeholder instead
 * of leaving an invisible blank box.
 */
function onProductImgError(img, originalUrl) {
  if (originalUrl && img.src !== originalUrl) {
    img.onerror = () => onProductImgError(img, null);
    img.removeAttribute('srcset');
    img.src = originalUrl;
  } else {
    img.closest('.product-img-wrap')?.classList.add('img-error');
  }
}

function productCardHTML(p) {
  const thumb   = optimizeImgUrl(p.img, 480, 82);
  const srcset  = imgSrcset(p.img, 480, 82);
  const isOpt   = thumb !== p.img;
  const avail   = p.availability || 'available';
  const availChip = avail !== 'available' && AVAIL[avail]
    ? `<span class="avail-chip avail-chip--${avail}">${AVAIL[avail].label}</span>`
    : '';
  return `<div class="product-card" data-id="${p.id}" onclick="openModal(${p.id})">
    <div class="product-img-wrap">
      <img${cors(p.img)} src="${esc(thumb)}"${srcset ? ` srcset="${esc(srcset)}" sizes="(max-width: 767px) 130px, 480px"` : ''} alt="${esc(p.name)}"
           loading="lazy" decoding="async"${isOpt ? ` data-original="${esc(p.img)}"` : ''}
           onload="this.closest('.product-img-wrap')?.classList.add('img-loaded')"
           onerror="onProductImgError(this, this.dataset.original)">
      ${(p.badge && p.badge_enabled) ? `<span class="product-badge" style="background:${BADGE_COLORS[p.badge_color]||BADGE_COLORS.green}">${esc(p.badge)}</span>` : ''}
      ${availChip}
    </div>
    <div class="product-body">
      <div class="product-cat">${productCatLabels(p).map(esc).join(' · ')}</div>
      <div class="product-name">${esc(p.name)}</div>
      <div class="product-short">${esc(p.short)}</div>
      <a href="${esc(waMsg(p.name, p.id))}" target="_blank" rel="noopener" class="btn-card-wa" aria-label="Consultar por WhatsApp" onclick="event.stopPropagation()">
        ${WA_SVG} <span>Consultar<span class="solo-pc"> por WhatsApp</span></span>
      </a>
      ${window.EBConsulta ? `<button type="button" class="btn-card-add${EBConsulta.has(p.id) ? ' is-added' : ''}" data-consult-id="${Number(p.id)}"
        onclick="event.stopPropagation();EBConsulta.toggle(${Number(p.id)})">${EBConsulta.label(EBConsulta.has(p.id), true)}</button>` : ''}
    </div>
  </div>`;
}

function updateLoadMoreBtn(filtered) {
  const btn = document.getElementById('load-more-btn');
  if (!btn) return;
  const remaining = filtered.length - visibleCount;
  if (remaining <= 0) {
    btn.style.display = 'none';
  } else {
    btn.style.display = 'inline-flex';
    btn.innerHTML = `Ver ${remaining} producto${remaining !== 1 ? 's' : ''} más ${CHEVRON_DOWN}`;
  }
}

/* Fills the grid with shimmer placeholders while the real catalog loads from
   Supabase. Keeps the page height stable and means we never paint the bundled
   fallback (with its cropped WordPress thumbs) just to swap it a moment later. */
function renderProductSkeletons(count) {
  const grid = document.getElementById('products-grid');
  if (!grid) return;
  let html = '';
  for (let i = 0; i < count; i++) {
    html += `<div class="product-card product-card--skeleton" aria-hidden="true">
      <div class="product-img-wrap"></div>
      <div class="product-body">
        <div class="sk-line sk-line--title"></div>
        <div class="sk-line sk-line--text"></div>
        <div class="sk-line sk-line--btn"></div>
      </div>
    </div>`;
  }
  grid.innerHTML = html;
}

/* Como en Netflix: si no está lo que se busca, se dice y se ofrece lo más cercano. Si hay poco, se completa con otros del mismo tipo. */
const SUGERIDOS = 8;
function sugeridos(filtrados) {
  if (filtrados.length) {
    const tipo = productSubcats(filtrados[0]);
    return filtrados.length > 3 ? [] : enOrden(PRODUCTS, p => p.sort).filter(p => !filtrados.includes(p) && productSubcats(p).some(s => tipo.includes(s))).slice(0, SUGERIDOS - filtrados.length);
  }
  const todos = enOrden(PRODUCTS, p => p.sort);
  if (currentCat !== 'all') {
    const otras = EBBuscar.buscar(todos, searchQuery, camposDeBusqueda).lista;
    if (otras.length) return Object.assign(otras.slice(0, SUGERIDOS), { enOtras: true });
  }
  const cerca = EBBuscar.cercanos(todos, searchQuery, camposDeBusqueda, SUGERIDOS);
  if (cerca.length) return cerca;
  const vistos = new Set();  // no se entiende qué busca: un producto de cada tipo
  return Object.assign(todos.filter(p => { const s = productSubcats(p)[0]; return s && p.img && !vistos.has(s) && vistos.add(s); }).slice(0, SUGERIDOS), { variados: true });
}
function sugeridosHTML(filtrados) {
  const lista = searchQuery ? sugeridos(filtrados) : [];
  const cards = lista.map(p => productCardHTML(p).replace('class="product-card', 'class="product-card sugerido')).join('');
  if (filtrados.length) return cards && `<h3 class="sugeridos-tit">También te puede servir</h3>${cards}`;
  const wa = `https://wa.me/${WA}?text=${encodeURIComponent(`Hola EBTOOLS! Busqué "${searchQuery}" en la web y no lo encontré. ¿Lo tienen o lo pueden conseguir? Gracias!`)}`;
  return `<div class="no-results">
      <div><b>${lista.enOtras ? `En ${esc(getCatLabel(currentCat))} no hay "${esc(searchQuery)}"` : `Por ahora no tenemos "${esc(searchQuery)}"`}</b>
      <p>${lista.enOtras ? 'Pero sí en otras categorías:' : lista.variados ? 'Mirá algunas de las cosas que sí tenemos:' : 'Esto es lo más parecido y te puede servir:'}</p></div>
      ${lista.enOtras ? '' : `<a class="btn-card-wa" href="${esc(wa)}" target="_blank" rel="noopener">${WA_SVG} Preguntar si lo consiguen</a>`}</div>${cards}`;
}

function renderProducts() {
  const grid = document.getElementById('products-grid');
  if (!grid) return;

  const filtered = getFiltered();
  const toShow   = filtered.slice(0, visibleCount);
  document.getElementById('productos')?.classList.toggle('buscando', !!searchQuery && currentCat === 'all');

  // Update result count label
  const countEl = document.getElementById('products-result-count');
  if (countEl) {
    if (searchQuery) {
      if (filtered.length === 0) {
        countEl.textContent = '';
      } else if (_fuzzyActive) {
        countEl.textContent = `Lo más parecido a "${searchQuery}"`;
      } else {
        countEl.textContent = `${filtered.length} resultado${filtered.length !== 1 ? 's' : ''} para "${searchQuery}"`;
      }
    } else if (currentCat !== 'all') {
      countEl.textContent = `${filtered.length} producto${filtered.length !== 1 ? 's' : ''} en ${getCatLabel(currentCat)}`;
    } else {
      countEl.textContent = `${filtered.length} productos`;
    }
  }

  if (toShow.length === 0) {
    grid.innerHTML = searchQuery ? sugeridosHTML(filtered) : '<div class="no-results">Todavía no hay productos en esta categoría.</div>';
    markLoadedImages(grid);
  } else {
    grid.innerHTML = toShow.map(p => productCardHTML(p)).join('') + sugeridosHTML(filtered);
    // Cached images won't fire onload when injected via innerHTML — mark them now
    markLoadedImages(grid);
  }

  updateLoadMoreBtn(filtered);
}

function loadMore() {
  const grid = document.getElementById('products-grid');
  if (!grid) return;

  const filtered  = getFiltered();
  const from      = Math.min(visibleCount, filtered.length);
  visibleCount    = Math.min(visibleCount + PAGE_SIZE, filtered.length);
  const newItems  = filtered.slice(from, visibleCount);
  if (newItems.length === 0) return;
  if (window.EBTrack) window.EBTrack.loadMore(visibleCount);

  // Append only the new cards — existing cards never re-render or re-animate
  const tpl = document.createElement('template');
  tpl.innerHTML = newItems.map(p => productCardHTML(p)).join('');
  const newNodes = Array.from(tpl.content.children);
  newNodes.forEach(node => grid.appendChild(node));
  // Cached images won't fire onload when inserted via appendChild — mark them now
  newNodes.forEach(node => {
    const wrap = node.querySelector?.('.product-img-wrap');
    if (!wrap) return;
    const img = wrap.querySelector('img');
    if (img?.complete && img.naturalWidth > 0) wrap.classList.add('img-loaded');
  });

  updateLoadMoreBtn(filtered);
}

function filterByCat(cat) {
  currentCat    = cat;
  currentSubcat = 'all';
  visibleCount  = PAGE_SIZE;
  if (window.EBTrack) window.EBTrack.filterCat(cat);

  document.querySelectorAll('.filter-pill').forEach(b => b.classList.toggle('active', b.dataset.cat === cat));

  buildSubcatPills();
  renderProducts();
  document.getElementById('productos')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function filterBySubcat(sub) {
  currentSubcat = sub;
  visibleCount  = PAGE_SIZE;
  if (window.EBTrack) window.EBTrack.filterSubcat(sub, currentCat);
  document.querySelectorAll('.subfilter-pill').forEach(b => b.classList.toggle('active', b.dataset.subcat === sub));
  document.getElementById('subfilter-pills')?.classList.remove('abierto');  // ya eligió: se achica y aparecen los productos
  renderProducts();
}

function buildFilterPills() {
  const wrap = document.getElementById('filter-pills');
  if (!wrap) return;
  const all = [{ key: 'all', label: `Todos <small>${PRODUCTS.length}</small>` }, ...categoriasConProductos().map(c => ({
    key: c.key,
    label: `<span class="fp-i" aria-hidden="true">${c.icon || ''}</span>${esc(c.label)} <small>${PRODUCTS.filter(p => productHasCat(p, c.key)).length}</small>`
  }))];
  wrap.innerHTML = all.map(c =>
    `<button class="filter-pill ${c.key==='all'?'active':''}" data-cat="${c.key}" onclick="filterByCat('${c.key}')">${c.label}</button>`
  ).join('');
}

function buildSubcatPills() {
  const wrap = document.getElementById('subfilter-pills');
  if (!wrap) return;
  if (currentCat === 'all') { wrap.innerHTML = ''; wrap.classList.remove('visible'); return; }

  const subs = getSubcatsForCat(currentCat)
    .map(s => ({ ...s, count: PRODUCTS.filter(p => productHasCat(p, currentCat) && productHasSubcat(p, s.key)).length }))
    .filter(s => s.count > 0);

  if (subs.length === 0) { wrap.innerHTML = ''; wrap.classList.remove('visible'); return; }

  const total = PRODUCTS.filter(p => productHasCat(p, currentCat)).length;
  const pills = [{ key:'all', label: `Todas <small>${total}</small>` }, ...subs.map(s => ({
    key: s.key, label: `${esc(s.label)} <small>${s.count}</small>`
  }))];
  wrap.classList.add('visible');
  wrap.classList.remove('abierto');
  // En el celular se ven las que más productos tienen; el resto, con "Ver las N". Así los productos quedan cerca.
  const grandes = new Set([...subs].sort((a, b) => b.count - a.count).slice(0, subs.length > 6 ? 4 : 6).map(s => s.key));
  // el título y el recuadro dejan claro que esto está adentro de la categoría elegida
  wrap.innerHTML = `<p class="sub-tit">Dentro de <b>${esc(getCatLabel(currentCat))}</b></p>` + pills.map(s =>
    `<button class="subfilter-pill ${s.key==='all'?'active':''}${s.key === 'all' || grandes.has(s.key) ? '' : ' extra'}" data-subcat="${s.key}" onclick="filterBySubcat('${s.key}')">${s.label}</button>`
  ).join('') + (subs.length > grandes.size ? `<button type="button" class="sub-mas" onclick="this.parentNode.classList.add('abierto')">Ver las ${subs.length}</button>` : '');
}

/* ─── SEARCH ─── */
function initSearch() {
  const input = document.getElementById('search-input');
  if (!input) return;

  // Deep-link de búsqueda: ebtools.com.ar/?q=compresor prefiltra el catálogo
  // (habilita el SearchAction de Schema.org y permite compartir búsquedas).
  try {
    const q0 = new URLSearchParams(location.search).get('q');
    if (q0 && q0.trim()) {
      input.value = q0.trim();
      searchQuery = q0.trim();
    }
  } catch (_) {}

  // la lupa de la barra: baja hasta el buscador y deja listo para escribir
  const listo = () => { document.getElementById('buscar').scrollIntoView(); input.focus({ preventScroll: true }); };
  document.querySelectorAll('.nav-buscar').forEach(a => a.addEventListener('click', e => { e.preventDefault(); listo(); }));
  // Enter en el celular: cierra el teclado para que se vean los resultados
  input.addEventListener('keydown', e => { if (e.key === 'Enter') input.blur(); });

  let debounce, trackT;
  input.addEventListener('focus', pedirDescripciones);
  input.addEventListener('input', () => {
    pedirDescripciones();
    clearTimeout(debounce);
    debounce = setTimeout(() => {
      searchQuery  = input.value.trim();
      visibleCount = PAGE_SIZE;
      renderProducts();
    }, 150);
    // Trackeo aparte y más lento: solo la búsqueda "asentada" (1s sin tipear),
    // para no registrar cada tecla mientras el visitante escribe.
    clearTimeout(trackT);
    trackT = setTimeout(() => {
      const q = input.value.trim();
      if (q.length >= 2 && window.EBTrack) window.EBTrack.search(q, getFiltered().length);
    }, 1000);
  });
}

/* Lo que no viene con el catálogo se pide una sola vez, y recién cuando hace falta. Si falla, igual se busca por nombre y se ve la descripción corta. */
let _descripciones;
function pedirDescripciones() {
  if (!PRODUCTS.length) return;  // todavía no llegó el catálogo: lo pide mostrar()
  _descripciones ||= loadDescripciones().then(() => { if (searchQuery) renderProducts(); }).catch(() => { _descripciones = null; });
}
const pedirDetalle = p => p._detalle ||= loadDetalle(p).catch(() => { p._detalle = null; });

/* ─── MODAL ─── */
let modalOpen = false;

function openModal(id) {
  const p = getProductById(id);
  if (!p) return;
  window.__EB_PRODUCT_ID = id;
  if (window.EBTrack) window.EBTrack.productView(id, { meta: { source: 'modal', name: p.name, cats: p.cats || [] } });

  // Fade out the current image before swapping src — prevents the old
  // product photo from being briefly visible while the new one loads.
  const imgEl = document.getElementById('modal-img');
  imgEl.style.opacity = '0';
  const restoreOpacity = () => {
    imgEl.style.opacity = '1';
    imgEl.onload  = null;
    imgEl.onerror = null;
  };
  imgEl.onload  = restoreOpacity;
  imgEl.onerror = restoreOpacity;
  if (cors(p.img)) imgEl.crossOrigin = 'anonymous'; else imgEl.removeAttribute('crossorigin');
  imgEl.src = optimizeImgUrl(p.img, 960, 88);
  imgEl.alt = p.name;
  document.getElementById('modal-tag').textContent  = productCatLabels(p).join(' · ');
  document.getElementById('modal-name').textContent = p.name;
  document.getElementById('modal-desc').innerHTML   = descToHtml(p.desc || p.short);
  pedirDetalle(p).then(() => { if (modalOpen && window.__EB_PRODUCT_ID === id && p.desc) document.getElementById('modal-desc').innerHTML = descToHtml(p.desc); });
  document.getElementById('modal-wa-btn').href      = waMsg(p.name, p.id);
  document.getElementById('modal-page-btn').href    = `/producto/${p.id}`;
  const consultBtn = document.getElementById('modal-consult-btn');
  if (consultBtn && window.EBConsulta) {
    consultBtn.setAttribute('data-consult-id', p.id);
    consultBtn.onclick = () => EBConsulta.toggle(p.id, p.name);
    EBConsulta.sync();
  }

  const availEl = document.getElementById('modal-avail');
  if (availEl) {
    const avail = p.availability || 'available';
    const cfg = AVAIL[avail] || AVAIL.available;
    availEl.innerHTML = `<span class="avail-dot" style="background:${cfg.color}"></span>${cfg.label}`;
    availEl.style.display = 'flex';
  }

  const overlay = document.getElementById('modal-overlay');
  overlay.classList.add('open');
  document.body.style.overflow = 'hidden';
  modalOpen = true;
}

function closeModal() {
  document.getElementById('modal-overlay').classList.remove('open');
  document.body.style.overflow = '';
  modalOpen = false;
}

function initModal() {
  const marco = document.querySelector('.modal-img-side');
  if (marco && window.EBVisor) EBVisor.boton(marco, async () => {
    const p = getProductById(window.__EB_PRODUCT_ID);
    if (p) await Promise.race([pedirDetalle(p), new Promise(r => setTimeout(r, 1500))]);  // las demás fotos
    const fotos = [...new Set([p?.img, ...(p?.images || [])])].filter(u => u && !/\.(mp4|webm|mov|avi|mkv|ogv)(\?|$)|youtu\.?be/i.test(u));
    EBVisor.abrir({ nombre: p?.name, origen: () => marco, fotos: fotos.map((src, n) => ({ src, chica: n ? '' : optimizeImgUrl(src, 960, 88) })) });
  });
  const overlay = document.getElementById('modal-overlay');
  overlay?.addEventListener('click', e => { if (e.target === overlay) closeModal(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && modalOpen) closeModal(); });
}

/* ─── ANCHOR SCROLL SIN HASH EN URL ─── */
/* Links href="#seccion" → scroll suave al destino, URL queda limpia (sin #hash). */
function initAnchorScroll() {
  const NAVBAR_H = 68;
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const hash = a.getAttribute('href');
    if (!hash || hash === '#') return;
    const target = document.querySelector(hash);
    if (!target) return;
    e.preventDefault();
    const top = target.getBoundingClientRect().top + window.scrollY - NAVBAR_H;
    window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
    history.replaceState(null, '', location.pathname);
  });
}

/* ─── SCROLL TO TOP ─── */
function initScrollTop() {
  const btn = document.getElementById('scroll-top');
  if (!btn) return;
  window.addEventListener('scroll', () => {
    btn.classList.toggle('visible', window.scrollY > 500);
  }, { passive: true });
}



/* ─── SITE BANNER ─── */
function initBanner() {
  const banner = document.getElementById('site-banner');
  const textEl = document.getElementById('site-banner-text');
  if (!banner || !textEl) return;
  const data = window.SITE_BANNER;
  if (!data || !data.active || !data.text) { banner.style.display = 'none'; return; }
  textEl.textContent = data.text;
  banner.style.display = 'flex';
}

function dismissBanner() {
  const banner = document.getElementById('site-banner');
  if (banner) banner.style.display = 'none';
}

/* ─── INIT ─── */
// Todo lo que depende de los datos. Se puede llamar de nuevo si Supabase llega tarde.
function renderAllDataDependent() {
  renderPortada();
  buildFilterPills();
  buildSubcatPills();
  renderProducts();
}

/* Al llegar desde otra página a #productos, #nosotros, etc., lo de arriba todavía no está dibujado y el navegador se queda corto:
   cuando ya está todo se acomoda de una, salvo que la persona ya se haya movido. */
let seMovio = false;
['wheel', 'touchmove', 'keydown', 'pointerdown'].forEach(ev => window.addEventListener(ev, () => { seMovio = true; }, { once: true, passive: true }));
function acomodarAncla() {
  const destino = location.hash.length > 1 && document.getElementById(location.hash.slice(1));
  if (!destino || seMovio) return;
  const barra = document.getElementById('navbar')?.offsetHeight || 0;
  const buscar = destino.id === 'buscar';  // desde la lupa de otra página: con aire arriba y listo para escribir
  window.scrollTo({ top: Math.max(0, destino.getBoundingClientRect().top + window.scrollY - barra - (buscar ? 16 : 0)), behavior: 'instant' });
  if (buscar) destino.querySelector('input').focus({ preventScroll: true });
}

/* La base no respondió: se avisa y se ofrecen las páginas fijas de cada categoría, que no dependen de ella. */
function catalogoCaido() {
  initBanner();
  const links = [...document.querySelectorAll('.footer-cats a[href^="/categoria/"]')].map(a => `<a href="${esc(a.getAttribute('href'))}">${esc(a.textContent)}</a>`).join(' · ');
  document.getElementById('products-grid').innerHTML = `<div class="no-results">No pudimos cargar el buscador de productos. Probá recargar la página o entrá por categoría:<br>${links}</div>`;
}

document.addEventListener('DOMContentLoaded', async () => {
  initNavbar();
  initHeroFrases();
  initMaquinas();
  initMapa();
  initAnchorScroll();
  initSearch();
  initModal();
  initScrollTop();
  renderProductSkeletons(PAGE_SIZE);  // mantiene el alto mientras llegan los productos

  const mostrar = () => {
    renderAllDataDependent(); initBanner(); acomodarAncla();
    if (searchQuery) pedirDescripciones();  // ya estaba buscando
  };
  const carga = loadDataFromSupabase().catch(() => false);
  if (await Promise.race([carga, new Promise(r => setTimeout(r, 10000))])) return mostrar();
  catalogoCaido();
  carga.then(ok => { if (ok) mostrar(); });  // respondió tarde: se muestra igual
});
