\set ON_ERROR_STOP on
begin;

create function pg_temp.check(cond boolean, msg text) returns void language plpgsql as $$
begin
  if cond is distinct from true then raise exception 'FALHOU: %', msg; end if;
end $$;

create function pg_temp.today() returns date language sql as $$
  select (now() at time zone 'America/Manaus')::date
$$;

insert into auth.users (id, email, raw_user_meta_data) values
  ('e1000000-0000-0000-0000-000000000001', 'foco-a@teste.dev', '{"timezone":"America/Manaus"}'),
  ('e1000000-0000-0000-0000-000000000002', 'foco-b@teste.dev', '{"timezone":"America/Manaus"}');

select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
set local role authenticated;

do $$ begin
  begin
    perform public.start_focus_session(900, null);
    raise exception 'FALHOU: iniciou sessão com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
  begin
    insert into public.habits (id, title, tool)
    values ('e2000000-0000-0000-0000-000000000001', 'Foco bloqueado', 'focus');
    raise exception 'FALHOU: associou ferramenta com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
end $$;

reset role;
do $$ begin
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus'),
    'feature_focus começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_mountains'),
    'feature_focus_mountains começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_swamp'),
    'feature_focus_swamp começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_crystal_caves'),
    'feature_focus_crystal_caves começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_lava_fields'),
    'feature_focus_lava_fields começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_cloud_realm'),
    'feature_focus_cloud_realm começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_bioluminescent_forest'),
    'feature_focus_bioluminescent_forest começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_moonlit_beach'),
    'feature_focus_moonlit_beach começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_snow_tundra'),
    'feature_focus_snow_tundra começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_living_world'),
    'feature_focus_living_world começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_rotation'),
    'feature_focus_rotation começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_expand'),
    'feature_focus_expand começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_guild_hall'),
    'feature_focus_guild_hall começa desligada');
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_cycle_reset'),
    'feature_focus_cycle_reset começa desligada');
end $$;
update public.app_settings set value = 1 where key = 'feature_focus';
update public.app_settings set value = 1 where key = 'feature_focus_mountains';
update public.app_settings set value = 1 where key = 'feature_focus_swamp';
update public.app_settings set value = 1 where key = 'feature_focus_crystal_caves';
update public.app_settings set value = 1 where key = 'feature_focus_lava_fields';
update public.app_settings set value = 1 where key = 'feature_focus_cloud_realm';
update public.app_settings set value = 1 where key = 'feature_focus_bioluminescent_forest';
update public.app_settings set value = 1 where key = 'feature_focus_moonlit_beach';
update public.app_settings set value = 1 where key = 'feature_focus_snow_tundra';
update public.app_settings set value = 1 where key = 'feature_focus_rotation';
update public.app_settings set value = 1 where key = 'feature_focus_guild_hall';
update public.app_settings set value = 1 where key = 'feature_focus_cycle_reset';

do $$ begin
  perform pg_temp.check(
    (select value = 1 from public.app_settings where key = 'feature_focus_mountains'),
    'feature_focus_mountains pode ser ligada');
  perform pg_temp.check(
    (select value = 1 from public.app_settings where key = 'feature_focus_guild_hall'),
    'feature_focus_guild_hall pode ser ligada');
  perform pg_temp.check(
    (select value = 1 from public.app_settings where key = 'feature_focus_cycle_reset'),
    'feature_focus_cycle_reset pode ser ligada');
end $$;

insert into public.habits (id, user_id, title, kind, tool, difficulty, target_qty, start_date)
values
  ('e2000000-0000-0000-0000-000000000001',
   'e1000000-0000-0000-0000-000000000001',
   'Ler com foco', 'do', 'focus', 'easy', null, pg_temp.today() - 1),
  ('e2000000-0000-0000-0000-000000000002',
   'e1000000-0000-0000-0000-000000000001',
   'Sessões de estudo', 'count', 'focus', 'medium', 2, pg_temp.today() - 1),
  ('e2000000-0000-0000-0000-000000000003',
   'e1000000-0000-0000-0000-000000000001',
   'Meditar', 'count', 'focus', 'medium', 1, pg_temp.today() - 1),
  ('e2000000-0000-0000-0000-000000000004',
   'e1000000-0000-0000-0000-000000000001',
   'Escrever com foco', 'do', 'focus', 'easy', null, pg_temp.today() - 1);

