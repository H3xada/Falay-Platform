"""Workspace use cases: create, resolve access, invite, accept, manage members.

Authorization rule: a caller who is not an *active* member of a workspace gets
NOT_FOUND (never FORBIDDEN), so workspace ids cannot be probed across tenants.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from backend.modules.organizations.domain.models import (
    Access,
    Invitation,
    Membership,
    Organization,
    Role,
    can_invite,
    can_manage_members,
    can_view_members,
)
from backend.modules.organizations.ports.store import OrganizationsStore
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.contracts.tenancy import TenantScope

INVITATION_TTL = timedelta(days=7)


def utcnow() -> datetime:
    return datetime.now(UTC)


def _field_error(field: str, message: str) -> DomainError:
    return DomainError(
        ErrorCode.VALIDATION_ERROR, message, {"fields": [{"loc": [field], "message": message}]}
    )


def _not_found() -> DomainError:
    return DomainError(ErrorCode.NOT_FOUND, "Workspace not found")


def _forbidden(message: str) -> DomainError:
    return DomainError(ErrorCode.FORBIDDEN, message)


def validate_workspace(name: str, timezone: str) -> tuple[str, str]:
    clean = " ".join(name.split())
    if not clean or len(clean) > 200:
        raise _field_error("name", "Workspace name must be 1-200 characters")
    try:
        ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise _field_error("timezone", "Unknown IANA timezone, e.g. Asia/Dubai") from exc
    return clean, timezone


def create_workspace(
    store: OrganizationsStore, user_id: uuid.UUID, name: str, timezone: str
) -> tuple[Organization, Membership]:
    clean, tz = validate_workspace(name, timezone)
    org = store.create_organization(clean, tz)
    membership = store.add_membership(TenantScope(org.id), user_id, Role.ADMIN)
    return org, membership


def resolve_access(
    store: OrganizationsStore, organization_id: uuid.UUID, user_id: uuid.UUID
) -> Access:
    membership = store.find_membership_for_user(organization_id, user_id)
    if membership is None or not membership.active:
        raise _not_found()
    return Access(TenantScope(organization_id), membership.id, user_id, membership.role)


def require_member_viewer(access: Access) -> None:
    if not can_view_members(access.role):
        raise _forbidden("Only admins and managers can view the member list")


@dataclass(frozen=True)
class IssuedInvitation:
    invitation: Invitation
    token: str  # raw token, returned once to the inviting admin


def invite(
    store: OrganizationsStore,
    access: Access,
    email: str,
    role: Role,
    existing_member_user_ids: set[uuid.UUID],
    invited_user_id: uuid.UUID | None,
    now: datetime | None = None,
) -> IssuedInvitation:
    """``email`` must already be normalized by the identity module."""
    if not can_invite(access.role):
        raise _forbidden("Only admins can invite members")
    if invited_user_id is not None and invited_user_id in existing_member_user_ids:
        raise DomainError(ErrorCode.CONFLICT, "This person is already a member of the workspace")
    now = now or utcnow()
    store.revoke_open_invitations(access.scope, email, now)  # newest link wins
    token = secrets.token_urlsafe(32)
    invitation = store.create_invitation(
        access.scope,
        email,
        role,
        hashlib.sha256(token.encode()).hexdigest(),
        access.membership_id,
        now + INVITATION_TTL,
    )
    return IssuedInvitation(invitation, token)


def find_open_invitation(
    store: OrganizationsStore, token: str, now: datetime | None = None
) -> Invitation:
    invitation = store.get_invitation_by_token_hash(hashlib.sha256(token.encode()).hexdigest())
    if invitation is None or not invitation.is_open(now or utcnow()):
        raise DomainError(ErrorCode.NOT_FOUND, "This invitation is invalid or has expired")
    return invitation


def accept_invitation(
    store: OrganizationsStore,
    invitation: Invitation,
    user_id: uuid.UUID,
    now: datetime | None = None,
) -> Membership:
    scope = TenantScope(invitation.organization_id)
    existing = store.find_membership_for_user(invitation.organization_id, user_id)
    if existing is not None:
        raise DomainError(ErrorCode.CONFLICT, "You are already a member of this workspace")
    membership = store.add_membership(scope, user_id, invitation.role)
    store.mark_invitation_accepted(invitation.id, now or utcnow())
    return membership


def update_member(
    store: OrganizationsStore,
    access: Access,
    membership_id: uuid.UUID,
    role: Role | None,
    active: bool | None,
) -> Membership:
    if not can_manage_members(access.role):
        raise _forbidden("Only admins can change member roles or access")
    target = store.get_membership(access.scope, membership_id)
    if target is None:
        raise DomainError(ErrorCode.NOT_FOUND, "Member not found")
    new_role = role or target.role
    new_active = target.active if active is None else active
    removes_admin = (
        target.role is Role.ADMIN
        and target.active
        and (new_role is not Role.ADMIN or not new_active)
    )
    if removes_admin and store.count_active_admins(access.scope) <= 1:
        raise DomainError(
            ErrorCode.CONFLICT,
            "A workspace must keep at least one active admin",
            {"reason": "LAST_ADMIN"},
        )
    store.update_membership(access.scope, membership_id, new_role, new_active)
    return Membership(target.id, target.organization_id, target.user_id, new_role, new_active)
