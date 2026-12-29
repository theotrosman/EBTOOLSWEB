/* ===== EBTOOLS — PRODUCT PAGE JS =====
   Cada producto tiene su página fija en /producto/N (scripts/prerender.py). Esta queda para los recién cargados, que todavía no la tienen:
   404.html los trae acá como /producto?nuevo=N. Los links viejos con ?id=N van a la fija (vercel.json). */
const esNuevo = () => new URLSearchParams(location.search).has('nuevo');
function pedido() { const q = new URLSearchParams(location.search); return Number(q.get('nuevo') || q.get('id')); }

/* ─── TEXT FORMATTING ─── */
function descToHtml(text) {
  return String(text ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\n/g, '<br>');
}

/* Pide la foto de manera que js/fotos.js pueda leerla para encuadrarla (Supabase lo permite; otros sitios, no siempre). */
const cors = url => /^https:\/\/[^/]+\.supabase\.co\//.test(url || '') ? ' crossorigin="anonymous"' : '';

/* ─── IMAGE OPTIMIZATION ─── */
/* Same Supabase render/image transform used on the homepage — resizes and
   converts to WebP before the browser downloads the bytes. External
   (non-Supabase) URLs pass through unchanged.
   `resize=contain` is REQUIRED so Supabase scales proportionally: without it a
   1200×1200 square comes back as 640×1200 (squished). */
function optimizeImgUrl(url, width = 480, quality = 82) {
  if (!url) return url;
  const m = url.match(/^(https:\/\/[^/]+\.supabase\.co\/storage\/v1\/)object\/(public\/.+?)(\?.*)?$/);
  if (!m) return url;
  const propia = window.fotoPropia?.(url, width);
  if (propia) return propia;
  return `${m[1]}render/image/${m[2]}?width=${width}&resize=contain&format=webp&quality=${quality}`;
}

/* Retry with the original URL if the transform fails; if that also fails,
   fall back to hiding the broken slide instead of an invisible blank image. */
function onProductImgError(img, originalUrl, onFinalFail) {
  if (originalUrl && img.src !== originalUrl) {
    img.onerror = () => onProductImgError(img, null, onFinalFail);
    img.src = originalUrl;
  } else {
    onFinalFail(img);
  }
}

function initNavbar() {
  const navbar = document.querySelector('.navbar');
  const toggle = document.getElementById('nav-toggle');
  const menu   = document.getElementById('nav-menu');
  window.addEventListener('scroll', () => {
    navbar.classList.toggle('scrolled', window.scrollY > 30);
  }, { passive: true });
  toggle?.addEventListener('click', () => menu.classList.toggle('open'));
  document.querySelectorAll('.nav-menu a').forEach(a => {
    a.addEventListener('click', () => menu.classList.remove('open'));
  });
}

/* El link apunta a un producto que no existe o ya no está publicado: buscador, contacto y destacados en lugar de una ficha vacía */
function productoNoEncontrado() {
  document.title = 'Producto no encontrado — EBTOOLS';
  let robots = document.querySelector('meta[name="robots"]');
  if (!robots) { robots = document.createElement('meta'); robots.name = 'robots'; document.head.appendChild(robots); }
  robots.content = 'noindex, follow';  // que Google no guarde esta página
  document.querySelectorAll('#breadcrumb, #product-hero, #videos-section, .cta-final').forEach(el => { el.style.display = 'none'; });
  document.getElementById('sin-producto').hidden = false;
}

function renderDestacados() {
  const destacados = PRODUCTS.filter(p => p.featured && p.img).sort((a, b) => a.featured_sort - b.featured_sort).slice(0, 4);
  if (!destacados.length) { document.getElementById('related-section').style.display = 'none'; return; }
  document.getElementById('related-title').textContent = 'Productos destacados';
  document.getElementById('related-grid').innerHTML = destacados.map(relatedCardHTML).join('');
}

