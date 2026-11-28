from typing import Protocol
from uuid import UUID

from backend.modules.tasks.domain.models import Task, TaskContent
from backend.shared.contracts.tenancy import TenantScope


class TasksStore(Protocol):
    def get(self, scope: TenantScope, task_id: UUID, *, lock: bool = False) -> Task | None: ...
    def create(self, scope: TenantScope, content: TaskContent, actor: UUID) -> Task: ...
    def update(
        self, scope: TenantScope, task_id: UUID, version: int, content: TaskContent, actor: UUID
    ) -> Task: ...
