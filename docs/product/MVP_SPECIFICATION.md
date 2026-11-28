# MVP Functional Specification

## MVP release goal
A deployable responsive web app for a workspace with ~5–30 users that can capture task work, show capacity, recommend feasible assignments and request explicit manager approval. Every core action is possible without AI. Web UI has a clear path to mobile/desktop via shared APIs.

## 1. Authentication and workspace
- Secure login; workspace creation; invite members; role assignment; member removal/deactivation.
- Server-side authz on all routes; scoped by workspace/team as appropriate. Never trust client workspace ID alone.
- Unique account email, normalized case; password/session security following common framework defaults. Local email delivery config may be optional in dev using invite links; never expose secrets to users.
- Acceptance: user in workspace A cannot access any data from workspace B even with guessed IDs.

## 2. People / skills / calendars
- Profile: display name, role, active state; verified skills as explicit tags; default weekly work schedule and separate hours realistically available for tasks.
- Week-based availability, partial-day leave, holidays and overrides, with timezone for organization. Managers approve changes if policy requires.
- Each person may belong to multiple teams later; MVP can model many-to-many even if UI starts with one team.
- Acceptance: leave reduces available hours; task capacity never becomes negative merely due to subtraction (display surplus as overload separately).

## 3. Task CRUD
- Title, rich/plain description, priority (low/normal/high/urgent), status (backlog/to-do/in-progress/blocked/done), required skills, estimate hours, due_at, owner/assignee, optional start date, optional team.
- Validation: estimate >0 when used for capacity; due date follows start; skills have canonical IDs.
- Employee can update status and propose estimate change; managers approve modifications affecting scheduling if configured.
- Acceptance: invalid tasks rejected with field-specific errors; historical assignments retained in audit.

## 4. Capacity overview
- Select week and team; show estimated assigned task hours, task-available hours, utilization percentage and alerts (possible overload, unknown estimate, approaching due date).
- For tasks spanning weeks, MVP requires explicit scheduled_week allocation or a documented simple allocation policy; never silently count total effort in every week. Initial model: each active task has planned allocation per week, default current selected week if undated, clearly marked estimate.
- Capacity % = committed planned hours / task-available hours * 100; if denominator zero, show "No available capacity" not infinity.
- Show aggregate team summary plus person details allowed to manager; employee sees own view.
- Acceptance: 42 planned hours / 35 available = 120%, flagged as estimated overload; 0h available handled safely.

## 5. Assignment recommendation
- Manager chooses task and week; fetch 0–3 candidates with eligibility, reasons, cautions, projected post-assignment load, and alternatives.
- Hard constraints: active membership, verified required skills, permissions, allowed team, availability and any locked assignments. Deadline feasibility depends on explicit capacity assumptions. If no eligible candidate, return `no_feasible_candidate` with suggestions to change deadline, split effort or seek skill coverage.
- Ranking factors: remaining capacity, projected overload, risk of deadline conflict, optional priority and historical concentration—not raw number of tasks.
- No opaque AI score controlling decisions. See recommendation-engine spec for full rules.
- Acceptance: verified skilled person with room recommended above unverified-skilled person; no forced assignment if nobody fits.

## 6. Approval and audit
- Recommendation is never executable by model alone. Manager reviews then selects an employee or declines; authorization + updated checks on server before write.
- Optimistic concurrency checks prevent committing stale recommendations. All changes audit actor, action, before/after (without sensitive free-text leaks), timestamp and reason.
- Acceptance: no assignment happens when viewing or generating suggestions; duplicate approval requests are idempotent.

## 7. Employee view
- My tasks, priorities, due dates, time allocation, status, blockers, effort correction requests.
- Allow a plain-language explanation for why task was assigned. Allow feedback such as "estimate too low" or "blocked by another team".
- Acceptance: employee cannot read another employee's restricted availability or change manager-only fields.

## 8. Optional AI
- Configured AI providers via adapter (`disabled`, `local`, optional `byo-key`); no mandatory external service.
- Task parser proposes title, subtasks, relevant skills, effort *questions* and missing details—not arbitrary definitive hours.
- Recommendation explainer only receives structured, authorized facts; structured response schema validated and checked against deterministic result.
- Never execute assignments, send notifications to outsiders, expose full organization data by default or silently store sensitive text at providers.
- Acceptance: AI failures/timeouts show a graceful fallback and never block core task assignment.

## 9. Settings / audit / release
- Org timezone, hours/week, thresholds, AI enablement, data retention configuration (basic), admin audit view.
- Sample data, reproducible Docker Compose deploy, documented backup/restore, environment variables, optional local AI deployment.
- Acceptance: documented cold-start installs work; seed demo users are never enabled with known credentials in production.

## Required screen states
Loading, empty, partial/missing data, error with retry, no access, success, stale recommendation, no eligible candidate, AI disabled/unavailable. Show real placeholders and helpful instructions; do not invent analysis.