function renderProduct() {
  const product = getProductById(pedido());

  if (!product) {
    productoNoEncontrado();
    return null;
  }

  window.__EB_PRODUCT_ID = product.id;
  if (window.EBTrack) window.EBTrack.productView(product.id, { meta: { source: 'page', name: product.name, cats: product.cats || [] } });

  // Update meta
  document.title = `${product.name} — EBTOOLS`;
  document.getElementById('meta-desc').content = product.desc.slice(0, 160);
  applyProductSEO(product);

  // Breadcrumb
  document.getElementById('breadcrumb-cat').textContent  = getCatLabel(primaryCat(product));
  document.getElementById('breadcrumb-name').textContent = product.name;

  document.getElementById('product-cat').textContent  = productCatLabels(product).join(' · ');
  document.getElementById('product-name').textContent = product.name;
  document.getElementById('product-desc').innerHTML = descToHtml(product.desc);

  // WhatsApp links
  const waLink = waMsg(product.name, product.id);
  document.getElementById('product-wa-btn').href = waLink;
  document.getElementById('wa-float-link').href  = waLink;
  document.getElementById('cta-wa-btn').href     = waLink;
  const consultBtn = document.getElementById('product-consult-btn');
  if (consultBtn && window.EBConsulta) {
    consultBtn.setAttribute('data-consult-id', product.id);
    consultBtn.addEventListener('click', () => EBConsulta.toggle(product.id, product.name));
    EBConsulta.sync();
  } else if (consultBtn) consultBtn.style.display = 'none';

  // Carrusel: fotos + videos integrados en el mismo carrete
  initCarousel(product);
  initVisor(product);
  return product;
}

/* ─── SEO: OG/Twitter dinámicos + datos estructurados del producto ─── */
function applyProductSEO(product) {
  // Canonical apunta a la página estática pre-renderizada (crawleable sin JS),
  // así se consolidan las señales SEO en una sola URL por producto.
  const url = `https://www.ebtools.com.ar/producto/${product.id}`;
  const desc = (product.short || product.desc || '').slice(0, 200);
  const img = product.img || 'https://www.ebtools.com.ar/assets/logo.png';
  const title = `${product.name} — EBTOOLS`;

  const setAttr = (id, attr, val) => { const el = document.getElementById(id); if (el) el.setAttribute(attr, val); };
  setAttr('canonical-link', 'href', url);
  setAttr('og-title', 'content', title);
  setAttr('og-desc', 'content', desc);
  setAttr('og-url', 'content', url);
  setAttr('og-image', 'content', img);
  setAttr('tw-title', 'content', title);
  setAttr('tw-desc', 'content', desc);
  setAttr('tw-image', 'content', img);

  const cats = (typeof productCatLabels === 'function') ? productCatLabels(product).join(', ') : '';
  const ld = {
    '@context': 'https://schema.org/',
    '@graph': [
      {
        // no va como "Product": Google lo da por inválido sin precio, reseñas o puntaje, y acá no se publican
        '@type': 'ItemPage',
        '@id': url + '#page',
        name: product.name,
        image: [img].concat(Array.isArray(product.images) ? product.images.filter(Boolean) : []),
        description: product.desc || product.short || '',
        keywords: cats,
        about: { '@type': 'Thing', name: product.name, identifier: 'EBT-' + product.id },
        inLanguage: 'es-AR',
        url: url
      },
      {
        '@type': 'BreadcrumbList',
        itemListElement: [
          { '@type': 'ListItem', position: 1, name: 'Inicio', item: 'https://www.ebtools.com.ar/' },
          { '@type': 'ListItem', position: 2, name: 'Productos', item: 'https://www.ebtools.com.ar/#productos' },
          { '@type': 'ListItem', position: 3, name: (typeof getCatLabel === 'function' ? getCatLabel(primaryCat(product)) : ''), item: 'https://www.ebtools.com.ar/categoria/' + primaryCat(product) },
          { '@type': 'ListItem', position: 4, name: product.name, item: url }
        ]
      }
    ]
  };
  const tag = document.getElementById('ld-product');
  if (tag) tag.textContent = JSON.stringify(ld);
}

/* ========== CAROUSEL (fotos + videos integrados) ========== */
const CAROUSEL = { items: [], index: 0 };

/* Parsea una URL de video para saber qué tipo es:
   - YouTube: { type: 'yt', id, url }
   - Archivo de video directo (.mp4/.webm/.mov/etc.): { type: 'vid', url }
   - Imagen:  { type: 'img', url } */
function parseMediaItem(url) {
  const ytMatch = url.match(/(?:youtube\.com\/(?:watch\?v=|embed\/)|youtu\.be\/)([a-zA-Z0-9_-]{11})/);
  if (ytMatch) return { type: 'yt', id: ytMatch[1], url };
  if (/\.(mp4|webm|mov|avi|mkv|ogv)(\?|$)/i.test(url)) return { type: 'vid', url };
  return { type: 'img', url };
}

