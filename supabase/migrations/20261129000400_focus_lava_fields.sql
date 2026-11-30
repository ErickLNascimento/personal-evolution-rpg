-- Cenário opcional Campos de Lava para a Jornada de Foco.
insert into public.app_settings (key, value)
values ('feature_focus_lava_fields', 0)
on conflict (key) do nothing;
