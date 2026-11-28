"""AI task analysis over HTTP: permissions, isolation, explicit fallback, rate limit."""

from __future__ import annotations

import json
from typing import Any

import pytest
from pydantic import ValidationError

from backend.shared.infrastructure.rate_limit import SlidingWindowLimiter
from zorvak_api.settings import Settings


class FakeModel:
    provider = "openai_compatible"
    model = "fake-model"

    def __init__(self) -> None:
        self.users: list[str] = []

    def complete(self, system: str, user: str) -> str:
        self.users.append(user)
        return json.dumps(
            {
                "summary": "Prepare the report.",
                "category": "Reporting",
                "complexity": "medium",
                "complexity_reason": "Several sources.",
                "effort_low_hours": 6,
                "effort_high_hours": 10,
                "assumptions": [],
                "missing_information": ["Deadline"],
                "clarification_questions": ["Who reviews it?"],
                "skill_keys": ["S1"],
                "unmatched_skills": [],
            }
        )


def analyze(user: Any, org: str, body: dict[str, Any] | None = None) -> Any:
    return user.post(
        f"/organizations/{org}/ai/task-analysis",
        body or {"title": "Quarterly report", "description": "Q3 numbers", "locale": "en"},
    )


def test_disabled_by_default_returns_an_explicit_fallback(workspace: Any) -> None:
    admin, org = workspace()
    status = admin.get(f"/organizations/{org}/ai/status")
    assert status.status_code == 200
    assert status.json() == {"enabled": False, "provider": None, "model": None}
    r = analyze(admin, org)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "deterministic_fallback"
    assert body["fallback_reason"] == "unconfigured"
    assert body["proposal"] is None


def test_configured_model_proposes_with_workspace_skills_only(app: Any, workspace: Any) -> None:
    admin, org = workspace()
    skill = admin.post(f"/organizations/{org}/skills", {"name": "Finance"}).json()
    model = FakeModel()
    app.state.ai_model = model
    status = admin.get(f"/organizations/{org}/ai/status").json()
    assert status == {"enabled": True, "provider": "openai_compatible", "model": "fake-model"}
    r = analyze(admin, org)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "ai_assisted"
    assert body["proposal"]["suggested_skills"] == [{"id": skill["id"], "name": "Finance"}]
    assert body["proposal"]["effort_low_hours"] == "6.00"
    sent = json.loads(model.users[0].removeprefix("TASK DATA:\n"))
    assert sent["skills"] == [{"key": "S1", "name": "Finance"}]
    # Nothing is created or applied by an analysis.
    assert admin.get(f"/organizations/{org}/tasks").json() == []


def test_only_managers_can_analyze_and_other_workspaces_are_hidden(
    app: Any, workspace: Any, join: Any
) -> None:
    app.state.ai_model = FakeModel()
    admin, org = workspace()
    employee = join(admin, org, "employee")
    manager = join(admin, org, "manager")
    assert analyze(employee, org).status_code == 403
    assert analyze(manager, org).status_code == 200
    _, other_org = workspace("Other")
    assert analyze(admin, other_org).status_code == 404
    assert admin.get(f"/organizations/{other_org}/ai/status").status_code == 404


def test_rate_limit_per_workspace(app: Any, workspace: Any) -> None:
    app.state.ai_model = FakeModel()
    app.state.ai_limiter = SlidingWindowLimiter(1, 60)
    admin, org = workspace()
    assert analyze(admin, org).status_code == 200
    limited = analyze(admin, org)
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"


@pytest.mark.parametrize(
    "body",
    [
        {"title": ""},
        {"title": "x", "locale": "fr"},
        {"title": "x", "assignee": "someone"},
        {"title": "x" * 301},
    ],
)
def test_request_validation(workspace: Any, body: dict[str, Any]) -> None:
    admin, org = workspace()
    assert analyze(admin, org, body).status_code == 400


def test_settings_require_a_model_and_valid_url() -> None:
    with pytest.raises(ValidationError):
        Settings(env="test", ai_provider="openai_compatible", ai_base_url="http://x")
    with pytest.raises(ValidationError):
        Settings(env="test", ai_provider="openai_compatible", ai_model="m")
    with pytest.raises(ValidationError):
        Settings(env="test", ai_provider="anthropic", ai_model="m", ai_base_url="ftp://x")
    ok = Settings(env="test", ai_provider="anthropic", ai_model="m", ai_api_key="secret")
    assert "secret" not in repr(ok)
