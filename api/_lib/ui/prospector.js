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
  contactado: ['Contactado', 'orange'], respondio: ['Respondió', 'green'], baja: ['Pidió baja', 'red'], descartado: ['Descartado', 'gray'], prueba: ['Prueba', 'gray'],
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
  email_test: 'Enviando la prueba', mail_custom: 'Enviando el mail', mail_report: 'Revisando tu Gmail', mail_test: 'Probando la conexión del mail', check_replies: 'Buscando respuestas en tu casilla',
  autopilot_run: 'Preparando los envíos', harvest_now: 'Preparando la búsqueda', search_start: 'Preparando la búsqueda', page_import: 'Preparando la lectura',
  leads_bulk: 'Aplicando los cambios', leads_export: 'Armando el archivo', settings_save: 'Guardando los ajustes', lead_add: 'Guardando el cliente',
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
  ['inicio', 'Inicio'], ['agenda', 'Agenda de clientes'], ['buscar', 'Buscar'], ['empresas', 'Empresas'], ['competencia', 'Competencia'],
  ['mails', 'Mails'], ['simulador', 'Simulador'], ['estadisticas', 'Estadísticas'], ['ajustes', 'Ajustes'],
];

root.innerHTML = `
<div class="pr">
  <header class="pr-top">
    <div>
      <div class="pr-brand">Prospección</div>
      <div class="pr-muted sm">Buscá clientes por rubro, analizalos con IA, mirá la competencia y contactalos.</div>
    </div>
    <div class="pr-top-right"><div class="pr-keys" id="pr-keys"></div><button class="pr-btn ghost sm" id="pr-logout">Salir de prospección</button></div>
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
/** Vuelve a dibujar una sección, solo si es la que está en pantalla. */
function rerender(v) {
  if (S.view !== v) return;
  const nav = ++S.nav;
  return VIEWS[v]().catch(e => {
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
    chip(k.google, 'Google Maps', k.google ? 'Conectado' : 'Falta GOOGLE_MAPS_API_KEY (OpenStreetMap igual funciona)') +
    (S.status.features.mail ? chip(k.smtp, 'Mail', k.smtp ? 'Conectado: ' + S.status.smtp_user : 'Sin conectar') : '') +
    chip(k.supabase, k.supabase ? 'Supabase' : 'Base local', k.supabase ? 'Datos en Supabase' : 'Modo prueba: datos en esta compu');
  const n = (key, v) => { const el = $(`[data-n="${key}"]`); if (el) el.textContent = v ? v : ''; };
  n('mails', S.status.emails.borrador + S.status.emails.aprobado);
  n('competencia', S.status.tipos.competidor);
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
    if (!Q.pausing) $('#pr-queue-txt').textContent = r.pendientes ? `Buscando y analizando empresas: ${fmtN(done)} de ${fmtN(done + r.pendientes)}` : (done ? '¡Listo! Terminó de buscar y analizar' : 'No queda nada pendiente');
    pct(r.pendientes ? done / (done + r.pendientes) * 100 : 100); bar.classList.toggle('ok', !r.pendientes);
    if (!r.pendientes) break;
    if (!r.hechas && !Q.stop) await new Promise(x => setTimeout(x, 3000));  // nada avanzó (cupo de IA u otra pestaña trabajando): no insistir sin parar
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
    <div class="pr-kpis">
      ${kpi('Empresas encontradas', total, `${fmtN(c.nuevo + c.enriquecido)} sin analizar`, 'empresas')}
      ${kpi('Clientes potenciales', t.cliente, 'según la IA', 'empresas')}
      ${kpi('Competidores', t.competidor, 'detectados', 'competencia')}
      ${kpi('Mails para revisar', e.borrador, `${fmtN(e.aprobado)} aprobados`, 'mails')}
      ${kpi('Enviados hoy', st.enviados_hoy, `${fmtN(e.enviado)} en total`, 'estadisticas')}
      ${kpi('Respondieron', c.respondio, `${fmtN(c.baja)} pidieron baja`, 'estadisticas')}
    </div>
    <div class="pr-grid2">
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
      <div class="pr-card">
        <h3>Envío automático</h3>
        ${st.features.mail ? `
        <div class="pr-auto ${env.activo ? 'on' : 'off'}"><span class="pr-auto-dot"></span>${env.activo ? `ACTIVADO · modo ${env.modo === 'auto' ? 'automático' : 'solo aprobados'}` : 'APAGADO'}</div>
        <p class="pr-p pr-muted">${env.activo ? `Manda hasta ${env.max_por_dia} mails por día, uno cada ${env.intervalo_min} min, de ${env.hora_desde} a ${env.hora_hasta} h.` : 'No se manda nada solo. Cuando quieras, lo prendés desde Ajustes.'}
        ${!st.keys.smtp ? '<br><b>Todavía no conectaste el mail.</b>' : ''}</p>
        <p class="pr-p pr-muted sm">Último ciclo automático (GitHub Actions, cada 2 h): ${st.ultimo_cron ? ago(st.ultimo_cron.at) + (st.ultimo_cron.piloto ? ' · ' + esc(st.ultimo_cron.piloto.motivo || st.ultimo_cron.piloto.accion) : '') : 'todavía no corrió'}</p>
        <button class="pr-btn ghost" data-go="ajustes">Configurar</button>` : '<p class="pr-p pr-muted">Esta versión no incluye envío de mails.</p>'}
      </div>
    </div>
    <div class="pr-card"><h3>Catálogo conectado</h3><p class="pr-p">${fmtN(st.productos)} productos leídos directo de la base de EBTOOLS (los mismos de la web, siempre actualizados).</p></div>`;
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
  const msg = a.whatsapp_msg || `Hola! Les escribo de ${S.status ? S.status.settings.negocio.nombre : 'EBTOOLS'}. Somos importadores directos y creo que les pueden servir algunos de nuestros productos. ¿Con quién puedo hablar de compras?`;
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

