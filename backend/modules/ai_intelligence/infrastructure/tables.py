"""Workspace AI settings (ADR-021). The API key is stored only as ciphertext."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    Table,
    Text,
    Uuid,
    func,
)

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
