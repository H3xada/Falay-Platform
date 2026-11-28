"""tasks and effort allocations

Revision ID: 0004_tasks
Revises: 0003_people
Create Date: 2026-11-28 18:14:31.169936
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_tasks"
down_revision: str | None = "0003_people"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("effort_estimate_hours", sa.Numeric(precision=9, scale=2), nullable=True),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("team_id", sa.Uuid(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "priority IN ('low','normal','high','urgent')", name=op.f("ck_tasks_priority_valid")
        ),
        sa.CheckConstraint(
            "status IN ('backlog','to_do','in_progress','blocked','done')",
            name=op.f("ck_tasks_status_valid"),
        ),
        sa.CheckConstraint("due_at >= start_at", name=op.f("ck_tasks_dates_ordered")),
        sa.CheckConstraint("effort_estimate_hours > 0", name=op.f("ck_tasks_estimate_positive")),
        sa.CheckConstraint("length(btrim(title)) > 0", name=op.f("ck_tasks_title_not_blank")),
        sa.CheckConstraint("version > 0", name=op.f("ck_tasks_version_positive")),
        sa.ForeignKeyConstraint(
            ["organization_id", "team_id"],
            ["teams.organization_id", "teams.id"],
            name=op.f("fk_tasks_organization_id_team_id_teams"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_tasks_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tasks")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_tasks_organization_id_id")),
    )
    op.create_index(
        "ix_tasks_org_due_status", "tasks", ["organization_id", "due_at", "status"], unique=False
    )
    op.create_index("ix_tasks_org_team", "tasks", ["organization_id", "team_id"], unique=False)
    op.create_index(op.f("ix_tasks_organization_id"), "tasks", ["organization_id"], unique=False)
    op.create_table(
        "task_allocations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("week_start_date", sa.Date(), nullable=False),
        sa.Column("planned_hours", sa.Numeric(precision=9, scale=2), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "extract(isodow from week_start_date) = 1", name=op.f("ck_task_allocations_week_monday")
        ),
        sa.CheckConstraint(
            "planned_hours >= 0", name=op.f("ck_task_allocations_hours_nonnegative")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "task_id"],
            ["tasks.organization_id", "tasks.id"],
            name=op.f("fk_task_allocations_organization_id_task_id_tasks"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_task_allocations_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_task_allocations")),
        sa.UniqueConstraint(
            "organization_id",
            "task_id",
            "week_start_date",
            name=op.f("uq_task_allocations_organization_id_task_id_week_start_date"),
        ),
    )
    op.create_index(
        op.f("ix_task_allocations_organization_id"),
        "task_allocations",
        ["organization_id"],
        unique=False,
    )
    op.create_table(
        "task_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("membership_id", sa.Uuid(), nullable=False),
        sa.Column("approved_by", sa.Uuid(), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "approved_by"],
            ["memberships.organization_id", "memberships.id"],
            name=op.f("fk_task_assignments_organization_id_approved_by_memberships"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "membership_id"],
            ["memberships.organization_id", "memberships.id"],
            name=op.f("fk_task_assignments_organization_id_membership_id_memberships"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "task_id"],
            ["tasks.organization_id", "tasks.id"],
            name=op.f("fk_task_assignments_organization_id_task_id_tasks"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_task_assignments_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_task_assignments")),
    )
    op.create_index(
        op.f("ix_task_assignments_organization_id"),
        "task_assignments",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "uq_task_assignments_active",
        "task_assignments",
        ["organization_id", "task_id"],
        unique=True,
        postgresql_where=sa.text("active"),
    )
    op.create_table(
        "task_required_skills",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "skill_id"],
            ["skills.organization_id", "skills.id"],
            name=op.f("fk_task_required_skills_organization_id_skill_id_skills"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "task_id"],
            ["tasks.organization_id", "tasks.id"],
            name=op.f("fk_task_required_skills_organization_id_task_id_tasks"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_task_required_skills_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("task_id", "skill_id", name=op.f("pk_task_required_skills")),
    )
    op.create_index(
        op.f("ix_task_required_skills_organization_id"),
        "task_required_skills",
        ["organization_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_task_required_skills_organization_id"), table_name="task_required_skills"
    )
    op.drop_table("task_required_skills")
    op.drop_index(
        "uq_task_assignments_active",
        table_name="task_assignments",
        postgresql_where=sa.text("active"),
    )
    op.drop_index(op.f("ix_task_assignments_organization_id"), table_name="task_assignments")
    op.drop_table("task_assignments")
    op.drop_index(op.f("ix_task_allocations_organization_id"), table_name="task_allocations")
    op.drop_table("task_allocations")
    op.drop_index(op.f("ix_tasks_organization_id"), table_name="tasks")
    op.drop_index("ix_tasks_org_team", table_name="tasks")
    op.drop_index("ix_tasks_org_due_status", table_name="tasks")
    op.drop_table("tasks")
