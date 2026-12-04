-- Salão da Guilda na preparação da aventura e na pausa longa de 15 min do Pomodoro.
insert into public.app_settings (key, value)
values ('feature_focus_guild_hall', 0)
on conflict (key) do nothing;
