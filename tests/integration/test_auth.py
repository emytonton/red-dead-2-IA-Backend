from datetime import UTC, datetime, timedelta

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from tests.integration.conftest import TokenFactory, auth, pytestmark  # noqa: F401


def test_requires_token(client: TestClient) -> None:
    response = client.get("/progress/summary")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_accepts_valid_token(client: TestClient, make_token: TokenFactory) -> None:
    assert client.get("/progress/summary", headers=auth(make_token())).status_code == 200


@pytest.mark.parametrize(
    "overrides",
    [
        {"exp": datetime.now(UTC) - timedelta(minutes=5)},
        {"aud": "anon"},
        {"iss": "https://evil.supabase.co/auth/v1"},
        {"sub": "not-a-uuid"},
        {"is_anonymous": True},
        {"exp": None},
    ],
    ids=["expired", "audience", "issuer", "sub", "anonymous", "no-exp"],
)
def test_rejects_invalid_claims(
    client: TestClient, make_token: TokenFactory, overrides: dict[str, object]
) -> None:
    response = client.get("/progress/summary", headers=auth(make_token(**overrides)))
    assert response.status_code == 401
    assert response.json() == {"detail": "Não autenticado."}


def test_rejects_token_signed_by_other_key(client: TestClient, make_token: TokenFactory) -> None:
    forged = make_token(key=ec.generate_private_key(ec.SECP256R1()))
    assert client.get("/progress/summary", headers=auth(forged)).status_code == 401


def test_rejects_garbage_and_wrong_scheme(client: TestClient, make_token: TokenFactory) -> None:
    assert client.get("/progress/summary", headers=auth("abc.def.ghi")).status_code == 401
    basic = {"Authorization": f"Basic {make_token()}"}
    assert client.get("/progress/summary", headers=basic).status_code == 401


def test_catalog_is_public(client: TestClient) -> None:
    assert client.get("/catalog/categories").status_code == 200
