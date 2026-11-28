"""Recorded weekly workload, not actual effort or an AI/health assessment.

Adapters must supply a complete, authorized snapshot before claiming spare capacity.
Missing schedules must be passed as None, never silently converted to known zero.
Total estimates are only used to detect unallocated work, never added to weekly load.
"""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from uuid import UUID

from backend.modules.availability.public import week_start
from backend.shared.contracts.tenancy import TenantScope

ZERO = Decimal(0)
HUNDRED = Decimal(100)
HOUR_PRECISION = Decimal("0.01")
MAX_STORED_HOURS = Decimal("9999999.99")
MAX_WEEK_HOURS = Decimal(168)


class WorkloadInputError(ValueError):
    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field


class WorkloadWarning(StrEnum):
    CAPACITY_UNKNOWN = "capacity_unknown"
    INPUTS_INCOMPLETE = "inputs_incomplete"
    ESTIMATE_NEEDED = "estimate_needed"
    UNALLOCATED_EFFORT = "unallocated_effort"
    NO_AVAILABLE_CAPACITY = "no_available_capacity"
    RECORDED_OVERLOAD = "recorded_overload"


@dataclass(frozen=True, slots=True)
class PlannedHours:
    week_start: date
    hours: Decimal


@dataclass(frozen=True, slots=True)
class TaskLoad:
    """A task-owned read projection, not a task entity or assignment operation.

    All allocations are needed to distinguish partial plans from work scheduled
    fully in other weeks. The future adapter maps task status/active assignment
    into these facts; it must never obtain them from an unverified model output.
    """

    task_id: UUID
    organization_id: UUID
    assignee_membership_id: UUID | None
    estimate_hours: Decimal | None
    allocations: tuple[PlannedHours, ...]
    done: bool
    assignment_active: bool
    # Latest reported hours left (ADR-018). None = not reported; use the estimate rule.
    remaining_hours: Decimal | None = None


@dataclass(frozen=True, slots=True)
class WeeklyWorkload:
    organization_id: UUID
    membership_id: UUID
    week_start: date
    available_hours: Decimal | None
    planned_hours: Decimal
    # Exact arithmetic on the recorded plan, even when the snapshot is incomplete.
    recorded_remaining_hours: Decimal | None
    recorded_overload_hours: Decimal | None
    # No precise percentage or spare-capacity claim from incomplete inputs.
    utilization_percent: Decimal | None
    spare_capacity_hours: Decimal | None
    task_count: int  # all active assigned non-done records, not a measure of workload
    unknown_estimate_task_ids: tuple[UUID, ...]
    unallocated_task_ids: tuple[UUID, ...]
    unallocated_estimate_hours: Decimal
    data_complete: bool
    warnings: tuple[WorkloadWarning, ...]
    calculation_basis: str = "recorded_weekly_allocations_v1"


def _hours(value: Decimal, field: str, *, positive: bool = False) -> None:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise WorkloadInputError(field, "Hours must be a finite decimal")
    if value < ZERO or value > MAX_STORED_HOURS or (positive and value == ZERO):
        raise WorkloadInputError(field, "Hours are outside the supported range")
    if value != value.quantize(HOUR_PRECISION):
        raise WorkloadInputError(field, "Use at most two decimal places")


def _validate_task(task: TaskLoad) -> Decimal:
    if type(task.done) is not bool or type(task.assignment_active) is not bool:
        raise WorkloadInputError(
            "assignment", "Task and assignment state must be explicit booleans"
        )
    if task.estimate_hours is not None:
        _hours(task.estimate_hours, "estimate_hours", positive=True)
    if task.remaining_hours is not None:
        _hours(task.remaining_hours, "remaining_hours")
    weeks: set[date] = set()
    total = ZERO
    for allocation in task.allocations:
        if type(allocation.week_start) is not date or allocation.week_start.weekday() != 0:
            raise WorkloadInputError("allocations", "Allocation weeks must be local Monday dates")
        if allocation.week_start in weeks:
            raise WorkloadInputError("allocations", "An allocation week may appear only once")
        weeks.add(allocation.week_start)
        _hours(allocation.hours, "planned_hours")
        total += allocation.hours
    if task.allocations and task.estimate_hours is None:
        raise WorkloadInputError("estimate_hours", "Allocated tasks need a confirmed estimate")
    if task.estimate_hours is not None and total > task.estimate_hours:
        raise WorkloadInputError("allocations", "Allocations cannot exceed the total estimate")
    return total


