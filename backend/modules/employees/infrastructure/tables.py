"""Tables owned by the employees module: teams, profiles and skills."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    Table,
    UniqueConstraint,
    Uuid,
    func,
)

from backend.shared.infrastructure.columns import (
    id_column,
    organization_id_column,
    timestamp_columns,
)
from backend.shared.infrastructure.db import metadata

teams = Table(
    "teams",
    metadata,
    id_column(),
    organization_id_column(),
    Column("name", String(200), nullable=False),
    Column("manager_membership_id", Uuid(as_uuid=True), nullable=True),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "id"),
    CheckConstraint("length(btrim(name)) > 0", name="name_not_blank"),
    # A team's manager must belong to the same workspace.
    ForeignKeyConstraint(
        ["organization_id", "manager_membership_id"],
        ["memberships.organization_id", "memberships.id"],
        name="fk_teams_manager_same_org",
    ),
)
Index("uq_teams_org_lower_name", teams.c.organization_id, func.lower(teams.c.name), unique=True)

team_members = Table(
    "team_members",
    metadata,
    id_column(),
    organization_id_column(),
    Column("team_id", Uuid(as_uuid=True), nullable=False),
    Column("membership_id", Uuid(as_uuid=True), nullable=False),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "team_id", "membership_id"),
    ForeignKeyConstraint(
        ["organization_id", "team_id"],
        ["teams.organization_id", "teams.id"],
        name="fk_team_members_team_same_org",
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["organization_id", "membership_id"],
        ["memberships.organization_id", "memberships.id"],
        name="fk_team_members_membership_same_org",
        ondelete="CASCADE",
    ),
)

# Per-workspace profile. One row per membership (created on first edit).
employee_profiles = Table(
    "employee_profiles",
    metadata,
    id_column(),
    organization_id_column(),
    Column("membership_id", Uuid(as_uuid=True), nullable=False),
    Column("display_name", String(120), nullable=True),
    Column("job_title", String(120), nullable=True),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "membership_id"),
    ForeignKeyConstraint(
        ["organization_id", "membership_id"],
        ["memberships.organization_id", "memberships.id"],
        name="fk_employee_profiles_membership_same_org",
        ondelete="CASCADE",
    ),
)

# Workspace skill directory (canonical ids for task requirements).
skills = Table(
    "skills",
    metadata,
    id_column(),
    organization_id_column(),
    Column("name", String(80), nullable=False),
    Column("category", String(80), nullable=True),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "id"),
    CheckConstraint("length(btrim(name)) > 0", name="name_not_blank"),
)
Index("uq_skills_org_lower_name", skills.c.organization_id, func.lower(skills.c.name), unique=True)

# A person's skill. Only 'verified' (by an admin/manager) counts for eligibility;
# self-claimed skills stay 'unverified' — competence is never inferred.
employee_skills = Table(
    "employee_skills",
    metadata,
    id_column(),
    organization_id_column(),
    Column("membership_id", Uuid(as_uuid=True), nullable=False),
    Column("skill_id", Uuid(as_uuid=True), nullable=False),
    Column("status", String(16), nullable=False),
    Column("verified_by_membership_id", Uuid(as_uuid=True), nullable=True),
    Column("verified_at", DateTime(timezone=True), nullable=True),
    *timestamp_columns(),
    UniqueConstraint("organization_id", "membership_id", "skill_id"),
    CheckConstraint("status IN ('unverified', 'verified')", name="status_valid"),
    CheckConstraint(
        "(status = 'verified') = "
        "(verified_by_membership_id IS NOT NULL AND verified_at IS NOT NULL)",
        name="verification_recorded",
    ),
    ForeignKeyConstraint(
        ["organization_id", "membership_id"],
        ["memberships.organization_id", "memberships.id"],
        name="fk_employee_skills_membership_same_org",
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["organization_id", "skill_id"],
        ["skills.organization_id", "skills.id"],
        name="fk_employee_skills_skill_same_org",
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["organization_id", "verified_by_membership_id"],
        ["memberships.organization_id", "memberships.id"],
        name="fk_employee_skills_verifier_same_org",
    ),
)
