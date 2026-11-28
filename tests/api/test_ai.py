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

    def __init__(self, skill_keys: list[str] | None = None) -> None:
        self.users: list[str] = []
        self.skill_keys = ["S1"] if skill_keys is None else skill_keys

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
                "skill_keys": self.skill_keys,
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
    app.state.ai_runtime.server_model = model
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
    app.state.ai_runtime.server_model = FakeModel()
    admin, org = workspace()
    employee = join(admin, org, "employee")
    manager = join(admin, org, "manager")
    assert analyze(employee, org).status_code == 403
    assert analyze(manager, org).status_code == 200
    _, other_org = workspace("Other")
    assert analyze(admin, other_org).status_code == 404
    assert admin.get(f"/organizations/{other_org}/ai/status").status_code == 404


def test_rate_limit_per_workspace(app: Any, workspace: Any) -> None:
    app.state.ai_runtime.server_model = FakeModel()
    app.state.ai_runtime.limiter = SlidingWindowLimiter(1, 60)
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
    ok = Settings(
        env="test", ai_provider="anthropic", ai_model="m", ai_api_key="sk-zz-very-private"
    )
    assert "sk-zz-very-private" not in repr(ok)


# --- Workspace AI settings (ADR-021) ---------------------------------------------------


class Recorder:
    """Model factory that records the config it receives and answers like a real model."""

    def __init__(self) -> None:
        self.configs: list[Any] = []

    def __call__(self, config: Any) -> Any:
        self.configs.append(config)
        model = FakeModel(skill_keys=[])
        model.model = config.model
        return model


@pytest.fixture
def recorder(app: Any) -> Recorder:
    from backend.modules.ai_intelligence.public import load_secret_box

    rec = Recorder()
    app.state.ai_runtime.model_factory = rec
    app.state.ai_runtime.secret_box = load_secret_box(
        "test-secret",
        production=False,
        data_dir=None,  # type: ignore[arg-type]
    )
    return rec


CUSTOM = {
    "mode": "custom",
    "protocol": "openai_compatible",
    "preset": "openai",
    "base_url": "https://api.openai.com/v1",
    "model": "gpt-test",
    "api_key": "sk-workspace-secret",
}


def settings_url(org: str) -> str:
    return f"/organizations/{org}/ai/settings"


def put(user: Any, org: str, body: dict[str, Any]) -> Any:
    return user.client.put(f"/api/v1{settings_url(org)}", json=body, headers=user._headers(None))


def test_defaults_follow_the_server_and_only_admins_manage(
    workspace: Any, join: Any, recorder: Recorder
) -> None:
    admin, org = workspace()
    body = admin.get(settings_url(org)).json()
    assert body["mode"] == "server"
    assert body["has_api_key"] is False
    assert body["server_default_available"] is False
    assert body["can_store_keys"] is True
    manager = join(admin, org, "manager")
    assert manager.get(settings_url(org)).status_code == 403
    assert put(manager, org, CUSTOM).status_code == 403
    assert manager.post(f"{settings_url(org)}/test", CUSTOM).status_code == 403


def test_custom_settings_are_used_and_the_key_is_never_returned(
    app: Any, workspace: Any, join: Any, recorder: Recorder, migrated_engine: Any
) -> None:
    admin, org = workspace()
    saved = put(admin, org, CUSTOM)
    assert saved.status_code == 200, saved.text
    assert saved.json()["has_api_key"] is True
    assert "sk-workspace-secret" not in saved.text
    assert "sk-workspace-secret" not in admin.get(settings_url(org)).text
    from sqlalchemy import text

    with migrated_engine.connect() as conn:
        stored = conn.execute(text("SELECT api_key_ciphertext FROM workspace_ai_settings")).scalar()
    assert stored and "sk-workspace-secret" not in stored

    manager = join(admin, org, "manager")
    status = manager.get(f"/organizations/{org}/ai/status").json()
    assert status == {"enabled": True, "provider": "openai_compatible", "model": "gpt-test"}
    assert analyze(manager, org).json()["mode"] == "ai_assisted"
    config = recorder.configs[-1]
    assert (config.base_url, config.api_key, config.model) == (
        "https://api.openai.com/v1",
        "sk-workspace-secret",
        "gpt-test",
    )

    # Saving without api_key keeps it; clear_api_key removes it.
    kept = put(admin, org, {k: v for k, v in CUSTOM.items() if k != "api_key"})
    assert kept.json()["has_api_key"] is True
    cleared = put(admin, org, {**CUSTOM, "api_key": None, "clear_api_key": True})
    assert cleared.json()["has_api_key"] is False

    # Another workspace is unaffected.
    other_admin, other_org = workspace("Other")
    assert other_admin.get(f"/organizations/{other_org}/ai/status").json()["enabled"] is False


