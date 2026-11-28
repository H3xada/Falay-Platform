"""Schedules, time off, holidays and the weekly availability calculation (pure).

Task-available hours are what a person can realistically spend on planned tasks in a
day; they are entered separately from working hours and are never derived from them.
All dates are *local dates in the workspace timezone*; weeks start on Monday (ISO).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from enum import StrEnum

ZERO = Decimal("0")
MAX_DAY_HOURS = Decimal("24")
MAX_TIME_OFF_DAYS = 366


class TimeOffKind(StrEnum):
    LEAVE = "leave"
    HOLIDAY = "holiday"
    TRAINING = "training"
    OTHER = "other"


class RequestStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class ValidationProblemError(ValueError):
    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field


@dataclass(frozen=True)
class DaySchedule:
    weekday: int  # 0 = Monday … 6 = Sunday
    task_hours: Decimal
    start: time | None = None
    end: time | None = None


@dataclass(frozen=True)
class TimeOff:
    id: uuid.UUID
    membership_id: uuid.UUID
    start_date: date
    end_date: date
    hours_per_day: Decimal | None  # None = full day
    kind: TimeOffKind
    status: RequestStatus
    requested_by: uuid.UUID
    decided_by: uuid.UUID | None = None
    decided_at: datetime | None = None

    def covers(self, day: date) -> bool:
        return self.start_date <= day <= self.end_date


@dataclass(frozen=True)
class Holiday:
    id: uuid.UUID
    day: date
    name: str


@dataclass(frozen=True)
class ScheduleChangeRequest:
    id: uuid.UUID
    membership_id: uuid.UUID
    proposed: tuple[DaySchedule, ...]
    status: RequestStatus
    requested_by: uuid.UUID
    decided_by: uuid.UUID | None
    decided_at: datetime | None
    created_at: datetime


# ---------- validation ----------
def _hours(value: Decimal, field: str) -> Decimal:
    if value < ZERO or value > MAX_DAY_HOURS:
        raise ValidationProblemError(field, "Hours must be between 0 and 24")
    if value != value.quantize(Decimal("0.01")):
        raise ValidationProblemError(field, "Use at most two decimal places")
    return value


def validate_schedule(days: list[DaySchedule]) -> tuple[DaySchedule, ...]:
    """A full week: weekdays 0-6 at most once each; missing days mean 0 task hours."""
    seen: set[int] = set()
    for d in days:
        if d.weekday < 0 or d.weekday > 6:
            raise ValidationProblemError("weekday", "Weekday must be 0 (Monday) to 6 (Sunday)")
        if d.weekday in seen:
            raise ValidationProblemError("weekday", "Each weekday may appear only once")
        seen.add(d.weekday)
        _hours(d.task_hours, "task_hours")
        if (d.start is None) != (d.end is None):
            raise ValidationProblemError("start", "Give both a start and an end time, or neither")
        if d.start is not None and d.end is not None:
            if d.end <= d.start:
                raise ValidationProblemError("end", "End time must be after start time")
            span = Decimal(
                (datetime.combine(date.min, d.end) - datetime.combine(date.min, d.start)).seconds
            ) / Decimal(3600)
            if d.task_hours > span:
                raise ValidationProblemError(
                    "task_hours", "Task hours cannot exceed the working time for that day"
                )
    by_day = {d.weekday: d for d in days}
    return tuple(by_day.get(i, DaySchedule(i, ZERO)) for i in range(7))


def validate_time_off(start: date, end: date, hours_per_day: Decimal | None) -> None:
    if end < start:
        raise ValidationProblemError("end_date", "End date cannot be before start date")
    if (end - start).days + 1 > MAX_TIME_OFF_DAYS:
        raise ValidationProblemError("end_date", "Time off can span at most one year per entry")
    if hours_per_day is not None:
        if hours_per_day <= ZERO:
            raise ValidationProblemError(
                "hours_per_day", "Use a positive number of hours, or leave empty for full days"
            )
        _hours(hours_per_day, "hours_per_day")


def _fmt_hours(hours: Decimal) -> str:
    """3.00 -> '3', 3.50 -> '3.5' (no exponent notation)."""
    return format(hours.normalize(), "f")


def week_start(any_day: date) -> date:
    return any_day - timedelta(days=any_day.weekday())


# ---------- weekly availability ----------
@dataclass(frozen=True)
class DayAvailability:
    day: date
    scheduled_hours: Decimal
    unavailable_hours: Decimal
    available_hours: Decimal
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class WeekAvailability:
    week_start: date
    days: tuple[DayAvailability, ...]
    scheduled_hours: Decimal = field(init=False)
    unavailable_hours: Decimal = field(init=False)
    available_hours: Decimal = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "scheduled_hours", sum((d.scheduled_hours for d in self.days), ZERO)
        )
        object.__setattr__(
            self, "unavailable_hours", sum((d.unavailable_hours for d in self.days), ZERO)
        )
        object.__setattr__(
            self, "available_hours", sum((d.available_hours for d in self.days), ZERO)
        )


def compute_week(
    any_day_in_week: date,
    schedule: tuple[DaySchedule, ...],
    time_off: list[TimeOff],
    holidays: list[Holiday],
) -> WeekAvailability:
    """Deterministic task-available hours per day for one week.

    - Only APPROVED time off counts. Pending requests are shown elsewhere, never applied.
    - Holidays and full-day time off remove the whole day's scheduled task hours.
    - Partial time off removes up to its hours; overlapping entries add up.
    - Unavailable hours are capped at the scheduled hours, so available hours are
      never negative (``available = max(0, scheduled - unavailable)``).
    """
    start = week_start(any_day_in_week)
    hours_by_weekday = {d.weekday: d.task_hours for d in schedule}
    holiday_by_day = {h.day: h for h in holidays}
    approved = [t for t in time_off if t.status is RequestStatus.APPROVED]
    days: list[DayAvailability] = []
    for offset in range(7):
        day = start + timedelta(days=offset)
        scheduled = hours_by_weekday.get(day.weekday(), ZERO)
        notes: list[str] = []
        requested_off = ZERO
        full_day = False
        if day in holiday_by_day:
            full_day = True
            notes.append(f"Holiday: {holiday_by_day[day].name}")
        for entry in approved:
            if entry.covers(day):
                if entry.hours_per_day is None:
                    full_day = True
                    notes.append(f"Time off ({entry.kind.value}), full day")
                else:
                    requested_off += entry.hours_per_day
                    notes.append(
                        f"Time off ({entry.kind.value}), {_fmt_hours(entry.hours_per_day)}h"
                    )
        unavailable = scheduled if full_day else min(scheduled, requested_off)
        days.append(
            DayAvailability(
                day, scheduled, unavailable, max(ZERO, scheduled - unavailable), tuple(notes)
            )
        )
    return WeekAvailability(start, tuple(days))
