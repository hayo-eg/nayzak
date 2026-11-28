-- NAYZAK catalog + offers + free-text orders
create table if not exists public.nayzak_stores (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  kind text not null check (kind in ('restaurant','supermarket')),
  area text not null check (area in ('new_damietta','old_damietta','ras_el_bar')),
  lat double precision, lng double precision,
  address text,
  active boolean not null default true,
  created_at timestamptz not null default now()
);
create table if not exists public.nayzak_store_categories (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.nayzak_stores(id) on delete cascade,
  name text not null,
  sort integer not null default 0
);
create table if not exists public.nayzak_store_items (
  id uuid primary key default gen_random_uuid(),
  category_id uuid not null references public.nayzak_store_categories(id) on delete cascade,
  name text not null,
  price integer not null default 0,
  active boolean not null default true
);
create table if not exists public.nayzak_offers (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.nayzak_stores(id) on delete cascade,
  title text not null,
  starts_at timestamptz not null,
  ends_at timestamptz not null,
  active boolean not null default true,
  created_at timestamptz not null default now()
);
alter table public.nayzak_orders
  add column if not exists order_text text,
  add column if not exists items jsonb not null default '[]'::jsonb,
  add column if not exists items_total integer not null default 0,
  add column if not exists store_id uuid references public.nayzak_stores(id);

alter table public.nayzak_stores enable row level security;
alter table public.nayzak_store_categories enable row level security;
alter table public.nayzak_store_items enable row level security;
alter table public.nayzak_offers enable row level security;

create policy nayzak_stores_read on public.nayzak_stores for select to authenticated using (true);
create policy nayzak_stores_admin on public.nayzak_stores for all to authenticated using (public.nayzak_is_admin()) with check (public.nayzak_is_admin());
create policy nayzak_categories_read on public.nayzak_store_categories for select to authenticated using (true);
create policy nayzak_categories_admin on public.nayzak_store_categories for all to authenticated using (public.nayzak_is_admin()) with check (public.nayzak_is_admin());
create policy nayzak_items_read on public.nayzak_store_items for select to authenticated using (true);
create policy nayzak_items_admin on public.nayzak_store_items for all to authenticated using (public.nayzak_is_admin()) with check (public.nayzak_is_admin());
create policy nayzak_offers_read on public.nayzak_offers for select to authenticated using (true);
create policy nayzak_offers_admin on public.nayzak_offers for all to authenticated using (public.nayzak_is_admin()) with check (public.nayzak_is_admin());

-- clearly-labeled sample data for Mohamed to replace with real menus
insert into public.nayzak_stores (name, kind, area, lat, lng, address) values
  ('مطعم نموذج ١ (بيانات تجريبية)', 'restaurant', 'new_damietta', 31.4365, 31.6781, 'دمياط الجديدة - عنوان تجريبي'),
  ('مطعم نموذج ٢ (بيانات تجريبية)', 'restaurant', 'ras_el_bar', 31.5203, 31.8447, 'رأس البر - عنوان تجريبي'),
  ('سوبر ماركت نموذج (بيانات تجريبية)', 'supermarket', 'old_damietta', 31.4339, 31.8113, 'دمياط القديمة - عنوان تجريبي');
