# Plano de implementação: arte nova e visual oficial

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lançar a arte nova de monstros e heróis com retorno por flag e oferecer um visual oficial opcional para cada classe.

**Architecture:** As duas versões da arte ficam em pastas separadas, e flags globais escolhem qual carregar. O herói usa um cache que guarda só a versão ativa. O visual oficial é a cor de roupa `oficial`, resolvida pelo kit em `packages/domain`.

**Tech Stack:** Expo 58, React Native, Skia, TypeScript, Jest (domínio), `node:test` (app), Python com Pillow e `unittest`, OpenToonz, Postgres/Supabase.

**Spec:** `docs/superpowers/specs/2026-12-01-arte-nova-e-visual-oficial-design.md`

## Global Constraints

- Trabalhar **neste checkout**. A arte nova não está commitada e não existiria em um worktree novo.
- Não usar `git stash`, `git clean`, `git checkout .` nem `git restore .`. Preservar as mudanças alheias ao plano: foco, `whatsNew.ts`, `package*.json` e `app.json` da raiz.
- Commit, push, build, OTA, migration em produção e ativação de flags exigem autorização específica. Sem ela, cada tarefa termina com `git diff --check` e a revisão dos arquivos alterados.
- Antes da primeira mudança de cada entrega, criar o cartão no Trello em `A fazer` e mover para `Em andamento`. `TRELLO_KEY` e `TRELLO_TOKEN` não estão no ambiente; pedir que sejam configuradas, sem recebê-las na conversa.
- Ler `.github/skills/rpg-spritesheet/SKILL.md` e `.github/skills/rpg-opentoonz/SKILL.md` antes da Tarefa 4.
- Ler as docs do Expo v58 antes de mudar código que use APIs do Expo.
- Textos em português e inglês. Regras e cores por classe só em `packages/domain`.
- Flags, todas com início em `0`: `feature_new_boss_art`, `feature_new_hero_art`, `feature_official_look`.
- Nunca manter as duas versões dos atlas do herói no cache.
- O visual oficial muda só `outfit`, `accessory` e `aura`.
- `npm run check` passa ao fim de cada entrega. `npm run test:db` precisa de Docker, que não está instalado. Sem Docker, os testes SQL ficam **pendentes** até rodarem na CI, o que depende de autorização para o push.

## Review Focus

1. A flag muda durante uma carga: o resultado antigo não volta ao cache (Tarefa 5).
2. A flag muda sem mudar o herói: o widget recebe um retrato novo (Tarefa 6).
3. O visual oficial é desligado para quem já o usa: outras edições continuam funcionando (Tarefas 9 e 10).
4. A promoção troca o kit: a cor oficial acompanha (Tarefa 8).
5. Uma imagem falha ao carregar: a próxima tentativa busca o arquivo de novo (Tarefa 5).

## Mapa de arquivos

| Arquivo | Papel |
|---|---|
| `apps/mobile/assets/sprites/{hero,bosses}_v2/` | Arte nova |
| `apps/mobile/src/components/challenges/bossSheets.ts` | Mapa estático das folhas por versão |
| `apps/mobile/src/components/hero/heroAtlasCache.ts` | Cache de uma versão, sem React nem Skia |
| `apps/mobile/src/components/hero/useHeroArtVersion.ts` | Versão conforme perfil e flag |
| `packages/domain/src/officialLook.ts` | Cores e regras do visual oficial |
| `supabase/migrations/20261202000100_art_flags.sql` | Três flags |
| `supabase/migrations/20261202000200_official_look_guard.sql` | Gatilho do visual oficial |
| `tools/opentoonz/heroes/test_hero_atlas.py` | Regras de cor do atlas |

Se outra migration usar um desses horários antes da execução, escolher o próximo horário livre e manter a ordem.

---

## Entrega 1: base, monstros e v6 dos heróis

### Task 1: Separar as duas versões da arte

**Files:**
- Create: `apps/mobile/assets/sprites/hero_v2/` (8 arquivos), `apps/mobile/assets/sprites/bosses_v2/` (170 arquivos)
- Modify: `tools/opentoonz/heroes/build_opentoonz_heroes.py:42,1300-1316,1951`
- Modify: `tools/opentoonz/monsters/build_opentoonz_monsters.py:44,1731,2058-2066`

