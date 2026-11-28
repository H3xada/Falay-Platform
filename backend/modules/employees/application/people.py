"""Profiles, skills and teams use cases.

Rules:
- Everyone may edit their own display name; job titles are set by admins/managers.
- Anyone may *claim* a skill for themselves (stored as unverified). Only admins and
  managers verify skills, and only verified skills will count for eligibility (M1-05).
- People may remove their own unverified claims; verified skills are removed by managers.
- Teams are created and staffed by admins/managers; a team manager must be an active
  admin or manager of the same workspace.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from backend.modules.employees.domain.models import (
    InvalidTextError,
    PersonSkill,
    Profile,
    Skill,
    SkillStatus,
    Team,
    clean_text,
)
from backend.modules.employees.ports.store import EmployeesStore
from backend.modules.organizations.public import Access, Membership, Role, can_manage_people
from backend.shared.contracts.errors import DomainError, ErrorCode

UNSET: object = object()


def _field_error(exc: InvalidTextError) -> DomainError:
    return DomainError(
        ErrorCode.VALIDATION_ERROR,
        str(exc),
        {"fields": [{"loc": [exc.field], "message": str(exc)}]},
    )


def _text(value: str | None, field: str, max_len: int, *, required: bool = False) -> str | None:
    try:
        return clean_text(value, field, max_len, required=required)
    except InvalidTextError as exc:
        raise _field_error(exc) from exc


def _forbidden(message: str) -> DomainError:
    return DomainError(ErrorCode.FORBIDDEN, message)


# ---------- profiles ----------
def update_profile(
    store: EmployeesStore,
    access: Access,
    target: Membership,
    display_name: object = UNSET,
    job_title: object = UNSET,
) -> Profile:
    manager = can_manage_people(access.role)
    if target.id != access.membership_id and not manager:  # pragma: no cover - guarded upstream
        raise _forbidden("You can only edit your own profile")
    if job_title is not UNSET and not manager:
        raise _forbidden("Only admins and managers can set job titles")
    current = store.get_profiles(access.scope).get(target.id, Profile(target.id, None, None))
    new_name = (
        current.display_name if display_name is UNSET else _text(display_name, "display_name", 120)  # type: ignore[arg-type]
    )
    new_title = (
        current.job_title if job_title is UNSET else _text(job_title, "job_title", 120)  # type: ignore[arg-type]
    )
    return store.upsert_profile(access.scope, target.id, new_name, new_title)


# ---------- skills directory ----------
def create_skill(store: EmployeesStore, access: Access, name: str, category: str | None) -> Skill:
    if not can_manage_people(access.role):
        raise _forbidden("Only admins and managers can add skills to the directory")
    clean_name = _text(name, "name", 80, required=True)
    assert clean_name is not None  # noqa: S101 - required=True guarantees a value
    if store.find_skill_by_name(access.scope, clean_name) is not None:
        raise DomainError(ErrorCode.CONFLICT, "A skill with this name already exists")
    return store.create_skill(access.scope, clean_name, _text(category, "category", 80))


def _skill(store: EmployeesStore, access: Access, skill_id: uuid.UUID) -> Skill:
    skill = store.get_skill(access.scope, skill_id)
    if skill is None:
        raise DomainError(ErrorCode.NOT_FOUND, "Skill not found")
    return skill


def set_person_skill(
    store: EmployeesStore,
    access: Access,
    target: Membership,
    skill_id: uuid.UUID,
    verified: bool,
    now: datetime | None = None,
) -> PersonSkill:
    _skill(store, access, skill_id)
    manager = can_manage_people(access.role)
    existing = store.get_person_skill(access.scope, target.id, skill_id)
    if not manager:
        if target.id != access.membership_id:  # pragma: no cover - guarded upstream
            raise _forbidden("You can only claim skills for yourself")
        if verified:
            raise _forbidden("Only admins and managers can verify skills")
        if existing is not None:
            return existing  # claiming again never downgrades a verified skill
    if verified:
        store.set_person_skill(
            access.scope,
            target.id,
            skill_id,
            SkillStatus.VERIFIED,
            access.membership_id,
            now or datetime.now(UTC),
        )
    else:
        store.set_person_skill(
            access.scope, target.id, skill_id, SkillStatus.UNVERIFIED, None, None
        )
    result = store.get_person_skill(access.scope, target.id, skill_id)
    assert result is not None  # noqa: S101 - just written
    return result


def remove_person_skill(
    store: EmployeesStore, access: Access, target: Membership, skill_id: uuid.UUID
) -> None:
    existing = store.get_person_skill(access.scope, target.id, skill_id)
    if existing is None:
        raise DomainError(ErrorCode.NOT_FOUND, "This person does not have that skill")
    if not can_manage_people(access.role) and existing.status is SkillStatus.VERIFIED:
        raise _forbidden("Ask an admin or manager to remove a verified skill")
    store.remove_person_skill(access.scope, target.id, skill_id)


# ---------- teams ----------
def require_manager(access: Access) -> None:
    if not can_manage_people(access.role):
        raise _forbidden("Only admins and managers can manage teams")


def _check_team_manager(candidate: Membership | None) -> None:
    if candidate is None:
        return
    if not candidate.active or candidate.role not in (Role.ADMIN, Role.MANAGER):
        raise DomainError(
            ErrorCode.VALIDATION_ERROR,
            "Team manager must be an active admin or manager",
            {"fields": [{"loc": ["manager_membership_id"], "message": "Not an active manager"}]},
        )


def create_team(
    store: EmployeesStore, access: Access, name: str, manager: Membership | None
) -> Team:
    require_manager(access)
    clean = _text(name, "name", 200, required=True)
    assert clean is not None  # noqa: S101
    _check_team_manager(manager)
    if store.find_team_by_name(access.scope, clean) is not None:
        raise DomainError(ErrorCode.CONFLICT, "A team with this name already exists")
    return store.create_team(access.scope, clean, manager.id if manager else None)


def get_team(store: EmployeesStore, access: Access, team_id: uuid.UUID) -> Team:
    team = store.get_team(access.scope, team_id)
    if team is None:
        raise DomainError(ErrorCode.NOT_FOUND, "Team not found")
    return team


def update_team(
    store: EmployeesStore,
    access: Access,
    team_id: uuid.UUID,
    name: str | None,
    manager: Membership | object | None = UNSET,
) -> Team:
    require_manager(access)
    team = get_team(store, access, team_id)
    new_name = team.name if name is None else _text(name, "name", 200, required=True)
    assert new_name is not None  # noqa: S101
    if new_name.lower() != team.name.lower():
        other = store.find_team_by_name(access.scope, new_name)
        if other is not None and other.id != team.id:
            raise DomainError(ErrorCode.CONFLICT, "A team with this name already exists")
    if isinstance(manager, Membership) or manager is None:
        _check_team_manager(manager)
        manager_id = manager.id if manager else None
    else:
        manager_id = team.manager_membership_id
    store.update_team(access.scope, team.id, new_name, manager_id)
    return get_team(store, access, team.id)


def add_team_member(
    store: EmployeesStore, access: Access, team_id: uuid.UUID, member: Membership
) -> Team:
    require_manager(access)
    team = get_team(store, access, team_id)
    store.add_team_member(access.scope, team.id, member.id)
    return get_team(store, access, team.id)


def remove_team_member(
    store: EmployeesStore, access: Access, team_id: uuid.UUID, membership_id: uuid.UUID
) -> Team:
    require_manager(access)
    team = get_team(store, access, team_id)
    if not store.remove_team_member(access.scope, team.id, membership_id):
        raise DomainError(ErrorCode.NOT_FOUND, "This person is not in the team")
    return get_team(store, access, team.id)
