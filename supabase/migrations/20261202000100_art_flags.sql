-- Arte nova e visual oficial das classes (docs/superpowers/specs/2026-12-01-arte-nova-e-visual-oficial-design.md).
--   · As duas flags de arte só escolhem qual sprite o app desenha: não há escrita para bloquear.
--   · O bloqueio de feature_official_look (PR050) vem em outra migration.
-- Todas começam desligadas.
insert into public.app_settings (key, value) values
  ('feature_new_boss_art', 0),
  ('feature_new_hero_art', 0),
  ('feature_official_look', 0);
