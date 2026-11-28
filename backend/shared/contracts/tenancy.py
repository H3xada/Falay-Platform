"""Workspace (tenant) scoping primitive.

Every repository operation on tenant-owned data takes a :class:`TenantScope`. The
scope is derived server-side from the authenticated membership (M1-01), never from
an unverified client-supplied workspace id.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TenantScope:
    organization_id: uuid.UUID
