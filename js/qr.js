/* ===== EBTOOLS — QR =====
   Dibuja códigos QR sin depender de nadie: hasta 150 letras, corrección M (aguanta 15 % tapado) o Q (25 %).
   QR.matriz('https://…') -> filas de true/false.  QR.trazo(matriz) -> el "d" de un <path>, un módulo por unidad. */
const QR = (() => {
  // por versión (1 a 10): bytes de corrección por bloque y cantidad de bloques
  const NIVEL = { M: { marca: 0, ecc: [10, 16, 26, 18, 24, 16, 18, 22, 22, 26], bloques: [1, 1, 1, 2, 2, 4, 4, 4, 5, 5] }, Q: { marca: 3, ecc: [13, 22, 18, 26, 18, 24, 18, 22, 20, 24], bloques: [1, 1, 2, 2, 4, 4, 6, 6, 8, 8] } };
  const crudos = v => { let n = (16 * v + 128) * v + 64; if (v > 1) { const a = Math.floor(v / 7) + 2; n -= (25 * a - 10) * a - 55; if (v > 6) n -= 36; } return n; };
  const lugar = (v, N) => Math.floor(crudos(v) / 8) - N.ecc[v - 1] * N.bloques[v - 1];

  function por(a, b) { let z = 0; for (let i = 7; i >= 0; i--) { z = (z << 1) ^ ((z >>> 7) * 0x11d); z ^= ((b >>> i) & 1) * a; } return z; }
  function divisor(g) { const r = new Array(g).fill(0); r[g - 1] = 1; let raiz = 1; for (let i = 0; i < g; i++) { for (let j = 0; j < g; j++) { r[j] = por(r[j], raiz); if (j + 1 < g) r[j] ^= r[j + 1]; } raiz = por(raiz, 2); } return r; }
  function resto(datos, div) { const r = div.map(() => 0); for (const b of datos) { const f = b ^ r.shift(); r.push(0); div.forEach((c, i) => { r[i] ^= por(c, f); }); } return r; }

  function bytes(texto, v, N) {
    const t = [...new TextEncoder().encode(texto)], bits = [], poner = (n, largo) => { for (let i = largo - 1; i >= 0; i--) bits.push((n >>> i) & 1); };
    const tope = lugar(v, N) * 8;
    poner(4, 4); poner(t.length, v < 10 ? 8 : 16); t.forEach(b => poner(b, 8));
    poner(0, Math.min(4, tope - bits.length)); poner(0, (8 - bits.length % 8) % 8);
    for (let r = 0xec; bits.length < tope; r ^= 0xec ^ 0x11) poner(r, 8);
    const datos = []; for (let i = 0; i < bits.length; i += 8) datos.push(parseInt(bits.slice(i, i + 8).join(''), 2));
    // repartir en bloques, sumarle la corrección a cada uno e intercalarlos
    const nb = N.bloques[v - 1], ne = N.ecc[v - 1], total = Math.floor(crudos(v) / 8), cortos = nb - total % nb, largo = Math.floor(total / nb), div = divisor(ne), bs = [];
    for (let i = 0, k = 0; i < nb; i++) { const d = datos.slice(k, k + largo - ne + (i < cortos ? 0 : 1)); k += d.length; const e = resto(d, div); if (i < cortos) d.push(null); bs.push(d.concat(e)); }
    const out = []; for (let i = 0; i < bs[0].length; i++) bs.forEach(b => { if (b[i] !== null) out.push(b[i]); });
    return out;
  }

  const MASCARAS = [(x, y) => (x + y) % 2, (x, y) => y % 2, x => x % 3, (x, y) => (x + y) % 3, (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2, (x, y) => x * y % 2 + x * y % 3, (x, y) => (x * y % 2 + x * y % 3) % 2, (x, y) => ((x + y) % 2 + x * y % 3) % 2];
  /** Cuánto le costaría leerlo a una cámara: manchas grandes, rayas largas o zonas parecidas a las esquinas suman. */
  function molestia(m) {
    const n = m.length; let p = 0, negros = 0;
    for (const f of [m, m[0].map((_, x) => m.map(r => r[x]))]) for (const r of f) {
      let corrida = 1;
      for (let i = 1; i <= n; i++) { if (i < n && r[i] === r[i - 1]) corrida++; else { if (corrida >= 5) p += corrida - 2; corrida = 1; } }
      const s = r.map(Number).join(''); for (let i = 0; i + 11 <= n; i++) { const c = s.slice(i, i + 11); if (c === '10111010000' || c === '00001011101') p += 40; }
    }
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { negros += m[y][x]; if (x + 1 < n && y + 1 < n && m[y][x] === m[y][x + 1] && m[y][x] === m[y + 1][x] && m[y][x] === m[y + 1][x + 1]) p += 3; }
    return p + Math.floor(Math.abs(negros * 20 - n * n * 10) / (n * n)) * 10;
  }

  function matriz(texto, nivel = 'Q') {
    const N = NIVEL[nivel], largo = new TextEncoder().encode(texto).length;
    let v = 1; while (v <= 10 && lugar(v, N) * 8 < 4 + (v < 10 ? 8 : 16) + largo * 8) v++;
    if (v > 10) throw new Error('Es muy largo para un QR');
    const n = v * 4 + 17, m = Array.from({ length: n }, () => new Array(n).fill(false)), fijo = m.map(r => r.slice());
    const f = (x, y, si) => { m[y][x] = !!si; fijo[y][x] = true; };
    for (let i = 0; i < n; i++) { f(6, i, i % 2 === 0); f(i, 6, i % 2 === 0); }
    for (const [cx, cy] of [[3, 3], [n - 4, 3], [3, n - 4]]) for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
      const x = cx + dx, y = cy + dy, d = Math.max(Math.abs(dx), Math.abs(dy)); if (x >= 0 && x < n && y >= 0 && y < n) f(x, y, d !== 2 && d !== 4);
    }
    const al = v === 1 ? [] : [6]; if (v > 1) { const k = Math.floor(v / 7) + 2, paso = Math.ceil((v * 4 + 4) / (k * 2 - 2)) * 2; for (let q = n - 7; al.length < k; q -= paso) al.splice(1, 0, q); }
    al.forEach((cx, i) => al.forEach((cy, j) => { if ((i === 0 && j === 0) || (i === 0 && j === al.length - 1) || (i === al.length - 1 && j === 0)) return; for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) f(cx + dx, cy + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1); }));
    const formato = mascara => {
      const d = N.marca << 3 | mascara; let r = d; for (let i = 0; i < 10; i++) r = (r << 1) ^ ((r >>> 9) * 0x537);
      const b = (d << 10 | r) ^ 0x5412, bit = i => (b >>> i) & 1;
      for (let i = 0; i <= 5; i++) f(8, i, bit(i)); f(8, 7, bit(6)); f(8, 8, bit(7)); f(7, 8, bit(8)); for (let i = 9; i < 15; i++) f(14 - i, 8, bit(i));
      for (let i = 0; i < 8; i++) f(n - 1 - i, 8, bit(i)); for (let i = 8; i < 15; i++) f(8, n - 15 + i, bit(i)); f(8, n - 8, true);
    };
    formato(0);
    if (v > 6) { let r = v; for (let i = 0; i < 12; i++) r = (r << 1) ^ ((r >>> 11) * 0x1f25); const b = v << 12 | r; for (let i = 0; i < 18; i++) { const a = n - 11 + i % 3, c = Math.floor(i / 3); f(a, c, (b >>> i) & 1); f(c, a, (b >>> i) & 1); } }
    const datos = bytes(texto, v, N); let i = 0;
    for (let der = n - 1; der >= 1; der -= 2) { if (der === 6) der = 5; for (let k = 0; k < n; k++) for (let j = 0; j < 2; j++) { const x = der - j, y = ((der + 1) & 2) === 0 ? n - 1 - k : k; if (!fijo[y][x] && i < datos.length * 8) { m[y][x] = !!((datos[i >>> 3] >>> (7 - (i & 7))) & 1); i++; } } }
    const tapar = k => { for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!fijo[y][x] && MASCARAS[k](x, y) === 0) m[y][x] = !m[y][x]; };
    let mejor = 0, menos = Infinity;
    for (let k = 0; k < 8; k++) { tapar(k); formato(k); const p = molestia(m); if (p < menos) { menos = p; mejor = k; } tapar(k); }
    tapar(mejor); formato(mejor);
    return m;
  }
  /** Una franja por cada tira de módulos negros seguidos: al imprimir no quedan rayitas blancas entre cuadraditos. */
  const trazo = (m, x0 = 0, y0 = 0) => m.map((r, y) => { let s = ''; for (let x = 0; x < r.length; x++) if (r[x]) { let k = x; while (k < r.length && r[k]) k++; s += `M${x0 + x} ${y0 + y}h${k - x}v1h-${k - x}z`; x = k; } return s; }).join('');
  /** El mismo código con puntas redondeadas y un hueco en el medio para poner una foto. Usar con corrección Q y un hueco de un cuarto del lado, no más.
      Probado contra la H: con Q los cuadraditos son más grandes y se lee mejor de lejos y fuera de foco. */
  function lindo(m, hueco = 0) {
    const n = m.length, a = (n - hueco) / 2, ojo = (x, y) => (x < 7 && (y < 7 || y >= n - 7)) || (x >= n - 7 && y < 7), libre = (x, y) => m[y][x] && !ojo(x, y) && !(hueco && x + 1 > a && x < n - a && y + 1 > a && y < n - a);
    let puntos = '';
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (libre(x, y)) { let k = x; while (k + 1 < n && libre(k + 1, y)) k++; puntos += `M${x + .48} ${y + .02}h${k - x + .04}a.48.48 0 0 1 0 .96h-${k - x + .04}a.48.48 0 0 1 0-.96z`; x = k; }
    const caja = (x, y, l, r) => `M${x + r} ${y}h${l - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}v${l - 2 * r}a${r} ${r} 0 0 1-${r} ${r}h-${l - 2 * r}a${r} ${r} 0 0 1-${r}-${r}v-${l - 2 * r}a${r} ${r} 0 0 1 ${r}-${r}z`;
    const ojos = [[0, 0], [n - 7, 0], [0, n - 7]].map(([x, y]) => ({ marco: caja(x, y, 7, 2) + caja(x + 1, y + 1, 5, 1.2), centro: caja(x + 2, y + 2, 3, .9) }));
    return { puntos, marcos: ojos.map(o => o.marco).join(''), centros: ojos.map(o => o.centro).join('') };
  }
  return { matriz, trazo, lindo };
})();
