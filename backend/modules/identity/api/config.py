"""Runtime configuration for authentication, installed on ``app.state`` by the assembly."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

from backend.modules.identity.infrastructure.argon2_hasher import Argon2PasswordHasher
from backend.modules.identity.ports.password_hasher import PasswordHasher
from backend.shared.infrastructure.rate_limit import SlidingWindowLimiter

SESSION_COOKIE = "falay_session"
CSRF_HEADER = "X-CSRF-Token"


@dataclass
class AuthConfig:
    session_ttl: timedelta = timedelta(hours=12)
    secure_cookies: bool = True
    allow_registration: bool = True
    hasher: PasswordHasher = field(default_factory=Argon2PasswordHasher)
    # Failed logins: per email and per client IP, sliding 15-minute window.
    login_failures_per_email: SlidingWindowLimiter = field(
        default_factory=lambda: SlidingWindowLimiter(10, 15 * 60)
    )
    login_failures_per_ip: SlidingWindowLimiter = field(
        default_factory=lambda: SlidingWindowLimiter(50, 15 * 60)
    )
    registrations_per_ip: SlidingWindowLimiter = field(
        default_factory=lambda: SlidingWindowLimiter(20, 60 * 60)
    )