select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
set local role authenticated;
select set_config(
  'test.focus_do',
  (public.start_focus_session(900, 'e2000000-0000-0000-0000-000000000001')->>'id'),
  true
);

do $$ begin
  perform pg_temp.check(
    (select count(*) = 1 from public.focus_sessions),
    'a pessoa só lê a própria sessão');
  begin
    perform public.start_focus_session(900, null);
    raise exception 'FALHOU: iniciou uma segunda sessão ativa';
  exception when sqlstate '55000' then null;
  end;
  begin
    perform public.start_focus_session(901, null);
    raise exception 'FALHOU: aceitou duração não permitida';
  exception when invalid_parameter_value then null;
  end;
end $$;

reset role;
insert into public.focus_sessions (user_id, local_date, planned_seconds)
values ('e1000000-0000-0000-0000-000000000002', pg_temp.today(), 900);
update public.focus_sessions
set started_at = clock_timestamp() - interval '3 hours'
where id = current_setting('test.focus_do')::uuid;

set local role authenticated;
do $$ declare r jsonb;
begin
  r := public.finish_focus_session(current_setting('test.focus_do')::uuid);
  perform pg_temp.check(
    r->>'status' = 'completed',
    'conclui a sessão horas depois do fim planejado'
  );
  perform pg_temp.check(
    (select count(*) = 1 from public.habit_logs
     where habit_id = 'e2000000-0000-0000-0000-000000000001'),
    'a missão Fazer é registrada');
  perform pg_temp.check(
    (select coalesce(sum(amount), 0) = 10 from public.xp_transactions
     where user_id = 'e1000000-0000-0000-0000-000000000001'),
    'XP é concedido pelo fluxo normal do banco');
  r := public.finish_focus_session(current_setting('test.focus_do')::uuid);
  perform pg_temp.check(
    (select count(*) = 1 from public.habit_logs
     where habit_id = 'e2000000-0000-0000-0000-000000000001'),
    'concluir de novo não duplica o registro');
end $$;

select set_config(
  'test.focus_count',
  (public.start_focus_session(900, 'e2000000-0000-0000-0000-000000000002')->>'id'),
  true
);
select public.set_habit_count('e2000000-0000-0000-0000-000000000002', pg_temp.today(), 1);
reset role;
update public.focus_sessions
set started_at = clock_timestamp() - interval '16 minutes'
where id = current_setting('test.focus_count')::uuid;
set local role authenticated;

do $$ begin
  perform public.finish_focus_session(current_setting('test.focus_count')::uuid);
  perform pg_temp.check(
    (select qty = 2 from public.habit_counts
     where habit_id = 'e2000000-0000-0000-0000-000000000002'
       and local_date = pg_temp.today()),
    'a sessão avança o contador existente até a meta');
end $$;

select set_config(
  'test.focus_already_done',
  (public.start_focus_session(900, 'e2000000-0000-0000-0000-000000000003')->>'id'),
  true
);
select public.set_habit_count('e2000000-0000-0000-0000-000000000003', pg_temp.today(), 1);
reset role;
update public.focus_sessions
set started_at = clock_timestamp() - interval '16 minutes'
where id = current_setting('test.focus_already_done')::uuid;
set local role authenticated;

do $$ begin
  perform public.finish_focus_session(current_setting('test.focus_already_done')::uuid);
  perform pg_temp.check(
    (select qty = 1 from public.habit_counts
     where habit_id = 'e2000000-0000-0000-0000-000000000003'
       and local_date = pg_temp.today()),
    'a sessão não altera um contador já concluído');
  perform pg_temp.check(
    (select coalesce(sum(amount), 0) = 50 from public.xp_transactions
     where user_id = 'e1000000-0000-0000-0000-000000000001'),
    'sessões e conclusão manual não duplicam XP');
end $$;

select set_config('test.focus_abandoned',
  (public.start_focus_session(900, null)->>'id'), true);
select public.abandon_focus_session(current_setting('test.focus_abandoned')::uuid);
do $$ begin
  perform pg_temp.check(
    public.my_active_focus_session() is null,
    'abandonar encerra a sessão ativa sem registro de missão');
end $$;