**Interfaces:**
- Produces: `hero_v2/hero_{idle,walk,celebrate,levelup}.{png,json}` e `bosses_v2/{id}_{idle,taunt,hit,weak,defeat}.{png,json}`. Nos dois geradores, `LEGACY_*_DIR` é a fonte do "Antes", e `TARGET_*_DIR` é o destino de `--apply-active`.

- [ ] **Step 1: Confirmar a origem.** Rodar `git rev-parse legacy/cenario` e `git status --short apps/mobile/assets/sprites/{hero,bosses}`. Esperado: commit `c25b34c…` e 93 arquivos modificados (8 de heróis e 85 PNGs de chefes). **Se algo divergir, parar e avisar.**
- [ ] **Step 2: Copiar e conferir a arte nova.** Usar `cp -Rn` para as pastas `_v2`, que ainda não podem existir. Rodar `diff -rq` entre cada pasta e sua cópia. Esperado: nenhuma saída. Conferir também 8 e 170 arquivos com `find … -type f | wc -l`.
- [ ] **Step 3: Restaurar só a arte antiga.** Somente depois do passo anterior:

```bash
git restore --source=c25b34c -- apps/mobile/assets/sprites/hero apps/mobile/assets/sprites/bosses
git diff --quiet c25b34c -- apps/mobile/assets/sprites/hero apps/mobile/assets/sprites/bosses
```

Esperado: o último comando sai com código 0. As pastas `_v2` continuam com 8 e 170 arquivos.

- [ ] **Step 4: Atualizar os geradores.** O "Antes" vem só de `LEGACY_*_DIR`, sem `git show`. `--apply-active` grava em `TARGET_*_DIR` (`hero_v2`, `bosses_v2`). Atualizar também os comentários de cabeçalho.
- [ ] **Step 5: Verificar.** `python3 -m py_compile` passa nos dois geradores, e `rg "legacy/cenario" tools/opentoonz` não encontra nada. Rodar `git diff --check`.

### Task 2: Criar as flags

**Files:**
- Create: `supabase/migrations/20261202000100_art_flags.sql`
- Modify: `packages/domain/src/features.ts`, `packages/domain/src/features.test.ts`, `docs/feature-flags/README.md`
- Test: `supabase/sql-tests/10_rls_and_xp.test.sql` (antes do bloco "Excluir a conta")

**Interfaces:**
- Produces: `FEATURES.newBossArt`, `FEATURES.newHeroArt`, `FEATURES.officialLook`.

- [ ] **Step 1: Escrever o teste do domínio** em `features.test.ts`:

```ts
it.each([
  [FEATURES.newBossArt, 'feature_new_boss_art'],
  [FEATURES.newHeroArt, 'feature_new_hero_art'],
  [FEATURES.officialLook, 'feature_official_look'],
])('%s só liga com valor 1', (key, name) => {
  expect(key).toBe(name);
  expect(enabledFeatures([]).has(key)).toBe(false);
  expect(enabledFeatures([{ key, value: 0 }]).has(key)).toBe(false);
  expect(enabledFeatures([{ key, value: 1 }]).has(key)).toBe(true);
});
```

- [ ] **Step 2: Ver o teste falhar.** Run: `npm test --workspace packages/domain -- features.test.ts`. Esperado: FAIL, porque as chaves não existem.
- [ ] **Step 3: Adicionar as chaves e a migration.** As três linhas entram em `app_settings` com valor `0`. Nenhuma entra em `LEGACY_FEATURES`.
- [ ] **Step 4: Adicionar os testes SQL.** Para cada flag, repetir o padrão de `feature_widget_focus_refresh`: usuário lê `0`, recebe `insufficient_privilege` ao tentar mudá-la, lê `1` depois que a equipe a liga, e o teste volta o valor para `0`.
- [ ] **Step 5: Documentar** o efeito, os comandos e o modo de desligar cada flag. Em `feature_official_look`, explicar que quem já usa o visual continua com ele e que a flag só deve ser ligada com os testers na versão nova.
- [ ] **Step 6: Verificar.** O teste do Step 2 passa. Rodar `npm run test:db` se houver Docker (esperado: `== OK ==`); se não houver, registrar como pendente. Rodar `git diff --check`.

### Task 3: Escolher a arte dos monstros pela flag

**Files:**
- Create: `apps/mobile/src/components/challenges/bossSheets.ts`, `apps/mobile/src/components/challenges/bossSheets.test.js`
- Modify: `apps/mobile/src/components/challenges/BossSprite.tsx`, `apps/mobile/package.json` (incluir o teste em `test`)

