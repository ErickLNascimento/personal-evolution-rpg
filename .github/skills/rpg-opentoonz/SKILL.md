---
name: rpg-opentoonz
description: Use para criar ou refazer personagens, NPCs, chefes, fauna/slimes ou FX animados em pixel art (pipeline padrão para eles), para animação 2D quadro a quadro, ou quando o pedido citar OpenToonz ou arquivos de cena dele.
argument-hint: alvo e movimento desejado (ex.: animação de promoção do herói)
---

# OpenToonz no Personal Evolution RPG

Use esta skill para criar ou editar animação 2D, desenhos quadro a quadro, cenas e composição no
OpenToonz. Para escolher entre OpenToonz e o gerador Python, siga a tabela "Qual pipeline usar"
abaixo. Para animação 2D, prefira OpenToonz a Blender. Blender fica para tarefas
que realmente dependam de modelagem 3D, câmera/iluminação 3D ou renders tridimensionais. Para
sprites pixel art do app, siga também `rpg-spritesheet`: OpenToonz complementa, mas não substitui,
o pipeline de spritesheets do projeto.

OpenToonz é ferramenta local de autoria; não o adicione como dependência do aplicativo. Não envie
código, assets privados ou dados de usuários a serviços externos.

## Qual pipeline usar

| Tipo de arte | Pipeline | Motivo |
| :--- | :--- | :--- |
| Personagens, NPCs, chefes, fauna/slimes e FX animados | **Direto no OpenToonz** (`tools/opentoonz/<alvo>/`) | Membros articulados, silhueta limpa por camadas, *holds* na Xsheet e retoque fácil. |
| Cenários completos da Jornada de Foco (`180×320`) | **Python procedural** (`tools/sprites/gen_focus_*.py`) | Céu em gradiente, *dithering*, reflexos, perspectiva e folhagem rendem melhor em código. |
| Arte que o usuário vai pintar à mão | **Híbrido**: blocagem em Python → refino manual no OpenToonz | Proporção pronta para o usuário pintar com pincel. |

Regras:

- Não crie um sprite achatado em `tools/sprites/gen_<alvo>.py` para depois "migrar" um personagem
  para o OpenToonz: comece no OpenToonz e evite retrabalho.
- "Direto no OpenToonz" significa um construtor `tools/opentoonz/<alvo>/build_opentoonz_<alvo>.py`
  que desenha **um nível por parte do corpo/efeito** (ex.: `shadow`, `cape`, `body_head`,
  `left_arm`, `hat`, `right_arm`, `fx`), grava `<alvo>_otprj.xml`, `palettes/<alvo>.tpl` e
  `scenes/*.tnz` com holds reais na Xsheet e renderiza com `tcomposer`. Diga ao usuário que os
  desenhos dos níveis são gerados por código e a composição/render é do OpenToonz.
- Modelos: `tools/opentoonz/heroes/`, `tools/opentoonz/slime/` e `tools/opentoonz/merchant/`.
- Personagens humanoides seguem a anatomia 3/4 dos Heróis v2 (`build_opentoonz_heroes.py`):
  cabeça `9×9`, braços em 2 segmentos com mão visível e sola em `y = 46` no frame `48×48`.

## 1. Escolher e especificar o trabalho

Antes de desenhar, confira o estilo e os assets existentes e defina:

1. alvo, uso final e estilo;
2. resolução, proporção e transparência da saída;
3. poses/estados, duração, fps e se a animação deve repetir;
4. camadas necessárias e como serão integradas ao app;
5. cenas, desenhos, scripts e assets que podem ser criados ou modificados.

Pergunte apenas o requisito que realmente impeça uma escolha segura. Se o pedido for por pixel art,
use `rpg-spritesheet` como referência para resolução, paleta, transparência, âncora e validação.
Não transforme ilustrações suaves do OpenToonz em sprites do app sem verificar a legibilidade e a
compatibilidade visual em tamanho nativo.

