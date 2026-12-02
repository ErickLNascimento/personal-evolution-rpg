-- Concluir antes da hora (relógio do aparelho adiantado) tem código próprio: PR076, com os
-- segundos restantes no detail, para o app esperar e tentar de novo. O resto não muda.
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
    raise exception 'A sessão ainda não terminou'
      using errcode = 'PR076', detail = ceil(v_session.planned_seconds - v_elapsed)::integer::text;
  end if;
  if v_session.local_date < public.user_today(v_user) - 1
     or v_session.local_date > public.user_today(v_user) then
    raise exception 'A sessão expirou; inicie outra batalha' using errcode = '22023';
  end if;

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

revoke execute on function public.finish_focus_session(uuid) from public, anon;
grant execute on function public.finish_focus_session(uuid) to authenticated;
