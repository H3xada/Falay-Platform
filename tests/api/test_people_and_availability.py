"""M1-02: profiles, verified skills, teams, schedules, time off and holidays over HTTP."""

from __future__ import annotations

from typing import Any

from tests.api.conftest import User

WEEK = "2026-11-30"  # Monday
FIVE_DAYS_7H = {"days": [{"weekday": d, "task_hours": 7} for d in range(5)]}


def _mid(user: User) -> str:
    return str(user.workspaces[0]["membership_id"])


def _team(admin: User, org: str, join: Any) -> tuple[User, User, User]:
    manager: User = join(admin, org, "manager")
    sara: User = join(admin, org, "employee")
    omar: User = join(admin, org, "employee")
    return manager, sara, omar


# ---------- profiles & visibility ----------
def test_people_visibility_by_role(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager, sara, omar = _team(admin, org, join)

    everyone = manager.get(f"/organizations/{org}/people").json()
    assert {p["email"] for p in everyone} == {admin.email, manager.email, sara.email, omar.email}

    mine = sara.get(f"/organizations/{org}/people").json()
    assert [p["email"] for p in mine] == [sara.email]
    # A colleague's profile, schedule and availability look like they don't exist.
    for path in ("", "/schedule", f"/availability?week={WEEK}"):
        r = sara.get(f"/organizations/{org}/people/{_mid(omar)}{path}")
        assert r.status_code == 404, path


def test_profile_editing_rules(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager, sara, _ = _team(admin, org, join)
    me = f"/organizations/{org}/people/{_mid(sara)}"

    r = sara.patch(me, {"display_name": "  Sara   Q. "})
    assert r.status_code == 200 and r.json()["display_name"] == "Sara Q."
    assert sara.patch(me, {"job_title": "Director"}).status_code == 403
    assert (
        manager.patch(me, {"job_title": "Financial Analyst"}).json()["job_title"]
        == "Financial Analyst"
    )
    assert sara.get(me).json()["display_name"] == "Sara Q."  # untouched by the manager edit
    assert sara.patch(me, {"display_name": "x" * 121}).status_code == 400


# ---------- skills ----------
def test_skill_directory_and_verification(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager, sara, omar = _team(admin, org, join)

    assert sara.post(f"/organizations/{org}/skills", {"name": "Excel"}).status_code == 403
    created = manager.post(
        f"/organizations/{org}/skills", {"name": "Financial reporting", "category": "Finance"}
    )
    assert created.status_code == 201
    skill = created.json()["id"]
    assert (
        manager.post(f"/organizations/{org}/skills", {"name": "FINANCIAL REPORTING"}).status_code
        == 409
    )
    assert [s["name"] for s in sara.get(f"/organizations/{org}/skills").json()] == [
        "Financial reporting"
    ]

    own = f"/organizations/{org}/people/{_mid(sara)}/skills/{skill}"
    # Self-claim is stored as unverified; self-verification is refused.
    assert (
        sara.client.put(
            f"/api/v1{own}", json={"verified": True}, headers={"X-CSRF-Token": sara.csrf}
        ).status_code
        == 403
    )
    claimed = sara.client.put(f"/api/v1{own}", json={}, headers={"X-CSRF-Token": sara.csrf})
    assert claimed.json()["skills"][0]["status"] == "unverified"
    # Employees cannot touch a colleague's skills (404, the colleague is invisible).
    other = f"/api/v1/organizations/{org}/people/{_mid(omar)}/skills/{skill}"
    assert sara.client.put(other, json={}, headers={"X-CSRF-Token": sara.csrf}).status_code == 404

    verified = manager.client.put(
        f"/api/v1{own}", json={"verified": True}, headers={"X-CSRF-Token": manager.csrf}
    )
    assert verified.json()["skills"][0]["status"] == "verified"
    # Re-claiming never downgrades; employees can't remove a verified skill.
    again = sara.client.put(f"/api/v1{own}", json={}, headers={"X-CSRF-Token": sara.csrf})
    assert again.json()["skills"][0]["status"] == "verified"
    assert (
        sara.client.delete(f"/api/v1{own}", headers={"X-CSRF-Token": sara.csrf}).status_code == 403
    )
    assert (
        manager.client.delete(f"/api/v1{own}", headers={"X-CSRF-Token": manager.csrf}).status_code
        == 204
    )
    assert sara.get(f"/organizations/{org}/people/{_mid(sara)}").json()["skills"] == []


def test_skills_cannot_cross_workspaces(workspace: Any, join: Any) -> None:
    admin_a, org_a = workspace("A")
    admin_b, org_b = workspace("B")
    skill_b = admin_b.post(f"/organizations/{org_b}/skills", {"name": "Audit"}).json()["id"]
    me_a = admin_a.refresh()["workspaces"][0]["membership_id"]
    r = admin_a.client.put(
        f"/api/v1/organizations/{org_a}/people/{me_a}/skills/{skill_b}",
        json={"verified": True},
        headers={"X-CSRF-Token": admin_a.csrf},
    )
    assert r.status_code == 404


# ---------- teams ----------
def test_teams(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager, sara, omar = _team(admin, org, join)
    base = f"/organizations/{org}/teams"

    assert sara.post(base, {"name": "Finance"}).status_code == 403
    bad_manager = admin.post(base, {"name": "Finance", "manager_membership_id": _mid(sara)})
    assert bad_manager.status_code == 400  # an employee can't manage a team
    team = admin.post(base, {"name": "Finance", "manager_membership_id": _mid(manager)}).json()
    assert admin.post(base, {"name": "finance"}).status_code == 409

    for person in (sara, omar):
        r = manager.client.put(
            f"/api/v1{base}/{team['id']}/members/{_mid(person)}",
            headers={"X-CSRF-Token": manager.csrf},
        )
        assert r.status_code == 200
    assert set(manager.get(base).json()[0]["member_ids"]) == {_mid(sara), _mid(omar)}
    # Employees see team names but only their own membership in member lists.
    assert sara.get(base).json()[0]["member_ids"] == [_mid(sara)]
    assert sara.get(f"/organizations/{org}/people").json()[0]["team_ids"] == [team["id"]]

    renamed = admin.patch(f"{base}/{team['id']}", {"name": "Finance Ops"})
    assert renamed.json()["name"] == "Finance Ops"
    assert renamed.json()["manager_membership_id"] == _mid(manager)  # unchanged when omitted
    removed = admin.client.delete(
        f"/api/v1{base}/{team['id']}/members/{_mid(omar)}", headers={"X-CSRF-Token": admin.csrf}
    )
    assert removed.json()["member_ids"] == [_mid(sara)]


# ---------- schedules ----------
def test_manager_sets_schedule_directly_and_validation(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager, sara, _ = _team(admin, org, join)
    path = f"/api/v1/organizations/{org}/people/{_mid(sara)}/schedule"
    h = {"X-CSRF-Token": manager.csrf}

    r = manager.client.put(path, json=FIVE_DAYS_7H, headers=h)
    assert r.status_code == 200 and r.json()["applied"] is True
    assert [d["task_hours"] for d in r.json()["days"]] == [7, 7, 7, 7, 7, 0, 0]

    too_many = {"days": [{"weekday": 0, "task_hours": 9, "start": "09:00", "end": "17:00"}]}
    bad = manager.client.put(path, json=too_many, headers=h)
    assert bad.status_code == 400
    assert bad.json()["error"]["details"]["fields"][0]["loc"] == ["task_hours"]
    assert (
        manager.client.put(
            path, json={"days": [{"weekday": 7, "task_hours": 1}]}, headers=h
        ).status_code
        == 400
    )


def test_employee_schedule_change_needs_approval(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager, sara, omar = _team(admin, org, join)
    own = f"/api/v1/organizations/{org}/people/{_mid(sara)}/schedule"
    manager.client.put(own, json=FIVE_DAYS_7H, headers={"X-CSRF-Token": manager.csrf})

    proposal = {"days": [{"weekday": d, "task_hours": 4} for d in range(5)]}
    r = sara.client.put(own, json=proposal, headers={"X-CSRF-Token": sara.csrf})
    assert r.status_code == 202 and r.json()["applied"] is False
    assert r.json()["days"][0]["task_hours"] == 7  # unchanged until approved
    request_id = r.json()["pending_request"]["id"]

    # Re-submitting replaces the single pending request.
    proposal["days"][0]["task_hours"] = 5
    again = sara.client.put(own, json=proposal, headers={"X-CSRF-Token": sara.csrf}).json()
    assert again["pending_request"]["id"] == request_id
    assert again["pending_request"]["proposed"][0]["task_hours"] == 5

    assert [q["id"] for q in omar.get(f"/organizations/{org}/schedule-requests").json()] == []
    assert (
        sara.post(
            f"/organizations/{org}/schedule-requests/{request_id}/decision", {"approve": True}
        ).status_code
        == 403
    )

    approved = manager.post(
        f"/organizations/{org}/schedule-requests/{request_id}/decision", {"approve": True}
    )
    assert approved.json()["status"] == "approved"
    schedule = sara.get(f"/organizations/{org}/people/{_mid(sara)}/schedule").json()
    assert [d["task_hours"] for d in schedule["days"]][:5] == [5, 4, 4, 4, 4]
    assert schedule["pending_request"] is None
    twice = manager.post(
        f"/organizations/{org}/schedule-requests/{request_id}/decision", {"approve": False}
    )
    assert twice.status_code == 409


# ---------- time off, holidays and weekly availability ----------
def test_leave_and_holidays_reduce_weekly_availability(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager, sara, _ = _team(admin, org, join)
    sara_id = _mid(sara)
    manager.client.put(
        f"/api/v1/organizations/{org}/people/{sara_id}/schedule",
        json=FIVE_DAYS_7H,
        headers={"X-CSRF-Token": manager.csrf},
    )
    avail = f"/organizations/{org}/people/{sara_id}/availability?week=2026-12-02"
    week = sara.get(avail).json()
    assert (week["week_start"], week["available_hours"]) == (WEEK, 35)

    # Employee request is pending and does not change availability yet.
    req = sara.post(
        f"/organizations/{org}/time-off",
        {"membership_id": sara_id, "start_date": "2026-11-30", "end_date": "2026-12-01"},
    )
    assert req.status_code == 201 and req.json()["status"] == "pending"
    assert sara.get(avail).json()["available_hours"] == 35

    assert (
        manager.post(
            f"/organizations/{org}/time-off/{req.json()['id']}/decision", {"approve": True}
        ).json()["status"]
        == "approved"
    )
    # Manager-recorded partial leave is approved immediately; 9h off a 7h day caps at 7.
    for hours in (5, 4):
        partial = manager.post(
            f"/organizations/{org}/time-off",
            {
                "membership_id": sara_id,
                "start_date": "2026-12-02",
                "end_date": "2026-12-02",
                "hours_per_day": hours,
            },
        )
        assert partial.json()["status"] == "approved"
    assert (
        manager.post(
            f"/organizations/{org}/holidays", {"day": "2026-12-03", "name": "National Day"}
        ).status_code
        == 201
    )
    assert (
        sara.post(f"/organizations/{org}/holidays", {"day": "2026-12-04", "name": "X"}).status_code
        == 403
    )

    week = sara.get(avail).json()
    assert [d["available_hours"] for d in week["days"]] == [0, 0, 0, 0, 7, 0, 0]
    assert all(d["available_hours"] >= 0 for d in week["days"])
    assert (week["scheduled_hours"], week["unavailable_hours"], week["available_hours"]) == (
        35,
        28,
        7,
    )
    assert week["days"][3]["notes"] == ["Holiday: National Day"]


def test_time_off_privacy_and_cancellation(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager, sara, omar = _team(admin, org, join)
    base = f"/organizations/{org}/time-off"
    mine = sara.post(
        base, {"membership_id": _mid(sara), "start_date": "2026-12-07", "end_date": "2026-12-07"}
    ).json()
    omars = manager.post(
        base, {"membership_id": _mid(omar), "start_date": "2026-12-08", "end_date": "2026-12-08"}
    ).json()

    # Employees never see colleagues' time off, even when asking for it explicitly.
    assert [t["id"] for t in sara.get(f"{base}?membership_id={_mid(omar)}").json()] == [mine["id"]]
    assert (
        sara.post(
            base,
            {"membership_id": _mid(omar), "start_date": "2026-12-07", "end_date": "2026-12-07"},
        ).status_code
        == 404
    )
    assert (
        sara.client.delete(
            f"/api/v1{base}/{omars['id']}", headers={"X-CSRF-Token": sara.csrf}
        ).status_code
        == 404
    )
    assert {t["id"] for t in manager.get(base).json()} == {mine["id"], omars["id"]}

    # Employees cancel their own pending requests, but not approved entries.
    assert (
        sara.client.delete(
            f"/api/v1{base}/{mine['id']}", headers={"X-CSRF-Token": sara.csrf}
        ).status_code
        == 204
    )
    approved = manager.post(
        base, {"membership_id": _mid(sara), "start_date": "2026-12-09", "end_date": "2026-12-09"}
    ).json()
    assert (
        sara.client.delete(
            f"/api/v1{base}/{approved['id']}", headers={"X-CSRF-Token": sara.csrf}
        ).status_code
        == 403
    )
    assert (
        manager.client.delete(
            f"/api/v1{base}/{approved['id']}", headers={"X-CSRF-Token": manager.csrf}
        ).status_code
        == 204
    )

    bad = sara.post(
        base, {"membership_id": _mid(sara), "start_date": "2026-12-09", "end_date": "2026-12-01"}
    )
    assert bad.status_code == 400 and bad.json()["error"]["details"]["fields"][0]["loc"] == [
        "end_date"
    ]


def test_availability_is_isolated_between_workspaces(workspace: Any) -> None:
    admin_a, org_a = workspace("A")
    admin_b, org_b = workspace("B")
    member_a = admin_a.refresh()["workspaces"][0]["membership_id"]
    for path in (
        f"/organizations/{org_b}/people/{member_a}",
        f"/organizations/{org_b}/people/{member_a}/schedule",
        f"/organizations/{org_b}/people/{member_a}/availability?week={WEEK}",
        f"/organizations/{org_a}/people/{member_a}/schedule",
    ):
        assert admin_b.get(path).status_code == 404, path
    r = admin_b.post(
        f"/organizations/{org_b}/time-off",
        {"membership_id": member_a, "start_date": WEEK, "end_date": WEEK},
    )
    assert r.status_code == 404
