-- Privacidade do duelo de foco: sair do ranking ou desfazer a amizade encerra os duelos
-- (status 'declined', que some das listas) e os minutos deixam de aparecer para o outro.

create or replace function public.close_focus_duels()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  if tg_table_name = 'focus_ranking_members' then
    update public.focus_duels set status = 'declined'
    where status <> 'declined' and old.user_id in (challenger, opponent);
  else
    update public.focus_duels set status = 'declined'
    where status <> 'declined'
      and least(challenger, opponent) = least(old.requester, old.addressee)
      and greatest(challenger, opponent) = greatest(old.requester, old.addressee);
  end if;
  return null;
end;
$$;

revoke execute on function public.close_focus_duels() from public, anon, authenticated;

create trigger focus_ranking_members_close_duels after delete on public.focus_ranking_members
  for each row execute function public.close_focus_duels();
create trigger friendships_close_duels after delete on public.friendships
  for each row when (old.status = 'accepted') execute function public.close_focus_duels();

-- Duelos que já deveriam estar encerrados.
update public.focus_duels d set status = 'declined'
where d.status <> 'declined'
  and (not public.are_friends(d.challenger, d.opponent)
       or not exists (select 1 from public.focus_ranking_members m where m.user_id = d.challenger)
       or not exists (select 1 from public.focus_ranking_members m where m.user_id = d.opponent));

-- A leitura e o aceite também conferem as duas condições.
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
      and public.are_friends(d.challenger, d.opponent)
      and exists (select 1 from public.focus_ranking_members m where m.user_id = d.challenger)
      and exists (select 1 from public.focus_ranking_members m where m.user_id = d.opponent)
      and d.week_start between v_week - 7 and v_week
      and (d.week_start = v_week or d.status = 'active')
  ), '[]'::jsonb);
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
    if not public.are_friends(d.challenger, d.opponent) then
      raise exception 'Só dá para duelar com amigos' using errcode = 'PR070';
    end if;
    if not exists (select 1 from public.focus_ranking_members where user_id = d.challenger)
       or not exists (select 1 from public.focus_ranking_members where user_id = d.opponent) then
      raise exception 'Os dois precisam estar no ranking de foco' using errcode = 'PR075';
    end if;
    update public.focus_duels set status = 'active', accepted_at = now() where id = p_id;
  else
    update public.focus_duels set status = 'declined' where id = p_id;
  end if;
end;
$$;
