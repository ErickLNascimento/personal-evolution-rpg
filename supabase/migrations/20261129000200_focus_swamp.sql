-- Cenário opcional Pântano Luminoso para a Jornada de Foco.
insert into public.app_settings (key, value)
values ('feature_focus_swamp', 0)
on conflict (key) do nothing;
