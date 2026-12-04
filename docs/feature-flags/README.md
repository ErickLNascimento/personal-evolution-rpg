# Feature flags

Cada recurso do app pode ser ligado e desligado pelo Supabase, sem publicar versão nova.
As flags são linhas `feature_<nome>` na tabela `public.app_settings`:

- `value = 1`: ligado.
- `value = 0`: desligado.

## Onde rodar os comandos

No painel do Supabase, abra **SQL Editor** e rode o comando. Outra opção é abrir
**Table Editor → app_settings** e editar a coluna `value` da linha.

## Testar um recurso só no seu aparelho

No build de desenvolvimento (`npx expo run:ios` ou `npx expo start`), a variável
`EXPO_PUBLIC_DEV_FEATURES` em `apps/mobile/.env.local` liga flags só no app de quem roda o Metro,
sem mexer no Supabase:

```bash
EXPO_PUBLIC_DEV_FEATURES=feature_english,feature_data_export
```

Também aceita chaves só de teste: `dev_feedback_prompt_always` faz o pedido de feedback aparecer
sempre que as regras de uso deixarem, ignorando respostas anteriores e a nota já enviada.

Reinicie o Metro depois de mudar (`npx expo start --clear`). Builds de produção ignoram a variável.
O banco continua seguindo a flag real: RPCs de um recurso desligado ainda recusam com `PR050`.

## Quando a mudança vale

- **No app:** na próxima vez que cada pessoa abrir o app (a flag é lida junto com o perfil).
- **No banco:** na hora. Com a flag desligada, as funções que gravam para o recurso recusam a ação
  (erro `PR050`), mesmo para quem chamar a API direto.

Desligar só esconde o recurso e bloqueia novas ações. Os dados já gravados (XP, Cristais,
registros, amizades, compras) continuam guardados e voltam a aparecer quando a flag é religada.

## Ver o estado de todas as flags

```sql
select key, value from public.app_settings where key like 'feature\_%' order by key;
```

## Flags

### Diário de humor: `feature_mood_journal`

Check-in de humor na tela Hoje, cartão de humor em Progresso e itens do diário nas Novidades.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_mood_journal';
-- desligar
update public.app_settings set value = 0 where key = 'feature_mood_journal';
```

### Exportação de dados (LGPD): `feature_data_export`

Botão "Baixar meus dados" em Perfil → Seus dados: um arquivo JSON com tudo o que o app guarda
sobre a pessoa. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_data_export';
-- desligar
update public.app_settings set value = 0 where key = 'feature_data_export';
```

### Ato II dos chefes: `feature_act_2`

Seis chefes novos (Kraken do Perfeccionismo, Quimera da Comparação, Banshee da Culpa, Vampiro da
Insônia, Mímico das Desculpas, Medusa do Gasto) entram no rodízio a partir da semana marcada em
`boss_act2_start_week`. Dali em diante são 12 chefes, alternando novo e antigo, começando por um novo;
as semanas anteriores mantêm o chefe que tiveram. O Bestiário ganha a página do Ato II. **Começa
desligada.** Ligue só depois que a versão com os sprites novos chegar aos testers, e não desligue
depois de começar (as semanas já vividas voltariam aos chefes do Ato I).

```sql
-- marcar a segunda-feira de início (número da semana desde 1970) e ligar
update public.app_settings set value = ('2026-12-07'::date - date '1970-01-01') / 7
  where key = 'boss_act2_start_week';
update public.app_settings set value = 1 where key = 'feature_act_2';
```

### Lembretes ao longo do dia: `feature_reminder_repeat`

Nas missões de contar (ex.: 8 copos de água), o lembrete pode se repetir a cada 1h, 1h30, 2h, 3h ou
4h, do horário do lembrete até o último (padrão 20h), no máximo 12 por dia. São notificações locais
agendadas com data para os próximos 3 dias e reagendadas a cada registro e ao abrir o app: no dia em
que a meta é batida, os restantes não tocam. Colunas `habits.reminder_every_minutes` e
`habits.reminder_until`. Desligada, a opção some do formulário (quem já tem repetição pode
desligá-la) e gravar ou mudar a repetição recusa com `PR050` (gatilho na tabela). **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_reminder_repeat';
-- desligar
update public.app_settings set value = 0 where key = 'feature_reminder_repeat';
```

### Batalha de foco: `feature_focus`

Timer Pomodoro de 15, 25 ou 50 minutos, ligado a uma missão ou como jornada livre. A duração pode
ser trocada antes de iniciar ou durante a sessão, com confirmação de reinício e descarte do
progresso anterior. Enquanto roda, um cenário RPG com herói e grama animados avança por capítulos.
Depois do foco, uma pausa curta de 5 minutos inicia o acampamento; a cada 4 jornadas, a pausa longa
é de 15 minutos. Os descansos ficam neste aparelho, podem ser pulados e não geram registros ou XP.
Ao concluir o foco, a missão Fazer usa `log_habit`; a missão Contar avança pelo contador existente.
O servidor valida o tempo de sessão e evita duplicar registros ou XP. O app tenta agendar uma
notificação local para o fim do timer; isso
requer permissão de notificações. A tabela privada `focus_sessions` guarda as sessões. Desligada, a
tela e a associação de ferramenta somem e `start_focus_session`/`finish_focus_session` recusam com
`PR050`; abandonar uma sessão continua permitido para limpeza. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus';
```

### Salão da Guilda na Jornada de Foco: `feature_focus_guild_hall`

