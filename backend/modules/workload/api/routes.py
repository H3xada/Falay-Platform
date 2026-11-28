from collections.abc import Iterator
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from backend.modules.identity.public import CurrentPrincipal
from backend.modules.workload.domain.overview import WorkloadOverview
from backend.modules.workload.infrastructure.overview import read_overview
from backend.shared.contracts.errors import DomainError, ErrorCode

router = APIRouter(prefix="/organizations/{org_id}/workload", tags=["workload"])


def read_snapshot(request: Request) -> Iterator[Session]:
    factory: sessionmaker[Session] | None = getattr(request.app.state, "session_factory", None)
    if factory is None:
        raise DomainError(ErrorCode.SERVICE_UNAVAILABLE, "Database is not configured")
    with factory() as db:
        db.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        db.execute(text("SET TRANSACTION READ ONLY"))
        yield db


@router.get("", response_model=WorkloadOverview, operation_id="getWorkload")
def get_workload(
    org_id: UUID,
    principal: CurrentPrincipal,
    db: Annotated[Session, Depends(read_snapshot)],
    week: date | None = None,
    team_id: UUID | None = None,
    membership_id: UUID | None = None,
) -> WorkloadOverview:
    return read_overview(db, principal.user_id, org_id, week, team_id, membership_id)
