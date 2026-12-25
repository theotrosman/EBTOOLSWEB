/* ===== EBTOOLS — SUPABASE DATA LAYER =====
   Inicializa el cliente Supabase y carga categorías, subcategorías y
   productos desde la base. Todo pasa por js/seguro.js antes de usarse.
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

/* Trae el catálogo. Devuelve true si cargó y false si la base no respondió. */
async function loadDataFromSupabase() {
  const sb = getSupabase();
  if (!sb) return false;

  try {
    const [cats, subs, prods, bannerRes] = await Promise.all([
      sb.from('categories').select('*').order('sort', { ascending: true }),
      sb.from('subcategories').select('*').order('sort', { ascending: true }),
      sb.from('products').select('*').eq('active', true).order('sort', { ascending: true }),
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

    const links = v => (Array.isArray(v) ? v : []).map(Seguro.url).filter(Boolean);
    const claves = v => (Array.isArray(v) ? v : []).filter(Seguro.clave);
    CATEGORIES = cats.data.filter(c => Seguro.clave(c.key)).map(c => ({ key: c.key, label: c.label, icon: Seguro.svg(c.icon) }));
    SUBCATEGORIES = subs.data.filter(s => Seguro.clave(s.key)).map(s => ({ key: s.key, cat: s.cat, label: s.label }));
    PRODUCTS = prods.data.map(p => ({
      id: Number(p.id), name: p.name || '', slug: p.slug,
      cats: claves(p.cats), subcats: claves(p.subcats),
      img: Seguro.url(p.img), short: p.short || '', desc: p.descr || '',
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
    }));

    window.SITE_BANNER = (bannerRes.data && bannerRes.data.active) ? bannerRes.data : null;

    return true;
  } catch (err) {
    console.warn('[EBTOOLS] Supabase no disponible.', err);
    return false;
  }
}