Coloca o herói dentro do **Salão da Guilda** antes de iniciar a aventura (preparação) e durante a
pausa longa de 15 minutos ao concluir o ciclo de 4 sessões do Pomodoro (inclusive no widget com
`feature_widget_pomodoro`), mantendo as 3 pausas curtas de 5 minutos ao ar livre no Acampamento.
Desligada, a preparação e a pausa longa seguem mostrando o cenário anterior (`camp` ou o primeiro
bioma). Não cria tabela pessoal nem RPC de escrita. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_guild_hall';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_guild_hall';
```

### Pesquisa de Arte com Testers (Antes × Depois): `feature_art_survey`

Dispara na tela Hoje (logo após fechar as Novidades) uma tela/modal convidando os testers a abrir o
formulário web interativo com os GIFs **Antes × Depois** dos Heróis (9 classes) e dos 16 Cenários de
Foco (`https://ericklnascimento.github.io/personal-evolution-rpg/pesquisa-arte/`), além de exibir um
atalho em **Perfil → Enviar feedback**. As respostas do formulário são gravadas pela RPC
`public.submit_art_survey` na tabela privada `public.art_survey_responses` (com RLS ligado; quando a
flag está desligada, `submit_art_survey` recusa com `PR050`). **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_art_survey';
-- desligar
update public.app_settings set value = 0 where key = 'feature_art_survey';

-- consultar respostas recebidas dos testers
select created_at, tester_name, hero_rating, guild_loop_rating, fav_heroes, fav_scenes, next_scenes, open_feedback
from public.art_survey_responses
order by created_at desc;
```

### Coleção Expandida do Mercado Arcano: `feature_shop_collection`

Libera os 11 novos cosméticos do Mercado Arcano (novas auras, vestes, cabelos e o novo espaço de
olhos místicos) e os 4 Títulos de Honra compráveis com Cristais (`buy_shop_title`). Com a flag
desligada, os itens e títulos não adquiridos ficam ocultos na Loja e no Relicário e `buy_cosmetic` /
`buy_shop_title` recusam novas compras da coleção com `PR050` (quem já comprou continua podendo
equipar). **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_shop_collection';
-- desligar
update public.app_settings set value = 0 where key = 'feature_shop_collection';
```

### Reiniciar o ciclo do Pomodoro: `feature_focus_cycle_reset`

Mostra o botão **Reiniciar ciclo** abaixo das jornadas do ciclo na tela de Foco, fora da jornada e da
pausa, quando já há ao menos uma jornada concluída no ciclo. Após confirmar, as jornadas do ciclo
voltam a zero e a próxima pausa volta a ser curta. O ciclo fica só no aparelho: não cria tabela
pessoal nem RPC de escrita. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_cycle_reset';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_cycle_reset';
```

### Widgets e Live Activity no iOS: `feature_ios_widgets`

Widget da tela inicial com nível do herói e missões concluídas hoje, além da Live Activity do foco
na Dynamic Island e na tela bloqueada. O widget é somente de leitura; tocar na Live Activity abre
a jornada de foco no app. **Começa desligada.** Requer um build nativo com `expo-widgets`.
Os tamanhos pequeno e médio usam o herói personalizado em pixel art e a paleta escura, roxa e dourada
do app. O retrato é gerado no app e salvo no App Group para a extensão, sem rede ou animação no widget.
O timer usa as mesmas cores, mantendo a largura compacta na Dynamic Island.
No iPhone com `FREE_APPLE_TEAM=1`, a extensão não é incluída e esses recursos ficam
indisponíveis mesmo com a flag ligada. Veja o [build local gratuito](../../README.md#iphone-com-personal-team-gratuito).

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_ios_widgets';
-- desligar
update public.app_settings set value = 0 where key = 'feature_ios_widgets';
```

### Widgets no Android: `feature_android_widgets`

Dois widgets de tela inicial: compacto (alvo 2×2) e horizontal (alvo 4×2), com herói em pixel art,
nível, missões concluídas e barra roxa. **Começa desligada.** Requer um novo build Android com
`expo-widgets`; não funciona no Expo Go nem apenas com EAS Update sobre um build sem os providers.
O app nativo e o Expo Go não compartilham sessão nem snapshots. Para a primeira sincronização,
entre no Ascend! nativo e carregue Hoje; até isso acontecer, os widgets ficam vazios.
Os tamanhos exatos dependem do launcher; o redimensionamento horizontal mantém o modelo escolhido.
Os dois modelos ancoram marca e nível no cabeçalho, data e progresso no rodapé e adaptam o retrato
à área central. O compacto centraliza o contador no rodapé; o horizontal reserva a lateral
direita para o contador e o rótulo das missões.

São snapshots locais, somente leitura, sem novos RPCs ou escrita de XP. A tela Hoje publica depois
da confirmação ou reversão do registro de missão e atualiza ao voltar ao app. Consultar Ontem não
substitui o snapshot de Hoje. O rótulo mostra a data consultada, não promete dados de “hoje” enquanto
o app estiver fechado: o progresso diário não tem atualização periódica nem virada exata à meia-noite.
Retratos são gerados no app, sem rede no widget. Logout, troca de conta e flag desligada limpam
os snapshots quando o app observa a mudança, inclusive invalidando renderizações pendentes.
Com a flag desligada, widgets existentes ficam vazios e sem ação ao toque; o launcher ainda pode listar
os providers instalados pelo build. Com a flag ligada, tocar em qualquer parte abre Hoje pelo Expo Router
(ou Foco quando a flag complementar de Pomodoro estiver ligada e houver um timer ativo),
inclusive com o app fechado. O toque exige um novo APK com o patch nativo de `expo-widgets`;
não pode ser adicionado aos APKs antigos apenas por OTA. Não há ação de concluir missão nem notificação
de foco nesta etapa.

