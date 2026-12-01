# Arte nova e visual oficial das classes

**Data:** 2026-12-01 · **Situação:** aprovado em 2026-12-01

Cada decisão traz sua origem: **[pedido]** é escolha de quem conduz o produto; **[proposta]** foi aprovada
junto com este documento.

## Intenção

Levar a arte nova (19 kits de herói, 12 chefes e 5 minichefes) aos usuários sem tirar nada de
quem já personalizou o herói ou comprou itens. **[pedido]** Cada classe ganha um visual oficial, e a
personalização continua opcional.

Ideia central **[proposta]**: *a classe define o equipamento; a pessoa define quem o herói é.*

## Objetivos

1. Lançar monstros e heróis em etapas, com volta à arte antiga sem publicar versão nova.
2. Manter toda peça conquistada ou comprada funcionando na arte nova.
3. Aplicar o visual da classe com um toque, de graça e em qualquer nível.

## Fora do escopo

- Fixar a classe ou remover raças, peças ou itens da Loja.
- Mudar preços, Cristais, XP, caminhos ou prazo de troca.
- Aplicar o visual oficial sem a pessoa pedir, inclusive em contas novas. Perfis antigos sem
  personalização também guardam `{}`, então não dá para separar os dois casos pelo campo `hero`.
- Usar a Faroleira em alguma tela. Os arquivos existem, mas nenhuma tela os usa.

## O que seria um fracasso

- Alguém abrir o app e encontrar seu visual **salvo** alterado. A arte muda; as escolhas, não.
- Uma peça comprada ou conquistada deixar de ter efeito visível, salvo quando a classe a cobre
  (capuz sobre o cabelo) e o vestiário avisa.
- Precisar de versão nova para voltar à arte antiga.

## Restrições

- As flags valem para todos, não por pessoa. O app as lê junto com o perfil; a mudança chega na
  próxima leitura.
- O app salva `profiles.hero` direto, sem RPC. Só `select` e `update` são permitidos na tabela.
- Os quatro atlas do herói, decodificados, ocupam cerca de 42 MB (RGBA). As duas versões não podem
  ficar na memória ao mesmo tempo.
- A branch tem mudanças nativas. A primeira entrega exige uma build nova; atualizações só de JS e
  assets podem usar OTA quando o `fingerprint` for compatível.
- A arte segue `.github/skills/rpg-spritesheet/SKILL.md` e `.github/skills/rpg-opentoonz/SKILL.md`.
- Textos em português e inglês. Regras e cores por classe ficam em `packages/domain`.

## Abordagens

| Abordagem | Vantagem | Custo |
|---|---|---|
| Classe fixa, só com escolha de gênero | Visual consistente, menos combinações | Afeta 25 recompensas de nível e 13 itens da Loja; exige reembolsos; remove raça e tom de pele |
| **Visual oficial + personalização** | Bom visual pronto, sem perdas | Criar as cores oficiais e revisar combinações |
| Só trocar a arte | Lançamento mais simples | Não dá identidade extra às classes |

**Escolhida [pedido]:** visual oficial + personalização.

Para guardar o visual oficial **[proposta]**:

| Forma | Vantagem | Custo |
|---|---|---|
| Copiar peças prontas para o herói | Não cria peça | Não acompanha a promoção; usaria itens pagos ou bloqueados |
| **Cor de roupa `oficial`, calculada pelo kit** | Acompanha a promoção e é grátis | Versões antigas do app mostram carmesim |
| Guardar um modo `oficial` que ignora as peças | Fácil de ligar e desligar | Cria dois estados para o mesmo herói |

## Entrega 1: preparar a arte e os monstros

### Correções na arte do herói

Elas mudam a arte v5 já aprovada, então geram uma **v6**. A entrega 2 só começa depois que os
novos previews forem aprovados.

- **Olhos masculinos:** em `build_opentoonz_heroes.py`, linhas 552 e 554, a pupila de olhos abertos
  passa a usar `EYE` nas duas formas.
- **Roupa do guerreiro:** no `idle`, pelo menos 12% dos pixels visíveis de `body/guerreiro` usam os
  índices 9–11, nas duas formas. No corpo masculino, a arte antiga tem 16%; a v5, 3%. A armadura
  continua dominante; a cor vai para tecido, como faixa, saiote e mangas.
- **Todos os kits:** gerar uma prancha com cada kit, nas duas formas, em carmesim e anil. Quem
  aprova a arte decide sobre os casos em que a troca quase não aparece.
- **Teste do atlas:** há pixels de olho nas duas formas no `idle`, e o guerreiro cumpre os 12%.

### Arquivos

| Pasta em `apps/mobile/assets/sprites/` | Conteúdo |
|---|---|
| `hero/`, `bosses/` | Arte antiga, restaurada do commit `c25b34c` |
| `hero_v2/`, `bosses_v2/` | Arte nova |

A arte nova só existe hoje como mudança não commitada em `hero/` e `bosses/`, em
`tools/opentoonz/` e nas saídas locais. A ordem é obrigatória:

