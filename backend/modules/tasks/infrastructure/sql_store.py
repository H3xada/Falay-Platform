from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import case, delete, exists, func, insert, select, update
from sqlalchemy.orm import Session

from backend.modules.organizations.public import Access, can_manage_people
from backend.modules.tasks.domain.models import Task, TaskContent
from backend.modules.tasks.infrastructure.tables import (
    task_allocations,
    task_assignments,
    task_required_skills,
    tasks,
)
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.contracts.tenancy import TenantScope


class SqlTasksStore:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, scope: TenantScope, task_id: UUID, *, lock: bool = False) -> Task | None:
        query = select(tasks).where(
            tasks.c.organization_id == scope.organization_id, tasks.c.id == task_id
        )
        if lock:
            query = query.with_for_update()
        row = self.session.execute(query).mappings().first()
        if row is None:
            return None
        skills = list(
            self.session.scalars(
                select(task_required_skills.c.skill_id)
                .where(
                    task_required_skills.c.organization_id == scope.organization_id,
                    task_required_skills.c.task_id == task_id,
                )
                .order_by(task_required_skills.c.skill_id)
            )
        )
        allocations = (
            self.session.execute(
                select(task_allocations.c.week_start_date, task_allocations.c.planned_hours)
                .where(
                    task_allocations.c.organization_id == scope.organization_id,
                    task_allocations.c.task_id == task_id,
                )
                .order_by(task_allocations.c.week_start_date)
            )
            .mappings()
            .all()
        )
        assignee = self.session.scalar(
            select(task_assignments.c.membership_id).where(
                task_assignments.c.organization_id == scope.organization_id,
                task_assignments.c.task_id == task_id,
                task_assignments.c.active.is_(True),
            )
        )
        values = dict(row)
        values.pop("organization_id")
        return Task.model_validate(
            {
                **values,
                "required_skill_ids": skills,
                "allocations": allocations,
                "assignee_membership_id": assignee,
            }
        )

    def list_tasks(
        self,
        access: Access,
        *,
        search: str,
        status: str | None,
        priority: str | None,
        team_id: UUID | None,
        view: str,
        sort: str,
        limit: int,
        offset: int,
    ) -> list[Task]:
        scope = access.scope
        assigned = select(task_assignments.c.id).where(
            task_assignments.c.organization_id == scope.organization_id,
            task_assignments.c.task_id == tasks.c.id,
            task_assignments.c.active.is_(True),
        )
        query = select(tasks.c.id).where(tasks.c.organization_id == scope.organization_id)
        if not can_manage_people(access.role) or view == "mine":
            query = query.where(
                exists(assigned.where(task_assignments.c.membership_id == access.membership_id))
            )
        if view == "unassigned":
            query = query.where(~exists(assigned))
        if view == "estimate_needed":
            query = query.where(tasks.c.effort_estimate_hours.is_(None), tasks.c.status != "done")
        if search:
            query = query.where(tasks.c.title.icontains(search, autoescape=True))
        if status:
            query = query.where(tasks.c.status == status)
        if priority:
            query = query.where(tasks.c.priority == priority)
        if team_id:
            query = query.where(tasks.c.team_id == team_id)
        ordering = {
            "due_at": tasks.c.due_at,
            "title": func.lower(tasks.c.title),
            "effort": tasks.c.effort_estimate_hours,
            "status": tasks.c.status,
        }[sort]
        ids = self.session.scalars(
            query.order_by(ordering.asc().nulls_last(), tasks.c.id).limit(limit).offset(offset)
        ).all()
        return [task for task_id in ids if (task := self.get(scope, task_id)) is not None]

    def _children(self, scope: TenantScope, task_id: UUID, content: TaskContent) -> None:
        for table in (task_required_skills, task_allocations):
            self.session.execute(
                delete(table).where(
                    table.c.organization_id == scope.organization_id, table.c.task_id == task_id
                )
            )
        for skill_id in content.required_skill_ids:
            self.session.execute(
                insert(task_required_skills).values(
                    organization_id=scope.organization_id, task_id=task_id, skill_id=skill_id
                )
            )
        for allocation in content.allocations:
            self.session.execute(
                insert(task_allocations).values(
                    organization_id=scope.organization_id,
                    task_id=task_id,
                    **allocation.model_dump(),
                )
            )

    def _values(self, content: TaskContent) -> dict[str, Any]:
        return content.model_dump(exclude={"required_skill_ids", "allocations"})

    def create(self, scope: TenantScope, content: TaskContent, actor: UUID) -> Task:
        task_id = uuid4()
        reported = content.remaining_hours is not None
        self.session.execute(
            insert(tasks).values(
                id=task_id,
                organization_id=scope.organization_id,
                version=1,
                remaining_updated_at=func.now() if reported else None,
                remaining_updated_by=actor if reported else None,
                **self._values(content),
            )
        )
        self._children(scope, task_id, content)
        result = self.get(scope, task_id)
        assert result is not None  # noqa: S101
        return result

    def update(
        self, scope: TenantScope, task_id: UUID, version: int, content: TaskContent, actor: UUID
    ) -> Task:
        # Provenance moves only when the reported value actually changes.
        moved = tasks.c.remaining_hours.is_distinct_from(content.remaining_hours)
        changed = self.session.execute(
            update(tasks)
            .where(
                tasks.c.organization_id == scope.organization_id,
                tasks.c.id == task_id,
                tasks.c.version == version,
            )
            .values(
                version=version + 1,
                remaining_updated_at=case(
                    (moved, None if content.remaining_hours is None else func.now()),
                    else_=tasks.c.remaining_updated_at,
                ),
                remaining_updated_by=case(
                    (moved, None if content.remaining_hours is None else actor),
                    else_=tasks.c.remaining_updated_by,
                ),
                **self._values(content),
            )
            .returning(tasks.c.id)
        ).scalar_one_or_none()
        if changed is None:
            raise DomainError(ErrorCode.VERSION_CONFLICT, "Task changed; reload before saving")
        self._children(scope, task_id, content)
        result = self.get(scope, task_id)
        assert result is not None  # noqa: S101
        return result