O suporte a `widgetURL` e `focusTimeline` nas props Android e `widgetWidth` no environment é local:
[`expo-widgets+58.0.30.patch`](../../patches/expo-widgets+58.0.30.patch), aplicado pelo
`postinstall` com `patch-package`. Usa um `PendingIntent` direto para a Activity, sem depender
de um listener JavaScript em execução. Ao atualizar `expo-widgets`, revise o patch; falhas de
aplicação interrompem a instalação em vez de gerar um APK sem a ação.

### Ativação dos widgets Android em builds EAS

Em builds EAS (`preview`/`production`), `EXPO_PUBLIC_DEV_FEATURES` é ignorada. Aplique a
[migração Android](../../supabase/migrations/20261130000200_android_widgets.sql) no Supabase usado
pelo build antes de ligar a flag: sem o registro, o `update` abaixo não altera nenhuma linha
e o widget continua vazio. Após ativar, encerre completamente o app, reabra e carregue Hoje
para reler a flag e sincronizar.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_android_widgets';
-- desligar
update public.app_settings set value = 0 where key = 'feature_android_widgets';
```

### Pomodoro nos widgets — `feature_widget_pomodoro`

Default **off**, na migration `20261130000300_widget_pomodoro.sql`. Requer também
`feature_focus` e a flag da plataforma (`feature_android_widgets` ou `feature_ios_widgets`).

```sql
update public.app_settings set value = 1 where key = 'feature_widget_pomodoro'; -- ligar
update public.app_settings set value = 0 where key = 'feature_widget_pomodoro'; -- desligar
```

Os widgets pequeno/compacto e médio/horizontal mostram o mesmo herói e os mesmos biomas
da Jornada, respeitando o rodízio e as flags de cenários. No descanso confirmado pelo app,
mostram o acampamento. Missões e data continuam no rodapé; tocar abre `/focus` durante
o timer e Hoje fora dele. O término restaura o widget normal, sem concluir sessões ou
conceder XP: isso continua sendo responsabilidade dos RPCs existentes.
O cenário e o herói são camadas separadas: só o fundo é recortado, nunca o personagem.
Durante o Pomodoro, o compacto Android passa à composição lateral a partir de 280 dp de largura.

No iOS, a timeline agenda os cenários e o texto nativo faz a contagem regressiva.
No Android, o horário de término (`Até HH:mm`) evita um contador congelado quando o app
é suspenso; o patch agenda as trocas de cenário pelo WorkManager sem depender do Metro
ou de JavaScript em segundo plano. São snapshots estáticos, não animações. O sistema
pode atrasar atualizações (especialmente em economia de bateria); não há garantia de
troca no segundo exato. Não são solicitados alarmes exatos nem serviço em primeiro plano.

Desligar a flag restaura o widget normal; logout, troca de conta ou desligar a flag da
plataforma esvaziam o widget e invalidam trabalho pendente. **Exige um novo APK Android**;
OTA não adiciona o agendamento nativo. A flag não cria tabela de dados pessoais nem RPC
de escrita próprio. Aplique a migration antes dos comandos; reinicie o app para reler flags.

### Refresh do cenário no widget Android — `feature_widget_focus_refresh`

Default **off**, na migration `20261201000100_widget_focus_refresh.sql`. Requer também
`feature_android_widgets`, `feature_widget_pomodoro` e `feature_focus`.

```sql
update public.app_settings set value = 1 where key = 'feature_widget_focus_refresh'; -- ligar
update public.app_settings set value = 0 where key = 'feature_widget_focus_refresh'; -- desligar
```

Exibe um pequeno botão **↻ Atualizar** nos dois tamanhos Android somente durante o foco,
nunca no descanso ou no widget normal. O botão usa a interação nativa de `expo-widgets`
para solicitar uma nova renderização local, sem abrir a Activity do app. A timeline já
persistida determina o cenário pelo horário atual; não sorteia nem adianta etapas.
Se a etapa ainda for a mesma, a imagem também será. Ao terminar o tempo, restaura o widget
normal. Não consulta o servidor, não altera a sessão e não concede XP.

Não adiciona código nativo: pode ser entregue por OTA compatível ao APK que já contém o
patch da timeline do Pomodoro. APKs anteriores ainda precisam daquela atualização nativa.
Aplique a migration antes de ligar a flag; reabra o app para atualizar os flags e o snapshot.
Não há tabela pessoal ou RPC de escrita novo. Desligar a flag remove o botão no próximo
snapshot; o restante do widget e o toque para abrir o Pomodoro continuam iguais.

### Competição de foco: `feature_focus_competition`

Ranking de minutos de foco do dia e da semana entre amigos, aberto pela Batalha de foco (exige
também `feature_focus`). É opt-in: só aparecem você e os amigos que entraram (`join_focus_ranking`).
Conta só sessões concluídas, com teto de 12 h por dia; não dá XP nem Cristais. Desligada, o botão
e a tela somem e `join_focus_ranking`/`focus_leaderboard` recusam com `PR050`; sair do ranking
continua permitido. Com `feature_push` ligada, quem é ultrapassado no ranking do dia recebe um aviso. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_competition';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_competition';
```

### Foco estrito: `feature_focus_strict`

