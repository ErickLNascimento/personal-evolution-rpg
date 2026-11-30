---
name: rpg-spritesheet
description: Criar ou refazer animações pixel art dos personagens e efeitos do app (herói, chefes, Oráculo, humor, auras, level-up) como spritesheet PNG + JSON, num ciclo de gerar, renderizar, olhar e refazer. Use para qualquer pedido de sprite, animação ou pixel art do app.
argument-hint: alvo e estado da animação (ex.: chefe golem, estado hit)
---

# Spritesheets pixel art do app (Expo)

A saída é **spritesheet para tocar em tempo real no app**, não vídeo. O ciclo é: desenhar em código → renderizar previews → olhar → refazer.

## Contrato do pedido

Não invente um alvo ou estado que o usuário não pediu. Antes de gerar, confirme apenas o
que estiver ausente:

1. alvo: personagem, chefe, efeito ou elemento da interface;
2. estado: `idle`, `celebrate`, `levelup`, `tired`, `evolve`, `buff`, `hit` ou outro;
3. tamanho nativo do frame;
4. quantidade de frames, fps e loop;
5. estilo ou referência visual, quando existir.

Padrões desta skill:

- efeitos: `32 x 32`;
- personagens novos: `48 x 48`;
- personagem existente: mantenha o tamanho do JSON atual;
- idle e aura: 4–6 frames em 6–8 fps, em loop;
- ações: 6–10 frames em 10–12 fps, sem loop;
- personagem: no máximo 8 cores além do transparente;
- alfa: somente `0` ou `255`, exceto brilho intencional já definido pela paleta.

Se existir `assets/sprites/palette.json`, use-o. Caso contrário, use a paleta do gerador do
alvo ou preserve a paleta dos assets existentes. Não misture novas cores sem necessidade.

Antes de escrever código, planeje e imprima uma linha por frame usando o vocabulário do
projeto:

```text
0 — neutral/hold: pose-base, pés no chão
1 — anticipation: encolhe levemente e prepara o movimento
2 — squash and stretch: maior alongamento ou squash
3 — smear frame: passar rápido pela transição
4 — hold frame: pico da ação
5 — follow-through/ease-out: retoma a pose-base
```

## 1. Entender o pedido
Antes de gerar, fixe (pergunte só o que faltar; senão use os padrões):
- **Alvo**: herói (classe, raça, gênero), chefe, Oráculo, humor ou efeito (buff, aura, level-up, streak quebrado, evolução).
- **Estado**: `idle`, `celebrate`, `levelup`, `tired`, `evolve`, `buff`, `hit`, `taunt` ou outro.
- **Tamanho do frame**: padrão 32x32 para efeitos e 48x48 para personagens. Nunca mude o tamanho de um personagem que já existe: leia o `.json` dele em `apps/mobile/assets/sprites/`.
- **Frames / fps**: idle 4–6 frames a 6–8 fps; ações 6–10 frames a 10–12 fps.
- **Loop**: idle e auras em loop; level-up, evolução e hit tocam uma vez.
- **Paleta**: no máximo 8 cores por personagem. Reaproveite a paleta do gerador que já existe para o alvo.

Use o vocabulário de animação (anticipation, squash and stretch, follow-through, ease-out, smear frame, hold frame) para planejar os frames-chave antes de codar. Escreva o plano em uma linha por frame.

## 2. Gerar em código
Os geradores ficam em `tools/sprites/`, um por alvo (`gen_hero.py`, `gen_bosses.py`, `gen_bosses_act2.py`, `gen_oracle.py`, `gen_mood.py`, `gen_minis.py`…). **Edite o gerador do alvo** ou crie `tools/sprites/gen_<alvo>.py`, seguindo o mesmo padrão. Não crie outro `sprite_tools.py`: use o que já existe em `tools/sprites/sprite_tools.py`:

### Ferramentas externas recomendadas

- **LibreSprite** é a ferramenta principal para criação e revisão.
  - Use para desenhar personagens, cenários, tiles, frames, animações e estados.
  - Use camadas, onion skin, paletas e tags de animação.
  - Exportações diretas: PNG, GIF, spritesheet horizontal/vertical e JSON Hash/Array.
  - Use o modo batch/CLI para exportar assets em scripts ou CI.
  - Melhor adequação ao trabalho deste projeto: controle total, exportação offline e integração com `tools/sprites/`.

- **Piskel** é indicado para prototipagem rápida.
  - Use para validar uma silhueta, testar um ciclo curto ou experimentar uma animação simples.
  - É gratuito e funciona no navegador.
  - Exporta GIF, PNG, spritesheet e ZIP.
  - Não substitui LibreSprite em produção: use como etapa rápida de prova antes de refinar em camadas.

- **Cinevva Sprite Sheet Maker** é indicado para montagem e divisão.
  - Use para reunir PNGs já finalizados em uma sheet, conferir ordem e ajustar tempo.
  - Use para abrir uma sheet pronta em grade regular e separar seus frames.
  - Pode exportar PNG, frames individuais, JSON e ZIP.
  - Não gera nem corrige a arte original: use depois que desenho, enquadramento e paleta estiverem decididos.

Fluxo recomendado:

```text
LibreSprite ou Piskel → revisar animação → exportar frames/PNG
→ Cinevva quando necessário para montar ou dividir a sheet
→ sprite_tools.py → PNG horizontal + JSON → revisão clara/escura
→ apps/mobile/assets/sprites/<alvo>/ → Expo + react-native-skia
```

Nunca integre uma API de arte ao app ou envie dados de usuários para ela. Tools externas
ficam no fluxo de desenvolvimento local/CI. No app, carregue somente os arquivos finais,
transparentes e versionados em `apps/mobile/assets/sprites/`.

