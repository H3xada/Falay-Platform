from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import Engine, insert
from sqlalchemy.exc import IntegrityError

from backend.modules.tasks.infrastructure.tables import (
    task_allocations,
    task_assignments,
    task_required_skills,
    tasks,
)


def test_manager_lifecycle_and_filters(workspace: Any, join: Any) -> None:
    admin, org = workspace()
    manager = join(admin, org, "manager")
    base = f"/organizations/{org}/tasks"
    skill = admin.post(f"/organizations/{org}/skills", {"name": "Finance"}).json()["id"]
    team = admin.post(f"/organizations/{org}/teams", {"name": "Finance"}).json()["id"]
    created = manager.post(
        base,
        {
            "title": "  Quarterly report  ",
            "effort_estimate_hours": 8,
            "team_id": team,
            "required_skill_ids": [skill],
            "allocations": [
                {"week_start_date": "2026-11-30", "planned_hours": 3},
                {"week_start_date": "2026-12-07", "planned_hours": 5},
            ],
        },
    )
    assert created.status_code == 201, created.text
    task = created.json()
    assert task["title"] == "Quarterly report" and task["assignee_membership_id"] is None
    path = f"{base}/{task['id']}"
    for version, status in enumerate(["to_do", "in_progress", "blocked", "done"], 1):
        result = manager.patch(path, {"version": version, "status": status})
        assert result.status_code == 200, result.text
        assert result.json()["version"] == version + 1
        assert result.json()["allocations"] == task["allocations"]
    assert manager.patch(path, {"version": 1, "title": "Lost edit"}).status_code == 409
    assert manager.get(path).json()["title"] == "Quarterly report"
    assert len(manager.get(f"{base}?search=quarterly&status=done&team_id={team}").json()) == 1
    assert manager.get(f"{base}?status=blocked").json() == []
    assert len(manager.get(f"{base}?view=unassigned").json()) == 1
    assert manager.get(f"{base}?view=mine").json() == []
    assert manager.patch(path, {"version": 5, "effort_estimate_hours": 4}).status_code == 400
    cleared = manager.patch(
        path,
        {
            "version": 5,
            "effort_estimate_hours": None,
            "allocations": [],
            "required_skill_ids": [],
            "team_id": None,
            "status": "backlog",
        },
    )
    assert cleared.status_code == 200 and cleared.json()["effort_estimate_hours"] is None
    assert len(manager.get(f"{base}?view=estimate_needed").json()) == 1


@pytest.mark.parametrize(
    "payload,field",
    [
        ({"title": " "}, "title"),
        ({"effort_estimate_hours": 0}, "effort_estimate_hours"),
        ({"status": "cancelled"}, "status"),
        ({"priority": "critical"}, "priority"),
        ({"assignee_membership_id": None}, "assignee_membership_id"),
        ({"owner_id": None}, "owner_id"),
        ({"start_at": "2026-12-02T00:00:00Z", "due_at": "2026-12-01T00:00:00Z"}, "due_at"),
        (
            {"allocations": [{"week_start_date": "2026-11-30", "planned_hours": -1}]},
            "planned_hours",
        ),
    ],
)
def test_field_errors(workspace: Any, payload: dict[str, object], field: str) -> None:
    admin, org = workspace()
    result = admin.post(f"/organizations/{org}/tasks", {"title": "Task", **payload})
    assert result.status_code == 400, result.text
    assert result.json()["error"]["details"]["fields"][0]["loc"][-1] == field


def test_employee_permissions_and_no_assignment(
    workspace: Any, join: Any, migrated_engine: Engine
) -> None:
    admin, org = workspace()
    employee = join(admin, org, "employee")
    colleague = join(admin, org, "employee")
    base = f"/organizations/{org}/tasks"
    task = admin.post(base, {"title": "Private plan"}).json()
    path = f"{base}/{task['id']}"
    assert employee.post(base, {"title": "No"}).status_code == 403
    assert employee.get(base).json() == []
    assert employee.get(path).status_code == 404
    assert employee.patch(path, {"version": 1, "status": "done"}).status_code == 404
    for actor in (admin, employee):
        assert (
            actor.patch(
                path,
                {"version": 1, "assignee_membership_id": employee.workspaces[0]["membership_id"]},
            ).status_code
            == 400
        )
    # Fixture represents a future approved assignment. There is deliberately no API for this.
    with migrated_engine.begin() as conn:
        conn.execute(
            insert(task_assignments).values(
                organization_id=UUID(org),
                task_id=UUID(task["id"]),
                membership_id=UUID(employee.workspaces[0]["membership_id"]),
                approved_by=UUID(admin.refresh()["workspaces"][0]["membership_id"]),
                approved_at=datetime.now(UTC),
                active=True,
            )
        )
    assert len(employee.get(base).json()) == 1
    assert colleague.get(base).json() == [] and colleague.get(path).status_code == 404
    for field, value in [
        ("title", "Changed"),
        ("effort_estimate_hours", 2),
        ("allocations", []),
        ("required_skill_ids", []),
        ("team_id", None),
        ("due_at", None),
    ]:
        assert employee.patch(path, {"version": 1, field: value}).status_code == 403
    result = employee.patch(path, {"version": 1, "status": "blocked"})
    assert result.status_code == 200 and result.json()["status"] == "blocked"
    assert employee.patch(path, {"version": 1, "status": "done"}).status_code == 409
    assert admin.get(f"{base}?view=unassigned").json() == []


