-- Respostas da IA descartadas (formato ou regras inválidas) também custam: ficam registradas por
-- 7 dias, sem o conteúdo, e 6 em 24 h pausam novos pedidos. Não contam na cota de planos.

create table public.ai_failed_attempts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles (id) on delete cascade,
  tokens_used integer not null default 0 check (tokens_used >= 0),
  created_at timestamptz not null default now()
);

create index ai_failed_attempts_user_idx on public.ai_failed_attempts (user_id, created_at);

-- Sem políticas: só as funções abaixo, chamadas pela Edge Function, acessam a tabela.
alter table public.ai_failed_attempts enable row level security;
revoke all on public.ai_failed_attempts from anon, authenticated;

create or replace function public.record_ai_failure(p_user_id uuid, p_tokens integer)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  delete from public.ai_failed_attempts where created_at < now() - interval '7 days';
  insert into public.ai_failed_attempts (user_id, tokens_used)
  values (p_user_id, greatest(coalesce(p_tokens, 0), 0));
end;
$$;

create or replace function public.ai_failures_exceeded(p_user_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select count(*) >= 6 from public.ai_failed_attempts
  where user_id = p_user_id and created_at > now() - interval '24 hours'
$$;

revoke execute on function public.record_ai_failure(uuid, integer) from public, anon, authenticated;
revoke execute on function public.ai_failures_exceeded(uuid) from public, anon, authenticated;
grant execute on function public.record_ai_failure(uuid, integer) to service_role;
grant execute on function public.ai_failures_exceeded(uuid) to service_role;
