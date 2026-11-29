# Dataset curado do jogo

Fonte da verdade para listas e checklists (missões, compêndio, colecionáveis, desafios). Arquivos YAML validados pelo schema em [`src/rdr2/catalog/dataset.py`](../src/rdr2/catalog/dataset.py).

```
data/
  missions/<capítulo>.yaml   missões da história, um arquivo por capítulo/epílogo
  animals/compendium.yaml    animais do compêndio, agrupados por espécie
```

Validar:

```bash
uv run python -m rdr2.ingestion validate data
```

O CI roda a mesma validação (e `tests/test_dataset_files.py`).

## Campos

| Campo | Descrição |
|---|---|
| `slug` | Identificador estável (minúsculas e hífens), único por categoria |
| `name_en` / `name_pt` | Nome em inglês e em português do Brasil |
| `group` | Grupo do item (ex.: espécie do animal), definido em `groups` |
| `chapter` / `order` | Capítulo e ordem sugerida (missões) |
| `tags` | `optional`, `honor`, `cutscene`, `legendary` |
| `source_url` | Página de origem |

## Fontes e licença

Só use fontes de licença aberta, com atribuição. O conteúdo atual vem da [Red Dead Wiki](https://reddead.fandom.com) (Fandom), em inglês e PT-BR, sob **CC BY-SA 3.0**; cada arquivo registra a fonte em `source` e cada item em `source_url`. Os dados derivados seguem a mesma licença.

## Pendências conhecidas

- **Animais:** a tabela da wiki lista 180 variedades, mas o texto da mesma página fala em 178. Mantidas as 180 até confirmar no jogo quais duas não contam.
- **Missões:** "Money Lending and Other Sins IV" não tem página na wiki PT-BR; o nome em português segue o padrão da série.
