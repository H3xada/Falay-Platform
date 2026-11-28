"""workspace AI settings (ADR-021)

Revision ID: 0006_ai_settings
Revises: 0005_remaining
Create Date: 2026-11-28 23:00:00.000000

Additive only. No row means the workspace uses the server's default AI configuration.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_ai_settings"
down_revision: str | None = "0005_remaining"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workspace_ai_settings",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False),
        sa.Column("protocol", sa.String(length=32), nullable=True),
        sa.Column("preset", sa.String(length=32), nullable=True),
        sa.Column("base_url", sa.String(length=500), nullable=True),
        sa.Column("model", sa.String(length=200), nullable=True),
        sa.Column("api_key_ciphertext", sa.Text(), nullable=True),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("updated_by", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "mode IN ('off', 'server', 'custom')", name=op.f("ck_workspace_ai_settings_mode")
        ),
        sa.CheckConstraint(
            "protocol IS NULL OR protocol IN ('openai_compatible', 'anthropic')",
            name=op.f("ck_workspace_ai_settings_protocol"),
        ),
        sa.CheckConstraint(
            "mode <> 'custom' OR (protocol IS NOT NULL AND model IS NOT NULL)",
            name=op.f("ck_workspace_ai_settings_custom_complete"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_workspace_ai_settings_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "updated_by"],
            ["memberships.organization_id", "memberships.id"],
            name=op.f("fk_workspace_ai_settings_organization_id_updated_by_memberships"),
        ),
        sa.PrimaryKeyConstraint("organization_id", name=op.f("pk_workspace_ai_settings")),
    )


def downgrade() -> None:
    op.drop_table("workspace_ai_settings")
