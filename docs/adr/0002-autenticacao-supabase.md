# ADR 0002 · Autenticação com Supabase Auth

- Status: aceito
- Data: 2026-11-29

## Contexto

O progresso precisa sincronizar entre dispositivos, então há contas. Escrever autenticação do zero (hash de senha, verificação de e-mail, recuperação, OAuth) é a parte com mais risco de falha de segurança.

## Decisão

- Usar **Supabase Auth** (free): Google/Discord e e-mail com verificação.
- A API valida o JWT pelo JWKS do projeto: assinatura, `exp`, `iss` e `aud`. O `sub` é o `user_id`.
- Todo acesso a dados do usuário é filtrado pelo `user_id` do token. RLS no Supabase como segunda barreira.
- Como o token fica no navegador, o front adota CSP restritiva e não renderiza HTML cru.

## Consequências

- Dependência de um fornecedor para auth; mitigada por ser JWT padrão (dá pra migrar).
- Dados pessoais guardados: só e-mail e progresso. Exportar e excluir conta fazem parte do escopo (LGPD).
