"""Password policy (pure). Length-based per current NIST guidance; no composition rules."""

from __future__ import annotations

MIN_LENGTH = 12
MAX_LENGTH = 256


class InvalidPasswordError(ValueError):
    pass


def validate_password(password: str, email: str | None = None) -> None:
    if len(password) < MIN_LENGTH:
        raise InvalidPasswordError(f"Password must be at least {MIN_LENGTH} characters")
    if len(password) > MAX_LENGTH:
        raise InvalidPasswordError(f"Password must be at most {MAX_LENGTH} characters")
    if not password.strip():
        raise InvalidPasswordError("Password cannot be only whitespace")
    if email and password.strip().lower() == email.strip().lower():
        raise InvalidPasswordError("Password cannot be your email address")
