# Personal Evolution RPG

App mobile de evolução pessoal com gamificação RPG e IA. Expo (iOS e Android) + Supabase.
O PRD da Fase 1 define o escopo; este repositório está na **Sprint 7 (herói e recompensas)**. Sprint 1: login e cadastro por e-mail, fuso horário, consentimento da IA e logout. Sprint 2: hábitos (criar, editar, arquivar, agenda, meta e objetivo) e a tela **Hoje** ligada ao banco. Sprint 3: tela **Progresso** com nível, streak, XP por dia e revisão semanal. Sprint 4: **Sugestões da IA** (plano inicial e revisão semanal, com aceite por hábito; a chave da IA fica para depois). Sprint 5: **onboarding** no primeiro acesso (nome, áreas de foco, ritmo e primeiros hábitos a partir de modelos). Sprint 6: **redefinir senha** por e-mail e **excluir a conta** pelo app. Sprint 7: **herói e recompensas** — personagem montável (4 classes, peças desbloqueadas por nível, títulos), ficha de atributos por área, animação ao concluir missão, selo de dia perfeito e cena de subida de nível.

## Estrutura

```
apps/mobile/          App Expo (Expo Router, rotas em src/app/)
packages/domain/      Regras puras: XP, nível, streak, agenda por fuso (com testes)
supabase/migrations/  Schema, RLS e funções log_habit / undo_habit_log
supabase/sql-tests/   Testes de RLS e XP em Postgres puro (rodam no CI)
tools/sprites/        Gerador dos sprites pixel art do herói (Python + Pillow)
.github/workflows/    CI: typecheck, lint, testes e banco
```

## Primeiro uso no Windows

Pré-requisitos: Node 22 (`.nvmrc`), Git e VS Code. Para rodar no Android: Android Studio com o SDK, ou o celular com depuração USB.

```powershell
cd Documents\Codex\personal-evolution-rpg
git init
npm install
npm run check          # typecheck + lint + testes
```

Rodar o app:

```powershell
npm start              # abre o Metro; no Android, leia o QR code com o Expo Go
```

No iOS, os widgets e a Live Activity exigem um build nativo: o Expo Go não inclui
o módulo `ExpoWidgets` e esses recursos ficam indisponíveis nele. No Mac, rode
`npm run ios` para compilar e instalar o app no simulador e abra **Ascend!**.
Após adicionar uma dependência nativa, gere um novo build; se o Metro já
estava aberto durante a instalação, reinicie-o com `npm start -- --clear`.

