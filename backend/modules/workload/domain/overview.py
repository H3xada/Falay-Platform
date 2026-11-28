from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from backend.modules.workload.domain.weekly import WeeklyWorkload


@dataclass(frozen=True)
class PersonWorkload:
    display_name: str | None
    workload: WeeklyWorkload
    # Context only (ADR-019): capacity is task-available hours; the gap is other duties.
    usual_working_hours: Decimal | None = None


@dataclass(frozen=True)
class WorkloadTeam:
    id: UUID
    name: str


@dataclass(frozen=True)
class UnassignedWork:
    task_count: int
    planned_hours: Decimal
    estimate_needed_count: int
    unallocated_estimate_hours: Decimal


@dataclass(frozen=True)
class WorkloadOverview:
    week_start: date
    timezone: str
    people: tuple[PersonWorkload, ...]
    teams: tuple[WorkloadTeam, ...]
    unassigned: UnassignedWork | None
    # Current schedules are a planning basis, not historical observations.
    availability_basis: str = "current_schedule_and_approved_time_off"
    analysis_mode: str = "recorded_plan_only"