-- A sessão ativa traz o nome da missão vinculada.
select set_config('test.focus_titled',
  (public.start_focus_session(900, 'e2000000-0000-0000-0000-000000000004')->>'id'), true);
do $$ begin
  perform pg_temp.check(
    public.my_active_focus_session()->>'habit_title' = 'Escrever com foco',
    'a sessão ativa traz o nome da missão');
end $$;

-- Missão que virou Evitar durante a sessão: conclui sem registrar.
reset role;
update public.habits set kind = 'avoid', tool = null
where id = 'e2000000-0000-0000-0000-000000000004';
update public.focus_sessions
set started_at = clock_timestamp() - interval '16 minutes'
where id = current_setting('test.focus_titled')::uuid;
set local role authenticated;
do $$ declare r jsonb;
begin
  r := public.finish_focus_session(current_setting('test.focus_titled')::uuid);
  perform pg_temp.check(r->>'status' = 'completed', 'a sessão de missão Evitar conclui');
  perform pg_temp.check(
    not exists (select 1 from public.habit_logs
                where habit_id = 'e2000000-0000-0000-0000-000000000004'),
    'missão Evitar não é registrada pela sessão');
end $$;

-- Flag desligada no meio da sessão: concluir recusa com PR050; abandonar segue permitido.
select set_config('test.focus_off',
  (public.start_focus_session(900, null)->>'id'), true);
reset role;
update public.focus_sessions
set started_at = clock_timestamp() - interval '16 minutes'
where id = current_setting('test.focus_off')::uuid;
update public.app_settings set value = 0 where key = 'feature_focus';
update public.app_settings set value = 0 where key = 'feature_focus_mountains';
update public.app_settings set value = 0 where key = 'feature_focus_swamp';
update public.app_settings set value = 0 where key = 'feature_focus_crystal_caves';
update public.app_settings set value = 0 where key = 'feature_focus_lava_fields';
update public.app_settings set value = 0 where key = 'feature_focus_cloud_realm';
update public.app_settings set value = 0 where key = 'feature_focus_bioluminescent_forest';
update public.app_settings set value = 0 where key = 'feature_focus_moonlit_beach';
update public.app_settings set value = 0 where key = 'feature_focus_snow_tundra';
update public.app_settings set value = 0 where key = 'feature_focus_rotation';
update public.app_settings set value = 0 where key = 'feature_focus_guild_hall';
update public.app_settings set value = 0 where key = 'feature_focus_cycle_reset';
set local role authenticated;
do $$ begin
  begin
    perform public.finish_focus_session(current_setting('test.focus_off')::uuid);
    raise exception 'FALHOU: concluiu sessão com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
  perform public.abandon_focus_session(current_setting('test.focus_off')::uuid);
  perform pg_temp.check(
    public.my_active_focus_session() is null,
    'abandonar funciona com a flag desligada');
end $$;

-- Competição de foco: flag desligada recusa com PR050.
do $$ begin
  begin
    perform public.join_focus_ranking();
    raise exception 'FALHOU: entrou no ranking com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
  begin
    perform public.focus_leaderboard('day');
    raise exception 'FALHOU: leu o ranking com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
end $$;

reset role;
do $$ begin
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_competition'),
    'feature_focus_competition começa desligada');
end $$;
update public.app_settings set value = 1 where key in ('feature_focus', 'feature_focus_competition');

insert into auth.users (id, email, raw_user_meta_data) values
  ('e1000000-0000-0000-0000-000000000003', 'foco-c@teste.dev', '{"timezone":"America/Manaus"}');
delete from public.focus_sessions;
insert into public.friendships (requester, addressee, status, accepted_at) values
  ('e1000000-0000-0000-0000-000000000001', 'e1000000-0000-0000-0000-000000000002', 'accepted', now());
insert into public.focus_sessions (user_id, local_date, planned_seconds, status, completed_at, result) values
  ('e1000000-0000-0000-0000-000000000001', pg_temp.today(), 1500, 'completed', now(), '{}'),
  ('e1000000-0000-0000-0000-000000000002', pg_temp.today(), 3000, 'completed', now(), '{}'),
  ('e1000000-0000-0000-0000-000000000002', pg_temp.today(), 900, 'abandoned', null, null),
  ('e1000000-0000-0000-0000-000000000003', pg_temp.today(), 3000, 'completed', now(), '{}');