def test_turning_ai_off_is_an_explicit_fallback(
    workspace: Any, recorder: Recorder, app: Any
) -> None:
    app.state.ai_runtime.server_model = FakeModel()
    admin, org = workspace()
    assert put(admin, org, {"mode": "off"}).status_code == 200
    body = analyze(admin, org).json()
    assert body["mode"] == "deterministic_fallback"
    assert body["fallback_reason"] == "disabled"
    assert admin.get(f"/organizations/{org}/ai/status").json()["enabled"] is False


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({**CUSTOM, "model": None}, "Enter the model name"),
        ({**CUSTOM, "base_url": None}, "Enter the service address (base URL)"),
        ({**CUSTOM, "base_url": "file:///etc/passwd"}, "plain http"),
        ({**CUSTOM, "base_url": "https://user:pw@example.com/v1"}, "plain http"),
        ({"mode": "server"}, "no default AI"),
    ],
)
def test_invalid_settings_are_rejected(
    workspace: Any, recorder: Recorder, body: dict[str, Any], message: str
) -> None:
    admin, org = workspace()
    r = put(admin, org, body)
    assert r.status_code == 400
    assert message in r.json()["error"]["message"]


def test_private_addresses_can_be_forbidden(app: Any, workspace: Any, recorder: Recorder) -> None:
    app.state.ai_runtime.allow_private_network = False
    admin, org = workspace()
    for url in ("http://127.0.0.1:11434/v1", "http://localhost:11434/v1", "http://169.254.169.254"):
        r = put(admin, org, {**CUSTOM, "base_url": url})
        assert r.status_code == 400, url
        assert "private or local" in r.json()["error"]["message"]
    app.state.ai_runtime.allow_private_network = True
    assert put(admin, org, {**CUSTOM, "base_url": "http://localhost:11434/v1"}).status_code == 200
    # Turning AI off never fails because of a saved address the server now refuses.
    app.state.ai_runtime.allow_private_network = False
    off = {"mode": "off", "protocol": "openai_compatible", "base_url": "http://localhost:11434/v1"}
    assert put(admin, org, off).status_code == 200


def test_anthropic_gets_a_default_address(workspace: Any, recorder: Recorder) -> None:
    admin, org = workspace()
    body = {"mode": "custom", "protocol": "anthropic", "model": "claude-x", "api_key": "k"}
    assert put(admin, org, body).json()["base_url"] == "https://api.anthropic.com"


def test_keys_need_a_server_secret(app: Any, workspace: Any, recorder: Recorder) -> None:
    app.state.ai_runtime.secret_box = None
    admin, org = workspace()
    r = put(admin, org, CUSTOM)
    assert r.status_code == 503
    assert "ZORVAK_SECRET_KEY" in r.json()["error"]["message"]
    no_key = {k: v for k, v in CUSTOM.items() if k != "api_key"}
    assert put(admin, org, no_key).status_code == 200  # e.g. a local model without a key


def test_connection_test_uses_the_draft_without_saving(workspace: Any, recorder: Recorder) -> None:
    admin, org = workspace()
    r = admin.post(f"{settings_url(org)}/test", {**CUSTOM, "api_key": "sk-draft"})
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True
    assert r.json()["model"] == "gpt-test"
    assert recorder.configs[-1].api_key == "sk-draft"
    assert admin.get(settings_url(org)).json()["mode"] == "server"  # nothing saved
    off = admin.post(f"{settings_url(org)}/test", {"mode": "off"}).json()
    assert off == {"ok": False, "reason": "disabled", "duration_ms": None, "model": None}


def test_a_key_from_another_server_secret_falls_back(
    app: Any, workspace: Any, recorder: Recorder
) -> None:
    from backend.modules.ai_intelligence.public import load_secret_box

    admin, org = workspace()
    put(admin, org, CUSTOM)
    app.state.ai_runtime.secret_box = load_secret_box(
        "rotated-secret",
        production=False,
        data_dir=None,  # type: ignore[arg-type]
    )
    body = analyze(admin, org).json()
    assert body["fallback_reason"] == "unavailable"


