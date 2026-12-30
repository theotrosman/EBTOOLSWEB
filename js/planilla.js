/* ===== EBTOOLS — PLANILLAS =====
   Arma un Excel (.xlsx) en el navegador y lo baja. Un .xlsx es un .zip con archivos XML adentro: acá van sin comprimir, y así no hace falta ninguna biblioteca.
     Planilla.bajar('ventas', [{ nombre: 'Productos', anchos: [40, 10], fija: 1, filas: [['Producto', 'Unidades'], ['Clips', 3]] }])
   Una celda es un texto, un número, una fecha, null, o { v, como }: titulo, cabeza, gris, fecha, hora, plata, negrita o total (plata en negrita).
   Los textos van como texto: aunque un cliente se llame "=1+1", Excel no lo toma como una fórmula. */
const Planilla = (() => {
  const COMO = ['', 'titulo', 'cabeza', 'gris', 'fecha', 'hora', 'plata', 'negrita', 'total'];
  const xml = s => String(s).replace(/[^\t\n\r -\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/gu, '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const letra = n => (n < 26 ? '' : letra(Math.floor(n / 26) - 1)) + String.fromCharCode(65 + n % 26);
  /** Las fechas de Excel son días desde el 30/12/1899, sin zona horaria: va la hora de esta computadora. */
  const serie = d => (Date.UTC(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds()) - Date.UTC(1899, 11, 30)) / 864e5;
  function celda(x, en) {
    const { v, como = v instanceof Date ? 'fecha' : '' } = x && typeof x === 'object' && !(x instanceof Date) ? x : { v: x }, s = ` s="${COMO.indexOf(como)}"`;
    if (v == null || v === '') return como ? `<c r="${en}"${s}/>` : '';
    if (v instanceof Date) return `<c r="${en}"${s}><v>${como === 'hora' ? serie(v) % 1 : Math.floor(serie(v))}</v></c>`;
    return typeof v === 'number' ? `<c r="${en}"${s}><v>${v}</v></c>` : `<c r="${en}"${s} t="inlineStr"><is><t xml:space="preserve">${xml(v)}</t></is></c>`;
  }
  const CAB = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n', NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main', REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships', PAQ = 'http://schemas.openxmlformats.org/package/2006', TIPO = 'application/vnd.openxmlformats-officedocument.spreadsheetml';
  /** `fija`: hasta qué fila queda quieta al bajar. Esa fila lleva los títulos de las columnas, y sirve para ordenar y filtrar. */
  function hoja({ anchos, filas, fija }, n) {
    const ancho = Math.max(...filas.map(f => f.length));
    return `${CAB}<worksheet xmlns="${NS}"><sheetViews><sheetView${n ? '' : ' tabSelected="1"'} workbookViewId="0">${fija ? `<pane ySplit="${fija}" topLeftCell="A${fija + 1}" activePane="bottomLeft" state="frozen"/>` : ''}</sheetView></sheetViews>`
      + `<cols>${anchos.map((a, i) => `<col min="${i + 1}" max="${i + 1}" width="${a}" customWidth="1"/>`).join('')}</cols><sheetData>${filas.map((f, i) => `<row r="${i + 1}">${f.map((x, k) => celda(x, letra(k) + (i + 1))).join('')}</row>`).join('')}</sheetData>`
      + `${fija && filas.length > fija ? `<autoFilter ref="A${fija}:${letra(ancho - 1)}${filas.length}"/>` : ''}</worksheet>`;
  }
  const ESTILOS = `${CAB}<styleSheet xmlns="${NS}"><numFmts count="3"><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/><numFmt numFmtId="165" formatCode="hh:mm"/><numFmt numFmtId="166" formatCode="&quot;$&quot;\\ #,##0"/></numFmts>`
    + `<fonts count="4"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="16"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font><font><sz val="11"/><color rgb="FF666666"/><name val="Calibri"/></font></fonts>`
    + `<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFFFE3CC"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>`
    + `<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="${COMO.length}">${[[0, 0], [0, 1], [0, 2, 2], [0, 3], [164, 0], [165, 0], [166, 0], [0, 2], [166, 2]].map(([num, letra_, fondo = 0]) => `<xf numFmtId="${num}" fontId="${letra_}" fillId="${fondo}" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1"/>`).join('')}</cellXfs>`
    + '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>';

  const TABLA = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
  const crc = b => { let c = -1; for (const x of b) c = TABLA[(c ^ x) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };
  const campos = l => { const v = new DataView(new ArrayBuffer(l.reduce((t, [, n]) => t + n, 0))); let i = 0; for (const [x, n] of l) { if (n === 2) v.setUint16(i, x, true); else v.setUint32(i, x, true); i += n; } return new Uint8Array(v.buffer); };
  function zip(archivos) {
    const partes = [], indice = [], utf = new TextEncoder(); let va = 0;
    for (const [nombre, texto] of archivos) {
      const n = utf.encode(nombre), b = utf.encode(texto), datos = [[20, 2], [0x0800, 2], [0, 2], [0, 2], [0x21, 2], [crc(b), 4], [b.length, 4], [b.length, 4], [n.length, 2], [0, 2]];
      partes.push(campos([[0x04034b50, 4], ...datos]), n, b);
      indice.push(campos([[0x02014b50, 4], [20, 2], ...datos, [0, 2], [0, 2], [0, 2], [0, 4], [va, 4]]), n);
      va += 30 + n.length + b.length;
    }
    return new Blob([...partes, ...indice, campos([[0x06054b50, 4], [0, 2], [0, 2], [archivos.length, 2], [archivos.length, 2], [indice.reduce((t, x) => t + x.length, 0), 4], [va, 4], [0, 2]])], { type: TIPO + '.sheet' });
  }
  function armar(hojas) {
    const cada = f => hojas.map((h, i) => f(h, i + 1)).join('');
    return zip([
      ['[Content_Types].xml', `${CAB}<Types xmlns="${PAQ}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="${TIPO}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="${TIPO}.styles+xml"/>${cada((h, n) => `<Override PartName="/xl/worksheets/sheet${n}.xml" ContentType="${TIPO}.worksheet+xml"/>`)}</Types>`],
      ['_rels/.rels', `${CAB}<Relationships xmlns="${PAQ}/relationships"><Relationship Id="rId1" Type="${REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>`],
      ['xl/workbook.xml', `${CAB}<workbook xmlns="${NS}" xmlns:r="${REL}"><sheets>${cada((h, n) => `<sheet name="${xml(h.nombre)}" sheetId="${n}" r:id="rId${n}"/>`)}</sheets></workbook>`],
      ['xl/_rels/workbook.xml.rels', `${CAB}<Relationships xmlns="${PAQ}/relationships">${cada((h, n) => `<Relationship Id="rId${n}" Type="${REL}/worksheet" Target="worksheets/sheet${n}.xml"/>`)}<Relationship Id="rId${hojas.length + 1}" Type="${REL}/styles" Target="styles.xml"/></Relationships>`],
      ['xl/styles.xml', ESTILOS],
      ...hojas.map((h, i) => [`xl/worksheets/sheet${i + 1}.xml`, hoja(h, i)]),
    ]);
  }
  function bajar(nombre, hojas) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(armar(hojas)); a.download = nombre + '.xlsx';
    document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  return { bajar };
})();
