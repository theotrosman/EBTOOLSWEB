/* ===== EBTOOLS — BACKOFFICE LOGIC ===== */
const CFG = window.EBTOOLS_CONFIG || {};
const CONFIGURED = CFG.SUPABASE_URL && !CFG.SUPABASE_URL.includes('__SUPABASE_URL__') &&
  CFG.SUPABASE_ANON_KEY && !CFG.SUPABASE_ANON_KEY.includes('__SUPABASE_ANON_KEY__');

let sb = null;
const state = { cats: [], subcats: [], products: [], psearch: '', psort: 'recent', pcat: '', pfiltro: '', catsearch: '', scsearch: '', sccat: '', orderCtx: 'general', ordersearch: '' };

// Devuelve "hace 3 min", "ayer", "12 abr", etc. para mostrar al lado de cada fila.
function relativeTime(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (isNaN(d)) return '';
  const diffMs = Date.now() - d.getTime();
  const min = Math.floor(diffMs / 60000);
  if (min < 1)  return 'recién';
  if (min < 60) return `hace ${min} min`;
  const h = Math.floor(min / 60);
  if (h < 24)   return `hace ${h} h`;
  const days = Math.floor(h / 24);
  if (days === 1) return 'ayer';
  if (days < 7)   return `hace ${days} días`;
  // Más de una semana → fecha corta (ej. "12 abr" o "12 abr 2025" si es otro año).
  const months = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
  const sameYear = d.getFullYear() === new Date().getFullYear();
  return sameYear
    ? `${d.getDate()} ${months[d.getMonth()]}`
    : `${d.getDate()} ${months[d.getMonth()]} ${d.getFullYear()}`;
}

function fullTimestamp(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (isNaN(d)) return '';
  return d.toLocaleString('es-AR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  });
}
const _ordenAntes = new Map();  // id → cómo estaba el orden antes de tocarlo (sort / cat_order / subcat_order)

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[c]));

// Un dato adentro de un onclick="…": primero como texto de JavaScript y después como atributo.
const enJs = v => esc(JSON.stringify(v));

