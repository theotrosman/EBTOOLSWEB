/* ===== EBTOOLS — CATÁLOGO =====
   Los datos los trae supabase-data.js. Acá están las listas vacías y las consultas que usan todas las páginas. */
const WA = '5491171349389';

let PRODUCTS = [], CATEGORIES = [], SUBCATEGORIES = [];

function getCatLabel(key) {
  return CATEGORIES.find(c => c.key === key)?.label || key;
}

function getSubcatLabel(key) {
  return SUBCATEGORIES.find(s => s.key === key)?.label || key;
}

function getSubcatsForCat(catKey) {
  return SUBCATEGORIES.filter(s => s.cat === catKey);
}

/* Un producto puede estar en varias categorías y subcategorías. */
const productCats = p => p.cats || [];
const productSubcats = p => p.subcats || [];
function productHasCat(p, cat)    { return productCats(p).includes(cat); }
function productHasSubcat(p, sub) { return productSubcats(p).includes(sub); }
function primaryCat(p)            { return productCats(p)[0] || ''; }
function productCatLabels(p)      { return productCats(p).map(getCatLabel); }

/* Escapa texto para insertarlo en HTML o atributos (evita XSS). */
function esc(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function waMsg(productName, productId) {
  const link = productId ? `\nhttps://ebtools.com.ar/producto/${productId}` : '';
  const msg = `Hola EBTOOLS! Me interesa el producto: *${productName}*. ¿Me podrían dar información y precio? Gracias!${link}`;
  return `https://wa.me/${WA}?text=${encodeURIComponent(msg)}`;
}

function getProductById(id) {
  return PRODUCTS.find(p => p.id === parseInt(id));
}

function getRelated(product, limit = 12) {
  if (Array.isArray(product.related_ids) && product.related_ids.length) {
    return product.related_ids
      .map(id => PRODUCTS.find(p => p.id === id))
      .filter(Boolean)
      .slice(0, limit);
  }
  // primero los del mismo tipo (subcategoría) y después el resto de la categoría
  const comparte = (a, b) => a.some(x => b.includes(x));
  const otros = PRODUCTS.filter(p => p.id !== product.id);
  const tipo = otros.filter(p => comparte(productSubcats(p), productSubcats(product)));
  const resto = otros.filter(p => !tipo.includes(p) && comparte(productCats(p), productCats(product)));
  return [...tipo, ...resto].slice(0, limit);
}
