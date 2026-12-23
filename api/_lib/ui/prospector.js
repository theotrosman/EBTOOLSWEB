/* ===== PROSPECCIÓN — interfaz =====
   Se entrega desde /api/prospector?a=ui SOLO con un token válido (PIN correcto).
   Corre dentro del panel: recibe PR = { root, call, logout, device }. */
'use strict';
const { root, call, logout } = PR;

// ---------------------------------------------------------------- utilidades
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const $ = (sel, el) => (el || root).querySelector(sel);
const $$ = (sel, el) => Array.from((el || root).querySelectorAll(sel));
const fmtN = n => Number(n || 0).toLocaleString('es-AR');
const fmtDate = iso => { if (!iso) return '—'; const d = new Date(iso); return isNaN(d) ? '—' : d.toLocaleString('es-AR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }); };
const ago = iso => { if (!iso) return '—'; const s = (Date.now() - new Date(iso)) / 1000; if (s < 60) return 'recién'; if (s < 3600) return Math.round(s / 60) + ' min'; if (s < 86400) return Math.round(s / 3600) + ' h'; return Math.round(s / 86400) + ' d'; };

const STATUS = {
  nuevo: ['Nuevo', 'gray'], enriquecido: ['Web leída', 'gray'], analizado: ['Analizado', 'blue'], borrador: ['Con borrador', 'violet'],
  contactado: ['Contactado', 'orange'], respondio: ['Respondió', 'green'], compro: ['Cliente: ya compró', 'green'], baja: ['Pidió baja', 'red'], descartado: ['Descartado', 'gray'], prueba: ['Prueba', 'gray'],
};
const TIPO = { cliente: ['Cliente potencial', 'green'], competidor: ['Competidor', 'red'], descartar: ['No sirve', 'gray'] };
const ESTADO_MAIL = { borrador: ['Borrador', 'violet'], aprobado: ['Aprobado', 'blue'], enviado: ['Enviado', 'green'], error: ['Error', 'red'], cancelado: ['Cancelado', 'gray'], prueba: ['Prueba', 'gray'] };
const badge = (map, k) => { const v = map[k]; return v ? `<span class="pr-badge ${v[1]}">${v[0]}</span>` : `<span class="pr-badge gray">${esc(k || 'Sin analizar')}</span>`; };
const scoreBar = s => s == null ? '<span class="pr-muted">—</span>' :
  `<div class="pr-score"><div class="pr-score-track"><div style="width:${Math.max(2, s)}%;background:${s >= 70 ? '#27ae60' : s >= 45 ? '#F47B20' : '#bbb'}"></div></div><b>${s}</b></div>`;

function toast(msg, kind) {
  let box = $('#pr-toasts');
  const t = document.createElement('div');
  t.className = 'pr-toast ' + (kind || '');
  t.textContent = msg;
  box.appendChild(t);
  setTimeout(() => t.classList.add('out'), kind === 'err' ? 6000 : 3200);
  setTimeout(() => t.remove(), kind === 'err' ? 6500 : 3700);
}

// ---------- "Estoy trabajando": todo pedido al servidor se ve ----------
// Barra finita arriba en todos; el botón que lo disparó queda girando; y los que tardan muestran qué se está haciendo.
const ACT = {
  suggest: 'La IA está pensando las búsquedas', draft_now: 'La IA está escribiendo el mail', email_regen: 'La IA está reescribiendo el mail',
  analyze_now: 'La IA está analizando la empresa', report: 'La IA está armando el informe', sim_generate: 'La IA está armando la prueba',
  sim_analyze_url: 'Leyendo la web y analizándola con IA', sim_reply: 'La IA está escribiendo la respuesta', email_send: 'Enviando el mail',
  email_test: 'Enviando el mail', mail_custom: 'Enviando el mail', mail_report: 'Revisando tu Gmail', mail_test: 'Probando la conexión del mail', check_replies: 'Buscando respuestas en tu casilla',
  autopilot_run: 'Preparando los envíos', harvest_now: 'Preparando la búsqueda', search_start: 'Preparando la búsqueda', page_import: 'Preparando la lectura',
  registro: 'Trayendo el registro', registro_anotar: 'Anotando', registro_verificar: 'Comparando cada renglón con tu Gmail', registro_export: 'Armando el archivo', rubros: 'Trayendo los rubros', rubro_agregar: 'La IA está pensando cómo encontrarlos', rubro_cambiar: 'Guardando', filtro_corregir: 'Guardando lo que me enseñaste', contacto: 'Buscando su mail y teléfono en Google y en la web', contactos_buscar: 'Preparando la búsqueda de contactos', leads_bulk: 'Aplicando los cambios', leads_export: 'Armando el archivo', settings_save: 'Guardando los ajustes', lead_add: 'Guardando el cliente',
  email_update: 'Guardando el mail', stats: 'Calculando las estadísticas', board: 'Trayendo las tarjetas', leads: 'Trayendo las empresas', lead: 'Abriendo la empresa',
};
const W = { list: [], btn: null, t: 0, timer: null };
function work(a) {
  const now = performance.now();
  const w = { a, t: now, btn: W.btn && now - W.t < 80 ? W.btn : null };
  if (w.btn) w.btn.classList.add('is-busy');
  W.list.push(w); paintWork();
  return () => {
    W.list = W.list.filter(x => x !== w);
    if (w.btn && !W.list.some(x => x.btn === w.btn)) w.btn.classList.remove('is-busy');
    paintWork();
  };
}
function paintWork() {
  clearTimeout(W.timer);
  const top = $('#pr-topbar'), box = $('#pr-work'); if (!top) return;
  top.hidden = !W.list.length;
  const w = W.list.find(x => ACT[x.a]), ms = w ? performance.now() - w.t : 0;
  box.hidden = !w || ms < 700;
  if (!w) return;
  const sec = Math.floor(ms / 1000), lb = $('#pr-work-l');
  if (lb.textContent !== ACT[w.a]) lb.textContent = ACT[w.a];
  $('#pr-work-s').textContent = sec < 15 ? `${sec} s` : `${sec} s · sigue trabajando, puede tardar hasta un minuto`;
  W.timer = setTimeout(paintWork, ms < 700 ? 710 - ms : 1000 - (ms % 1000) + 5);
}
// Datos que pide una sección para dibujarse. Si mientras tanto se pasó a otra, la respuesta se descarta:
// antes la sección vieja terminaba de cargar y pisaba a la nueva.
const READS = new Set(['stats', 'emails', 'competitors', 'searches', 'sim_history', 'log', 'leads', 'board']);
const still = nav => (nav === S.nav ? undefined : new Promise(() => {}));
async function api(a, body, quiet) {
  const done = a === 'status' || a === 'contacts_import' || a === 'import' ? null : work(a);  // esos tienen su propia barra o son de fondo
  const nav = READS.has(a) ? S.nav : null;
  try {
    const r = await call(a, body);
    if (nav === null || nav === S.nav) return r;
  } catch (e) {
    if (nav === null || nav === S.nav) { if (!quiet) toast(e.message, 'err'); throw e; }
  } finally { if (done) done(); }
  return still(nav);
}

const loadingHTML = t => `<div class="pr-loading"><i class="pr-spin"></i>${esc(t)}</div>`;
function skel(kind) {
  const many = (n, h) => Array(n).fill(h).join('');
  const body = kind === 'cards' ? many(6, '<i class="pr-sk card"></i>')
    : kind === 'rows' ? `<div class="pr-card">${many(7, '<div class="pr-sk-row"><i class="pr-sk"></i><i class="pr-sk"></i><i class="pr-sk"></i></div>')}</div>`
    : `<div class="pr-kpis">${many(4, '<i class="pr-sk kpi"></i>')}</div><i class="pr-sk block"></i><i class="pr-sk block"></i>`;
  return kind === 'cards' ? body : `<div class="pr-skel" role="status" aria-label="Cargando">${body}</div>`;
}

function pagerHTML(page, total, per, word) {
  const pages = Math.ceil(total / per);
  if (pages < 2) return `<div class="pr-pager-i">${fmtN(total)} ${word}${total === 1 ? '' : 's'}</div>`;
  const nums = [...new Set([1, page - 1, page, page + 1, pages])].filter(n => n >= 1 && n <= pages);
  let prev = 0, mid = '';
  for (const n of nums) {
    if (n - prev > 1) mid += '<span class="gap">…</span>';
    mid += `<button data-pg="${n}" class="n${n === page ? ' on' : ''}" ${n === page ? 'aria-current="page"' : ''} aria-label="Página ${n}">${n}</button>`; prev = n;
  }
  return `<div class="pr-pager-b"><button data-pg="${page - 1}" class="nav" ${page <= 1 ? 'disabled' : ''} aria-label="Página anterior">←<span> Anterior</span></button>${mid}
    <button data-pg="${page + 1}" class="nav" ${page >= pages ? 'disabled' : ''} aria-label="Página siguiente"><span>Siguiente </span>→</button></div>
    <div class="pr-pager-i"><b>${fmtN((page - 1) * per + 1)} a ${fmtN(Math.min(total, page * per))}</b> de ${fmtN(total)} ${word}s</div>`;
}

function modal(title, html, { wide, onClose } = {}) {
  const wrap = document.createElement('div');
  wrap.className = 'pr-modal-bg';
  wrap.innerHTML = `<div class="pr-modal${wide ? ' wide' : ''}" role="dialog" aria-label="${esc(title)}">
    <div class="pr-modal-head"><h3>${esc(title)}</h3><button class="pr-x" aria-label="Cerrar">✕</button></div>
    <div class="pr-modal-body">${html}</div></div>`;
  let locked = false;  // mientras guarda, que un toque afuera no la cierre
  const close = () => { if (locked) return; wrap.remove(); document.removeEventListener('keydown', onEsc); onClose && onClose(); };
  const onEsc = e => { if (e.key === 'Escape') close(); };
  wrap.addEventListener('click', e => { if (e.target === wrap) close(); });
  wrap.querySelector('.pr-x').addEventListener('click', close);
  document.addEventListener('keydown', onEsc);
  (root.querySelector('.pr') || root).appendChild(wrap);
  return { el: wrap.querySelector('.pr-modal-body'), close, title(t) { wrap.querySelector('h3').textContent = t; }, lock(v) { locked = v; wrap.querySelector('.pr-x').hidden = v; } };
}

function confirmBox(title, text, okLabel, danger) {
  return new Promise(res => {
    const m = modal(title, `<p class="pr-p">${text}</p><div class="pr-row end"><button class="pr-btn ghost" data-r="0">Cancelar</button><button class="pr-btn ${danger ? 'danger' : ''}" data-r="1">${esc(okLabel || 'Confirmar')}</button></div>`,
      { onClose: () => res(false) });
    m.el.querySelectorAll('[data-r]').forEach(b => b.addEventListener('click', () => { res(b.dataset.r === '1'); m.close(); }));
  });
}

function md(src) {
  const lines = String(src || '').split('\n'); let out = '', inList = false, table = [];
  const inline = t => esc(t).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>');
  const flushTable = () => {
    if (!table.length) return;
    const rows = table.filter(r => !/^\|?\s*:?-+/.test(r.replace(/\|/g, '').trim() ? r : '-')).map(r => r.replace(/^\||\|$/g, '').split('|').map(c => c.trim()));
    const clean = rows.filter(r => !r.every(c => /^:?-{2,}:?$/.test(c)));
    out += '<div class="pr-table-wrap"><table class="pr-table"><thead><tr>' + (clean[0] || []).map(c => `<th>${inline(c)}</th>`).join('') + '</tr></thead><tbody>' +
      clean.slice(1).map(r => '<tr>' + r.map(c => `<td>${inline(c)}</td>`).join('') + '</tr>').join('') + '</tbody></table></div>';
    table = [];
  };
  for (const l of lines) {
    if (/^\s*\|/.test(l)) { table.push(l); continue; } else flushTable();
    if (/^\s*[-*] /.test(l)) { if (!inList) { out += '<ul>'; inList = true; } out += `<li>${inline(l.replace(/^\s*[-*] /, ''))}</li>`; continue; }
    if (inList) { out += '</ul>'; inList = false; }
    if (/^\s*\d+\. /.test(l)) { out += `<p class="pr-li">${inline(l)}</p>`; continue; }
    if (/^### /.test(l)) out += `<h5>${inline(l.slice(4))}</h5>`;
    else if (/^## /.test(l)) out += `<h4>${inline(l.slice(3))}</h4>`;
    else if (/^# /.test(l)) out += `<h4>${inline(l.slice(2))}</h4>`;
    else if (l.trim()) out += `<p>${inline(l)}</p>`;
  }
  flushTable(); if (inList) out += '</ul>';
  return out;
}

function download(name, text, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type: type || 'text/plain' }));
  a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

function chips(id, values, placeholder) {
  return `<div class="pr-chips-input" id="${id}">${values.map(v => `<span class="pr-chip">${esc(v)}<button type="button" aria-label="Quitar">✕</button></span>`).join('')}
    <input type="text" placeholder="${esc(placeholder || 'Agregar y Enter')}"></div>`;
}
function bindChips(id) {
  const box = $('#' + id); if (!box) return;
  const input = box.querySelector('input');
  box.addEventListener('click', e => { if (e.target.tagName === 'BUTTON') e.target.parentElement.remove(); else input.focus(); });
  input.addEventListener('keydown', e => {
    if ((e.key === 'Enter' || e.key === ',') && input.value.trim()) {
      e.preventDefault();
      input.insertAdjacentHTML('beforebegin', `<span class="pr-chip">${esc(input.value.trim())}<button type="button" aria-label="Quitar">✕</button></span>`);
      input.value = '';
    } else if (e.key === 'Backspace' && !input.value) { const last = input.previousElementSibling; if (last) last.remove(); }
  });
}
const chipValues = id => $$('#' + id + ' .pr-chip').map(c => c.firstChild.textContent.trim()).filter(Boolean)
  .concat(($('#' + id + ' input') || {}).value ? [$('#' + id + ' input').value.trim()] : []);

// ---------------------------------------------------------------- estado
const S = {
  nav: 0, view: 'inicio', status: null, products: [],
  leads: { sort: 'score', page: 1, tipo: '', status: '', q: '', min_score: '', con_mail: false, search_id: '' },
  sel: new Set(), mailsFilter: 'borrador', statsDays: 30, suggestion: null,
};
const prodById = id => S.products.find(p => String(p.id) === String(id));

const NAV = [
  ['inicio', 'Inicio'], ['whatsapp', 'WhatsApp'], ['agenda', 'Agenda de clientes'], ['buscar', 'Buscar'], ['empresas', 'Empresas'], ['competencia', 'Competencia'],
  ['mails', 'Mails'], ['registro', 'Registro'], ['simulador', 'Simulador'], ['estadisticas', 'Estadísticas'], ['ajustes', 'Ajustes'],
];

root.innerHTML = `
<div class="pr">
  <header class="pr-top">
    <div>
      <div class="pr-brand">Prospección</div>
      <div class="pr-muted sm">Buscá clientes por rubro, analizalos con IA, mirá la competencia y contactalos.</div>
    </div>
    <div class="pr-top-right"><button class="pr-botchip" id="pr-botchip" hidden></button><div class="pr-keys" id="pr-keys"></div><button class="pr-btn ghost sm" id="pr-logout">Salir de prospección</button></div>
  </header>
  <nav class="pr-nav" id="pr-nav">${NAV.map(([k, l]) => `<button data-v="${k}">${l}<span class="pr-nav-n" data-n="${k}"></span></button>`).join('')}</nav>
  <div class="pr-queue" id="pr-queue" hidden><div class="pr-spin"></div><div class="pr-queue-m"><span id="pr-queue-txt">Procesando…</span><div class="pr-load-bar sm"><i id="pr-queue-bar"></i></div></div><button class="pr-btn ghost sm" id="pr-queue-stop">Pausar</button></div>
  <main id="pr-view" class="pr-view"></main>
  <div id="pr-toasts" class="pr-toasts"></div>
  <div class="pr-topbar" id="pr-topbar" hidden><i></i></div>
  <div class="pr-work" id="pr-work" hidden><i class="pr-spin"></i><div><b id="pr-work-l" role="status"></b><small id="pr-work-s"></small></div></div>
</div>`;
$('.pr').addEventListener('click', e => { W.btn = e.target.closest('.pr-btn'); W.t = performance.now(); }, true);
$('#pr-logout').addEventListener('click', () => logout(false));
$('#pr-nav').addEventListener('click', e => { const b = e.target.closest('button[data-v]'); if (b) go(b.dataset.v); });

function go(v) {
  S.view = v;
  $$('#pr-nav button').forEach(b => b.classList.toggle('active', b.dataset.v === v));
  $('#pr-view').innerHTML = v === 'agenda' ? `<div class="pr-bcards">${skel('cards')}</div>` : skel(['empresas', 'mails', 'competencia'].includes(v) ? 'rows' : 'blocks');
  rerender(v);
}
/** Lo que el bot aconseja en cada pantalla (lo muestra js/guia.js). Primero lo que conviene hacer ahora; después, cómo se usa. */
function guiar(v) {
  const st = S.status || {}, c = st.counts || {}, env = ((st.settings || {}).envio) || {}, wa = WA.d ? WA.d.lista.length : st.whatsapp || 0, gratis = st.busquedas_gratis;
  const n = (x, s, p) => `${fmtN(x)} ${x === 1 ? s : p}`;
  const X = {
    inicio: [
      c.respondio && { t: `${n(c.respondio, 'empresa respondió', 'empresas respondieron')}. Empezá el día por ahí: son las que más ganas tienen de comprar.`, ver: '[data-v=agenda]', tocar: 1, boton: 'Ir a la Agenda' },
      wa && { t: `Hay ${n(wa, 'WhatsApp listo', 'WhatsApp listos')} para mandar. Ya los escribí, vos solo los mandás.`, ver: '[data-v=whatsapp]', tocar: 1, boton: 'Ver los WhatsApp' },
      st.features && st.features.mail && !env.activo && { t: 'La campaña está apagada, así que no estoy mandando mails. Se prende desde acá.', ver: '[data-c=prender]' },
      { t: 'Acá arriba te cuento qué estoy haciendo, y en el diario queda todo lo que hice hoy.', ver: '#camp-dia' },
    ],
    whatsapp: [
      wa && { t: 'Tocá Abrir WhatsApp, leé el mensaje y mandalo. Después volvé y tildalo, así queda anotado.', ver: '#pr-wa a.wa' },
      { t: 'Mandalos de a poco, no todos juntos. Si mandás muchos seguidos, WhatsApp puede bloquear el número.' },
      WA.d && (WA.d.mandados || []).length && { t: 'Cuando alguien te conteste, tocá Contestó y contame qué te dijo.', ver: '[data-wa-resp]' },
    ],
    agenda: [
      { t: 'Tocá una tarjeta para darla vuelta: atrás está lo último que pasó y qué conviene hacer.', ver: '.pr-bcard [data-flip]' },
      { t: 'Para guardar una tarjeta en una carpeta, arrastrala hasta ahí. O tocá "Guardar en carpeta", abajo de la tarjeta.', ver: '#ag-cps' },
      { t: 'El buscador también lee las notas. Probá escribir: compró embutidora.', ver: '#ag-q' },
      { t: 'Cuando vendas algo, abrí la tarjeta y tocá Me compró. Se pone negra y queda anotado qué se llevó.', ver: '.pr-ley [data-etapa=cliente]' },
    ],
    buscar: [
      { t: 'Yo busco solo todos los días. Usá esta pantalla si querés un tipo de cliente en especial.' },
      gratis != null && { t: `Quedan ${n(gratis, 'búsqueda gratis', 'búsquedas gratis')}. Cuando se terminan no te cobran nada: sigo con otra fuente.` },
    ],
    empresas: [
      { t: 'Acá están todas las que encontré, también las que no sirven. Las buenas las tenés más cómodas en la Agenda.', ver: '[data-v=agenda]', tocar: 1, boton: 'Ir a la Agenda' },
      { t: 'Si marqué mal a una empresa, abrila y corregime con los botones del filtro. Lo tengo en cuenta para la próxima.', ver: '#pr-leads [data-open]' },
    ],
    competencia: [{ t: 'A estas no les escribo, porque venden lo mismo que vos. Te sirven para ver precios y dónde están.' }],
    mails: [
      env.modo === 'auto' && { t: 'Los mails los escribo, los reviso y los mando yo. Acá podés leerlos si te da curiosidad.' },
      { t: 'Si un mail no te gusta, abrilo: lo podés cambiar o descartar antes de que salga.' },
    ],
    registro: [
      { t: 'Acá queda todo lo que se habló con cada empresa, en orden. No se puede borrar, así siempre sabés qué pasó.' },
      { t: 'Con el tiempo, estos números te muestran qué rubros y qué provincias contestan más.', ver: '#rg-cortes' },
    ],
    simulador: [{ t: 'Esto es para probar sin mandarle nada a nadie. Inventá una empresa y mirá qué mail le escribiría.' }],
    estadisticas: [{ t: 'Mirá quiénes tocaron los links. Si alguien entró y no escribió, es buen momento para llamarlo.' }],
    ajustes: [
      { t: 'Casi todo ya viene elegido. Si algo no lo entendés, dejalo como está: así funciona bien.' },
      env.exigencia && { t: 'Si te parece que les escribo a empresas que no van, subí qué tan exigente es el filtro.', ver: '#e-exi' },
    ],
  };
  document.dispatchEvent(new CustomEvent('guia', { detail: { vista: 'pr-' + v, consejos: (X[v] || []).filter(Boolean) } }));
}
/** Vuelve a dibujar una sección, solo si es la que está en pantalla. */
function rerender(v) {
  if (S.view !== v) return;
  const nav = ++S.nav;
  return VIEWS[v]().then(() => { if (nav === S.nav) guiar(v); }).catch(e => {
    if (nav !== S.nav) return;
    $('#pr-view').innerHTML = `<div class="pr-empty err">No se pudo cargar esta sección: ${esc(e.message)}<br><br><button class="pr-btn ghost sm">Reintentar</button></div>`;
    $('#pr-view button').addEventListener('click', () => go(v));
  });
}

async function refreshStatus() {
  const nav = S.nav;
  S.status = await api('status', {}, true);
  const k = S.status.keys;
  const chip = (ok, label, tip) => `<span class="pr-key ${ok ? 'ok' : 'no'}" title="${esc(tip)}">${ok ? '●' : '○'} ${label}</span>`;
  $('#pr-keys').innerHTML = chip(k.groq, 'IA Groq', k.groq ? 'Conectada' : 'Falta GROQ_API_KEY') +
    chip(k.google, 'Google Maps', k.google ? 'Conectado' + (S.status.busquedas_gratis != null ? `: quedan ${fmtN(S.status.busquedas_gratis)} búsquedas gratis` : '') : 'Falta SERPER_API_KEY (OpenStreetMap igual funciona)') +
    (S.status.features.mail ? chip(k.smtp, 'Mail', k.smtp ? 'Conectado: ' + S.status.smtp_user : 'Sin conectar') : '') +
    chip(k.supabase, k.supabase ? 'Supabase' : 'Base local', k.supabase ? 'Datos en Supabase' : 'Modo prueba: datos en esta compu');
  const n = (key, v) => { const el = $(`[data-n="${key}"]`); if (el) el.textContent = v ? v : ''; };
  n('mails', S.status.emails.borrador + S.status.emails.aprobado);
  n('competencia', S.status.tipos.competidor);
  n('whatsapp', S.status.whatsapp);
  if (!Q.running) { if (S.status.pausada && S.status.pendientes) drawPaused(S.status.pendientes); else if (S.status.pendientes) runQueue(); }
  await still(nav);
  return S.status;
}

async function loadProducts(force) {
  const nav = S.nav;
  if (!S.products.length || force) { S.products = (await api('catalog', { refresh: !!force }, true)).productos; await still(nav); }
  return S.products;
}

// ---------------------------------------------------------------- cola de tareas
const Q = { running: false, stop: false };
function drawPaused(n) {
  const bar = $('#pr-queue');
  Q.paused = true; bar.hidden = false; bar.classList.remove('ok'); bar.classList.add('off');
  $('#pr-queue-txt').textContent = `En pausa. ${n === 1 ? 'Queda 1 tarea' : `Quedan ${fmtN(n)} tareas`} sin hacer`;
  const b = $('#pr-queue-stop'); b.disabled = false; b.textContent = 'Reanudar';
}
async function runQueue() {
  if (Q.running) return;
  Q.running = true; Q.stop = false; Q.paused = false;
  const bar = $('#pr-queue'), btn = $('#pr-queue-stop'); bar.hidden = false; bar.classList.remove('ok', 'off');
  btn.disabled = false; btn.textContent = 'Pausar';
  const pct = v => { $('#pr-queue-bar').style.width = Math.max(4, v) + '%'; };
  let done = 0;
  $('#pr-queue-txt').textContent = 'Buscando y analizando empresas…'; pct(0);
  while (!Q.stop) {
    let r;
    try { r = await call('tick', { budget: 8 }); } catch (e) { $('#pr-queue-txt').textContent = 'Error: ' + e.message; await new Promise(x => setTimeout(x, 4000)); break; }
    done += r.hechas || 0;
    if (['empresas', 'inicio', 'buscar', 'agenda'].includes(S.view) && r.hechas) softRefresh();
    if (r.pausada) { drawPaused(r.pendientes); break; }
    if (!Q.pausing) $('#pr-queue-txt').textContent = r.ia_descansa ? 'La IA llegó a su límite: sigue sola en unos minutos' : r.pendientes ? `Buscando y analizando empresas: ${fmtN(done)} de ${fmtN(done + r.pendientes)}` : (done ? '¡Listo! Terminó de buscar y analizar' : 'No queda nada pendiente');
    pct(r.pendientes ? done / (done + r.pendientes) * 100 : 100); bar.classList.toggle('ok', !r.pendientes);
    if (!r.pendientes) break;
    if (!r.hechas && !Q.stop) await new Promise(x => setTimeout(x, r.ia_descansa ? 60000 : 3000));  // nada avanzó (cupo de IA u otra pestaña trabajando): no insistir sin parar
  }
  Q.running = false;
  setTimeout(() => { if (!Q.running && !Q.paused) bar.hidden = true; }, 2500);
  refreshStatus().catch(() => {});
}
$('#pr-queue-stop').addEventListener('click', async e => {
  const b = e.currentTarget, on = !Q.paused;
  b.disabled = true; Q.pausing = on;
  if (on) $('#pr-queue-txt').textContent = 'Pausando… termina la que está haciendo';
  try {
    const r = await api('queue_pause', { on });
    if (!on) { Q.paused = false; runQueue(); } else if (!Q.running) drawPaused(r.pendientes);
  } catch (_) { b.disabled = false; }
  finally { Q.pausing = false; }
});
let softTimer = null;
function softRefresh() { clearTimeout(softTimer); softTimer = setTimeout(() => { if (S.view === 'empresas') renderLeads(); else if (S.view === 'inicio') rerender('inicio'); else if (S.view === 'agenda') loadBoard(); }, 600); }

// ================================================================ VISTAS
const VIEWS = {};

// ---------------------------------------------------------------- Inicio
VIEWS.inicio = async () => {
  const st = await refreshStatus();
  const c = st.counts, t = st.tipos, e = st.emails, env = st.settings.envio;
  const kpi = (label, v, sub, go) => `<button class="pr-kpi" ${go ? `data-go="${go}"` : ''}><div class="pr-kpi-l">${label}</div><div class="pr-kpi-v">${fmtN(v)}</div>${sub ? `<div class="pr-kpi-s">${sub}</div>` : ''}</button>`;
  const total = Object.values(c).reduce((a, b) => a + b, 0);
  $('#pr-view').innerHTML = `
    ${st.features.mail ? heroHTML() : ''}
    <div class="pr-kpis">
      ${kpi('Empresas encontradas', total, `${fmtN(c.nuevo + c.enriquecido)} sin analizar`, 'empresas')}
      ${kpi('Clientes potenciales', t.cliente, 'según la IA', 'empresas')}
      ${kpi('Competidores', t.competidor, 'detectados', 'competencia')}
      ${botAprueba(st) ? kpi('Mails listos para salir', e.aprobado, e.borrador ? `${fmtN(e.borrador)} los está revisando el bot` : 'los revisó el bot', 'mails')
        : kpi('Mails para revisar', e.borrador, `${fmtN(e.aprobado)} aprobados`, 'mails')}
      ${kpi('Enviados hoy', st.enviados_hoy, `${fmtN(e.enviado)} en total`, 'estadisticas')}
      ${kpi('Respondieron', c.respondio, `${fmtN(c.baja)} pidieron baja`, 'estadisticas')}
    </div>
    <div>
      <div class="pr-card">
        <h3>Cómo se usa</h3>
        <ol class="pr-steps">
          <li><b>Buscar:</b> escribís qué tipo de cliente querés (ej. "mayoristas de insumos para frigoríficos") y la IA arma las búsquedas en Google Maps / OpenStreetMap. También podés importar planillas de Claves, BDAR, Index o Nuevos Negocios.</li>
          <li><b>Empresas:</b> la IA lee la web de cada una, la clasifica (cliente / competidor), le pone puntaje y elige qué productos de EBTOOLS le sirven.</li>
          <li><b>Mails:</b> generás los mails personalizados (con fotos, links y botón de WhatsApp), los revisás y los aprobás.</li>
          <li><b>Estadísticas:</b> ves quién abrió los links, qué productos miró y quién consultó por WhatsApp.</li>
        </ol>
        <div class="pr-row"><button class="pr-btn" data-go="buscar">Empezar una búsqueda</button><button class="pr-btn ghost" data-go="simulador">Probar la IA en el simulador</button></div>
      </div>
    </div>
    <div class="pr-card"><h3>Catálogo conectado</h3><p class="pr-p">${fmtN(st.productos)} productos leídos directo de la base de EBTOOLS (los mismos de la web, siempre actualizados).</p></div>`;
  if (st.features.mail) { if (CAMP.d) drawHero(); else loadCamp(); }
  loadWA();
  $$('#pr-view [data-go]').forEach(b => b.addEventListener('click', () => go(b.dataset.go)));
};

// ---------------------------------------------------------------- Agenda de clientes (tarjetero)
const COLS = [
  ['sugeridos', 'Sugeridos', 'La IA los eligió para vos', '#F47B20'],
  ['agenda', 'Mi agenda', 'Los que guardaste', '#2E86DE'],
  ['contactado', 'Contactados', 'Ya les escribiste o llamaste', '#27AE60'],
  ['descartado', 'Descartados', 'No van', '#9a9a9a'],
];
const PALETTE = ['#F47B20', '#2E86DE', '#27AE60', '#8E44AD', '#E74C3C', '#16A085', '#D35400', '#2C3E50', '#C0392B', '#1ABC9C'];
const hashColor = t => { let h = 0; for (const c of String(t || '')) h = (h * 31 + c.charCodeAt(0)) >>> 0; return PALETTE[h % PALETTE.length]; };
const initials = n => String(n || '?').replace(/[^\p{L}\p{N} ]/gu, '').split(/\s+/).filter(w => w.length > 2 || /^\d/.test(w)).slice(0, 2).map(w => w[0]).join('').toUpperCase() || '?';
const scoreColor = s => s >= 75 ? '#27AE60' : s >= 60 ? '#F47B20' : '#9a9a9a';

function waNumber(l) {
  const m = (l.whatsapp || '').match(/(?:wa\.me\/|phone=)\+?(\d{8,15})/);
  if (m) return m[1];
  let d = String(l.phone || '').replace(/\D/g, '');
  if (!d) return '';
  if (d.startsWith('00')) d = d.slice(2);
  if (d.startsWith('54')) d = d.slice(2);
  if (d.startsWith('0')) d = d.slice(1);
  if (d.startsWith('9') && d.length === 11) d = d.slice(1);
  if (d.length === 12) for (const a of [2, 3, 4]) if (d.substr(a, 2) === '15') { d = d.slice(0, a) + d.slice(a + 2); break; }
  return d.length === 10 ? '549' + d : '54' + d;
}
function contactLinks(l) {
  const a = l.analysis || {};
  const wa = waNumber(l);
  const msg = l.wa_texto || a.whatsapp_msg || `Hola! Les escribo de ${S.status ? S.status.settings.negocio.nombre : 'EBTOOLS'}. Somos importadores directos y creo que les pueden servir algunos de nuestros productos. ¿Con quién puedo hablar de compras?`;
  const maps = l.maps_url || (l.address || l.city ? 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent([l.name, l.address, l.city, l.province].filter(Boolean).join(', ')) : '');
  return {
    wa: wa ? `https://wa.me/${wa}?text=${encodeURIComponent(msg)}` : '',
    tel: l.phone ? 'tel:' + String(l.phone).replace(/[^\d+]/g, '') : '',
    mail: l.email ? `mailto:${l.email}` : '',
    maps, web: l.website ? (l.website.startsWith('http') ? l.website : 'http://' + l.website) : '', ig: l.instagram || '',
  };
}
const ICON = {
  wa: '<svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.7.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6a2.7 2.7 0 0 0 1.8-1.3 2.2 2.2 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3z"/></svg>',
  tel: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>',
  mail: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 6-10 7L2 6"/></svg>',
  maps: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
  web: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/></svg>',
  star: '<svg viewBox="0 0 24 24" width="17" height="17"><path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21l1.2-6.8-5-4.9 6.9-1z"/></svg>',
};

// ---------- lo que se ve igual en todo el panel: tildes y notas ----------
const TILDE = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M3 8.6 6.4 12 13 4.6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const CANALES = { mail: 'Mail', whatsapp: 'WhatsApp', llamada: 'Llamada', visita: 'Visita' };
const diaCorto = iso => new Date(iso).toLocaleDateString('es-AR', { day: 'numeric', month: 'short', timeZone: 'America/Argentina/Buenos_Aires' }).replace('.', '');
const cuandoFue = iso => { const hoy = diaCorto(new Date().toISOString()), d = diaCorto(iso); return d === hoy ? `hoy ${horaDe(iso)}` : d; };
/** Qué se le mandó a esta empresa y si contestó. Sale del registro. */
function tildesHTML(l) {
  const c = l.contactos || {}, t = (cls, txt, x, ico) => `<span class="pr-td ${cls}" title="${txt}: ${fmtDate(x.at)}${x.n > 1 ? `, ${x.n} veces` : ''}">${ico || ''}${txt} <time>${cuandoFue(x.at)}</time></span>`;
  const xs = Object.entries(CANALES).filter(([k]) => c[k]).map(([k, txt]) => t('ok', txt, c[k], TILDE));
  if (c.respuesta) xs.push(t('ellos', 'Respondió', c.respuesta));
  if (c.compra) xs.push(t('compra', 'Compró', c.compra, TILDE));
  if (c.web) xs.push(t('', 'Entró a la web', c.web));
  if (c.rebote) xs.push(t('mal', 'El mail rebotó', c.rebote));
  if (c.baja) xs.push(t('mal', 'Pidió la baja', c.baja));
  if (l.status === 'borrador' && !c.mail) xs.push('<span class="pr-td">Mail por salir</span>');
  return xs.length ? `<div class="pr-tds">${xs.join('')}</div>` : '';
}
/** El tilde de WhatsApp: lo marcás vos, porque WhatsApp no avisa si el mensaje salió. Se puede destildar. */
const TD = { duda: {}, l: {} };
const tildeWA = (id, c) => `<button class="pr-tilde ${c ? 'on' : TD.duda[id] ? 'duda' : ''}" role="checkbox" aria-checked="${!!c}" data-tilde="${id}" data-ev="${c ? c.id : ''}"><i>${TILDE}</i><span>${c ? `Mandado ${cuandoFue(c.at)}` : TD.duda[id] ? '¿Lo mandaste? Tildalo' : 'Marcar como mandado'}</span></button>`;
/** Notas de un contacto: lo que escribís vos y, abajo, todo lo que pasó (mails, WhatsApp, respuestas), que se anota solo. */
const notasHTML = l => `<div class="pr-notas" data-notas="${l.id}">
  <div class="pr-nota-n"><input class="pr-in" data-nota-t maxlength="1000" aria-label="Agregar una nota" placeholder="Agregar una nota: qué hablaste, con quién, cuándo volver a llamar…"><button class="pr-btn sm" data-nota-ok>Agregar</button></div>
  ${l.notes ? `<div class="pr-nota-f"><label class="pr-label">Nota fija<textarea class="pr-in" data-fija rows="2">${esc(l.notes)}</textarea></label><button class="pr-btn ghost sm" data-fija-ok>Guardar</button></div>` : ''}
  <div data-hist="${l.id}">${skel('rows')}</div></div>`;
/** Después de cualquier cambio: que la lista de WhatsApp, la Agenda, la ficha y los contadores digan lo mismo. */
function sincronizar(id, contactos, status) {
  const l = findLead(id);
  if (l) { l.contactos = contactos; if (status) l.status = status; if (S.view === 'agenda') { if (AG.data) loadTotales(); drawBoard(); } }
  $$(`[data-ficha="${id}"]`).forEach(el => el.dispatchEvent(new CustomEvent('cambio')));
  loadWA(); refreshStatus().catch(() => {});
}
const loadBoardSi = () => S.view === 'agenda' ? loadBoard() : null;
/** Te compró: elegís qué, y la tarjeta pasa a negra. */
function comproModal(l) {
  if (!l) return;
  const ps = [l.ofrecer, ...(l.productos || [])].filter((p, i, xs) => p && xs.findIndex(q => q && q.id === p.id) === i).slice(0, 4), si = new Set();
  const m = modal(`¿Qué te compró ${l.name}?`, `
    ${ps.length ? `<div class="pr-co-g">${ps.map(p => `<button class="pr-co" data-p="${p.id}" aria-pressed="false"><img src="${esc(p.img)}" alt=""><span>${esc(p.name)}</span></button>`).join('')}</div>` : ''}
    <label class="pr-label">${ps.length ? 'O escribilo vos' : 'Escribí qué te compró'}<input class="pr-in" id="co-t" maxlength="200" placeholder="Ej.: 2 cajas de clips"></label>
    <div class="pr-row end"><button class="pr-btn" id="co-ok">Guardar la venta</button></div>`);
  $$('.pr-co', m.el).forEach(b => b.addEventListener('click', () => { const id = Number(b.dataset.p); si.has(id) ? si.delete(id) : si.add(id); b.setAttribute('aria-pressed', si.has(id)); }));
  $('#co-ok', m.el).addEventListener('click', async e => {
    const que = $('#co-t', m.el).value.trim(); if (!que && !si.size) return toast('Elegí o escribí qué te compró', 'err');
    e.target.disabled = true;
    try { const r = await api('compra', { id: l.id, productos: [...si], que }, true); m.close(); toast(`¡Venta anotada! ${l.name} ya es cliente`); l.contactos = r.contactos; l.status = 'compro'; sincronizar(l.id, r.contactos, 'compro'); } catch (_) { e.target.disabled = false; }
  });
}
/** Una tarjeta, una carpeta. Se elige de un toque; si no existe, se crea ahí mismo. */
function elegirCarpeta(l) {
  if (!l) return;
  const guardar = async (b, el) => {
    el.disabled = true;
    try {
      const r = await api('carpeta_meter', Object.assign({ id: l.id }, b), true);
      AG.cps = r.carpetas; l.carpeta = r.carpeta; const o = findLead(l.id); if (o) o.carpeta = r.carpeta;
      m.close(); toast(r.carpeta ? `Guardada en ${r.carpetas.find(c => c.id === r.carpeta).nombre}` : 'Sacada de la carpeta');
      if (S.view === 'agenda') { drawCarpetas(); AG.carpeta ? loadBoard() : drawBoard(); }
      $$(`[data-cp-de="${l.id}"]`).forEach(x => { x.outerHTML = carpetaChip(l); });
    } catch (_) { el.disabled = false; }
  };
  const m = modal(`Guardar ${l.name}`, `
    ${AG.cps.length ? `<p class="pr-p">Tocá la carpeta:</p><div class="pr-cp-el">${AG.cps.map(c => `<button class="pr-cp-o${l.carpeta === c.id ? ' on' : ''}" data-id="${c.id}" style="--cc:${c.color}">${FOLDER}<span>${esc(c.nombre)}</span>${l.carpeta === c.id ? '<em>Está acá</em>' : ''}</button>`).join('')}</div>` : ''}
    <p class="pr-p">${AG.cps.length ? 'O hacé una nueva:' : 'Todavía no tenés carpetas. Ponele un nombre a la primera:'}</p>
    <form class="pr-nota-n" id="cp-f"><input class="pr-in" id="cp-n" maxlength="40" aria-label="Nombre de la carpeta nueva" placeholder="Ej.: Para llamar"><button class="pr-btn">Crear y guardar</button></form>
    ${l.carpeta ? '<button class="pr-wa-x" id="cp-sacar">Sacarla de la carpeta</button>' : ''}`);
  $$('.pr-cp-o', m.el).forEach(b => b.addEventListener('click', () => b.classList.contains('on') ? m.close() : guardar({ carpeta: b.dataset.id }, b)));
  $('#cp-f', m.el).addEventListener('submit', e => { e.preventDefault(); const n = $('#cp-n', m.el).value.trim(); if (!n) return $('#cp-n', m.el).focus(); guardar({ nombre: n }, $('#cp-f button', m.el)); });
  const x = $('#cp-sacar', m.el); x && x.addEventListener('click', () => guardar({ carpeta: null }, x));
  if (!AG.cps.length) $('#cp-n', m.el).focus();
}
/** Crear una carpeta o cambiarle el nombre. */
function nombrarCarpeta(c) {
  const sug = ['Para llamar', 'Importantes', 'Me deben contestar'].filter(n => !AG.cps.some(x => x.nombre === n));
  const m = modal(c ? 'Cambiar el nombre' : 'Carpeta nueva', `<form class="pr-nota-n" id="cp-f"><input class="pr-in" id="cp-n" maxlength="40" aria-label="Nombre de la carpeta" placeholder="¿Cómo se llama?" value="${esc(c ? c.nombre : '')}"><button class="pr-btn">${c ? 'Guardar' : 'Crear'}</button></form>
    ${c || !sug.length ? '' : `<p class="pr-muted sm">O tocá una de estas:</p><div class="pr-row wrap">${sug.map(n => `<button class="pr-btn ghost sm" data-s="${n}">${n}</button>`).join('')}</div>`}`);
  const ok = async n => {
    if (!n.trim()) return $('#cp-n', m.el).focus();
    try { const r = await api('carpeta_guardar', { id: c && c.id, nombre: n }); AG.cps = r.carpetas; m.close(); toast(c ? 'Nombre cambiado' : 'Carpeta creada. Ahora arrastrale tarjetas'); drawCarpetas(); drawModo(); } catch (_) { /* api ya avisó */ }
  };
  $('#cp-f', m.el).addEventListener('submit', e => { e.preventDefault(); ok($('#cp-n', m.el).value); });
  $$('[data-s]', m.el).forEach(b => b.addEventListener('click', () => ok(b.dataset.s)));
  $('#cp-n', m.el).focus();
}
function drawCarpetas() {
  const el = $('#ag-cps'); if (!el) return;
  el.innerHTML = AG.cps.map(c => `<button class="pr-cp${AG.carpeta === c.id ? ' on' : ''}" data-cp="${c.id}" style="--cc:${c.color}"><b>${esc(c.nombre)}</b><span>${plural(c.n, 'tarjeta')}</span></button>`).join('')
    + `<button class="pr-cp nueva" data-cp-nueva><b>+ Carpeta nueva</b><span>${AG.cps.length ? 'Para ordenar tus tarjetas' : 'Juntá tarjetas, como en un cajón'}</span></button>`;
}
/** Cuando no estás viendo una pestaña sino una carpeta, un color o una búsqueda: qué es y cómo se vuelve. */
function drawModo() {
  const el = $('#ag-modo'), d = AG.data; if (!el) return;
  const c = AG.cps.find(x => x.id === AG.carpeta), q = AG.f.q.trim(), en = !!(c || q || AG.etapa);
  $$('.pr-ag-tab', $('#ag-tabs')).forEach(t => t.classList.toggle('active', !en && t.dataset.col === AG.col));
  $$('.pr-ley-i').forEach(b => b.setAttribute('aria-pressed', b.dataset.etapa === AG.etapa));
  if ($('#ag-ej')) $('#ag-ej').hidden = !!q;
  el.innerHTML = !en ? '' : `<div class="pr-modo" ${c ? `style="--cc:${c.color}"` : ''}>${c ? FOLDER : ''}<div><b>${c ? esc(c.nombre) : AG.etapa ? ETAPAS[AG.etapa][0] + 's: ' + ETAPAS[AG.etapa][3] : `Buscaste “${esc(q)}”`}</b>
      <span>${d ? plural(d.total, 'tarjeta') : ''}${(c || AG.etapa) && q ? ` con “${esc(q)}”` : ''}${c ? '' : ', en toda la agenda'}</span></div>
    <span class="pr-row wrap" style="margin:0 0 0 auto">${c ? '<button class="pr-btn ghost sm" data-cp-nombre>Cambiar nombre</button><button class="pr-btn ghost sm" data-cp-borrar>Borrar carpeta</button>' : ''}<button class="pr-btn sm" data-modo-fin>Ver todas</button></span></div>`;
}
function drawConteos(d) {
  for (const [k] of COLS) { const n = $(`[data-cn="${k}"]`); if (n) n.textContent = fmtN(d.totales[k]); }
  for (const k in ETAPAS) { const n = $(`[data-en="${k}"]`); if (n) n.textContent = fmtN((d.etapas || {})[k]); }
}
async function loadTotales() { try { const d = await api('board', { columna: AG.col, per: 6 }, true); if (AG.data) { Object.assign(AG.data, { totales: d.totales, etapas: d.etapas }); drawConteos(d); } } catch (_) { /* se corrige al recargar */ } }
document.addEventListener('click', async e => {
  if (!e.target.closest || !root.contains(e.target)) return;
  const cp = e.target.closest('[data-compro]'), cde = e.target.closest('[data-cp-de]'), an = e.target.closest('[data-anular]');
  if (cp) { e.stopPropagation(); return comproModal(TD.l[cp.dataset.compro]); }
  if (cde) { e.stopPropagation(); return elegirCarpeta(TD.l[cde.dataset.cpDe]); }
  if (an) {
    an.disabled = true;
    try { const id = Number(an.dataset.de), r = await api('registro_anular', { id, evento: Number(an.dataset.anular) }, true); toast('Sacado'); await loadBoardSi(); sincronizar(id, r.contactos); pintarHistorial(); } catch (_) { an.disabled = false; }
    return;
  }
  const td = e.target.closest('[data-tilde]'), nt = e.target.closest('[data-nota-ok]'), fj = e.target.closest('[data-fija-ok]');
  if (td) {
    e.stopPropagation();
    const id = Number(td.dataset.tilde), on = td.getAttribute('aria-checked') === 'true', x = WA.d && WA.d.lista.find(y => y.id === id);
    td.disabled = true; td.classList.toggle('on', !on);
    try {
      const r = on ? await api('registro_anular', { id, evento: Number(td.dataset.ev) }, true) : await api('registro_anotar', { id, canal: 'whatsapp', listo: true, texto: (x || {}).texto || (findLead(id) || {}).wa_texto || '' }, true);
      delete TD.duda[id];
      toast(on ? 'Destildado: vuelve a quedar pendiente' : 'Tildado. Quedó en sus notas y pasó a Contactados');
      sincronizar(id, r.contactos, on ? 'analizado' : 'contactado');
    } catch (_) { td.disabled = false; td.classList.toggle('on', on); }
    return;
  }
  if (nt) {
    const box = nt.closest('[data-notas]'), inp = $('[data-nota-t]', box), texto = inp.value.trim(); if (!texto) return inp.focus();
    nt.disabled = true;
    try { await api('registro_anotar', { id: Number(box.dataset.notas), canal: 'nota', texto }, true); inp.value = ''; toast('Nota agregada'); await pintarHistorial(box); api('registro_notas', {}, true).then(r => r.notas && box.isConnected && pintarHistorial(box)).catch(() => {}); } catch (_) { /* api ya avisó */ }
    nt.disabled = false; return;
  }
  if (fj) { const box = fj.closest('[data-notas]'), v = $('[data-fija]', box).value, l = findLead(box.dataset.notas); await api('agenda_set', { id: Number(box.dataset.notas), notes: v }); if (l) l.notes = v; toast('Nota guardada'); }
}, true);
document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches && e.target.matches('[data-nota-t]') && root.contains(e.target)) { e.preventDefault(); e.target.parentElement.querySelector('[data-nota-ok]').click(); } });

