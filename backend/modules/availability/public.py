"""Public interface of the availability module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
The workload engine (M1-04) consumes ``compute_week`` results through this interface.
"""

from backend.modules.availability.api.routes import router
from backend.modules.availability.domain.models import WeekAvailability, compute_week, week_start

__all__ = ["WeekAvailability", "compute_week", "router", "week_start"]
