"""Account email normalization (pure)."""

from __future__ import annotations

import re

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class InvalidEmailError(ValueError):
    pass


def normalize_email(raw: str) -> str:
    """Trim and lower-case; reject obviously malformed addresses."""
    email = raw.strip().lower()
    if len(email) > 320 or not _EMAIL.fullmatch(email):
        raise InvalidEmailError("Invalid email address")
    return email
