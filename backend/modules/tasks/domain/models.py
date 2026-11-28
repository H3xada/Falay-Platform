"""Task inputs and deterministic validation, independent of persistence and HTTP."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from backend.shared.contracts.errors import DomainError, ErrorCode


class TaskStatus(StrEnum):
    BACKLOG = "backlog"
    TO_DO = "to_do"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"


class Priority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Allocation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    week_start_date: date
    planned_hours: Decimal = Field(ge=0, max_digits=9, decimal_places=2)


class TaskContent(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(default="", max_length=20000)
    priority: Priority = Priority.NORMAL
    status: TaskStatus = TaskStatus.BACKLOG
    effort_estimate_hours: Decimal | None = Field(
        default=None, gt=0, max_digits=9, decimal_places=2
    )
    # Hours left as last reported; may exceed the estimate (signals underestimation).
    remaining_hours: Decimal | None = Field(default=None, ge=0, max_digits=9, decimal_places=2)
    start_at: AwareDatetime | None = None
    due_at: AwareDatetime | None = None
    team_id: UUID | None = None
    required_skill_ids: list[UUID] = Field(default_factory=list, max_length=100)
    allocations: list[Allocation] = Field(default_factory=list, max_length=260)


class Task(TaskContent):
    id: UUID
    version: int
    assignee_membership_id: UUID | None
    remaining_updated_at: datetime | None = None
    remaining_updated_by: UUID | None = None
    created_at: datetime
    updated_at: datetime


def invalid(field: str, message: str) -> None:
    raise DomainError(
        ErrorCode.VALIDATION_ERROR, message, {"fields": [{"loc": [field], "message": message}]}
    )


def validate_task(task: TaskContent) -> None:
    if task.start_at and task.due_at and task.due_at < task.start_at:
        invalid("due_at", "Due date must be on or after the start date")
    if len(set(task.required_skill_ids)) != len(task.required_skill_ids):
        invalid("required_skill_ids", "Choose each skill only once")
    weeks = [a.week_start_date for a in task.allocations]
    if len(set(weeks)) != len(weeks) or any(d.weekday() != 0 for d in weeks):
        invalid("allocations", "Use distinct Monday dates for weekly allocations")
    total = sum((a.planned_hours for a in task.allocations), Decimal(0))
    if task.allocations and task.effort_estimate_hours is None:
        invalid("allocations", "Enter an effort estimate before planning weekly hours")
    if task.effort_estimate_hours is not None and total > task.effort_estimate_hours:
        invalid("allocations", "Planned hours cannot exceed the total effort estimate")