/** En qué punto está cada contacto. El color de la tarjeta sale de acá y de ningún otro lado. */
const ETAPAS = {
  nueva: ['Verde', 'Nueva', 'Todavía nadie le escribió.', 'nuevas'],
  escrita: ['Plateada', 'Ya le escribimos', 'Falta que conteste.', 'ya les escribimos'],
  respondio: ['Dorada', 'Respondió', 'Contestó. Ahora seguís vos.', 'respondieron'],
  cliente: ['Negra', 'Cliente', 'Ya te compró.', 'clientes'],
};
const etapaDe = l => l.status === 'compro' ? 'cliente' : l.status === 'respondio' ? 'respondio' : ['contactado', 'baja'].includes(l.status) ? 'escrita' : 'nueva';
/** Lo próximo que hay que hacer: lo que dejaste anotado o, si no, lo que corresponde a su etapa. */
function sigueDe(l) {
  const c = l.contactos || {}, e = etapaDe(l);
  if (c.baja) return 'No escribirle más';
  if (c.ultimo && c.ultimo.sigue) return c.ultimo.sigue;
  if (e === 'cliente') return 'Volver a ofrecerle algo más adelante';
  if (e === 'respondio') return 'Contestarle';
  if (e === 'escrita') return c.rebote && !c.whatsapp ? 'Buscarle otro mail' : 'Esperar que conteste';
  if (l.status === 'borrador') return 'Su mail ya está escrito y sale solo';
  if (l.email && l.source !== 'Celular') return 'El bot le va a escribir un mail';
  return waNumber(l) ? 'Mandarle el WhatsApp' : l.phone ? 'Llamar por teléfono' : 'Conseguir un teléfono o un mail';
}
const sinCompro = t => { const x = String(t || '').replace(/^Compró: /, ''); return x.charAt(0).toUpperCase() + x.slice(1); };
const FOLDER = '<svg class="pr-cp-i" viewBox="0 0 24 20" width="22" height="18" aria-hidden="true"><path d="M2 3a2 2 0 0 1 2-2h5l2.5 3H20a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z" fill="currentColor"/></svg>';
const carpetaDe = l => (AG.cps || []).find(c => c.id === l.carpeta);
const carpetaChip = l => { const c = carpetaDe(l); return `<button class="pr-cp-chip${c ? ' on' : ''}" data-cp-de="${l.id}" ${c ? `style="--cc:${c.color}"` : ''}>${FOLDER}<span>${c ? esc(c.nombre) : 'Guardar en carpeta'}</span></button>`; };

function cardHTML(l, open) {
  TD.l[l.id] = l;
  const a = l.analysis || {}, c = contactLinks(l), et = etapaDe(l), k = l.contactos || {}, u = k.ultimo;
  const btn = (i, href, label, cls) => href ? `<a class="pr-cbtn ${cls || ''}" href="${esc(href)}" target="_blank" rel="noopener" title="${label}">${ICON[i]}<span>${label}</span></a>` : '';
  const foto = l.foto ? `<img src="${esc(l.foto)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">` : '';
  const que = k.compra ? ['Compró', k.compra.que] : l.ofrecer ? ['Ofrecerle', l.ofrecer.name] : l.source === 'Celular' ? ['Contacto', 'De tu celular'] : null;
  return `<article class="pr-bcard et-${et}${l.destacado ? ' star' : ''}${open ? ' open' : ''}" draggable="true" data-id="${l.id}">
    <div class="pr-cc-w${AG.vuelta.has(String(l.id)) ? ' vuelta' : ''}" data-flip="${l.id}" role="button" tabindex="0" aria-label="${esc(l.name)}. ${ETAPAS[et][1]}. Dar vuelta la tarjeta"><div class="pr-cc-g">
      <div class="pr-cc f">
        <div class="pr-cc-top"><div class="pr-cc-id"><div class="pr-cc-name">${esc(l.name)}</div><div class="pr-cc-rubro">${esc([a.rubro || l.types, l.city || l.province].filter(Boolean).join(' · '))}</div></div>
          <span class="pr-cc-right">${l.score != null ? `<span class="pr-cc-score" title="Puntaje: qué tan buen cliente parece">${l.score}</span>` : ''}
            <button class="pr-star" data-star="${l.id}" title="${l.destacado ? 'Quitar de destacadas' : 'Destacar'}" aria-pressed="${!!l.destacado}">${ICON.star}</button></span></div>
        <div class="pr-cc-mid">${l.ofrecer && l.ofrecer.img ? `<span class="pr-cc-prod"><img src="${esc(l.ofrecer.img)}" alt="" loading="lazy"></span>` : `<span class="pr-cc-photo" style="background:${hashColor(l.name)}"><b>${esc(initials(l.name))}</b>${foto}</span>`}
          ${que ? `<span class="pr-cc-of"><small>${que[0]}</small>${esc(que[1])}</span>` : ''}</div>
        <div class="pr-cc-phone">${l.phone ? `<a href="${esc(c.tel)}">${esc(l.phone)}</a>` : '<span class="pr-cc-none">sin teléfono</span>'}</div>
        <div class="pr-cc-foot"><span class="pr-cc-line">${ICON.mail}${l.email ? `<a href="${esc(c.mail)}">${esc(l.email)}</a>` : '<span class="pr-cc-none">sin mail</span>'}</span><span class="pr-cc-et">${ETAPAS[et][1]}</span></div>
      </div>
      <div class="pr-cc b"><i class="pr-cc-banda"></i><div class="pr-cc-bc">
        <div class="pr-cc-firma">${u ? `<small>${cuandoFue(u.at)} · ${(HECHO[u.tipo] || [''])[0]}</small>${esc(sinCompro(u.texto))}` : `<small>Todavía sin contacto</small>${esc(a.nota || a.por_que || 'Tocá "Ver todo" para agregarle una nota.')}`}</div>
        <div class="pr-cc-sig"><b>Qué sigue:</b> ${esc(sigueDe(l))}</div>
        <div class="pr-cc-bt">${c.wa ? `<a class="pr-cbtn wa" data-wa-dorso href="${esc(c.wa)}" target="_blank" rel="noopener">${ICON.wa}<span>WhatsApp</span></a>` : ''}<button class="pr-cbtn" data-toggle="${l.id}">${open ? 'Cerrar' : 'Ver todo'}</button></div></div></div>
    </div></div>
    ${open ? '' : `${l.coincide ? `<p class="pr-coin"><b>${l.coincide.tipo === 'fija' ? 'Nota fija' : `${(HECHO[l.coincide.tipo] || [''])[0]} · ${cuandoFue(l.coincide.at)}`}</b> ${esc(sinCompro(l.coincide.texto))}</p>` : ''}<div class="pr-bcard-pie">${tildesHTML(l)}${carpetaChip(l)}</div>`}
    ${open ? `<div class="pr-bcard-more"><div class="pr-row between" style="margin:0 0 12px"><div class="pr-bcard-pie">${tildesHTML(l)}${carpetaChip(l)}</div><button class="pr-btn ghost sm" data-toggle="${l.id}">Cerrar</button></div>
      <div class="pr-bcard-actions">${btn('wa', c.wa, 'WhatsApp', 'wa')}${c.wa ? tildeWA(l.id, (l.contactos || {}).whatsapp) : ''}${btn('tel', c.tel, 'Llamar')}${l.email ? `<button class="pr-cbtn" data-mailai="${l.id}">${ICON.mail}<span>Mail con IA</span></button>` : ''}${btn('maps', c.maps, 'Maps')}${btn('web', c.web, 'Web')}<button class="pr-cbtn compro" data-compro="${l.id}">${TILDE}<span>Me compró</span></button></div>
      <div class="pr-bcard-grid">
        <div>
          <div class="pr-ai-note"><span>Por qué lo eligió la IA</span>${esc(a.nota || a.por_que || 'Todavía no se analizó.')}</div>
          ${(l.wa_texto || a.whatsapp_msg) && c.wa ? `<details class="pr-wa-d"><summary>Ver el mensaje de WhatsApp</summary><p>${esc(l.wa_texto || a.whatsapp_msg).replace(/\n/g, '<br>')}</p></details>` : ''}
          ${a.angulo ? `<p class="pr-p sm" style="margin-top:8px"><b>Gancho:</b> ${esc(a.angulo)}</p>` : ''}
        </div>
        <div>
          <div class="pr-mini-h">Productos que le mandaría</div>
          <div class="pr-bcard-prods">${l.productos.map(p => `<a href="https://www.ebtools.com.ar/producto?id=${p.id}" target="_blank" rel="noopener" title="${esc(p.name)}"><img src="${esc(p.img)}" alt="" loading="lazy"><span>${esc(p.name)}</span></a>`).join('') || '<span class="pr-muted sm">Ninguno</span>'}</div>
        </div>
      </div>
      <div class="pr-mini-h">Notas</div>
      ${notasHTML(l)}
      <div class="pr-row wrap">
        <button class="pr-btn ghost sm" data-anotar="${l.id}">Anotar una llamada o visita</button>
        <span class="pr-muted sm" style="margin-left:auto">Mover a:</span>
        ${COLS.filter(([k]) => k !== AG.col).map(([k, label]) => `<button class="pr-btn ghost sm" data-move="${k}" data-mid="${l.id}">${label}</button>`).join('')}
        <button class="pr-btn ghost sm" data-full="${l.id}">Ficha completa</button>
      </div>
    </div>` : ''}
  </article>`;
}

