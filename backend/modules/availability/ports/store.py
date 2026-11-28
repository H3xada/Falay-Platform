"""Persistence port for schedules, schedule requests, time off and holidays."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol

from backend.modules.availability.domain.models import (
    DaySchedule,
    Holiday,
    RequestStatus,
    ScheduleChangeRequest,
    TimeOff,
    TimeOffKind,
)
from backend.shared.contracts.tenancy import TenantScope


class AvailabilityStore(Protocol):
    def get_schedule(
        self, scope: TenantScope, membership_id: uuid.UUID
    ) -> tuple[DaySchedule, ...]: ...

    def replace_schedule(
        self, scope: TenantScope, membership_id: uuid.UUID, days: tuple[DaySchedule, ...]
    ) -> None: ...

    def list_schedule_requests(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID | None,
        status: RequestStatus | None,
    ) -> list[ScheduleChangeRequest]: ...

    def get_schedule_request(
        self, scope: TenantScope, request_id: uuid.UUID
    ) -> ScheduleChangeRequest | None: ...

    def upsert_pending_schedule_request(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID,
        proposed: tuple[DaySchedule, ...],
        requested_by: uuid.UUID,
    ) -> ScheduleChangeRequest: ...

    def decide_schedule_request(
        self,
        scope: TenantScope,
        request_id: uuid.UUID,
        status: RequestStatus,
        decided_by: uuid.UUID,
        at: datetime,
    ) -> None: ...

    def list_time_off(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID | None,
        status: RequestStatus | None,
        overlapping: tuple[date, date] | None = None,
    ) -> list[TimeOff]: ...

    def get_time_off(self, scope: TenantScope, time_off_id: uuid.UUID) -> TimeOff | None: ...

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
    ) -> TimeOff: ...

    def set_time_off_status(
        self,
        scope: TenantScope,
        time_off_id: uuid.UUID,
        status: RequestStatus,
        decided_by: uuid.UUID | None,
        at: datetime | None,
    ) -> None: ...

    def list_holidays(
        self, scope: TenantScope, between: tuple[date, date] | None = None
    ) -> list[Holiday]: ...

    def find_holiday(self, scope: TenantScope, day: date) -> Holiday | None: ...

    def create_holiday(self, scope: TenantScope, day: date, name: str) -> Holiday: ...

    def delete_holiday(self, scope: TenantScope, holiday_id: uuid.UUID) -> bool: ...
