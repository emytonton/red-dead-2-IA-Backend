# RDR2 Companion · API + IA

Backend do **RDR2 Companion**, uma plataforma web para acompanhar o progresso rumo aos 100% em Red Dead Redemption 2 (missões, compêndio, colecionáveis, desafios) e tirar dúvidas com um agente de IA baseado em RAG.

> Projeto de fã, sem nenhum vínculo com a Rockstar Games ou a Take-Two Interactive. "Red Dead Redemption" é marca registrada dos respectivos donos.

Front-end: [reddead2-frontend](https://github.com/emytonton/reddead2-frontend)

## Stack

- Python 3.12, [uv](https://docs.astral.sh/uv/), FastAPI, Pydantic v2
- PostgreSQL + pgvector (Supabase em produção, Docker no dev)
- Auth: Supabase Auth (o backend valida o JWT)
- IA: Gemini Flash (free tier), com Groq como fallback
- Qualidade: ruff, mypy (strict), pytest, pre-commit, gitleaks, pip-audit

## Estrutura

```
src/rdr2/
  core/       config, middlewares de segurança, erros
  api/        rotas transversais (health)
  auth/       validação do JWT do Supabase
  db/         engine, sessões e base dos modelos
  catalog/    itens do jogo: schema do dataset, modelos, rotas
  progress/   progresso do usuário e % de conclusão
  users/      preferências, exportação e exclusão (LGPD)
  assistant/  agente RAG                   (M4)
  llm/        provedores de LLM/embeddings (M4)
  ingestion/  CLI de ingestão de dados     (M1/M4)
data/         dataset curado do jogo (YAML)
migrations/   migrações do banco (Alembic)
docs/adr/     decisões de arquitetura
tests/
```

## Rodando localmente

Pré-requisitos: [uv](https://docs.astral.sh/uv/getting-started/installation/) e Docker.

```bash
cp .env.example .env                       # ajuste senha e RDR2_SUPABASE_URL
docker compose up -d db                    # Postgres + pgvector
uv sync                                    # instala dependências
uv run pre-commit install                  # hooks de lint e segredos
uv run alembic upgrade head                # cria as tabelas
uv run python -m rdr2.ingestion seed data  # carrega o catálogo (idempotente)
uv run uvicorn rdr2.main:app --reload
```

## API

| Rota | Login | Descrição |
|---|---|---|
| `GET /catalog/categories` | não | Categorias com totais e grupos |
| `GET /catalog/items` | não | Itens com filtros (`category`, `group`, `chapter`, `q`) e paginação |
| `GET /catalog/items/{id}` | não | Um item |
| `GET /progress/summary` | sim | % por categoria e geral (itens e etapas) |
| `GET /progress/items` | sim | Itens com alguma etapa marcada, com o estado de cada etapa |
| `GET /progress/missing` | sim | O que falta, com os mesmos filtros do catálogo |
| `PUT/DELETE /progress/items/{id}` | sim | Marca as etapas obrigatórias / desmarca todas (idempotente); `count` para requisitos com quantidade |
| `PUT/DELETE /progress/steps/{id}` | sim | Marca/desmarca uma etapa (ex.: animal "estudado"); devolve o progresso do item |
| `POST /progress/bulk` | sim | Marca/desmarca até 500 itens de uma vez |
| `GET/PUT /me/settings` | sim | Capítulo atual (anti-spoiler) e idioma |
| `GET /me/export` | sim | Exporta os dados do usuário (LGPD) |
| `DELETE /me` | sim | Apaga progresso e preferências (LGPD) |

Cada item tem etapas (`steps` no catálogo): animais "estudado" e "esfolado", cavalos "estudado", "montado" e "vínculo nível 4", missões "concluída" e "medalha de ouro" (opcional) etc. Itens sem etapas próprias têm uma etapa única (`done`). Um item está completo quando todas as etapas obrigatórias estão feitas.

O login é feito no front pelo Supabase Auth; a API recebe `Authorization: Bearer <access token>` e valida assinatura (JWKS do projeto), expiração, emissor e audiência. O usuário é sempre o `sub` do token.

A documentação interativa fica em http://localhost:8000/docs (desativada em produção).

## Checks

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run pytest --cov   # integração roda se RDR2_TEST_DATABASE_URL estiver definida;
                      # o CI exige 100% de cobertura (linhas e ramos)
uv run pip-audit
```

O CI roda todos eles em cada PR.

## Dados do jogo e licenças

- Código: [MIT](LICENSE).
- Conteúdo derivado de wikis de licença aberta (ex.: Red Dead Wiki no Fandom, CC BY-SA 3.0) mantém a licença e a atribuição de origem, registradas em cada item (`source_url`).
- Não usamos logos, artes, capturas nem o mapa oficial do jogo.

## Segurança

Veja [SECURITY.md](SECURITY.md).