const AG = { f: { q: '', province: '', rubro: '', producto: '', min_score: '', con_mail: false, con_tel: false, destacadas: false, orden: '' },
  col: 'sugeridos', page: 1, data: null, open: null, etapa: '', carpeta: '', cps: [], vuelta: new Set() };

VIEWS.agenda = async () => {
  const st = S.status || await refreshStatus();
  await loadProducts();
  const f = AG.f;
  const more = f.rubro || f.producto || f.min_score || f.con_mail || f.con_tel || f.orden;
  $('#pr-view').innerHTML = `
    <div class="pr-ag-head">
      <div><h2>Agenda de clientes</h2><div class="pr-muted sm" id="ag-sub">Tocá una tarjeta para darla vuelta. Para guardarla, arrastrala a una carpeta.</div></div>
      <div class="pr-row wrap" style="margin:0"><button class="pr-btn ghost sm" id="ag-harvest">Buscar sugeridos ahora</button><button class="pr-btn ghost sm" id="ag-phone">Traer del celular</button><button class="pr-btn sm" id="ag-add">+ Agregar cliente</button></div>
    </div>
    <div class="pr-ag-tabs" id="ag-tabs">${COLS.map(([k, label, sub, col]) => `
      <button class="pr-ag-tab${AG.col === k ? ' active' : ''}" data-col="${k}" style="--cc:${col}"><b>${label}</b><span class="pr-ag-tab-n" data-cn="${k}">…</span><small>${sub}</small></button>`).join('')}</div>
    <div class="pr-cps" id="ag-cps" aria-label="Carpetas"></div>
    <div class="pr-ag-filters">
      <input class="pr-in" id="ag-q" type="search" placeholder="Buscar un nombre, una ciudad o algo que anotaste…" value="${esc(f.q)}">
      <select class="pr-in" id="ag-prov"><option value="">Todas las provincias</option>${st.provincias.map(p => `<option ${f.province === p ? 'selected' : ''}>${esc(p)}</option>`).join('')}</select>
      <label class="pr-check"><input type="checkbox" id="ag-star" ${f.destacadas ? 'checked' : ''}> ★ Destacadas</label>
      <button class="pr-btn ghost sm" id="ag-more-btn">${more ? 'Menos filtros' : 'Más filtros'}</button>
      <div class="pr-ag-more" id="ag-more" ${more ? '' : 'hidden'}>
        <input class="pr-in" id="ag-rubro" placeholder="Rubro (ej. frigorífico)" value="${esc(f.rubro)}">
        <select class="pr-in" id="ag-prod"><option value="">Cualquier producto sugerido</option>${S.products.map(p => `<option value="${p.id}" ${String(f.producto) === String(p.id) ? 'selected' : ''}>${esc(p.name)}</option>`).join('')}</select>
        <select class="pr-in" id="ag-score"><option value="">Cualquier puntaje</option>${[60, 70, 80, 90].map(n => `<option value="${n}" ${String(f.min_score) === String(n) ? 'selected' : ''}>${n}+</option>`).join('')}</select>
        <select class="pr-in" id="ag-orden"><option value="">Orden: recomendado</option><option value="puntaje" ${f.orden === 'puntaje' ? 'selected' : ''}>Mayor puntaje</option><option value="nombre" ${f.orden === 'nombre' ? 'selected' : ''}>Nombre A-Z</option></select>
        <label class="pr-check"><input type="checkbox" id="ag-mail" ${f.con_mail ? 'checked' : ''}> Con mail</label>
        <label class="pr-check"><input type="checkbox" id="ag-tel" ${f.con_tel ? 'checked' : ''}> Con teléfono</label>
      </div>
      <div class="pr-ag-ej" id="ag-ej" ${f.q ? 'hidden' : ''}>Por ejemplo: ${['compró embutidora', 'respondieron', 'interesados'].map(x => `<button data-ej="${x}">${x}</button>`).join('')}</div>
    </div>
    <div id="ag-modo"></div>
    <div class="pr-ag-body">
      <div><div class="pr-bcards" id="ag-cards">${skel('cards')}</div><div class="pr-pager" id="ag-pager"></div></div>
      <aside class="pr-ley"><h3>Qué significa cada color</h3>
        <div class="pr-ley-g">${Object.entries(ETAPAS).map(([k, [col, t, d]]) => `<button class="pr-ley-i et-${k}" data-etapa="${k}" aria-pressed="false"><i class="pr-ley-c"></i><span><b>${col}: ${t.toLowerCase()}</b>${d}</span><em data-en="${k}"></em></button>`).join('')}</div>
        <p>Tocá un color para ver solo esas.</p>
        <p><b>El número de la esquina</b> es el puntaje: cuanto más alto, más chances de que te compre.</p></aside>
    </div>`;
  let qt;
  const reload = (delay) => { clearTimeout(qt); AG.page = 1; qt = setTimeout(() => loadBoard(), delay || 0); };
  $('#ag-q').addEventListener('input', e => { f.q = e.target.value; AG.open = null; reload(350); });
  $('#ag-ej').addEventListener('click', e => { const b = e.target.closest('[data-ej]'); if (b) { f.q = $('#ag-q').value = b.dataset.ej; reload(); } });
  $$('.pr-ley-i').forEach(b => b.addEventListener('click', () => { AG.etapa = AG.etapa === b.dataset.etapa ? '' : b.dataset.etapa; AG.carpeta = ''; AG.page = 1; AG.open = null; drawModo(); loadBoard(true); }));
  $('#ag-cps').addEventListener('click', e => { const c = e.target.closest('[data-cp]'); if (e.target.closest('[data-cp-nueva]')) return nombrarCarpeta(); if (c) { AG.carpeta = AG.carpeta === c.dataset.cp ? '' : c.dataset.cp; AG.etapa = ''; AG.page = 1; AG.open = null; drawCarpetas(); loadBoard(true); } });
  $('#ag-modo').addEventListener('click', async e => {
    const c = AG.cps.find(x => x.id === AG.carpeta);
    if (e.target.closest('[data-modo-fin]')) { AG.carpeta = AG.etapa = f.q = $('#ag-q').value = ''; AG.page = 1; AG.open = null; return loadBoard(true); }
    if (e.target.closest('[data-cp-nombre]')) return nombrarCarpeta(c);
    if (e.target.closest('[data-cp-borrar]') && await confirmBox('Borrar carpeta', `Se borra la carpeta <b>${esc(c.nombre)}</b>. Las tarjetas <b>no se borran</b>: quedan en la agenda.`, 'Borrar carpeta', true)) { const r = await api('carpeta_borrar', { id: c.id }); AG.cps = r.carpetas; AG.carpeta = ''; loadBoard(true); }
  });
  $('#ag-rubro').addEventListener('input', e => { f.rubro = e.target.value; reload(300); });
  [['#ag-prov', 'province'], ['#ag-prod', 'producto'], ['#ag-score', 'min_score'], ['#ag-orden', 'orden']].forEach(([sel, k]) => $(sel).addEventListener('change', e => { f[k] = e.target.value; reload(); }));
  [['#ag-mail', 'con_mail'], ['#ag-tel', 'con_tel'], ['#ag-star', 'destacadas']].forEach(([sel, k]) => $(sel).addEventListener('change', e => { f[k] = e.target.checked; reload(); }));
  $('#ag-more-btn').addEventListener('click', e => { const m = $('#ag-more'); m.hidden = !m.hidden; e.target.textContent = m.hidden ? 'Más filtros' : 'Menos filtros'; });
  $('#ag-add').addEventListener('click', () => addClientModal(st));
  $('#ag-phone').addEventListener('click', phoneContacts);
  $('#ag-harvest').addEventListener('click', async e => {
    e.target.disabled = true;
    try { const r = await api('harvest_now'); toast(r.busquedas ? `Buscando ${r.busquedas} tandas nuevas (${r.vuelta})` : r.motivo); if (r.busquedas) runQueue(); } finally { e.target.disabled = false; }
  });
  bindBoard();
  await loadBoard();
};

async function loadBoard(fresh) {
  const seq = AG.seq = (AG.seq || 0) + 1, box = $('#ag-cards');
  if (box) { if (fresh) box.innerHTML = skel('cards'); else box.classList.add('dim'); }
  let d;
  try { d = await api('board', Object.assign({ columna: AG.col, page: AG.page, per: 12, etapa: AG.etapa, carpeta: AG.carpeta }, AG.f), true); }
  catch (e) {
    if (seq !== AG.seq || !$('#ag-cards')) return;
    $('#ag-cards').classList.remove('dim');
    $('#ag-cards').innerHTML = `<div class="pr-empty err">No se pudieron traer las tarjetas: ${esc(e.message)}<br><br><button class="pr-btn ghost sm">Reintentar</button></div>`;
    $('#ag-cards button').addEventListener('click', () => loadBoard(true));
    return;
  }
  if (seq !== AG.seq) return;  // llegó tarde: ya se pidió otra página o pestaña
  if ($('#ag-cards')) $('#ag-cards').classList.remove('dim');
  AG.data = d; AG.cps = d.carpetas || AG.cps;
  const h = AG.data.recoleccion, sub = $('#ag-sub');
  if (sub) sub.textContent = `Tocá una tarjeta para darla vuelta · arrastrala a una carpeta para guardarla · recolección automática ${h.activo ? 'prendida' : 'apagada'}${AG.data.ultima_recoleccion ? ' (última hace ' + ago(AG.data.ultima_recoleccion) + ')' : ''}`;
  drawBoard();
}

function drawBoard() {
  const d = AG.data, el = $('#ag-cards');
  if (!d || !el) return;
  drawConteos(d); drawCarpetas(); drawModo();
  el.innerHTML = d.items.length ? d.items.map(l => cardHTML(l, String(AG.open) === String(l.id))).join('')
    : `<div class="pr-empty">${AG.carpeta && !AG.f.q ? 'Esta carpeta está vacía. Tocá "Ver todas" y arrastrá tarjetas hasta la carpeta, o tocá "Guardar en carpeta" debajo de cualquiera.' : AG.f.q ? `No hay nada con “${esc(AG.f.q)}”. Probá con una sola palabra: un nombre, una ciudad o un producto.` : AG.etapa ? 'Todavía no hay tarjetas de este color.' : AG.col === 'sugeridos' ? 'Sin sugeridos con estos filtros. La recolección automática los va sumando cada 2 h, o tocá "Buscar sugeridos ahora".' : 'No hay tarjetas acá todavía.'}</div>`;
  $('#ag-pager').innerHTML = pagerHTML(d.page, d.total, d.per, 'tarjeta');
  $$('#ag-pager [data-pg]').forEach(b => b.addEventListener('click', () => {
    AG.page = Number(b.dataset.pg); AG.open = null; loadBoard(true);
    $('#ag-tabs').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }));
  if (AG.open) pintarHistorial($('#pr-view'));
}

const findLead = id => (AG.data ? AG.data.items.find(l => String(l.id) === String(id)) : null);

async function moveCard(id, to) {
  const lead = findLead(id);
  if (!lead || (!AG.data.todas && to === AG.col)) return;
  if (AG.data.todas) { try { await api('agenda_set', { id, columna: to }); toast(`${lead.name} → ${COLS.find(c => c[0] === to)[1]}`); } catch (_) { /* api ya avisó */ } return loadBoard(); }
  AG.data.items = AG.data.items.filter(l => l !== lead);
  AG.data.total--; AG.data.totales[AG.col]--; AG.data.totales[to]++;
  if (String(AG.open) === String(id)) AG.open = null;
  drawBoard();
  try { await api('agenda_set', { id, columna: to }); toast(`${lead.name} → ${COLS.find(c => c[0] === to)[1]}`); }
  catch (_) { loadBoard(); }
}

function bindBoard() {
  const tabs = $('#ag-tabs'), cards = $('#ag-cards'), cps = $('#ag-cps');
  let dragId = null;
  cps.addEventListener('dragover', e => { const t = e.target.closest('.pr-cp'); if (!t || !dragId) return; e.preventDefault(); $$('.over', cps).forEach(x => x !== t && x.classList.remove('over')); t.classList.add('over'); });
  cps.addEventListener('dragleave', e => { const t = e.target.closest('.pr-cp'); t && !t.contains(e.relatedTarget) && t.classList.remove('over'); });
  cps.addEventListener('drop', async e => {
    const t = e.target.closest('.pr-cp'), l = findLead(dragId); if (!t || !l) return; e.preventDefault(); dragId = null;
    if (!t.dataset.cp) return elegirCarpeta(l);
    try { const r = await api('carpeta_meter', { id: l.id, carpeta: t.dataset.cp }, true); AG.cps = r.carpetas; l.carpeta = r.carpeta; toast(`${l.name} guardada en ${r.carpetas.find(c => c.id === r.carpeta).nombre}`); AG.carpeta ? loadBoard() : (drawCarpetas(), drawBoard()); } catch (_) { /* api ya avisó */ }
  });
  tabs.addEventListener('click', e => { const t = e.target.closest('[data-col]'); if (!t) return; AG.col = t.dataset.col; AG.etapa = AG.carpeta = AG.f.q = $('#ag-q').value = ''; AG.page = 1; AG.open = null; $$('.pr-ag-tab', tabs).forEach(x => x.classList.toggle('active', x === t)); loadBoard(true); });
  cards.addEventListener('dragstart', e => { const c = e.target.closest('.pr-bcard'); if (!c) return; dragId = c.dataset.id; c.classList.add('dragging'); tabs.classList.add('dropping'); cps.classList.add('dropping'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dragId); });
  cards.addEventListener('dragend', e => { const c = e.target.closest('.pr-bcard'); c && c.classList.remove('dragging'); tabs.classList.remove('dropping'); cps.classList.remove('dropping'); $$('.over', cps).forEach(x => x.classList.remove('over')); $$('.over', tabs).forEach(x => x.classList.remove('over')); });
  tabs.addEventListener('dragover', e => { const t = e.target.closest('[data-col]'); if (!t || !dragId || t.dataset.col === AG.col) return; e.preventDefault(); $$('.over', tabs).forEach(x => x !== t && x.classList.remove('over')); t.classList.add('over'); });
  tabs.addEventListener('dragleave', e => { const t = e.target.closest('[data-col]'); t && !t.contains(e.relatedTarget) && t.classList.remove('over'); });
  tabs.addEventListener('drop', e => { const t = e.target.closest('[data-col]'); if (!t || !dragId) return; e.preventDefault(); t.classList.remove('over'); const id = dragId; dragId = null; moveCard(id, t.dataset.col); });
  cards.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset.flip) { e.preventDefault(); e.target.click(); } });
  cards.addEventListener('click', async e => {
    const star = e.target.closest('[data-star]');
    if (star) {
      const lead = findLead(star.dataset.star); if (!lead) return;
      lead.destacado = !lead.destacado; drawBoard();
      api('agenda_set', { id: lead.id, destacado: lead.destacado }).catch(() => loadBoard());
      return;
    }
    const mv = e.target.closest('[data-move]');
    if (mv) return moveCard(mv.dataset.mid, mv.dataset.move);
    const an = e.target.closest('[data-anotar]');
    if (an) return anotarContacto(findLead(an.dataset.anotar), 'llamada', () => { loadBoard(); loadWA(); });
    const full = e.target.closest('[data-full]');
    if (full) return openLead(full.dataset.full);
    const mai = e.target.closest('[data-mailai]');
    if (mai) { mai.disabled = true; mai.querySelector('span').textContent = 'Escribiendo…'; try { const r = await api('draft_now', { id: mai.dataset.mailai }); openEmail(r.email.id); } finally { mai.disabled = false; mai.querySelector('span').textContent = 'Mail con IA'; } return; }
    const lk = e.target.closest('a');
    if (lk) {
      const canal = lk.closest('.pr-bcard-actions, .pr-cc-bt') && (/wa\.me|whatsapp/.test(lk.href) ? 'whatsapp' : lk.protocol === 'tel:' ? 'llamada' : '');
      if (canal) {
        const lead = findLead(lk.closest('[data-id]').dataset.id), texto = canal === 'whatsapp' ? (new URL(lk.href).searchParams.get('text') || '') : '';
        api('registro_toque', { id: lead.id, canal, texto }, true).catch(() => {});
        if (canal === 'whatsapp') { if (!(lead.contactos || {}).whatsapp) { TD.duda[lead.id] = 1; if (lk.dataset.waDorso != null && String(AG.open) !== String(lead.id)) return void setTimeout(() => { AG.open = lead.id; drawBoard(); }, 700); setTimeout(() => $$(`[data-tilde="${lead.id}"]`).forEach(b => { b.outerHTML = tildeWA(lead.id); }), 700); } }
        else setTimeout(() => anotarContacto(lead, canal, () => { loadBoard(); }, texto), 900);
      }
      return;
    }
    const tg = e.target.closest('[data-toggle]');
    if (tg) { const id = tg.dataset.toggle; AG.open = String(AG.open) === id ? null : id; AG.vuelta.delete(id); drawBoard(); const c = $(`.pr-bcard[data-id="${id}"]`); return c && c.scrollIntoView({ behavior: 'smooth', block: 'nearest' }); }
    const fl = e.target.closest('[data-flip]');
    if (fl) { const id = fl.dataset.flip, v = !AG.vuelta.has(id); v ? AG.vuelta.add(id) : AG.vuelta.delete(id); fl.classList.toggle('vuelta', v); }
  });
}

function addClientModal(st) {
  const m = modal('Agregar cliente', `
    <div class="pr-form2">
      <label class="pr-label">Nombre de la empresa *<input class="pr-in" id="ac-name"></label>
      <label class="pr-label">Rubro<input class="pr-in" id="ac-rubro" placeholder="ej. distribuidora de insumos cárnicos"></label>
      <label class="pr-label">Teléfono / WhatsApp<input class="pr-in" id="ac-phone"></label>
      <label class="pr-label">Mail<input class="pr-in" id="ac-email" type="email"></label>
      <label class="pr-label">Web<input class="pr-in" id="ac-web" placeholder="https://…"></label>
      <label class="pr-label">Ciudad<input class="pr-in" id="ac-city"></label>
      <label class="pr-label">Provincia<select class="pr-in" id="ac-prov"><option value=""></option>${st.provincias.map(p => `<option>${esc(p)}</option>`).join('')}</select></label>
      <label class="pr-label">Dirección<input class="pr-in" id="ac-addr"></label>
    </div>
    <label class="pr-label">Notas<textarea class="pr-in" id="ac-notes" rows="3"></textarea></label>
    <label class="pr-check"><input type="checkbox" id="ac-ai" checked> Que la IA lo analice y le sugiera productos</label>
    <div class="pr-row end"><button class="pr-btn ghost" id="ac-cancel">Cancelar</button><button class="pr-btn" id="ac-ok">Agregar a mi agenda</button></div>`);
  $('#ac-cancel', m.el).addEventListener('click', m.close);
  $('#ac-ok', m.el).addEventListener('click', async () => {
    const v = id => $(id, m.el).value.trim();
    const r = await api('lead_add', { name: v('#ac-name'), rubro: v('#ac-rubro'), phone: v('#ac-phone'), email: v('#ac-email'), website: v('#ac-web'),
      city: v('#ac-city'), province: v('#ac-prov'), address: v('#ac-addr'), notes: v('#ac-notes'), analizar: $('#ac-ai', m.el).checked });
    m.close(); toast(r.nueva ? 'Cliente agregado a tu agenda' : 'Ya existía: lo pasé a tu agenda');
    if (r.pendientes) runQueue();
    loadBoard();
  });
}

// ---------- Contactos del celular ----------
// Android (Chrome) deja elegir contactos desde la web. iPhone y computadora no: ahí se sube el .vcf.
async function phoneContacts() {
  if (!(navigator.contacts && navigator.contacts.select)) return vcfModal();
  let picked;
  try { picked = await navigator.contacts.select(['name', 'tel', 'email'], { multiple: true }); }
  catch (e) { return vcfModal('El celular no dejó abrir los contactos. Podés subirlos en un archivo:'); }
  if (picked.length) previewContacts(picked.map(c => ({ name: (c.name || [])[0], tels: c.tel, emails: c.email })));
}

function vcfModal(why) {
  const m = modal('Traer del celular', `
    <p class="pr-p">${esc(why || 'Este navegador no deja elegir contactos directamente. Subilos en un archivo:')}</p>
    <ul class="pr-p sm"><li><b>Android:</b> abrí este panel en Chrome y tocá el mismo botón, sin archivo. O en Contactos → Exportar a archivo.</li>
      <li><b>iPhone:</b> Contactos → Listas → mantené apretada una lista → Exportar.</li></ul>
    <label class="pr-drop"><input type="file" id="vc-file" accept=".vcf,text/vcard,text/x-vcard" hidden><b>Elegí el archivo</b><span class="pr-muted sm">.vcf</span></label>
    <div id="vc-err"></div>`);
  $('#vc-file', m.el).addEventListener('change', async e => {
    const f = e.target.files[0]; if (!f) return;
    const list = parseVCF(await f.text());
    if (!list.length) { $('#vc-err', m.el).innerHTML = '<div class="pr-err">No encontré contactos con teléfono o mail en ese archivo.</div>'; e.target.value = ''; return; }
    m.close(); previewContacts(list);
  });
}

function parseVCF(text) {
  const qp = v => { try { return decodeURIComponent(v.replace(/%/g, '%25').replace(/=([0-9A-F]{2})/gi, '%$1')); } catch (_) { return v; } };
  const un = v => v.replace(/\\n/gi, ' ').replace(/\\([,;:\\])/g, '$1').trim();
  const lines = [];
  for (const l of text.split(/\r?\n/)) {  // une los renglones cortados (los del Android viejo terminan en "=")
    const k = lines.length - 1, prev = k >= 0 ? lines[k] : '';
    if (/^[^:]*QUOTED-PRINTABLE[^:]*:/i.test(prev) && prev.endsWith('=')) lines[k] = prev.slice(0, -1) + l;
    else if (k >= 0 && /^[ \t]/.test(l)) lines[k] = prev + l.slice(1);
    else lines.push(l);
  }
  const out = []; let c = null;
  for (const line of lines) {
    if (/^BEGIN:VCARD/i.test(line)) { c = { name: '', n: '', org: '', tels: [], emails: [] }; continue; }
    if (!c) continue;
    if (/^END:VCARD/i.test(line)) { c.name = c.name || c.n || c.org; if (c.tels.length || c.emails.length) out.push(c); c = null; continue; }
    const i = line.indexOf(':'); if (i < 0) continue;
    const head = line.slice(0, i).replace(/^[\w-]+\./, ''), key = head.split(';')[0].toUpperCase();
    let v = line.slice(i + 1); if (/QUOTED-PRINTABLE/i.test(head)) v = qp(v);
    if (key === 'FN') c.name = un(v);
    else if (key === 'N') { const p = v.split(/(?<!\\);/).map(un); c.n = [p[1], p[2], p[0]].filter(Boolean).join(' '); }
    else if (key === 'ORG') c.org = v.split(/(?<!\\);/).map(un).filter(Boolean).join(' ');
    else if (key === 'TEL') c.tels.push(un(v).replace(/^tel:/i, ''));
    else if (key === 'EMAIL') c.emails.push(un(v));
  }
  return out;
}

function previewContacts(raw) {
  const uniq = a => [...new Set((a || []).map(x => String(x || '').trim()).filter(Boolean))];
  const uniqTel = a => { const seen = new Set(); return uniq(a).filter(t => { const k = t.replace(/\D/g, '').slice(-10); return seen.has(k) ? false : seen.add(k); }); };
  const list = raw.map(c => ({ name: String(c.name || '').trim(), tels: uniqTel(c.tels), emails: uniq(c.emails) })).filter(c => c.tels.length || c.emails.length)
    .sort((a, b) => (a.name || '~').localeCompare(b.name || '~', 'es'));
  if (!list.length) return toast('Esos contactos no tienen teléfono ni mail', 'err');
  const m = modal('Elegí a quién sumar', `
    <div class="pr-row" style="margin-top:0"><input class="pr-in" id="pc-q" placeholder="Buscar…"><button class="pr-btn ghost sm" id="pc-all">Todos</button><button class="pr-btn ghost sm" id="pc-none">Ninguno</button></div>
    <div class="pr-pclist" id="pc-list">${list.map((c, i) => `<label class="pr-pc"><input type="checkbox" data-i="${i}" checked><span><b>${esc(c.name || 'Sin nombre')}</b><small>${esc([c.tels[0], c.emails[0]].filter(Boolean).join(' · '))}</small></span></label>`).join('')}</div>
    <label class="pr-check"><input type="checkbox" id="pc-ai"> Que la IA los analice y sugiera productos (le manda los nombres a Groq)</label>
    <div class="pr-row end"><button class="pr-btn ghost" id="pc-cancel">Cancelar</button><button class="pr-btn" id="pc-ok"></button></div>`);
  const boxes = [...m.el.querySelectorAll('[data-i]')], ok = $('#pc-ok', m.el);
  const count = () => { const n = boxes.filter(b => b.checked).length; ok.textContent = `Sumar ${fmtN(n)} a mi agenda`; ok.disabled = !n; };
  const setAll = v => { boxes.forEach(b => { if (!b.closest('.pr-pc').hidden) b.checked = v; }); count(); };
  m.el.addEventListener('change', count); count();
  $('#pc-all', m.el).addEventListener('click', () => setAll(true));
  $('#pc-none', m.el).addEventListener('click', () => setAll(false));
  $('#pc-q', m.el).addEventListener('input', e => {
    const q = e.target.value.trim().toLowerCase();
    boxes.forEach(b => { const c = list[b.dataset.i]; b.closest('.pr-pc').hidden = !!q && !(c.name + ' ' + c.tels.join(' ') + ' ' + c.emails.join(' ')).toLowerCase().includes(q); });
  });
  $('#pc-cancel', m.el).addEventListener('click', m.close);
  ok.addEventListener('click', () => {
    saveContacts(m, boxes.filter(b => b.checked).map(b => list[b.dataset.i]), $('#pc-ai', m.el).checked);
  });
}

function saveContacts(m, todo, analizar) {
  let nuevos = 0, existentes = 0, pend = 0;
  m.title('Sumando contactos');
  batchLoad(m, {
    items: todo, size: Math.max(5, Math.min(40, Math.ceil(todo.length / 12))),  // unas 12 tandas: la barra avanza seguido
    msg: 'Guardando en tu agenda. No cierres esta pantalla.', okLabel: 'Ver mi agenda',
    who: part => part.map(c => c.name || c.tels[0] || c.emails[0]).join(', '),
    send: async part => { const r = await api('contacts_import', { contacts: part, analizar }, true); nuevos += r.nuevos; existentes += r.existentes; pend += r.pendientes; },
    done: () => {
      AG.col = 'agenda'; AG.page = 1; AG.open = null;
      rerender('agenda');
      if (pend) runQueue();
      return [nuevos && `${fmtN(nuevos)} ${nuevos === 1 ? 'contacto nuevo' : 'contactos nuevos'} en tu agenda`, existentes && `${fmtN(existentes)} ya ${existentes === 1 ? 'estaba' : 'estaban'}`].filter(Boolean).join(' · ')
        + (pend ? '. La IA los va analizando de fondo.' : '');
    },
  });
}

