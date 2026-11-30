-- NAYZAK (نيزك) schema: delivery-riders platform, shares Supabase project with Hayo.
-- All objects nayzak_-prefixed. Run via management query endpoint.

create table if not exists public.nayzak_profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  name text not null default 'مستخدم',
  login_id text,
  phone text,
  role text not null default 'customer' check (role in ('customer','shop','rider','admin')),
  active boolean not null default true,
  created_at timestamptz not null default now()
);

create table if not exists public.nayzak_rider_kyc (
  rider_id uuid primary key references public.nayzak_profiles(id) on delete cascade,
  from_place text,
  plate text,
  id_path text,
  face_path text,
  bike_path text,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  submitted_at timestamptz not null default now(),
  reviewed_at timestamptz
);

create table if not exists public.nayzak_rider_profiles (
  rider_id uuid primary key references public.nayzak_profiles(id) on delete cascade,
  bio text not null default '',
  years smallint,
  areas text not null default '',
  vehicle_note text not null default '',
  updated_at timestamptz not null default now()
);

create table if not exists public.nayzak_orders (
  id text primary key,
  customer_id uuid not null references public.nayzak_profiles(id),
  rider_id uuid references public.nayzak_profiles(id),
  origin_lat double precision not null,
  origin_lng double precision not null,
  origin_label text,
  dest_lat double precision not null,
  dest_lng double precision not null,
  dest_label text,
  size_key text not null default 'small' check (size_key in ('small','medium','large')),
  item_desc text not null default 'طرد',
  payment text not null default 'cash' check (payment in ('cash','wallet')),
  price integer not null default 0,
  distance integer not null default 0,
  status text not null default 'requested' check (status in ('pending_payment','requested','assigned','in_transit','delivered','cancelled')),
  earning integer,
  rating smallint,
  created_at timestamptz not null default now(),
  delivered_at timestamptz,
  commission_pct integer not null default 0,
  commission_amount integer not null default 0,
  commission_status text not null default 'none',
  commission_channel text,
  commission_ref text,
  commission_proof_path text,
  commission_confirmed_at timestamptz
);

create table if not exists public.nayzak_order_secrets (
  order_id text primary key references public.nayzak_orders(id) on delete cascade,
  otp text not null,
  attempts integer not null default 0
);

create table if not exists public.nayzak_messages (
  id bigint generated always as identity primary key,
  order_id text not null references public.nayzak_orders(id) on delete cascade,
  sender_id uuid,
  body text not null,
  created_at timestamptz not null default now()
);

create table if not exists public.nayzak_rider_locations (
  order_id text primary key references public.nayzak_orders(id) on delete cascade,
  rider_id uuid not null,
  lat double precision not null,
  lng double precision not null,
  heading real,
  speed real,
  updated_at timestamptz not null default now()
);

create table if not exists public.nayzak_settings (
  key text primary key,
  value text not null default ''
);

insert into public.nayzak_settings(key, value) values
  ('commission_pct','10'),
  ('instapay_number','قريباً'),
  ('vodafone_cash_number','قريباً')
on conflict (key) do nothing;

alter table public.nayzak_profiles enable row level security;
alter table public.nayzak_rider_kyc enable row level security;
alter table public.nayzak_rider_profiles enable row level security;
alter table public.nayzak_orders enable row level security;
alter table public.nayzak_order_secrets enable row level security;
alter table public.nayzak_messages enable row level security;
alter table public.nayzak_rider_locations enable row level security;
alter table public.nayzak_settings enable row level security;

create or replace function public.nayzak_is_admin()
returns boolean language sql stable security definer set search_path to 'public' as $$
  select exists (select 1 from nayzak_profiles where id = auth.uid() and role = 'admin' and active);
$$;

create or replace function public.nayzak_is_active_user()
returns boolean language sql stable security definer set search_path to 'public' as $$
  select exists (select 1 from nayzak_profiles where id = auth.uid() and active);
$$;

create or replace function public.nayzak_is_approved_rider()
returns boolean language sql stable security definer set search_path to 'public' as $$
  select exists (
    select 1 from nayzak_profiles p join nayzak_rider_kyc k on k.rider_id = p.id
    where p.id = auth.uid() and p.role = 'rider' and p.active and k.status = 'approved'
  );
$$;

