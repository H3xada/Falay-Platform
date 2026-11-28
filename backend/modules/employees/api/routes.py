"""People, skills and teams routes (workspace-scoped)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, Field

from backend.modules.employees.application import people
from backend.modules.employees.domain.models import SkillStatus, Team
from backend.modules.employees.infrastructure.sql_store import SqlEmployeesStore
from backend.modules.identity.public import IdentityStoreDep
from backend.modules.organizations.public import (
    Access,
    Membership,
    OrgAccess,
    OrgStoreDep,
    Role,
    SqlOrganizationsStore,
    can_manage_people,
    require_person_access,
)
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.infrastructure.web import DbSession

router = APIRouter(prefix="/organizations/{org_id}", tags=["people"])


def get_store(db: DbSession) -> SqlEmployeesStore:
    return SqlEmployeesStore(db)


StoreDep = Annotated[SqlEmployeesStore, Depends(get_store)]


# ---------- schemas ----------
class SkillOut(BaseModel):
    id: uuid.UUID
    name: str
    category: str | None


class PersonSkillOut(BaseModel):
    skill_id: uuid.UUID
    name: str
    category: str | None
    status: SkillStatus


class PersonOut(BaseModel):
    membership_id: uuid.UUID
    email: str
    display_name: str | None
    job_title: str | None
    role: Role
    active: bool
    skills: list[PersonSkillOut]
    team_ids: list[uuid.UUID]


class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, max_length=200)
    job_title: str | None = Field(default=None, max_length=200)


class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category: str | None = Field(default=None, max_length=200)


class PersonSkillIn(BaseModel):
    verified: bool = False


class TeamOut(BaseModel):
    id: uuid.UUID
    name: str
    manager_membership_id: uuid.UUID | None
    member_ids: list[uuid.UUID] = Field(
        description="All members for admins/managers; employees only see themselves."
    )


class TeamIn(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    manager_membership_id: uuid.UUID | None = None


class TeamPatch(BaseModel):
    name: str | None = Field(default=None, max_length=300)
    manager_membership_id: uuid.UUID | None = None


# ---------- helpers ----------
def _people(
    access: Access,
    org_store: SqlOrganizationsStore,
    store: SqlEmployeesStore,
    identity: IdentityStoreDep,
    only: set[uuid.UUID] | None = None,
) -> list[PersonOut]:
    memberships = [
        m for m in org_store.list_memberships(access.scope) if only is None or m.id in only
    ]
    users = identity.get_users([m.user_id for m in memberships])
    profiles = store.get_profiles(access.scope)
    skills_by_person: dict[uuid.UUID, list[PersonSkillOut]] = {}
    for ps in store.list_person_skills(access.scope):
        skills_by_person.setdefault(ps.membership_id, []).append(
            PersonSkillOut(
                skill_id=ps.skill.id,
                name=ps.skill.name,
                category=ps.skill.category,
                status=ps.status,
            )
        )
    teams_by_person: dict[uuid.UUID, list[uuid.UUID]] = {}
    for team in store.list_teams(access.scope):
        for mid in team.member_ids:
            teams_by_person.setdefault(mid, []).append(team.id)
    result = []
    for m in memberships:
        profile = profiles.get(m.id)
        result.append(
            PersonOut(
                membership_id=m.id,
                email=users[m.user_id].email if m.user_id in users else "",
                display_name=profile.display_name if profile else None,
                job_title=profile.job_title if profile else None,
                role=m.role,
                active=m.active,
                skills=skills_by_person.get(m.id, []),
                team_ids=teams_by_person.get(m.id, []),
            )
        )
    return result


def _person(
    access: Access,
    org_store: SqlOrganizationsStore,
    store: SqlEmployeesStore,
    identity: IdentityStoreDep,
    membership_id: uuid.UUID,
) -> PersonOut:
    return _people(access, org_store, store, identity, only={membership_id})[0]


def _team_out(team: Team, access: Access) -> TeamOut:
    visible = (
        list(team.member_ids)
        if can_manage_people(access.role)
        else [m for m in team.member_ids if m == access.membership_id]
    )
    return TeamOut(
        id=team.id,
        name=team.name,
        manager_membership_id=team.manager_membership_id,
        member_ids=visible,
    )


def _team_manager(
    org_store: SqlOrganizationsStore, access: Access, membership_id: uuid.UUID | None
) -> Membership | None:
    if membership_id is None:
        return None
    member = org_store.get_membership(access.scope, membership_id)
    if member is None:
        raise DomainError(
            ErrorCode.VALIDATION_ERROR,
            "Team manager must be an active admin or manager",
            {"fields": [{"loc": ["manager_membership_id"], "message": "Unknown member"}]},
        )
    return member


# ---------- people ----------
@router.get("/people", response_model=list[PersonOut], operation_id="listPeople")
def list_people(
    access: OrgAccess, org_store: OrgStoreDep, store: StoreDep, identity: IdentityStoreDep
) -> list[PersonOut]:
    only = None if can_manage_people(access.role) else {access.membership_id}
    return _people(access, org_store, store, identity, only)


@router.get("/people/{membership_id}", response_model=PersonOut, operation_id="getPerson")
def get_person(
    membership_id: uuid.UUID,
    access: OrgAccess,
    org_store: OrgStoreDep,
    store: StoreDep,
    identity: IdentityStoreDep,
) -> PersonOut:
    target = require_person_access(org_store, access, membership_id)
    return _person(access, org_store, store, identity, target.id)


@router.patch("/people/{membership_id}", response_model=PersonOut, operation_id="updatePerson")
def update_person(
    membership_id: uuid.UUID,
    body: ProfilePatch,
    access: OrgAccess,
    org_store: OrgStoreDep,
    store: StoreDep,
    identity: IdentityStoreDep,
    db: DbSession,
) -> PersonOut:
    target = require_person_access(org_store, access, membership_id)
    sent = body.model_fields_set
    people.update_profile(
        store,
        access,
        target,
        display_name=body.display_name if "display_name" in sent else people.UNSET,
        job_title=body.job_title if "job_title" in sent else people.UNSET,
    )
    db.commit()
    return _person(access, org_store, store, identity, target.id)


# ---------- skills ----------
@router.get("/skills", response_model=list[SkillOut], operation_id="listSkills")
def list_skills(access: OrgAccess, store: StoreDep) -> list[SkillOut]:
    return [
        SkillOut(id=s.id, name=s.name, category=s.category) for s in store.list_skills(access.scope)
    ]


@router.post(
    "/skills",
    status_code=status.HTTP_201_CREATED,
    response_model=SkillOut,
    operation_id="createSkill",
)
def create_skill(body: SkillIn, access: OrgAccess, store: StoreDep, db: DbSession) -> SkillOut:
    skill = people.create_skill(store, access, body.name, body.category)
    db.commit()
    return SkillOut(id=skill.id, name=skill.name, category=skill.category)


@router.put(
    "/people/{membership_id}/skills/{skill_id}",
    response_model=PersonOut,
    operation_id="setPersonSkill",
)
def set_person_skill(
    membership_id: uuid.UUID,
    skill_id: uuid.UUID,
    body: PersonSkillIn,
    access: OrgAccess,
    org_store: OrgStoreDep,
    store: StoreDep,
    identity: IdentityStoreDep,
    db: DbSession,
) -> PersonOut:
    target = require_person_access(org_store, access, membership_id)
    people.set_person_skill(store, access, target, skill_id, body.verified)
    db.commit()
    return _person(access, org_store, store, identity, target.id)


@router.delete(
    "/people/{membership_id}/skills/{skill_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="removePersonSkill",
)
def remove_person_skill(
    membership_id: uuid.UUID,
    skill_id: uuid.UUID,
    access: OrgAccess,
    org_store: OrgStoreDep,
    store: StoreDep,
    db: DbSession,
) -> Response:
    target = require_person_access(org_store, access, membership_id)
    people.remove_person_skill(store, access, target, skill_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- teams ----------
@router.get("/teams", response_model=list[TeamOut], operation_id="listTeams")
def list_teams(access: OrgAccess, store: StoreDep) -> list[TeamOut]:
    return [_team_out(t, access) for t in store.list_teams(access.scope)]


@router.post(
    "/teams", status_code=status.HTTP_201_CREATED, response_model=TeamOut, operation_id="createTeam"
)
def create_team(
    body: TeamIn, access: OrgAccess, org_store: OrgStoreDep, store: StoreDep, db: DbSession
) -> TeamOut:
    people.require_manager(access)
    manager = _team_manager(org_store, access, body.manager_membership_id)
    team = people.create_team(store, access, body.name, manager)
    db.commit()
    return _team_out(team, access)


@router.patch("/teams/{team_id}", response_model=TeamOut, operation_id="updateTeam")
def update_team(
    team_id: uuid.UUID,
    body: TeamPatch,
    access: OrgAccess,
    org_store: OrgStoreDep,
    store: StoreDep,
    db: DbSession,
) -> TeamOut:
    people.require_manager(access)
    manager: object = people.UNSET
    if "manager_membership_id" in body.model_fields_set:
        manager = _team_manager(org_store, access, body.manager_membership_id)
    team = people.update_team(store, access, team_id, body.name, manager)
    db.commit()
    return _team_out(team, access)


@router.put(
    "/teams/{team_id}/members/{membership_id}",
    response_model=TeamOut,
    operation_id="addTeamMember",
)
def add_team_member(
    team_id: uuid.UUID,
    membership_id: uuid.UUID,
    access: OrgAccess,
    org_store: OrgStoreDep,
    store: StoreDep,
    db: DbSession,
) -> TeamOut:
    people.require_manager(access)
    member = require_person_access(org_store, access, membership_id)
    team = people.add_team_member(store, access, team_id, member)
    db.commit()
    return _team_out(team, access)


@router.delete(
    "/teams/{team_id}/members/{membership_id}",
    response_model=TeamOut,
    operation_id="removeTeamMember",
)
def remove_team_member(
    team_id: uuid.UUID,
    membership_id: uuid.UUID,
    access: OrgAccess,
    store: StoreDep,
    db: DbSession,
) -> TeamOut:
    team = people.remove_team_member(store, access, team_id, membership_id)
    db.commit()
    return _team_out(team, access)
