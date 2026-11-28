"""Persistence port for the identity module."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Protocol

from backend.modules.identity.domain.models import AuthSession, User


class IdentityStore(Protocol):
    def get_user(self, user_id: uuid.UUID) -> User | None: ...

    def get_users(self, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, User]: ...

    def get_user_by_email(self, email: str) -> User | None: ...

    def create_user(self, email: str, password_hash: str) -> User: ...

    def set_password_hash(self, user_id: uuid.UUID, password_hash: str) -> None: ...

    def create_session(
        self, user_id: uuid.UUID, token_hash: str, csrf_token: str, expires_at: datetime
    ) -> AuthSession: ...

    def get_session_by_token_hash(self, token_hash: str) -> AuthSession | None: ...

    def revoke_session(self, session_id: uuid.UUID, at: datetime) -> None: ...
