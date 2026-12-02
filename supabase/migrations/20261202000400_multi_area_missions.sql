-- Missões em mais de uma área da vida (ex.: Saúde e Bem-estar): feature_multi_area.
--   · A área principal continua vindo do objetivo (objectives.category). A missão pode ter até 2
--     áreas extras em habits.extra_areas (3 no total).
--   · Com a flag ligada, a missão conta em todas as suas áreas: XP cheio em cada atributo, missões
--     do caminho e Cristais extras do caminho, fraquezas dos chefes, emboscadas, missões em dupla e
--     o título Equilíbrio Perfeito.
--   · O app grava habits direto, sem RPC. Com a flag desligada, acrescentar área extra é recusado
--     (PR050) e as extras já salvas deixam de contar (tudo volta a ser como antes). Para ligar:
--       update public.app_settings set value = 1 where key = 'feature_multi_area';

insert into public.app_settings (key, value) values ('feature_multi_area', 0)
on conflict (key) do nothing;

alter table public.habits
  add column extra_areas text[] not null default '{}'
    check (cardinality(extra_areas) <= 2 and extra_areas <@ array[
      'health', 'career', 'finance', 'knowledge', 'productivity',
      'relationships', 'wellbeing', 'personal_growth'
    ]::text[]);

-- Áreas em que uma missão conta: a do objetivo (null = sem objetivo; quem chama decide se vira
-- Crescimento pessoal) mais as extras, sem repetir. Flag desligada: só a do objetivo.
create function public.mission_areas(p_category text, p_extra text[])
returns text[]
language sql
stable
set search_path = ''
as $$
  select array(
    select a from unnest(
      array[p_category]
      || case when public.feature_on('feature_multi_area') then coalesce(p_extra, '{}') else '{}'::text[] end
    ) with ordinality x(a, i)
    where a is not null
    group by a
    order by min(i))
$$;
revoke execute on function public.mission_areas(text, text[]) from public, anon;
grant execute on function public.mission_areas(text, text[]) to authenticated, service_role;

-- Normaliza as extras (sem repetir, sem a área do objetivo) e recusa acrescentar com a flag desligada.
create function public.habits_extra_areas_guard()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_primary text;
begin
  select o.category into v_primary from public.objectives o where o.id = new.objective_id;
  new.extra_areas := array(
    select a from unnest(coalesce(new.extra_areas, '{}')) with ordinality x(a, i)
    where a is distinct from v_primary
    group by a
    order by min(i));
  if (tg_op = 'INSERT' and cardinality(new.extra_areas) > 0)
     or (tg_op = 'UPDATE' and not (new.extra_areas <@ old.extra_areas)) then
    perform public.require_feature('feature_multi_area');
  end if;
  return new;
end;
$$;
create trigger habits_extra_areas_guard before insert or update of extra_areas, objective_id on public.habits
  for each row execute function public.habits_extra_areas_guard();
revoke execute on function public.habits_extra_areas_guard() from public, anon, authenticated;

-- ─────────────────────────────────────────────────────────────
-- Atributos: o XP da missão entra cheio em cada área dela.
-- ─────────────────────────────────────────────────────────────
create or replace function public.my_attribute_xp()
returns table (category text, xp integer)
language sql
stable
security invoker
set search_path = ''
as $$
  select a.area as category, sum(t.amount)::integer as xp
  from public.habit_logs l
  join public.xp_transactions t on t.source_type = 'habit' and t.source_id = l.id
  join public.habits h on h.id = l.habit_id
  left join public.objectives o on o.id = h.objective_id
  cross join lateral unnest(public.mission_areas(coalesce(o.category, 'personal_growth'), h.extra_areas)) a(area)
  where l.user_id = (select auth.uid())
  group by 1;
$$;

-- ─────────────────────────────────────────────────────────────
-- Caminho do herói: a missão conta se qualquer área dela for do caminho.
-- ─────────────────────────────────────────────────────────────
create or replace function public.area_missions(p_user_id uuid, p_areas text[])
returns integer
language sql
stable
set search_path = ''
as $$
  select count(*)::integer
  from public.habit_logs l
  join public.habits h on h.id = l.habit_id
  left join public.objectives o on o.id = h.objective_id
  where l.user_id = p_user_id
    and public.mission_areas(coalesce(o.category, 'personal_growth'), h.extra_areas) && p_areas;
$$;

-- ─────────────────────────────────────────────────────────────
-- Títulos: Equilíbrio Perfeito conta todas as áreas das missões do dia.
-- ─────────────────────────────────────────────────────────────
create or replace function public.grant_titles(p_user_id uuid, p_local_date date, p_perfect_now boolean)
returns text[]
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_tz text;
  v_candidates text[] := '{}';
  v_granted text[];
  v_logs integer;
  v_previous date;
