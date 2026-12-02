-- Mundo vivo da Jornada de Foco: transição suave entre cenários.
insert into public.app_settings (key, value)
values ('feature_focus_living_world', 0)
on conflict (key) do nothing;
