"""Workspace entities and role permissions (pure)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from backend.shared.contracts.tenancy import TenantScope


class Role(StrEnum):
    ADMIN = "admin"
    MANAGER = "manager"
    EMPLOYEE = "employee"


# Permission policy — the single place roles are interpreted. Server-side only.
def can_view_members(role: Role) -> bool:
    return role in (Role.ADMIN, Role.MANAGER)


def can_manage_members(role: Role) -> bool:
    return role is Role.ADMIN


def can_invite(role: Role) -> bool:
    return role is Role.ADMIN


def can_manage_people(role: Role) -> bool:
    """Admins and managers maintain profiles, skills, schedules and time off for others."""
    return role in (Role.ADMIN, Role.MANAGER)


@dataclass(frozen=True)
class Organization:
    id: uuid.UUID
    name: str
    timezone: str


@dataclass(frozen=True)
class Membership:
    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: uuid.UUID
    role: Role
    active: bool


@dataclass(frozen=True)
class Access:
    """The caller's verified membership in one workspace. Derived server-side only."""

    scope: TenantScope
    membership_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


@dataclass(frozen=True)
class Invitation:
    id: uuid.UUID
    organization_id: uuid.UUID
    email: str
    role: Role
    expires_at: datetime
    accepted_at: datetime | None
    revoked_at: datetime | None

    def is_open(self, now: datetime) -> bool:
        return self.accepted_at is None and self.revoked_at is None and now < self.expires_at
