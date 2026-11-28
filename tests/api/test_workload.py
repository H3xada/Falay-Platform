from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import Engine, insert, text, update

from backend.modules.availability.infrastructure.tables import weekly_schedules
from backend.modules.tasks.infrastructure.tables import task_assignments

WEEK = "2026-11-30"


def mid(user: Any) -> str:
    return str(user.refresh()["workspaces"][0]["membership_id"])


def schedule(admin: Any, org: str, person: str, hours: int = 7) -> None:
    r = admin.client.put(
        f"/api/v1/organizations/{org}/people/{person}/schedule",
        json={"days": [{"weekday": d, "task_hours": hours if d < 5 else 0} for d in range(7)]},
        headers={"X-CSRF-Token": admin.csrf},
    )
    assert r.status_code == 200, r.text


def task(
    admin: Any,
    org: str,
    engine: Engine,
    member: str | None,
    *,
    estimate: int | None = 84,
    hours: int = 42,
    active: bool = True,
    status: str = "to_do",
    team: str | None = None,
) -> str:
    body = {
        "title": "Fictional work",
        "status": status,
        "team_id": team,
        "effort_estimate_hours": estimate,
        "allocations": [
            {"week_start_date": WEEK, "planned_hours": hours},
            {"week_start_date": "2026-12-07", "planned_hours": hours},
        ]
        if estimate is not None
        else [],
    }
    r = admin.post(f"/organizations/{org}/tasks", body)
    assert r.status_code == 201, r.text
    tid = str(r.json()["id"])
    if member:
        with engine.begin() as conn:
            conn.execute(
                insert(task_assignments).values(
                    organization_id=UUID(org),
                    task_id=UUID(tid),
                    membership_id=UUID(member),
                    approved_by=UUID(mid(admin)),
                    approved_at=datetime.now(UTC),
                    active=active,
                )
            )
    return tid


def test_weekly_load_and_cross_team_work(
    workspace: Any, join: Any, migrated_engine: Engine
) -> None:
    admin, org = workspace()
    person = join(admin, org, "employee")
    member = mid(person)
    schedule(admin, org, member)
    team = admin.post(f"/organizations/{org}/teams", {"name": "Selected"}).json()["id"]
    r = admin.client.put(
        f"/api/v1/organizations/{org}/teams/{team}/members/{member}",
        headers={"X-CSRF-Token": admin.csrf},
    )
    assert r.status_code == 200
    task(admin, org, migrated_engine, member)  # no team: still contributes
    task(admin, org, migrated_engine, member, status="done")
    task(admin, org, migrated_engine, member, active=False)
    base = f"/organizations/{org}/workload?week={WEEK}&team_id={team}"
    r = admin.get(base)
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["people"]) == 1
    load = body["people"][0]["workload"]
    assert Decimal(load["planned_hours"]) == 42
    assert Decimal(load["available_hours"]) == 35
    assert Decimal(load["utilization_percent"]) == 120
    assert Decimal(load["recorded_overload_hours"]) == 7
    assert load["task_count"] == 1 and load["data_complete"]
    following = person.get(f"/organizations/{org}/workload?week=2026-12-09").json()
    assert following["week_start"] == "2026-12-07"
    assert Decimal(following["people"][0]["workload"]["planned_hours"]) == 42
    assert following["unassigned"] is None and following["teams"] == []


def test_missing_zero_partial_plans_and_unassigned(
    workspace: Any, join: Any, migrated_engine: Engine
) -> None:
    admin, org = workspace()
    person = join(admin, org, "employee")
    member = mid(person)
    base = f"/organizations/{org}/workload?week={WEEK}&membership_id={member}"
    load = admin.get(base).json()["people"][0]["workload"]
    assert load["available_hours"] is None and not load["data_complete"]
    schedule(admin, org, member, 0)
    load = admin.get(base).json()["people"][0]["workload"]
    assert Decimal(load["available_hours"]) == 0 and load["data_complete"]
    assert load["utilization_percent"] is None
    task(admin, org, migrated_engine, member, estimate=None)
    task(admin, org, migrated_engine, member, estimate=20, hours=4)
    task(admin, org, migrated_engine, None, estimate=None)
    body = admin.get(base).json()
    load = body["people"][0]["workload"]
    assert not load["data_complete"] and load["spare_capacity_hours"] is None
    assert {"estimate_needed", "unallocated_effort"} <= set(load["warnings"])
    assert Decimal(load["unallocated_estimate_hours"]) == 12
    assert body["unassigned"]["estimate_needed_count"] == 1
    assert person.get(base).json()["unassigned"] is None


