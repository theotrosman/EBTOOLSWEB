/* ===== LA GUÍA =====
   El bot, abajo a la izquierda en todas las pestañas: da un consejo según lo que estás viendo y te muestra dónde tocar.
   Habla solo una vez por día en cada pestaña; después espera a que lo toques. No guarda ni manda ningún dato.
   Los consejos de adentro de Prospección no están acá: los manda la herramienta, que se descarga recién con el PIN. */
(function () {
  'use strict';
  const NOMBRE = 'EBoti';
  const uno = (n, s, p) => `${n.toLocaleString('es-AR')} ${n === 1 ? s : p}`;
  // los productos que ya cargó el panel (panel.js), para dar consejos con números de verdad
  const prods = () => { try { return state.products || []; } catch (_) { return []; } };
  const cuantos = f => prods().filter(f).length;

  const CONSEJOS = {
    productos: () => {
      const cat = cuantos(p => p.active && !(p.cats || []).length && !p.cat), foto = cuantos(p => p.active && !p.img), txt = cuantos(p => p.active && !p.descr && !p.short), no = cuantos(p => p.availability === 'out_of_stock');
      return [
        cat && { t: `Hay ${uno(cat, 'producto sin categoría', 'productos sin categoría')}. Sin categoría no se encuentra al filtrar. Tocá Editar y elegile una.`, ver: '.tag.warn' },
        foto && { t: `Hay ${uno(foto, 'producto sin foto', 'productos sin foto')}. Sin foto es difícil que alguien pregunte.`, ver: '#product-search' },
        txt && { t: `Hay ${uno(txt, 'producto sin descripción', 'productos sin descripción')}. Con dos líneas que digan para qué sirve ya alcanza.`, ver: '#product-search' },
        { t: '¿Cargás algo nuevo? Empezá por acá. Lo único obligatorio es el nombre y una categoría.', ver: '#new-product-btn' },
        { t: 'Para encontrar un producto rápido, escribí una parte del nombre.', ver: '#product-search' },
        { t: 'Antes de borrar un producto, probá ocultarlo: lo editás, lo destildás y deja de verse en la web, pero no lo perdés.', ver: '#products-table .icon-btn' },
        no && { t: `Tenés ${uno(no, 'producto marcado', 'productos marcados')} sin stock. Cuando vuelva a entrar, acordate de cambiarlo.`, ver: '#product-search' },
      ];
    },
    categorias: () => [
      { t: 'Las categorías son los grupos grandes del catálogo. Con pocas y claras, la gente encuentra más fácil.', ver: '#cats-table' },
      { t: 'También podés buscar un producto acá para ver en qué categoría está.', ver: '#cat-search' },
      { t: '¿Falta un grupo? Se crea desde este botón.', ver: '#new-cat-btn' },
    ],
    subcategorias: () => [
      { t: 'Las subcategorías van adentro de una categoría. Por ejemplo: Gastronomía, y adentro Embutidoras.', ver: '#subcats-table' },
      { t: 'Elegí una categoría acá para ver solo las suyas.', ver: '#subcat-cat-filter' },
    ],
    destacados: () => [
      { t: 'Estos son los productos que rotan arriba de todo en la página de inicio. Poné los que más querés vender.', ver: '#featured-table' },
      { t: 'El número es el orden: el 1 aparece primero.', ver: '#featured-table input[type=number]' },
      { t: 'Cuando termines, tocá Guardar cambios. Si no, no se guarda.', ver: '#save-featured-btn' },
    ],
    catalogo: () => [
      { t: 'Acá elegís lo primero que se ve al abrir el catálogo, antes de tocar "Ver más".', ver: '#catalog-table' },
      { t: 'Cuando termines, tocá Guardar cambios. Si no, no se guarda.', ver: '#save-catalog-btn' },
    ],
    orden: () => [
      { t: 'Arrastrá los productos desde los puntitos de la izquierda para acomodarlos. Dejá juntos los parecidos.', ver: '#order-table' },
      { t: 'Podés ordenar todo el catálogo o una sola categoría. Se elige acá.', ver: '#order-context' },
      { t: 'Cuando termines, tocá Guardar cambios. Si no, no se guarda.', ver: '#save-order-btn' },
    ],
    estadisticas: () => [
      { t: 'Si mirás una sola cosa, que sea esta: qué productos consultan por WhatsApp. Esos van bien en Destacados.', ver: '#stats-wa-products' },
      { t: 'Acá ves lo que la gente buscó y no encontró. Puede ser algo para cargar, o un producto con otro nombre.', ver: '#stats-searches-empty' },
      { t: 'Cambiá los días acá. Con 30 días se entiende mejor que con uno solo.', ver: '#stats-range' },
    ],
    mail: () => [
      { t: 'Estas son las empresas que entraron a la web desde un mail. Si alguna entró varias veces, es buen momento para llamarla.', ver: '#mail-leads' },
      { t: 'Acá ves qué producto miraron. Te sirve para saber de qué hablarles.', ver: '#mail-products' },
    ],
    banner: () => [
      { t: 'El banner es la tira que aparece arriba de todo en la web. Sirve para una promo o para avisar que cierran por feriado.', ver: '#banner-text' },
      { t: 'Escribilo corto: en el celular entran pocas palabras.', ver: '#banner-text' },
      { t: 'Para sacarlo no hace falta borrar el texto: destildá esto y guardá.', ver: '#banner-active' },
    ],
    pin: () => [{ t: 'Ingresá el PIN para entrar. Tenés 3 intentos cada 4 horas.' }],
  };

  const CARA = `<svg viewBox="66 8 128 104" aria-hidden="true" focusable="false"><path d="M130 38 V24" stroke="#2b2f36" stroke-width="5" stroke-linecap="round"/><circle class="g-led" cx="130" cy="19" r="7" fill="#F47B20"/>
    <rect x="72" y="58" width="12" height="26" rx="6" fill="#2b2f36"/><rect x="176" y="58" width="12" height="26" rx="6" fill="#2b2f36"/><rect x="80" y="36" width="100" height="68" rx="22" fill="#F47B20"/><rect x="90" y="47" width="80" height="46" rx="14" fill="#16181c"/>
    <g class="g-ojos" fill="#fff"><rect x="107" y="58" width="11" height="17" rx="5.5"/><rect x="142" y="58" width="11" height="17" rx="5.5"/></g><path d="M122 82 q8 6 16 0" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round"/></svg>`;
  const CSS = `body.con-guia{padding-bottom:88px}#guia{position:fixed;left:16px;bottom:16px;z-index:40;display:flex;align-items:flex-end;gap:10px;font-family:Inter,system-ui,sans-serif;pointer-events:none}#guia[hidden]{display:none}#guia>*{pointer-events:auto}
#guia-b{position:relative;width:64px;height:64px;flex:none;padding:7px;border:2px solid #16181c;border-radius:20px;background:#fff;cursor:pointer;transition:transform .15s ease-out}#guia-b:hover{transform:translateY(-3px)}#guia-b svg{display:block;width:100%;height:100%}
#guia-b.nuevo::after{content:"";position:absolute;right:-5px;top:-5px;width:14px;height:14px;border-radius:50%;background:#c0392b;border:2px solid #fff}
#guia-g{position:relative;width:310px;max-width:calc(100vw - 118px);padding:14px 16px 12px;border-radius:16px 16px 16px 4px;background:#16181c;color:#fff;box-shadow:0 10px 28px rgba(0,0,0,.22);transform-origin:0 100%;animation:guia-sale .2s ease-out}#guia-g[hidden]{display:none}
#guia-g p{margin:0 22px 12px 0;font-size:.92rem;line-height:1.5}#guia-g div{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
#guia-g button{min-height:36px;padding:0 13px;border-radius:9px;border:1px solid #6a6e76;background:none;color:#fff;font:inherit;font-size:.84rem;font-weight:700;cursor:pointer}#guia-g button:hover{background:#2f3238}#guia-g button.si{background:#F47B20;border-color:#F47B20;color:#1a0d02}#guia-g button.si:hover{background:#ff9340}
#guia-g #guia-x{position:absolute;right:4px;top:4px;width:36px;min-height:36px;padding:0;border:0;font-size:1.1rem}#guia-g #guia-m{margin-left:auto;padding:0 2px;border:0;font-weight:500;font-size:.78rem;color:#c9ccd2;text-decoration:underline;text-underline-offset:3px}#guia-g #guia-m:hover{background:none;color:#fff}
#guia button:focus-visible{outline:3px solid #f7b27c;outline-offset:2px}
.guia-foco{outline:4px solid #F47B20!important;outline-offset:5px!important;border-radius:8px;animation:guia-late .7s ease-in-out 3}
@keyframes guia-late{50%{outline-color:#ffd2ad}}@keyframes guia-sale{from{opacity:0;transform:scale(.94)}}@keyframes guia-pest{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.1)}}
#guia .g-ojos{transform-origin:130px 67px;animation:guia-pest 5s infinite}
@media(max-width:560px){#guia{left:10px;bottom:10px;gap:8px}#guia-b{width:54px;height:54px;border-radius:17px}#guia-g button{min-height:42px}}
@media(prefers-reduced-motion:reduce){#guia *,.guia-foco{animation:none!important;transition:none!important}}`;

  let mem = {};
  try { mem = JSON.parse(localStorage.getItem('guia') || '{}') || {}; } catch (_) { /* sin memoria: habla igual */ }
  const recordar = () => { try { localStorage.setItem('guia', JSON.stringify(mem)); } catch (_) { /* modo privado */ } };
  const hoy = () => new Date().toDateString();
  let el, vista = '', lista = [], i = 0, reloj = null, adentro = null;

  function armar() {
    if (el) return;
    document.head.appendChild(Object.assign(document.createElement('style'), { textContent: CSS }));
    el = Object.assign(document.createElement('div'), { id: 'guia', hidden: true });
    el.innerHTML = `<button id="guia-b" aria-label="Consejos de ${NOMBRE}" aria-expanded="false">${CARA}</button>
      <section id="guia-g" role="status" hidden><button id="guia-x" aria-label="Cerrar">✕</button><p></p><div><button class="si" id="guia-v">Mostrame</button><button id="guia-o">Otro consejo</button><button id="guia-m"></button></div></section>`;
    document.body.appendChild(el);
    document.body.classList.add('con-guia');  // para que nunca tape el último botón
    const g = q('guia-g');
    q('guia-b').addEventListener('click', () => g.hidden ? hablar() : callar());
    q('guia-x').addEventListener('click', callar);
    q('guia-o').addEventListener('click', () => { i = (i + 1) % lista.length; hablar(); });
    q('guia-v').addEventListener('click', mostrar);
    q('guia-m').addEventListener('click', () => { mem.callado = !mem.callado; recordar(); boton(); if (mem.callado) callar(); });
    g.addEventListener('pointerenter', () => clearTimeout(reloj)); g.addEventListener('focusin', () => clearTimeout(reloj));
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !g.hidden) callar(); });
  }
  const q = id => document.getElementById(id);
  const boton = () => { q('guia-m').textContent = mem.callado ? 'Volver a hablar solo' : 'No hablar solo'; };
  const donde = c => { try { return c && c.ver ? [...document.querySelectorAll(c.ver)].find(x => x.offsetParent) : null; } catch (_) { return null; } };

  function hablar() {
    if (!lista.length) return;
    clearTimeout(reloj);
    const c = lista[i] || lista[0];
    q('guia-g').querySelector('p').textContent = c.t;
    q('guia-v').hidden = !donde(c); q('guia-v').textContent = c.boton || 'Mostrame'; q('guia-o').hidden = lista.length < 2;
    boton(); q('guia-g').hidden = false; q('guia-b').classList.remove('nuevo'); q('guia-b').setAttribute('aria-expanded', 'true');
  }
  function callar() { clearTimeout(reloj); q('guia-g').hidden = true; q('guia-b').setAttribute('aria-expanded', 'false'); }
  function mostrar() {
    const c = lista[i], x = donde(c); if (!x) return;
    if (c.tocar) { callar(); return x.click(); }
    const suave = matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth';
    x.scrollIntoView({ behavior: suave, block: 'center' });
    x.classList.add('guia-foco'); setTimeout(() => x.classList.remove('guia-foco'), 2600);
  }
  /** Cambiaste de pestaña: prepara los consejos y, si hoy todavía no habló acá, saluda con el primero. */
  function ver(v, consejos) {
    armar();
    const misma = v === vista;
    vista = v; lista = (consejos || []).filter(Boolean); el.hidden = !lista.length;
    if (!misma) { i = 0; callar(); } else { i = Math.min(i, Math.max(0, lista.length - 1)); if (!q('guia-g').hidden) return; }
    if (!lista.length) return;
    const nueva = (mem.vistos || {})[v] !== hoy();
    q('guia-b').classList.toggle('nuevo', nueva && !!mem.callado);
    if (!nueva || mem.callado) return;
    mem.vistos = Object.assign({}, mem.vistos, { [v]: hoy() }); recordar();
    clearTimeout(reloj); reloj = setTimeout(() => { hablar(); reloj = setTimeout(callar, 14000); }, 900);
  }
  const deTab = t => t === 'prospeccion' ? (adentro ? ver(adentro.vista, adentro.consejos) : ver('pin', CONSEJOS.pin())) : ver(t, (CONSEJOS[t] || (() => []))());

  // Prospección avisa qué se está viendo adentro
  document.addEventListener('guia', e => {
    adentro = e.detail && e.detail.vista ? e.detail : null;
    const t = document.querySelector('.admin-tabs .tab.active');
    if (!t || t.dataset.tab === 'prospeccion') deTab('prospeccion');
  });
  document.addEventListener('DOMContentLoaded', () => {
    const panel = document.getElementById('admin-view'); if (!panel) return;
    const activa = () => (document.querySelector('.admin-tabs .tab.active') || { dataset: {} }).dataset.tab;
    document.querySelectorAll('.admin-tabs .tab').forEach(t => t.addEventListener('click', () => setTimeout(() => deTab(t.dataset.tab), 0)));
    const revisar = () => { if (panel.style.display !== 'none') setTimeout(() => deTab(activa()), 1200); else if (el) el.hidden = true; };  // espera a que carguen los productos
    new MutationObserver(revisar).observe(panel, { attributes: true, attributeFilter: ['style'] });
    revisar();
  });
})();
