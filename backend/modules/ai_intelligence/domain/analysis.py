"""Task analysis contract and strict validation of model output (pure, no I/O).

The model only ever *proposes*. Everything it returns is parsed as untrusted data:
unknown fields, impossible ranges, non-finite numbers and skill references outside the
workspace list make the whole output invalid, so the caller falls back explicitly.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)

SCHEMA_VERSION = "task-analysis/1"
PROMPT_VERSION = "task-analysis-prompt/1"
MAX_EFFORT_HOURS = Decimal(2000)

Locale = Literal["en", "ar"]
Mode = Literal["ai_assisted", "deterministic_fallback"]
FallbackReason = Literal["unconfigured", "disabled", "unavailable", "timed_out", "invalid_output"]
Complexity = Literal["low", "medium", "high"]

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
SkillKey = Annotated[str, StringConstraints(pattern=r"^S[0-9]{1,3}$")]


class InvalidModelOutputError(ValueError):
    """The provider answered, but not with a usable, valid analysis."""


class ModelOutput(BaseModel):
    """Exactly what the model must return. Anything else is rejected."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]
    category: ShortText
    complexity: Complexity
    complexity_reason: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)
    ]
    effort_low_hours: Decimal = Field(gt=0, le=MAX_EFFORT_HOURS, allow_inf_nan=False)
    effort_high_hours: Decimal = Field(gt=0, le=MAX_EFFORT_HOURS, allow_inf_nan=False)
    assumptions: list[ShortText] = Field(default_factory=list, max_length=8)
    missing_information: list[ShortText] = Field(default_factory=list, max_length=8)
    clarification_questions: list[ShortText] = Field(default_factory=list, max_length=5)
    skill_keys: list[SkillKey] = Field(default_factory=list, max_length=20)
    unmatched_skills: list[ShortText] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def _ordered_range(self) -> ModelOutput:
        if self.effort_low_hours > self.effort_high_hours:
            raise ValueError("effort_low_hours must not exceed effort_high_hours")
        return self


@dataclass(frozen=True)
class SkillRef:
    id: uuid.UUID
    name: str


class SuggestedSkill(BaseModel):
    id: uuid.UUID
    name: str


class Proposal(BaseModel):
    """A reviewable proposal. Never applied automatically."""

    summary: str
    category: str
    complexity: Complexity
    complexity_reason: str
    effort_low_hours: Decimal
    effort_high_hours: Decimal
    assumptions: list[str]
    missing_information: list[str]
    clarification_questions: list[str]
    suggested_skills: list[SuggestedSkill]
    unmatched_skills: list[str]


class TaskAnalysis(BaseModel):
    # Set once the analysis is recorded; used to record the human decision on it.
    id: uuid.UUID | None = None
    mode: Mode
    fallback_reason: FallbackReason | None = None
    provider: str | None = None
    model: str | None = None
    schema_version: str = SCHEMA_VERSION
    prompt_version: str = PROMPT_VERSION
    locale: Locale
    created_at: datetime
    duration_ms: int | None = None
    proposal: Proposal | None = None


def skill_key(index: int) -> str:
    return f"S{index + 1}"


_FENCE = re.compile(r"^```[a-zA-Z]*\s*|\s*```$")


def _reject_constant(value: str) -> None:
    raise InvalidModelOutputError(f"non-finite number {value}")


def _extract_json_object(raw: str) -> object:
    text = _FENCE.sub("", raw.strip())
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise InvalidModelOutputError("no JSON object in output")
    try:
        return json.loads(text[start : end + 1], parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        raise InvalidModelOutputError("output is not valid JSON") from exc


def _hours(value: Decimal) -> Decimal:
    return max(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), Decimal("0.01"))


def parse_model_output(raw: str, skills: list[SkillRef]) -> Proposal:
    """Validate raw model text against the contract and map skill keys to real ids."""
    data = _extract_json_object(raw)
    try:
        output = ModelOutput.model_validate(data)
    except ValidationError as exc:
        raise InvalidModelOutputError("output does not match the analysis schema") from exc
    by_key = {skill_key(i): skill for i, skill in enumerate(skills)}
    suggested: list[SuggestedSkill] = []
    for key in dict.fromkeys(output.skill_keys):
        skill = by_key.get(key)
        if skill is None:
            raise InvalidModelOutputError("output references a skill outside this workspace")
        suggested.append(SuggestedSkill(id=skill.id, name=skill.name))
    return Proposal(
        summary=output.summary,
        category=output.category,
        complexity=output.complexity,
        complexity_reason=output.complexity_reason,
        effort_low_hours=_hours(output.effort_low_hours),
        effort_high_hours=_hours(output.effort_high_hours),
        assumptions=list(output.assumptions),
        missing_information=list(output.missing_information),
        clarification_questions=list(output.clarification_questions),
        suggested_skills=suggested,
        unmatched_skills=list(dict.fromkeys(output.unmatched_skills)),
    )
