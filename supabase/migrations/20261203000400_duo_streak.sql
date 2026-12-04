-- Sequência em dupla: dois amigos mantêm uma sequência juntos e podem se cutucar.
--   · Um dia conta para a dupla quando os dois cumprem a meta do dia (streak_day_met, que já segue
--     feature_min_goal). Dia sem missão agendada para um dos dois não conta nem quebra; hoje e ontem
--     ainda estão em aberto; 1 falta perdoada por semana para a dupla; janela de 90 dias. A dupla só
--     conta dias a partir do aceite.
--   · Cutucar: o amigo que ainda não cumpriu a meta hoje recebe um recado na tela Hoje, no máximo
--     um por dia por pessoa. O aviso com o app fechado depende do push de servidor (feature_push).
--   · Terminar a amizade encerra a dupla. Excluir a conta apaga tudo em cascata.
--   · Flag feature_duo_streak (começa desligada):
--       update public.app_settings set value = 1 where key = 'feature_duo_streak';
--     Desligada, my_duo_streaks devolve lista vazia e as demais funções recusam com PR050.
--   · Erros: PR070 só amigos · PR071 limite de duplas · PR072 já existe dupla · PR075 amigo já
--     cumpriu a meta (ou sem missão hoje) · PR076 já cutucou hoje · P0002 não encontrada.

insert into public.app_settings (key, value) values ('feature_duo_streak', 0);

create table public.duo_streaks (
  id uuid primary key default gen_random_uuid(),
  inviter uuid not null references public.profiles (id) on delete cascade,
  partner uuid not null references public.profiles (id) on delete cascade,
  status text not null default 'pending' check (status in ('pending', 'active', 'ended')),
  created_at timestamptz not null default now(),
  accepted_at timestamptz,
  accepted_on date, -- dia (no fuso de quem aceitou) em que a contagem começa
  check (inviter <> partner)
);

create unique index duo_streaks_pair on public.duo_streaks
  (least(inviter, partner), greatest(inviter, partner)) where status <> 'ended';
create index duo_streaks_inviter_idx on public.duo_streaks (inviter);
create index duo_streaks_partner_idx on public.duo_streaks (partner);

alter table public.duo_streaks enable row level security;
create policy "duo_streaks: ler as minhas" on public.duo_streaks
  for select to authenticated using (auth.uid() in (inviter, partner));
revoke all on public.duo_streaks from anon, authenticated;
grant select on public.duo_streaks to authenticated;

create table public.streak_nudges (
  id uuid primary key default gen_random_uuid(),
  from_user uuid not null references public.profiles (id) on delete cascade,
  to_user uuid not null references public.profiles (id) on delete cascade,
  local_date date not null,
  created_at timestamptz not null default now(),
  unique (from_user, to_user, local_date),
  check (from_user <> to_user)
);
create index streak_nudges_to_idx on public.streak_nudges (to_user, local_date);

alter table public.streak_nudges enable row level security;
create policy "streak_nudges: ler as minhas" on public.streak_nudges
  for select to authenticated using (auth.uid() in (from_user, to_user));
revoke all on public.streak_nudges from anon, authenticated;
grant select on public.streak_nudges to authenticated;

-- Quem desfaz a amizade encerra a dupla.
create or replace function public.duo_streaks_end_on_unfriend()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  update public.duo_streaks
  set status = 'ended'
  where status <> 'ended'
    and least(inviter, partner) = least(old.requester, old.addressee)
    and greatest(inviter, partner) = greatest(old.requester, old.addressee);
  return old;
end;
$$;

create trigger friendships_end_duo_streak after delete on public.friendships
  for each row execute function public.duo_streaks_end_on_unfriend();

-- O dia tem missão agendada para a pessoa?
create or replace function public.has_missions_on(p_user uuid, p_date date)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (select 1 from public.habits h
                 where h.user_id = p_user and public.habit_scheduled_on(h, p_date))
$$;

-- Dias seguidos da dupla desde `p_since`.
create or replace function public.duo_streak_days(p_a uuid, p_b uuid, p_since date)
returns integer
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_today date := public.user_today(p_a);
  v_from date := greatest(p_since, v_today - 89);
  d date := v_today;
  v_current integer := 0;
  v_week date;
  v_week_used integer := 0;
begin
  while d >= v_from loop
    if public.has_missions_on(p_a, d) and public.has_missions_on(p_b, d) then
      if public.streak_day_met(p_a, d) and public.streak_day_met(p_b, d) then
        v_current := v_current + 1;
      elsif d >= v_today - 1 then
        null; -- ainda dá para registrar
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

create or replace function public.my_duo_streaks()
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_me uuid := auth.uid();
  v_today date;
