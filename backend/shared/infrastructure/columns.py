"""Column factories shared by module table definitions."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Uuid, func


def id_column() -> Column[uuid.UUID]:
    return Column("id", Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)


def organization_id_column() -> Column[uuid.UUID]:
    return Column(
        "organization_id",
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


def timestamp_columns() -> list[Column[datetime]]:
    return [
        Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
        Column(
            "updated_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=func.now(),
            onupdate=func.now(),
        ),
    ]
