# Falay Architecture — Hybrid Intelligence in a Modular Monolith

Canonical product intent: ../product/PRODUCT_VISION.md. AI design: AI_ARCHITECTURE.md. Delivery sequence: ../engineering/IMPLEMENTATION_PLAN.md. Current code and tests, not this target description, establish implementation status.

## Retained foundation
FastAPI + SQLAlchemy Core + Alembic + PostgreSQL, Next.js/TypeScript, versioned REST/OpenAPI and generated clients; uv/pnpm; Docker Compose for self-hosting. One modular monolith and one free edition. Web first; future mobile/desktop call the same application services. Do not introduce distributed services, queues, vector stores, model training platforms or solver dependencies without demonstrated need and appropriate approval.

## Engine responsibilities
| Engine | Owner | Authoritative role |
|---|---|---|
| Deterministic | workload with availability/tasks/organizations public contracts | Recorded hours, availability, calculations, data quality; authorization/policy at each use case; eligibility and hard constraints enforced in recommendations |
| Optimization | recommendations domain/application and a replaceable optimization port | Feasible assignment/redistribution scenarios, sustainability, alternatives, transfer/deadline impacts; no write side effects |
| AI intelligence | ai_intelligence domain/application/provider ports | Arabic/English task/context understanding, complexity, effort ranges, canonical requirement proposals, pattern/risk/forecast assistance and grounded reasoning |

The engines are separate responsibilities and contracts, not three new deployed services. AI outputs meaningfully influence validated task/scenario inputs. AI never replaces authoritative arithmetic or permission enforcement. Deterministic fallback remains explicit and does not claim AI-equivalent analysis.

## Module ownership
- identity: credentials, sessions and authenticated principal.
- organizations: tenant/membership, role and scope policy, future organization policies.
- employees: profiles, teams and future departments, verified skills/experience.
- availability: declared schedules, approved leave, holidays, future effective dated capacities/commitments.
- tasks: lifecycle, confirmed requirements/effort, planned allocations, assignment history and future dependency/remaining-effort evidence.
- workload: pure load/overload/completeness calculations; later authorized history/risk snapshots. It cannot assign.
- ai_intelligence: provider-neutral analysis, untrusted structured proposals, provenance, output validation and evaluation integration. It cannot write verified employee facts or assignments.
- recommendations: feasibility/optimization/scenarios, snapshot versions and human decision orchestration. M1-07 approval calls a narrow task-owned mutation contract and audit contract in the same transaction; no such writer is exposed before that milestone.
- audit: append-only minimal security/business events and authorized reads.
- notifications: future delivery adapter for in-app risk events; introduce only when M1-08 requires it.

## Contracts and flow
```text
Web / future mobile / desktop
             |
Authenticated versioned API -> scope and purpose checks
             |
Task draft -> AI structured proposal -> schema/evidence validation -> user review
             |                                   |
Confirmed task/remaining effort + scoped availability + policies + feedback
             |
Deterministic feasibility and workload -> optimization scenarios
             |                                   |
             +--- validated AI context ----------+
             |
Grounded explanation + before/after + uncertainty + input/engine versions
             |
Explicit manager approve / modify-and-recompute / reject
             |
Current-data/permission/constraint revalidation + idempotency
             |
Atomic task-owned assignment mutation + audit (M1-07)
```

Manual assignment requests use the same approval path. AI and optimization cannot bypass it. Analysis may persist a proposal/snapshot, but must never mutate assignments as a side effect. Hypothetical AI estimates are labeled scenario inputs until accepted. A model request must not hold database locks; approval rechecks freshness after analysis.

## Dependency and data invariants
- Other modules import only the owner's public.py. No private imports or direct cross-module writes. Business domain/application/ports do not import network/web/ORM/provider SDKs.
- Shared code contains stable primitives, not duplicated business logic. App assembly wires adapters/routers/table registry.
- Every tenant repository requires scope from authenticated membership; same-org composite foreign keys defend references. Every use case enforces server-side roles/ownership. Query filters never widen visibility.
- Keep AI proposal IDs, task/input versions, policy/optimizer/model/schema versions and explicit source/confirmation state; do not confuse model confidence with verified truth.
- Apply compatible additive migrations, explicit constraints and rollback guidance. Never backfill invented contracted hours, skills, completion durations or employee experience.
- Week keys are workspace-local dates (Monday), timestamps carry timezone, hour quantities use exact decimals. Total effort, remaining effort and scheduled allocations are distinct quantities.
- Historical workload needs historical inputs, not recomputation using today's schedule. Existing weekly schedules do not yet provide that evidence.
- Future assignment mutation contract must lock affected tasks and capacity inputs in a stable order, enforce latest versions and write the audit transactionally. A snapshot alone is not authorization.

## Cross-platform presentation
FDS tokens/components shared by semantic contract; business rules remain server-side. Locale/theme/role state drives Arabic RTL/English LTR and light/dark interfaces. Ask Falay is an eventual authorized read/propose interface to existing services, not unrestricted tool execution. GUI remains complete for core flows.

## Security, operations and growth
External model transfer requires explicit configuration, disclosed purpose, minimization and retention policy. Model input/output is untrusted; no secrets, broad employee dumps or raw leave reasons. Default unconfigured provider means honest fallback, not a replacement product vision. Bound payloads, latency, retries, concurrency and cost; logs hold metadata rather than private prompts. See SECURITY.md and TESTING_AND_SECURITY.md.

Preserve secure sessions, CSRF, CORS, error envelope, workspace isolation, migrations and CI. Plan backups/restore, retention and monitoring before public release. Initial team size is a pilot envelope, not an enterprise feature claim; benchmark before changing infrastructure. No surveillance, health diagnosis, opaque employee scoring or autonomous personnel action.
