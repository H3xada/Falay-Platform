"""PostgreSQL adapter for teams. All operations are workspace-scoped."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from backend.modules.employees.infrastructure.tables import team_members, teams
from backend.shared.contracts.tenancy import TenantScope


@dataclass(frozen=True)
class TeamRecord:
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    manager_membership_id: uuid.UUID | None


def _record(row: object) -> TeamRecord:
    return TeamRecord(
        row.id,  # type: ignore[attr-defined]
        row.organization_id,  # type: ignore[attr-defined]
        row.name,  # type: ignore[attr-defined]
        row.manager_membership_id,  # type: ignore[attr-defined]
    )


def create_team(
    session: Session,
    scope: TenantScope,
    name: str,
    manager_membership_id: uuid.UUID | None = None,
) -> uuid.UUID:
    team_id = uuid.uuid4()
    session.execute(
        insert(teams).values(
            id=team_id,
            organization_id=scope.organization_id,
            name=name.strip(),
            manager_membership_id=manager_membership_id,
        )
    )
    return team_id


def get_team(session: Session, scope: TenantScope, team_id: uuid.UUID) -> TeamRecord | None:
    row = session.execute(
        select(teams).where(teams.c.organization_id == scope.organization_id, teams.c.id == team_id)
    ).first()
    return _record(row) if row else None


def list_teams(session: Session, scope: TenantScope) -> list[TeamRecord]:
    rows = session.execute(
        select(teams)
        .where(teams.c.organization_id == scope.organization_id)
        .order_by(teams.c.name, teams.c.id)
    ).all()
    return [_record(r) for r in rows]


def rename_team(session: Session, scope: TenantScope, team_id: uuid.UUID, name: str) -> bool:
    """Returns False (not found) when the team is outside the caller's workspace."""
    result = session.execute(
        update(teams)
        .where(teams.c.organization_id == scope.organization_id, teams.c.id == team_id)
        .values(name=name.strip())
    )
    return bool(result.rowcount)  # type: ignore[attr-defined]


def add_team_member(
    session: Session, scope: TenantScope, team_id: uuid.UUID, membership_id: uuid.UUID
) -> uuid.UUID:
    """Composite FKs reject a team or membership from another workspace."""
    row_id = uuid.uuid4()
    session.execute(
        insert(team_members).values(
            id=row_id,
            organization_id=scope.organization_id,
            team_id=team_id,
            membership_id=membership_id,
        )
    )
    return row_id