begin
  select timezone into v_tz from public.profiles where id = p_user_id;
  select count(*) into v_logs from public.habit_logs where user_id = p_user_id;

  if v_logs >= 1 then v_candidates := array_append(v_candidates, 'primeiro-passo'); end if;
  if v_logs >= 100 then v_candidates := array_append(v_candidates, 'centuriao'); end if;

  if (select count(*) from public.habit_logs l
      where l.user_id = p_user_id
        and (l.created_at at time zone v_tz)::date = l.local_date
        and extract(hour from l.created_at at time zone v_tz) < 8) >= 10 then
    v_candidates := array_append(v_candidates, 'mestre-das-manhas');
  end if;

  -- 1.000 Cristais ganhos no total (compras e devoluções não contam; estornos sim)
  if (select coalesce(sum(amount), 0) from public.coin_transactions
      where user_id = p_user_id and source_type not in ('purchase', 'refund')) >= 1000 then
    v_candidates := array_append(v_candidates, 'lorde-dos-cristais');
  end if;

  if (select count(*) from (
        select local_date from public.xp_transactions
        where user_id = p_user_id
          and (source_type = 'perfect_day' or (source_type = 'reversal' and idempotency_key like 'reversal:perfect-day:%'))
        group by local_date having sum(amount) > 0) d) >= 30 then
    v_candidates := array_append(v_candidates, 'inabalavel');
  end if;

  if p_perfect_now then
    select max(local_date) into v_previous from public.habit_logs
    where user_id = p_user_id and local_date < p_local_date;
    if v_previous is not null and v_previous <= p_local_date - 8 then
      v_candidates := array_append(v_candidates, 'fenix');
    end if;

    if (select count(distinct a.area)
        from public.habit_logs l
        join public.habits h on h.id = l.habit_id
        left join public.objectives o on o.id = h.objective_id
        cross join lateral unnest(public.mission_areas(coalesce(o.category, 'personal_growth'), h.extra_areas)) a(area)
        where l.user_id = p_user_id and l.local_date = p_local_date) >= 4 then
      v_candidates := array_append(v_candidates, 'equilibrio-perfeito');
    end if;
  end if;

  with ins as (
    insert into public.user_titles (user_id, title_id)
    select p_user_id, t from unnest(v_candidates) t
    on conflict do nothing
    returning title_id
  )
  select coalesce(array_agg(title_id), '{}') into v_granted from ins;
  return v_granted;
end;
$$;

