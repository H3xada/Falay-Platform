"""HTTP test harness: the real app against a migrated PostgreSQL database."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from backend.modules.identity.infrastructure.argon2_hasher import Argon2PasswordHasher
from backend.modules.identity.public import AuthConfig
from zorvak_api.main import create_app
from zorvak_api.settings import Settings

PASSWORD = "correct horse battery staple"
TABLES = (
    "holidays, time_off, schedule_change_requests, weekly_schedules, employee_skills, "
    "skills, employee_profiles, team_members, teams, invitations, auth_sessions, "
    "memberships, users, organizations"
)


@pytest.fixture
def app_factory(migrated_engine: Engine) -> Iterator[Any]:
    url = migrated_engine.url.render_as_string(hide_password=False)

    def make(**auth_overrides: Any) -> Any:
        app = create_app(Settings(env="test", database_url=url))
        app.state.auth_config = AuthConfig(
            secure_cookies=False,
            # Cheap parameters keep the suite fast; production uses the defaults.
            hasher=Argon2PasswordHasher(time_cost=1, memory_cost=8192),
            **auth_overrides,
        )
        return app

    yield make
    with migrated_engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} CASCADE"))


@dataclass
class User:
    """A browser-like client: cookie session + CSRF header on unsafe requests."""

    client: TestClient
    email: str
    csrf: str = ""
    user_id: str = ""
    workspaces: list[dict[str, Any]] = field(default_factory=list)

    def _headers(self, extra: dict[str, str] | None) -> dict[str, str]:
        headers = {"X-CSRF-Token": self.csrf} if self.csrf else {}
        return {**headers, **(extra or {})}

    def get(self, path: str, **kw: Any) -> httpx.Response:
        return self.client.get(f"/api/v1{path}", **kw)

    def post(
        self, path: str, json: Any = None, headers: dict[str, str] | None = None
    ) -> httpx.Response:
        return self.client.post(f"/api/v1{path}", json=json, headers=self._headers(headers))

    def patch(self, path: str, json: Any = None) -> httpx.Response:
        return self.client.patch(f"/api/v1{path}", json=json, headers=self._headers(None))

    def refresh(self) -> dict[str, Any]:
        me = self.get("/me")
        assert me.status_code == 200, me.text
        body = me.json()
        self.csrf, self.user_id, self.workspaces = (
            body["csrf_token"],
            body["user_id"],
            body["workspaces"],
        )
        return body


@pytest.fixture
def app(app_factory: Any) -> Any:
    return app_factory()


@pytest.fixture
def signup(app: Any) -> Any:
    def _signup(label: str = "user") -> User:
        email = f"{label}.{uuid.uuid4().hex[:8]}@example.test"
        user = User(TestClient(app), email)
        r = user.client.post("/api/v1/auth/register", json={"email": email, "password": PASSWORD})
        assert r.status_code == 201, r.text
        user.refresh()
        return user

    return _signup


@pytest.fixture
def workspace(signup: Any) -> Any:
    """Creates a workspace owned by a fresh admin; returns (admin, org_id)."""

    def _workspace(name: str = "Demo Workspace") -> tuple[User, str]:
        admin = signup("admin")
        r = admin.post("/organizations", {"name": name, "timezone": "Asia/Dubai"})
        assert r.status_code == 201, r.text
        return admin, r.json()["organization_id"]

    return _workspace


@pytest.fixture
def join(app: Any, signup: Any) -> Any:
    """Invite a brand-new person with ``role`` and have them accept + sign in."""

    def _join(admin: User, org_id: str, role: str) -> User:
        email = f"{role}.{uuid.uuid4().hex[:8]}@example.test"
        inv = admin.post(f"/organizations/{org_id}/invites", {"email": email, "role": role})
        assert inv.status_code == 201, inv.text
        person = User(TestClient(app), email)
        acc = person.client.post(
            "/api/v1/invitations/accept",
            json={"token": inv.json()["invite_token"], "password": PASSWORD},
        )
        assert acc.status_code == 200, acc.text
        login = person.client.post(
            "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
        )
        assert login.status_code == 200, login.text
        person.refresh()
        return person

    return _join
