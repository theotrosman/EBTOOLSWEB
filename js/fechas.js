/* EBTOOLS — fechas del panel: días enteros (de medianoche a medianoche, con la hora de esta computadora), cómo se escriben y el calendario
   para elegir un día o varios. En todo el archivo `hasta` es la medianoche siguiente al último día: el período la toca pero no la incluye. */
const Fechas = (() => {
  const dia = t => { const d = new Date(t); return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); };
  const sumar = (t, n) => { const d = new Date(t); return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n).getTime(); };
  const mes = (t, n = 0) => { const d = new Date(t); return new Date(d.getFullYear(), d.getMonth() + n, 1).getTime(); };
  const cuantos = (a, b) => Math.round((b - a) / 86400000);
  const escribir = (t, como) => new Date(t).toLocaleDateString('es-AR', como);
  const mayuscula = s => s.charAt(0).toUpperCase() + s.slice(1);

  const conMes = t => { const d = new Date(t), a = d.getFullYear(); return `${d.getDate()} de ${escribir(t, { month: 'long' })}${a === new Date().getFullYear() ? '' : ` de ${a}`}`; };
  const conDia = t => `${escribir(t, { weekday: 'long' })} ${conMes(t)}`;
  /** "Domingo 27 de diciembre" o "Del 21 al 27 de diciembre". */
  function nombre(desde, hasta) {
    const fin = sumar(hasta, -1);
    if (fin <= desde) return mayuscula(conDia(desde));
    return `Del ${mes(desde) === mes(fin) ? new Date(desde).getDate() : conMes(desde)} al ${conMes(fin)}`;
  }

  // ---------- calendario ----------
  const flecha = d => `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
  const ATAJOS = { ayer: 'Ayer', semana: 'Semana pasada', mes: 'Este mes', mesant: 'Mes pasado' };
  function atajo(k) {
    const hoy = dia(Date.now()), lunes = sumar(hoy, -((new Date(hoy).getDay() + 6) % 7));
    return { ayer: [sumar(hoy, -1), hoy], semana: [sumar(lunes, -7), lunes], mes: [mes(hoy), sumar(hoy, 1)], mesant: [mes(hoy, -1), mes(hoy)] }[k];
  }

  /** Abre el calendario al lado de `boton`. Devuelve { desde, hasta }, o null si se cierra sin elegir. `min` es el primer día con datos.
      Abre para elegir un día; con `varios`, para elegir desde cuál hasta cuál. */
  function elegir({ desde, hasta, min, varios = false, boton }) {
    return new Promise(listo => {
      const hoy = dia(Date.now()), primero = min ? dia(min) : null, c = document.createElement('dialog');
      let a = desde || null, b = hasta ? sumar(hasta, -1) : null, abierto = null, ver = mes(b || hoy), salida = null, foco = b || hoy;
      c.className = 'cal';
      c.setAttribute('aria-label', 'Elegir fecha');
      const sirve = t => t <= hoy && (!primero || t >= primero);

      function pintar(enfocar) {
        const blancos = (new Date(ver).getDay() + 6) % 7, total = cuantos(ver, mes(ver, 1));
        const dias = Array.from({ length: total }, (_, i) => sumar(ver, i));
        if (!dias.includes(foco) || !sirve(foco)) foco = dias.filter(sirve).pop() || dias[0];
        const hay = varios || a === b, desde_ = abierto || (hay ? a : null), hasta_ = abierto || (hay ? b : null);
        c.innerHTML = `<div class="cal-modo" role="group" aria-label="Qué elegir"><button type="button" data-modo="uno" aria-pressed="${!varios}">Un día</button><button type="button" data-modo="varios" aria-pressed="${varios}">Varios días</button></div>
          <div class="cal-mes"><button type="button" data-mes="-1" aria-label="Mes anterior"${primero && ver <= primero ? ' disabled' : ''}>${flecha('M15 18l-6-6 6-6')}</button>
            <strong aria-live="polite">${mayuscula(escribir(ver, { month: 'long' }))} ${new Date(ver).getFullYear()}</strong>
            <button type="button" data-mes="1" aria-label="Mes siguiente"${mes(ver, 1) > hoy ? ' disabled' : ''}>${flecha('M9 18l6-6-6-6')}</button></div>
          <div class="cal-dias"><span>lu</span><span>ma</span><span>mi</span><span>ju</span><span>vi</span><span>sá</span><span>do</span>${dias.map((t, i) => {
            const punta = t === desde_ || t === hasta_, medio = desde_ && t > desde_ && t < hasta_;
            return `<button type="button" data-dia="${t}"${i ? '' : ` style="grid-column:${blancos + 1}"`} class="${punta ? 'punta' : medio ? 'medio' : ''}${t === hoy ? ' hoy' : ''}" aria-label="${conDia(t)}${t === hoy ? ', hoy' : ''}" aria-pressed="${!!(punta || medio)}" tabindex="${t === foco ? 0 : -1}"${sirve(t) ? '' : ' disabled'}>${i + 1}</button>`;
          }).join('')}</div>
          <p class="cal-ayuda">${!varios ? 'Tocá el día que querés ver.' : abierto ? 'Ahora tocá el último día.' : 'Tocá el primer día.'}</p>
          <div class="cal-atajos">${Object.keys(ATAJOS).map(k => `<button type="button" data-atajo="${k}">${ATAJOS[k]}</button>`).join('')}</div>
          <button type="button" class="btn-ghost cal-cerrar" data-cerrar>Cerrar</button>`;
        if (enfocar) c.querySelector(enfocar)?.focus();
      }
      const terminar = (x, y) => { salida = { desde: x, hasta: y }; c.close(); };

      c.addEventListener('click', e => {
        const t = e.target.closest('button'), caja = c.getBoundingClientRect();
        if (!t) { if (e.target === c && (e.clientX < caja.left || e.clientX > caja.right || e.clientY < caja.top || e.clientY > caja.bottom)) c.close(); return; }
        if (t.dataset.modo) { varios = t.dataset.modo === 'varios'; abierto = null; pintar(`[data-modo=${t.dataset.modo}]`); }
        else if (t.dataset.mes) { ver = mes(ver, Number(t.dataset.mes)); pintar(`[data-mes="${t.dataset.mes}"]:not(:disabled)`); }
        else if (t.dataset.atajo) {
          const [x, y] = atajo(t.dataset.atajo);
          terminar(primero ? Math.min(Math.max(x, primero), sumar(y, -1)) : x, y);
        } else if (t.dataset.dia) {
          const d = Number(t.dataset.dia);
          foco = d;
          if (!varios) terminar(d, sumar(d, 1));
          else if (abierto) terminar(Math.min(abierto, d), sumar(Math.max(abierto, d), 1));
          else { abierto = d; pintar(`[data-dia="${d}"]`); }
        } else c.close();
      });
      c.addEventListener('keydown', e => {
        const paso = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key];
        if (!paso || !e.target.dataset.dia) return;
        e.preventDefault();
        const t = sumar(Number(e.target.dataset.dia), paso);
        if (!sirve(t)) return;
        foco = t; ver = mes(t); pintar(`[data-dia="${t}"]`);
      });
      c.addEventListener('close', () => { c.remove(); boton?.setAttribute('aria-expanded', 'false'); boton?.focus(); listo(salida); });

      document.body.appendChild(c);
      pintar();
      c.showModal();
      boton?.setAttribute('aria-expanded', 'true');
      if (boton && matchMedia('(min-width:701px)').matches) {  // en la compu sale del botón; en el celular sube desde abajo (css)
        const r = boton.getBoundingClientRect();
        c.style.left = Math.max(12, Math.min(r.right - c.offsetWidth, innerWidth - c.offsetWidth - 12)) + 'px';
        c.style.top = Math.max(12, Math.min(r.bottom + 8, innerHeight - c.offsetHeight - 12)) + 'px';
      }
      c.querySelector(`[data-dia="${foco}"]`)?.focus({ preventScroll: true });
    });
  }

  return { dia, sumar, cuantos, nombre, conDia, conMes, escribir, mayuscula, elegir };
})();
