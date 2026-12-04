-- Jornada guiada pelo Oráculo (flag feature_oracle_journey; começa DESLIGADA).
--   · A Edge Function ai-plan aceita kind 'journey': o Oráculo propõe UMA missão-âncora para uma
--     jornada de 21 ou 66 dias (ou escolhe um hábito ativo que ainda não está numa jornada) e um
--     juramento (summary). Até 3 consultas por dia local; as trocas ("outra missão") não contam.
--   · decide_journey_plan sela o pacto numa transação: cria a missão (se for nova) e começa a
--     jornada por start_journey, que continua conferindo feature_challenges, o limite de jornadas
--     e uma jornada por hábito. Se algo falhar, nada é criado e o plano segue proposto.
--   · Desligada: ai_plan_block_reason recusa novos pedidos e decide_journey_plan recusa com PR050.
--   · decide_ai_plan não aceita planos de jornada (eles sempre passam por decide_journey_plan).
-- Payload (kind 'journey'):
--   { "summary", "length_days": 21 | 66, "request": { goal, minutes_per_day, free_days, past_attempts },
--     "habits": [ { title, difficulty, estimated_minutes, schedule_days, objective_title,
--                   objective_category, rationale, "reuse_habit_id"?: uuid } ] }
-- Para ligar:
--   update public.app_settings set value = 1 where key = 'feature_oracle_journey';

insert into public.app_settings (key, value) values ('feature_oracle_journey', 0)
on conflict (key) do nothing;

alter table public.ai_plans drop constraint ai_plans_kind_check;
alter table public.ai_plans add constraint ai_plans_kind_check
  check (kind in ('initial', 'weekly', 'journey'));

-- ─────────────────────────────────────────────────────────────
-- Limite de uso: a jornada tem cota própria (3 por dia) e depende das duas flags.
-- ─────────────────────────────────────────────────────────────
create or replace function public.ai_plan_block_reason(p_user_id uuid, p_kind text)
returns text
language plpgsql
stable
set search_path = ''
as $$
declare
  v_tz text;
  v_count integer;
begin
  if not public.feature_on('feature_oracle', 1) then
    return 'O Oráculo está desativado no momento. Tente mais tarde.';
  end if;
  if p_kind <> 'journey' then
    return public.ai_plan_block_reason__impl(p_user_id, p_kind);
  end if;

  if not public.feature_on('feature_oracle_journey', 0) then
    return 'A jornada guiada pelo Oráculo está desativada no momento.';
  end if;
  select timezone into v_tz from public.profiles where id = p_user_id;
  if v_tz is null then
    return 'Perfil não encontrado.';
  end if;
  if not exists (select 1 from public.profiles where id = p_user_id and ai_consent_at is not null) then
    return 'Ative a permissão da IA no Perfil.';
  end if;
  select count(*) into v_count from public.ai_plans
  where user_id = p_user_id and kind = 'journey'
    and created_at >= ((now() at time zone v_tz)::date)::timestamp at time zone v_tz;
  if v_count >= 3 then
    return 'Você já consultou o Oráculo 3 vezes hoje sobre jornadas. Tente de novo amanhã.';
  end if;
  return null;
end;
$$;

-- ─────────────────────────────────────────────────────────────
-- decide_ai_plan: planos de jornada só por decide_journey_plan.
-- ─────────────────────────────────────────────────────────────
alter function public.decide_ai_plan(uuid, boolean, integer[], jsonb) rename to decide_ai_plan__impl;

create function public.decide_ai_plan(
  p_plan_id uuid,
  p_accept boolean,
  p_items integer[] default '{}',
  p_edits jsonb default '[]'::jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
begin
  if exists (select 1 from public.ai_plans where id = p_plan_id and kind = 'journey') then
    raise exception 'Planos de jornada são decididos por decide_journey_plan' using errcode = '22023';
  end if;
  return public.decide_ai_plan__impl(p_plan_id, p_accept, p_items, p_edits);
end;
$$;

revoke execute on function public.decide_ai_plan__impl(uuid, boolean, integer[], jsonb) from public, anon, authenticated;
revoke execute on function public.decide_ai_plan(uuid, boolean, integer[], jsonb) from public, anon;
grant execute on function public.decide_ai_plan(uuid, boolean, integer[], jsonb) to authenticated;

-- ─────────────────────────────────────────────────────────────
-- decide_journey_plan: sela o pacto (cria a missão, se nova, e começa a jornada) ou recusa.
-- ─────────────────────────────────────────────────────────────
create function public.decide_journey_plan(p_plan_id uuid, p_accept boolean)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_plan public.ai_plans%rowtype;
  v_item jsonb;
  v_length integer;
  v_habit uuid;
  v_objective uuid;
  v_title text;
  v_journey jsonb;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_oracle_journey', 0);

  select * into v_plan from public.ai_plans
  where id = p_plan_id and user_id = v_user and kind = 'journey'
  for update;
  if not found then
    raise exception 'Plano não encontrado' using errcode = 'P0002';
  end if;
  if v_plan.status <> 'proposed' then
    raise exception 'Este plano já foi decidido' using errcode = '22023';
  end if;

  if not p_accept then
    update public.ai_plans set status = 'rejected', decided_at = now() where id = p_plan_id;
    return jsonb_build_object('status', 'rejected');
  end if;

  v_item := v_plan.payload -> 'habits' -> 0;
  v_length := case when v_plan.payload ->> 'length_days' in ('21', '66')
                   then (v_plan.payload ->> 'length_days')::integer end;
  if v_item is null or v_length is null then
    raise exception 'Plano de jornada inválido' using errcode = '22023';
  end if;

  if jsonb_typeof(v_item -> 'reuse_habit_id') = 'string' then
    -- O Oráculo escolheu uma missão que a pessoa já tem.
    select id into v_habit from public.habits
    where id = (v_item ->> 'reuse_habit_id')::uuid and user_id = v_user and archived_on is null;
    if v_habit is null then
      raise exception 'Hábito não encontrado' using errcode = 'P0002';
    end if;
  else
    v_title := nullif(btrim(v_item ->> 'objective_title'), '');
    if v_title is not null then
      select id into v_objective from public.objectives
      where user_id = v_user and status = 'active' and lower(title) = lower(v_title)
      limit 1;
      if v_objective is null then
        insert into public.objectives (user_id, title, category)
        values (v_user, left(v_title, 120), v_item ->> 'objective_category')
        returning id into v_objective;
      end if;
    end if;

    insert into public.habits (user_id, objective_id, title, difficulty, schedule_days, start_date)
    values (
      v_user,
      v_objective,
      btrim(v_item ->> 'title'),
      (v_item ->> 'difficulty')::public.difficulty,
      array(select distinct jsonb_array_elements_text(v_item -> 'schedule_days')::smallint order by 1),
      public.user_today(v_user)
    )
    returning id into v_habit;
  end if;

  v_journey := public.start_journey(v_habit, v_length);

  update public.ai_plans set status = 'accepted', decided_at = now() where id = p_plan_id;

  return jsonb_build_object(
    'status', 'accepted',
    'habit_id', v_habit,
    'journey_id', v_journey ->> 'id',
    'length_days', v_length
  );
end;
$$;

revoke execute on function public.decide_journey_plan(uuid, boolean) from public, anon;
grant execute on function public.decide_journey_plan(uuid, boolean) to authenticated;
