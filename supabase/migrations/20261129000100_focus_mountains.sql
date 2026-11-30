-- Cenário opcional Montanhas do Vento para a Jornada de Foco.
insert into public.app_settings (key, value)
values ('feature_focus_mountains', 0)
on conflict (key) do nothing;