// Genera una "clave" interna a partir del nombre (el empleado nunca la ve).
const slugify = s => String(s ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
// Íconos listos para elegir al crear una categoría (el empleado solo toca uno).
const PRESET_ICONS = [
  { name: 'Caja / cajón',        svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/></svg>' },
  { name: 'Herramienta / llave', svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a4 4 0 0 0-5.4 5.4l-6 6a2 2 0 1 0 3 3l6-6a4 4 0 0 0 5.4-5.4l-2.7 2.7-2.3-.6-.6-2.3 2.6-2.8z"/></svg>' },
  { name: 'Engranaje',           svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>' },
  { name: 'Aire / neumática',    svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>' },
  { name: 'Pintura / gota',      svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/></svg>' },
  { name: 'Camión / envíos',     svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="1" y="3" width="15" height="13" rx="1"/><polygon points="16 8 20 8 23 11 23 16 16 16 16 8"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/></svg>' },
  { name: 'Filtro / embudo',     svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg>' },
  { name: 'Paquete / repuestos', svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="16.5" y1="9.4" x2="7.5" y2="4.21"/><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>' },
  { name: 'Medalla / oficial',   svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="7"/><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"/></svg>' },
  { name: 'Capas / construcción',svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>' },
  { name: 'Disco / amoladora',   svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="3"/></svg>' },
  { name: 'Escudo / garantía',   svg: '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>' },
];
// Ícono por defecto si por algún motivo no se eligió ninguno.
const DEFAULT_CAT_ICON = PRESET_ICONS[0].svg;

// Un producto puede tener varias categorías/subcategorías. Soporta el
// formato nuevo (arrays cats/subcats) y el viejo (cat/subcat único).
const pcats = p => Array.isArray(p.cats) && p.cats.length ? p.cats : (p.cat ? [p.cat] : []);
const psubs = p => Array.isArray(p.subcats) && p.subcats.length ? p.subcats : (p.subcat ? [p.subcat] : []);

// Bucket de Supabase Storage donde se suben las imágenes de productos.
const IMG_BUCKET = 'product-images';

function toast(msg, isErr = false) {
  const t = $('toast');
  t.textContent = msg;
  t.className = 'toast show' + (isErr ? ' err' : '');
  setTimeout(() => { t.className = 'toast'; }, 2600);
}

/* ---------- AUTH ---------- */
async function initAuth() {
  if (!CONFIGURED) {
    $('login-error').textContent = 'Supabase no está configurado todavía (js/config.js).';
    $('login-btn').disabled = true;
    return;
  }
  sb = window.supabase.createClient(CFG.SUPABASE_URL, CFG.SUPABASE_ANON_KEY);
  sb.auth.onAuthStateChange(ev => { if (ev === 'SIGNED_OUT' && yo) location.reload(); });  // salió, lo desactivaron o le cambiaron el PIN
  await retomar();
}

/* La sesión no vence: queda en el dispositivo y se renueva sola hasta que la persona toca Salir. Sin internet tampoco se pierde. */
async function retomar() {
  const guardada = Object.keys(localStorage).some(k => /^sb-.+-auth-token$/.test(k));
  $('login-form')?.classList.toggle('esperando', guardada);  // para que no parpadee el formulario mientras se fija
  const { data, error } = await sb.auth.getSession();
  if (data.session) return entrar();
  if (guardada && error?.name === 'AuthRetryableFetchError') return sinInternet();
  $('login-form')?.classList.remove('esperando');
}
const avisoEntrada = t => { const e = $('login-error'); if (e) e.textContent = t; };  // la entrada puede no estar más en pantalla
function sinInternet() {
  $('login-form')?.classList.add('esperando');
  avisoEntrada('No se pudo conectar. Tu sesión sigue abierta: apenas vuelva internet, entra sola.');
  setTimeout(retomar, 4000);
}

const usuarioPlano = s => String(s).normalize('NFD').replace(/[\u0300-\u036f\s]/g, '').toLowerCase();
/** La llave de repuesto (un mail anotado en `admins` desde Supabase) entra con contraseña. Las personas, con PIN. */
const esRepuesto = u => u.includes('@');
/* Los casilleros son un dibujo encima del campo de verdad, que sigue ahí para el teclado de la computadora y el lector de pantalla.
   El número va en data-n y no como texto: así no lo lee el bot cuando mira la pantalla. */
function pintarCasas(input, seVe = () => true) {
  const v = input.value;
  input.parentElement.querySelectorAll('.pin-casas i').forEach((x, k) => { x.dataset.n = v[k] ? (seVe(k) ? v[k] : '•') : ''; x.classList.toggle('toca', k === v.length); });
}
const soloNumeros = i => { const v = i.value.replace(/\D/g, '').slice(0, 6); if (i.value !== v) i.value = v; };
let _verPin = false, _recien = -1, _tapar = 0;
const entradaConPin = () => !!$('login-form')?.classList.contains('con-pin');
function pintarEntrada() {
  const pin = !esRepuesto($('login-user').value.trim()), i = $('login-pass');
  $('login-form').classList.toggle('con-pin', pin);
  $('login-pass-t').textContent = pin ? 'PIN de 6 números' : 'Contraseña';
  i.inputMode = pin ? 'none' : 'text';  // con el PIN está nuestro teclado: que no se abra también el del celular
  if (pin) { soloNumeros(i); $('login-cuenta').textContent = `${i.value.length} de 6`; pintarCasas(i, k => _verPin || k === _recien); }
}
/** Cambió el PIN: muestra un momento el último número, como los celulares, y con el sexto entra solo. */
function pinCambio(antes) {
  const i = $('login-pass');
  soloNumeros(i);
  $('login-error').textContent = '';
  _recien = i.value.length > antes ? i.value.length - 1 : -1;
  pintarEntrada();
  clearTimeout(_tapar); _tapar = setTimeout(() => { _recien = -1; if (entradaConPin()) pintarEntrada(); }, 700);
  if (i.value.length === 6 && antes < 6) $('login-form').requestSubmit();
}
function verClave(si) {
  _verPin = si; $('login-pass').type = si ? 'text' : 'password';
  document.querySelectorAll('#login-ver,[data-k=ver]').forEach(b => { b.textContent = si ? 'Ocultar' : 'Ver'; });
  pintarEntrada();
}
function initEntrada() {
  const i = $('login-pass'); let largo = 0;
  $('login-user').value = localStorage.getItem('us_usuario') || '';
  $('login-user').addEventListener('input', pintarEntrada);
  $('login-user').addEventListener('change', () => { if (entradaConPin() && i.value.length === 6) $('login-form').requestSubmit(); });  // puso primero el PIN
  i.addEventListener('input', () => { if (entradaConPin()) pinCambio(largo); largo = i.value.length; });
  $('login-ver').addEventListener('click', () => verClave(!_verPin));
  $('teclado').addEventListener('click', e => {
    const k = e.target.closest('[data-k]')?.dataset.k;
    if (!k || $('login-btn').disabled) return;
    if (k === 'ver') return verClave(!_verPin);
    const antes = i.value.length;
    if (k === 'borrar') i.value = i.value.slice(0, -1); else if (antes < 6) i.value += k;
    pinCambio(antes); largo = i.value.length;
  });
  pintarEntrada();
}
/** El PIN lo controla la API, que frena a quien prueba números (api/_lib/usuarios.py). Devuelve el motivo si no se pudo. */
async function conPin(usuario, pin) {
  let r, j;
  try {
    r = await fetch('/api/prospector?a=entrar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ usuario, pin }) });
    j = await r.json();
  } catch (_) { return r ? 'No se pudo entrar. Probá de nuevo en un minuto.' : 'No hay internet. Probá de nuevo.'; }
  if (!r.ok) return j.error || 'No se pudo entrar. Probá de nuevo en un minuto.';
  const { error } = await sb.auth.setSession({ access_token: j.access_token, refresh_token: j.refresh_token });
  return error ? 'No se pudo entrar. Probá de nuevo en un minuto.' : '';
}
async function conClave(email, password) {
  const { error } = await sb.auth.signInWithPassword({ email, password });
  return !error ? '' : error.name === 'AuthRetryableFetchError' ? 'No hay internet. Probá de nuevo.'
    : error.status === 429 ? 'Demasiados intentos. Esperá unos minutos y probá de nuevo.' : 'Usuario o contraseña incorrectos.';
}

async function doLogin(e) {
  e.preventDefault();
  const usuario = $('login-user').value.trim(), clave = $('login-pass').value, f = $('login-form'), pin = entradaConPin();
  const falta = !usuario ? 'Escribí tu usuario.' : pin && clave.length < 6 ? 'El PIN son 6 números.' : !clave ? 'Escribí tu contraseña.' : '';
  $('login-error').textContent = falta;
  if (falta) { if (!usuario) $('login-user').focus(); return; }
  if ($('login-btn').disabled) return;
  $('login-btn').disabled = true; f.classList.add('entrando');
  const mal = await (pin ? conPin(usuario, clave) : conClave(usuario, clave));
  $('login-btn').disabled = false; f.classList.remove('entrando');
  if (mal) {
    $('login-error').textContent = mal + (pin && /PIN incorrecto/.test(mal) ? ' Son 6 números, de a dos.' : '');
    if (pin) { $('login-pass').value = ''; pintarEntrada(); f.classList.remove('mal'); void f.offsetWidth; f.classList.add('mal'); navigator.vibrate?.(80); }
    return;
  }
  localStorage.setItem('us_usuario', usuario);
  navigator.storage?.persist?.();  // le pide al navegador que no borre la sesión para hacer lugar
  $('login-pass').value = ''; verClave(false);
  await entrar();
}

async function doLogout() {
  if (!await puedeSalir(CAMBIOS[tabActiva()])) return;
  await sb.auth.signOut({ scope: 'local' });  // solo en este dispositivo: el celular no se cierra por salir en la computadora
}

/* ---------- QUIÉN ENTRÓ Y QUÉ PUEDE ----------
   Acá se decide qué se muestra. Lo que de verdad frena son las reglas de la base (db/schema.sql). */
let yo = null;
const PERMISO_DE = { stock: ['escaneo', 'conteo'], etiquetas: ['escaneo', 'catalogo'], pedidos: 'pedidos', ventas: 'ventas', productos: 'catalogo', categorias: 'catalogo', subcategorias: 'catalogo', compra: 'compra', portada: 'web', orden: 'web', banner: 'web',
  estadisticas: 'estadisticas', mail: 'estadisticas', prospeccion: 'prospeccion' };  // la que no figura es solo para quien administra
const puede = tab => yo.admin || [].concat(PERMISO_DE[tab] || []).some(p => yo.permisos.includes(p));
async function entrar() {
  const { data, error } = await sb.rpc('panel_yo');
  if (error && !/^PGRST30/.test(error.code || '')) return sinInternet();
  else if (error || !data?.activo) {
    await sb.auth.signOut({ scope: 'local' });
    $('login-form')?.classList.remove('esperando');
    avisoEntrada(error || data?.vencida ? 'Tu sesión se cerró. Volvé a entrar.' : 'Tu usuario está desactivado. Hablá con quien administra el panel.');
    return;
  } else if (data.pausa) {
    if (yo) { yo = null; return location.reload(); }  // lo tenía abierto: que no quede en pantalla lo de antes
    $('login-form')?.classList.add('esperando');
    avisoEntrada('El panel está sin conexión. Por el momento no se puede acceder.');
    if (data.reanuda) traerRespaldo(data);
    return;
  } else yo = data;
  await showAdmin();
}

/** Si el panel se pone en pausa mientras alguien lo tiene abierto. La base ya no le deja hacer nada; esto es para que se entere. */
let _pausa = 0;
async function mirarPausa() { if (document.hidden || !yo) return; const { data } = await sb.rpc('en_pausa'); if (data === true && yo) entrar(); }
document.addEventListener('visibilitychange', mirarPausa);
/** Una pantalla que no está en los archivos públicos: la manda el servidor, solo a quien administra (api/_lib/ui). */
async function traerRespaldo(quien) {
  try {
    const { data } = await sb.auth.getSession();
    const r = await fetch('/api/prospector?a=respaldo_ui', { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-panel': data.session.access_token }, body: '{}' });
    if (!r.ok) return;
    const { js, css } = await r.json();
    document.head.append(Object.assign(document.createElement('style'), { textContent: css }), Object.assign(document.createElement('script'), { textContent: js }));
    window.Respaldo.abrir(quien);
  } catch (_) { /* sin internet: aparece la próxima vez */ }
}

async function showAdmin() {
  // lo que no puede usar se saca de la página; al salir se recarga, así que no hace falta volver a ponerlo
  document.querySelectorAll('.admin-tabs .tab').forEach(t => { if (!puede(t.dataset.tab)) t.remove(); });
  document.querySelectorAll('#barra [data-ir]').forEach(b => { if (!puede(b.dataset.ir) || yo.admin && b.dataset.ir === 'productos') b.remove(); });  // a quien administra le va Resúmenes en ese lugar
  document.querySelectorAll('.tab-g').forEach(g => { if (!g.querySelector('.tab')) g.remove(); });
  document.body.classList.toggle('no-admin', !yo.admin);
  $('login-view').style.display = 'none';
  $('admin-view').style.display = 'block';
  $('login-error').textContent = '';
  $('admin-user').textContent = yo.nombre;
  Usuarios.miCara();
  const primera = document.querySelector('.admin-tabs .tab');
  $('sin-permisos').hidden = !!primera;
  if (!primera) { $('tab-productos').classList.remove('active'); marcarBarra(''); return; }
  marcarBarra(tabActiva());
  Pedidos.vigilar();
  clearInterval(_pausa); _pausa = setInterval(mirarPausa, 45000);
  await loadAll();
  Control.vigilar();
  if (yo.admin) traerRespaldo(yo);
  if (yo.admin) Ventas.volver();  // si viene de dar el permiso en Mercado Libre
  const t = pestana(location.hash.slice(1)) || primera;  // al recargar, sigue donde estabas
  if (!t.classList.contains('active')) t.click();
}

/* ---------- DATA ---------- */
async function loadAll() {
  const [c, s, p] = await Promise.all([
    sb.from('categories').select('*').order('sort'),
    sb.from('subcategories').select('*').order('sort'),
    sb.from('products').select('*').order('sort'),
  ]);
  state.cats = c.data || [];
  state.subcats = s.data || [];
  state.products = p.data || [];
  _ordenAntes.clear();
  populateSubcatCatFilter();
  populateOrderContext();
  renderProducts();
  renderCats();
  renderSubcats();
  await cargarPortada();
  if ($('tab-orden').classList.contains('active')) renderOrder();
  // si ya estaban en una pantalla que muestra productos, se dibuja de nuevo ahora que están
  if ($('tab-stock').classList.contains('active')) Stock.abrir();
  if ($('tab-etiquetas').classList.contains('active')) Etiquetas.abrir();
}

const catLabel = k => state.cats.find(c => c.key === k)?.label || k;
const subLabel = k => state.subcats.find(s => s.key === k)?.label || (k || '—');

/* ---------- RENDER: PRODUCTS ---------- */
function sortProductsList(list, mode) {
  const sorted = [...list];
  switch (mode) {
    case 'name':
      return sorted.sort((a, b) => (a.name || '').localeCompare(b.name || '', 'es'));
    case 'sort':
      return sorted.sort((a, b) => (a.sort || 0) - (b.sort || 0) || a.id - b.id);
    case 'new':
      return sorted.sort((a, b) => new Date(b.created_at || 0) - new Date(a.created_at || 0));
    case 'recent':
    default:
      return sorted.sort((a, b) =>
        new Date(b.updated_at || b.created_at || 0) -
        new Date(a.updated_at || a.created_at || 0));
  }
}

const TACHO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M10 11v6M14 11v6"/></svg>';
const nProd = n => `${n} producto${n === 1 ? '' : 's'}`;
const coincide = (p, q) => !q || p.name.toLowerCase().includes(q) || pcats(p).map(catLabel).join(' ').toLowerCase().includes(q);
// Botones de arriba: muestran solo lo que hay. Los naranjas son cosas para completar en los que se ven en la web.
const FILTROS = [
  ['', 'Todos', () => true],
  ['ocultos', 'Ocultos', p => !p.active],
  ['stock', 'Sin stock', p => p.availability === 'out_of_stock'],
  ['foto', 'Sin foto', p => p.active && !p.img, 1],
  ['cat', 'Sin categoría', p => p.active && !pcats(p).length, 1],
  ['sub', 'Sin subcategoría', p => p.active && !psubs(p).length, 1],
  ['texto', 'Sin descripción', p => p.active && !p.descr && !p.short, 1],
];

function renderProducts() {
  const wrap = $('products-table'), q = state.psearch.trim().toLowerCase();
  const sel = $('product-cat');
  if (sel) sel.innerHTML = '<option value="">Todas las categorías</option>' + state.cats.map(c => `<option value="${esc(c.key)}"${c.key === state.pcat ? ' selected' : ''}>${esc(c.label)}</option>`).join('');
  const base = state.products.filter(p => (!state.pcat || pcats(p).includes(state.pcat)) && coincide(p, q));
  if (!FILTROS.some(f => f[0] === state.pfiltro && base.some(f[2]))) state.pfiltro = '';
  $('product-pills').innerHTML = FILTROS.map(([k, t, f, ojo]) => {
    const n = base.filter(f).length;
    return n || !k ? `<button type="button" class="pill${ojo ? ' ojo' : ''}${state.pfiltro === k ? ' on' : ''}" data-f="${k}">${t}<b>${n}</b></button>` : '';
  }).join('');
  // los ocultos van al final, se ordene como se ordene: primero lo que está en la web
  const list = sortProductsList(base.filter(FILTROS.find(f => f[0] === state.pfiltro)[2]), state.psort).sort((a, b) => !a.active - !b.active);
  if (!list.length) { wrap.innerHTML = '<div class="p-grid"><div class="empty">No encontré ningún producto con eso. Probá con otra palabra.</div></div>'; return; }
  const conFecha = state.psort === 'recent' || state.psort === 'new';
  porPartes(wrap, 'p-grid', [q, state.pcat, state.pfiltro, state.psort].join('|'), list, p => {
    const ts = state.psort === 'new' ? p.created_at : p.updated_at || p.created_at;
    const est = (p.active ? '' : '<span class="tag off">Oculto</span>') + (p.availability === 'out_of_stock' ? '<span class="tag stock">Sin stock</span>' : '')
      + (pcats(p).length ? '' : '<span class="tag warn">Sin categoría</span>');
    const donde = [...psubs(p).map(subLabel), ...(psubs(p).length ? [] : pcats(p).map(catLabel))].join(', ');
    return `<article class="p-card${p.active ? '' : ' apagado'}">
      <button type="button" class="p-foto${p.img ? '' : ' sin'}" onclick="editProduct(${p.id})" aria-label="Editar ${esc(p.name)}">${p.img ? `<img src="${esc(mini(p.img))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">` : 'Sin foto'}</button>
      <div class="p-est">${est}</div>
      <div class="p-txt"><div class="p-nom" title="${esc(p.name)}">${esc(p.name)}</div><div class="p-cat">${esc(donde)}</div>${conFecha && ts ? `<div class="p-cat" title="${esc(fullTimestamp(ts))}">${state.psort === 'new' ? 'Cargado' : 'Editado'} ${esc(relativeTime(ts))}</div>` : ''}</div>
      <div class="p-pie"><button class="icon-btn" onclick="editProduct(${p.id})">Editar</button><button class="icon-btn danger" onclick="delProduct(${p.id})" title="Borrar" aria-label="Borrar ${esc(p.name)}">${TACHO}</button></div>
    </article>`;
  });
}

/** Dibuja de a 40 y sigue sola al bajar: con 189 productos el celular se trababa. `clave` = lo que se está filtrando. */
function porPartes(wrap, clase, clave, lista, tarjeta) {
  wrap._mirando?.disconnect();
  let n = wrap._clave === clave ? Math.max(40, wrap._n || 0) : 40;
  const contar = () => { wrap._clave = clave; wrap._n = n; };
  wrap.innerHTML = `<div class="${clase}">${lista.slice(0, n).map(tarjeta).join('')}</div>`; contar();
  if (lista.length <= n) return;
  const grilla = wrap.firstElementChild, fin = wrap.appendChild(Object.assign(document.createElement('div'), { className: 'sigue' }));
  const ob = wrap._mirando = new IntersectionObserver(([x]) => {
    if (!x.isIntersecting) return;
    grilla.insertAdjacentHTML('beforeend', lista.slice(n, n += 40).map(tarjeta).join('')); contar();
    ob.disconnect();
    if (n < lista.length) ob.observe(fin); else fin.remove();
  }, { rootMargin: '1200px' });
  ob.observe(fin);
}
/** La misma foto en chico: nuestra copia, o si es nueva la achica el servidor de fotos, igual que en la web. */
function mini(url, ancho = 360) {
  const m = /^(https:\/\/[^/]+\.supabase\.co\/storage\/v1\/)object\/(public\/.+?)(\?.*)?$/.exec(url || '');
  return m && !/\.(gif|svg)$/i.test(m[2]) ? window.fotoPropia?.(url, ancho) || `${m[1]}render/image/${m[2]}?width=${ancho}&resize=contain&format=webp&quality=78` : url || '';
}

/* ---------- RENDER: CATEGORIES ---------- */
function renderCats() {
  const wrap = $('cats-table');
  const q = state.catsearch.trim().toLowerCase();
  let list = [...state.cats];
  if (q) {
    list = list.filter(c => {
      if (c.label.toLowerCase().includes(q)) return true;
      // También muestra la categoría si algún producto suyo coincide con la búsqueda
      return state.products.some(p => pcats(p).includes(c.key) && p.name.toLowerCase().includes(q));
    });
  }
  if (!list.length) { wrap.innerHTML = '<div class="c-grid"><div class="empty">No encontré ninguna categoría con eso.</div></div>'; return; }
  const visibles = state.cats.filter(c => state.products.some(p => p.active && pcats(p).includes(c.key))).map(c => c.key);
  wrap.innerHTML = '<div class="c-grid">' + list.map(c => {
    const suyos = state.products.filter(p => pcats(p).includes(c.key)), lugar = visibles.indexOf(c.key) + 1;
    return `<article class="c-card">
      <div class="c-top"><div class="row-icon">${Seguro.svg(c.icon)}</div><div><h3>${esc(c.label)}</h3><p>${nProd(suyos.length)}</p></div></div>
      <div class="c-fotos">${suyos.filter(p => p.img).slice(0, 4).map(p => `<img src="${esc(mini(p.img, 200))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">`).join('')}</div>
      <div class="c-pie"><span>${lugar ? `Sale en el lugar ${lugar}` : 'No se ve: no tiene productos visibles'}</span><button class="icon-btn" onclick="editCat(${enJs(c.key)})">Editar</button><button class="icon-btn danger" onclick="delCat(${enJs(c.key)})" title="Borrar" aria-label="Borrar ${esc(c.label)}">${TACHO}</button></div>
    </article>`;
  }).join('') + '</div>';
}

/* ---------- PORTADA: los cuatro cuadros de arriba de todo ----------
   Cada cuadro es una categoría y la foto de uno de sus productos. Se guarda en el producto elegido: featured = true y
   featured_sort = lugar (1 a 4) × 100 + qué categoría suya es (0, 1…). Lo leen js/main.js y scripts/prerender.py: si cambia acá, cambia allá. */
const kFoto = p => `<img src="${esc(mini(p.img))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">`;
let _portada = [], _portadaAntes = '', _cuadro = -1;  // lo que se está armando, lo guardado y el cuadro al que se le elige la foto
function cuadroDe(p) {
  const v = p.featured ? p.featured_sort || 0 : 0, n = Math.floor(v / 100), cs = pcats(p);
  return n >= 1 && n <= 4 && cs.length ? { n, cat: cs[v % 100] || cs[0] } : null;
}
const prodDe = id => state.products.find(p => p.id === id);
const deCategoria = cat => listaOrden({ type: 'cat', key: cat }).filter(p => p.active && p.img);

/** Lo que muestra hoy la web, para los cuadros que nunca se eligieron desde acá. */
async function portadaWeb() {
  try {
    const d = new DOMParser().parseFromString(await (await fetch('/index.html', { cache: 'no-cache' })).text(), 'text/html');
    return [...d.querySelectorAll('.hero-cat')].map(a => ({ cat: a.getAttribute('href').split('/').pop(), id: Number(a.dataset.p) }));
  } catch (_) { return []; }
}
async function cargarPortada() {
  const l = [null, null, null, null];
  state.products.forEach(p => { const c = cuadroDe(p); if (c && p.active && !l.some(x => x && x.cat === c.cat)) l[c.n - 1] = { cat: c.cat, id: p.id }; });
  if (l.includes(null)) {
    const porTamano = [...state.cats].sort((a, b) => deCategoria(b.key).length - deCategoria(a.key).length).map(c => ({ cat: c.key }));
    for (const x of [...await portadaWeb(), ...porTamano]) {
      const libre = l.indexOf(null), p = prodDe(x.id) || deCategoria(x.cat)[0];
      if (libre < 0) break;
      if (p && p.active && !l.some(y => y && (y.cat === x.cat || y.id === p.id))) l[libre] = { cat: x.cat, id: p.id };
    }
  }
  _portada = l.filter(Boolean); _portadaAntes = JSON.stringify(_portada); _cuadro = -1;
  renderPortada();
}
function renderPortada() {
  pintarGuardar();
  $('portada-cuadros').innerHTML = _portada.map((x, i) => {
    const p = prodDe(x.id), n = state.products.filter(q => q.active && pcats(q).includes(x.cat)).length;
    return `<article class="port-card${i === _cuadro ? ' on' : ''}">
      <div class="port-foto"><span class="k-n">${i + 1}</span>${p ? kFoto(p) : ''}</div>
      <div class="port-datos">
        <label class="field"><span>Categoría</span><select onchange="portadaCat(${i},this.value)" aria-label="Categoría del cuadro ${i + 1}">${state.cats.filter(c => c.key === x.cat || deCategoria(c.key).length).map(c => `<option value="${esc(c.key)}"${c.key === x.cat ? ' selected' : ''}>${esc(c.label)}</option>`).join('')}</select></label>
        <p title="${esc(p?.name)}">${esc(p?.name || 'Sin foto elegida')}<small>${nProd(n)} en la categoría</small></p>
        <div class="k-pie"><button class="icon-btn sumar" onclick="portadaElegir(${i})">Cambiar foto</button><button class="icon-btn" onclick="portadaMover(${i},-1)" aria-label="Mover antes"${i ? '' : ' disabled'}>←</button><button class="icon-btn" onclick="portadaMover(${i},1)" aria-label="Mover después"${i < _portada.length - 1 ? '' : ' disabled'}>→</button></div>
      </div></article>`;
  }).join('') || '<div class="p-grid"><div class="empty">Todavía no hay categorías con productos y fotos.</div></div>';
  renderPortadaFotos();
}
/** Abajo, los productos de la categoría del cuadro que se está cambiando. */
function renderPortadaFotos() {
  const x = _portada[_cuadro], wrap = $('portada-fotos');
  $('portada-elegir').hidden = !x;
  if (!x) { wrap.innerHTML = ''; return; }
  $('portada-titulo').innerHTML = `Elegí la foto para ${esc(catLabel(x.cat))} <small>cuadro ${_cuadro + 1}</small>`;
  const q = $('portada-search').value.trim().toLowerCase(), otros = new Set(_portada.filter(y => y !== x).map(y => y.id));
  const lista = deCategoria(x.cat).filter(p => !otros.has(p.id) && coincide(p, q));
  if (!lista.length) { wrap.innerHTML = '<div class="p-grid"><div class="empty">No encontré ningún producto con eso.</div></div>'; return; }
  porPartes(wrap, 'k-grid', x.cat + q, lista, p => `<article class="k-card${p.id === x.id ? ' on' : ''}">${kFoto(p)}<p title="${esc(p.name)}">${esc(p.name)}</p><div class="k-pie"><button class="icon-btn sumar" onclick="portadaFoto(${p.id})"${p.id === x.id ? ' disabled' : ''}>${p.id === x.id ? 'Es la de ahora' : 'Usar esta'}</button></div></article>`);
}
function portadaElegir(i) {
  _cuadro = i; $('portada-search').value = '';
  renderPortada(); $('portada-elegir').scrollIntoView({ behavior: 'smooth', block: 'start' });
}
function portadaFoto(id) {
  _portada[_cuadro].id = id; _cuadro = -1;
  renderPortada(); window.scrollTo({ top: 0, behavior: 'smooth' }); toast('Foto cambiada. Falta guardar.');
}
function portadaMover(i, d) {
  [_portada[i], _portada[i + d]] = [_portada[i + d], _portada[i]]; _cuadro = -1;
  renderPortada();
}
function portadaCat(i, cat) {
  const j = _portada.findIndex(x => x.cat === cat);
  if (j >= 0) [_portada[i], _portada[j]] = [_portada[j], _portada[i]];  // ya estaba en otro cuadro: cambian de lugar
  else { const usados = new Set(_portada.map(x => x.id)), p = deCategoria(cat).find(q => !usados.has(q.id)); if (p) _portada[i] = { cat, id: p.id }; }
  _cuadro = -1; renderPortada();
}
async function savePortada() {
  const va = new Map(_portada.map((x, i) => [x.id, (i + 1) * 100 + Math.max(0, pcats(prodDe(x.id)).indexOf(x.cat))]));
  // los que entran se marcan; los que estaban y salieron se limpian
  const res = await Promise.all(state.products.filter(p => (p.featured ? p.featured_sort || 0 : -1) !== (va.get(p.id) ?? -1)).map(async p => {
    const cambio = { featured: va.has(p.id), featured_sort: va.get(p.id) || 0 }, r = await sb.from('products').update(cambio).eq('id', p.id);
    if (!r.error) Object.assign(p, cambio);
    return r;
  }));
  const mal = res.find(r => r.error);
  if (mal) { toast('Error: ' + mal.error.message, true); return; }
  _portadaAntes = JSON.stringify(_portada);
  toast('Listo, ya se ve en la web'); renderPortada();
}

/* ---------- ORDEN POR CONTEXTO (general / categoría / subcategoría) ---------- */
// Llena el <select> de contexto: General + una opción por categoría y subcategoría.
function populateOrderContext() {
  const sel = $('order-context');
  if (!sel) return;
  const cur = state.orderCtx;
  const catOpts = state.cats.map(c =>
    `<option value="cat:${esc(c.key)}"${cur === 'cat:' + c.key ? ' selected' : ''}>${esc(c.label)}</option>`).join('');
  const subOpts = state.subcats.map(s =>
    `<option value="sub:${esc(s.key)}"${cur === 'sub:' + s.key ? ' selected' : ''}>${esc(subLabel(s.key))} · ${esc(catLabel(s.cat))}</option>`).join('');
  sel.innerHTML =
    `<option value="general"${cur === 'general' ? ' selected' : ''}>Todo el catálogo</option>` +
    (catOpts ? `<optgroup label="Por categoría">${catOpts}</optgroup>` : '') +
    (subOpts ? `<optgroup label="Por subcategoría">${subOpts}</optgroup>` : '');
}

// Devuelve { type, key } del contexto activo.
function orderCtxParts() {
  const ctx = state.orderCtx || 'general';
  if (ctx.startsWith('cat:')) return { type: 'cat', key: ctx.slice(4) };
  if (ctx.startsWith('sub:')) return { type: 'sub', key: ctx.slice(4) };
  return { type: 'general', key: '' };
}

// Lee/escribe el valor de orden del producto para el contexto activo.
function orderValOf(p, ctx) {
  if (ctx.type === 'cat') return (p.cat_order    && p.cat_order[ctx.key])    || 0;
  if (ctx.type === 'sub') return (p.subcat_order && p.subcat_order[ctx.key]) || 0;
  return p.sort || 0;
}
function setOrderVal(p, ctx, val) {
  if (!_ordenAntes.has(p.id)) _ordenAntes.set(p.id, { sort: p.sort, cat_order: p.cat_order, subcat_order: p.subcat_order });
  if (ctx.type === 'cat') {
    p.cat_order = { ...(p.cat_order || {}) };
    if (val) p.cat_order[ctx.key] = val; else delete p.cat_order[ctx.key];
  } else if (ctx.type === 'sub') {
    p.subcat_order = { ...(p.subcat_order || {}) };
    if (val) p.subcat_order[ctx.key] = val; else delete p.subcat_order[ctx.key];
  } else {
    p.sort = val;
  }
}

// Ícono "grip" (6 puntitos) que indica que la fila se puede arrastrar.
const ORDER_GRIP_SVG = '<svg viewBox="0 0 20 20" width="15" height="15" fill="currentColor"><circle cx="7.5" cy="5" r="1.5"/><circle cx="12.5" cy="5" r="1.5"/><circle cx="7.5" cy="10" r="1.5"/><circle cx="12.5" cy="10" r="1.5"/><circle cx="7.5" cy="15" r="1.5"/><circle cx="12.5" cy="15" r="1.5"/></svg>';

/** Todos los productos de lo que se está ordenando, en su orden actual. */
function listaOrden(ctx) {
  const list = state.products.filter(p => {
    if (ctx.type === 'cat') return pcats(p).includes(ctx.key);
    if (ctx.type === 'sub') return psubs(p).includes(ctx.key);
    return true;
  });

  // Orden actual: primero los que tienen lugar en este contexto; después, el orden de todo el catálogo.
  list.sort((a, b) => {
    const oa = orderValOf(a, ctx), ob = orderValOf(b, ctx);
    if (oa > 0 && ob > 0) return oa - ob;
    if (oa > 0) return -1;
    if (ob > 0) return 1;
    // sin lugar propio acá: como en todo el catálogo, igual que en la web
    return (a.sort || Infinity) - (b.sort || Infinity) || a.name.localeCompare(b.name, 'es');
  });
  return list;
}
function renderOrder() {
  const wrap = $('order-table');
  if (!wrap) return;
  const ctx = orderCtxParts();
  const q = (state.ordersearch || '').toLowerCase();
  const filtering = !!q;
  const list = listaOrden(ctx);

  // Posición 1..N de cada producto dentro del contexto completo (aunque se filtre).
  const posOf = new Map(list.map((p, i) => [p, i + 1]));

  const view = filtering
    ? list.filter(p => p.name.toLowerCase().includes(q) || pcats(p).map(catLabel).join(' ').toLowerCase().includes(q))
    : list;

  if (!view.length) { wrap.innerHTML = '<div class="p-grid"><div class="empty">No hay productos acá.</div></div>'; return; }

  wrap.innerHTML = (filtering ? '' : '<p class="order-tip">Tocá el número para elegir el lugar.</p>') + (filtering ? '<div class="order-note order-note--warn">Mientras buscás no se puede arrastrar. Tocá el número de un producto y escribí en qué lugar lo querés.</div>' : '') +
    `<div class="order-list${filtering ? ' is-filtered' : ''}">` +
    view.map(p => `<div class="order-row" data-id="${esc(String(p.id))}" draggable="${filtering ? 'false' : 'true'}">
      <span class="order-grip" aria-hidden="true">${ORDER_GRIP_SVG}</span>
      <button type="button" class="order-pos" onclick="pedirLugar(this)" title="Elegir el lugar">${posOf.get(p)}</button>
      <img class="order-thumb" src="${esc(mini(p.img, 160))}" alt="" loading="lazy" draggable="false" onerror="this.style.visibility='hidden'">
      <div class="row-main">
        <div class="row-title">${esc(p.name)}</div>
        <div class="row-meta">${esc([...pcats(p).map(catLabel), ...psubs(p).map(subLabel)].join(' · '))}</div>
      </div>
      <div class="order-mv"><button type="button" class="icon-btn" onclick="moverOrden(this,-1)" aria-label="Subir">↑</button><button type="button" class="icon-btn" onclick="moverOrden(this,1)" aria-label="Bajar">↓</button></div>
    </div>`).join('') +
    `</div>`;
}
/** Tocaste el número: se escribe ahí mismo el lugar nuevo. */
function pedirLugar(btn) {
  const id = btn.closest('.order-row').dataset.id, n = btn.textContent;
  const inp = Object.assign(document.createElement('input'), { type: 'number', className: 'order-pos', value: n, min: 1, inputMode: 'numeric' });
  inp.setAttribute('aria-label', 'Lugar nuevo');
  let listo = false;
  const fin = si => { if (listo) return; listo = true; const v = parseInt(inp.value, 10); si && v && String(v) !== n ? moverAlLugar(id, v) : inp.replaceWith(btn); };
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); fin(true); } if (e.key === 'Escape') fin(false); });
  inp.addEventListener('blur', () => fin(true));
  btn.replaceWith(inp); inp.focus(); inp.select();
}
function moverAlLugar(id, lugar) {
  const ctx = orderCtxParts(), l = listaOrden(ctx), i = l.findIndex(p => String(p.id) === id);
  if (i < 0) return;
  const [p] = l.splice(i, 1), j = Math.max(1, Math.min(l.length + 1, lugar));
  l.splice(j - 1, 0, p);
  l.forEach((x, k) => { if (orderValOf(x, ctx) !== k + 1) setOrderVal(x, ctx, k + 1); });
  pintarGuardar(); renderOrder();
  const fila = document.querySelector(`#order-table .order-row[data-id="${CSS.escape(id)}"]`);
  if (fila) { fila.scrollIntoView({ block: 'center' }); fila.classList.add('recien'); }
  toast(`Quedó en el lugar ${j}. Falta guardar.`);
}
function moverOrden(btn, d) {
  const fila = btn.closest('.order-row'), otra = d < 0 ? fila.previousElementSibling : fila.nextElementSibling;
  if (!otra) return;
  d < 0 ? otra.before(fila) : otra.after(fila);
  commitOrderFromDom(); btn.focus();
}

/* ── Reordenamiento por arrastre (drag & drop) ──
   Se engancha UNA sola vez sobre #order-table (el contenedor persiste aunque
   las filas se regeneren). Al soltar, se renumeran las posiciones 1..N según
   el orden visual y se marcan los productos que cambiaron para guardarlos. */
let _orderDragEl = null;
function initOrderDnD() {
  const wrap = $('order-table');
  if (!wrap || wrap._dndBound) return;
  wrap._dndBound = true;

  wrap.addEventListener('dragstart', e => {
    const row = e.target.closest('.order-row');
    if (!row || row.getAttribute('draggable') !== 'true') return;
    _orderDragEl = row;
    e.dataTransfer.effectAllowed = 'move';
    try { e.dataTransfer.setData('text/plain', row.dataset.id); } catch (_) {}
    // Diferir la clase para que la imagen "fantasma" del navegador salga limpia.
    requestAnimationFrame(() => row.classList.add('dragging'));
  });

  wrap.addEventListener('dragover', e => {
    if (!_orderDragEl) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    const listEl = _orderDragEl.parentElement;
    const after = orderRowAfter(listEl, e.clientY);
    if (after == null) listEl.appendChild(_orderDragEl);
    else listEl.insertBefore(_orderDragEl, after);
  });

  wrap.addEventListener('drop', e => { if (_orderDragEl) e.preventDefault(); });

  wrap.addEventListener('dragend', () => {
    if (!_orderDragEl) return;
    _orderDragEl.classList.remove('dragging');
    _orderDragEl = null;
    commitOrderFromDom();
  });
}

// Fila (no arrastrada) delante de la cual insertar, según la Y del cursor.
function orderRowAfter(listEl, y) {
  const rows = [...listEl.querySelectorAll('.order-row:not(.dragging)')];
  let closest = null, closestOffset = -Infinity;
  for (const row of rows) {
    const box = row.getBoundingClientRect();
    const offset = y - box.top - box.height / 2;
    if (offset < 0 && offset > closestOffset) { closestOffset = offset; closest = row; }
  }
  return closest;
}

// Lee el orden visual del DOM y lo vuelca a state (posiciones 1..N del contexto).
function commitOrderFromDom() {
  const ctx = orderCtxParts();
  const rows = [...document.querySelectorAll('#order-table .order-row')];
  rows.forEach((row, i) => {
    const p = state.products.find(x => String(x.id) === row.dataset.id);
    if (!p) return;
    const newVal = i + 1;
    if (orderValOf(p, ctx) !== newVal) {
      setOrderVal(p, ctx, newVal);
    }
    const posEl = row.querySelector('.order-pos');
    if (posEl) posEl.textContent = newVal;
  });
  pintarGuardar();
}

/** Los que quedaron distintos de como estaban: mover y volver no cuenta como cambio. */
function ordenCambiados() {
  const v = p => JSON.stringify([p.sort || 0, p.cat_order || {}, p.subcat_order || {}]);
  return state.products.filter(p => _ordenAntes.has(p.id) && v(p) !== v(_ordenAntes.get(p.id)));
}
async function saveOrder() {
  const toUpdate = ordenCambiados();
  const results = await Promise.all(toUpdate.map(p =>
    sb.from('products').update({
      sort: p.sort || 0,
      cat_order: p.cat_order || {},
      subcat_order: p.subcat_order || {},
    }).eq('id', p.id)
  ));
  const firstError = results.find(r => r.error);
  if (firstError?.error) { toast('Error: ' + firstError.error.message, true); return; }
  _ordenAntes.clear();
  toast('Orden guardado, ya se ve en la web');
  renderOrder();
}

/* ---------- RENDER: SUBCATEGORIES ---------- */
// Rellena el <select> de filtro por categoría con las categorías actuales.
function populateSubcatCatFilter() {
  const sel = $('subcat-cat-filter');
  if (!sel) return;
  const cur = state.sccat;
  sel.innerHTML = `<option value="">Todas las categorías</option>` +
    state.cats.map(c => `<option value="${esc(c.key)}"${c.key === cur ? ' selected' : ''}>${esc(c.label)}</option>`).join('');
}

function renderSubcats() {
  const wrap = $('subcats-table');
  const q = state.scsearch.trim().toLowerCase();
  const catFilter = state.sccat;
  let list = [...state.subcats];
  if (catFilter) list = list.filter(s => s.cat === catFilter);
  if (q) {
    list = list.filter(s => {
      if (s.label.toLowerCase().includes(q)) return true;
      // Busca también por nombre de producto: muestra subcats que tengan ese producto
      return state.products.some(p => psubs(p).includes(s.key) && p.name.toLowerCase().includes(q));
    });
  }
  if (!list.length) { wrap.innerHTML = '<div class="p-grid"><div class="empty">No encontré ninguna subcategoría con eso.</div></div>'; return; }
  const grupos = [...state.cats.map(c => [c, list.filter(s => s.cat === c.key)]), [{ label: 'Sin categoría' }, list.filter(s => !state.cats.some(c => c.key === s.cat))]].filter(g => g[1].length);
  wrap.innerHTML = grupos.map(([c, subs]) => `<h3 class="sec-t"><span class="row-icon">${Seguro.svg(c.icon)}</span>${esc(c.label)} <small>${subs.length} subcategoría${subs.length === 1 ? '' : 's'}</small></h3><div class="s-grid">` + subs.map(s => `
    <div class="s-item"><div><b>${esc(s.label)}</b><small>${nProd(state.products.filter(p => psubs(p).includes(s.key)).length)}</small></div>
      <button class="icon-btn" onclick="editSubcat(${enJs(s.key)})">Editar</button><button class="icon-btn danger" onclick="delSubcat(${enJs(s.key)})" title="Borrar" aria-label="Borrar ${esc(s.label)}">${TACHO}</button></div>`).join('') + '</div>').join('');
}

/* ---------- MODAL ---------- */
let saveHandler = null;
function openModal(title, html, handler) {
  $('modal-title').textContent = title;
  $('modal-form').innerHTML = html;
  $('modal-msg').textContent = '';
  saveHandler = handler;
  $('modal').style.display = 'flex';
  $('modal-form').scrollTop = 0;
  // recién cuando quien la abre termina de armarla se sabe cómo estaba
  _formAntes = null; queueMicrotask(() => { _formAntes = formAhora(); pintarModal(); });
}
function closeModal() { $('modal').style.display = 'none'; saveHandler = null; }

/* ---------- CAMBIOS SIN GUARDAR ----------
   La barra de abajo aparece solo si algo cambió. Si te vas sin guardar (otra pestaña, Salir, Atrás, cerrar la página), el panel pregunta. */
const CAMBIOS = {
  portada: { donde: 'la portada', hay: () => JSON.stringify(_portada) !== _portadaAntes, guardar: () => savePortada(),
    descartar: () => { _portada = JSON.parse(_portadaAntes); _cuadro = -1; renderPortada(); } },
  orden: { donde: 'el orden de los productos', hay: () => ordenCambiados().length > 0, guardar: () => saveOrder(),
    descartar: () => { state.products.forEach(p => Object.assign(p, _ordenAntes.get(p.id))); _ordenAntes.clear(); renderOrder(); } },
  banner: { donde: 'el banner', hay: () => !!_bannerAntes && bannerAhora() !== _bannerAntes, guardar: () => saveBanner(),
    descartar: () => { const [texto, si] = JSON.parse(_bannerAntes); $('banner-text').value = texto; $('banner-active').checked = si; updateBannerPreview(); } },
};
const tabActiva = () => document.querySelector('.admin-tabs .tab.active')?.dataset.tab;
function pintarGuardar() {
  const si = !!CAMBIOS[tabActiva()]?.hay();
  $('guardar').classList.toggle('sale', si); $('guardar').inert = !si;
  document.body.classList.toggle('con-cambios', si);
}
async function guardarAhora() {
  const b = $('guardar-si');
  b.disabled = true; b.textContent = 'Guardando...';
  try { await CAMBIOS[tabActiva()].guardar(); } catch (_) { toast('No se pudo guardar. Fijate si hay internet y probá de nuevo.', true); }
  b.disabled = false; b.textContent = 'Guardar cambios';
  pintarGuardar();
}
let _responder = null;
/** Pregunta qué hacer con lo que no se guardó: 'guardar', 'descartar' o 'seguir' (también si se cierra con Escape). */
function preguntar(donde) {
  const d = $('sin-guardar');
  $('sin-guardar-t').textContent = `Hiciste cambios en ${donde} y todavía no los guardaste.`;
  return new Promise(ok => {
    _responder = que => { _responder = null; d.close(); ok(que); };
    d.showModal();
  });
}
async function puedeSalir(c) {
  if (!c?.hay()) return true;
  const que = await preguntar(c.donde);
  if (que === 'descartar') { c.descartar(); pintarGuardar(); return true; }
  if (que === 'guardar') { await guardarAhora(); return !c.hay(); }
  return false;
}
// las ventanas de producto, categoría y subcategoría: Guardar también aparece recién con un cambio
let _formAntes = null;
const formAhora = () => JSON.stringify([...$('modal-form').querySelectorAll('input:not([type=search]):not([type=file]),select,textarea')].map(i => /checkbox|radio/.test(i.type) ? i.checked : i.value));
const formCambio = () => $('modal').style.display === 'flex' && _formAntes !== null && formAhora() !== _formAntes;
function pintarModal() {
  const si = formCambio();
  $('modal-save').hidden = !si; $('modal-cancel').textContent = si ? 'Cancelar' : 'Cerrar';
}
async function cerrarModal() {
  if (!formCambio()) return closeModal();
  const que = await preguntar(`“${$('modal-title').textContent}”`);
  if (que === 'descartar') closeModal();
  if (que === 'guardar' && saveHandler) saveHandler();
}

function fieldText(name, label, val = '', type = 'text') {
  return `<label class="field"><span>${label}</span><input type="${type}" name="${name}" value="${esc(val)}"></label>`;
}
function fieldArea(name, label, val = '') {
  return `<label class="field"><span>${label}</span><textarea name="${name}">${esc(val)}</textarea></label>`;
}
function fieldSelect(name, label, options, val = '') {
  const opts = options.map(o => `<option value="${esc(o.value)}" ${o.value === val ? 'selected' : ''}>${esc(o.label)}</option>`).join('');
  return `<label class="field"><span>${label}</span><select name="${name}">${opts}</select></label>`;
}
// Grupo de checkboxes (selección múltiple). `opts` = [{value,label,parent?}]
function fieldChecks(name, label, opts, selected = [], hint = '') {
  const set = new Set(selected);
  const boxes = opts.map(o =>
    `<label class="chk" ${o.parent ? `data-parent="${esc(o.parent)}"` : ''}>
       <input type="checkbox" name="${name}" value="${esc(o.value)}" ${set.has(o.value) ? 'checked' : ''}>
       <span>${esc(o.label)}</span>
     </label>`).join('');
  return `<div class="field"><span>${label}</span>
    ${hint ? `<div class="check-hint">${hint}</div>` : ''}
    <div class="check-group" data-group="${name}">${boxes}</div></div>`;
}
const formVal = name => $('modal-form').elements[name]?.value ?? '';
const checkedVals = name => [...$('modal-form').querySelectorAll(`input[name="${name}"]:checked`)].map(i => i.value);

/* ---------- PRODUCT CRUD ---------- */
function catOptions() { return state.cats.map(c => ({ value: c.key, label: c.label })); }
// Subcategorías agrupadas por su categoría padre, para los checkboxes.
function subCheckOptions() {
  return state.subcats.map(s => ({
    value: s.key,
    label: `${catLabel(s.cat)} › ${s.label}`,
    parent: s.cat,
  }));
}

const BADGE_COLOR_OPTIONS = [
  { value:'green',  label:'Verde'   },
  { value:'red',    label:'Rojo'    },
  { value:'yellow', label:'Amarillo'},
  { value:'orange', label:'Naranja' },
  { value:'blue',   label:'Azul'    },
  { value:'black',  label:'Negro'   },
];

const AVAIL_OPTIONS = [
  { value: 'available',    label: 'Disponible'  },
  { value: 'out_of_stock', label: 'Sin stock'   },
  { value: 'on_request',   label: 'Bajo pedido' },
];

function extraImgRow(url = '') {
  return `<div class="foto-t${url ? '' : ' subiendo'}"><img src="${esc(mini(url, 240))}" alt="" onerror="this.style.visibility='hidden'">
    <input type="hidden" class="extra-img-input" value="${esc(url)}">
    <button type="button" onclick="this.closest('.foto-t').remove()" aria-label="Quitar esta foto">✕</button></div>`;
}
/** Las fotos del celular pesan 5 MB o más y a veces vienen en HEIC, que la web no muestra: se achican acá, antes de subirlas. */
async function achicar(file) {
  if (!/^image\//.test(file.type) || /gif|svg/.test(file.type)) return file;
  const rara = !/jpe?g|png|webp/.test(file.type);
  try {
    const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });
    const k = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
    if (k === 1 && !rara && file.size < 700 * 1024) return file;
    const c = Object.assign(document.createElement('canvas'), { width: Math.round(bmp.width * k), height: Math.round(bmp.height * k) }), x = c.getContext('2d');
    x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(bmp, 0, 0, c.width, c.height);
    const b = await new Promise(r => c.toBlob(r, 'image/jpeg', .87));
    return b && (rara || b.size < file.size) ? new File([b], (file.name || 'foto').replace(/\.[^.]+$/, '') + '.jpg', { type: 'image/jpeg' }) : file;
  } catch (_) {
    if (rara) { toast('Esa foto está en un formato que la web no muestra. Probá con una captura de pantalla de la foto.', true); return null; }
    return file;
  }
}
/** Varias fotos de una vez: cada una aparece enseguida y se completa cuando termina de subir. */
async function sumarFotos(files) {
  await Promise.all([...files].map(async f => {
    if (!f.type.startsWith('image/')) return void toast('Eso no es una foto.', true);
    const caja = $('extra-imgs'); caja.insertAdjacentHTML('beforeend', extraImgRow(''));
    const t = caja.lastElementChild, img = t.querySelector('img'), local = URL.createObjectURL(f);
    img.src = local;
    const url = await uploadMediaFile(f);
    URL.revokeObjectURL(local);
    if (!url) return void t.remove();
    t.querySelector('input').value = url; img.style.visibility = ''; img.src = mini(url, 240); t.classList.remove('subiendo');
  }));
}
function extraVidRow(url = '') {
  return `<div class="extra-row">
    <input type="text" class="extra-vid-input" placeholder="Link de YouTube o subí un archivo" value="${esc(url)}">
    <input type="file" class="extra-file-input" accept="video/*,image/*" hidden>
    <button type="button" class="icon-btn extra-upload-btn" onclick="triggerExtraUpload(this)">&#8682; Subir</button>
    <button type="button" class="icon-btn danger" onclick="this.closest('.extra-row').remove()" aria-label="Quitar">✕</button>
  </div>`;
}

async function uploadMediaFile(file) {
  file = await achicar(file);
  if (!file) return null;
  return subir(file);
}
/** Sube el archivo si es una foto o un video. El nombre y la extensión los pone el panel según el tipo, no el que traiga. */
const EXTENSION = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/gif': 'gif', 'image/avif': 'avif', 'video/mp4': 'mp4', 'video/webm': 'webm', 'video/quicktime': 'mov' };
async function subir(file) {
  const ext = Object.hasOwn(EXTENSION, file.type) && EXTENSION[file.type];
  if (!ext) { toast('Ese archivo no se puede subir. Usá una foto JPG, PNG o WEBP, o un video MP4.', true); return null; }
  if (file.size > 50 * 1024 * 1024) { toast('El archivo supera los 50 MB.', true); return null; }
  const id  = crypto.randomUUID ? crypto.randomUUID() : Date.now() + '-' + Math.random().toString(36).slice(2);
  const path = `products/${id}.${ext}`;
  const { error } = await sb.storage.from(IMG_BUCKET).upload(path, file, { contentType: file.type, upsert: false });
  if (error) {
    const msg = /bucket/i.test(error.message)
      ? `Falta crear el bucket "${IMG_BUCKET}" en Supabase.`
      : 'Error al subir: ' + error.message;
    toast(msg, true);
    return null;
  }
  return sb.storage.from(IMG_BUCKET).getPublicUrl(path).data?.publicUrl || null;
}

function triggerExtraUpload(btn) {
  const row = btn.closest('.extra-row');
  const fileInput = row?.querySelector('.extra-file-input');
  if (!fileInput) return;
  fileInput.onchange = async () => {
    const file = fileInput.files[0];
    if (!file) return;
    const orig = btn.innerHTML;
    btn.innerHTML = '...';
    btn.disabled = true;
    const url = await uploadMediaFile(file);
    btn.innerHTML = orig;
    btn.disabled = false;
    if (url) {
      const textInput = row.querySelector('.extra-img-input') || row.querySelector('.extra-vid-input');
      if (textInput) textInput.value = url;
      toast('Archivo subido');
    }
    fileInput.value = '';
  };
  fileInput.click();
}

function productForm(p) {
  const selCats = p ? pcats(p) : (state.cats[0] ? [state.cats[0].key] : []);
  const selSubs = p ? psubs(p) : [];
  const relatedIds = new Set((p?.related_ids || []).map(Number));
  const extraImgs = Array.isArray(p?.images) ? p.images.filter(Boolean) : [];
  const extraVids = Array.isArray(p?.videos) ? p.videos.filter(Boolean) : [];

  const relatedBoxes = state.products
    .filter(x => x.id !== (p?.id || 0))
    .map(x =>
      `<label class="chk">
         <input type="checkbox" name="related_ids" value="${x.id}" ${relatedIds.has(x.id) ? 'checked' : ''}>
         <span>${esc(x.name)}</span>
       </label>`
    ).join('');

  const imgRows = extraImgs.length ? extraImgs.map(extraImgRow).join('') : '';
  const vidRows = extraVids.length ? extraVids.map(extraVidRow).join('') : '';

  return `
    <div class="f-2">
      ${imageField(p?.img || '')}
      <div>
        ${fieldText('name','Nombre', p?.name || '')}
        ${fieldText('short','Descripción corta', p?.short || '')}
        ${fieldSelect('availability', 'Disponibilidad', AVAIL_OPTIONS, p?.availability || 'available')}
      </div>
    </div>
    <div class="f-sec">
      <h4>¿Dónde va?</h4>
      ${fieldChecks('cats','Categorías', catOptions(), selCats, 'Podés elegir más de una.')}
      ${fieldChecks('subcats','Subcategorías', subCheckOptions(), selSubs)}
    </div>
    <div class="f-sec">
      <h4>¿Cómo se muestra?</h4>
      <label class="check-row"><input type="checkbox" name="active" ${(!p || p.active) ? 'checked' : ''}> <span>Visible en el sitio<small>Apagalo para esconderlo sin borrarlo.</small></span></label>
      <label class="check-row"><input type="checkbox" name="badge_enabled" id="badge-enabled-cb" ${p?.badge_enabled ? 'checked' : ''}> <span>Cartelito de color<small>Va sobre la foto. Por ejemplo: EN OFERTA o NUEVO.</small></span></label>
      <div id="badge-fields" class="f-par" style="${p?.badge_enabled ? '' : 'display:none'}">
        ${fieldText('badge', 'Qué dice el cartelito', p?.badge || '')}
        ${fieldSelect('badge_color', 'Color', BADGE_COLOR_OPTIONS, p?.badge_color || 'green')}
      </div>
    </div>
    <div class="f-sec">${fieldArea('descr','Descripción completa', p?.descr || '')}</div>
    <details class="f-sec"${extraImgs.length || extraVids.length ? ' open' : ''}>
      <summary>Más fotos y videos <small>${extraImgs.length + extraVids.length || ''}</small></summary>
      <div class="field">
        <span>Más fotos</span>
        <div class="fotos-g"><div id="extra-imgs">${imgRows}</div>
        <button type="button" id="add-extra-img-btn" class="foto-mas"><b>+</b>Agregar fotos</button></div>
        <input type="file" id="extra-img-file" accept="image/*" multiple hidden>
        <details class="link-d"><summary>Pegar un link</summary><div><input type="url" id="extra-img-link" placeholder="https://" aria-label="Link de la foto"><button type="button" class="icon-btn" id="extra-img-link-btn">Agregar</button></div></details>
      </div>
      <div class="field">
        <span>Videos</span>
        <div class="check-hint">Pegá el link de YouTube o subí el archivo.</div>
        <div id="extra-vids" class="extra-list">${vidRows}</div>
        <button type="button" id="add-extra-vid-btn" class="btn-ghost extra-add-btn">+ Agregar video</button>
      </div>
    </details>
    <details class="f-sec">
      <summary>Productos recomendados <small>${relatedIds.size || ''}</small></summary>
      <div class="field">
        <div class="check-hint">Salen abajo, en la página del producto. Si no elegís ninguno, se muestran otros de la misma categoría.</div>
        <input type="search" class="admin-search" placeholder="Buscar producto" aria-label="Buscar producto para recomendar" oninput="filtrarChks(this)">
        <div class="check-group" id="related-group">${relatedBoxes}</div>
      </div>
    </details>
    ${p ? `<button type="button" class="borrar-ficha" onclick="delProduct(${p.id})">Borrar este producto</button>` : ''}`;
}
function filtrarChks(inp) {
  const q = inp.value.trim().toLowerCase();
  inp.closest('.field').querySelectorAll('.chk').forEach(l => { l.hidden = !!q && !l.textContent.toLowerCase().includes(q) && !l.querySelector('input').checked; });
}

// Campo de imagen: zona para arrastrar/soltar (o clic) que muestra la miniatura
// de la imagen actual + URL manual de respaldo.
function imageField(val) {
  return `<div class="field"><span>Foto</span>
    <div class="dropzone${val ? ' has-img' : ''}" id="img-drop" tabindex="0" role="button" aria-label="Subir imagen">
      <img class="dz-thumb" alt="" ${val ? `src="${esc(mini(val, 600))}"` : 'style="display:none"'}>
      <div class="dz-inner"><span class="dz-icon">&#8682;</span><span class="dz-text">Tocá para elegir una foto o arrastrala acá</span></div>
      <span class="dz-cambiar">Cambiar foto</span>
    </div>
    <input type="file" id="img-file" accept="image/*" hidden>
    <details class="link-d"><summary>Pegar un link</summary><input type="text" name="img" value="${esc(val)}" placeholder="https://" aria-label="Link de la foto"></details>
  </div>`;
}

// Muestra solo las subcategorías cuyas categorías padre están tildadas.
function syncSubcatVisibility() {
  const checkedCats = new Set(checkedVals('cats'));
  $('modal-form').querySelectorAll('.chk[data-parent]').forEach(lbl => {
    const show = checkedCats.has(lbl.dataset.parent);
    lbl.style.display = show ? '' : 'none';
    if (!show) { const cb = lbl.querySelector('input'); if (cb) cb.checked = false; }
  });
}
function bindProductForm() {
  const form = $('modal-form');
  form.querySelectorAll('input[name="cats"]').forEach(cb =>
    cb.addEventListener('change', syncSubcatVisibility));
  const imgEl = form.elements['img'];
  if (imgEl) imgEl.addEventListener('input', refreshThumb);
  bindDropzone();
  syncSubcatVisibility();
  refreshThumb();

  // Badge enabled toggle
  const badgeCb = $('badge-enabled-cb');
  const badgeFields = $('badge-fields');
  if (badgeCb && badgeFields) {
    badgeCb.addEventListener('change', () => {
      badgeFields.style.display = badgeCb.checked ? '' : 'none';
    });
  }

  // Extra images
  const addImgBtn = $('add-extra-img-btn');
  if (addImgBtn) {
    const f = $('extra-img-file'), link = $('extra-img-link');
    addImgBtn.addEventListener('click', () => f.click());
    f.addEventListener('change', async () => { const l = [...f.files]; f.value = ''; await sumarFotos(l); });
    const pegar = () => { const u = link.value.trim(); if (!Seguro.url(u)) return void toast('Pegá el link completo, con https://', true); $('extra-imgs').insertAdjacentHTML('beforeend', extraImgRow(u)); link.value = ''; };
    $('extra-img-link-btn').addEventListener('click', pegar);
    link.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); pegar(); } });
  }

  // Extra videos
  const addVidBtn = $('add-extra-vid-btn');
  if (addVidBtn) {
    addVidBtn.addEventListener('click', () => {
      $('extra-vids').insertAdjacentHTML('beforeend', extraVidRow(''));
    });
  }
}

// Refresca la miniatura del dropzone según la URL actual del campo "img".
function refreshThumb() {
  const dz = $('img-drop');
  if (!dz) return;
  const img = (formVal('img') || '').trim();
  const thumb = dz.querySelector('.dz-thumb');
  if (img) {
    thumb.src = mini(img, 600);
    thumb.style.display = '';
    dz.classList.add('has-img');
  } else {
    thumb.removeAttribute('src');
    thumb.style.display = 'none';
    dz.classList.remove('has-img');
  }
}

/* ---------- IMAGEN: DRAG & DROP + UPLOAD ---------- */
function bindDropzone() {
  const dz = $('img-drop'), file = $('img-file');
  if (!dz || !file) return;
  dz.addEventListener('click', () => file.click());
  dz.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); file.click(); } });
  file.addEventListener('change', () => { if (file.files[0]) handleImageFile(file.files[0]); });
  ['dragenter', 'dragover'].forEach(ev => dz.addEventListener(ev, e => { e.preventDefault(); dz.classList.add('drag'); }));
  ['dragleave', 'dragend'].forEach(ev => dz.addEventListener(ev, () => dz.classList.remove('drag')));
  dz.addEventListener('drop', e => {
    e.preventDefault(); dz.classList.remove('drag');
    const f = e.dataTransfer.files[0];
    if (f) handleImageFile(f);
  });
}

async function handleImageFile(file) {
  if (!file.type.startsWith('image/')) { toast('El archivo tiene que ser una imagen.', true); return; }
  const dz = $('img-drop'), txt = dz?.querySelector('.dz-text');
  dz?.classList.add('uploading');
  if (txt) txt.textContent = 'Subiendo...';
  file = await achicar(file);
  const url = !file ? null : file.size > 5 * 1024 * 1024 ? (toast('La imagen no puede superar los 5 MB.', true), null) : await subir(file);
  dz?.classList.remove('uploading');
  if (txt) txt.textContent = 'Tocá para elegir una foto o arrastrala acá';
  if (url) {
    $('modal-form').elements['img'].value = url;
    refreshThumb();
    toast('Imagen subida');
  }
}

function newProduct() {
  openModal('Nuevo producto', productForm(null), async () => {
    const payload = collectProduct();
    if (!payload) return;
    const { error } = await sb.from('products').insert(payload);
    afterSave(error, 'Producto creado');
  });
  bindProductForm();
}
function editProduct(id) {
  const p = state.products.find(x => x.id === id);
  openModal('Editar producto', productForm(p), async () => {
    const payload = collectProduct();
    if (!payload) return;
    const c = cuadroDe(p);  // está en la portada: si le sacaron esa categoría, deja el cuadro
    if (c) { const i = payload.cats.indexOf(c.cat); Object.assign(payload, i < 0 ? { featured: false, featured_sort: 0 } : { featured_sort: c.n * 100 + i }); }
    const { error } = await sb.from('products').update(payload).eq('id', id);
    afterSave(error, 'Producto actualizado');
  });
  bindProductForm();
}
/* ---------- LO QUE SE ESCRIBE EN LOS FORMULARIOS ----------
   Antes de guardar, cada dato se limpia y se revisa con js/seguro.js. Si algo está mal se avisa y no se guarda nada. */
const LARGOS = { nombre: 120, corta: 300, descripcion: 8000, etiqueta: 40, categoria: 80, banner: 300 };
const AVISAR = 'aviso';  // marca los errores que son para la persona, no fallas del programa
const frenar = m => { throw Object.assign(new Error(m), { name: AVISAR }); };
function textoDe(v, cual, max, renglones) {
  const t = Seguro.texto(v, renglones);
  if (t.length > max) frenar(`${cual}: el texto es muy largo (${t.length} letras, el máximo es ${max}).`);
  return t;
}
function linkDe(v, cual) {
  const s = String(v ?? '').trim(), u = Seguro.url(s);
  if (s && !u) frenar(`${cual}: el link no es válido. Tiene que empezar con https://`);
  return u;
}
const uno = (v, lista, si_no) => (lista.some(o => o.value === v) ? v : si_no);
const soloClaves = (v, lista) => [...new Set(v)].filter(k => lista.some(x => x.key === k));
/** Corre `f` y, si frena por un dato mal escrito, muestra el motivo en la ventana. */
function revisar(f) {
  try { return f(); } catch (e) { if (e.name !== AVISAR) throw e; $('modal-msg').textContent = e.message; return null; }
}
/** Lo que se guarda de un producto, venga del formulario o de la importación. */
function productoLimpio(p) {
  const name = textoDe(p.name, 'Nombre', LARGOS.nombre) || frenar('El nombre es obligatorio.');
  const cats = soloClaves(p.cats, state.cats);
  if (!cats.length) frenar('Elegí al menos una categoría.');
  return {
    name, slug: slugify(name), cats, subcats: soloClaves(p.subcats, state.subcats),
    img: linkDe(p.img, 'Foto principal'),
    short: textoDe(p.short, 'Descripción corta', LARGOS.corta),
    descr: textoDe(p.descr, 'Descripción', LARGOS.descripcion, true),
    active: p.active !== false,
  };
}
function collectProduct() {
  const form = $('modal-form');
  if (form.querySelector('.foto-t.subiendo, .dropzone.uploading')) { $('modal-msg').textContent = 'Esperá a que terminen de subir las fotos.'; return null; }
  if ($('extra-img-link')?.value.trim()) $('extra-img-link-btn').click();
  const links = (sel, cual) => [...form.querySelectorAll(sel)].map((i, n) => linkDe(i.value, `${cual} ${n + 1}`)).filter(Boolean);
  return revisar(() => ({
    ...productoLimpio({ name: formVal('name'), cats: checkedVals('cats'), subcats: checkedVals('subcats'), img: formVal('img'),
      short: formVal('short'), descr: formVal('descr'), active: form.elements['active'].checked }),
    images: links('.extra-img-input', 'Foto'), videos: links('.extra-vid-input', 'Video'),
    related_ids: checkedVals('related_ids').map(Number).filter(n => n > 0),
    availability: uno(formVal('availability'), AVAIL_OPTIONS, 'available'),
    badge: textoDe(formVal('badge'), 'Etiqueta', LARGOS.etiqueta),
    badge_color: uno(formVal('badge_color'), BADGE_COLOR_OPTIONS, 'green'),
    badge_enabled: !!form.elements['badge_enabled']?.checked,
  }));
}
async function delProduct(id) {
  const p = state.products.find(x => x.id === id);
  if (!confirm(`¿Borrar "${p?.name}"? Esta acción no se puede deshacer.`)) return;
  const { error } = await sb.from('products').delete().eq('id', id);
  if (error?.code === '23503') return toast('Tiene stock anotado, así que no se borra. Para sacarlo de la web: Editar y apagar Visible en el sitio.', true);
  afterSave(error, 'Producto borrado');
}

/* ---------- IMPORTACIÓN MASIVA ---------- */
function importProducts() {
  const example = JSON.stringify([
    {
      name: 'Producto de ejemplo',
      cats: [state.cats[0]?.key || 'construccion'],
      subcats: [],
      img: 'https://...',
      short: 'Descripción corta',
      descr: 'Descripción completa',
      active: true,
    },
  ], null, 2);
  const catList = state.cats.map(c => c.key).join(', ') || '(creá categorías primero)';
  openModal('Importar productos',
    `<div class="check-hint">Pegá un <b>array JSON</b>. Obligatorios: <b>name</b> y <b>cats</b>. Opcionales: <code>subcats, img, short, descr, active</code>.</div>
     <div class="check-hint">Categorías válidas: ${esc(catList)}</div>
     <label class="field"><span>Productos (JSON)</span>
       <textarea name="bulk" class="bulk" spellcheck="false">${esc(example)}</textarea>
     </label>`,
    doBulkImport);
}

async function doBulkImport() {
  const msg = $('modal-msg');
  let arr;
  try { arr = JSON.parse(formVal('bulk')); }
  catch (e) { msg.textContent = 'JSON inválido: ' + e.message; return; }
  if (!Array.isArray(arr) || !arr.length) { msg.textContent = 'Pegá un array con al menos un producto.'; return; }

  const validCats = new Set(state.cats.map(c => c.key));
  const validSubs = new Set(state.subcats.map(s => s.key));
  const rows = [];
  for (let i = 0; i < arr.length; i++) {
    const p = arr[i] || {};
    const n = `Fila ${i + 1}`;
    if (!p.name || !String(p.name).trim()) { msg.textContent = `${n}: falta "name".`; return; }
    const cats = Array.isArray(p.cats) ? p.cats : (p.cat ? [p.cat] : []);
    if (!cats.length) { msg.textContent = `${n} (${p.name}): falta al menos una categoría en "cats".`; return; }
    const badCat = cats.find(c => !validCats.has(c));
    if (badCat) { msg.textContent = `${n} (${p.name}): categoría inexistente "${badCat}".`; return; }
    const subs = Array.isArray(p.subcats) ? p.subcats : (p.subcat ? [p.subcat] : []);
    const badSub = subs.find(s => !validSubs.has(s));
    if (badSub) { msg.textContent = `${n} (${p.name}): subcategoría inexistente "${badSub}".`; return; }
    const fila = revisar(() => productoLimpio({ ...p, cats, subcats: subs }));
    if (!fila) { msg.textContent = `${n} (${p.name}): ${msg.textContent}`; return; }
    rows.push(fila);
  }
  const { error } = await sb.from('products').insert(rows);
  if (error) { msg.textContent = 'Error: ' + error.message; toast('Error al importar', true); return; }
  closeModal();
  toast(`${rows.length} producto(s) importado(s)`);
  await loadAll();
}

/* ---------- CATEGORY CRUD ---------- */
function catForm(c, isNew) {
  const cur = c?.icon || (isNew ? PRESET_ICONS[0].svg : '');
  const isCustom = !!cur && !PRESET_ICONS.some(ic => ic.svg === cur);
  const choices = PRESET_ICONS.map(ic =>
    `<button type="button" class="icon-choice${!isCustom && cur === ic.svg ? ' sel' : ''}" data-svg="${esc(ic.svg)}" title="${esc(ic.name)}">${ic.svg}</button>`
  ).join('');

  // Solo cuando se EDITA (no al crear) mostramos la lista de productos
  // para asignar/quitar directamente desde acá.
  let productsPicker = '';
  if (!isNew && c) {
    const inCat = state.products.filter(p => pcats(p).includes(c.key));
    const outCat = state.products.filter(p => !pcats(p).includes(c.key));
    productsPicker = `
      <div class="field cat-products-field">
        <span>Productos en esta categoría <span class="count-badge" id="cat-prod-count">${inCat.length}</span></span>
        <div class="check-hint">
          Tildá los productos para que pertenezcan a <b>${esc(c.label)}</b>.
          Destildá para quitarlos. Los cambios se guardan al apretar <b>Guardar</b>.
        </div>
        <input type="text" id="cat-prod-search" class="cat-prod-search" placeholder="Buscar producto...">
        <div class="cat-products-list" data-cat-key="${esc(c.key)}">
          ${[...inCat, ...outCat].map(p => {
            const checked = pcats(p).includes(c.key);
            return `<label class="cat-prod-item${checked ? ' on' : ''}">
              <input type="checkbox" name="cat_products" value="${p.id}" ${checked ? 'checked' : ''}>
              <img src="${esc(mini(p.img, 120))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">
              <span class="cat-prod-name">${esc(p.name)}</span>
              <span class="cat-prod-meta">${pcats(p).map(k => esc(catLabel(k))).join(', ') || '—'}</span>
            </label>`;
          }).join('')}
        </div>
      </div>`;
  }

  return `
    ${fieldText('label','Nombre de la categoría', c?.label || '')}
    ${fieldText('sort','¿En qué lugar sale? (el número más chico va primero)', String(c?.sort ?? ''), 'number')}
    <div class="field"><span>Ícono</span>
      <div class="check-hint">Tocá uno para elegirlo.</div>
      <div class="icon-picker">${choices}</div>
      <input type="hidden" name="icon" value="${esc(cur)}">
      <details class="adv"${isCustom ? ' open' : ''}>
        <summary>Usar otro ícono (avanzado)</summary>
        <textarea name="iconCustom" placeholder="Pegá acá el código SVG">${isCustom ? esc(cur) : ''}</textarea>
      </details>
    </div>
    ${productsPicker}`;
}

// Filtro en vivo + contador de la lista de productos del editor de categorías/subcategorías.
function bindAssignProductsPicker() {
  const search = $('cat-prod-search');
  const list   = $('modal-form')?.querySelector('.cat-products-list');
  const count  = $('cat-prod-count');
  if (!list) return;

  function refreshCount() {
    if (!count) return;
    count.textContent = list.querySelectorAll('input[type="checkbox"]:checked').length;
  }
  list.addEventListener('change', e => {
    if (e.target.matches('input[type="checkbox"]')) {
      e.target.closest('.cat-prod-item')?.classList.toggle('on', e.target.checked);
      refreshCount();
    }
  });
  if (search) {
    search.addEventListener('input', () => {
      const q = search.value.trim().toLowerCase();
      list.querySelectorAll('.cat-prod-item').forEach(el => {
        const txt = el.querySelector('.cat-prod-name')?.textContent.toLowerCase() || '';
        el.style.display = !q || txt.includes(q) ? '' : 'none';
      });
    });
  }
  refreshCount();
}

// Aplica los cambios de asignación de productos al guardar una categoría o subcategoría.
// `field` es 'cats' o 'subcats'. `key` es la categoría/subcategoría editada.
// Devuelve un objeto con cuántos productos se agregaron / quitaron.
async function applyProductAssignments(field, key) {
  const list = $('modal-form')?.querySelector('.cat-products-list');
  if (!list) return { added: 0, removed: 0, errors: [] };
  const desiredIds = new Set(
    [...list.querySelectorAll('input[name="cat_products"]:checked')].map(i => Number(i.value))
  );
  const updates = [];
  for (const p of state.products) {
    const arr = field === 'cats' ? pcats(p) : psubs(p);
    const has = arr.includes(key);
    const should = desiredIds.has(p.id);
    if (has === should) continue;
    const next = should ? [...new Set([...arr, key])] : arr.filter(k => k !== key);
    updates.push({ id: p.id, next, was: has });
  }
  const results = await Promise.all(updates.map(u =>
    sb.from('products').update({ [field]: u.next }).eq('id', u.id)
  ));
  const errors = results.filter(r => r.error).map(r => r.error.message);
  return {
    added:   updates.filter(u => !u.was).length,
    removed: updates.filter(u =>  u.was).length,
    errors,
  };
}
// Conecta los botones del selector de íconos y el campo SVG avanzado.
function bindCatForm() {
  const form = $('modal-form');
  const hidden = form.elements['icon'];
  const custom = form.elements['iconCustom'];
  form.querySelectorAll('.icon-choice').forEach(btn => {
    btn.addEventListener('click', () => {
      form.querySelectorAll('.icon-choice').forEach(b => b.classList.remove('sel'));
      btn.classList.add('sel');
      hidden.value = btn.dataset.svg;
      if (custom) custom.value = '';
    });
  });
  if (custom) custom.addEventListener('input', () => {
    if (custom.value.trim()) {
      form.querySelectorAll('.icon-choice').forEach(b => b.classList.remove('sel'));
      hidden.value = custom.value.trim();
    }
  });
}
const nombreDe = cual => revisar(() => textoDe(formVal('label'), 'Nombre', LARGOS.categoria) || frenar(`Escribí el nombre de ${cual}.`));
/** El ícono elegido. Los de la lista van como están; uno pegado a mano se redibuja solo con formas. */
function iconoDe(actual) {
  const v = formVal('iconCustom').trim() || formVal('icon').trim() || actual;
  return PRESET_ICONS.some(i => i.svg === v) ? v : revisar(() => Seguro.svg(v) || frenar('El ícono no es un dibujo SVG válido. Elegí uno de la lista.'));
}
function newCat() {
  openModal('Nueva categoría', catForm(null, true), async () => {
    const label = nombreDe('la categoría');
    if (!label) return;
    const key = slugify(label);
    if (!key) { $('modal-msg').textContent = 'Ese nombre no es válido, probá con otro.'; return; }
    const icon = iconoDe(DEFAULT_CAT_ICON);
    if (!icon) return;
    const sort = Math.max(0, ...state.cats.map(c => c.sort || 0)) + 1;
    const { error } = await sb.from('categories').insert({ key, label, icon, sort });
    afterSave(error, 'Categoría creada');
  });
  bindCatForm();
}
function editCat(key) {
  const c = state.cats.find(x => x.key === key);
  openModal('Editar categoría', catForm(c, false), async () => {
    const label = nombreDe('la categoría');
    if (!label) return;
    const icon = iconoDe(c.icon || DEFAULT_CAT_ICON);
    if (!icon) return;
    const sort = parseInt(formVal('sort') || '0', 10);
    const { error } = await sb.from('categories').update({ label, icon, sort }).eq('key', key);
    if (error) { afterSave(error, ''); return; }
    const diff = await applyProductAssignments('cats', key);
    if (diff.errors.length) {
      $('modal-msg').textContent = 'Categoría guardada, pero falló al asignar productos: ' + diff.errors[0];
      toast('Error parcial al asignar productos', true);
      await loadAll();
      return;
    }
    closeModal();
    const parts = ['Categoría actualizada'];
    if (diff.added)   parts.push(`+${diff.added} producto(s)`);
    if (diff.removed) parts.push(`-${diff.removed} producto(s)`);
    toast(parts.join(' · '));
    await loadAll();
  });
  bindCatForm();
  bindAssignProductsPicker();
}
async function delCat(key) {
  const n = state.products.filter(p => pcats(p).includes(key)).length;
  if (n > 0) { alert(`No se puede borrar: tiene ${n} productos. Reasignalos primero.`); return; }
  if (!confirm('¿Borrar esta categoría?')) return;
  const { error } = await sb.from('categories').delete().eq('key', key);
  afterSave(error, 'Categoría borrada');
}

/* ---------- SUBCATEGORY CRUD ---------- */
function subcatForm(s, isNew) {
  let productsPicker = '';
  if (!isNew && s) {
    // Para subcategorías mostramos primero los productos de la categoría padre
    // (lo que tiene sentido asignar acá), pero permitimos buscar entre todos.
    const inSub = state.products.filter(p => psubs(p).includes(s.key));
    const inParentCat = state.products.filter(p =>
      !psubs(p).includes(s.key) && pcats(p).includes(s.cat));
    const rest = state.products.filter(p =>
      !psubs(p).includes(s.key) && !pcats(p).includes(s.cat));
    const ordered = [...inSub, ...inParentCat, ...rest];
    productsPicker = `
      <div class="field cat-products-field">
        <span>Productos en esta subcategoría <span class="count-badge" id="cat-prod-count">${inSub.length}</span></span>
        <div class="check-hint">
          Tildá los productos para asignarlos a <b>${esc(s.label)}</b>.
          Se muestran primero los de la categoría padre <b>${esc(catLabel(s.cat))}</b>.
        </div>
        <input type="text" id="cat-prod-search" class="cat-prod-search" placeholder="Buscar producto...">
        <div class="cat-products-list" data-sub-key="${esc(s.key)}">
          ${ordered.map(p => {
            const checked = psubs(p).includes(s.key);
            const parentMatch = pcats(p).includes(s.cat);
            return `<label class="cat-prod-item${checked ? ' on' : ''}${parentMatch ? '' : ' dim'}">
              <input type="checkbox" name="cat_products" value="${p.id}" ${checked ? 'checked' : ''}>
              <img src="${esc(mini(p.img, 120))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">
              <span class="cat-prod-name">${esc(p.name)}</span>
              <span class="cat-prod-meta">${pcats(p).map(k => esc(catLabel(k))).join(', ') || '—'}</span>
            </label>`;
          }).join('')}
        </div>
      </div>`;
  }
  return `
    ${fieldSelect('cat','¿A qué categoría pertenece?', catOptions(), s?.cat || state.cats[0]?.key || '')}
    ${fieldText('label','Nombre de la subcategoría', s?.label || '')}
    ${fieldText('sort','¿En qué lugar sale? (el número más chico va primero)', String(s?.sort ?? ''), 'number')}
    ${productsPicker}`;
}
function newSubcat() {
  openModal('Nueva subcategoría', subcatForm(null, true), async () => {
    const label = nombreDe('la subcategoría');
    if (!label) return;
    const cat = formVal('cat');
    if (!cat) { $('modal-msg').textContent = 'Elegí a qué categoría pertenece.'; return; }
    const key = slugify(label);
    if (!key) { $('modal-msg').textContent = 'Ese nombre no es válido, probá con otro.'; return; }
    const sort = Math.max(0, ...state.subcats.map(s => s.sort || 0)) + 1;
    const { error } = await sb.from('subcategories').insert({ key, cat, label, sort });
    afterSave(error, 'Subcategoría creada');
  });
}
function editSubcat(key) {
  const s = state.subcats.find(x => x.key === key);
  openModal('Editar subcategoría', subcatForm(s, false), async () => {
    const label = nombreDe('la subcategoría');
    if (!label) return;
    const sort = parseInt(formVal('sort') || '0', 10);
    const { error } = await sb.from('subcategories').update({ cat: formVal('cat'), label, sort }).eq('key', key);
    if (error) { afterSave(error, ''); return; }
    const diff = await applyProductAssignments('subcats', key);
    if (diff.errors.length) {
      $('modal-msg').textContent = 'Subcategoría guardada, pero falló al asignar productos: ' + diff.errors[0];
      toast('Error parcial al asignar productos', true);
      await loadAll();
      return;
    }
    closeModal();
    const parts = ['Subcategoría actualizada'];
    if (diff.added)   parts.push(`+${diff.added} producto(s)`);
    if (diff.removed) parts.push(`-${diff.removed} producto(s)`);
    toast(parts.join(' · '));
    await loadAll();
  });
  bindAssignProductsPicker();
}
async function delSubcat(key) {
  const n = state.products.filter(p => psubs(p).includes(key)).length;
  if (n > 0 && !confirm(`Tiene ${n} productos asignados (se les quitará esta subcategoría). ¿Continuar?`)) return;
  if (n === 0 && !confirm('¿Borrar esta subcategoría?')) return;
  const { error } = await sb.from('subcategories').delete().eq('key', key);
  afterSave(error, 'Subcategoría borrada');
}

/* ---------- BANNER TAB ---------- */
let _bannerAntes = '';
const bannerAhora = () => JSON.stringify([$('banner-text').value.trim(), $('banner-active').checked]);
async function renderBannerTab() {
  const { data } = await sb.from('banner').select('text, active').eq('id', 1).maybeSingle();
  const textInput = $('banner-text');
  const activeToggle = $('banner-active');
  if (data) {
    if (textInput) textInput.value = data.text || '';
    if (activeToggle) activeToggle.checked = !!data.active;
  }
  _bannerAntes = bannerAhora();
  updateBannerPreview();
}

function updateBannerPreview() {
  pintarGuardar();
  const prev = $('banner-preview');
  const textInput = $('banner-text');
  if (!prev || !textInput) return;
  const txt = textInput.value.trim();
  prev.style.display = txt ? '' : 'none';
  const span = prev.querySelector('.bp-text');
  if (span) span.textContent = txt;
  const on = $('banner-active').checked;
  $('banner-web').classList.toggle('apagado', !on);
  $('banner-como').textContent = on && txt ? 'Así se ve' : 'Ahora no se muestra';
}

async function saveBanner() {
  const textInput = $('banner-text');
  const activeToggle = $('banner-active');
  if (!textInput || !activeToggle) return;
  const { error } = await sb.from('banner')
    .upsert({ id: 1, text: Seguro.texto(textInput.value).slice(0, LARGOS.banner), active: activeToggle.checked });
  if (error) { toast('Error: ' + error.message, true); return; }
  _bannerAntes = bannerAhora();
  toast(activeToggle.checked ? 'Listo, el banner ya se ve en la web' : 'Banner guardado. Está apagado, no se ve en la web');
}

/* ---------- SAVE HELPER ---------- */
async function afterSave(error, okMsg) {
  if (error) {
    const friendly = error.code === '23505'
      ? 'Ya existe una con ese nombre. Probá con otro.'
      : 'Error: ' + error.message;
    $('modal-msg').textContent = friendly;
    toast('No se pudo guardar', true);
    return;
  }
  closeModal();
  toast(okMsg);
  await loadAll();
}

/* =====================================================================
   ESTADÍSTICAS DEL SITIO  (tab "📊 Estadísticas")
   Lee la tabla analytics_events y arma el panel completo: KPIs con
   comparativa contra el período anterior, gráficos, rankings, mapa de
   calor horario y el explorador de recorridos de cada visitante.
   ===================================================================== */
const DAY_MS = 86400000;
let _statsPeriodo = { dias: 7 }; // { dias: n }: los últimos n, con hoy · { dias: null }: desde siempre · { desde, hasta }: fechas elegidas
let _statsTurno = 0;             // si se cambia de período mientras carga, lo que se había pedido antes no se dibuja
let _statsPrimero = null;        // cuándo se registró lo primero
let _statsMetrica = 'visitors';  // qué número muestra el gráfico
let _statsVista = null;          // lo que está dibujado
let _statsCur = [];              // eventos de la ventana actual (para borrar ruido)
let _statsShowBots = false;      // mostrar u ocultar tráfico de bots/datacenters
let _statsBotCount = 0;          // sesiones de bots detectadas en la ventana

// ISP/operadores de nube y hosting => tráfico de bots/crawlers, no clientes.
const BOT_ISP_RE = /amazon|aws|google llc|google cloud|googleusercontent|microsoft|azure|vercel|digitalocean|ovh|hetzner|linode|akamai|cloudflare|oracle|leaseweb|contabo|choopa|vultr|datacamp|m247|scaleway|fastly|g-?core|zenlayer|alibaba|tencent|census|shodan|datacenter|data center|hosting|colo(cation)?|server|cdn|telstra global|level3|cogent|hurricane electric/i;

function isBotSession(s) {
  const m = s.meta || {};
  if (m.bot) return true;
  if (m.isp && BOT_ISP_RE.test(m.isp)) return true;
  return false;
}

// Aviso de los robots que no se cuentan, al pie.
function updateBotNote() {
  const note = $('stats-bot-note');
  note.hidden = !_statsBotCount && !_statsShowBots;
  note.innerHTML = _statsShowBots ? 'También se cuentan robots de buscadores. <button class="linklike" onclick="toggleStatsBots()">No contarlos</button>'
    : `No se cuentan ${_statsBotCount} visita${_statsBotCount === 1 ? '' : 's'} de robots de buscadores. <button class="linklike" onclick="toggleStatsBots()">Contarlas</button>`;
}
function toggleStatsBots() { _statsShowBots = !_statsShowBots; renderStats(); }
let _statsGrafico = null;        // el gráfico de Chart.js: se hace una vez y después se actualiza
const STC = ['#F47B20','#0f0f0f','#2E86DE','#27AE60','#8E44AD','#E74C3C','#16A085','#F1C40F','#7F8C8D','#2980B9','#D35400','#C0392B'];

const EV_LABEL = {
  session_start:      ['Entró al sitio', '🚪'],
  pageview:           ['Vio una página', '📄'],
  product_view:       ['Abrió un producto', '🔍'],
  product_impression: ['Vio un producto en el catálogo', '👁️'],
  search:             ['Buscó', '🔎'],
  filter_category:    ['Filtró por categoría', '🗂️'],
  filter_subcategory: ['Filtró por subcategoría', '🏷️'],
  load_more:          ['Cargó más productos', '⬇️'],
  whatsapp_click:     ['Consultó por WhatsApp', '💬'],
  outbound_click:     ['Salió del sitio', '↗️'],
  page_time:          ['Tiempo en la página', '⏱️'],
  geo:                ['Ubicación', '📍'],
  consult_list:       ['Armó una lista para consultar', '📝'],
  mail_click:         ['Entró desde un mail', '📧'],
};

/* Los eventos los manda el navegador de cada visitante, así que cualquiera puede inventar uno con lo que quiera adentro.
   Antes de usarlos se acomodan: solo tipos conocidos, textos cortos y cada dato con la forma que tiene que tener. */
const EV_NUM = ['seconds', 'scroll', 'results', 'cores', 'memory', 'count', 'batch'];
function limpiarEvento(e) {
  if (!e || !Object.prototype.hasOwnProperty.call(EV_LABEL, e.type)) return null;
  const id = v => (/^[\w-]{1,64}$/.test(v || '') && !(v in {}) ? v : 'anonimo');
  const cruda = e.meta && typeof e.meta === 'object' && !Array.isArray(e.meta) ? e.meta : {}, meta = {};
  Object.keys(cruda).slice(0, 40).forEach(k => {
    const v = cruda[k];
    if (k in {} || v == null) return;
    if (EV_NUM.includes(k)) { if (isFinite(v)) meta[k] = Number(v); }
    else if (typeof v === 'boolean') meta[k] = v;
    else if (k === 'ids' || k === 'products') meta[k] = Array.isArray(v) ? v.slice(0, 30).map(Number).filter(x => x > 0) : [];
    else if (typeof v !== 'object') meta[k] = String(v).slice(0, 200);
  });
  if (!/^[a-z]{2}$/i.test(meta.cc || '')) delete meta.cc;
  return Object.assign({}, e, { session_id: id(e.session_id), visitor_id: id(e.visitor_id), path: String(e.path || '').slice(0, 120), query: e.query == null ? null : String(e.query).slice(0, 200), product_id: Number(e.product_id) || null, meta });
}

const DEVICE_ICON = { mobile:'📱', desktop:'💻', tablet:'📲' };

// Código de país ISO-2 -> emoji de bandera.
function flag(cc) {
  if (!cc || cc.length !== 2) return '🏳️';
  return cc.toUpperCase().replace(/./g, c => String.fromCodePoint(127397 + c.charCodeAt(0)));
}

/** Cómo se llama una página de la web, a partir de su dirección. */
function nombrePagina(p) {
  const [a, b] = String(p || '').split('/'), T = { inicio: 'Inicio', producto: 'Fichas de productos', catalogo: 'Catálogo', guias: 'Guías' };
  return b && a === 'categoria' ? catLabel(b) : b && a === 'q' ? 'Guía del QR: ' + prodName(b) : b && (a === 'guias' || a === 'equipamiento') ? b.replace(/-/g, ' ').replace(/^./, x => x.toUpperCase()) : T[a] || (p ? a.replace(/-/g, ' ').replace(/^./, x => x.toUpperCase()) : '—');
}
function prodName(id) {
  const p = state.products.find(x => Number(x.id) === Number(id));
  return p ? p.name : ('Producto #' + id);
}
function prodImg(id) {
  const p = state.products.find(x => Number(x.id) === Number(id));
  return p ? p.img : '';
}
function fmtDur(sec) {
  sec = Math.round(sec || 0);
  if (sec < 60) return sec + 's';
  const m = Math.floor(sec / 60), s = sec % 60;
  if (m < 60) return m + 'm ' + (s ? s + 's' : '').trim();
  const h = Math.floor(m / 60);
  return h + 'h ' + (m % 60) + 'm';
}
function pct(n) { return (n * 100).toLocaleString('es-AR', { maximumFractionDigits: n >= 0.1 ? 0 : 1 }) + '%'; }

/** Los eventos entre dos momentos (el segundo no entra). La base los da de a mil: la primera tanda dice cuántos son y las demás se piden de a cuatro. */
async function statsFetch(desde, hasta, cap = 50000) {
  const PAGE = 1000;
  const tanda = async (n, contar) => {
    let q = sb.from('analytics_events')
      .select('id,created_at,session_id,visitor_id,type,path,product_id,query,meta', contar ? { count: 'exact' } : undefined)
      .lt('created_at', new Date(hasta).toISOString());
    if (desde) q = q.gte('created_at', new Date(desde).toISOString());
    const { data, error, count } = await q.order('created_at', { ascending: true }).order('id', { ascending: true }).range(n * PAGE, (n + 1) * PAGE - 1);
    if (error) throw error;
    return { data: data || [], count };
  };
  const primera = await tanda(0, true), tandas = [primera.data], cuantos = primera.count ?? cap;
  const total = Math.ceil(cuantos / PAGE), saltar = Math.max(0, Math.ceil((cuantos - cap) / PAGE));  // si son demasiados, quedan afuera los más viejos
  if (saltar) tandas.length = 0;
  for (let n = Math.max(1, saltar); n < total && primera.data.length === PAGE; n += 4) {
    const varias = await Promise.all(Array.from({ length: Math.min(4, total - n) }, (_, i) => tanda(n + i)));
    varias.forEach(x => tandas.push(x.data));
    if (varias[varias.length - 1].data.length < PAGE) break;
  }
  return tandas.flat().map(limpiarEvento).filter(Boolean);
}

/* Lo que ya se bajó queda guardado mientras el panel esté abierto: cambiar de período o volver a la solapa pide solo lo que falta.
   Los últimos dos minutos no se dan por vistos, por si el reloj de esta computadora está adelantado. */
const _statsEventos = new Map();   // id → evento
let _statsCubierto = [];           // tramos [desde, hasta] que ya están, en orden y sin pisarse
async function statsEventos(desde, hasta) {
  const faltan = [];
  let x = desde;
  for (const [a, b] of _statsCubierto) {
    if (b <= x || a >= hasta) continue;
    if (a > x) faltan.push([x, a]);
    x = Math.max(x, b);
  }
  if (x < hasta) faltan.push([x, hasta]);
  const firme = Date.now() - 120000;
  (await Promise.all(faltan.map(([a, b]) => statsFetch(a, b)))).forEach(l => l.forEach(e => _statsEventos.set(e.id, e)));
  _statsCubierto = _statsCubierto.concat(faltan.map(([a, b]) => [a, Math.min(b, firme)]).filter(([a, b]) => b > a)).sort((p, q) => p[0] - q[0])
    .reduce((l, [a, b]) => { const u = l[l.length - 1]; if (u && a <= u[1]) u[1] = Math.max(u[1], b); else l.push([a, b]); return l; }, []);
  const de = [];
  _statsEventos.forEach(e => { const t = Date.parse(e.created_at); if (t >= desde && t < hasta) de.push(e); });
  return de.sort((p, q) => Date.parse(p.created_at) - Date.parse(q.created_at));
}

function statsSetupMessage(msg) {
  return `<div style="text-align:center;padding:10px 0">
    <div style="font-size:2.2rem;margin-bottom:8px">📊</div>
    <div style="font-weight:800;font-size:1.05rem;margin-bottom:8px">Falta activar las estadísticas</div>
    <p style="color:var(--g700);max-width:560px;margin:0 auto 14px;line-height:1.5">
      Todavía no existe la tabla de eventos en Supabase. Corré una sola vez el archivo
      <code style="background:var(--g200);padding:2px 6px;border-radius:5px">db/schema.sql</code>
      en <strong>Supabase → SQL Editor</strong> y volvé a entrar. A partir de ahí se registra
      automáticamente todo lo que hacen los visitantes.
    </p>
    ${msg ? `<div style="color:var(--g500);font-size:.78rem">${esc(msg)}</div>` : ''}
  </div>`;
}

/** Qué días se miran y contra cuáles se comparan: siempre los mismos días para atrás, y si hoy no terminó, hasta esta misma hora. */
function statsVentana() {
  const ahora = Date.now(), hoy = Fechas.dia(ahora), p = _statsPeriodo, siempre = p.dias === null;
  const desde = siempre ? Fechas.dia(_statsPrimero || ahora) : p.dias ? Fechas.sumar(hoy, 1 - p.dias) : p.desde;
  const hasta = p.hasta || Fechas.sumar(hoy, 1), dias = Fechas.cuantos(desde, hasta), corte = Math.min(hasta, ahora);
  const antes = siempre ? null : Fechas.sumar(desde, -dias);
  return { hoy, siempre, desde, hasta, corte, dias, antes, antesCorte: antes === null ? null : antes + (corte - desde),
    compara: antes !== null && !!_statsPrimero && antes >= Fechas.dia(_statsPrimero), modo: dias === 1 ? 'hora' : dias > 130 ? 'semana' : 'dia' };
}

function pintarPeriodo() {
  const v = statsVentana(), esHoy = v.dias === 1 && v.desde === v.hoy, esAyer = v.dias === 1 && v.hasta === v.hoy;
  document.querySelectorAll('#stats-range .heat-pill').forEach(b => {
    const on = _statsPeriodo.dias !== undefined && (b.dataset.days ? Number(b.dataset.days) : null) === _statsPeriodo.dias;
    b.classList.toggle('active', on); b.setAttribute('aria-pressed', on);
  });
  $('stats-periodo').textContent = v.siempre ? (_statsPrimero ? `Desde el ${Fechas.conMes(v.desde)}` : 'Desde siempre')
    : (esHoy ? 'Hoy, ' : esAyer ? 'Ayer, ' : '') + (esHoy || esAyer ? Fechas.conDia(v.desde) : Fechas.nombre(v.desde, v.hasta));
  $('stats-compara').textContent = v.siempre ? 'Todo lo que se registró hasta ahora.'
    : _statsPrimero && !v.compara ? 'No hay datos anteriores para comparar.'  // al abrir todavía no se sabe: se escribe igual, así la página no se corre
    : esHoy ? 'Comparado con ayer hasta esta misma hora.'
    : v.dias === 1 ? `Comparado con el día anterior, ${Fechas.conDia(v.antes)}.`
    : `Comparado con los ${v.dias} días anteriores, ${Fechas.nombre(v.antes, v.desde).replace('Del', 'del')}.`;
  $('stats-antes').disabled = v.siempre || !!_statsPrimero && v.desde <= Fechas.dia(_statsPrimero);
  $('stats-despues').disabled = v.siempre || v.hasta > v.hoy;
}

/** Cambia de período. Si lo elegido son justo los últimos 7, 30 o 90 días (o hoy), queda marcado ese botón. */
function verPeriodo(p) {
  const manana = Fechas.sumar(Fechas.dia(Date.now()), 1);
  if (p.hasta) {
    p.hasta = Math.min(p.hasta, manana);
    const n = Fechas.cuantos(p.desde, p.hasta);
    if (p.hasta === manana && [1, 7, 30, 90].includes(n)) p = { dias: n };
  }
  _statsPeriodo = p;
  renderStats();
}
function moverPeriodo(sentido) {
  const v = statsVentana();
  verPeriodo({ desde: Fechas.sumar(v.desde, sentido * v.dias), hasta: Fechas.sumar(v.hasta, sentido * v.dias) });
}
async function elegirPeriodo() {
  const v = statsVentana(), r = await Fechas.elegir({ desde: v.siempre ? null : v.desde, hasta: v.siempre ? null : v.hasta, min: _statsPrimero, varios: !!_statsPeriodo.hasta && v.dias > 1, boton: $('stats-fecha') });
  if (r) verPeriodo(r);
}

/** Mientras llegan los datos por primera vez: la misma página, con el mismo tamaño, en gris. Así nada salta cuando aparecen. */
function statsEsqueleto() {
  const largos = [72, 54, 64, 46, 58, 40, 50, 36], sk = (w, c = '') => `<i class="sk ${c}" style="width:${w}%"></i>`;
  const filas = (n, foto) => largos.slice(0, n).map(w => `<div class="rank-row">${foto ? '<i class="sk sk-foto"></i>' : ''}<div class="rank-main">${sk(w)}${sk(100, 'sk-barra')}</div></div>`).join('');
  $('stats-kpis').innerHTML = largos.map(w => `<div class="es-kpi">${sk(w)}${sk(38, 'sk-num')}${sk(50)}</div>`).join('');
  if (!document.querySelector('.es-barras')) $('chart-timeline').insertAdjacentHTML('afterend', `<div class="es-barras" aria-hidden="true">${[62, 48, 74, 88, 40, 56, 34].map(h => `<i class="sk" style="height:${h}%"></i>`).join('')}</div>`);
  $('stats-funnel').innerHTML = filas(4);
  ['wa-products', 'top-products', 'never', 'ctr'].forEach(k => { $('stats-' + k).innerHTML = filas(5, true); });
  ['searches', 'searches-empty', 'cats', 'sources', 'devices', 'newret', 'regions', 'cities', 'countries', 'browsers', 'os', 'isp', 'sessions', 'pages', 'engagement'].forEach(k => { $('stats-' + k).innerHTML = filas(4); });
  $('stats-hours').innerHTML = $('stats-ips').innerHTML = sk(100, 'sk-alto');
}

async function renderStats() {
  const turno = ++_statsTurno, body = $('stats-body'), errBox = $('stats-error');
  const primeraVez = !_statsVista;
  errBox.hidden = true; body.hidden = false;
  pintarPeriodo();
  if (primeraVez) statsEsqueleto();
  body.classList.add(primeraVez ? 'primera' : 'cargando');
  body.setAttribute('aria-busy', 'true');
  try {
    const inicio = _statsPrimero ? null : sb.from('analytics_events').select('created_at').order('created_at', { ascending: true }).limit(1).then(({ data, error }) => {
      if (error) throw error;
      _statsPrimero = data && data[0] ? Date.parse(data[0].created_at) || null : null;
    });
    if (_statsPeriodo.dias === null) await inicio;  // "Siempre" necesita saber desde cuándo
    const v = statsVentana();
    const [bajados] = await Promise.all([statsEventos(v.antes ?? v.desde, v.corte), inicio]);
    if (turno !== _statsTurno) return;
    // de los robots que la web reconoce llega solo el aviso de salida (page_time): sin nada más no es una visita ni una persona
    const reales = new Set(bajados.filter(e => e.type !== 'page_time').map(e => e.session_id)), todos = bajados.filter(e => reales.has(e.session_id));
    v.compara = statsVentana().compara;  // recién ahora se sabe si había algo antes
    const cur = [], prev = [];
    todos.forEach(e => { const t = Date.parse(e.created_at); if (t >= v.desde) cur.push(e); else if (v.compara && t < v.antesCorte) prev.push(e); });
    pintarPeriodo();
    // cada visita cuenta en el día en que empezó, aunque siga después de medianoche
    const visitas = buildSessions(todos), empezo = s => Date.parse(s.start);
    computeAndRender(cur, prev, visitas.filter(s => empezo(s) >= v.desde), v.compara ? visitas.filter(s => empezo(s) < v.antesCorte) : [], v);
    body.classList.remove('primera', 'cargando');
    if (primeraVez) { body.classList.add('llega'); setTimeout(() => body.classList.remove('llega'), 700); }
    body.removeAttribute('aria-busy');
  } catch (err) {
    if (turno !== _statsTurno) return;
    body.classList.remove('primera', 'cargando');
    body.removeAttribute('aria-busy');
    body.hidden = true; errBox.hidden = false; _statsVista = null;
    const missing = /relation|does not exist|schema cache|42P01|Could not find the table/i.test(err.message || '');
    errBox.innerHTML = missing ? statsSetupMessage('') : `<div class="es-error"><strong>No se pudieron cargar las estadísticas</strong><p>Fijate si hay internet y probá de nuevo.</p><button type="button" class="btn-primary" onclick="renderStats()">Probar de nuevo</button><small>${esc(err.message || String(err))}</small></div>`;
  }
}

/** Agrupa por visita (los eventos vienen en orden), con el dispositivo, de dónde vino y desde qué lugar. Una visita termina con 30 minutos sin hacer
    nada: si después sigue en la misma pestaña, es otra. Una pestaña olvidada que por fin se cierra solo avisa cuánto estuvo abierta: eso no es volver. */
const VISITA_CORTE = 30 * 60000;
function buildSessions(events) {
  const ultima = new Map(), todas = [];
  for (const e of events) {
    let s = ultima.get(e.session_id);
    const pausa = !!s && Date.parse(e.created_at) - Date.parse(s.end) > VISITA_CORTE;
    if ((pausa || !s) && e.type === 'page_time') continue;
    if (pausa || !s) {
      s = { id: e.session_id, visitor: e.visitor_id, events: [], start: e.created_at, end: e.created_at, meta: s ? { ...s.meta, new_visitor: false } : {} };
      ultima.set(e.session_id, s); todas.push(s);
    }
    s.events.push(e);
    s.end = e.created_at;
    if (e.type === 'session_start') s.meta = Object.assign(s.meta, e.meta || {});
    if (e.type === 'geo') s.meta = Object.assign(s.meta, e.meta || {}); // país/provincia/ciudad/IP/ISP
    // fallback device desde pageview
    if (!s.meta.device && e.meta && e.meta.device) s.meta.device = e.meta.device;
  }
  return todas;
}

/* Los ocho números. `K` los saca todos juntos: para el período entero y para cada barra del gráfico. */
const convSessions = ss => ss.filter(s => s.events.some(e => e.type === 'whatsapp_click')).length;
function statsNumeros(events, ss) {
  const count = t => events.filter(e => e.type === t).length;
  const largas = ss.filter(s => s.events.length > 1).map(s => (new Date(s.end) - new Date(s.start)) / 1000);
  const seFueron = ss.filter(s => s.events.filter(e => e.type === 'pageview').length <= 1
    && !s.events.some(e => ['product_view', 'search', 'filter_category', 'filter_subcategory', 'whatsapp_click', 'load_more'].includes(e.type))).length;
  return {
    visitors: new Set(events.map(e => e.visitor_id).filter(Boolean)).size,
    sessions: ss.length,
    pageviews: count('pageview'),
    productViews: count('product_view'),
    searches: count('search'),
    wa: count('whatsapp_click'),
    conv: ss.length ? convSessions(ss) / ss.length : 0,
    dur: largas.length ? largas.reduce((a, b) => a + b, 0) / largas.length : 0,
    bounce: ss.length ? seFueron / ss.length : 0,
  };
}
const enteros = n => n.toLocaleString('es-AR');
const KPIS = [
  { k: 'wa', label: 'Consultas por WhatsApp', fmt: enteros, verde: true },
  { k: 'visitors', label: 'Personas', sub: 'entraron a la web', fmt: enteros },
  { k: 'productViews', label: 'Productos abiertos', fmt: enteros },
  { k: 'conv', label: 'Visitas que consultan', fmt: pct },
  { k: 'sessions', label: 'Visitas', sub: 'contando a los que vuelven', fmt: enteros },
  { k: 'searches', label: 'Búsquedas', fmt: enteros },
  { k: 'dur', label: 'Se quedan', sub: 'en promedio', fmt: fmtDur },
  { k: 'bounce', label: 'Se van enseguida', sub: 'sin mirar ningún producto', fmt: pct, invert: true },
];
/** "▲ 41% antes 116". En verde lo que mejora, aunque el número baje (Se van enseguida). */
function statsCambio(k, v, antes) {
  if (k.fmt(v) === k.fmt(antes)) return '<span class="es-cambio">igual que antes</span>';
  const d = antes ? (v - antes) / antes : 0, sube = v > antes, bien = k.invert ? !sube : sube;
  return `<span class="es-cambio ${bien ? 'bien' : 'mal'}">${sube ? '▲' : '▼'}${antes ? ` ${Math.abs(d * 100).toFixed(0)}%` : ''}</span><span class="es-antes">antes ${k.fmt(antes)}</span>`;
}

function computeAndRender(cur, prev, sessions, prevSessions, v) {
  // ---- Filtrar bots / tráfico de datacenters ----
  const botIds = new Set();
  sessions.concat(prevSessions).forEach(s => { if (isBotSession(s)) botIds.add(s.id); });
  _statsBotCount = sessions.filter(s => botIds.has(s.id)).length;
  if (!_statsShowBots && botIds.size) {
    cur = cur.filter(e => !botIds.has(e.session_id));
    prev = prev.filter(e => !botIds.has(e.session_id));
    sessions = sessions.filter(s => !botIds.has(s.id));
    prevSessions = prevSessions.filter(s => !botIds.has(s.id));
  }
  _statsCur = cur;
  updateBotNote();

  // ---- Números y gráfico ----
  const cK = statsNumeros(cur, sessions);
  const repartir = (events, ss, desde) => {
    const n = v.modo === 'hora' ? 24 : v.modo === 'semana' ? Math.ceil(v.dias / 7) : v.dias, l = Array.from({ length: n }, () => [[], []]);
    const cual = t => v.modo === 'hora' ? new Date(t).getHours() : Math.floor(Fechas.cuantos(desde, Fechas.dia(t)) / (v.modo === 'semana' ? 7 : 1));
    events.forEach(e => l[cual(e.created_at)]?.[0].push(e));
    ss.forEach(s => l[cual(s.start)]?.[1].push(s));
    return l.map(([e, s]) => statsNumeros(e, s));
  };
  _statsVista = { v, actual: cK, previo: v.compara ? statsNumeros(prev, prevSessions) : null, serie: repartir(cur, sessions, v.desde), seriePrevia: v.compara ? repartir(prev, prevSessions, v.antes) : null };
  pintarNumeros();
  renderTimeline();

  // ---- Funnel ----
  const engaged = sessions.filter(s => s.events.some(e => ['product_impression', 'product_view', 'search', 'filter_category', 'filter_subcategory', 'load_more'].includes(e.type))).length;
  const viewed = sessions.filter(s => s.events.some(e => e.type === 'product_view')).length;
  const converted = convSessions(sessions);
  const funnel = [
    { label: 'Entraron', v: sessions.length },
    { label: 'Miraron el catálogo', v: engaged },
    { label: 'Abrieron un producto', v: viewed },
    { label: 'Consultaron por WhatsApp', v: converted },
  ];
  const fTop = funnel[0].v || 1;
  $('stats-funnel').innerHTML = funnel.map((f, i) => {
    const w = Math.max((f.v / fTop) * 100, 1.5);
    const rate = i === 0 ? '' : (funnel[i - 1].v ? ` · ${((f.v / funnel[i - 1].v) * 100).toFixed(0)}% de los del paso anterior` : '');
    return `<div class="funnel-row">
      <div class="funnel-top"><span>${f.label}</span><strong>${f.v.toLocaleString('es-AR')}</strong></div>
      <div class="funnel-track"><div class="funnel-fill" style="width:0" data-w="${w}"></div></div>
      <div class="funnel-sub">${((f.v / fTop) * 100).toFixed(0)}% del total${rate}</div>
    </div>`;
  }).join('');
  requestAnimationFrame(() => $('stats-funnel').querySelectorAll('.funnel-fill').forEach((el, i) => { el.style.transitionDelay = (i * 60) + 'ms'; el.style.width = el.dataset.w + '%'; }));

  // ---- WhatsApp por producto ----
  const waByProd = groupCount(cur.filter(e => e.type === 'whatsapp_click' && e.product_id), e => e.product_id);
  renderRank('stats-wa-products', topN(waByProd, 8).map(([id, n]) => ({ label: prodName(id), value: n, img: prodImg(id), valTxt: n + (n === 1 ? ' consulta' : ' consultas') })), '#27AE60', 'Nadie consultó por un producto puntual todavía.');

  // ---- Productos más vistos ----
  const viewsByProd = groupCount(cur.filter(e => e.type === 'product_view' && e.product_id), e => e.product_id);
  renderRank('stats-top-products', topN(viewsByProd, 10).map(([id, n]) => ({ label: prodName(id), value: n, img: prodImg(id), valTxt: n + (n === 1 ? ' vista' : ' vistas') })), STC[0], 'Sin vistas de producto en el período.');

  // ---- Nunca vistos ----
  const viewedSet = new Set(Object.keys(viewsByProd).map(Number));
  const never = state.products.filter(p => !viewedSet.has(Number(p.id)));
  $('stats-never').innerHTML = never.length
    ? `<div class="never-count">${never.length} de ${state.products.length} productos</div>` +
      never.slice(0, 40).map(p => `<div class="mini-row"><img src="${esc(mini(p.img, 120))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'"><span>${esc(p.name)}</span></div>`).join('') +
      (never.length > 40 ? `<div class="stats-more">+${never.length - 40} más</div>` : '')
    : `<div class="empty">Todos los productos se abrieron al menos una vez.</div>`;

  // ---- CTR (impresiones vs vistas) ----
  const imprByProd = groupCount(cur.filter(e => e.type === 'product_impression' && e.product_id), e => e.product_id);
  const ctrRows = Object.keys(imprByProd).map(id => {
    const impr = imprByProd[id], v = viewsByProd[id] || 0;
    return { id: Number(id), impr, v, ctr: impr ? v / impr : 0 };
  }).filter(r => r.impr >= 2).sort((a, b) => b.impr - a.impr).slice(0, 14);
  $('stats-ctr').innerHTML = ctrRows.length
    ? ctrRows.map(r => {
        const w = Math.max(r.ctr * 100, 1);
        return `<div class="rank-row">
          <img src="${esc(mini(prodImg(r.id), 120))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">
          <div class="rank-main">
            <div class="rank-label">${esc(prodName(r.id))}</div>
            <div class="rank-track"><div class="rank-fill" style="width:0;background:#2E86DE" data-w="${w}"></div></div>
          </div>
          <div class="rank-val">${(r.ctr * 100).toFixed(0)}%<span class="rank-val-sub">${r.v}/${r.impr}</span></div>
        </div>`;
      }).join('')
    : '<div class="empty">Todavía no hay datos suficientes. Se juntan solos a medida que la gente ve el catálogo.</div>';
  animateFills('stats-ctr');

  // ---- Búsquedas (contadas por VISITANTE único, colapsando el tipeo progresivo) ----
  const searchEvents = cur.filter(e => e.type === 'search' && e.query && e.query.trim());
  // Mínimo de resultados por término (para detectar "sin resultados")
  const resByNorm = Object.create(null);
  searchEvents.forEach(e => {
    const n = e.query.trim().toLowerCase();
    const r = e.meta && e.meta.results != null ? Number(e.meta.results) : null;
    if (r != null) resByNorm[n] = Math.min(resByNorm[n] == null ? Infinity : resByNorm[n], r);
  });
  // Por sesión, descartar los términos que son prefijo de otro más largo del mismo
  // visitante (es la misma persona tipeando: "lap" "lape" "laper" -> "laper…").
  const bySess = Object.create(null);
  searchEvents.forEach(e => { (bySess[e.session_id] = bySess[e.session_id] || []).push(e); });
  const byNorm = new Map(); // norm -> {q, visitors:Set, sessions:Set, minResults}
  for (const sid in bySess) {
    const evs = bySess[sid];
    const norms = [...new Set(evs.map(e => e.query.trim().toLowerCase()))];
    const kept = norms.filter(n => !norms.some(o => o !== n && o.startsWith(n) && o.length > n.length));
    kept.forEach(n => {
      const ev = evs.find(e => e.query.trim().toLowerCase() === n);
      let o = byNorm.get(n);
      if (!o) { o = { norm: n, q: ev.query.trim(), visitors: new Set(), sessions: new Set(), minResults: resByNorm[n] == null ? Infinity : resByNorm[n] }; byNorm.set(n, o); }
      o.visitors.add(ev.visitor_id);
      o.sessions.add(sid);
    });
  }
  const queries = [...byNorm.values()].sort((a, b) => b.visitors.size - a.visitors.size || b.sessions.size - a.sessions.size);
  const vtxt = v => v + (v === 1 ? ' visitante' : ' visitantes');
  renderSearchRank('stats-searches', queries.slice(0, 15).map(o => ({ norm: o.norm, label: '“' + o.q + '”', value: o.visitors.size, valTxt: vtxt(o.visitors.size) })), '#8E44AD', 'Nadie usó el buscador todavía.');
  const empties = queries.filter(o => o.minResults === 0).sort((a, b) => b.visitors.size - a.visitors.size);
  renderSearchRank('stats-searches-empty', empties.slice(0, 15).map(o => ({ norm: o.norm, label: '“' + o.q + '”', value: o.visitors.size, valTxt: vtxt(o.visitors.size) })), '#E74C3C', 'Todos encontraron lo que buscaban.');

  // ---- Categorías, de dónde llegan, con qué entran, nuevos y recurrentes ----
  const catFilters = groupCount(cur.filter(e => e.type === 'filter_category' && e.meta && e.meta.cat && e.meta.cat !== 'all'), e => e.meta.cat);
  renderRank('stats-cats', topN(catFilters, 8).map(([k, n]) => ({ label: catLabel(k), value: n, valTxt: n + (n === 1 ? ' vez' : ' veces') })), STC[0], 'Nadie eligió una categoría en este período.');

  const srcBySession = groupCount(sessions.filter(s => s.meta.source), s => s.meta.source);
  renderRank('stats-sources', topN(srcBySession, 8).map(([k, n]) => ({ label: Fechas.mayuscula(k), value: n, valTxt: pct(n / sessions.length) })), STC[0], 'Sin visitas en este período.');

  const devBySession = groupCount(sessions.filter(s => s.meta.device), s => s.meta.device);
  renderReparto('stats-devices', topN(devBySession, 3).map(([k, n]) => [({ mobile: 'Celular', desktop: 'Computadora', tablet: 'Tablet' }[k] || k), n]));

  let nuevos = 0, recurrentes = 0;
  sessions.forEach(s => { if (s.meta.new_visitor === true) nuevos++; else if (s.meta.new_visitor === false) recurrentes++; });
  renderReparto('stats-newret', [['Primera vez', nuevos], ['Ya habían entrado', recurrentes]]);

  // ---- Navegadores / SO ----
  const brBySession = groupCount(sessions.filter(s => s.meta.browser), s => s.meta.browser);
  renderRank('stats-browsers', topN(brBySession, 6).map(([k, n]) => ({ label: k, value: n, valTxt: n + '' })), STC[2], 'Sin datos aún.');
  const osBySession = groupCount(sessions.filter(s => s.meta.os), s => s.meta.os);
  renderRank('stats-os', topN(osBySession, 6).map(([k, n]) => ({ label: k, value: n, valTxt: n + '' })), STC[3], 'Sin datos aún.');

  // ---- Heatmap hora x día (de un solo día ya lo dice el gráfico) ----
  $('stats-hours-card').hidden = v.dias === 1;
  if (v.dias > 1) renderHoursHeat(sessions);

  // ---- Páginas ----
  const pages = groupCount(cur.filter(e => e.type === 'pageview'), e => nombrePagina(e.path));
  renderRank('stats-pages', topN(pages, 8).map(([k, n]) => ({ label: k, value: n, valTxt: n + (n === 1 ? ' vista' : ' vistas') })), STC[9], 'Sin vistas.');

  // ---- Enganche ----
  const pageTimes = cur.filter(e => e.type === 'page_time' && e.meta && !(e.meta.seconds * 1000 > VISITA_CORTE));  // sin las pestañas olvidadas
  const avgSecs = pageTimes.length ? pageTimes.reduce((a, e) => a + (Number(e.meta.seconds) || 0), 0) / pageTimes.length : 0;
  const scrolls = pageTimes.filter(e => e.meta.scroll != null);
  const avgScroll = scrolls.length ? scrolls.reduce((a, e) => a + Number(e.meta.scroll), 0) / scrolls.length : 0;
  const ppS = sessions.length ? cK.pageviews / sessions.length : 0;
  $('stats-engagement').innerHTML = [
    { label: 'Tiempo en la web', v: fmtDur(cK.dur) },
    { label: 'Páginas que miran', v: ppS.toFixed(1) },
    { label: 'Tiempo en cada página', v: fmtDur(avgSecs) },
    { label: 'Cuánto bajan en la página', v: avgScroll.toFixed(0) + '%' },
  ].map(r => `<div class="eng-row"><span>${r.label}</span><strong>${r.v}</strong></div>`).join('');

  // ---- Geografía ----
  renderGeo(sessions);

  // ---- Explorador de recorridos ----
  renderSessionExplorer(sessions, v.dias === 1);

  // Respetar tarjetas que el admin haya ocultado
  applyHiddenStatsCards();
}

function renderGeo(sessions) {
  const geoS = sessions.filter(s => s.meta && (s.meta.cc || s.meta.country || s.meta.ip));

  // Países (con bandera)
  const byCountry = Object.create(null);
  geoS.forEach(s => { const k = s.meta.country || s.meta.cc; if (!k) return; (byCountry[k] = byCountry[k] || { n: 0, cc: s.meta.cc }).n++; });
  renderRank('stats-countries',
    Object.entries(byCountry).sort((a, b) => b[1].n - a[1].n).slice(0, 10).map(([name, o]) => ({ label: flag(o.cc) + '  ' + name, value: o.n, valTxt: o.n + (o.n === 1 ? ' visita' : ' visitas') })),
    STC[0], 'Todavía no hay datos de ubicación. Se cargan con cada visita nueva.');

  // Provincias / regiones
  const byRegion = groupCount(geoS.filter(s => s.meta.region), s => s.meta.region);
  renderRank('stats-regions', topN(byRegion, 12).map(([k, n]) => ({ label: k, value: n, valTxt: n + '' })), STC[2], 'Sin datos de provincia aún.');

  // Ciudades
  const byCity = groupCount(geoS.filter(s => s.meta.city), s => s.meta.city);
  renderRank('stats-cities', topN(byCity, 12).map(([k, n]) => ({ label: k, value: n, valTxt: n + '' })), STC[3], 'Sin datos de ciudad aún.');

  // Operadores / ISP
  const byIsp = groupCount(geoS.filter(s => s.meta.isp), s => s.meta.isp);
  renderRank('stats-isp', topN(byIsp, 10).map(([k, n]) => ({ label: k, value: n, valTxt: n + '' })), STC[4], 'Sin datos de operador aún.');

  // Direcciones IP (tabla): visitas por IP, ubicación y última vez
  const ipMap = new Map();
  geoS.filter(s => s.meta.ip).forEach(s => {
    let o = ipMap.get(s.meta.ip);
    if (!o) { o = { ip: s.meta.ip, n: 0, last: s.start, cc: s.meta.cc, city: s.meta.city, country: s.meta.country, isp: s.meta.isp }; ipMap.set(s.meta.ip, o); }
    o.n++;
    if (s.start > o.last) o.last = s.start;
  });
  const ips = [...ipMap.values()].sort((a, b) => b.n - a.n).slice(0, 25);
  $('stats-ips').innerHTML = ips.length
    ? `<table class="ip-table"><thead><tr><th>IP</th><th>Ubicación</th><th>Operador</th><th class="ip-num">Visitas</th><th>Última</th></tr></thead><tbody>` +
      ips.map(o => `<tr>
        <td class="ip-addr">${esc(o.ip)}</td>
        <td>${flag(o.cc)} ${esc([o.city, o.country].filter(Boolean).join(', ') || '—')}</td>
        <td class="ip-isp">${esc(o.isp || '—')}</td>
        <td class="ip-num">${o.n}</td>
        <td class="ip-when">${esc(relativeTime(o.last))}</td>
      </tr>`).join('') + '</tbody></table>'
    : '<div class="empty">Todavía no se registraron IPs. Aparecen con cada visita nueva.</div>';
}

/* --- helpers de agregación / render --- */
function groupCount(arr, keyFn) { const o = Object.create(null); for (const x of arr) { const k = keyFn(x); if (k == null) continue; o[k] = (o[k] || 0) + 1; } return o; }
function topN(obj, n) { return Object.entries(obj).sort((a, b) => b[1] - a[1]).slice(0, n); }

function renderRank(id, items, color, emptyMsg) {
  const el = $(id);
  if (!items.length) { el.innerHTML = `<div class="empty">${emptyMsg || 'Sin datos.'}</div>`; return; }
  const max = Math.max(...items.map(i => i.value), 1);
  el.innerHTML = items.map(it => {
    const w = Math.max((it.value / max) * 100, 2);
    return `<div class="rank-row">
      ${it.img != null ? `<img src="${esc(mini(it.img, 120))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">` : ''}
      <div class="rank-main">
        <div class="rank-label">${esc(it.label)}</div>
        <div class="rank-track"><div class="rank-fill" style="width:0;background:${color}" data-w="${w}"></div></div>
      </div>
      <div class="rank-val">${esc(it.valTxt != null ? it.valTxt : it.value)}</div>
    </div>`;
  }).join('');
  animateFills(id);
}
function animateFills(id) {
  requestAnimationFrame(() => $(id).querySelectorAll('.rank-fill').forEach((el, i) => { el.style.transitionDelay = (i * 30) + 'ms'; el.style.width = el.dataset.w + '%'; }));
}

// Igual que renderRank pero con una "✕" por fila para borrar búsquedas basura.
function renderSearchRank(id, items, color, emptyMsg) {
  const el = $(id);
  if (!items.length) { el.innerHTML = `<div class="empty">${emptyMsg || 'Sin datos.'}</div>`; return; }
  const max = Math.max(...items.map(i => i.value), 1);
  el.innerHTML = items.map(it => {
    const w = Math.max((it.value / max) * 100, 2);
    return `<div class="rank-row">
      <div class="rank-main">
        <div class="rank-label">${esc(it.label)}</div>
        <div class="rank-track"><div class="rank-fill" style="width:0;background:${color}" data-w="${w}"></div></div>
      </div>
      <div class="rank-val">${esc(it.valTxt != null ? it.valTxt : it.value)}</div>
      <button type="button" class="row-del" data-norm="${esc(it.norm)}" title="Borrar esta búsqueda (es ruido)">✕</button>
    </div>`;
  }).join('');
  animateFills(id);
}

// Borra de la base TODOS los eventos de esa búsqueda (y el tipeo que llevó a
// ella en la misma visita). Requiere la política de DELETE en Supabase.
async function deleteSearchTerm(norm) {
  if (norm == null) return;
  if (!confirm(`¿Borrar la búsqueda “${norm}” de las estadísticas?\n\nSe elimina de la base y no se puede deshacer.`)) return;

  // Sesiones donde aparece ese término; borramos ese término y sus prefijos
  // (el tipeo progresivo) dentro de esas mismas sesiones.
  const hitSessions = new Set(_statsCur
    .filter(e => e.type === 'search' && e.query && e.query.trim().toLowerCase() === norm)
    .map(e => e.session_id));
  const ids = _statsCur.filter(e => {
    if (e.type !== 'search' || !e.query || e.id == null) return false;
    const n = e.query.trim().toLowerCase();
    if (n === norm) return true;
    return norm.startsWith(n) && hitSessions.has(e.session_id);
  }).map(e => e.id);

  if (!ids.length) { toast('No se encontró esa búsqueda.', true); return; }

  const { error } = await sb.from('analytics_events').delete().in('id', ids);
  if (error) {
    toast('No se pudo borrar. Falta el permiso en Supabase (ver db/schema.sql).', true);
    return;
  }
  toast(`Búsqueda “${norm}” borrada (${ids.length} evento${ids.length === 1 ? '' : 's'}).`);
  ids.forEach(id => _statsEventos.delete(id));
  renderStats();
}

/** Una barra partida en dos o tres, para lo que entre todos suma el total. */
function renderReparto(id, entradas) {
  const total = entradas.reduce((a, e) => a + e[1], 0), con = entradas.filter(e => e[1]);
  $(id).innerHTML = !total ? '<div class="empty">Sin visitas en este período.</div>'
    : `<div class="es-reparto" aria-hidden="true">${con.map(([, n]) => `<i style="flex:${n}"></i>`).join('')}</div><ul class="es-partes">${con.map(([k, n]) => `<li><i></i><span>${esc(k)}</span><b>${pct(n / total)}</b><small>${enteros(n)}</small></li>`).join('')}</ul>`;
}

function pintarNumeros() {
  const { actual, previo } = _statsVista;
  $('stats-kpis').innerHTML = KPIS.map(k => `<button type="button" class="es-kpi${k.verde ? ' verde' : ''}" data-k="${k.k}" aria-pressed="${k.k === _statsMetrica}">
      <span class="es-que">${k.label}</span><strong>${k.fmt(actual[k.k])}</strong>${previo ? `<span class="es-dif">${statsCambio(k, actual[k.k], previo[k.k])}</span>` : ''}${k.sub ? `<small>${k.sub}</small>` : ''}
    </button>`).join('');
}

/** El número elegido, barra por barra, con el período anterior en gris. */
function renderTimeline() {
  const cv = $('chart-timeline'), { v, serie, seriePrevia } = _statsVista, k = KPIS.find(x => x.k === _statsMetrica);
  const cada = { hora: 'hora', dia: 'día', semana: 'semana' }[v.modo], paso = v.modo === 'semana' ? 7 : 1;
  const cuando = (base, i) => v.modo === 'hora' ? base : Fechas.sumar(base, i * paso);
  const hora = v.corte < v.hasta ? new Date(v.corte).getHours() : 23;
  const corto = t => Fechas.escribir(t, { day: 'numeric', month: 'numeric' });
  const titulo = (base, i) => v.modo === 'hora' ? `De ${i} a ${i + 1} h` : v.modo === 'dia' ? Fechas.mayuscula(Fechas.conDia(cuando(base, i))) : `Semana del ${Fechas.conMes(cuando(base, i))}`;
  $('stats-serie-t').textContent = `${k.label} por ${cada}`;
  $('stats-serie-s').textContent = (seriePrevia ? 'En gris, el período anterior. ' : '') + (v.modo === 'hora' ? '' : `Tocá una barra para ver ${v.modo === 'dia' ? 'ese día' : 'esa semana'}.`);
  const datos = serie.map((x, i) => v.modo === 'hora' && i > hora ? null : x[k.k]);
  cv.setAttribute('aria-label', `${k.label} por ${cada}: ${datos.map((n, i) => n ? `${titulo(v.desde, i)}, ${k.fmt(n)}` : '').filter(Boolean).slice(0, 40).join('; ') || 'nada en este período'}`);
  if (!window.Chart) return;
  const color = k.verde ? '#3aa568' : '#F47B20', sombra = k.verde ? '#2b8752' : '#d9640c';
  const labels = serie.map((_, i) => v.modo === 'hora' ? i + ' h' : v.dias <= 7 ? `${Fechas.escribir(cuando(v.desde, i), { weekday: 'short' })} ${new Date(cuando(v.desde, i)).getDate()}` : corto(cuando(v.desde, i)));
  const barra = { type: 'bar', borderRadius: 4, maxBarThickness: 44, categoryPercentage: .78, barPercentage: .94 };
  const datasets = [{ ...barra, data: datos, backgroundColor: color, hoverBackgroundColor: sombra, order: 2 }], previos = (seriePrevia || []).map(x => x[k.k]);
  if (seriePrevia) datasets.push(serie.length > 31 ? { type: 'line', data: previos, borderColor: '#8f8f8f', borderWidth: 1.5, pointRadius: 0, pointHoverRadius: 4, pointBackgroundColor: '#8f8f8f', order: 1 }  // con tantos días, otra barra no entra
    : { ...barra, data: previos, backgroundColor: '#dedede', hoverBackgroundColor: '#cbcbcb', order: 3 });
  const tocable = v.modo !== 'hora';
  const options = {
    responsive: true, maintainAspectRatio: false, animation: matchMedia('(prefers-reduced-motion: reduce)').matches ? false : { duration: 420, easing: 'easeOutQuart' }, interaction: { mode: 'index', intersect: false },
    onHover: (e, toca) => { cv.style.cursor = tocable && toca.length ? 'pointer' : ''; },
    onClick: (e, toca) => { if (tocable && toca.length) { const d = cuando(v.desde, toca[0].index); verPeriodo({ desde: d, hasta: Math.min(Fechas.sumar(d, paso), v.hasta) }); } },
    plugins: { legend: { display: false }, tooltip: { displayColors: false, backgroundColor: '#16181c', padding: 12, cornerRadius: 10, titleFont: { size: 13 }, bodyFont: { size: 13 },
      callbacks: { title: l => titulo(v.desde, l[0].dataIndex), label: x => x.datasetIndex ? `Antes: ${k.fmt(x.raw)}${v.modo === 'hora' ? '' : ` (${corto(cuando(v.antes, x.dataIndex))})`}` : `${k.label}: ${k.fmt(x.raw)}` } } },
    scales: { y: { beginAtZero: true, border: { display: false }, grid: { color: '#efefef' }, ticks: { maxTicksLimit: 5, padding: 8, callback: n => k.fmt === enteros ? (Number.isInteger(n) ? enteros(n) : null) : k.fmt(n) } },
      x: { border: { display: false }, grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 14 } } },
  };
  if (_statsGrafico) { _statsGrafico.data = { labels, datasets }; _statsGrafico.options = options; _statsGrafico.update(); }
  else _statsGrafico = new Chart(cv, { type: 'bar', data: { labels, datasets }, options });
}

function renderHoursHeat(sessions) {
  const days = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'];
  const grid = Array.from({ length: 7 }, () => new Array(24).fill(0));
  sessions.forEach(s => { const d = new Date(s.start); const day = (d.getDay() + 6) % 7; grid[day][d.getHours()]++; });
  const max = Math.max(1, ...grid.flat());
  const hourTicks = [0, 3, 6, 9, 12, 15, 18, 21];
  let html = '<div class="heat-grid">';
  html += '<div class="heat-corner"></div>';
  for (let h = 0; h < 24; h++) html += `<div class="heat-htick">${hourTicks.includes(h) ? h + 'h' : ''}</div>`;
  for (let d = 0; d < 7; d++) {
    html += `<div class="heat-dlabel">${days[d]}</div>`;
    for (let h = 0; h < 24; h++) {
      const v = grid[d][h];
      const op = v ? (0.14 + (v / max) * 0.86).toFixed(2) : 0;
      html += `<div class="heat-cell" title="${days[d]} ${h}:00 — ${v} sesion${v === 1 ? '' : 'es'}" style="background:${v ? `rgba(244,123,32,${op})` : '#f0f0f0'}"></div>`;
    }
  }
  html += '</div>';
  $('stats-hours').innerHTML = sessions.length ? html : '<div class="empty">Sin sesiones en el período.</div>';
}

const hhmmss = (iso) => new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });

// Arma el recorrido "legible": colapsa las impresiones consecutivas
// ("vio productos en el catálogo") en una sola línea con desglose, y deja las
// aperturas reales ("abrió") y demás acciones como líneas propias.
function buildReadableTimeline(events) {
  const ordered = events.slice().sort((a, b) => new Date(a.created_at) - new Date(b.created_at));
  const openedIds = new Set(ordered.filter(e => e.type === 'product_view' && e.product_id).map(e => Number(e.product_id)));
  const rows = [];
  let run = null;
  const flushRun = () => {
    if (!run) return;
    const ids = [...new Set(run.ids)];
    rows.push({ kind: 'impr', ids, time: run.time });
    run = null;
  };
  for (const e of ordered) {
    if (e.type === 'geo' || e.type === 'session_start') continue;
    if (e.type === 'product_impression') {
      if (!run) run = { ids: [], time: e.created_at };
      if (e.product_id) run.ids.push(Number(e.product_id));
      run.lastTime = e.created_at;
      continue;
    }
    flushRun();
    rows.push({ kind: 'event', e });
  }
  flushRun();
  return { rows, openedIds };
}

function renderSessionExplorer(sessions, unDia) {
  const el = $('stats-sessions');
  const sorted = [...sessions].sort((a, b) => new Date(b.start) - new Date(a.start)).slice(0, 50);
  if (!sorted.length) { el.innerHTML = '<div class="empty">Sin sesiones en el período.</div>'; return; }
  el.innerHTML = sorted.map((s) => {
    const dur = (new Date(s.end) - new Date(s.start)) / 1000;
    const converted = s.events.some(e => e.type === 'whatsapp_click');
    const seen = new Set(s.events.filter(e => e.type === 'product_impression' && e.product_id).map(e => Number(e.product_id)));
    const opened = new Set(s.events.filter(e => e.type === 'product_view' && e.product_id).map(e => Number(e.product_id)));
    const dev = DEVICE_ICON[s.meta.device] || '🌐';
    const src = s.meta.source || '—';
    const m = s.meta || {};
    const place = [m.city, m.region, m.country].filter(Boolean).join(', ');
    const geoTxt = (m.cc || place) ? `${flag(m.cc)} ${esc(place || m.country || '')}` : '';
    const techBits = [
      m.browser, m.os,
      m.cores ? m.cores + ' núcleos' : null,
      m.memory ? m.memory + ' GB RAM' : null,
      m.conn ? m.conn.toUpperCase() : null,
      m.screen, m.isp,
      m.ip ? 'IP ' + m.ip : null,
    ].filter(Boolean).map(esc).join(' · ');

    // Métricas claras: cuántos productos vio vs. cuántos abrió
    const metricBits = [];
    if (seen.size) metricBits.push(`👁️ ${seen.size} vistos`);
    if (opened.size) metricBits.push(`🔍 ${opened.size} abiertos`);
    metricBits.push(fmtDur(dur));

    const { rows, openedIds } = buildReadableTimeline(s.events);

    const timelineHTML = rows.map(r => {
      if (r.kind === 'impr') {
        const n = r.ids.length;
        if (!n) return '';
        const openedInGroup = r.ids.filter(id => openedIds.has(id)).length;
        const tail = openedInGroup
          ? ` · abrió ${openedInGroup}`
          : ' · <i>no abrió ninguno</i>';
        const breakdown = r.ids.map(id => {
          const op = openedIds.has(id);
          return `<div class="bd-row">${op ? '🔍' : '👁️'} ${esc(prodName(id))}${op ? ' <em>(lo abrió)</em>' : ''}</div>`;
        }).join('');
        return `<div class="tl-item tl-group">
            <span class="tl-ic">👁️</span>
            <span class="tl-lab">Vio <b>${n} producto${n === 1 ? '' : 's'}</b> en el catálogo${tail}
              <button type="button" class="tl-toggle" onclick="toggleBreakdown(this)">ver desglose ▾</button></span>
            <span class="tl-time">${hhmmss(r.time)}</span>
          </div>
          <div class="tl-breakdown" style="display:none">${breakdown}</div>`;
      }
      const e = r.e;
      const [lab, ic] = EV_LABEL[e.type] || ['Otra acción', '•'];
      let detail = '';
      if (e.type === 'product_view' || e.type === 'whatsapp_click') { if (e.product_id) detail = prodName(e.product_id); }
      else if (e.type === 'search') detail = '“' + (e.query || '') + '”' + (e.meta && e.meta.results != null ? ` (${e.meta.results} result.)` : '');
      else if (e.type === 'filter_category') detail = catLabel(e.meta && e.meta.cat);
      else if (e.type === 'filter_subcategory') detail = subLabel(e.meta && e.meta.subcat);
      else if (e.type === 'outbound_click') detail = e.meta && e.meta.to || '';
      else if (e.type === 'page_time') detail = `${e.meta.seconds || 0}s · scroll ${e.meta.scroll || 0}%`;
      else if (e.type === 'pageview') detail = nombrePagina(e.path);
      return `<div class="tl-item"><span class="tl-ic">${ic}</span><span class="tl-lab">${lab}${detail ? ` <b>${esc(detail)}</b>` : ''}</span><span class="tl-time">${hhmmss(e.created_at)}</span></div>`;
    }).join('');

    return `<div class="sess">
      <button class="sess-head" onclick="toggleSession(this)">
        <span class="sess-caret">▸</span>
        <span class="sess-dev">${dev}</span>
        <span class="sess-when">${unDia ? new Date(s.start).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' }) + ' h' : relativeTime(s.start)}</span>
        ${geoTxt ? `<span class="sess-geo">${geoTxt}</span>` : ''}
        <span class="sess-src">${esc(src)}</span>
        <span class="sess-metrics">${metricBits.join(' · ')}</span>
        ${converted ? '<span class="sess-conv">💬 Consultó</span>' : ''}
      </button>
      <div class="sess-timeline" style="display:none">
        ${techBits ? `<div class="sess-detail">${techBits}</div>` : ''}
        ${timelineHTML}
      </div>
    </div>`;
  }).join('');
}
/* ---- Ocultar / mostrar tarjetas de estadísticas (persistente) ---- */
function getHiddenStatsCards() {
  try { return new Set(JSON.parse(localStorage.getItem('eb_stats_hidden') || '[]')); } catch (_) { return new Set(); }
}
function applyHiddenStatsCards() {
  const hidden = getHiddenStatsCards();
  document.querySelectorAll('.stats-card[data-hideable]').forEach(card => {
    const on = hidden.has(card.id);
    card.classList.toggle('is-collapsed', on);
    const btn = card.querySelector('.stats-hide');
    if (btn) btn.textContent = on ? 'Mostrar' : 'Ocultar';
  });
}
function toggleStatsCard(id) {
  const set = getHiddenStatsCards();
  if (set.has(id)) set.delete(id); else set.add(id);
  try { localStorage.setItem('eb_stats_hidden', JSON.stringify([...set])); } catch (_) {}
  applyHiddenStatsCards();
}