/** Barra grande con número, qué está guardando, y "seguir desde ahí" si se corta. */
function batchLoad(m, { items, size, msg, who, send, done, okLabel }) {
  const todo = items.slice(), total = todo.length;
  let hechos = 0;
  m.el.innerHTML = `
    <div class="pr-load" id="pl">
      <div class="pr-load-n"><b id="pl-n">0</b> de ${fmtN(total)}</div>
      <div class="pr-load-bar" role="progressbar" aria-label="${esc(msg)}" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="0"><i id="pl-bar"></i></div>
      <div class="pr-load-who" id="pl-who"></div>
      <p class="pr-muted sm" id="pl-msg"></p>
      <div class="pr-row" id="pl-btns" hidden></div>
    </div>`;
  const box = $('#pl', m.el), btns = $('#pl-btns', m.el), bar = $('.pr-load-bar', m.el);
  const draw = () => { $('#pl-n', m.el).textContent = fmtN(hechos); $('#pl-bar', m.el).style.width = Math.max(4, hechos / total * 100) + '%'; bar.setAttribute('aria-valuenow', hechos); };
  const button = (label, fn) => { btns.innerHTML = `<button class="pr-btn big">${label}</button>`; btns.hidden = false; btns.firstChild.addEventListener('click', fn); };
  const warn = e => { e.preventDefault(); e.returnValue = ''; };
  const run = async () => {
    m.lock(true); btns.hidden = true; box.classList.remove('bad'); addEventListener('beforeunload', warn);
    $('#pl-msg', m.el).textContent = msg;
    try {
      while (todo.length) {
        const part = todo.slice(0, size);
        $('#pl-who', m.el).textContent = who(part); draw();
        await send(part);
        hechos += part.length; todo.splice(0, size); draw();
      }
    } catch (e) {
      box.classList.add('bad');
      $('#pl-who', m.el).textContent = 'Se cortó la carga';
      $('#pl-msg', m.el).textContent = `Ya se guardaron ${fmtN(hechos)}. Faltan ${fmtN(todo.length)}. (${e.message})`;
      button('Seguir desde ahí', run);
      return;
    } finally { m.lock(false); removeEventListener('beforeunload', warn); }
    box.classList.add('ok');
    $('#pl-who', m.el).textContent = '¡Listo!';
    $('#pl-msg', m.el).textContent = done();
    button(okLabel, m.close);
  };
  run();
}

// ---------------------------------------------------------------- Buscar
// Los rubros que el bot busca solo: cada uno con sus búsquedas y los productos que mejor le van.
const RB = { d: null, open: null };
function drawRubros() {
  const el = $('#rb'); if (!el || !RB.d) return;
  const rs = RB.d.rubros, on = rs.filter(r => r.activo), max = Math.max(1, ...rs.map(r => r.ok));
  el.innerHTML = `<div class="pr-row between wrap" style="margin-top:0"><div><h3 style="margin:0">A quién busca el bot solo</h3>
      <p class="pr-muted sm" style="margin:4px 0 0">${fmtN(on.length)} rubros y ${fmtN(on.reduce((a, r) => a + r.buscar.length, 0))} búsquedas prendidas. Prueba todas y repite más las que mejor rinden.</p></div>
      <form class="pr-rb-add" id="rb-add"><input class="pr-in" id="rb-t" maxlength="200" placeholder="Tirá un rubro: sushi, heladerías…" aria-label="Rubro nuevo"><button class="pr-btn">Sumar</button></form></div>
    <div class="pr-rb-g">${rs.map(r => { const op = RB.open === r.rubro; return `<article class="pr-rb ${r.activo ? '' : 'off'} ${op ? 'open' : ''}">
      <div class="pr-rb-h"><button class="pr-rb-t" data-rb="${esc(r.rubro)}" aria-expanded="${op}"><b>${esc(r.rubro)}</b><small>${plural(r.buscar.length, 'búsqueda')} · ${r.n ? `${plural(r.ok, 'cliente')} con mail` : 'todavía sin probar'}</small></button>
        <label class="pr-switch"><input type="checkbox" data-rbon="${esc(r.rubro)}" ${r.activo ? 'checked' : ''} aria-label="Buscar ${esc(r.rubro)}"><span></span></label></div>
      <div class="pr-rb-p">${r.productos.slice(0, op ? 8 : 5).map(p => `<img src="${esc(p.img || '')}" alt="${esc(p.name)}" title="${esc(p.name)}" loading="lazy" onerror="this.remove()">`).join('') || '<span class="pr-muted sm">La IA elige los productos empresa por empresa</span>'}</div>
      <div class="pr-load-bar sm quiet"><i style="width:${r.ok / max * 100}%"></i></div>
      ${op ? `<ul>${r.buscar.map(q => `<li><span>${esc(q.q)}${q.zona ? ` <em>${esc(q.zona)}</em>` : ''}</span><b>${q.n ? `${fmtN(q.ok)} de ${plural(q.n, 'vez', 'veces')}` : '—'}</b></li>`).join('')}</ul>
        <p class="pr-muted sm">Le recomienda: ${esc(r.productos.map(p => p.name).join(', ') || 'lo que la IA vea en su web')}.</p>${r.propio ? `<button class="pr-btn ghost sm" data-rbdel="${esc(r.rubro)}">Borrar rubro</button>` : ''}` : ''}</article>`; }).join('')}</div>`;
  $('#rb-add').addEventListener('submit', async e => {
    e.preventDefault(); const t = $('#rb-t').value.trim(); if (!t) return;
    const b = e.target.querySelector('button'); b.disabled = true; b.textContent = 'Pensando…';
    try { RB.d = await api('rubro_agregar', { texto: t }); RB.open = RB.d.nuevo; toast(`Listo, ya busca ${RB.d.nuevo}`); drawRubros(); } catch (_) { b.disabled = false; b.textContent = 'Sumar'; }
  });
  $$('[data-rb]', el).forEach(b => b.addEventListener('click', () => { RB.open = RB.open === b.dataset.rb ? null : b.dataset.rb; drawRubros(); }));
  $$('[data-rbon]', el).forEach(c => c.addEventListener('change', async () => { RB.d = await api('rubro_cambiar', { rubro: c.dataset.rbon, activo: c.checked }); drawRubros(); }));
  $$('[data-rbdel]', el).forEach(b => b.addEventListener('click', async () => { if (await confirmBox('Borrar rubro', 'Deja de buscar ese tipo de empresas. Las que ya encontró quedan.', 'Borrar', true)) { RB.d = await api('rubro_cambiar', { rubro: b.dataset.rbdel, borrar: true }); drawRubros(); } }));
}
VIEWS.buscar = async () => {
  api('rubros').then(d => { RB.d = d; drawRubros(); }).catch(e => { const el = $('#rb'); if (el) el.innerHTML = `<div class="pr-err">${esc(e.message)}</div>`; });
  const st = S.status || await refreshStatus();
  await loadProducts();
  const b = st.settings.busqueda, sug = S.suggestion;
  const hasG = st.keys.google;
  $('#pr-view').innerHTML = `
    <section class="pr-card" id="rb">${skel('rows')}</section>
    <h3 class="pr-sec">Hacer una búsqueda puntual</h3>
    <div class="pr-grid2 wide-left">
      <div class="pr-card">
        <h3>1. ¿Qué clientes buscás?</h3>
        <textarea id="pr-obj" rows="2" class="pr-in">${esc((sug && sug._obj) || b.objetivo)}</textarea>
        <div class="pr-row wrap"><button class="pr-btn" id="pr-suggest">Sugerir búsquedas con IA</button><span class="pr-muted sm">La IA propone cómo buscarlos y qué productos les sirven.</span></div>
        <div id="pr-sug-info">${sug ? sugInfo(sug) : ''}</div>

        <h3>2. Búsquedas</h3>
        <label class="pr-label">En Google Maps <span class="pr-muted">(una por chip)</span></label>
        ${chips('pr-queries', sug ? sug.consultas : [], 'ej: distribuidora insumos frigoríficos')}
        <label class="pr-label">Palabras clave para OpenStreetMap <span class="pr-muted">(raíces sin tildes)</span></label>
        ${chips('pr-keywords', sug ? sug.palabras_clave : [], 'ej: frigorif')}

        <h3>3. Dónde</h3>
        <label class="pr-check"><input type="checkbox" id="pr-all-ar" checked> Toda Argentina</label>
        <div class="pr-provs" id="pr-provs">${st.provincias.map(p => `<label class="pr-check"><input type="checkbox" value="${esc(p)}"> ${esc(p)}</label>`).join('')}</div>

        <h3>4. Fuentes</h3>
        <div class="pr-row wrap">
          <label class="pr-check ${hasG ? '' : 'disabled'}"><input type="checkbox" id="pr-src-google" ${hasG ? 'checked' : 'disabled'}> Google Maps ${hasG ? '' : '<span class="pr-muted">(falta la clave — ver Ajustes)</span>'}</label>
          <label class="pr-check ${st.keys.web ? '' : 'disabled'}"><input type="checkbox" id="pr-src-web" ${st.keys.web ? 'checked' : 'disabled'}> Búsqueda web ${st.keys.web ? '' : '<span class="pr-muted">(falta la clave)</span>'}</label>
          <label class="pr-check"><input type="checkbox" id="pr-src-datos" checked> Datos abiertos (datos.gob.ar)</label>
          <label class="pr-check"><input type="checkbox" id="pr-src-osm" ${hasG ? '' : 'checked'}> OpenStreetMap (gratis)</label>
        </div>
        <div class="pr-row wrap">
          <label class="pr-label inline">Máximo por búsqueda <input type="number" id="pr-max" class="pr-in sm" value="${b.max_por_consulta}" min="5" max="60"></label>
          <label class="pr-check"><input type="checkbox" id="pr-auto" checked> Analizar cada empresa con IA automáticamente</label>
        </div>
        <div class="pr-row wrap"><button class="pr-btn big" id="pr-go">Buscar empresas</button>
          ${sug && sug.competencia && sug.competencia.length ? '<button class="pr-btn ghost" id="pr-go-comp">Buscar competencia</button>' : ''}
          <button class="pr-btn ghost" id="pr-save-harvest" title="La recolección automática va a usar estas búsquedas cada 2 horas">Usar para la recolección automática</button></div>
      </div>
      <div>
        <div class="pr-card">
          <h3>Importar una base</h3>
          <p class="pr-p pr-muted sm">CSV o Excel exportado de Claves, BDAR, Index, Nuevos Negocios, cámaras empresarias, etc. Detecta solo las columnas (razón social, mail, teléfono, web, localidad…).</p>
          <select id="pr-imp-src" class="pr-in"><option>Claves</option><option>BDAR</option><option>Index</option><option>Nuevos Negocios</option><option>Cámara / Asociación</option><option>Otra base</option></select>
          <label class="pr-drop" id="pr-drop"><input type="file" id="pr-file" accept=".csv,.xlsx,.xls,.txt" hidden><b>Elegí o arrastrá el archivo</b><span class="pr-muted sm">.csv · .xlsx</span></label>
          <div id="pr-imp-res"></div>
        </div>
        <div class="pr-card">
          <h3>Leer una página</h3>
          <p class="pr-p pr-muted sm">Pegá la página de socios de una cámara, un directorio o una guía de proveedores: la IA saca las empresas que figuran y las analiza. Solo lee páginas que lo permiten (robots.txt).</p>
          <div class="pr-row" style="margin-top:4px"><input class="pr-in" id="pr-page-url" placeholder="https://www.camara.org.ar/socios"><button class="pr-btn sm" id="pr-page-go">Leer</button></div>
        </div>
        <div class="pr-card">
          <h3>Búsquedas anteriores</h3>
          <div id="pr-searches" class="pr-muted sm">${loadingHTML('Trayendo las búsquedas…')}</div>
        </div>
      </div>
    </div>`;
  bindChips('pr-queries'); bindChips('pr-keywords');
  const allAr = $('#pr-all-ar');
  const syncProv = () => $$('#pr-provs input').forEach(i => { i.disabled = allAr.checked; });
  allAr.addEventListener('change', syncProv); syncProv();
  $('#pr-suggest').addEventListener('click', doSuggest);
  $('#pr-go').addEventListener('click', () => startSearch(false));
  $('#pr-go-comp') && $('#pr-go-comp').addEventListener('click', () => startSearch(true));
  $('#pr-save-harvest').addEventListener('click', async () => {
    const zonas = $('#pr-all-ar').checked ? [] : $$('#pr-provs input:checked').map(i => i.value);
    const v = Object.assign({}, st.settings.recoleccion, { objetivo: $('#pr-obj').value.trim(), consultas: chipValues('pr-queries'), palabras: chipValues('pr-keywords'), zonas });
    if (!v.consultas.length && !v.palabras.length) return toast('Agregá al menos una búsqueda', 'err');
    await api('settings_save', { section: 'recoleccion', value: v });
    toast('Listo: la recolección automática va a usar estas búsquedas'); refreshStatus();
  });
  bindImport();
  $('#pr-page-go').addEventListener('click', async () => {
    const r = await api('page_import', { url: $('#pr-page-url').value.trim(), objetivo: $('#pr-obj').value.trim() });
    toast(`Leyendo la página (búsqueda #${r.search.id})`); $('#pr-page-url').value = ''; runQueue(); loadSearches();
  });
  loadSearches();
};

function sugInfo(s) {
  const prods = (s.productos_foco || []).map(prodById).filter(Boolean);
  return `<div class="pr-sug"><div><b>Cliente ideal:</b> ${esc(s.perfil || '')}</div>
    ${prods.length ? `<div class="pr-thumbs">${prods.map(p => `<span class="pr-thumb" title="${esc(p.name)}"><img src="${esc(p.img)}" alt="">${esc(p.name)}</span>`).join('')}</div>` : ''}
    ${s.competencia && s.competencia.length ? `<div class="pr-muted sm">Para encontrar competencia: ${s.competencia.map(esc).join(' · ')}</div>` : ''}</div>`;
}

async function doSuggest() {
  const btn = $('#pr-suggest'); btn.disabled = true; btn.textContent = 'Pensando…';
  try {
    const obj = $('#pr-obj').value.trim();
    const s = await api('suggest', { objetivo: obj });
    s._obj = obj; S.suggestion = s;
    await rerender('buscar');
    toast(S.view === 'buscar' ? 'Listo: revisá y ajustá las búsquedas' : 'Las búsquedas sugeridas ya están en Buscar');
  } catch (_) { btn.disabled = false; btn.textContent = 'Sugerir búsquedas con IA'; }
}

async function startSearch(competencia) {
  const zones = $('#pr-all-ar').checked ? ['Argentina'] : $$('#pr-provs input:checked').map(i => i.value);
  if (!zones.length) return toast('Elegí al menos una provincia o Toda Argentina', 'err');
  const sources = [$('#pr-src-google').checked && 'google', $('#pr-src-web').checked && 'web', $('#pr-src-datos').checked && 'datos', $('#pr-src-osm').checked && 'osm'].filter(Boolean);
  const queries = competencia ? (S.suggestion.competencia || []) : chipValues('pr-queries');
  const keywords = competencia ? [] : chipValues('pr-keywords');
  const objetivo = competencia ? 'Competidores de EBTOOLS: ' + $('#pr-obj').value.trim() : $('#pr-obj').value.trim();
  const n = zones.length * ((sources.includes('google') ? queries.length : 0) + (sources.includes('web') ? queries.length : 0) + (sources.includes('osm') ? 1 : 0)) + (sources.includes('datos') ? Math.min(4, keywords.length || 2) : 0);
  if (n > 40 && !await confirmBox('Búsqueda grande', `Esto arma <b>${n} búsquedas</b>. Puede tardar varios minutos y gastar cuota de Google/Groq. ¿Seguimos?`, 'Buscar')) return;
  const r = await api('search_start', { objetivo, queries, keywords, zones, sources, max: Number($('#pr-max').value) || 40, auto_analyze: $('#pr-auto').checked });
  toast(r.repetida ? 'Esa búsqueda ya está en marcha' : `Búsqueda #${r.search.id} en marcha (${r.tareas} tareas)`);
  S.leads.search_id = r.search.id;
  runQueue();
  loadSearches();
}

async function loadSearches() {
  const r = await api('searches', {}, true);
  const el = $('#pr-searches'); if (!el) return;
  el.innerHTML = r.searches.length ? `<table class="pr-table compact"><tbody>${r.searches.slice(0, 15).map(s => `
    <tr><td><b>#${s.id}</b> ${esc((s.objetivo || '').slice(0, 60))}<div class="pr-muted sm">${(s.sources || []).join(' + ')} · ${(s.zones || []).slice(0, 3).join(', ')}${(s.zones || []).length > 3 ? '…' : ''} · ${ago(s.created_at)}</div></td>
    <td class="r">${fmtN(s.nuevos)} nuevas<div class="pr-muted sm">${s.status === 'corriendo' ? 'corriendo…' : 'lista'}</div></td>
    <td><button class="pr-btn ghost sm" data-sid="${s.id}">Ver</button></td></tr>`).join('')}</tbody></table>` : 'Todavía no hiciste búsquedas.';
  $$('[data-sid]', el).forEach(b => b.addEventListener('click', () => { S.leads = Object.assign(S.leads, { search_id: b.dataset.sid, page: 1 }); go('empresas'); }));
}

function parseCSV(text) {
  const first = text.split(/\r?\n/)[0] || '';
  const delim = [';', ',', '\t', '|'].map(d => [d, first.split(d).length]).sort((a, b) => b[1] - a[1])[0][0];
  const rows = []; let row = [], cur = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"' && text[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; }
    else if (ch === '"') q = true;
    else if (ch === delim) { row.push(cur); cur = ''; }
    else if (ch === '\n' || ch === '\r') { if (ch === '\r' && text[i + 1] === '\n') i++; row.push(cur); rows.push(row); row = []; cur = ''; }
    else cur += ch;
  }
  if (cur || row.length) { row.push(cur); rows.push(row); }
  return rows;
}
function loadScript(src) { return new Promise((res, rej) => { const s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = rej; document.head.appendChild(s); }); }

function bindImport() {
  const drop = $('#pr-drop'), file = $('#pr-file');
  ['dragover', 'dragenter'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add('over'); }));
  ['dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, () => drop.classList.remove('over')));
  drop.addEventListener('drop', e => { e.preventDefault(); if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]); });
  file.addEventListener('change', () => file.files[0] && handleFile(file.files[0]));
}

async function handleFile(f) {
  const out = $('#pr-imp-res');
  out.innerHTML = loadingHTML('Leyendo el archivo…');
  try {
    let rows;
    if (/\.xlsx?$/i.test(f.name)) {
      if (!window.XLSX) await loadScript('https://cdn.sheetjs.com/xlsx-0.20.3/package/dist/xlsx.full.min.js');
      const wb = window.XLSX.read(await f.arrayBuffer(), { type: 'array' });
      rows = window.XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]], { header: 1, raw: false, defval: '' });
    } else {
      const buf = await f.arrayBuffer();
      let text = new TextDecoder('utf-8').decode(buf);
      if (text.includes('\uFFFD')) text = new TextDecoder('windows-1252').decode(buf);
      rows = parseCSV(text);
    }
    if (rows.length < 2) throw new Error('El archivo no tiene filas.');
    const ok = await confirmBox('Importar ' + f.name, `Se van a importar <b>${fmtN(rows.length - 1)}</b> filas como fuente <b>${esc($('#pr-imp-src').value)}</b> y la IA las va a analizar de a poco.`, 'Importar');
    if (!ok) { out.innerHTML = ''; return; }
    out.innerHTML = '';
    const source = $('#pr-imp-src').value, objetivo = $('#pr-obj') ? $('#pr-obj').value : '';
    let id = 0, cab = null, leidas = 0, nuevas = 0, cols = {};
    batchLoad(modal('Importando ' + f.name, ''), {
      items: rows, size: 150, msg: 'Guardando las empresas de la planilla. No cierres esta pantalla.', okLabel: 'Listo', who: () => source,
      send: async part => {  // de a tandas: cada una lleva los títulos de las columnas
        const r = await api('import', { rows: cab ? [cab, ...part] : part, source, objetivo, search_id: id || undefined }, true);
        if (!cab) { cab = r.cabecera; cols = r.columnas; } id = r.search_id; leidas += r.leidas; nuevas += r.nuevas;
      },
      done: () => {
        out.innerHTML = `<div class="pr-ok">Leídas ${fmtN(leidas)} · nuevas ${fmtN(nuevas)}.<br><span class="pr-muted sm">Columnas detectadas: ${Object.entries(cols).map(([k, v]) => `${esc(k)} ← "${esc(v)}"`).join(', ')}</span></div>`;
        S.leads.search_id = id;
        runQueue(); loadSearches();
        return `${fmtN(nuevas)} empresas nuevas de ${fmtN(leidas)} leídas. La IA las va analizando de fondo.`;
      },
    });
  } catch (e) { out.innerHTML = `<div class="pr-err">${esc(e.message)}</div>`; }
}