const PLAY_SVG_LG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" width="28" height="28"><polygon points="6 4 20 12 6 20"/></svg>`;
const PLAY_SVG_SM = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" width="14" height="14"><polygon points="6 4 20 12 6 20"/></svg>`;
const YT_BADGE_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" width="11" height="11"><path d="M21.582 6.186a2.506 2.506 0 0 0-1.768-1.768C18.254 4 12 4 12 4s-6.254 0-7.814.418a2.506 2.506 0 0 0-1.768 1.768C2 7.746 2 12 2 12s0 4.254.418 5.814a2.506 2.506 0 0 0 1.768 1.768C5.746 20 12 20 12 20s6.254 0 7.814-.418a2.506 2.506 0 0 0 1.768-1.768C22 16.254 22 12 22 12s0-4.254-.418-5.814zM10 15.5v-7l6 3.5-6 3.5z"/></svg>`;

function buildSlideHtml(item, i, productName) {
  if (item.type === 'yt') {
    const poster = `https://i.ytimg.com/vi/${item.id}/hqdefault.jpg`;
    return `<div class="carousel-slide carousel-slide--yt" data-idx="${i}" data-yt="${esc(item.id)}">
      <img src="${esc(poster)}" alt="Video ${i + 1} — ${esc(productName)}" loading="lazy"
           onerror="this.src='https://i.ytimg.com/vi/${esc(item.id)}/mqdefault.jpg'">
      <div class="slide-play-btn">${PLAY_SVG_LG}</div>
      <span class="slide-yt-badge">${YT_BADGE_SVG} YouTube</span>
    </div>`;
  }
  if (item.type === 'vid') {
    return `<div class="carousel-slide carousel-slide--vid" data-idx="${i}">
      <video src="${esc(item.url)}" playsinline preload="none"
             onerror="this.parentElement.style.display='none'"></video>
      <div class="slide-play-btn">${PLAY_SVG_LG}</div>
    </div>`;
  }
  // img
  const src = optimizeImgUrl(item.url, 900, 85);
  return `<div class="carousel-slide" data-idx="${i}">
    <img${cors(item.url)} src="${esc(src)}" alt="${esc(productName)} — imagen ${i + 1}"
         loading="${i === 0 ? 'eager' : 'lazy'}" decoding="async"
         ${src !== item.url ? `data-original="${esc(item.url)}" ` : ''}onerror="onProductImgError(this, this.dataset.original, el => el.parentElement.classList.add('carousel-slide--error'))">
  </div>`;
}

function buildThumbHtml(item, i) {
  if (item.type === 'yt') {
    const poster = `https://i.ytimg.com/vi/${item.id}/hqdefault.jpg`;
    return `<button class="gallery-thumb gallery-thumb--yt ${i === 0 ? 'active' : ''}" data-go="${i}" aria-label="Video ${i + 1}">
      <img src="${esc(poster)}" alt="" loading="lazy">
      <span class="thumb-play-icon">${PLAY_SVG_SM}</span>
    </button>`;
  }
  if (item.type === 'vid') {
    return `<button class="gallery-thumb gallery-thumb--vid ${i === 0 ? 'active' : ''}" data-go="${i}" aria-label="Video ${i + 1}">
      <span class="thumb-play-icon">${PLAY_SVG_SM}</span>
    </button>`;
  }
  const thumbSrc = optimizeImgUrl(item.url, 120, 75);
  return `<button class="gallery-thumb ${i === 0 ? 'active' : ''}" data-go="${i}" aria-label="Imagen ${i + 1}">
    <img${cors(item.url)} src="${esc(thumbSrc)}" alt="" loading="lazy"
         ${thumbSrc !== item.url ? `data-original="${esc(item.url)}" ` : ''}onerror="onProductImgError(this, this.dataset.original, el => el.parentElement.style.display='none')">
  </button>`;
}

