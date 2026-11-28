"""PostgreSQL implementation of :class:`AvailabilityStore`. Every query is workspace-scoped."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from backend.modules.availability.domain.models import (
    DaySchedule,
    Holiday,
    RequestStatus,
    ScheduleChangeRequest,
    TimeOff,
    TimeOffKind,
)
from backend.modules.availability.infrastructure.tables import (
    holidays,
    schedule_change_requests,
    time_off,
    weekly_schedules,
)
from backend.shared.contracts.tenancy import TenantScope


def _days_to_json(days: tuple[DaySchedule, ...]) -> list[dict[str, Any]]:
    return [
        {
            "weekday": d.weekday,
            "task_hours": str(d.task_hours),
            "start": d.start.isoformat() if d.start else None,
            "end": d.end.isoformat() if d.end else None,
        }
        for d in days
    ]


def _days_from_json(raw: list[dict[str, Any]]) -> tuple[DaySchedule, ...]:
    return tuple(
        DaySchedule(
            int(d["weekday"]),
            Decimal(d["task_hours"]),
            time.fromisoformat(d["start"]) if d.get("start") else None,
            time.fromisoformat(d["end"]) if d.get("end") else None,
        )
        for d in raw
    )


def _request(r: Any) -> ScheduleChangeRequest:
    return ScheduleChangeRequest(
        r.id,
        r.membership_id,
        _days_from_json(r.proposed_json),
        RequestStatus(r.status),
        r.requested_by_membership_id,
        r.decided_by_membership_id,
        r.decided_at,
        r.created_at,
    )


def _time_off(r: Any) -> TimeOff:
    return TimeOff(
        r.id,
        r.membership_id,
        r.start_date,
        r.end_date,
        r.hours_per_day,
        TimeOffKind(r.kind),
        RequestStatus(r.status),
        r.requested_by_membership_id,
        r.decided_by_membership_id,
        r.decided_at,
    )


class SqlAvailabilityStore:
    def __init__(self, session: Session) -> None:
        self._s = session

    # ---------- schedules ----------
    def get_schedule(self, scope: TenantScope, membership_id: uuid.UUID) -> tuple[DaySchedule, ...]:
        rows = self._s.execute(
            select(weekly_schedules).where(
                weekly_schedules.c.organization_id == scope.organization_id,
                weekly_schedules.c.membership_id == membership_id,
            )
        ).all()
        by_day = {
            r.weekday: DaySchedule(r.weekday, r.task_hours, r.start_local, r.end_local)
            for r in rows
        }
        return tuple(by_day.get(i, DaySchedule(i, Decimal("0"))) for i in range(7))

    def replace_schedule(
        self, scope: TenantScope, membership_id: uuid.UUID, days: tuple[DaySchedule, ...]
    ) -> None:
        self._s.execute(
            delete(weekly_schedules).where(
                weekly_schedules.c.organization_id == scope.organization_id,
                weekly_schedules.c.membership_id == membership_id,
            )
        )
        self._s.execute(
            insert(weekly_schedules),
            [
                {
                    "id": uuid.uuid4(),
                    "organization_id": scope.organization_id,
                    "membership_id": membership_id,
                    "weekday": d.weekday,
                    "task_hours": d.task_hours,
                    "start_local": d.start,
                    "end_local": d.end,
                }
                for d in days
            ],
        )

    # ---------- schedule change requests ----------
    def list_schedule_requests(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID | None,
        status: RequestStatus | None,
    ) -> list[ScheduleChangeRequest]:
        q = select(schedule_change_requests).where(
            schedule_change_requests.c.organization_id == scope.organization_id
        )
        if membership_id is not None:
            q = q.where(schedule_change_requests.c.membership_id == membership_id)
        if status is not None:
            q = q.where(schedule_change_requests.c.status == status.value)
        rows = self._s.execute(q.order_by(schedule_change_requests.c.created_at.desc())).all()
        return [_request(r) for r in rows]

    def get_schedule_request(
        self, scope: TenantScope, request_id: uuid.UUID
    ) -> ScheduleChangeRequest | None:
        r = self._s.execute(
            select(schedule_change_requests)
            .where(
                schedule_change_requests.c.organization_id == scope.organization_id,
                schedule_change_requests.c.id == request_id,
            )
            .with_for_update()
        ).first()
        return _request(r) if r else None

    def upsert_pending_schedule_request(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID,
        proposed: tuple[DaySchedule, ...],
        requested_by: uuid.UUID,
    ) -> ScheduleChangeRequest:
        stmt = pg_insert(schedule_change_requests).values(
            id=uuid.uuid4(),
            organization_id=scope.organization_id,
            membership_id=membership_id,
            proposed_json=_days_to_json(proposed),
            status=RequestStatus.PENDING.value,
            requested_by_membership_id=requested_by,
        )
        row = self._s.execute(
            stmt.on_conflict_do_update(
                index_elements=["organization_id", "membership_id"],
                index_where=schedule_change_requests.c.status == "pending",
                set_={
                    "proposed_json": stmt.excluded.proposed_json,
                    "created_at": stmt.excluded.created_at,
                },
            ).returning(*schedule_change_requests.c)
        ).one()
        return _request(row)

    def decide_schedule_request(
        self,
        scope: TenantScope,
        request_id: uuid.UUID,
        status: RequestStatus,
        decided_by: uuid.UUID,
        at: datetime,
    ) -> None:
        self._s.execute(
            update(schedule_change_requests)
            .where(
                schedule_change_requests.c.organization_id == scope.organization_id,
                schedule_change_requests.c.id == request_id,
            )
            .values(status=status.value, decided_by_membership_id=decided_by, decided_at=at)
        )

    # ---------- time off ----------
    def list_time_off(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID | None,
        status: RequestStatus | None,
        overlapping: tuple[date, date] | None = None,
    ) -> list[TimeOff]:
        q = select(time_off).where(time_off.c.organization_id == scope.organization_id)
        if membership_id is not None:
            q = q.where(time_off.c.membership_id == membership_id)
        if status is not None:
            q = q.where(time_off.c.status == status.value)
        if overlapping is not None:
            q = q.where(
                time_off.c.start_date <= overlapping[1], time_off.c.end_date >= overlapping[0]
            )
        rows = self._s.execute(q.order_by(time_off.c.start_date, time_off.c.id)).all()
        return [_time_off(r) for r in rows]

    def get_time_off(self, scope: TenantScope, time_off_id: uuid.UUID) -> TimeOff | None:
        r = self._s.execute(
            select(time_off)
            .where(
                time_off.c.organization_id == scope.organization_id, time_off.c.id == time_off_id
            )
            .with_for_update()
        ).first()
        return _time_off(r) if r else None

    def create_time_off(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID,
        start: date,
        end: date,
        hours_per_day: Decimal | None,
        kind: TimeOffKind,
        status: RequestStatus,
        requested_by: uuid.UUID,
        decided_by: uuid.UUID | None,
        decided_at: datetime | None,
    ) -> TimeOff:
        entry_id = uuid.uuid4()
        self._s.execute(
            insert(time_off).values(
                id=entry_id,
                organization_id=scope.organization_id,
                membership_id=membership_id,
                start_date=start,
                end_date=end,
                hours_per_day=hours_per_day,
                kind=kind.value,
                status=status.value,
                requested_by_membership_id=requested_by,
                decided_by_membership_id=decided_by,
                decided_at=decided_at,
            )
        )
        return TimeOff(
            entry_id,
            membership_id,
            start,
            end,
            hours_per_day,
            kind,
            status,
            requested_by,
            decided_by,
            decided_at,
        )

    def set_time_off_status(
        self,
        scope: TenantScope,
        time_off_id: uuid.UUID,
        status: RequestStatus,
        decided_by: uuid.UUID | None,
        at: datetime | None,
    ) -> None:
        self._s.execute(
            update(time_off)
            .where(
                time_off.c.organization_id == scope.organization_id, time_off.c.id == time_off_id
            )
            .values(status=status.value, decided_by_membership_id=decided_by, decided_at=at)
        )

    # ---------- holidays ----------
    def list_holidays(
        self, scope: TenantScope, between: tuple[date, date] | None = None
    ) -> list[Holiday]:
        q = select(holidays).where(holidays.c.organization_id == scope.organization_id)
        if between is not None:
            q = q.where(holidays.c.day >= between[0], holidays.c.day <= between[1])
        return [
            Holiday(r.id, r.day, r.name) for r in self._s.execute(q.order_by(holidays.c.day)).all()
        ]

    def find_holiday(self, scope: TenantScope, day: date) -> Holiday | None:
        r = self._s.execute(
            select(holidays).where(
                holidays.c.organization_id == scope.organization_id, holidays.c.day == day
            )
        ).first()
        return Holiday(r.id, r.day, r.name) if r else None

    def create_holiday(self, scope: TenantScope, day: date, name: str) -> Holiday:
        holiday_id = uuid.uuid4()
        self._s.execute(
            insert(holidays).values(
                id=holiday_id, organization_id=scope.organization_id, day=day, name=name
            )
        )
        return Holiday(holiday_id, day, name)

    def delete_holiday(self, scope: TenantScope, holiday_id: uuid.UUID) -> bool:
        result = self._s.execute(
            delete(holidays).where(
                holidays.c.organization_id == scope.organization_id, holidays.c.id == holiday_id
            )
        )
        return bool(result.rowcount)  # type: ignore[attr-defined]
