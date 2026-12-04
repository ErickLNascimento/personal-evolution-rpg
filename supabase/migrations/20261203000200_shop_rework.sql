-- Rework do Mercado Arcano (Loja):
--   · Feature flag `feature_shop_collection` (começa desligada = 0): controla a coleção expandida
--     de cosméticos (novas auras, vestes, cabelos e o novo espaço `eyes`) e os Títulos de Honra
--     compráveis com Cristais (`buy_shop_title`).
--   · Com a flag desligada, comprar qualquer cosmético `collection = true` ou chamar
--     `buy_shop_title` recusa com `PR050`; os 13 cosméticos originais continuam funcionando.

insert into public.app_settings (key, value)
values ('feature_shop_collection', 0)
on conflict (key) do nothing;

-- 1. Expansão de `public.cosmetic_catalog` (novo slot `eyes` + coluna `collection`):
alter table public.cosmetic_catalog
  add column if not exists collection boolean not null default false;

alter table public.cosmetic_catalog drop constraint if exists cosmetic_catalog_slot_check;
alter table public.cosmetic_catalog add constraint cosmetic_catalog_slot_check
  check (slot in ('aura', 'outfit', 'hairColor', 'eyes'));

insert into public.cosmetic_catalog (id, slot, price, collection) values
  ('loja-cabelo-lavanda', 'hairColor', 140, true),
  ('loja-cabelo-solar', 'hairColor', 180, true),
  ('loja-olhos-glacial', 'eyes', 130, true),
  ('loja-olhos-vibora', 'eyes', 150, true),
  ('loja-olhos-rosa', 'eyes', 190, true),
  ('loja-roupa-jade', 'outfit', 160, true),
  ('loja-roupa-crepusculo', 'outfit', 180, true),
  ('loja-roupa-draconica', 'outfit', 240, true),
  ('loja-aura-astral', 'aura', 280, true),
  ('loja-aura-fenix', 'aura', 350, true),
  ('loja-aura-celestial', 'aura', 450, true)
on conflict (id) do update
  set slot = excluded.slot, price = excluded.price, collection = excluded.collection;

-- Atualiza `buy_cosmetic__impl` para exigir `feature_shop_collection` nos itens da coleção nova:
create or replace function public.buy_cosmetic__impl(p_item_id text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_item public.cosmetic_catalog%rowtype;
  v_balance integer;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  select * into v_item from public.cosmetic_catalog where id = p_item_id;
  if not found then
    raise exception 'Item não encontrado' using errcode = 'P0002';
  end if;
  if v_item.collection then
    perform public.require_feature('feature_shop_collection');
  end if;

  perform pg_advisory_xact_lock(hashtext(v_user::text || ':coins'));
  if exists (select 1 from public.user_cosmetics where user_id = v_user and item_id = p_item_id) then
    raise exception 'Você já possui este item' using errcode = 'PR002';
  end if;
  select coalesce(sum(amount), 0) into v_balance from public.coin_transactions where user_id = v_user;
  if v_balance < v_item.price then
    raise exception 'Cristais insuficientes' using errcode = 'PR004';
  end if;

  insert into public.user_cosmetics (user_id, item_id) values (v_user, p_item_id);
  insert into public.coin_transactions (user_id, amount, source_type, item_id, local_date, idempotency_key)
  values (v_user, -v_item.price, 'purchase', p_item_id, public.user_today(v_user),
          'purchase:' || v_user::text || ':' || p_item_id);

  return jsonb_build_object('item', p_item_id, 'coin_balance', v_balance - v_item.price);
end;
$$;

revoke execute on function public.buy_cosmetic__impl(text) from public, anon, authenticated;

-- 2. Títulos de Honra compráveis no Mercado Arcano (`kind = 'shop'` em `public.title_catalog`):
alter table public.title_catalog
  add column if not exists price integer check (price is null or price > 0);

alter table public.title_catalog drop constraint if exists title_catalog_kind_check;
alter table public.title_catalog add constraint title_catalog_kind_check
  check (kind in ('level', 'achievement', 'secret', 'objective', 'shop'));

insert into public.title_catalog (id, kind, rarity, min_level, category, price) values
  ('loja-titulo-errante', 'shop', 'raro', null, null, 180),
  ('loja-titulo-alquimista', 'shop', 'epico', null, null, 260),
  ('loja-titulo-mecenas', 'shop', 'epico', null, null, 320),
  ('loja-titulo-soberano', 'shop', 'lendario', null, null, 480)
on conflict (id) do update
  set kind = excluded.kind, rarity = excluded.rarity, price = excluded.price;

create or replace function public.buy_shop_title(p_title_id text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_title public.title_catalog%rowtype;
  v_balance integer;
begin
  perform public.require_feature('feature_shop', 1);
  perform public.require_feature('feature_shop_collection');

  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  select * into v_title from public.title_catalog where id = p_title_id and kind = 'shop';
  if not found or v_title.price is null then
    raise exception 'Título não encontrado na Loja' using errcode = 'P0002';
  end if;

  perform pg_advisory_xact_lock(hashtext(v_user::text || ':coins'));
  if exists (select 1 from public.user_titles where user_id = v_user and title_id = p_title_id) then
    raise exception 'Você já possui este título' using errcode = 'PR002';
  end if;
  select coalesce(sum(amount), 0) into v_balance from public.coin_transactions where user_id = v_user;
  if v_balance < v_title.price then
    raise exception 'Cristais insuficientes' using errcode = 'PR004';
  end if;

  insert into public.user_titles (user_id, title_id) values (v_user, p_title_id);
  insert into public.coin_transactions (user_id, amount, source_type, item_id, local_date, idempotency_key)
  values (v_user, -v_title.price, 'purchase', p_title_id, public.user_today(v_user),
          'purchase:title:' || v_user::text || ':' || p_title_id);

  return jsonb_build_object('title', p_title_id, 'coin_balance', v_balance - v_title.price);
end;
$$;

revoke execute on function public.buy_shop_title(text) from public, anon;
grant execute on function public.buy_shop_title(text) to authenticated;
