"""Tables owned by the identity module. Accounts are global; access is via memberships."""

from sqlalchemy import CheckConstraint, Column, String, Table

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
