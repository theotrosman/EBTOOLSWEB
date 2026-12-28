/* ===== EBTOOLS — BORRAR PARA SIEMPRE =====
   Solo para quien administra: saca de la base las pruebas y los registros que no quiera (`limpiar`, en db/schema.sql). No queda copia.
   Cuando son varios, hay que escribir cuántos: así no se borra todo con un toque de más. */
const Limpiar = (() => {
  const COSAS = { movimientos: ['el movimiento', 'movimientos'], ventas: ['la venta', 'ventas'], pedidos: ['el pedido', 'pedidos'], historial: ['el renglón', 'renglones del historial'] };
  let h = null;
  /** `filas`: [{ id, created_at }]. `nota`: qué más pasa al borrarlas. `guardar`: la otra opción, si se puede sacar sin perderlo. `listo`: qué refrescar. */
  function abrir({ que, filas, nota = '', guardar, listo }) {
    if (!filas.length) return toast('No hay nada para borrar', true);
    h = { que, filas, listo, guardar }; const n = filas.length, d = $('li-hoja');
    d.innerHTML = `<div class="ve-tit"><h3 id="li-t">${n === 1 ? `¿Borrar ${COSAS[que][0]} <span style="white-space:nowrap">N.º ${esc(filas[0].id)}?</span>` : `¿Borrar ${esc(n.toLocaleString('es-AR'))} ${COSAS[que][1]}?`}</h3><button type="button" class="modal-x" data-l="cerrar" aria-label="Cerrar">×</button></div>
      ${nota ? `<p class="check-hint">${esc(nota)}</p>` : ''}
      ${guardar ? '<button type="button" class="btn-ghost li-op" data-l="guardar"><b>Sacarlo de la cuenta</b><small>Queda en Ver borrados y lo podés restablecer.</small></button>' : ''}
      ${n > 1 ? `<label class="field"><span>Escribí ${n} para confirmar</span><input id="li-n" inputmode="numeric" maxlength="6" autocomplete="off"></label>` : ''}
      <button type="button" class="li-op li-rojo" data-l="borrar"${n > 1 ? ' disabled' : ''}><b>Borrar para siempre</b><small>Para pruebas. No queda copia ni se puede recuperar.</small></button>
      <p class="st-error" id="li-error" role="alert"></p>`;
    if (!d.open) d.showModal();
    (n > 1 ? $('li-n') : d.querySelector('.modal-x')).focus();
  }
  async function borrar(b) {
    const { que, filas, listo } = h, ultima = filas.reduce((a, x) => x.id > a.id ? x : a);
    b.disabled = true; $('li-error').textContent = '';
    // con la fecha de la última: si ese número ya es de otra cosa, la base no lo toca
    const { data, error } = await sb.rpc('limpiar', { que, ids: filas.map(x => x.id), visto: ultima.created_at });
    if (error) {
      b.disabled = false;
      $('li-error').textContent = /42883|PGRST202/.test(error.code || '') ? 'Falta actualizar la base: hay que correr db/schema.sql en Supabase.' : error.code ? error.message : 'Se cortó internet y no se sabe si se borró. Cerrá y mirá la lista.';
      if (!error.code) listo();
      return;
    }
    if (data.fotos.length) await sb.storage.from('roturas').remove(data.fotos);
    for (const k of ['st_revisado', 'us_revisado']) localStorage.removeItem(k);  // la próxima revisión arranca de cero
    $('li-hoja').close();
    toast(filas.length === 1 ? 'Borrado para siempre' : `Se borraron ${filas.length.toLocaleString('es-AR')}`);
    listo();
  }
  document.addEventListener('DOMContentLoaded', () => {
    const d = $('li-hoja');
    d.addEventListener('close', () => { h = null; });
    d.addEventListener('input', () => { d.querySelector('[data-l=borrar]').disabled = $('li-n').value.trim() !== String(h.filas.length); });
    d.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'li-n') { e.preventDefault(); d.querySelector('[data-l=borrar]').click(); } });
    d.addEventListener('click', e => {
      if (e.target === d) return d.close();
      const b = e.target.closest('[data-l]'); if (!b || !h) return;
      if (b.dataset.l === 'borrar') return borrar(b);
      const f = b.dataset.l === 'guardar' && h.guardar; d.close(); if (f) f();
    });
  });
  return { abrir, cerrar: () => $('li-hoja').close() };
})();
