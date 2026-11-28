"""M0-05: secure-by-default configuration and response headers."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from zorvak_api.main import create_app
from zorvak_api.settings import Settings

PROD_DB = "postgresql+psycopg://u:p@db/zorvak"


def test_ai_is_disabled_by_default() -> None:
    assert Settings(env="test").ai_provider == "disabled"


@pytest.mark.parametrize("origins", ["*", "http://app.example.test", "https://ok.test,*"])
def test_production_rejects_insecure_cors(origins: str) -> None:
    with pytest.raises(ValidationError, match="CORS origin"):
        Settings(env="production", cors_origins=origins, database_url=PROD_DB)


def test_production_requires_database_url() -> None:
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        Settings(env="production", cors_origins="https://app.example.test")


def test_production_hides_interactive_docs_but_keeps_contract() -> None:
    settings = Settings(
        env="production", cors_origins="https://app.example.test", database_url=PROD_DB
    )
    client = TestClient(create_app(settings))
    assert client.get("/api/v1/docs").status_code == 404
    assert client.get("/api/v1/openapi.json").status_code == 200


def test_security_headers_on_api_responses() -> None:
    r = TestClient(create_app(Settings(env="test"))).get("/api/v1/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Content-Security-Policy"].startswith("default-src 'none'")
    assert r.headers["Cache-Control"] == "no-store"


def test_cors_only_allows_configured_origins() -> None:
    client = TestClient(create_app(Settings(env="test", cors_origins="http://localhost:3000")))
    allowed = client.get("/api/v1/health", headers={"Origin": "http://localhost:3000"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"
    denied = client.get("/api/v1/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in denied.headers


def test_cors_preflight_allows_every_method_the_api_uses() -> None:
    """Regression: PUT was missing, so browsers blocked schedule and skill updates."""
    app = create_app(Settings(env="test", cors_origins="http://localhost:3000"))
    used = {method.upper() for ops in app.openapi()["paths"].values() for method in ops}
    assert {"GET", "POST", "PUT", "PATCH", "DELETE"} <= used
    client = TestClient(app)
    for method in sorted(used):
        r = client.options(
            "/api/v1/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": method,
                "Access-Control-Request-Headers": "content-type,x-csrf-token",
            },
        )
        assert r.status_code == 200, f"preflight for {method} rejected"
