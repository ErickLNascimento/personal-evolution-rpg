---
name: rpg-animation-tools
description: Planejar e integrar arte animada RPG produzida com Pixelorama, LDtk, Aseprite, LibreSprite ou Tiled no pipeline Expo/React Native Skia deste projeto. Use para cenários em camadas, tiles, parallax, pixel art, spritesheets e migração entre ferramentas.
argument-hint: recurso visual e ferramenta (ex.: cenário floresta com Pixelorama/LDtk)
---

# Ferramentas externas para animação RPG

Esta skill orienta **autoria externa** e integração no app. Ela não instala nem executa essas
ferramentas automaticamente. Produza arte localmente ou peça ao usuário que exporte os arquivos
necessários; depois integre com os componentes já existentes.

## 1. Escolher a ferramenta

Para criação e animação 2D quadro a quadro, priorize **OpenToonz** e siga a skill
`rpg-opentoonz`. Para sprites pixel art integrados ao app, siga também `rpg-spritesheet`.
Use Blender somente se a necessidade for especificamente 3D; consulte `rpg-blender`. As demais
ferramentas abaixo atendem necessidades especializadas ou alternativas quando a ferramenta
preferida não se encaixar.

Use somente a ferramenta adequada ao tipo de trabalho:

- **OpenToonz** — https://opentoonz.github.io/e/
  - Padrão preferido para animação 2D quadro a quadro e cenas com desenho, exposição e composição.
  - Exporte quadros/spritesheets revisáveis para o formato usado pelo app; a cena OpenToonz não é
    um formato de runtime do aplicativo.
- **Pixelorama** — https://github.com/Orama-Interactive/Pixelorama
  - Especializado em pixel art com camadas, paletas, tiles, frames, spritesheets, GIF e CLI.
  - Licença: MIT.
  - Prefira para personagens, efeitos, cenários desenhados e revisões rápidas.
- **LDtk** — https://github.com/deepnight/ldtk
  - Ideal para mapas/cenários em camadas, tiles, auto-tiling, entidades e parallax.
  - Licença: MIT.
  - Prefira quando a cena precisar crescer, variar ou reaproveitar tiles.
- **LibreSprite** — https://github.com/LibreSprite/LibreSprite
  - Alternativa gratuita ao Aseprite, com camadas, frames e onion skin.
  - Licença: GPL-2.0; isso cobre o editor, não a arte criada.
  - Prefira quando Pixelorama não estiver disponível.
- **Tiled** — https://github.com/mapeditor/tiled
  - Editor maduro para mapas TMX/JSON e tilemaps em camadas.
  - O código tem licenças GPL/BSD por componente.
  - Prefira para mundos grandes; use outro editor para desenhar os tiles.
- **Aseprite** — https://github.com/aseprite/aseprite
  - Fluxo profissional de onion skin, tags de animação, paletas, tiles e spritesheets.
  - Não trate a licença como livre sem verificar os termos da versão instalada.
  - Use somente quando a equipe já possuir licença ou autorização.

Não baixe assets de repositórios terceiros para dentro do app sem verificar licença, autoria e
autorizações. Os repositórios acima orientam ferramentas; não são bibliotecas de arte reutilizável.

## 2. Especificar antes de desenhar

Defina:

1. alvo (personagem, efeito, cenário, mapa ou objeto);
2. estados (`idle`, `walk`, `hit`, `rest`, `transition` etc.);
3. resolução nativa por frame;
4. frames, fps, loop e hold no início/fim;
5. escala final inteira no mobile;
6. paleta comum;
7. camadas e ordem de profundidade.

Para cenários, prefira **tiles em 16, 24, 32 ou 48 px** e escalas inteiras. Não misture um fundo em
192 px ampliado de modo irregular com personagens desenhados em outra unidade. Meça o cartão e
centralize a cena; não dependa de uma largura fixa.

## 3. Pipeline de exportação

Saída recomendada:

```text
apps/mobile/assets/sprites/<alvo>/
  <alvo>_<estado>.png
  <alvo>_<estado>.json
tools/sprites/out/_preview/
  <alvo>_<estado>.gif
  <alvo>_<estado>_contact.png
```

O JSON deve declarar `frameWidth`, `frameHeight`, `frameCount`, `fps` e `loop`.
PNG deve ser horizontal: frames lado a lado, transparentes quando o elemento é sobreposto.

Para mapas LDtk/Tiled, grave os dados-fonte em `apps/mobile/assets/maps/<alvo>/` e mantenha os
tilesets em `apps/mobile/assets/sprites/<alvo>/`. Não adicione dependências nativas sem checar Expo
SDK 58 e a documentação versionada correspondente.

## 4. Integrar no app

Não crie outro componente genérico de sprite. Reutilize:

- imagens: `apps/mobile/src/components/sprites/useSkiaImage.ts`;
- herói: `PixelHero.tsx`, `HeroAvatar.tsx`, `AuraFx.tsx`;
- chefes: `BossSprite.tsx`;
- Oráculo: `Oracle.tsx`.

Use `FilterMode.Nearest` e `MipmapMode.None`. Calcule dimensões com a largura real por `onLayout`.
Personagens, tiles e cenário devem compartilhar a mesma escala inteira:

```text
scale = max(1, floor(containerWidth / nativeSceneWidth))
drawWidth = nativeSceneWidth * scale
```

Se a cena nativa não couber, centralize; não corte automaticamente a direita.

Para parallax, separe céu, fundo, meio, trilha e frente em camadas independentes. Anime cada uma em
velocidades discretas coerentes. Cenários e eventos de capítulo devem usar a mesma paleta e
resolução; não sobreponha SVG suave sobre pixel art sem justificativa visual.

## 5. Revisar arte

Antes de entregar, abra a versão GIF e os contatos claro/escuro:

- [ ] escala inteira; pixels iguais em toda a cena;
- [ ] personagem, caminho e fundo na mesma unidade visual;
- [ ] silhuetas claras em 1×;
- [ ] contorno e iluminação consistentes;
- [ ] loop sem salto entre o último e o primeiro frame;
- [ ] dither/textura suficiente sem ruído;
- [ ] grama/fogo/água não parecem formas geométricas;
- [ ] eventos não flutuam ou mudam de escala aleatoriamente;
- [ ] cena cabe em celulares estreitos e largos.

Use no máximo três rodadas de revisão. Se continuar inadequado, pare e peça uma referência visual
ou arte produzida por uma dessas ferramentas; não tente mascarar problemas de autoria com código.

## 6. Regras deste repositório

- Todo recurso novo visível usa feature flag e tem Novidades.
- Regras de negócio ficam em `packages/domain`.
- Não envie arte ou dados privados para serviços externos.
- Use os geradores existentes quando a arte for programática.
- Previews ficam em `tools/sprites/out/`, ignorada pelo Git.
- Rode `npm run check` depois da integração.

