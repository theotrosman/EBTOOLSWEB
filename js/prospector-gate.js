/* ===== EBTOOLS — PROSPECCIÓN: acceso con PIN =====
   Este archivo es lo único público. Muestra el teclado del PIN y, recién con
   el PIN correcto, descarga la herramienta desde /api/prospector (que la
   entrega solo con un token firmado). El PIN no está en ningún archivo: lo
   valida el servidor contra una variable de entorno, con 3 intentos cada 4 h
   por dispositivo. */
(function () {
  'use strict';
  const API = '/api/prospector';
  const LS_TOKEN = 'pr_token', LS_EXP = 'pr_token_exp', LS_DEV = 'pr_device';
  let root = null, loaded = false, pin = '', busy = false, timer = null;

  function device() {
    let d = localStorage.getItem(LS_DEV);
    if (!d) {
      d = (crypto.randomUUID ? crypto.randomUUID() : 'd' + Date.now().toString(36) + Math.random().toString(36).slice(2, 14));
      localStorage.setItem(LS_DEV, d);
    }
    return d;
  }
  const token = () => (Number(localStorage.getItem(LS_EXP) || 0) > Date.now() ? localStorage.getItem(LS_TOKEN) : null);

  async function call(action, body, opts) {
    const headers = { 'Content-Type': 'application/json', 'X-Device': device() };
    const t = token();
    if (t) headers.Authorization = 'Bearer ' + t;
    const res = await fetch(API + '?a=' + encodeURIComponent(action), {
      method: 'POST', headers, body: JSON.stringify(body || {}), signal: opts && opts.signal,
    });
    let data = {};
    try { data = await res.json(); } catch (_) { data = { error: 'Respuesta inválida del servidor (' + res.status + ')' }; }
    if (res.status === 401 && data.need_pin) { logout(true); throw new Error(data.error); }
    if (!res.ok) { const e = new Error(data.error || ('Error ' + res.status)); e.status = res.status; e.data = data; throw e; }
    return data;
  }

  function logout(expired) {
    localStorage.removeItem(LS_TOKEN); localStorage.removeItem(LS_EXP);
    loaded = false;
    if (root) renderPin(expired ? 'Tu sesión venció. Ingresá el PIN de nuevo.' : '');
  }

  // ---------- Teclado ----------
  const LOCK = `<svg class="prg-lock" viewBox="0 0 16 16" width="44" height="44" shape-rendering="crispEdges" aria-hidden="true">
    <rect x="5" y="1" width="6" height="1" fill="#8a8f98"/><rect x="4" y="2" width="1" height="5" fill="#8a8f98"/><rect x="11" y="2" width="1" height="5" fill="#8a8f98"/>
    <rect x="5" y="2" width="6" height="1" fill="#c7cbd1"/>
    <rect x="2" y="7" width="12" height="8" fill="#e9a825"/><rect x="2" y="7" width="12" height="1" fill="#f6c453"/><rect x="2" y="14" width="12" height="1" fill="#b7801a"/>
    <rect x="7" y="9" width="2" height="4" fill="#5b3d0a"/><rect x="6" y="9" width="1" height="1" fill="#5b3d0a"/></svg>`;

  function renderPin(msg) {
    clearInterval(timer);
    pin = '';
    document.dispatchEvent(new CustomEvent('guia', { detail: null }));
    root.innerHTML = `
      <div class="prg-wrap">
        <div class="prg-card" role="dialog" aria-label="Ingresar PIN">
          ${LOCK}
          <div class="prg-title">Prospección</div>
          <div class="prg-dots" id="prg-dots" aria-live="polite"></div>
          <div class="prg-pad">
            ${[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => `<button class="prg-key" data-k="${n}">${n}</button>`).join('')}
            <button class="prg-key prg-key-sm" data-k="C" title="Borrar todo">C</button>
            <button class="prg-key" data-k="0">0</button>
            <button class="prg-key prg-key-sm" data-k="B" title="Borrar">⌫</button>
          </div>
          <button class="prg-enter" id="prg-enter">ENTRAR</button>
          <div class="prg-msg" id="prg-msg">${msg || ''}</div>
          <div class="prg-hint" id="prg-hint">Máximo 3 intentos cada 4 horas en este dispositivo.</div>
        </div>
      </div>`;
    root.querySelectorAll('.prg-key').forEach(b => b.addEventListener('click', () => press(b.dataset.k)));
    root.querySelector('#prg-enter').addEventListener('click', submit);
    drawDots();
    refreshStatus();
  }

  function drawDots() {
    const el = root && root.querySelector('#prg-dots');
    if (!el) return;
    const n = 8;
    el.innerHTML = Array.from({ length: n }, (_, i) => `<span class="prg-dot${i < pin.length ? ' on' : ''}"></span>`).join('');
  }

  function press(k) {
    if (busy || root.querySelector('.prg-card.locked')) return;
    if (k === 'C') pin = '';
    else if (k === 'B') pin = pin.slice(0, -1);
    else if (pin.length < 8) pin += k;
    drawDots();
  }

  function setMsg(t, kind) {
    const m = root.querySelector('#prg-msg');
    if (m) { m.textContent = t || ''; m.className = 'prg-msg' + (kind ? ' ' + kind : ''); }
  }

  function lockFor(seconds) {
    const card = root.querySelector('.prg-card');
    card.classList.add('locked');
    const end = Date.now() + seconds * 1000;
    const tick = () => {
      const left = Math.max(0, Math.round((end - Date.now()) / 1000));
      if (!left) { clearInterval(timer); card.classList.remove('locked'); setMsg(''); refreshStatus(); return; }
      const h = Math.floor(left / 3600), m = Math.floor(left % 3600 / 60), s = left % 60;
      setMsg(`Bloqueado por demasiados intentos. Probá de nuevo en ${h ? h + ' h ' : ''}${m} min ${h ? '' : s + ' s'}`, 'err');
    };
    clearInterval(timer); tick(); timer = setInterval(tick, 1000);
  }

  async function refreshStatus() {
    try {
      const r = await fetch(API + '?a=pin_status', { method: 'POST', headers: { 'X-Device': device() } }).then(x => x.json());
      if (!r.configured) { setMsg('Falta configurar PANEL_PIN en Vercel.', 'err'); return; }
      if (r.retry_in) lockFor(r.retry_in);
      else if (r.tries_left < r.max_tries) root.querySelector('#prg-hint').textContent = `Te quedan ${r.tries_left} de ${r.max_tries} intentos (se renuevan cada ${r.window_hours} h).`;
    } catch (_) { /* sin red: igual se puede intentar */ }
  }

  async function submit() {
    if (busy || !pin) return;
    const enter = root.querySelector('#prg-enter');
    busy = true; setMsg(''); enter.classList.add('busy'); enter.textContent = 'VERIFICANDO';
    try {
      const r = await call('login', { pin, device: device() });
      localStorage.setItem(LS_TOKEN, r.token);
      localStorage.setItem(LS_EXP, String(Date.now() + r.hours * 3600 * 1000 - 60000));
      pin = '';
      await loadApp();
    } catch (e) {
      if (!root.querySelector('#prg-enter')) renderPin('');  // el PIN estaba bien pero falló la descarga
      pin = ''; drawDots();
      const card = root.querySelector('.prg-card');
      card.classList.remove('shake'); void card.offsetWidth; card.classList.add('shake');
      if (e.data && e.data.retry_in) lockFor(e.data.retry_in);
      else {
        setMsg(e.message, 'err');
        if (e.data && e.data.tries_left != null) root.querySelector('#prg-hint').textContent = `Te quedan ${e.data.tries_left} intento${e.data.tries_left === 1 ? '' : 's'}.`;
      }
    } finally {
      busy = false;
      const b = root.querySelector('#prg-enter'); if (b) { b.classList.remove('busy'); b.textContent = 'ENTRAR'; }
    }
  }

  async function loadApp() {
    root.innerHTML = '<div class="prg-loading" role="status"><i class="prg-spin"></i>Abriendo Prospección…</div>';
    const { js, css } = await call('ui');
    let st = document.getElementById('pr-style');
    if (!st) { st = document.createElement('style'); st.id = 'pr-style'; document.head.appendChild(st); }
    st.textContent = css;
    loaded = true;
    // como texto de un <script> y no con new Function: así la página puede tener prohibido eval
    window.__PR = { root, call, logout, device };
    const s = document.createElement('script');
    s.textContent = '(function (PR) { delete window.__PR;\n' + js + '\n})(window.__PR);';
    document.head.appendChild(s); s.remove();
  }

  function onKey(e) {
    if (!root || loaded || !root.offsetParent) return;
    if (/^[0-9]$/.test(e.key)) { press(e.key); e.preventDefault(); }
    else if (e.key === 'Backspace') { press('B'); e.preventDefault(); }
    else if (e.key === 'Escape') press('C');
    else if (e.key === 'Enter') { submit(); e.preventDefault(); }
  }

  window.PRGate = {
    open(el) {
      root = el || document.getElementById('pr-root');
      if (!root || loaded) return;
      if (token()) loadApp().catch(err => renderPin(err.message));
      else renderPin('');
    },
  };
  document.addEventListener('keydown', onKey);
})();
