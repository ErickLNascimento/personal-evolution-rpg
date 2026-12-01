This is an Expo/React Native mobile application (monorepo: `apps/mobile`, `packages/domain`, `supabase/`). Prioritize mobile-first patterns, performance, and cross-platform compatibility.

## Project rules (Personal Evolution RPG)

- Para melhorar cenários, fundos, paisagens, acampamentos, ruínas, florestas, tiles ou sprites de qualquer tela, use obrigatoriamente a skill [rpg-spritesheet](/.github/skills/rpg-spritesheet/SKILL.md). Siga o pipeline pixel art: planeje os frames-chave, use a paleta existente (em arte pronta, mantenha as cores e avise sobre diferenças), gere/atualize PNG + JSON em `apps/mobile/assets/sprites/` e previews em uma pasta `_preview` dentro de `tools/sprites/out/`, revise como a skill pede e, em arte nova, refaça até a silhueta, a textura e a animação ficarem consistentes. Não substitua cenários existentes por formas geométricas feitas diretamente em SVG sem esse fluxo.
- Para pixel art nova do app, o padrão é o gerador Python de `rpg-spritesheet`. Para animação 2D desenhada à mão, use [rpg-opentoonz](/.github/skills/rpg-opentoonz/SKILL.md), não Blender; se for pixel art do app, siga também `rpg-spritesheet`. Mostre previews do processo e o resultado final e explique as alterações feitas.
- Use [rpg-blender](/.github/skills/rpg-blender/SKILL.md) para trabalhos que precisem de modelagem, cenas, câmera/iluminação ou renders 3D; não o prefira ao OpenToonz para animação 2D.
- Use [rpg-animation-tools](/.github/skills/rpg-animation-tools/SKILL.md) para escolher um editor externo ou importar arte pronta (Pixelorama, LDtk, Tiled, LibreSprite, Aseprite). Só envie arte a sites ou serviços externos com autorização do usuário.
- As skills de arte em `.github/skills/` têm prioridade sobre cópias com o mesmo nome em outros lugares (por exemplo, a `rpg-spritesheet` sincronizada na conta). Leia a versão do repositório.

- UI text is in Brazilian Portuguese.
- Business rules (XP, levels, streak, schedule) live in `packages/domain` as pure TypeScript with Jest tests. Never duplicate them in screens.
- XP is written only by the database functions `log_habit` / `undo_habit_log`. The app and the AI never insert into `xp_transactions`.
- OmniRoute (AI gateway) is a local development tool only. Never wire it into the app or the `ai-plan` Edge Function, never put it in Supabase secrets or CI, and never send real user data through it. Production AI providers are only those listed in the privacy policy.
- Every table with personal data has RLS. Any migration change must keep `supabase/sql-tests/10_rls_and_xp.test.sql` passing; add a test for new rules.
- Run `npm run check` from the repo root before declaring a task done.
- Every update shipped to users (new build or EAS Update) with user-visible changes must add an entry at the top of `RELEASE_NOTES` in `packages/domain/src/whatsNew.ts` (next `version`, short items in Portuguese, optional `route`). The app shows it as a "Novidades" tour. The app shows all items on a single "Novidades" screen: each new feature needs a one-line `summary` (≤ 90 chars, also in `en.summary`); bug fixes use `kind: 'fix'` and appear only as a one-line note (the `text`, ≤ 120 chars) in a list at the end.
- Every new user-facing feature ships behind a feature flag the team manages in Supabase:
  - a row `feature_<name>` in `public.app_settings`, inserted by the feature's migration with value `0` (off; `1` = on);
  - the key registered in `FEATURES` (`packages/domain/src/features.ts`) and read in the app with `useFeature`;
  - when off, the app hides the feature's UI, and every RPC that writes for it raises `PR050` (see `save_mood_entry`), with a SQL test for both states;
  - its "Novidades" items carry `flag: 'feature_<name>'`;
  - add the flag and its on/off commands to `docs/feature-flags/README.md`.
- Trello is the sprint board (https://trello.com/b/aYTa9kiT/personal-evolution-rpg). Columns, in order: `Backlog`, `A fazer` (current sprint), `Em andamento`, `Em teste`, `Concluído`.
  - When starting any development (feature, fix, migration, refactor), first create a card for it (title in Portuguese, short description, link to the PR/branch when it exists) in `A fazer` and move it to `Em andamento` as work begins.
  - Move the card as the work advances: `Em teste` when the code is done and `npm run check` passes (waiting on device/QA validation), `Concluído` only after it is verified and shipped. Pending follow-ups (e.g. legal review) get their own card in `Backlog` or `A fazer`.
  - Call the Trello REST API with `curl` using `TRELLO_KEY` and `TRELLO_TOKEN` from the environment. Never write these credentials to the repo, docs, logs or commit messages; if they are missing, ask the user.

## Expo has changed — do not trust your training data

Expo ships breaking changes every SDK release. APIs you remember are likely renamed, moved, or removed. Before writing any code that touches an Expo, EAS, or React Native API:

1. Read the major version of the `expo` package in `package.json`.
2. Fetch the matching versioned docs: `https://docs.expo.dev/versions/v<major>.0.0/`
3. For anything else, fetch https://docs.expo.dev/llms.txt — an index of all Expo docs with corrections to common LLM misconceptions. Follow its links to the specific page you need; never answer from memory.

## Commands

Use `bunx` instead of `npx` if the project uses bun (`bun.lock` present).

```bash
npx expo install <package>  # ALWAYS use instead of npm/yarn/pnpm/bun add — resolves SDK-compatible versions
npx expo start              # start the dev server
npx expo lint               # lint
npx tsc --noEmit            # typecheck
npx expo-doctor             # diagnose dependency and config issues
npx expo install --fix      # fix incompatible package versions
```

Run lint and typecheck before declaring any task done.

## Navigation & Routing

- Use **Expo Router** for all navigation. Routes live in `apps/mobile/src/app/` — every file there is a screen, `_layout.tsx` files define navigators. Keep non-route code (components, hooks, utils) outside `src/app/`.
- Import `Link`, `router`, and `useLocalSearchParams` from `expo-router`.
- Docs: https://docs.expo.dev/router/introduction.md

## Building with EAS

Use EAS to build, sign, and submit the app in the cloud (`eas build`, `eas submit`) and to ship over-the-air updates (`eas update`) — no local Xcode or Android Studio required. Run EAS CLI as `bunx eas-cli <command>` in Bun projects, or `npx eas-cli@latest <command>` otherwise; substitute that for bare `eas` in docs examples.
Docs: https://docs.expo.dev/eas/index.md

## Rules

- If `ios/` and `android/` directories do not exist, they are generated (Continuous Native Generation). Never create or edit them by hand — configure native behavior in `app.json` and config plugins.
- Expo Go only includes its bundled native modules. After adding a library with native code, the app needs a development build: `npx expo run:ios|android` locally, or `eas build --profile development`.
- Prefer recommended Expo modules over third-party libraries, and check your available skills before adding dependencies. Docs: https://docs.expo.dev/versions/latest/index.md
