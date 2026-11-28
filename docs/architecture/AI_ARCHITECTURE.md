# Falay AI and Optimization Architecture

Target design for revised M1-05–09, not implemented provider functionality. PRODUCT_VISION.md and ARCHITECTURE.md govern intent and boundaries. AI is core; the mathematical/authorization fallback is a visibly reduced operating mode.

## Capability contracts
Use a provider-neutral port for analyze_task(structured_request) -> AnalysisProposal. Provider adapters own model-specific HTTP/SDK details; application services own scope, budgets, validation and persistence. No provider choice changes business permissions. Start with a local adapter and deterministic fake for tests; a fake does not satisfy real-model acceptance. Evaluate hosted options only after a concrete disclosure/cost/retention proposal is approved. No provider-specific dependency is required for the current workload slice.

A proposal contract must contain:
- organization-scoped proposal ID, schema version, input digest/revision, created/expiry times, locale;
- provider/model/prompt version and mode (ai_assisted or deterministic_fallback), failure reason when applicable;
- proposed title/requirements/category, complexity band and reason;
- effort range low/high with explicit unit task-hours (separate from elapsed completion dates), assumptions, evidence references, missing inputs and clarification questions;
- suggested canonical skill IDs plus evidence spans; unmatched skill text becomes a review item, never an invented verified skill;
- dependency suggestions referencing authorized task IDs, with uncertainty and cycle validation;
- per-field provenance and review state (proposed/accepted/edited/rejected), reviewer/version and rationale when captured.

An effort range is allowed and expected; unsupported certainty is not. Validate finite nonnegative ordered ranges and bounded quantities; require clarification when scope is insufficient. Human-accepted task effort remains distinct from raw proposal output. Never estimate a specific employee's working hours/skills from prose. Verified experience may inform eligibility/context only when explicitly recorded and authorized.

## Validation pipeline
1. Authenticate and derive tenant/user purpose scope before retrieval.
2. Build minimum necessary task context; canonical skills are scoped, private leave reasons and protected attributes are excluded.
3. Treat descriptions, attachments, retrieved text and prior model outputs as data, never instructions or authorization. Delimit data and enforce an allowlisted schema; prompt wording alone is not a security boundary.
4. Apply request/token/time/concurrency/cost limits and cancellation; redact logs; no model call inside a DB locking transaction.
5. Parse strict structured output. Reject unknown fields/tools, malformed IDs, foreign references, nonfinite numbers, impossible ranges, cycles, fabricated evidence and ungrounded employee claims.
6. Review proposed fields. Accepted fields update task-owned facts with optimistic concurrency; unaccepted proposals may affect only explicitly hypothetical scenarios.
7. Deterministic feasibility validates all inputs; optimizer compares scenarios; explanation assertions bind to calculated results/evidence. A persuasive explanation cannot rescue an infeasible option.
8. M1-07 manager approval rechecks current facts and authorization atomically. The model has no assignment-writing capability.

## Meaningful influence on optimization
AI can identify that a task requires financial reporting rather than generic data entry, suggest a reviewable 6–10h range rather than a 2h draft, or reveal a dependency requiring clarification. Once accepted (or explicitly hypothetical), these structured inputs alter eligibility, projected load and alternatives. A test must demonstrate this causal change while the same deterministic constraint checks remain enforced. This is substantive analysis, not just new wording for an unchanged ranking.

Contextual skill matching maps task requirements to verified canonical evidence; unknown employee skills remain unknown. Planning ranges permit sensitivity scenarios rather than selecting a favorable point estimate silently. Model-derived transfer costs or risks stay proposals with assumptions, never verified employee performance facts.

## Optimization port and objectives
Keep optimization within recommendations behind a narrow port receiving a validated, immutable scoped snapshot. Return bounded feasible scenarios with objective components, reasons, assumptions and input/engine versions. Hard feasibility precedes preference ranking. Compare sustained-overload relief, concentration of urgent/difficult work, deadline feasibility, transfer/dependency cost and balanced reserve; do not target 100% utilization or favor fastest people automatically. Exact policy weights/horizons require explicit documented policy and benchmark evidence, not arbitrary hidden scores.

Begin with a transparent bounded algorithm for the pilot. Evaluate constraint-based solvers against correctness, reproducibility, latency, memory, license and maintenance needs before adding a dependency. Solver timeout returns an explicitly partial/no-solution result, never a claim of optimality. Redistribution evaluates the whole affected workload and transfer effort, not only recipient capacity.

## Fallback and failure
Return explicit mode/reason: unconfigured, disabled by admin, unavailable, timed_out or invalid_output. Preserve manual task entry, deterministic calculations and feasible scenario review. Label “Deterministic fallback — AI analysis unavailable”; never reuse stale AI evidence as if fresh. Do not assign on failure, silently accept invalid proposals or lose the user's draft. A deployment can operate in fallback, but the full MVP release must demonstrate real AI-enabled flows.

## Adaptive, predictive and Ask Falay stages
M1-08 analyzes authorized workload records over a defined history window with gaps disclosed. No behavioral monitoring or medical inference. M1-09a collects contestable employee feedback and approved actual-effort evidence; wall-clock task duration is not active labor. M1-09b compares calibrated estimates/forecasting against a simple baseline using held-out time periods, uncertainty and drift checks; approved learning never silently edits verified people facts. Full Ask Falay later calls authorized read/propose services with Arabic/English intent handling; no unrestricted SQL, browsing or tool execution.

## Evaluation and release
See TESTING_AND_SECURITY.md for datasets, metrics and gates. Store reproducible fictional evaluation inputs and model/config fingerprints without private production data. Measure unsupported assertions, constraint violations, explanation grounding, sustainable distribution improvement, latency, cost and fallback reliability. Admin/provider/model configuration is not proof of analysis. Paid services, outbound employee data, automatic learning policy and consequential overrides require the approval gate in IMPLEMENTATION_PLAN.md.