Opção "Foco estrito" ao iniciar uma sessão na Batalha de foco (exige `feature_focus`). Durante a
sessão o app não deixa navegar para outras telas (voltar fica desativado) até concluir ou desistir.
A tela fica acesa até o tempo acabar. Ficar mais de 10 s em segundo plano (inclusive com a tela
bloqueada) ou fechar o app encerra a sessão como abandonada ao voltar; sair depois do fim do tempo
não a perde. Sem internet, a perda fica salva no aparelho, impede a conclusão e é reenviada até o
servidor confirmar.
Quem aplica o bloqueio é o app; o servidor só guarda `focus_sessions.strict`
(`start_strict_focus_session`). Com a flag ligada, o ranking de `feature_focus_competition` conta só
sessões estritas. Desligada, a opção some e `start_strict_focus_session` recusa com `PR050`.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_strict';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_strict';
```

### Prêmio do ranking de foco: `feature_focus_rewards`

Complementa `feature_focus_competition`. Quem fica em 1º lugar da semana passada entre os amigos do
ranking (mínimo 60 min e ao menos um amigo com foco) resgata 50 Cristais, pelo prazo de até 7 dias
depois do fim da semana; o resgate é idempotente (`claim_focus_weekly_reward`, só `coin_transactions`,
sem XP). Desligada, o cartão some e `focus_weekly_reward_status` /
`claim_focus_weekly_reward` recusam com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_rewards';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_rewards';
```

### Duelo de foco 1×1: `feature_focus_duel`

Dentro do ranking de foco (exige `feature_focus` e `feature_focus_competition`). Um amigo que está
no ranking desafia outro: vence quem somar mais minutos de foco concluídos na semana de quem
desafiou (segunda a domingo). Convite, aceite, recusa e cancelamento; um duelo por dupla por semana
e até 3 por pessoa. Sem prêmio. Só os minutos aparecem para o outro. Sair do ranking ou desfazer a
amizade encerra os duelos e esconde os minutos. Com `feature_push` ligada, o
convite e o aceite geram aviso. Desligada, a seção some e `my_focus_duels`, `create_focus_duel`,
`respond_focus_duel` e `cancel_focus_duel` recusam com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_duel';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_duel';
```

### Montanhas do Vento: `feature_focus_mountains`

Adiciona um bioma alpino opcional ao segundo capítulo da Jornada de Foco, com cumes nevados,
pinheiros, abrigo de pedra, capim e estrada antiga. Com a flag desligada, o capítulo usa a floresta
existente. A Batalha de foco também precisa estar ligada. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_mountains';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_mountains';
```

### Pântano Luminoso: `feature_focus_swamp`

Substitui a Ponte no terceiro capítulo da Jornada de Foco por um pântano com neblina, água,
passarela, cogumelos e vaga-lumes. Com a flag desligada, o capítulo usa a Ponte existente.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_swamp';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_swamp';
```

### Cavernas de Cristal: `feature_focus_crystal_caves`

Substitui as Ruínas no quarto capítulo da Jornada de Foco por uma caverna mineral com cristais,
abertura luminosa, ponte de pedra e partículas lentas. Com a flag desligada, usa as Ruínas.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_crystal_caves';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_crystal_caves';
```

### Campos de Lava: `feature_focus_lava_fields`

Substitui a Alvorada no capítulo final da Jornada de Foco por um campo vulcânico com crateras,
fumaça, lava, basalto e brasas. Com a flag desligada, usa a Alvorada. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_lava_fields';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_lava_fields';
```

### Reino das Nuvens: `feature_focus_cloud_realm`

Substitui o Deserto no primeiro capítulo da Jornada de Foco por ilhas flutuantes, templo solar,
mar de nuvens, ponte suspensa e portal luminoso. Com a flag desligada, usa o Deserto. **Começa
desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_cloud_realm';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_cloud_realm';
```

### Floresta Bioluminescente: `feature_focus_bioluminescent_forest`

Substitui o segundo capítulo da Jornada de Foco por uma floresta noturna com riacho luminoso,
fungos, musgo e vaga-lumes. Se a flag das Montanhas também estiver ligada, esta floresta tem
prioridade no capítulo. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_bioluminescent_forest';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_bioluminescent_forest';
```

### Praia ao Luar: `feature_focus_moonlit_beach`

Adiciona ao terceiro capítulo uma praia noturna com farol, palmeiras, ondas e trilha central.
Se o Pântano também estiver ligado, ele mantém prioridade nesse capítulo. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_moonlit_beach';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_moonlit_beach';
```

### Tundra de Neve: `feature_focus_snow_tundra`

Adiciona ao segundo capítulo uma tundra noturna com lua, estrelas, montanhas nevadas, pinheiros,
cabana e rio congelado. Tem prioridade sobre as alternativas do segundo capítulo quando ligada.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_snow_tundra';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_snow_tundra';
```

### Mundo vivo da Jornada: `feature_focus_living_world`

A troca de capítulo na Jornada de Foco deixa de ser um corte seco: o cenário novo surge por um
dissolve em pixels com leve parallax (fade curto com "reduzir movimento"). Cada cenário ganha
atmosfera discreta (vaga-lumes, folhas, neve, brasas, esporos, brilhos na água), fora da área do
relógio e do herói; com "reduzir movimento", metade das partículas e bem mais lentas. Floresta,
ponte e deserto têm fauna rara (pássaros, coelho, peixe, lagarto, gavião): um evento por vez, a
cada ~50–140 s, nenhum com "reduzir movimento". Durante o foco (nunca na pausa), cerca de uma
janela em quatro vira um encontro: um slime vem até o herói, que avança e o derrota com um golpe.
Não grava nada no banco.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_living_world';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_living_world';
```

### Rodízio diário de cenários: `feature_focus_rotation`

