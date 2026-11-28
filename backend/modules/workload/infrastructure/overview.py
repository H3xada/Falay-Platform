"""Compose owner-public read models inside the caller's repeatable-read snapshot."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from backend.modules.availability.public import (
    read_available_hours,
    read_usual_working_hours,
    week_start,
)
from backend.modules.employees.public import read_workload_people
from backend.modules.organizations.public import (
    SqlOrganizationsStore,
    can_manage_people,
    resolve_access,
)
from backend.modules.tasks.public import read_planned_tasks
from backend.modules.workload.domain.overview import (
    PersonWorkload,
    UnassignedWork,
    WorkloadOverview,
    WorkloadTeam,
)
from backend.modules.workload.domain.weekly import (
    PlannedHours,
    TaskLoad,
    calculate_week,
    unplanned_hours,
)
from backend.shared.contracts.errors import DomainError, ErrorCode


def read_overview(
    db: Session,
    user_id: UUID,
    org_id: UUID,
    week: date | None,
    team_id: UUID | None,
    membership_id: UUID | None,
) -> WorkloadOverview:
    orgs = SqlOrganizationsStore(db)
    access = resolve_access(orgs, org_id, user_id)
    org = orgs.get_organization(access.scope)
    if org is None:
        raise DomainError(ErrorCode.NOT_FOUND, "Workspace not found")
    day = week or datetime.now(UTC).astimezone(ZoneInfo(org.timezone)).date()
    if not date(1900, 1, 1) <= day <= date(9998, 12, 31):
        raise DomainError(ErrorCode.VALIDATION_ERROR, "Choose a supported week")
    start = week_start(day)
    profiles, teams = read_workload_people(db, access, team_id, membership_id)
    ids = {p.membership_id for p in profiles}
    hours = read_available_hours(db, access.scope, ids, start)
    working = read_usual_working_hours(db, access.scope, ids)
    tasks = read_planned_tasks(db, access, ids, team_id)
    loads = tuple(
        TaskLoad(
            t.id,
            org_id,
            t.membership_id,
            t.estimate_hours,
            tuple(PlannedHours(d, h) for d, h in t.allocations),
            done=False,
            assignment_active=t.membership_id is not None,
            remaining_hours=t.remaining_hours,
        )
        for t in tasks
    )
    people = tuple(
        PersonWorkload(
            p.display_name,
            calculate_week(
                access.scope,
                p.membership_id,
                start,
                hours[p.membership_id],
                loads,
                snapshot_complete=True,
            ),
            working[p.membership_id],
        )
        for p in profiles
    )
    unassigned = [load for load in loads if load.assignee_membership_id is None]
    zero = Decimal(0)
    unplanned = [
        unplanned_hours(t, start, sum((a.hours for a in t.allocations), zero)) for t in unassigned
    ]
    summary = (
        UnassignedWork(
            len(unassigned),
            sum(
                (a.hours for t in unassigned for a in t.allocations if a.week_start == start), zero
            ),
            sum(u is None for u in unplanned),
            sum((u for u in unplanned if u is not None), zero),
        )
        if can_manage_people(access.role)
        else None
    )
    return WorkloadOverview(
        start, org.timezone, people, tuple(WorkloadTeam(t.id, t.name) for t in teams), summary
    )
