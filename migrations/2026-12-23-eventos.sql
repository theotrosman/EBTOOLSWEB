-- =====================================================================
--  EBTOOLS — EVENTOS DE LA WEB (2026-12-23)
--  Ejecutar UNA vez en: Supabase -> SQL Editor -> New query -> Run
--  Se puede volver a correr sin romper nada. NO borra datos.
--
--  1. La regla de seguridad del 3/12 no conocía el evento 'mail_click' y la base lo rechazaba:
--     las entradas desde los mails no se contaban. Ahora entra.
--  2. Un visitante solo puede mandar eventos con forma de evento: identificadores comunes,
--     fecha de ahora y datos chicos.
-- =====================================================================
drop policy if exists "analytics public insert" on analytics_events;
create policy "analytics public insert"
  on analytics_events for insert to anon, authenticated
  with check (
    type in ('session_start', 'pageview', 'page_time', 'product_view', 'product_impression',
             'search', 'filter_category', 'filter_subcategory', 'load_more',
             'whatsapp_click', 'outbound_click', 'geo', 'consult_list', 'mail_click')
    and coalesce(session_id, '') ~ '^[A-Za-z0-9_-]{0,64}$'
    and coalesce(visitor_id, '') ~ '^[A-Za-z0-9_-]{0,64}$'
    and coalesce(length(path), 0)  <= 120
    and coalesce(length(query), 0) <= 200
    and jsonb_typeof(meta) = 'object'
    and pg_column_size(meta)       <= 4096
    and created_at between now() - interval '10 minutes' and now() + interval '10 minutes'
  );
