"""Batch availability projection; no private leave details leave this module."""

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.availability.domain.models import DaySchedule, compute_week
from backend.modules.availability.infrastructure.sql_store import SqlAvailabilityStore, _time_off
from backend.modules.availability.infrastructure.tables import time_off, weekly_schedules
from backend.shared.contracts.tenancy import TenantScope


def read_available_hours(
    db: Session, scope: TenantScope, member_ids: set[UUID], start: date
) -> dict[UUID, Decimal | None]:
    schedules: dict[UUID, list[DaySchedule]] = defaultdict(list)
    for r in db.execute(
        select(weekly_schedules).where(
            weekly_schedules.c.organization_id == scope.organization_id,
            weekly_schedules.c.membership_id.in_(member_ids),
        )
    ):
        schedules[r.membership_id].append(DaySchedule(r.weekday, r.task_hours))
    end = start + timedelta(days=6)
    leave = [
        _time_off(r)
        for r in db.execute(
            select(time_off).where(
                time_off.c.organization_id == scope.organization_id,
                time_off.c.membership_id.in_(member_ids),
                time_off.c.status == "approved",
                time_off.c.start_date <= end,
                time_off.c.end_date >= start,
            )
        )
    ]
    holidays = SqlAvailabilityStore(db).list_holidays(scope, (start, end))
    # Schedule writes store all seven days. Partial/absent records are unknown.
    return {
        member: compute_week(
            start,
            tuple(schedules[member]),
            [t for t in leave if t.membership_id == member],
            holidays,
        ).available_hours
        if len(schedules[member]) == 7
        else None
        for member in member_ids
    }


def read_usual_working_hours(
    db: Session, scope: TenantScope, member_ids: set[UUID]
) -> dict[UUID, Decimal | None]:
    """Weekly sum of optional working times; context only, never capacity (ADR-019).

    Unknown (None) unless all seven days exist and every day with task hours has times.
    """
    days: dict[UUID, list[tuple[Decimal, Decimal | None]]] = defaultdict(list)
    for r in db.execute(
        select(weekly_schedules).where(
            weekly_schedules.c.organization_id == scope.organization_id,
            weekly_schedules.c.membership_id.in_(member_ids),
        )
    ):
        span = None
        if r.start_local is not None and r.end_local is not None:
            delta = datetime.combine(date.min, r.end_local) - datetime.combine(
                date.min, r.start_local
            )
            span = Decimal(delta.seconds) / Decimal(3600)
        days[r.membership_id].append((r.task_hours, span))
    result: dict[UUID, Decimal | None] = {}
    for member in member_ids:
        rows = days[member]
        known = len(rows) == 7 and all(span is not None for hours, span in rows if hours > 0)
        result[member] = (
            sum((span or Decimal(0) for _, span in rows), Decimal(0)).quantize(Decimal("0.01"))
            if known and any(span is not None for _, span in rows)
            else None
        )
    return result
