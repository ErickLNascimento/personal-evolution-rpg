-- Retenção: volta ao app, herói com voz, marcos de streak e horário inteligente
-- (espelha packages/domain/src/comeback.ts).
--   · Bônus de volta: quem ficou 3 dias ou mais sem concluir missão ganha Cristais ao voltar, uma
--     vez por ausência (chave coins:comeback:<usuário>:<último dia antes da pausa>). Vale enquanto
--     a pessoa está ausente e até o dia seguinte ao registro que encerrou a pausa. Férias na pausa
--     não dão bônus. Só claim_comeback_bonus grava Cristais; o app nunca insere em coin_transactions.
--   · Feature flags (todas começam desligadas; para ligar):
--       update public.app_settings set value = 1 where key = 'feature_comeback';
--     feature_comeback: bônus de volta, cartão na tela Hoje, herói cansado e escada de avisos.
--     feature_hero_voice, feature_streak_milestones e feature_smart_timing só mudam o app
--     (avisos e cenas locais); não há função do banco para elas.
--     Desligada feature_comeback, my_comeback diz que não há bônus e claim_comeback_bonus recusa
--     com PR050.

insert into public.app_settings (key, value) values
  ('feature_comeback', 0),
  ('feature_hero_voice', 0),
  ('feature_streak_milestones', 0),
  ('feature_smart_timing', 0);

insert into public.coin_rules (key, amount) values ('coin_comeback', 20);

alter table public.coin_transactions drop constraint coin_transactions_source_type_check;
alter table public.coin_transactions add constraint coin_transactions_source_type_check
  check (source_type in ('habit', 'perfect_day', 'level_up', 'purchase', 'reversal', 'achievement',
                         'flash', 'refund', 'challenge', 'checkin', 'comeback'));

-- Situação da volta: { eligible, days_away, anchor, bonus, returned }.
create or replace function public.comeback_state(p_user uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_today date := public.user_today(p_user);
  v_last date;
  v_prev date;
  v_anchor date;
  v_away integer;
  v_returned boolean := false;
  v_bonus integer;
begin
  select coalesce(amount, 0) into v_bonus from public.coin_rules where key = 'coin_comeback';
  v_bonus := coalesce(v_bonus, 0);

  select max(local_date) into v_last from public.habit_logs where user_id = p_user;
  if v_last is null then
    return jsonb_build_object('eligible', false, 'days_away', 0, 'anchor', null, 'bonus', v_bonus, 'returned', false);
  end if;

  if v_today - v_last >= 3 then
    v_anchor := v_last;
    v_away := v_today - v_last;
  else
    select max(local_date) into v_prev from public.habit_logs where user_id = p_user and local_date < v_last;
    if v_prev is not null and v_last - v_prev >= 3 and v_last >= v_today - 1 then
      v_anchor := v_prev;
      v_away := v_last - v_prev;
      v_returned := true;
    end if;
  end if;

  if v_anchor is null
     or v_bonus <= 0
     or exists (
       select 1 from public.vacations v
       where v.user_id = p_user and v.end_date >= v_anchor and v.start_date <= v_today)
     or exists (
       select 1 from public.coin_transactions
       where idempotency_key = 'coins:comeback:' || p_user || ':' || v_anchor) then
    return jsonb_build_object('eligible', false, 'days_away', coalesce(v_away, v_today - v_last),
                              'anchor', v_anchor, 'bonus', v_bonus, 'returned', v_returned);
  end if;

  return jsonb_build_object('eligible', true, 'days_away', v_away, 'anchor', v_anchor,
                            'bonus', v_bonus, 'returned', v_returned);
end;
$$;

revoke execute on function public.comeback_state(uuid) from public, anon, authenticated;

create or replace function public.my_comeback()
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_state jsonb;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  v_state := public.comeback_state(v_user);
  if not public.feature_on('feature_comeback', 0) then
    return v_state || jsonb_build_object('eligible', false);
  end if;
  return v_state;
end;
$$;

create or replace function public.claim_comeback_bonus()
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_state jsonb;
  v_id uuid;
  v_amount integer := 0;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_comeback');
  v_state := public.comeback_state(v_user);

  if (v_state->>'eligible')::boolean then
    v_amount := (v_state->>'bonus')::integer;
    insert into public.coin_transactions (user_id, amount, source_type, local_date, idempotency_key)
    values (v_user, v_amount, 'comeback', public.user_today(v_user),
            'coins:comeback:' || v_user || ':' || (v_state->>'anchor'))
    on conflict (idempotency_key) do nothing
    returning id into v_id;
  end if;

  return jsonb_build_object(
    'coins_awarded', case when v_id is null then 0 else v_amount end,
    'coin_balance', (select coalesce(sum(amount), 0) from public.coin_transactions where user_id = v_user)
  );
end;
$$;

revoke execute on function public.my_comeback() from public, anon;
revoke execute on function public.claim_comeback_bonus() from public, anon;
grant execute on function public.my_comeback() to authenticated;
grant execute on function public.claim_comeback_bonus() to authenticated;
