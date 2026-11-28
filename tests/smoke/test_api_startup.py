"""M0-01 smoke test: the API application assembles and answers its health check."""

from fastapi.testclient import TestClient

from zorvak_api.main import create_app
from zorvak_api.settings import Settings


def test_api_starts_and_reports_health() -> None:
    client = TestClient(create_app(Settings(env="test")))
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
