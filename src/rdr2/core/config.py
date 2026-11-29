"""Configuração da aplicação, lida de variáveis de ambiente (prefixo RDR2_)."""

from enum import StrEnum
from functools import lru_cache

from pydantic import Field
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

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION


@lru_cache
def get_settings() -> Settings:
    return Settings()