- `grid_to_rgba(grid, palette)`: grade de índices → frame RGBA (grid[y][x] = índice; 0 = transparente).
- `write_color_sheet(frames, out_dir, name, fps, loop)`: PNG com as cores finais + JSON. Usado por chefes, Oráculo e humor.
- `write_index_sheet(grids, out_dir, name, fps, loop)` e `write_atlas(rows, names, out_dir, name, fps, loop)`: **só para o herói**. O PNG guarda índices de paleta (canal R = índice × 9) e o app troca pelas cores escolhidas (pele, olhos, cabelo, roupa) num shader do Skia (`apps/mobile/src/components/hero/spritePalette.ts`). O atlas do herói tem uma camada por peça (`layers` no JSON); nunca troque uma camada de posição.
- `build_sheet(frames, out_dir, name, fps, loop, preview_scale, bg)`: GIF + contact sheet para revisão.

Se o projeto estiver sem `tools/sprites/sprite_tools.py`, crie-o com `new_frame`,
`grid_to_rgba`, `build_sheet`, `write_color_sheet` e os metadados PNG/JSON necessários.
Não reaplique essa criação quando o arquivo já existir. O gerador novo deve importar esse
helper e desenhar com PIL `ImageDraw`, sem antialias:

```python
from sprite_tools import build_sheet, grid_to_rgba, new_frame

def frame_for_state(frame_index):
    image = new_frame(32, 32)
    # ImageDraw: linhas, retângulos e elipses só em coordenadas inteiras
    return image

frames = [frame_for_state(i) for i in range(6)]
build_sheet(frames, out_dir, "<alvo>_<estado>", fps=8, loop=True)
```

Padrão do `__main__` (veja o final de `gen_oracle.py`):

```python
root = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "<alvo>")
prev = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "out")
frames = [grid_to_rgba(frame(n), PALETTE) for n in range(N)]
write_color_sheet(frames, out, "<alvo>_<estado>", fps=8, loop=True)
print(build_sheet(frames, prev, "<alvo>_<estado>", fps=8, loop=True, preview_scale=6))
build_sheet(frames, prev, "<alvo>_<estado>_light", fps=8, loop=True, preview_scale=6, bg=(236, 236, 240, 255))
```

Rode com `python3 tools/sprites/gen_<alvo>.py` a partir da raiz do repositório (precisa do Pillow: `pip3 install pillow`).

Regras de pixel art:
- Só cores da paleta, alfa 0 ou 255 (sem semitransparência, exceto brilho intencional).
- Sem antialias, sem resize que não seja NEAREST, sem coordenadas fracionárias no resultado final.
- Contorno de 1px mais escuro no personagem; a silhueta tem que ser legível em 1x.
- O personagem fica ancorado no mesmo ponto do chão (pés na mesma linha) em todos os frames.

Nome dos arquivos: `<alvo>_<estado>` em snake_case (ex.: `golem_hit`, `hero_levelup`, `oracle_idle`).

## 3. Olhar e refazer (obrigatório)
Abra `tools/sprites/out/_preview/<nome>_contact.png` (e a versão `_light`) e avalie frame a frame. Se não conseguir ver imagens, peça para o usuário abrir o GIF em `tools/sprites/out/_preview/<nome>.gif` e descrever o que vê.
- [ ] Silhueta legível e pose clara em cada frame-chave
- [ ] Timing: anticipation antes da ação, hold no pico, ease-out no final
- [ ] Loop sem salto do último para o primeiro frame (se for loop)
- [ ] Personagem não "treme": âncora e proporções estáveis
- [ ] Só cores da paleta, sem pixels soltos ou órfãos
- [ ] Lê bem sobre fundo escuro e também sobre fundo claro

Se algum item falhar, ajuste o gerador e rode de novo. Faça no máximo 3 rodadas; depois mostre o melhor resultado e diga o que ainda incomoda.

## 4. Entregar
- O PNG e o JSON vão para `apps/mobile/assets/sprites/<alvo>/<nome>.png` e `.json` (bosses, hero, mood, oracle…).
- Os previews ficam em `tools/sprites/out/`, que o `.gitignore` já ignora. Nunca copie `_preview` para dentro de `apps/`.
- Mostre ao usuário o caminho do GIF de preview para ele ver a animação.

## 5. Tocar no app (Expo + react-native-skia + Reanimated)
O app já tem os componentes. **Não crie um componente de sprite novo**; ligue a animação no que já existe:
- Chefes: `apps/mobile/src/components/challenges/BossSprite.tsx` (registre os `require` do PNG e do JSON do novo estado ali).
- Oráculo: `apps/mobile/src/components/oracle/Oracle.tsx`.
- Herói: `apps/mobile/src/components/hero/PixelHero.tsx` e `AuraFx.tsx` (atlas com troca de paleta).
- Carregar imagem no Skia: `apps/mobile/src/components/sprites/useSkiaImage.ts` (tenta de novo se o carregamento falhar).

Estados típicos: `idle` por padrão; missão concluída → `celebrate` (sem loop) → volta para `idle`; subiu de nível → `levelup` → `idle`; streak quebrado → `tired` em loop até a próxima missão concluída.

Regras do projeto que valem aqui (veja `AGENTS.md`): todo recurso novo visível ao usuário fica atrás de uma feature flag e ganha uma entrada em "Novidades" (`packages/domain/src/whatsNew.ts`). Rode `npm run check` na raiz antes de dizer que terminou.

## 6. Consistência entre animações
- Antes de criar um estado novo de um personagem existente, abra o gerador e os sprites que ele já tem e mantenha tamanho, paleta, âncora e proporções.
- Se o usuário mandar uma imagem de referência de estilo, extraia dela a paleta (no máximo 8 cores) e o peso do contorno e coloque no gerador do alvo.