// ---------------------------------------------------------------- Empresas
VIEWS.empresas = async () => {
  await loadProducts();
  const f = S.leads;
  $('#pr-view').innerHTML = `
    <div class="pr-toolbar">
      <input class="pr-in" id="pr-q" placeholder="Buscar por nombre…" value="${esc(f.q)}">
      <select class="pr-in" id="pr-f-tipo"><option value="">Todos los tipos</option><option value="cliente">Clientes potenciales</option><option value="competidor">Competidores</option><option value="descartar">No sirven</option><option value="sin">Sin analizar</option></select>
      <select class="pr-in" id="pr-f-status"><option value="">Todos los estados</option>${Object.entries(STATUS).filter(([k]) => k !== 'prueba').map(([k, v]) => `<option value="${k}">${v[0]}</option>`).join('')}</select>
      <select class="pr-in" id="pr-f-score"><option value="">Cualquier puntaje</option><option value="40">40+</option><option value="60">60+</option><option value="75">75+</option></select>
      <label class="pr-check"><input type="checkbox" id="pr-f-mail" ${f.con_mail ? 'checked' : ''}> Con mail</label>
      <select class="pr-in" id="pr-f-sort"><option value="score">Mejor puntaje</option><option value="nuevos">Más nuevas</option><option value="actualizados">Últimas actualizadas</option><option value="nombre">Nombre</option></select>
      ${f.search_id ? `<span class="pr-pill">Búsqueda #${esc(f.search_id)} <button id="pr-f-clear-s" aria-label="Quitar filtro">✕</button></span>` : ''}
      <button class="pr-btn ghost sm" id="pr-export">Exportar CSV</button>
    </div>
    <div class="pr-bulk" id="pr-bulk" hidden>
      <b id="pr-bulk-n"></b>
      <button class="pr-btn sm" data-b="draft">Generar mails</button>
      <button class="pr-btn ghost sm" data-b="analyze">Re-analizar</button>
      <button class="pr-btn ghost sm" data-b="cliente">Es cliente</button>
      <button class="pr-btn ghost sm" data-b="competidor">Es competidor</button>
      <button class="pr-btn ghost sm" data-b="discard">Descartar</button>
      <button class="pr-btn ghost sm" data-b="dnc">No contactar</button>
      <button class="pr-btn ghost sm danger" data-b="delete">Borrar</button>
    </div>
    <div class="pr-card flush"><div id="pr-leads"></div></div>
    <div class="pr-pager" id="pr-pager"></div>`;
  $('#pr-f-tipo').value = f.tipo; $('#pr-f-status').value = f.status; $('#pr-f-score').value = f.min_score; $('#pr-f-sort').value = f.sort;
  let qt;
  $('#pr-q').addEventListener('input', e => { clearTimeout(qt); qt = setTimeout(() => { f.q = e.target.value; f.page = 1; renderLeads(); }, 300); });
  [['#pr-f-tipo', 'tipo'], ['#pr-f-status', 'status'], ['#pr-f-score', 'min_score'], ['#pr-f-sort', 'sort']].forEach(([sel, k]) =>
    $(sel).addEventListener('change', e => { f[k] = e.target.value; f.page = 1; renderLeads(); }));
  $('#pr-f-mail').addEventListener('change', e => { f.con_mail = e.target.checked; f.page = 1; renderLeads(); });
  $('#pr-f-clear-s') && $('#pr-f-clear-s').addEventListener('click', () => { f.search_id = ''; rerender('empresas'); });
  $('#pr-export').addEventListener('click', async () => { const r = await api('leads_export', f); download('empresas-ebtools.csv', r.csv, 'text/csv'); });
  $$('#pr-bulk [data-b]').forEach(b => b.addEventListener('click', () => bulk(b.dataset.b)));
  renderLeads();
};

async function renderLeads() {
  const el = $('#pr-leads'); if (!el) return;
  const seq = S.leadsSeq = (S.leadsSeq || 0) + 1;
  if (el.childElementCount) el.classList.add('dim'); else el.innerHTML = skel('rows');
  let r;
  try { r = await api('leads', S.leads); }
  catch (e) { if (seq === S.leadsSeq) { el.classList.remove('dim'); el.innerHTML = `<div class="pr-empty err">${esc(e.message)}</div>`; } return; }
  if (seq !== S.leadsSeq) return;
  el.classList.remove('dim');
  if (!r.leads.length) {
    el.innerHTML = `<div class="pr-empty">No hay empresas con estos filtros. <button class="pr-btn ghost sm" id="pr-to-search">Hacer una búsqueda</button></div>`;
    $('#pr-to-search').addEventListener('click', () => go('buscar'));
    $('#pr-pager').innerHTML = ''; return;
  }
  el.innerHTML = `<div class="pr-table-wrap"><table class="pr-table hover">
    <thead><tr><th class="cb"><input type="checkbox" id="pr-all"></th><th>Empresa</th><th>Tipo</th><th>Puntaje</th><th>Contacto</th><th>Estado</th><th></th></tr></thead>
    <tbody>${r.leads.map(l => `<tr data-id="${l.id}">
      <td class="cb"><input type="checkbox" class="pr-cb" value="${l.id}" ${S.sel.has(String(l.id)) ? 'checked' : ''}></td>
      <td><b>${esc(l.name)}</b><div class="pr-muted sm">${esc([l.city, l.province].filter(Boolean).join(', ') || '—')} · ${esc(l.source || '')}${l.types ? ' · ' + esc(String(l.types).slice(0, 40)) : ''}</div></td>
      <td>${l.tipo ? badge(TIPO, l.tipo) : '<span class="pr-muted sm">analizando…</span>'}</td>
      <td>${scoreBar(l.score)}</td>
      <td class="sm">${l.email ? `<div>${esc(l.email)}</div>` : '<div class="pr-muted">sin mail</div>'}${l.phone ? `<div class="pr-muted">${esc(l.phone)}</div>` : ''}</td>
      <td>${tildesHTML(l) || badge(STATUS, l.status)}${l.do_not_contact ? ' <span class="pr-badge red">No contactar</span>' : ''}${l.last_error ? ` <span title="${esc(l.last_error)}">⚠️</span>` : ''}</td>
      <td class="r"><button class="pr-btn ghost sm" data-open="${l.id}">Ver</button></td></tr>`).join('')}</tbody></table></div>`;
  $('#pr-pager').innerHTML = pagerHTML(r.page, r.total, r.per, 'empresa');
  $$('#pr-pager [data-pg]').forEach(b => b.addEventListener('click', () => { S.leads.page = Number(b.dataset.pg); el.scrollIntoView({ behavior: 'smooth', block: 'start' }); renderLeads(); }));
  $$('.pr-cb', el).forEach(cb => cb.addEventListener('change', () => { cb.checked ? S.sel.add(cb.value) : S.sel.delete(cb.value); syncBulk(); }));
  $('#pr-all').addEventListener('change', e => { $$('.pr-cb', el).forEach(cb => { cb.checked = e.target.checked; e.target.checked ? S.sel.add(cb.value) : S.sel.delete(cb.value); }); syncBulk(); });
  $$('tbody tr', el).forEach(tr => tr.addEventListener('click', e => { if (!e.target.closest('input,button') || e.target.dataset.open) openLead(tr.dataset.id); }));
  syncBulk();
}
function syncBulk() { const b = $('#pr-bulk'); if (!b) return; b.hidden = !S.sel.size; $('#pr-bulk-n').textContent = `${S.sel.size} seleccionada${S.sel.size === 1 ? '' : 's'}`; }

async function bulk(action) {
  const ids = Array.from(S.sel);
  const labels = { draft: 'generar mails para', analyze: 're-analizar', discard: 'descartar', dnc: 'marcar "no contactar" a', delete: 'BORRAR', competidor: 'marcar como competidor a', cliente: 'marcar como cliente a' };
  if (!await confirmBox('Confirmar', `¿Querés ${labels[action]} ${ids.length} empresa${ids.length === 1 ? '' : 's'}?`, 'Sí', action === 'delete')) return;
  const r = await api('leads_bulk', { ids, action });
  S.sel.clear(); toast(`Hecho (${r.n})`);
  if (r.pendientes) runQueue();
  renderLeads(); refreshStatus();
}

async function openLead(id) {
  const m = modal('Empresa', skel('blocks'), { wide: true });
  m.el.dataset.ficha = id; m.el.addEventListener('cambio', () => draw());
  const draw = async () => {
    const { lead: l } = await api('lead', { id });
    const a = l.analysis || {};
    const comp = a.competencia || {};
    m.el.innerHTML = `
      <div class="pr-lead-head">
        <div><h2>${esc(l.name)}</h2><div class="pr-muted">${esc([l.address, l.city, l.province].filter(Boolean).join(' · '))}</div>
          <div class="pr-row wrap">${l.tipo ? badge(TIPO, l.tipo) : ''}${badge(STATUS, l.status)}${l.do_not_contact ? '<span class="pr-badge red">No contactar</span>' : ''}${tildesHTML(l)}<span class="pr-muted sm">Fuente: ${esc(l.source)} · ref. links: <code>?m=${esc(l.token)}</code></span></div></div>
        <div class="pr-big-score">${l.score != null ? l.score : '—'}<span>puntaje</span></div>
      </div>
      <div class="pr-grid2">
        <div>
          <h4>Contacto</h4>
          <dl class="pr-dl">
            <dt>Mail</dt><dd><input class="pr-in sm" id="pr-l-email" value="${esc(l.email || '')}" placeholder="sin mail"> ${(l.emails || []).length > 1 ? `<div class="pr-muted sm">Otros: ${(l.emails || []).filter(x => x !== l.email).map(esc).join(', ')}</div>` : ''}${l.email ? '' : '<button class="pr-btn ghost sm" id="pr-l-contacto" style="margin-top:6px">Buscar su mail</button>'}</dd>
            <dt>Teléfono</dt><dd>${esc(l.phone || '—')}</dd>
            <dt>Web</dt><dd>${l.website ? `<a href="${esc(l.website)}" target="_blank" rel="noopener">${esc(l.website)}</a>` : '—'}</dd>
            <dt>WhatsApp</dt><dd>${waNumber(l) ? `<a href="${esc(contactLinks(l).wa)}" target="_blank" rel="noopener">abrir</a> ${tildeWA(l.id, (l.contactos || {}).whatsapp)}` : '—'}</dd>
            <dt>Instagram</dt><dd>${l.instagram ? `<a href="${esc(l.instagram)}" target="_blank" rel="noopener">abrir</a>` : '—'}</dd>
            <dt>Maps</dt><dd>${l.maps_url ? `<a href="${esc(l.maps_url)}" target="_blank" rel="noopener">ver en mapa</a>` : '—'} ${l.rating ? `· ★ ${l.rating} (${fmtN(l.reviews)})` : ''}</dd>
            <dt>Rubro</dt><dd>${esc(a.rubro || l.types || '—')}</dd>
          </dl>
          <div class="pr-row"><button class="pr-btn ghost sm" id="pr-l-save">Guardar el mail</button></div>
        </div>
        <div>
          <h4>Qué dice la IA</h4>
          ${a.resumen ? `<p class="pr-p">${esc(a.resumen)}</p><p class="pr-p"><b>Por qué:</b> ${esc(a.por_que || '')}</p><p class="pr-p"><b>Gancho:</b> ${esc(a.angulo || '')}</p>
            ${l.tipo === 'competidor' ? `<p class="pr-p"><b>Vende parecido:</b> ${esc((comp.productos_similares || []).join(', ') || '—')}<br><b>Fortalezas:</b> ${esc(comp.fortalezas || '—')}<br><b>Notas:</b> ${esc(comp.notas || '—')}</p>` : ''}
            <h4>Productos recomendados</h4>
            <div class="pr-prod-list">${l.productos.map(p => `<div class="pr-prod"><img src="${esc(p.img)}" alt=""><div><b>${esc(p.name)}</b><div class="pr-muted sm">${esc(p.subcategoria || p.categoria)}</div></div></div>`).join('') || '<span class="pr-muted">Ninguno</span>'}</div>`
            : `<p class="pr-muted">Todavía no se analizó.${l.last_error ? ' Último error: ' + esc(l.last_error) : ''}</p>`}
        </div>
      </div>
      ${filtroHTML(l)}
      <div class="pr-row between" style="margin:18px 0 8px"><h4 style="margin:0">Notas</h4><span class="pr-row wrap" style="margin:0">${carpetaChip(l)}<button class="pr-btn ghost sm" id="pr-l-anotar">Anotar una llamada o visita</button><button class="pr-cbtn compro" data-compro="${l.id}">${TILDE}<span>Me compró</span></button></span></div>
      ${notasHTML(l)}
      <h4>Mails</h4>
      ${l.emails_list.length ? `<table class="pr-table compact"><tbody>${l.emails_list.map(e => `<tr><td>${badge(ESTADO_MAIL, e.status)} ${e.kind === 'seguimiento' ? '<span class="pr-badge gray">seguimiento</span>' : ''}</td><td>${esc(e.subject)}</td><td class="pr-muted sm">${fmtDate(e.sent_at || e.created_at)}</td><td class="r"><button class="pr-btn ghost sm" data-em="${e.id}">Abrir</button></td></tr>`).join('')}</tbody></table>` : '<p class="pr-muted">Ninguno todavía.</p>'}
      <div class="pr-row end wrap sticky">
        <button class="pr-btn ghost sm" id="pr-l-reanal">Re-analizar (leer web de nuevo)</button>
        <button class="pr-btn ghost sm" id="pr-l-dnc">${l.do_not_contact ? 'Permitir contacto' : 'No contactar'}</button>
        <button class="pr-btn" id="pr-l-draft" ${l.do_not_contact ? 'disabled' : ''}>Generar mail con IA</button>
      </div>`;
    $('#pr-l-save', m.el).addEventListener('click', async () => { await api('lead_update', { id, fields: { email: $('#pr-l-email', m.el).value.trim() } }); toast('Guardado'); });
    TD.l[l.id] = l;
    pintarHistorial(m.el);
    $$('[data-fallo]', m.el).forEach(b => b.addEventListener('click', () => corregirFiltro(l, b.dataset.fallo, () => draw())));
    $('#pr-l-anotar', m.el).addEventListener('click', () => anotarContacto(l, '', () => draw()));
    const lc = $('#pr-l-contacto', m.el);
    lc && lc.addEventListener('click', async () => { const r = await api('contacto', { id }), h = r.hallado; toast(h.email ? 'Encontré su mail' : h.phone ? 'No publica su mail, pero encontré el teléfono' : 'No tiene el mail publicado'); draw(); });
    $('#pr-l-dnc', m.el).addEventListener('click', async () => { await api('lead_update', { id, fields: { do_not_contact: !l.do_not_contact } }); draw(); });
    $('#pr-l-reanal', m.el).addEventListener('click', async e => { e.target.disabled = true; e.target.textContent = 'Analizando…'; try { await api('analyze_now', { id, refetch: true }); } finally { draw(); } });
    $('#pr-l-draft', m.el).addEventListener('click', async e => {
      e.target.disabled = true; e.target.textContent = 'Escribiendo…';
      try { const r = await api('draft_now', { id }); m.close(); openEmail(r.email.id); } catch (_) { e.target.disabled = false; e.target.textContent = 'Generar mail con IA'; }
    });
    $$('[data-em]', m.el).forEach(b => b.addEventListener('click', () => { m.close(); openEmail(b.dataset.em); }));
  };
  draw().catch(e => { m.el.innerHTML = `<div class="pr-err">${esc(e.message)}</div>`; });
}

// ---------------------------------------------------------------- Competencia
VIEWS.competencia = async () => {
  const r = await api('competitors');
  $('#pr-view').innerHTML = `
    <div class="pr-grid2 wide-left">
      <div class="pr-card flush">
        <div class="pr-card-head"><h3>${fmtN(r.competidores.length)} competidores detectados</h3><span class="pr-muted sm">Empresas que venden lo mismo que EBTOOLS</span></div>
        ${r.competidores.length ? `<div class="pr-table-wrap"><table class="pr-table hover"><thead><tr><th>Empresa</th><th>Zona</th><th>Vende parecido</th><th>Reseñas</th></tr></thead><tbody>
        ${r.competidores.map(c => { const comp = (c.analysis || {}).competencia || {}; return `<tr data-id="${c.id}">
          <td><b>${esc(c.name)}</b>${c.website ? `<div class="sm"><a href="${esc(c.website)}" target="_blank" rel="noopener">${esc(c.website.replace(/^https?:\/\/(www\.)?/, '').slice(0, 40))}</a></div>` : ''}</td>
          <td class="sm">${esc(c.city || c.province || '—')}</td>
          <td class="sm">${esc((comp.productos_similares || []).slice(0, 4).join(', ') || '—')}<div class="pr-muted">${esc(comp.fortalezas || '')}</div></td>
          <td class="sm">${c.rating ? `★ ${c.rating} · ${fmtN(c.reviews)}` : '—'}</td></tr>`; }).join('')}</tbody></table></div>`
        : '<div class="pr-empty">Todavía no hay competidores. En Buscar, usá "Sugerir con IA" y después "Buscar competencia".</div>'}
      </div>
      <div class="pr-card">
        <div class="pr-card-head"><h3>Informe de competencia</h3><button class="pr-btn sm" id="pr-rep" ${r.competidores.length ? '' : 'disabled'}>${r.informe ? 'Actualizar' : 'Generar'} con IA</button></div>
        <div class="pr-md" id="pr-rep-body">${r.informe ? `<div class="pr-muted sm">Generado ${fmtDate(r.informe.created_at)}</div>` + md(r.informe.content) : '<p class="pr-muted">La IA cruza a todos los competidores y te arma un informe: quiénes son los más fuertes, dónde están flojos, qué zonas tienen menos competencia y qué hacer esta semana.</p>'}</div>
      </div>
    </div>`;
  $$('#pr-view tr[data-id]').forEach(tr => tr.addEventListener('click', e => { if (!e.target.closest('a')) openLead(tr.dataset.id); }));
  const rb = $('#pr-rep');
  rb && rb.addEventListener('click', async () => {
    rb.disabled = true; rb.textContent = 'Escribiendo…';
    try { const x = await api('report'); $('#pr-rep-body').innerHTML = md(x.informe.content); toast('Informe listo'); } finally { rb.disabled = false; rb.textContent = 'Actualizar con IA'; }
  });
};

// ---------------------------------------------------------------- Mails
// en automático los borradores los revisa y aprueba el bot
const botAprueba = st => !!(st.features.mail && st.settings.envio.activo && st.settings.envio.modo === 'auto');
VIEWS.mails = async () => {
  const st = S.status || await refreshStatus();
  const e = st.emails, solo = botAprueba(st);
  if (solo && S.mailsFilter === 'borrador' && !S.mailsElegido) S.mailsFilter = 'aprobado';
  const tabs = [['borrador', solo ? 'Los revisa el bot' : 'Para revisar', e.borrador], ['aprobado', 'Aprobados (en cola)', e.aprobado], ['enviado', 'Enviados', e.enviado], ['error', 'Con error', e.error]];
  $('#pr-view').innerHTML = `
    ${st.features.mail ? '<div class="pr-row between wrap"><span class="pr-muted sm">Mails que arma la IA para las empresas. También podés escribir uno vos y mandarlo a quien quieras.</span><span class="pr-row" style="margin:0"><button class="pr-btn ghost" id="pr-report">¿Llegó? Revisar envíos</button><button class="pr-btn" id="pr-write">Escribir un mail</button></span></div>' : ''}
    <div class="pr-seg">${tabs.map(([k, l, n]) => `<button data-f="${k}" class="${S.mailsFilter === k ? 'active' : ''}">${l} <span>${fmtN(n)}</span></button>`).join('')}</div>
    ${!st.keys.smtp && st.features.mail ? '<div class="pr-note">El mail todavía no está conectado: podés generar, revisar y aprobar, pero no enviar. Se conecta en Vercel con SMTP_USER y SMTP_PASS.</div>' : ''}
    ${S.mailsFilter === 'borrador' && solo ? '<div class="pr-note">No tenés que hacer nada: el bot los corrige, los aprueba o los descarta solo. Únicamente te esperan a vos los de contactos de tu celular.</div>' : ''}
    ${S.mailsFilter === 'borrador' && e.borrador && !solo ? '<div class="pr-row"><button class="pr-btn ghost sm" id="pr-approve-all">Aprobar todos los borradores</button><span class="pr-muted sm">Aprobado = listo para que el envío automático lo mande (si está prendido) o para mandarlo vos.</span></div>' : ''}
    <div class="pr-card flush"><div id="pr-mails">${loadingHTML('Trayendo los mails…')}</div></div>`;
  $$('.pr-seg button').forEach(b => b.addEventListener('click', () => { S.mailsFilter = b.dataset.f; S.mailsElegido = true; rerender('mails'); }));
  $('#pr-write') && $('#pr-write').addEventListener('click', writeMail);
  $('#pr-report') && $('#pr-report').addEventListener('click', mailReport);
  const aa = $('#pr-approve-all');
  aa && aa.addEventListener('click', async () => {
    const r = await api('emails', { status: 'borrador', limit: 500 });
    if (!await confirmBox('Aprobar todos', `Se van a aprobar ${r.emails.length} mails. No se manda nada hasta que lo hagas vos o prendas el envío automático.`, 'Aprobar')) return;
    for (const m of r.emails) await api('email_update', { id: m.id, fields: { status: 'aprobado' } }, true);
    toast('Aprobados'); await refreshStatus(); rerender('mails');
  });
  const r = await api('emails', { status: S.mailsFilter });
  $('#pr-mails').innerHTML = r.emails.length ? `<div class="pr-table-wrap"><table class="pr-table hover"><thead><tr><th>Empresa</th><th>Asunto</th><th>Para</th><th>Estado</th><th>Fecha</th></tr></thead><tbody>
    ${r.emails.map(m => `<tr data-em="${m.id}"><td><b>${esc(m.lead ? m.lead.name : '#' + m.lead_id)}</b><div class="pr-muted sm">${esc(m.lead ? (m.lead.city || m.lead.province || '') : '')}${m.kind === 'seguimiento' ? ' · seguimiento' : ''}</div></td>
      <td>${esc(m.subject)}</td><td class="sm">${esc(m.to_addr || '—')}</td><td>${badge(ESTADO_MAIL, m.status)}${m.error ? `<div class="pr-muted sm" title="${esc(m.error)}">${esc(m.error.slice(0, 50))}</div>` : ''}</td>
      <td class="pr-muted sm">${fmtDate(m.sent_at || m.created_at)}</td></tr>`).join('')}</tbody></table></div>`
    : `<div class="pr-empty">${S.mailsFilter === 'borrador' ? 'No hay borradores. En Empresas seleccioná algunas y tocá "Generar mails".' : 'No hay mails acá.'}</div>`;
  $$('#pr-mails tr[data-em]').forEach(tr => tr.addEventListener('click', () => openEmail(tr.dataset.em)));
};

/** Le pregunta a Gmail qué pasó con los últimos mails: salieron o rebotaron. */
async function mailReport() {
  const r = await api('mail_report');
  modal('Últimos envíos (2 días)', r.envios.length ? `
    <p class="pr-p pr-muted sm">Salen desde ${esc(r.desde)}. "Salió" quiere decir que Gmail lo mandó y no volvió rebotado. Si no aparece en la bandeja, buscalo en Spam o Promociones.</p>
    <div class="pr-pclist">${r.envios.map(x => `<div class="pr-pc" style="cursor:default"><span class="pr-badge ${x.error ? 'red' : 'green'}">${x.error ? 'Rebotó' : 'Salió'}</span>
      <span style="flex:1"><b>${esc(x.to)}</b><small>${esc(x.subject)}${x.at ? ' · ' + fmtDate(x.at) : ''}</small>${x.error ? `<div class="sm" style="color:var(--bad);white-space:normal">${esc(x.error)}</div>` : ''}</span></div>`).join('')}</div>`
    : `<p class="pr-p">En los últimos 2 días no salió ningún mail desde ${esc(r.desde)}.</p>`);
}

/** Mail a mano: destinatario, asunto y texto propios, simple o con diseño. */
async function writeMail() {
  const st = S.status || await refreshStatus();
  await loadProducts();
  const d = S.mailDraft = S.mailDraft || { to: '', subject: '', body: '', prods: [], diseno: true };
  const m = modal('Escribir un mail', `
    <div class="pr-mail-grid">
      <div class="pr-mail-form">
        <label class="pr-label" for="w-to">Para</label><input class="pr-in" id="w-to" type="text" inputmode="email" autocapitalize="off" autocomplete="off" placeholder="nombre@empresa.com" value="${esc(d.to)}">
        <div class="pr-muted sm">Hasta 10, separados por coma. A cada uno le llega por separado.</div>
        <label class="pr-label" for="w-subj">Asunto</label><input class="pr-in" id="w-subj" value="${esc(d.subject)}">
        <label class="pr-label" for="w-body">Texto</label><textarea class="pr-in" id="w-body" rows="9" placeholder="Hola Juan, ¿cómo estás?…">${esc(d.body)}</textarea>
        <label class="pr-label">Productos (opcional, hasta 6)</label>
        ${chips('w-prods', d.prods, 'Escribí y elegí un producto')}
        <label class="pr-check"><input type="checkbox" id="w-dis" ${d.diseno ? 'checked' : ''}> Con logo, fotos y botones</label>
        <datalist id="w-dl">${S.products.map(p => `<option value="${esc(p.name)}">`).join('')}</datalist>
        ${st.keys.smtp ? '' : '<div class="pr-note">Para enviar, conectá el mail en Vercel (SMTP_USER y SMTP_PASS).</div>'}
        <div class="pr-row end"><button class="pr-btn ghost" id="w-cancel">Cerrar</button><button class="pr-btn" id="w-send" ${st.keys.smtp ? '' : 'disabled'}>Enviar</button></div>
      </div>
      <div class="pr-mail-preview"><div class="pr-muted sm">Así le llega</div><iframe id="w-frame" title="Vista previa del mail"></iframe></div>
    </div>`, { wide: true });
  bindChips('w-prods'); $('#w-prods input').setAttribute('list', 'w-dl');
  const read = () => {
    const el = $('#w-to', m.el); if (!el || !m.el.isConnected) return null;
    Object.assign(d, { to: el.value, subject: $('#w-subj').value, body: $('#w-body').value, prods: chipValues('w-prods'), diseno: $('#w-dis').checked });
    return { to: d.to, subject: d.subject, body: d.body, diseno: d.diseno, productos: d.prods.map(n => (S.products.find(p => p.name === n) || {}).id).filter(Boolean) };
  };
  let t, seq = 0, last = '';
  const preview = async () => {
    const f = read(); if (!f) return;
    const key = JSON.stringify([f.body, f.productos, f.diseno]); if (key === last) return;
    last = key; const n = ++seq;
    try {
      const r = await call('mail_custom', Object.assign({ preview: true }, f, { body: f.body || 'Acá va tu texto.' }));
      if (n === seq && m.el.isConnected) $('#w-frame', m.el).srcdoc = r.html;
    } catch (_) { last = ''; }
  };
  const soon = () => { clearTimeout(t); t = setTimeout(preview, 600); };
  ['input', 'keyup', 'click'].forEach(ev => $('.pr-mail-form', m.el).addEventListener(ev, soon));
  $('#w-cancel', m.el).addEventListener('click', () => { read(); m.close(); });
  $('#w-send', m.el).addEventListener('click', async () => {
    const f = read();
    if (!f.to.includes('@')) { toast('Falta el mail de destino', 'err'); return $('#w-to').focus(); }
    if (!f.subject.trim() || !f.body.trim()) return toast('Falta el asunto o el texto', 'err');
    const malos = d.prods.filter(n => !S.products.some(p => p.name === n));
    if (malos.length) return toast(`No encontré este producto: ${malos[0]}. Elegilo de la lista.`, 'err');
    if (!await confirmBox('Enviar mail', `Se envía ahora a <b>${esc(f.to)}</b> desde tu cuenta.`, 'Enviar')) return;
    const b = $('#w-send', m.el); b.disabled = true;
    try {
      const r = await api('mail_custom', f);
      S.mailDraft = null; m.close(); toast(`Enviado a ${r.enviados.join(', ')}. Si no lo ves, fijate en Spam.`);
    } catch (_) { b.disabled = false; }
  });
  preview();
}

async function openEmail(id) {
  await loadProducts();
  const st = S.status || await refreshStatus();
  const m = modal('Mail', skel('blocks'), { wide: true, onClose: () => { rerender('mails'); } });
  let data, prods;
  const draw = async () => {
    data = await api('email', { id });
    const em = data.email, editable = !['enviado'].includes(em.status);
    prods = (em.products || []).slice();
    m.el.innerHTML = `
      <div class="pr-mail-grid">
        <div class="pr-mail-form">
          <div class="pr-row wrap">${badge(ESTADO_MAIL, em.status)} <b>${esc(data.lead.name)}</b> ${data.lead.score != null ? `<span class="pr-muted sm">puntaje ${data.lead.score}</span>` : ''}</div>
          <label class="pr-label">Para</label><input class="pr-in" id="pr-e-to" value="${esc(em.to_addr || data.lead.email || '')}" ${editable ? '' : 'disabled'} placeholder="mail@empresa.com">
          <label class="pr-label">Asunto</label><input class="pr-in" id="pr-e-subj" value="${esc(em.subject)}" ${editable ? '' : 'disabled'}>
          <label class="pr-label">Texto</label><textarea class="pr-in" id="pr-e-body" rows="10" ${editable ? '' : 'disabled'}>${esc(em.body)}</textarea>
          <label class="pr-label">Productos que se muestran (con foto y link)</label>
          <div class="pr-prod-pick" id="pr-e-prods"></div>
          ${editable ? `<input class="pr-in sm" id="pr-e-add" list="pr-e-dl" placeholder="Agregar producto…"><datalist id="pr-e-dl">${S.products.map(p => `<option value="${esc(p.name)}">`).join('')}</datalist>` : ''}
          <label class="pr-label">Mensaje que se les escribe solo al tocar WhatsApp</label><textarea class="pr-in" id="pr-e-wa" rows="2" ${editable ? '' : 'disabled'}>${esc(em.wa_text || '')}</textarea>
          ${em.error ? `<div class="pr-err">${esc(em.error)}</div>` : ''}
          ${editable ? `<div class="pr-row wrap">
            <button class="pr-btn ghost sm" id="pr-e-save">Guardar y ver</button>
            <button class="pr-btn ghost sm" id="pr-e-regen">Reescribir con IA</button>
            <button class="pr-btn ghost sm danger" id="pr-e-cancel">Descartar</button>
          </div>
          <div class="pr-row wrap">
            ${em.status !== 'aprobado' ? '<button class="pr-btn" id="pr-e-approve">Aprobar</button>' : '<button class="pr-btn ghost" id="pr-e-unapprove">Volver a borrador</button>'}
            ${st.features.mail ? `<button class="pr-btn ${st.keys.smtp ? '' : 'disabled'}" id="pr-e-send" ${st.keys.smtp ? '' : 'disabled title="Conectá el mail en Ajustes"'}>Enviar ahora</button>` : `<button class="pr-btn ghost" id="pr-e-copy">Copiar HTML</button>`}
          </div>
          ${st.features.mail ? `<div class="pr-row wrap"><input class="pr-in sm" id="pr-e-testto" placeholder="Mandar una copia a… (tu mail)"><button class="pr-btn ghost sm" id="pr-e-test" ${st.keys.smtp ? '' : 'disabled'}>Enviar copia</button></div>` : ''}` : `<p class="pr-muted sm">Enviado ${fmtDate(em.sent_at)} a ${esc(em.to_addr)}</p>`}
          <details class="pr-details"><summary>Links que lleva este mail</summary><div class="sm pr-break">
            <div><b>Inicio:</b> ${esc(data.links.inicio)}</div>${Object.entries(data.links.productos).map(([k, v]) => `<div><b>${esc((prodById(k) || {}).name || k)}:</b> ${esc(v)}</div>`).join('')}<div><b>WhatsApp:</b> ${esc(data.links.whatsapp.slice(0, 180))}…</div></div></details>
        </div>
        <div class="pr-mail-preview"><div class="pr-muted sm">Vista previa</div><iframe id="pr-e-frame" title="Vista previa del mail"></iframe></div>
      </div>`;
    $('#pr-e-frame', m.el).srcdoc = data.html;
    drawProds(editable);
    if (!editable) return;
    const add = $('#pr-e-add', m.el);
    add.addEventListener('change', () => { const p = S.products.find(x => x.name === add.value); if (p && !prods.map(String).includes(String(p.id))) { prods.push(p.id); drawProds(true); } add.value = ''; });
    const fields = () => ({ to_addr: $('#pr-e-to', m.el).value.trim(), subject: $('#pr-e-subj', m.el).value, body: $('#pr-e-body', m.el).value, wa_text: $('#pr-e-wa', m.el).value, products: prods });
    const save = async extra => api('email_update', { id, fields: Object.assign(fields(), extra || {}) });
    $('#pr-e-save', m.el).addEventListener('click', async () => { await save(); toast('Guardado'); draw(); });
    $('#pr-e-regen', m.el).addEventListener('click', async e => { e.target.disabled = true; e.target.textContent = 'Escribiendo…'; await save(); try { await api('email_regen', { id }); } finally { draw(); } });
    $('#pr-e-cancel', m.el).addEventListener('click', async () => { if (await confirmBox('Descartar', '¿Descartar este mail?', 'Descartar', true)) { await save({ status: 'cancelado' }); m.close(); } });
    const ap = $('#pr-e-approve', m.el);
    ap && ap.addEventListener('click', async () => { if (!fields().to_addr) return toast('Falta el mail de destino', 'err'); await save({ status: 'aprobado' }); toast('Aprobado'); await refreshStatus(); draw(); });
    const un = $('#pr-e-unapprove', m.el);
    un && un.addEventListener('click', async () => { await save({ status: 'borrador' }); await refreshStatus(); draw(); });
    const sd = $('#pr-e-send', m.el);
    sd && sd.addEventListener('click', async () => {
      const f = fields(); if (!f.to_addr) return toast('Falta el mail de destino', 'err');
      if (!await confirmBox('Enviar mail', `Se envía ahora a <b>${esc(f.to_addr)}</b> desde tu cuenta.`, 'Enviar')) return;
      await save(); sd.disabled = true; sd.textContent = 'Enviando…';
      try { await api('email_send', { id }); toast('Enviado ✓'); await refreshStatus(); draw(); } catch (_) { draw(); }
    });
    const tt = $('#pr-e-test', m.el);
    tt && tt.addEventListener('click', async () => { await save(); tt.disabled = true; try { const r = await api('email_test', { id, to: $('#pr-e-testto', m.el).value }); toast('Copia enviada a ' + r.enviados.join(', ')); } finally { tt.disabled = false; } });
    const cp = $('#pr-e-copy', m.el);
    cp && cp.addEventListener('click', async () => { await navigator.clipboard.writeText(data.html); toast('HTML copiado'); });
  };
  function drawProds(editable) {
    $('#pr-e-prods', m.el).innerHTML = prods.map(pid => { const p = prodById(pid); return p ? `<span class="pr-prod-chip"><img src="${esc(p.img)}" alt="">${esc(p.name)}${editable ? `<button data-rm="${pid}" aria-label="Quitar">✕</button>` : ''}</span>` : ''; }).join('') || '<span class="pr-muted sm">Ninguno</span>';
    $$('[data-rm]', m.el).forEach(b => b.addEventListener('click', () => { prods = prods.filter(x => String(x) !== b.dataset.rm); drawProds(true); }));
  }
  draw().catch(e => { m.el.innerHTML = `<div class="pr-err">${esc(e.message)}</div>`; });
}

// ---------------------------------------------------------------- Simulador
const PRESETS = [
  { label: 'Insumos para carnicerías', name: 'Distribuidora La Pampeana', rubro: 'Mayorista de insumos para carnicerías y chacinados', city: 'Santa Rosa', province: 'La Pampa', intereses: 'Venden tripas naturales y artificiales a fábricas de salame. Les preguntan por clips y clipeadoras manuales. Tienen 2 vendedores en ruta.' },
  { label: 'Frigorífico chico', name: 'Frigorífico Don Aldo', rubro: 'Frigorífico y fábrica de embutidos', city: 'Rafaela', province: 'Santa Fe', intereses: 'Producen chorizos y salames, quieren automatizar el clipeado. Hoy atan a mano. Buscan algo eléctrico o neumático y clips C506/C508 por caja.' },
  { label: 'Ferretería industrial', name: 'Ferretería Industrial Norte', rubro: 'Ferretería industrial mayorista', city: 'San Miguel de Tucumán', province: 'Tucumán', intereses: 'Venden herramientas neumáticas, compresores y repuestos a talleres y gomerías. Les interesan acoples, mangueras y grampas.' },
  { label: 'Bazar gastronómico', name: 'Bazar Gastronómico del Centro', rubro: 'Equipamiento gastronómico para restaurantes', city: 'Córdoba', province: 'Córdoba', intereses: 'Venden a restaurantes y rotiserías. Piden picadoras, peladoras de papa, cortadoras de fiambre y formadores de hamburguesa.' },
  { label: 'Agro / vivero', name: 'Agroinsumos El Ceibo', rubro: 'Agroinsumos y vivero', city: 'Mendoza', province: 'Mendoza', intereses: 'Atienden viñedos y productores frutales. Buscan atadoras para injerto y viñedo, y cinta de atado.' },
  { label: 'Competidor (para probar)', name: 'Importadora Maquinarias Sur', rubro: 'Importador de maquinaria para la industria cárnica', city: 'Buenos Aires', province: 'Buenos Aires', intereses: 'Importan y venden clipeadoras, embutidoras y picadoras. Tienen catálogo propio y distribuidores en el interior.' },
];

VIEWS.simulador = async () => {
  const st = S.status || await refreshStatus();
  await loadProducts();
  $('#pr-view').innerHTML = `
    <div class="pr-seg" id="pr-sim-tabs"><button data-t="mail" class="active">Mail con IA</button><button data-t="web">Analizar una web</button><button data-t="reply">Responder a un cliente</button><button data-t="hist">Historial</button></div>
    <div id="pr-sim"></div>`;
  const tabs = { mail: simMail, web: simWeb, reply: simReply, hist: simHist };
  $$('#pr-sim-tabs button').forEach(b => b.addEventListener('click', () => { $$('#pr-sim-tabs button').forEach(x => x.classList.toggle('active', x === b)); tabs[b.dataset.t](st); }));
  simMail(st);
};

function simMail(st) {
  $('#pr-sim').innerHTML = `
    <div class="pr-grid2 wide-right">
      <div class="pr-card">
        <h3>Empresa ficticia</h3>
        <p class="pr-p pr-muted sm">Inventá una empresa, generá el mail con IA y, abajo de la vista previa, poné a qué dirección mandarlo.${st.features.mail ? ' <button class="pr-link" id="s-write">Prefiero escribirlo yo</button>' : ''}</p>
        <p class="pr-muted sm">Probá cómo escribe la IA para distintos clientes. Estas pruebas no aparecen en Empresas y nunca entran al envío automático.</p>
        <div class="pr-presets">${PRESETS.map((p, i) => `<button class="pr-pill-btn" data-p="${i}">${esc(p.label)}</button>`).join('')}</div>
        <div class="pr-form2">
          <label class="pr-label">Nombre<input class="pr-in" id="s-name"></label>
          <label class="pr-label">Rubro<input class="pr-in" id="s-rubro"></label>
          <label class="pr-label">Ciudad<input class="pr-in" id="s-city"></label>
          <label class="pr-label">Provincia<select class="pr-in" id="s-prov"><option value=""></option>${st.provincias.map(p => `<option>${esc(p)}</option>`).join('')}</select></label>
        </div>
        <label class="pr-label">Intereses concretos / contexto <span class="pr-muted">(lo que sabés de ellos)</span><textarea class="pr-in" id="s-int" rows="4" placeholder="ej: compran clips por caja, tienen 3 sucursales, les preocupa el precio por unidad…"></textarea></label>
        <label class="pr-label">Web real (opcional, la lee la IA)<input class="pr-in" id="s-web" placeholder="https://…"></label>
        <details class="pr-details"><summary>Más opciones</summary>
          <div class="pr-form2">
            <label class="pr-label">Tipo de mail<select class="pr-in" id="s-kind"><option value="inicial">Primer contacto</option><option value="seguimiento">Seguimiento (no respondieron)</option></select></label>
            <label class="pr-label">Variantes<select class="pr-in" id="s-var"><option>1</option><option>2</option><option>3</option></select></label>
            <label class="pr-label">Productos en el mail<select class="pr-in" id="s-np"><option>2</option><option selected>3</option><option>4</option><option>5</option></select></label>
            <label class="pr-label">Tono<input class="pr-in" id="s-tono" placeholder="${esc(st.settings.negocio.tono)}"></label>
          </div>
          <label class="pr-label">Forzar productos <span class="pr-muted">(si lo dejás vacío elige la IA)</span></label>
          ${chips('s-prods', [], 'Escribí y elegí un producto')}
          <datalist id="s-dl">${S.products.map(p => `<option value="${esc(p.name)}">`).join('')}</datalist>
          <label class="pr-label">Objetivo de la campaña<input class="pr-in" id="s-obj" value="${esc(st.settings.busqueda.objetivo)}"></label>
        </details>
        <div class="pr-row"><button class="pr-btn big" id="s-go">Generar con IA</button></div>
      </div>
      <div id="s-out"><div class="pr-card pr-empty">Elegí un ejemplo o completá los datos y tocá "Generar con IA".</div></div>
    </div>`;
  $('#s-write') && $('#s-write').addEventListener('click', writeMail);
  bindChips('s-prods'); $('#s-prods input').setAttribute('list', 's-dl');
  const fill = p => { $('#s-name').value = p.name; $('#s-rubro').value = p.rubro; $('#s-city').value = p.city; $('#s-prov').value = p.province; $('#s-int').value = p.intereses; };
  $$('[data-p]').forEach(b => b.addEventListener('click', () => fill(PRESETS[b.dataset.p])));
  $('#s-go').addEventListener('click', async () => {
    const btn = $('#s-go'); btn.disabled = true; btn.textContent = 'Generando…';
    const names = chipValues('s-prods');
    const productos = names.map(n => (S.products.find(p => p.name === n) || {}).id).filter(Boolean);
    try {
      const r = await api('sim_generate', {
        name: $('#s-name').value, rubro: $('#s-rubro').value, city: $('#s-city').value, province: $('#s-prov').value,
        intereses: $('#s-int').value, website: $('#s-web').value, kind: $('#s-kind').value, variantes: $('#s-var').value,
        n_productos: $('#s-np').value, tono: $('#s-tono').value, productos, objetivo: $('#s-obj').value,
      });
      drawSim(r, st);
    } finally { btn.disabled = false; btn.textContent = 'Generar con IA'; }
  });
}

function drawSim(r, st) {
  const a = r.analysis;
  $('#s-out').innerHTML = `
    <div class="pr-card">
      <div class="pr-row wrap">${badge(TIPO, a.tipo)} ${scoreBar(a.score)} <span class="pr-muted sm">${esc(a.rubro || '')}${a.es_mayorista ? ' · mayorista' : ''}</span></div>
      <p class="pr-p">${esc(a.resumen || '')}</p><p class="pr-p"><b>Por qué:</b> ${esc(a.por_que || '')}</p><p class="pr-p"><b>Gancho:</b> ${esc(a.angulo || '')}</p>
      <div class="pr-prod-list">${r.productos.map(p => `<div class="pr-prod"><img src="${esc(p.img)}" alt=""><div><b>${esc(p.name)}</b><div class="pr-muted sm">${esc(p.subcategoria || p.categoria)}</div></div></div>`).join('')}</div>
    </div>
    ${r.variantes.map((v, i) => `<div class="pr-card">
      <div class="pr-card-head"><h3>${r.variantes.length > 1 ? 'Variante ' + (i + 1) + ': ' : ''}${esc(v.email.subject)}</h3></div>
      <div class="pr-muted sm">WhatsApp: "${esc(v.email.wa_text)}"</div>
      <iframe class="pr-sim-frame" data-i="${i}" title="Vista previa"></iframe>
      <div class="pr-row wrap">
        ${st.features.mail ? `<input class="pr-in sm" data-to="${i}" placeholder="¿A qué mail lo mando?">
        <button class="pr-btn sm" data-send="${v.email.id}" data-i="${i}" ${st.keys.smtp ? '' : 'disabled title="Conectá el mail en Ajustes"'}>Enviar</button>` : ''}
        <button class="pr-btn ghost sm" data-edit="${v.email.id}">Editar</button>
        <button class="pr-btn ghost sm" data-copy="${i}">Copiar HTML</button>
      </div>
      ${st.features.mail && !st.keys.smtp ? '<div class="pr-muted sm">Para mandarlo, conectá el mail en Vercel (SMTP_USER y SMTP_PASS).</div>' : ''}
    </div>`).join('')}`;
  $$('.pr-sim-frame').forEach(f => { f.srcdoc = r.variantes[f.dataset.i].html; });
  $$('[data-copy]').forEach(b => b.addEventListener('click', async () => { await navigator.clipboard.writeText(r.variantes[b.dataset.copy].html); toast('HTML copiado'); }));
  $$('[data-edit]').forEach(b => b.addEventListener('click', () => openEmail(b.dataset.edit)));
  $$('[data-send]').forEach(b => b.addEventListener('click', async () => {
    const to = $(`[data-to="${b.dataset.i}"]`).value;
    b.disabled = true;
    try { const x = await api('email_test', { id: b.dataset.send, to }); toast('Enviado a ' + x.enviados.join(', ')); } finally { b.disabled = false; }
  }));
}

function simWeb(st) {
  $('#pr-sim').innerHTML = `<div class="pr-grid2 wide-right"><div class="pr-card">
      <h3>Analizar una web real</h3><p class="pr-muted sm">Pegá la web de una empresa y mirá qué lee la IA, cómo la clasifica y qué le ofrecería. No se guarda.</p>
      <label class="pr-label">Web<input class="pr-in" id="w-url" placeholder="https://www.empresa.com.ar"></label>
      <label class="pr-label">Nombre (opcional)<input class="pr-in" id="w-name"></label>
      <div class="pr-row"><button class="pr-btn" id="w-go">Analizar</button></div></div>
    <div id="w-out"></div></div>`;
  $('#w-go').addEventListener('click', async () => {
    const b = $('#w-go'); b.disabled = true; b.textContent = 'Leyendo la web…';
    try {
      const r = await api('sim_analyze_url', { url: $('#w-url').value, name: $('#w-name').value });
      const a = r.analysis;
      $('#w-out').innerHTML = `<div class="pr-card">
        <div class="pr-row wrap">${badge(TIPO, a.tipo)} ${scoreBar(a.score)} <span class="pr-muted sm">${esc(a.rubro || '')}</span></div>
        <p class="pr-p">${esc(a.resumen || '')}</p><p class="pr-p"><b>Por qué:</b> ${esc(a.por_que || '')}</p><p class="pr-p"><b>Gancho:</b> ${esc(a.angulo || '')}</p>
        <div class="pr-prod-list">${r.productos.map(p => `<div class="pr-prod"><img src="${esc(p.img)}" alt=""><div><b>${esc(p.name)}</b></div></div>`).join('')}</div>
        <h4>Datos que encontró</h4><p class="pr-p sm">Mails: ${r.emails.map(esc).join(', ') || '—'}<br>WhatsApp: ${esc(r.whatsapp || '—')}<br>Instagram: ${esc(r.instagram || '—')}</p>
        <details class="pr-details"><summary>Texto que leyó</summary><p class="pr-muted sm">${esc(r.leido)}…</p></details></div>`;
    } finally { b.disabled = false; b.textContent = 'Analizar'; }
  });
}

function simReply() {
  $('#pr-sim').innerHTML = `<div class="pr-grid2 wide-right"><div class="pr-card">
      <h3>Responder a un cliente</h3><p class="pr-muted sm">Pegá lo que te escribió un cliente (mail o WhatsApp) y la IA te arma la respuesta con los productos que conviene mostrarle.</p>
      <label class="pr-label">Empresa (opcional)<input class="pr-in" id="r-name"></label>
      <label class="pr-label">Mensaje del cliente<textarea class="pr-in" id="r-msg" rows="7" placeholder="ej: Hola, ¿tienen clips para clipeadora C506? ¿Precio por caja y envío a Rosario?"></textarea></label>
      <div class="pr-row"><button class="pr-btn" id="r-go">Armar respuesta</button></div></div>
    <div id="r-out"></div></div>`;
  $('#r-go').addEventListener('click', async () => {
    const b = $('#r-go'); b.disabled = true; b.textContent = 'Pensando…';
    try {
      const r = await api('sim_reply', { mensaje: $('#r-msg').value, name: $('#r-name').value });
      $('#r-out').innerHTML = `<div class="pr-card"><div class="pr-muted sm"><b>Quiere:</b> ${esc(r.intencion || '')} · <b>Siguiente paso:</b> ${esc(r.siguiente_paso || '')}</div>
        <textarea class="pr-in" rows="9" id="r-txt">${esc(r.respuesta || '')}</textarea>
        <div class="pr-prod-list">${r.productos_info.map(p => `<div class="pr-prod"><img src="${esc(p.img)}" alt=""><div><b>${esc(p.name)}</b><div class="sm"><a href="https://www.ebtools.com.ar/producto?id=${p.id}" target="_blank" rel="noopener">ver en la web</a></div></div></div>`).join('')}</div>
        <div class="pr-row"><button class="pr-btn ghost sm" id="r-copy">Copiar respuesta</button></div></div>`;
      $('#r-copy').addEventListener('click', async () => { await navigator.clipboard.writeText($('#r-txt').value); toast('Copiado'); });
    } finally { b.disabled = false; b.textContent = 'Armar respuesta'; }
  });
}

async function simHist() {
  const r = await api('sim_history');
  $('#pr-sim').innerHTML = `<div class="pr-card flush"><div class="pr-card-head"><h3>Pruebas anteriores</h3><button class="pr-btn ghost sm danger" id="h-clear" ${r.sims.length ? '' : 'disabled'}>Borrar todas las pruebas</button></div>
    ${r.sims.length ? `<table class="pr-table hover"><tbody>${r.sims.map(s => `<tr data-id="${s.id}"><td><b>${esc(s.name)}</b><div class="pr-muted sm">${esc(s.types || '')} · ${esc(s.city || s.province || '')}</div></td><td>${badge(TIPO, s.tipo)}</td><td>${scoreBar(s.score)}</td><td class="pr-muted sm">${fmtDate(s.created_at)}</td></tr>`).join('')}</tbody></table>` : '<div class="pr-empty">No hay pruebas.</div>'}</div>`;
  $$('#pr-sim tr[data-id]').forEach(tr => tr.addEventListener('click', () => openLead(tr.dataset.id)));
  const c = $('#h-clear');
  c && c.addEventListener('click', async () => { if (await confirmBox('Borrar pruebas', 'Se borran todas las empresas y mails del simulador.', 'Borrar', true)) { await api('sim_clear'); simHist(); } });
}

// ---------------------------------------------------------------- Registro
const HECHO = {
  mail: ['Le escribí', 'mail'], seguimiento: ['Le volví a escribir', 'mail'], mano: ['Mail escrito a mano', 'mail'], gmail: ['Mail desde Gmail', 'mail'],
  respuesta: ['Respondió', 'ellos'], auto: ['Respuesta automática', 'gris'], baja: ['Pidió la baja', 'mal'], rebote: ['El mail rebotó', 'mal'], web: ['Entró a la web', 'web'],
  whatsapp: ['WhatsApp', 'wa'], llamada: ['Llamada', 'tel'], visita: ['Visita', 'tel'], nota: ['Nota', 'gris'], abrio: ['Se abrió el contacto', 'gris'],
  compra: ['Compró', 'compra'], movida: ['Agenda', 'gris'], anulada: ['Destildado', 'gris'],
};
const RESULT = { hable: 'Hablé con ellos', interesa: 'Le interesa', no_interesa: 'No le interesa', no_atendio: 'No contestó', despues: 'Volver a llamar' };
const INTERES = { alto: ['Interés alto', 'green'], medio: ['Interés medio', 'blue'], bajo: ['Interés bajo', 'gray'], ninguno: ['Sin interés', 'red'] };
const REG = { dias: 30, grupo: '', q: '', page: 1, corte: 'canal', d: null };
const horaDe = iso => new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'America/Argentina/Buenos_Aires' });
const diaDe = iso => new Date(iso).toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'America/Argentina/Buenos_Aires' });

/** Un renglón: qué pasó, la nota, y abajo el texto original con su comprobante. */
function hechoHTML(e, conEmpresa) {
  const h = e.hecho, n = e.nota || {}, d = h.datos || {}, [tit, cls] = HECHO[h.tipo] || [h.tipo, 'gris'];
  const quien = h.quien === 'bot' ? (BOT || 'el bot') : h.quien === 'vos' ? 'vos' : '';
  const prueba = [d.message_id && `ID en Gmail: ${d.message_id}`, `Renglón ${e.id}`, `Huella ${String(e.huella).slice(0, 12)}`].filter(Boolean).join(' · ');
  const mia = (h.tipo === 'nota' || h.tipo === 'compra') && h.texto;  // tu nota se muestra como la escribiste; la IA solo suma lo que pidió y lo que sigue
  return `<li class="k-${cls}${e.anulado ? ' anulado' : ''}"><time>${horaDe(h.at)}</time><div class="pr-h-c">
    <div class="pr-h-t">${conEmpresa ? `<button class="pr-h-e" data-lead="${h.lead_id}">${esc(h.empresa)}</button>` : `<b>${esc(diaDe(h.at))}</b>`}<span class="pr-h-k">${tit}${quien ? ` · ${esc(quien)}` : ''}</span>${n.interes ? badge(INTERES, n.interes) : ''}${d.resultado ? `<span class="pr-badge blue">${esc(RESULT[d.resultado] || d.resultado)}</span>` : ''}</div>
    <p>${mia && h.tipo === 'nota' ? esc(h.texto) : n.texto ? esc(n.texto) : h.texto ? '<span class="pr-muted">Todavía sin resumir. Abajo está el texto completo.</span>' : ''}</p>
    ${n.pide || n.proximo ? `<p class="pr-h-x">${n.pide ? `<b>Pidió:</b> ${esc(n.pide)}` : ''}${n.pide && n.proximo ? '<br>' : ''}${n.proximo ? `<b>Sigue:</b> ${esc(n.proximo)}` : ''}</p>` : ''}
    <details><summary>${h.texto && !mia ? 'Ver el texto original' : 'Ver comprobante'}</summary>${h.asunto ? `<b>${esc(h.asunto)}</b>` : ''}${h.texto && !mia ? `<div class="pr-h-o">${esc(h.texto)}</div>` : ''}<small>${esc(prueba)}</small></details>${!conEmpresa && h.quien === 'vos' && !e.anulado && ['compra', 'nota', 'llamada', 'visita'].includes(h.tipo) ? `<button class="pr-wa-x" data-anular="${e.id}" data-de="${h.lead_id}">Me equivoqué, sacarlo</button>` : ''}</div></li>`;
}
async function pintarHistorial(el) {
  await Promise.all($$('[data-hist]', el || root).map(async box => {
    try {
      const r = await api('registro', { lead_id: box.dataset.hist }, true), hablo = r.items.some(x => ['whatsapp', 'llamada'].includes(x.hecho.tipo));
      r.items = r.items.filter(x => x.hecho.tipo !== 'anulada' && !(hablo && x.hecho.tipo === 'abrio'));  // en la ficha, lo que importa; el detalle completo está en Registro
      box.innerHTML = r.items.length ? `<ol class="pr-hist">${r.items.map(e => hechoHTML(e)).join('')}</ol>` : '<p class="pr-muted sm">Todavía no hubo contacto. Cuando le escriban o conteste, queda anotado acá solo.</p>';
    } catch (e) { box.innerHTML = `<div class="pr-err">${esc(e.message)}</div>`; }
  }));
}
/** Por qué sí o por qué no: los puntajes de las dos IA y la prueba. Lo que corregís lo aprende. */
const FALLO = { si: ['Le sirve lo que vendés', 'ok'], no: ['No es cliente', 'no'], compite: ['Es competencia', 'mal'] };
function filtroHTML(l) {
  const f = (l.analysis || {}).filtro, p = f && f.puntos;
  const barra = (k, t, alReves) => {
    if (!p || !p[k]) return '';
    const m = (p[k][0] + p[k][1]) / 2, mal = alReves ? m >= 4 : m < 6;
    return `<div class="pr-fl-b"><span>${t}</span><div class="pr-fl-t"><i class="${mal ? 'mal' : 'ok'}" style="width:${Math.max(2, m * 10)}%"></i></div><b>${String(Math.round(m * 10) / 10).replace('.', ',')}</b></div>`;
  };
  const btn = (k, t) => f && f.fallo === k && f.manual ? '' : `<button class="pr-btn ghost sm" data-fallo="${k}">${t}</button>`;
  const cuerpo = !f ? `<p class="pr-muted sm">${/^Competencia|^No encaja/.test(l.last_error || '') ? esc(l.last_error) : 'Todavía no pasó por el filtro. Se evalúa justo antes de escribirle.'}</p>`
    : `<p>${esc(f.motivo)}</p>${p ? `<div class="pr-fl-g">${barra('vende_lo_mismo', 'Vende lo mismo que vos', true)}${barra('mas_grande', 'Es un proveedor más grande', true)}${barra('lo_usaria', 'Lo usaría en su trabajo')}${barra('lo_revenderia', 'Lo podría revender')}${barra('sentido', 'Le interesaría el mail')}${barra('confianza', 'Qué tan probado está')}</div>` : ''}
      ${f.prueba ? `<p class="pr-muted sm">Prueba: “${esc(f.prueba)}”</p>` : ''}${f.reaccion ? `<p class="pr-muted sm">Lo que pensaría al recibirlo: ${esc(f.reaccion)}</p>` : ''}`;
  return `<section class="pr-fl ${f ? FALLO[f.fallo][1] : ''}"><div class="pr-row between wrap" style="margin:0"><h4 style="margin:0">${f ? FALLO[f.fallo][0] : 'Filtro'}${f && f.manual ? ' <span class="pr-badge blue">Lo dijiste vos</span>' : ''}</h4>
      <span class="pr-row wrap" style="margin:0">${btn('compite', 'Es competencia')}${btn('no', 'No es cliente')}${btn('si', 'Sí es cliente')}</span></div>${cuerpo}</section>`;
}
function corregirFiltro(l, fallo, listo) {
  const tit = { compite: '¿Por qué es competencia?', no: '¿Por qué no es cliente?', si: '¿Por qué sí es cliente?' }[fallo];
  const ej = { compite: 'Vende clipeadoras y es más grande', no: 'Solo vende bebidas', si: 'Les vende a carnicerías y no tiene máquinas' }[fallo];
  const m = modal(tit, `<p class="pr-p">Con esto el bot aprende: la próxima vez usa a ${esc(l.name)} de ejemplo para decidir con empresas parecidas.</p>
    <label class="pr-label">Contalo en pocas palabras<input class="pr-in" id="fc-t" maxlength="160" placeholder="${ej}"></label>
    <div class="pr-row end"><button class="pr-btn" id="fc-ok">Guardar</button></div>`);
  $('#fc-ok', m.el).addEventListener('click', async e => {
    e.target.disabled = true;
    try { await api('filtro_corregir', { id: l.id, fallo, por: $('#fc-t', m.el).value }); m.close(); toast('Anotado, lo voy a tener en cuenta'); listo(); refreshStatus(); } catch (_) { e.target.disabled = false; }
  });
}
/** Lo que hiciste vos. Se abre sola después de tocar WhatsApp o Llamar. */
function anotarContacto(lead, canal, listo, texto, res) {
  if (!lead) return;
  const opt = (name, o, sel) => Object.entries(o).map(([k, l]) => `<label class="pr-ra-o"><input type="radio" name="${name}" value="${k}" ${k === sel ? 'checked' : ''}><span>${l}</span></label>`).join('');
  const m = modal(`¿Qué pasó con ${lead.name}?`, `
    <div class="pr-mini-h">Cómo fue</div><div class="pr-ra">${opt('an-c', { whatsapp: 'WhatsApp', llamada: 'Llamada', visita: 'Visita', nota: 'Solo una nota' }, canal || 'whatsapp')}</div>
    <div class="pr-mini-h">Cómo terminó</div><div class="pr-ra">${opt('an-r', Object.assign({ '': 'Le escribí, espero respuesta' }, RESULT), res || '')}</div>
    <label class="pr-label">Qué le dijiste o qué te dijo<textarea class="pr-in" id="an-t" rows="3" placeholder="Hablé con Juan, de compras. Quiere precio de la eléctrica.">${esc(texto || '')}</textarea></label>
    <div class="pr-row end"><button class="pr-btn ghost" id="an-no">No lo contacté</button><button class="pr-btn" id="an-ok">Guardar en el registro</button></div>`);
  $('#an-no', m.el).addEventListener('click', () => m.close());
  $('#an-ok', m.el).addEventListener('click', async e => {
    const v = n => { const x = m.el.querySelector(`[name="${n}"]:checked`); return x ? x.value : ''; }, c = v('an-c');
    const t = $('#an-t', m.el).value.trim(), r = c === 'nota' ? '' : v('an-r');
    if (!t && !r) return toast('Contá qué pasó, aunque sea en una línea', 'err');
    e.target.disabled = true;
    try { await api('registro_anotar', { id: lead.id, canal: c, resultado: r, texto: t }); m.close(); toast('Anotado'); listo && listo(); api('registro_notas', {}, true).then(() => pintarHistorial()).catch(() => {}); } catch (_) { e.target.disabled = false; }
  });
}
const verifHTML = v => {
  if (!v) return '<span class="pr-muted sm">Todavía no se verificó.</span>';
  const g = v.gmail, bien = v.ok && (!g || !g.faltan.length);
  return `<div class="pr-verif ${bien ? 'ok' : 'mal'}"><b>${bien ? 'Registro verificado' : 'Hay algo para mirar'}</b><span>${plural(v.renglones, 'renglón', 'renglones')} sin cambios${v.problemas.length ? `, salvo ${v.problemas.length}` : ''}${g ? `. ${fmtN(g.estan)} de ${plural(g.mails, 'mail')} están en tus Enviados de Gmail` : ''}. ${fmtDate(v.at)}</span>
    ${v.problemas.length || (g && g.faltan.length) ? `<ul>${v.problemas.map(p => `<li>${esc([p.empresa, p.por, p.id && `renglón ${p.id}`].filter(Boolean).join(' · '))}</li>`).join('')}${g ? g.faltan.map(x => `<li>${esc(x.empresa)} · el mail del ${fmtDate(x.at)} no aparece en Enviados</li>`).join('') : ''}</ul>` : ''}</div>`;
};
function drawCortes() {
  const el = $('#rg-cortes'), m = REG.d && REG.d.metricas; if (!el || !m) return;
  const DIM = { canal: 'Canal', rubro: 'Rubro', provincia: 'Provincia', dia: 'Día', hora: 'Hora', arranque: 'Cómo arranca el mail', largo: 'Largo' }, xs = m.cortes[REG.corte] || [];
  el.innerHTML = `<h3>Quiénes contestan más</h3><div class="pr-seg">${Object.entries(DIM).map(([k, l]) => `<button data-c="${k}" class="${REG.corte === k ? 'active' : ''}">${l}</button>`).join('')}</div>
    ${xs.length ? `<div class="pr-corte">${xs.map(x => `<div><span>${esc(x.k)}</span><div class="pr-load-bar sm quiet"><i style="width:${x.ok / x.n * 100}%"></i></div><b>${Math.round(x.ok / x.n * 100)}%</b><small>${fmtN(x.ok)} de ${fmtN(x.n)}</small></div>`).join('')}</div>${m.pasos.contactadas < 30 ? '<p class="pr-muted sm">Con menos de 30 empresas contactadas, tomalo como una pista y no como una conclusión.</p>' : ''}` : '<p class="pr-muted sm">Cuando haya contactos en este período, acá vas a ver qué funciona mejor.</p>'}`;
  $$('[data-c]', el).forEach(b => b.addEventListener('click', () => { REG.corte = b.dataset.c; drawCortes(); }));
}
function drawRegistro() {
  const r = REG.d, el = $('#rg-list'); if (!el || !r) return;
  const p = r.metricas.pasos, w = n => p.contactadas ? Math.max(n ? 3 : 0, n / p.contactadas * 100) : 0, pc = n => p.contactadas ? `${Math.round(n / p.contactadas * 100)}%` : '';
  const paso = (k, l, n) => `<div class="pr-emb-p"><div><b>${fmtN(n)}</b><span>${l}</span><em>${k ? pc(n) : ''}</em></div><i style="width:${w(n)}%" class="e${k}"></i></div>`;
  $('#rg-emb').innerHTML = `<h3>Del primer contacto a la venta</h3><div class="pr-emb">${paso(0, 'empresas contactadas', p.contactadas)}${paso(1, 'entraron a la web', p.web)}${paso(2, 'respondieron', p.respondieron)}${paso(3, 'mostraron interés', p.interesadas)}${paso(4, 'compraron', p.compraron)}</div>
    <p class="pr-muted sm">${plural(r.metricas.mensajes, 'mensaje')} en total${r.metricas.demora_h != null ? `. La mitad contesta en menos de ${r.metricas.demora_h < 1 ? 'una hora' : plural(Math.round(r.metricas.demora_h), 'hora')}` : ''}. ${plural(p.bajas, 'baja')} y ${plural(p.rebotes, 'rebote')}.</p>`;
  $('#rg-ver').innerHTML = verifHTML(r.verificado);
  drawCortes();
  let dia = '';
  el.innerHTML = r.items.length ? r.items.map(e => { const d = diaDe(e.hecho.at), cab = d !== dia ? `${dia ? '</ol>' : ''}<h4 class="pr-h-d">${esc(d)}</h4><ol class="pr-hist">` : ''; dia = d; return cab + hechoHTML(e, true); }).join('') + '</ol>'
    : `<div class="pr-empty">${REG.q || REG.grupo ? 'No hay nada con ese filtro.' : 'Todavía no hay contactos en este período. Cada mail, respuesta o llamada va a quedar anotado acá solo.'}</div>`;
  $('#rg-pager').innerHTML = r.total > r.per ? pagerHTML(r.page, r.total, r.per, 'renglón').replace(/renglóns/g, 'renglones') : '';
}
async function loadRegistro() {
  const el = $('#rg-list'); if (!el) return;
  const seq = REG.seq = (REG.seq || 0) + 1;
  if (REG.d) el.classList.add('dim'); else el.innerHTML = skel('rows');
  try { const d = await api('registro', { dias: REG.dias, grupo: REG.grupo, q: REG.q, page: REG.page }); if (seq !== REG.seq) return; REG.d = d; drawRegistro(); }
  catch (e) { if (seq === REG.seq) el.innerHTML = `<div class="pr-err">${esc(e.message)}</div>`; }
  el.classList.remove('dim');
}
VIEWS.registro = async () => {
  if (!S.status) await refreshStatus();
  $('#pr-view').innerHTML = `
    <div class="pr-row between wrap"><div class="pr-seg" id="rg-dias">${[[1, 'Hoy'], [7, '7 días'], [30, '30 días'], [90, '90 días'], [0, 'Siempre']].map(([d, l]) => `<button data-d="${d}" class="${REG.dias === d ? 'active' : ''}">${l}</button>`).join('')}</div>
      <span class="pr-row" style="margin:0"><button class="pr-btn ghost" id="rg-csv">Descargar planilla</button><button class="pr-btn" id="rg-check">Verificar</button></span></div>
    <div id="rg-ver"></div>
    <div class="pr-grid2"><div class="pr-card" id="rg-emb">${skel('rows')}</div><div class="pr-card" id="rg-cortes">${skel('rows')}</div></div>
    <div class="pr-card"><div class="pr-row between wrap" style="margin-top:0"><div class="pr-seg" id="rg-g" style="margin:0">${[['', 'Todo'], ['mails', 'Mails'], ['respuestas', 'Respuestas'], ['vos', 'Lo que hiciste vos'], ['web', 'Visitas a la web'], ['problemas', 'Problemas']].map(([k, l]) => `<button data-g="${k}" class="${REG.grupo === k ? 'active' : ''}">${l}</button>`).join('')}</div>
      <input class="pr-in" id="rg-q" type="search" placeholder="Buscar empresa o palabra" value="${esc(REG.q)}" aria-label="Buscar en el registro" style="max-width:260px;margin:0"></div>
      <div id="rg-list"></div><div id="rg-pager"></div></div>`;
  $$('#rg-dias button').forEach(b => b.addEventListener('click', () => { REG.dias = Number(b.dataset.d); REG.page = 1; rerender('registro'); }));
  $$('#rg-g button').forEach(b => b.addEventListener('click', () => { REG.grupo = b.dataset.g; REG.page = 1; $$('#rg-g button').forEach(x => x.classList.toggle('active', x === b)); loadRegistro(); }));
  let t; $('#rg-q').addEventListener('input', e => { clearTimeout(t); t = setTimeout(() => { REG.q = e.target.value.trim(); REG.page = 1; loadRegistro(); }, 350); });
  $('#rg-csv').addEventListener('click', async () => { const r = await api('registro_export', { dias: REG.dias }); download('registro-de-contactos.csv', r.csv, 'text/csv'); });
  $('#rg-check').addEventListener('click', async () => { const r = await api('registro_verificar'); if (REG.d) REG.d.verificado = r.verificado; $('#rg-ver').innerHTML = verifHTML(r.verificado); });
  $('#rg-pager').addEventListener('click', e => { const b = e.target.closest('[data-pg]'); if (b && !b.disabled) { REG.page = Number(b.dataset.pg); loadRegistro(); $('#rg-g').scrollIntoView({ block: 'start', behavior: 'smooth' }); } });
  $('#rg-list').addEventListener('click', e => { const b = e.target.closest('[data-lead]'); if (b) openLead(b.dataset.lead); });
  await loadRegistro();
};

// ---------------------------------------------------------------- Estadísticas
VIEWS.estadisticas = async () => {
  $('#pr-view').innerHTML = `
    <div class="pr-row between wrap"><div class="pr-seg" id="pr-days">${[[1, 'Hoy'], [7, '7 días'], [30, '30 días'], [90, '90 días'], [0, 'Siempre']].map(([d, l]) => `<button data-d="${d}" class="${S.statsDays === d ? 'active' : ''}">${l}</button>`).join('')}</div>
    <span class="pr-muted sm">Clicks y consultas salen de la web (links con <code>?m=</code>), sin bots ni escáneres de mail.</span></div>
    <div id="pr-stats">${skel('blocks')}</div>`;
  $$('#pr-days button').forEach(b => b.addEventListener('click', () => { S.statsDays = Number(b.dataset.d); rerender('estadisticas'); }));
  const r = await api('stats', { days: S.statsDays || '' });
  const k = r.kpis;
  const kpi = (l, v, s) => `<div class="pr-kpi static"><div class="pr-kpi-l">${l}</div><div class="pr-kpi-v">${v}</div>${s ? `<div class="pr-kpi-s">${s}</div>` : ''}</div>`;
  const rank = (items, empty) => items.length ? items.map(p => `<div class="pr-rank"><img src="${esc(p.img)}" alt=""><span>${esc(p.name)}</span><b>${fmtN(p.n)}</b></div>`).join('') : `<div class="pr-muted sm">${empty}</div>`;
  $('#pr-stats').innerHTML = `
    ${r.fuente_web ? '' : '<div class="pr-note">Modo local: los clicks de la web se ven cuando esto corre en Vercel conectado a Supabase.</div>'}
    <div class="pr-kpis">
      ${kpi('Mails enviados', fmtN(k.enviados), `${fmtN(k.empresas_contactadas)} empresas`)}
      ${kpi('Entraron a la web', fmtN(k.empresas_click), `${k.ctr}% de las contactadas`)}
      ${kpi('Clicks totales', fmtN(k.clicks), k.bots_ignorados ? `${fmtN(k.bots_ignorados)} de bots ignorados` : '')}
      ${kpi('Consultas por WhatsApp', fmtN(k.consultas_wa), `${fmtN(k.empresas_wa)} empresas · ${k.conversion_wa}%`)}
      ${kpi('Respondieron el mail', fmtN(k.respondieron), '')}
      ${kpi('Pidieron baja', fmtN(k.bajas), '')}
    </div>
    <div class="pr-card"><h3>Por día</h3><div class="pr-chart"><canvas id="pr-chart"></canvas></div></div>
    <div class="pr-grid2">
      <div class="pr-card"><h3>Productos clickeados desde el mail</h3>${rank(r.productos_click, 'Todavía no hay clicks a productos.')}</div>
      <div class="pr-card"><h3>Productos consultados por WhatsApp</h3>${rank(r.productos_wa, 'Todavía no hay consultas.')}</div>
    </div>
    <div class="pr-card flush"><div class="pr-card-head"><h3>Por empresa</h3></div>
      ${r.empresas.length ? `<div class="pr-table-wrap"><table class="pr-table hover"><thead><tr><th>Empresa</th><th>Enviado</th><th class="r">Clicks</th><th class="r">Vio productos</th><th class="r">WhatsApp</th><th>Le interesó</th><th>Estado</th></tr></thead><tbody>
      ${r.empresas.map(e => `<tr data-id="${e.lead_id}"><td><b>${esc(e.name)}</b><div class="pr-muted sm">${esc(e.zona)}</div></td><td class="sm">${fmtDate(e.enviado)}</td>
        <td class="r">${e.clicks ? '<b>' + e.clicks + '</b>' : '<span class="pr-muted">0</span>'}</td><td class="r">${e.vistas || '<span class="pr-muted">0</span>'}</td>
        <td class="r">${e.wa ? `<span class="pr-badge green">💬 ${e.wa}</span>` : '<span class="pr-muted">0</span>'}</td>
        <td class="sm">${esc(e.productos.join(', ') || '—')}</td><td>${badge(STATUS, e.status)}</td></tr>`).join('')}</tbody></table></div>` : '<div class="pr-empty">Todavía no hay mails enviados ni clicks.</div>'}
    </div>`;
  $$('#pr-stats tr[data-id]').forEach(tr => tr.addEventListener('click', () => openLead(tr.dataset.id)));
  if (window.Chart && r.por_dia.length) {
    new window.Chart($('#pr-chart'), {
      type: 'bar',
      data: { labels: r.por_dia.map(d => d.d.slice(5).split('-').reverse().join('/')), datasets: [
        { label: 'Enviados', data: r.por_dia.map(d => d.enviados), backgroundColor: '#d6d6d6' },
        { label: 'Clicks', data: r.por_dia.map(d => d.clicks), backgroundColor: '#F47B20' },
        { label: 'WhatsApp', data: r.por_dia.map(d => d.wa), backgroundColor: '#27AE60' }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
    });
  } else $('#pr-chart').parentElement.innerHTML = '<div class="pr-muted sm">Sin datos en este período.</div>';
};

// ---------------------------------------------------------------- Ajustes
const FORMS = {
  negocio: { title: 'Tu negocio', help: 'Lo que la IA sabe de EBTOOLS para analizar y escribir.', fields: [
    ['nombre', 'Nombre'], ['web', 'Web'], ['whatsapp', 'WhatsApp (solo números, con 549)'], ['descripcion', 'Qué vendés y a quién', 'textarea'],
    ['tono', 'Tono de los mails'], ['remitente', 'Nombre que ve el cliente como remitente'], ['firma', 'Firma', 'textarea'], ['logo', 'Logo (URL)'], ['color', 'Color de los mails', 'color']] },
  busqueda: { title: 'Búsqueda', help: '', fields: [['objetivo', 'Objetivo por defecto', 'textarea'], ['max_por_consulta', 'Máximo de resultados por búsqueda', 'number']] },
  links: { title: 'Links de los mails (avanzado)', help: 'Variables: {web} {lead} {campania} {id} {productos} {texto} {whatsapp}. El ?m={lead} es lo que permite contar los clicks en la web.', fields: [
    ['inicio', 'Link a la web'], ['producto', 'Link a cada producto'], ['whatsapp', 'Botón de WhatsApp']] },
};

// ================================================================ Campaña: el bot
// Un solo dibujo; lo que cambia es data-e (dormido, trabaja, espera, descansa, busca, trabado) y el CSS lo anima.
function botSVG(mini) {
  const env = i => `<g class="b-env e${i}"><rect x="-15" y="-10" width="30" height="20" rx="3" fill="#fff" stroke="#16181c" stroke-width="2.5"/><path d="M-14 -8 L0 3 L14 -8" fill="none" stroke="#16181c" stroke-width="2.5" stroke-linejoin="round"/></g>`;
  return `<svg viewBox="${mini ? '70 6 120 106' : '0 0 260 200'}" aria-hidden="true" focusable="false">
    <ellipse class="b-floor" cx="130" cy="186" rx="104" ry="9"/>
    <g class="b-all">
      <rect x="94" y="98" width="72" height="64" rx="18" fill="#2b2f36"/>
      <g class="b-head">
        <path d="M130 38 V24" stroke="#2b2f36" stroke-width="5" stroke-linecap="round"/><circle class="b-led" cx="130" cy="19" r="7"/>
        <rect x="72" y="58" width="12" height="26" rx="6" fill="#2b2f36"/><rect x="176" y="58" width="12" height="26" rx="6" fill="#2b2f36"/>
        <rect x="80" y="36" width="100" height="68" rx="22" fill="#F47B20"/><rect x="90" y="47" width="80" height="46" rx="14" fill="#16181c"/>
        <g class="b-eyes"><rect x="107" y="60" width="11" height="16" rx="5.5"/><rect x="142" y="60" width="11" height="16" rx="5.5"/></g>
        <g class="b-shut"><path d="M104 69 q8 6 16 0 M140 69 q8 6 16 0"/></g>
        <path class="b-mouth" d="M122 83 q8 5 16 0"/>
      </g>
    </g>
    <g class="b-envs" transform="translate(130 116)">${env(1)}${env(2)}${env(3)}</g>
    <rect x="26" y="162" width="208" height="12" rx="6" fill="#c9ced6"/>
    <g class="b-lap"><rect x="93" y="118" width="74" height="46" rx="7" fill="#eef0f3" stroke="#2b2f36" stroke-width="3"/><rect x="123" y="134" width="14" height="14" rx="2" fill="#F47B20" transform="rotate(45 130 141)"/></g>
    <g class="b-arm l"><path d="M98 122 Q72 138 90 158" /></g><g class="b-arm r"><path d="M162 122 Q188 138 170 158"/></g>
    <g class="b-zzz"><text x="184" y="50">z</text><text x="198" y="34">z</text><text x="214" y="16">Z</text></g>
    <g class="b-clock"><circle cx="212" cy="52" r="21" fill="#fff" stroke="#16181c" stroke-width="3"/><path class="b-hand" d="M212 52 V38"/><path d="M212 52 H221"/></g>
    <g class="b-lens"><circle cx="206" cy="70" r="16" fill="#dff0ff" stroke="#16181c" stroke-width="4"/><path d="M217 82 L229 95" stroke="#16181c" stroke-width="7" stroke-linecap="round"/></g>
    <g class="b-bang"><circle cx="208" cy="46" r="19" fill="#c0392b"/><path d="M208 36 V48 M208 55 V56" stroke="#fff" stroke-width="5" stroke-linecap="round"/></g>
    <g class="b-pile"><rect x="190" y="146" width="36" height="16" rx="2" fill="#fff" stroke="#16181c" stroke-width="2.5"/><rect x="194" y="133" width="36" height="16" rx="2" fill="#fff" stroke="#16181c" stroke-width="2.5"/><rect x="188" y="120" width="36" height="16" rx="2" fill="#fff" stroke="#16181c" stroke-width="2.5"/><path d="M190 122 L206 131 L222 122" fill="none" stroke="#16181c" stroke-width="2.5"/></g>
    <g class="b-ok"><circle cx="130" cy="70" r="30" fill="#1e8e4e"/><path d="M116 71 L126 81 L145 60" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>
  </svg>`;
}

const CAMP = { d: null, timer: null, busy: false };
const plural = (n, s, p) => `${fmtN(n)} ${n === 1 ? s : p || s + 's'}`;
/** "en 12 min", "hoy a las 16", "mañana a las 9", "el lunes a las 9" */
function whenTxt(iso) {
  const t = new Date(iso), min = Math.ceil((t - Date.now()) / 60000);
  if (min <= 1) return 'en un minuto';
  if (min < 60) return `en ${min} min`;
  const day = x => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Argentina/Buenos_Aires' }).format(x);
  const h = new Intl.DateTimeFormat('es-AR', { timeZone: 'America/Argentina/Buenos_Aires', hour: 'numeric', minute: '2-digit', hour12: false }).format(t).replace(/^0/, '').replace(':00', '');
  if (day(t) === day(new Date())) return `hoy a las ${h}`;
  if (day(t) === day(new Date(Date.now() + 864e5))) return `mañana a las ${h}`;
  return `el ${new Intl.DateTimeFormat('es-AR', { timeZone: 'America/Argentina/Buenos_Aires', weekday: 'long' }).format(t)} a las ${h}`;
}
const BOT = '__BOT_NOMBRE__'; // lo completa el servidor; vacío si no tiene nombre
const heroHTML = () => `<section class="pr-camp" id="camp-hero" data-e="carga"><div class="pr-bot-w"><div class="pr-bot" id="camp-bot">${botSVG()}</div>${BOT ? `<span class="pr-bot-n">${esc(BOT)}</span>` : ''}</div>
  <div class="pr-camp-t"><h2 id="camp-h" role="status">Viendo qué hace el bot…</h2><p id="camp-p"></p><div id="camp-x"></div></div></section>
  <div id="pr-wa-aviso"></div><div id="camp-dia"></div>`;

function drawHero() {
  const c = CAMP.d, el = $('#camp-hero'); if (!c || !el) return;
  el.dataset.e = c.estado;  // el dibujo no se rehace: así la animación no salta
  $('#camp-h').textContent = c.titulo;
  $('#camp-p').textContent = c.detalle + (c.proximo ? ` ${c.estado === 'descansa' ? 'Vuelve' : 'El próximo sale'} ${whenTxt(c.proximo)}.` : '');
  const cta = c.estado === 'espera' && c.borradores ? `<button class="pr-btn" data-c="revisar">Revisar ${plural(c.borradores, 'mail')}</button>`
    : c.frenada ? '<button class="pr-btn" data-c="seguir">Seguir igual</button>' : c.estado === 'busca' && /no tiene/.test(c.titulo) ? '<button class="pr-btn" data-c="buscar">Buscar empresas</button>' : '';
  const enAjustes = S.view === 'ajustes';
  $('#camp-x').innerHTML = `
    ${c.activo ? `<div class="pr-camp-day"><b>${fmtN(c.hoy)}</b> de ${fmtN(c.tope)} mails hoy${c.subiendo ? `<small>Arranca de a poco y sube cada día, hasta ${fmtN(c.max)}</small>` : ''}</div>${planHTML(c.plan)}` : ''}
    <div class="pr-row wrap">${cta}
      ${c.activo ? `<button class="pr-btn ${cta ? 'ghost' : 'danger'} big" data-c="apagar">Apagar</button>` : `<button class="pr-btn big go" data-c="prender">Prender campaña</button>`}
      ${enAjustes ? '' : '<button class="pr-btn ghost" data-c="ajustes">Cambiar opciones</button>'}</div>
    `;
  const dia = $('#camp-dia'); if (dia) dia.innerHTML = parteHTML(c);
  $$('#camp-x [data-c]').forEach(b => b.addEventListener('click', () => campAction(b.dataset.c)));
}
/** El parte del día, como lo pasaría un empleado: qué hizo hoy, su diario y lo que va aprendiendo. */
const ICO = {
  busco: '<circle cx="10" cy="10" r="6"/><path d="M15 15 L21 21"/>', hallo: '<path d="M4 21 V8 L12 3 L20 8 V21 M9 21 V14 H15 V21"/>',
  escribio: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M4 7 L12 13 L20 7"/>', respondieron: '<path d="M4 4 H20 V16 H11 L6 21 V16 H4 Z"/>',
};
function parteHTML(c) {
  const p = c.parte || {}, a = c.aprende || { busquedas: [], estilo: [] }, listas = c.listas[c.score] || 0;
  const tile = (k, l, go) => `<button class="pr-parte-t ${k}" data-go2="${go}"><svg viewBox="0 0 24 24" aria-hidden="true">${ICO[k]}</svg><b>${fmtN(p[k] || 0)}</b><span>${l}</span></button>`;
  const max = Math.max(1, ...a.busquedas.map(b => b.ok));
  const hora = iso => { const d = new Date(iso), hoy = new Date().toDateString() === d.toDateString(); return d.toLocaleString('es-AR', hoy ? { hour: '2-digit', minute: '2-digit', hour12: false } : { day: '2-digit', month: '2-digit' }); };
  const DIM = { arranque: 'Arrancar', largo: 'Mails de largo', cierre: 'Cerrar' };
  return `<div class="pr-parte">${tile('busco', 'búsquedas hoy', 'buscar')}${tile('hallo', 'empresas nuevas hoy', 'empresas')}${tile('escribio', 'mails mandados hoy', 'mails')}${tile('respondieron', 'respondieron hoy', 'agenda')}</div>
    <div class="pr-grid2 pr-dia">
      <div class="pr-card"><h3>Diario del bot</h3>${c.diario.length ? `<ol class="pr-diario">${c.diario.map(x => `<li class="${x.mal ? 'mal' : /respondió/.test(x.msg) ? 'bien' : ''}"><time>${hora(x.at)}</time><span>${esc(x.msg)}</span></li>`).join('')}</ol>` : '<p class="pr-muted sm">Todavía no hizo nada. Acá te va a ir contando.</p>'}</div>
      <div class="pr-card"><h3>Empresas en reserva</h3>
        <div class="pr-res"><b>${fmtN(listas)}</b> listas para escribirles<div class="pr-load-bar sm quiet"><i style="width:${Math.min(100, listas / c.meta * 100)}%"></i></div>
          <small>${c.sin_web ? 'Se acabaron las búsquedas gratis de Serper: por ahora sigue con OpenStreetMap.' : listas >= c.meta ? 'Tiene trabajo para varios días.' : `Quiere tener al menos ${fmtN(c.meta)}, así que sigue buscando.`}</small></div>
        ${contactosHTML(c)}
        <h3 style="margin-top:20px">Lo que va aprendiendo</h3>
        ${a.busquedas.length ? `<div class="pr-apr">${a.busquedas.map(b => `<div><span>${esc(b.q)}</span><i style="width:${Math.max(3, b.ok / max * 100)}%"></i><b>${fmtN(b.ok)}</b></div>`).join('')}</div><p class="pr-muted sm">Clientes con mail que trajo cada búsqueda. Repite más las que mejor rinden.</p>` : '<p class="pr-muted sm">Cuando haga varias búsquedas, acá vas a ver cuáles rinden más.</p>'}
        ${a.estilo.length ? `<p class="sm"><b>Lo que más respuestas trae:</b> ${a.estilo.map(x => `${DIM[x.dim]} ${esc(x.txt)}`).join('. ')}.</p>` : `<p class="pr-muted sm">Para saber qué forma de escribir funciona mejor necesita unos 20 mails mandados. Lleva ${fmtN(a.mails_medidos || 0)}.</p>`}
      </div>
    </div>`;
}
/** Los WhatsApp del día: el bot elige y escribe, vos mirás y mandás. */
const WA = { d: null };
function drawWA() {
  const el = $('#pr-wa'), av = $('#pr-wa-aviso'), d = WA.d; if (!d) return;
  const nav = $('[data-n="whatsapp"]'); if (nav) nav.textContent = d.lista.length || '';
  if (av) av.innerHTML = S.view === 'inicio' && d.lista.length ? `<button class="pr-wa-aviso" data-go2="whatsapp"><b>${fmtN(d.lista.length)}</b><span>${d.lista.length === 1 ? 'WhatsApp listo para mandar' : 'WhatsApp listos para mandar'}<small>Ya están escritos. Los mandás vos con un toque.</small></span><i>Verlos</i></button>` : '';
  if (!el) return;
  const ya = d.mandados || [];
  if (!d.lista.length && !ya.length) { el.innerHTML = `<div class="pr-card pr-wa"><h3>Para mandar por WhatsApp</h3><p class="pr-p">${d.preparando ? 'El bot está eligiendo a quién escribirle.' : 'Todavía no hay ninguno listo. Cuando el bot encuentre empresas con celular y sin mail, aparecen acá con el mensaje escrito.'}</p></div>`; return; }
  const t = d.hechos + d.lista.length;
  el.innerHTML = `<div class="pr-card pr-wa"><div class="pr-wa-h"><div><h3>Para mandar por WhatsApp</h3><p class="pr-muted sm">Tienen celular y no publican su mail. El bot ya las filtró y escribió el mensaje: tocá, miralo y mandalo.</p></div>
      ${t ? `<div class="pr-wa-n"><b>${fmtN(d.hechos)}</b> de ${fmtN(t)} hoy<div class="pr-load-bar sm quiet"><i style="width:${(d.hechos / t * 100).toFixed(0)}%"></i></div></div>` : ''}</div>
    ${d.lista.length ? `<ul>${d.lista.map(x => `<li data-wa="${x.id}">
      ${x.producto ? `<img src="${esc(x.producto.img)}" alt="" loading="lazy" title="${esc(x.producto.name)}">` : ''}
      <div class="pr-wa-t"><b>${esc(x.name)}</b><span>${esc([x.rubro, x.lugar].filter(Boolean).join(' · '))}${x.reviews ? ` · ★ ${esc(x.rating)} (${fmtN(x.reviews)})` : ''}</span>
        <details><summary>Ver el mensaje</summary><p>${esc(x.texto).replace(/\n/g, '<br>')}</p></details></div>
      <div class="pr-wa-b"><a class="pr-cbtn wa" target="_blank" rel="noopener" href="https://wa.me/${esc(x.numero)}?text=${encodeURIComponent(x.texto)}">Abrir WhatsApp</a>${tildeWA(x.id)}<span class="pr-wa-l"><button class="pr-wa-x" data-wa-ficha>Ver ficha</button><button class="pr-wa-x" data-wa-quitar>Sacar</button></span></div></li>`).join('')}</ul>`
      : `<p class="pr-p">Listo por hoy. ${d.preparando ? 'El bot ya está preparando más.' : 'Cuando el bot encuentre más empresas con celular, aparecen acá.'}</p>`}</div>
    ${ya.length ? `<div class="pr-card pr-wa ya"><h3>Mandados</h3><p class="pr-muted sm">Si te equivocaste, tocá el tilde y vuelve a la lista. Cada uno queda también en las notas de su contacto, en la Agenda.</p>
      <ul>${ya.map(x => `<li data-wa="${x.id}">${tildeWA(x.id, { id: x.evento, at: x.at })}<div class="pr-wa-t"><b>${esc(x.name)}</b><span>${esc(x.lugar)}</span></div>
        <div class="pr-wa-b">${x.resultado || x.status === 'respondio' ? `<span class="pr-td ellos">${esc(RESULT[x.resultado] || 'Respondió')}</span>` : '<button class="pr-btn ghost sm" data-wa-resp>Contestó</button>'}<button class="pr-wa-x" data-wa-ficha>Ver ficha</button></div></li>`).join('')}</ul></div>` : ''}`;
}
VIEWS.whatsapp = async () => {
  $('#pr-view').innerHTML = `<div id="pr-wa">${WA.d ? '' : skel('rows')}</div>`;
  await loadWA();
};
async function loadWA() { drawWA(); try { WA.d = await call('whatsapp_lista', {}); drawWA(); } catch (_) { /* la próxima vez que se abra Inicio */ } }
document.addEventListener('click', async e => {
  const li = e.target.closest && e.target.closest('[data-wa]'); if (!li || !root.contains(li)) return;
  const id = Number(li.dataset.wa), x = WA.d && WA.d.lista.find(y => y.id === id), y = WA.d && (WA.d.mandados || []).find(z => z.id === id);
  if (e.target.closest('[data-wa-ficha]')) return openLead(id);
  if (e.target.closest('[data-wa-resp]')) return anotarContacto(y, 'whatsapp', () => loadWA(), '', 'interesa');
  if (!x) return;
  if (e.target.closest('a.wa')) { api('registro_toque', { id, canal: 'whatsapp', texto: x.texto }, true).catch(() => {}); TD.duda[id] = 1; return void setTimeout(drawWA, 700); }
  if (!e.target.closest('[data-wa-quitar]')) return;
  li.classList.add('sale');
  try { WA.d = await api('whatsapp_quitar', { id }, true); } catch (_) { /* api ya mostró el error */ }
  drawWA();
});
/** De los clientes potenciales, a cuántos se les puede escribir. */
function contactosHTML(c) {
  const t = c.clientes; if (!t) return '';
  const nada = Math.max(0, t - c.con_mail - c.solo_tel), w = n => (n / t * 100).toFixed(1);
  return `<div class="pr-cont"><h3>Contactos conseguidos</h3>
    <div class="pr-cont-bar" role="img" aria-label="${c.con_mail} con mail, ${c.solo_tel} solo con teléfono, ${nada} sin datos"><i class="m" style="width:${w(c.con_mail)}%"></i><i class="t" style="width:${w(c.solo_tel)}%"></i></div>
    <div class="pr-cont-l"><span class="m"><b>${fmtN(c.con_mail)}</b> con mail</span><span class="t"><b>${fmtN(c.solo_tel)}</b> solo teléfono</span><span><b>${fmtN(nada)}</b> sin datos</span></div>
    <small>${c.faltan ? `El bot todavía tiene que buscarle el mail a ${plural(c.faltan, 'empresa')}. Va de a tandas, solo.` : 'Ya buscó el mail de todas las que cumplen tu puntaje.'}</small></div>`;
}
/** La línea del día: un punto por mail, a la hora que le tocó en el sorteo. */
function planHTML(p) {
  if (!p.turnos.length) return '';
  const a = p.desde * 60, w = (p.hasta - p.desde) * 60, x = m => Math.max(0, Math.min(100, (m - a) / w * 100)).toFixed(1);
  const hh = m => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`, hs = [];
  for (let h = p.desde; h <= p.hasta; h += Math.ceil((p.hasta - p.desde) / 5)) hs.push(h);
  const next = p.turnos.filter(m => m > p.ahora);
  return `<div class="pr-plan" role="img" aria-label="Plan de hoy: ${p.enviados.length} enviados, ${next.length} por salir">
    <div class="pr-plan-l"><s style="width:${x(p.ahora)}%"></s>${p.enviados.map(m => `<i class="sent" style="left:${x(m)}%" title="Mandado ${hh(m)}">✓</i>`).join('')}${next.map(m => `<i style="left:${x(m)}%" title="Sale ${hh(m)}"></i>`).join('')}</div>
    <div class="pr-plan-h">${hs.map(h => `<span style="left:${x(h * 60)}%">${h} h</span>`).join('')}</div></div>`;
}
document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('[data-go2]'); if (b && root.contains(b)) go(b.dataset.go2); });
function drawBotChip() {
  const c = CAMP.d, b = $('#pr-botchip'); if (!b) return;
  b.hidden = !c; if (!c) return;
  if (!b.firstChild) b.innerHTML = `<span class="pr-bot mini">${botSVG(true)}</span><span id="pr-botchip-t"></span>`;
  b.dataset.e = c.estado;
  $('#pr-botchip-t').textContent = (BOT ? BOT + ': ' : '') + (c.activo ? { trabaja: `Trabajando · ${fmtN(c.hoy)} hoy`, espera: 'Te espera a vos', descansa: `Descansando · ${fmtN(c.hoy)} hoy`, busca: 'Buscando empresas', trabado: 'Necesita algo' }[c.estado] : BOT ? 'Dormido' : 'Campaña apagada');
  b.title = c.titulo;
}
async function campAction(a) {
  if (a === 'revisar') { S.mailsFilter = 'borrador'; return go('mails'); }
  if (a === 'buscar') return go('buscar');
  if (a === 'ajustes') { S.ajTab = 'camp'; return go('ajustes'); }
  const c = CAMP.d;
  if (a === 'seguir') { await api('campaign', { seguir: true }); return loadCamp(); }
  if (a === 'prender') {
    const e = S.status.settings.envio;
    const ok = await confirmBox('Prender campaña', `${c.modo === 'auto' ? 'El bot va a escribir y <b>mandar mails solo, sin que los revises</b>' : 'El bot va a escribir los mails y <b>solo salen los que apruebes</b>'}: hasta <b>${e.max_por_dia} por día</b> (los primeros días, menos), ${diasTxt(e.dias)}, de ${e.hora_desde} a ${e.hora_hasta} h.<br><br>Hoy hay <b>${plural(c.listas[c.score] || 0, 'empresa lista', 'empresas listas')}</b> para escribirles. Lo podés apagar cuando quieras.`, 'Prender');
    if (!ok) return;
  }
  await saveCamp({ activo: a === 'prender' }, a === 'prender' ? 'Campaña prendida' : 'Campaña apagada. No sale ningún mail más.');
}
async function saveCamp(value, msg) {
  const r = await api('settings_save', { section: 'envio', value, merge: true });
  S.status.settings = r.settings;
  toast(msg || 'Guardado');
  await loadCamp();
}
/** Trae el estado. Con run, además le hace dar un paso (escribir o mandar uno), si está prendida y en horario. */
async function loadCamp(run) {
  if (CAMP.busy) return;
  CAMP.busy = true;
  try {
    CAMP.d = await call('campaign', { run: !!run });
    const h = CAMP.d.hizo;
    if (h && h.accion === 'enviado') {
      toast(`El bot le escribió a ${h.a}`); softRefresh();
      $$('.pr-bot').forEach(b => { b.classList.add('sent'); setTimeout(() => b.classList.remove('sent'), 2600); });
    }
  } catch (_) { /* se reintenta en el próximo minuto */ } finally { CAMP.busy = false; }
  drawHero(); drawBotChip();
  if (S.view === 'ajustes' && $('#camp-steps')) drawSteps();
}
/** Mientras el panel está abierto, el bot da un paso por minuto (el servidor respeta horario, tope y pausas). */
function campLoop() {
  clearInterval(CAMP.timer);
  CAMP.timer = setInterval(() => {
    if (!root.isConnected || !$('#pr-botchip')) return clearInterval(CAMP.timer);
    loadCamp(CAMP.d && CAMP.d.activo);
  }, 60000);
  loadCamp();
}