**Interfaces:**
- Consumes: `FEATURES.newBossArt` e os arquivos da Tarefa 1.
- Produces: `BOSS_SHEETS: Record<'v1' | 'v2', Record<string, Record<BossAnim, Sheet>>>`. `BossAnim`, `SheetMeta` e `Sheet` ficam em `bossSheets.ts`; `BossSprite.tsx` reexporta `BossAnim`.

- [ ] **Step 1: Escrever o teste**, que lê o código sem importar os assets:

```js
test('as duas versões têm as 5 animações dos 17 monstros', () => {
  const source = readFileSync(join(__dirname, 'bossSheets.ts'), 'utf8');
  const paths = [...source.matchAll(/require\('([^']+)'\)/g)].map((m) => m[1]);
  const v1 = paths.filter((p) => p.includes('/bosses/'));
  const v2 = paths.filter((p) => p.includes('/bosses_v2/'));
  assert.equal(new Set(v1).size, 170);
  assert.equal(new Set(v2).size, 170);
  assert.deepEqual(v2.map((p) => p.replace('/bosses_v2/', '/bosses/')).sort(), v1.sort());
  for (const p of paths) assert.ok(existsSync(join(__dirname, p)), p);
  for (const p of v1.filter((x) => x.endsWith('.json')))
    assert.deepEqual(
      JSON.parse(readFileSync(join(__dirname, p.replace('/bosses/', '/bosses_v2/')))),
      JSON.parse(readFileSync(join(__dirname, p))),
    );
});
```

- [ ] **Step 2: Ver o teste falhar.** Run: `cd apps/mobile && node --test src/components/challenges/bossSheets.test.js`. Esperado: FAIL com `ENOENT` para `bossSheets.ts`.
- [ ] **Step 3: Implementar.** Mover `SHEETS` para `BOSS_SHEETS.v1` e criar `v2` com `require` estáticos, como o Metro exige. `BossSprite` usa `useFeature(FEATURES.newBossArt)`. O `runKey` inclui a versão para reiniciar a animação quando ela mudar. `sombra` continua como padrão para ids desconhecidos.
- [ ] **Step 4: Verificar.** O teste passa, e `npm run typecheck && npm run lint` passa.

### Task 4: Corrigir olhos e roupa na v6

**Files:**
- Create: `tools/opentoonz/heroes/test_hero_atlas.py`
- Modify: `tools/opentoonz/heroes/build_opentoonz_heroes.py:552-554` e o desenho do guerreiro
- Update: `apps/mobile/assets/sprites/hero_v2/*` (só após aprovação)

**Interfaces:**
- Produces: candidatos v6 em `tools/opentoonz/out/heroes/sheets/` e, depois da aprovação, os mesmos arquivos em `hero_v2/`.

- [ ] **Step 1: Escrever os testes** com `unittest`. A pasta vem de `HERO_ATLAS_DIR`; o padrão é `apps/mobile/assets/sprites/hero_v2`. `layer_indices(anim: str, layer: str) -> list[int]` devolve os índices dos pixels opacos de todos os quadros da camada.

```python
def test_eyes_use_eye_color_in_both_forms(self):
    for form in ("masculino", "feminino"):
        self.assertIn(7, layer_indices("idle", f"body/guerreiro/{form}"))

def test_warrior_outfit_is_visible(self):
    for form in ("masculino", "feminino"):
        pixels = layer_indices("idle", f"body/guerreiro/{form}")
        ratio = sum(p in (9, 10, 11) for p in pixels) / len(pixels)
        self.assertGreaterEqual(ratio, 0.12, form)
```