Antes de iniciar uma sessão, a Jornada começa sempre na fogueira. A aventura sorteia cinco cenários
por usuário e por dia local, sem repetição enquanto houver opções, mantendo a mesma ordem durante
o dia. Cenários opcionais só entram no sorteio quando suas próprias flags estão ligadas. **Começa
desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_rotation';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_rotation';
```

### Cenário em tela cheia: `feature_focus_expand`

Botão de expandir o cenário da Jornada de Foco em tela cheia. Desligada, o botão some e o cenário
fica só no cartão. Não há RPC envolvida. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_focus_expand';
-- desligar
update public.app_settings set value = 0 where key = 'feature_focus_expand';
```

### Push de verdade: `feature_push`

Avisos com o app fechado (plano completo em `docs/push/README.md`): Fogueira (convites, missões em
equipe, vitórias do bando), Chefes e eventos (chefe novo, prêmio esperando, emboscada, último dia do
Lorde) e Reengajamento (3+ dias sem missão, no máximo 1 por semana). Silêncio das 22h às 8h no fuso
da pessoa e no máximo 3 avisos de chefes + reengajamento por dia. Envio pela Edge Function
`push-dispatch` (pg_cron a cada 5 min). No Android, exige o APK com Firebase. Desligada, o app não
pede permissão nem registra o aparelho, nada entra na fila e `register_push_token`,
`unregister_push_token` e `set_push_settings` recusam com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_push';
-- desligar
update public.app_settings set value = 0 where key = 'feature_push';
```

### Missões em equipe: `feature_duo_quests`

Na Fogueira (e no menu de um amigo), um amigo convida outro para um desafio da semana (segunda a
domingo de quem convida): cada um faz 3, 5 ou 7 missões numa área da vida, ou em qualquer área. Os
dois precisam bater a meta; então cada um resgata 30, 50 ou 80 Cristais, até 7 dias depois do fim da
semana. Até 3 por pessoa por semana, uma por dupla. O parceiro vê só quantas missões você fez, nunca
os nomes dos hábitos. Aparece também na tela Hoje (convite, placar e resgate). Tabela `duo_quests`.
Desligada, nada aparece, `my_duo_quests` devolve lista vazia e `create_duo_quest`,
`respond_duo_quest`, `cancel_duo_quest` e `claim_duo_quest` recusam com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_duo_quests';
-- desligar
update public.app_settings set value = 0 where key = 'feature_duo_quests';
```

### Aviso de convite de amizade: `feature_friend_alerts`

Pedidos de amizade recebidos aparecem sem abrir a Fogueira: um contador na aba Fogueira e um
cartão na tela Hoje com Aceitar, Recusar e Depois ("Depois" tira o convite de Hoje; o contador
continua). O app confere ao abrir, ao voltar para ele e ao entrar em Hoje ou na Fogueira; não é
notificação push. Só leitura (`incoming_friend_requests`); aceitar e recusar continuam em
`respond_friend_request`. Desligada, nada aparece e `incoming_friend_requests` devolve lista vazia.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_friend_alerts';
-- desligar
update public.app_settings set value = 0 where key = 'feature_friend_alerts';
```

### Lorde do mês: `feature_monthly_boss`

Em Desafios, um chefe do rodízio na forma lendária (dourado) fica o mês inteiro: vida de 70% das
missões agendadas no mês, cada missão tira 1. Prêmio em `monthly_boss_reward` (padrão 200 Cristais),
resgatável até o dia 7 do mês seguinte; a vitória fica em `monthly_boss_victories`. Gira pelos 6 do
Ato I, ou pelos 12 quando o Ato II já está no rodízio no dia 1º. Desligada, o Lorde não aparece e
`claim_monthly_boss` recusa com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_monthly_boss';
-- desligar
update public.app_settings set value = 0 where key = 'feature_monthly_boss';
-- mudar o prêmio
update public.app_settings set value = 250 where key = 'monthly_boss_reward';
```

### Patentes dos chefes: `feature_boss_ranks`

Cada vitória contra um chefe o faz voltar uma patente acima (Soldado, Capitão, General, Lorde), com
mais vida, outra cor e prêmio maior. Vida e prêmio por patente ficam na tabela `boss_ranks`. A
vitória conta no resgate e fica em `boss_victories`. Desligada, todo chefe é Soldado, com a vida e
o prêmio de antes. Chefe do bando sem patente por enquanto. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_boss_ranks';
-- desligar
update public.app_settings set value = 0 where key = 'feature_boss_ranks';
-- ajustar a vida (%) e o prêmio de uma patente (0 Soldado, 1 Capitão, 2 General, 3 Lorde)
update public.boss_ranks set hp_pct = 90, reward = 120 where rank = 3;
```

### Fraquezas dos chefes: `feature_boss_weakness`

Cada chefe leva golpe dobrado das missões de uma área da vida (a área do objetivo do hábito):
Golem → Saúde, Hidra → Produtividade, Lich → Carreira, Dragão → Bem-estar, Sombra → Crescimento
pessoal, Basilisco → Relacionamentos. A vida não muda; hábito sem objetivo conta 1. A fraqueza não é
escrita no cartão do chefe: na tela Hoje, a missão da área fraca ganha o selo "×2 no chefe". Desligada, toda missão conta 1. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_boss_weakness';
-- desligar
update public.app_settings set value = 0 where key = 'feature_boss_weakness';
```

### Emboscadas: `feature_ambush`

