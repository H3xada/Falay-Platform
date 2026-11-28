"""/me, /organizations, /invitations routes."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from backend.modules.identity.public import (
    AuthConfigDep,
    CurrentPrincipal,
    IdentityStoreDep,
    InvalidEmailError,
    OptionalPrincipal,
    normalize_email,
    set_initial_password_or_verify_owner,
)
from backend.modules.organizations.api.dependencies import OrgAccess, OrgStoreDep
from backend.modules.organizations.application import workspaces
from backend.modules.organizations.domain.models import Role
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.contracts.tenancy import TenantScope
from backend.shared.infrastructure.web import DbSession

router = APIRouter(tags=["workspaces"])


# ---------- schemas ----------
class WorkspaceSummary(BaseModel):
    organization_id: uuid.UUID
    name: str
    timezone: str
    membership_id: uuid.UUID
    role: Role


class MeOut(BaseModel):
    user_id: uuid.UUID
    email: str
    csrf_token: str = Field(description="Send as X-CSRF-Token on unsafe cookie-authenticated calls")
    workspaces: list[WorkspaceSummary]


class CreateWorkspaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    timezone: str = Field(default="UTC", max_length=64)


class InviteIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    role: Role = Role.EMPLOYEE


class InvitationOut(BaseModel):
    invitation_id: uuid.UUID
    email: str
    role: Role
    expires_at: datetime
    invite_token: str = Field(description="Shown once. Share it with the invitee privately.")


class AcceptInvitationIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str | None = Field(default=None, max_length=256)


class MemberOut(BaseModel):
    membership_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    role: Role
    active: bool


class UpdateMemberIn(BaseModel):
    role: Role | None = None
    active: bool | None = None


# ---------- routes ----------
@router.get("/me", response_model=MeOut, operation_id="getMe")
def get_me(principal: CurrentPrincipal, store: OrgStoreDep) -> MeOut:
    return MeOut(
        user_id=principal.user_id,
        email=principal.email,
        csrf_token=principal.csrf_token,
        workspaces=[
            WorkspaceSummary(
                organization_id=org.id,
                name=org.name,
                timezone=org.timezone,
                membership_id=m.id,
                role=m.role,
            )
            for org, m in store.list_active_workspaces_for_user(principal.user_id)
        ],
    )


@router.post(
    "/organizations",
    status_code=status.HTTP_201_CREATED,
    response_model=WorkspaceSummary,
    operation_id="createOrganization",
)
def create_organization(
    body: CreateWorkspaceIn, principal: CurrentPrincipal, store: OrgStoreDep, db: DbSession
) -> WorkspaceSummary:
    org, membership = workspaces.create_workspace(
        store, principal.user_id, body.name, body.timezone
    )
    db.commit()
    return WorkspaceSummary(
        organization_id=org.id,
        name=org.name,
        timezone=org.timezone,
        membership_id=membership.id,
        role=membership.role,
    )


@router.get(
    "/organizations/{org_id}", response_model=WorkspaceSummary, operation_id="getOrganization"
)
def get_organization(access: OrgAccess, store: OrgStoreDep) -> WorkspaceSummary:
    org = store.get_organization(access.scope)
    if org is None:  # pragma: no cover - membership implies the org exists
        raise DomainError(ErrorCode.NOT_FOUND, "Workspace not found")
    return WorkspaceSummary(
        organization_id=org.id,
        name=org.name,
        timezone=org.timezone,
        membership_id=access.membership_id,
        role=access.role,
    )


@router.post(
    "/organizations/{org_id}/invites",
    status_code=status.HTTP_201_CREATED,
    response_model=InvitationOut,
    operation_id="createInvitation",
)
def create_invitation(
    body: InviteIn,
    access: OrgAccess,
    store: OrgStoreDep,
    identity: IdentityStoreDep,
    db: DbSession,
) -> InvitationOut:
    try:
        email = normalize_email(body.email)
    except InvalidEmailError as exc:
        raise DomainError(
            ErrorCode.VALIDATION_ERROR,
            "Invalid email address",
            {"fields": [{"loc": ["email"], "message": "Invalid email address"}]},
        ) from exc
    invited_user = identity.get_user_by_email(email)
    member_user_ids = {m.user_id for m in store.list_memberships(access.scope)}
    issued = workspaces.invite(
        store,
        access,
        email,
        body.role,
        member_user_ids,
        invited_user.id if invited_user else None,
    )
    db.commit()
    return InvitationOut(
        invitation_id=issued.invitation.id,
        email=issued.invitation.email,
        role=issued.invitation.role,
        expires_at=issued.invitation.expires_at,
        invite_token=issued.token,
    )


@router.post(
    "/invitations/accept", response_model=WorkspaceSummary, operation_id="acceptInvitation"
)
def accept_invitation(
    body: AcceptInvitationIn,
    principal: OptionalPrincipal,
    store: OrgStoreDep,
    identity: IdentityStoreDep,
    config: AuthConfigDep,
    db: DbSession,
) -> WorkspaceSummary:
    invitation = workspaces.find_open_invitation(store, body.token)
    user = set_initial_password_or_verify_owner(
        identity, config.hasher, invitation.email, body.password, principal
    )
    membership = workspaces.accept_invitation(store, invitation, user.id)
    org = store.get_organization(TenantScope(invitation.organization_id))
    if org is None:  # pragma: no cover - FK guarantees existence
        raise DomainError(ErrorCode.NOT_FOUND, "Workspace not found")
    db.commit()
    return WorkspaceSummary(
        organization_id=org.id,
        name=org.name,
        timezone=org.timezone,
        membership_id=membership.id,
        role=membership.role,
    )


@router.get(
    "/organizations/{org_id}/members",
    response_model=list[MemberOut],
    operation_id="listMembers",
)
def list_members(
    access: OrgAccess, store: OrgStoreDep, identity: IdentityStoreDep
) -> list[MemberOut]:
    workspaces.require_member_viewer(access)
    members = store.list_memberships(access.scope)
    users = identity.get_users([m.user_id for m in members])
    return [
        MemberOut(
            membership_id=m.id,
            user_id=m.user_id,
            email=users[m.user_id].email if m.user_id in users else "",
            role=m.role,
            active=m.active,
        )
        for m in members
    ]


@router.patch(
    "/organizations/{org_id}/members/{membership_id}",
    response_model=MemberOut,
    operation_id="updateMember",
)
def update_member(
    membership_id: uuid.UUID,
    body: UpdateMemberIn,
    access: OrgAccess,
    store: OrgStoreDep,
    identity: IdentityStoreDep,
    db: DbSession,
) -> MemberOut:
    updated = workspaces.update_member(store, access, membership_id, body.role, body.active)
    db.commit()
    user = identity.get_user(updated.user_id)
    return MemberOut(
        membership_id=updated.id,
        user_id=updated.user_id,
        email=user.email if user else "",
        role=updated.role,
        active=updated.active,
    )