def test_cross_workspace_is_404(workspace: Any) -> None:
    a, org_a = workspace("A")
    b, org_b = workspace("B")
    base_a, base_b = f"/organizations/{org_a}/tasks", f"/organizations/{org_b}/tasks"
    task_b = b.post(base_b, {"title": "B"}).json()["id"]
    for path in (base_b, f"{base_b}/{task_b}", f"{base_a}/{task_b}"):
        assert a.get(path).status_code == 404
    assert a.patch(f"{base_a}/{task_b}", {"version": 1, "title": "No"}).status_code == 404
    assert a.post(base_b, {"title": "No"}).status_code == 404
    skill_b = b.post(f"/organizations/{org_b}/skills", {"name": "B skill"}).json()["id"]
    team_b = b.post(f"/organizations/{org_b}/teams", {"name": "B team"}).json()["id"]
    for fields in ({"required_skill_ids": [skill_b]}, {"team_id": team_b}):
        assert a.post(base_a, {"title": "No", **fields}).status_code == 404
    assert a.get(f"{base_a}?team_id={team_b}").status_code == 404
    assert a.get(base_a).json() == []


def test_search_sort_and_pagination(workspace: Any) -> None:
    admin, org = workspace()
    base = f"/organizations/{org}/tasks"
    for title, hours in [("Zebra", None), ("Alpha", 8), ("100% report", 2)]:
        assert admin.post(base, {"title": title, "effort_estimate_hours": hours}).status_code == 201
    assert [t["title"] for t in admin.get(f"{base}?sort=effort").json()] == [
        "100% report",
        "Alpha",
        "Zebra",
    ]
    assert [t["title"] for t in admin.get(f"{base}?sort=title&offset=1&limit=1").json()] == [
        "Alpha"
    ]
    assert [t["title"] for t in admin.get(f"{base}?search=%25").json()] == ["100% report"]
    assert admin.get(f"{base}?limit=101").status_code == 400


def test_simultaneous_updates_have_exactly_one_winner(workspace: Any) -> None:
    admin, org = workspace()
    base = f"/organizations/{org}/tasks"
    task = admin.post(base, {"title": "Original"}).json()
    barrier = Barrier(2)

    def edit(title: str) -> Any:
        barrier.wait(timeout=10)
        return admin.patch(f"{base}/{task['id']}", {"version": 1, "title": title})

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(edit, ["First", "Second"]))
    assert sorted(r.status_code for r in results) == [200, 409]
    winner = next(r.json() for r in results if r.status_code == 200)
    saved = admin.get(f"{base}/{task['id']}").json()
    assert saved["title"] == winner["title"] and saved["version"] == 2


def test_patch_nulls_validation_and_reference_rollback(workspace: Any) -> None:
    admin, org = workspace()
    base = f"/organizations/{org}/tasks"
    task = admin.post(base, {"title": "Original", "start_at": "2026-12-02T00:00:00Z"}).json()
    path = f"{base}/{task['id']}"
    for field in (
        "title",
        "description",
        "priority",
        "status",
        "required_skill_ids",
        "allocations",
    ):
        response = admin.patch(path, {"version": 1, field: None})
        assert response.status_code == 400
        assert response.json()["error"]["details"]["fields"][0]["loc"] == [field]
    assert admin.patch(path, {"version": 1, "due_at": "2026-12-01T00:00:00Z"}).status_code == 400
    assert admin.patch(path, {"title": "No version"}).status_code == 400
    other, other_org = workspace("Other")
    skill = other.post(f"/organizations/{other_org}/skills", {"name": "Other skill"}).json()["id"]
    assert (
        admin.patch(path, {"version": 1, "title": "No", "required_skill_ids": [skill]}).status_code
        == 404
    )
    current = admin.get(path).json()
    assert current["version"] == 1 and current["title"] == "Original"


