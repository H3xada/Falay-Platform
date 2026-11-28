# Proposed Relational Data Model (PostgreSQL)

All tenant-owned tables have `organization_id UUID NOT NULL` with indexing, foreign key and explicit tenant filters. Use UUID PK, `created_at`, `updated_at`, soft delete where relevant. Enforce DB constraints and service-level policies. These are design contracts, not executed migrations.

| Table | Essential columns | Notes |
|---|---|---|
| organizations | id, name, timezone, settings_json | UTC timestamps; IANA timezone per org |
| users | id, email_normalized UNIQUE, password_hash/external_identity, status | account identity separate from membership |
| memberships | id, org_id, user_id, role, active | UNIQUE(org_id,user_id); scoped role admin/manager/employee |
| teams | id, org_id, name, manager_id? | manager must belong to same org |
| team_members | id, org_id, team_id, membership_id | UNIQUE(org_id,team_id,membership_id) |
| skills | id, org_id, name, category | UNIQUE(org_id,name normalized) |
| employee_skills | id, org_id, membership_id, skill_id, verification_status, verified_by? | no inferred competence silently |
| schedules | id, org_id, membership_id, weekday, start_local, end_local, task_capacity_hours | effective_from/to if required |
| availability_overrides | id, org_id, membership_id, start_at, end_at, hours_delta/available_override, reason_class | leave/unavailable, restrict private details |
| tasks | id, org_id, team_id, title, description, status, priority, effort_estimate_hours, start_at?, due_at?, version | status enum / optimistic concurrency |
| task_required_skills | org_id, task_id, skill_id | hard constraints by default |
| task_allocations | id, org_id, task_id, week_start_date, planned_hours | sum may not exceed total estimate unless explicitly accounted |
| task_assignments | id, org_id, task_id, membership_id, approved_by, approved_at, active | uniqueness of active assignment for MVP |
| estimate_feedback | id, org_id, task_id, submitted_by, proposed_hours, blocker_flag, notes, status | employees can flag, not directly override manager-approved estimate |
| recommendations | id, org_id, task_id, week_start, algorithm_version, input_version, candidate_summary_json, expires_at | immutable candidate snapshot, no autonomous action |
| assignment_approvals | id, org_id, recommendation_id, selected_member_id, actor_id, idempotency_key, decision, reason | approval requires current validation |
| audit_events | id, org_id, actor_id, action, entity_type, entity_id, redacted_change_json, occurred_at | append-only; restrict access |

## Integrity rules
- All cross-table references validate same `organization_id`; prefer composite FK enforcement where feasible.
- No business use case relies exclusively on front-end role checks.
- A task's allocation is explicitly dated to a week so effort isn't double-counted across weeks.
- Task `version` increments on relevant edits; approvals carry snapshot version, reject stale input with 409.
- Constraints: `effort_estimate_hours > 0` if present; `planned_hours >= 0`; uniqueness/idempotency for submitted approval; `due_at >= start_at` when both provided.
- Distinguish estimated available task hours from hours of employment. Protect private leave reasons.
- Add indexes for `(organization_id, team_id)`, `(organization_id, due_at, status)`, `(organization_id, membership_id, week_start)`.

## Migration plan
Create identity/workspaces → teams/skills/schedules → tasks/allocations → recommendation snapshot + approval/audit; seed **only fictional demo data** in dev. Add migration test: up, basic insert/query, integrity/tenant check, rollback or documented forward fix. Use UTC and explicit local-week conversion.

### M1-03 implementation
Migration `0004_tasks` adds `tasks`, `task_required_skills`, `task_allocations` and the approval-only `task_assignments` history schema. Every table has an indexed organization foreign key; composite foreign keys enforce same-workspace teams, skills, tasks, assignees and approvers. Only one active assignment per task is permitted by a partial unique index; inactive historical rows remain valid. No application assignment writer is exposed yet.

Hours use `NUMERIC(9,2)`. Database checks cover positive estimates, nonnegative allocations, Monday dates, valid statuses/priorities, ordered timestamps, nonblank titles and positive versions. Allocation totals are validated against the merged task state under a task-row lock in the application transaction (not a cross-row SQL CHECK). Requirements and allocations are replaced atomically with task edits. Downgrade removes the four new tables and their data; back up before downgrading.


## Revised hybrid-intelligence data direction (planned)
Existing migrations 0001–0004 remain unchanged. Future additive records must distinguish proposed, confirmed, reported and measured evidence and retain actor/source/time/version:
- availability: effective-dated contracted and task-available budgets; commitments with an explicit already-deducted/additional policy; schedule-existence and history. Never backfill contracted hours from task hours.
- tasks: estimated remaining effort revisions, estimate range/provenance and accepted proposal reference; task dependency edges with same-workspace constraints and cycle validation. Remaining effort is not total effort minus elapsed wall-clock time.
- employees: verified experience facts with reviewer/source; department relationships only with the matching permission model.
- ai_intelligence: analysis proposals with input digest/version, model/prompt/schema/locale, assumptions/evidence, review states and expiry. Minimized retention; no raw prompt dumps by default.
- recommendations: immutable scenarios, input/policy/algorithm versions, transfer cost and before/after impact, review decisions and idempotency. M1-07 approval coordinates task-owned mutation and audit transactionally.
- workload: historical input snapshots and risk episodes; later notification dedup/cooldown state. Missing history remains unknown.
- feedback: own-work blockers, estimate/workload correction requests, reviewed actual-effort/completion evidence, access/retention and contestability. Forecasting needs validated temporal data.

These are design requirements, not deployed tables. M1-04a pure calculations require no migration. Every later schema change needs same-org keys, tests, version/retention policy, additive compatibility and explicit approval for destructive or consequential changes. See ../engineering/VISION_ALIGNMENT_REVIEW.md and AI_ARCHITECTURE.md.
