"""Public interface of the employees module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
"""

from backend.modules.employees.api.routes import router
from backend.modules.employees.domain.models import SkillStatus

__all__ = ["SkillStatus", "router"]