function toggleBreakdown(btn) {
  const item = btn.closest('.tl-item');
  const bd = item && item.nextElementSibling;
  if (!bd || !bd.classList.contains('tl-breakdown')) return;
  const open = bd.style.display !== 'none';
  bd.style.display = open ? 'none' : 'block';
  btn.textContent = open ? 'ver desglose ▾' : 'ocultar ▴';
}
function toggleSession(btn) {
  const tl = btn.nextElementSibling;
  const open = tl.style.display !== 'none';
  tl.style.display = open ? 'none' : 'block';
  btn.querySelector('.sess-caret').textContent = open ? '▸' : '▾';
  btn.classList.toggle('open', !open);
}

/* ---------- INIT ---------- */
/* =====================================================================
   📧 MAIL — visitas que llegaron desde los mails de prospección.
   El prospector manda links normales del sitio con ?m=<empresa-id>&c=<campaña>.
   analytics.js los registra como eventos 'mail_click'. Acá se cuentan y se
   cruzan con lo que esa persona hizo después (qué productos vio, si consultó por WA).
   ===================================================================== */
let _mailDays = 30;
let _mailLoading = false;

function mailLeadLabel(lead) {
  const s = String(lead || '').replace(/-\d+$/, '').replace(/[-_]+/g, ' ').trim();
  return s ? s.replace(/\b\w/g, c => c.toUpperCase()) : String(lead || '—');
}

