-- Botão de expandir o cenário da Jornada de Foco em tela cheia (só interface, sem RPC).
insert into public.app_settings (key, value)
values ('feature_focus_expand', 0)
on conflict (key) do nothing;
