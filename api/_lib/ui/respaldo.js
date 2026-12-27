/* Respaldo de datos y pausa del panel. No está en los archivos públicos: la manda el servidor a quien administra (a=respaldo_ui, en router.py).
   Primero se pausa y después se baja: si alguien se metió, no sigue adentro mientras tanto. La pausa está en la base (en_pausa, en db/schema.sql) y no borra nada.
   El archivo lleva adentro la clave para reanudar. */
window.Respaldo = (() => {
  const $ = id => document.getElementById(id), miles = n => Number(n).toLocaleString('es-AR');
  const NOMBRES = { products: 'Productos', categories: 'Categorías', subcategories: 'Subcategorías', banner: 'Banner', stock: 'Stock', stock_movimientos: 'Movimientos de stock', ventas: 'Ventas', venta_items: 'Productos de cada venta', pedidos: 'Pedidos de clientes', ml_publicaciones: 'Publicaciones de Mercado Libre', ml_lineas: 'Vendido en Mercado Libre',
    resumenes: 'Resúmenes', conteos_sorpresa: 'Conteos sorpresa', conteo_items: 'Productos de cada conteo', control: 'Ajustes de control', panel_usuarios: 'Usuarios', admins: 'Llaves de repuesto', panel_historial: 'Cambios en el panel', pr_leads: 'Prospección: empresas', pr_emails: 'Prospección: mails', pr_searches: 'Prospección: búsquedas', pr_tasks: 'Prospección: tareas', pr_reports: 'Prospección: informes', pr_settings: 'Prospección: ajustes', pr_log: 'Prospección: registro', analytics_events: 'Visitas a la web' };
  let copia = null;  // { nombre, url, peso, filas }

  // ---------- la copia ----------
  /** Un archivo solo, que se abre en cualquier navegador sin internet: adentro van los datos, y un dibujante que los muestra en tablas. */
  function documento(d) {
    const dibujar = () => {
      const d = JSON.parse(document.getElementById('ebtools-copia').textContent), nombre = Object.fromEntries((d.datos.products || []).map(p => [p.id, p.name])), hacer = (t, x) => Object.assign(document.createElement(t), x);
      const valor = (k, v) => v === null || v === undefined ? '' : k === 'product_id' && nombre[v] ? nombre[v] : typeof v === 'object' ? JSON.stringify(v) : v === true ? 'sí' : v === false ? 'no' : /^\d{4}-\d\d-\d\dT/.test(v) ? new Date(v).toLocaleString('es-AR') : String(v);
      for (const [t, filas] of Object.entries(d.datos)) {
        const caja = hacer('details', {}), s = hacer('summary', { textContent: d.nombres[t] || t }); s.append(hacer('b', { textContent: filas.length.toLocaleString('es-AR') })); caja.append(s);
        caja.addEventListener('toggle', () => {
          if (!caja.open || caja.children.length > 1) return;
          if (!filas.length) return caja.append(hacer('p', { textContent: 'No hay nada.' }));
          const cols = Object.keys(filas[0]), tabla = hacer('table', {}), cab = tabla.createTHead().insertRow(), cuerpo = tabla.createTBody();
          cols.forEach(c => cab.append(hacer('th', { textContent: c.replace(/_/g, ' ') })));
          filas.forEach(f => { const r = cuerpo.insertRow(); cols.forEach(c => { r.insertCell().textContent = valor(c, f[c]); }); });
          const marco = hacer('div', {}); marco.append(tabla); caja.append(marco);
        });
        document.querySelector('main').append(caja);
      }
    };
    return `<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>EBTOOLS copia del panel</title>
<style>body{margin:0;padding:32px 20px 60px;font:16px/1.5 system-ui,sans-serif;color:#16181c;background:#f5f5f5}header,main{max-width:1100px;margin:auto}h1{margin:0 0 6px;font-size:1.7rem;letter-spacing:-.02em}header p{margin:0 0 8px;max-width:64ch}header strong{color:#b5301f}main{margin-top:26px}details{margin-bottom:8px;border-radius:12px;background:#fff;box-shadow:0 0 0 1px rgba(0,0,0,.1)}summary{display:flex;justify-content:space-between;padding:14px 18px;font-weight:700;cursor:pointer}summary b{font-variant-numeric:tabular-nums;color:#5a5a5a}details p{padding:0 18px 14px;margin:0}details div{max-height:70vh;overflow:auto;border-top:1px solid #e8e8e8}table{border-collapse:collapse;font-size:.86rem}th,td{padding:8px 12px;border-bottom:1px solid #eee;text-align:left;vertical-align:top;max-width:360px;overflow-wrap:anywhere}th{position:sticky;top:0;background:#fff;white-space:nowrap}</style></head>
<body><header><h1>Copia del panel de EBTOOLS</h1><p>Hecha por ${esc(d.quien)} el ${esc(new Date(d.cuando).toLocaleString('es-AR', { dateStyle: 'long', timeStyle: 'short' }))}. Tocá cada parte para ver los datos.</p>
<p><strong>Este archivo es la llave para volver a prender el panel, y tiene datos de tus clientes.</strong> No lo borres, no lo cambies y no se lo pases a nadie.</p><p>Para prenderlo: entrá a ebtools.com.ar/panel con tu usuario y elegí este archivo.</p></header><main></main>
<script type="application/json" id="ebtools-copia">${JSON.stringify(d).replace(/</g, '\\u003c')}<\/script>
<script>(${dibujar})()<\/script></body></html>`;
  }
  /** Pone el panel en pausa y da la clave. Lo hace el servidor, después de controlar el PIN. */
  async function empezar(pin) {
    const { data } = await sb.auth.getSession();
    const r = await fetch('/api/prospector?a=respaldo_nuevo', { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-panel': data.session.access_token }, body: JSON.stringify({ pin }) }), j = await r.json();
    if (!r.ok) throw { aviso: j.error || 'No se pudo. Probá de nuevo en un minuto.' };
    return j;
  }
  async function pedir(args, intento = 0) {
    const { data, error } = await sb.rpc('respaldo_datos', args);
    if (!error) return data;
    if (intento < 4) { await new Promise(ok => setTimeout(ok, 900 * (intento + 1))); return pedir(args, intento + 1); }  // un corte no arruina el archivo
    throw error;
  }
  /** Arma el archivo con el panel ya en pausa, y controla tabla por tabla que no falte ningún renglón. */
  async function juntar({ tablas, ...d }, avance) {
    d.nombres = NOMBRES; d.datos = {}; let filas = 0;
    for (const [k, { tabla, filas: hay }] of tablas.entries()) {
      avance(k / tablas.length, NOMBRES[tabla] || tabla);
      const l = d.datos[tabla] = [];
      for (;;) { const mas = await pedir({ clave: d.clave, tabla, salto: l.length }); for (const f of mas) l.push(f); if (mas.length < 2000) break; }
      if (l.length < hay) throw { aviso: `Faltan datos de ${NOMBRES[tabla] || tabla}.` };
      filas += l.length;
    }
    const b = new Blob([documento(d)], { type: 'text/html' }), f = new Date(d.cuando), dos = n => String(n).padStart(2, '0');
    return { filas, peso: b.size, url: URL.createObjectURL(b), nombre: `EBTOOLS copia del panel ${f.getFullYear()}-${dos(f.getMonth() + 1)}-${dos(f.getDate())} ${dos(f.getHours())}.${dos(f.getMinutes())}.html` };
  }
  function bajar() { const a = Object.assign(document.createElement('a'), { href: copia.url, download: copia.nombre }); document.body.append(a); a.click(); a.remove(); }
  const pedirPin = boton => `<label class="field"><span>Tu PIN</span><input id="rp-pin" type="password" inputmode="numeric" maxlength="6" autocomplete="off"></label><p class="st-error" id="rp-error" role="alert"></p><button type="button" class="rp-rojo" data-rp="apagar" disabled>${boton}</button>`;
  function conPin(d) {
    d.addEventListener('input', e => { if (e.target.id === 'rp-pin') { e.target.value = e.target.value.replace(/\D/g, ''); d.querySelector('[data-rp=apagar]').disabled = e.target.value.length !== 6; } });
    d.addEventListener('keydown', e => { const b = d.querySelector('[data-rp=apagar]'); if (e.key === 'Enter' && e.target.id === 'rp-pin' && !b.disabled) apagar(b); });
  }

  // ---------- con el panel andando ----------
  async function apagar(b) {
    const pin = $('rp-pin'); b.disabled = pin.disabled = true; $('rp-error').textContent = '';
    let d;
    try { d = await empezar(pin.value); } catch (e) {
      $('rp-error').textContent = e.aviso || 'No hay internet. El panel sigue prendido.'; b.disabled = pin.disabled = false;
      if (e.aviso) { pin.value = ''; b.disabled = true; pin.focus(); }
      return;
    }
    // ya está apagado para todos: lo que sigue es solo bajar el archivo
    yo = null; tarjeta({ quien: d.quien, desde: d.cuando }); exportar(d);
  }
  /** Una sección más, al final de Control. */
  function seccion(q) {
    const t = Object.assign(document.createElement('button'), { className: 'tab', id: 'rp-tab' }); t.dataset.tab = 'respaldo';
    t.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v9M18.4 6.6a9 9 0 1 1-12.8 0"/></svg>Respaldo';
    pestana('sorpresa').after(t);
    const s = Object.assign(document.createElement('section'), { id: 'tab-respaldo', className: 'tab-panel' });
    s.innerHTML = `<div class="panel-head"><div><h2>Respaldo</h2><p>Para una emergencia, por ejemplo si alguien se metió: corta todo en el acto y te baja los datos.</p></div></div>
      <div class="rp-tablero"><button type="button" class="rp-boton" id="rp-boton"><span>Apagar todo</span></button><ul>
        <li><b>Se corta en el acto, para todos.</b> Se cierran todas las sesiones, también la de quien ya esté adentro. Prospección también.</li>
        <li><b>Después se baja un archivo con todos los datos.</b> Lo podés abrir para leerlos, y es la llave para volver a prenderlo.</li>
        <li><b>No se borra nada.</b> La web y los pedidos de tus clientes siguen andando.</li>
        <li><b>Para prenderlo,</b> entrás con tu usuario y elegís ese archivo. Podés prenderlo primero solo para vos, y cambiar los PIN antes de que entre el resto.</li></ul></div>
      <dialog class="st-hoja" id="rp-hoja" aria-label="Apagar el panel"></dialog>`;
    $('tab-sorpresa').after(s);
    const d = $('rp-hoja');
    $('rp-boton').addEventListener('click', () => {
      d.innerHTML = `<div class="rp-cab"><h3>¿Apagar el panel para todos?</h3><button type="button" class="modal-x" data-rp="cerrar" aria-label="Cerrar">×</button></div><p>Se apaga apenas pongas tu PIN. Enseguida se baja el archivo: no cierres la página hasta que termine.</p>${pedirPin('Apagar todo ahora')}`;
      d.showModal(); $('rp-pin').focus();
    });
    conPin(d);
    d.addEventListener('click', e => { const b = e.target.closest('[data-rp]'); if (b) ({ cerrar: () => d.close(), apagar })[b.dataset.rp](b); });
    if (q.solo) avisoSolo();
    if (location.hash === '#respaldo') t.click();
  }
  /** Reanudado solo para quien administra: queda arriba de todo hasta que lo abra. */
  function avisoSolo() {
    const f = Object.assign(document.createElement('div'), { className: 'franja mal', id: 'rp-solo' });
    f.innerHTML = '<p>El panel está prendido solo para vos. Cambiá los PIN y desactivá a quien haga falta en Usuarios.</p><button type="button" class="btn-ghost">Abrir para todos</button>';
    document.querySelector('.admin-main').prepend(f);
    f.querySelector('button').addEventListener('click', async e => {
      if (!confirm('¿Abrir el panel para todos los que están activos en Usuarios?')) return;
      e.target.disabled = true; const { error } = await sb.rpc('respaldo_abrir');
      if (error) { e.target.disabled = false; return toast(error.code ? error.message : 'No hay internet. Probá de nuevo.', true); }
      f.remove(); toast('Listo: ya pueden entrar todos');
    });
  }

  // ---------- en pausa ----------
  /** En lugar de la entrada: el archivo que se está bajando, y con cuál se reanuda. */
  function tarjeta(q) {
    document.querySelectorAll('dialog[open]').forEach(d => d.close());
    $('admin-view').style.display = 'none'; $('barra')?.remove(); $('login-view').style.display = '';
    const div = Object.assign(document.createElement('div'), { className: 'login-card', id: 'rp-tarjeta' });
    div.innerHTML = `<img src="assets/logo-ebtools.svg" alt="EBTOOLS" class="login-logo"><h1 class="login-title">El panel está apagado</h1><p class="login-sub">Lo apagó ${esc(q.quien)} el ${esc(new Date(q.desde).toLocaleString('es-AR', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }))}. Nadie puede entrar.</p>
      <div id="rp-bajada"></div><div id="rp-volver"><label class="rp-archivo"><input type="file" id="rp-copia" accept=".html,text/html"><b>Prenderlo con el archivo</b><span>Elegí «EBTOOLS copia del panel», el último que bajaste</span></label></div><p class="login-error" id="rp-mal" role="alert"></p>
      <button type="button" class="enlace" id="rp-otra">No tengo el archivo</button><button type="button" class="btn-ghost" id="rp-salir">Salir</button>`;
    $('login-form').replaceWith(div); conPin(div);
    $('rp-copia').addEventListener('change', e => { const f = e.target.files[0]; e.target.value = ''; if (f) elegido(f); });
    $('rp-salir').addEventListener('click', salir);
    $('rp-otra').addEventListener('click', () => { $('rp-otra').hidden = true; $('rp-bajada').innerHTML = `<p class="rp-nota">Con tu PIN se baja de nuevo. El anterior deja de servir.</p>${pedirPin('Bajar el archivo')}`; $('rp-pin').focus(); });
    div.addEventListener('click', e => { const b = e.target.closest('[data-rp]'); if (b) ({ apagar: deNuevo, bajar, prender: () => prender(b) })[b.dataset.rp](b); });
  }
  const salir = async () => { await sb.auth.signOut({ scope: 'local' }); location.reload(); };
  async function deNuevo(b) {
    const pin = $('rp-pin'); b.disabled = pin.disabled = true;
    try { exportar(await empezar(pin.value)); } catch (e) { $('rp-error').textContent = e.aviso || 'No hay internet. Probá de nuevo.'; b.disabled = pin.disabled = false; pin.value = ''; }
  }
  async function exportar(d) {
    const c = $('rp-bajada'); $('rp-volver').hidden = $('rp-otra').hidden = $('rp-salir').hidden = true;
    c.innerHTML = '<div class="rp-avance"><b>Bajando todos los datos</b><div class="so-barra"><i></i></div><small></small></div>';
    try {
      copia = await juntar(d, (x, que) => { c.querySelector('i').style.width = x * 100 + '%'; c.querySelector('small').textContent = `${que}. No cierres la página.`; });
      const mb = copia.peso / 1048576; bajar();
      c.innerHTML = `<div class="rp-papel"><b>${esc(copia.nombre)}</b><small>Completo: ${miles(copia.filas)} datos, ${mb < 1 ? miles(Math.ceil(copia.peso / 1024)) + ' KB' : miles(Math.round(mb * 10) / 10) + ' MB'}</small></div><p class="rp-nota">Está en Descargas. Guardalo bien: es la llave para prenderlo y tiene datos de tus clientes.</p><button type="button" class="btn-ghost" data-rp="bajar">Bajarlo de nuevo</button>`;
    } catch (e) {
      c.innerHTML = `<p class="rp-nota"><b>El panel está apagado, pero el archivo no se terminó de bajar.</b> ${esc(e.aviso || (e.code ? e.message + '.' : 'Se cortó internet.'))} Los datos están a salvo. Probá de nuevo con «No tengo el archivo».</p>`;
      $('rp-otra').hidden = false;
    }
    $('rp-volver').hidden = $('rp-salir').hidden = false;
  }
  let clave = '';
  async function elegido(file) {
    $('rp-mal').textContent = ''; clave = '';
    try { clave = JSON.parse(/<script type="application\/json" id="ebtools-copia">([\s\S]*?)<\/script>/.exec(await file.text())[1]).clave; } catch (_) { /* no es un respaldo */ }
    if (!clave) { $('rp-mal').textContent = 'Ese archivo no es una copia del panel.'; return; }
    $('rp-bajada').innerHTML = ''; $('rp-otra').hidden = true;
    $('rp-volver').innerHTML = '<button type="button" class="rp-archivo" data-rp="prender" data-todos=""><b>Prenderlo solo para mí</b><span>Para cambiar los PIN o desactivar a alguien antes de que entre el resto</span></button><button type="button" class="btn-ghost" data-rp="prender" data-todos="1">Prenderlo para todos</button>';
  }
  async function prender(b) {
    b.disabled = true;
    const { error } = await sb.rpc('respaldo_reanudar', { clave, para_todos: !!b.dataset.todos });
    if (error) { b.disabled = false; $('rp-mal').textContent = error.code ? error.message + '.' : 'No hay internet. Probá de nuevo.'; return; }
    salir();  // las sesiones de antes ya no valen: hay que entrar de nuevo
  }
  return { abrir: q => q.pausa ? tarjeta(q) : seccion(q) };
})();
