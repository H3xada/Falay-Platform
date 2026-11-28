"""Public interface of the workload module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
"""

from backend.modules.workload.api.routes import router
from backend.modules.workload.domain.weekly import (
    PlannedHours,
    TaskLoad,
    WeeklyWorkload,
    WorkloadInputError,
    WorkloadWarning,
    calculate_week,
)

__all__ = [
    "PlannedHours",
    "TaskLoad",
    "WeeklyWorkload",
    "WorkloadInputError",
    "WorkloadWarning",
    "calculate_week",
    "router",
]
