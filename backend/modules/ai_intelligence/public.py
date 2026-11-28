"""Public interface of the ai_intelligence module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
"""

from backend.modules.ai_intelligence.api.routes import router
from backend.modules.ai_intelligence.domain.analysis import Proposal, TaskAnalysis
from backend.modules.ai_intelligence.infrastructure.providers import AIConfig, build_model
from backend.modules.ai_intelligence.infrastructure.runtime import AIRuntime
from backend.modules.ai_intelligence.infrastructure.secrets import load_secret_box
from backend.modules.ai_intelligence.ports.provider import TextModel

__all__ = [
    "AIConfig",
    "AIRuntime",
    "Proposal",
    "TaskAnalysis",
    "TextModel",
    "build_model",
    "load_secret_box",
    "router",
]
