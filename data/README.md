# Dataset curado do jogo

Fonte da verdade para listas e checklists. Arquivos YAML validados pelo schema em [`src/rdr2/catalog/dataset.py`](../src/rdr2/catalog/dataset.py).

```
data/
  missions/<capítulo>.yaml          missões da história, um arquivo por capítulo/epílogo (122)
  stranger-missions.yaml            linhas de missões de estranhos (27)
  animals/compendium.yaml           animais do compêndio, agrupados por espécie (180)
  fish.yaml                         peixes, com as versões lendárias (30)
  plants.yaml                       plantas do compêndio (43)
  challenges.yaml                   desafios, 9 conjuntos x 10 níveis (90)
  cigarette-cards.yaml              cartas de cigarro, 12 coleções x 12 (144)
  collectibles/dreamcatchers.yaml   filtros dos sonhos (20)
  collectibles/dinosaur-bones.yaml  ossos de dinossauro (30)
  collectibles/rock-carvings.yaml   entalhes em rocha (10)
  compendium/horses.yaml            raças de cavalo (19)
  compendium/weapons.yaml           armas (60 do compêndio + 8 a conferir)
  compendium/equipment.yaml         equipamentos (74)
  compendium/gangs.yaml             gangues (6)
  gang-hideouts.yaml                esconderijos de gangue (9)
  bounties.yaml                     caça a recompensas (13 cartazes + 8 durante missões)
  treasure-hunts.yaml               sequências de mapas do tesouro (8)
  points-of-interest.yaml           pontos de interesse (50)
  completion-requirements.yaml      requisitos para os 100% (35)
  characters.yaml                   personagens com foto na wiki (372; só enciclopédia, sem progresso)
```

Validar:

```bash
uv run python -m rdr2.ingestion validate data
```

O CI roda a mesma validação (e `tests/test_dataset_files.py`, que confere as contagens fixas).

## Campos

| Campo | Descrição |
|---|---|
| `slug` | Identificador estável (minúsculas e hífens), único por categoria |
| `name_en` / `name_pt` | Nome em inglês e em português do Brasil |
| `description_en` / `description_pt` | Descrição curta (tarefa do desafio, dica de local) |
| `group` | Grupo do item (espécie, conjunto de desafios, coleção, estado), definido em `groups` |
| `region` | Estado e/ou área do mapa |
| `chapter` / `order` | Capítulo e ordem (missões: ordem sugerida; desafios: nível; colecionáveis: número) |
| `parts` | Quantidade de partes (missões de estranhos) ou de mapas (caças ao tesouro) |
| `target` | Quantidade exigida (requisitos de 100%) |
| `steps` | No arquivo: etapas dos itens (`slug`, nomes, `optional`). No item: subconjunto delas. Sem etapas, o item tem uma etapa única implícita |
| `tags` | `optional`, `honor`, `cutscene`, `legendary`, `mission_specific`, `exclusive` (edição especial/pré-venda), `unverified` (fontes divergem) |
| `source_url` | Página de origem |

## Etapas

| Categoria | Etapas | Fonte |
|---|---|---|
| Animais | estudado, esfolado ou depenado (cães e gatos: só estudado) | troféus "Zoologist" e "Skin Deep"; Red Dead Wiki ("Missable Content", "Skinning": domésticos não são esfolados) |
| Cavalos | estudado, montado, vínculo nível 4 | gtabase (estudar); wiki "100% Completion" (montar todas as raças, vínculo 4) |
| Missões | concluída, medalha de ouro (opcional; cenas não têm) | wiki "100% Completion" |
| Peixes | pescado; lendários também "enviado ao Jeremy Gill" | gtabase; wiki "Fishing" |

As etapas são adicionadas por um script depois de gerar os YAML. "Rastrear" e "matar" (citados pela wiki para encher o compêndio) não viraram etapas porque as fontes não dizem para quais animais valem; dá para incluir se for confirmado no jogo.

## Fontes e licença

Textos (descrições, dicas de local) só de fontes de licença aberta, com atribuição. O conteúdo vem principalmente da [Red Dead Wiki](https://reddead.fandom.com) (Fandom), em inglês e PT-BR, sob **CC BY-SA 3.0**; cada arquivo registra a fonte em `source` e os itens em `source_url`. Os dados derivados seguem a mesma licença.

Quando a wiki não tem a lista completa, os **nomes** (fatos) são conferidos em guias como [PowerPyx](https://www.powerpyx.com/red-dead-redemption-2-full-compendium/) e [gtabase.com](https://www.gtabase.com/red-dead-redemption-2/guides/red-dead-redemption-2-100-completion-guide-checklist), sem copiar texto deles. Isso vale para as listas do compêndio de cavalos, armas, equipamentos e gangues; links e detalhes continuam vindo da wiki.

Quando a wiki não tem versão PT-BR, o cabeçalho do arquivo diz o que foi feito:

- **Requisitos de 100%:** textos em português são tradução própria.
- **Descrições das missões (história e estranhos):** o inglês é a introdução da página de cada missão na wiki (link em `source_url`), sem a frase de abertura que só repete o título; o português é tradução própria desse texto, porque a wiki PT-BR não tem página para a maioria das missões.
- **Peixes lendários, cartas de cigarro, cavalos, armas, equipamentos, gangues, recompensas, mapas do tesouro, pontos de interesse e descrições de locais:** ficam só em inglês (nomes próprios ou sem fonte em português).
- **Rótulos de colecionáveis numerados** ("Filtro dos Sonhos 1", "Entalhe em Rocha 1"…): gerados a partir do número.
- **Missões de estranhos:** 10 nomes PT-BR vêm do link de idioma da wiki; os outros 17 foram pareados pelo título equivalente na lista PT-BR.

## Pendências conhecidas

- **Animais:** a tabela da wiki lista 180 variedades, mas o texto da mesma página fala em 178. Mantidas as 180 até confirmar no jogo quais duas não contam.
- **Missões:** a wiki diz que 107 missões da história contam para os 100%; nossa lista tem 122 porque inclui missões opcionais e partes listadas separadamente. "Money Lending and Other Sins IV" não tem página na wiki PT-BR (nome em português pelo padrão da série).
- **Cartas:** na coleção "Horses", a wiki dá o mesmo local para "American Standardbred" e "Missouri Fox Trotter"; um dos dois provavelmente está errado na fonte.
- **Peixes lendários:** a wiki tem página para os 15 (incluindo os dois pickerels como Modo História), mas a gtabase fala em 13 peixes lendários. Mantidos os 15.
- **Armas:** a lista do compêndio de 2018 tem 60 (gtabase cita 59). As 8 armas da wiki que não estão nela ficam marcadas `unverified`; "Lowry's Revolver" fica de fora (só pelo GTA Online, segundo a wiki).
- **Equipamentos:** 74 na lista de 2018; leitores relatam até 79 em versões mais novas.
