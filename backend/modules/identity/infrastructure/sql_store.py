"""PostgreSQL implementation of :class:`IdentityStore`."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from backend.modules.identity.domain.email import normalize_email
from backend.modules.identity.domain.models import AuthSession, User
from backend.modules.identity.infrastructure.tables import auth_sessions, users


class SqlIdentityStore:
    def __init__(self, session: Session) -> None:
        self._s = session

    @staticmethod
    def _user(row: object) -> User:
        return User(row.id, row.email_normalized, row.password_hash, row.status)  # type: ignore[attr-defined]

    def get_user(self, user_id: uuid.UUID) -> User | None:
        row = self._s.execute(select(users).where(users.c.id == user_id)).first()
        return self._user(row) if row else None

    def get_users(self, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, User]:
        if not user_ids:
            return {}
        rows = self._s.execute(select(users).where(users.c.id.in_(user_ids))).all()
        return {r.id: self._user(r) for r in rows}

    def get_user_by_email(self, email: str) -> User | None:
        row = self._s.execute(
            select(users).where(users.c.email_normalized == normalize_email(email))
        ).first()
        return self._user(row) if row else None

    def create_user(self, email: str, password_hash: str) -> User:
        user_id = uuid.uuid4()
        normalized = normalize_email(email)
        self._s.execute(
            insert(users).values(
                id=user_id, email_normalized=normalized, password_hash=password_hash
            )
        )
        return User(user_id, normalized, password_hash, "active")

    def set_password_hash(self, user_id: uuid.UUID, password_hash: str) -> None:
        self._s.execute(
            update(users).where(users.c.id == user_id).values(password_hash=password_hash)
        )

    def create_session(
        self, user_id: uuid.UUID, token_hash: str, csrf_token: str, expires_at: datetime
    ) -> AuthSession:
        session_id = uuid.uuid4()
        self._s.execute(
            insert(auth_sessions).values(
                id=session_id,
                user_id=user_id,
                token_hash=token_hash,
                csrf_token=csrf_token,
                expires_at=expires_at,
            )
        )
        return AuthSession(session_id, user_id, csrf_token, expires_at, None)

    def get_session_by_token_hash(self, token_hash: str) -> AuthSession | None:
        row = self._s.execute(
            select(auth_sessions).where(auth_sessions.c.token_hash == token_hash)
        ).first()
        if row is None:
            return None
        return AuthSession(row.id, row.user_id, row.csrf_token, row.expires_at, row.revoked_at)

    def revoke_session(self, session_id: uuid.UUID, at: datetime) -> None:
        self._s.execute(
            update(auth_sessions)
            .where(auth_sessions.c.id == session_id, auth_sessions.c.revoked_at.is_(None))
            .values(revoked_at=at)
        )
