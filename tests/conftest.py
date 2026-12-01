from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from rdr2.core.config import Environment, Settings
from rdr2.main import create_app


@pytest.fixture(autouse=True)
def ignore_local_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """Os testes não leem o `.env` de quem roda (o CI e cada máquina veem a mesma config)."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)


@pytest.fixture
def settings() -> Settings:
    return Settings(environment=Environment.TEST, cors_origins=["https://front.example"])


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client
