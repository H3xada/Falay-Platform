"""Acceptance (MVP §2): leave reduces available hours; capacity never goes negative."""

import uuid
from datetime import date, time
from decimal import Decimal as D  # noqa: N817 - terse test literals

import pytest

from backend.modules.availability.domain.models import (
    DaySchedule,
    Holiday,
    RequestStatus,
    TimeOff,
    TimeOffKind,
    ValidationProblemError,
    compute_week,
    validate_schedule,
    validate_time_off,
    week_start,
)

MON = date(2026, 11, 30)  # a Monday
ME = uuid.uuid4()
WEEKDAYS_7H = validate_schedule([DaySchedule(i, D("7")) for i in range(5)])  # 35h, weekends 0


def off(
    start: date,
    end: date,
    hours: str | None = None,
    status: RequestStatus = RequestStatus.APPROVED,
) -> TimeOff:
    return TimeOff(
        uuid.uuid4(), ME, start, end, D(hours) if hours else None, TimeOffKind.LEAVE, status, ME
    )


def test_plain_week_sums_schedule() -> None:
    week = compute_week(date(2026, 12, 3), WEEKDAYS_7H, [], [])  # any day in the week
    assert week.week_start == MON
    assert (week.scheduled_hours, week.unavailable_hours, week.available_hours) == (
        D(35),
        D(0),
        D(35),
    )
    assert [d.available_hours for d in week.days] == [7, 7, 7, 7, 7, 0, 0]


def test_full_and_partial_leave_reduce_available_hours() -> None:
    week = compute_week(
        MON,
        WEEKDAYS_7H,
        [off(MON, date(2026, 12, 1)), off(date(2026, 12, 2), date(2026, 12, 2), "3.5")],
        [],
    )
    assert [d.available_hours for d in week.days[:3]] == [0, 0, D("3.5")]
    assert week.available_hours == D("17.5")
    assert week.unavailable_hours == D("17.5")


def test_capacity_never_negative_when_leave_exceeds_schedule() -> None:
    entries = [off(MON, MON, "6"), off(MON, MON, "5")]  # 11h off on a 7h day
    day = compute_week(MON, WEEKDAYS_7H, entries, []).days[0]
    assert (day.scheduled_hours, day.unavailable_hours, day.available_hours) == (D(7), D(7), D(0))
    weekend = compute_week(MON, WEEKDAYS_7H, [off(date(2026, 12, 5), date(2026, 12, 5), "4")], [])
    assert weekend.days[5].available_hours == 0 and weekend.days[5].unavailable_hours == 0


def test_only_approved_time_off_counts() -> None:
    for status in (RequestStatus.PENDING, RequestStatus.REJECTED, RequestStatus.CANCELLED):
        assert (
            compute_week(MON, WEEKDAYS_7H, [off(MON, MON, status=status)], []).available_hours == 35
        )


def test_holidays_remove_the_whole_day() -> None:
    week = compute_week(
        MON, WEEKDAYS_7H, [], [Holiday(uuid.uuid4(), date(2026, 12, 2), "National Day")]
    )
    assert week.days[2].available_hours == 0
    assert week.days[2].notes == ("Holiday: National Day",)
    assert week.available_hours == 28


def test_leave_spanning_week_boundary_counts_only_inside_the_week() -> None:
    entry = off(date(2026, 11, 26), date(2026, 12, 1))  # Thu..Tue next week
    assert compute_week(MON, WEEKDAYS_7H, [entry], []).available_hours == 21
    assert compute_week(date(2026, 11, 23), WEEKDAYS_7H, [entry], []).available_hours == 21


def test_week_start_is_monday() -> None:
    assert week_start(date(2026, 12, 6)) == MON  # Sunday belongs to the week starting Monday


def test_same_inputs_same_result() -> None:
    entries = [off(MON, MON, "2")]
    assert compute_week(MON, WEEKDAYS_7H, entries, []) == compute_week(
        MON, WEEKDAYS_7H, entries, []
    )


# ---------- validation ----------
def test_schedule_fills_missing_days_with_zero() -> None:
    week = validate_schedule([DaySchedule(2, D("6"))])
    assert [d.task_hours for d in week] == [0, 0, 6, 0, 0, 0, 0]


@pytest.mark.parametrize(
    ("days", "field"),
    [
        ([DaySchedule(7, D(1))], "weekday"),
        ([DaySchedule(1, D(1)), DaySchedule(1, D(2))], "weekday"),
        ([DaySchedule(0, D(-1))], "task_hours"),
        ([DaySchedule(0, D(25))], "task_hours"),
        ([DaySchedule(0, D("1.234"))], "task_hours"),
        ([DaySchedule(0, D(1), time(9), None)], "start"),
        ([DaySchedule(0, D(1), time(17), time(9))], "end"),
        ([DaySchedule(0, D(9), time(9), time(17))], "task_hours"),  # 9h tasks in an 8h day
    ],
)
def test_schedule_validation(days: list[DaySchedule], field: str) -> None:
    with pytest.raises(ValidationProblemError) as exc:
        validate_schedule(days)
    assert exc.value.field == field


def test_task_hours_may_be_less_than_working_hours() -> None:
    validate_schedule([DaySchedule(0, D("5.5"), time(9), time(17))])


@pytest.mark.parametrize(
    ("start", "end", "hours", "field"),
    [
        (date(2026, 12, 2), date(2026, 12, 1), None, "end_date"),
        (date(2026, 1, 1), date(2027, 1, 2), None, "end_date"),
        (MON, MON, D(0), "hours_per_day"),
        (MON, MON, D(25), "hours_per_day"),
    ],
)
def test_time_off_validation(start: date, end: date, hours: D | None, field: str) -> None:
    with pytest.raises(ValidationProblemError) as exc:
        validate_time_off(start, end, hours)
    assert exc.value.field == field


def test_notes_show_hours_without_trailing_zeros() -> None:
    day = compute_week(MON, WEEKDAYS_7H, [off(MON, MON, "3.00"), off(MON, MON, "1.50")], []).days[0]
    assert day.notes == ("Time off (leave), 3h", "Time off (leave), 1.5h")
