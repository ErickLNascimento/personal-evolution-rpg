-- Visual oficial das classes: o app grava profiles.hero direto, sem RPC. Com feature_official_look
-- desligada, mudar a roupa para 'oficial' é recusado (PR050). Quem já usa o visual continua com ele,
-- pode editar o resto do herói e pode trocar a roupa.
create function public.profiles_official_look_flag()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  if new.hero->>'outfit' = 'oficial' and old.hero->>'outfit' is distinct from 'oficial' then
    perform public.require_feature('feature_official_look');
  end if;
  return new;
end;
$$;
create trigger profiles_official_look_flag before update of hero on public.profiles
  for each row execute function public.profiles_official_look_flag();

revoke execute on function public.profiles_official_look_flag() from public, anon, authenticated;
