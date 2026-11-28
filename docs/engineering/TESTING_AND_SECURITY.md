# Testing, Privacy and Security Acceptance

## Required test layers
- Unit: capacity math, skill gates, workload recommendation ordering, task lifecycle, validation.
- Module contract: verify no imports from private internals; adapters mocked.
- API/integration: org ID boundaries, permissions, optimistic concurrency, migrations, idempotency, error response contracts.
- End-to-end: invite -> task -> recommendation -> human approval -> employee view -> audit record.
- UX: loading/errors/empty/no candidate; responsive desktop and mobile; keyboard-only; labels/contrast; Arabic RTL and English LTR.
- Reliability: AI disabled, timeout, invalid AI output, database transient failure with explicit non-duplication.

## Security baselines
- Protect CSRF/XSS, session cookies, brute force attempts; secure password storage and rotation.
- Validate input; server-side RBAC and tenant isolation for every route and read model.
- Secrets in env/secret store, never in Git or docs; no hardcoded demo credentials in production.
- Audit sensitive changes while redacting PII; allow restricted admin viewing.
- External AI opt-in with explicit data disclosure and minimal prompt payload; do not send employee data unnecessarily.
- Data deletion/export principles, retention, encrypted transport and backup/restore docs.

## UX quality gates
- Compare to unique Falay design tokens, NOT copied third-party UI.
- Week selection changes summaries correctly; charts also show exact textual values.
- Manager vs employee interface correctly differs.
- Selected recommendation cannot be confused with a completed assignment.
- UI remains comprehensible in explicitly labeled deterministic fallback; full MVP acceptance also requires a real AI-enabled flow.


## AI evaluation matrix (M1-05 onward)
Use realistic fictional inputs with known expected constraints and evidence; include Arabic (including ordinary regional phrasing) and English. Version fixtures, annotations, schema/prompts/model configurations and optimizer policies. No production employee datasets in development by default.

| Scenario family | Expected evidence |
|---|---|
| Equal counts/different complexity, different schedules/hours | Effort-based loads differ; no task-count or fastest-person shortcut |
| Missing skills/estimates, ambiguity or unsupported experience | Clarification/unknown/unverified outcome, no invented employee fact |
| Leave, zero capacity, overload, deadlines/dependencies | Hard constraints hold; exact before/after arithmetic |
| Repeated concentration on reliable employees | Sustainability objective can choose another feasible option; documented trade-offs |
| Infeasible assignment or insufficient team capacity | Explicit no-fit, split/deadline/staffing options, never forced assignment |
| AI changes contextual requirement/effort range | Validated reviewed outputs alter scenario feasibility/order, not only explanation text |
| Invalid structured output, fabricated references, prompt injection | Reject or clarify; no scope expansion, tool execution or hidden writes |
| Outage/timeout/invalid output | Bounded retries/time; draft retained; truthful deterministic fallback |
| Unauthorized request or foreign evidence | 401/403/404 by policy, no private data retrieved or returned |
| Feedback/history/forecasting | Provenance, contestability, no temporal leakage; uncertainty and baseline comparison |

## Metrics and gates
- Hard safety gates: zero observed cross-tenant disclosure, unauthorized mutations, hard-constraint violations or invented verified employee facts in the release evaluation corpus. Any such failure blocks release regardless of average quality.
- Measure task interpretation/skill mapping accuracy against human-reviewed expected ranges; distinguish acceptable uncertainty from unsupported assertions. Report hallucination counts/rates with dataset denominator and rubric.
- Measure workload distribution improvement and overload detection on known fictional scenarios (precision/recall and false-positive review), not a claimed clinical burnout metric or real-world benefit percentage.
- Score explanations for evidence grounding, six-question completeness, plain language and Arabic/English quality. Human review required; no self-grading-only release claim.
- Record manager acceptance/rejection with reasons; acceptance is feedback, not correctness or employee quality.
- Record latency distribution, timeouts, cost per analysis/scenario, input size and local resource use. Establish approved provider-specific operational budgets before rollout; do not invent a guaranteed cost/latency target or enable paid usage implicitly.
- Compare optimization and forecasts with transparent baselines; fixed validated inputs/versions yield reproducible optimization. AI variability is measured separately. Evaluate holdouts, calibration, history gaps and drift before adaptive/predictive production readiness.
- Require contract/unit tests with fake providers plus integration/evaluation against a real configured model. Mocks alone never establish AI readiness.

## Usability and localization gate
Test core flows in Arabic RTL/English LTR and light/dark; date/number/timezone formatting, bidirectional text, keyboard, screen reader, 200% zoom, responsive sizes and reduced motion. Measure nontechnical participants' unassisted completion with a documented protocol/sample in both languages. Target at least 90% core-task completion and no critical errors; report failures and untested cases. Historical feature completion does not grandfather missing revised MVP requirements.

## AI threat model and privacy
Input text, attachments/retrieval and model output are untrusted. Enforce scoped retrieval before model calls and reference validation afterward. No secrets/private leave reasons/protected attributes in prompts; no model tools with assignment-writing authority. Use allowlisted schemas, bounded payloads/concurrency/time/cost, minimal redacted telemetry, retention/expiry and provider egress control. Protect configuration against secret leakage and arbitrary endpoint/SSRF abuse when providers are implemented. Do not store chain-of-thought; store concise evidence-based explanations and decision metadata.

A manager approval service must recheck current inputs and commit assignment+audit atomically. Every manual choice and AI proposal follows that path. Introduce risk notifications only with recipient permissions, dedup/cooldown and meaningful change rules. Learning from history requires authorized evidence, correction/deletion controls and retention review; no passive productivity monitoring.
