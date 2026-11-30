-- Evita cache de rowtype antigo depois da adição da coluna strict.
create or replace function public.my_active_focus_session()
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_result jsonb;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;

  select jsonb_build_object(
    'id', s.id,
    'habit_id', s.habit_id,
    'habit_title', h.title,
    'local_date', s.local_date,
    'planned_seconds', s.planned_seconds,
    'started_at', s.started_at,
    'strict', s.strict
  )
  into v_result
  from public.focus_sessions s
  left join public.habits h on h.id = s.habit_id
  where s.user_id = v_user and s.status = 'running'
  order by s.started_at desc
  limit 1;

  if not found then return null; end if;
  return v_result;
end;
$$;

revoke execute on function public.my_active_focus_session() from public, anon;
grant execute on function public.my_active_focus_session() to authenticated;
