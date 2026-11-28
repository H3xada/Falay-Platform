"""Tables owned by the identity module. Accounts are global; access is via memberships."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    String,
    Table,
    Uuid,
    func,
)

from backend.shared.infrastructure.columns import id_column, timestamp_columns
from backend.shared.infrastructure.db import metadata

users = Table(
    "users",
    metadata,
    id_column(),
    Column("email_normalized", String(320), nullable=False, unique=True),
    Column("password_hash", String(255), nullable=True),
    Column("status", String(16), nullable=False, server_default="active"),
    *timestamp_columns(),
    CheckConstraint(
        "email_normalized = lower(btrim(email_normalized)) AND email_normalized LIKE '%_@_%'",
        name="email_normalized",
    ),
    CheckConstraint("status IN ('active', 'disabled')", name="status_valid"),
)

# Server-side sessions. Only the SHA-256 of the session token is stored.
auth_sessions = Table(
    "auth_sessions",
    metadata,
    id_column(),
    Column(
        "user_id",
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("token_hash", String(64), nullable=False, unique=True),
    Column("csrf_token", String(64), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("revoked_at", DateTime(timezone=True), nullable=True),
)
