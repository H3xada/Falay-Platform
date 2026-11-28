"""Tables owned by the organizations module."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    String,
    Table,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB

from backend.shared.infrastructure.columns import (
    id_column,
    organization_id_column,
    timestamp_columns,
)
from backend.shared.infrastructure.db import metadata

ROLES = ("admin", "manager", "employee")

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
