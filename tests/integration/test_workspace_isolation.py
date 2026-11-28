"""M0-03: workspace isolation at repository and database-constraint level.

API-level cross-tenant tests (guessed IDs over HTTP) are added with auth in M1-01.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

import pytest
from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.employees.infrastructure import team_repository as teams
from backend.modules.employees.infrastructure.tables import teams as teams_table
from backend.modules.identity.infrastructure.sql_store import SqlIdentityStore
from backend.modules.organizations.domain.models import Role
from backend.modules.organizations.infrastructure.sql_store import SqlOrganizationsStore
from backend.modules.organizations.infrastructure.tables import memberships as memberships_table
from backend.shared.contracts.tenancy import TenantScope


def create_user(session: Session, email: str) -> uuid.UUID:
    return SqlIdentityStore(session).create_user(email, "not-a-real-hash").id


def find_user_id_by_email(session: Session, email: str) -> uuid.UUID | None:
    user = SqlIdentityStore(session).get_user_by_email(email)
    return user.id if user else None


class _Orgs:
    """Thin adapter so the tests read naturally."""

    @staticmethod
    def create_organization(session: Session, name: str) -> TenantScope:
        return TenantScope(SqlOrganizationsStore(session).create_organization(name, "UTC").id)

    @staticmethod
    def add_membership(
        session: Session, scope: TenantScope, user_id: uuid.UUID, role: str
    ) -> uuid.UUID:
        return SqlOrganizationsStore(session).add_membership(scope, user_id, Role(role)).id

    @staticmethod
    def get_membership(session: Session, scope: TenantScope, membership_id: uuid.UUID) -> object:
        return SqlOrganizationsStore(session).get_membership(scope, membership_id)

    @staticmethod
    def list_memberships(session: Session, scope: TenantScope) -> list:  # type: ignore[type-arg]
        return SqlOrganizationsStore(session).list_memberships(scope)


orgs = _Orgs()


@dataclass
class Workspace:
    scope: TenantScope
    membership_id: uuid.UUID
    team_id: uuid.UUID


def _workspace(session: Session, label: str) -> Workspace:
    scope = orgs.create_organization(session, f"Demo {label}")
    user_id = create_user(session, f"manager.{label}.{uuid.uuid4().hex[:6]}@example.test")
    membership_id = orgs.add_membership(session, scope, user_id, "manager")
    team_id = teams.create_team(session, scope, f"Team {label}", membership_id)
    session.flush()
    return Workspace(scope, membership_id, team_id)


@pytest.fixture
def two_workspaces(db_session: Session) -> tuple[Workspace, Workspace]:
    return _workspace(db_session, "a"), _workspace(db_session, "b")


def test_scoped_reads_never_return_other_workspace_rows(
    db_session: Session, two_workspaces: tuple[Workspace, Workspace]
) -> None:
    a, b = two_workspaces
    assert teams.get_team(db_session, a.scope, a.team_id) is not None
    assert teams.get_team(db_session, a.scope, b.team_id) is None  # guessed id from B
    assert {t.id for t in teams.list_teams(db_session, a.scope)} == {a.team_id}
    assert orgs.get_membership(db_session, a.scope, b.membership_id) is None
    assert {m.id for m in orgs.list_memberships(db_session, a.scope)} == {a.membership_id}


def test_scoped_writes_cannot_mutate_other_workspace_rows(
    db_session: Session, two_workspaces: tuple[Workspace, Workspace]
) -> None:
    a, b = two_workspaces
    assert teams.rename_team(db_session, a.scope, b.team_id, "Hijacked") is False
    team_b = teams.get_team(db_session, b.scope, b.team_id)
    assert team_b is not None
    assert team_b.name == "Team b"


def test_db_rejects_cross_workspace_team_membership(
    db_session: Session, two_workspaces: tuple[Workspace, Workspace]
) -> None:
    a, b = two_workspaces
    with pytest.raises(IntegrityError), db_session.begin_nested():
        teams.add_team_member(db_session, a.scope, a.team_id, b.membership_id)


def test_db_rejects_manager_from_other_workspace(
    db_session: Session, two_workspaces: tuple[Workspace, Workspace]
) -> None:
    a, b = two_workspaces
    with pytest.raises(IntegrityError), db_session.begin_nested():
        teams.create_team(db_session, a.scope, "Cross", manager_membership_id=b.membership_id)


def test_same_workspace_team_membership_is_allowed(
    db_session: Session, two_workspaces: tuple[Workspace, Workspace]
) -> None:
    a, _ = two_workspaces
    teams.add_team_member(db_session, a.scope, a.team_id, a.membership_id)
    db_session.flush()


def test_integrity_constraints(db_session: Session) -> None:
    scope = orgs.create_organization(db_session, "Constraints")
    user_id = create_user(db_session, "  Person@Example.TEST ")
    db_session.flush()
    assert find_user_id_by_email(db_session, "person@example.test") == user_id

    with pytest.raises(IntegrityError), db_session.begin_nested():
        create_user(db_session, "PERSON@example.test")  # case-insensitive unique

    orgs.add_membership(db_session, scope, user_id, "employee")
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        orgs.add_membership(db_session, scope, user_id, "manager")  # one per org

    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.execute(
            insert(memberships_table).values(
                id=uuid.uuid4(),
                organization_id=scope.organization_id,
                user_id=create_user(db_session, "x@example.test"),
                role="owner",  # not a valid role: the DB CHECK constraint must reject it
            )
        )

    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.execute(
            insert(teams_table).values(id=uuid.uuid4(), organization_id=uuid.uuid4(), name="Orphan")
        )

    teams.create_team(db_session, scope, "Finance")
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        teams.create_team(db_session, scope, "FINANCE")  # unique per org, case-insensitive
