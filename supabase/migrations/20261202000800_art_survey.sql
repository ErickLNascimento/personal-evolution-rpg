-- Pesquisa visual com testers (Antes x Depois: Heróis e Cenários da Jornada de Foco).
--   · Tabela privada `public.art_survey_responses` com RLS ativo e sem leitura pelo cliente:
--     apenas a equipe consulta as respostas pelo SQL Editor / Table Editor do Supabase.
--   · Gravação somente via `public.submit_art_survey(...)`, protegida por `feature_art_survey`
--     (desligada = erro `PR050`). Aceita chamadas autenticadas ou pelo formulário web público (`anon`).

insert into public.app_settings (key, value)
values ('feature_art_survey', 0)
on conflict (key) do nothing;

create table if not exists public.art_survey_responses (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete set null,
  tester_name text check (tester_name is null or char_length(tester_name) <= 80),
  hero_rating smallint not null check (hero_rating between 1 and 5),
  fav_heroes text[] not null default '{}' check (coalesce(array_length(fav_heroes, 1), 0) <= 9),
  hero_comment text check (hero_comment is null or char_length(hero_comment) <= 500),
  guild_loop_rating smallint not null check (guild_loop_rating between 1 and 5),
  reform_ratings jsonb not null default '{}'::jsonb check (jsonb_typeof(reform_ratings) = 'object'),
  fav_scenes text[] not null default '{}' check (coalesce(array_length(fav_scenes, 1), 0) <= 5),
  calm_pace text not null check (calm_pace in ('ideal', 'mais_lento', 'mais_vivo')),
  living_world text not null check (living_world in ('adoro_ambos', 'so_animais', 'so_paisagem', 'quero_mais')),
  next_scenes text[] not null default '{}' check (coalesce(array_length(next_scenes, 1), 0) <= 2),
  open_feedback text check (open_feedback is null or char_length(open_feedback) <= 1000),
  created_at timestamptz not null default now()
);

alter table public.art_survey_responses enable row level security;
revoke all on public.art_survey_responses from public, anon, authenticated;

create or replace function public.submit_art_survey(
  p_hero_rating integer,
  p_guild_loop_rating integer,
  p_calm_pace text,
  p_living_world text,
  p_tester_name text default null,
  p_fav_heroes text[] default '{}',
  p_hero_comment text default null,
  p_reform_ratings jsonb default '{}'::jsonb,
  p_fav_scenes text[] default '{}',
  p_next_scenes text[] default '{}',
  p_open_feedback text default null
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_id uuid;
  v_name text := nullif(btrim(coalesce(p_tester_name, '')), '');
  v_hero_comment text := nullif(btrim(coalesce(p_hero_comment, '')), '');
  v_open_feedback text := nullif(btrim(coalesce(p_open_feedback, '')), '');
begin
  perform public.require_feature('feature_art_survey');

  if p_hero_rating is null or p_hero_rating not between 1 and 5 then
    raise exception 'Nota dos heróis inválida' using errcode = '22023';
  end if;
  if p_guild_loop_rating is null or p_guild_loop_rating not between 1 and 5 then
    raise exception 'Nota do ciclo da guilda inválida' using errcode = '22023';
  end if;
  if p_calm_pace is null or p_calm_pace not in ('ideal', 'mais_lento', 'mais_vivo') then
    raise exception 'Ritmo inválido' using errcode = '22023';
  end if;
  if p_living_world is null or p_living_world not in ('adoro_ambos', 'so_animais', 'so_paisagem', 'quero_mais') then
    raise exception 'Opção de mundo vivo inválida' using errcode = '22023';
  end if;
  if v_name is not null and char_length(v_name) > 80 then
    raise exception 'Nome longo demais' using errcode = '22023';
  end if;
  if v_hero_comment is not null and char_length(v_hero_comment) > 500 then
    raise exception 'Comentário longo demais' using errcode = '22023';
  end if;
  if v_open_feedback is not null and char_length(v_open_feedback) > 1000 then
    raise exception 'Sugestão longa demais' using errcode = '22023';
  end if;
  if coalesce(array_length(p_fav_heroes, 1), 0) > 9 then
    raise exception 'Classes demais selecionadas' using errcode = '22023';
  end if;
  if coalesce(array_length(p_fav_scenes, 1), 0) > 5 then
    raise exception 'Escolha até 5 cenários favoritos' using errcode = '22023';
  end if;
  if coalesce(array_length(p_next_scenes, 1), 0) > 2 then
    raise exception 'Vote em até 2 novos cenários' using errcode = '22023';
  end if;
  if p_reform_ratings is null or jsonb_typeof(p_reform_ratings) <> 'object' then
    raise exception 'Avaliação das reformas inválida' using errcode = '22023';
  end if;

  insert into public.art_survey_responses (
    user_id, tester_name, hero_rating, fav_heroes, hero_comment,
    guild_loop_rating, reform_ratings, fav_scenes, calm_pace,
    living_world, next_scenes, open_feedback
  )
  values (
    auth.uid(), v_name, p_hero_rating, coalesce(p_fav_heroes, '{}'), v_hero_comment,
    p_guild_loop_rating, p_reform_ratings, coalesce(p_fav_scenes, '{}'), p_calm_pace,
    p_living_world, coalesce(p_next_scenes, '{}'), v_open_feedback
  )
  returning id into v_id;

  return v_id;
end;
$$;

grant execute on function public.submit_art_survey(
  integer, integer, text, text, text, text[], text, jsonb, text[], text[], text
) to anon, authenticated;