De vez em quando (sorteio por pessoa: em média 1 a cada 3 semanas, numa quarta ou num sábado) um
minichefe aparece por 2 dias com um desafio curto: Goblin do Atraso (4 missões), Slime da Bagunça (3
de Produtividade), Morcego da Madrugada (os 2 dias perfeitos), Diabrete do Celular (3 de Bem-estar) e
Esqueleto do "Depois" (2 difíceis). Cartão na tela Hoje, aviso às 9h do primeiro dia, resgate até o
dia seguinte ao fim e uma seção no Bestiário. Nunca nas 2 primeiras semanas de uso nem nas férias.
Desligada, nada aparece e `claim_ambush` recusa com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_ambush';
-- desligar
update public.app_settings set value = 0 where key = 'feature_ambush';
```

No build de desenvolvimento, `dev_ambush_preview` em `EXPO_PUBLIC_DEV_FEATURES` mostra uma emboscada
de mentira quando não há uma sorteada (só para ver o cartão; o resgate falha).

### Bestiário: `feature_bestiary`

Capítulo "Bestiário" no Progresso, com os chefes vencidos (caídos, na cor da maior patente) e
silhuetas dos que faltam. Só leitura de `boss_victories`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_bestiary';
-- desligar
update public.app_settings set value = 0 where key = 'feature_bestiary';
```

### Resumo da semana: `feature_weekly_recap`

"Crônica da semana" no topo da aba Progresso, de segunda a quarta, com o balanço da semana
anterior: manchete pela taxa de conclusão, missões, dias perfeitos e XP (comparados com a semana de
antes), o hábito mais constante e se o chefe caiu. Um ponto dourado na aba Progresso avisa até a
pessoa abrir a aba. Só leitura: sem função no banco. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_weekly_recap';
-- desligar
update public.app_settings set value = 0 where key = 'feature_weekly_recap';
```

### Pedido de feedback: `feature_feedback_prompt`

Pop-up "O Oráculo quer ouvir você", com nota de 1 a 5 em gemas e comentário (com nota 1 ou 2,
pergunta o que melhorar). Aparece logo depois de um momento bom (dia perfeito, subir de nível ou
derrotar o chefe), só para quem já usa o app há algum tempo, no máximo uma vez a cada 30 dias, e
nunca mais depois de enviar, de "Não perguntar mais" ou de 3 "Agora não". Desligada, o pop-up não
aparece e `submit_feedback_rating` recusa com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_feedback_prompt';
-- desligar
update public.app_settings set value = 0 where key = 'feature_feedback_prompt';
```

Os números das regras também ficam em `app_settings` e valem na próxima abertura do app:

| Chave | Padrão | O que é |
|---|---|---|
| `feedback_prompt_min_days` | 5 | dias desde o primeiro registro de missão |
| `feedback_prompt_min_missions` | 15 | missões registradas no total |
| `feedback_prompt_cooldown_days` | 30 | intervalo mínimo entre dois pedidos |
| `feedback_prompt_max_dismissals` | 3 | "Agora não" até parar de perguntar |

```sql
-- ex.: pedir mais cedo
update public.app_settings set value = 2 where key = 'feedback_prompt_min_days';
-- notas recebidas (as mais recentes primeiro)
select created_at, rating, message, platform, app_version
from public.feedback where source = 'prompt' order by created_at desc;
```

### Modo férias: `feature_vacation`

Seção "Modo férias" no Perfil e o aviso de férias na tela Hoje. Nos dias de férias nenhum hábito
fica agendado: as missões somem, o streak não conta nem quebra, e chefe da semana, jornadas e
chefe do grupo ignoram o dia. Até 14 dias por período e 30 por ano. Desligada, o app esconde o
recurso e `start_vacation`/`end_vacation` recusam com `PR050`; férias já marcadas continuam
valendo, para não quebrar o streak de quem está viajando. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_vacation';
-- desligar
update public.app_settings set value = 0 where key = 'feature_vacation';
```

### App em inglês: `feature_english`

Seletor de idioma em Perfil e o app em inglês para quem tem o celular em outro idioma que não
português. Desligada, o app fica todo em português. **Começa desligada.**

Traduzido (fases 1 a 3): todas as telas, o conteúdo do jogo (raças, caminhos, estágios, peças do
herói, títulos, chefes, sugestões de recompensa e modelos de hábito do onboarding), notificações,
Novidades e o tour. O Oráculo responde em inglês quando o app manda `locale: "en"`; para isso a
Edge Function precisa estar publicada na versão com esse suporte:
`npx supabase functions deploy ai-plan`. Hábitos e objetivos que o usuário já criou ficam no
idioma em que foram escritos.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_english';
-- desligar
update public.app_settings set value = 0 where key = 'feature_english';
```

### Arte nova dos monstros: `feature_new_boss_art`

Mostra a arte nova dos 12 chefes e dos 5 minichefes. O app leva as duas versões: desligada, volta a
arte antiga na próxima leitura do perfil. Só muda o desenho, sem escrita no banco. Publique o
anúncio das Novidades logo antes de ligar. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_new_boss_art';
-- desligar
update public.app_settings set value = 0 where key = 'feature_new_boss_art';
```

### Arte nova do herói: `feature_new_hero_art`

Mostra a arte nova do herói em todo o app e no retrato do widget, que muda quando a tela Hoje
sincroniza. As escolhas de cada pessoa continuam iguais. Desligada, a arte antiga volta na próxima
leitura do perfil. Publique o anúncio das Novidades logo antes de ligar. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_new_hero_art';
-- desligar
update public.app_settings set value = 0 where key = 'feature_new_hero_art';
```

### Visual oficial da classe: `feature_official_look`

