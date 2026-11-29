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
  completion-requirements.yaml      requisitos para os 100% (35)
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
| `parts` | Quantidade de partes (missões de estranhos) |
| `target` | Quantidade exigida (requisitos de 100%) |
| `tags` | `optional`, `honor`, `cutscene`, `legendary` |
| `source_url` | Página de origem |

## Fontes e licença

Só use fontes de licença aberta, com atribuição. O conteúdo atual vem da [Red Dead Wiki](https://reddead.fandom.com) (Fandom), em inglês e PT-BR, sob **CC BY-SA 3.0**; cada arquivo registra a fonte em `source` e os itens em `source_url`. Os dados derivados seguem a mesma licença.

Quando a wiki não tem versão PT-BR, o cabeçalho do arquivo diz o que foi feito:

- **Requisitos de 100%:** textos em português são tradução própria.
- **Peixes lendários, cartas de cigarro e descrições de locais dos colecionáveis:** ficam só em inglês.
- **Rótulos de colecionáveis numerados** ("Filtro dos Sonhos 1", "Entalhe em Rocha 1"…): gerados a partir do número.
- **Missões de estranhos:** 10 nomes PT-BR vêm do link de idioma da wiki; os outros 17 foram pareados pelo título equivalente na lista PT-BR.

## Pendências conhecidas

- **Animais:** a tabela da wiki lista 180 variedades, mas o texto da mesma página fala em 178. Mantidas as 180 até confirmar no jogo quais duas não contam.
- **Missões:** a wiki diz que 107 missões da história contam para os 100%; nossa lista tem 122 porque inclui missões opcionais e partes listadas separadamente. "Money Lending and Other Sins IV" não tem página na wiki PT-BR (nome em português pelo padrão da série).
- **Cartas:** na coleção "Horses", a wiki dá o mesmo local para "American Standardbred" e "Missouri Fox Trotter"; um dos dois provavelmente está errado na fonte.