const tierOf = sc => sc >= 80 ? 'gold' : sc >= 65 ? 'plat' : 'graph';
const TIER_LABEL = { gold: 'Gold', plat: 'Platinum', graph: 'Graphite' };
const CHIP = '<span class="pr-cc-chip" aria-hidden="true"><i></i><i></i><i></i></span>';
const WAVE = '<svg class="pr-cc-wave" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M8 7a7 7 0 0 1 0 10M12 4a11 11 0 0 1 0 16M16 1.5a14 14 0 0 1 0 21" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';

function cardHTML(l, open) {
  const a = l.analysis || {}, c = contactLinks(l);
  const color = hashColor(a.rubro || l.types || l.name), tier = tierOf(l.score || 0);
  const photo = l.foto ? `<img src="${esc(l.foto)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">` : '';
  const btn = (k, href, label, cls) => href ? `<a class="pr-cbtn ${cls || ''}" href="${esc(href)}" target="_blank" rel="noopener" title="${label}">${ICON[k]}<span>${label}</span></a>` : '';
  const zone = [l.city, l.province].filter(Boolean).join(', ');
  return `<article class="pr-bcard tier-${tier}${l.destacado ? ' star' : ''}${open ? ' open' : ''}" draggable="true" data-id="${l.id}" style="--c:${color}">
    <div class="pr-cc" data-toggle="${l.id}" role="button" tabindex="0" aria-expanded="${!!open}" aria-label="${esc(l.name)}">
      <div class="pr-cc-top">
        <span class="pr-cc-brand">${esc((S.status && S.status.settings.negocio.nombre) || 'EBTOOLS')}<small>${TIER_LABEL[tier]}</small></span>
        <span class="pr-cc-right">${l.score != null ? `<span class="pr-cc-score"><small>Puntaje</small>${l.score}</span>` : ''}
          <button class="pr-star" data-star="${l.id}" title="${l.destacado ? 'Quitar de destacadas' : 'Destacar'}" aria-pressed="${!!l.destacado}">${ICON.star}</button></span>
      </div>
      <div class="pr-cc-mid">${CHIP}${WAVE}<span class="pr-cc-photo" style="background:${color}"><b>${esc(initials(l.name))}</b>${photo}</span></div>
      <div class="pr-cc-phone">${l.phone ? `<a href="${esc(c.tel)}">${esc(l.phone)}</a>` : '<span class="pr-cc-none">SIN TELÉFONO</span>'}</div>
      <div class="pr-cc-line">${ICON.mail}${l.email ? `<a href="${esc(c.mail)}">${esc(l.email)}</a>` : '<span class="pr-cc-none">sin mail</span>'}</div>
      <div class="pr-cc-line">${ICON.maps}<span>${esc(zone || 'sin ubicación')}</span></div>
      <div class="pr-cc-foot"><div class="pr-cc-name">${esc(l.name)}</div><div class="pr-cc-rubro">${esc(a.rubro || l.types || '')}</div></div>
    </div>
    ${open ? `<div class="pr-bcard-more">
      <div class="pr-bcard-actions">${btn('wa', c.wa, 'WhatsApp', 'wa')}${btn('tel', c.tel, 'Llamar')}${l.email ? `<button class="pr-cbtn" data-mailai="${l.id}">${ICON.mail}<span>Mail con IA</span></button>` : ''}${btn('maps', c.maps, 'Maps')}${btn('web', c.web, 'Web')}</div>
      <div class="pr-bcard-grid">
        <div>
          <div class="pr-ai-note"><span>Por qué lo eligió la IA</span>${esc(a.nota || a.por_que || 'Todavía no se analizó.')}</div>
          ${a.whatsapp_msg && c.wa ? `<div class="pr-muted sm" style="margin-top:8px">El WhatsApp se abre con: "${esc(a.whatsapp_msg)}"</div>` : ''}
          ${a.angulo ? `<p class="pr-p sm" style="margin-top:8px"><b>Gancho:</b> ${esc(a.angulo)}</p>` : ''}
        </div>
        <div>
          <div class="pr-mini-h">Productos que le mandaría</div>
          <div class="pr-bcard-prods">${l.productos.map(p => `<a href="https://www.ebtools.com.ar/producto?id=${p.id}" target="_blank" rel="noopener" title="${esc(p.name)}"><img src="${esc(p.img)}" alt="" loading="lazy"><span>${esc(p.name)}</span></a>`).join('') || '<span class="pr-muted sm">Ninguno</span>'}</div>
        </div>
      </div>
      <div class="pr-mini-h">Notas</div>
      <textarea class="pr-in" data-notes="${l.id}" rows="2" placeholder="Qué hablaste, con quién, cuándo volver a llamar…">${esc(l.notes || '')}</textarea>
      <div class="pr-row wrap">
        <button class="pr-btn ghost sm" data-savenotes="${l.id}">Guardar notas</button>
        <span class="pr-muted sm" style="margin-left:auto">Mover a:</span>
        ${COLS.filter(([k]) => k !== AG.col).map(([k, label]) => `<button class="pr-btn ghost sm" data-move="${k}" data-mid="${l.id}">${label}</button>`).join('')}
        <button class="pr-btn ghost sm" data-full="${l.id}">Ficha completa</button>
      </div>
    </div>` : ''}
  </article>`;
}

const AG = { f: { q: '', province: '', rubro: '', producto: '', min_score: '', con_mail: false, con_tel: false, destacadas: false, orden: '' },
  col: 'sugeridos', page: 1, data: null, open: null };

