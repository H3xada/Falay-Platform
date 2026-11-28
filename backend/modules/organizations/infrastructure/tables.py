"""Tables owned by the organizations module."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Table,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB

from backend.shared.infrastructure.columns import (
    id_column,
    organization_id_column,
    timestamp_columns,
)
from backend.shared.infrastructure.db import metadata

organizations = Table(
    "organizations",
    metadata,
    id_column(),
    Column("name", String(200), nullable=False),
    Column("timezone", String(64), nullable=False, server_default="UTC"),
    Column("settings_json", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    *timestamp_columns(),
    CheckConstraint("length(btrim(name)) > 0", name="name_not_blank"),
)

memberships = Table(
    "memberships",
    metadata,
    id_column(),
    organization_id_column(),
    Column(
        "user_id", Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    ),
    Column("role", String(16), nullable=False),
    Column("active", Boolean, nullable=False, server_default=text("true")),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "user_id"),
    # Target for composite foreign keys that guarantee same-workspace references.
    UniqueConstraint("organization_id", "id"),
    CheckConstraint("role IN ('admin', 'manager', 'employee')", name="role_valid"),
)

# Invitation links. Only the SHA-256 of the token is stored; the link is shown once.
invitations = Table(
    "invitations",
    metadata,
    id_column(),
    organization_id_column(),
    Column("email_normalized", String(320), nullable=False),
    Column("role", String(16), nullable=False),
    Column("token_hash", String(64), nullable=False, unique=True),
    Column("invited_by_membership_id", Uuid(as_uuid=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("accepted_at", DateTime(timezone=True), nullable=True),
    Column("revoked_at", DateTime(timezone=True), nullable=True),
    CheckConstraint("role IN ('admin', 'manager', 'employee')", name="role_valid"),
    ForeignKeyConstraint(
        ["organization_id", "invited_by_membership_id"],
        ["memberships.organization_id", "memberships.id"],
        name="fk_invitations_inviter_same_org",
        ondelete="CASCADE",
    ),
)
Index(
    "uq_invitations_open_per_email",
    invitations.c.organization_id,
    invitations.c.email_normalized,
    unique=True,
    postgresql_where=text("accepted_at IS NULL AND revoked_at IS NULL"),
)
