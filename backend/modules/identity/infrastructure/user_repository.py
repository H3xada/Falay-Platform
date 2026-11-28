"""PostgreSQL adapter for user accounts."""

from __future__ import annotations

import uuid

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from backend.modules.identity.domain.email import normalize_email
from backend.modules.identity.infrastructure.tables import users


def create_user(session: Session, email: str, password_hash: str | None = None) -> uuid.UUID:
    user_id = uuid.uuid4()
    session.execute(
        insert(users).values(
            id=user_id, email_normalized=normalize_email(email), password_hash=password_hash
        )
    )
    return user_id


def find_user_id_by_email(session: Session, email: str) -> uuid.UUID | None:
    row = session.execute(
        select(users.c.id).where(users.c.email_normalized == normalize_email(email))
    ).first()
    return row.id if row else None
