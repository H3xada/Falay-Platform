"""Public tasks API; assignment writes are intentionally not exposed."""

from backend.modules.tasks.api.routes import router

__all__ = ["router"]
