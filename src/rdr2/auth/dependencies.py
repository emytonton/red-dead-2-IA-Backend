"""Dependência FastAPI que exige um usuário autenticado."""

import logging
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from rdr2.auth.tokens import AuthenticatedUser, InvalidTokenError, TokenVerifier

logger = logging.getLogger(__name__)
_bearer = HTTPBearer(auto_error=False, description="Access token do Supabase Auth")

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Não autenticado.",
    headers={"WWW-Authenticate": "Bearer"},
)


def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> AuthenticatedUser:
    # Função síncrona de propósito: o FastAPI a roda numa thread, e a busca do JWKS é bloqueante.
    verifier: TokenVerifier | None = request.app.state.token_verifier
    if verifier is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Autenticação não configurada.")
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _UNAUTHORIZED
    try:
        return verifier.verify(credentials.credentials)
    except InvalidTokenError as exc:
        # O motivo fica só no log; o cliente recebe uma resposta genérica.
        logger.info("Token rejeitado: %s", exc)
        raise _UNAUTHORIZED from exc


CurrentUser = Annotated[AuthenticatedUser, Depends(current_user)]