function initCarousel(product) {
  const wrapEl   = document.getElementById('carousel');
  const trackEl  = document.getElementById('carousel-track');
  const dotsEl   = document.getElementById('carousel-dots');
  const thumbsEl = document.getElementById('gallery-thumbs');
  const counterEl= document.getElementById('carousel-counter');
  const prevBtn  = document.getElementById('carousel-prev');
  const nextBtn  = document.getElementById('carousel-next');
  if (!wrapEl || !trackEl) return;

  // Construir lista de media: primero fotos, luego videos
  const imgUrls = [product.img, ...(product.images || [])].filter(u => u && u.trim());
  const vidUrls = (product.videos || []).filter(u => u && u.trim());
  const items   = [...imgUrls.map(parseMediaItem), ...vidUrls.map(parseMediaItem)];

  CAROUSEL.items = items;
  CAROUSEL.index = 0;

  if (!items.length) { wrapEl.style.display = 'none'; return; }

  // Ocultar sección de videos separada (están integrados en el carrusel)
  const vidSection = document.getElementById('videos-section');
  if (vidSection) vidSection.style.display = 'none';

  // Slides
  trackEl.innerHTML = items.map((item, i) => buildSlideHtml(item, i, product.name)).join('');

  // YT click-to-play dentro del slide
  trackEl.querySelectorAll('.carousel-slide--yt').forEach(slide => {
    slide.addEventListener('click', () => {
      if (slide.classList.contains('playing')) return;
      const id = slide.dataset.yt;
      slide.classList.add('playing');
      slide.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0"
        title="Video del producto" frameborder="0" allowfullscreen
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"></iframe>`;
    });
  });

  // Video directo click-to-play — igual que YT: botón grande centrado, click activa controles nativos
  trackEl.querySelectorAll('.carousel-slide--vid').forEach(slide => {
    const video = slide.querySelector('video');
    const playBtn = slide.querySelector('.slide-play-btn');
    if (!video || !playBtn) return;

    slide.addEventListener('click', () => {
      if (slide.classList.contains('playing')) return;
      video.controls = true;
      playBtn.style.display = 'none';
      slide.classList.add('playing');
      video.play();
    });

    // Al terminar el video: vuelve al estado inicial con el botón grande
    video.addEventListener('ended', () => {
      slide.classList.remove('playing');
      video.controls = false;
      video.currentTime = 0;
      playBtn.style.display = '';
    });
  });

  // Dots + thumbs solo si hay más de 1 item
  const showNav = items.length > 1;
  wrapEl.classList.toggle('has-multiple', showNav);

  if (dotsEl) {
    dotsEl.innerHTML = showNav
      ? items.map((_, i) =>
          `<button class="carousel-dot ${i === 0 ? 'active' : ''}" data-go="${i}" aria-label="Ítem ${i + 1}"></button>`
        ).join('')
      : '';
  }

  if (thumbsEl) {
    thumbsEl.innerHTML = showNav
      ? items.map((item, i) => buildThumbHtml(item, i)).join('')
      : '';
  }

  if (counterEl) counterEl.textContent = `1 / ${items.length}`;
  if (counterEl) counterEl.style.display = showNav ? '' : 'none';

  // Listeners
  prevBtn?.addEventListener('click', () => goCarousel(-1));
  nextBtn?.addEventListener('click', () => goCarousel(+1));
  dotsEl?.addEventListener('click', e => {
    const b = e.target.closest('button[data-go]');
    if (b) goCarouselTo(Number(b.dataset.go));
  });
  thumbsEl?.addEventListener('click', e => {
    const b = e.target.closest('button[data-go]');
    if (b) goCarouselTo(Number(b.dataset.go));
  });

  // Teclado (← →)
  document.addEventListener('keydown', e => {
    if (!showNav) return;
    if (e.target.matches('input, textarea, select')) return;
    if (e.key === 'ArrowLeft')  goCarousel(-1);
    if (e.key === 'ArrowRight') goCarousel(+1);
  });

  // Swipe en mobile
  bindCarouselSwipe(trackEl);

  goCarouselTo(0);
}

/* Fotos a pantalla completa (js/visor.js). Las fotos van primero en el carrusel: comparten el número con el visor. */
function initVisor(product) {
  const marco = document.querySelector('.carousel-stage');
  const fotos = CAROUSEL.items.filter(x => x.type === 'img').map(x => ({ src: x.url, chica: optimizeImgUrl(x.url, 900, 85), mini: optimizeImgUrl(x.url, 120, 75) }));
  if (!marco || !fotos.length || !window.EBVisor) return;
  EBVisor.boton(marco, () => EBVisor.abrir({
    fotos, nombre: product.name, origen: () => marco, alCambiar: goCarouselTo,
    indice: CAROUSEL.index < fotos.length ? CAROUSEL.index : 0,
  }));
}

