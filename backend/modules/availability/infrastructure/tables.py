"""Tables owned by the availability module."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Numeric,
    SmallInteger,
    String,
    Table,
    Time,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

from backend.shared.infrastructure.columns import (
    id_column,
    organization_id_column,
    timestamp_columns,
)
from backend.shared.infrastructure.db import metadata


def _member_fk(
    table: str, column: str = "membership_id", ondelete: str | None = None
) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["organization_id", column],
        ["memberships.organization_id", "memberships.id"],
        name=f"fk_{table}_{column}_same_org",
        ondelete=ondelete,
    )


STATUS_CHECK = "status IN ('pending', 'approved', 'rejected', 'cancelled')"

# Default weekly pattern: one row per weekday with task-available hours.
weekly_schedules = Table(
    "weekly_schedules",
    metadata,
    id_column(),
    organization_id_column(),
    Column("membership_id", Uuid(as_uuid=True), nullable=False),
    Column("weekday", SmallInteger, nullable=False),
    Column("task_hours", Numeric(4, 2), nullable=False),
    Column("start_local", Time, nullable=True),
    Column("end_local", Time, nullable=True),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "membership_id", "weekday"),
    CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday_valid"),
    CheckConstraint("task_hours >= 0 AND task_hours <= 24", name="task_hours_range"),
    CheckConstraint(
        "(start_local IS NULL) = (end_local IS NULL) "
        "AND (end_local IS NULL OR end_local > start_local)",
        name="times_valid",
    ),
    _member_fk("weekly_schedules", ondelete="CASCADE"),
)

# Employee-proposed schedule changes awaiting a manager decision.
schedule_change_requests = Table(
    "schedule_change_requests",
    metadata,
    id_column(),
    organization_id_column(),
    Column("membership_id", Uuid(as_uuid=True), nullable=False),
    Column("proposed_json", JSONB, nullable=False),
    Column("status", String(16), nullable=False),
    Column("requested_by_membership_id", Uuid(as_uuid=True), nullable=False),
    Column("decided_by_membership_id", Uuid(as_uuid=True), nullable=True),
    Column("decided_at", DateTime(timezone=True), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint(STATUS_CHECK, name="status_valid"),
    _member_fk("schedule_change_requests", ondelete="CASCADE"),
    _member_fk("schedule_change_requests", "requested_by_membership_id", ondelete="CASCADE"),
    _member_fk("schedule_change_requests", "decided_by_membership_id"),
)
Index(
    "uq_schedule_requests_one_pending",
    schedule_change_requests.c.organization_id,
    schedule_change_requests.c.membership_id,
    unique=True,
    postgresql_where=schedule_change_requests.c.status == "pending",
)

# Time off as local-date ranges. Only the category is stored — never a free-text reason.
time_off = Table(
    "time_off",
    metadata,
    id_column(),
    organization_id_column(),
    Column("membership_id", Uuid(as_uuid=True), nullable=False),
    Column("start_date", Date, nullable=False),
    Column("end_date", Date, nullable=False),
    Column("hours_per_day", Numeric(4, 2), nullable=True),
    Column("kind", String(16), nullable=False),
    Column("status", String(16), nullable=False),
    Column("requested_by_membership_id", Uuid(as_uuid=True), nullable=False),
    Column("decided_by_membership_id", Uuid(as_uuid=True), nullable=True),
    Column("decided_at", DateTime(timezone=True), nullable=True),
    *timestamp_columns(),
    CheckConstraint("end_date >= start_date", name="dates_ordered"),
    CheckConstraint(
        "hours_per_day IS NULL OR (hours_per_day > 0 AND hours_per_day <= 24)",
        name="hours_range",
    ),
    CheckConstraint("kind IN ('leave', 'holiday', 'training', 'other')", name="kind_valid"),
    CheckConstraint(STATUS_CHECK, name="status_valid"),
    _member_fk("time_off", ondelete="CASCADE"),
    _member_fk("time_off", "requested_by_membership_id", ondelete="CASCADE"),
    _member_fk("time_off", "decided_by_membership_id"),
)
Index(
    "ix_time_off_org_member_dates",
    time_off.c.organization_id,
    time_off.c.membership_id,
    time_off.c.start_date,
)

# Workspace-wide non-working days.
holidays = Table(
    "holidays",
    metadata,
    id_column(),
    organization_id_column(),
    Column("day", Date, nullable=False),
    Column("name", String(120), nullable=False),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "day"),
    CheckConstraint("length(btrim(name)) > 0", name="name_not_blank"),
)
