"""Workspace access dependency reused by every workspace-scoped route in every module."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends

from backend.modules.identity.public import CurrentPrincipal
from backend.modules.organizations.application import workspaces
from backend.modules.organizations.domain.models import Access
from backend.modules.organizations.infrastructure.sql_store import SqlOrganizationsStore
from backend.shared.infrastructure.web import DbSession


def get_org_store(db: DbSession) -> SqlOrganizationsStore:
    return SqlOrganizationsStore(db)


OrgStoreDep = Annotated[SqlOrganizationsStore, Depends(get_org_store)]


def get_access(org_id: uuid.UUID, principal: CurrentPrincipal, store: OrgStoreDep) -> Access:
    """Resolves the caller's membership for ``{org_id}``; 404 when not an active member."""
    return workspaces.resolve_access(store, org_id, principal.user_id)


OrgAccess = Annotated[Access, Depends(get_access)]
