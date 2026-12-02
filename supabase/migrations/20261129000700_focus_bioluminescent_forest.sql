-- Cenário opcional Floresta Bioluminescente para a Jornada de Foco.
insert into public.app_settings (key, value)
values ('feature_focus_bioluminescent_forest', 0)
on conflict (key) do nothing;
