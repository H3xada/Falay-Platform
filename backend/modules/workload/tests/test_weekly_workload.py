"""M1-04a: recorded workload is exact, scoped, and honest about missing inputs."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import pytest

from backend.modules.workload.public import (
    PlannedHours,
    TaskLoad,
    WeeklyWorkload,
    WorkloadInputError,
    WorkloadWarning,
    calculate_week,
)
from backend.shared.contracts.tenancy import TenantScope

ORG = UUID(int=1)
ME = UUID(int=2)
OTHER = UUID(int=3)
MONDAY = date(2026, 11, 30)
SCOPE = TenantScope(ORG)


def task(number: int, hours: str, *, week: date = MONDAY) -> TaskLoad:
    return TaskLoad(
        task_id=UUID(int=number + 10),
        organization_id=ORG,
        assignee_membership_id=ME,
        estimate_hours=Decimal(hours),
        allocations=(PlannedHours(week, Decimal(hours)),),
        done=False,
        assignment_active=True,
    )


def test_42_hours_on_35_available_is_120_percent_and_seven_hours_over() -> None:
    result = calculate_week(
        SCOPE,
        ME,
        MONDAY,
        Decimal(35),
        (task(1, "20"), task(2, "22")),
        snapshot_complete=True,
    )
    assert result.planned_hours == Decimal(42)
    assert result.utilization_percent == Decimal("120.00")
    assert result.recorded_remaining_hours == Decimal(-7)
    assert result.recorded_overload_hours == Decimal(7)
    assert result.spare_capacity_hours == 0
    assert result.data_complete
    assert WorkloadWarning.RECORDED_OVERLOAD in result.warnings


def test_equal_task_counts_do_not_imply_equal_workload() -> None:
    heavy = calculate_week(
        SCOPE, ME, MONDAY, Decimal(35), (task(1, "20"), task(2, "22")), snapshot_complete=True
    )
    light = calculate_week(
        SCOPE, ME, MONDAY, Decimal(35), (task(1, "2"), task(2, "3")), snapshot_complete=True
    )
    assert heavy.task_count == light.task_count == 2
    assert heavy.planned_hours == 42 and light.planned_hours == 5
    assert light.spare_capacity_hours == 30


def test_weekly_allocation_not_total_estimate_and_fractional_hours_are_exact() -> None:
    work = replace(
        task(1, "8"),
        allocations=(
            PlannedHours(MONDAY, Decimal("3.25")),
            PlannedHours(MONDAY + timedelta(days=7), Decimal("4.75")),
        ),
    )
    first = calculate_week(
        SCOPE, ME, MONDAY + timedelta(days=3), Decimal(35), (work,), snapshot_complete=True
    )
    second = calculate_week(
        SCOPE, ME, MONDAY + timedelta(days=7), Decimal(35), (work,), snapshot_complete=True
    )
    assert first.week_start == MONDAY
    assert first.planned_hours == Decimal("3.25")
    assert second.planned_hours == Decimal("4.75")
    assert first.planned_hours + second.planned_hours == 8
    assert first.data_complete and second.data_complete


def test_other_people_unassigned_done_and_inactive_assignments_do_not_count() -> None:
    tasks = (
        task(1, "6"),
        replace(task(2, "9"), assignee_membership_id=OTHER),
        replace(task(3, "9"), assignee_membership_id=None),
        replace(task(4, "9"), done=True),
        replace(task(5, "9"), assignment_active=False),
    )
    result = calculate_week(SCOPE, ME, MONDAY, Decimal(35), tasks, snapshot_complete=True)
    assert result.planned_hours == 6 and result.task_count == 1


@pytest.mark.parametrize("hours", ["0", "6"])
def test_known_zero_capacity_has_no_division_or_infinity(hours: str) -> None:
    tasks = (task(1, hours),) if hours != "0" else ()
    result = calculate_week(SCOPE, ME, MONDAY, Decimal(0), tasks, snapshot_complete=True)
    assert result.utilization_percent is None
    assert result.recorded_overload_hours == Decimal(hours)
    assert result.spare_capacity_hours == 0 and result.data_complete
    assert WorkloadWarning.NO_AVAILABLE_CAPACITY in result.warnings


def test_unknown_capacity_is_not_known_zero_or_a_claim_of_overload() -> None:
    result = calculate_week(SCOPE, ME, MONDAY, None, (task(1, "6"),), snapshot_complete=True)
    assert result.planned_hours == 6
    assert result.available_hours is None and result.recorded_overload_hours is None
    assert result.recorded_remaining_hours is None and result.utilization_percent is None
    assert result.spare_capacity_hours is None and not result.data_complete
    assert WorkloadWarning.CAPACITY_UNKNOWN in result.warnings
    assert WorkloadWarning.NO_AVAILABLE_CAPACITY not in result.warnings


def test_missing_estimates_and_partial_plans_are_not_reported_as_spare_time() -> None:
    missing = replace(task(1, "6"), estimate_hours=None, allocations=())
    partial = replace(task(2, "8"), allocations=(PlannedHours(MONDAY, Decimal(3)),))
    result = calculate_week(
        SCOPE, ME, MONDAY, Decimal(35), (missing, partial), snapshot_complete=True
    )
    assert result.planned_hours == 3 and result.recorded_remaining_hours == 32
    assert result.unknown_estimate_task_ids == (missing.task_id,)
    assert result.unallocated_task_ids == (partial.task_id,)
    assert result.unallocated_estimate_hours == 5
    assert not result.data_complete
    assert result.spare_capacity_hours is None and result.utilization_percent is None


def test_incomplete_snapshot_does_not_claim_zero_work_when_no_rows_returned() -> None:
    result = calculate_week(SCOPE, ME, MONDAY, Decimal(35), (), snapshot_complete=False)
    assert result.planned_hours == 0
    assert result.spare_capacity_hours is None and not result.data_complete
    assert WorkloadWarning.INPUTS_INCOMPLETE in result.warnings


def test_order_is_stable_and_inputs_unchanged() -> None:
    tasks = (task(2, "0.20"), task(1, "0.10"))
    before = repr(tasks)
    a = calculate_week(SCOPE, ME, MONDAY, Decimal("0.30"), tasks, snapshot_complete=True)
    b = calculate_week(
        SCOPE, ME, MONDAY, Decimal("0.30"), tuple(reversed(tasks)), snapshot_complete=True
    )
    assert a == b and a.planned_hours == Decimal("0.30")
    assert a.utilization_percent == 100 and repr(tasks) == before


@pytest.mark.parametrize("hours", ["-1", "NaN", "Infinity", "0.001", "169"])
def test_invalid_capacity_is_rejected(hours: str) -> None:
    with pytest.raises(WorkloadInputError) as exc:
        calculate_week(SCOPE, ME, MONDAY, Decimal(hours), (), snapshot_complete=True)
    assert exc.value.field == "available_hours"


@pytest.mark.parametrize("hours", ["-1", "NaN", "Infinity", "0.001"])
def test_invalid_planned_hours_are_rejected(hours: str) -> None:
    invalid = replace(task(1, "8"), allocations=(PlannedHours(MONDAY, Decimal(hours)),))
    with pytest.raises(WorkloadInputError):
        calculate_week(SCOPE, ME, MONDAY, Decimal(35), (invalid,), snapshot_complete=True)


def test_foreign_workspace_and_duplicate_tasks_are_rejected() -> None:
    for tasks in ((replace(task(1, "6"), organization_id=OTHER),), (task(1, "6"), task(1, "6"))):
        with pytest.raises(WorkloadInputError):
            calculate_week(SCOPE, ME, MONDAY, Decimal(35), tasks, snapshot_complete=True)


@pytest.mark.parametrize(
    "allocations",
    [
        (PlannedHours(MONDAY + timedelta(days=1), Decimal(2)),),
        (PlannedHours(MONDAY, Decimal(2)), PlannedHours(MONDAY, Decimal(2))),
        (PlannedHours(MONDAY, Decimal(9)),),
    ],
)
def test_invalid_week_duplicate_week_and_overallocated_effort_rejected(
    allocations: tuple[PlannedHours, ...],
) -> None:
    with pytest.raises(WorkloadInputError):
        calculate_week(
            SCOPE,
            ME,
            MONDAY,
            Decimal(35),
            (replace(task(1, "8"), allocations=allocations),),
            snapshot_complete=True,
        )


def test_zero_week_allocation_is_valid_but_unallocated_effort_is_visible() -> None:
    work = replace(task(1, "8"), allocations=(PlannedHours(MONDAY, Decimal(0)),))
    result = calculate_week(SCOPE, ME, MONDAY, Decimal(35), (work,), snapshot_complete=True)
    assert result.planned_hours == 0 and result.unallocated_estimate_hours == 8
    assert not result.data_complete


@pytest.mark.parametrize("estimate", ["0", "-1", "NaN", "Infinity", "10000000", "0.001"])
def test_invalid_task_estimates_are_rejected(estimate: str) -> None:
    with pytest.raises(WorkloadInputError) as exc:
        calculate_week(
            SCOPE,
            ME,
            MONDAY,
            Decimal(35),
            (replace(task(1, "8"), estimate_hours=Decimal(estimate)),),
            snapshot_complete=True,
        )
    assert exc.value.field == "estimate_hours"


def test_allocations_without_estimate_cannot_be_treated_as_confirmed_work() -> None:
    with pytest.raises(WorkloadInputError):
        calculate_week(
            SCOPE,
            ME,
            MONDAY,
            Decimal(35),
            (replace(task(1, "8"), estimate_hours=None),),
            snapshot_complete=True,
        )


def test_recorded_overload_still_warns_with_incomplete_snapshot() -> None:
    result = calculate_week(
        SCOPE, ME, MONDAY, Decimal(35), (task(1, "42"),), snapshot_complete=False
    )
    assert result.recorded_overload_hours == 7 and not result.data_complete
    assert result.utilization_percent is None and result.spare_capacity_hours is None
    assert WorkloadWarning.RECORDED_OVERLOAD in result.warnings


def test_year_boundary_is_a_workspace_local_calendar_week() -> None:
    start = date(2026, 12, 28)
    result = calculate_week(
        SCOPE,
        ME,
        date(2027, 1, 1),
        Decimal(35),
        (task(1, "6", week=start),),
        snapshot_complete=True,
    )
    assert result.week_start == start and result.planned_hours == 6
    with pytest.raises(WorkloadInputError):
        calculate_week(
            SCOPE, ME, datetime(2027, 1, 1, tzinfo=UTC), Decimal(35), (), snapshot_complete=True
        )


def test_percentage_rounding_does_not_round_hours() -> None:
    result = calculate_week(SCOPE, ME, MONDAY, Decimal(3), (task(1, "1"),), snapshot_complete=True)
    assert result.utilization_percent == Decimal("33.33")
    assert result.recorded_remaining_hours == Decimal(2)


# --- M1-04c: reported hours left (ADR-018) ---------------------------------------------


def _week(*loads: TaskLoad, day: date = MONDAY) -> WeeklyWorkload:
    return calculate_week(SCOPE, ME, day, Decimal(35), loads, snapshot_complete=True)


def test_hours_left_replace_the_estimate_for_unplanned_work() -> None:
    # 40h estimate, 10h planned this week, 10h next; 30h left reported -> 10h unplanned.
    work = replace(
        task(1, "40"),
        allocations=(
            PlannedHours(MONDAY - timedelta(days=7), Decimal(20)),
            PlannedHours(MONDAY, Decimal(10)),
            PlannedHours(MONDAY + timedelta(days=7), Decimal(10)),
        ),
        remaining_hours=Decimal(30),
    )
    result = _week(work)
    assert result.planned_hours == 10  # weekly plan unchanged
    assert result.unallocated_estimate_hours == 10
    assert result.unallocated_task_ids == (work.task_id,)
    assert WorkloadWarning.UNALLOCATED_EFFORT in result.warnings


def test_hours_left_already_covered_by_plans_is_complete() -> None:
    work = replace(task(1, "20"), remaining_hours=Decimal(5))
    result = _week(work)
    assert result.unallocated_estimate_hours == 0 and result.data_complete


def test_hours_left_above_estimate_signal_more_work_without_rejecting_plans() -> None:
    work = replace(task(1, "10"), remaining_hours=Decimal(25))
    result = _week(work)
    assert result.unallocated_estimate_hours == 15


def test_hours_left_without_estimate_is_not_estimate_needed() -> None:
    work = replace(task(1, "1"), estimate_hours=None, allocations=(), remaining_hours=Decimal(6))
    result = _week(work)
    assert result.unknown_estimate_task_ids == ()
    assert WorkloadWarning.ESTIMATE_NEEDED not in result.warnings
    assert result.unallocated_estimate_hours == 6


def test_zero_hours_left_means_nothing_unplanned_even_without_plans() -> None:
    work = replace(task(1, "8"), allocations=(), remaining_hours=Decimal(0))
    assert _week(work).unallocated_estimate_hours == 0


def test_negative_hours_left_are_rejected() -> None:
    with pytest.raises(WorkloadInputError):
        _week(replace(task(1, "8"), remaining_hours=Decimal(-1)))