/** Qué hizo cada empresa que entró desde un mail. Se sigue a la persona (el código al azar de su navegador) y no a la visita: si abre otra pestaña o vuelve
    otro día y ahí consulta, también cuenta. Cada cosa va al último mail que había tocado. Los toques seguidos, en el mismo minuto, son una sola consulta:
    «Enviar por WhatsApp» anota dos. `clicks` y `despues` vienen del más viejo al más nuevo. */
function delMail(clicks, despues) {
  const esConsulta = e => e.type === 'whatsapp_click' || e.type === 'consult_list', ms = e => new Date(e.created_at).getTime();
  // los antivirus abren los links de los mails desde un centro de datos, pero no tocan los botones de la web
  const persona = new Set(despues.filter(e => esConsulta(e) && e.meta.where !== 'mail').map(e => e.visitor_id));
  const robot = new Set(despues.filter(e => e.type === 'geo' && BOT_ISP_RE.test(e.meta.isp || '') && !persona.has(e.visitor_id)).map(e => e.session_id));
  const real = clicks.filter(c => !robot.has(c.session_id)), de = Object.create(null), vio = [], consultas = [], ultima = Object.create(null);
  real.forEach(c => (de[c.visitor_id] = de[c.visitor_id] || []).push(c));
  despues.forEach(e => {
    const suyos = de[e.visitor_id] || [], click = suyos.filter(c => ms(c) <= ms(e)).pop() || suyos.find(c => c.session_id === e.session_id);
    if (!click || robot.has(e.session_id)) return;
    if (e.type === 'product_view') vio.push({ click, id: e.product_id });
    if (!esConsulta(e)) return;
    const ids = [e.product_id, ...(e.meta.products || e.meta.ids || [])].filter(Boolean).map(String), mail = e.meta.where === 'mail';
    let x = ultima[e.visitor_id];
    if (!x || x.mail !== mail || ms(e) - x.fin > 60000) consultas.push(x = ultima[e.visitor_id] = { click, at: e.created_at, mail, ids: [] });
    x.fin = ms(e); x.ids = [...new Set([...x.ids, ...ids])];
  });
  return { real, vio, consultas };
}

