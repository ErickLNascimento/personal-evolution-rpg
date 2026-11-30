-- Foco estrito: sessão em que o app trava a navegação e sair do app a perde.
-- O servidor só guarda a marca; quem aplica o bloqueio é o app (abandona a sessão ao voltar).
-- Com a flag ligada, o ranking de foco conta só sessões estritas.

insert into public.app_settings (key, value) values ('feature_focus_strict', 0);

alter table public.focus_sessions add column strict boolean not null default false;

create or replace function public.my_active_focus_session()
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_session public.focus_sessions%rowtype;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;

  select * into v_session
  from public.focus_sessions
  where user_id = v_user and status = 'running'
  order by started_at desc
  limit 1;

  if not found then return null; end if;
  return jsonb_build_object(
    'id', v_session.id,
    'habit_id', v_session.habit_id,
    'habit_title', (select title from public.habits where id = v_session.habit_id),
    'local_date', v_session.local_date,
    'planned_seconds', v_session.planned_seconds,
    'started_at', v_session.started_at,
    'strict', v_session.strict
  );
end;
$$;

create or replace function public.start_strict_focus_session(
  p_planned_seconds integer,
  p_habit_id uuid default null
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_result jsonb;
begin
  if auth.uid() is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_focus_strict');
  v_result := public.start_focus_session(p_planned_seconds, p_habit_id);
  update public.focus_sessions set strict = true
  where id = (v_result->>'id')::uuid and user_id = auth.uid();
  return v_result || jsonb_build_object('strict', true);
end;
$$;

revoke execute on function public.my_active_focus_session() from public, anon;
revoke execute on function public.start_strict_focus_session(integer, uuid) from public, anon;
grant execute on function public.my_active_focus_session() to authenticated;
grant execute on function public.start_strict_focus_session(integer, uuid) to authenticated;

-- Mesmo ranking da competição, contando só sessões estritas quando o foco estrito está ligado.
create or replace function public.focus_leaderboard(p_period text)
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_me uuid := auth.uid();
  v_today date;
  v_start date;
  v_strict_only boolean := public.feature_on('feature_focus_strict');
begin
  if v_me is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_focus');
  perform public.require_feature('feature_focus_competition');
  if p_period not in ('day', 'week') then
    raise exception 'Período inválido' using errcode = '22023';
  end if;

  v_today := public.user_today(v_me);
  v_start := case when p_period = 'day' then v_today else date_trunc('week', v_today)::date end;

  if not exists (select 1 from public.focus_ranking_members where user_id = v_me) then
    return jsonb_build_object(
      'joined', false, 'period', p_period,
      'start_date', v_start, 'end_date', v_today, 'entries', '[]'::jsonb
    );
  end if;

  return jsonb_build_object(
    'joined', true,
    'period', p_period,
    'start_date', v_start,
    'end_date', v_today,
    'strict_only', v_strict_only,
    'entries', coalesce((
      select jsonb_agg(
        jsonb_build_object(
          'user', public.social_card(e.user_id),
          'minutes', e.minutes,
          'sessions', e.sessions,
          'is_me', e.user_id = v_me
        ) order by e.minutes desc, e.sessions desc, e.user_id
      )
      from (
        select m.user_id,
          coalesce(sum(d.minutes), 0)::integer as minutes,
          coalesce(sum(d.sessions), 0)::integer as sessions
        from public.focus_ranking_members m
        left join (
          select s.user_id, s.local_date,
            least(sum(s.planned_seconds) / 60, 720) as minutes,
            count(*) as sessions
          from public.focus_sessions s
          where s.status = 'completed'
            and s.local_date between v_start and v_today
            and (s.strict or not v_strict_only)
          group by s.user_id, s.local_date
        ) d on d.user_id = m.user_id
        where m.user_id = v_me or public.are_friends(v_me, m.user_id)
        group by m.user_id
      ) e
    ), '[]'::jsonb)
  );
end;
$$;

revoke execute on function public.focus_leaderboard(text) from public, anon;
grant execute on function public.focus_leaderboard(text) to authenticated;