def unplanned_hours(task: TaskLoad, start: date, total: Decimal) -> Decimal | None:
    """Effort not yet given a week; None when unknown (no estimate and nothing reported).

    Reported hours left are compared only with plans from the selected week onwards,
    because earlier weeks' plans are assumed to be already spent or superseded.
    """
    if task.remaining_hours is not None:
        ahead = sum((a.hours for a in task.allocations if a.week_start >= start), ZERO)
        return max(ZERO, task.remaining_hours - ahead)
    if task.estimate_hours is None:
        return None
    return task.estimate_hours - total


def calculate_week(
    scope: TenantScope,
    membership_id: UUID,
    any_day_in_week: date,
    available_hours: Decimal | None,
    tasks: tuple[TaskLoad, ...],
    *,
    snapshot_complete: bool,
) -> WeeklyWorkload:
    """Calculate one person's recorded plan; never fetch data, infer facts or assign.

    Dates are already in the workspace timezone. Authorization and consistent
    snapshot retrieval belong to the caller; rejecting mixed tenant inputs is an
    additional invariant, not a substitute for server-side authorization.
    """
    if type(any_day_in_week) is not date:
        raise WorkloadInputError("week", "Pass a date in the workspace timezone")
    if type(snapshot_complete) is not bool:
        raise WorkloadInputError("snapshot_complete", "Snapshot completeness must be explicit")
    if available_hours is not None:
        _hours(available_hours, "available_hours")
        if available_hours > MAX_WEEK_HOURS:
            raise WorkloadInputError("available_hours", "A week cannot exceed 168 available hours")
    start = week_start(any_day_in_week)
    seen: set[UUID] = set()
    unknown: list[UUID] = []
    unallocated: list[UUID] = []
    planned = unallocated_hours = ZERO
    count = 0
    for task in tasks:
        if task.organization_id != scope.organization_id:
            raise WorkloadInputError("organization_id", "Mixed workspace inputs are not allowed")
        if task.task_id in seen:
            raise WorkloadInputError("task_id", "Duplicate task in workload snapshot")
        seen.add(task.task_id)
        total = _validate_task(task)
        if task.done or not task.assignment_active or task.assignee_membership_id != membership_id:
            continue
        count += 1
        planned += sum((a.hours for a in task.allocations if a.week_start == start), ZERO)
        unplanned = unplanned_hours(task, start, total)
        if unplanned is None:
            unknown.append(task.task_id)
        elif unplanned > ZERO:
            unallocated.append(task.task_id)
            unallocated_hours += unplanned

    warnings: list[WorkloadWarning] = []
    if available_hours is None:
        warnings.append(WorkloadWarning.CAPACITY_UNKNOWN)
    if not snapshot_complete:
        warnings.append(WorkloadWarning.INPUTS_INCOMPLETE)
    if unknown:
        warnings.append(WorkloadWarning.ESTIMATE_NEEDED)
    if unallocated:
        warnings.append(WorkloadWarning.UNALLOCATED_EFFORT)
    complete = not warnings
    remaining = available_hours - planned if available_hours is not None else None
    overload = max(ZERO, -remaining) if remaining is not None else None
    if available_hours == ZERO:
        warnings.append(WorkloadWarning.NO_AVAILABLE_CAPACITY)
    if overload is not None and overload > ZERO:
        warnings.append(WorkloadWarning.RECORDED_OVERLOAD)
    utilization = (
        (planned / available_hours * HUNDRED).quantize(HOUR_PRECISION, rounding=ROUND_HALF_UP)
        if complete and available_hours is not None and available_hours > ZERO
        else None
    )
    return WeeklyWorkload(
        organization_id=scope.organization_id,
        membership_id=membership_id,
        week_start=start,
        available_hours=available_hours,
        planned_hours=planned,
        recorded_remaining_hours=remaining,
        recorded_overload_hours=overload,
        utilization_percent=utilization,
        spare_capacity_hours=max(ZERO, remaining) if complete and remaining is not None else None,
        task_count=count,
        unknown_estimate_task_ids=tuple(sorted(unknown)),
        unallocated_task_ids=tuple(sorted(unallocated)),
        unallocated_estimate_hours=unallocated_hours,
        data_complete=complete,
        warnings=tuple(warnings),
    )