# --- Proposal records and human review (M1-05b) ---------------------------------------


def make_task(user: Any, org: str) -> str:
    r = user.post(f"/organizations/{org}/tasks", {"title": "Quarterly report", "description": ""})
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


def review(user: Any, org: str, proposal: str, body: dict[str, Any]) -> Any:
    return user.post(f"/organizations/{org}/ai/proposals/{proposal}/review", body)


@pytest.fixture
def ai_on(app: Any) -> None:
    app.state.ai_runtime.server_model = FakeModel(skill_keys=[])


def test_every_analysis_is_recorded_even_a_fallback(workspace: Any, migrated_engine: Any) -> None:
    from sqlalchemy import text

    admin, org = workspace()
    body = analyze(admin, org).json()
    assert body["id"]
    with migrated_engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT mode, fallback_reason, review_state, length(input_digest) "
                "FROM ai_task_proposals WHERE id = :id"
            ),
            {"id": body["id"]},
        ).one()
    assert tuple(row) == ("deterministic_fallback", "unconfigured", "proposed", 64)
    assert review(admin, org, body["id"], {"decision": "rejected"}).status_code == 409


def test_accepting_a_suggestion_records_provenance_on_the_task(workspace: Any, ai_on: None) -> None:
    admin, org = workspace()
    proposal = analyze(admin, org).json()
    assert proposal["mode"] == "ai_assisted"
    task = make_task(admin, org)
    r = review(
        admin, org, proposal["id"], {"decision": "accepted", "task_id": task, "effort_hours": "8"}
    )
    assert r.status_code == 200, r.text
    record = r.json()
    assert record["review_state"] == "accepted"
    assert record["accepted_effort_hours"] == "8.00"
    assert record["reviewed_by"] and record["reviewed_at"]
    assert record["model"] == "fake-model"
    assert record["schema_version"] == "task-analysis/1"
    again = review(admin, org, proposal["id"], {"decision": "rejected"})
    assert again.status_code == 409
    assert again.json()["error"]["message"] == "This suggestion was already reviewed"
    listed = admin.get(f"/organizations/{org}/ai/proposals", params={"task_id": task}).json()
    assert [p["id"] for p in listed] == [proposal["id"]]
    assert listed[0]["proposal"]["effort_low_hours"] == "6.00"


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"decision": "accepted", "effort_hours": "8"}, "Save the task"),
        ({"decision": "accepted", "effort_hours": "12", "with_task": True}, "outside"),
        ({"decision": "edited", "with_task": True}, "Enter the hours"),
        ({"decision": "rejected", "with_task": True}, "cannot be linked"),
    ],
)
def test_review_rules(workspace: Any, ai_on: None, body: dict[str, Any], message: str) -> None:
    admin, org = workspace()
    proposal = analyze(admin, org).json()["id"]
    if body.pop("with_task", False):
        body["task_id"] = make_task(admin, org)
    r = review(admin, org, proposal, body)
    assert r.status_code == 409
    assert message in r.json()["error"]["message"]


def test_edited_and_rejected_decisions(workspace: Any, ai_on: None) -> None:
    admin, org = workspace()
    task = make_task(admin, org)
    edited = review(
        admin,
        org,
        analyze(admin, org).json()["id"],
        {"decision": "edited", "task_id": task, "effort_hours": "12"},
    )
    assert edited.json()["review_state"] == "edited"
    rejected = review(admin, org, analyze(admin, org).json()["id"], {"decision": "rejected"})
    assert rejected.json()["review_state"] == "rejected"
    assert rejected.json()["task_id"] is None


def test_review_is_scoped_to_managers_and_the_workspace(
    workspace: Any, join: Any, ai_on: None
) -> None:
    admin, org = workspace()
    proposal = analyze(admin, org).json()["id"]
    employee = join(admin, org, "employee")
    assert review(employee, org, proposal, {"decision": "rejected"}).status_code == 403
    task = make_task(admin, org)
    assert (
        employee.get(f"/organizations/{org}/ai/proposals", params={"task_id": task}).status_code
        == 403
    )
    other_admin, other_org = workspace("Other")
    assert review(other_admin, other_org, proposal, {"decision": "rejected"}).status_code == 404
    other_task = make_task(other_admin, other_org)
    cross = review(admin, org, proposal, {"decision": "accepted", "task_id": other_task})
    assert cross.status_code == 404