-- ─────────────────────────────────────────────────────────────
-- log_habit: igual ao anterior; Cristais extras do caminho se qualquer área da missão for dele.
-- ─────────────────────────────────────────────────────────────
create or replace function public.log_habit(
  p_habit_id uuid,
  p_local_date date,
  p_qty numeric default null
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_today date;
  v_tz text;
  v_habit public.habits%rowtype;
  v_perks record;
  v_log_id uuid;
  v_xp integer := 0;
  v_flash_xp integer := 0;
  v_bonus integer := 0;
  v_occurrence integer;
  v_total_before integer;
  v_total_after integer;
  v_category text;
  v_coin integer := 0;
  v_coins_awarded integer := 0;
  v_amount integer;
  v_lvl integer;
  v_titles text[] := '{}';
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;

  select * into v_habit from public.habits where id = p_habit_id and user_id = v_user;
  if not found then
    raise exception 'Hábito não encontrado' using errcode = 'P0002';
  end if;

  v_today := public.user_today(v_user);
  if p_local_date > v_today or p_local_date < v_today - 1 then
    raise exception 'Só é possível registrar hoje ou ontem' using errcode = '22023';
  end if;

  if p_local_date < v_habit.start_date
     or (v_habit.archived_on is not null and p_local_date > v_habit.archived_on)
     or not (extract(dow from p_local_date)::smallint = any (v_habit.schedule_days)) then
    raise exception 'Hábito não agendado para esta data' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtext(v_user::text || p_local_date::text));

  select coalesce(sum(amount), 0) into v_total_before from public.xp_transactions where user_id = v_user;

  insert into public.habit_logs (user_id, habit_id, local_date, qty)
  values (v_user, p_habit_id, p_local_date, p_qty)
  on conflict (habit_id, local_date) do nothing
  returning id into v_log_id;

  if v_log_id is not null then
    -- ── XP ──
    select amount into v_xp from public.xp_rules where key = 'habit_' || v_habit.difficulty::text;

    insert into public.xp_transactions (user_id, amount, source_type, source_id, local_date, idempotency_key)
    values (v_user, v_xp, 'habit', v_log_id, p_local_date, 'habit-log:' || v_log_id::text);

    -- ── Missão relâmpago: hoje, dentro do prazo ──
    if p_local_date = v_today and exists (
         select 1 from public.flash_missions f
         where f.user_id = v_user and f.local_date = v_today and f.habit_id = p_habit_id and now() <= f.deadline) then
      select ceil(v_xp * amount / 100.0)::integer into v_flash_xp from public.xp_rules where key = 'flash_bonus_pct';
      v_flash_xp := coalesce(v_flash_xp, 0);
      if v_flash_xp > 0 then
        insert into public.xp_transactions (user_id, amount, source_type, source_id, local_date, idempotency_key)
        values (v_user, v_flash_xp, 'flash', v_log_id, p_local_date, 'flash:' || v_log_id::text);
      end if;
      select amount into v_amount from public.coin_rules where key = 'coin_flash';
      if coalesce(v_amount, 0) > 0 then
        insert into public.coin_transactions (user_id, amount, source_type, source_id, local_date, idempotency_key)
        values (v_user, v_amount, 'flash', v_log_id, p_local_date, 'coins:flash:' || v_log_id::text);
        v_coins_awarded := v_coins_awarded + v_amount;
      end if;
    end if;

    if public.pending_scheduled_count(v_user, p_local_date) = 0
       and public.perfect_day_net(v_user, p_local_date) = 0 then
      select amount into v_bonus from public.xp_rules where key = 'perfect_day_bonus';
      if v_bonus > 0 then
        select count(*) + 1 into v_occurrence
        from public.xp_transactions
        where user_id = v_user and local_date = p_local_date and source_type = 'perfect_day';

        insert into public.xp_transactions (user_id, amount, source_type, local_date, idempotency_key)
        values (
          v_user, v_bonus, 'perfect_day', p_local_date,
          'perfect-day:' || v_user::text || ':' || p_local_date::text || ':' || v_occurrence::text
        );
      end if;
    end if;

    -- ── Cristais da missão (caminho e estágio do herói) ──
    select * into v_perks from public.hero_perks(v_user);
    select timezone into v_tz from public.profiles where id = v_user;
    select o.category into v_category from public.objectives o where o.id = v_habit.objective_id;

    select amount into v_coin from public.coin_rules where key = 'coin_' || v_habit.difficulty::text;
    v_coin := coalesce(v_coin, 0);
    if p_local_date < v_today and not v_perks.yesterday_full then
      v_coin := ceil(v_coin / 2.0)::integer;
    end if;
    if public.mission_areas(coalesce(v_category, 'personal_growth'), v_habit.extra_areas) && v_perks.areas then
      v_coin := v_coin + ceil(v_coin * v_perks.area_pct / 100.0)::integer;
    end if;
    if v_habit.difficulty = 'easy' then
      v_coin := v_coin + v_perks.easy_extra;
    end if;
    if v_perks.night_extra > 0 and p_local_date = v_today
       and extract(hour from now() at time zone v_tz) >= 20 then
      v_coin := v_coin + v_perks.night_extra;
    end if;

    if v_coin > 0 then
      insert into public.coin_transactions (user_id, amount, source_type, source_id, local_date, idempotency_key)
      values (v_user, v_coin, 'habit', v_log_id, p_local_date, 'coins:habit-log:' || v_log_id::text);
      v_coins_awarded := v_coins_awarded + v_coin;
    end if;

    -- ── Cristais do dia perfeito ──
    if v_bonus > 0 then
      select amount into v_amount from public.coin_rules where key = 'coin_perfect_day';
      v_amount := coalesce(v_amount, 0) + v_perks.perfect_day_extra;
      if v_amount > 0 then
        insert into public.coin_transactions (user_id, amount, source_type, local_date, idempotency_key)
        values (
          v_user, v_amount, 'perfect_day', p_local_date,
          'coins:perfect-day:' || v_user::text || ':' || p_local_date::text || ':' || v_occurrence::text
        );
        v_coins_awarded := v_coins_awarded + v_amount;
      end if;
    end if;

    -- ── Cristais de subida de nível ──
    select coalesce(sum(amount), 0) into v_total_after from public.xp_transactions where user_id = v_user;
    select amount into v_amount from public.coin_rules where key = 'coin_level_up_per_level';
    for v_lvl in (public.level_from_xp(v_total_before) + 1)..public.level_from_xp(v_total_after) loop
      insert into public.coin_transactions (user_id, amount, source_type, local_date, idempotency_key)
      values (
        v_user, v_lvl * coalesce(v_amount, 0), 'level_up', p_local_date,
        'coins:level-up:' || v_user::text || ':' || v_lvl::text
      )
      on conflict (idempotency_key) do nothing;
      if found then
        v_coins_awarded := v_coins_awarded + v_lvl * coalesce(v_amount, 0);
      end if;
    end loop;

    -- ── Títulos ──
    v_titles := public.grant_titles(v_user, p_local_date, v_bonus > 0);
  end if;

  return jsonb_build_object(
    'logged', v_log_id is not null,
    'xp_awarded', v_xp,
    'flash_bonus', v_flash_xp,
    'perfect_day_bonus', v_bonus,
    'total_xp', (select coalesce(sum(amount), 0) from public.xp_transactions where user_id = v_user),
    'coins_awarded', v_coins_awarded,
    'coin_balance', (select coalesce(sum(amount), 0) from public.coin_transactions where user_id = v_user),
    'titles_granted', to_jsonb(v_titles)
  );
