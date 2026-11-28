# Changelog

## Unreleased
- Server error messages now appear in Arabic when Arabic is selected (shared client catalog keyed by the stable English message and error code; a test fails if a new server message lacks Arabic). Accessibility audit (axe-core, WCAG 2.1 A/AA) of workload, tasks (with editor open), team (with person panel), settings and my-work pages in English/light and Arabic/dark: one issue found and fixed (logo link name now includes its visible text).
- UX-01: every page now works in Arabic (right-to-left) as well as English: Tasks (including Hours left), Team, Settings, sign-in, invitations, workspace setup and the placeholder pages. Saved language and theme are applied before the first paint, so Arabic pages no longer flash left-to-right. Sign-in and invitation pages have their own language switch. Placeholder pages use plain wording instead of backlog task IDs.
- Workload shows each person's usual working hours (from existing optional working times) and the resulting time for meetings and other duties, as context only. Capacity remains the task-available hours from the schedule, so other duties are never deducted twice (ADR-019). No schema change.
- Added M1-04c task "Hours left": an optional reported remaining-hours value per task (migration 0005, additive, no backfill) with server-set provenance (who/when). Assignees may update it alongside status. Workload now counts unplanned work as hours left minus plans from the selected week onwards when hours left are reported, otherwise the original estimate rule; a task with hours left but no estimate no longer needs an estimate.
- Licensed under Apache License 2.0: official LICENSE text (Copyright 2026 Zorvak Labs), NOTICE, `Apache-2.0` in pyproject.toml and all package.json manifests, and a third-party dependency/asset license audit (docs/legal/THIRD_PARTY_LICENSES.md). Replaces LICENSE_INTENT.md.
- Added M1-04b read-only workload view: `GET /api/v1/organizations/{org_id}/workload` (week, team and person filters) composed from owner-public reads in one repeatable-read, read-only snapshot. Employees see only their own workload; managers see workspace-wide people (work across all teams) plus unassigned work. Missing or partial schedules are reported as unknown, never zero. Four PostgreSQL HTTP tests cover cross-team load, missing/zero/partial data, permission 404s and snapshot consistency.
- Workload page replaces the Overview placeholder, with first UX-01 foundations: English/Arabic (RTL) and System/Light/Dark preferences, plain-language warnings and an explicit "AI analysis not available yet" basis note. No assignment writes.
- Added M1-04a pure weekly workload calculations with explicit unknown/incomplete capacity, exact decimal allocation totals and recorded overload; 34 domain tests and one real PostgreSQL integration test. No workload endpoint or UI yet.
- Adopted the corrected AI-core product vision and hybrid deterministic/optimization/AI architecture within the existing modular monolith.
- Revised M1-04–09 roadmap with explicit human-approval gate, basic feedback and bilingual/theme MVP requirements; retained separate release-readiness work.
- Documented current gaps, additive data needs, AI evaluation, privacy boundaries and FDS usability acceptance. These documents do not claim AI/optimization is implemented.

## M1-03 — 2026-11-28
- Task lifecycle, effort estimates, canonical skills/teams, explicit weekly allocations and versioned updates.
- Task search/filter/sort and responsive inspector; server-side employee ownership and workspace isolation.
- PostgreSQL migration 0004 and generated API contracts. No direct assignment operation; approval flow is future work.

## M1-01–02 and foundation — 2026-11-28
- Authentication, workspaces, roles/invitations; profiles, verified skills, teams, schedules, approved time off, holidays and weekly availability.
- API-first modular monolith, real PostgreSQL tests, generated TypeScript client, web shell, design tokens and CI.