async function renderMailStats() {
  if (_mailLoading || !sb) return;
  _mailLoading = true;
  const body = $('mail-body'), loading = $('mail-loading');
  loading.style.display = '';
  try {
    const since = _mailDays ? new Date(Date.now() - _mailDays * DAY_MS).toISOString() : null;
    // la base los da de a mil
    const todos = async pedir => {
      const l = [];
      for (;;) {
        const { data, error } = await pedir(sb.from('analytics_events').select('id,created_at,session_id,visitor_id,type,product_id,meta')).order('created_at').order('id').range(l.length, l.length + 999);
        if (error) throw error;
        l.push(...data);
        if (data.length < 1000) return l.map(limpiarEvento).filter(Boolean);
      }
    };
    const clicks = await todos(q => since ? q.eq('type', 'mail_click').gte('created_at', since) : q.eq('type', 'mail_click'));
    // lo que hicieron después esas personas: en esa visita, en otra pestaña o cuando volvieron
    const quienes = [...new Set(clicks.map(c => c.visitor_id))].filter(v => v !== 'anonimo'), despues = [];
    for (let i = 0; i < quienes.length; i += 100)
      despues.push(...await todos(q => q.in('visitor_id', quienes.slice(i, i + 100)).gte('created_at', new Date(new Date(clicks[0].created_at) - 60000).toISOString()).in('type', ['product_view', 'whatsapp_click', 'consult_list', 'geo'])));
    const { real, vio, consultas } = delMail(clicks, despues), bots = clicks.length - real.length;

    const leads = Object.create(null), prods = Object.create(null);
    real.forEach(c => {
      const l = (c.meta && c.meta.lead) || '—';
      leads[l] = (leads[l] || 0) + 1;
      if (c.product_id) prods[c.product_id] = (prods[c.product_id] || 0) + 1;
    });
    const waLeads = Object.create(null), waProds = Object.create(null);
    consultas.forEach(x => {
      const l = x.click.meta.lead || '—'; waLeads[l] = (waLeads[l] || 0) + 1;
      x.ids.forEach(id => { waProds[id] = (waProds[id] || 0) + 1; });
    });
    const enElMail = consultas.filter(x => x.mail).length;

    const kpis = [
      ['Veces que entraron', real.length],
      ['Empresas', Object.keys(leads).length],
      ['Productos vistos', vio.length],
      ['Consultaron desde la web', consultas.length - enElMail, true],
      ['Consultaron desde el mail', enElMail, true],
      ['Empresas que consultaron', real.length ? `${Object.keys(waLeads).length} de ${Object.keys(leads).length}` : '—'],
    ];
    $('mail-kpis').innerHTML = kpis.map(([l, v, hot]) =>
      `<div class="kpi${hot && v ? ' kpi-hot' : ''}"><div class="kpi-label">${esc(l)}</div><div class="kpi-val">${esc(typeof v === 'number' ? v.toLocaleString('es-AR') : v)}</div></div>`).join('')
      + (bots ? `<div class="check-hint" style="grid-column:1/-1">No se cuentan ${bots} entrada${bots === 1 ? '' : 's'} automática${bots === 1 ? '' : 's'} de los antivirus de mail.</div>` : '');

    const pmap = Object.fromEntries(state.products.map(p => [String(p.id), p]));
    renderRank('mail-leads', Object.entries(leads).sort((a, b) => b[1] - a[1]).slice(0, 25)
      .map(([l, v]) => ({ label: mailLeadLabel(l), value: v })), '#F47B20', 'Todavía nadie entró desde un mail.');
    renderRank('mail-products', Object.entries(prods).sort((a, b) => b[1] - a[1]).slice(0, 25)
      .map(([id, v]) => ({ label: pmap[id] ? pmap[id].name : 'Producto #' + id, img: pmap[id] ? pmap[id].img || '' : '', value: v })), '#2E86DE', 'Sin clicks a productos todavía.');

    renderRank('mail-wa-leads', Object.entries(waLeads).sort((a, b) => b[1] - a[1]).slice(0, 25)
      .map(([l, v]) => ({ label: mailLeadLabel(l), value: v })), '#27AE60', 'Todavía nadie consultó desde un mail.');
    renderRank('mail-wa-products', Object.entries(waProds).sort((a, b) => b[1] - a[1]).slice(0, 25)
      .map(([id, v]) => ({ label: pmap[id] ? pmap[id].name : 'Producto #' + id, img: pmap[id] ? pmap[id].img || '' : '', value: v })), '#27AE60', 'Sin consultas por producto todavía.');

    const nombreDe = id => pmap[id] ? pmap[id].name : 'Producto #' + id, dia = t => new Date(t).toLocaleDateString('es-AR', { day: 'numeric', month: 'numeric' });
    const rows = real.slice(-60).reverse().map(c => {
      const views = new Set(vio.filter(x => x.click === c).map(x => x.id)).size;
      const geo = (despues.find(e => e.type === 'geo' && e.session_id === c.session_id) || {}).meta || {};
      const hizo = consultas.filter(x => x.click === c).map(x => `<div class="mail-consulto"><strong>Consultó desde ${x.mail ? 'el mail' : 'la web'}${dia(x.at) === dia(c.created_at) ? '' : ' el ' + dia(x.at)}</strong>${x.ids.length ? `<div class="check-hint">${x.ids.slice(0, 3).map(id => esc(nombreDe(id))).join(' · ')}${x.ids.length > 3 ? ` y ${x.ids.length - 3} más` : ''}</div>` : ''}</div>`).join('');
      const p = c.product_id ? pmap[String(c.product_id)] : null;
      return `<tr>
        <td>${esc(fullTimestamp(c.created_at))}</td>
        <td><strong>${esc(mailLeadLabel(c.meta && c.meta.lead))}</strong>${c.meta && c.meta.campaign ? `<div class="check-hint">${esc(c.meta.campaign)}</div>` : ''}</td>
        <td>${c.meta.action === 'whatsapp' ? 'WhatsApp, desde el mail' : p ? esc(p.name) : esc(nombrePagina(c.meta.landing))}</td>
        <td${geo.city || geo.region ? '' : ' class="sin"'}>${esc([geo.city, geo.region].filter(Boolean).join(', ') || '—')}</td>
        <td>${views ? `Vio ${nProd(views)}` : hizo ? '' : '—'}${hizo}</td>
      </tr>`;
    }).join('');
    $('mail-recent').innerHTML = rows
      ? `<table><thead><tr><th>Cuándo</th><th>Empresa</th><th>Entró a</th><th>Desde</th><th>Después</th></tr></thead><tbody>${rows}</tbody></table>`
      : '<div class="empty">Todavía no hay clicks desde los mails en este período.</div>';

    body.style.display = '';
  } catch (err) {
    console.error(err);
    body.style.display = 'none';
    loading.textContent = 'No se pudieron cargar las estadísticas de mail: ' + (err.message || err);
    _mailLoading = false;
    return;
  }
  loading.style.display = 'none';
  _mailLoading = false;
}

