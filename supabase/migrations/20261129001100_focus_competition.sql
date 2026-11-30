-- Competição de foco entre amigos (dia e semana). Só conta sessão concluída pelo servidor,
-- com teto diário, e só aparece para quem entrou no ranking (opt-in).
-- Nenhuma recompensa nem XP: o XP continua só em log_habit / undo_habit_log.

insert into public.app_settings (key, value) values ('feature_focus_competition', 0);

create table public.focus_ranking_members (
  user_id uuid primary key references public.profiles (id) on delete cascade,
  joined_at timestamptz not null default now()
);

alter table public.focus_ranking_members enable row level security;
create policy "focus_ranking_members: ler o próprio" on public.focus_ranking_members
  for select to authenticated using (user_id = (select auth.uid()));
revoke all on public.focus_ranking_members from anon, authenticated;
grant select on public.focus_ranking_members to authenticated;

create or replace function public.join_focus_ranking()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_me uuid := auth.uid();
begin
  if v_me is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_focus');
  perform public.require_feature('feature_focus_competition');
  insert into public.focus_ranking_members (user_id) values (v_me)
  on conflict do nothing;
end;
$$;

-- Sair continua permitido com a flag desligada.
create or replace function public.leave_focus_ranking()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_me uuid := auth.uid();
begin
  if v_me is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  delete from public.focus_ranking_members where user_id = v_me;
end;
$$;

-- Ranking de `day` (hoje) ou `week` (segunda até hoje, no fuso de quem consulta): você e os
-- amigos que entraram. Minutos = sessões concluídas, com teto de 720 min por dia de cada um.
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
          where s.status = 'completed' and s.local_date between v_start and v_today
          group by s.user_id, s.local_date
        ) d on d.user_id = m.user_id
        where m.user_id = v_me or public.are_friends(v_me, m.user_id)
        group by m.user_id
      ) e
    ), '[]'::jsonb)
  );
end;
$$;

revoke execute on function public.join_focus_ranking() from public, anon;
revoke execute on function public.leave_focus_ranking() from public, anon;
revoke execute on function public.focus_leaderboard(text) from public, anon;
grant execute on function public.join_focus_ranking() to authenticated;
grant execute on function public.leave_focus_ranking() to authenticated;
grant execute on function public.focus_leaderboard(text) to authenticated;
