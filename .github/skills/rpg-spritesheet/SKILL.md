---
name: rpg-spritesheet
description: Use quando o pedido envolver pixel art do app - sprite, animação, efeito, cenário, fundo ou tile - para criar, refazer ou integrar herói, chefes, Oráculo, humor, auras ou Jornada de Foco, inclusive a partir de arte pronta.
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

Padrões para arte nova:

- cenários da Jornada de Foco: a seção 7 substitui os padrões abaixo;
- efeitos: `32 x 32`;
- personagens novos: `48 x 48`;
- personagem existente: mantenha o tamanho do JSON atual;
- animação existente: mantenha frames, fps e loop do JSON atual, salvo pedido de mudança; se o
  estado só copia outro e o pedido é uma animação própria, trate como animação nova;
- idle e aura novos: 4–6 frames em 6–8 fps, em loop;
- ações novas: 6–10 frames em 10–12 fps, sem loop;
- personagem novo: no máximo 8 cores além do transparente; o limite não vale para cenários, e
  alvos existentes mantêm a paleta do gerador;
- alfa: somente `0` ou `255`, exceto brilho intencional já definido pela paleta.

Para arte nova, use a paleta do gerador do alvo ou, se não houver gerador, a dos assets existentes.
Não misture novas cores sem necessidade.

Para **arte pronta**, mantenha tamanho, quadros e cores do original. Confirme estado, lugar, fps e
loop com o usuário; os padrões servem só de sugestão. Se o formato ou as cores não combinarem com o
destino, mostre a diferença e pergunte.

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
- **Frames / fps**: siga o contrato acima.
- **Loop**: idle e auras em loop; level-up, evolução e hit tocam uma vez.
- **Paleta**: siga o contrato acima. Reaproveite a paleta do gerador que já existe para o alvo.

Use o vocabulário de animação (anticipation, squash and stretch, follow-through, ease-out, smear frame, hold frame) para planejar os frames-chave antes de codar. Escreva o plano em uma linha por frame.

## 2. Gerar em código
Para **arte pronta**, não redesenhe: siga `rpg-animation-tools`, use um script só para validar e
montar os quadros e continue nesta skill a partir da exportação. Para arte nova, desenhe em código.

**Escolha o pipeline antes de codar** (tabela "Qual pipeline usar" de `rpg-opentoonz`):
personagens, NPCs, chefes, fauna/slimes e FX animados novos nascem **direto no OpenToonz**
(`tools/opentoonz/<alvo>/`); cenários da Jornada de Foco ficam no Python procedural
(`tools/sprites/gen_focus_*.py`); arte que o usuário vai pintar à mão usa blocagem em Python e
refino manual no OpenToonz. As regras desta skill (contrato, paleta, alfa, âncora, previews e
revisão visual) valem para os dois pipelines.

Os geradores Python ficam em `tools/sprites/`, um por alvo (`gen_hero.py`, `gen_bosses.py`, `gen_bosses_act2.py`, `gen_oracle.py`, `gen_mood.py`, `gen_minis.py`…). **Edite o gerador do alvo** ou crie `tools/sprites/gen_<alvo>.py`, seguindo o mesmo padrão. Não crie outro `sprite_tools.py`: use o que já existe em `tools/sprites/sprite_tools.py`:

- `grid_to_rgba(grid, palette)`: grade de índices → frame RGBA (grid[y][x] = índice; 0 = transparente).
- `write_color_sheet(frames, out_dir, name, fps, loop)`: PNG com as cores finais + JSON. Usado por chefes, Oráculo, humor e cenários. O JSON tem
  `image`, `frameWidth`, `frameHeight`, `frameCount`, `fps` e `loop`.
