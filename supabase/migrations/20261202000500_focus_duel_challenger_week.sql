-- Duelo de foco: a semana do duelo é a de quem desafiou, no fuso dele, e o limite semanal de duelos
-- vale também com pedidos simultâneos.
--
-- 1. Fusos diferentes: `week_start` é a segunda-feira no fuso de quem desafiou, mas o aceite e a
--    leitura comparavam com o "hoje" de quem responde ou lê. Se o desafiado chegava à segunda-feira
--    antes, um convite ainda válido era recusado (PR074) e o duelo aparecia como encerrado cedo.
--    Agora o fim da semana do duelo é medido com `user_today(challenger)`.
-- 2. Concorrência: dois pedidos simultâneos de quem já tinha 2 duelos podiam contar 2 e inserir
--    os dois, passando do limite de 3. A contagem e a inserção agora são serializadas por
--    participante e semana (`pg_advisory_xact_lock`, sempre na mesma ordem para não travar).

create or replace function public.my_focus_duels()
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_me uuid := public.focus_duel_guard();
  v_week date := date_trunc('week', public.user_today(v_me))::date;
begin
  return coalesce((
    select jsonb_agg(jsonb_build_object(
      'id', d.id,
      'week_start', d.week_start,
      'status', d.status,
      'i_challenged', d.challenger = v_me,
      -- A semana do duelo é a de quem desafiou: termina no domingo dele.
      'finished', public.user_today(d.challenger) > d.week_start + 6,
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
      -- Fusos diferem em até um dia: a semana de quem desafiou pode estar uma à frente da minha.
      and d.week_start between v_week - 7 and v_week + 7
      -- Semana do duelo ainda correndo (no fuso de quem desafiou) ou duelo aceito da semana passada,
      -- que segue na lista para mostrar o resultado.
      and (public.user_today(d.challenger) <= d.week_start + 6 or d.status = 'active')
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
  -- Serializa contagem e inserção por participante e semana (ordem fixa: sem deadlock).
  perform pg_advisory_xact_lock(
    hashtextextended('focus_duel:' || v_week::text || ':' || least(v_me, p_opponent)::text, 0));
  perform pg_advisory_xact_lock(
    hashtextextended('focus_duel:' || v_week::text || ':' || greatest(v_me, p_opponent)::text, 0));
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
  -- A semana do duelo termina no domingo de quem desafiou, não no de quem responde.
  if public.user_today(d.challenger) > d.week_start + 6 then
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
