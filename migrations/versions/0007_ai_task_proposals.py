"""AI task proposals and review decisions (M1-05b)

Revision ID: 0007_ai_proposals
Revises: 0006_ai_settings
Create Date: 2026-11-29 00:00:00.000000

Additive only. Records every analysis (including explicit fallbacks) with model/prompt/schema
versions, and the human decision on it, so accepted task estimates keep their provenance.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_ai_proposals"
down_revision: str | None = "0006_ai_settings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_task_proposals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("mode", sa.String(length=32), nullable=False),
        sa.Column("fallback_reason", sa.String(length=32), nullable=True),
        sa.Column("provider", sa.String(length=64), nullable=True),
        sa.Column("model", sa.String(length=200), nullable=True),
        sa.Column("schema_version", sa.String(length=64), nullable=False),
        sa.Column("prompt_version", sa.String(length=64), nullable=False),
        sa.Column("locale", sa.String(length=8), nullable=False),
        sa.Column("input_digest", sa.String(length=64), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("proposal_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("review_state", sa.String(length=16), server_default="proposed", nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=True),
        sa.Column("accepted_effort_hours", sa.Numeric(precision=9, scale=2), nullable=True),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "mode IN ('ai_assisted', 'deterministic_fallback')",
            name=op.f("ck_ai_task_proposals_mode"),
        ),
        sa.CheckConstraint(
            "review_state IN ('proposed', 'accepted', 'edited', 'rejected')",
            name=op.f("ck_ai_task_proposals_review_state"),
        ),
        sa.CheckConstraint(
            "mode = 'ai_assisted' OR review_state = 'proposed'",
            name=op.f("ck_ai_task_proposals_fallback_unreviewed"),
        ),
        sa.CheckConstraint(
            "accepted_effort_hours > 0", name=op.f("ck_ai_task_proposals_accepted_effort_positive")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_ai_task_proposals_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["memberships.organization_id", "memberships.id"],
            name=op.f("fk_ai_task_proposals_organization_id_created_by_memberships"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "reviewed_by"],
            ["memberships.organization_id", "memberships.id"],
            name=op.f("fk_ai_task_proposals_organization_id_reviewed_by_memberships"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "task_id"],
            ["tasks.organization_id", "tasks.id"],
            name=op.f("fk_ai_task_proposals_organization_id_task_id_tasks"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_task_proposals")),
    )
    op.create_index(
        op.f("ix_ai_task_proposals_organization_id"),
        "ai_task_proposals",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "ix_ai_task_proposals_task", "ai_task_proposals", ["organization_id", "task_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_ai_task_proposals_task", table_name="ai_task_proposals")
    op.drop_index(op.f("ix_ai_task_proposals_organization_id"), table_name="ai_task_proposals")
    op.drop_table("ai_task_proposals")
