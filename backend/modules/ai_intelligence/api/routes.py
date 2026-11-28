from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from backend.modules.ai_intelligence.application.analyze import analyze_task
from backend.modules.ai_intelligence.domain.analysis import (
    FallbackReason,
    Locale,
    SkillRef,
    TaskAnalysis,
)
from backend.modules.ai_intelligence.domain.review import (
    Decision,
    ProposalRecord,
    ReviewRuleError,
    check_decision,
    input_digest,
)
from backend.modules.ai_intelligence.domain.settings import (
    Preset,
    Protocol,
    SettingsMode,
    WorkspaceAISettings,
)
from backend.modules.ai_intelligence.infrastructure.proposal_store import SqlProposalStore
from backend.modules.ai_intelligence.infrastructure.providers import ANTHROPIC_DEFAULT_URL
from backend.modules.ai_intelligence.infrastructure.runtime import AIRuntime
from backend.modules.ai_intelligence.infrastructure.settings_store import SqlAISettingsStore
from backend.modules.ai_intelligence.infrastructure.url_guard import (
    PrivateAddressError,
    UnsafeUrlError,
    check_url,
)
from backend.modules.employees.public import list_skills
from backend.modules.organizations.public import Access, OrgAccess, Role, require_people_manager
from backend.modules.tasks.public import task_exists
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.infrastructure.web import DbSession

router = APIRouter(prefix="/organizations/{org_id}/ai", tags=["ai"])

TEST_TITLE = "Write a short welcome note for a new team member"
TEST_DESCRIPTION = "Two paragraphs: who we are and what their first week looks like."


class AIStatus(BaseModel):
    enabled: bool
    provider: str | None
    model: str | None


class TaskAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    description: str = Field(default="", max_length=20000)
    locale: Locale = "en"


class AISettingsOut(BaseModel):
    mode: SettingsMode
    protocol: Protocol | None
    preset: Preset | None
    base_url: str | None
    model: str | None
    has_api_key: bool
    server_default_available: bool
    server_provider: str | None
    server_model: str | None
    private_network_allowed: bool
    can_store_keys: bool
    updated_at: datetime | None


Text200 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class AISettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: SettingsMode
    protocol: Protocol | None = None
    preset: Preset | None = None
    base_url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None
    model: Text200 | None = None
    # Write-only. Omit to keep the saved key; send clear_api_key to remove it.
    api_key: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
        | None
    ) = None
    clear_api_key: bool = False


class AITestResult(BaseModel):
    ok: bool
    reason: FallbackReason | None
    duration_ms: int | None
    model: str | None


def runtime(request: Request) -> AIRuntime:
    value: AIRuntime | None = getattr(request.app.state, "ai_runtime", None)
    if value is None:
        value = AIRuntime()
        request.app.state.ai_runtime = value
    return value


def _require_admin(access: Access) -> None:
    if access.role != Role.ADMIN:
        raise DomainError(ErrorCode.FORBIDDEN, "Only workspace admins can manage AI settings")


def _settings_out(settings: WorkspaceAISettings, rt: AIRuntime) -> AISettingsOut:
    server = rt.server_model
    return AISettingsOut(
        mode=settings.mode,
        protocol=settings.protocol,
        preset=settings.preset,
        base_url=settings.base_url,
        model=settings.model,
        has_api_key=settings.api_key_ciphertext is not None,
        server_default_available=server is not None,
        server_provider=server.provider if server else None,
        server_model=server.model if server else None,
        private_network_allowed=rt.allow_private_network,
        can_store_keys=rt.secret_box is not None,
        updated_at=settings.updated_at,
    )


def _apply(current: WorkspaceAISettings, body: AISettingsIn, rt: AIRuntime) -> WorkspaceAISettings:
    """Validate a change and return the new settings (key encrypted). Raises DomainError."""
    base_url = body.base_url or None
    if body.mode == "custom":
        if body.protocol is None or not body.model:
            raise DomainError(ErrorCode.VALIDATION_ERROR, "Enter the model name")
        if body.protocol == "anthropic" and base_url is None:
            base_url = ANTHROPIC_DEFAULT_URL
        if base_url is None:
            raise DomainError(ErrorCode.VALIDATION_ERROR, "Enter the service address (base URL)")
    if base_url is not None and body.mode == "custom":
        try:
            check_url(base_url, allow_private=rt.allow_private_network)
        except PrivateAddressError as exc:
            raise DomainError(
                ErrorCode.VALIDATION_ERROR,
                "This server does not allow AI services on private or local network addresses",
            ) from exc
        except UnsafeUrlError as exc:
            raise DomainError(
                ErrorCode.VALIDATION_ERROR,
                "The service address must be a plain http:// or https:// address",
            ) from exc
    if body.mode == "server" and rt.server_model is None:
        raise DomainError(
            ErrorCode.VALIDATION_ERROR,
            "This server has no default AI set up. Choose another option.",
        )
    ciphertext = None if body.clear_api_key else current.api_key_ciphertext
    if body.api_key is not None:
        if rt.secret_box is None:
            raise DomainError(
                ErrorCode.SERVICE_UNAVAILABLE,
                "This server cannot store API keys until ZORVAK_SECRET_KEY is set",
            )
        ciphertext = rt.secret_box.encrypt(body.api_key)
    return WorkspaceAISettings(
        organization_id=current.organization_id,
        mode=body.mode,
        protocol=body.protocol,
        preset=body.preset,
        base_url=base_url,
        model=body.model,
        api_key_ciphertext=ciphertext,
        updated_at=current.updated_at,
        updated_by=current.updated_by,
    )


