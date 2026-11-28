"""M1-01: workspace creation, roles, invitations and cross-workspace isolation over HTTP."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.api.conftest import PASSWORD, User


def test_creator_becomes_admin_and_sees_workspace(workspace: Any) -> None:
    admin, org_id = workspace("Finance")
    assert admin.get(f"/organizations/{org_id}").json()["role"] == "admin"
    me = admin.refresh()
    assert [(w["organization_id"], w["role"]) for w in me["workspaces"]] == [(org_id, "admin")]


def test_workspace_validation(signup: Any) -> None:
    user: User = signup("p")
    bad_tz = user.post("/organizations", {"name": "X", "timezone": "Not/AZone"})
    assert bad_tz.status_code == 400
    assert bad_tz.json()["error"]["details"]["fields"][0]["loc"] == ["timezone"]
    assert user.post("/organizations", {"name": "   "}).status_code == 400


# ---------- cross-workspace isolation (guessed / leaked ids) ----------
def test_other_workspace_is_invisible_and_immutable(workspace: Any, join: Any) -> None:
    admin_a, org_a = workspace("A")
    employee_a: User = join(admin_a, org_a, "employee")
    admin_b, org_b = workspace("B")
    member_a_id = employee_a.workspaces[0]["membership_id"]

    for path in (f"/organizations/{org_a}", f"/organizations/{org_a}/members"):
        r = admin_b.get(path)
        assert r.status_code == 404, path
        assert r.json()["error"]["code"] == "NOT_FOUND"
    assert (
        admin_b.post(
            f"/organizations/{org_a}/invites", {"email": "spy@example.test", "role": "admin"}
        ).status_code
        == 404
    )
    assert (
        admin_b.patch(
            f"/organizations/{org_a}/members/{member_a_id}", {"role": "admin"}
        ).status_code
        == 404
    )
    # Leaked membership id used under the attacker's own workspace: still not found.
    assert (
        admin_b.patch(
            f"/organizations/{org_b}/members/{member_a_id}", {"active": False}
        ).status_code
        == 404
    )
    # A random workspace id looks exactly like a forbidden one.
    assert admin_b.get(f"/organizations/{uuid.uuid4()}").status_code == 404

    # Nothing in A changed.
    roles = {
        m["membership_id"]: (m["role"], m["active"])
        for m in admin_a.get(f"/organizations/{org_a}/members").json()
    }
    assert roles[member_a_id] == ("employee", True)


# ---------- role permissions ----------
def test_role_permissions_are_enforced_server_side(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager: User = join(admin, org, "manager")
    employee: User = join(admin, org, "employee")

    assert admin.get(f"/organizations/{org}/members").status_code == 200
    assert manager.get(f"/organizations/{org}/members").status_code == 200
    r = employee.get(f"/organizations/{org}/members")
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "FORBIDDEN"

    for actor in (manager, employee):
        assert (
            actor.post(
                f"/organizations/{org}/invites", {"email": "x@example.test", "role": "admin"}
            ).status_code
            == 403
        )
        target = employee.workspaces[0]["membership_id"]
        assert (
            actor.patch(f"/organizations/{org}/members/{target}", {"role": "admin"}).status_code
            == 403
        )

    # Employees can still read their own workspace.
    assert employee.get(f"/organizations/{org}").json()["role"] == "employee"


def test_admin_changes_roles_and_deactivation_revokes_access(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    person: User = join(admin, org, "employee")
    mid = person.workspaces[0]["membership_id"]

    promoted = admin.patch(f"/organizations/{org}/members/{mid}", {"role": "manager"})
    assert promoted.status_code == 200 and promoted.json()["role"] == "manager"
    assert person.get(f"/organizations/{org}/members").status_code == 200

    assert admin.patch(f"/organizations/{org}/members/{mid}", {"active": False}).status_code == 200
    assert person.get(f"/organizations/{org}").status_code == 404
    assert person.refresh()["workspaces"] == []


def test_last_active_admin_cannot_be_removed(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    own = (
        admin.workspaces[0]["membership_id"]
        if admin.workspaces
        else admin.refresh()["workspaces"][0]["membership_id"]
    )
    for change in ({"role": "employee"}, {"active": False}):
        r = admin.patch(f"/organizations/{org}/members/{own}", change)
        assert r.status_code == 409
        assert r.json()["error"]["details"]["reason"] == "LAST_ADMIN"

    second: User = join(admin, org, "admin")
    assert (
        admin.patch(f"/organizations/{org}/members/{own}", {"role": "employee"}).status_code == 200
    )
    assert second.get(f"/organizations/{org}/members").status_code == 200


# ---------- invitations ----------
def test_invitation_creates_account_once(app: Any, workspace: Any) -> None:
    admin, org = workspace()
    inv = admin.post(
        f"/organizations/{org}/invites", {"email": "New.Hire@Example.test", "role": "manager"}
    )
    assert inv.status_code == 201
    assert inv.json()["email"] == "new.hire@example.test"
    token = inv.json()["invite_token"]

    guest = TestClient(app)
    no_pw = guest.post("/api/v1/invitations/accept", json={"token": token})
    assert no_pw.status_code == 400
    ok = guest.post("/api/v1/invitations/accept", json={"token": token, "password": PASSWORD})
    assert ok.status_code == 200 and ok.json()["role"] == "manager"

    reused = guest.post("/api/v1/invitations/accept", json={"token": token, "password": PASSWORD})
    assert reused.status_code == 404
    assert (
        guest.post(
            "/api/v1/invitations/accept", json={"token": "x" * 43, "password": PASSWORD}
        ).status_code
        == 404
    )

    login = guest.post(
        "/api/v1/auth/login", json={"email": "new.hire@example.test", "password": PASSWORD}
    )
    assert login.status_code == 200


def test_invitation_for_existing_account_requires_that_account(
    app: Any, workspace: Any, signup: Any
) -> None:
    admin, org = workspace()
    existing: User = signup("existing")
    other: User = signup("other")
    token = admin.post(f"/organizations/{org}/invites", {"email": existing.email}).json()[
        "invite_token"
    ]

    # Token alone (anonymous, even with a password) never takes over an existing account.
    anon = TestClient(app).post(
        "/api/v1/invitations/accept", json={"token": token, "password": "attacker password 123"}
    )
    assert anon.status_code == 401
    assert other.post("/invitations/accept", {"token": token}).status_code == 401

    accepted = existing.post("/invitations/accept", {"token": token})
    assert accepted.status_code == 200
    assert existing.refresh()["workspaces"][0]["organization_id"] == org


def test_reinvite_replaces_old_link_and_members_cannot_be_reinvited(
    workspace: Any, join: Any
) -> None:
    admin, org = workspace()
    first = admin.post(f"/organizations/{org}/invites", {"email": "p@example.test"}).json()[
        "invite_token"
    ]
    second = admin.post(f"/organizations/{org}/invites", {"email": "p@example.test"}).json()[
        "invite_token"
    ]
    assert first != second
    member: User = join(admin, org, "employee")
    dup = admin.post(f"/organizations/{org}/invites", {"email": member.email})
    assert dup.status_code == 409
    # Old link is dead, new one works.
    client = admin.client.__class__(admin.client.app)
    assert (
        client.post(
            "/api/v1/invitations/accept", json={"token": first, "password": PASSWORD}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/invitations/accept", json={"token": second, "password": PASSWORD}
        ).status_code
        == 200
    )


def test_expired_invitation_is_rejected(app: Any, workspace: Any, migrated_engine: Engine) -> None:
    admin, org = workspace()
    token = admin.post(f"/organizations/{org}/invites", {"email": "late@example.test"}).json()[
        "invite_token"
    ]
    with migrated_engine.begin() as conn:
        conn.execute(text("UPDATE invitations SET expires_at = now() - interval '1 second'"))
    r = TestClient(app).post(
        "/api/v1/invitations/accept", json={"token": token, "password": PASSWORD}
    )
    assert r.status_code == 404
