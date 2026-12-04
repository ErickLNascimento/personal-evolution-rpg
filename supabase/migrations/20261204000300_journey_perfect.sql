-- Jornada perfeita (flag feature_journey_perfect; começa DESLIGADA).
--   · Ligada, a jornada só é vencida cumprindo 100% dos dias da agenda: uma falta (dia que já
--     não aceita registro) encerra a jornada como perdida. Dias de férias continuam fora da conta.
--   · Cada jornada guarda a porcentagem com que começou (pass_pct): ligar ou desligar a flag só
--     muda as jornadas NOVAS. As que já existiam continuam com 80%.
--   · A porcentagem é gravada por um gatilho no insert, para valer em start_journey e em
--     decide_journey_plan (Oráculo) sem duplicar regra.
-- Para ligar:
--   update public.app_settings set value = 1 where key = 'feature_journey_perfect';

insert into public.app_settings (key, value) values ('feature_journey_perfect', 0)
on conflict (key) do nothing;

alter table public.journeys
  add column pass_pct smallint not null default 80 check (pass_pct in (80, 100));

create function public.journeys_set_pass_pct()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  new.pass_pct := case when public.feature_on('feature_journey_perfect', 0) then 100 else 80 end;
  return new;
end;
$$;

create trigger journeys_set_pass_pct before insert on public.journeys
  for each row execute function public.journeys_set_pass_pct();

revoke execute on function public.journeys_set_pass_pct() from public, anon, authenticated;

-- Igual ao anterior; o mínimo para vencer agora usa a porcentagem da própria jornada.
create or replace function public.journey_progress(p_journey public.journeys)
returns table (scheduled integer, required integer, done integer, missed integer, closed boolean)
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_habit public.habits%rowtype;
  v_end date := p_journey.start_date + p_journey.length_days - 1;
  v_closed_until date := public.user_today(p_journey.user_id) - 2; -- anteontem já não aceita registro
begin
  select * into v_habit from public.habits where id = p_journey.habit_id;

  select count(*) filter (where public.habit_scheduled_on(v_habit, d::date)),
         count(*) filter (where public.habit_scheduled_on(v_habit, d::date)
                            and d::date <= v_closed_until
                            and not exists (select 1 from public.habit_logs l
                                            where l.habit_id = v_habit.id and l.local_date = d::date))
    into scheduled, missed
  from generate_series(p_journey.start_date, v_end, interval '1 day') d;

  select count(*) into done from public.habit_logs l
  where l.habit_id = v_habit.id and l.local_date between p_journey.start_date and v_end;

  required := ceil(scheduled * p_journey.pass_pct / 100.0)::integer;
  closed := v_end <= v_closed_until;
  return next;
end;
$$;

revoke execute on function public.journey_progress(public.journeys) from public, anon, authenticated;
