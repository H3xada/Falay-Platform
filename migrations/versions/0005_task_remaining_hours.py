"""task remaining hours with provenance

Revision ID: 0005_remaining
Revises: 0004_tasks
Create Date: 2026-11-28 21:00:00.000000

Additive only: existing tasks keep NULL (not reported); nothing is backfilled.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_remaining"
down_revision: str | None = "0004_tasks"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("remaining_hours", sa.Numeric(precision=9, scale=2)))
    op.add_column("tasks", sa.Column("remaining_updated_at", sa.DateTime(timezone=True)))
    op.add_column("tasks", sa.Column("remaining_updated_by", sa.Uuid()))
    op.create_check_constraint(
        op.f("ck_tasks_remaining_nonnegative"), "tasks", "remaining_hours >= 0"
    )
    op.create_foreign_key(
        op.f("fk_tasks_organization_id_remaining_updated_by_memberships"),
        "tasks",
        "memberships",
        ["organization_id", "remaining_updated_by"],
        ["organization_id", "id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_tasks_organization_id_remaining_updated_by_memberships"),
        "tasks",
        type_="foreignkey",
    )
    op.drop_constraint(op.f("ck_tasks_remaining_nonnegative"), "tasks", type_="check")
    op.drop_column("tasks", "remaining_updated_by")
    op.drop_column("tasks", "remaining_updated_at")
    op.drop_column("tasks", "remaining_hours")
