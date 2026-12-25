/* ===== EBTOOLS — DATOS SEGUROS =====
   Un solo lugar decide qué textos, links e íconos se aceptan. Lo usan la web (al leer la base) y el panel (al guardar).
   La base repite estas reglas en db/migrations/2026-12-25-datos-validos.sql: si cambian acá, cambian allá. */
const Seguro = (() => {
  const SVG = 'http://www.w3.org/2000/svg';
  const FORMAS = new Set(['svg', 'g', 'path', 'circle', 'ellipse', 'rect', 'line', 'polyline', 'polygon']);
  const ATRIBUTOS = /^(viewBox|width|height|fill|fill-rule|fill-opacity|clip-rule|stroke|stroke-(width|linecap|linejoin|miterlimit|dasharray|dashoffset|opacity)|opacity|transform|d|points|cx|cy|r|rx|ry|x|y|x1|y1|x2|y2)$/;
  // Caracteres que no se ven y sirven para esconder o dar vuelta un texto. Quedan los que usan los emojis (200c, 200d).
  const INVISIBLES = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\u00ad\u200b\u200e\u200f\u202a-\u202e\u2060-\u206f\ufeff]/g;
  const vistos = new Map();

  /** Texto sin caracteres escondidos. Con `renglones` respeta los saltos de línea. */
  function texto(v, renglones = false) {
    const t = String(v ?? '').normalize('NFC').replace(/\r\n?/g, '\n').replace(INVISIBLES, '');
    return (renglones ? t : t.replace(/\s+/g, ' ')).trim();
  }

  /** El link si es https y apunta a un sitio; si no, ''. Así no entra javascript:, data: ni un link cortado. */
  function url(v) {
    try {
      const u = new URL(String(v ?? '').trim().replace(/^http:/i, 'https:'));
      return u.protocol === 'https:' && !u.username && !u.password && u.hostname.includes('.') ? u.href.replace(/'/g, '%27') : '';
    } catch (_) { return ''; }
  }

  const clave = v => (/^[a-z0-9-]{1,80}$/.test(v ?? '') ? v : '');

  function copiar(n) {
    if (n.namespaceURI !== SVG || !FORMAS.has(n.localName)) return null;
    const c = document.createElementNS(SVG, n.localName);
    for (const a of n.attributes) if (ATRIBUTOS.test(a.name) && !/url\s*\(|script:|data:/i.test(a.value)) c.setAttribute(a.name, a.value);
    for (const h of n.children) { const x = copiar(h); if (x) c.appendChild(x); }
    return c;
  }
  /** El dibujo del ícono y nada más: se arma de nuevo solo con formas, sin scripts, eventos ni links. '' si no es un SVG. */
  function svg(v) {
    const s = String(v ?? '').trim();
    if (vistos.has(s)) return vistos.get(s);
    let r = '';
    if (/^<svg[\s>]/i.test(s) && s.length <= 8000) {
      const d = new DOMParser().parseFromString(s.includes('xmlns=') ? s : s.replace(/^<svg/i, `<svg xmlns="${SVG}"`), 'image/svg+xml');
      if (!d.querySelector('parsererror')) r = copiar(d.documentElement)?.outerHTML || '';
    }
    vistos.set(s, r);
    return r;
  }

  return { texto, url, clave, svg };
})();