- `write_atlas(rows, names, out_dir, name, fps, loop)`: **só para o herói** (veja a seção 8). O PNG guarda índices de paleta (canal R = índice × 9) e o app troca pelas cores escolhidas (pele, olhos, cabelo, roupa) num shader do Skia (`apps/mobile/src/components/hero/spritePalette.ts`). O atlas do herói tem uma camada por peça (`layers` no JSON); nunca troque uma camada de posição.
- `build_sheet(frames, out_dir, name, fps, loop, preview_scale, bg)`: GIF + contact sheet em `<out_dir>/_preview/`.

Se o projeto estiver sem `tools/sprites/sprite_tools.py`, crie-o com `new_frame`,
`grid_to_rgba`, `build_sheet`, `write_color_sheet` e, para o herói, `write_atlas`.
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

Antes de rodar, leia o `__main__`: alguns geradores gravam no app na hora, e um mesmo gerador pode
gravar vários alvos. Para revisar sem mexer no app, use o modo que ele oferecer (por exemplo,
`python3 tools/sprites/gen_minis.py tools/sprites/out --preview-only`, ou sem `--apply-active`). Se
não houver, acrescente um modo só de prévia. Depois de gravar, confira no `git status` se só os
arquivos planejados mudaram.

Rode a partir da raiz do repositório. É preciso ter o Pillow; se faltar, peça autorização para instalar.

Regras de pixel art:
- Só cores da paleta, alfa 0 ou 255 (sem semitransparência, exceto brilho intencional).
- Sem antialias, sem resize que não seja NEAREST, sem coordenadas fracionárias no resultado final.
- Contorno de 1px mais escuro no personagem; a silhueta tem que ser legível em 1x.
- O personagem fica ancorado no mesmo ponto do chão (pés na mesma linha) em todos os frames.

Nome dos arquivos: `<alvo>_<estado>` em snake_case (ex.: `golem_hit`, `hero_levelup`, `oracle_idle`).

## 3. Olhar e refazer (obrigatório)
Gere `<nome>.gif`, `<nome>_contact.png`, `<nome>_light.gif` e `<nome>_light_contact.png` em uma
pasta `_preview` dentro de `tools/sprites/out/`; o nome da prévia pode ser diferente do nome do
asset. Abra as duas folhas `_contact` e avalie frame a frame. Cenários opacos seguem a revisão da
seção 7, sem a versão `_light`. Se não conseguir ver imagens, peça para o usuário abrir o GIF e
descrever o que vê.
- [ ] Silhueta legível e pose clara em cada frame-chave
- [ ] Timing: anticipation antes da ação, hold no pico, ease-out no final
- [ ] Loop sem salto do último para o primeiro frame (se for loop)
- [ ] Personagem não "treme": âncora e proporções estáveis
- [ ] Só cores da paleta, sem pixels soltos ou órfãos
- [ ] Lê bem sobre fundo escuro e também sobre fundo claro (arte com transparência)

Se algum item falhar em arte nova, ajuste o gerador e rode de novo. Em arte pronta, corrija só a
montagem dos quadros; mostre os problemas do desenho e peça autorização antes de mudá-lo. Faça no máximo 3 rodadas; depois mostre o melhor resultado e diga o que ainda incomoda.

## 4. Entregar
- O PNG e o JSON vão para `apps/mobile/assets/sprites/<alvo>/<nome>.png` e `.json` (bosses, hero, mood, oracle…).
- Os previews ficam em `tools/sprites/out/`, que o `.gitignore` já ignora. Nunca copie `_preview` para dentro de `apps/`.
- Mostre ao usuário o caminho do GIF de preview para ele ver a animação.

## 5. Tocar no app (Expo + react-native-skia + Reanimated)
O app já tem os componentes. Ligue a animação no que já existe:
- Chefes: `apps/mobile/src/components/challenges/BossSprite.tsx` (registre os `require` do PNG e do JSON do novo estado ali).
- Oráculo: `apps/mobile/src/components/oracle/Oracle.tsx`.
- Herói: `apps/mobile/src/components/hero/PixelHero.tsx` e `AuraFx.tsx` (atlas com troca de paleta).
- Carregar imagem no Skia: `apps/mobile/src/components/sprites/useSkiaImage.ts` (tenta de novo se o carregamento falhar).

