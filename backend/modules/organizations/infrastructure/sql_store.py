"""PostgreSQL implementation of :class:`OrganizationsStore`.

Every tenant-owned query filters on the caller's :class:`TenantScope`.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from backend.modules.organizations.domain.models import (
    Invitation,
    Membership,
    Organization,
    Role,
)
from backend.modules.organizations.infrastructure.tables import (
    invitations,
    memberships,
    organizations,
)
from backend.shared.contracts.tenancy import TenantScope


def _membership(row: object) -> Membership:
    return Membership(
        row.id,  # type: ignore[attr-defined]
        row.organization_id,  # type: ignore[attr-defined]
        row.user_id,  # type: ignore[attr-defined]
        Role(row.role),  # type: ignore[attr-defined]
        row.active,  # type: ignore[attr-defined]
    )


def _invitation(row: object) -> Invitation:
    return Invitation(
        row.id,  # type: ignore[attr-defined]
        row.organization_id,  # type: ignore[attr-defined]
        row.email_normalized,  # type: ignore[attr-defined]
        Role(row.role),  # type: ignore[attr-defined]
        row.expires_at,  # type: ignore[attr-defined]
        row.accepted_at,  # type: ignore[attr-defined]
        row.revoked_at,  # type: ignore[attr-defined]
    )


class SqlOrganizationsStore:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create_organization(self, name: str, timezone: str) -> Organization:
        org_id = uuid.uuid4()
        self._s.execute(insert(organizations).values(id=org_id, name=name, timezone=timezone))
        return Organization(org_id, name, timezone)

    def get_organization(self, scope: TenantScope) -> Organization | None:
        row = self._s.execute(
            select(organizations).where(organizations.c.id == scope.organization_id)
        ).first()
        return Organization(row.id, row.name, row.timezone) if row else None

    def add_membership(self, scope: TenantScope, user_id: uuid.UUID, role: Role) -> Membership:
        membership_id = uuid.uuid4()
        self._s.execute(
            insert(memberships).values(
                id=membership_id,
                organization_id=scope.organization_id,
                user_id=user_id,
                role=role.value,
            )
        )
        return Membership(membership_id, scope.organization_id, user_id, role, True)

    def find_membership_for_user(
        self, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> Membership | None:
        row = self._s.execute(
            select(memberships).where(
                memberships.c.organization_id == organization_id,
                memberships.c.user_id == user_id,
            )
        ).first()
        return _membership(row) if row else None

    def get_membership(self, scope: TenantScope, membership_id: uuid.UUID) -> Membership | None:
        row = self._s.execute(
            select(memberships).where(
                memberships.c.organization_id == scope.organization_id,
                memberships.c.id == membership_id,
            )
        ).first()
        return _membership(row) if row else None

    def list_memberships(self, scope: TenantScope) -> list[Membership]:
        rows = self._s.execute(
            select(memberships)
            .where(memberships.c.organization_id == scope.organization_id)
            .order_by(memberships.c.created_at, memberships.c.id)
        ).all()
        return [_membership(r) for r in rows]

    def list_active_workspaces_for_user(
        self, user_id: uuid.UUID
    ) -> list[tuple[Organization, Membership]]:
        rows = self._s.execute(
            select(
                memberships,
                organizations.c.name.label("org_name"),
                organizations.c.timezone.label("org_timezone"),
            )
            .join(organizations, organizations.c.id == memberships.c.organization_id)
            .where(memberships.c.user_id == user_id, memberships.c.active.is_(True))
            .order_by(organizations.c.name, organizations.c.id)
        ).all()
        return [
            (Organization(r.organization_id, r.org_name, r.org_timezone), _membership(r))
            for r in rows
        ]

    def update_membership(
        self, scope: TenantScope, membership_id: uuid.UUID, role: Role, active: bool
    ) -> None:
        self._s.execute(
            update(memberships)
            .where(
                memberships.c.organization_id == scope.organization_id,
                memberships.c.id == membership_id,
            )
            .values(role=role.value, active=active)
        )

    def count_active_admins(self, scope: TenantScope) -> int:
        # Row locks serialize concurrent demotions so the last-admin rule cannot race.
        rows = self._s.execute(
            select(memberships.c.id)
            .where(
                memberships.c.organization_id == scope.organization_id,
                memberships.c.role == Role.ADMIN.value,
                memberships.c.active.is_(True),
            )
            .with_for_update()
        ).all()
        return len(rows)

    def create_invitation(
        self,
        scope: TenantScope,
        email: str,
        role: Role,
        token_hash: str,
        invited_by: uuid.UUID,
        expires_at: datetime,
    ) -> Invitation:
        invitation_id = uuid.uuid4()
        self._s.execute(
            insert(invitations).values(
                id=invitation_id,
                organization_id=scope.organization_id,
                email_normalized=email,
                role=role.value,
                token_hash=token_hash,
                invited_by_membership_id=invited_by,
                expires_at=expires_at,
            )
        )
        return Invitation(invitation_id, scope.organization_id, email, role, expires_at, None, None)

    def get_invitation_by_token_hash(self, token_hash: str) -> Invitation | None:
        row = self._s.execute(
            select(invitations).where(invitations.c.token_hash == token_hash)
        ).first()
        return _invitation(row) if row else None

    def revoke_open_invitations(self, scope: TenantScope, email: str, at: datetime) -> None:
        self._s.execute(
            update(invitations)
            .where(
                invitations.c.organization_id == scope.organization_id,
                invitations.c.email_normalized == email,
                invitations.c.accepted_at.is_(None),
                invitations.c.revoked_at.is_(None),
            )
            .values(revoked_at=at)
        )

    def mark_invitation_accepted(self, invitation_id: uuid.UUID, at: datetime) -> None:
        self._s.execute(
            update(invitations).where(invitations.c.id == invitation_id).values(accepted_at=at)
        )
