-- Meta mínima da sequência (espelha minGoal/streakDayMet em packages/domain/src/schedule.ts).
--   · Com feature_min_goal ligada, um dia mantém a sequência se metade das missões agendadas
--     (arredondada para cima) foi feita. Desligada, vale a regra antiga: todas as missões.
--   · O bônus de dia perfeito continua exigindo todas as missões (log_habit não muda).
--   · Muda user_streak (sequência vista pelos amigos) e use_streak_shield__impl (um dia que já cumpre a
--     meta não precisa de escudo).
--   · Para ligar: update public.app_settings set value = 1 where key = 'feature_min_goal';

insert into public.app_settings (key, value) values ('feature_min_goal', 0);

-- O dia cumpre a meta da sequência? Falso para dia sem missão agendada.
create or replace function public.streak_day_met(p_user uuid, p_date date)
returns boolean
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_total integer;
  v_pending integer;
begin
  select count(*) into v_total from public.habits h
  where h.user_id = p_user and public.habit_scheduled_on(h, p_date);
  if v_total = 0 then
    return false;
  end if;
  v_pending := public.pending_scheduled_count(p_user, p_date);
  if public.feature_on('feature_min_goal') then
    return (v_total - v_pending) >= ceil(v_total / 2.0);
  end if;
  return v_pending = 0;
end;
$$;

revoke execute on function public.streak_day_met(uuid, date) from public, anon, authenticated;

create or replace function public.user_streak(p_user uuid)
returns integer
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_today date := public.user_today(p_user);
  v_first date;
  v_from date;
  d date;
  v_total integer;
  v_current integer := 0;
  v_week date;
  v_week_used integer := 0;
begin
  select min(start_date) into v_first from public.habits where user_id = p_user;
  if v_first is null or v_first > v_today then
    return 0;
  end if;
  v_from := greatest(v_first, v_today - 89);

  d := v_today;
  while d >= v_from loop
    select count(*) into v_total from public.habits h
    where h.user_id = p_user and public.habit_scheduled_on(h, d);

    if v_total > 0 then
      if public.streak_day_met(p_user, d) then
        v_current := v_current + 1;
      elsif d >= v_today - 1 then
        null; -- ainda dá para registrar
      elsif exists (select 1 from public.streak_shield_uses s where s.user_id = p_user and s.local_date = d) then
        null; -- escudo
      else
        if v_week is distinct from date_trunc('week', d)::date then
          v_week := date_trunc('week', d)::date;
          v_week_used := 0;
        end if;
        if v_week_used < 1 then
          v_week_used := v_week_used + 1; -- falta perdoada da semana
        else
          exit;
        end if;
      end if;
    end if;
    d := d - 1;
  end loop;

  return v_current;
end;
$$;

-- use_streak_shield é um porteiro de feature_streak_shields; o corpo está em use_streak_shield__impl.
create or replace function public.use_streak_shield__impl(p_local_date date)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_today date;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  v_today := public.user_today(v_user);
  -- Ontem ainda aceita registro; antes de 7 dias, a sequência já não pode ser salva.
  if p_local_date > v_today - 2 or p_local_date < v_today - 7 then
    raise exception 'Só dá para proteger dias entre 2 e 7 dias atrás' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtext(v_user::text || ':coins'));
  if exists (select 1 from public.streak_shield_uses where user_id = v_user and local_date = p_local_date) then
    return jsonb_build_object('used', false, 'held', public.streak_shields_held(v_user));
  end if;
  if public.pending_scheduled_count(v_user, p_local_date) = 0
     or public.streak_day_met(v_user, p_local_date) then
    raise exception 'Esse dia não tem missão pendente' using errcode = 'PR021';
  end if;
  if public.streak_shields_held(v_user) <= 0 then
    raise exception 'Sem escudos disponíveis' using errcode = 'PR022';
  end if;

  insert into public.streak_shield_uses (user_id, local_date) values (v_user, p_local_date);
  return jsonb_build_object('used', true, 'held', public.streak_shields_held(v_user));
end;
$$;