def test_database_rejects_cross_workspace_references_and_invalid_hours(
    workspace: Any, migrated_engine: Engine
) -> None:
    admin, org = workspace()
    other, other_org = workspace("Other")
    task_id = UUID(admin.post(f"/organizations/{org}/tasks", {"title": "Task"}).json()["id"])
    skill_id = UUID(
        other.post(f"/organizations/{other_org}/skills", {"name": "Skill"}).json()["id"]
    )
    team_id = UUID(other.post(f"/organizations/{other_org}/teams", {"name": "Team"}).json()["id"])
    foreign_mid = UUID(other.refresh()["workspaces"][0]["membership_id"])
    own_mid = UUID(admin.refresh()["workspaces"][0]["membership_id"])
    bad_statements = [
        insert(task_required_skills).values(
            organization_id=UUID(org), task_id=task_id, skill_id=skill_id
        ),
        insert(task_allocations).values(
            organization_id=UUID(other_org),
            task_id=task_id,
            week_start_date="2026-11-30",
            planned_hours=1,
        ),
        insert(task_allocations).values(
            organization_id=UUID(org),
            task_id=task_id,
            week_start_date="2026-11-30",
            planned_hours=-1,
        ),
        insert(task_allocations).values(
            organization_id=UUID(org),
            task_id=task_id,
            week_start_date="2026-12-01",
            planned_hours=1,
        ),
        tasks.update().where(tasks.c.id == task_id).values(team_id=team_id),
        tasks.update().where(tasks.c.id == task_id).values(effort_estimate_hours=0),
        insert(task_assignments).values(
            organization_id=UUID(org),
            task_id=task_id,
            membership_id=foreign_mid,
            approved_by=own_mid,
            approved_at=datetime.now(UTC),
            active=True,
        ),
        insert(task_assignments).values(
            organization_id=UUID(org),
            task_id=task_id,
            membership_id=own_mid,
            approved_by=foreign_mid,
            approved_at=datetime.now(UTC),
            active=True,
        ),
    ]
    for statement in bad_statements:
        with pytest.raises(IntegrityError), migrated_engine.begin() as conn:
            conn.execute(statement)


def test_assignee_reports_hours_left_with_provenance(
    workspace: Any, join: Any, migrated_engine: Engine
) -> None:
    admin, org = workspace()
    employee = join(admin, org, "employee")
    colleague = join(admin, org, "employee")
    member = employee.workspaces[0]["membership_id"]
    base = f"/organizations/{org}/tasks"
    task = admin.post(base, {"title": "Report", "effort_estimate_hours": 10}).json()
    assert task["remaining_hours"] is None and task["remaining_updated_by"] is None
    path = f"{base}/{task['id']}"
    with migrated_engine.begin() as conn:
        conn.execute(
            insert(task_assignments).values(
                organization_id=UUID(org),
                task_id=UUID(task["id"]),
                membership_id=UUID(member),
                approved_by=UUID(admin.refresh()["workspaces"][0]["membership_id"]),
                approved_at=datetime.now(UTC),
                active=True,
            )
        )
    assert colleague.patch(path, {"version": 1, "remaining_hours": 1}).status_code == 404
    assert employee.patch(path, {"version": 1, "remaining_hours": -1}).status_code == 400
    r = employee.patch(path, {"version": 1, "remaining_hours": "12.5"})
    assert r.status_code == 200, r.text
    body = r.json()
    # Above the estimate is allowed: it signals the task is bigger than planned.
    assert body["remaining_hours"] == "12.50" and body["remaining_updated_by"] == member
    stamp = body["remaining_updated_at"]
    assert stamp is not None
    # Unrelated edit keeps provenance; a stale version is a conflict.
    r = admin.patch(path, {"version": 2, "title": "Report v2"})
    assert r.status_code == 200 and r.json()["remaining_updated_at"] == stamp
    assert r.json()["remaining_updated_by"] == member
    assert employee.patch(path, {"version": 2, "remaining_hours": 3}).status_code == 409
    r = admin.patch(path, {"version": 3, "remaining_hours": 4})
    assert r.json()["remaining_updated_by"] == admin.workspaces[0]["membership_id"]
    r = admin.patch(path, {"version": 4, "remaining_hours": None})
    assert r.json()["remaining_hours"] is None and r.json()["remaining_updated_by"] is None
