from typing import Any
from uuid import UUID

from pydantic import ValidationError

from backend.modules.organizations.public import Access, can_manage_people, require_people_manager
from backend.modules.tasks.domain.models import Task, TaskContent, validate_task
from backend.modules.tasks.ports.store import TasksStore
from backend.shared.contracts.errors import DomainError, ErrorCode

# Assignees report progress; everything else is manager-owned.
EMPLOYEE_FIELDS = frozenset({"status", "remaining_hours"})


def require_visible(task: Task | None, access: Access) -> Task:
    if task is None or (
        not can_manage_people(access.role) and task.assignee_membership_id != access.membership_id
    ):
        raise DomainError(ErrorCode.NOT_FOUND, "Task not found")
    return task


def create(store: TasksStore, access: Access, content: TaskContent) -> Task:
    require_people_manager(access)
    validate_task(content)
    return store.create(access.scope, content, access.membership_id)


def prepare_update(
    store: TasksStore, access: Access, task_id: UUID, version: int, changes: dict[str, Any]
) -> TaskContent:
    # Lock the parent before reading children; concurrent edits cannot mix snapshots.
    current = require_visible(store.get(access.scope, task_id, lock=True), access)
    if not can_manage_people(access.role) and set(changes) - EMPLOYEE_FIELDS:
        raise DomainError(
            ErrorCode.FORBIDDEN, "Employees may only update their own task status and hours left"
        )
    if current.version != version:
        raise DomainError(ErrorCode.VERSION_CONFLICT, "Task changed; reload before saving")
    original = current.model_dump(include=set(TaskContent.model_fields))
    try:
        content = TaskContent.model_validate({**original, **changes})
    except ValidationError as exc:
        raise DomainError(
            ErrorCode.VALIDATION_ERROR,
            "Invalid task fields",
            {"fields": [{"loc": list(e["loc"]), "message": e["msg"]} for e in exc.errors()]},
        ) from exc
    validate_task(content)
    return content
