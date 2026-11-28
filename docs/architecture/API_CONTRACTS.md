# API-First Contract Outline (v1)

All routes prefixed `/api/v1`. JSON over HTTPS; OpenAPI spec automatically generated; typed client built from published OpenAPI schema. All write requests validate org membership, role and entity ownership. Contracts below are desired MVP interface, not a running service.

| Method / route | Role | Purpose |
|---|---|---|
| POST /auth/login | public | create secure authenticated session |
| GET /me | member | account and workspace memberships |
| POST /organizations | authenticated | create organization |
| GET /organizations/{org_id} | member | workspace details |
| POST /organizations/{org_id}/invites | admin | invite member |
| GET /organizations/{org_id}/teams | member | list visible teams |
| GET /organizations/{org_id}/members | admin/manager scoped | visible member list |
| PATCH /organizations/{org_id}/members/{id} | authorized | edit permitted profile/schedule fields |
| GET /organizations/{org_id}/skills | member | skill directory |
| POST /organizations/{org_id}/tasks | manager | create task |
| GET /organizations/{org_id}/tasks | member scoped | list/search/filter |
| GET /organizations/{org_id}/tasks/{id} | member scoped | task details (employees: own active assignment only) |
| PATCH /organizations/{org_id}/tasks/{id} | authorized | editable task fields/status; optimistic version |
| GET /organizations/{org_id}/capacity?week=YYYY-MM-DD&team_id= | manager scoped | weekly capacity summary |
| GET /organizations/{org_id}/my-work | employee | own tasks/estimated hours |
| POST /organizations/{org_id}/tasks/{id}/estimate-feedback | employee owner | propose correction/blocker |
| POST /organizations/{org_id}/tasks/{id}/recommendations | manager | calculate ranked candidates; **read-like operation, no assignment** |
| POST /organizations/{org_id}/recommendations/{id}/decisions | manager | approve/decline with idempotency and current revalidation |
| GET /organizations/{org_id}/audit | admin | audit view |
| POST /organizations/{org_id}/ai/parse-task | authorized when enabled | draft structured fields; no writes |

## Example recommendation response (illustrative)
```json
{
  "recommendation_id": "uuid",
  "task_id": "uuid",
  "task_version": 3,
  "algorithm_version": "rules-v1",
  "week_start": "2026-11-30",
  "status": "candidates_found",
  "candidates": [{
    "membership_id": "uuid",
    "eligible": true,
    "available_hours": 8,
    "required_hours": 6,
    "projected_utilization_percent": 94.3,
    "reasons": ["Verified required skills", "Enough task capacity in selected week"],
    "cautions": []
  }],
  "missing_inputs": [],
  "expires_at": "2026-11-28T12:15:00Z"
}
```
Values shown are fictional demonstration values; implementation calculates actual numbers.

## Error contract
`{ "error": { "code": "STALE_RECOMMENDATION", "message": "Task or capacity changed; refresh recommendations", "details": {} } }` with appropriate status (400 validation, 401 unauthenticated, 403 forbidden, 404 not found even cross-tenant, 409 version conflict, 429 rate limited, 503 AI unavailable).

## Safeguards
- `recommendations` has zero write side effects to assignments.
- `decisions` revalidates all eligibility and active version under transaction; requires idempotency key and explicit actor.
- Never put raw secrets or sensitive free-text employee notes in AI responses/logs.
- Plan authentication for future mobile/desktop public clients; do not embed privileged backend keys.

