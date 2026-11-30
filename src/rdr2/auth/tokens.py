"""Validação do JWT do Supabase Auth.

A API nunca emite tokens nem guarda senhas: só confere a assinatura (chaves públicas do JWKS do
projeto), a expiração, o emissor e a audiência. O `sub` do token é o id do usuário.
"""

import uuid
from dataclasses import dataclass
from typing import Any, Protocol

import jwt
from jwt import PyJWKClient


class InvalidTokenError(Exception):
    """Token ausente, malformado, expirado ou de outra origem."""


@dataclass(frozen=True)
class AuthenticatedUser:
    id: uuid.UUID


class TokenVerifier(Protocol):
    def verify(self, token: str) -> AuthenticatedUser: ...


def user_from_claims(claims: dict[str, Any]) -> AuthenticatedUser:
    if claims.get("is_anonymous"):
        raise InvalidTokenError("usuário anônimo não tem acesso")
    try:
        return AuthenticatedUser(id=uuid.UUID(str(claims["sub"])))
    except (KeyError, ValueError) as exc:
        raise InvalidTokenError("claim 'sub' inválida") from exc


class JwksTokenVerifier:
    """Valida tokens com as chaves públicas publicadas pelo Supabase (com cache)."""

    def __init__(self, jwks_url: str, *, issuer: str, audience: str, algorithms: list[str]) -> None:
        self._jwks = PyJWKClient(jwks_url, cache_keys=True, lifespan=3600, timeout=5)
        self._issuer = issuer
        self._audience = audience
        self._algorithms = algorithms

    def verify(self, token: str) -> AuthenticatedUser:
        try:
            signing_key = self._jwks.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=self._algorithms,
                audience=self._audience,
                issuer=self._issuer,
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
                leeway=10,
            )
        except jwt.PyJWTError as exc:
            raise InvalidTokenError(str(exc)) from exc
        return user_from_claims(claims)
