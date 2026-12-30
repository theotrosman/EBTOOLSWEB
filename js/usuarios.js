/* ===== EBTOOLS — USUARIOS DEL PANEL =====
   Quién entra, qué puede hacer y el historial. Se lee de la base; crear o cambiar una cuenta pasa por /api/prospector,
   que tiene la clave de servidor (api/_lib/usuarios.py). Solo lo ve quien administra, y la base también lo controla. */
const Usuarios = (() => {
  // los mismos permisos que en db/schema.sql y api/_lib/usuarios.py
  const PERMISOS = [
    ['escaneo', 'Escaneo', 'Sumar y restar stock escaneando con el celular', 'Escaneo'],
    ['conteo', 'Conteo de stock', 'Contar lo que hay, sin ver cuánto espera el sistema', 'Conteo'],
    ['ventas', 'Ventas', 'Anotar lo que se vende y ver qué falta despachar', 'Ventas'],
    ['pedidos', 'Pedidos', 'Ver y responder lo que los clientes piden desde el QR', 'Pedidos'],
    ['catalogo', 'Productos y categorías', 'Crear, cambiar y borrar productos, categorías y fotos', 'Productos'],
    ['compra', 'Detalle de compra', 'Armar el PDF para el cliente', 'Compra'],
    ['web', 'Cómo se ve la web', 'Portada, orden y banner', 'Web'],
    ['estadisticas', 'Estadísticas', 'Visitas de la web y de los mails', 'Estadísticas'],
    ['prospeccion', 'Prospección', 'Clientes nuevos. Además pide el PIN de Prospección', 'Prospección'],
  ];
  // los dibujos de cada sección son los mismos del menú
  const DIBUJOS = {
    catalogo: '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><path d="M3.3 7 12 12l8.7-5M12 22V12"/>',
    compra: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h5"/>',
    web: '<path d="M3 3h8v8H3zM13 3h8v8h-8zM3 13h8v8H3zM13 13h8v8h-8z"/>',
    estadisticas: '<path d="M18 20V10M12 20V4M6 20v-6"/>',
    prospeccion: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    escaneo: '<path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3M3 12h18"/>',
    conteo: '<path d="M9 4H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-3M9 2h6v4H9zM8 14l3 3 5-6"/>',
    ventas: '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.6 12.5h11.2L21 7H6"/>',
    pedidos: '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4zM3 6h18M16 10a4 4 0 0 1-8 0"/>',
    admin: '<circle cx="8" cy="15" r="5"/><path d="m11.5 11.5 9-9M17 6l3 3"/>',
    creo: '<path d="M12 5v14M5 12h14"/>', cambio: '<path d="M4 20h4L19 9l-4-4L4 16z"/>', borro: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>', freno: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  };
  const dibujo = k => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${DIBUJOS[k]}</svg>`;
  const ACCION = { 'creó': 'creo', 'cambió': 'cambio', 'borró': 'borro', 'frenó': 'freno' };
  const COSAS = { products: 'el producto', categories: 'la categoría', subcategories: 'la subcategoría', banner: 'el banner', panel_usuarios: 'el usuario', stock: 'cómo se cuenta', pedidos: 'el pedido', ventas: 'la venta', control: 'el control:', panel: 'el panel', conteos_sorpresa: 'un conteo sorpresa para', ml_cuenta: 'la conexión con Mercado Libre, cuenta', ml_publicaciones: 'a qué producto corresponde' };
  const DATOS = { name: 'nombre', label: 'nombre', slug: 'link', cats: 'categorías', subcats: 'subcategorías', img: 'foto', images: 'fotos', videos: 'videos', short: 'descripción corta', descr: 'descripción',
    related_ids: 'relacionados', featured: 'portada', featured_sort: 'portada', badge: 'etiqueta', badge_color: 'etiqueta', badge_enabled: 'etiqueta', availability: 'disponibilidad', active: 'visible en la web',
    icon: 'dibujo', cat: 'categoría', text: 'texto', usuario: 'usuario', nombre: 'nombre', 'es_admin:si': 'administra todo', 'es_admin:no': 'ya no administra', 'activo:si': 'puede entrar de nuevo', 'activo:no': 'desactivado: no puede entrar', pin: 'PIN', frenado: 'Alguien puso mal el PIN 5 veces seguidas' };
  const POR_VEZ = 40;
  let gente = [], quien = '', dia = '', hasta = POR_VEZ;

  /** Seis números al azar que no sean de los primeros que alguien probaría (la API controla lo mismo: pin_ok). */
  function pinNuevo() {
    for (;;) {
      const x = crypto.getRandomValues(new Uint32Array(1))[0];
      if (x >= 4294000000) continue;  // el resto no entra justo en un millón: algunos PIN saldrían más seguido
      const p = String(x % 1e6).padStart(6, '0');
      if (new Set(p).size > 3) return /012|123|234|345|456|567|678|789|987|876|765|654|543|432|321|210/.test(p) ? pinNuevo() : p;
    }
  }

  // ---------- pantalla ----------
  // cada persona tiene su color, según el orden en que se creó: como nadie se borra, no cambia nunca
  const COLORES = 8;
  let color = new Map(), fotos = new Map();
  const pintarColores = l => { color = new Map(l.map((u, i) => [u.id, i % COLORES])); fotos = new Map(l.map(u => [u.id, u.foto])); };
  /** Para otras pantallas que muestran quién hizo algo. */
  async function cargarGente() {
    const { data } = await sb.from('panel_usuarios').select('id,nombre,foto').order('created_at');
    pintarColores(data || []);
    return data || [];
  }
  const iniciales = n => { const p = String(n || '?').trim().split(/\s+/); return (p[0][0] + (p.length > 1 ? p[p.length - 1][0] : '')).toUpperCase(); };
  /** La foto de perfil de cada uno o, si no puso, sus iniciales. */
  const cara = (id, nombre, marca = '') => {
    const f = id === yo.id ? yo.foto : fotos.get(id);
    return `<span class="us-cara${color.has(id) ? ' c' + color.get(id) : ''}" aria-hidden="true">${/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(f || '') ? `<img src="${f}" alt="">` : esc(iniciales(nombre))}${marca}</span>`;
  };
  const puedeQue = u => (u.es_admin ? `<span class="us-que admin">${dibujo('admin')}Administra todo</span>` : PERMISOS.filter(([k]) => u.permisos.includes(k)).map(p => `<span class="us-que">${dibujo(p[0])}${p[3]}</span>`).join('')) || '<span class="us-que nada">Sin permisos</span>';
  function pintar() {
    $('us-lista').innerHTML = gente.length ? '<div class="us-grid">' + gente.map(u => `
      <button type="button" class="us-item${u.activo ? '' : ' apagado'}" data-u="${esc(u.id)}">
        <span class="us-quien">${cara(u.id, u.nombre)}<span><b>${esc(u.nombre)}</b><small>${esc(u.usuario)}</small></span>${u.id === yo.id ? '<span class="tag">Vos</span>' : ''}${u.activo ? '' : '<span class="tag off">Desactivado</span>'}</span>
        <span class="us-ques">${puedeQue(u)}</span>
        <small>${u.visto_at ? 'Última vez: ' + esc(relativeTime(u.visto_at)) : 'Todavía no entró'}</small>
      </button>`).join('') + '</div>' : `<div class="caja us-vacio"><p>Todavía no hay usuarios.</p></div>`;
    $('us-quien').innerHTML = '<option value="">Todos</option>' + gente.map(u => `<option value="${esc(u.id)}"${u.id === quien ? ' selected' : ''}>${esc(u.nombre)}</option>`).join('');
  }
  const permisosDe = v => 'permisos: ' + (v.split('+').filter(Boolean).map(k => PERMISOS.find(p => p[0] === k)?.[1] || k).join(' + ') || 'ninguno');
  const cambios = d => [...new Set(d.split(',').filter(Boolean).map(k => DATOS[k] || (k.startsWith('permisos:') ? permisosDe(k.slice(9)) : k.startsWith('estado:') ? k.slice(7) : k.startsWith('unidad:') ? 'por ' + k.slice(7) : k.startsWith('minimo:') ? (k === 'minimo:no' ? 'sin aviso' : 'avisar con ' + k.slice(7)) : k)))].join(', ');
  function filtrado(columnas, opciones) {
    let q = sb.from('panel_historial').select(columnas, opciones);
    if (quien) q = q.eq('quien', quien);
    if (dia) { const d = new Date(dia + 'T00:00'), m = new Date(d); m.setDate(m.getDate() + 1); q = q.gte('created_at', d.toISOString()).lt('created_at', m.toISOString()); }
    return q.order('id', { ascending: false });
  }
  /** Todos los renglones que muestra el filtro: la base los da de a mil. */
  async function limpiarEstos(b) {
    const filas = []; b.disabled = true;
    for (;;) {
      const { data, error } = await filtrado('id,created_at').range(filas.length, filas.length + 999);
      if (error) { b.disabled = false; return toast('No se pudo cargar. Probá de nuevo.', true); }
      filas.push(...data); if (data.length < 1000) break;
    }
    b.disabled = false;
    Limpiar.abrir({ que: 'historial', filas, nota: quien || dia ? 'Son todos los que muestra el filtro de ahora.' : 'Es el historial entero.', listo: historial });
  }
  async function historial() {
    const { data, error } = await filtrado('*').limit(hasta + 1);
    const l = $('us-historial');
    if (error) { l.innerHTML = '<li class="empty">No se pudo cargar el historial.</li>'; return; }
    l.innerHTML = data.slice(0, hasta).map(h => `<li class="${ACCION[h.accion] || ''}">${cara(h.quien, h.quien_nombre, `<i>${dibujo(ACCION[h.accion] || 'cambio')}</i>`)}<p><b>${esc(h.quien_nombre)}</b> <em>${esc(h.accion)}</em> ${h.accion === 'frenó' ? 'la entrada de' : esc(COSAS[h.cosa] || h.cosa)}${h.nombre && h.cosa !== 'banner' ? ` <b>${esc(h.nombre)}</b>` : ''}${h.detalle ? `<small>${esc(cambios(h.detalle))}</small>` : ''}</p>
      <div><b>N.º ${esc(h.id)}</b><time datetime="${esc(h.created_at)}">${esc(cuando(h.created_at))}</time></div><button type="button" class="icon-btn" data-limpiar="${esc(h.id)}" data-cuando="${esc(h.created_at)}" aria-label="Borrar para siempre el N.º ${esc(h.id)}" title="Borrar para siempre">${dibujo('borro')}</button></li>`).join('') || `<li class="empty">${quien || dia ? 'No hay movimientos con eso.' : 'Todavía no hay movimientos.'}</li>`;
    $('us-mas').hidden = data.length <= hasta; $('us-limpiar').hidden = !data.length; $('us-limpiar').textContent = quien || dia ? 'Borrar estos' : 'Borrar todos';
  }
  const cuando = iso => new Date(iso).toLocaleString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  /** Que no falte ni se haya tocado ningún movimiento. Guarda hasta dónde estaba bien, para comparar la próxima vez desde este dispositivo. */
  async function revisar() {
    const b = $('us-revisar'), r = $('us-revision');
    let visto = null;
    try { visto = JSON.parse(localStorage.getItem('us_revisado')); } catch (_) { /* nunca se revisó acá */ }
    b.disabled = true; r.hidden = true;
    const { data: d, error } = await sb.rpc('historial_revisar', { visto: visto?.total || 0 });
    b.disabled = false; r.hidden = false;
    const mal = t => { r.className = 'us-revision mal'; r.textContent = t; };
    if (error) return mal('No se pudo revisar. Probá de nuevo en un rato.');
    if (!d.ok) return mal(d.que === 'falta' ? `Falta el movimiento N.º ${d.numero}: alguien lo borró desde la base.` : `El movimiento N.º ${d.numero} fue cambiado desde la base: no coincide con lo que se anotó.`);
    if (visto?.total > d.total) return mal(`Faltan movimientos del final: la última vez había ${visto.total} y ahora hay ${d.total}.`);
    if (visto?.total && visto.huella !== d.huella_vista) return mal(`Los movimientos hasta el N.º ${visto.total} no son los mismos que en tu última revisión. Si borraste registros desde otro equipo, es por eso.`);
    localStorage.setItem('us_revisado', JSON.stringify({ total: d.total, huella: d.huella }));
    r.className = 'us-revision'; r.textContent = d.total ? `Está completo: ${d.total} movimiento${d.total === 1 ? '' : 's'}, sin faltantes ni cambios.` : 'Todavía no hay movimientos.';
  }
  async function abrir() {
    const { data, error } = await sb.from('panel_usuarios').select('*').order('created_at');
    if (error) {
      $('us-lista').innerHTML = `<div class="caja us-vacio"><p>${/42P01|PGRST205/.test(error.code) ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : 'No se pudo cargar. Fijate si hay internet y probá de nuevo.'}</p></div>`;
      return;
    }
    pintarColores(data);
    gente = data.sort((a, b) => b.activo - a.activo || b.es_admin - a.es_admin);
    pintar();
    await historial();
  }

  // ---------- crear y cambiar ----------
  function formulario(u) {
    const check = (name, val, si, t, sub, d) => `<label class="check-row${d ? ' con-dibujo' : ''}">${d ? `<span class="us-dibujo">${dibujo(d)}</span>` : ''}<strong>${t}<small>${sub}</small></strong><input type="checkbox" name="${name}" value="${val}" ${si ? 'checked' : ''}></label>`;
    return `<label class="field"><span>Nombre y apellido</span><input type="text" name="nombre" value="${esc(u?.nombre || '')}" maxlength="60" placeholder="Ej: Nicolás Pérez" autocomplete="off"><small class="check-hint">Así firma en el historial todo lo que haga.</small></label>` +
      `<label class="field"><span>Usuario</span><input type="text" name="usuario" value="${esc(u?.usuario || '')}" maxlength="30" autocapitalize="none" autocorrect="off" spellcheck="false" autocomplete="off"><small class="check-hint">Con esto entra. Da igual en mayúsculas o minúsculas.</small></label>
      <div class="field"><label for="us-pin">PIN de 6 números</label><div class="us-pin"><div class="pin-campo"><div class="pin-casas" aria-hidden="true"><span><i></i><i></i></span><span><i></i><i></i></span><span><i></i><i></i></span></div><input type="text" id="us-pin" name="pin" value="${u ? '' : pinNuevo()}" inputmode="numeric" autocomplete="off"></div><button type="button" class="icon-btn" id="us-otro">${u ? 'Sugerir uno' : 'Otro'}</button></div>
        <small class="check-hint">${u ? 'Vacío, sigue el que tiene. Si lo cambiás, se cierran sus sesiones y tiene que volver a entrar.' : 'Usá el sugerido o tocá los casilleros y escribí otro. Una fecha va con dos números cada parte: 05 03 98.'}</small></div>` +
      check('es_admin', '1', u?.es_admin, 'Administrador', 'Puede todo, también manejar usuarios', 'admin') +
      `<fieldset class="us-permisos" id="us-permisos"><legend>Qué puede usar</legend>${PERMISOS.map(([k, t, s]) => check('permisos', k, u?.permisos.includes(k), t, s, k)).join('')}</fieldset>` +
      (u && u.id !== yo.id ? check('activo', '1', u.activo, 'Puede entrar', 'Apagalo si ya no trabaja con vos. Deja de poder usar el panel en el momento', 'freno') : '');
  }
  function preparar(u) {
    const f = $('modal-form'), ver = () => { $('us-permisos').hidden = f.elements.es_admin.checked; };
    f.elements.es_admin.addEventListener('change', ver); ver();
    if (u?.id === yo.id) f.elements.es_admin.closest('label').hidden = true;  // nadie se saca solo el permiso
    $('us-otro').addEventListener('click', () => { f.elements.pin.value = pinNuevo(); pintarCasas(f.elements.pin); });
    f.elements.pin.addEventListener('input', () => { soloNumeros(f.elements.pin); pintarCasas(f.elements.pin); });
    pintarCasas(f.elements.pin);
    let propio = !!u;  // hasta que lo escriba a mano, el usuario sale del primer nombre
    f.elements.usuario.addEventListener('input', () => { propio = true; });
    f.elements.nombre.addEventListener('input', () => { if (!propio) f.elements.usuario.value = usuarioPlano(f.elements.nombre.value.trim().split(/\s+/)[0]).replace(/[^a-z0-9]/g, ''); });
  }
  async function pedir(datos) {
    const { data } = await sb.auth.getSession();
    const r = await fetch('/api/prospector?a=usuario_guardar', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Panel': data.session?.access_token || '' }, body: JSON.stringify(datos) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || 'No se pudo guardar. Probá de nuevo.');
    return j;
  }
  async function guardar(u) {
    const f = $('modal-form'), b = $('modal-save'), pin = f.elements.pin.value;
    const datos = { id: u?.id, nombre: formVal('nombre'), usuario: formVal('usuario'), pin, es_admin: f.elements.es_admin.checked, permisos: checkedVals('permisos'), activo: f.elements.activo ? f.elements.activo.checked : true };
    $('modal-msg').textContent = ''; b.disabled = true;
    try {
      const r = await pedir(datos);
      // cambiar el PIN cierra las sesiones de esa persona: si soy yo, entro de nuevo sin que se note
      if (pin && r.id === yo.id) await conPin(r.usuario, pin);
      closeModal();
      if (pin && r.id !== yo.id) entregar(r, pin); else toast('Listo, guardado');
      await abrir();
    } catch (e) { $('modal-msg').textContent = e instanceof TypeError ? 'No hay internet. Probá de nuevo.' : e.message; }
    b.disabled = false;
  }
  /** El PIN se ve una sola vez: después no lo puede leer nadie, solo cambiarlo. */
  function entregar(u, pin) {
    const dato = (t, v) => `<label class="field"><span>${t}</span><input type="text" readonly value="${esc(v)}"></label>`;
    openModal(`Pasale estos datos a ${u.nombre}`, dato('Usuario', u.usuario) + dato('PIN', pin) +
      '<p class="check-hint">Pasáselo ahora: después no se puede volver a ver, solo cambiar. Entra una vez en su celular y la sesión queda abierta.</p><button type="button" class="btn-ghost" id="us-copiar">Copiar todo</button>', null);
    $('us-copiar').addEventListener('click', async () => {
      const t = `Panel de EBTOOLS\n${location.origin}/panel\nUsuario: ${u.usuario}\nPIN: ${pin} (6 números: ${pin.match(/../g).join(' ')})`;
      try { await navigator.clipboard.writeText(t); toast('Copiado'); } catch (_) { toast('No se pudo copiar. Seleccionalo a mano.', true); }
    });
  }
  function editar(u) { openModal(u ? u.nombre : 'Nuevo usuario', formulario(u), () => guardar(u)); preparar(u); }

  // ---------- mi foto ----------
  function miCara() {
    $('mi-cara').hidden = !yo.usuario;  // la llave de repuesto no es una persona
    $('mi-cara').innerHTML = `${cara(yo.id, yo.nombre)}<span>${esc(yo.nombre)}<small>${yo.foto ? 'Cambiar foto' : 'Poner foto'}</small></span>`;
    $('mi-cara').setAttribute('aria-label', `${yo.nombre}: tu foto de perfil`);
  }
  function abrirFoto(error = '') {
    const d = $('cara-hoja');
    d.innerHTML = `<div class="st-cab"><h3 id="cara-t">Tu foto de perfil</h3><button type="button" class="modal-x" data-c="cerrar" aria-label="Cerrar">×</button></div>${cara(yo.id, yo.nombre)}<p class="st-error" role="alert">${esc(error)}</p>
      <input type="file" id="cara-foto" accept="image/*" hidden><button type="button" class="btn-primary" data-c="elegir">${yo.foto ? 'Elegir otra foto' : 'Elegir foto'}</button>${yo.foto ? '<button type="button" class="btn-ghost" data-c="sacar">Sacar la foto</button>' : ''}`;
    if (!d.open) d.showModal();
  }
  /** Cuadrada y chica. Si es vertical, se corta más de abajo que de arriba, que es donde suele estar la cara. */
  async function achicar(file) {
    const b = await createImageBitmap(file, { imageOrientation: 'from-image' }), l = Math.min(b.width, b.height), c = Object.assign(document.createElement('canvas'), { width: 192, height: 192 }), x = c.getContext('2d');
    x.fillStyle = '#fff'; x.fillRect(0, 0, 192, 192);
    x.drawImage(b, (b.width - l) / 2, (b.height - l) * .2, l, l, 0, 0, 192, 192);
    return c.toDataURL('image/jpeg', .84);
  }
  async function guardarFoto(file) {
    let dato = '';
    $('cara-hoja').inert = true;
    try { if (file) dato = await achicar(file); } catch (_) { $('cara-hoja').inert = false; return abrirFoto('No se pudo leer esa foto. Probá con otra.'); }
    const { error } = await sb.rpc('mi_foto', { dato });
    $('cara-hoja').inert = false;
    if (error) return abrirFoto(error.code ? 'No se pudo guardar. Probá de nuevo.' : 'No hay internet. Probá de nuevo.');
    yo.foto = dato || null; miCara(); $('cara-hoja').close();
    if ($('tab-usuarios').classList.contains('active')) { pintar(); historial(); }
    toast(dato ? 'Listo, ya está tu foto' : 'Listo, sin foto');
  }

  document.addEventListener('DOMContentLoaded', () => {
    $('mi-cara').addEventListener('click', () => abrirFoto());
    $('cara-hoja').addEventListener('change', e => { if (e.target.files?.[0]) guardarFoto(e.target.files[0]); });
    $('cara-hoja').addEventListener('click', e => { const c = e.target.closest('[data-c]')?.dataset.c; if (c === 'cerrar') $('cara-hoja').close(); else if (c === 'elegir') $('cara-foto').click(); else if (c === 'sacar') guardarFoto(null); });
    $('us-nuevo').addEventListener('click', () => editar());
    $('us-lista').addEventListener('click', e => { const b = e.target.closest('[data-u]'); if (b) editar(gente.find(u => u.id === b.dataset.u)); });
    $('us-quien').addEventListener('change', e => { quien = e.target.value; hasta = POR_VEZ; historial(); });
    $('us-dia').addEventListener('change', e => { dia = e.target.value; hasta = POR_VEZ; historial(); });
    $('us-revisar').addEventListener('click', revisar);
    $('us-limpiar').addEventListener('click', e => limpiarEstos(e.currentTarget));
    $('us-historial').addEventListener('click', e => { const b = e.target.closest('[data-limpiar]'); if (b) Limpiar.abrir({ que: 'historial', filas: [{ id: Number(b.dataset.limpiar), created_at: b.dataset.cuando }], listo: historial }); });
    $('us-mas').addEventListener('click', () => { hasta += POR_VEZ; historial(); });
  });
  return { abrir, pinNuevo, cambios, cara, cargarGente, miCara };
})();
