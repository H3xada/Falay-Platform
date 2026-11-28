"""/auth routes: register, login, logout."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel, Field

from backend.modules.identity.api.config import SESSION_COOKIE, AuthConfig
from backend.modules.identity.api.dependencies import (
    AuthConfigDep,
    CurrentPrincipal,
    IdentityStoreDep,
)
from backend.modules.identity.application import auth
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.infrastructure.web import DbSession, client_ip

router = APIRouter(prefix="/auth", tags=["auth"])


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=256)
    client: Literal["web", "native"] = "web"


class UserOut(BaseModel):
    id: uuid.UUID
    email: str


class SessionOut(BaseModel):
    user: UserOut
    csrf_token: str
    expires_at: datetime
    session_token: str | None = Field(
        default=None, description="Only for client='native'; web clients get an HttpOnly cookie."
    )


def _session_response(
    issued: auth.IssuedSession, client: str, response: Response, config: AuthConfig
) -> SessionOut:
    if client == "web":
        response.set_cookie(
            SESSION_COOKIE,
            issued.token,
            max_age=int(config.session_ttl.total_seconds()),
            httponly=True,
            secure=config.secure_cookies,
            samesite="lax",
            path="/api",
        )
    return SessionOut(
        user=UserOut(id=issued.principal.user_id, email=issued.principal.email),
        csrf_token=issued.principal.csrf_token,
        expires_at=issued.expires_at,
        session_token=issued.token if client == "native" else None,
    )


def _rate_limited() -> DomainError:
    return DomainError(ErrorCode.RATE_LIMITED, "Too many attempts. Try again later.")


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=SessionOut,
    operation_id="register",
)
def register(
    body: Credentials,
    request: Request,
    response: Response,
    db: DbSession,
    store: IdentityStoreDep,
    config: AuthConfigDep,
) -> SessionOut:
    if not config.allow_registration:
        raise DomainError(ErrorCode.FORBIDDEN, "Self-registration is disabled on this server")
    ip_key = client_ip(request)
    if config.registrations_per_ip.is_limited(ip_key):
        raise _rate_limited()
    config.registrations_per_ip.hit(ip_key)
    user = auth.register(store, config.hasher, body.email, body.password)
    issued = auth.issue_session(store, user, config.session_ttl)
    db.commit()
    return _session_response(issued, body.client, response, config)


@router.post("/login", response_model=SessionOut, operation_id="login")
def login(
    body: Credentials,
    request: Request,
    response: Response,
    db: DbSession,
    store: IdentityStoreDep,
    config: AuthConfigDep,
) -> SessionOut:
    email_key = body.email.strip().lower()
    ip_key = client_ip(request)
    if config.login_failures_per_email.is_limited(
        email_key
    ) or config.login_failures_per_ip.is_limited(ip_key):
        raise _rate_limited()
    try:
        issued = auth.login(store, config.hasher, body.email, body.password, config.session_ttl)
    except DomainError:
        config.login_failures_per_email.hit(email_key)
        config.login_failures_per_ip.hit(ip_key)
        raise
    config.login_failures_per_email.reset(email_key)
    db.commit()
    return _session_response(issued, body.client, response, config)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, operation_id="logout")
def logout(
    principal: CurrentPrincipal,
    response: Response,
    db: DbSession,
    store: IdentityStoreDep,
    config: AuthConfigDep,
) -> Response:
    auth.logout(store, principal)
    db.commit()
    response.status_code = status.HTTP_204_NO_CONTENT
    response.delete_cookie(
        SESSION_COOKIE, path="/api", secure=config.secure_cookies, httponly=True, samesite="lax"
    )
    return response
