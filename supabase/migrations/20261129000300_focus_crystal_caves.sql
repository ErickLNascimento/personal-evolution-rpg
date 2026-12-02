-- Cenário opcional Cavernas de Cristal para a Jornada de Foco.
insert into public.app_settings (key, value)
values ('feature_focus_crystal_caves', 0)
on conflict (key) do nothing;
