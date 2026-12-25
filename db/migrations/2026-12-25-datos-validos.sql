-- =====================================================================
--  EBTOOLS — DATOS VÁLIDOS (2026-12-25)
--  Ejecutar UNA vez en: Supabase -> SQL Editor -> New query -> Run
--  Se puede volver a correr. NO borra ni cambia nada de lo que ya está cargado: las reglas valen para lo que se guarde desde ahora.
--
--  El panel ya revisa lo que se escribe (js/seguro.js). Esto hace que la base tampoco acepte otra cosa,
--  aunque alguien le escriba sin pasar por el panel:
--   1. Links: solo https, sin comillas, espacios ni etiquetas.
--   2. Íconos: solo un dibujo SVG, sin scripts, eventos ni links.
--   3. Textos con un largo máximo y opciones que existen.
--   4. Fotos y videos: solo esos tipos de archivo, hasta 50 MB.
--   5. Se cierra product_events, el contador viejo: cualquiera podía escribir ahí y ya no lo usa nadie.
-- =====================================================================

create or replace function link_ok(u text)
returns boolean language sql immutable set search_path = '' as $$
  select u is null or u = '' or (length(u) <= 1000 and u ~ '^https://[^[:space:]"''<>\\]+$')
$$;

create or replace function links_ok(us text[])
returns boolean language sql immutable set search_path = '' as $$
  select coalesce(array_length(us, 1), 0) <= 60
     and coalesce((select bool_and(u is null or u = '' or (length(u) <= 1000 and u ~ '^https://[^[:space:]"''<>\\]+$')) from unnest(us) as u), true)
$$;

alter table categories drop constraint if exists categories_datos_ok;
alter table categories add constraint categories_datos_ok check (
  key ~ '^[a-z0-9-]{1,80}$'
  and length(label) between 1 and 80
  and (icon is null or icon = '' or (
    length(icon) <= 8000
    and icon ~* '^<svg[[:space:]>]'
    and icon !~* '<[[:space:]]*/?[[:space:]]*(script|style|foreignobject|iframe|object|embed|image|use|a|animate|set)[[:space:]/>]'
    and icon !~* '[[:space:]"''/]on[a-z]+[[:space:]]*='
    and icon !~* '(javascript|data)[[:space:]]*:'
  ))
) not valid;

alter table subcategories drop constraint if exists subcategories_datos_ok;
alter table subcategories add constraint subcategories_datos_ok check (
  key ~ '^[a-z0-9-]{1,80}$' and length(label) between 1 and 80
) not valid;

alter table products drop constraint if exists products_datos_ok;
alter table products add constraint products_datos_ok check (
  length(name) between 1 and 120
  and length(coalesce(short, '')) <= 300
  and length(coalesce(descr, '')) <= 8000
  and length(coalesce(badge, '')) <= 40
  and coalesce(availability, 'available') in ('available', 'out_of_stock', 'on_request')
  and coalesce(badge_color, 'green') in ('green', 'red', 'yellow', 'orange', 'blue', 'black')
  and link_ok(img) and links_ok(images) and links_ok(videos)
) not valid;

alter table banner drop constraint if exists banner_datos_ok;
alter table banner add constraint banner_datos_ok check (length(coalesce(text, '')) <= 300) not valid;

update storage.buckets
set file_size_limit = 52428800,
    allowed_mime_types = array['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'image/avif', 'video/mp4', 'video/webm', 'video/quicktime']
where id = 'product-images';

do $$
begin
  if to_regclass('public.product_events') is not null then
    execute 'alter table product_events enable row level security';
    execute 'drop policy if exists "product_events public insert" on product_events';
  end if;
end $$;

-- Tiene que devolver 4 renglones.
select conrelid::regclass as tabla, conname as regla from pg_constraint where conname like '%\_datos\_ok' order by 1;