-- Teto diário de 720 min: 20 sessões de 50 min (1000 min) contam 720.
insert into public.focus_sessions (user_id, local_date, planned_seconds, status, completed_at, result)
select 'e1000000-0000-0000-0000-000000000002', pg_temp.today() - 1, 3000, 'completed', now(), '{}'
from generate_series(1, 20);
insert into public.focus_ranking_members (user_id) values
  ('e1000000-0000-0000-0000-000000000002'),
  ('e1000000-0000-0000-0000-000000000003');

set local role authenticated;
do $$
declare r jsonb;
begin
  r := public.focus_leaderboard('day');
  perform pg_temp.check((r->>'joined')::boolean = false and jsonb_array_length(r->'entries') = 0,
    'quem não entrou não vê o ranking');
  perform public.join_focus_ranking();
  perform public.join_focus_ranking();
  r := public.focus_leaderboard('day');
  perform pg_temp.check(jsonb_array_length(r->'entries') = 2,
    'ranking só tem eu e amigos que entraram (não-amigo fica de fora)');
  perform pg_temp.check((r->'entries'->0->>'minutes')::int = 50 and (r->'entries'->0->>'is_me') = 'false',
    'líder do dia: amigo com 50 min, abandonada não conta');
  perform pg_temp.check((r->'entries'->1->>'minutes')::int = 25 and (r->'entries'->1->>'is_me') = 'true',
    'eu com 25 min');
  begin
    perform public.focus_leaderboard('month');
    raise exception 'FALHOU: aceitou período inválido';
  exception when sqlstate '22023' then null;
  end;
end $$;

reset role;
do $$ begin
  perform pg_temp.check(
    (select count(*) = 1 from public.focus_ranking_members
     where user_id = 'e1000000-0000-0000-0000-000000000001'),
    'entrar duas vezes não duplica');
end $$;
-- Semana: a segunda-feira pode cair antes de "ontem"; só confere o teto quando ontem está na semana.
set local role authenticated;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
do $$
declare r jsonb;
begin
  r := public.focus_leaderboard('week');
  if pg_temp.today() - 1 >= date_trunc('week', pg_temp.today())::date then
    perform pg_temp.check((r->'entries'->0->>'minutes')::int = 720 + 50,
      'teto diário de 720 min na semana');
  end if;
  perform pg_temp.check(jsonb_array_length(r->'entries') = 2,
    'amigo vê eu e ele (o outro não é amigo dele)');
end $$;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
do $$ begin
  perform public.leave_focus_ranking();
  perform pg_temp.check((public.focus_leaderboard('day')->>'joined')::boolean = false,
    'sair do ranking funciona');
end $$;

-- Foco estrito: flag desligada recusa com PR050.
do $$ begin
  begin
    perform public.start_strict_focus_session(900, null);
    raise exception 'FALHOU: iniciou sessão estrita com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
end $$;

reset role;
do $$ begin
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_strict'),
    'feature_focus_strict começa desligada');
end $$;
update public.app_settings set value = 1 where key = 'feature_focus_strict';
delete from public.focus_sessions;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
set local role authenticated;
do $$
declare r jsonb;
begin
  r := public.start_strict_focus_session(900, null);
  perform pg_temp.check((r->>'strict')::boolean, 'sessão estrita volta marcada');
  perform pg_temp.check((public.my_active_focus_session()->>'strict')::boolean,
    'sessão ativa informa que é estrita');
  perform public.abandon_focus_session((r->>'id')::uuid);
  r := public.start_focus_session(900, null);
  perform pg_temp.check(not (public.my_active_focus_session()->>'strict')::boolean,
    'sessão comum não é estrita');
  perform public.abandon_focus_session((r->>'id')::uuid);
end $$;

-- Com o foco estrito ligado, o ranking conta só sessões estritas.
reset role;
insert into public.focus_sessions (user_id, local_date, planned_seconds, status, completed_at, result, strict) values
  ('e1000000-0000-0000-0000-000000000002', pg_temp.today(), 3000, 'completed', now(), '{}', false),
  ('e1000000-0000-0000-0000-000000000002', pg_temp.today(), 1500, 'completed', now(), '{}', true);
