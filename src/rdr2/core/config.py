"""Configuração da aplicação, lida de variáveis de ambiente (prefixo RDR2_)."""

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    LOCAL = "local"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RDR2_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Environment = Environment.LOCAL
    app_name: str = "RDR2 Companion API"
    # Origens do front autorizadas no CORS. Nunca use "*": a API recebe tokens de usuário.
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    # Tamanho máximo do corpo de uma requisição, em bytes.
    max_body_bytes: int = 64 * 1024

    # URL async do Postgres (postgresql+asyncpg://...). Secreta: contém a senha.
    database_url: SecretStr = SecretStr("postgresql+asyncpg://localhost:5432/rdr2")

    # Supabase Auth: a API só valida tokens; nunca recebe a service role key.
    supabase_url: HttpUrl | None = None
    jwt_audience: str = "authenticated"
    jwt_algorithms: list[str] = Field(default_factory=lambda: ["ES256", "RS256"])

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION

    @property
    def jwt_issuer(self) -> str | None:
        return f"{str(self.supabase_url).rstrip('/')}/auth/v1" if self.supabase_url else None

    @property
    def jwks_url(self) -> str | None:
        return f"{self.jwt_issuer}/.well-known/jwks.json" if self.jwt_issuer else None


@lru_cache
def get_settings() -> Settings:
    return Settings()