create or replace function public.nayzak_handle_new_user()
returns trigger language plpgsql security definer set search_path to 'public' as $$
declare r text;
begin
  r := case new.raw_user_meta_data->>'role'
         when 'rider' then 'rider'
         when 'shop' then 'shop'
         else 'customer' end;
  insert into public.nayzak_profiles (id, name, login_id, phone, role)
  values (
    new.id,
    left(coalesce(nullif(trim(new.raw_user_meta_data->>'name'), ''), 'مستخدم'), 60),
    left(coalesce(new.raw_user_meta_data->>'login_id', new.email), 120),
    left(new.raw_user_meta_data->>'phone', 20),
    r
  ) on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists nayzak_on_auth_user_created on auth.users;
create trigger nayzak_on_auth_user_created
  after insert on auth.users
  for each row execute function public.nayzak_handle_new_user();

create or replace function public.nayzak_orders_before_insert()
returns trigger language plpgsql security definer set search_path to 'public' as $$
declare
  lat1 double precision; lon1 double precision; lat2 double precision; lon2 double precision;
  a double precision; km integer; base int; perkm int; p numeric; nid text; tries int := 0;
begin
  if new.origin_lat is null or new.origin_lng is null
     or new.origin_lat not between -90 and 90 or new.origin_lng not between -180 and 180 then
    raise exception 'موقع الاستلام غير صحيح';
  end if;
  if new.dest_lat is null or new.dest_lng is null
     or new.dest_lat not between -90 and 90 or new.dest_lng not between -180 and 180 then
    raise exception 'موقع التسليم غير صحيح';
  end if;
  new.origin_label := left(coalesce(nullif(trim(new.origin_label), ''), 'نقطة الاستلام'), 120);
  new.dest_label := left(coalesce(nullif(trim(new.dest_label), ''), 'نقطة التسليم'), 120);
  new.item_desc := left(coalesce(nullif(trim(new.item_desc), ''), 'طرد'), 160);

  lat1 := new.origin_lat; lon1 := new.origin_lng; lat2 := new.dest_lat; lon2 := new.dest_lng;
  a := sin(radians(lat2 - lat1)/2)^2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1)/2)^2;
  km := greatest(2, round(6371 * 2 * atan2(sqrt(a), sqrt(1 - a)) * 1.25));

  select b, k into base, perkm from (values
    ('small',15,5),('medium',25,6),('large',40,8)) v(t,b,k)
    where t = new.size_key;
  if base is null then raise exception 'حجم الطرد غير صحيح'; end if;
  p := base + km * perkm;
  new.price := (round(p / 5) * 5)::int;
  new.distance := km;

  new.status := 'requested'; new.rider_id := null; new.earning := null; new.rating := null;
  new.delivered_at := null; new.created_at := now();

  loop
    nid := 'NZ-' || (1000 + floor(random() * 9000))::int;
    exit when not exists (select 1 from nayzak_orders where id = nid);
    tries := tries + 1;
    if tries > 50 then raise exception 'تعذر إنشاء رقم الطلب، حاول مرة أخرى'; end if;
  end loop;
  new.id := nid;
  return new;
end;
$$;

create or replace function public.nayzak_orders_cash()
returns trigger language plpgsql security definer set search_path to 'public' as $$
declare pct int;
begin
  if new.payment = 'cash' then
    select coalesce(nullif(value,'')::int,10) into pct from nayzak_settings where key='commission_pct';
    pct := greatest(0, least(50, coalesce(pct,10)));
    new.commission_pct := pct;
    new.commission_amount := round(new.price * pct / 100.0)::int;
    new.commission_status := 'awaiting_proof';
    new.status := 'pending_payment';
  else
    new.commission_pct := 0; new.commission_amount := 0; new.commission_status := 'none';
  end if;
  new.commission_channel := null; new.commission_ref := null; new.commission_proof_path := null; new.commission_confirmed_at := null;
  return new;
end;
$$;

create or replace function public.nayzak_orders_after_insert()
returns trigger language plpgsql security definer set search_path to 'public' as $$
begin
  insert into nayzak_order_secrets (order_id, otp)
  values (new.id, lpad((floor(random() * 10000))::int::text, 4, '0'));
  return new;
end;
$$;

drop trigger if exists nayzak_orders_before_insert on public.nayzak_orders;
create trigger nayzak_orders_before_insert before insert on public.nayzak_orders
  for each row execute function public.nayzak_orders_before_insert();