insert into public.focus_ranking_members (user_id) values ('e1000000-0000-0000-0000-000000000001');
set local role authenticated;
do $$
declare r jsonb;
begin
  r := public.focus_leaderboard('day');
  perform pg_temp.check((r->>'strict_only')::boolean, 'ranking avisa que conta só estritas');
  perform pg_temp.check(
    (select (e->>'minutes')::int from jsonb_array_elements(r->'entries') e
     where e->>'is_me' = 'true') = 25,
    'só a sessão estrita conta no ranking');
end $$;

-- Fase 3: prêmio semanal e aviso de ultrapassagem.
reset role;
update public.app_settings set value = 0 where key = 'feature_focus_rewards';
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
set local role authenticated;
do $$ begin
  begin
    perform public.claim_focus_weekly_reward(date_trunc('week', pg_temp.today())::date - 7);
    raise exception 'FALHOU: resgatou com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
  begin
    perform public.focus_weekly_reward_status();
    raise exception 'FALHOU: leu o status com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
end $$;

reset role;
do $$ begin
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_rewards'),
    'feature_focus_rewards começa desligada');
end $$;
update public.app_settings set value = 1 where key = 'feature_focus_rewards';
delete from public.focus_sessions;
insert into public.focus_ranking_members (user_id) values
  ('e1000000-0000-0000-0000-000000000001'),
  ('e1000000-0000-0000-0000-000000000002')
on conflict do nothing;
insert into public.focus_sessions (user_id, local_date, planned_seconds, status, completed_at, result, strict) values
  ('e1000000-0000-0000-0000-000000000001', date_trunc('week', pg_temp.today())::date - 7, 3000, 'completed', now(), '{}', true),
  ('e1000000-0000-0000-0000-000000000001', date_trunc('week', pg_temp.today())::date - 7, 900, 'completed', now(), '{}', true),
  ('e1000000-0000-0000-0000-000000000002', date_trunc('week', pg_temp.today())::date - 7, 1500, 'completed', now(), '{}', true),
  ('e1000000-0000-0000-0000-000000000003', date_trunc('week', pg_temp.today())::date - 7, 3000, 'completed', now(), '{}', true);

set local role authenticated;
do $$
declare r jsonb; w date := date_trunc('week', pg_temp.today())::date - 7; b0 integer;
begin
  r := public.focus_weekly_reward_status();
  perform pg_temp.check((r->>'eligible')::boolean and not (r->>'claimed')::boolean, 'campeão da semana pode resgatar');
  r := public.claim_focus_weekly_reward(w);
  perform pg_temp.check((r->>'coins_awarded')::int = 50, 'resgate paga 50 Cristais');
  b0 := (r->>'coin_balance')::int;
  r := public.claim_focus_weekly_reward(w);
  perform pg_temp.check((r->>'coins_awarded')::int = 0 and (r->>'coin_balance')::int = b0, 'resgatar de novo não paga');
  perform pg_temp.check((public.focus_weekly_reward_status()->>'claimed')::boolean, 'status mostra resgatado');
  begin
    perform public.claim_focus_weekly_reward(date_trunc('week', pg_temp.today())::date);
    raise exception 'FALHOU: resgatou a semana em andamento';
  exception when sqlstate '22023' then null;
  end;
  begin
    perform public.claim_focus_weekly_reward(w + 1);
    raise exception 'FALHOU: aceitou dia que não é segunda';
  exception when sqlstate '22023' then null;
  end;
end $$;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
do $$ begin
  begin
    perform public.claim_focus_weekly_reward(date_trunc('week', pg_temp.today())::date - 7);
    raise exception 'FALHOU: quem perdeu resgatou';
  exception when sqlstate 'PR073' then null;
  end;
end $$;

-- Aviso de ultrapassagem (precisa de feature_push).
reset role;
update public.app_settings set value = 1 where key = 'feature_push';
delete from public.focus_sessions;
insert into public.focus_sessions (user_id, local_date, planned_seconds, status, completed_at, result, strict) values
  ('e1000000-0000-0000-0000-000000000002', pg_temp.today(), 900, 'completed', now(), '{}', true);
insert into public.focus_sessions (id, user_id, local_date, planned_seconds, status, strict) values
  ('e3000000-0000-0000-0000-000000000001', 'e1000000-0000-0000-0000-000000000001', pg_temp.today(), 1500, 'running', true);