Confira `git status` antes de editar e preserve mudanças preexistentes. Prefira salvar arquivos de
trabalho em `tools/opentoonz/out/<nome>/` e fontes reutilizáveis/versionáveis em
`tools/opentoonz/`. O Git ignora `tools/opentoonz/out/`; não guarde fontes lá. Não sobrescreva fontes ou assets existentes sem explicar a mudança e manter
uma comparação visual do antes e depois.

## 2. Tornar mudanças e automação transparentes

- Antes de executar scripts, leia-os e explique quais arquivos serão criados ou alterados, quais
  desenhos, níveis/camadas, exposições, efeitos, resolução e caminhos de saída serão afetados.
- Para scripts existentes, examine o diff e destaque gravações, remoções ou sobrescritas, sobretudo
  qualquer saída fora do diretório planejado.
- Restrinja a escrita aos caminhos combinados. Não rode scripts desconhecidos nem faça alterações
  em lote na pasta de assets.
- Depois da execução, confira o diff e os arquivos gerados. Relate as mudanças reais e qualquer
  divergência do plano.

Quando o trabalho for feito inteiramente na interface do OpenToonz, mostre ou descreva as mudanças
de cena, níveis, camadas e exposição, e identifique os arquivos salvos/exportados. Não alegue
alterações de script se nenhum script foi usado.

## 3. Gerar e revisar provas visuais

Não entregue sem evidência visual que permita acompanhar o processo e avaliar o resultado:

- se uma cena existente será alterada, gere ou capture uma imagem de referência antes;
- mostre etapas úteis, como esboço/poses, limpeza/cores e composição;
- para animação, exporte uma prévia animada e uma folha de contato com quadros numerados;
- mostre o render/export final em resolução integral.

Guarde evidências regeneráveis em `tools/opentoonz/out/<nome>/` com nomes claros, por exemplo:
`01_before.png`, `02_poses.png`, `03_color.png`, `animation_contact.png`,
`animation_preview.gif` e `final.png`. Evite previews redundantes. Abra e inspecione as imagens
geradas; se não for possível visualizá-las, forneça seus caminhos e diga que a revisão visual não
foi concluída.

Revise timing, leitura das poses, silhueta, consistência de escala/âncora, cores, recorte,
transparência, artefatos e legibilidade em tamanho mobile. Compare o antes e depois se aplicável.
Faça ajustes quando encontrar falhas; não declare aprovação visual sem ter aberto os previews.

## 4. Exportar para o pipeline do app

Para animações incorporadas ao app:

- Exporte sequências de quadros ou spritesheets PNG com transparência e metadados compatíveis com
  os componentes já usados. Confirme largura/altura por quadro, ordem, fps, loop e dimensões.
- Quando o app espera PNG + JSON, crie os metadados requeridos pelo fluxo existente; não suponha
  que um GIF ou arquivo de cena seja um asset de runtime.
- Para pixel art, preserve resolução nativa, paleta limitada, pixels sem antialias e alfa conforme
  as regras de `rpg-spritesheet`; não use interpolação suave ao redimensionar.
- Mantenha cenas-fonte e arquivos que permitam regenerar os exports, mas deixe renders,
  sequências de trabalho e folhas de contato fora do bundle do app.
- Integre apenas os assets finais necessários e conecte-os aos componentes existentes; não crie um
  sistema genérico novo de animação sem necessidade.

Verifique nomes, dimensões, transparência, peso e lista de arquivos alterados. Use validação
específica para a integração; arte isolada não requer testes sem relação com ela.

## 5. Entregar ao usuário

Na resposta final, apresente:

1. **Processo visual:** previews das etapas e, para animação, folha de contato e prévia animada.
2. **Scripts e alterações:** arquivos criados/modificados, operações e parâmetros; resuma o diff
   real. Se não usou scripts, diga isso.
3. **Resultado final:** exiba o render/export final e informe os caminhos da cena-fonte e do asset
   integrado, se houver.
4. **Revisão:** o que foi inspecionado e quais verificações passaram ou ficaram pendentes.

Incorpore as imagens na resposta quando a interface permitir; caso contrário, inclua links diretos
para os previews e o resultado final. Não entregue apenas a cena-fonte, logs ou uma descrição
textual quando há imagens que podem ser mostradas.
