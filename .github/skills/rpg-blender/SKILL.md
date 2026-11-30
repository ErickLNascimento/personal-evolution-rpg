---
name: rpg-blender
description: Usar Blender para criar ou ajustar arte, cenas e animações deste RPG, com previews visíveis, mudanças de scripts explicadas e resultado final revisado.
argument-hint: alvo visual e resultado esperado (ex.: render de promoção do herói)
---

# Blender no Personal Evolution RPG

Use esta skill quando Blender for usado para produzir ou modificar modelos 3D, cenas,
câmera/iluminação ou renders tridimensionais para o projeto. Para animação e arte 2D, prefira
OpenToonz e siga `rpg-opentoonz`; não escolha Blender como padrão para esse trabalho. O Blender é
uma ferramenta local de autoria; não o adicione como dependência do app. O objetivo é que o usuário
consiga inspecionar tanto o processo quanto o resultado, não apenas receber arquivos finais.

## Compatibilidade com a arte do projeto

- Antes de escolher Blender, confira o estilo e os assets existentes do alvo. O app usa arte 2D
  pixel art em spritesheets; um render 3D não deve substituir esse estilo sem pedido explícito.
- Para sprites, pixel art, cenários ou animações que vão para o app, use também a skill
  `rpg-spritesheet`. O resultado do Blender deve ser convertido e revisado no formato e na paleta
  esperados pelo pipeline existente.
- Prefira Blender para protótipos 3D, poses/cenas complexas, imagens promocionais ou renders que
  sejam difíceis de produzir no fluxo 2D. Mantenha a saída leve e adequada à resolução mobile.
- Não envie código, assets privados ou dados do usuário a serviços externos.

## 1. Definir o trabalho e proteger os arquivos

Antes de editar:

1. Identifique o alvo, o uso final, dimensões, formato, transparência, estilo e quais variações ou
   quadros são necessários. Pergunte apenas pelo requisito que realmente impeça uma escolha segura.
2. Leia os arquivos de cena, scripts e assets relacionados; confira `git status` e preserve
   alterações preexistentes.
3. Registre os arquivos de entrada e saída planejados. Não sobrescreva cenas, scripts ou assets
   existentes sem explicar a alteração e manter uma forma de comparar o antes e depois.
4. Prefira uma pasta de trabalho por tarefa em `tools/blender/out/<nome>/` para renders e previews.
   Coloque lá somente resultados regeneráveis; mantenha fontes e scripts reutilizáveis em local
   versionável apropriado, como `tools/blender/`.

Não execute um script Blender antes de ler o que ele faz. Não use execução arbitrária de scripts de
arquivos desconhecidos ou baixados. Se o Blender ou um recurso necessário não estiver disponível,
explique o bloqueio e peça autorização antes de instalar ferramentas.

## 2. Explicar as alterações do script antes de executar

Ao criar ou alterar um script:

- Mostre ao usuário quais arquivos de script serão criados ou modificados.
- Explique em linguagem direta o que muda na cena: objetos, materiais, câmera, luzes, animação,
  resolução e parâmetros relevantes.
- Para scripts existentes, examine o diff antes de rodar e destaque qualquer escrita, remoção,
  sobrescrita ou mudança fora da pasta de saída planejada.
- Para scripts novos, resuma as operações e os caminhos de leitura/escrita antes da primeira
  execução. Não esconda alterações relevantes atrás de um script gerado automaticamente.
- Restrinja gravações aos caminhos planejados. Não faça alterações em lote na pasta de assets nem
  modifique arquivos não relacionados.

Depois de executar, confira novamente o diff e a lista de arquivos produzidos. Relate o que foi
realmente alterado, incluindo saídas geradas, e sinalize qualquer diferença do plano.

## 3. Gerar evidência visual em cada etapa

Não entregue uma tarefa de Blender sem imagens de revisão. Gere e confira, conforme fizer sentido:

- um render de referência **antes** da alteração, se uma cena existente será modificada;
- previews de etapas importantes, como composição/greybox, materiais e iluminação;
- uma folha de contato para animações, com quadros numerados, além de uma prévia animada;
- o render final em resolução integral.

Guarde evidências em `tools/blender/out/<nome>/` com nomes claros (por exemplo,
`01_before.png`, `02_blockout.png`, `03_materials.png`, `animation_contact.png`,
`animation_preview.gif` e `final.png`). Não crie imagens que não ajudem a avaliar a mudança.
Se uma saída não puder ser exibida nessa etapa, forneça seu caminho e diga explicitamente que não
foi possível visualizá-la.

Abra e inspecione as imagens geradas, não confie apenas no código ou no status de saída do Blender.
Confira composição, silhueta, cores, transparência, recorte, artefatos, sequência de quadros,
resolução e legibilidade em tamanho mobile. Compare o antes e depois quando aplicável. Faça ajustes
se encontrar problemas; se não for possível visualizar o resultado, não afirme que a revisão visual
foi concluída.

## 4. Integrar e validar o resultado

- Mantenha fontes `.blend` e scripts necessários à regeneração, salvo quando forem apenas
  intermediários descartáveis ou o usuário pedir outra coisa.
- Exporte no formato e dimensão exigidos pelo destino. Se for para o app, integre somente os assets
  finais necessários; previews e renders de trabalho não devem ser incluídos no bundle do app.
- Para saídas pixel art, evite antialiasing, escalas fracionárias e paletas incompatíveis; conclua a
  revisão usando `rpg-spritesheet`.
- Verifique dimensões, transparência, nomes, peso do asset e arquivos modificados. Faça a validação
  mais específica disponível para a integração; mudanças exclusivamente artísticas não exigem
  executar testes sem relação com elas.

## 5. Entregar para o usuário

Na resposta final, apresente de forma explícita:

1. **O que o Blender gerou:** incorpore as imagens-chave na resposta quando a interface permitir;
   inclua pelo menos preview(s) de processo e o resultado final. Caso contrário, forneça links
   diretos para os arquivos e diga que são previews/render final.
2. **O que os scripts alteraram:** liste scripts modificados/criados, descreva operações e
   parâmetros relevantes e resuma os diffs reais. Inclua links para os scripts e, quando houver
   mudanças em scripts existentes, para o diff ou para os trechos correspondentes.
3. **Resultado final:** mostre o render final e informe o caminho do asset integrado, se houver.
4. **Revisão e validação:** diga o que foi inspecionado e quais verificações passaram ou ficaram
   pendentes. Não declare um resultado como aprovado visualmente sem ter aberto os previews.

Não apresente apenas o arquivo `.blend`, apenas logs de execução, nem apenas uma descrição textual
quando há imagens geradas que podem ser mostradas.
