# ADR 0003 · Agente de IA com custo zero

- Status: aceito
- Data: 2026-11-29

## Contexto

O agente responde perguntas sobre o jogo (onde achar animais, quando missões aparecem etc.). Requisito: não gastar nada com IA.

## Decisão

- LLM principal: **Gemini Flash** (free tier da API, com function calling). Fallback: **Groq** (free tier) quando o limite estourar.
- Ambos atrás de uma interface `LLMProvider`; trocar de provedor é configuração.
- Embeddings: Gemini embedding (free) ou modelo multilíngue pequeno local (`fastembed`), decidido no M4 pela memória disponível no free tier.
- RAG com busca híbrida (pgvector + full-text do Postgres, fusão RRF), filtro anti-spoiler pelo capítulo do usuário e tools só de leitura.
- Cota diária por usuário e cache de respostas para caber nos limites gratuitos.

## Consequências

- No free tier, o Google pode usar as requisições para melhorar produtos. Por isso nenhum dado pessoal vai para o LLM, e a tela do chat avisa isso.
- Limites de requisição podem negar respostas em pico; o fallback e a cota reduzem isso.
- Modelo local (Ollama) foi descartado: hospedar exige GPU, que não existe de graça.
