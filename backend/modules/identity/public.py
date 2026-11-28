"""Public interface of the identity module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
"""

from backend.modules.identity.api.config import AuthConfig
from backend.modules.identity.api.dependencies import (
    AuthConfigDep,
    CurrentPrincipal,
    IdentityStoreDep,
    OptionalPrincipal,
)
from backend.modules.identity.api.routes import router
from backend.modules.identity.application.auth import set_initial_password_or_verify_owner
from backend.modules.identity.domain.email import InvalidEmailError, normalize_email
from backend.modules.identity.domain.models import Principal, User

__all__ = [
    "AuthConfig",
    "AuthConfigDep",
    "CurrentPrincipal",
    "IdentityStoreDep",
    "InvalidEmailError",
    "OptionalPrincipal",
    "Principal",
    "User",
    "normalize_email",
    "router",
    "set_initial_password_or_verify_owner",
]