VIEWS.agenda = async () => {
  const st = S.status || await refreshStatus();
  await loadProducts();
  const f = AG.f;
  const more = f.rubro || f.producto || f.min_score || f.con_mail || f.con_tel || f.orden;
  $('#pr-view').innerHTML = `
    <div class="pr-ag-head">
      <div><h2>Agenda de clientes</h2><div class="pr-muted sm" id="ag-sub">Tocá una tarjeta para abrirla. Para moverla, arrastrala a otra pestaña.</div></div>
      <div class="pr-row wrap" style="margin:0"><button class="pr-btn ghost sm" id="ag-harvest">Buscar sugeridos ahora</button><button class="pr-btn ghost sm" id="ag-phone">Traer del celular</button><button class="pr-btn sm" id="ag-add">+ Agregar cliente</button></div>
    </div>
    <div class="pr-ag-tabs" id="ag-tabs">${COLS.map(([k, label, sub, col]) => `
      <button class="pr-ag-tab${AG.col === k ? ' active' : ''}" data-col="${k}" style="--cc:${col}"><b>${label}</b><span class="pr-ag-tab-n" data-cn="${k}">…</span><small>${sub}</small></button>`).join('')}</div>
    <div class="pr-ag-filters">
      <input class="pr-in" id="ag-q" placeholder="Buscar por nombre…" value="${esc(f.q)}">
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
    </div>
    <div class="pr-bcards" id="ag-cards">${skel('cards')}</div>
    <div class="pr-pager" id="ag-pager"></div>`;
  let qt;
  const reload = (delay) => { clearTimeout(qt); AG.page = 1; qt = setTimeout(() => loadBoard(), delay || 0); };
  $('#ag-q').addEventListener('input', e => { f.q = e.target.value; reload(250); });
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
  try { d = await api('board', Object.assign({ columna: AG.col, page: AG.page, per: 12 }, AG.f), true); }
  catch (e) {
    if (seq !== AG.seq || !$('#ag-cards')) return;
    $('#ag-cards').classList.remove('dim');
    $('#ag-cards').innerHTML = `<div class="pr-empty err">No se pudieron traer las tarjetas: ${esc(e.message)}<br><br><button class="pr-btn ghost sm">Reintentar</button></div>`;
    $('#ag-cards button').addEventListener('click', () => loadBoard(true));
    return;
  }
  if (seq !== AG.seq) return;  // llegó tarde: ya se pidió otra página o pestaña
  if ($('#ag-cards')) $('#ag-cards').classList.remove('dim');
  AG.data = d;
  const h = AG.data.recoleccion, sub = $('#ag-sub');
  if (sub) sub.textContent = `Tocá una tarjeta para abrirla · arrastrala a otra pestaña para moverla · recolección automática ${h.activo ? 'prendida' : 'apagada'}${AG.data.ultima_recoleccion ? ' (última hace ' + ago(AG.data.ultima_recoleccion) + ')' : ''}`;
  drawBoard();
}

function drawBoard() {
  const d = AG.data, el = $('#ag-cards');
  if (!d || !el) return;
  for (const [k] of COLS) { const n = $(`[data-cn="${k}"]`); if (n) n.textContent = fmtN(d.totales[k]); }
  el.innerHTML = d.items.length ? d.items.map(l => cardHTML(l, String(AG.open) === String(l.id))).join('')
    : `<div class="pr-empty">${AG.col === 'sugeridos' ? 'Sin sugeridos con estos filtros. La recolección automática los va sumando cada 2 h, o tocá "Buscar sugeridos ahora".' : 'No hay tarjetas acá todavía.'}</div>`;
  $('#ag-pager').innerHTML = pagerHTML(d.page, d.total, d.per, 'tarjeta');
  $$('#ag-pager [data-pg]').forEach(b => b.addEventListener('click', () => {
    AG.page = Number(b.dataset.pg); AG.open = null; loadBoard(true);
    $('#ag-tabs').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }));
}

const findLead = id => (AG.data ? AG.data.items.find(l => String(l.id) === String(id)) : null);

async function moveCard(id, to) {
  const lead = findLead(id);
  if (!lead || to === AG.col) return;
  AG.data.items = AG.data.items.filter(l => l !== lead);
  AG.data.total--; AG.data.totales[AG.col]--; AG.data.totales[to]++;
  if (String(AG.open) === String(id)) AG.open = null;
  drawBoard();
  try { await api('agenda_set', { id, columna: to }); toast(`${lead.name} → ${COLS.find(c => c[0] === to)[1]}`); }
  catch (_) { loadBoard(); }
}

