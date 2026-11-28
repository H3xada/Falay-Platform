"""Persistence port for workspaces, memberships and invitations."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Protocol

from backend.modules.organizations.domain.models import (
    Invitation,
    Membership,
    Organization,
    Role,
)
from backend.shared.contracts.tenancy import TenantScope


class OrganizationsStore(Protocol):
    def create_organization(self, name: str, timezone: str) -> Organization: ...

    def get_organization(self, scope: TenantScope) -> Organization | None: ...

    def add_membership(self, scope: TenantScope, user_id: uuid.UUID, role: Role) -> Membership: ...

    def find_membership_for_user(
        self, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> Membership | None: ...

    def get_membership(self, scope: TenantScope, membership_id: uuid.UUID) -> Membership | None: ...

    def list_memberships(self, scope: TenantScope) -> list[Membership]: ...

    def list_active_workspaces_for_user(
        self, user_id: uuid.UUID
    ) -> list[tuple[Organization, Membership]]: ...

    def update_membership(
        self, scope: TenantScope, membership_id: uuid.UUID, role: Role, active: bool
    ) -> None: ...

    def count_active_admins(self, scope: TenantScope) -> int: ...

    def create_invitation(
        self,
        scope: TenantScope,
        email: str,
        role: Role,
        token_hash: str,
        invited_by: uuid.UUID,
        expires_at: datetime,
    ) -> Invitation: ...

    def get_invitation_by_token_hash(self, token_hash: str) -> Invitation | None: ...

    def revoke_open_invitations(self, scope: TenantScope, email: str, at: datetime) -> None: ...

    def mark_invitation_accepted(self, invitation_id: uuid.UUID, at: datetime) -> None: ...
