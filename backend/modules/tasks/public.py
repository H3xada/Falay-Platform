"""Public tasks API; assignment writes are intentionally not exposed."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.modules.tasks.api.routes import router
from backend.modules.tasks.domain.workload import PlannedTask
from backend.modules.tasks.infrastructure.sql_store import SqlTasksStore
from backend.modules.tasks.infrastructure.workload_read import read_planned_tasks
from backend.shared.contracts.tenancy import TenantScope


def task_exists(session: Session, scope: TenantScope, task_id: UUID) -> bool:
    return SqlTasksStore(session).get(scope, task_id) is not None


__all__ = ["PlannedTask", "read_planned_tasks", "router", "task_exists"]