drop trigger if exists nayzak_orders_cash on public.nayzak_orders;
create trigger nayzak_orders_cash before insert on public.nayzak_orders
  for each row execute function public.nayzak_orders_cash();
drop trigger if exists nayzak_orders_after_insert on public.nayzak_orders;
create trigger nayzak_orders_after_insert after insert on public.nayzak_orders
  for each row execute function public.nayzak_orders_after_insert();

create or replace function public.nayzak_clear_location_on_finish()
returns trigger language plpgsql security definer set search_path to 'public' as $$
begin
  if new.status in ('delivered','cancelled') then delete from nayzak_rider_locations where order_id = new.id; end if;
  return new;
end;
$$;
drop trigger if exists nayzak_clear_location on public.nayzak_orders;
create trigger nayzak_clear_location after update of status on public.nayzak_orders
  for each row execute function public.nayzak_clear_location_on_finish();

create or replace function public.nayzak_accept_order(p_id text)
returns void language plpgsql security definer set search_path to 'public' as $$
declare n int;
begin
  if not nayzak_is_approved_rider() then raise exception 'حسابك قيد مراجعة الوثائق. لا يمكنك قبول طلبات قبل اعتماد الإدارة.'; end if;
  if exists (select 1 from nayzak_orders where rider_id = auth.uid() and status in ('assigned','in_transit')) then
    raise exception 'أنجز رحلتك الحالية أولاً قبل قبول طلب جديد.';
  end if;
  update nayzak_orders set status = 'assigned', rider_id = auth.uid() where id = p_id and status = 'requested';
  get diagnostics n = row_count;
  if n = 0 then raise exception 'هذا الطلب لم يعد متاحاً.'; end if;
  insert into nayzak_messages(order_id, sender_id, body) values (p_id, null, 'تم قبول الطلب. اتفقوا هنا على تفاصيل الطرد ومكان الاستلام.');
end;
$$;

create or replace function public.nayzak_start_trip(p_id text)
returns void language plpgsql security definer set search_path to 'public' as $$
declare n int;
begin
  update nayzak_orders set status = 'in_transit'
   where id = p_id and rider_id = auth.uid() and status = 'assigned';
  get diagnostics n = row_count;
  if n = 0 then raise exception 'لا يمكن بدء الرحلة الآن'; end if;
end;
$$;

create or replace function public.nayzak_confirm_delivery(p_id text, p_code text)
returns void language plpgsql security definer set search_path to 'public' as $$
declare s nayzak_orders; sec nayzak_order_secrets;
begin
  select * into s from nayzak_orders where id = p_id and rider_id = auth.uid() and status = 'in_transit' for update;
  if not found then raise exception 'هذه الرحلة غير متاحة للتسليم'; end if;
  select * into sec from nayzak_order_secrets where order_id = p_id for update;
  if sec.attempts >= 5 then raise exception 'تم تجاوز عدد المحاولات. تواصل مع الإدارة.'; end if;
  if sec.otp <> trim(coalesce(p_code, '')) then
    update nayzak_order_secrets set attempts = attempts + 1 where order_id = p_id;
    raise exception 'رمز التسليم غير صحيح. اطلب الرمز من المستلم.';
  end if;
  update nayzak_orders set status = 'delivered', delivered_at = now(), earning = greatest(0, price - coalesce(commission_amount, 0)) where id = p_id;
end;
$$;

create or replace function public.nayzak_cancel_order(p_id text)
returns void language plpgsql security definer set search_path to 'public' as $$
declare n int;
begin
  update nayzak_orders set status = 'cancelled'
   where id = p_id and customer_id = auth.uid() and status in ('pending_payment','requested','assigned');
  get diagnostics n = row_count;
  if n = 0 then raise exception 'لا يمكن إلغاء هذا الطلب الآن'; end if;
end;
$$;

create or replace function public.nayzak_rate_order(p_id text, p_stars integer)
returns void language plpgsql security definer set search_path to 'public' as $$
declare n int;
begin
  if p_stars not between 1 and 5 then raise exception 'التقييم من 1 إلى 5'; end if;
  update nayzak_orders set rating = p_stars
   where id = p_id and customer_id = auth.uid() and status = 'delivered' and rating is null;
  get diagnostics n = row_count;
  if n = 0 then raise exception 'لا يمكن تقييم هذا الطلب'; end if;
end;
$$;

