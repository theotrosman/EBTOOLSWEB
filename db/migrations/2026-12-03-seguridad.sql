-- =====================================================================
--  EBTOOLS — MIGRACIÓN DE SEGURIDAD (2026-12-03)
--  Ejecutar UNA vez en: Supabase -> SQL Editor -> New query -> Run
--  Es idempotente: se puede volver a correr sin romper nada. NO borra datos.
--
--  Qué arregla:
--   1. Antes cualquier usuario "authenticated" podía editar/borrar el catálogo.
--      Si el registro público de Supabase estaba abierto, cualquiera podía
--      crearse una cuenta con la anon key (que es pública) y editar el sitio.
--      Ahora solo pueden escribir los emails cargados en la tabla `admins`.
--   2. Los productos ocultos (active = false) ya no se pueden leer desde afuera.
--   3. Analytics: el insert público solo acepta tipos de evento conocidos y
--      tamaños razonables (evita que alguien llene la tabla de basura).
--   4. Imágenes: solo el admin puede subir/reemplazar/borrar.
--
--  ADEMÁS (en el dashboard, no se puede por SQL):
--   Authentication -> Sign In / Providers -> desactivar "Allow new users to sign up".
-- =====================================================================

-- ---------- 1. Tabla de administradores ----------
create table if not exists admins (
  email      text primary key,
  created_at timestamptz not null default now()
);
alter table admins enable row level security;
-- Nadie la lee ni la edita desde el cliente (solo desde el SQL Editor).
drop policy if exists "admins self read" on admins;
create policy "admins self read" on admins for select to authenticated
  using (email = lower(auth.jwt() ->> 'email'));

insert into admins(email) values ('usuarioebtools@ebtools.com.ar')
on conflict (email) do nothing;

-- security definer: puede leer `admins` aunque RLS no lo permita al usuario.
create or replace function is_admin()
returns boolean
language sql stable security definer set search_path = public
as $$
  select exists (
    select 1 from admins where email = lower(coalesce(auth.jwt() ->> 'email', ''))
  );
$$;
revoke all on function is_admin() from public;
grant execute on function is_admin() to anon, authenticated;

-- ---------- 2. Catálogo: lectura pública, escritura solo admin ----------
do $$
declare t text;
begin
  foreach t in array array['categories', 'subcategories', 'banner'] loop
    if to_regclass('public.' || t) is not null then
      execute format('alter table %I enable row level security', t);
      execute format('drop policy if exists "auth write %s" on %I', t, t);
      execute format('drop policy if exists "admin write %s" on %I', t, t);
      execute format('create policy "admin write %s" on %I for all to authenticated using (is_admin()) with check (is_admin())', t, t);
    end if;
  end loop;
end $$;

-- banner: asegurar lectura pública (el sitio la necesita)
do $$
begin
  if to_regclass('public.banner') is not null then
    execute 'drop policy if exists "public read banner" on banner';
    execute 'create policy "public read banner" on banner for select using (true)';
  end if;
end $$;

-- productos: el público solo ve los activos; el admin ve todos
drop policy if exists "public read products" on products;
create policy "public read products" on products for select
  using (active or is_admin());
drop policy if exists "auth write products" on products;
drop policy if exists "admin write products" on products;
drop policy if exists "admin insert products" on products;
create policy "admin insert products" on products for insert to authenticated with check (is_admin());
drop policy if exists "admin update products" on products;
create policy "admin update products" on products for update to authenticated using (is_admin()) with check (is_admin());
drop policy if exists "admin delete products" on products;
create policy "admin delete products" on products for delete to authenticated using (is_admin());

-- ---------- 3. Analytics ----------
drop policy if exists "analytics public insert" on analytics_events;
create policy "analytics public insert"
  on analytics_events for insert to anon, authenticated
  with check (
    type in ('session_start', 'pageview', 'page_time', 'product_view', 'product_impression',
             'search', 'filter_category', 'filter_subcategory', 'load_more',
             'whatsapp_click', 'outbound_click', 'geo', 'consult_list')
    and coalesce(length(session_id), 0) <= 64
    and coalesce(length(visitor_id), 0) <= 64
    and coalesce(length(path), 0)       <= 120
    and coalesce(length(query), 0)      <= 200
    and pg_column_size(meta)            <= 4096
  );

drop policy if exists "analytics admin read" on analytics_events;
create policy "analytics admin read" on analytics_events for select to authenticated using (is_admin());
drop policy if exists "analytics admin delete" on analytics_events;
create policy "analytics admin delete" on analytics_events for delete to authenticated using (is_admin());

-- Limpia las IPs completas ya guardadas (deja 181.23.45.x) y saca el código postal.
update analytics_events
set meta = (meta - 'postal') || jsonb_build_object('ip',
      regexp_replace(meta ->> 'ip', '^(\d+\.\d+\.\d+)\.\d+$', '\1.x'))
where type = 'geo' and meta ? 'ip' and meta ->> 'ip' ~ '^\d+\.\d+\.\d+\.\d+$';

-- product_events (contador viejo de clicks): solo el admin lo lee.
do $$
begin
  if to_regclass('public.product_events') is not null then
    execute 'alter table product_events enable row level security';
    execute 'drop policy if exists "product_events admin read" on product_events';
    execute 'create policy "product_events admin read" on product_events for select to authenticated using (is_admin())';
    execute 'drop policy if exists "product_events public insert" on product_events';
    execute 'create policy "product_events public insert" on product_events for insert to anon, authenticated with check (true)';
  end if;
end $$;

-- ---------- 4. Storage de imágenes ----------
drop policy if exists "product images auth insert" on storage.objects;
create policy "product images auth insert" on storage.objects for insert to authenticated
  with check (bucket_id = 'product-images' and is_admin());
drop policy if exists "product images auth update" on storage.objects;
create policy "product images auth update" on storage.objects for update to authenticated
  using (bucket_id = 'product-images' and is_admin());
drop policy if exists "product images auth delete" on storage.objects;
create policy "product images auth delete" on storage.objects for delete to authenticated
  using (bucket_id = 'product-images' and is_admin());
