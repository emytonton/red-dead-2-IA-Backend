# ADR 0001 · Arquitetura geral

- Status: aceito
- Data: 2026-11-29

## Contexto

Plataforma web para acompanhar o progresso em RDR2 e tirar dúvidas com IA. Precisa funcionar em qualquer dispositivo com navegador, ter custo zero de hospedagem e IA, e ser segura para ficar pública.

## Decisão

- Dois repositórios: este (API + IA) e `reddead2-frontend` (SPA React).
- Backend em **Python + FastAPI**, pelo ecossistema de IA/RAG mais maduro. Camadas `router → service → repository`, organizadas por domínio (`catalog`, `progress`, `assistant`).
- **PostgreSQL + pgvector** como banco único: catálogo, progresso e vetores do RAG no mesmo lugar, sem um vector DB à parte.
- **Supabase** (free) para Postgres e Auth; API no Render ou Koyeb (free); front na Vercel (free).
- Contrato entre front e back pelo **OpenAPI** gerado pelo FastAPI; o front gera o cliente tipado a partir dele.

## Consequências

- Um só banco simplifica deploy e backups, mas acopla a escala do RAG à do Postgres (aceitável no volume esperado).
- Free tiers dormem quando ociosos: a primeira requisição depois de um tempo pode demorar.