do $$ begin
  perform pg_temp.check(not exists (select 1 from public.push_outbox where dedupe_key like 'focus_pass:%'),
    'nenhum aviso antes de ultrapassar');
end $$;
update public.focus_sessions set status = 'completed', completed_at = now(), result = '{}'
where id = 'e3000000-0000-0000-0000-000000000001';
do $$ begin
  perform pg_temp.check((select count(*) = 1 from public.push_outbox
    where dedupe_key like 'focus_pass:%' and user_id = 'e1000000-0000-0000-0000-000000000002'),
    'amigo ultrapassado recebe o aviso');
  perform pg_temp.check(not exists (select 1 from public.push_outbox
    where dedupe_key like 'focus_pass:%' and user_id = 'e1000000-0000-0000-0000-000000000001'),
    'quem ultrapassou não recebe');
end $$;

-- Duelo 1×1.
reset role;
update public.app_settings set value = 0 where key = 'feature_focus_duel';
delete from public.focus_sessions;
delete from public.focus_ranking_members;
insert into public.focus_ranking_members (user_id) values
  ('e1000000-0000-0000-0000-000000000001'),
  ('e1000000-0000-0000-0000-000000000002');
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
set local role authenticated;
do $$ begin
  begin
    perform public.create_focus_duel('e1000000-0000-0000-0000-000000000002');
    raise exception 'FALHOU: criou duelo com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
  begin
    perform public.my_focus_duels();
    raise exception 'FALHOU: leu duelos com a flag desligada';
  exception when sqlstate 'PR050' then null;
  end;
end $$;

reset role;
do $$ begin
  perform pg_temp.check(
    (select value = 0 from public.app_settings where key = 'feature_focus_duel'),
    'feature_focus_duel começa desligada');
end $$;
update public.app_settings set value = 1 where key = 'feature_focus_duel';
insert into public.focus_sessions (user_id, local_date, planned_seconds, status, completed_at, result, strict) values
  ('e1000000-0000-0000-0000-000000000001', pg_temp.today(), 1500, 'completed', now(), '{}', true),
  ('e1000000-0000-0000-0000-000000000002', pg_temp.today(), 3000, 'completed', now(), '{}', true);

set local role authenticated;
do $$
declare r jsonb; v_id uuid;
begin
  begin
    perform public.create_focus_duel('e1000000-0000-0000-0000-000000000003');
    raise exception 'FALHOU: desafiou quem não é amigo';
  exception when sqlstate 'PR070' then null;
  end;
  v_id := (public.create_focus_duel('e1000000-0000-0000-0000-000000000002')->>'id')::uuid;
  begin
    perform public.create_focus_duel('e1000000-0000-0000-0000-000000000002');
    raise exception 'FALHOU: criou segundo duelo da dupla na semana';
  exception when sqlstate 'PR072' then null;
  end;
  r := public.my_focus_duels();
  perform pg_temp.check(r->0->>'status' = 'pending' and r->0->'my_minutes' = 'null'::jsonb,
    'convite pendente não mostra minutos');
  begin
    perform public.respond_focus_duel(v_id, true);
    raise exception 'FALHOU: o próprio desafiante aceitou';
  exception when sqlstate 'P0002' then null;
  end;
  perform set_config('test.duel', v_id::text, true);
end $$;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
do $$
declare r jsonb;
begin
  perform public.respond_focus_duel(current_setting('test.duel')::uuid, true);
  r := public.my_focus_duels();
  perform pg_temp.check((r->0->>'my_minutes')::int = 50 and (r->0->>'other_minutes')::int = 25,
    'duelo aceito mostra os minutos dos dois');
  perform pg_temp.check(not (r->0->>'i_challenged')::boolean and not (r->0->>'finished')::boolean,
    'visão do desafiado');
end $$;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000003', true);
do $$ begin
  perform pg_temp.check(public.my_focus_duels() = '[]'::jsonb, 'terceiro não vê o duelo');
end $$;

reset role;
do $$ begin
  perform pg_temp.check((select count(*) = 1 from public.push_outbox where dedupe_key like 'focus_duel_%'
    and user_id = 'e1000000-0000-0000-0000-000000000001'), 'aceite avisa o desafiante');
  perform pg_temp.check((select count(*) = 1 from public.push_outbox where dedupe_key like 'focus_duel_inv:%'
    and user_id = 'e1000000-0000-0000-0000-000000000002'), 'convite avisa o desafiado');
