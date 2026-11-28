"""Public interface of the organizations module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
Workspace-scoped routes in other modules depend on ``OrgAccess`` for authorization.
"""

from __future__ import annotations

import uuid

from backend.modules.organizations.api.dependencies import OrgAccess, OrgStoreDep
from backend.modules.organizations.api.routes import router
from backend.modules.organizations.application.workspaces import resolve_access
from backend.modules.organizations.domain.models import (
    Access,
    Membership,
    Role,
    can_manage_people,
)
from backend.modules.organizations.infrastructure.sql_store import SqlOrganizationsStore
from backend.shared.contracts.errors import DomainError, ErrorCode


def require_person_access(
    store: SqlOrganizationsStore, access: Access, membership_id: uuid.UUID
) -> Membership:
    """The target membership, if the caller may see it: themselves, or anyone when they
    manage people. Otherwise NOT_FOUND, so employees cannot probe colleagues' ids."""
    target = store.get_membership(access.scope, membership_id)
    if target is None or (target.id != access.membership_id and not can_manage_people(access.role)):
        raise DomainError(ErrorCode.NOT_FOUND, "Person not found")
    return target


def require_people_manager(access: Access) -> None:
    if not can_manage_people(access.role):
        raise DomainError(ErrorCode.FORBIDDEN, "Only admins and managers can do this")


__all__ = [
    "Access",
    "Membership",
    "OrgAccess",
    "OrgStoreDep",
    "Role",
    "SqlOrganizationsStore",
    "can_manage_people",
    "require_people_manager",
    "require_person_access",
    "resolve_access",
    "router",
]