Botão "Usar visual da classe" e opção "Cor da classe" no vestiário. Desligada, ninguém pode mudar
para a cor da classe (`PR050`), mas quem já a usa continua com ela e pode editar o resto do herói.
Versões antigas do app mostram essa cor como carmesim: **ligue só quando todos os testers estiverem
na versão nova**. Publique o anúncio das Novidades logo antes de ligar. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_official_look';
-- desligar
update public.app_settings set value = 0 where key = 'feature_official_look';
```

### Missão em várias áreas: `feature_multi_area`

Seletor "Também conta em" no formulário da missão: até 2 áreas extras além da do objetivo (3 no
total). A missão conta cheia em todas: XP dos atributos, missões e Cristais do caminho, fraquezas
dos chefes, emboscadas, missões em dupla e o título Equilíbrio Perfeito. Desligada, o seletor some,
acrescentar área extra é recusado (`PR050`) e as extras já salvas deixam de contar (voltam ao religar).
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_multi_area';
-- desligar
update public.app_settings set value = 0 where key = 'feature_multi_area';
```

### Volta ao app: `feature_comeback`

Cartão na tela Hoje quando o herói está cansado (2 a 3 dias sem missão) ou adormecido (4 ou mais), com
o bônus de boas-vindas (20 Cristais, uma vez por ausência de 3 dias ou mais, sem férias na pausa; vale
até o dia seguinte ao registro da volta). Também agenda no aparelho a escada de avisos do herói, 2, 4,
7 e 14 dias depois do último dia com missão, às 18h30 (e um aviso no 1º dia de quem ainda não
concluiu nenhuma), respeitando o interruptor de avisos inteligentes do Perfil. Desligada, o cartão
e os avisos somem e `claim_comeback_bonus` recusa com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_comeback';
-- desligar
update public.app_settings set value = 0 where key = 'feature_comeback';
```

### Meta mínima da sequência: `feature_min_goal`

Metade das missões agendadas do dia (arredondada para cima) já mantém a sequência; antes eram todas. O
bônus de dia perfeito continua exigindo todas. Vale no app (tela Hoje, Progresso, marcos, escudos
automáticos e o aviso de sequência em risco) e no banco (`user_streak`, a sequência vista pelos amigos, e
`use_streak_shield`, que recusa com `PR021` um dia que já cumpre a meta). Desligada, vale a regra antiga.
Não há RPC nova que grave: só muda como o dia é contado. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_min_goal';
-- desligar
update public.app_settings set value = 0 where key = 'feature_min_goal';
```

### Sequência em dupla: `feature_duo_streak`

Dois amigos mantêm uma sequência juntos (convite pela Fogueira, até 3 duplas por pessoa). O dia conta
quando os dois cumprem a meta do dia (segue `feature_min_goal`); dia sem missão de um dos dois não
conta nem quebra, com 1 falta perdoada por semana para a dupla. Dá para cutucar o amigo que ainda não
cumpriu (1 por dia): ele vê o recado na tela Hoje (sem push; o aviso com o app fechado depende de
`feature_push`). Desfazer a amizade encerra a dupla. Tabelas `duo_streaks` e `streak_nudges`. Desligada,
`my_duo_streaks` devolve lista vazia e as demais funções recusam com `PR050`. Exige `feature_social`.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_duo_streak';
-- desligar
update public.app_settings set value = 0 where key = 'feature_duo_streak';
```

O link de convite por amizade (`.../site/amigo.html?code=K7Q2PM`, que abre `evolutionrpg://amigo?code=...`)
não tem flag: a página fica em `docs/site/amigo.html` e a tela `amigo` só envia o pedido de amizade.

### Voz do herói: `feature_hero_voice`

O aviso de sequência em risco de hoje vem na voz do herói, com texto do caminho dele. Só afeta os avisos
locais; não há função do banco. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_hero_voice';
-- desligar
update public.app_settings set value = 0 where key = 'feature_hero_voice';
```

### Marcos de sequência: `feature_streak_milestones`

Cena de comemoração quando a sequência chega a 7, 30, 100 e 365 dias (uma vez por marco, no
aparelho), conferida quando o dia de hoje fica perfeito. Sem função do banco. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_streak_milestones';
-- desligar
update public.app_settings set value = 0 where key = 'feature_streak_milestones';
```

### Comemorações novas: `feature_new_celebrations`

Missão concluída com toque firme, brilho no cartão e `+XP` curto (sem o balão flutuante do herói);
a barra de XP enche animada e brilha com o ganho; o dia perfeito vira um selo dourado com o herói em
pose de vitória, e o anel do dia pulsa uma vez. Se o dia perfeito vier junto com nível novo, marco de
sequência ou pedido de feedback, essas cenas esperam o selo terminar. Com movimento reduzido no
aparelho, só há trocas suaves. Desligada, ficam as animações antigas. Sem função do banco.
**Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_new_celebrations';
-- desligar
update public.app_settings set value = 0 where key = 'feature_new_celebrations';
```

### Jornada guiada pelo Oráculo: `feature_oracle_journey`

O atalho "Nova jornada" da tela Hoje e o botão "Forjar com o Oráculo" em Desafios abrem a tela
**Forjar jornada**: a pessoa conta o que quer conquistar, escolhe 21 ou 66 dias e o tempo por dia, e o
Oráculo propõe uma missão-âncora com um juramento (pode ser uma missão que ela já tem e que não está
em outra jornada). "Selar o pacto" cria a missão, se for nova, e começa a jornada de uma vez
(`decide_journey_plan`). Durante a jornada, o pop-up do atalho mostra uma fala do Oráculo para cada
fase (começo, primeira semana, metade, faltas no limite, vitória ou derrota), com textos prontos,
sem IA. Exige o consentimento de IA; até 3 consultas por dia, e "Pedir outra missão" (até 3 por
proposta) não conta. Depende também de `feature_oracle` e `feature_challenges`.
Desligada, a tela some, o atalho volta a abrir Desafios, a Edge Function recusa novos pedidos e trocas,
e `decide_journey_plan` recusa com `PR050`. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_oracle_journey';
-- desligar
update public.app_settings set value = 0 where key = 'feature_oracle_journey';
```