const DIAS = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'];
function diasTxt(d) {
  const x = (d || []).slice().sort().join('');
  return x === '01234' ? 'de lunes a viernes' : x === '0123456' ? 'todos los días' : x === '012345' ? 'de lunes a sábado' : (d || []).slice().sort().map(i => DIAS[i].toLowerCase()).join(', ');
}
/** Las 3 decisiones de la campaña. Cada una se guarda al tocarla. */
function drawSteps() {
  const c = CAMP.d, e = S.status.settings.envio; if (!c) return;
  const opt = (grp, val, on, title, sub, extra) => `<button class="pr-opt${on ? ' on' : ''}" data-g="${grp}" data-v="${val}" aria-pressed="${on}"><b>${title}</b><span>${sub}</span>${extra ? `<em>${extra}</em>` : ''}</button>`;
  const scores = [[75, 'Solo las mejores', 'Las que más chances tienen de comprar'], [60, 'Las buenas', 'Lo recomendado para empezar'], [45, 'Todas las posibles', 'Más cantidad, menos puntería']];
  if (!scores.some(x => x[0] === c.score)) scores.push([c.score, 'A tu medida', `Puntaje ${c.score} o más`]);
  const caps = [[10, 'Tranquilo', 'Lo mejor para una cuenta nueva'], [20, 'Normal', 'Después de una o dos semanas'], [30, 'Rápido', 'Cuando ya te responden seguido']];
  if (!caps.some(x => x[0] === e.max_por_dia)) caps.push([e.max_por_dia, 'A tu medida', 'Lo que tenías puesto']);
  const hs = (id, v, a, b) => `<select class="pr-in" id="${id}">${Array.from({ length: b - a + 1 }, (_, i) => `<option value="${a + i}" ${a + i === v ? 'selected' : ''}>${a + i} h</option>`).join('')}</select>`;
  const m = c.motor, okList = c.listas[c.score] || 0;
  const row = (ok, t, sub, btn) => `<li class="${ok ? 'ok' : 'no'}"><i>${ok ? '✓' : '!'}</i><div><b>${t}</b><div class="pr-muted sm">${sub}</div></div>${btn || ''}</li>`;
  const ghOpen = $('#gh-how') && $('#gh-how').open;
  $('#camp-steps').innerHTML = `
    <div class="pr-card"><h3><span class="pr-num">1</span>¿A quién le escribe?</h3>
      <div class="pr-opts">${scores.map(([n, t, d]) => opt('score', n, c.score === n, t, d, plural(c.listas[n] || 0, 'empresa lista', 'empresas listas'))).join('')}</div>
      <p class="pr-muted sm">De ${plural(c.clientes, 'cliente posible', 'clientes posibles')}, ${fmtN(c.con_mail)} ${c.con_mail === 1 ? 'tiene' : 'tienen'} mail. A los que solo tienen teléfono (${fmtN(c.solo_tel)}) escribiles por WhatsApp desde la Agenda. Tus contactos del celular nunca reciben mails solos.</p></div>
    <div class="pr-card"><h3><span class="pr-num">2</span>¿Quién revisa los mails?</h3>
      <div class="pr-opts two">${opt('modo', 'aprobar', c.modo !== 'auto', 'Los reviso yo', 'El bot los escribe y te los deja en Mails. Sale solo lo que apruebes.', 'Recomendado para empezar')}
        ${opt('modo', 'auto', c.modo === 'auto', 'Que mande solo', 'El bot escribe, otra IA controla que no invente nada y sale sin preguntarte.', 'Si alguno no pasa el control, no sale: te queda en Mails')}</div></div>
    <div class="pr-card"><h3><span class="pr-num">3</span>¿Cuántos y cuándo?</h3>
      <div class="pr-opts">${caps.map(([n, t, d]) => opt('max', n, e.max_por_dia === n, `${n} por día`, d, t)).join('')}</div>
      <div class="pr-when"><span>De</span>${hs('c-h1', e.hora_desde, 6, 21)}<span>a</span>${hs('c-h2', e.hora_hasta, 7, 22)}
        <div class="pr-days">${DIAS.map((d, i) => `<button data-day="${i}" class="${(e.dias || []).includes(i) ? 'on' : ''}" aria-pressed="${(e.dias || []).includes(i)}">${d}</button>`).join('')}</div></div>
      <p class="pr-muted sm" style="margin:12px 0 0">Cada día sortea a qué hora sale cada mail, con pausas distintas y más movimiento a media mañana y media tarde. Arranca con unos 5 por día y sube de a poco. Si rebotan varios, se frena solo.</p></div>
    <div class="pr-card"><h3>¿Está todo para que ande?</h3><ul class="pr-checks">
      ${row(S.status.keys.smtp, S.status.keys.smtp ? 'Tu mail está conectado' : 'Falta conectar tu mail', S.status.keys.smtp ? esc(S.status.smtp_user) : 'Se carga en Vercel: SMTP_USER y SMTP_PASS.', S.status.keys.smtp ? '<button class="pr-btn ghost sm" id="m-test">Probar</button>' : '')}
      ${row(okList > 0, okList ? `${plural(okList, 'empresa lista', 'empresas listas')} para recibir` : 'No quedan empresas para escribirles', okList ? 'Con mail y con el puntaje que elegiste.' : (S.status.keys.google || S.status.keys.web ? 'Buscá más empresas o bajá la exigencia en el paso 1.' : 'OpenStreetMap casi no trae mails. Con Serper (gratis y sin tarjeta) el bot busca en Google y saca los mails de las webs.'), okList ? '' : `<button class="pr-btn ghost sm" data-c2="${S.status.keys.google || S.status.keys.web ? 'buscar' : 'claves'}">${S.status.keys.google || S.status.keys.web ? 'Buscar' : 'Cómo conectarlo'}</button>`)}
      ${row(m.ok, m.ok ? 'Trabaja aunque cierres el panel' : 'Por ahora, solo trabaja con esta página abierta', m.ok ? `Última vuelta: ${ago(m.at)}.` : `Para que ande con el panel cerrado falta un paso en GitHub.
        <details class="pr-details" id="gh-how" ${ghOpen ? 'open' : ''}><summary>Ver el paso</summary><ol class="pr-steps sm"><li>${m.repo ? `Abrí <a href="https://github.com/${esc(m.repo)}/settings/secrets/actions/new" target="_blank" rel="noopener">esta página de GitHub</a>.` : 'En GitHub, abrí tu repositorio → Settings → Secrets and variables → Actions → New repository secret.'}</li><li>En <b>Name</b> poné <code>CRON_SECRET</code>.</li><li>En <b>Secret</b> pegá ${m.clave ? 'el mismo valor que ya tenés en Vercel' : 'una clave larga inventada, y cargá la misma en Vercel como <code>CRON_SECRET</code>'}.</li><li>Tocá <b>Add secret</b>. En unas horas esto se pone en verde.</li></ol></details>`)}
    </ul></div>
    <p class="pr-camp-end">Con esto alcanza. Lo de <b>Avanzado</b> no hace falta tocarlo.</p>`;
  $$('#camp-steps [data-g]').forEach(b => b.addEventListener('click', () => {
    const v = b.dataset.v, g = b.dataset.g; if (b.classList.contains('on')) return;
    if (g === 'modo' && v === 'auto' && c.activo) return confirmBox('Que mande solo', 'La campaña está prendida: desde ahora el bot va a mandar mails <b>sin que los revises</b>.', 'Dale').then(ok => ok && saveCamp({ modo: 'auto' }));
    saveCamp(g === 'modo' ? { modo: v } : g === 'score' ? { score_minimo: Number(v) } : { max_por_dia: Number(v) });
  }));
  $$('#camp-steps [data-day]').forEach(b => b.addEventListener('click', () => {
    const i = Number(b.dataset.day), now = e.dias || [], dias = now.includes(i) ? now.filter(x => x !== i) : now.concat(i).sort();
    if (!dias.length) return toast('Dejá al menos un día', 'err');
    saveCamp({ dias });
  }));
  ['#c-h1', '#c-h2'].forEach(q => $(q).addEventListener('change', () => {
    const h1 = Number($('#c-h1').value), h2 = Number($('#c-h2').value);
    if (h2 <= h1) { toast('La hora de fin tiene que ser después de la de inicio', 'err'); return drawSteps(); }
    saveCamp({ hora_desde: h1, hora_hasta: h2 });
  }));
  const mt = $('#m-test'); mt && mt.addEventListener('click', async () => { const r = await api('mail_test'); toast(r.msg, r.ok ? '' : 'err'); });
  $$('#camp-steps [data-c2]').forEach(b => b.addEventListener('click', () => { if (b.dataset.c2 === 'buscar') return go('buscar'); S.ajTab = 'adv'; S.ajOpen = 'claves'; rerender('ajustes'); }));
}
VIEWS.ajustes = async () => {
  const st = await refreshStatus();
  const s = st.settings, e = s.envio, k = st.keys, h = s.recoleccion;
  const tab = S.ajTab = st.features.mail ? (S.ajTab || 'camp') : (S.ajTab === 'adv' ? 'adv' : 'datos');
  const field = (sec, [key, label, type]) => {
    const v = s[sec][key];
    if (type === 'textarea') return `<label class="pr-label">${label}<textarea class="pr-in" data-sec="${sec}" data-k="${key}" rows="3">${esc(v)}</textarea></label>`;
    return `<label class="pr-label">${label}<input class="pr-in" type="${type || 'text'}" data-sec="${sec}" data-k="${key}" value="${esc(v)}"></label>`;
  };
  const form = sec => `${FORMS[sec].help ? `<p class="pr-muted sm">${esc(FORMS[sec].help)}</p>` : ''}${FORMS[sec].fields.map(f => field(sec, f)).join('')}<div class="pr-row"><button class="pr-btn sm" data-save="${sec}">Guardar</button></div>`;
  const fold = (id, title, sub, body) => `<details class="pr-card pr-fold" id="f-${id}" ${S.ajOpen === id ? 'open' : ''}><summary><b>${title}</b><span class="pr-muted sm">${sub}</span></summary><div>${body}</div></details>`;
  const src = (v, l) => `<label class="pr-check"><input type="checkbox" class="h-src" value="${v}" ${(h.fuentes || []).includes(v) ? 'checked' : ''}> ${l}</label>`;
  const keyRow = (l, ok, miss, tone) => `<tr><td>${l}</td><td>${ok ? '<span class="pr-badge green">Conectado</span>' : `<span class="pr-badge ${tone || 'gray'}">${miss}</span>`}</td></tr>`;
  const TABS = [st.features.mail && ['camp', 'Campaña automática'], ['datos', 'Datos de tu negocio'], ['adv', 'Avanzado']].filter(Boolean);
  $('#pr-view').innerHTML = `
    <div class="pr-seg" id="aj-tabs">${TABS.map(([id, l]) => `<button data-t="${id}" class="${tab === id ? 'active' : ''}">${l}</button>`).join('')}</div>
    ${tab === 'camp' ? `${heroHTML()}<div id="camp-steps">${skel('rows')}</div>` : ''}
    ${tab === 'datos' ? `<div class="pr-card pr-narrow"><h3>Datos de tu negocio</h3>${form('negocio')}</div>` : ''}
    ${tab === 'adv' ? `<p class="pr-note">Esta parte es opcional: ya viene configurada. Tocala solo si querés afinar algo.</p>
      ${fold('recol', 'Buscar empresas nuevas solo', h.activo ? 'Prendido' : 'Apagado', `
        <div class="pr-switch-row"><label class="pr-switch"><input type="checkbox" id="h-activo" ${h.activo ? 'checked' : ''} aria-label="Buscar empresas nuevas solo"><span></span></label>
          <div class="sm">Cada 2 horas busca empresas, las analiza y las deja en Agenda → Sugeridos. No le escribe a nadie.</div></div>
        <label class="pr-label">Qué busca</label><textarea class="pr-in" id="h-obj" rows="2">${esc(h.objetivo)}</textarea>
        <label class="pr-label">Búsquedas en Google Maps</label>${chips('h-q', h.consultas, 'Agregar y Enter')}
        <label class="pr-label">Palabras para OpenStreetMap</label>${chips('h-k', h.palabras, 'Agregar y Enter')}
        <label class="pr-label">Provincias <span class="pr-muted">(ninguna marcada = va rotando por todas)</span></label>
        <div class="pr-provs">${st.provincias.map(p => `<label class="pr-check"><input type="checkbox" class="h-z" value="${esc(p)}" ${(h.zonas || []).includes(p) ? 'checked' : ''}> ${esc(p)}</label>`).join('')}</div>
        <div class="pr-form2"><label class="pr-label">Búsquedas por vuelta<input class="pr-in" type="number" id="h-pc" min="1" max="10" value="${h.por_ciclo}"></label>
          <label class="pr-label">Resultados por búsqueda<input class="pr-in" type="number" id="h-max" min="5" max="60" value="${h.max_por_busqueda}"></label>
          <label class="pr-label">Puntaje mínimo para sugerir<input class="pr-in" type="number" id="h-sc" min="30" max="95" value="${h.agenda_score}"></label></div>
        <label class="pr-label">Dónde busca</label><div class="pr-row wrap" style="margin-top:4px">${src('google', 'Google Maps' + (k.google ? '' : ' (sin clave)'))}${src('web', 'Búsqueda web' + (k.web ? '' : ' (sin clave)'))}${src('datos', 'Datos abiertos')}${src('osm', 'OpenStreetMap')}</div>
        <div class="pr-row wrap"><button class="pr-btn sm" id="h-save">Guardar</button><button class="pr-btn ghost sm" id="h-now">Buscar ahora</button></div>`)}
      ${st.features.mail ? fold('mail', 'Detalles de los mails', `${e.seguimiento_dias ? `Segundo mail a los ${e.seguimiento_dias} días` : 'Sin segundo mail'}`, `
        <label class="pr-label">Qué tan exigente es el filtro antes de escribirle a alguien<select class="pr-in" id="e-exi">${[['normal', 'Normal: escribe si parece cliente'], ['exigente', 'Exigente: tiene que haber pruebas'], ['muy_exigente', 'Muy exigente: solo los casos clarísimos']].map(([k, t]) => `<option value="${k}" ${(e.exigencia || 'exigente') === k ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
        <div class="pr-form2"><label class="pr-label">Productos por mail<input class="pr-in" type="number" id="e-np" min="1" max="6" value="${e.productos_por_mail}"></label>
          <label class="pr-label">Si no contesta, escribirle de nuevo a los… días (0 = nunca)<input class="pr-in" type="number" id="e-seg" min="0" max="30" value="${e.seguimiento_dias}"></label>
          <label class="pr-label">Nombre de la campaña (para las estadísticas)<input class="pr-in" id="e-camp" value="${esc(e.campania)}"></label></div>
        <label class="pr-check"><input type="checkbox" id="e-fotos" ${e.adjuntar_fotos ? 'checked' : ''}> Adjuntar las fotos de los productos</label>
        <label class="pr-check"><input type="checkbox" id="e-simple" ${e.estilo === 'personal' ? 'checked' : ''}> Mandar solo texto, sin logo, fotos ni botones</label>
        <p class="pr-muted sm">Si alguien contesta, el bot no le vuelve a escribir. Si pide BAJA, queda marcado para siempre.</p>
        <div class="pr-row wrap"><button class="pr-btn sm" id="e-save">Guardar</button>${k.smtp ? '<button class="pr-btn ghost sm" id="m-replies">Revisar respuestas ahora</button>' : ''}</div>`) : ''}
      ${fold('claves', 'Claves y conexiones', [!k.google && 'falta Google Maps', !k.web && 'falta búsqueda web'].filter(Boolean).join(', ') || 'Todo conectado', `
        <table class="pr-table compact"><tbody>${keyRow('IA (Groq)', k.groq, 'Falta GROQ_API_KEY', 'red')}${st.features.mail ? keyRow('Mail', k.smtp, 'Falta SMTP_USER y SMTP_PASS', 'red') : ''}${keyRow('Base de datos', k.supabase, 'Local (prueba)', 'orange')}${keyRow('Google Maps', k.google, 'Opcional: SERPER_API_KEY')}${keyRow('Búsqueda web', k.web, 'Opcional: SERPER_API_KEY')}</tbody></table>
        ${st.busquedas_gratis != null ? `<p class="pr-p sm">Quedan <b>${fmtN(st.busquedas_gratis)}</b> búsquedas gratis. Cada día gasta un poco menos para que duren, y cuando se terminan sigue con OpenStreetMap. No cobra nada.</p>` : ''}
        <h4>Serper: gratis y sin tarjeta (empezá por esta)</h4><ol class="pr-steps sm"><li>Entrá a <a href="https://serper.dev" target="_blank" rel="noopener">serper.dev</a> y creá la cuenta. Te da 2.500 búsquedas gratis y no pide tarjeta, así que no te puede cobrar: cuando se acaban, deja de buscar.</li>
          <li>Copiá la clave (API Key).</li><li>Cargala en Vercel como <code>SERPER_API_KEY</code> y hacé Redeploy.</li></ol>
        <h4>La API oficial de Google Maps (opcional, pide tarjeta)</h4><p class="pr-muted sm">Con Serper ya lee las fichas de Google Maps. Esta solo suma fotos.</p><ol class="pr-steps sm"><li>Google regala 1.000 búsquedas por mes y cobra las que pasen de ahí. El panel corta solo en ${st.google ? fmtN(st.google.tope) : '900'}${st.google ? ` (este mes van ${fmtN(st.google.busquedas)})` : ''}, así que no llega a cobrar.</li>
          <li>En console.cloud.google.com creá un proyecto y activá <b>Places API (New)</b>.</li><li>Credenciales → Crear credencial → Clave de API, restringida a "Places API (New)". Usala solo para este panel.</li>
          <li>Doble seguro: en Places API (New) → Cuotas, bajá <b>SearchTextRequest por día</b> a 30.</li><li>Cargala en Vercel como <code>GOOGLE_MAPS_API_KEY</code> y hacé Redeploy.</li></ol>`)}
      ${fold('busq', 'Búsqueda manual', 'Lo que aparece escrito en Buscar', form('busqueda'))}
      ${fold('links', 'Links de los mails', 'Sirven para contar los clicks', form('links'))}
      ${fold('reg', 'Registro y mantenimiento', 'Qué hizo el sistema', `<div id="pr-log" class="pr-log sm">${loadingHTML('Trayendo el registro…')}</div><div class="pr-row wrap"><button class="pr-btn ghost sm" id="t-clear">Vaciar cola de tareas</button><button class="pr-btn ghost sm" id="c-reload">Recargar catálogo</button></div>`)}` : ''}`;
  $$('#aj-tabs button').forEach(b => b.addEventListener('click', () => { S.ajTab = b.dataset.t; S.ajOpen = ''; rerender('ajustes'); }));
  $$('[data-save]').forEach(b => b.addEventListener('click', async () => {
    const sec = b.dataset.save, val = {};
    $$(`[data-sec="${sec}"]`).forEach(i => { val[i.dataset.k] = i.type === 'number' ? Number(i.value) : i.value; });
    await api('settings_save', { section: sec, value: val, merge: true }); toast('Guardado'); refreshStatus();
  }));
  if (tab === 'camp') { if (CAMP.d) { drawHero(); drawSteps(); } await loadCamp(); if (!CAMP.d) throw new Error('no pude consultar el estado de la campaña'); return; }
  if (tab !== 'adv') return;
  if (S.ajOpen) $('#f-' + S.ajOpen).scrollIntoView({ block: 'start' });
  const es = $('#e-save'); es && es.addEventListener('click', () => saveCamp({ exigencia: $('#e-exi').value, productos_por_mail: Number($('#e-np').value), seguimiento_dias: Number($('#e-seg').value), campania: $('#e-camp').value.trim() || 'prospeccion', adjuntar_fotos: $('#e-fotos').checked, estilo: $('#e-simple').checked ? 'personal' : 'diseno' }));
  const mr = $('#m-replies'); mr && mr.addEventListener('click', async () => { const r = await api('check_replies'); toast(`Revisado: ${r.nuevas || 0} respuestas nuevas`); });
  bindChips('h-q'); bindChips('h-k');
  const hCollect = () => ({ activo: $('#h-activo').checked, objetivo: $('#h-obj').value.trim(), consultas: chipValues('h-q'), palabras: chipValues('h-k'),
    zonas: $$('.h-z:checked').map(i => i.value), por_ciclo: Number($('#h-pc').value), max_por_busqueda: Number($('#h-max').value),
    agenda_score: Number($('#h-sc').value), fuentes: $$('.h-src:checked').map(i => i.value) });
  const hSave = () => api('settings_save', { section: 'recoleccion', value: hCollect(), merge: true });
  $('#h-save').addEventListener('click', async () => { await hSave(); toast('Guardado'); });
  $('#h-activo').addEventListener('change', async ev => { const on = ev.target.checked; await hSave(); toast(on ? 'Va a buscar empresas solo' : 'Ya no busca empresas solo'); });
  $('#h-now').addEventListener('click', async () => { await hSave(); const r = await api('harvest_now'); toast(r.busquedas ? `${r.busquedas} búsquedas en marcha` : r.motivo); if (r.busquedas) runQueue(); });
  $('#t-clear').addEventListener('click', async () => { if (await confirmBox('Vaciar cola', 'Se cancelan las búsquedas y análisis pendientes.', 'Vaciar', true)) { await api('tasks_clear'); Q.stop = true; Q.paused = false; $('#pr-queue').hidden = true; toast('Cola vacía'); } });
  $('#c-reload').addEventListener('click', async () => { await loadProducts(true); toast(`Catálogo: ${S.products.length} productos`); });
  const lg = await api('log', {}, true);
  $('#pr-log').innerHTML = lg.log.length ? lg.log.map(l => `<div class="${l.level === 'error' ? 'pr-err-t' : ''}"><span class="pr-muted">${fmtDate(l.created_at)}</span> ${esc(l.msg)}</div>`).join('') : '<span class="pr-muted">Sin eventos.</span>';
};

// ---------------------------------------------------------------- arranque
go('inicio');
refreshStatus().then(st => { if (st.features.mail) { $('#pr-botchip').addEventListener('click', () => campAction('ajustes')); campLoop(); } }).catch(() => {});
