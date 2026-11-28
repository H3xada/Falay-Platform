"""AI-owned data: workspace AI settings (ADR-021, key stored only as ciphertext) and
recorded task proposals with their human review decisions (M1-05b)."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

from backend.shared.infrastructure.columns import id_column, organization_id_column
from backend.shared.infrastructure.db import metadata

workspace_ai_settings = Table(
    "workspace_ai_settings",
    metadata,
    Column(
        "organization_id",
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("mode", String(16), nullable=False),
    Column("protocol", String(32)),
    Column("preset", String(32)),
    Column("base_url", String(500)),
    Column("model", String(200)),
    Column("api_key_ciphertext", Text),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_by", Uuid(as_uuid=True), nullable=False),
    ForeignKeyConstraint(
        ["organization_id", "updated_by"], ["memberships.organization_id", "memberships.id"]
    ),
    CheckConstraint("mode IN ('off', 'server', 'custom')", name="mode"),
    CheckConstraint(
        "protocol IS NULL OR protocol IN ('openai_compatible', 'anthropic')", name="protocol"
    ),
    CheckConstraint(
        "mode <> 'custom' OR (protocol IS NOT NULL AND model IS NOT NULL)", name="custom_complete"
    ),
)

# Every analysis (including fallbacks) and its human review decision (M1-05b).
ai_task_proposals = Table(
    "ai_task_proposals",
    metadata,
    id_column(),
    organization_id_column(),
    Column("created_by", Uuid(as_uuid=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("mode", String(32), nullable=False),
    Column("fallback_reason", String(32)),
    Column("provider", String(64)),
    Column("model", String(200)),
    Column("schema_version", String(64), nullable=False),
    Column("prompt_version", String(64), nullable=False),
    Column("locale", String(8), nullable=False),
    Column("input_digest", String(64), nullable=False),
    Column("duration_ms", Integer),
    Column("proposal_json", JSONB),
    Column("review_state", String(16), nullable=False, server_default="proposed"),
    Column("task_id", Uuid(as_uuid=True)),
    Column("accepted_effort_hours", Numeric(9, 2)),
    Column("reviewed_by", Uuid(as_uuid=True)),
    Column("reviewed_at", DateTime(timezone=True)),
    ForeignKeyConstraint(
        ["organization_id", "created_by"], ["memberships.organization_id", "memberships.id"]
    ),
    ForeignKeyConstraint(
        ["organization_id", "reviewed_by"], ["memberships.organization_id", "memberships.id"]
    ),
    ForeignKeyConstraint(
        ["organization_id", "task_id"],
        ["tasks.organization_id", "tasks.id"],
        ondelete="CASCADE",
    ),
    CheckConstraint("mode IN ('ai_assisted', 'deterministic_fallback')", name="mode"),
    CheckConstraint(
        "review_state IN ('proposed', 'accepted', 'edited', 'rejected')", name="review_state"
    ),
    CheckConstraint(
        "mode = 'ai_assisted' OR review_state = 'proposed'", name="fallback_unreviewed"
    ),
    CheckConstraint("accepted_effort_hours > 0", name="accepted_effort_positive"),
    Index("ix_ai_task_proposals_task", "organization_id", "task_id"),
)
