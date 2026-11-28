"""Tables owned by the employees module (teams and team membership)."""

from sqlalchemy import (
    CheckConstraint,
    Column,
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
