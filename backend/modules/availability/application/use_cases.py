"""Availability use cases.

Approval policy (MVP): admins/managers change schedules and record time off directly.
Employees *request* changes to their own schedule or time off; a manager approves or
rejects them. Only approved data affects availability.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from backend.modules.availability.domain.models import (
    DaySchedule,
    Holiday,
    RequestStatus,
    ScheduleChangeRequest,
    TimeOff,
    TimeOffKind,
    ValidationProblemError,
    WeekAvailability,
    compute_week,
    validate_schedule,
    validate_time_off,
    week_start,
)
from backend.modules.availability.ports.store import AvailabilityStore
from backend.modules.organizations.public import Access, Membership, can_manage_people
from backend.shared.contracts.errors import DomainError, ErrorCode


def utcnow() -> datetime:
    return datetime.now(UTC)


def _invalid(problem: ValidationProblemError) -> DomainError:
    return DomainError(
        ErrorCode.VALIDATION_ERROR,
        str(problem),
        {"fields": [{"loc": [problem.field], "message": str(problem)}]},
    )


def _manager_only(access: Access, message: str) -> None:
    if not can_manage_people(access.role):
        raise DomainError(ErrorCode.FORBIDDEN, message)


# ---------- schedules ----------
@dataclass(frozen=True)
class ScheduleOutcome:
    applied: bool
    schedule: tuple[DaySchedule, ...]
    request: ScheduleChangeRequest | None


def set_schedule(
    store: AvailabilityStore, access: Access, target: Membership, days: list[DaySchedule]
) -> ScheduleOutcome:
    try:
        week = validate_schedule(days)
    except ValidationProblemError as exc:
        raise _invalid(exc) from exc
    if can_manage_people(access.role):
        store.replace_schedule(access.scope, target.id, week)
        return ScheduleOutcome(True, week, None)
    request = store.upsert_pending_schedule_request(
        access.scope, target.id, week, access.membership_id
    )
    return ScheduleOutcome(False, store.get_schedule(access.scope, target.id), request)


def decide_schedule_request(
    store: AvailabilityStore,
    access: Access,
    request_id: uuid.UUID,
    approve: bool,
    now: datetime | None = None,
) -> ScheduleChangeRequest:
    _manager_only(access, "Only admins and managers can decide schedule requests")
    request = store.get_schedule_request(access.scope, request_id)
    if request is None:
        raise DomainError(ErrorCode.NOT_FOUND, "Request not found")
    if request.status is not RequestStatus.PENDING:
        raise DomainError(ErrorCode.CONFLICT, f"This request is already {request.status.value}")
    status = RequestStatus.APPROVED if approve else RequestStatus.REJECTED
    at = now or utcnow()
    if approve:
        store.replace_schedule(access.scope, request.membership_id, request.proposed)
    store.decide_schedule_request(access.scope, request.id, status, access.membership_id, at)
    decided = store.get_schedule_request(access.scope, request.id)
    assert decided is not None  # noqa: S101
    return decided


# ---------- time off ----------
def request_time_off(
    store: AvailabilityStore,
    access: Access,
    target: Membership,
    start: date,
    end: date,
    hours_per_day: Decimal | None,
    kind: TimeOffKind,
    now: datetime | None = None,
) -> TimeOff:
    try:
        validate_time_off(start, end, hours_per_day)
    except ValidationProblemError as exc:
        raise _invalid(exc) from exc
    if can_manage_people(access.role):
        return store.create_time_off(
            access.scope,
            target.id,
            start,
            end,
            hours_per_day,
            kind,
            RequestStatus.APPROVED,
            access.membership_id,
            access.membership_id,
            now or utcnow(),
        )
    return store.create_time_off(
        access.scope,
        target.id,
        start,
        end,
        hours_per_day,
        kind,
        RequestStatus.PENDING,
        access.membership_id,
        None,
        None,
    )


def _visible_time_off(store: AvailabilityStore, access: Access, entry_id: uuid.UUID) -> TimeOff:
    entry = store.get_time_off(access.scope, entry_id)
    if entry is None or (
        entry.membership_id != access.membership_id and not can_manage_people(access.role)
    ):
        raise DomainError(ErrorCode.NOT_FOUND, "Time off not found")
    return entry


def decide_time_off(
    store: AvailabilityStore,
    access: Access,
    entry_id: uuid.UUID,
    approve: bool,
    now: datetime | None = None,
) -> TimeOff:
    entry = _visible_time_off(store, access, entry_id)
    _manager_only(access, "Only admins and managers can approve time off")
    if entry.status is not RequestStatus.PENDING:
        raise DomainError(ErrorCode.CONFLICT, f"This request is already {entry.status.value}")
    status = RequestStatus.APPROVED if approve else RequestStatus.REJECTED
    store.set_time_off_status(access.scope, entry.id, status, access.membership_id, now or utcnow())
    return _visible_time_off(store, access, entry.id)


def cancel_time_off(store: AvailabilityStore, access: Access, entry_id: uuid.UUID) -> None:
    entry = _visible_time_off(store, access, entry_id)
    if entry.status in (RequestStatus.CANCELLED, RequestStatus.REJECTED):
        raise DomainError(ErrorCode.CONFLICT, f"This entry is already {entry.status.value}")
    if not can_manage_people(access.role) and entry.status is not RequestStatus.PENDING:
        raise DomainError(
            ErrorCode.FORBIDDEN, "Approved time off can only be cancelled by an admin or manager"
        )
    store.set_time_off_status(access.scope, entry.id, RequestStatus.CANCELLED, None, None)


# ---------- holidays ----------
def add_holiday(store: AvailabilityStore, access: Access, day: date, name: str) -> Holiday:
    _manager_only(access, "Only admins and managers can manage holidays")
    clean = " ".join(name.split())
    if not clean or len(clean) > 120:
        raise DomainError(
            ErrorCode.VALIDATION_ERROR,
            "Holiday name must be 1-120 characters",
            {"fields": [{"loc": ["name"], "message": "Holiday name must be 1-120 characters"}]},
        )
    if store.find_holiday(access.scope, day) is not None:
        raise DomainError(ErrorCode.CONFLICT, "There is already a holiday on this date")
    return store.create_holiday(access.scope, day, clean)


def remove_holiday(store: AvailabilityStore, access: Access, holiday_id: uuid.UUID) -> None:
    _manager_only(access, "Only admins and managers can manage holidays")
    if not store.delete_holiday(access.scope, holiday_id):
        raise DomainError(ErrorCode.NOT_FOUND, "Holiday not found")


# ---------- weekly availability ----------
def availability_for_week(
    store: AvailabilityStore, access: Access, target: Membership, day: date
) -> WeekAvailability:
    start = week_start(day)
    end = start + timedelta(days=6)
    return compute_week(
        start,
        store.get_schedule(access.scope, target.id),
        store.list_time_off(access.scope, target.id, RequestStatus.APPROVED, (start, end)),
        store.list_holidays(access.scope, (start, end)),
    )
