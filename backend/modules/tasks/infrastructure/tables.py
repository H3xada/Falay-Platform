"""Task-owned data. Assignment rows are reserved for future approval use cases."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)

from backend.shared.infrastructure.columns import (
    id_column,
    organization_id_column,
    timestamp_columns,
)
from backend.shared.infrastructure.db import metadata

tasks = Table(
    "tasks",
    metadata,
    id_column(),
    organization_id_column(),
    Column("title", String(300), nullable=False),
    Column("description", Text, nullable=False),
    Column("priority", String(16), nullable=False),
    Column("status", String(16), nullable=False),
    Column("effort_estimate_hours", Numeric(9, 2)),
    # Latest reported hours left; provenance is server-set (ADR-018).
    Column("remaining_hours", Numeric(9, 2)),
    Column("remaining_updated_at", DateTime(timezone=True)),
    Column("remaining_updated_by", Uuid),
    Column("start_at", DateTime(timezone=True)),
    Column("due_at", DateTime(timezone=True)),
    Column("team_id", Uuid),
    Column("version", Integer, nullable=False),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "id"),
    CheckConstraint("length(btrim(title)) > 0", name="title_not_blank"),
    CheckConstraint("priority IN ('low','normal','high','urgent')", name="priority_valid"),
    CheckConstraint(
        "status IN ('backlog','to_do','in_progress','blocked','done')", name="status_valid"
    ),
    CheckConstraint("effort_estimate_hours > 0", name="estimate_positive"),
    CheckConstraint("remaining_hours >= 0", name="remaining_nonnegative"),
    CheckConstraint("due_at >= start_at", name="dates_ordered"),
    CheckConstraint("version > 0", name="version_positive"),
    ForeignKeyConstraint(["organization_id", "team_id"], ["teams.organization_id", "teams.id"]),
    ForeignKeyConstraint(
        ["organization_id", "remaining_updated_by"],
        ["memberships.organization_id", "memberships.id"],
    ),
)
Index("ix_tasks_org_team", tasks.c.organization_id, tasks.c.team_id)
Index("ix_tasks_org_due_status", tasks.c.organization_id, tasks.c.due_at, tasks.c.status)

task_required_skills = Table(
    "task_required_skills",
    metadata,
    organization_id_column(),
    Column("task_id", Uuid, primary_key=True),
    Column("skill_id", Uuid, primary_key=True),
    ForeignKeyConstraint(
        ["organization_id", "task_id"], ["tasks.organization_id", "tasks.id"], ondelete="CASCADE"
    ),
    ForeignKeyConstraint(["organization_id", "skill_id"], ["skills.organization_id", "skills.id"]),
)

task_allocations = Table(
    "task_allocations",
    metadata,
    id_column(),
    organization_id_column(),
    Column("task_id", Uuid, nullable=False),
    Column("week_start_date", Date, nullable=False),
    Column("planned_hours", Numeric(9, 2), nullable=False),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "task_id", "week_start_date"),
    CheckConstraint("planned_hours >= 0", name="hours_nonnegative"),
    CheckConstraint("extract(isodow from week_start_date) = 1", name="week_monday"),
    ForeignKeyConstraint(
        ["organization_id", "task_id"], ["tasks.organization_id", "tasks.id"], ondelete="CASCADE"
    ),
)

task_assignments = Table(
    "task_assignments",
    metadata,
    id_column(),
    organization_id_column(),
    Column("task_id", Uuid, nullable=False),
    Column("membership_id", Uuid, nullable=False),
    Column("approved_by", Uuid, nullable=False),
    Column("approved_at", DateTime(timezone=True), nullable=False),
    Column("active", Boolean, nullable=False),
    *timestamp_columns(),
    ForeignKeyConstraint(
        ["organization_id", "task_id"], ["tasks.organization_id", "tasks.id"], ondelete="CASCADE"
    ),
    ForeignKeyConstraint(
        ["organization_id", "membership_id"], ["memberships.organization_id", "memberships.id"]
    ),
    ForeignKeyConstraint(
        ["organization_id", "approved_by"], ["memberships.organization_id", "memberships.id"]
    ),
)
Index(
    "uq_task_assignments_active",
    task_assignments.c.organization_id,
    task_assignments.c.task_id,
    unique=True,
    postgresql_where=text("active"),
)
