"""Authentication dependencies shared by every protected route.

Credentials: ``Authorization: Bearer <token>`` (native/mobile/desktop clients) or the
HttpOnly session cookie (web). Cookie-authenticated unsafe requests must echo the
session's CSRF token in ``X-CSRF-Token``; bearer requests are not CSRF-prone.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from backend.modules.identity.api.config import CSRF_HEADER, SESSION_COOKIE, AuthConfig
from backend.modules.identity.application import auth
from backend.modules.identity.domain.models import Principal
from backend.modules.identity.domain.tokens import tokens_match
from backend.modules.identity.infrastructure.sql_store import SqlIdentityStore
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.infrastructure.web import DbSession

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def get_auth_config(request: Request) -> AuthConfig:
    config: AuthConfig | None = getattr(request.app.state, "auth_config", None)
    if config is None:
        raise DomainError(ErrorCode.SERVICE_UNAVAILABLE, "Authentication is not configured")
    return config


def get_identity_store(db: DbSession) -> SqlIdentityStore:
    return SqlIdentityStore(db)


IdentityStoreDep = Annotated[SqlIdentityStore, Depends(get_identity_store)]
AuthConfigDep = Annotated[AuthConfig, Depends(get_auth_config)]


def optional_principal(request: Request, store: IdentityStoreDep) -> Principal | None:
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return auth.authenticate(store, header[7:].strip())

    cookie_token = request.cookies.get(SESSION_COOKIE, "")
    principal = auth.authenticate(store, cookie_token)
    if principal is not None and request.method not in SAFE_METHODS:
        supplied = request.headers.get(CSRF_HEADER, "")
        if not supplied or not tokens_match(supplied, principal.csrf_token):
            raise DomainError(ErrorCode.CSRF_FAILED, "Missing or invalid CSRF token")
    return principal


OptionalPrincipal = Annotated[Principal | None, Depends(optional_principal)]


def require_principal(principal: OptionalPrincipal) -> Principal:
    if principal is None:
        raise DomainError(ErrorCode.UNAUTHENTICATED, "Sign in to continue")
    return principal


CurrentPrincipal = Annotated[Principal, Depends(require_principal)]
