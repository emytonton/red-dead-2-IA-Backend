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
  catalog/    itens do jogo                (M2)
  progress/   progresso do usuário         (M2)
  assistant/  agente RAG                   (M4)
  llm/        provedores de LLM/embeddings (M4)
  ingestion/  CLI de ingestão de dados     (M1/M4)
data/         dataset curado do jogo (YAML)
docs/adr/     decisões de arquitetura
tests/
```

## Rodando localmente

Pré-requisitos: [uv](https://docs.astral.sh/uv/getting-started/installation/) e Docker.

```bash
cp .env.example .env
docker compose up -d db          # Postgres + pgvector
uv sync                          # instala dependências
uv run pre-commit install        # hooks de lint e segredos
uv run uvicorn rdr2.main:app --reload
```

A documentação interativa fica em http://localhost:8000/docs (desativada em produção).

## Checks

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run pytest --cov
uv run pip-audit
```

O CI roda todos eles em cada PR.

## Dados do jogo e licenças

- Código: [MIT](LICENSE).
- Conteúdo derivado de wikis de licença aberta (ex.: Red Dead Wiki no Fandom, CC BY-SA 3.0) mantém a licença e a atribuição de origem, registradas em cada item (`source_url`).
- Não usamos logos, artes, capturas nem o mapa oficial do jogo.

## Segurança

Veja [SECURITY.md](SECURITY.md).
