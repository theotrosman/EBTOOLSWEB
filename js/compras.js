/* ===== EBTOOLS — DETALLE DE COMPRA =====
   Se eligen productos del catálogo, cantidad y precio, y sale un PDF con el logo para mandarle al cliente.
   El PDF se escribe acá mismo, sin servicios de afuera: armar() dibuja la hoja una sola vez y de ahí salen
   la vista previa (aSvg) y el archivo (aPdf), así lo que se ve es lo que se baja.
   Lo que se carga queda guardado solo en este dispositivo. No es una factura fiscal. */
(() => {
  const BORRADOR = 'ebt_compra', GUARDADAS = 'ebt_compras', TOPE = 30;
  const TIPOS = { compra: 'Detalle de compra', presupuesto: 'Presupuesto' };
  const CIERRE = { compra: 'Gracias por su compra.', presupuesto: 'Quedamos a disposición por cualquier consulta.' };
  const CAMPOS = ['numero', 'fecha', 'moneda', 'iva', 'descuento', 'nombre', 'cuit', 'tel', 'dir', 'pago', 'entrega', 'notas'];
  const el = id => document.getElementById('cp-' + id);

  // ---------- números ----------
  /** "1.250.000,50", "1250000.5" o "$ 1.250.000" -> número. NaN si no se entiende. */
  function num(s) {
    s = String(s ?? '').replace(/[\s$]|US|USD/gi, '');
    if (!/^[\d.,]+$/.test(s) || !/\d/.test(s)) return NaN;
    if (s.includes(',') && s.includes('.')) s = s.lastIndexOf(',') > s.lastIndexOf('.') ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, '');
    else if (s.includes(',')) s = s.replace(',', '.');
    else if (/^\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, '');
    return /^\d*\.?\d*$/.test(s) ? Number(s) : NaN;
  }
  const miles = (n, dec) => { const [a, b] = n.toFixed(dec).split('.'); return a.replace(/\B(?=(\d{3})+$)/g, '.') + (b ? ',' + b : ''); };
  const lindo = n => miles(n, Number.isInteger(n) ? 0 : 2);
  const pct = n => lindo(n).replace(/(,\d)0$/, '$1');
  const cent = n => Math.round((n + Number.EPSILON) * 100);

  /** Todas las cuentas, en centavos para que no aparezcan diferencias de redondeo. */
  function cuentas(d) {
    const filas = d.items.map(i => { const q = num(i.cant), p = num(i.precio); return { q, p, sub: isNaN(q) || isNaN(p) ? NaN : cent(q * p) }; });
    const sub = filas.reduce((t, f) => t + (f.sub || 0), 0), baja = Math.min(num(d.descuento) || 0, 100);
    const desc = Math.round(sub * baja / 100), alic = d.iva === '21' ? 21 : d.iva === '10.5' ? 10.5 : 0, iva = Math.round((sub - desc) * alic / 100);
    const total = sub - desc + iva, dec = [...filas.map(f => f.sub || 0), ...filas.map(f => cent(f.p || 0)), desc, iva].some(c => c % 100) ? 2 : 0;
    const plata = c => (d.moneda === 'USD' ? 'US$ ' : '$ ') + miles(c / 100, dec);
    return { filas, sub, pct: baja, desc, alic, iva, total, plata, unidades: filas.reduce((t, f) => t + (f.q || 0), 0) };
  }

  // ---------- letras: medidas de Helvetica, la que trae todo lector de PDF ----------
  const FINA = [278,278,355,556,556,889,667,191,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,278,278,584,584,584,556,1015,667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611,278,278,278,469,556,333,556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500,334,260,334,584];
  const NEGRITA = [278,333,474,556,556,889,722,238,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,333,333,584,584,584,611,975,722,722,722,722,667,611,778,722,278,556,722,611,833,722,778,667,778,722,667,611,722,667,944,667,667,611,333,278,333,584,556,333,556,611,556,611,556,333,611,611,278,278,556,278,889,611,611,611,611,389,556,333,611,556,778,556,556,500,389,280,389,584];
  const RARAS = { '°': 400, 'º': 365, 'ª': 370, '·': 278, '¿': 611, '¡': 333, '–': 556, '—': 1000, '“': 400, '”': 400, '‘': 240, '’': 240, '•': 350, '…': 1000, '½': 834, '¼': 834, '¾': 834, '²': 333, '³': 333, '´': 333, '×': 584, '±': 584, '®': 737, '©': 737, '™': 1000, 'Ø': 778, 'ø': 611, 'í': 278, 'ì': 278, 'î': 278, 'ï': 278 };
  const CP = { '€': 0x80, '…': 0x85, '‘': 0x91, '’': 0x92, '“': 0x93, '”': 0x94, '•': 0x95, '–': 0x96, '—': 0x97, '™': 0x99 };
  const enPdf = c => { const n = c.charCodeAt(0); return (n >= 32 && n < 127) || (n > 160 && n < 256) || c in CP; };
  /** Deja solo letras que el PDF puede escribir: los emojis y otros alfabetos se van. */
  const limpio = s => [...String(s ?? '').normalize('NFC').replace(/\s+/g, ' ')].map(c => enPdf(c) ? c : [...c.normalize('NFD')].filter(x => x.length === 1 && enPdf(x)).join('')).join('').replace(/ +/g, ' ').trim();
  function ancho(s, t, b) {
    let w = 0; const T = b ? NEGRITA : FINA;
    for (const c of s) w += RARAS[c] ?? T[(c.normalize('NFD').charCodeAt(0)) - 32] ?? 556;
    return w * t / 1000;
  }
  /** Parte un texto en renglones que entren en el ancho; si no entran todos, el último termina en "…". */
  function renglones(s, w, t, b, max = 99) {
    const out = [];
    for (const parrafo of String(s ?? '').split(/\r?\n/)) {
      let r = '';
      for (let p of limpio(parrafo).split(' ')) {
        while (ancho(p, t, b) > w) { // una palabra sola más larga que el renglón
          let k = p.length - 1; while (k > 1 && ancho(p.slice(0, k), t, b) > w) k--;
          if (r) { out.push(r); r = ''; }
          out.push(p.slice(0, k)); p = p.slice(k);
        }
        const x = r ? r + ' ' + p : p;
        if (ancho(x, t, b) > w) { out.push(r); r = p; } else r = x;
      }
      if (r) out.push(r);
    }
    if (out.length > max) { out.length = max; let u = out[max - 1]; while (u && ancho(u + '…', t, b) > w) u = u.slice(0, -1); out[max - 1] = u.trimEnd() + '…'; }
    return out;
  }

  // ---------- la hoja ----------
  const AN = 595.28, AL = 841.89, M = 42, D = AN - M, FONDO = AL - 62;
  const NEGRO = '#16181c', GRIS = '#6b6b6b', LINEA = '#dedcd8', PAPEL = '#f6f4f1', NARANJA = '#ff7414', MEDIO = '#ff9729', AMARILLO = '#ffb900';
  const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const fechaLarga = f => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(f || ''); return m ? `${+m[3]} de ${MESES[m[2] - 1]} de ${m[1]}` : ''; };

  /** Dibuja el documento y devuelve las hojas como listas de trazos (y se mide desde arriba). */
  function armar(d, logo, fotos) {
    const c = cuentas(d), hojas = []; let h, y;
    const caja = (x, yy, w, al, color, r = 0) => h.push({ k: 'caja', x, y: yy, w, h: al, color, r });
    const linea = (x1, x2, yy, color = LINEA, g = .7) => h.push({ k: 'caja', x: x1, y: yy - g / 2, w: x2 - x1, h: g, color, r: 0 });
    const rombo = (cx, cy, r, color) => h.push({ k: 'forma', p: [[cx, cy - r], [cx + r, cy], [cx, cy + r], [cx - r, cy]], color });
    const foto = (img, x, yy, w, al) => { const e = Math.min(w / img.w, al / img.h), a = img.w * e, b = img.h * e; h.push({ k: 'foto', img, x: x + (w - a) / 2, y: yy + (al - b) / 2, w: a, h: b }); };
    /** Escribe un renglón. a: 'd' termina en x, 'c' centrado. cabe: achica la letra si no entra. */
    function txt(s, x, yy, t, { b = 0, color = NEGRO, a = '', cabe = 0, link = '' } = {}) {
      s = limpio(s); if (!s) return 0;
      let w = ancho(s, t, b);
      if (cabe && w > cabe) { t *= cabe / w; w = cabe; }
      x = a === 'd' ? x - w : a === 'c' ? x - w / 2 : x;
      h.push({ k: 'txt', s, x, y: yy, t, b, color, w, link });
      return w;
    }
    const titulo = TIPOS[d.tipo], nro = limpio(d.numero) ? 'N° ' + limpio(d.numero) : '';

    function hoja() {
      h = []; hojas.push(h);
      if (hojas.length === 1) {
        rombo(AN - 24, 6, 62, MEDIO); rombo(AN - 101, -9, 40, AMARILLO); rombo(AN + 2, 84, 34, NARANJA); rombo(AN - 63, 71, 17, AMARILLO);
        if (logo) h.push({ k: 'foto', img: logo, x: M, y: 52, w: 190, h: 190 * logo.h / logo.w });
        txt(titulo, M, 152, 26, { b: 1 });
        txt(nro, D, 138, 12, { b: 1, a: 'd', cabe: 180 });
        txt(fechaLarga(d.fecha), D, 153, 10, { color: GRIS, a: 'd' });
        y = 172;
      } else {
        if (logo) h.push({ k: 'foto', img: logo, x: M, y: 37, w: 112, h: 112 * logo.h / logo.w });
        txt([titulo, nro].filter(Boolean).join(' '), D, 52, 10, { b: 1, a: 'd', cabe: 300 });
        y = 86;
      }
    }

    function cliente() {
      const datos = [['CUIT o DNI', d.cuit], ['Teléfono', d.tel], ['Dirección', d.dir]].filter(x => limpio(x[1]));
      const nombre = renglones(d.nombre || 'Nombre del cliente', D - M - 36, 13, 1, 2), cols = datos.map(([t, v], i) => ({ t, x: M + 18 + [0, 132, 264][i], r: renglones(v, i === datos.length - 1 ? D - 18 - (M + 18 + [0, 132, 264][i]) : 122, 10, 0, 2) }));
      const al = 32 + nombre.length * 16 + (cols.length ? 25 + Math.max(...cols.map(k => k.r.length)) * 13 : 0);
      caja(M, y, D - M, al, PAPEL, 9);
      txt('Cliente', M + 18, y + 20, 8.5, { color: GRIS });
      nombre.forEach((r, i) => txt(r, M + 18, y + 36 + i * 16, 13, { b: 1, color: limpio(d.nombre) ? NEGRO : '#a9a6a1' }));
      const y2 = y + 36 + (nombre.length - 1) * 16 + 21;
      cols.forEach(k => { txt(k.t, k.x, y2, 8.5, { color: GRIS }); k.r.forEach((r, i) => txt(r, k.x, y2 + 14 + i * 13, 10)); });
      y += al + 26;
    }

    const conFoto = d.items.some(i => fotos.get(i.img)), XN = conFoto ? M + 58 : M, XC = 330, XP = 440, WN = XC - 32 - XN;
    function cabecera() {
      const o = { b: 1, color: NEGRO };
      txt('Producto', M, y, 9, o); txt('Cantidad', XC, y, 9, { ...o, a: 'c' }); txt('Precio por unidad', XP, y, 9, { ...o, a: 'd' }); txt('Subtotal', D, y, 9, { ...o, a: 'd' });
      linea(M, D, y + 9, NARANJA, 2); y += 10;
    }

    hoja(); cliente(); cabecera();
    if (!d.items.length) { txt('Los productos que agregues aparecen acá.', M, y + 34, 10, { color: '#a9a6a1' }); y += 58; linea(M, D, y); }
    d.items.forEach((it, i) => {
      const f = c.filas[i], nom = renglones(it.nombre || 'Sin nombre', WN, 10.5, 1, 4), det = renglones(it.detalle, WN, 8.5, 0, 4), img = fotos.get(it.img);
      const texto = nom.length * 13.5 + (det.length ? 2 + det.length * 11 : 0), al = Math.max(conFoto ? 62 : 36, texto + 22);
      if (y + al > FONDO) { hoja(); cabecera(); }
      if (img) foto(img, M, y + (al - 46) / 2, 46, 46);
      else if (conFoto) rombo(M + 23, y + al / 2, 9, '#f3e3cf');
      let yy = y + (al - texto) / 2 + 10;
      nom.forEach(r => { txt(r, XN, yy, 10.5, { b: 1 }); yy += 13.5; });
      yy += .5; det.forEach(r => { txt(r, XN, yy, 8.5, { color: GRIS }); yy += 11; });
      const yn = y + al / 2 + 3.6, sin = { color: '#a9a6a1' };
      txt(isNaN(f.q) ? '-' : lindo(f.q), XC, yn, 10.5, { a: 'c', cabe: 46, ...(isNaN(f.q) ? sin : {}) });
      txt(isNaN(f.p) ? 'Falta el precio' : c.plata(cent(f.p)), XP, yn, isNaN(f.p) ? 9 : 10.5, { a: 'd', cabe: 86, ...(isNaN(f.p) ? sin : {}) });
      txt(isNaN(f.sub) ? '-' : f.sub ? c.plata(f.sub) : 'Sin cargo', D, yn, 10.5, { b: 1, a: 'd', cabe: 98, ...(isNaN(f.sub) ? sin : {}) });
      y += al; linea(M, D, y);
    });

    // cierre: condiciones a la izquierda, cuentas a la derecha. Va siempre todo junto.
    const XT = 322, WI = XT - 34 - M, cond = [['Forma de pago', d.pago, 3], ['Entrega', d.entrega, 3], ['Aclaraciones', d.notas, 14]].map(([t, v, n]) => [t, renglones(v, WI, 9.5, 0, n)]).filter(x => x[1].length);
    const sumas = [];
    if (c.desc || c.iva) sumas.push(['Subtotal', c.plata(c.sub)]);
    if (c.desc) sumas.push([`Descuento ${pct(c.pct)}%`, '- ' + c.plata(c.desc)]);
    if (c.iva) sumas.push([`IVA ${pct(c.alic)}%`, c.plata(c.iva)]);
    const altoI = 16 + cond.reduce((t, x) => t + 22 + x[1].length * 12.5, 0), altoD = sumas.length * 18 + 52 + (d.iva === 'inc' ? 18 : 0);
    if (y + 22 + Math.max(altoI, altoD) + 34 > FONDO) hoja(); else y += 22;
    let yi = y + 11, yd = y + 11;
    if (d.items.length && d.items.every(i => i.pid)) { txt(`${lindo(c.unidades)} ${c.unidades === 1 ? 'unidad' : 'unidades'} en total`, M, yi, 9.5, { b: 1 }); yi += 22; }
    cond.forEach(([t, rs]) => { txt(t, M, yi, 8.5, { color: GRIS }); yi += 13; rs.forEach(r => { txt(r, M, yi, 9.5); yi += 12.5; }); yi += 9; });
    sumas.forEach(([t, v]) => { txt(t, XT + 16, yd, 10, { color: GRIS }); txt(v, D - 16, yd, 10, { a: 'd', cabe: 130 }); yd += 18; });
    yd += sumas.length ? 0 : -11;
    caja(XT, yd, D - XT, 52, NEGRO, 9);
    rombo(XT + 22, yd + 26, 6, MEDIO);
    txt('Total', XT + 36, yd + 30.5, 13, { b: 1, color: '#ffffff' });
    txt(c.plata(c.total), D - 16, yd + 33, 20, { b: 1, color: '#ffffff', a: 'd', cabe: 140 });
    yd += 52;
    if (d.iva === 'inc') { yd += 16; txt('Los precios incluyen IVA.', D, yd, 8.5, { color: GRIS, a: 'd' }); }
    y = Math.max(yi, yd) + 24;
    txt(CIERRE[d.tipo], M, y, 11, { b: 1 });

    hojas.forEach((x, i) => {
      h = x; linea(M, D, AL - 50);
      txt('Documento no válido como factura', M, AL - 34, 8.5, { b: 1 });
      if (hojas.length > 1) txt(`Hoja ${i + 1} de ${hojas.length}`, M, AL - 22, 8, { color: GRIS });
      let xx = D;
      [['ebtools1@gmail.com', 'mailto:ebtools1@gmail.com'], ['ebtools.com.ar', 'https://www.ebtools.com.ar'], ['WhatsApp 11 7134-9389', 'https://wa.me/5491171349389']].forEach(([s, link]) => { xx -= txt(s, xx, AL - 34, 8.5, { color: GRIS, a: 'd', link }) + 16; });
    });
    return hojas;
  }

  // ---------- salida 1: vista previa ----------
  const n2 = v => String(Math.round(v * 100) / 100);
  function aSvg(hoja) {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${AN} ${AL}" width="${AN * 2}" height="${AL * 2}"><rect width="100%" height="100%" fill="#fff"/>` + hoja.map(o =>
      o.k === 'caja' ? `<rect x="${n2(o.x)}" y="${n2(o.y)}" width="${n2(o.w)}" height="${n2(o.h)}" rx="${o.r}" fill="${o.color}"/>`
      : o.k === 'forma' ? `<polygon points="${o.p.map(q => q.map(n2)).join(' ')}" fill="${o.color}"/>`
      : o.k === 'foto' ? `<image x="${n2(o.x)}" y="${n2(o.y)}" width="${n2(o.w)}" height="${n2(o.h)}" href="${o.img.url}"/>`
      : `<text x="${n2(o.x)}" y="${n2(o.y)}" font-family="Helvetica,Arial,sans-serif" font-size="${n2(o.t)}" font-weight="${o.b ? 700 : 400}" fill="${o.color}" textLength="${n2(o.w)}" lengthAdjust="spacingAndGlyphs">${esc(o.s)}</text>`).join('') + '</svg>';
  }

  // ---------- salida 2: el archivo PDF ----------
  function aPdf(hojas, nombre) {
    const partes = [], donde = []; let largo = 0;
    const bytes = s => Uint8Array.from(s, x => x.charCodeAt(0) & 255);
    const poner = x => { const u = typeof x === 'string' ? bytes(x) : x; partes.push(u); largo += u.length; };
    const obj = (id, dic, datos) => {
      donde[id] = largo; poner(`${id} 0 obj\n`);
      if (datos === undefined) poner(dic + '\n');
      else { const u = typeof datos === 'string' ? bytes(datos) : datos; poner(`<< ${dic} /Length ${u.length} >>\nstream\n`); poner(u); poner('\nendstream\n'); }
      poner('endobj\n');
    };
    const letra = s => [...s].map(x => x in CP ? String.fromCharCode(CP[x]) : x).join('').replace(/[\\()]/g, '\\$&');
    const hexa = s => '<FEFF' + [...Array(s.length).keys()].map(i => s.charCodeAt(i).toString(16).padStart(4, '0')).join('') + '>';
    const color = x => [1, 3, 5].map(i => (parseInt(x.slice(i, i + 2), 16) / 255).toFixed(3)).join(' ') + ' rg';
    const Y = v => n2(AL - v);
    const caja = o => {
      const { x, y, w, h, r } = o; if (!r) return `${n2(x)} ${Y(y + h)} ${n2(w)} ${n2(h)} re f`;
      const k = r * .4477, p = (a, b) => `${n2(a)} ${Y(b)}`;
      return `${p(x + r, y)} m ${p(x + w - r, y)} l ${p(x + w - k, y)} ${p(x + w, y + k)} ${p(x + w, y + r)} c ${p(x + w, y + h - r)} l ${p(x + w, y + h - k)} ${p(x + w - k, y + h)} ${p(x + w - r, y + h)} c ${p(x + r, y + h)} l ${p(x + k, y + h)} ${p(x, y + h - k)} ${p(x, y + h - r)} c ${p(x, y + r)} l ${p(x, y + k)} ${p(x + k, y)} ${p(x + r, y)} c f`;
    };
    const imgs = [...new Set(hojas.flat().filter(o => o.k === 'foto').map(o => o.img))], IMG = 6, HOJA = IMG + imgs.length;
    poner('%PDF-1.4\n%\xE2\xE3\xCF\xD3\n');
    obj(1, '<< /Type /Catalog /Pages 2 0 R /Lang (es-AR) /ViewerPreferences << /DisplayDocTitle true >> >>');
    obj(2, `<< /Type /Pages /Count ${hojas.length} /Kids [${hojas.map((_, i) => `${HOJA + i * 2} 0 R`).join(' ')}] >>`);
    obj(3, '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>');
    obj(4, '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>');
    obj(5, `<< /Title ${hexa(nombre)} /Author (EBTOOLS) /Creator (EBTOOLS) >>`);
    imgs.forEach((g, i) => obj(IMG + i, `/Type /XObject /Subtype /Image /Width ${g.w} /Height ${g.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode`, g.jpg));
    const recursos = `/Resources << /Font << /F0 3 0 R /F1 4 0 R >> /XObject << ${imgs.map((_, i) => `/I${i} ${IMG + i} 0 R`).join(' ')} >> >>`;
    hojas.forEach((hoja, i) => {
      const links = hoja.filter(o => o.link).map(o => `<< /Type /Annot /Subtype /Link /Border [0 0 0] /Rect [${n2(o.x)} ${Y(o.y + 4)} ${n2(o.x + o.w)} ${Y(o.y - o.t)}] /A << /S /URI /URI (${o.link}) >> >>`);
      obj(HOJA + i * 2, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${AN} ${AL}] ${recursos} /Contents ${HOJA + i * 2 + 1} 0 R /Annots [${links.join(' ')}] >>`);
      obj(HOJA + i * 2 + 1, '', `1 1 1 rg 0 0 ${AN} ${AL} re f\n` + hoja.map(o =>
        o.k === 'caja' ? `${color(o.color)} ${caja(o)}`
        : o.k === 'forma' ? `${color(o.color)} ${o.p.map((q, j) => `${n2(q[0])} ${Y(q[1])} ${j ? 'l' : 'm'}`).join(' ')} h f`
        : o.k === 'foto' ? `q ${n2(o.w)} 0 0 ${n2(o.h)} ${n2(o.x)} ${Y(o.y + o.h)} cm /I${imgs.indexOf(o.img)} Do Q`
        : `BT ${color(o.color)} /F${o.b ? 1 : 0} ${n2(o.t)} Tf ${n2(o.x)} ${Y(o.y)} Td (${letra(o.s)}) Tj ET`).join('\n'));
    });
    const xref = largo, total = donde.length;
    poner(`xref\n0 ${total}\n0000000000 65535 f \n` + donde.slice(1).map(o => String(o).padStart(10, '0') + ' 00000 n \n').join(''));
    poner(`trailer\n<< /Size ${total} /Root 1 0 R /Info 5 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
    return new Blob(partes, { type: 'application/pdf' });
  }

  // ---------- fotos ----------
  const _fotos = new Map();
  /** Baja una foto y la deja lista para el PDF (JPG sobre blanco). null si no se pudo: el documento sale igual, sin ella. */
  function traer(url, lado = 260) {
    if (!url) return Promise.resolve(null);
    if (!_fotos.has(url)) _fotos.set(url, new Promise(ok => {
      const i = new Image(), corte = setTimeout(() => ok(null), 12000);
      i.crossOrigin = 'anonymous';
      i.onerror = () => { clearTimeout(corte); ok(null); };
      i.onload = () => {
        clearTimeout(corte);
        try {
          const e = Math.min(1, lado / Math.max(i.naturalWidth, i.naturalHeight)), k = document.createElement('canvas'), x = k.getContext('2d');
          k.width = Math.max(1, Math.round(i.naturalWidth * e)); k.height = Math.max(1, Math.round(i.naturalHeight * e));
          x.fillStyle = '#fff'; x.fillRect(0, 0, k.width, k.height); x.imageSmoothingQuality = 'high'; x.drawImage(i, 0, 0, k.width, k.height);
          const u = k.toDataURL('image/jpeg', .9);
          ok({ url: u, w: k.width, h: k.height, jpg: Uint8Array.from(atob(u.split(',')[1]), c => c.charCodeAt(0)) });
        } catch (_) { ok(null); }
      };
      i.src = url;
    }).then(r => { if (!r) _fotos.delete(url); return r; }));
    return _fotos.get(url);
  }
  async function hojasDe(d) {
    const urls = [...new Set(d.items.map(i => i.img).filter(Boolean))];
    const [logo, ...fs] = await Promise.all([traer('assets/logo-impresion.jpg', 1100), ...urls.map(u => traer(u))]);
    return armar(d, logo, new Map(urls.map((u, i) => [u, fs[i]])));
  }

  // ---------- lo guardado en este dispositivo ----------
  const leer = (k, si) => { try { return JSON.parse(localStorage.getItem(k)) || si; } catch (_) { return si; } };
  const guardar = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) { /* sin lugar: el PDF se baja igual */ } };
  const texto = (v, n) => typeof v === 'string' || typeof v === 'number' ? String(v).slice(0, n) : '';
  /** Lo que vuelve del navegador se arma de nuevo campo por campo: nunca se usa tal cual. */
  function sano(o) {
    o = o && typeof o === 'object' ? o : {};
    const d = { tipo: o.tipo === 'presupuesto' ? 'presupuesto' : 'compra' };
    CAMPOS.forEach(k => { d[k] = texto(o[k], k === 'notas' ? 600 : 160); });
    if (d.moneda !== 'USD') d.moneda = 'ARS';
    d.fija = o.fija === true;  // la fecha se eligió a mano
    if (!['inc', '21', '10.5'].includes(d.iva)) d.iva = '';
    d.items = (Array.isArray(o.items) ? o.items : []).slice(0, 200).map(i => ({ pid: Number(i?.pid) || 0, nombre: texto(i?.nombre, 160), detalle: texto(i?.detalle, 240), img: /^https:\/\//.test(i?.img) ? texto(i.img, 600) : '', cant: texto(i?.cant, 12), precio: texto(i?.precio, 20) }));
    return d;
  }
  const guardadas = () => { const g = leer(GUARDADAS, []); return Array.isArray(g) ? g.map(sano) : []; };
  const hoy = () => { const f = new Date(); return `${f.getFullYear()}-${String(f.getMonth() + 1).padStart(2, '0')}-${String(f.getDate()).padStart(2, '0')}`; };
  /** Mientras nadie elija otra, la fecha es la de hoy. */
  function alDia() { if (!d.fija) d.fecha = hoy(); if (el('fecha').value !== d.fecha) el('fecha').value = d.fecha; el('hoy').hidden = d.fecha === hoy(); }
  /** ¿Es el mismo documento? La fecha no cuenta si se pone sola. */
  const igual = g => { const s = x => JSON.stringify({ ...sano(x), fija: 0, fecha: d.fija ? x.fecha : '' }); return s(g) === s(d); };
  const siguiente = () => String(Math.max(0, ...guardadas().map(g => parseInt(g.numero.replace(/\D/g, ''), 10) || 0)) + 1).padStart(4, '0');
  const nuevo = () => sano({ numero: siguiente(), fecha: hoy(), moneda: d?.moneda, iva: d?.iva });

  // ---------- pantalla ----------
  let d = null, listo = false, reloj = 0, turno = 0, _urls = [];
  const X = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';

  function pintarItems() {
    el('items').innerHTML = d.items.map((i, n) => `<div class="cp-item" data-n="${n}">
        ${i.img ? `<img src="${esc(mini(i.img, 160))}" alt="" loading="lazy">` : '<span class="cp-rombo" aria-hidden="true"></span>'}
        <div class="cp-que">${i.pid ? `<b>${esc(i.nombre)}</b>` : `<input data-c="nombre" maxlength="160" value="${esc(i.nombre)}" placeholder="Qué es (envío, repuesto…)" aria-label="Qué es">`}
          <input data-c="detalle" class="cp-det" maxlength="240" value="${esc(i.detalle)}" placeholder="Aclaración (medida, modelo, color…)" aria-label="Aclaración"></div>
        <button class="icon-btn danger" data-a="sacar" aria-label="Sacar ${esc(i.nombre || 'este renglón')}">${X}</button>
        <div class="cp-num">
          <div class="cp-cant"><button data-a="menos" aria-label="Una menos">−</button><input data-c="cant" inputmode="decimal" maxlength="12" value="${esc(i.cant)}" aria-label="Cantidad"><button data-a="mas" aria-label="Una más">+</button></div>
          <label class="cp-precio"><span>${d.moneda === 'USD' ? 'US$' : '$'}</span><input data-c="precio" inputmode="decimal" maxlength="20" value="${esc(i.precio)}" placeholder="Precio por unidad" aria-label="Precio por unidad"></label>
          <output></output>
        </div></div>`).join('') || '<div class="empty">Buscá arriba lo que se lleva y agregalo.</div>';
    cambio();
  }
  /** Rehace cuentas y vista previa. */
  function cambio() {
    alDia();
    guardar(BORRADOR, d);
    const c = cuentas(d);
    el('items').querySelectorAll('.cp-item').forEach((r, n) => { const s = c.filas[n].sub; r.querySelector('output').textContent = isNaN(s) ? '' : s ? c.plata(s) : 'Sin cargo'; });
    el('total').textContent = c.plata(c.total);
    el('resta').textContent = [c.desc && `Subtotal ${c.plata(c.sub)}`, c.desc && `descuento ${c.plata(c.desc)}`, c.iva && `IVA ${c.plata(c.iva)}`].filter(Boolean).join(' · ');
    if (el('suma')) { el('suma').firstElementChild.textContent = c.plata(c.total); el('suma').lastElementChild.textContent = el('resta').textContent || 'Total'; }  // en el celular el total va abajo, al lado del botón
    clearTimeout(reloj); reloj = setTimeout(previa, 220);
  }
  async function previa() {
    const t = ++turno, hojas = await hojasDe(d);
    if (t !== turno) return;
    const viejas = _urls;
    _urls = hojas.map(h => URL.createObjectURL(new Blob([aSvg(h)], { type: 'image/svg+xml' })));
    el('hojas').innerHTML = _urls.map((u, i) => `<img src="${u}" alt="Así queda la hoja ${i + 1}">`).join('');
    setTimeout(() => viejas.forEach(u => URL.revokeObjectURL(u)), 1500);
  }
  function llenar() {
    CAMPOS.forEach(k => { el(k).value = d[k]; });
    document.querySelectorAll('#cp-tipo .pill').forEach(b => { const si = b.dataset.t === d.tipo; b.classList.toggle('on', si); b.setAttribute('aria-pressed', si); });
    pintarItems(); pintarGuardadas();
  }
  function pintarGuardadas() {
    const g = guardadas();
    el('guardadas').innerHTML = g.length ? `<h3 class="sec-t">Los últimos <small>guardados en este dispositivo</small></h3><div class="cp-lista">` + g.map((x, n) => `<div data-n="${n}"><b>${esc(x.nombre || 'Sin nombre')}</b><span>${esc([TIPOS[x.tipo], x.numero && 'N° ' + x.numero, fechaLarga(x.fecha)].filter(Boolean).join(' · '))}</span><strong>${esc(cuentas(x).plata(cuentas(x).total))}</strong><button class="icon-btn" data-a="abrir">Abrir</button><button class="icon-btn danger" data-a="borrar" aria-label="Borrar el de ${esc(x.nombre || 'sin nombre')}">${X}</button></div>`).join('') + '</div>' : '';
  }

  const plano = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  function buscar() {
    const q = plano(el('buscar').value).split(/\s+/).filter(Boolean);
    const r = state.products.filter(p => { const t = plano(p.name + ' ' + pcats(p).map(catLabel).join(' ')); return q.every(x => t.includes(x)); }).sort((a, b) => a.name.localeCompare(b.name, 'es'));
    el('res').hidden = false;
    el('res').innerHTML = r.map(p => `<button type="button" data-p="${p.id}">${kFoto(p)}<span>${esc(p.name)}${p.availability === 'out_of_stock' ? ' <i class="tag stock">Sin stock</i>' : ''}</span><em>${d.items.some(i => i.pid === p.id) ? '+1' : 'Agregar'}</em></button>`).join('') || '<div class="empty">No encontré ningún producto con eso. Podés sumarlo con “Agregar otra cosa”.</div>';
  }
  const cerrarBusqueda = () => { el('res').hidden = true; };
  function foco(n, campo) { const x = el('items').querySelector(`[data-n="${n}"] [data-c="${campo}"]`); if (x) { x.focus(); x.scrollIntoView({ block: 'center', behavior: 'smooth' }); } }
  function sumar(id) {
    const p = state.products.find(x => x.id === id); if (!p) return;
    let n = d.items.findIndex(i => i.pid === id);
    if (n >= 0) d.items[n].cant = lindo((num(d.items[n].cant) || 0) + 1);
    else n = d.items.push(sano({ items: [{ pid: id, nombre: p.name, detalle: p.short, img: p.img, cant: '1', precio: '' }] }).items[0]) - 1;
    el('buscar').value = ''; cerrarBusqueda(); pintarItems();
    foco(n, 'precio');
  }

  /** Avisa qué falta y lleva hasta ahí. */
  function completo() {
    const falta = (m, ir) => { toast(m, true); ir(); return false; };
    if (!d.items.length) return falta('Agregá al menos un producto', () => el('buscar').focus());
    const c = cuentas(d);
    for (const [n, f] of c.filas.entries()) {
      const que = d.items[n].nombre;
      if (!que.trim()) return falta('Hay un renglón sin nombre', () => foco(n, 'nombre'));
      if (!(f.q > 0)) return falta(`Revisá la cantidad de ${que}`, () => foco(n, 'cant'));
      if (isNaN(f.p)) return falta(`Falta el precio de ${que}`, () => foco(n, 'precio'));
    }
    if (d.descuento.trim() && !(num(d.descuento) <= 100)) return falta('Revisá el descuento: va de 0 a 100', () => el('descuento').focus());
    if (!d.nombre.trim()) return falta('Falta el nombre del cliente', () => el('nombre').focus());
    return true;
  }
  async function archivo() {
    alDia(); guardar(BORRADOR, d);
    const nombre = `EBTOOLS ${TIPOS[d.tipo].toLowerCase()} ${d.numero} ${d.nombre}`.replace(/[^\p{L}\p{N} .-]+/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, 90);
    const f = new File([aPdf(await hojasDe(d), nombre)], nombre + '.pdf', { type: 'application/pdf' });
    guardar(GUARDADAS, [sano(d), ...guardadas().filter(g => g.numero !== d.numero || g.tipo !== d.tipo)].slice(0, TOPE));
    pintarGuardadas();
    return f;
  }
  function bajar(f) {
    const a = document.createElement('a'), u = URL.createObjectURL(f);
    a.href = u; a.download = f.name; document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(u), 30000);
  }

  function preparar() {
    listo = true;
    d = sano(leer(BORRADOR, null) || nuevo());
    if (!d.numero && !d.items.length) d = nuevo();
    CAMPOS.forEach(k => el(k).addEventListener('input', () => { if (k === 'fecha') { if (!el(k).value) return; d.fija = el(k).value !== hoy(); } d[k] = el(k).value; if (k === 'moneda') pintarItems(); else cambio(); }));
    const deHoy = () => { d.fija = false; cambio(); };
    el('hoy').addEventListener('click', deHoy);
    el('fecha').addEventListener('blur', () => { if (!el('fecha').value) deHoy(); });
    document.addEventListener('visibilitychange', () => { if (!document.hidden && !d.fija && d.fecha !== hoy()) cambio(); });
    el('tipo').addEventListener('click', e => { const b = e.target.closest('.pill'); if (b) { d.tipo = b.dataset.t; llenar(); } });
    el('buscar').addEventListener('input', buscar);
    el('buscar').addEventListener('focus', buscar);
    el('buscar').addEventListener('keydown', e => { if (e.key === 'Escape') cerrarBusqueda(); if (e.key === 'Enter') { e.preventDefault(); if (el('buscar').value.trim()) el('res').querySelector('button')?.click(); } });
    el('res').addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (b) sumar(Number(b.dataset.p)); });
    document.addEventListener('pointerdown', e => { if (!e.target.closest('.cp-busca')) cerrarBusqueda(); });
    el('busca').addEventListener('focusout', e => { if (e.relatedTarget && !el('busca').contains(e.relatedTarget)) cerrarBusqueda(); });
    el('otro').addEventListener('click', () => { const n = d.items.push(sano({ items: [{ cant: '1' }] }).items[0]) - 1; pintarItems(); foco(n, 'nombre'); });

    const item = e => { const r = e.target.closest('.cp-item'); return r ? [r, d.items[r.dataset.n]] : []; };
    el('items').addEventListener('input', e => { const [, i] = item(e), c = e.target.dataset.c; if (i && c) { i[c] = e.target.value; cambio(); } });
    el('items').addEventListener('focusout', e => { // al salir del campo se muestra cómo se entendió el número
      const [, i] = item(e), c = e.target.dataset.c; if (!i || (c !== 'precio' && c !== 'cant')) return;
      const v = num(i[c]), mal = i[c].trim() !== '' && (isNaN(v) || (c === 'cant' && !v));
      e.target.classList.toggle('mal', mal);
      if (!mal && !isNaN(v)) { i[c] = lindo(v); e.target.value = i[c]; guardar(BORRADOR, d); }
    });
    el('items').addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset.c === 'precio') { e.preventDefault(); el('buscar').focus(); } });
    el('items').addEventListener('click', e => {
      const [r, i] = item(e), a = e.target.closest('[data-a]')?.dataset.a; if (!i || !a) return;
      if (a === 'sacar') { d.items.splice(r.dataset.n, 1); return pintarItems(); }
      i.cant = lindo(Math.max(1, (num(i.cant) || 0) + (a === 'mas' ? 1 : -1)));
      r.querySelector('[data-c=cant]').value = i.cant; cambio();
    });

    el('bajar').addEventListener('click', async () => {
      if (!completo()) return;
      const b = el('bajar'); b.disabled = true;
      try { bajar(await archivo()); toast('PDF listo. Está en tus descargas'); }
      catch (e) { console.error(e); toast('No se pudo armar el PDF. Probá de nuevo', true); }
      b.disabled = false;
    });
    try { el('compartir').hidden = !navigator.canShare?.({ files: [new File([''], 'a.pdf', { type: 'application/pdf' })] }); } catch (_) { /* este navegador no comparte archivos */ }
    el('compartir').addEventListener('click', async () => {
      if (!completo()) return;
      try { const f = await archivo(); await navigator.share({ files: [f], title: f.name }); }
      catch (e) { if (e.name !== 'AbortError') toast('No se pudo compartir. Descargalo y mandalo desde ahí', true); }
    });
    el('nuevo').addEventListener('click', () => {
      const ya = guardadas().some(igual);
      if (d.items.length && !ya && !confirm('Este todavía no lo descargaste. ¿Empezar otro y perder lo que cargaste?')) return;
      d = nuevo(); llenar(); window.scrollTo(0, 0);
    });
    el('guardadas').addEventListener('click', e => {
      const a = e.target.closest('[data-a]')?.dataset.a, n = e.target.closest('[data-n]')?.dataset.n; if (!a) return;
      const g = guardadas(), x = g[n]; if (!x) return;
      if (a === 'borrar') { if (confirm(`¿Borrar el de ${x.nombre || 'sin nombre'} por ${cuentas(x).plata(cuentas(x).total)}?`)) { g.splice(n, 1); guardar(GUARDADAS, g); pintarGuardadas(); } return; }
      const ya = !d.items.length || g.some(igual);
      if (!ya && !confirm('Lo que tenés cargado todavía no lo descargaste. ¿Abrir este y perderlo?')) return;
      d = x; d.fija = d.fecha !== hoy(); llenar();  // uno viejo conserva su fecha window.scrollTo(0, 0);
    });
    llenar();
  }

  window.Compras = { abrir() { if (!listo) preparar(); else { cambio(); pintarGuardadas(); } }, _: { num, cuentas, armar, aPdf, aSvg, sano, hojasDe, limpio, renglones } };
})();
