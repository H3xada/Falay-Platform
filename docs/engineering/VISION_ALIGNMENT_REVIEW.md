# Master Vision Alignment Review — 2026-11-28

Reviewed clean main 7c48d00, complete tracked repository inventory, module/domain/application/public interfaces, persistence schemas/migrations, API assembly/security, web routes/components/tokens, tests, CI/deployment and existing canonical documents. Baseline independently rerun: uv sync, pnpm install, uv run pytest (141 passed, real PostgreSQL, no skips), pnpm test (26 web + 5 client + 2 token passed). This is an implementation review, not a penetration test, usability study or enterprise readiness certification.

## Findings and disposition
| Area / source | Observed state | Corrected direction / action |
|---|---|---|
| README, PRD, MVP, implementation/recommendation specs | Optional late AI, parsing/explanation only; README incorrectly claimed M0 only | Replace optional framing, preserve clearly labeled fallback, revise milestone IDs and actual status |
| ai_intelligence, recommendations, workload, audit public.py | Empty skeleton interfaces at review baseline | Retain module slots; implement three engine responsibilities through contracts, not new services |
| identity/organizations + HTTP tests | Sessions, CSRF, active membership, workspace-wide manager roles, foreign-resource 404 | Preserve; per-team executive/department scopes remain future reviewed permission work |
| employees/availability + 0003 | Canonical skills and verification, teams, weekday task hours, approved leave/holidays | Preserve; add verified experience, contracted hours, dated budgets/commitments/effective schedules without invented backfill |
| tasks + 0004 | Total estimate, skill/team refs, explicit weekly allocations, version; assignment schema but no public writer | Preserve; add remaining-effort/provenance/dependencies gradually; keep approval-only writer disabled until revised M1-07 |
| availability SQL store | Missing schedules currently read as all zero; no historical effective-date model | New workload contract distinguishes unknown from verified zero; future adapter must check existence separately. Do not forecast past workload using current schedules |
| UI routes | Tasks/Team/Settings/auth work; Overview/Intelligence/My Work are placeholders | Prioritize workload view, genuine AI review and optimization/approval; do not invent metrics |
| layout.tsx, navigation.ts, ui.tsx, TaskInspector | Hardcoded English/LTR, shared nav, large exposed task form; basic shared form components | UX-01 locale/theme/role infrastructure and advanced disclosure; Arabic font alone does not satisfy localization |
| design tokens and brand | Monochrome, semantic colors, light/dark media tokens, Arabic/English fonts; raster logo | Preserve central FDS foundation. Add explicit theme/locale controls, shared chart/dialog/approval components. Final vector wordmark asset still unavailable |
| tests and CI | Real PostgreSQL, migrations, isolation, unit/component, boundary and OpenAPI drift checks | Preserve. Add AI evaluation, bilingual/RTL/a11y/user study and full approval E2E; current passing tests do not prove revised MVP complete |
| Docker/security/release | Images build; local Compose cold-start/backup restore not verified; license intent provisional | R1 release work retained, not lost when M1-09 is repurposed |

## Required additive data changes (planned, not migrated here)
1. availability-owned effective-dated contractual/task budgets and commitments with units, source, confirmation and explicit already-deducted policy. Separate unknown, zero and measured values; no meeting double count.
2. tasks-owned remaining-effort revisions, accepted estimate range/provenance, dependencies and cycle checks; keep existing total effort/allocation contracts compatible. Existing total estimates do not become AI-verified or actual effort retroactively.
3. employees-owned verified experience records with explicit reviewer/provenance; departments later, with a reviewed scope model.
4. ai_intelligence-owned analysis proposals, schema/model/prompt versions, input hashes, review states, expiry and minimized retention. Avoid retaining raw private prompts by default.
5. recommendations-owned immutable scenario/input/policy/optimizer versions, transfer-cost assumptions, decisions and idempotency keys; audit-owned minimal before/after events, linked atomically to task assignments.
6. workload-owned dated input snapshots/indicator episodes for sustained risk; notification state for cooldown/dedup. Historical gaps stay gaps, not synthetic historical data.
7. task/workload feedback and authorized effort/completion records with actor/time/source/contestability; forecasting uses temporal holdouts and no covert employee scoring.

Every migration needs ownership, same-org FKs, role restrictions, retention/access review, tests and compatibility/rollback plan. No destructive migration or new table is required for M1-04a pure calculations.

## Architecture and limitations
The existing modular monolith supports the corrected vision. “Core AI” does not require a separate service: ai_intelligence supplies validated structured analysis; recommendations owns optimization and human decision orchestration; workload owns reliable mathematics. No blanket “AI cannot estimate effort” restriction remains—reviewable task-hour ranges are allowed; fabricated employee facts remain prohibited. Fallback safety does not imply AI is optional to product differentiation or that AI-enabled acceptance can be skipped.

Current data cannot truthfully support actual remaining effort, overtime/recovery, verified experience, sustained overload or future forecasts. Add evidence contracts first; do not label weekly ratios as burnout risk. Current simple manager scope cannot support a privacy-safe executive view without explicit permissions. Current FDS cannot claim Arabic support, theme controls or measured sixth-grade usability. These are explicit work items rather than reasons to reduce the vision.

## Infrastructure and approval boundaries
Retain PostgreSQL, existing API/client/deployment and nine modules. No provider purchase, external data transfer, solver/library selection, background queue, vector DB, learning pipeline, scope expansion or major migration is executed in this review. Concrete approval proposals are required before those consequential choices; see IMPLEMENTATION_PLAN.md. Provider candidates, resource budgets, optimization policy weights and historical retention require evidence and organizational decisions before implementation, not guessed defaults presented as approved policy.

## Immediate compatible implementation
M1-04a: immutable pure workload inputs/results and deterministic weekly calculations, including unknown/zero capacity, inactive/done assignment filtering, explicit allocations, incomplete-data warnings and exact decimals. Test first, export via workload.public.py; no API/UI or assignment side effects in this slice. M1-04 stays IN_PROGRESS pending read-model/API/UI integration, expanded capacity semantics and revised usability gates. This advances the intelligence foundation without pretending the AI engine or full workload feature is already built.

## Documentation map
PRODUCT_VISION/PRODUCT_REQUIREMENTS/MVP_SPECIFICATION: product intent and release scope. ARCHITECTURE + AI_ARCHITECTURE: engine contracts. IMPLEMENTATION_PLAN: ROADMAP. UI_UX_DESIGN_SYSTEM: DESIGN_SYSTEM/FDS. TESTING_AND_SECURITY: TESTING. Root SECURITY/README/CHANGELOG: public operations/status. Existing local docs/agent/PROGRESS/HANDOFF/DECISIONS/SESSION_LOG: execution and continuity; AGENTS/CLAUDE remain local and excluded from commits. No duplicate root ROADMAP/DESIGN_SYSTEM/HANDOVER files.
