"""Identity entities (pure data)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class User:
    id: uuid.UUID
    email: str
    password_hash: str | None
    status: str

    @property
    def active(self) -> bool:
        return self.status == "active"


@dataclass(frozen=True)
class AuthSession:
    id: uuid.UUID
    user_id: uuid.UUID
    csrf_token: str
    expires_at: datetime
    revoked_at: datetime | None

    def is_valid(self, now: datetime) -> bool:
        return self.revoked_at is None and now < self.expires_at


@dataclass(frozen=True)
class Principal:
    """The authenticated caller, as seen by every other module."""

    user_id: uuid.UUID
    email: str
    session_id: uuid.UUID
    csrf_token: str