- [ ] **Step 2: Ver os testes falharem.** Run: `python3 tools/opentoonz/heroes/test_hero_atlas.py`. Esperado: 2 falhas: olho masculino ausente e guerreiro masculino abaixo de 12%.
- [ ] **Step 3: Corrigir o desenho.** A pupila aberta usa `EYE` nas duas formas. No guerreiro, levar cor a faixa, saiote e mangas, mantendo a armadura dominante. Manter quadro de 48×48, 28 índices, `indexStep` 9, recorte, quadros e FPS.
- [ ] **Step 4: Criar a prancha de cores.** Gerar `board_outfit_check_v6.png` com os 19 kits × 2 formas × carmesim `#B7343F` e anil `#3550A8`, mais uma linha que compara olhos castanhos e azuis nas duas formas.
- [ ] **Step 5: Gerar os candidatos sem mudar os assets do app.** Run: `python3 tools/opentoonz/heroes/build_opentoonz_heroes.py --tag=v6`. Depois, `HERO_ATLAS_DIR=tools/opentoonz/out/heroes/sheets python3 tools/opentoonz/heroes/test_hero_atlas.py`. Esperado: `OK`. Conferir que `hero_v2/` não mudou.
- [ ] **Step 6: Revisar** todas as animações como pedem as skills e refazer até a silhueta, a textura e o movimento ficarem consistentes.
- [ ] **Step 7: PARAR PARA APROVAÇÃO.** Mostrar as pranchas e os previews do processo, explicar as mudanças e listar os kits em que a troca de cor quase não aparece. A Entrega 2 espera essa aprovação.
- [ ] **Step 8: Aplicar a v6 aprovada.** Run: `python3 tools/opentoonz/heroes/build_opentoonz_heroes.py --apply-active --tag=v6`. Rodar os testes sem `HERO_ATLAS_DIR` (esperado: `OK`) e confirmar que `hero/` continua igual ao commit `c25b34c`.

**Fim da Entrega 1:** `npm run check` passa, e os monstros são revisados no aparelho com a flag desligada e ligada. Os monstros podem ser lançados sem esperar a aprovação da v6.

---

## Entrega 2: herói

### Task 5: Carregar só a versão ativa do herói

**Files:**
- Create: `apps/mobile/src/components/hero/heroAtlasCache.ts`, `heroAtlasCache.test.js` e `useHeroArtVersion.ts` na mesma pasta
- Modify: `apps/mobile/src/components/hero/PixelHero.tsx`, `apps/mobile/package.json` (incluir o teste em `test`)

**Interfaces:**
- Consumes: `FEATURES.newHeroArt` e `hero_v2/` da Tarefa 4.
- Produces:

```ts
export type HeroArtVersion = 'v1' | 'v2';
export interface HeroAtlasCache<A extends string, T> {
  activate(version: HeroArtVersion): void;
  get(version: HeroArtVersion, anim: A): T | undefined;
  load(version: HeroArtVersion, anim: A): Promise<T | null>;
  /** Usa a imagem do cache ou faz uma carga avulsa, sem ativar nem guardar a versão. */
  loadOnce(version: HeroArtVersion, anim: A): Promise<T | null>;
}
export function createHeroAtlasCache<A extends string, T>(
  read: (version: HeroArtVersion, anim: A) => Promise<T | null>,
): HeroAtlasCache<A, T>;
export function useHeroArtVersion(): HeroArtVersion | null; // null sem perfil
export function renderHeroPortrait(hero: HeroLook, version: HeroArtVersion): Promise<Uint8Array>;
```

- [ ] **Step 1: Escrever os testes** com `node:test` e `deferred()`, como em `androidSnapshotSync.test.js`:

```js
test('compartilha cargas e guarda só a versão ativa', async () => {
  let reads = 0;
  const cache = createHeroAtlasCache(async (v, a) => `${v}-${a}-${++reads}`);
  cache.activate('v1');
  await Promise.all([cache.load('v1', 'idle'), cache.load('v1', 'idle')]);
  assert.equal(reads, 1);
  cache.activate('v2');
  assert.equal(cache.get('v1', 'idle'), undefined);
  assert.equal(await cache.load('v1', 'idle'), null);
  assert.equal(reads, 1);
});

test('uma carga anterior à troca não volta ao cache', async () => {
  const old = deferred();
  let reads = 0;
  const cache = createHeroAtlasCache(() => (++reads === 1 ? old.promise : Promise.resolve('novo')));
  cache.activate('v1');
  const pending = cache.load('v1', 'idle');
  cache.activate('v2');
  cache.activate('v1');
  assert.equal(await cache.load('v1', 'idle'), 'novo');
  old.resolve('velho');
  assert.equal(await pending, null);
  assert.equal(cache.get('v1', 'idle'), 'novo');
});

test('uma falha permite tentar de novo', async () => {
  let reads = 0;
  const cache = createHeroAtlasCache(async () => {
    if (++reads === 1) throw new Error('rede');
    return 'ok';
  });
  cache.activate('v1');
  assert.equal(await cache.load('v1', 'idle'), null);
  assert.equal(await cache.load('v1', 'idle'), 'ok');
});

test('a carga avulsa não muda o cache ativo', async () => {
  const cache = createHeroAtlasCache(async (v) => v);
  cache.activate('v1');
  await cache.load('v1', 'idle');
  assert.equal(await cache.loadOnce('v2', 'idle'), 'v2');
  assert.equal(cache.get('v1', 'idle'), 'v1');
  assert.equal(cache.get('v2', 'idle'), undefined);
});
```