- Cenários da Jornada de Foco: veja a seção 7.
- Efeitos: não há componente genérico. Confirme onde o efeito aparece e amplie o componente dessa
  tela; se nenhum servir, apresente um plano antes de criar outro.

Estados típicos: `idle` por padrão; missão concluída → `celebrate` (sem loop) → volta para `idle`; subiu de nível → `levelup` → `idle`; streak quebrado → `tired` em loop até a próxima missão concluída.

Regras do projeto que valem aqui (veja `AGENTS.md`): todo recurso novo visível ao usuário fica atrás de uma feature flag e ganha uma entrada em "Novidades" (`packages/domain/src/whatsNew.ts`). Rode `npm run check` na raiz antes de dizer que terminou.

## 6. Consistência entre animações
- Antes de criar um estado novo de um personagem existente, abra o gerador e os sprites que ele já tem e mantenha tamanho, paleta, âncora e proporções.
- Se o usuário mandar uma imagem de referência de estilo, extraia dela a paleta (no máximo 8 cores) e o peso do contorno e coloque no gerador do alvo.

## 7. Cenários da Jornada de Foco
- **Formato:** 192×170, 8 quadros, 8 fps e loop, como os cenários atuais.
- **Escala:** mantenha a do app. `PixelScenicBackdrop` (em `apps/mobile/src/app/focus.tsx`) cobre a
  área com `max(largura / 192, altura / 170)`, sem arredondar, e corta as laterais. Deixe o que
  importa no centro. Da imagem de fundo, o app só anima a faixa
  `y >= 150`. As nuvens são desenhadas pelo próprio app; isso não é suporte a parallax da arte.
- **Paleta:** parta da paleta do cenário atual mais parecido; em arte pronta, mantenha as cores.
- **Ordem:** se o pedido não disser a posição, explique a que você escolheu e o efeito com e sem o
  rodízio (por exemplo, qual cenário ela esconde).
- **Imagem parada:** não repita o quadro 8 vezes nem crie movimento sem confirmar com o usuário.
- **Gerador:** siga um `gen_focus_*.py` que tenha `--apply-active` (por exemplo,
  `gen_focus_snow_tundra.py`). Sem essa opção, ele só faz as prévias. Revise-as antes de usar `--apply-active`, que grava em `assets/sprites/focus/`.
- **Cenário novo:** além do PNG + JSON, altere:
  - `packages/domain/src/focus.ts` (tipo e ordem do cenário) e `features.ts`, com os testes;
  - `apps/mobile/src/features/focus/scenes.ts`, usado pelo app e pelos widgets
    (`features/widgets/renderWidgetScenes.ts`);
  - as cores e condições por cenário em `focus.tsx`;
  - flag, testes SQL, documentação e Novidades, como pede o `AGENTS.md`.
- **Revisão:** veja o GIF e a folha de contato e confira os cortes do cartão, da tela cheia e dos
  widgets (2:1, 320×160, alinhado à base). O `build_sheet` não gera esses cortes; inclua-os no
  gerador.

## 8. Herói
- O herói não usa PNG colorido. `gen_hero.py` grava os atlas com `write_atlas`, e o canal R guarda
  índices de paleta. Arte colorida precisa de uma tabela cor → índice; se uma cor não tiver índice,
  pergunte em vez de aproximar.
- Use o fps e o loop dos atlas. A tabela cor → índice aprovada pelo usuário vale como autorização
  para converter as cores; o original continua intacto.
- Uma peça precisa dos quadros de todos os atlas (`idle`, `walk`, `celebrate` e `levelup`). Leia
  quantos são em cada JSON. Se faltar algum, peça; não invente.
- Mantenha a posição das camadas no atlas: acrescente a nova no fim. A ordem de desenho na tela é
  outra coisa: confira `stack()` no gerador e o código do app. Depois, confirme que as camadas
  antigas não mudaram.
