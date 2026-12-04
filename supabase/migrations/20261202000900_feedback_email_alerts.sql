-- Alerta assíncrono por e-mail (via pg_net + FormSubmit) quando chega nova resposta na Pesquisa
-- de Arte (`public.art_survey_responses`) ou no Feedback interno do app (`public.feedback`).
--   · O endereço de destino fica apenas no Supabase Vault (`name = 'feedback_alert_email'`),
--     nunca no código-fonte. Se o segredo não existir (ex.: CI / desenvolvimento) ou `pg_net`
--     não estiver disponível, o gatilho é um no-op silencioso e nunca bloqueia a gravação.
--   · Privacidade (LGPD): o alerta envia apenas metadados agregados/não pessoais (tipo, notas e
--     votos de cenários/classes) + link para ler o comentário completo no painel do Supabase.

do $$
begin
  execute 'create extension if not exists pg_net';
exception when others then
  null;
end $$;

create or replace function public.notify_new_feedback_email()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_dest text;
  v_headers jsonb;
  v_body jsonb;
begin
  if to_regnamespace('vault') is null or to_regnamespace('net') is null then
    return new;
  end if;

  execute 'select decrypted_secret from vault.decrypted_secrets where name = $1 limit 1'
    into v_dest
    using 'feedback_alert_email';

  if v_dest is null or btrim(v_dest) = '' then
    return new;
  end if;

  v_headers := jsonb_build_object(
    'Content-Type', 'application/json',
    'Accept', 'application/json',
    'Origin', 'https://ericklnascimento.github.io',
    'Referer', 'https://ericklnascimento.github.io/personal-evolution-rpg/pesquisa-arte/'
  );

  if tg_table_name = 'art_survey_responses' then
    v_body := jsonb_build_object(
      '_subject', format('🎨 Nova Pesquisa de Arte (Heróis %s/5 · Guilda %s/5) — Personal Evolution RPG',
                         new.hero_rating, new.guild_loop_rating),
      '_template', 'table',
      '_captcha', 'false',
      'Origem', 'Pesquisa Antes × Depois (Heróis & Cenários)',
      'Nota_Herois_v1_x_v2', format('%s / 5', new.hero_rating),
      'Nota_Ciclo_Guilda', format('%s / 5', new.guild_loop_rating),
      'Classes_Favoritas', coalesce(nullif(array_to_string(new.fav_heroes, ', '), ''), '(nenhuma marcada)'),
      'Top_Cenarios', coalesce(nullif(array_to_string(new.fav_scenes, ', '), ''), '(nenhum marcado)'),
      'Votos_Proximos_Cenarios', coalesce(nullif(array_to_string(new.next_scenes, ', '), ''), '(nenhum marcado)'),
      'Ritmo_e_Mundo_Vivo', format('Ritmo: %s | Mundo vivo: %s', new.calm_pace, new.living_world),
      'Tem_Comentario_Escrito', case when new.hero_comment is not null or new.open_feedback is not null then 'Sim (abra o Supabase para ler)' else 'Não' end,
      'Abrir_no_Supabase', 'https://supabase.com/dashboard/project/xkpvisagvqiqtmwihwac/editor'
    );
  else
    v_body := jsonb_build_object(
      '_subject', format('💬 Novo Feedback no App (%s%s) — Personal Evolution RPG',
                         new.kind,
                         case when new.rating is not null then format(' · %s/5', new.rating) else '' end),
      '_template', 'table',
      '_captcha', 'false',
      'Origem', format('App (%s · %s)', coalesce(new.source, 'form'), coalesce(new.platform, 'n/d')),
      'Categoria', new.kind,
      'Nota', coalesce(new.rating::text || ' / 5', '—'),
      'Tem_Mensagem_Escrita', case when new.message is not null and btrim(new.message) <> '' then 'Sim (abra o Supabase para ler)' else 'Não' end,
      'Abrir_no_Supabase', 'https://supabase.com/dashboard/project/xkpvisagvqiqtmwihwac/editor'
    );
  end if;

  execute 'select net.http_post(url := $1, body := $2, headers := $3)'
    using ('https://formsubmit.co/ajax/' || btrim(v_dest)), v_body, v_headers;

  return new;
exception when others then
  return new;
end;
$$;

revoke all on function public.notify_new_feedback_email() from public, anon, authenticated;

drop trigger if exists trg_art_survey_email_alert on public.art_survey_responses;
create trigger trg_art_survey_email_alert
  after insert on public.art_survey_responses
  for each row
  execute function public.notify_new_feedback_email();

drop trigger if exists trg_feedback_email_alert on public.feedback;
create trigger trg_feedback_email_alert
  after insert on public.feedback
  for each row
  execute function public.notify_new_feedback_email();