end;
$$;

-- ─────────────────────────────────────────────────────────────
-- Chefe da semana: golpe dobrado se qualquer área da missão for a fraqueza.
-- ─────────────────────────────────────────────────────────────
create or replace function public.weekly_boss_status(p_user uuid, p_week_start date)
returns table (max_hp integer, damage integer)
language sql
stable
security definer
set search_path = ''
as $$
  with slots as (
    select h.id, d::date as day, public.mission_areas(o.category, h.extra_areas) as areas
    from public.habits h
    left join public.objectives o on o.id = h.objective_id
    cross join generate_series(p_week_start, p_week_start + 6, interval '1 day') d
    where h.user_id = p_user and public.habit_scheduled_on(h, d::date)
  ),
  pct as (
    select coalesce((select r.hp_pct from public.boss_ranks r
                     where r.rank = public.boss_rank(p_user, p_week_start)), 80) as v
  ),
  weak as (
    select case when public.feature_on('feature_boss_weakness')
                then public.boss_weakness(public.boss_for_week(p_week_start)) end as cat
  )
  select ceil(count(*) * (select v from pct) / 100.0)::integer,
         coalesce(sum(case
           when not exists (select 1 from public.habit_logs l
                            where l.habit_id = s.id and l.local_date = s.day) then 0
           when (select cat from weak) = any (s.areas) then 2
           else 1 end), 0)::integer
  from slots s
$$;

-- ─────────────────────────────────────────────────────────────
-- Emboscadas: missões de uma área contam se ela for qualquer uma das áreas da missão.
-- ─────────────────────────────────────────────────────────────
create or replace function public.ambush_progress(p_user uuid, p_ambusher text, p_start date)
returns table (done integer, target integer)
language sql
stable
security definer
set search_path = ''
as $$
  with days as (select (p_start + k) as d from generate_series(0, 1) k),
  logs as (
    select l.local_date, h.difficulty::text as difficulty, public.mission_areas(o.category, h.extra_areas) as areas
    from public.habit_logs l
    join public.habits h on h.id = l.habit_id
    left join public.objectives o on o.id = h.objective_id
    where l.user_id = p_user and l.local_date between p_start and p_start + 1
  ),
  perfect as (
    select count(*) as n from days
    where exists (select 1 from public.habits h where h.user_id = p_user and public.habit_scheduled_on(h, days.d))
      and not exists (select 1 from public.habits h
                      where h.user_id = p_user and public.habit_scheduled_on(h, days.d)
                        and not exists (select 1 from public.habit_logs l
                                        where l.habit_id = h.id and l.local_date = days.d))
  ),
  goal as (
    select case p_ambusher when 'slime' then 3 when 'morcego' then 2 when 'diabrete' then 3
                           when 'esqueleto' then 2 else 4 end as target
  )
  select least((case p_ambusher
           when 'morcego' then (select n from perfect)
           when 'slime' then (select count(*) from logs where 'productivity' = any (areas))
           when 'diabrete' then (select count(*) from logs where 'wellbeing' = any (areas))
           when 'esqueleto' then (select count(*) from logs where difficulty = 'hard')
           else (select count(*) from logs) end)::integer, (select target from goal)),
         (select target from goal)
$$;

-- ─────────────────────────────────────────────────────────────
-- Missões em dupla: idem.
-- ─────────────────────────────────────────────────────────────
create or replace function public.duo_done(p_user uuid, p_week date, p_category text, p_target integer)
returns integer
language sql
stable
security definer
set search_path = ''
as $$
  select least(count(*), p_target)::integer
  from public.habit_logs l
  join public.habits h on h.id = l.habit_id
  left join public.objectives o on o.id = h.objective_id
  where l.user_id = p_user
    and l.local_date between p_week and p_week + 6
    and (p_category is null or p_category = any (public.mission_areas(o.category, h.extra_areas)))
$$;
