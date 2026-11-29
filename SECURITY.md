# Política de segurança

## Reportando uma vulnerabilidade

Não abra uma issue pública. Use o **Private vulnerability reporting** do GitHub (aba *Security* → *Report a vulnerability*) deste repositório.

Inclua os passos para reproduzir e o impacto esperado. A resposta inicial acontece em até 7 dias.

## Práticas adotadas

- Nenhum segredo no repositório: configuração só por variável de ambiente; `gitleaks` no pre-commit e no CI.
- Dependências fixadas em lockfile e auditadas (`pip-audit`, Dependabot, CodeQL).
- Autenticação delegada ao Supabase Auth; a API valida assinatura, expiração, emissor e audiência do JWT.
- Todo acesso a dados de progresso é filtrado pelo usuário do token, nunca por um id enviado pelo cliente.
- CORS com lista de origens permitidas, headers de segurança, limite de tamanho de requisição, rate limit e cota diária para a IA.
- Erros sem stack trace em produção; documentação interativa (`/docs`) desativada em produção.
- O agente de IA só tem ferramentas de leitura, restritas ao usuário logado; conteúdo externo é tratado como dado, nunca como instrução. Nenhum dado pessoal é enviado ao provedor de LLM.
