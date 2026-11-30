import pytest
from fastapi.testclient import TestClient

from rdr2.core.config import Environment, Settings
from rdr2.main import create_app


def test_health_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_security_headers_present(client: TestClient) -> None:
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'none'" in response.headers["content-security-policy"]
    assert "strict-transport-security" not in response.headers


def test_cors_allows_only_configured_origin(client: TestClient) -> None:
    allowed = client.get("/health", headers={"Origin": "https://front.example"})
    blocked = client.get("/health", headers={"Origin": "https://evil.example"})
    assert allowed.headers["access-control-allow-origin"] == "https://front.example"
    assert "access-control-allow-origin" not in blocked.headers


def test_body_too_large_rejected(settings: Settings) -> None:
    limited = settings.model_copy(update={"max_body_bytes": 10})
    with TestClient(create_app(limited)) as client:
        response = client.post("/health", content=b"x" * 11)
    assert response.status_code == 413


def test_production_hides_docs_and_sets_hsts() -> None:
    production = Settings(
        environment=Environment.PRODUCTION, supabase_url="https://example.supabase.co"
    )
    with TestClient(create_app(production)) as client:
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404
        assert "strict-transport-security" in client.get("/health").headers


def test_production_requires_supabase_url() -> None:
    with pytest.raises(RuntimeError, match="RDR2_SUPABASE_URL"):
        create_app(Settings(environment=Environment.PRODUCTION))