end $$;

-- Exportação LGPD inclui foco.
update public.app_settings set value = 1 where key = 'feature_data_export';
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
set local role authenticated;
do $$
declare r jsonb;
begin
  r := public.export_my_data();
  perform pg_temp.check(jsonb_array_length(r->'focus_duels') = 1, 'exportação traz os duelos');
  perform pg_temp.check(jsonb_array_length(r->'focus_ranking_members') = 1, 'exportação traz a participação no ranking');
  perform pg_temp.check(jsonb_array_length(r->'focus_sessions') = 1, 'exportação traz as sessões de foco');
end $$;

-- Sair do ranking ou desfazer a amizade encerra o duelo; entrar de novo não o reabre.
reset role;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
set local role authenticated;
do $$ begin perform public.leave_focus_ranking(); end $$;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
do $$ begin
  perform pg_temp.check(public.my_focus_duels() = '[]'::jsonb, 'sair do ranking esconde os minutos do duelo');
end $$;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
do $$ begin perform public.join_focus_ranking(); end $$;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
do $$
declare v_id uuid;
begin
  perform pg_temp.check(public.my_focus_duels() = '[]'::jsonb, 'voltar ao ranking não reabre o duelo');
  v_id := (public.create_focus_duel('e1000000-0000-0000-0000-000000000002')->>'id')::uuid;
  perform set_config('test.duel', v_id::text, true);
end $$;

-- Aceitar confere de novo a amizade e o ranking dos dois (sem depender dos gatilhos).
reset role;
set local session_replication_role = replica;
delete from public.focus_ranking_members where user_id = 'e1000000-0000-0000-0000-000000000001';
set local session_replication_role = origin;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
set local role authenticated;
do $$ begin
  perform pg_temp.check(public.my_focus_duels() = '[]'::jsonb, 'leitura exige os dois no ranking');
  begin
    perform public.respond_focus_duel(current_setting('test.duel')::uuid, true);
    raise exception 'FALHOU: aceitou duelo de quem saiu do ranking';
  exception when sqlstate 'PR075' then null;
  end;
end $$;
reset role;
insert into public.focus_ranking_members (user_id) values ('e1000000-0000-0000-0000-000000000001');
set local role authenticated;
do $$ begin
  perform public.respond_focus_duel(current_setting('test.duel')::uuid, true);
  perform pg_temp.check(jsonb_array_length(public.my_focus_duels()) = 1, 'duelo aceito aparece');
  perform public.remove_friend('e1000000-0000-0000-0000-000000000001');
  perform pg_temp.check(public.my_focus_duels() = '[]'::jsonb, 'desfazer a amizade esconde os minutos');
end $$;
reset role;
do $$ begin
  perform pg_temp.check(not exists (select 1 from public.focus_duels where status <> 'declined'),
    'desfazer a amizade encerra o duelo');
end $$;

-- Fusos diferentes: a semana do duelo é a de quem desafiou. O "hoje" de cada um vem de uma tabela
-- de teste (user_today é sobreposto aqui e restaurado no fim do bloco; o arquivo termina em rollback).
reset role;
create table public.test_today (user_id uuid primary key, today date not null);
create or replace function public.user_today(p_user_id uuid)
returns date language sql stable set search_path = '' as $$
  select coalesce(
    (select t.today from public.test_today t where t.user_id = p_user_id),
    (select (now() at time zone p.timezone)::date from public.profiles p where p.id = p_user_id));
$$;
delete from public.focus_duels;
insert into public.friendships (requester, addressee, status, accepted_at) values
  ('e1000000-0000-0000-0000-000000000001', 'e1000000-0000-0000-0000-000000000002', 'accepted', now());
insert into public.focus_ranking_members (user_id) values
  ('e1000000-0000-0000-0000-000000000001'), ('e1000000-0000-0000-0000-000000000002')
on conflict do nothing;
-- A (quem desafia) ainda está no domingo; B já chegou à segunda-feira da semana seguinte.
insert into public.test_today values
  ('e1000000-0000-0000-0000-000000000001', '2026-11-29'),
  ('e1000000-0000-0000-0000-000000000002', '2026-11-30');

