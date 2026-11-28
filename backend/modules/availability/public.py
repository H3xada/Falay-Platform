"""Public interface of the availability module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
The workload engine (M1-04) consumes ``compute_week`` results through this interface.
"""

from backend.modules.availability.api.routes import router
from backend.modules.availability.domain.models import WeekAvailability, compute_week, week_start
from backend.modules.availability.infrastructure.workload_read import (
    read_available_hours,
    read_usual_working_hours,
)

__all__ = [
    "WeekAvailability",
    "compute_week",
    "read_available_hours",
    "read_usual_working_hours",
    "router",
    "week_start",
]