begin
  if v_me is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  if not public.feature_on('feature_duo_streak') then
    return '[]'::jsonb;
  end if;
  v_today := public.user_today(v_me);
  return coalesce((
    select jsonb_agg(jsonb_build_object(
             'id', s.id,
             'status', s.status,
             'i_invited', s.inviter = v_me,
             'partner', public.social_card(o.other),
             'days', case when s.status = 'active'
                          then public.duo_streak_days(v_me, o.other, s.accepted_on) else 0 end,
             'me_has_missions', public.has_missions_on(v_me, v_today),
             'me_met', public.streak_day_met(v_me, v_today),
             'partner_has_missions', public.has_missions_on(o.other, public.user_today(o.other)),
             'partner_met', public.streak_day_met(o.other, public.user_today(o.other)),
             'nudged_today', exists (select 1 from public.streak_nudges n
                                     where n.from_user = v_me and n.to_user = o.other
                                       and n.local_date = public.user_today(o.other)),
             'nudged_by_partner', exists (select 1 from public.streak_nudges n
                                          where n.from_user = o.other and n.to_user = v_me
                                            and n.local_date = v_today))
           order by s.created_at)
    from public.duo_streaks s
    cross join lateral (select case when s.inviter = v_me then s.partner else s.inviter end as other) o
    where v_me in (s.inviter, s.partner) and s.status <> 'ended'), '[]'::jsonb);
end;
$$;

create or replace function public.invite_duo_streak(p_partner uuid)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_me uuid := auth.uid();
  v_id uuid;
begin
  if v_me is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_duo_streak');
  if p_partner is null or p_partner = v_me or not public.are_friends(v_me, p_partner) then
    raise exception 'Só dá para convidar amigos' using errcode = 'PR070';
  end if;
  if exists (select 1 from public.duo_streaks s
             where s.status <> 'ended'
               and least(s.inviter, s.partner) = least(v_me, p_partner)
               and greatest(s.inviter, s.partner) = greatest(v_me, p_partner)) then
    raise exception 'Vocês já têm uma sequência em dupla' using errcode = 'PR072';
  end if;
  if (select count(*) from public.duo_streaks s where s.status <> 'ended' and v_me in (s.inviter, s.partner)) >= 3
     or (select count(*) from public.duo_streaks s where s.status <> 'ended' and p_partner in (s.inviter, s.partner)) >= 3 then
    raise exception 'Limite de sequências em dupla' using errcode = 'PR071';
  end if;
  insert into public.duo_streaks (inviter, partner) values (v_me, p_partner) returning id into v_id;
  return jsonb_build_object('id', v_id);
end;
$$;

create or replace function public.respond_duo_streak(p_id uuid, p_accept boolean)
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
  perform public.require_feature('feature_duo_streak');
  if p_accept then
    update public.duo_streaks set status = 'active', accepted_at = now(), accepted_on = public.user_today(v_me)
    where id = p_id and partner = v_me and status = 'pending';
  else
    update public.duo_streaks set status = 'ended'
    where id = p_id and partner = v_me and status = 'pending';
  end if;
  if not found then
    raise exception 'Convite não encontrado' using errcode = 'P0002';
  end if;
end;
$$;

-- Encerra a dupla (ou cancela o convite que enviei).
create or replace function public.end_duo_streak(p_id uuid)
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
  perform public.require_feature('feature_duo_streak');
  update public.duo_streaks set status = 'ended'
  where id = p_id and v_me in (inviter, partner) and status <> 'ended';
  if not found then
    raise exception 'Sequência em dupla não encontrada' using errcode = 'P0002';
  end if;
end;
$$;

create or replace function public.nudge_duo_partner(p_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_me uuid := auth.uid();
  s public.duo_streaks;
  v_other uuid;
  v_date date;
begin
  if v_me is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_duo_streak');
  select * into s from public.duo_streaks
  where id = p_id and v_me in (inviter, partner) and status = 'active';
  if not found then
    raise exception 'Sequência em dupla não encontrada' using errcode = 'P0002';
  end if;
  v_other := case when s.inviter = v_me then s.partner else s.inviter end;
  v_date := public.user_today(v_other);
  if not public.has_missions_on(v_other, v_date) or public.streak_day_met(v_other, v_date) then
    raise exception 'Seu amigo já cumpriu a meta de hoje' using errcode = 'PR075';
  end if;
  begin
    insert into public.streak_nudges (from_user, to_user, local_date) values (v_me, v_other, v_date);
  exception when unique_violation then
    raise exception 'Você já cutucou hoje' using errcode = 'PR076';
  end;
  return jsonb_build_object('nudged', true);
end;
$$;

revoke execute on function public.duo_streaks_end_on_unfriend() from public, anon, authenticated;
revoke execute on function public.has_missions_on(uuid, date) from public, anon, authenticated;
revoke execute on function public.duo_streak_days(uuid, uuid, date) from public, anon, authenticated;
revoke execute on function public.my_duo_streaks() from public, anon;
revoke execute on function public.invite_duo_streak(uuid) from public, anon;
revoke execute on function public.respond_duo_streak(uuid, boolean) from public, anon;
revoke execute on function public.end_duo_streak(uuid) from public, anon;
revoke execute on function public.nudge_duo_partner(uuid) from public, anon;
grant execute on function public.my_duo_streaks() to authenticated;
grant execute on function public.invite_duo_streak(uuid) to authenticated;
grant execute on function public.respond_duo_streak(uuid, boolean) to authenticated;
grant execute on function public.end_duo_streak(uuid) to authenticated;
grant execute on function public.nudge_duo_partner(uuid) to authenticated;
