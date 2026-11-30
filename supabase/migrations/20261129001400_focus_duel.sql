-- Duelo de foco 1×1: um amigo desafia outro a focar mais minutos na semana (segunda a domingo de
-- quem desafia). Sem prêmio: o resultado aparece para os dois. Só mostra minutos, nunca sessões
-- nem missões. Os dois precisam estar no ranking de foco (opt-in).
-- Erros: PR070 não são amigos · PR071 limite da semana · PR072 dupla já tem duelo na semana ·
--        PR074 fora do prazo · PR075 entre no ranking primeiro · P0002 não encontrado.

insert into public.app_settings (key, value) values ('feature_focus_duel', 0);

create table public.focus_duels (
  id uuid primary key default gen_random_uuid(),
  week_start date not null check (extract(isodow from week_start) = 1),
  challenger uuid not null references public.profiles (id) on delete cascade,
  opponent uuid not null references public.profiles (id) on delete cascade,
  status text not null default 'pending' check (status in ('pending', 'active', 'declined')),
  created_at timestamptz not null default now(),
  accepted_at timestamptz,
  check (challenger <> opponent)
);

create unique index focus_duels_pair_week on public.focus_duels
  (week_start, least(challenger, opponent), greatest(challenger, opponent)) where status <> 'declined';
create index focus_duels_challenger_idx on public.focus_duels (challenger, week_start);
create index focus_duels_opponent_idx on public.focus_duels (opponent, week_start);

alter table public.focus_duels enable row level security;
create policy "focus_duels: ler os meus" on public.focus_duels
  for select to authenticated using (auth.uid() in (challenger, opponent));
revoke all on public.focus_duels from anon, authenticated;
grant select on public.focus_duels to authenticated;

create or replace function public.focus_duel_guard()
returns uuid
language plpgsql
stable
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
  perform public.require_feature('feature_focus_duel');
  return v_me;
end;
$$;

revoke execute on function public.focus_duel_guard() from public, anon, authenticated;

-- Duelos da semana atual e da passada (aceitos), com os minutos dos dois até hoje.
create or replace function public.my_focus_duels()
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_me uuid := public.focus_duel_guard();
  v_today date := public.user_today(v_me);
  v_week date := date_trunc('week', public.user_today(v_me))::date;
begin
  return coalesce((
    select jsonb_agg(jsonb_build_object(
      'id', d.id,
      'week_start', d.week_start,
      'status', d.status,
      'i_challenged', d.challenger = v_me,
      'finished', v_today > d.week_start + 6,
      'other', public.social_card(case when d.challenger = v_me then d.opponent else d.challenger end),
      'my_minutes', case when d.status = 'active'
        then public.focus_minutes_between(v_me, d.week_start, d.week_start + 6) end,
      'other_minutes', case when d.status = 'active'
        then public.focus_minutes_between(case when d.challenger = v_me then d.opponent else d.challenger end,
                                          d.week_start, d.week_start + 6) end
    ) order by d.week_start desc, d.created_at)
    from public.focus_duels d
    where v_me in (d.challenger, d.opponent)
      and d.status <> 'declined'
      and d.week_start between v_week - 7 and v_week
      and (d.week_start = v_week or d.status = 'active')
  ), '[]'::jsonb);
end;
$$;

create or replace function public.create_focus_duel(p_opponent uuid)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_me uuid := public.focus_duel_guard();
  v_week date := date_trunc('week', public.user_today(v_me))::date;
  v_id uuid;
