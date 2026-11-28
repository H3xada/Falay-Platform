# Falay MVP Functional Specification

This is the release contract, not the current completion report. PRODUCT_VISION.md governs intent; IMPLEMENTATION_PLAN.md defines delivery order. M0 and M1-01–03 implementations are retained, but the expanded bilingual/intelligence/usability gate is not yet satisfied.

## 1. Workspace and people
Secure login, workspace creation, invitations and roles; profiles, teams, canonical verified skills, explicit verified experience when available, schedules and approved leave. Server-side scope is mandatory. Employees see their own restricted information; workspace outsiders and guessed foreign IDs receive 404. Per-team and future executive scopes need explicit policy, never client-only filtering.

## 2. Capacity inputs (M1-04)
Distinguish contractual hours from task-available hours; do not infer either from the other. Separate meetings/commitments already deducted from available hours from additional deductions to prevent double counting. Add effective dating, source/confirmation/version fields and estimated remaining effort in reviewed additive migrations. Missing schedules or remaining-effort evidence are missing data, never proof of zero work or unlimited capacity.

A first read-only foundation slice can compute recorded weekly allocations against existing availability; it must explicitly identify this narrower basis until expanded inputs are implemented. Skills and experience affect eligibility, not invented productivity multipliers.

## 3. Simple task capture and AI understanding (M1-05, UX-01)
Start with “What needs to be done?”, due date and an optional assignee preference/request for suggestions. Title/description-only manual capture remains possible in fallback. Advanced section: priority, effort, canonical skills, timing and allocation constraints; dependencies and other advanced fields appear only when implemented. A named person is only a draft preference until M1-07 approval.

AI interprets Arabic/English descriptions and proposes structured title, requirements, category, complexity, effort range, dependencies and clarification questions. Show provenance, uncertainty and assumptions; permit field-by-field correction. Proposed hours are task estimates, never invented employee working hours. Unconfirmed outputs do not overwrite verified records or committed capacity. Task CRUD retains field-specific 400 errors and versioned 409 conflicts.

## 4. Workload view (M1-04)
Week/team selector; recorded planned and available hours; estimated utilization, overload and completeness warnings; employee own view and authorized manager view. Sum only explicit allocations for the selected workspace-local Monday week. Exclude done tasks and inactive assignment records. Count a person's work across teams when assessing their overall capacity; selecting a team selects people, not an artificial removal of their other commitments.

`remaining = available - planned` may be negative; `overload = max(0, planned - available)`. With known positive available hours, utilization = planned/available × 100; with zero or unknown capacity, return no percentage. Incomplete allocations/estimates must be conspicuous; do not present spare time as verified. 42h/35h = 120% and 7h overload. Equal counts with unequal hours must show unequal workload. Show unassigned/unscheduled work separately, never silently allocate the full effort to every week.

## 5. Hybrid recommendations and redistribution (M1-06)
Validate AI-proposed structured context before scenario use. Enforce active membership, authorized team, verified skills, actual declared availability, policies, dependency/deadline constraints and locks. Compare assignment and reassignment alternatives, include transfer effort and before/after changes; prioritize sustainable reduction of overload/concentration rather than fastest completion or full utilization. Same validated inputs and engine versions yield reproducible optimization results; AI proposal variability is captured in the versioned inputs.

No feasible option returns a clear no-fit outcome and actions such as splitting work, moving deadlines or seeking skill coverage. Show six answers: situation, significance, proposal, suitability, expected impact and next action. A controlled fixture must demonstrate that reviewed AI interpretation changes feasible scenarios or ordering while never bypassing constraints. No assignment writer is exposed at this milestone.

## 6. Human oversight (M1-07)
Manager can approve, modify/re-evaluate or reject a proposal. Every direct/manual assignment and redistribution uses the same review and transactional approval path. Recheck permissions, task/input versions, eligibility, policy and current capacity; stale input returns 409. Idempotency prevents duplicate writes. Audit actor, decision, rationale, relevant before/after values and engine/input references with minimal sensitive content. No model credentials can invoke writes.

An alternate eligible employee is supported; bypass of a hard safety/skill/permission constraint is not a normal override. Any future exceptional policy override requires a separately approved permission/audit design. Undo is a new validated audited reversal, not deletion of history.

## 7. Workload indicators (M1-08)
Display current and sustained overload, deadline concentration, unfinished work, repeated assignment concentration and employee-reported pressure. Overtime/recovery indicators require authorized reliable input; never infer them from activity or timestamps. Provide policy-controlled in-app warnings with deduplication, cooldown and permission-aware recipients. No health diagnosis or claimed burnout score. Monitoring means scheduled analysis of authorized workload records, not tracking employee behavior.

## 8. Feedback and learning (M1-09)
MVP: own task/workload feedback, blockers and proposed effort corrections, review status, manager response and auditable estimate changes. Evidence must be contestable. Historical completion duration is not automatically actual effort: pauses, leave, dependencies and rework matter. Advanced forecasting/calibration follows validated datasets, uncertainty reporting and evaluation; never silently rewrite skills, capacities or performance facts.

## 9. Design, languages and roles (UX-01)
Arabic RTL and English LTR across MVP journeys, translated plain-language errors, correct date/number/timezone formatting; Inter/IBM Plex Sans Arabic; explicit Light/Dark/System appearance. Reusable FDS components/tokens, keyboard/screen-reader access, 375/768/1280 layouts, 200% zoom, reduced motion and text alternatives for charts. Role-based discovery, progressive disclosure and one-to-three-interaction targets where practical. Human tests must measure at least 90% unassisted core-task completion with no critical usability errors; do not assume success from automated tests.

## 10. Intelligence availability and release
AI is core. Local/provider implementations are replaceable and tested against structured contracts; external transfer is explicit and minimal. An outage/unconfigured state uses **Deterministic fallback — AI analysis unavailable**, preserving manual planning and validated proposals without pretending an AI analysis occurred. Model failure never grants permission or silently downgrades verified data.

Before release: 10-person fictional scenario with unequal complexities and three overloaded people; AI-assisted interpretation and meaningful recommendation influence; feasible redistribution; manager approve/modify/reject; exact audit; employee feedback; all languages/themes; isolation/prompt-injection/outage tests; Docker cold start, backup/restore, secrets/retention review, dependency/license review. No numerical health/productivity benefit claim without evidence.

Required states: loading, empty, missing data, error/retry, no access, success, stale proposal, no fit, AI unavailable, draft AI output, verified input, proposed change and approved assignment.
