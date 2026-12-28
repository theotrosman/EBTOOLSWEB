/* ===== EBTOOLS — LISTA DE CONSULTA =====
   El visitante junta varios productos y manda UN solo WhatsApp con todos
   (nombre + link de cada uno). La lista vive en localStorage del navegador.

   Cualquier botón con data-consult-id="<id>" se mantiene sincronizado
   (texto "Agregar" / "En tu consulta"). API: window.EBConsulta. */
(function () {
  'use strict';
  const KEY = 'eb_consulta';
  const WA_NUM = '5491171349389';
  const MAX = 30;

  function load() {
    try {
      const v = JSON.parse(localStorage.getItem(KEY) || '[]');
      return Array.isArray(v) ? v.filter(x => x && x.id).slice(0, MAX) : [];
    } catch (_) { return []; }
  }
  let items = load();
  function save() { try { localStorage.setItem(KEY, JSON.stringify(items)); } catch (_) {} }

  const escH = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');

  function productName(id) {
    try {
      if (typeof getProductById === 'function') {
        const p = getProductById(id);
        if (p) return p.name;
      }
    } catch (_) {}
    return '';
  }

  const has = (id) => items.some(x => String(x.id) === String(id));

  function add(id, name) {
    if (has(id) || items.length >= MAX) return;
    items.push({ id: Number(id), name: name || productName(id) || ('Producto ' + id) });
    save(); render(true);
  }
  function remove(id) {
    items = items.filter(x => String(x.id) !== String(id));
    save(); render(false);
  }
  function toggle(id, name) { has(id) ? remove(id) : add(id, name); }
  function clear() { items = []; save(); render(false); }

  function waHref() {
    const lines = items.map((x, i) => `${i + 1}. ${x.name} — https://ebtools.com.ar/producto/${x.id}`);
    const msg = `Hola EBTOOLS! Quiero cotizar estos productos:\n\n${lines.join('\n')}\n\n¿Me pasan precio y disponibilidad? Gracias!`;
    return `https://wa.me/${WA_NUM}?text=${encodeURIComponent(msg)}`;
  }

  // ---------- Botones "Agregar a mi consulta" ----------
  function buttonLabel(inList, corto) { return corto ? (inList ? '✓ Agregado' : '+ Agregar') : inList ? '✓ En tu consulta' : '+ Agregar a mi consulta'; }
  function syncButtons() {
    document.querySelectorAll('[data-consult-id]').forEach(btn => {
      const on = has(btn.getAttribute('data-consult-id'));
      btn.classList.toggle('is-added', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      const label = btn.querySelector('.consult-label') || btn;
      const corto = btn.classList.contains('btn-card-add');  // en las tarjetas, un solo renglón
      label.textContent = buttonLabel(on, corto);
      if (corto) btn.setAttribute('aria-label', buttonLabel(on).replace(/^\W+/, ''));
    });
  }

  // ---------- Barra flotante ----------
  let bar, panel, open = false;
  function build() {
    bar = document.createElement('div');
    bar.className = 'consult-bar';
    bar.setAttribute('role', 'region');
    bar.setAttribute('aria-label', 'Tu lista de consulta');
    bar.innerHTML = `
      <div class="consult-panel" id="consult-panel" hidden>
        <div class="consult-panel-head">
          <strong>Tu consulta</strong>
          <button type="button" class="consult-clear">Vaciar</button>
        </div>
        <ul class="consult-list"></ul>
      </div>
      <div class="consult-pill">
        <button type="button" class="consult-toggle" aria-expanded="false" aria-controls="consult-panel">
          <span class="consult-count">0</span><span class="consult-toggle-txt">en tu consulta</span>
        </button>
        <a class="consult-send" target="_blank" rel="noopener" href="#">Enviar por WhatsApp</a>
      </div>`;
    document.body.appendChild(bar);
    panel = bar.querySelector('.consult-panel');
    bar.querySelector('.consult-toggle').addEventListener('click', () => setOpen(!open));
    bar.querySelector('.consult-clear').addEventListener('click', () => { clear(); setOpen(false); });
    bar.querySelector('.consult-list').addEventListener('click', (ev) => {
      const b = ev.target.closest('[data-remove]');
      if (b) remove(b.getAttribute('data-remove'));
    });
    bar.querySelector('.consult-send').addEventListener('click', () => {
      try {
        if (window.EBTrack && typeof window.EBTrack.consultList === 'function') window.EBTrack.consultList(items.map(x => x.id));
      } catch (_) {}
    });
    document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && open) setOpen(false); });
  }
  function setOpen(v) {
    open = v && items.length > 0;
    if (!panel) return;
    panel.hidden = !open;
    bar.querySelector('.consult-toggle').setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  function render(bump) {
    syncButtons();
    if (!bar) return;
    const n = items.length;
    document.body.classList.toggle('has-consult', n > 0);
    bar.classList.toggle('visible', n > 0);
    bar.querySelector('.consult-count').textContent = n;
    bar.querySelector('.consult-toggle-txt').textContent = n === 1 ? 'producto en tu consulta' : 'productos en tu consulta';
    bar.querySelector('.consult-send').href = n ? waHref() : '#';
    bar.querySelector('.consult-list').innerHTML = items.map(x => `
      <li><a href="/producto/${Number(x.id)}">${escH(x.name)}</a>
        <button type="button" data-remove="${Number(x.id)}" aria-label="Quitar ${escH(x.name)}">✕</button></li>`).join('');
    if (!n) setOpen(false);
    if (bump) {
      bar.classList.remove('bump'); void bar.offsetWidth; bar.classList.add('bump');
    }
  }

  // Otra pestaña modificó la lista
  window.addEventListener('storage', (ev) => { if (ev.key === KEY) { items = load(); render(false); } });

  // El WhatsApp flotante se corre cuando taparía la guía, o cuando ya hay en pantalla un botón que hace lo mismo
  function despejar() {
    const f = document.querySelector('.wa-float'), q = document.querySelectorAll('.usar, .hero-btns .btn-primary, #ficha .btn-wa'), ve = new Set();
    if (!f || !q.length || !window.IntersectionObserver) return;
    const o = new IntersectionObserver((es) => { es.forEach((e) => ve[e.isIntersecting ? 'add' : 'delete'](e.target)); f.classList.toggle('corrido', ve.size > 0); }, { rootMargin: '-70px 0px -40px' });
    q.forEach((x) => o.observe(x));
  }

  function init() { build(); render(false); despejar(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();

  window.EBConsulta = { add, remove, toggle, has, clear, sync: syncButtons, label: buttonLabel };
})();