1. Copiar os PNGs e JSONs novos para as pastas `_v2`.
2. Comparar os checksums.
3. Só então restaurar as pastas antigas.

Nos geradores, `--apply-active` passa a gravar em `_v2`, e o "Antes" usa as pastas antigas. Isso
elimina a dependência da branch local `legacy/cenario`. As duas versões ficam no app por cerca de
0,5 MB a mais (tamanho atual dos arquivos antigos).

### Flags

| Flag | Efeito | Início |
|---|---|---|
| `feature_new_boss_art` | Arte nova de chefes e minichefes | 0 |
| `feature_new_hero_art` | Arte nova do herói, inclusive no widget | 0 |
| `feature_official_look` | Visual oficial no vestiário | 0 |

Uma migration cria as três, que entram em `FEATURES` e em `docs/feature-flags/README.md`. As
flags de arte só escolhem qual asset desenhar e não têm escrita para bloquear. Os testes SQL
conferem o valor inicial 0 e a troca para 1.

### Monstros no app

`BossSprite` escolhe as folhas pela flag, e `useSkiaImage` continua carregando só a imagem pedida.
Animações e tons de patente não mudam.

## Entrega 2: herói

- `PixelHero` escolhe os atlas pela flag, e o JSON usado sempre vem da mesma versão do PNG.
- Hoje a pré-carga começa ao importar o módulo, antes de o app conhecer as flags. Ela passa a
  começar depois da leitura do perfil e só inclui a versão ativa.
- Quando a versão muda, o cache da anterior é liberado. Uma carga antiga que termine depois não
  pode voltar ao cache.
- Enquanto o perfil carrega, o espaço do herói fica vazio e do mesmo tamanho; a arte antiga não
  aparece antes da nova.
- `renderHeroPortrait` recebe a versão da arte. O retrato em memória usa herói e versão como chave;
  mudar a flag sincroniza o widget de novo na próxima abertura da tela Hoje com dados válidos. Um
  teste cobre a mudança de versão com o mesmo herói.
- `AuraFx` é revisado com o corpo novo, mais alto. O recorte de 34×47 não muda.
- Com a arte nova e o kit **ladino** ou **necromante**, a seção Cabelo mostra: "O capuz desta classe
  cobre parte do cabelo." O texto tem versão em inglês.
- Cada aparelho mostra amigos com a arte que tem disponível. Versões antigas do app continuam com a
  arte antiga.

## Entrega 3: visual oficial

### Regra

Ao tocar em **Usar visual da classe**, só três peças mudam **[proposta]**:

| Peça | Valor |
|---|---|
| Cor da roupa | `oficial`, a cor do kit atual |
| Acessório | `nenhum`, para não cobrir o equipamento da classe |
| Aura | `nenhuma`; no estágio 5, a aura lendária continua aparecendo |

Raça, forma, pele, olhos, cabelo, cor do cabelo e título não mudam. As peças trocadas continuam
disponíveis e podem ser escolhidas de novo.

O botão muda apenas o rascunho. A pessoa vê o resultado e toca em **Selar escolhas**, como já faz hoje; sair
sem salvar descarta a mudança. Quando o visual já está em uso, o botão fica desativado e mostra
"Visual da classe em uso".

```
┌──────── EQUIPAMENTO ────────┐
│ [ Usar visual da classe ]   │
│ Muda roupa, acessório e     │
│ aura. Suas peças continuam  │
│ guardadas.                  │
│                             │
│      ◆ COR DA ROUPA ◆       │
│ [◈ da classe] [◆] [◆] [◆]   │
└─────────────────────────────┘
```

### Cores iniciais

São o ponto de partida; os valores finais são aprovados na prancha. Nenhuma repete uma cor do
catálogo de roupas, para não dar de graça uma cor paga ou conquistada.

| Kit | Cor | Kit | Cor | Kit | Cor |
|---|---|---|---|---|---|
| guerreiro | `#A63A32` | mago | `#3F4FB5` | arqueiro | `#3B7D4A` |
| monge | `#C27A2C` | paladino | `#2E8C9A` | ladino | `#4A4D66` |
| bardo | `#8A4FB0` | druida | `#4F7A35` | necromante | `#34303F` |
| bárbaro | `#8C3B24` | feiticeiro | `#2F6FB0` | clérigo | `#D8CFA8` |
| xamã | `#6B7A2E` | metamorfo | `#B8862F` | cronista | `#8A2F4A` |
| skald | `#2F8578` | artesão | `#6A5A4C` | inventor | `#4A7F6A` |
| mercador | `#5F4596` | | | | |

### Domínio e app

- `OUTFIT_COLORS` ganha `oficial`: "Cor da classe" / "Class color", nível 1, sem preço nem cor fixa.
- `packages/domain` ganha o mapa tipado de cores dos 19 kits, uma função que resolve a cor da roupa,
  outra que aplica o visual e outra que informa se ele está em uso. Sem `kit`, usa-se `heroClass`.
