from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from backend.modules.ai_intelligence.application.analyze import analyze_task
from backend.modules.ai_intelligence.domain.analysis import Locale, SkillRef, TaskAnalysis
from backend.modules.ai_intelligence.ports.provider import TextModel
from backend.modules.employees.public import list_skills
from backend.modules.organizations.public import OrgAccess, require_people_manager
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.infrastructure.rate_limit import SlidingWindowLimiter
from backend.shared.infrastructure.web import DbSession

router = APIRouter(prefix="/organizations/{org_id}/ai", tags=["ai"])

ANALYSES_PER_MINUTE = 20


class AIStatus(BaseModel):
    enabled: bool
    provider: str | None
    model: str | None


class TaskAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    description: str = Field(default="", max_length=20000)
    locale: Locale = "en"


def _model(request: Request) -> TextModel | None:
    model: TextModel | None = getattr(request.app.state, "ai_model", None)
    return model


def _limiter(request: Request) -> SlidingWindowLimiter:
    limiter: SlidingWindowLimiter | None = getattr(request.app.state, "ai_limiter", None)
    if limiter is None:
        limiter = SlidingWindowLimiter(ANALYSES_PER_MINUTE, 60)
        request.app.state.ai_limiter = limiter
    return limiter


@router.get("/status", response_model=AIStatus, operation_id="getAiStatus")
def get_status(access: OrgAccess, request: Request) -> AIStatus:
    model = _model(request)
    if model is None:
        return AIStatus(enabled=False, provider=None, model=None)
    return AIStatus(enabled=True, provider=model.provider, model=model.model)


@router.post("/task-analysis", response_model=TaskAnalysis, operation_id="analyzeTask")
def analyze(
    body: TaskAnalysisRequest, access: OrgAccess, db: DbSession, request: Request
) -> TaskAnalysis:
    """Propose a structured analysis of a task draft. Nothing is saved or applied."""
    require_people_manager(access)
    model = _model(request)
    skills = [SkillRef(id=s.id, name=s.name) for s in list_skills(db, access.scope)]
    db.rollback()  # never hold a database transaction open during a model call
    if model is not None:
        limiter, key = _limiter(request), f"ai:{access.scope.organization_id}"
        if limiter.is_limited(key):
            raise DomainError(
                ErrorCode.RATE_LIMITED, "Too many AI requests. Please wait a minute and try again."
            )
        limiter.hit(key)
    return analyze_task(
        model, title=body.title, description=body.description, skills=skills, locale=body.locale
    )


__all__ = ["AIStatus", "TaskAnalysisRequest", "router"]
