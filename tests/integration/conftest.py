"""Testes de integração com Postgres real.

Precisam de RDR2_TEST_DATABASE_URL apontando para um banco descartável (ele é apagado e recriado).
Localmente: `docker compose up -d db` e use a URL do .env.example. No CI, um serviço Postgres.
Sem a variável, os testes desta pasta são pulados.
"""

import asyncio
import json
import os
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import jwt
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from jwt import PyJWKClient
from jwt.algorithms import ECAlgorithm
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from rdr2.core.config import Environment, Settings
from rdr2.db.session import create_sessionmaker
from rdr2.ingestion.dataset_loader import load_dataset
from rdr2.ingestion.seed import seed_catalog
from rdr2.main import create_app

ROOT = Path(__file__).resolve().parents[2]
DATABASE_URL = os.environ.get("RDR2_TEST_DATABASE_URL")
SUPABASE_URL = "https://test-project.supabase.co"
ISSUER = f"{SUPABASE_URL}/auth/v1"
KID = "test-key"

pytestmark = pytest.mark.skipif(DATABASE_URL is None, reason="RDR2_TEST_DATABASE_URL não definida")

TokenFactory = Callable[..., str]


def alembic_config() -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.attributes["database_url"] = DATABASE_URL
    return config


async def _reset_and_seed() -> None:
    assert DATABASE_URL
    engine = create_async_engine(DATABASE_URL)
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    await engine.dispose()

    await asyncio.to_thread(command.upgrade, alembic_config(), "head")

    engine = create_async_engine(DATABASE_URL)
    async with create_sessionmaker(engine)() as session:
        await seed_catalog(session, load_dataset(ROOT / "data"))
    await engine.dispose()


async def _clear_user_data() -> None:
    assert DATABASE_URL
    engine = create_async_engine(DATABASE_URL)
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE user_step_progress, user_settings"))
    await engine.dispose()


@pytest.fixture(scope="session")
def database() -> str:
    asyncio.run(_reset_and_seed())
    assert DATABASE_URL
    return DATABASE_URL


@pytest.fixture(scope="session")
def signing_key() -> ec.EllipticCurvePrivateKey:
    return ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def make_token(signing_key: ec.EllipticCurvePrivateKey) -> TokenFactory:
    def factory(sub: uuid.UUID | str | None = None, *, key: Any = None, **overrides: Any) -> str:
        now = datetime.now(UTC)
        claims: dict[str, Any] = {
            "sub": str(sub or uuid.uuid4()),
            "aud": "authenticated",
            "iss": ISSUER,
            "iat": now,
            "exp": now + timedelta(minutes=5),
            "role": "authenticated",
        }
        claims.update(overrides)
        claims = {k: v for k, v in claims.items() if v is not None}
        return jwt.encode(claims, key or signing_key, algorithm="ES256", headers={"kid": KID})

    return factory


@pytest.fixture
def client(
    database: str, signing_key: ec.EllipticCurvePrivateKey, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    # Só a busca do JWKS é simulada; a validação usa o JwksTokenVerifier real.
    jwk = json.loads(ECAlgorithm.to_jwk(signing_key.public_key()))
    jwks = {"keys": [{**jwk, "kid": KID, "alg": "ES256", "use": "sig"}]}
    monkeypatch.setattr(PyJWKClient, "fetch_data", lambda self: jwks)

    settings = Settings(
        environment=Environment.TEST,
        database_url=database,
        supabase_url=SUPABASE_URL,
        cors_origins=["https://front.example"],
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client
    asyncio.run(_clear_user_data())


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