function bindBoard() {
  const tabs = $('#ag-tabs'), cards = $('#ag-cards');
  let dragId = null;
  tabs.addEventListener('click', e => { const t = e.target.closest('[data-col]'); if (!t) return; AG.col = t.dataset.col; AG.page = 1; AG.open = null; $$('.pr-ag-tab', tabs).forEach(x => x.classList.toggle('active', x === t)); loadBoard(true); });
  cards.addEventListener('dragstart', e => { const c = e.target.closest('.pr-bcard'); if (!c) return; dragId = c.dataset.id; c.classList.add('dragging'); tabs.classList.add('dropping'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dragId); });
  cards.addEventListener('dragend', e => { const c = e.target.closest('.pr-bcard'); c && c.classList.remove('dragging'); tabs.classList.remove('dropping'); $$('.over', tabs).forEach(x => x.classList.remove('over')); });
  tabs.addEventListener('dragover', e => { const t = e.target.closest('[data-col]'); if (!t || !dragId || t.dataset.col === AG.col) return; e.preventDefault(); $$('.over', tabs).forEach(x => x !== t && x.classList.remove('over')); t.classList.add('over'); });
  tabs.addEventListener('dragleave', e => { const t = e.target.closest('[data-col]'); t && !t.contains(e.relatedTarget) && t.classList.remove('over'); });
  tabs.addEventListener('drop', e => { const t = e.target.closest('[data-col]'); if (!t || !dragId) return; e.preventDefault(); t.classList.remove('over'); const id = dragId; dragId = null; moveCard(id, t.dataset.col); });
  cards.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset.toggle) { e.preventDefault(); e.target.click(); } });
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
    const sv = e.target.closest('[data-savenotes]');
    if (sv) { const l = findLead(sv.dataset.savenotes); l.notes = $(`[data-notes="${l.id}"]`).value; await api('agenda_set', { id: l.id, notes: l.notes }); return toast('Notas guardadas'); }
    const full = e.target.closest('[data-full]');
    if (full) return openLead(full.dataset.full);
    const mai = e.target.closest('[data-mailai]');
    if (mai) { mai.disabled = true; mai.querySelector('span').textContent = 'Escribiendo…'; try { const r = await api('draft_now', { id: mai.dataset.mailai }); openEmail(r.email.id); } finally { mai.disabled = false; mai.querySelector('span').textContent = 'Mail con IA'; } return; }
    if (e.target.closest('a')) {
      if (e.target.closest('.pr-bcard-actions') && (AG.col === 'sugeridos' || AG.col === 'agenda')) setTimeout(() => toast('¿Ya lo contactaste? Arrastralo a "Contactados" para llevar la cuenta.'), 900);
      return;
    }
    const tg = e.target.closest('[data-toggle]');
    if (tg) { AG.open = String(AG.open) === tg.dataset.toggle ? null : tg.dataset.toggle; drawBoard(); }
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
VIEWS.buscar = async () => {
  const st = S.status || await refreshStatus();
  await loadProducts();
  const b = st.settings.busqueda, sug = S.suggestion;
  const hasG = st.keys.google;
  $('#pr-view').innerHTML = `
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
      <td>${badge(STATUS, l.status)}${l.do_not_contact ? ' <span class="pr-badge red">No contactar</span>' : ''}${l.last_error ? ` <span title="${esc(l.last_error)}">⚠️</span>` : ''}</td>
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
  const draw = async () => {
    const { lead: l } = await api('lead', { id });
    const a = l.analysis || {};
    const comp = a.competencia || {};
    m.el.innerHTML = `
      <div class="pr-lead-head">
        <div><h2>${esc(l.name)}</h2><div class="pr-muted">${esc([l.address, l.city, l.province].filter(Boolean).join(' · '))}</div>
          <div class="pr-row wrap">${l.tipo ? badge(TIPO, l.tipo) : ''}${badge(STATUS, l.status)}${l.do_not_contact ? '<span class="pr-badge red">No contactar</span>' : ''}<span class="pr-muted sm">Fuente: ${esc(l.source)} · ref. links: <code>?m=${esc(l.token)}</code></span></div></div>
        <div class="pr-big-score">${l.score != null ? l.score : '—'}<span>puntaje</span></div>
      </div>
      <div class="pr-grid2">
        <div>
          <h4>Contacto</h4>
          <dl class="pr-dl">
            <dt>Mail</dt><dd><input class="pr-in sm" id="pr-l-email" value="${esc(l.email || '')}" placeholder="sin mail"> ${(l.emails || []).length > 1 ? `<div class="pr-muted sm">Otros: ${(l.emails || []).filter(x => x !== l.email).map(esc).join(', ')}</div>` : ''}</dd>
            <dt>Teléfono</dt><dd>${esc(l.phone || '—')}</dd>
            <dt>Web</dt><dd>${l.website ? `<a href="${esc(l.website)}" target="_blank" rel="noopener">${esc(l.website)}</a>` : '—'}</dd>
            <dt>WhatsApp</dt><dd>${l.whatsapp ? `<a href="${esc(l.whatsapp)}" target="_blank" rel="noopener">abrir</a>` : '—'}</dd>
            <dt>Instagram</dt><dd>${l.instagram ? `<a href="${esc(l.instagram)}" target="_blank" rel="noopener">abrir</a>` : '—'}</dd>
            <dt>Maps</dt><dd>${l.maps_url ? `<a href="${esc(l.maps_url)}" target="_blank" rel="noopener">ver en mapa</a>` : '—'} ${l.rating ? `· ★ ${l.rating} (${fmtN(l.reviews)})` : ''}</dd>
            <dt>Rubro</dt><dd>${esc(a.rubro || l.types || '—')}</dd>
          </dl>
          <h4>Notas</h4>
          <textarea class="pr-in" id="pr-l-notes" rows="3" placeholder="Notas internas…">${esc(l.notes || '')}</textarea>
          <div class="pr-row"><button class="pr-btn ghost sm" id="pr-l-save">Guardar</button></div>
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
      <h4>Mails</h4>
      ${l.emails_list.length ? `<table class="pr-table compact"><tbody>${l.emails_list.map(e => `<tr><td>${badge(ESTADO_MAIL, e.status)} ${e.kind === 'seguimiento' ? '<span class="pr-badge gray">seguimiento</span>' : ''}</td><td>${esc(e.subject)}</td><td class="pr-muted sm">${fmtDate(e.sent_at || e.created_at)}</td><td class="r"><button class="pr-btn ghost sm" data-em="${e.id}">Abrir</button></td></tr>`).join('')}</tbody></table>` : '<p class="pr-muted">Ninguno todavía.</p>'}
      <div class="pr-row end wrap sticky">
        <button class="pr-btn ghost sm" id="pr-l-reanal">Re-analizar (leer web de nuevo)</button>
        <button class="pr-btn ghost sm" id="pr-l-dnc">${l.do_not_contact ? 'Permitir contacto' : 'No contactar'}</button>
        <button class="pr-btn" id="pr-l-draft" ${l.do_not_contact ? 'disabled' : ''}>Generar mail con IA</button>
      </div>`;
    $('#pr-l-save', m.el).addEventListener('click', async () => { await api('lead_update', { id, fields: { notes: $('#pr-l-notes', m.el).value, email: $('#pr-l-email', m.el).value.trim() } }); toast('Guardado'); });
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
VIEWS.mails = async () => {
  const st = S.status || await refreshStatus();
  const e = st.emails;
  const tabs = [['borrador', 'Para revisar', e.borrador], ['aprobado', 'Aprobados (en cola)', e.aprobado], ['enviado', 'Enviados', e.enviado], ['error', 'Con error', e.error]];
  $('#pr-view').innerHTML = `
    ${st.features.mail ? '<div class="pr-row between wrap"><span class="pr-muted sm">Mails que arma la IA para las empresas. También podés escribir uno vos y mandarlo a quien quieras.</span><span class="pr-row" style="margin:0"><button class="pr-btn ghost" id="pr-report">¿Llegó? Revisar envíos</button><button class="pr-btn" id="pr-write">Escribir un mail</button></span></div>' : ''}
    <div class="pr-seg">${tabs.map(([k, l, n]) => `<button data-f="${k}" class="${S.mailsFilter === k ? 'active' : ''}">${l} <span>${fmtN(n)}</span></button>`).join('')}</div>
    ${!st.keys.smtp && st.features.mail ? '<div class="pr-note">El mail todavía no está conectado: podés generar, revisar y aprobar, pero no enviar. Ver Ajustes → Mail.</div>' : ''}
    ${S.mailsFilter === 'borrador' && e.borrador ? '<div class="pr-row"><button class="pr-btn ghost sm" id="pr-approve-all">Aprobar todos los borradores</button><span class="pr-muted sm">Aprobado = listo para que el envío automático lo mande (si está prendido) o para mandarlo vos.</span></div>' : ''}
    <div class="pr-card flush"><div id="pr-mails">${loadingHTML('Trayendo los mails…')}</div></div>`;
  $$('.pr-seg button').forEach(b => b.addEventListener('click', () => { S.mailsFilter = b.dataset.f; rerender('mails'); }));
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

/** Mail a mano: destinatario, asunto y texto propios, con el mismo diseño, fotos y links que los demás. */
async function writeMail() {
  const st = S.status || await refreshStatus();
  await loadProducts();
  const d = S.mailDraft = S.mailDraft || { to: '', subject: '', body: '', prods: [] };
  const m = modal('Escribir un mail', `
    <div class="pr-mail-grid">
      <div class="pr-mail-form">
        <label class="pr-label" for="w-to">Para</label><input class="pr-in" id="w-to" type="text" inputmode="email" autocapitalize="off" autocomplete="off" placeholder="nombre@empresa.com" value="${esc(d.to)}">
        <div class="pr-muted sm">Hasta 10, separados por coma. A cada uno le llega por separado.</div>
        <label class="pr-label" for="w-subj">Asunto</label><input class="pr-in" id="w-subj" value="${esc(d.subject)}">
        <label class="pr-label" for="w-body">Texto</label><textarea class="pr-in" id="w-body" rows="9" placeholder="Hola Juan, ¿cómo estás?…">${esc(d.body)}</textarea>
        <label class="pr-label">Productos con foto y link (opcional, hasta 6)</label>
        ${chips('w-prods', d.prods, 'Escribí y elegí un producto')}
        <datalist id="w-dl">${S.products.map(p => `<option value="${esc(p.name)}">`).join('')}</datalist>
        ${st.keys.smtp ? '' : '<div class="pr-note">Para enviar, conectá el mail (Ajustes → Mail).</div>'}
        <div class="pr-row end"><button class="pr-btn ghost" id="w-cancel">Cerrar</button><button class="pr-btn" id="w-send" ${st.keys.smtp ? '' : 'disabled'}>Enviar</button></div>
      </div>
      <div class="pr-mail-preview"><div class="pr-muted sm">Así le llega</div><iframe id="w-frame" title="Vista previa del mail"></iframe></div>
    </div>`, { wide: true });
  bindChips('w-prods'); $('#w-prods input').setAttribute('list', 'w-dl');
  const read = () => {
    const el = $('#w-to', m.el); if (!el || !m.el.isConnected) return null;
    Object.assign(d, { to: el.value, subject: $('#w-subj').value, body: $('#w-body').value, prods: chipValues('w-prods') });
    return { to: d.to, subject: d.subject, body: d.body, productos: d.prods.map(n => (S.products.find(p => p.name === n) || {}).id).filter(Boolean) };
  };
  let t, seq = 0, last = '';
  const preview = async () => {
    const f = read(); if (!f) return;
    const key = JSON.stringify([f.body, f.productos]); if (key === last) return;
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
          ${st.features.mail ? `<div class="pr-row wrap"><input class="pr-in sm" id="pr-e-testto" placeholder="Mandar prueba a… (tu mail)"><button class="pr-btn ghost sm" id="pr-e-test" ${st.keys.smtp ? '' : 'disabled'}>Enviar prueba</button></div>` : ''}` : `<p class="pr-muted sm">Enviado ${fmtDate(em.sent_at)} a ${esc(em.to_addr)}</p>`}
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
    tt && tt.addEventListener('click', async () => { await save(); tt.disabled = true; try { const r = await api('email_test', { id, to: $('#pr-e-testto', m.el).value }); toast('Prueba enviada a ' + r.enviados.join(', ')); } finally { tt.disabled = false; } });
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
        ${st.features.mail ? `<input class="pr-in sm" data-to="${i}" placeholder="mails de prueba, separados por coma">
        <button class="pr-btn sm" data-send="${v.email.id}" data-i="${i}" ${st.keys.smtp ? '' : 'disabled title="Conectá el mail en Ajustes"'}>Enviar prueba</button>` : ''}
        <button class="pr-btn ghost sm" data-edit="${v.email.id}">Editar</button>
        <button class="pr-btn ghost sm" data-copy="${i}">Copiar HTML</button>
      </div>
      ${st.features.mail && !st.keys.smtp ? '<div class="pr-muted sm">Para mandar pruebas conectá el mail (Ajustes → Mail).</div>' : ''}
    </div>`).join('')}`;
  $$('.pr-sim-frame').forEach(f => { f.srcdoc = r.variantes[f.dataset.i].html; });
  $$('[data-copy]').forEach(b => b.addEventListener('click', async () => { await navigator.clipboard.writeText(r.variantes[b.dataset.copy].html); toast('HTML copiado'); }));
  $$('[data-edit]').forEach(b => b.addEventListener('click', () => openEmail(b.dataset.edit)));
  $$('[data-send]').forEach(b => b.addEventListener('click', async () => {
    const to = $(`[data-to="${b.dataset.i}"]`).value;
    b.disabled = true;
    try { const x = await api('email_test', { id: b.dataset.send, to }); toast('Prueba enviada a ' + x.enviados.join(', ')); } finally { b.disabled = false; }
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

VIEWS.ajustes = async () => {
  const st = await refreshStatus();
  const s = st.settings;
  const field = (sec, [k, label, type]) => {
    const v = s[sec][k];
    if (type === 'textarea') return `<label class="pr-label">${label}<textarea class="pr-in" data-sec="${sec}" data-k="${k}" rows="3">${esc(v)}</textarea></label>`;
    return `<label class="pr-label">${label}<input class="pr-in" type="${type || 'text'}" data-sec="${sec}" data-k="${k}" value="${esc(v)}"></label>`;
  };
  const form = sec => `<div class="pr-card"><h3>${FORMS[sec].title}</h3>${FORMS[sec].help ? `<p class="pr-muted sm">${esc(FORMS[sec].help)}</p>` : ''}
    ${FORMS[sec].fields.map(f => field(sec, f)).join('')}<div class="pr-row"><button class="pr-btn sm" data-save="${sec}">Guardar</button></div></div>`;
  const e = s.envio, k = st.keys;
  const days = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'];
  $('#pr-view').innerHTML = `
    <div class="pr-grid2">
      <div>
        ${st.features.mail ? `
        <div class="pr-card">
          <h3>Envío automático</h3>
          <div class="pr-switch-row">
            <label class="pr-switch"><input type="checkbox" id="e-activo" ${e.activo ? 'checked' : ''}><span></span></label>
            <div><b id="e-activo-l">${e.activo ? 'Activado' : 'Apagado'}</b><div class="pr-muted sm">Si está apagado no se manda ningún mail solo, nunca.</div></div>
          </div>
          <label class="pr-label">Modo</label>
          <label class="pr-radio"><input type="radio" name="e-modo" value="aprobar" ${e.modo !== 'auto' ? 'checked' : ''}><div><b>Solo lo que apruebo</b><div class="pr-muted sm">La IA arma borradores; vos los revisás en Mails y el sistema manda los aprobados respetando los límites.</div></div></label>
          <label class="pr-radio"><input type="radio" name="e-modo" value="auto" ${e.modo === 'auto' ? 'checked' : ''}><div><b>Automático total</b><div class="pr-muted sm">Toma las mejores empresas (puntaje mínimo), escribe el mail y lo manda sin pasar por vos.</div></div></label>
          <div class="pr-form2">
            <label class="pr-label">Puntaje mínimo <b id="e-score-v">${e.score_minimo}</b><input type="range" min="30" max="95" step="5" id="e-score" value="${e.score_minimo}"></label>
            <label class="pr-label">Máximo de mails por día<input class="pr-in" type="number" id="e-max" min="1" max="200" value="${e.max_por_dia}"></label>
            <label class="pr-label">Minutos entre mails<input class="pr-in" type="number" id="e-int" min="3" max="240" value="${e.intervalo_min}"></label>
            <label class="pr-label">Seguimiento a los (días, 0 = no)<input class="pr-in" type="number" id="e-seg" min="0" max="30" value="${e.seguimiento_dias}"></label>
            <label class="pr-label">Desde (hora)<input class="pr-in" type="number" id="e-desde" min="0" max="23" value="${e.hora_desde}"></label>
            <label class="pr-label">Hasta (hora)<input class="pr-in" type="number" id="e-hasta" min="1" max="24" value="${e.hora_hasta}"></label>
            <label class="pr-label">Productos por mail<input class="pr-in" type="number" id="e-np" min="1" max="6" value="${e.productos_por_mail}"></label>
            <label class="pr-label">Nombre de campaña<input class="pr-in" id="e-camp" value="${esc(e.campania)}"></label>
          </div>
          <label class="pr-label">Días</label>
          <div class="pr-row wrap">${days.map((d, i) => `<label class="pr-check"><input type="checkbox" class="e-day" value="${i}" ${(e.dias || []).includes(i) ? 'checked' : ''}> ${d}</label>`).join('')}</div>
          <label class="pr-check"><input type="checkbox" id="e-fotos" ${e.adjuntar_fotos ? 'checked' : ''}> Adjuntar las fotos de los productos (si pesan mucho van por link)</label>
          <div class="pr-row wrap"><button class="pr-btn" id="e-save">Guardar envío</button><button class="pr-btn ghost sm" id="e-step">Ejecutar un ciclo ahora</button></div>
          <p class="pr-muted sm">Último ciclo automático: ${st.ultimo_cron ? ago(st.ultimo_cron.at) : 'todavía no corrió'}. Lo dispara GitHub Actions cada 2 horas (necesita el secret <code>CRON_SECRET</code>).</p>
        </div>
        <div class="pr-card">
          <h3>Mail</h3>
          ${k.smtp ? `<p class="pr-p">Conectado como <b>${esc(st.smtp_user)}</b>.</p><div class="pr-row wrap"><button class="pr-btn ghost sm" id="m-test">Probar conexión</button><button class="pr-btn ghost sm" id="m-replies">Revisar respuestas ahora</button></div>`
            : `<p class="pr-p">Todavía no está conectado. Se conecta con dos variables en Vercel: <code>SMTP_USER</code> (tu mail) y <code>SMTP_PASS</code> (contraseña de aplicación).</p>`}
          <p class="pr-muted sm">Las respuestas y los pedidos de BAJA se detectan solos leyendo la bandeja de entrada: frenan los seguimientos y marcan a la empresa.</p>
        </div>` : ''}
        <div class="pr-card">
          <h3>Recolección automática</h3>
          <div class="pr-switch-row">
            <label class="pr-switch"><input type="checkbox" id="h-activo" ${s.recoleccion.activo ? 'checked' : ''}><span></span></label>
            <div><b>${s.recoleccion.activo ? 'Prendida' : 'Apagada'}</b><div class="pr-muted sm">Cada 2 horas (GitHub Actions) busca y analiza empresas nuevas y las deja en Agenda → Sugeridos. No contacta a nadie.</div></div>
          </div>
          <label class="pr-label">Qué busca</label><textarea class="pr-in" id="h-obj" rows="2">${esc(s.recoleccion.objetivo)}</textarea>
          <label class="pr-label">Búsquedas en Google Maps</label>${chips('h-q', s.recoleccion.consultas, 'Agregar y Enter')}
          <label class="pr-label">Palabras para OpenStreetMap</label>${chips('h-k', s.recoleccion.palabras, 'Agregar y Enter')}
          <label class="pr-label">Provincias <span class="pr-muted">(ninguna marcada = rota por todas)</span></label>
          <div class="pr-provs">${st.provincias.map(p => `<label class="pr-check"><input type="checkbox" class="h-z" value="${esc(p)}" ${(s.recoleccion.zonas || []).includes(p) ? 'checked' : ''}> ${esc(p)}</label>`).join('')}</div>
          <div class="pr-form2">
            <label class="pr-label">Búsquedas por ciclo<input class="pr-in" type="number" id="h-pc" min="1" max="10" value="${s.recoleccion.por_ciclo}"></label>
            <label class="pr-label">Resultados por búsqueda<input class="pr-in" type="number" id="h-max" min="5" max="60" value="${s.recoleccion.max_por_busqueda}"></label>
            <label class="pr-label">Puntaje mínimo para sugerir<input class="pr-in" type="number" id="h-sc" min="30" max="95" value="${s.recoleccion.agenda_score}"></label>
          </div>
          <div class="pr-row wrap"><label class="pr-check"><input type="checkbox" class="h-src" value="google" ${(s.recoleccion.fuentes || []).includes('google') ? 'checked' : ''}> Google Maps</label>
            <label class="pr-check"><input type="checkbox" class="h-src" value="web" ${(s.recoleccion.fuentes || []).includes('web') ? 'checked' : ''}> Búsqueda web${k.web ? '' : ' <span class="pr-muted">(sin clave)</span>'}</label>
            <label class="pr-check"><input type="checkbox" class="h-src" value="datos" ${(s.recoleccion.fuentes || []).includes('datos') ? 'checked' : ''}> Datos abiertos</label>
            <label class="pr-check"><input type="checkbox" class="h-src" value="osm" ${(s.recoleccion.fuentes || []).includes('osm') ? 'checked' : ''}> OpenStreetMap</label></div>
          <div class="pr-row wrap"><button class="pr-btn" id="h-save">Guardar recolección</button><button class="pr-btn ghost sm" id="h-now">Correr un ciclo ahora</button></div>
          <p class="pr-muted sm">Cada ciclo usa cuota de Google Maps y de Groq: con ${s.recoleccion.por_ciclo} búsquedas cada 2 h son ~${s.recoleccion.por_ciclo * 12 * 30} búsquedas por mes.</p>
        </div>
        ${form('busqueda')}
      </div>
      <div>
        ${form('negocio')}
        <div class="pr-card">
          <h3>Claves y conexiones</h3>
          <table class="pr-table compact"><tbody>
            <tr><td>IA (Groq)</td><td>${k.groq ? '<span class="pr-badge green">Conectada</span>' : '<span class="pr-badge red">Falta GROQ_API_KEY</span>'}</td></tr>
            <tr><td>Búsqueda web</td><td>${k.web ? '<span class="pr-badge green">Conectada</span>' : '<span class="pr-badge gray">Opcional — falta BRAVE_SEARCH_API_KEY o SERPER_API_KEY</span>'}</td></tr>
            <tr><td>Google Maps</td><td>${k.google ? '<span class="pr-badge green">Conectado</span>' : '<span class="pr-badge gray">Opcional — falta GOOGLE_MAPS_API_KEY</span>'}</td></tr>
            ${st.features.mail ? `<tr><td>Mail</td><td>${k.smtp ? '<span class="pr-badge green">Conectado</span>' : '<span class="pr-badge gray">Sin conectar</span>'}</td></tr>` : ''}
            <tr><td>Base de datos</td><td>${k.supabase ? '<span class="pr-badge green">Supabase</span>' : '<span class="pr-badge orange">Local (prueba)</span>'}</td></tr>
          </tbody></table>
          <details class="pr-details"><summary>Cómo sacar la clave de Google Maps</summary><ol class="pr-steps sm">
            <li>Entrá a console.cloud.google.com y creá un proyecto.</li><li>APIs y servicios → Biblioteca → activá <b>Places API (New)</b>.</li>
            <li>Credenciales → Crear credencial → Clave de API. Restringila a "Places API (New)".</li><li>Cargala en Vercel como <code>GOOGLE_MAPS_API_KEY</code> y redeployá.</li>
            <li>Google pide una tarjeta para activar la facturación, pero trae una cuota gratis por mes. Sin clave, OpenStreetMap funciona gratis igual.</li></ol></details>
          <details class="pr-details"><summary>Cómo sacar la clave de búsqueda web</summary><ol class="pr-steps sm">
            <li><b>Brave Search</b> (recomendado): brave.com/search/api → plan gratis (2000 búsquedas por mes) → copiá la clave como <code>BRAVE_SEARCH_API_KEY</code>.</li>
            <li>O <b>Serper</b> (resultados de Google): serper.dev → 2500 búsquedas gratis → <code>SERPER_API_KEY</code>.</li></ol></details>
          <p class="pr-muted sm">Las claves se cargan en Vercel → Settings → Environment Variables. Nunca se guardan en el código.</p>
        </div>
        ${form('links')}
        <div class="pr-card"><h3>Registro</h3><div id="pr-log" class="pr-log sm">${loadingHTML('Trayendo el registro…')}</div>
          <div class="pr-row"><button class="pr-btn ghost sm" id="t-clear">Vaciar cola de tareas</button><button class="pr-btn ghost sm" id="c-reload">Recargar catálogo</button></div></div>
      </div>
    </div>`;
  $$('[data-save]').forEach(b => b.addEventListener('click', async () => {
    const sec = b.dataset.save, val = {};
    $$(`[data-sec="${sec}"]`).forEach(i => { val[i.dataset.k] = i.type === 'number' ? Number(i.value) : i.value; });
    await api('settings_save', { section: sec, value: val }); toast('Guardado'); refreshStatus();
  }));
  if (st.features.mail) {
    $('#e-score').addEventListener('input', ev => { $('#e-score-v').textContent = ev.target.value; });
    const collect = () => ({
      activo: $('#e-activo').checked, modo: (root.querySelector('[name="e-modo"]:checked') || {}).value || 'aprobar',
      score_minimo: Number($('#e-score').value), max_por_dia: Number($('#e-max').value), intervalo_min: Number($('#e-int').value),
      seguimiento_dias: Number($('#e-seg').value), hora_desde: Number($('#e-desde').value), hora_hasta: Number($('#e-hasta').value),
      productos_por_mail: Number($('#e-np').value), campania: $('#e-camp').value.trim() || 'prospeccion',
      dias: $$('.e-day:checked').map(i => Number(i.value)), adjuntar_fotos: $('#e-fotos').checked,
    });
    $('#e-activo').addEventListener('change', async ev => {
      if (ev.target.checked) {
        const v = collect();
        const ok = await confirmBox('Activar envío automático', `Desde ahora se van a mandar mails <b>solos</b>: hasta <b>${v.max_por_dia} por día</b>, uno cada <b>${v.intervalo_min} min</b>, de ${v.hora_desde} a ${v.hora_hasta} h, en modo <b>${v.modo === 'auto' ? 'automático total' : 'solo aprobados'}</b>.${k.smtp ? '' : '<br><br>Ojo: el mail todavía no está conectado, así que no va a mandar nada hasta que lo conectes.'}`, 'Activar');
        if (!ok) { ev.target.checked = false; return; }
      }
      $('#e-activo-l').textContent = ev.target.checked ? 'Activado' : 'Apagado';
      await api('settings_save', { section: 'envio', value: collect() });
      toast(ev.target.checked ? 'Envío automático ACTIVADO' : 'Envío automático apagado'); refreshStatus();
    });
    $('#e-save').addEventListener('click', async () => { await api('settings_save', { section: 'envio', value: collect() }); toast('Guardado'); refreshStatus(); });
    $('#e-step').addEventListener('click', async () => { const r = await api('autopilot_run'); toast(r.accion === 'enviado' ? 'Se envió un mail' : (r.motivo || r.accion)); refreshStatus(); });
    const mt = $('#m-test'); mt && mt.addEventListener('click', async () => { const r = await api('mail_test'); toast(r.msg, r.ok ? '' : 'err'); });
    const mr = $('#m-replies'); mr && mr.addEventListener('click', async () => { const r = await api('check_replies'); toast(`Revisado: ${r.nuevas || 0} respuestas nuevas`); });
  }
  bindChips('h-q'); bindChips('h-k');
  const hCollect = () => ({ activo: $('#h-activo').checked, objetivo: $('#h-obj').value.trim(), consultas: chipValues('h-q'), palabras: chipValues('h-k'),
    zonas: $$('.h-z:checked').map(i => i.value), por_ciclo: Number($('#h-pc').value), max_por_busqueda: Number($('#h-max').value),
    agenda_score: Number($('#h-sc').value), fuentes: $$('.h-src:checked').map(i => i.value) });
  $('#h-save').addEventListener('click', async () => { await api('settings_save', { section: 'recoleccion', value: hCollect() }); toast('Recolección guardada'); rerender('ajustes'); });
  $('#h-activo').addEventListener('change', async () => { await api('settings_save', { section: 'recoleccion', value: hCollect() }); toast($('#h-activo').checked ? 'Recolección prendida' : 'Recolección apagada'); });
  $('#h-now').addEventListener('click', async () => { await api('settings_save', { section: 'recoleccion', value: hCollect() }); const r = await api('harvest_now'); toast(r.busquedas ? `${r.busquedas} búsquedas en marcha` : r.motivo); if (r.busquedas) runQueue(); });
  $('#t-clear').addEventListener('click', async () => { if (await confirmBox('Vaciar cola', 'Se cancelan las búsquedas y análisis pendientes.', 'Vaciar', true)) { await api('tasks_clear'); Q.stop = true; Q.paused = false; $('#pr-queue').hidden = true; toast('Cola vacía'); } });
  $('#c-reload').addEventListener('click', async () => { await loadProducts(true); toast(`Catálogo: ${S.products.length} productos`); });
  const lg = await api('log', {}, true);
  $('#pr-log').innerHTML = lg.log.length ? lg.log.map(l => `<div class="${l.level === 'error' ? 'pr-err-t' : ''}"><span class="pr-muted">${fmtDate(l.created_at)}</span> ${esc(l.msg)}</div>`).join('') : '<span class="pr-muted">Sin eventos.</span>';
};

// ---------------------------------------------------------------- arranque
go('inicio');
