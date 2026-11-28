"""Pure identity rules: password policy, tokens, rate limiter, session validity."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from backend.modules.identity.domain.models import AuthSession
from backend.modules.identity.domain.passwords import InvalidPasswordError, validate_password
from backend.modules.identity.domain.tokens import hash_token, new_token, tokens_match
from backend.shared.infrastructure.rate_limit import SlidingWindowLimiter


@pytest.mark.parametrize(
    "password",
    ["short", "x" * 11, " " * 20, "x" * 257, "Person@Example.test"],
)
def test_password_policy_rejects(password: str) -> None:
    with pytest.raises(InvalidPasswordError):
        validate_password(password, email="person@example.test")


def test_password_policy_accepts_long_passphrase() -> None:
    validate_password("correct horse battery staple", email="person@example.test")


def test_tokens_are_random_and_only_hashes_compare() -> None:
    a, b = new_token(), new_token()
    assert a != b and len(a) >= 40
    assert hash_token(a) == hash_token(a) != hash_token(b)
    assert len(hash_token(a)) == 64
    assert tokens_match(a, a) and not tokens_match(a, b)


def test_session_validity() -> None:
    now = datetime(2026, 11, 30, tzinfo=UTC)
    s = AuthSession(uuid.uuid4(), uuid.uuid4(), "csrf", now + timedelta(hours=1), None)
    assert s.is_valid(now)
    assert not s.is_valid(now + timedelta(hours=1))  # expiry is exclusive
    revoked = AuthSession(s.id, s.user_id, "csrf", s.expires_at, now)
    assert not revoked.is_valid(now)


def test_sliding_window_limiter() -> None:
    t = [0.0]
    limiter = SlidingWindowLimiter(3, 60, clock=lambda: t[0])
    for _ in range(3):
        assert not limiter.is_limited("k")
        limiter.hit("k")
    assert limiter.is_limited("k")
    assert not limiter.is_limited("other")
    t[0] = 60.0  # window slides
    assert not limiter.is_limited("k")
    limiter.hit("k")
    limiter.reset("k")
    assert not limiter.is_limited("k")
