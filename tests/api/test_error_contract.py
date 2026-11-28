"""M0-02: every failure uses the documented error envelope; correlation ids propagate."""

from fastapi import Query
from fastapi.testclient import TestClient

from backend.shared.contracts.errors import DomainError, ErrorCode
from zorvak_api.main import create_app
from zorvak_api.settings import Settings


def _client() -> TestClient:
    app = create_app(Settings(env="test"))

    @app.get("/api/v1/_test/validate")
    def validate(n: int = Query(..., gt=0)) -> dict[str, int]:
        return {"n": n}

    @app.get("/api/v1/_test/conflict")
    def conflict() -> None:
        raise DomainError(ErrorCode.VERSION_CONFLICT, "Task changed", {"current_version": 4})

    @app.get("/api/v1/_test/boom")
    def boom() -> None:
        raise RuntimeError("secret-internal-detail")

    return TestClient(app, raise_server_exceptions=False)


def test_health_payload() -> None:
    r = _client().get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": "0.1.0"}


def test_unknown_route_returns_not_found_envelope() -> None:
    r = _client().get("/api/v1/does-not-exist")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


def test_validation_error_is_400_with_field_details() -> None:
    r = _client().get("/api/v1/_test/validate", params={"n": 0})
    assert r.status_code == 400
    body = r.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    assert body["details"]["fields"][0]["loc"] == ["query", "n"]


def test_domain_error_maps_to_status_and_details() -> None:
    r = _client().get("/api/v1/_test/conflict")
    assert r.status_code == 409
    assert r.json() == {
        "error": {
            "code": "VERSION_CONFLICT",
            "message": "Task changed",
            "details": {"current_version": 4},
        }
    }


def test_unhandled_error_does_not_leak_internals() -> None:
    r = _client().get("/api/v1/_test/boom")
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret-internal-detail" not in r.text


def test_request_id_is_generated_or_propagated() -> None:
    client = _client()
    generated = client.get("/api/v1/health").headers["X-Request-ID"]
    assert len(generated) == 32
    assert (
        client.get("/api/v1/health", headers={"X-Request-ID": "abc-12345"}).headers["X-Request-ID"]
        == "abc-12345"
    )
    # Unsafe values are replaced, not echoed.
    unsafe = client.get("/api/v1/health", headers={"X-Request-ID": "<script>"})
    assert unsafe.headers["X-Request-ID"] != "<script>"
