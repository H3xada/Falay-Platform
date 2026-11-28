"""PostgreSQL adapter for workspaces and memberships.

Every read/write of tenant-owned rows requires a :class:`TenantScope` and filters on it.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from backend.modules.organizations.infrastructure.tables import memberships, organizations
from backend.shared.contracts.tenancy import TenantScope


@dataclass(frozen=True)
class OrganizationRecord:
    id: uuid.UUID
    name: str
    timezone: str


@dataclass(frozen=True)
class MembershipRecord:
    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: uuid.UUID
    role: str
    active: bool


def create_organization(session: Session, name: str, timezone: str = "UTC") -> TenantScope:
    org_id = uuid.uuid4()
    session.execute(insert(organizations).values(id=org_id, name=name.strip(), timezone=timezone))
    return TenantScope(org_id)


def get_organization(session: Session, scope: TenantScope) -> OrganizationRecord | None:
    row = session.execute(
        select(organizations.c.id, organizations.c.name, organizations.c.timezone).where(
            organizations.c.id == scope.organization_id
        )
    ).first()
    return OrganizationRecord(row.id, row.name, row.timezone) if row else None


def add_membership(
    session: Session, scope: TenantScope, user_id: uuid.UUID, role: str
) -> uuid.UUID:
    membership_id = uuid.uuid4()
    session.execute(
        insert(memberships).values(
            id=membership_id, organization_id=scope.organization_id, user_id=user_id, role=role
        )
    )
    return membership_id


def get_membership(
    session: Session, scope: TenantScope, membership_id: uuid.UUID
) -> MembershipRecord | None:
    row = session.execute(
        select(memberships).where(
            memberships.c.organization_id == scope.organization_id,
            memberships.c.id == membership_id,
        )
    ).first()
    if row is None:
        return None
    return MembershipRecord(row.id, row.organization_id, row.user_id, row.role, row.active)


def list_memberships(session: Session, scope: TenantScope) -> list[MembershipRecord]:
    rows = session.execute(
        select(memberships)
        .where(memberships.c.organization_id == scope.organization_id)
        .order_by(memberships.c.created_at, memberships.c.id)
    ).all()
    return [MembershipRecord(r.id, r.organization_id, r.user_id, r.role, r.active) for r in rows]
