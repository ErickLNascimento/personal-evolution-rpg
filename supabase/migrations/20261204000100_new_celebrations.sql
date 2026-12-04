-- Comemorações novas de missão concluída e dia perfeito.
--   · A flag só escolhe qual animação o app desenha: não há escrita para bloquear (sem PR050).
--   · Começa desligada.
insert into public.app_settings (key, value) values ('feature_new_celebrations', 0);
