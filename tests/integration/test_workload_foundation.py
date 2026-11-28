"""Compatibility of the pure workload slice with real PostgreSQL task/calendar data.

Projection is explicit in this test; a production read adapter/API is M1-04b work.
The approved assignment is a fixture, never a newly exposed application writer.
"""

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import insert
from sqlalchemy.orm import Session

from backend.modules.availability.domain.models import (
    DaySchedule,
    RequestStatus,
    TimeOffKind,
    validate_schedule,
)
from backend.modules.availability.infrastructure.sql_store import SqlAvailabilityStore
from backend.modules.availability.public import compute_week
from backend.modules.tasks.domain.models import TaskContent, TaskStatus
from backend.modules.tasks.infrastructure.sql_store import SqlTasksStore
from backend.modules.tasks.infrastructure.tables import task_assignments
from backend.modules.workload.public import PlannedHours, TaskLoad, calculate_week
from tests.integration.test_workspace_isolation import _workspace


def test_existing_approved_leave_and_allocations_feed_exact_recorded_workload(
    db_session: Session,
) -> None:
    workspace = _workspace(db_session, "workload")
    scope, member = workspace.scope, workspace.membership_id
    calendar = SqlAvailabilityStore(db_session)
    calendar.replace_schedule(
        scope, member, validate_schedule([DaySchedule(i, Decimal(7)) for i in range(5)])
    )
    calendar.create_time_off(
        scope,
        member,
        date(2026, 11, 30),
        date(2026, 11, 30),
        None,
        TimeOffKind.LEAVE,
        RequestStatus.APPROVED,
        member,
        member,
        datetime.now(UTC),
    )
    store = SqlTasksStore(db_session)
    task = store.create(
        scope,
        TaskContent.model_validate(
            {
                "title": "Two-week fictional project",
                "effort_estimate_hours": "84",
                "allocations": [
                    {"week_start_date": "2026-11-30", "planned_hours": "42"},
                    {"week_start_date": "2026-12-07", "planned_hours": "42"},
                ],
            }
        ),
        member,
    )
    db_session.execute(
        insert(task_assignments).values(
            organization_id=scope.organization_id,
            task_id=task.id,
            membership_id=member,
            approved_by=member,
            approved_at=datetime.now(UTC),
            active=True,
        )
    )
    task = store.get(scope, task.id)
    assert task is not None and task.assignee_membership_id == member
    projection = TaskLoad(
        task_id=task.id,
        organization_id=scope.organization_id,
        assignee_membership_id=task.assignee_membership_id,
        estimate_hours=task.effort_estimate_hours,
        allocations=tuple(
            PlannedHours(a.week_start_date, a.planned_hours) for a in task.allocations
        ),
        done=task.status == TaskStatus.DONE,
        assignment_active=True,
    )
    for week, available, percentage in [
        (date(2026, 11, 30), Decimal(28), Decimal(150)),
        (date(2026, 12, 7), Decimal(35), Decimal(120)),
    ]:
        availability = compute_week(
            week,
            calendar.get_schedule(scope, member),
            calendar.list_time_off(scope, member, RequestStatus.APPROVED),
            calendar.list_holidays(scope),
        )
        result = calculate_week(
            scope, member, week, availability.available_hours, (projection,), snapshot_complete=True
        )
        assert result.available_hours == available
        assert result.planned_hours == Decimal(42)  # never the full 84h in both weeks
        assert result.utilization_percent == percentage