/* ---------- EN EL CELULAR: barra de abajo, menú y botón Atrás ---------- */
function marcarBarra(tab) {
  let hay = false;
  document.querySelectorAll('#barra [data-ir]').forEach(b => { const si = b.dataset.ir === tab; hay = hay || si; b.classList.toggle('on', si); b.toggleAttribute('aria-current', si); });
  $('barra-mas').classList.toggle('on', !hay);
}
function abrirMenu(si) {
  $('menu').classList.toggle('abierta', si); $('velo').hidden = !si;
  $('barra-mas').setAttribute('aria-expanded', String(si)); document.body.classList.toggle('con-menu', si);
}
const ANTES = { destacados: 'portada', catalogo: 'orden' };  // pestañas que cambiaron: los links guardados siguen andando
const pestana = k => /^[a-z]+$/.test(k || '') && document.querySelector(`.admin-tabs .tab[data-tab="${ANTES[k] || k}"]`);
function initCelular() {
  document.querySelectorAll('#barra [data-ir]').forEach(b => b.addEventListener('click', () => {
    if (b.classList.contains('on') && !$('menu').classList.contains('abierta')) return void window.scrollTo({ top: 0, behavior: 'smooth' });  // ya estás ahí: vuelve arriba
    pestana(b.dataset.ir).click();
  }));
  $('barra-mas').addEventListener('click', () => abrirMenu(!$('menu').classList.contains('abierta')));
  $('velo').addEventListener('click', () => abrirMenu(false));
  document.addEventListener('keydown', e => { if (e.key === 'Escape') abrirMenu(false); });
  // el menú y las ventanas también se cierran deslizando para abajo
  let y0 = null;
  $('menu').addEventListener('touchstart', e => { y0 = $('menu').scrollTop <= 0 ? e.touches[0].clientY : null; }, { passive: true });
  $('menu').addEventListener('touchend', e => { if (y0 !== null && e.changedTouches[0].clientY - y0 > 70) abrirMenu(false); y0 = null; }, { passive: true });
  // Atrás: primero cierra lo que esté abierto; si no hay nada, vuelve a la pantalla anterior
  window.addEventListener('popstate', () => {
    if ($('admin-view').style.display === 'none') return;
    const activa = document.querySelector('.admin-tabs .tab.active')?.dataset.tab, pr = [...document.querySelectorAll('.pr-modal-bg')].pop(), chat = document.querySelector('#guia-c:not([hidden])'), op = document.querySelector('.pr-menu[open]');
    const cerrar = _responder ? () => _responder('seguir') : $('menu').classList.contains('abierta') ? () => abrirMenu(false) : $('modal').style.display === 'flex' ? cerrarModal : $('escaner').open ? Escaner.cerrar : $('li-hoja').open ? Limpiar.cerrar : $('ve-hoja').open ? Ventas.cerrarHoja : $('st-hoja').open ? Stock.cerrarHoja : pr ? () => pr.querySelector('.pr-x')?.click() : chat ? () => $('guia-x').click() : op ? () => op.removeAttribute('open') : null;
    if (cerrar) { cerrar(); history.pushState(null, '', '#' + activa); return; }
    const t = pestana(location.hash.slice(1)) || document.querySelector('.admin-tabs .tab');
    if (t && !t.classList.contains('active')) t.click();
  });
}

