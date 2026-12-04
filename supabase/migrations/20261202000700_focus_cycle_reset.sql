-- Botão "Reiniciar ciclo" na tela de Foco: zera as jornadas do ciclo do Pomodoro (só no aparelho).
insert into public.app_settings (key, value)
values ('feature_focus_cycle_reset', 0)
on conflict (key) do nothing;