def test_permission_filters_and_foreign_ids(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    person = join(admin, org, "employee")
    other = join(admin, org, "employee")
    foreign, foreign_org = workspace()
    foreign_team = foreign.post(f"/organizations/{foreign_org}/teams", {"name": "Private"}).json()[
        "id"
    ]
    base = f"/organizations/{org}/workload"
    assert len(person.get(base).json()["people"]) == 1
    for actor, path in [
        (person, f"{base}?membership_id={mid(other)}"),
        (admin, f"{base}?membership_id={mid(foreign)}"),
        (admin, f"{base}?team_id={foreign_team}"),
        (person, f"/organizations/{foreign_org}/workload"),
    ]:
        assert actor.get(path).status_code == 404
    assert admin.get(f"{base}?week=9999-12-31").status_code == 400
    assert admin.get(f"{base}?week=invalid").status_code == 400
    assert admin.post(base, {}).status_code == 405  # no mutation endpoint


def test_approved_leave_only_and_readonly_snapshot(
    workspace: Any, join: Any, migrated_engine: Engine, monkeypatch: Any
) -> None:
    from backend.modules.workload.infrastructure import overview

    admin, org = workspace()
    person = join(admin, org, "employee")
    member = mid(person)
    schedule(admin, org, member)
    path = f"/organizations/{org}/time-off"
    pending = person.post(
        path,
        {
            "membership_id": member,
            "start_date": "2026-12-01",
            "end_date": "2026-12-01",
            "kind": "leave",
        },
    )
    assert pending.status_code == 201, pending.text
    approved = admin.post(
        path, {"membership_id": member, "start_date": WEEK, "end_date": WEEK, "kind": "leave"}
    )
    assert approved.status_code == 201, approved.text
    original = overview.read_available_hours

    def concurrent_change(db: Any, scope: Any, ids: Any, start: Any) -> Any:
        assert db.scalar(text("SHOW transaction_isolation")) == "repeatable read"
        assert db.scalar(text("SHOW transaction_read_only")) == "on"
        with migrated_engine.begin() as conn:
            conn.execute(
                update(weekly_schedules)
                .where(
                    weekly_schedules.c.membership_id == UUID(member), weekly_schedules.c.weekday < 5
                )
                .values(task_hours=1)
            )
        return original(db, scope, ids, start)

    monkeypatch.setattr(overview, "read_available_hours", concurrent_change)
    r = person.get(f"/organizations/{org}/workload?week={WEEK}")
    assert r.status_code == 200, r.text
    assert Decimal(r.json()["people"][0]["workload"]["available_hours"]) == 28
    monkeypatch.setattr(overview, "read_available_hours", original)
    assert (
        Decimal(
            person.get(f"/organizations/{org}/workload?week={WEEK}").json()["people"][0][
                "workload"
            ]["available_hours"]
        )
        == 4
    )


def test_hours_left_drive_unplanned_work(
    workspace: Any, join: Any, migrated_engine: Engine
) -> None:
    admin, org = workspace()
    person = join(admin, org, "employee")
    member = mid(person)
    schedule(admin, org, member)
    # 84h estimate, 42h planned this week and 42h next week.
    tid = task(admin, org, migrated_engine, member)
    path = f"/organizations/{org}/tasks/{tid}"
    base = f"/organizations/{org}/workload?week={WEEK}"
    load = person.get(base).json()["people"][0]["workload"]
    assert Decimal(load["unallocated_estimate_hours"]) == 0 and load["data_complete"]
    # More work than planned: 100h left vs 84h planned from this week on.
    assert person.patch(path, {"version": 1, "remaining_hours": 100}).status_code == 200
    load = person.get(base).json()["people"][0]["workload"]
    assert Decimal(load["planned_hours"]) == 42
    assert Decimal(load["unallocated_estimate_hours"]) == 16
    assert "unallocated_effort" in load["warnings"]
    # Next week, only next week's 42h plan counts against hours left.
    later = person.get(f"/organizations/{org}/workload?week=2026-12-07").json()
    assert Decimal(later["people"][0]["workload"]["unallocated_estimate_hours"]) == 58
    # Unassigned work follows the same rule.
    spare = task(admin, org, migrated_engine, None, estimate=None)
    assert (
        admin.patch(
            f"/organizations/{org}/tasks/{spare}", {"version": 1, "remaining_hours": 5}
        ).status_code
        == 200
    )
    summary = admin.get(base).json()["unassigned"]
    assert summary["estimate_needed_count"] == 0
    assert Decimal(summary["unallocated_estimate_hours"]) == 5


def test_usual_working_hours_are_context_not_capacity(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    person = join(admin, org, "employee")
    member = mid(person)
    base = f"/organizations/{org}/workload?week={WEEK}&membership_id={member}"
    schedule(admin, org, member)  # task hours without working times
    assert admin.get(base).json()["people"][0]["usual_working_hours"] is None
    days = [
        {"weekday": d, "task_hours": 6 if d < 5 else 0}
        | ({"start": "08:00", "end": "16:00"} if d < 5 else {})
        for d in range(7)
    ]
    r = admin.client.put(
        f"/api/v1/organizations/{org}/people/{member}/schedule",
        json={"days": days},
        headers={"X-CSRF-Token": admin.csrf},
    )
    assert r.status_code == 200, r.text
    row = admin.get(base).json()["people"][0]
    assert Decimal(row["usual_working_hours"]) == 40
    # Capacity stays the task hours: other duties are not deducted twice.
    assert Decimal(row["workload"]["available_hours"]) == 30
    days[0] = {"weekday": 0, "task_hours": 6}  # a working day without times -> unknown
    admin.client.put(
        f"/api/v1/organizations/{org}/people/{member}/schedule",
        json={"days": days},
        headers={"X-CSRF-Token": admin.csrf},
    )
    assert admin.get(base).json()["people"][0]["usual_working_hours"] is None
