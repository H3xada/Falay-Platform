from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from backend.modules.employees.public import validate_task_references
from backend.modules.organizations.public import OrgAccess, require_people_manager
from backend.modules.tasks.application import tasks as use_cases
from backend.modules.tasks.domain.models import Allocation, Priority, Task, TaskContent, TaskStatus
from backend.modules.tasks.infrastructure.sql_store import SqlTasksStore
from backend.shared.infrastructure.web import DbSession

router = APIRouter(prefix="/organizations/{org_id}/tasks", tags=["tasks"])


def get_store(db: DbSession) -> SqlTasksStore:
    return SqlTasksStore(db)


StoreDep = Annotated[SqlTasksStore, Depends(get_store)]


class TaskPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(gt=0)
    title: str | None = Field(default=None, max_length=300)
    description: str | None = Field(default=None, max_length=20000)
    priority: Priority | None = None
    status: TaskStatus | None = None
    effort_estimate_hours: Decimal | None = Field(
        default=None, gt=0, max_digits=9, decimal_places=2
    )
    remaining_hours: Decimal | None = Field(default=None, ge=0, max_digits=9, decimal_places=2)
    start_at: AwareDatetime | None = None
    due_at: AwareDatetime | None = None
    team_id: UUID | None = None
    required_skill_ids: list[UUID] | None = Field(default=None, max_length=100)
    allocations: list[Allocation] | None = Field(default=None, max_length=260)


@router.get("", response_model=list[Task], operation_id="listTasks")
def list_tasks(
    access: OrgAccess,
    store: StoreDep,
    db: DbSession,
    search: str = Query(default="", max_length=300),
    status: TaskStatus | None = None,
    priority: Priority | None = None,
    team_id: UUID | None = None,
    view: Literal["all", "mine", "unassigned", "estimate_needed"] = "all",
    sort: Literal["due_at", "title", "effort", "status"] = "due_at",
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Task]:
    if team_id is not None:
        validate_task_references(db, access.scope, team_id, [])
    return store.list_tasks(
        access,
        search=search,
        status=status,
        priority=priority,
        team_id=team_id,
        view=view,
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=Task, status_code=201, operation_id="createTask")
def create_task(body: TaskContent, access: OrgAccess, store: StoreDep, db: DbSession) -> Task:
    require_people_manager(access)
    validate_task_references(db, access.scope, body.team_id, body.required_skill_ids)
    result = use_cases.create(store, access, body)
    db.commit()
    return result


@router.get("/{task_id}", response_model=Task, operation_id="getTask")
def get_task(task_id: UUID, access: OrgAccess, store: StoreDep) -> Task:
    return use_cases.require_visible(store.get(access.scope, task_id), access)


@router.patch("/{task_id}", response_model=Task, operation_id="updateTask")
def update_task(
    task_id: UUID, body: TaskPatch, access: OrgAccess, store: StoreDep, db: DbSession
) -> Task:
    content = use_cases.prepare_update(
        store,
        access,
        task_id,
        body.version,
        body.model_dump(exclude_unset=True, exclude={"version"}),
    )
    validate_task_references(db, access.scope, content.team_id, content.required_skill_ids)
    result = store.update(access.scope, task_id, body.version, content, access.membership_id)
    db.commit()
    return result