No Android, os widgets compacto (2×2) e horizontal (4×2) também exigem build nativo:
rode `npm run android` com um emulador ou dispositivo conectado. A flag
`feature_android_widgets` começa desligada; para testar localmente, acrescente-a a
`EXPO_PUBLIC_DEV_FEATURES` em `.env.local` e reinicie o Metro. Abra Hoje para sincronizar
e adicione o modelo pelo seletor de widgets do launcher. O widget mostra a data do último
snapshot; não atualiza periodicamente com o app fechado. Veja os
[controles da flag e limites](docs/feature-flags/README.md#widgets-no-android-feature_android_widgets).
Abra o **Ascend! nativo** (ícone de escudo pixelado roxo e dourado), não o Expo Go.
Estar conectado ao Metro pelo Expo Go não sincroniza os widgets do APK; o login também
precisa ser feito no app nativo. Antes da primeira sincronização, os widgets ficam vazios.

Sem `.env.local`, a tela **Hoje** roda em modo demonstração, com dados em memória.

### Ligar o Supabase (projeto na nuvem)

O projeto Supabase da equipe é o de **produção**: guarda as contas e o progresso de quem usa o app. Teste migrations antes (testes SQL locais e CI) e só rode `db push` nele com uma entrega aprovada. Para experimentar, use o modo demonstração ou um projeto seu.

1. Crie um projeto em supabase.com (plano gratuito).
2. Copie `apps/mobile/.env.example` para `apps/mobile/.env.local` e preencha a URL e a anon key.
3. Aplique as migrations pela CLI:

```powershell
npx supabase login
npx supabase link --project-ref SEU_PROJECT_REF
npx supabase db push
```

Nunca coloque a `service_role` key no app nem no git.

### Redefinir senha (links do e-mail)

No painel do Supabase, em **Authentication → URL Configuration → Redirect URLs**, adicione:

- `evolutionrpg://**` (builds do app)
- `exp://**` (Expo Go, em desenvolvimento)

O e-mail padrão do Supabase só envia para membros da equipe do projeto e tem limite por hora; para usuários reais, configure um SMTP próprio em **Authentication → SMTP Settings**.

### Excluir conta (Edge Function `delete-account`)

```powershell
npx supabase functions deploy delete-account --use-api
```

### Ligar a IA (Edge Function `ai-plan`)

A função usa o **Gemini** (API Interactions do Google) quando existe o segredo `GEMINI_API_KEY`, e o Claude como
alternativa se houver `ANTHROPIC_API_KEY` sem a do Gemini. As chaves ficam só nos segredos do Supabase, nunca no app.

```powershell
npx supabase secrets set "GEMINI_API_KEY=..."            # ou pelo painel: Edge Functions → Secrets
npx supabase functions deploy ai-plan --use-api           # só se mudar o código da função
```

- Ordem de tentativas (só passa adiante se o anterior estiver sobrecarregado, sem cota ou demorando):
  1. `gemini-3.8-flash` (até 40 s) → 2. `gemini-3.5-flash-lite` (até 30 s) → 3. Groq `openai/gpt-oss-120b` (até 40 s),
     se houver o segredo `GROQ_API_KEY`. Uma chave da xAI (`xai-…`) nesse mesmo segredo usa o Grok no lugar do Groq.
- Modelos trocáveis pelos segredos `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`, `GROQ_MODEL` e `XAI_MODEL`.
- Limites: 3 planos iniciais por dia e 2 revisões por semana por usuário, e só com a permissão da IA ativa no Perfil.
- Testes offline dos prompts e das restrições das respostas:
  `deno test --config supabase/deno.json supabase/functions/ai-plan/` (usa dados sintéticos e não chama provedores de IA).

## Regras do projeto

- **XP só é gravado pelo banco**, pelas funções `log_habit` e `undo_habit_log`. O app nunca insere em `xp_transactions`, e a IA nunca altera XP.
- **Regras de negócio ficam em `packages/domain`**, sem React nem Supabase, sempre com teste.
- **`ios/` e `android/` não vão para o git.** Configuração nativa só em `app.json` (Continuous Native Generation).
- Instale libs nativas com `npx expo install`, nunca `npm install` direto.
- Quebra de linha LF em tudo (`.gitattributes` e `.editorconfig`), para o projeto abrir igual no Windows e no Mac.

## Build de teste (EAS)

O projeto está ligado ao EAS (`@ericklnascimento/personal-evolution-rpg`). O `.env.local` não vai para o build
(está no `.gitignore`): a URL e a chave publishable do Supabase ficam nas variáveis de ambiente do EAS
(`development`, `preview` e `production`), lidas pelo perfil em `eas.json`.
A `.easignore` mantém as exclusões do Git e deixa configurações locais de ferramentas e IDE
fora do envio. Ao mudar os arquivos ignorados no Git, mantenha essas exclusões sincronizadas.

```powershell
cd apps\mobile
npx eas-cli@latest build --platform android --profile preview   # APK para instalar no Android
```

Para distribuir builds iOS pelo EAS, é necessária uma conta Apple Developer paga.
Para testar widgets e Live Activities sem essa conta, use o simulador iOS no Mac
com `npm run ios`; o Expo Go não suporta esses recursos.

## Migrar para o Mac

1. Instale Xcode, Command Line Tools, Homebrew, CocoaPods (`brew install cocoapods`) e Node 22.
2. `git clone` do repositório e `npm ci`.
3. Copie o `apps/mobile/.env.local` manualmente (ele não está no git).
4. Com o iPhone conectado: `cd apps/mobile && npx expo run:ios --device`. Escolha uma equipe Apple Developer paga para usar widgets.

### iPhone com Personal Team gratuito

Esse tipo de equipe não permite Push Notifications nem App Groups. O modo local
`FREE_APPLE_TEAM=1` remove Push e a extensão de widgets; o restante do app, incluindo
o timer de foco e os lembretes locais, continua disponível. Widgets e Live Activity
continuam nos builds normais do simulador e da equipe paga; builds EAS ignoram esse modo.

Ao trocar de modo, pare o Metro e regenere o projeto iOS para remover as capabilities
e o target anteriores. **`--clean` substitui a pasta iOS gerada; preserve antes
qualquer alteração nativa local.**

```bash
cd apps/mobile
FREE_APPLE_TEAM=1 npx expo prebuild --platform ios --clean
FREE_APPLE_TEAM=1 npx expo run:ios --device
```

Para voltar aos widgets, pare o Metro e repita os dois comandos sem `FREE_APPLE_TEAM=1`
(no simulador, omita `--device`). Se iniciar o Metro separadamente, use o mesmo modo.

## Testes

| Comando | O que testa |
| --- | --- |
| `npm test` | Regras de XP, nível, streak e agenda (Jest) |
| `npm run typecheck` | TypeScript em todos os pacotes |
| `npm run lint` | ESLint do app |
| CI `database` | Migrations, RLS entre usuários, idempotência de XP, desfazer e bônus de dia perfeito |
