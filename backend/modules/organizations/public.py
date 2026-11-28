"""Public interface of the organizations module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
Workspace-scoped routes in other modules depend on ``OrgAccess`` for authorization.
"""

from backend.modules.organizations.api.dependencies import OrgAccess
from backend.modules.organizations.api.routes import router
from backend.modules.organizations.domain.models import Access, Role

__all__ = ["Access", "OrgAccess", "Role", "router"]
