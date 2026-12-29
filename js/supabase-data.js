/* ===== EBTOOLS — SUPABASE DATA LAYER =====
   Inicializa el cliente Supabase y carga categorías, subcategorías y
   productos desde la base. Todo pasa por js/seguro.js antes de usarse.
   La portada trae lo que muestra y, si alguien busca o abre un producto, las descripciones y demás fotos; la ficha, solo su producto y una lista corta.
   Si la base no responde, cada página avisa y ofrece las páginas fijas. */

const SB_CFG = window.EBTOOLS_CONFIG || {};
const SB_READY = SB_CFG.SUPABASE_URL &&
  !SB_CFG.SUPABASE_URL.includes('__SUPABASE_URL__') &&
  SB_CFG.SUPABASE_ANON_KEY &&
  !SB_CFG.SUPABASE_ANON_KEY.includes('__SUPABASE_ANON_KEY__');

let supabaseClient = null;
function getSupabase() {
  if (!SB_READY) return null;
  if (supabaseClient) return supabaseClient;
  if (!window.supabase) return null;
  supabaseClient = window.supabase.createClient(SB_CFG.SUPABASE_URL, SB_CFG.SUPABASE_ANON_KEY);
  return supabaseClient;
}

const links  = v => (Array.isArray(v) ? v : []).map(Seguro.url).filter(Boolean);
const claves = v => (Array.isArray(v) ? v : []).filter(Seguro.clave);
// la marca de las cuchillas no se nombra
const sinMarca = t => (t || '').replace(/(autoafilables) Salvador\b/g, '$1');
const aProducto = p => ({
  id: Number(p.id), name: p.name || '', slug: p.slug,
  cats: claves(p.cats), subcats: claves(p.subcats),
  img: Seguro.url(p.img), short: p.short || '', desc: sinMarca(p.descr),
  images:        links(p.images),
  videos:        links(p.videos),
  related_ids:   (p.related_ids || []).map(Number),
  featured:        !!p.featured,
  featured_sort:   p.featured_sort   || 0,
  sort:            p.sort || 0,
  cat_order:       (p.cat_order    && typeof p.cat_order    === 'object') ? p.cat_order    : {},
  subcat_order:    (p.subcat_order && typeof p.subcat_order === 'object') ? p.subcat_order : {},
  badge:           p.badge           || '',
  badge_color:     p.badge_color     || 'green',
  badge_enabled:   !!p.badge_enabled,
  availability:    p.availability    || 'available',
});

function guardarCategorias(cats, subs) {
  CATEGORIES = cats.filter(c => Seguro.clave(c.key)).map(c => ({ key: c.key, label: c.label, icon: Seguro.svg(c.icon) }));
  SUBCATEGORIES = subs.filter(s => Seguro.clave(s.key)).map(s => ({ key: s.key, cat: s.cat, label: s.label }));
}

/* Ficha: trae entero solo el producto pedido, así aparece enseguida. Devuelve null si la base no respondió, o
   { producto, resto }; `resto` es la promesa de los demás productos con lo justo para mostrarlos como relacionados. */
async function loadProductoFromSupabase(id) {
  const sb = getSupabase();
  if (!sb) return null;

  const resto = sb.from('products').select('id,name,cats,subcats,img,featured,featured_sort').eq('active', true).order('sort', { ascending: true })
    .then(({ data }) => (data || []).map(aProducto), () => []);

  try {
    const [cats, subs, prod] = await Promise.all([
      sb.from('categories').select('*').order('sort', { ascending: true }),
      sb.from('subcategories').select('*').order('sort', { ascending: true }),
      Number.isInteger(id) && id > 0 ? sb.from('products').select('*').eq('active', true).eq('id', id).limit(1) : { data: [] },
    ]);
    if (cats.error || subs.error || prod.error || !cats.data?.length) {
      console.warn('[EBTOOLS] Error leyendo Supabase.', cats.error || subs.error || prod.error);
      return null;
    }
    guardarCategorias(cats.data, subs.data);
    return { producto: prod.data[0] ? aProducto(prod.data[0]) : null, resto };
  } catch (err) {
    console.warn('[EBTOOLS] Supabase no disponible.', err);
    return null;
  }
}

/* Trae el catálogo. Devuelve true si cargó y false si la base no respondió. */
async function loadDataFromSupabase() {
  const sb = getSupabase();
  if (!sb) return false;

  try {
    const [cats, subs, prods, bannerRes] = await Promise.all([
      sb.from('categories').select('*').order('sort', { ascending: true }),
      sb.from('subcategories').select('*').order('sort', { ascending: true }),
      sb.from('products').select('id,name,slug,cats,subcats,img,short,featured,featured_sort,sort,cat_order,subcat_order,badge,badge_color,badge_enabled,availability')
        .eq('active', true).order('sort', { ascending: true }),
      sb.from('banner').select('text, active').eq('id', 1).maybeSingle(),
    ]);

    if (cats.error || subs.error || prods.error) {
      console.warn('[EBTOOLS] Error leyendo Supabase.',
        cats.error || subs.error || prods.error);
      return false;
    }
    if (!cats.data?.length || !prods.data?.length) {
      console.warn('[EBTOOLS] Supabase sin datos.');
      return false;
    }

    guardarCategorias(cats.data, subs.data);
    PRODUCTS = prods.data.map(aProducto);

    window.SITE_BANNER = (bannerRes.data && bannerRes.data.active) ? bannerRes.data : null;

    return true;
  } catch (err) {
    console.warn('[EBTOOLS] Supabase no disponible.', err);
    return false;
  }
}

/* Portada: lo que no viene con el catálogo. Las descripciones de todos son 50 KB: se piden recién cuando alguien busca. */
async function loadDescripciones() {
  const { data, error } = await getSupabase().from('products').select('id,descr').eq('active', true);
  if (error) throw error;
  const porId = new Map(data.map(d => [Number(d.id), d.descr]));
  PRODUCTS.forEach(p => { if (porId.has(p.id)) p.desc = sinMarca(porId.get(p.id)); });
}

/* Vista rápida: la descripción y las demás fotos del producto que se abrió. */
async function loadDetalle(p) {
  const { data, error } = await getSupabase().from('products').select('descr,images').eq('id', p.id).limit(1);
  if (error) throw error;
  if (data[0]) { p.desc = sinMarca(data[0].descr); p.images = links(data[0].images); }
}
