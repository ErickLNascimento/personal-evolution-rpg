-- Competição de foco, fase 3: prêmio semanal (Cristais) e aviso quando um amigo te passa no ranking.
-- Cristais saem só do livro coin_transactions, com chave idempotente. Nada de XP.

insert into public.app_settings (key, value) values ('feature_focus_rewards', 0);

-- Minutos de foco de uma pessoa no intervalo (teto de 720 por dia). Com o foco estrito ligado,
-- conta só sessões estritas, como o ranking. `p_exclude` tira uma sessão da conta.
create or replace function public.focus_minutes_between(
  p_user uuid, p_start date, p_end date, p_exclude uuid default null
)
returns integer
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce(sum(d.minutes), 0)::integer
  from (
    select least(sum(s.planned_seconds) / 60, 720) as minutes
    from public.focus_sessions s
    where s.user_id = p_user
      and s.status = 'completed'
      and s.local_date between p_start and p_end
      and (p_exclude is null or s.id <> p_exclude)
      and (s.strict or not public.feature_on('feature_focus_strict'))
    group by s.local_date
  ) d
$$;

revoke execute on function public.focus_minutes_between(uuid, date, date, uuid) from public, anon, authenticated;

create or replace function public.focus_weekly_reward()
returns integer
language sql
immutable
as $$ select 50 $$;

-- Resultado de uma semana fechada: minutos de quem pergunta e se ficou em 1º lugar entre ele e os
-- amigos que estavam no ranking. Exige 60 min e pelo menos um amigo com foco na semana.
create or replace function public.focus_week_result(p_user uuid, p_week_start date)
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_mine integer;
  v_best_other integer;
begin
  v_mine := public.focus_minutes_between(p_user, p_week_start, p_week_start + 6);
  select coalesce(max(public.focus_minutes_between(m.user_id, p_week_start, p_week_start + 6)), 0)
  into v_best_other
  from public.focus_ranking_members m
  where m.user_id <> p_user and public.are_friends(p_user, m.user_id);
  return jsonb_build_object(
    'minutes', v_mine,
    'winner', v_mine >= 60 and v_best_other > 0 and v_mine >= v_best_other
  );
end;
$$;

revoke execute on function public.focus_week_result(uuid, date) from public, anon, authenticated;

-- A semana passada (segunda a domingo): prêmio disponível, já resgatado ou nenhum.
create or replace function public.focus_weekly_reward_status()
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_me uuid := auth.uid();
  v_week date;
  v_result jsonb;
begin
  if v_me is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_focus');
  perform public.require_feature('feature_focus_competition');
  perform public.require_feature('feature_focus_rewards');
  v_week := date_trunc('week', public.user_today(v_me))::date - 7;
  if not exists (select 1 from public.focus_ranking_members where user_id = v_me) then
    return jsonb_build_object('week_start', v_week, 'eligible', false, 'claimed', false, 'reward', 0);
  end if;
  v_result := public.focus_week_result(v_me, v_week);
  return jsonb_build_object(
    'week_start', v_week,
    'minutes', v_result->'minutes',
    'eligible', (v_result->>'winner')::boolean,
    'claimed', exists (
      select 1 from public.coin_transactions
      where idempotency_key = 'coins:focusweek:' || v_week || ':' || v_me),
    'reward', public.focus_weekly_reward()
  );
end;
$$;

-- Resgata o prêmio da semana passada (ou da retrasada, até 7 dias depois do fim dela).
create or replace function public.claim_focus_weekly_reward(p_week_start date)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_me uuid := auth.uid();
  v_today date;
  v_id uuid;
begin
  if v_me is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_focus');
  perform public.require_feature('feature_focus_competition');
  perform public.require_feature('feature_focus_rewards');
  v_today := public.user_today(v_me);
  if p_week_start is null or extract(isodow from p_week_start) <> 1
     or p_week_start >= date_trunc('week', v_today)::date
     or v_today > p_week_start + 13 then
    raise exception 'Semana fora do prazo de resgate' using errcode = '22023';
  end if;
  if not exists (select 1 from public.focus_ranking_members where user_id = v_me)
     or not (public.focus_week_result(v_me, p_week_start)->>'winner')::boolean then
    raise exception 'Sem prêmio nesta semana' using errcode = 'PR073';
  end if;
  insert into public.coin_transactions (user_id, amount, source_type, item_id, local_date, idempotency_key)
  values (v_me, public.focus_weekly_reward(), 'challenge', 'focusweek:' || p_week_start, v_today,
          'coins:focusweek:' || p_week_start || ':' || v_me)
  on conflict (idempotency_key) do nothing
  returning id into v_id;
  return jsonb_build_object(
    'claimed', v_id is not null,
    'coins_awarded', case when v_id is null then 0 else public.focus_weekly_reward() end,
    'coin_balance', (select coalesce(sum(amount), 0) from public.coin_transactions where user_id = v_me)
  );
end;
$$;

revoke execute on function public.focus_weekly_reward() from public, anon;
revoke execute on function public.focus_weekly_reward_status() from public, anon;
revoke execute on function public.claim_focus_weekly_reward(date) from public, anon;
grant execute on function public.focus_weekly_reward() to authenticated;
grant execute on function public.focus_weekly_reward_status() to authenticated;
grant execute on function public.claim_focus_weekly_reward(date) to authenticated;

-- Aviso (push) para o amigo que acabou de ser ultrapassado no ranking de hoje. Uma vez por
-- par e por dia; a fila só recebe com feature_push ligada (push_enqueue).
create or replace function public.push_on_focus_pass()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_after integer;
  v_before integer;
  f record;
  v_theirs integer;
begin
  if not public.feature_on('feature_focus_competition')
     or not exists (select 1 from public.focus_ranking_members where user_id = new.user_id) then
    return null;
  end if;
  v_after := public.focus_minutes_between(new.user_id, new.local_date, new.local_date);
  v_before := public.focus_minutes_between(new.user_id, new.local_date, new.local_date, new.id);
  for f in
    select m.user_id from public.focus_ranking_members m
    where m.user_id <> new.user_id and public.are_friends(new.user_id, m.user_id)
  loop
    v_theirs := public.focus_minutes_between(f.user_id, new.local_date, new.local_date);
    if v_theirs > 0 and v_before <= v_theirs and v_after > v_theirs then
      perform public.push_enqueue(f.user_id, 'social',
        'focus_pass:' || f.user_id || ':' || new.user_id || ':' || new.local_date,
        'Ranking de foco',
        public.push_person(new.user_id, false) || ' passou você no ranking de foco de hoje.',
        'Focus ranking',
        public.push_person(new.user_id, true) || ' just passed you in today''s focus ranking.',
        '/focus-ranking');
    end if;
  end loop;
  return null;
end;
$$;

revoke execute on function public.push_on_focus_pass() from public, anon, authenticated;

create trigger focus_sessions_push_pass
after update of status on public.focus_sessions
for each row
when (old.status is distinct from 'completed' and new.status = 'completed')
execute function public.push_on_focus_pass();