Antes de ligar, publique a Edge Function com o tipo `journey`
(`npx supabase functions deploy ai-plan`).

### Jornada perfeita (100%): `feature_journey_perfect`

Jornadas **novas** só são vencidas cumprindo a missão em todos os dias da agenda: uma falta (dia que
já não aceita registro, ou seja, de anteontem para trás) encerra a jornada como perdida. Dias de
férias continuam fora da conta. Cada jornada guarda a porcentagem com que começou (`journeys.pass_pct`,
gravada por um gatilho no insert): ligar ou desligar a flag não muda as jornadas em andamento, que
seguem com 80% ou 100%. Os textos de Desafios e de Forjar jornada e as instruções do Oráculo
acompanham a flag. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_journey_perfect';
-- desligar
update public.app_settings set value = 0 where key = 'feature_journey_perfect';
```

Aplique a migration `20261204000300_journey_perfect.sql` antes de publicar o app que lê `pass_pct`.

### Horário inteligente: `feature_smart_timing`

O aviso de sequência em risco chega 1h30 depois da hora em que a pessoa costuma concluir as missões
(mediana dos últimos 30 dias, com 8 registros ou mais), entre 12h e 20h30. Sem histórico, fica às
20h30. Sem função do banco. **Começa desligada.**

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_smart_timing';
-- desligar
update public.app_settings set value = 0 where key = 'feature_smart_timing';
```

### Loja: `feature_shop`

Botão e tela da Loja; compra de cosméticos e resgate de recompensas. Cosméticos já comprados
continuam no herói.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_shop';
-- desligar
update public.app_settings set value = 0 where key = 'feature_shop';
```

### Desafios: `feature_challenges`

Tela Desafios e atalho do chefe na tela Hoje; jornadas e resgate do chefe da semana. Jornadas em
andamento ficam paradas enquanto desligado.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_challenges';
-- desligar
update public.app_settings set value = 0 where key = 'feature_challenges';
```

### Social: `feature_social`

Aba Social e tela do grupo; pedidos de amizade, busca por nome, criar e entrar em grupos,
resgate do chefe do grupo. Amizades e grupos ficam guardados.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_social';
-- desligar
update public.app_settings set value = 0 where key = 'feature_social';
```

### Tipos de hábito: `feature_habit_kinds`

Seletor de tipo (Fazer, Evitar, Contar) ao criar hábito. Hábitos que já são Evitar ou Contar
continuam funcionando.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_habit_kinds';
-- desligar
update public.app_settings set value = 0 where key = 'feature_habit_kinds';
```

### Estatísticas por hábito: `feature_habit_stats`

Cartão de estatísticas (taxa, sequências e mapa de calor) na tela do hábito.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_habit_stats';
-- desligar
update public.app_settings set value = 0 where key = 'feature_habit_stats';
```

### Missão relâmpago: `feature_flash_mission`

Sorteio diário, selo com prazo e bônus da missão relâmpago. Concluir missões continua normal.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_flash_mission';
-- desligar
update public.app_settings set value = 0 where key = 'feature_flash_mission';
```

### Escudos de streak: `feature_streak_shields`

Escudos em Progresso, compra e uso automático. Escudos já usados continuam protegendo os dias.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_streak_shields';
-- desligar
update public.app_settings set value = 0 where key = 'feature_streak_shields';
```

### Oráculo (IA): `feature_oracle`

Oráculo nas telas Hábitos e Progresso e no formulário de missão; geração de planos e revisões.
Útil para cortar o custo de IA na hora.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_oracle';
-- desligar
update public.app_settings set value = 0 where key = 'feature_oracle';
```

A troca de sugestões de um plano só é bloqueada depois de publicar a Edge Function com a checagem
da flag (`npx supabase functions deploy ai-plan`).

### Notificações inteligentes: `feature_smart_notifications`

Opção no Perfil e os avisos de streak em risco, missão relâmpago e promoção. Os lembretes de
horário de cada hábito continuam.

```sql
-- ligar
update public.app_settings set value = 1 where key = 'feature_smart_notifications';
-- desligar
update public.app_settings set value = 0 where key = 'feature_smart_notifications';
```

## Linha ausente

- **Recursos antigos** (todos acima, menos o diário de humor, a exportação de dados e o inglês): sem a linha, contam como **ligados**.
  Só `0` desliga.
- **Recursos novos:** sem a linha, contam como **desligados**. Só `1` liga.

Para recriar uma linha apagada:

```sql
insert into public.app_settings (key, value) values ('feature_shop', 1)
on conflict (key) do update set value = excluded.value;
```

## Criar uma flag para um recurso novo

Regra do projeto (AGENTS.md): todo recurso novo nasce atrás de uma flag.

1. Na migration do recurso, insira a flag desligada:
   ```sql
   insert into public.app_settings (key, value) values ('feature_<nome>', 0);
   ```
2. Registre a chave em `FEATURES` (`packages/domain/src/features.ts`).
3. No app, esconda a interface com `useFeature(FEATURES.<nome>)`. Use `FeatureGate` em telas que
   podem ser abertas direto pelo endereço.
4. Nas funções do banco que gravam para o recurso, recuse quando desligada:
   ```sql
   perform public.require_feature('feature_<nome>');
   ```
5. Escreva teste SQL para a flag ligada e desligada.
6. Marque os itens de Novidades do recurso com `flag: 'feature_<nome>'`.
7. Acrescente a flag neste README.
