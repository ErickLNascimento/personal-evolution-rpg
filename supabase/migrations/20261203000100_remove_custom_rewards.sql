-- Remove o sistema de auto-recompensas personalizadas (`custom_rewards`, `reward_redemptions` e
-- `redeem_reward`), preservando integralmente o histórico de saldo em `public.coin_transactions`
-- e atualizando `public.export_my_data()` (LGPD).

drop function if exists public.redeem_reward(uuid);
drop function if exists public.redeem_reward__impl(uuid);

drop table if exists public.reward_redemptions;
drop table if exists public.custom_rewards;

create or replace function public.export_my_data()
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_user uuid := auth.uid();
  v_out jsonb;
  v_rows jsonb;
  t text;
begin
  if v_user is null then
    raise exception 'Não autenticado' using errcode = '42501';
  end if;
  perform public.require_feature('feature_data_export');

  v_out := jsonb_build_object(
    'formato', 'Personal Evolution RPG: exportação de dados pessoais (LGPD), versão 1',
    'gerado_em', now(),
    'conta', jsonb_build_object(
      'id', v_user,
      'email', (select u.email from auth.users u where u.id = v_user)
    ),
    'perfil', (select to_jsonb(p) from public.profiles p where p.id = v_user)
  );

  foreach t in array array[
    'objectives', 'habits', 'habit_logs', 'habit_counts', 'xp_transactions', 'coin_transactions',
    'user_titles', 'user_unlocks', 'user_cosmetics', 'hero_history', 'flash_missions',
    'streak_shield_uses', 'ai_plans', 'journeys',
    'mood_entries', 'feedback', 'group_members', 'vacations', 'boss_victories', 'ambush_victories', 'monthly_boss_victories',
    'push_tokens', 'push_settings', 'focus_sessions', 'focus_ranking_members'
  ] loop
    execute format(
      'select coalesce(jsonb_agg(to_jsonb(x) - ''user_id''), ''[]''::jsonb) from public.%I x where x.user_id = $1', t)
      into v_rows using v_user;
    v_out := v_out || jsonb_build_object(t, v_rows);
  end loop;

  v_out := v_out || jsonb_build_object(
    'friendships', coalesce((
      select jsonb_agg(jsonb_build_object(
        'outro_usuario', case when f.requester = v_user then f.addressee else f.requester end,
        'enviado_por_mim', f.requester = v_user,
        'status', f.status,
        'criado_em', f.created_at,
        'aceito_em', f.accepted_at))
      from public.friendships f where v_user in (f.requester, f.addressee)), '[]'::jsonb),
    'groups', coalesce((
      select jsonb_agg(jsonb_build_object('id', g.id, 'nome', g.name, 'sou_dono', g.owner = v_user,
                                          'criado_em', g.created_at))
      from public.groups g join public.group_members m on m.group_id = g.id and m.user_id = v_user), '[]'::jsonb),
    'duo_quests', coalesce((
      select jsonb_agg(jsonb_build_object(
        'outro_usuario', case when q.inviter = v_user then q.partner else q.inviter end,
        'convidei', q.inviter = v_user,
        'semana', q.week_start, 'area', q.category, 'meta', q.target, 'status', q.status,
        'resgatei_em', case when q.inviter = v_user then q.inviter_claimed_at else q.partner_claimed_at end,
        'criado_em', q.created_at))
      from public.duo_quests q where v_user in (q.inviter, q.partner)), '[]'::jsonb),
    'focus_duels', coalesce((
      select jsonb_agg(jsonb_build_object(
        'outro_usuario', case when d.challenger = v_user then d.opponent else d.challenger end,
        'desafiei', d.challenger = v_user,
        'semana', d.week_start, 'status', d.status,
        'criado_em', d.created_at, 'aceito_em', d.accepted_at))
      from public.focus_duels d where v_user in (d.challenger, d.opponent)), '[]'::jsonb)
  );
  return v_out;
end;
$$;

revoke execute on function public.export_my_data() from public, anon;
grant execute on function public.export_my_data() to authenticated;