- `spritePalette` e a gema do vestiário usam a mesma função de cor.
- Com a flag desligada, o botão e a opção `oficial` somem. Se o valor já estiver salvo, a opção
  permanece visível, e o herói continua com a cor da classe.
- Como a cor vem do kit, ela acompanha promoções e trocas de caminho, inclusive nas prévias.
- Versões antigas do app mostram carmesim. Se salvarem o vestiário, gravam carmesim no lugar de
  `oficial`. Por isso, a flag só é ligada depois que os testers estiverem na versão nova.

### Banco

Não há RPC para bloquear. Seguindo o exemplo de `habits_reminder_repeat_flag`, um gatilho
`before update of hero` em `profiles` gera `PR050` quando a flag está desligada e
`hero->>'outfit'` muda para `oficial`. Se o valor já era `oficial`, outras mudanças são aceitas.

Testes SQL:

- flag desligada: recusa a mudança para `oficial`;
- flag ligada: aceita a mudança;
- flag desligada de novo: permite outras mudanças em quem já usa `oficial` e permite sair dele.

### Testes do domínio

- Cada um dos 19 kits tem uma cor válida, diferente de todas as cores do catálogo de roupas.
- O visual muda só as três peças e funciona no nível 1, sem compras.
- A cor acompanha uma promoção que troca o kit.
- `sanitizeHero` preserva `oficial`; peças antigas, conquistadas e compradas continuam valendo.

## Lançamento

1. **Preparar a build:** decidir o que fazer com as mudanças em `app.json` e `package.json` da raiz.
   Elas parecem ter sido geradas por um comando do EAS executado na pasta errada. A configuração do
   app fica em `apps/mobile` e usa `fingerprint`; a da raiz usa `appVersion`. Qualquer reversão
   precisa de autorização e deve considerar o `package-lock.json`.
2. **Aplicar a migration**, com as três flags em 0. Pode vir antes da build, porque versões atuais do
   app não usam essas flags nem gravam `oficial`.
3. **Publicar a build** para os testers, com as duas versões da arte.
4. **Monstros:** publicar o anúncio e ligar `feature_new_boss_art`.
5. **Heróis:** avaliar o feedback sobre os monstros, publicar o anúncio e ligar
   `feature_new_hero_art`.
6. **Visual oficial:** avaliar o feedback sobre os heróis, publicar o anúncio e ligar
   `feature_official_look`.

Antes de cada etapa, conferir no aparelho com `EXPO_PUBLIC_DEV_FEATURES`. Essa opção não muda o
banco. Para salvar `oficial` no teste, a flag também precisa estar ligada no banco de
desenvolvimento, nunca no de produção.

**Voltar atrás:** pôr a flag da etapa em 0. A arte antiga volta na próxima leitura do perfil, e o
widget é atualizado quando a tela Hoje sincroniza. Desligar o visual oficial impede novas escolhas,
mas não muda o visual de quem já o usa.

### Novidades

Ao fechar as Novidades, o app marca a **versão mais recente** como vista, inclusive itens ocultos
por flag. Se os três anúncios saíssem na mesma build, os últimos poderiam nunca aparecer.

Por isso, cada etapa tem sua própria versão em `RELEASE_NOTES`, publicada por OTA compatível pouco
antes de ligar a flag. Não publicar outra nota entre o anúncio e a ativação. O item leva a flag da
etapa, `summary` de até 90 caracteres e textos em português e inglês. A correção da v6 não vira
item, porque a v5 nunca chegou aos usuários.

## Verificação

- `npm run check`, testes SQL e os testes descritos em cada entrega.
- No iOS e no Android: Hoje, vestiário, Loja, promoção, subida de nível, foco, Progresso, Fogueira,
  missão em equipe, boas-vindas e widgets.
- Para cada flag de arte: abrir o app com ela desligada e ligada, e trocar o valor entre aberturas.
- No herói: conferir todos os kits nas duas formas e uma amostra de raças, cabelos, acessórios e
  auras. Nos monstros: conferir os 17 nas cinco animações.
- Memória: confirmar que só uma versão dos atlas do herói permanece no cache após a troca.

## Organização

Cada entrega é revisada e testada separadamente, com um cartão próprio no Trello. O cartão é criado
em `A fazer` e vai para `Em andamento` quando o trabalho começa. A migration pode criar as três
flags na entrega 1; o gatilho entra na entrega 3, em outra migration.

Commit, push, build, OTA, migration em produção e ativação de flags exigem autorização específica.
Aprovar este documento autoriza apenas escrever o plano de implementação.

## A cargo de quem implementar

- A organização do código de escolha dos assets, dos caches e dos testes.
- O desenho exato da cor no guerreiro, dentro do limite definido e sujeito à aprovação da v6.
- Ajustes nas cores oficiais antes da prancha final, sem repetir cores do catálogo de roupas.
- Os textos finais das Novidades e das traduções, dentro dos limites do projeto.
