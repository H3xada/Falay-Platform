from collections import defaultdict
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.orm import Session

from backend.modules.organizations.public import Access, can_manage_people
from backend.modules.tasks.domain.workload import PlannedTask
from backend.modules.tasks.infrastructure.tables import task_allocations, task_assignments, tasks


def read_planned_tasks(
    db: Session, access: Access, member_ids: set[UUID], team_id: UUID | None
) -> tuple[PlannedTask, ...]:
    """All weeks, no pagination. Team filters unassigned work, never a person's load."""
    manager = can_manage_people(access.role)
    if not manager:
        member_ids = member_ids & {access.membership_id}
    assigned = task_assignments.alias("active_assignment")
    visible: ColumnElement[bool] = assigned.c.membership_id.in_(member_ids)
    if manager:
        unassigned: ColumnElement[bool] = assigned.c.membership_id.is_(None)
        if team_id is not None:
            unassigned = and_(unassigned, tasks.c.team_id == team_id)
        visible = or_(visible, unassigned)
    rows = db.execute(
        select(
            tasks.c.id,
            tasks.c.effort_estimate_hours,
            tasks.c.remaining_hours,
            assigned.c.membership_id,
        )
        .outerjoin(
            assigned,
            and_(
                assigned.c.organization_id == tasks.c.organization_id,
                assigned.c.task_id == tasks.c.id,
                assigned.c.active.is_(True),
            ),
        )
        .where(
            tasks.c.organization_id == access.scope.organization_id,
            tasks.c.status != "done",
            visible,
        )
        .order_by(tasks.c.id)
    ).all()
    allocations: dict[UUID, list[tuple[date, Decimal]]] = defaultdict(list)
    if rows:
        for r in db.execute(
            select(task_allocations)
            .where(
                task_allocations.c.organization_id == access.scope.organization_id,
                task_allocations.c.task_id.in_([r.id for r in rows]),
            )
            .order_by(task_allocations.c.week_start_date)
        ):
            allocations[r.task_id].append((r.week_start_date, r.planned_hours))
    return tuple(
        PlannedTask(
            r.id,
            r.membership_id,
            r.effort_estimate_hours,
            tuple(allocations[r.id]),
            r.remaining_hours,
        )
        for r in rows
    )
