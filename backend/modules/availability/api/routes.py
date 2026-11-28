"""Schedules, time off, holidays and weekly availability routes (workspace-scoped)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import BaseModel, Field

from backend.modules.availability.application import use_cases
from backend.modules.availability.domain.models import (
    DaySchedule,
    RequestStatus,
    ScheduleChangeRequest,
    TimeOff,
    TimeOffKind,
)
from backend.modules.availability.infrastructure.sql_store import SqlAvailabilityStore
from backend.modules.organizations.public import (
    OrgAccess,
    OrgStoreDep,
    can_manage_people,
    require_people_manager,
    require_person_access,
)
from backend.shared.contracts.tenancy import TenantScope
from backend.shared.infrastructure.web import DbSession

router = APIRouter(prefix="/organizations/{org_id}", tags=["availability"])


def get_store(db: DbSession) -> SqlAvailabilityStore:
    return SqlAvailabilityStore(db)


StoreDep = Annotated[SqlAvailabilityStore, Depends(get_store)]
Hours = Annotated[Decimal, Field(ge=0, le=24, max_digits=4, decimal_places=2)]


# ---------- schemas ----------
class DayIn(BaseModel):
    weekday: int = Field(ge=0, le=6, description="0 = Monday … 6 = Sunday")
    task_hours: Hours
    start: time | None = None
    end: time | None = None


class DayOut(BaseModel):
    weekday: int
    task_hours: float
    start: time | None
    end: time | None


class ScheduleIn(BaseModel):
    days: list[DayIn] = Field(max_length=7)


class ScheduleRequestOut(BaseModel):
    id: uuid.UUID
    membership_id: uuid.UUID
    proposed: list[DayOut]
    status: RequestStatus
    requested_by: uuid.UUID
    decided_by: uuid.UUID | None
    decided_at: datetime | None
    created_at: datetime


class ScheduleOut(BaseModel):
    membership_id: uuid.UUID
    days: list[DayOut]
    applied: bool = Field(description="False when the change was submitted for approval")
    pending_request: ScheduleRequestOut | None


class DecisionIn(BaseModel):
    approve: bool


class TimeOffIn(BaseModel):
    membership_id: uuid.UUID
    start_date: date
    end_date: date
    hours_per_day: Hours | None = Field(default=None, description="Empty = full days")
    kind: TimeOffKind = TimeOffKind.LEAVE


class TimeOffOut(BaseModel):
    id: uuid.UUID
    membership_id: uuid.UUID
    start_date: date
    end_date: date
    hours_per_day: float | None
    kind: TimeOffKind
    status: RequestStatus
    requested_by: uuid.UUID
    decided_by: uuid.UUID | None
    decided_at: datetime | None


class HolidayIn(BaseModel):
    day: date
    name: str = Field(min_length=1, max_length=200)


class HolidayOut(BaseModel):
    id: uuid.UUID
    day: date
    name: str


class DayAvailabilityOut(BaseModel):
    day: date
    scheduled_hours: float
    unavailable_hours: float
    available_hours: float
    notes: list[str]


class WeekAvailabilityOut(BaseModel):
    membership_id: uuid.UUID
    week_start: date
    scheduled_hours: float
    unavailable_hours: float
    available_hours: float
    days: list[DayAvailabilityOut]


# ---------- mapping ----------
def _day_out(d: DaySchedule) -> DayOut:
    return DayOut(weekday=d.weekday, task_hours=float(d.task_hours), start=d.start, end=d.end)


def _request_out(r: ScheduleChangeRequest) -> ScheduleRequestOut:
    return ScheduleRequestOut(
        id=r.id,
        membership_id=r.membership_id,
        proposed=[_day_out(d) for d in r.proposed],
        status=r.status,
        requested_by=r.requested_by,
        decided_by=r.decided_by,
        decided_at=r.decided_at,
        created_at=r.created_at,
    )


def _time_off_out(t: TimeOff) -> TimeOffOut:
    return TimeOffOut(
        id=t.id,
        membership_id=t.membership_id,
        start_date=t.start_date,
        end_date=t.end_date,
        hours_per_day=float(t.hours_per_day) if t.hours_per_day is not None else None,
        kind=t.kind,
        status=t.status,
        requested_by=t.requested_by,
        decided_by=t.decided_by,
        decided_at=t.decided_at,
    )


def _schedule_out(
    store: SqlAvailabilityStore,
    access_scope: TenantScope,
    membership_id: uuid.UUID,
    applied: bool = True,
) -> ScheduleOut:
    pending = store.list_schedule_requests(access_scope, membership_id, RequestStatus.PENDING)
    return ScheduleOut(
        membership_id=membership_id,
        days=[_day_out(d) for d in store.get_schedule(access_scope, membership_id)],
        applied=applied,
        pending_request=_request_out(pending[0]) if pending else None,
    )


# ---------- schedules ----------
@router.get(
    "/people/{membership_id}/schedule", response_model=ScheduleOut, operation_id="getSchedule"
)
def get_schedule(
    membership_id: uuid.UUID, access: OrgAccess, org_store: OrgStoreDep, store: StoreDep
) -> ScheduleOut:
    target = require_person_access(org_store, access, membership_id)
    return _schedule_out(store, access.scope, target.id)


@router.put(
    "/people/{membership_id}/schedule",
    response_model=ScheduleOut,
    operation_id="setSchedule",
    responses={202: {"model": ScheduleOut, "description": "Submitted for manager approval"}},
)
def set_schedule(
    membership_id: uuid.UUID,
    body: ScheduleIn,
    response: Response,
    access: OrgAccess,
    org_store: OrgStoreDep,
    store: StoreDep,
    db: DbSession,
) -> ScheduleOut:
    target = require_person_access(org_store, access, membership_id)
    outcome = use_cases.set_schedule(
        store,
        access,
        target,
        [DaySchedule(d.weekday, d.task_hours, d.start, d.end) for d in body.days],
    )
    db.commit()
    if not outcome.applied:
        response.status_code = status.HTTP_202_ACCEPTED
    return _schedule_out(store, access.scope, target.id, outcome.applied)


@router.get(
    "/schedule-requests",
    response_model=list[ScheduleRequestOut],
    operation_id="listScheduleRequests",
)
def list_schedule_requests(
    access: OrgAccess,
    store: StoreDep,
    status_filter: Annotated[RequestStatus | None, Query(alias="status")] = None,
) -> list[ScheduleRequestOut]:
    only = None if can_manage_people(access.role) else access.membership_id
    return [
        _request_out(r) for r in store.list_schedule_requests(access.scope, only, status_filter)
    ]


@router.post(
    "/schedule-requests/{request_id}/decision",
    response_model=ScheduleRequestOut,
    operation_id="decideScheduleRequest",
)
def decide_schedule_request(
    request_id: uuid.UUID, body: DecisionIn, access: OrgAccess, store: StoreDep, db: DbSession
) -> ScheduleRequestOut:
    require_people_manager(access)
    decided = use_cases.decide_schedule_request(store, access, request_id, body.approve)
    db.commit()
    return _request_out(decided)


# ---------- time off ----------
@router.get("/time-off", response_model=list[TimeOffOut], operation_id="listTimeOff")
def list_time_off(
    access: OrgAccess,
    store: StoreDep,
    membership_id: uuid.UUID | None = None,
    status_filter: Annotated[RequestStatus | None, Query(alias="status")] = None,
) -> list[TimeOffOut]:
    # Employees only ever see their own entries, whatever they ask for.
    who = membership_id if can_manage_people(access.role) else access.membership_id
    return [_time_off_out(t) for t in store.list_time_off(access.scope, who, status_filter)]


@router.post(
    "/time-off",
    status_code=status.HTTP_201_CREATED,
    response_model=TimeOffOut,
    operation_id="createTimeOff",
)
def create_time_off(
    body: TimeOffIn, access: OrgAccess, org_store: OrgStoreDep, store: StoreDep, db: DbSession
) -> TimeOffOut:
    target = require_person_access(org_store, access, body.membership_id)
    entry = use_cases.request_time_off(
        store, access, target, body.start_date, body.end_date, body.hours_per_day, body.kind
    )
    db.commit()
    return _time_off_out(entry)


@router.post(
    "/time-off/{entry_id}/decision", response_model=TimeOffOut, operation_id="decideTimeOff"
)
def decide_time_off(
    entry_id: uuid.UUID, body: DecisionIn, access: OrgAccess, store: StoreDep, db: DbSession
) -> TimeOffOut:
    entry = use_cases.decide_time_off(store, access, entry_id, body.approve)
    db.commit()
    return _time_off_out(entry)


@router.delete(
    "/time-off/{entry_id}", status_code=status.HTTP_204_NO_CONTENT, operation_id="cancelTimeOff"
)
def cancel_time_off(
    entry_id: uuid.UUID, access: OrgAccess, store: StoreDep, db: DbSession
) -> Response:
    use_cases.cancel_time_off(store, access, entry_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- holidays ----------
@router.get("/holidays", response_model=list[HolidayOut], operation_id="listHolidays")
def list_holidays(access: OrgAccess, store: StoreDep) -> list[HolidayOut]:
    return [HolidayOut(id=h.id, day=h.day, name=h.name) for h in store.list_holidays(access.scope)]


@router.post(
    "/holidays",
    status_code=status.HTTP_201_CREATED,
    response_model=HolidayOut,
    operation_id="createHoliday",
)
def create_holiday(
    body: HolidayIn, access: OrgAccess, store: StoreDep, db: DbSession
) -> HolidayOut:
    h = use_cases.add_holiday(store, access, body.day, body.name)
    db.commit()
    return HolidayOut(id=h.id, day=h.day, name=h.name)


@router.delete(
    "/holidays/{holiday_id}", status_code=status.HTTP_204_NO_CONTENT, operation_id="deleteHoliday"
)
def delete_holiday(
    holiday_id: uuid.UUID, access: OrgAccess, store: StoreDep, db: DbSession
) -> Response:
    use_cases.remove_holiday(store, access, holiday_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- weekly availability ----------
@router.get(
    "/people/{membership_id}/availability",
    response_model=WeekAvailabilityOut,
    operation_id="getWeekAvailability",
)
def get_week_availability(
    membership_id: uuid.UUID,
    access: OrgAccess,
    org_store: OrgStoreDep,
    store: StoreDep,
    week: Annotated[date, Query(description="Any date in the week (weeks start Monday)")],
) -> WeekAvailabilityOut:
    target = require_person_access(org_store, access, membership_id)
    result = use_cases.availability_for_week(store, access, target, week)
    return WeekAvailabilityOut(
        membership_id=target.id,
        week_start=result.week_start,
        scheduled_hours=float(result.scheduled_hours),
        unavailable_hours=float(result.unavailable_hours),
        available_hours=float(result.available_hours),
        days=[
            DayAvailabilityOut(
                day=d.day,
                scheduled_hours=float(d.scheduled_hours),
                unavailable_hours=float(d.unavailable_hours),
                available_hours=float(d.available_hours),
                notes=list(d.notes),
            )
            for d in result.days
        ],
    )