create or replace function public.nayzak_send_message(p_id text, p_body text)
returns void language plpgsql security definer set search_path to 'public' as $$
declare b text := btrim(coalesce(p_body,''));
begin
  if b = '' then raise exception 'اكتب رسالة أولاً.'; end if;
  if char_length(b) > 1000 then raise exception 'الرسالة طويلة جداً.'; end if;
  if not exists (select 1 from nayzak_orders s where s.id = p_id and s.rider_id is not null
      and (s.customer_id = auth.uid() or s.rider_id = auth.uid()) and s.status in ('assigned','in_transit')) then
    raise exception 'المحادثة متاحة فقط أثناء الرحلة بين العميل والطيار.';
  end if;
  insert into nayzak_messages(order_id, sender_id, body) values (p_id, auth.uid(), b);
end;
$$;

create or replace function public.nayzak_update_location(p_id text, p_lat double precision, p_lng double precision, p_heading real default null, p_speed real default null)
returns void language plpgsql security definer set search_path to 'public' as $$
begin
  if p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'إحداثيات غير صحيحة.'; end if;
  if not exists (select 1 from nayzak_orders s where s.id = p_id and s.rider_id = auth.uid() and s.status in ('assigned','in_transit')) then
    raise exception 'لا توجد رحلة جارية لمشاركة الموقع.';
  end if;
  insert into nayzak_rider_locations(order_id, rider_id, lat, lng, heading, speed, updated_at)
  values (p_id, auth.uid(), p_lat, p_lng, p_heading, p_speed, now())
  on conflict (order_id) do update set lat = excluded.lat, lng = excluded.lng, heading = excluded.heading, speed = excluded.speed, updated_at = now();
end;
$$;

create or replace function public.nayzak_rider_stats(p_rider uuid)
returns json language plpgsql security definer set search_path to 'public' as $$
begin
  if not (p_rider = auth.uid() or nayzak_is_admin() or exists (select 1 from nayzak_orders s where s.rider_id = p_rider and s.customer_id = auth.uid())) then
    raise exception 'غير مسموح.';
  end if;
  return (select json_build_object('trips', count(*) filter (where status = 'delivered'),
                                   'rating', round(avg(rating) filter (where rating is not null)::numeric, 1))
          from nayzak_orders where rider_id = p_rider);
end;
$$;

create or replace function public.nayzak_save_rider_profile(p_bio text, p_years integer, p_areas text, p_vehicle text)
returns void language plpgsql security definer set search_path to 'public' as $$
begin
  if not exists (select 1 from nayzak_profiles p where p.id = auth.uid() and p.role in ('rider','admin') and p.active) then
    raise exception 'هذه الصفحة للطيارين فقط.';
  end if;
  if char_length(coalesce(p_bio,'')) > 600 then raise exception 'النبذة أطول من 600 حرف.'; end if;
  if p_years is not null and p_years not between 0 and 60 then raise exception 'سنوات الخبرة غير صحيحة.'; end if;
  insert into nayzak_rider_profiles(rider_id, bio, years, areas, vehicle_note, updated_at)
  values (auth.uid(), btrim(coalesce(p_bio,'')), p_years, left(btrim(coalesce(p_areas,'')),120), left(btrim(coalesce(p_vehicle,'')),200), now())
  on conflict (rider_id) do update set bio = excluded.bio, years = excluded.years, areas = excluded.areas, vehicle_note = excluded.vehicle_note, updated_at = now();
end;
$$;

create or replace function public.nayzak_submit_commission_proof(p_id text, p_channel text, p_path text, p_ref text)
returns void language plpgsql security definer set search_path to 'public' as $$
declare n int;
begin
  if p_channel not in ('instapay','vodafone') then raise exception 'اختار وسيلة التحويل'; end if;
  if p_path is null or split_part(p_path,'/',1) <> p_id then raise exception 'مسار الصورة غير صحيح'; end if;
  update nayzak_orders set commission_channel=p_channel, commission_proof_path=p_path, commission_ref=left(nullif(trim(coalesce(p_ref,'')),''),60), commission_status='proof_sent'
   where id=p_id and customer_id=auth.uid() and status='pending_payment' and commission_status in ('awaiting_proof','rejected');
  get diagnostics n = row_count;
  if n = 0 then raise exception 'لا يمكن إرسال إثبات التحويل الآن'; end if;
end;
$$;

