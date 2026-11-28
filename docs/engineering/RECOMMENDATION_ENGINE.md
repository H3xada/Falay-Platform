# Workload + Assignment Recommendation Engine — Deterministic MVP

## Purpose and honest limitations
Rank **feasible** task-assignee options using declared inputs, not employee productivity scores. No model can know actual complexity or ability from task count. Output explains known facts, missing data and why no candidate qualifies.

## Core capacity model
- Week chosen in organization timezone; scheduled work hours translated to **task-available hours** after time off and manager-specified overhead/reservations.
- `available_hours(person, week) = max(0, scheduled_task_hours - unavailable_task_hours)`.
- `committed_hours = sum(active task_allocations for week assigned to person)`; filter completed/cancelled as per explicit task policy.
- `remaining_hours = available_hours - committed_hours` (can be negative when overloaded).
- `utilization = committed_hours / available_hours` when available>0; otherwise display unavailable/no capacity.
- For new task, `projected_remaining = remaining - planned_task_hours_for_week`.
- Tasks without confirmed estimates must display "estimate needed" and should not produce unjustifiably precise utilization numbers.

## Hard eligibility checks
1. Employee active, in permitted team, allowed to receive the task.
2. All hard required skills are explicitly verified; unknown is NOT verified.
3. Effective work calendar and due date permit planned time (simple week-based model; disclose day-level limitations).
4. Assignment not locked, incompatible, or disallowed by manager-defined constraints.
5. Enough available time to fit task without exceeding approved workload ceiling (unless manager explicitly requests scenario-only alternatives). If no feasible candidate, return clear no-fit.

## Ranking / tie-break
Among eligible candidates, compute stable, auditable ranking using projected utilization (prefer balanced but not equal counts), nearing deadlines, concentration of high-priority work and declared task continuity. **Do not score unverified talent, personality or protected characteristics.**

Initial MVP weighted order to avoid arbitrary fake precision:
1. Feasible deadline and verified skills (hard gates)
2. Lower projected over-capacity risk
3. Lower projected utilization / fewer immediate deadline clashes
4. Optional continuity/context preference if a manager explicitly adds it
5. Stable deterministic ID tie-break to ensure reproducibility

Show a simple comparative table with hours/reason, not a mysterious 92% 'fit'. Version scoring/policies (`rules-v1`) and store snapshot of inputs used.

## Example (fictional)
Task needs 6 hours in week, requires verified financial reporting. Ahmed has 2h remaining + skill; Khalid has 12h but skill unknown; Sara has 8h and verified skill; Mariam has 5h and skill. Sara is eligible. Do not assume Khalid incompetent: mark "skill unverified, requires manager review". If Sara is on leave, result is `no_feasible_candidate` and suggests replan/split/verify—not a forced pick.

## Recommendation and approval lifecycle
1. API loads authorized team/task/schedules/skills and validates data freshness.
2. Rule engine filters/compares, returns reason + projected allocations + data warnings.
3. Persist recommendation reference with version/hash and short expiry for review.
4. Manager chooses/declines and optionally adjusts plans; UI shows before/after preview.
5. Backend validates RBAC, tenant IDs, time/skill constraints and version **again** within transaction, then writes assignment/audit.
6. On stale input return 409; allow refresh, never silently assign.

## Human override
Managers may choose an alternate eligible person and provide a reason. Overrides of overload/skill restrictions, if introduced, must be a **separate, explicit, permissioned override workflow** with warnings and audit; not included in the initial MVP default.

## AI boundaries
AI may interpret messy descriptions, suggest subtasks/skill tags for human validation and narrate calculations from structured facts. It cannot calculate authoritative hours by free-form guess, invent verified skills, rank people by perceived competence, or approve assignments. Validate any generated explanation against facts; fall back to templated deterministic explanations when AI unavailable.

## Required tests
- Same inputs always yield same ranked result.
- Zero task-available hours, absence, partially missing estimate, week boundaries/time zones, skill unknown and org isolation.
- 42h assigned / 35h available -> 120% potential overload.
- 6h task example yields Sara only as feasible.
- No-fit returns next-step guidance.
- Changing task estimate after recommendation blocks approval with 409.
- Concurrency and duplicate approval are handled atomically/idempotently.
- No model API called when AI disabled.