document.addEventListener('DOMContentLoaded', () => {
  initAuth();
  initCelular();
  $('login-form').addEventListener('submit', doLogin);
  initEntrada();
  $('modal-form').addEventListener('submit', e => e.preventDefault());
  $('logout-btn').addEventListener('click', doLogout);

  document.querySelector('.admin-tabs').addEventListener('click', async e => {
    const t = e.target.closest('.tab'); if (!t) return;
    const de = tabActiva();
    if (CAMBIOS[de]?.hay()) {
      abrirMenu(false);
      if (de === t.dataset.tab) return;
      if (!await puedeSalir(CAMBIOS[de])) { if (location.hash !== '#' + de) history.pushState(null, '', '#' + de); return; }
    }
    document.querySelectorAll('.tab').forEach(x => x.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(x => x.classList.remove('active'));
    t.classList.add('active');
    $('tab-' + t.dataset.tab).classList.add('active');
    window.scrollTo(0, 0); abrirMenu(false); marcarBarra(t.dataset.tab);
    if (location.hash !== '#' + t.dataset.tab) history.pushState(null, '', '#' + t.dataset.tab);
    if (t.dataset.tab === 'portada')    renderPortada();
    if (t.dataset.tab === 'orden')      renderOrder();
    if (t.dataset.tab === 'estadisticas') renderStats();
    if (t.dataset.tab === 'banner')     renderBannerTab();
    if (t.dataset.tab === 'mail')       renderMailStats();
    if (t.dataset.tab === 'compra' && window.Compras) Compras.abrir();
    if (t.dataset.tab === 'prospeccion' && window.PRGate) PRGate.open();
    if (t.dataset.tab === 'usuarios') Usuarios.abrir();
    if (t.dataset.tab === 'stock') Stock.abrir();
    if (t.dataset.tab === 'etiquetas') Etiquetas.abrir();
    if (t.dataset.tab === 'pedidos') Pedidos.abrir();
    if (t.dataset.tab === 'ventas') Ventas.abrir();
    if (t.dataset.tab === 'resumenes') Control.abrirResumenes();
    if (t.dataset.tab === 'sorpresa') Control.abrirSorpresa();
    pintarGuardar();
  });

  // Estadísticas: rango de tiempo + refrescar
  if (window.Chart) {
    Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
    Chart.defaults.color = '#555';
  }
  $('stats-range').addEventListener('click', e => { const b = e.target.closest('.heat-pill'); if (b) verPeriodo({ dias: b.dataset.days ? Number(b.dataset.days) : null }); });
  $('stats-refresh').addEventListener('click', renderStats);
  $('stats-antes').addEventListener('click', () => moverPeriodo(-1));
  $('stats-despues').addEventListener('click', () => moverPeriodo(1));
  $('stats-fecha').addEventListener('click', elegirPeriodo);
  $('stats-kpis').addEventListener('click', e => {
    const b = e.target.closest('[data-k]'); if (!b || !_statsVista) return;
    _statsMetrica = b.dataset.k;
    $('stats-kpis').querySelectorAll('[data-k]').forEach(x => x.setAttribute('aria-pressed', x === b));
    renderTimeline();
  });
  document.querySelectorAll('#mail-range .heat-pill').forEach(pill => {
    pill.addEventListener('click', () => {
      document.querySelectorAll('#mail-range .heat-pill').forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      _mailDays = pill.dataset.days ? parseInt(pill.dataset.days) : null;
      renderMailStats();
    });
  });
  $('mail-refresh')?.addEventListener('click', renderMailStats);
  // Borrar una búsqueda basura desde su "✕"
  document.addEventListener('click', e => {
    const b = e.target.closest('.row-del');
    if (b && b.dataset.norm != null) deleteSearchTerm(b.dataset.norm);
  });

  $('product-search').addEventListener('input', e => { state.psearch = e.target.value; renderProducts(); });
  $('product-cat')?.addEventListener('change', e => { state.pcat = e.target.value; renderProducts(); });
  $('product-pills')?.addEventListener('click', e => { const b = e.target.closest('[data-f]'); if (b) { state.pfiltro = b.dataset.f; renderProducts(); } });
  $('stats-partes')?.addEventListener('click', e => {
    const b = e.target.closest('[data-parte]'); if (!b) return;
    $('stats-partes').querySelectorAll('button').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-selected', x === b); });
    document.querySelectorAll('#stats-body > [data-parte]').forEach(x => { x.hidden = x.dataset.parte !== b.dataset.parte; });
  });
  $('product-sort')?.addEventListener('change', e => { state.psort = e.target.value; renderProducts(); });
  $('cat-search')?.addEventListener('input', e => { state.catsearch = e.target.value; renderCats(); });
  $('subcat-search')?.addEventListener('input', e => { state.scsearch = e.target.value; renderSubcats(); });
  $('subcat-cat-filter')?.addEventListener('change', e => { state.sccat = e.target.value; renderSubcats(); });
  $('portada-search').addEventListener('input', renderPortadaFotos);
  $('guardar-si').addEventListener('click', guardarAhora);
  $('guardar-no').addEventListener('click', () => { CAMBIOS[tabActiva()].descartar(); pintarGuardar(); toast('Cambios descartados'); });
  $('sin-guardar').addEventListener('click', e => { const b = e.target.closest('[data-que]'); if (b && _responder) _responder(b.dataset.que); });
  $('sin-guardar').addEventListener('cancel', e => { e.preventDefault(); _responder?.('seguir'); });  // Escape
  window.addEventListener('beforeunload', e => { if (yo && (formCambio() || CAMBIOS[tabActiva()]?.hay())) { e.preventDefault(); e.returnValue = ''; } });
  ['input', 'change', 'click'].forEach(ev => $('modal').addEventListener(ev, () => setTimeout(pintarModal)));
  new MutationObserver(pintarModal).observe($('modal-form'), { childList: true, subtree: true, attributes: true, attributeFilter: ['value'] });  // fotos que terminan de subir
  $('order-context')?.addEventListener('change', e => { state.orderCtx = e.target.value; renderOrder(); });
  $('order-search')?.addEventListener('input', e => { state.ordersearch = e.target.value; renderOrder(); });
  initOrderDnD();
  $('banner-text')?.addEventListener('input', updateBannerPreview);
  $('banner-active')?.addEventListener('change', updateBannerPreview);
  $('new-product-btn').addEventListener('click', newProduct);
  $('import-products-btn').addEventListener('click', importProducts);
  $('new-cat-btn').addEventListener('click', newCat);
  $('new-subcat-btn').addEventListener('click', newSubcat);

  $('modal-x').addEventListener('click', cerrarModal);
  $('modal-cancel').addEventListener('click', cerrarModal);
  $('modal-save').addEventListener('click', () => saveHandler && saveHandler());
  $('modal').addEventListener('click', e => { if (e.target === $('modal')) cerrarModal(); });
});