- [ ] **Step 2: Ver os testes falharem.** Run: `cd apps/mobile && node --test src/components/hero/heroAtlasCache.test.js`. Esperado: FAIL, módulo não encontrado.
- [ ] **Step 3: Implementar o cache.** `activate` com a mesma versão não faz nada. Uma troca apaga as referências e muda a geração; resultados de outra geração viram `null`. `load` só guarda a versão ativa. Não chamar `dispose()` nas imagens, porque um canvas ainda pode usá-las. Rodar o teste: esperado, 4 testes passam.
- [ ] **Step 4: Integrar ao `PixelHero`.**
  - `ATLASES` passa a ser indexado por versão e animação, com PNG e JSON da mesma versão.
  - `useHeroArtVersion` usa `useProfile` e `useFeature(FEATURES.newHeroArt)`.
  - No mesmo efeito, `useLoadedAtlases(version)` chama `activate` e depois carrega as quatro animações. A espera crescente entre tentativas continua, e `null` não carrega nada.
  - Remover `void preloadAtlases()` do fim do módulo.
  - Sem versão ou imagem, mostrar um `Canvas` vazio do mesmo tamanho. A animação reinicia quando a versão muda.
  - `renderHeroPortrait` usa `loadOnce(version, 'idle')` e o JSON dessa versão.
  - Até a Tarefa 6, `createWidgetSync` passa `'v1'`.
- [ ] **Step 5: Verificar.** `rg -n "void preloadAtlases" apps/mobile/src` não encontra nada. O teste do cache e `npm run typecheck && npm run lint` passam.

### Task 6: Atualizar o retrato do widget

**Files:**
- Modify: `apps/mobile/src/features/widgets/androidSnapshotSync.ts:21-27,110-115`, `createWidgetSync.ts:33-46`, `apps/mobile/src/app/(tabs)/index.tsx:162-197`
- Test: `apps/mobile/src/features/widgets/androidSnapshotSync.test.js`

**Interfaces:**
- Consumes: `renderHeroPortrait(hero, version)` e `HeroArtVersion`.
- Produces: em `SnapshotAdapters`, `artVersion?(): HeroArtVersion` (padrão `'v1'`) e `portrait(hero: HeroLook, version: HeroArtVersion): Promise<string>`.

- [ ] **Step 1: Escrever o teste:**

