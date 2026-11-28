"""Public interface of the employees module.

Other modules may import ONLY from this file (enforced by scripts/check_boundaries.py).
"""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.modules.employees.api.routes import router
from backend.modules.employees.domain.models import Skill, SkillStatus
from backend.modules.employees.infrastructure.sql_store import SqlEmployeesStore
from backend.modules.employees.infrastructure.workload_read import read_workload_people
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.contracts.tenancy import TenantScope


def validate_task_references(
    session: Session, scope: TenantScope, team_id: UUID | None, skill_ids: list[UUID]
) -> None:
    """Validate canonical references without exposing employees' private tables."""
    store = SqlEmployeesStore(session)
    if team_id is not None and store.get_team(scope, team_id) is None:
        raise DomainError(ErrorCode.NOT_FOUND, "Team not found")
    for skill_id in skill_ids:
        if store.get_skill(scope, skill_id) is None:
            raise DomainError(ErrorCode.NOT_FOUND, "Skill not found")


def list_skills(session: Session, scope: TenantScope) -> list[Skill]:
    """The workspace's canonical skill directory (names only, no per-person data)."""
    return SqlEmployeesStore(session).list_skills(scope)


__all__ = [
    "Skill",
    "SkillStatus",
    "list_skills",
    "read_workload_people",
    "router",
    "validate_task_references",
]