def _check_rate(rt: AIRuntime, access: Access) -> None:
    key = f"ai:{access.scope.organization_id}"
    if rt.limiter.is_limited(key):
        raise DomainError(
            ErrorCode.RATE_LIMITED, "Too many AI requests. Please wait a minute and try again."
        )
    rt.limiter.hit(key)


@router.get("/status", response_model=AIStatus, operation_id="getAiStatus")
def get_status(access: OrgAccess, db: DbSession, request: Request) -> AIStatus:
    rt = runtime(request)
    model, _ = rt.model_for(SqlAISettingsStore(db).get(access.scope.organization_id))
    if model is None:
        return AIStatus(enabled=False, provider=None, model=None)
    return AIStatus(enabled=True, provider=model.provider, model=model.model)


@router.get("/settings", response_model=AISettingsOut, operation_id="getAiSettings")
def get_settings(access: OrgAccess, db: DbSession, request: Request) -> AISettingsOut:
    _require_admin(access)
    settings = SqlAISettingsStore(db).get(access.scope.organization_id)
    return _settings_out(settings, runtime(request))


@router.put("/settings", response_model=AISettingsOut, operation_id="saveAiSettings")
def save_settings(
    body: AISettingsIn, access: OrgAccess, db: DbSession, request: Request
) -> AISettingsOut:
    _require_admin(access)
    rt = runtime(request)
    store = SqlAISettingsStore(db)
    saved = store.save(
        _apply(store.get(access.scope.organization_id), body, rt), access.membership_id
    )
    db.commit()
    return _settings_out(saved, rt)


@router.post("/settings/test", response_model=AITestResult, operation_id="testAiSettings")
def test_settings(
    body: AISettingsIn, access: OrgAccess, db: DbSession, request: Request
) -> AITestResult:
    """Run one fixed, fictional analysis with the draft settings. Nothing is saved."""
    _require_admin(access)
    rt = runtime(request)
    current = SqlAISettingsStore(db).get(access.scope.organization_id)
    db.rollback()
    draft = _apply(current, body.model_copy(update={"api_key": None}), rt)
    model, reason = rt.model_for(draft, api_key=body.api_key)
    if model is not None:
        _check_rate(rt, access)
    result = analyze_task(
        model,
        title=TEST_TITLE,
        description=TEST_DESCRIPTION,
        skills=[],
        locale="en",
        no_model_reason=reason,
    )
    return AITestResult(
        ok=result.mode == "ai_assisted",
        reason=result.fallback_reason,
        duration_ms=result.duration_ms,
        model=result.model,
    )


@router.post("/task-analysis", response_model=TaskAnalysis, operation_id="analyzeTask")
def analyze(
    body: TaskAnalysisRequest, access: OrgAccess, db: DbSession, request: Request
) -> TaskAnalysis:
    """Propose a structured analysis of a task draft. It is recorded with its versions so a
    later human decision keeps provenance, but nothing on the task changes."""
    require_people_manager(access)
    rt = runtime(request)
    model, reason = rt.model_for(SqlAISettingsStore(db).get(access.scope.organization_id))
    skills = [SkillRef(id=s.id, name=s.name) for s in list_skills(db, access.scope)]
    db.rollback()  # never hold a database transaction open during a model call
    if model is not None:
        _check_rate(rt, access)
    result = analyze_task(
        model,
        title=body.title,
        description=body.description,
        skills=skills,
        locale=body.locale,
        no_model_reason=reason,
    )
    digest = input_digest(body.title, body.description, [s.id for s in skills])
    result.id = SqlProposalStore(db).add(
        access.scope.organization_id, access.membership_id, result, digest
    )
    db.commit()
    return result


class ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Decision
    task_id: UUID | None = None
    effort_hours: Decimal | None = Field(default=None, gt=0, max_digits=9, decimal_places=2)


@router.post(
    "/proposals/{proposal_id}/review", response_model=ProposalRecord, operation_id="reviewProposal"
)
def review_proposal(
    proposal_id: UUID, body: ReviewIn, access: OrgAccess, db: DbSession
) -> ProposalRecord:
    """Record what a person did with a suggestion: used it, changed it, or dismissed it."""
    require_people_manager(access)
    store = SqlProposalStore(db)
    record = store.get(access.scope.organization_id, proposal_id, lock=True)
    if record is None:
        raise DomainError(ErrorCode.NOT_FOUND, "Suggestion not found")
    if body.task_id is not None and not task_exists(db, access.scope, body.task_id):
        raise DomainError(ErrorCode.NOT_FOUND, "Task not found")
    try:
        check_decision(record, body.decision, body.task_id, body.effort_hours)
    except ReviewRuleError as exc:
        raise DomainError(ErrorCode.CONFLICT, str(exc)) from exc
    result = store.review(
        access.scope.organization_id,
        proposal_id,
        access.membership_id,
        body.decision,
        body.task_id,
        body.effort_hours,
    )
    db.commit()
    return result


@router.get("/proposals", response_model=list[ProposalRecord], operation_id="listTaskProposals")
def list_proposals(task_id: UUID, access: OrgAccess, db: DbSession) -> list[ProposalRecord]:
    """Reviewed suggestions linked to a task, newest decision first (provenance)."""
    require_people_manager(access)
    return SqlProposalStore(db).for_task(access.scope.organization_id, task_id)


__all__ = [
    "AISettingsIn",
    "AISettingsOut",
    "AIStatus",
    "AITestResult",
    "ReviewIn",
    "TaskAnalysisRequest",
    "router",
]
