from uuid import UUID

from sqlalchemy.orm import Session

from backend.modules.employees.domain.models import Profile, Team
from backend.modules.employees.infrastructure.sql_store import SqlEmployeesStore
from backend.modules.organizations.public import Access, SqlOrganizationsStore, can_manage_people
from backend.shared.contracts.errors import DomainError, ErrorCode


def read_workload_people(
    db: Session, access: Access, team_id: UUID | None, membership_id: UUID | None
) -> tuple[tuple[Profile, ...], tuple[Team, ...]]:
    """Only active, authorized people; filter membership before returning names."""
    store = SqlEmployeesStore(db)
    manager = can_manage_people(access.role)
    members = [
        m
        for m in SqlOrganizationsStore(db).list_memberships(access.scope)
        if m.active and (manager or m.id == access.membership_id)
    ]
    if membership_id is not None:
        members = [m for m in members if m.id == membership_id]
        if not members:
            raise DomainError(ErrorCode.NOT_FOUND, "Person not found")
    teams = tuple(
        t for t in store.list_teams(access.scope) if manager or access.membership_id in t.member_ids
    )
    if team_id is not None:
        team = next((t for t in teams if t.id == team_id), None)
        if team is None:
            raise DomainError(ErrorCode.NOT_FOUND, "Team not found")
        members = [m for m in members if m.id in team.member_ids]
    profiles = store.get_profiles(access.scope)
    return (
        tuple(profiles.get(m.id, Profile(m.id, None, None)) for m in members),
        teams if manager else (),
    )