```js
test('refaz o retrato quando só a versão da arte muda', async () => {
  let version = 'v1';
  const drawn = [];
  const sync = createAndroidSnapshotSync({
    artVersion: () => version,
    portrait: async (_hero, v) => { drawn.push(v); return `file://${v}.png`; },
    publish: () => {},
  }, palette);
  sync.setContext({ userId: 'account-a', enabled: true });
  await sync.sync(snapshot, hero, 'account-a');
  await sync.sync(snapshot, hero, 'account-a');
  version = 'v2';
  await sync.sync(snapshot, hero, 'account-a');
  assert.deepEqual(drawn, ['v1', 'v2']);
});
```

- [ ] **Step 2: Ver o teste falhar.** Run: `cd apps/mobile && node --test src/features/widgets/androidSnapshotSync.test.js`. Esperado: o teste novo falha com `[undefined]`.
- [ ] **Step 3: Implementar.** Ler a versão uma vez por sincronização e usar o mesmo valor no retrato e na chave `${version}:${JSON.stringify(hero)}`. `createWidgetSync` lê `isFeatureOn(FEATURES.newHeroArt)`. Em `index.tsx`, `useFeature(FEATURES.newHeroArt)` entra nas dependências do efeito.
- [ ] **Step 4: Verificar.** Todos os testes do arquivo passam, assim como `npm run typecheck && npm run lint`.

### Task 7: Avisar sobre o capuz e revisar o herói no app

**Files:**
- Modify: `apps/mobile/src/app/hero.tsx`, `apps/mobile/src/i18n/pt.ts`, `apps/mobile/src/i18n/en.ts`
- Modify, se a revisão mostrar desalinhamento: `apps/mobile/src/components/hero/AuraFx.tsx`

**Interfaces:**
- Consumes: `useHeroArtVersion()`.

- [ ] **Step 1: Adicionar `heroScreen.hoodCoversHair`:** "O capuz desta classe cobre parte do cabelo." / "This class's hood covers part of your hair."
- [ ] **Step 2: Mostrar o aviso** logo abaixo da seção Cabelo, com `typography.caption`, quando a versão for `v2` e `look.kit ?? look.heroClass` for `ladino` ou `necromante`.
- [ ] **Step 3: Revisar no iOS e no Android** com `EXPO_PUBLIC_DEV_FEATURES=feature_new_hero_art`, nas telas e combinações da seção "Verificação" do design. Conferir cada aura com `AuraFx` e ajustar só o que estiver desalinhado, sem mudar a v1. Sem aparelho ou simulador, marcar a revisão como pendente.
- [ ] **Step 4: Verificar.** `npm run check` passa. O resultado da revisão é registrado sem marcar testes não feitos como concluídos.

---

## Entrega 3: visual oficial

### Task 8: Criar as regras do visual oficial

**Files:**
- Create: `packages/domain/src/officialLook.ts`, `packages/domain/src/officialLook.test.ts`
- Modify: `packages/domain/src/hero.ts` (primeiro item de `OUTFIT_COLORS`), `contentEn.ts`, `index.ts`
- Modify: `apps/mobile/src/components/hero/spritePalette.ts:66`

**Interfaces:**
- Produces:

```ts
export const OFFICIAL_OUTFIT_ID = 'oficial';
export const OFFICIAL_OUTFIT_COLORS: Record<VisualKit, string>;
export function resolveOutfitColor(look: HeroLook): string;
export function applyOfficialLook(look: HeroLook): HeroLook;
export function isOfficialLook(look: HeroLook): boolean;
```

- [ ] **Step 1: Escrever os testes:**

```ts
it('dá a cada kit uma cor válida fora do catálogo', () => {
  const catalog = new Set(OUTFIT_COLORS.flatMap((i) => (i.color ? [i.color.toUpperCase()] : [])));
  expect(Object.keys(OFFICIAL_OUTFIT_COLORS).sort()).toEqual([...VISUAL_KITS].sort());
  for (const color of Object.values(OFFICIAL_OUTFIT_COLORS)) {
    expect(color).toMatch(/^#[0-9A-F]{6}$/);
    expect(catalog.has(color)).toBe(false);
  }
});

it('muda só roupa, acessório e aura', () => {
  const look: HeroLook = {
    ...DEFAULT_HERO, race: 'orc', skin: 'verde', hair: 'longo', accessory: 'coroa', aura: 'solar',
  };
  const official = applyOfficialLook(look);
  expect(official).toEqual({ ...look, outfit: 'oficial', accessory: 'nenhum', aura: 'nenhuma' });
  expect(isOfficialLook(official)).toBe(true);
  expect(isOfficialLook({ ...official, aura: 'solar' })).toBe(false);
});

it('é grátis no nível 1 e acompanha a promoção', () => {
  const saved = sanitizeHero(applyOfficialLook(DEFAULT_HERO), 1);
  expect(isOfficialLook(saved)).toBe(true);
  expect(resolveOutfitColor(saved)).toBe('#A63A32');
  expect(resolveOutfitColor(lookAtStage(saved, 'marcial', 'A', 3))).toBe('#2E8C9A');
});

it('mantém as cores conquistadas e compradas', () => {
  const ouro = sanitizeHero({ ...DEFAULT_HERO, outfit: 'ouro' }, 14);
  expect(resolveOutfitColor(ouro)).toBe('#C9962B');
  const vinho = sanitizeHero(
    { ...DEFAULT_HERO, outfit: 'loja-roupa-vinho' }, 1, new Set(['loja-roupa-vinho']),
  );
  expect(resolveOutfitColor(vinho)).toBe('#7A2236');
});
```

- [ ] **Step 2: Ver os testes falharem.** Run: `npm test --workspace packages/domain -- officialLook.test.ts`. Esperado: FAIL, módulo não encontrado.
- [ ] **Step 3: Implementar.** Copiar do design as 19 cores, com as chaves de `VISUAL_KITS` (sem acentos). O item `oficial` tem nível 1, `label: 'Cor da classe'` e `'Class color'` em inglês, sem `price` nem `color`. `resolveOutfitColor` usa `kit ?? heroClass` para `oficial` e `#B7343F` para ids desconhecidos. `spritePalette` chama essa função. `hero.ts` não importa `officialLook.ts`, o que evita dependência circular.
- [ ] **Step 4: Aprovar as cores.** Gerar `board_official_colors.png` com os 19 kits nas duas formas e **parar para aprovação**. Se alguma cor mudar, atualizar o design, o mapa e os valores dos testes juntos.
- [ ] **Step 5: Verificar.** Run: `npm test --workspace packages/domain && npm run typecheck`. Esperado: tudo passa, incluindo as traduções e os desbloqueios por nível.

### Task 9: Proteger a escolha no banco

**Files:**
- Create: `supabase/migrations/20261202000200_official_look_guard.sql`
- Test: `supabase/sql-tests/10_rls_and_xp.test.sql` (antes do bloco "Excluir a conta")

**Interfaces:**
- Consumes: `public.require_feature('feature_official_look')`.
- Produces: função `public.profiles_official_look_flag()` e gatilho de mesmo nome em `profiles`, `before update of hero`.

- [ ] **Step 1: Escrever os testes SQL.** Como a conta autenticada `11111111-1111-1111-1111-111111111111`, atualizar só o próprio perfil e conferir com `pg_temp.check`:
  1. Flag `0`: mudar `{"outfit":"carmesim"}` para `{"outfit":"oficial"}` gera `PR050` e mantém `carmesim`. Se a mudança for aceita, o teste lança `FALHOU: …`.
  2. Flag `1`: a mesma mudança funciona.
  3. Flag `0` de novo: gravar `{"outfit":"oficial","hair":"longo"}` funciona.
  4. Ainda em `0`: mudar para `{"outfit":"anil"}` funciona, e voltar para `oficial` gera `PR050`.

  No fim, restaurar a flag para `0`.
- [ ] **Step 2: Ver o teste falhar, se houver Docker.** Run: `npm run test:db`. Esperado: `FALHOU` no primeiro caso. Sem Docker, registrar como pendente.
- [ ] **Step 3: Criar a função e o gatilho.** Seguir `habits_reminder_repeat_flag`: `security definer`, `search_path = ''` e execução revogada de `public`, `anon` e `authenticated`. Chamar `require_feature` só quando o `outfit` novo for `oficial` e `old.hero->>'outfit' is distinct from 'oficial'`.
- [ ] **Step 4: Verificar.** Run: `npm run test:db`. Esperado: `== OK ==`. Sem Docker, os testes **precisam passar na CI antes de aplicar a migration em produção**.

### Task 10: Adicionar o botão ao vestiário

**Files:**
- Modify: `apps/mobile/src/app/hero.tsx`, `apps/mobile/src/components/hero/Wardrobe.tsx`, `apps/mobile/src/i18n/pt.ts`, `apps/mobile/src/i18n/en.ts`
- Modify: `packages/domain/src/officialLook.ts`, `packages/domain/src/officialLook.test.ts`

**Interfaces:**
- Consumes: as funções da Tarefa 8 e `FEATURES.officialLook`.
- Produces: `visibleOutfits(enabled: boolean, savedOutfit: string): readonly HeroItem[]` em `officialLook.ts` e a prop opcional `items?: readonly HeroItem[]` em `InventoryPicker` (padrão: `HERO_SLOTS[slot].items`).

- [ ] **Step 1: Escrever o teste:**

```ts
it('com a flag desligada, só mostra a cor oficial a quem já a salvou', () => {
  const shows = (on: boolean, saved: string) =>
    visibleOutfits(on, saved).some((i) => i.id === OFFICIAL_OUTFIT_ID);
  expect(shows(false, 'carmesim')).toBe(false);
  expect(shows(false, 'oficial')).toBe(true);
  expect(shows(true, 'carmesim')).toBe(true);
  expect(visibleOutfits(false, 'carmesim')).toHaveLength(OUTFIT_COLORS.length - 1);
});
```

- [ ] **Step 2: Ver o teste falhar.** Run: `npm test --workspace packages/domain -- officialLook.test.ts`. Esperado: FAIL, `visibleOutfits` não existe.
- [ ] **Step 3: Implementar `visibleOutfits`** e rodar o teste. Esperado: PASS.
- [ ] **Step 4: Adicionar os textos:**

| Chave em `heroScreen` | Português | Inglês |
|---|---|---|
| `useOfficialLook` | Usar visual da classe | Use class look |
| `officialLookInUse` | Visual da classe em uso | Class look in use |
| `officialLookHint` | Muda roupa, acessório e aura. Suas peças continuam guardadas. | Changes outfit, accessory and aura. You keep all your items. |

- [ ] **Step 5: Montar a tela.** No topo de Equipamento, com a flag ligada, mostrar o botão e a explicação abaixo dele. O toque chama `choose(applyOfficialLook(look))`, que fecha a prévia e muda só o rascunho. Quando `isOfficialLook(look)`, o botão fica desativado e mostra o texto "em uso". A lista usa `visibleOutfits(flag, initial.outfit)`, e a gema `oficial` usa `resolveOutfitColor(look)`. A opção não entra na Loja.
- [ ] **Step 6: Verificar.** `npm run check` passa. No iOS e no Android, conferir: aplicar e sair sem salvar; aplicar e tocar em "Selar escolhas"; trocar cada peça de volta; trocar o kit pela promoção; desligar a flag com `oficial` salvo. Testar leitor de tela e textos em inglês. Para salvar, usar um banco de desenvolvimento com a migration e a flag ligada, nunca o de produção.

---

## Entrega e lançamento

### Task 11: Validar e lançar em etapas

**Files:**
- Modify, uma vez por etapa: `packages/domain/src/whatsNew.ts`
- Review: `app.json`, `package.json` e `package-lock.json` da raiz

**Interfaces:**
- Consumes: as três entregas concluídas para a build conjunta. Para antecipar os monstros, basta a Entrega 1; as outras etapas exigem builds ou OTAs compatíveis com suas entregas.

- [ ] **Step 1: Fechar a validação.** `npm run check` e os testes SQL passam, e a seção "Verificação" do design está completa. No iOS e no Android, trocar a arte do herói e confirmar pelo perfil de memória que os atlas anteriores são liberados. Resolver as pendências antes de publicar a build. Cada cartão vai para `Em teste` quando o código da sua entrega estiver pronto e `npm run check` passar.
- [ ] **Step 2: Revisar a configuração da raiz.** Mostrar o diff dos três arquivos e pedir uma decisão sobre essas mudanças. Não reverter nada por conta própria. Se `package.json` mudar, atualizar o lockfile com npm e rodar `npm ci` e `npm run check`.
- [ ] **Step 3: Pedir autorização** para commit, push e CI, migration em produção e build para testers. Commitar só os arquivos deste plano. A migration só vai para produção depois que os testes SQL passarem. Confirmar em produção que as três flags valem `0` antes de distribuir a build. Nessa build, incluir em `RELEASE_NOTES` um item `kind: 'fix'`, sem flag, em português e inglês, sobre as cores do herói corrigidas no iOS (`colorSpace="srgb"` também muda a arte antiga). Essa nota não pode sair entre o anúncio de uma etapa e a ativação da flag.
- [ ] **Step 4: Lançar uma etapa por vez**, nesta ordem: monstros (`feature_new_boss_art`), heróis (`feature_new_hero_art`) e visual oficial (`feature_official_look`). Para cada uma:
  1. Revisar o feedback da etapa anterior e testar a flag no aparelho.
  2. Adicionar no topo de `RELEASE_NOTES` uma nova versão **só com o item da etapa**, com sua flag, `summary` ≤ 90 caracteres e textos em português e inglês. Rodar `npm run check`.
  3. Mostrar o texto e pedir autorização para a OTA. Conferir se o `fingerprint` e o canal correspondem aos da build instalada. Se não corresponderem, publicar uma build nova.
  4. Confirmar que os testers receberam a OTA, pedir autorização e ligar a flag. Não publicar outra nota entre a OTA e essa ativação. Antes de ligar o visual oficial, confirmar também que todos os testers estão em uma versão compatível.
  5. Verificar a tela, as Novidades e, na etapa dos heróis, o widget. Se houver problema, pedir autorização para voltar a flag a `0`. Mover o cartão para `Concluído` só depois de verificar o lançamento.
