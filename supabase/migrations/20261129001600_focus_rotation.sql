-- Rodízio diário de cenários da Jornada de Foco.
insert into public.app_settings (key, value)
values ('feature_focus_rotation', 0)
on conflict (key) do nothing;
