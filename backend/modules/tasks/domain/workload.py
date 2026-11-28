"""Minimal task-owned read contract for recorded workload."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class PlannedTask:
    id: UUID
    membership_id: UUID | None
    estimate_hours: Decimal | None
    allocations: tuple[tuple[date, Decimal], ...]
    remaining_hours: Decimal | None = None
