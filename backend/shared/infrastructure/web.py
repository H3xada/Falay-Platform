"""HTTP-layer helpers shared by module ``api`` packages (framework code, not domain).

Route handlers receive a request-scoped SQLAlchemy session and must call
``session.commit()`` themselves after a successful write; the dependency only rolls
back and closes. Committing explicitly guarantees a client never sees success for a
write that was not persisted.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session, sessionmaker

from backend.shared.contracts.errors import DomainError, ErrorCode


def get_db(request: Request) -> Iterator[Session]:
    factory: sessionmaker[Session] | None = getattr(request.app.state, "session_factory", None)
    if factory is None:
        raise DomainError(ErrorCode.SERVICE_UNAVAILABLE, "Database is not configured")
    session = factory()
    try:
        yield session
    finally:
        if session.in_transaction():
            session.rollback()
        session.close()


DbSession = Annotated[Session, Depends(get_db)]


def client_ip(request: Request) -> str:
    """Direct peer address. Behind a reverse proxy configure uvicorn ``--forwarded-allow-ips``."""
    return request.client.host if request.client else "unknown"