create or replace function public.nayzak_admin_review_commission(p_id text, p_ok boolean)
returns void language plpgsql security definer set search_path to 'public' as $$
declare n int;
begin
  if not nayzak_is_admin() then raise exception 'غير مسموح'; end if;
  if p_ok then
    update nayzak_orders set commission_status='confirmed', commission_confirmed_at=now(), status='requested'
     where id=p_id and status='pending_payment' and commission_status='proof_sent';
  else
    update nayzak_orders set commission_status='rejected'
     where id=p_id and status='pending_payment' and commission_status='proof_sent';
  end if;
  get diagnostics n = row_count;
  if n = 0 then raise exception 'لا يوجد إثبات تحويل بانتظار المراجعة لهذا الطلب'; end if;
end;
$$;

create or replace function public.nayzak_admin_review_kyc(p_rider uuid, p_ok boolean)
returns void language plpgsql security definer set search_path to 'public' as $$
begin
  if not nayzak_is_admin() then raise exception 'غير مسموح'; end if;
  update nayzak_rider_kyc set status = case when p_ok then 'approved' else 'rejected' end, reviewed_at = now()
   where rider_id = p_rider;
end;
$$;

create or replace function public.nayzak_admin_set_role(p_login text, p_role text)
returns void language plpgsql security definer set search_path to 'public' as $$
declare n int;
begin
  if not nayzak_is_admin() then raise exception 'غير مسموح'; end if;
  if p_role not in ('customer','shop','admin') then raise exception 'دور غير صحيح'; end if;
  update nayzak_profiles set role = p_role
   where lower(login_id) = lower(trim(p_login)) and id <> auth.uid() and role <> 'rider';
  get diagnostics n = row_count;
  if n = 0 then raise exception 'لم يتم العثور على مستخدم مناسب بهذا الرقم/الإيميل (الطيارين لا يمكن ترقيتهم)'; end if;
end;
$$;

create or replace function public.nayzak_admin_set_active(p_user uuid, p_active boolean)
returns void language plpgsql security definer set search_path to 'public' as $$
begin
  if not nayzak_is_admin() then raise exception 'غير مسموح'; end if;
  if p_user = auth.uid() then raise exception 'لا يمكنك تعديل حسابك'; end if;
  if not p_active and exists (select 1 from nayzak_profiles where id = p_user and role = 'admin')
     and (select count(*) from nayzak_profiles where role = 'admin' and active) <= 1 then
    raise exception 'لا يمكن إيقاف آخر مدير نشط';
  end if;
  update nayzak_profiles set active = p_active where id = p_user;
end;
$$;

create or replace function public.nayzak_admin_set_settings(p_pct integer, p_instapay text, p_vodafone text)
returns void language plpgsql security definer set search_path to 'public' as $$
begin
  if not nayzak_is_admin() then raise exception 'غير مسموح'; end if;
  if p_pct is null or p_pct < 0 or p_pct > 50 then raise exception 'النسبة لازم تكون من 0 إلى 50'; end if;
  insert into nayzak_settings(key,value) values ('commission_pct',p_pct::text) on conflict (key) do update set value=excluded.value;
  insert into nayzak_settings(key,value) values ('instapay_number',left(coalesce(trim(p_instapay),''),80)) on conflict (key) do update set value=excluded.value;
  insert into nayzak_settings(key,value) values ('vodafone_cash_number',left(coalesce(trim(p_vodafone),''),80)) on conflict (key) do update set value=excluded.value;
end;
$$;

-- RLS policies
drop policy if exists nayzak_profiles_select on public.nayzak_profiles;
create policy nayzak_profiles_select on public.nayzak_profiles for select using (
  id = auth.uid() or nayzak_is_admin()
  or exists (select 1 from nayzak_orders s where (s.customer_id = auth.uid() and s.rider_id = nayzak_profiles.id) or (s.rider_id = auth.uid() and s.customer_id = nayzak_profiles.id))
);

drop policy if exists nayzak_kyc_insert on public.nayzak_rider_kyc;
create policy nayzak_kyc_insert on public.nayzak_rider_kyc for insert with check (
  rider_id = auth.uid() and status = 'pending'
  and exists (select 1 from nayzak_profiles p where p.id = auth.uid() and p.role = 'rider' and p.active)
);
drop policy if exists nayzak_kyc_select on public.nayzak_rider_kyc;
create policy nayzak_kyc_select on public.nayzak_rider_kyc for select using (
  rider_id = auth.uid() or nayzak_is_admin()
  or exists (select 1 from nayzak_orders s where s.customer_id = auth.uid() and s.rider_id = nayzak_rider_kyc.rider_id)
);

