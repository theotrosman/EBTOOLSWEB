/* ===== EL AYUDANTE =====
   El bot, abajo a la derecha en todas las pestañas. Da un consejo cuando entrás a un lugar nuevo y contesta lo que le preguntes:
   sabe cómo funciona el panel y qué tenés en pantalla. Contesta el servidor (/api/prospector, acción "preguntar"), que solo atiende a quien
   entró al panel. Los consejos de adentro de Prospección no están acá: los manda la herramienta, que se descarga recién con el PIN. */
(function () {
  'use strict';
  const NOMBRE = 'EBoti', API = '/api/prospector?a=preguntar';
  const uno = (n, s, p) => `${n.toLocaleString('es-AR')} ${n === 1 ? s : p}`;
  // los productos que ya cargó el panel (panel.js), para dar consejos con números de verdad
  const prods = () => { try { return state.products || []; } catch (_) { return []; } };
  const cuantos = f => prods().filter(f).length;

  const CONSEJOS = {
    productos: () => {
      const cat = cuantos(p => p.active && !(p.cats || []).length && !p.cat), foto = cuantos(p => p.active && !p.img), txt = cuantos(p => p.active && !p.descr && !p.short), no = cuantos(p => p.availability === 'out_of_stock');
      return [
        cat && { t: `Hay ${uno(cat, 'producto sin categoría', 'productos sin categoría')}. Sin categoría no se encuentra al filtrar. Tocá el botón naranja Sin categoría para verlos.`, ver: '.pill.ojo' },
        foto && { t: `Hay ${uno(foto, 'producto sin foto', 'productos sin foto')}. Sin foto es difícil que alguien pregunte.`, ver: '#product-search' },
        txt && { t: `Hay ${uno(txt, 'producto sin descripción', 'productos sin descripción')}. Con dos líneas que digan para qué sirve ya alcanza.`, ver: '#product-search' },
        { t: '¿Cargás algo nuevo? Empezá por + Nuevo producto. Lo único obligatorio es el nombre y una categoría.', ver: '#new-product-btn' },
        { t: 'Antes de borrar un producto, probá ocultarlo: lo editás, apagás "Visible en el sitio" y no lo perdés.', ver: '#products-table .p-pie .icon-btn' },
        no && { t: `Tenés ${uno(no, 'producto marcado', 'productos marcados')} sin stock. Cuando vuelva a entrar, acordate de cambiarlo.`, ver: '#product-search' },
      ];
    },
    categorias: () => [{ t: 'Las categorías son los grupos grandes del catálogo. Con pocas y claras, la gente encuentra más fácil.', ver: '#cats-table' }],
    subcategorias: () => [{ t: 'Las subcategorías van adentro de una categoría. Por ejemplo: Gastronomía, y adentro Embutidoras.', ver: '#subcats-table' }],
    compra: () => [
      { t: 'Buscá el producto, tocalo y escribí el precio. Con Enter volvés al buscador para sumar el siguiente.', ver: '#cp-buscar' },
      { t: 'Para cobrar un envío o algo que no está en el catálogo, usá Agregar otra cosa.', ver: '#cp-otro' },
    ],
    destacados: () => [
      { t: 'Estos son los productos que rotan arriba de todo en la página de inicio. Poné los que más querés vender.', ver: '#featured-table' },
      { t: 'Cuando termines, tocá Guardar cambios. Si no, no se guarda.', ver: '#save-featured-btn' },
    ],
    catalogo: () => [{ t: 'Acá elegís lo primero que se ve al abrir el catálogo. Al terminar, tocá Guardar cambios.', ver: '#save-catalog-btn' }],
    orden: () => [{ t: 'Tocá el número de un producto y escribí en qué lugar lo querés. También podés arrastrarlo o usar las flechas. Al terminar, tocá Guardar cambios.', ver: '#order-table' }],
    estadisticas: () => [
      { t: 'Si mirás una sola cosa, que sea qué productos consultan por WhatsApp. Esos van bien en Destacados.', ver: '#stats-wa-products' },
      { t: 'En Productos, adentro de Estadísticas, podés ver qué buscó la gente y no encontró. Puede ser algo para cargar.', ver: '[data-parte=productos]' },
    ],
    mail: () => [{ t: 'Estas son las empresas que entraron a la web desde un mail. Si alguna entró varias veces, es buen momento para llamarla.', ver: '#mail-leads' }],
    banner: () => [{ t: 'El banner es la tira de arriba de todo en la web. Para sacarlo no hace falta borrar el texto: apagalo y guardá.', ver: '#banner-active' }],
    pin: () => [{ t: 'Ingresá el PIN para entrar. Tenés 3 intentos cada 4 horas.' }],
  };
  const PREGUNTAS = {
    compra: ['¿Cómo armo un detalle?', '¿Sirve como factura?'],
    productos: ['¿Cómo cargo un producto?', '¿Cómo lo saco sin borrarlo?'], categorias: ['¿Qué diferencia hay con las subcategorías?'], subcategorias: ['¿Para qué sirven?'], destacados: ['¿Dónde se ven estos productos?'],
    catalogo: ['¿En qué se diferencia de Destacados?'], orden: ['¿Cómo cambio el orden?'], estadisticas: ['¿Qué tendría que mirar primero?', 'Explicame estos números'], mail: ['¿A quién conviene llamar?'], banner: ['¿Cómo lo apago?'],
    'pr-inicio': ['¿Qué hago hoy?', '¿Cómo viene la campaña?'], 'pr-agenda': ['¿A quién le escribo primero?', '¿Cómo hago una carpeta?'], 'pr-whatsapp': ['¿Cómo los mando?', '¿Por qué no salen solos?'], 'pr-mails': ['¿Se mandan solos?'],
    'pr-buscar': ['¿Tengo que buscar yo?'], 'pr-registro': ['Explicame estos números'], 'pr-estadisticas': ['¿Quién se interesó?'], 'pr-ajustes': ['¿Qué conviene tocar acá?'],
  };

  const CARA = `<svg viewBox="66 8 128 104" aria-hidden="true" focusable="false"><path d="M130 38 V24" stroke="#2b2f36" stroke-width="5" stroke-linecap="round"/><circle cx="130" cy="19" r="7" fill="#F47B20"/>
    <rect x="72" y="58" width="12" height="26" rx="6" fill="#2b2f36"/><rect x="176" y="58" width="12" height="26" rx="6" fill="#2b2f36"/><rect x="80" y="36" width="100" height="68" rx="22" fill="#F47B20"/><rect x="90" y="47" width="80" height="46" rx="14" fill="#16181c"/>
    <g class="g-ojos" fill="#fff"><rect x="107" y="58" width="11" height="17" rx="5.5"/><rect x="142" y="58" width="11" height="17" rx="5.5"/></g><path d="M122 82 q8 6 16 0" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round"/></svg>`;
  const CSS = `body.con-guia{padding-bottom:88px}body.con-guia:has(.admin-shell){padding-bottom:0}body.con-guia .admin-main{padding-bottom:112px}#guia{position:fixed;right:20px;bottom:20px;z-index:1150;font-family:Inter,system-ui,sans-serif;color:#16181c}#guia[hidden],#guia [hidden]{display:none!important}
#guia-b{display:block;width:60px;height:60px;margin-left:auto;padding:7px;border:2px solid #16181c;border-radius:19px;background:#fff;cursor:pointer;transition:transform .15s ease-out}#guia-b:hover{transform:translateY(-3px)}#guia-b svg{display:block;width:100%;height:100%}
#guia-t{position:absolute;right:0;bottom:72px;width:250px;padding:12px 38px 12px 16px;border:0;border-radius:14px 14px 4px 14px;background:#16181c;color:#fff;font:inherit;font-size:.88rem;line-height:1.45;text-align:left;cursor:pointer;animation:guia-sale .2s ease-out;transform-origin:100% 100%}
#guia-tx{position:absolute;right:4px;bottom:0;width:34px;height:34px;border:0;background:none;color:#fff;font-size:1rem;cursor:pointer}
#guia-c{position:absolute;right:0;bottom:72px;display:flex;flex-direction:column;width:360px;max-width:calc(100vw - 24px);max-height:min(560px,calc(100vh - 120px));border-radius:18px;background:#fff;box-shadow:0 0 0 1px rgba(0,0,0,.08),0 18px 48px rgba(0,0,0,.22);overflow:hidden;animation:guia-sale .2s ease-out;transform-origin:100% 100%}
#guia-c header{display:flex;align-items:center;gap:10px;padding:10px 8px 10px 16px;border-bottom:1px solid #ebebeb}#guia-c header b{flex:1;font-size:1rem}#guia-c header button{width:40px;height:40px;border:0;border-radius:9px;background:none;font-size:1.05rem;cursor:pointer}#guia-c header button:hover{background:#f0f0f0}
#guia-l{flex:1;min-height:120px;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px;overscroll-behavior:contain}
.g-m{max-width:88%;padding:10px 14px;border-radius:14px 14px 14px 4px;background:#f1f1f1;font-size:.92rem;line-height:1.5;white-space:pre-line;overflow-wrap:anywhere}.g-m.yo{align-self:flex-end;border-radius:14px 14px 4px 14px;background:#16181c;color:#fff}
.g-a{display:flex;flex-wrap:wrap;gap:6px;margin-top:-2px}.g-a button{min-height:36px;padding:0 12px;border:1px solid #cfcfcf;border-radius:9px;background:#fff;color:#16181c;font:inherit;font-size:.84rem;font-weight:600;cursor:pointer;text-align:left}.g-a button:hover{border-color:#16181c}.g-a button.si{border-color:#F47B20;background:#F47B20;color:#1a0d02}
.g-p span{display:inline-block;width:7px;height:7px;margin-right:4px;border-radius:50%;background:#8b8b8b;animation:guia-p 1s infinite}.g-p span:nth-child(2){animation-delay:.15s}.g-p span:nth-child(3){animation-delay:.3s}
#guia-f{display:flex;gap:8px;padding:12px;border-top:1px solid #ebebeb}#guia-f input{flex:1;min-width:0;height:44px;padding:0 14px;border:1px solid #cfcfcf;border-radius:11px;background:#fff;color:#16181c;font:inherit;font-size:.95rem}#guia-f input::placeholder{color:#6b6b6b}#guia-f button{height:44px;padding:0 16px;border:0;border-radius:11px;background:#16181c;color:#fff;font:inherit;font-size:.9rem;font-weight:700;cursor:pointer}#guia-f button:disabled{background:#9a9a9a}
#guia button:focus-visible,#guia input:focus-visible{outline:3px solid #f7b27c;outline-offset:1px}
.guia-foco{outline:4px solid #F47B20!important;outline-offset:5px!important;border-radius:8px;animation:guia-late .7s ease-in-out 3}
@keyframes guia-late{50%{outline-color:#ffd2ad}}@keyframes guia-sale{from{opacity:0;transform:scale(.95)}}@keyframes guia-p{50%{opacity:.3}}@keyframes guia-pest{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.1)}}
#guia .g-ojos{transform-origin:130px 67px;animation:guia-pest 5s infinite}
@media(max-width:900px){body:has(.pr-modal-bg) #guia,body:has(#modal[style*=flex]) #guia{display:none}}@media(max-width:560px){#guia{right:12px;bottom:12px}#guia-b{width:54px;height:54px;border-radius:17px}#guia-c{max-height:calc(100dvh - 96px)}}
@media(max-width:1000px){body.guia-arriba.con-guia{padding-bottom:0}.guia-arriba #guia{top:calc(9px + env(safe-area-inset-top));right:14px;bottom:auto;z-index:30}.guia-arriba #guia-b{width:42px;height:42px;padding:4px;border-width:1.5px;border-radius:14px;position:relative}.guia-arriba #guia-b:hover{transform:none}
.guia-arriba #guia-b.nuevo::after{content:"";position:absolute;top:-4px;right:-4px;width:12px;height:12px;border:2px solid #f5f5f5;border-radius:50%;background:#F47B20}.guia-arriba #guia-t,.guia-arriba #guia-tx{display:none!important}.guia-arriba #guia:has(#guia-c:not([hidden])){z-index:1300}
.guia-arriba #guia-c{position:fixed;left:0;right:0;bottom:var(--teclado,0px);width:auto;max-width:none;height:min(72dvh,560px);max-height:calc(100dvh - var(--teclado,0px) - 40px);padding-bottom:env(safe-area-inset-bottom);border-radius:20px 20px 0 0;box-shadow:0 0 0 100vmax rgba(22,24,28,.45);animation:guia-sube .24s cubic-bezier(.23,1,.32,1)}.guia-arriba #guia-i{font-size:16px}.guia-arriba .g-a button{min-height:42px}}
@keyframes guia-sube{from{transform:translateY(40%);opacity:.4}}
@media(prefers-reduced-motion:reduce){#guia *,.guia-foco{animation:none!important;transition:none!important}}`;

  let mem = {};
  try { mem = JSON.parse(localStorage.getItem('guia') || '{}') || {}; } catch (_) { /* sin memoria */ }
  const recordar = () => { try { localStorage.setItem('guia', JSON.stringify(mem)); } catch (_) { /* modo privado */ } };
  const hoy = () => new Date().toDateString(), q = id => document.getElementById(id);
  let el, vista = '', lista = [], reloj = null, adentro = null, charla = [], ocupado = false, saludo = '';

  function armar() {
    if (el) return;
    document.head.appendChild(Object.assign(document.createElement('style'), { textContent: CSS }));
    el = Object.assign(document.createElement('div'), { id: 'guia', hidden: true });
    el.innerHTML = `<button id="guia-t" hidden></button><button id="guia-tx" aria-label="Cerrar el consejo" hidden>✕</button>
      <section id="guia-c" role="dialog" aria-label="Preguntale a ${NOMBRE}" hidden><header><b>${NOMBRE}</b><button id="guia-x" aria-label="Cerrar">✕</button></header><div id="guia-l" aria-live="polite"></div>
        <form id="guia-f"><input id="guia-i" maxlength="400" autocomplete="off" aria-label="Tu pregunta" placeholder="Preguntame lo que quieras"><button>Enviar</button></form></section>
      <button id="guia-b" aria-label="Preguntarle a ${NOMBRE}" aria-expanded="false">${CARA}</button>`;
    document.body.appendChild(el); document.body.classList.add('con-guia');  // para que nunca tape el último botón
    if (q('barra')) {  // en el panel, en el celular va arriba a la derecha: abajo está la barra
      document.body.classList.add('guia-arriba');
      const vv = window.visualViewport, teclado = () => el.style.setProperty('--teclado', Math.max(0, innerHeight - vv.height - vv.offsetTop) + 'px');
      if (vv) { vv.addEventListener('resize', teclado); vv.addEventListener('scroll', teclado); }
      document.addEventListener('pointerdown', e => { if (!q('guia-c').hidden && !el.contains(e.target) && innerWidth <= 1000) cerrar(); });
    }
    q('guia-b').addEventListener('click', () => q('guia-c').hidden ? abrir() : cerrar());
    q('guia-t').addEventListener('click', abrir); q('guia-tx').addEventListener('click', () => { callar(); mem.callado = (mem.callado || 0) + 1; recordar(); });
    q('guia-x').addEventListener('click', cerrar);
    q('guia-f').addEventListener('submit', e => { e.preventDefault(); preguntar(q('guia-i').value); });
    q('guia-c').addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); cerrar(); q('guia-b').focus(); } });
  }
  const donde = c => { try { return c && c.ver ? [...document.querySelectorAll(c.ver)].find(x => x.offsetParent) : null; } catch (_) { return null; } };
  function burbuja(t, yo) { const d = document.createElement('div'); d.className = 'g-m' + (yo ? ' yo' : ''); d.textContent = t; q('guia-l').appendChild(d); bajar(); return d; }
  function botones(xs) {
    if (!xs.length) return;
    const d = document.createElement('div'); d.className = 'g-a';
    xs.forEach(([t, f, si]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = t; if (si) b.className = 'si'; b.addEventListener('click', f); d.appendChild(b); });
    q('guia-l').appendChild(d); bajar();
  }
  const bajar = () => { const l = q('guia-l'); l.scrollTop = l.scrollHeight; };

  /** Lo primero que se lee al abrir: el consejo de esta pantalla y dos preguntas para tocar. */
  function saludar() {
    saludo = vista;
    const c = lista[0];
    burbuja(c ? c.t : '¿En qué te ayudo?');
    botones([donde(c) && [c.boton || 'Mostrame', () => mostrar(c), 1], ...(PREGUNTAS[vista] || ['¿Qué puedo hacer acá?']).map(p => [p, () => preguntar(p)])].filter(Boolean));
  }
  function abrir() {
    callar(); q('guia-b').classList.remove('nuevo'); q('guia-c').hidden = false; q('guia-b').setAttribute('aria-expanded', 'true');
    if (saludo !== vista) saludar();
    if (matchMedia('(pointer:fine)').matches) q('guia-i').focus();
  }
  function cerrar() { q('guia-c').hidden = true; q('guia-b').setAttribute('aria-expanded', 'false'); }
  function callar() { clearTimeout(reloj); if (el) { q('guia-t').hidden = q('guia-tx').hidden = true; } }
  function resaltar(x) {
    const suave = matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth';
    x.scrollIntoView({ behavior: suave, block: 'center' }); x.classList.add('guia-foco'); setTimeout(() => x.classList.remove('guia-foco'), 2600);
  }
  function mostrar(c) { const x = donde(c); if (!x) return; if (innerWidth < 700) cerrar(); c.tocar ? x.click() : resaltar(x); }

  // ---------- preguntas ----------
  const esperar = ms => new Promise(r => setTimeout(r, ms));
  async function llevar(l) {
    const ed = document.getElementById('modal');
    if ((ed && ed.style.display === 'flex') || document.querySelector('.pr-modal-bg')) return void burbuja('Primero cerrá la ventana que tenés abierta. Si cambiaste algo, guardalo antes.');
    const tab = document.querySelector(`.admin-tabs .tab[data-tab="${l}"]`);
    if (tab) { tab.click(); if (innerWidth < 700) cerrar(); return; }
    const pro = document.querySelector('.admin-tabs .tab[data-tab=prospeccion]');
    if (pro && !pro.classList.contains('active')) { pro.click(); await esperar(700); }
    const [v, e] = l === 'pr_estadisticas' ? ['estadisticas'] : l.startsWith('agenda_') ? ['agenda', { agenda_nuevas: 'nueva', agenda_escritas: 'escrita', agenda_respondieron: 'respondio', agenda_clientes: 'cliente' }[l]] : [l];
    const b = document.querySelector(`#pr-nav [data-v="${v}"]`); if (!b) return;
    b.click(); if (innerWidth < 700) cerrar();
    for (let k = 0; e && k < 20; k++) { await esperar(200); const x = document.querySelector(`#ag-rail [data-etapa="${e}"]`); if (x) return x.click(); }
  }
  /** El texto de lo que la persona tiene adelante: la ventana abierta, si hay una, y la pestaña. */
  function pantalla() {
    const ver = s => [...document.querySelectorAll(s)].filter(x => x.offsetParent || getComputedStyle(x).position === 'fixed').map(x => x.innerText).join('\n');
    let t = (ver('.pr-modal-body') + '\n' + ver('#modal .modal-box') + '\n' + (document.querySelector('.admin-tabs') ? ver('.tab-panel.active') : ver('#pr-view')));
    document.querySelectorAll('.tab-panel.active [data-privado]').forEach(x => { if (x.innerText) t = t.replace(x.innerText, ''); }); // datos de clientes: no van a la IA
    return t.split(/[\n\t]+/).map(x => x.trim()).filter(Boolean).join(' · ').slice(0, 5000);
  }
  async function llaves() {
    const h = { 'Content-Type': 'application/json', 'X-Device': localStorage.getItem('pr_device') || '' };
    if (Number(localStorage.getItem('pr_token_exp') || 0) > Date.now()) h.Authorization = 'Bearer ' + localStorage.getItem('pr_token');
    try { h['X-Panel'] = (await sb.auth.getSession()).data.session.access_token; } catch (_) { /* no es el panel, o no hay sesión */ }
    return h;
  }
  async function preguntar(t) {
    t = String(t || '').trim(); if (!t || ocupado) return;
    ocupado = true; q('guia-i').value = ''; q('guia-f').querySelector('button').disabled = true;
    q('guia-l').querySelectorAll('.g-a').forEach(x => x.remove());
    burbuja(t, true);
    const p = burbuja(''); p.classList.add('g-p'); p.innerHTML = '<span></span><span></span><span></span>'; p.setAttribute('aria-label', 'Pensando');
    let r;
    try {
      const res = await fetch(API, { method: 'POST', headers: await llaves(), body: JSON.stringify({ pregunta: t, vista: (document.querySelector('.admin-tabs .tab.active') || {}).textContent + ' / ' + vista, pantalla: pantalla(), charla: charla.slice(-6) }) });
      r = await res.json(); if (!res.ok) r = { respuesta: res.status === 401 ? 'Tu sesión venció. Volvé a entrar y preguntame de nuevo.' : r.error || 'No pude contestar. Probá de nuevo.' };
    } catch (_) { r = { respuesta: 'No me pude conectar. Fijate si hay internet y probá de nuevo.' }; }
    p.remove(); burbuja(r.respuesta);
    charla.push({ yo: 1, t }, { t: r.respuesta }); charla = charla.slice(-8);
    botones([r.lugar && r.lugar !== vista && 'pr-' + r.lugar !== vista && r.lugar !== vista.replace('pr-', 'pr_') && ['Llevame ahí', () => llevar(r.lugar), 1], ...(r.tarjetas || []).map(x => [x.name, () => { if (innerWidth < 700) cerrar(); document.dispatchEvent(new CustomEvent('guia-abrir', { detail: x.id })); }])].filter(Boolean));
    ocupado = false; q('guia-f').querySelector('button').disabled = false;
    if (matchMedia('(pointer:fine)').matches && !q('guia-c').hidden) q('guia-i').focus();
  }

  /** Cambiaste de pantalla: prepara el consejo y, la primera vez del día que entrás ahí, lo muestra chiquito un momento. */
  function ver(v, consejos) {
    armar(); el.hidden = false;
    const misma = v === vista;
    vista = v; lista = (consejos || []).filter(Boolean);
    if (misma) return;
    callar();
    if (!q('guia-c').hidden) return;  // está charlando: no se lo interrumpe
    q('guia-b').classList.toggle('nuevo', !!lista.length && (mem.vistos || {})[v] !== hoy());  // en el celular el consejo no salta: avisa con un puntito
    if (!lista.length || (mem.vistos || {})[v] === hoy() || mem.callado >= 2) return;  // si cerró dos consejos, no aparecen más solos
    mem.vistos = Object.assign({}, mem.vistos, { [v]: hoy() }); recordar();
    reloj = setTimeout(() => { q('guia-t').textContent = lista[0].t; q('guia-t').hidden = q('guia-tx').hidden = false; q('guia-tx').style.bottom = `${72 + q('guia-t').offsetHeight - 36}px`; reloj = setTimeout(callar, 9000); }, 1200);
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
    const revisar = () => { if (panel.style.display !== 'none') setTimeout(() => deTab(activa()), 1200); else if (el) { el.hidden = true; charla = []; q('guia-l').textContent = ''; saludo = ''; } };  // al salir no queda nada de la charla
    new MutationObserver(revisar).observe(panel, { attributes: true, attributeFilter: ['style'] });
    revisar();
  });
})();
