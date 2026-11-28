"""M1-01: registration, login, sessions, CSRF, logout, brute-force limits."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.api.conftest import PASSWORD, User


def _creds(email: str, password: str = PASSWORD, **extra: Any) -> dict[str, Any]:
    return {"email": email, "password": password, **extra}


def test_register_sets_httponly_cookie_and_me_works(app: Any) -> None:
    client = TestClient(app)
    r = client.post("/api/v1/auth/register", json=_creds("  New.Person@Example.TEST "))
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "new.person@example.test"
    assert body["session_token"] is None  # web clients never see the raw token
    cookie = r.headers["set-cookie"].lower()
    assert "falay_session=" in cookie and "httponly" in cookie and "samesite=lax" in cookie

    me = client.get("/api/v1/me")
    assert me.status_code == 200
    assert me.json()["email"] == "new.person@example.test"
    assert me.json()["workspaces"] == []
    assert me.json()["csrf_token"] == body["csrf_token"]


def test_register_validation_and_duplicates(app: Any) -> None:
    client = TestClient(app)
    weak = client.post("/api/v1/auth/register", json=_creds("weak@example.test", "short"))
    assert weak.status_code == 400
    assert weak.json()["error"]["details"]["fields"][0]["loc"] == ["password"]

    bad_email = client.post("/api/v1/auth/register", json=_creds("not-an-email"))
    assert bad_email.status_code == 400

    assert client.post("/api/v1/auth/register", json=_creds("dup@example.test")).status_code == 201
    dup = TestClient(app).post("/api/v1/auth/register", json=_creds("DUP@example.test"))
    assert dup.status_code == 409


def test_registration_can_be_disabled(app_factory: Any) -> None:
    client = TestClient(app_factory(allow_registration=False))
    r = client.post("/api/v1/auth/register", json=_creds("x@example.test"))
    assert r.status_code == 403


def test_login_failures_are_generic(app: Any, signup: Any) -> None:
    user: User = signup("p")
    client = TestClient(app)
    wrong = client.post("/api/v1/auth/login", json=_creds(user.email, "wrong password!!"))
    unknown = client.post("/api/v1/auth/login", json=_creds("nobody@example.test"))
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"]["message"] == unknown.json()["error"]["message"]
    ok = client.post("/api/v1/auth/login", json=_creds(user.email.upper()))
    assert ok.status_code == 200


def test_login_is_rate_limited_per_email(app: Any, signup: Any) -> None:
    user: User = signup("p")
    client = TestClient(app)
    for _ in range(10):
        assert (
            client.post("/api/v1/auth/login", json=_creds(user.email, "nope nope nope")).status_code
            == 401
        )
    blocked = client.post("/api/v1/auth/login", json=_creds(user.email))  # even correct password
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


def test_unauthenticated_requests_are_rejected(app: Any) -> None:
    client = TestClient(app)
    r = client.get("/api/v1/me")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "UNAUTHENTICATED"
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer forged"}).status_code == 401
    assert client.post("/api/v1/organizations", json={"name": "X"}).status_code == 401


def test_cookie_requests_need_csrf_token_for_writes(app: Any, signup: Any) -> None:
    user: User = signup("p")
    no_csrf = user.client.post("/api/v1/organizations", json={"name": "Ops"})
    assert no_csrf.status_code == 403
    assert no_csrf.json()["error"]["code"] == "CSRF_FAILED"
    wrong = user.client.post(
        "/api/v1/organizations", json={"name": "Ops"}, headers={"X-CSRF-Token": "x" * 43}
    )
    assert wrong.status_code == 403
    assert user.post("/organizations", {"name": "Ops"}).status_code == 201


def test_native_clients_use_bearer_tokens_without_csrf(app: Any, signup: Any) -> None:
    user: User = signup("p")
    native = TestClient(app)
    r = native.post("/api/v1/auth/login", json=_creds(user.email, client="native"))
    assert r.status_code == 200
    assert "set-cookie" not in r.headers
    token = r.json()["session_token"]
    auth = {"Authorization": f"Bearer {token}"}
    assert native.get("/api/v1/me", headers=auth).json()["email"] == user.email
    created = native.post("/api/v1/organizations", json={"name": "Mobile"}, headers=auth)
    assert created.status_code == 201


def test_logout_revokes_the_session(app: Any, signup: Any) -> None:
    user: User = signup("p")
    assert user.post("/auth/logout").status_code == 204
    assert user.get("/me").status_code == 401


def test_expired_session_is_rejected(app: Any, signup: Any, migrated_engine: Engine) -> None:
    user: User = signup("p")
    with migrated_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE auth_sessions SET expires_at = now() - interval '1 minute' "
                "WHERE user_id = :u"
            ),
            {"u": uuid.UUID(user.user_id)},
        )
    assert user.get("/me").status_code == 401


def test_passwords_and_tokens_are_never_stored_in_plain_text(
    signup: Any, migrated_engine: Engine
) -> None:
    user: User = signup("p")
    with migrated_engine.connect() as conn:
        pw_hash = conn.execute(
            text("SELECT password_hash FROM users WHERE id = :u"), {"u": uuid.UUID(user.user_id)}
        ).scalar_one()
        token_hashes = (
            conn.execute(
                text("SELECT token_hash FROM auth_sessions WHERE user_id = :u"),
                {"u": uuid.UUID(user.user_id)},
            )
            .scalars()
            .all()
        )
    assert pw_hash.startswith("$argon2id$") and PASSWORD not in pw_hash
    cookie_token = user.client.cookies.get("falay_session")
    assert cookie_token and cookie_token not in token_hashes
    assert all(len(h) == 64 for h in token_hashes)
