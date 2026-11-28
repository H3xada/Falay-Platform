# Implementation Plan — Build in Testable Vertical Slices

**Do not code the whole app in one massive generation.** Work one backlog task ID at a time, keep changes reviewable, and checkpoint regularly. Any estimates of time or cost should be made only after inspecting actual code/environment.

## Phase 0 — Project foundation
- Scaffold Next.js TypeScript web app and Python FastAPI API with PostgreSQL migrations, Docker Compose, env examples, basic checks.
- Implement clear backend modules with domain/application/ports/infrastructure/api; add automated boundary checks and CI.
- Serve `/api/v1/health`; generate OpenAPI; typed API client for frontend; health/smoke test.
- Add initial semantic design tokens, basic app shell, responsive navigation and shared components.
- **Gate:** clean local cold start; API and UI communicate; smoke/contract tests pass.

## Phase 1 — Identity and data
- Secure account/workspace/member creation, roles, tenant isolation tests.
- Employees, teams, verified skills, task capacity schedules, time-off overrides.
- CRUD tasks, allocations, filters and optimistic concurrency with correct validations.
- **Gate:** data persists, role/tenant tests pass, demo team can enter real tasks safely.

## Phase 2 — Workload intelligence
- Pure deterministic capacity calculator (unit tests covering 0/partial/full/overloaded time and timezone).
- Overview with team/week filter, annotated capacity bars, risk alerts, missing-data states.
- Recommendation engine with hard gates, rank and explanation, no-fit states.
- Approval workflow with preview, transaction revalidation, idempotency, audit.
- **Gate:** ten-person demonstration includes three overloaded people, clear alternatives, no automatic assignment.

## Phase 3 — Employee experience and optional AI
- My Work screen, blockers and estimate-change requests.
- AI adapter `disabled` default; optional local Ollama, optional BYO key; task parsing only as draft plus opt-in summarization.
- Strict data minimization and schema-validated output. Graceful fallback when offline.
- **Gate:** core flow continues with AI completely disabled; employee can correct misleading data.

## Phase 4 — UX polish, hardening and open source
- Teams-like navigation / Apple-like polish without copying assets; responsive 375/768/1280 and RTL prep, dark mode, keyboard and reduced motion.
- Sample/demo data, empty/error/success/permission states, backup/recovery docs, threat review, dependency/license audit, release notes.
- Security review of auth/tenant/approval, CI matrix, automated E2E of main flow, Docker production guide and README.
- **Gate:** reproducible third-party self-host, tests pass, license/dependency review complete, public repo docs correct.

## Global acceptance tests
1. Create org -> invite team -> enter verified skills and task-work hours.
2. Create 10 employee profiles and seeded tasks; show 3 potentially over capacity based on demo estimates.
3. Find appropriate alternative for 6-hour finance task, decline inappropriate candidates.
4. Manager confirms; task assigned once; audit logged.
5. Employee updates status/flags incorrect estimate; dashboard reflects permitted change.
6. Org A unable to view or mutate any Org B records with direct API requests.
7. AI turned off: same deterministic capacity/recommendation results.
8. AI times out: show useful fallback, no lost task data.
9. Key tasks navigable via keyboard and screen reader; 375px responsive check.
10. Install by following docs on fresh environment; backup/restore instructions viable.

## Change management
Before each implementation task: read specs; confirm target contract; write failing tests for core invariants; implement smallest coherent slice; run relevant tests, update docs; checkpoint git and handoff. Keep status TODO until verified, never claim completed due to intended code alone.
