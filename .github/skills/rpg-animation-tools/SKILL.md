---
name: rpg-animation-tools
description: Use quando for preciso escolher um editor externo de arte ou trazer para o app arte pronta feita em Pixelorama, LDtk, Tiled, LibreSprite ou Aseprite (PNG, quadros, spritesheet, tileset ou mapa).
argument-hint: arte e editor de origem (ex.: efeito de poeira exportado do Pixelorama)
---

# Escolher a ferramenta e importar arte externa

Esta skill decide **com o que fazer** a arte e como arte pronta entra no projeto. Formato, paleta,
revisão e integração de pixel art ficam em `rpg-spritesheet`.

## Qual caminho seguir

| Pedido | Caminho |
|---|---|
| Sprite, efeito ou cenário novo do app | `rpg-spritesheet`, com gerador Python |
| Animação 2D desenhada à mão | `rpg-opentoonz`; se for pixel art do app, também `rpg-spritesheet` |
| Modelagem, câmera/iluminação ou render 3D | `rpg-blender`; se for pixel art do app, também `rpg-spritesheet` |
| Arte pronta de outro editor | Esta skill e depois `rpg-spritesheet` |

Se o usuário escolheu um editor ou já entregou a arte, mantenha essa escolha. Antes de planejar com
um editor, confira se ele está instalado; instalar precisa de autorização.

| Editor opcional | Bom para | Licença |
|---|---|---|
| Pixelorama, LibreSprite | pixel art, quadros e camadas | MIT; GPL-2.0 |
| LDtk, Tiled | mapas e tiles em camadas | MIT; GPL/BSD por componente |
| Aseprite | pixel art com tags e onion skin | confirme que o usuário tem licença |

Essas licenças cobrem o editor. Para tiles ou arte de terceiros, confirme autoria e licença.

## Importar arte pronta

1. Mantenha o original intacto. Se o script precisar dele para gerar a arte de novo, versione uma
   cópia em `tools/sprites/src/<alvo>/`, fora do pacote do app.
2. Confira tamanho do quadro, quantidade, ordem, cores e alfa. Se a ordem, o estado ou o lugar onde
   a arte aparece não estiverem claros, pergunte antes de gravar no app; prévias podem vir antes.
3. Recorte, reordene e monte os quadros localmente, com Pillow e `tools/sprites/sprite_tools.py`.
   Não redesenhe, recolora nem redimensione sem autorização.
4. Siga `rpg-spritesheet` para exportar, revisar e integrar. Arte do herói segue a seção do herói.

**Sites e serviços externos:** use ferramentas locais. Se elas não bastarem, diga qual site e quais
arquivos seriam enviados e espere a autorização do usuário.

## Mapas (LDtk e Tiled)

Exporte o mapa como **um PNG**, com todas as camadas juntas. Use um PNG por camada só se o parallax
for aprovado. O JSON que vai para o app é o do sprite, criado por
`write_color_sheet`; o app não lê `.ldtk`, `.tmx` nem JSON de mapa. Guarde o arquivo do editor e o
tileset em `tools/sprites/src/<alvo>/`. Parallax, leitor de mapa ou biblioteca nova mudam o app:
apresente um plano e espere a aprovação antes de começar.