## Implemented task contract (M1-03)
- Task create/get/patch/list are implemented. Status values are `backlog`, `to_do`, `in_progress`, `blocked`, `done`; priority values are `low`, `normal`, `high`, `urgent`.
- Admins/managers create and edit tasks workspace-wide. Employees list/read only their own actively assigned tasks and can PATCH only `status` plus the required `version`. Other tasks and foreign workspace/team/skill identifiers return 404. Unknown request fields, including assignment/owner fields, return field-specific 400 errors.
- PATCH requires the last observed positive integer `version`; successful edits increment it. A parent-row lock and conditional version update protect concurrent edits; stale input returns 409 `VERSION_CONFLICT`. Nullable dates, team and estimate can be explicitly cleared; omitted fields remain unchanged. Skill and allocation lists replace their prior values when supplied.
- `effort_estimate_hours`: positive decimal with at most two fractional digits, or null (estimate needed). Hour values serialize as decimal strings. Dates require explicit timezone offsets. `due_at >= start_at` when both are present.
- `allocations`: explicit `{week_start_date, planned_hours}` entries, distinct workspace-local Mondays, nonnegative hours with at most two fractional digits. A known estimate is required before allocating; the sum must not exceed it. Empty allocations mean unscheduled, never an implicit allocation of the full estimate in every week. No automatic selected-week default exists before the capacity planner.
- List query: `search` (literal case-insensitive title substring), `status`, `priority`, `team_id`, `view=all|mine|unassigned|estimate_needed`, `sort=due_at|title|effort|status`, `limit` (1–100, default 100), `offset` (default 0). Sorting is ascending, nulls last, stable task-ID tie-break. Employee visibility always applies, regardless of query filters.
- The UI uses **Estimate needed** in place of an unimplemented risk analysis. Capacity risks and recommendation actions arrive in M1-04/M1-06. Task deletion and estimate-feedback APIs are not part of this slice.
- Assignment history schema exists to enforce ownership and preserve approval facts, but there is no assignment HTTP operation or public assignment-writing interface. The future M1-07 approval use case must own every assignment change, lock/version the task, and write its audit record in the same transaction.
- Add contract/snapshot tests to CI and migration notice for breaking changes.


## Implemented: weekly workload read (M1-04b)
- `GET /organizations/{org_id}/workload?week=&team_id=&membership_id=` (operation `getWorkload`), read-only; no POST/PATCH. Any date selects its workspace-local Monday week; omitted week = current week in the workspace timezone. Dates outside 1900-01-01..9998-12-31 → 400.
- Response `WorkloadOverview`: `week_start`, `timezone`, `people[]` (`display_name`, `workload` = M1-04a `WeeklyWorkload`), `teams[]` (managers only), `unassigned` (managers only, else null), `availability_basis: current_schedule_and_approved_time_off`, `analysis_mode: recorded_plan_only`.
- Employees: own row only; other person/team ids → 404. Managers/admins: active workspace members; a team filter selects members but each person's load includes work from all teams; unassigned work is filtered by task team. Foreign workspace/team/person ids → 404.
- Missing or partial (fewer than seven weekday rows) schedules → `available_hours: null`, never zero. All reads run in one REPEATABLE READ, READ ONLY transaction.

## Implemented: task hours left (M1-04c, first slice)
- Tasks carry `remaining_hours` (nullable, >= 0, may exceed the estimate) plus read-only `remaining_updated_at`/`remaining_updated_by` (membership). Provenance changes only when the value changes; clearing it clears provenance.
- `PATCH /tasks/{id}`: assignees may send only `status` and/or `remaining_hours` (+ `version`); other fields → 403; non-visible tasks → 404; stale version → 409.
- Workload `unallocated_estimate_hours` per task = max(0, remaining_hours − allocations from the selected week onwards) when reported, else estimate − all allocations. Weekly planned hours are unchanged. The unassigned summary uses the same rule.

## Implemented: usual working hours (M1-04c, ADR-019)
- `PersonWorkload.usual_working_hours` (nullable): weekly sum of schedule working times (start/end). Null unless all seven days exist and every day with task hours has times. Display context only; never used in capacity, utilization or overload.

