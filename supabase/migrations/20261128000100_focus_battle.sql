-- Batalha de foco (piloto): uma sessão só avança a missão pelo fluxo normal de XP.
-- O início e o fim são registrados pelo servidor; o app não informa duração concluída.

insert into public.app_settings (key, value) values ('feature_focus', 0);

alter table public.habits
  add column tool text check (tool is null or tool = 'focus');

create or replace function public.habits_focus_flag()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  if new.tool is not null then
    if tg_op = 'INSERT' then
      perform public.require_feature('feature_focus');
    elsif new.tool is distinct from old.tool then
      perform public.require_feature('feature_focus');
    end if;
  end if;
  return new;
end;
$$;

create trigger habits_focus_flag
before insert or update on public.habits
for each row execute function public.habits_focus_flag();

revoke execute on function public.habits_focus_flag() from public, anon, authenticated;

create table public.focus_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles (id) on delete cascade,
  habit_id uuid references public.habits (id) on delete set null,
  local_date date not null,
  planned_seconds integer not null check (planned_seconds in (900, 1500, 3000)),
  status text not null default 'running'
    check (status in ('running', 'completed', 'abandoned')),
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  result jsonb,
  check ((status = 'completed') = (completed_at is not null)),
  check ((status = 'completed') = (result is not null))
);

create index focus_sessions_user_date_idx on public.focus_sessions (user_id, local_date);
create unique index focus_sessions_one_running_per_user
  on public.focus_sessions (user_id) where status = 'running';

alter table public.focus_sessions enable row level security;
create policy "focus_sessions: ler o próprio" on public.focus_sessions
  for select to authenticated using (user_id = (select auth.uid()));
revoke all on public.focus_sessions from anon, authenticated;
grant select on public.focus_sessions to authenticated;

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
    'started_at', v_session.started_at
  );
end;
$$;

create or replace function public.start_focus_session(
  p_planned_seconds integer,
  p_habit_id uuid default null
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_today date;
  v_session public.focus_sessions%rowtype;
  v_habit public.habits%rowtype;
  v_count integer;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_focus');

  if p_planned_seconds is null or p_planned_seconds not in (900, 1500, 3000) then
    raise exception 'Duração de foco inválida' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtext('focus:' || v_user::text));

  update public.focus_sessions
  set status = 'abandoned'
  where user_id = v_user
    and status = 'running'
    and started_at < now() - make_interval(secs => planned_seconds + 7200);

  if exists (
    select 1 from public.focus_sessions where user_id = v_user and status = 'running'
  ) then
    raise exception 'Já existe uma sessão de foco em andamento' using errcode = '55000';
  end if;

  v_today := public.user_today(v_user);
  select count(*) into v_count
  from public.focus_sessions
  where user_id = v_user and local_date = v_today and status = 'completed';
  if v_count >= 16 then
    raise exception 'Limite diário de sessões de foco atingido' using errcode = '22023';
  end if;

  if p_habit_id is not null then
    select * into v_habit
    from public.habits
    where id = p_habit_id and user_id = v_user;
    if not found then
      raise exception 'Hábito não encontrado' using errcode = 'P0002';
    end if;
    if v_habit.tool is distinct from 'focus' or v_habit.kind = 'avoid'
       or v_habit.start_date > v_today
       or (v_habit.archived_on is not null and v_habit.archived_on < v_today)
       or not (extract(dow from v_today)::smallint = any (v_habit.schedule_days)) then
      raise exception 'Este hábito não está disponível para uma sessão de foco hoje'
        using errcode = '22023';
    end if;
  end if;

  insert into public.focus_sessions (user_id, habit_id, local_date, planned_seconds)
  values (v_user, p_habit_id, v_today, p_planned_seconds)
  returning * into v_session;

  return jsonb_build_object(
    'id', v_session.id,
    'habit_id', v_session.habit_id,
    'habit_title', v_habit.title,
    'local_date', v_session.local_date,
    'planned_seconds', v_session.planned_seconds,
    'started_at', v_session.started_at
  );
