"""Authentication use cases: register, log in, authenticate, log out."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from backend.modules.identity.domain.email import InvalidEmailError, normalize_email
from backend.modules.identity.domain.models import Principal, User
from backend.modules.identity.domain.passwords import InvalidPasswordError, validate_password
from backend.modules.identity.domain.tokens import hash_token, new_token
from backend.modules.identity.ports.password_hasher import PasswordHasher
from backend.modules.identity.ports.store import IdentityStore
from backend.shared.contracts.errors import DomainError, ErrorCode

GENERIC_LOGIN_FAILURE = "Email or password is incorrect"


def utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class IssuedSession:
    token: str  # raw token: returned once, never stored
    principal: Principal
    expires_at: datetime


def _validation(field: str, message: str) -> DomainError:
    return DomainError(
        ErrorCode.VALIDATION_ERROR, message, {"fields": [{"loc": [field], "message": message}]}
    )


def _checked_email(email: str) -> str:
    try:
        return normalize_email(email)
    except InvalidEmailError as exc:
        raise _validation("email", str(exc)) from exc


def _checked_password(password: str, email: str) -> None:
    try:
        validate_password(password, email)
    except InvalidPasswordError as exc:
        raise _validation("password", str(exc)) from exc


def register(store: IdentityStore, hasher: PasswordHasher, email: str, password: str) -> User:
    normalized = _checked_email(email)
    _checked_password(password, normalized)
    if store.get_user_by_email(normalized) is not None:
        raise DomainError(ErrorCode.CONFLICT, "An account with this email already exists")
    return store.create_user(normalized, hasher.hash(password))


def issue_session(
    store: IdentityStore, user: User, ttl: timedelta, now: datetime | None = None
) -> IssuedSession:
    now = now or utcnow()
    token = new_token()
    expires_at = now + ttl
    auth_session = store.create_session(user.id, hash_token(token), new_token(), expires_at)
    principal = Principal(user.id, user.email, auth_session.id, auth_session.csrf_token)
    return IssuedSession(token, principal, expires_at)


_DUMMY_HASH: dict[int, str] = {}


def login(
    store: IdentityStore,
    hasher: PasswordHasher,
    email: str,
    password: str,
    ttl: timedelta,
    now: datetime | None = None,
) -> IssuedSession:
    try:
        normalized = normalize_email(email)
    except InvalidEmailError:
        normalized = ""
    user = store.get_user_by_email(normalized) if normalized else None
    if user is None or user.password_hash is None or not user.active:
        # Spend comparable time so response timing doesn't reveal which emails exist.
        dummy = _DUMMY_HASH.setdefault(id(hasher), hasher.hash("timing-equaliser-password"))
        hasher.verify(dummy, password)
        raise DomainError(ErrorCode.UNAUTHENTICATED, GENERIC_LOGIN_FAILURE)
    if not hasher.verify(user.password_hash, password):
        raise DomainError(ErrorCode.UNAUTHENTICATED, GENERIC_LOGIN_FAILURE)
    if hasher.needs_rehash(user.password_hash):
        store.set_password_hash(user.id, hasher.hash(password))
    return issue_session(store, user, ttl, now)


def authenticate(store: IdentityStore, token: str, now: datetime | None = None) -> Principal | None:
    if not token:
        return None
    auth_session = store.get_session_by_token_hash(hash_token(token))
    if auth_session is None or not auth_session.is_valid(now or utcnow()):
        return None
    user = store.get_user(auth_session.user_id)
    if user is None or not user.active:
        return None
    return Principal(user.id, user.email, auth_session.id, auth_session.csrf_token)


def logout(store: IdentityStore, principal: Principal, now: datetime | None = None) -> None:
    store.revoke_session(principal.session_id, now or utcnow())


def set_initial_password_or_verify_owner(
    store: IdentityStore,
    hasher: PasswordHasher,
    email: str,
    password: str | None,
    principal: Principal | None,
) -> User:
    """Used when accepting an invitation.

    - No account yet: create it with ``password``.
    - Account exists: the caller must already be signed in as that account; an
      invitation token alone never grants access to an existing account.
    """
    normalized = _checked_email(email)
    existing = store.get_user_by_email(normalized)
    if existing is None:
        if not password:
            raise _validation("password", "Choose a password to create your account")
        _checked_password(password, normalized)
        return store.create_user(normalized, hasher.hash(password))
    if principal is None or principal.user_id != existing.id:
        raise DomainError(
            ErrorCode.UNAUTHENTICATED,
            "Sign in with the invited email address to accept this invitation",
        )
    return existing