function goCarousel(delta) {
  if (!CAROUSEL.items.length) return;
  const next = (CAROUSEL.index + delta + CAROUSEL.items.length) % CAROUSEL.items.length;
  goCarouselTo(next);
}

function goCarouselTo(idx) {
  const trackEl = document.getElementById('carousel-track');
  const counter = document.getElementById('carousel-counter');
  if (!trackEl) return;
  CAROUSEL.index = idx;
  trackEl.style.transform = `translateX(-${idx * 100}%)`;
  if (counter) counter.textContent = `${idx + 1} / ${CAROUSEL.items.length}`;
  document.querySelectorAll('.carousel-dot').forEach((d, i) => d.classList.toggle('active', i === idx));
  document.querySelectorAll('.gallery-thumb').forEach((d, i) => d.classList.toggle('active', i === idx));
  // Auto-scroll del thumb activo dentro del contenedor de thumbs (sin afectar
  // el scroll vertical de la página).
  const thumbsWrap = document.getElementById('gallery-thumbs');
  const activeThumb = thumbsWrap?.querySelector('.gallery-thumb.active');
  if (thumbsWrap && activeThumb) {
    const wrapRect = thumbsWrap.getBoundingClientRect();
    const thumbRect = activeThumb.getBoundingClientRect();
    const offsetWithin = thumbRect.left - wrapRect.left + thumbsWrap.scrollLeft;
    const targetLeft = offsetWithin - (wrapRect.width / 2) + (thumbRect.width / 2);
    thumbsWrap.scrollTo({ left: targetLeft, behavior: 'smooth' });
  }
}

function bindCarouselSwipe(el) {
  let startX = 0, dx = 0, dragging = false;
  el.addEventListener('touchstart', e => {
    dragging = true; startX = e.touches[0].clientX; dx = 0;
  }, { passive: true });
  el.addEventListener('touchmove', e => {
    if (!dragging) return;
    dx = e.touches[0].clientX - startX;
  }, { passive: true });
  el.addEventListener('touchend', () => {
    if (!dragging) return;
    dragging = false;
    if (Math.abs(dx) > 40) goCarousel(dx < 0 ? +1 : -1);
  });
}


function renderRelated(product) {
  const related = getRelated(product, 12);
  const grid    = document.getElementById('related-grid');
  const title   = document.getElementById('related-title');

  if (!related.length) {
    document.getElementById('related-section').style.display = 'none';
    return;
  }

  const hasCustom = Array.isArray(product.related_ids) && product.related_ids.length;
  title.textContent = hasCustom
    ? 'Productos recomendados'
    : `Más herramientas de ${getCatLabel(primaryCat(product))}`;

  grid.innerHTML = related.map(relatedCardHTML).join('');
}

function relatedCardHTML(p) {
  return `
    <a href="/producto/${Number(p.id)}" class="related-card">
      <img${cors(p.img)} src="${esc(optimizeImgUrl(p.img, 480, 82))}" alt="${esc(p.name)}" loading="lazy" decoding="async">
      <div class="related-card-body">
        <div class="related-card-name">${esc(p.name)}</div>
        <div class="related-card-cat">${esc(getCatLabel(primaryCat(p)))}</div>
      </div>
    </a>`;
}

document.addEventListener('DOMContentLoaded', async () => {
  initNavbar();
  const id = pedido();
  const datos = await loadProductoFromSupabase(id).catch(() => null);
  if (!datos && !esNuevo() && Number.isInteger(id) && id > 0) return void location.replace(`/producto/${id}`);  // la base no respondió: la página fija no depende de ella
  if (datos?.producto) PRODUCTS = [datos.producto];
  const producto = renderProduct();

  // los relacionados están más abajo: llegan después y no demoran la ficha
  const otros = await datos?.resto || [];
  PRODUCTS = otros.map(p => (p.id === producto?.id ? producto : p));
  if (producto && !PRODUCTS.includes(producto)) PRODUCTS.unshift(producto);
  if (producto) renderRelated(producto); else renderDestacados();
});