select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
set local role authenticated;
do $$
declare r jsonb;
begin
  r := public.create_focus_duel('e1000000-0000-0000-0000-000000000002');
  perform set_config('test.duel', r->>'id', true);
  perform pg_temp.check(r->>'week_start' = '2026-11-23', 'a semana do duelo é a de quem desafiou');
  perform pg_temp.check(exists (select 1 from pg_locks where locktype = 'advisory' and pid = pg_backend_pid()),
    'criar duelo serializa a contagem por participante e semana');
end $$;
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000002', true);
do $$
declare r jsonb;
begin
  r := public.my_focus_duels();
  perform pg_temp.check(jsonb_array_length(r) = 1 and (r->0->>'finished')::boolean = false,
    'convite ainda vale para quem já está na semana seguinte');
  perform public.respond_focus_duel(current_setting('test.duel')::uuid, true);
end $$;
reset role;
-- A chega à segunda-feira: agora o duelo acabou, para os dois.
update public.test_today set today = '2026-11-30' where user_id = 'e1000000-0000-0000-0000-000000000001';
update public.test_today set today = '2026-11-29' where user_id = 'e1000000-0000-0000-0000-000000000002';
set local role authenticated;
do $$
declare r jsonb;
begin
  r := public.my_focus_duels();
  perform pg_temp.check(jsonb_array_length(r) = 1 and (r->0->>'finished')::boolean = true,
    'o duelo acaba no domingo de quem desafiou, mesmo para quem ainda está no domingo');
end $$;
reset role;
create or replace function public.user_today(p_user_id uuid)
returns date language sql stable set search_path = '' as $$
  select (now() at time zone p.timezone)::date
  from public.profiles p
  where p.id = p_user_id;
$$;
drop table public.test_today;
delete from public.focus_duels;

-- Concluir antes da hora: código próprio e segundos restantes, para o app tentar de novo.
select set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-000000000001', true);
set local role authenticated;
do $$
declare v_id uuid; v_detail text;
begin
  v_id := (public.start_focus_session(900, null)->>'id')::uuid;
  begin
    perform public.finish_focus_session(v_id);
    raise exception 'FALHOU: concluiu antes da hora';
  exception when sqlstate 'PR076' then
    get stacked diagnostics v_detail = pg_exception_detail;
    perform pg_temp.check(v_detail::int between 895 and 900, 'informa os segundos restantes');
  end;
  perform public.abandon_focus_session(v_id);
  begin
    perform public.finish_focus_session(v_id);
    raise exception 'FALHOU: concluiu sessão abandonada';
  exception when sqlstate '22023' then null;
  end;
end $$;

-- Tentativas inválidas da IA: só o servidor registra e consulta; 6 em 24 h bloqueiam.
do $$ begin
  begin
    perform 1 from public.ai_failed_attempts;
    raise exception 'FALHOU: usuário leu tentativas da IA';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.record_ai_failure('e1000000-0000-0000-0000-000000000001', 10);
    raise exception 'FALHOU: usuário registrou tentativa da IA';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.ai_failures_exceeded('e1000000-0000-0000-0000-000000000001');
    raise exception 'FALHOU: usuário consultou o limite da IA';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;
insert into public.ai_failed_attempts (user_id, tokens_used, created_at)
values ('e1000000-0000-0000-0000-000000000001', 1, now() - interval '8 days');
set local role service_role;
do $$ begin
  for i in 1..5 loop
    perform public.record_ai_failure('e1000000-0000-0000-0000-000000000001', 10);
  end loop;
  perform pg_temp.check(not public.ai_failures_exceeded('e1000000-0000-0000-0000-000000000001'),
    'cinco falhas ainda não bloqueiam');
  perform public.record_ai_failure('e1000000-0000-0000-0000-000000000001', 10);
  perform pg_temp.check(public.ai_failures_exceeded('e1000000-0000-0000-0000-000000000001'),
    'seis falhas em 24 h bloqueiam');
  perform pg_temp.check(not public.ai_failures_exceeded('e1000000-0000-0000-0000-000000000002'),
    'o limite é por pessoa');
end $$;
reset role;
do $$ begin
  perform pg_temp.check((select count(*) = 6 from public.ai_failed_attempts), 'registros com mais de 7 dias são apagados');
end $$;

reset role;
rollback;

select 'FOCUS TESTS PASSED' as result;