## Implemented: AI task analysis (M1-05a, ADR-020)
- `GET /organizations/{org_id}/ai/status` (any member): `{enabled, provider, model}`; never returns URLs or keys.
- `POST /organizations/{org_id}/ai/task-analysis` (admin/manager; employees 403; other workspaces 404): body `{title (1–300), description (≤20000), locale: en|ar}`, extra fields rejected. Returns `TaskAnalysis {mode: ai_assisted|deterministic_fallback, fallback_reason: unconfigured|unavailable|timed_out|invalid_output|null, provider, model, schema_version "task-analysis/1", prompt_version, locale, created_at, duration_ms, proposal}`. `proposal`: summary, category, complexity low|medium|high + reason, effort_low_hours ≤ effort_high_hours (decimal strings, task-hours, 0 < x ≤ 2000), assumptions, missing_information, clarification_questions, suggested_skills [{id, name}] (workspace skills only), unmatched_skills (text for review). Provider failures are HTTP 200 with an explicit fallback; 429 RATE_LIMITED after 20 analyses/minute per workspace. Stateless: nothing is persisted or applied.

## Implemented: workspace AI settings (ADR-021)
- `GET /organizations/{org_id}/ai/settings` (admin only, others 403): `{mode: off|server|custom, protocol, preset, base_url, model, has_api_key, server_default_available, server_provider, server_model, private_network_allowed, can_store_keys, updated_at}`. The key is never returned.
- `PUT /organizations/{org_id}/ai/settings` (admin): `{mode, protocol?, preset?, base_url?, model?, api_key? (write-only; omit to keep), clear_api_key?}`. custom requires protocol + model, and base_url unless anthropic (defaults to https://api.anthropic.com). URLs must be plain http(s) without credentials; private/loopback/link-local addresses are refused unless the deployment allows them. `server` requires a server default. Storing a key without a server secret → 503.
- `POST /organizations/{org_id}/ai/settings/test` (admin): same body as PUT, nothing saved; runs one fixed fictional analysis through full validation → `{ok, reason, duration_ms, model}`. Rate limited with analyses.
- Status/analysis use the workspace's settings; mode off → fallback reason `disabled`. Redirects are never followed for any provider call.

## Implemented: AI proposal records and review (M1-05b, ADR-022)
- `POST .../ai/task-analysis` now records the analysis and returns its `id` (also for fallbacks).
- `POST /organizations/{org_id}/ai/proposals/{proposal_id}/review` (admin/manager): `{decision: accepted|edited|rejected, task_id?, effort_hours?}`. accepted/edited need a task in the same workspace; edited needs effort_hours; accepted effort_hours must be within the suggested range; rejected takes neither. Only `ai_assisted` proposals in state `proposed` can be reviewed (409 CONFLICT otherwise); unknown/foreign ids 404. Returns `ProposalRecord` (versions, review_state, reviewer, time, accepted hours, proposal).
- `GET /organizations/{org_id}/ai/proposals?task_id=` (admin/manager): reviewed suggestions linked to the task, newest decision first.

## Revised intelligence contracts (planned, not exposed yet)
- M1-04c capacity read extends the above with explicit remaining-effort/contracted-hours/commitment values, completeness and calculation basis. Unknown capacity is distinct from zero. Never label recorded plan as measured effort or AI analysis.
- M1-05 task-analysis request/response is provider-neutral and scoped. Structured proposals include model/schema/input versions, evidence, complexity, effort ranges, assumptions, missing information and review state; no assignment side effects. Accepting a proposed field uses task version checks and task-owned writes. Existing /ai/parse-task outline may evolve into /ai/task-analyses before implementation; publish the chosen contract with tests rather than promise a running endpoint now.
- M1-06 scenario responses add analysis_mode, proposal/input/policy/optimizer references, before/after workload and uncertainty. Unconfirmed AI scenarios are explicitly hypothetical. Read/propose operations cannot mutate assignments.
- M1-07 decision requests carry idempotency and snapshot/version checks; manager modify means recompute then approve. Manual choices use the same permission/constraint/audit path. Any future Ask Falay command calls these authorized services, never raw SQL or an unrestricted tool.
- M1-08/09 indicator, feedback and prediction responses distinguish evidence and assumptions; errors and presentation messages support Arabic/English while stable machine-readable codes remain language-independent.
- Graceful fallback preserves deterministic calculations/manual planning and explicitly reports AI unavailable/disabled/unconfigured/invalid output; it never asserts that AI analysis occurred.