drop policy if exists nayzak_rider_profiles_select on public.nayzak_rider_profiles;
create policy nayzak_rider_profiles_select on public.nayzak_rider_profiles for select using (
  rider_id = auth.uid() or nayzak_is_admin()
  or exists (select 1 from nayzak_orders s where s.rider_id = nayzak_rider_profiles.rider_id and s.customer_id = auth.uid())
);

drop policy if exists nayzak_orders_insert on public.nayzak_orders;
create policy nayzak_orders_insert on public.nayzak_orders for insert with check (
  customer_id = auth.uid()
  and exists (select 1 from nayzak_profiles p where p.id = auth.uid() and p.role in ('customer','shop','admin') and p.active)
);
drop policy if exists nayzak_orders_select on public.nayzak_orders;
create policy nayzak_orders_select on public.nayzak_orders for select using (
  customer_id = auth.uid() or rider_id = auth.uid() or nayzak_is_admin()
  or (status = 'requested' and nayzak_is_approved_rider())
);

drop policy if exists nayzak_secrets_select on public.nayzak_order_secrets;
create policy nayzak_secrets_select on public.nayzak_order_secrets for select using (
  exists (select 1 from nayzak_orders s where s.id = nayzak_order_secrets.order_id and s.customer_id = auth.uid())
);

drop policy if exists nayzak_messages_select on public.nayzak_messages;
create policy nayzak_messages_select on public.nayzak_messages for select using (
  nayzak_is_admin()
  or exists (select 1 from nayzak_orders s where s.id = nayzak_messages.order_id and (s.customer_id = auth.uid() or s.rider_id = auth.uid()))
);

drop policy if exists nayzak_locations_select on public.nayzak_rider_locations;
create policy nayzak_locations_select on public.nayzak_rider_locations for select using (
  nayzak_is_admin()
  or exists (select 1 from nayzak_orders s where s.id = nayzak_rider_locations.order_id and (s.customer_id = auth.uid() or s.rider_id = auth.uid()))
);

drop policy if exists nayzak_settings_select on public.nayzak_settings;
create policy nayzak_settings_select on public.nayzak_settings for select using (true);

-- storage buckets (private)
insert into storage.buckets (id, name, public) values ('nayzak-kyc','nayzak-kyc', false) on conflict (id) do nothing;
insert into storage.buckets (id, name, public) values ('nayzak-proofs','nayzak-proofs', false) on conflict (id) do nothing;

drop policy if exists nayzak_kyc_upload on storage.objects;
create policy nayzak_kyc_upload on storage.objects for insert with check (
  bucket_id = 'nayzak-kyc' and (storage.foldername(name))[1] = auth.uid()::text
);
drop policy if exists nayzak_kyc_read on storage.objects;
create policy nayzak_kyc_read on storage.objects for select using (
  bucket_id = 'nayzak-kyc' and ((storage.foldername(name))[1] = auth.uid()::text or nayzak_is_admin())
);
drop policy if exists nayzak_proofs_upload on storage.objects;
create policy nayzak_proofs_upload on storage.objects for insert with check (
  bucket_id = 'nayzak-proofs'
  and exists (select 1 from nayzak_orders s where s.id = (storage.foldername(name))[1] and s.customer_id = auth.uid() and s.status = 'pending_payment')
);
drop policy if exists nayzak_proofs_read on storage.objects;
create policy nayzak_proofs_read on storage.objects for select using (
  bucket_id = 'nayzak-proofs'
  and (nayzak_is_admin() or exists (select 1 from nayzak_orders s where s.id = (storage.foldername(name))[1] and s.customer_id = auth.uid()))
);

-- backfill existing auth users into nayzak_profiles; Mohamed + Alaa become admins
insert into public.nayzak_profiles (id, name, login_id, phone, role)
select p.id, p.name, p.login_id, p.phone,
  case when p.id in ('cdf75a05-f178-4cc0-83bd-59409d24fe6c','a1f6f226-2ff2-439e-987f-26baf6ad4d91') then 'admin' else 'customer' end
from public.profiles p
on conflict (id) do nothing;