end;
$$;

create or replace function public.finish_focus_session(p_session_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_session public.focus_sessions%rowtype;
  v_elapsed numeric;
  v_result jsonb := '{}'::jsonb;
  v_qty integer;
  v_logged boolean;
  v_kind text;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_focus');

  select * into v_session
  from public.focus_sessions
  where id = p_session_id and user_id = v_user
  for update;
  if not found then
    raise exception 'Sessão de foco não encontrada' using errcode = 'P0002';
  end if;
  if v_session.status = 'completed' then
    return jsonb_build_object(
      'id', v_session.id,
      'status', v_session.status,
      'result', v_session.result,
      'completed_at', v_session.completed_at
    );
  end if;
  if v_session.status <> 'running' then
    raise exception 'Esta sessão não está em andamento' using errcode = '22023';
  end if;

  v_elapsed := extract(epoch from (clock_timestamp() - v_session.started_at));
  if v_elapsed < v_session.planned_seconds then
    raise exception 'A sessão ainda não terminou' using errcode = '22023';
  end if;
  if v_elapsed > v_session.planned_seconds + 7200 then
    raise exception 'A sessão expirou; inicie outra batalha' using errcode = '22023';
  end if;
  if v_session.local_date < public.user_today(v_user) - 1
     or v_session.local_date > public.user_today(v_user) then
    raise exception 'A sessão expirou; inicie outra batalha' using errcode = '22023';
  end if;

  -- Missão apagada (habit_id nulo) ou que virou Evitar: a sessão conclui sem registro.
  select kind::text into v_kind from public.habits where id = v_session.habit_id;
  if v_kind is not null and v_kind <> 'avoid' then
    if v_kind = 'count' then
      perform pg_advisory_xact_lock(
        hashtext('count:' || v_session.habit_id::text || v_session.local_date::text)
      );
      select exists (
        select 1 from public.habit_logs
        where habit_id = v_session.habit_id and local_date = v_session.local_date
      ) into v_logged;
      if not v_logged then
        select coalesce((
          select qty from public.habit_counts
          where habit_id = v_session.habit_id and local_date = v_session.local_date
        ), 0) into v_qty;
        if v_qty >= 9999 then
          raise exception 'A meta deste contador não pode avançar mais hoje'
            using errcode = '22023';
        end if;
        v_result := public.set_habit_count(
          v_session.habit_id, v_session.local_date, v_qty + 1
        );
      end if;
    else
      v_result := public.log_habit(v_session.habit_id, v_session.local_date);
    end if;
  end if;

  update public.focus_sessions
  set status = 'completed', completed_at = clock_timestamp(), result = v_result
  where id = v_session.id
  returning * into v_session;

  return jsonb_build_object(
    'id', v_session.id,
    'status', v_session.status,
    'result', v_session.result,
    'completed_at', v_session.completed_at
  );
end;
$$;

create or replace function public.abandon_focus_session(p_session_id uuid)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  update public.focus_sessions
  set status = 'abandoned'
  where id = p_session_id and user_id = v_user and status = 'running';
  if not found then
    raise exception 'Sessão de foco não encontrada ou já encerrada' using errcode = 'P0002';
  end if;
end;
$$;

revoke execute on function public.my_active_focus_session() from public, anon;
revoke execute on function public.start_focus_session(integer, uuid) from public, anon;
revoke execute on function public.finish_focus_session(uuid) from public, anon;
revoke execute on function public.abandon_focus_session(uuid) from public, anon;
grant execute on function public.my_active_focus_session() to authenticated;
grant execute on function public.start_focus_session(integer, uuid) to authenticated;
grant execute on function public.finish_focus_session(uuid) to authenticated;
grant execute on function public.abandon_focus_session(uuid) to authenticated;