begin
  if p_opponent is null or p_opponent = v_me or not public.are_friends(v_me, p_opponent) then
    raise exception 'Só dá para desafiar amigos' using errcode = 'PR070';
  end if;
  if not exists (select 1 from public.focus_ranking_members where user_id = v_me)
     or not exists (select 1 from public.focus_ranking_members where user_id = p_opponent) then
    raise exception 'Os dois precisam estar no ranking de foco' using errcode = 'PR075';
  end if;
  if exists (select 1 from public.focus_duels d
             where d.week_start = v_week and d.status <> 'declined'
               and least(d.challenger, d.opponent) = least(v_me, p_opponent)
               and greatest(d.challenger, d.opponent) = greatest(v_me, p_opponent)) then
    raise exception 'Vocês já têm um duelo nesta semana' using errcode = 'PR072';
  end if;
  if (select count(*) from public.focus_duels d
      where d.week_start = v_week and d.status <> 'declined' and v_me in (d.challenger, d.opponent)) >= 3
     or (select count(*) from public.focus_duels d
         where d.week_start = v_week and d.status <> 'declined' and p_opponent in (d.challenger, d.opponent)) >= 3 then
    raise exception 'Limite de duelos na semana' using errcode = 'PR071';
  end if;
  insert into public.focus_duels (week_start, challenger, opponent)
  values (v_week, v_me, p_opponent)
  returning id into v_id;
  return jsonb_build_object('id', v_id, 'week_start', v_week);
end;
$$;

create or replace function public.respond_focus_duel(p_id uuid, p_accept boolean)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_me uuid := public.focus_duel_guard();
  d public.focus_duels;
begin
  select * into d from public.focus_duels where id = p_id and opponent = v_me and status = 'pending' for update;
  if not found then
    raise exception 'Duelo não encontrado' using errcode = 'P0002';
  end if;
  if public.user_today(v_me) > d.week_start + 6 then
    raise exception 'A semana desse duelo já acabou' using errcode = 'PR074';
  end if;
  if p_accept then
    if not exists (select 1 from public.focus_ranking_members where user_id = v_me) then
      raise exception 'Entre no ranking de foco primeiro' using errcode = 'PR075';
    end if;
    update public.focus_duels set status = 'active', accepted_at = now() where id = p_id;
  else
    update public.focus_duels set status = 'declined' where id = p_id;
  end if;
end;
$$;

create or replace function public.cancel_focus_duel(p_id uuid)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_me uuid := public.focus_duel_guard();
begin
  delete from public.focus_duels where id = p_id and challenger = v_me and status = 'pending';
  if not found then
    raise exception 'Duelo não encontrado' using errcode = 'P0002';
  end if;
end;
$$;

revoke execute on function public.my_focus_duels() from public, anon;
revoke execute on function public.create_focus_duel(uuid) from public, anon;
revoke execute on function public.respond_focus_duel(uuid, boolean) from public, anon;
revoke execute on function public.cancel_focus_duel(uuid) from public, anon;
grant execute on function public.my_focus_duels() to authenticated;
grant execute on function public.create_focus_duel(uuid) to authenticated;
grant execute on function public.respond_focus_duel(uuid, boolean) to authenticated;
grant execute on function public.cancel_focus_duel(uuid) to authenticated;

-- Avisos (push) de convite e aceite; só entram na fila com feature_push ligada.
create or replace function public.push_on_focus_duel()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  if tg_op = 'INSERT' and new.status = 'pending' then
    perform public.push_enqueue(new.opponent, 'social', 'focus_duel_inv:' || new.id,
      'Duelo de foco', public.push_person(new.challenger, false) || ' te desafiou para um duelo de foco nesta semana.',
      'Focus duel', public.push_person(new.challenger, true) || ' challenged you to a focus duel this week.',
      '/focus-ranking');
  elsif tg_op = 'UPDATE' and old.status = 'pending' and new.status = 'active' then
    perform public.push_enqueue(new.challenger, 'social', 'focus_duel_ok:' || new.id,
      'Duelo de foco aceito', public.push_person(new.opponent, false) || ' aceitou o duelo. Bora focar!',
      'Focus duel accepted', public.push_person(new.opponent, true) || ' accepted the duel. Time to focus!',
      '/focus-ranking');
  end if;
  return null;
end;
$$;

revoke execute on function public.push_on_focus_duel() from public, anon, authenticated;

create trigger focus_duels_push after insert or update of status on public.focus_duels
  for each row execute function public.push_on_focus_duel();
