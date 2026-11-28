"""Batch availability projection; no private leave details leave this module."""

from collections import defaultdict
from datetime import date, timedelta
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
