# Hybrid Workload Intelligence and Optimization Contract

See AI_ARCHITECTURE.md for proposal/provider semantics, PRODUCT_VISION.md for objectives, and IMPLEMENTATION_PLAN.md for delivery. This supersedes the rules-only recommendation scope; deterministic rules remain authoritative for arithmetic and feasibility.

## Quantities and missing data
- contracted_hours: declared employment commitment, not inferred from task hours.
- available_task_hours: declared task capacity after approved leave/holidays and additional commitments; never subtract a meeting already excluded from the declared budget.
- total_effort: confirmed task estimate; remaining_effort: separately supported estimate of unfinished work, not elapsed time or inferred percent complete.
- planned_hours(week): explicit remaining-work allocation to one workspace-local Monday week. Never repeat full effort across weeks.
- committed_hours: sum selected-week allocations for active approved assignments and non-done tasks. Unassigned/unscheduled/unknown-estimate work is reported separately.
- remaining_capacity = available - committed (may be negative); overload = max(0, committed - available); utilization = committed/available × 100 only for known positive capacity.
- Unknown capacity produces no percentage/overload assertion; zero known capacity is distinct from missing schedule. Incomplete estimates/allocation coverage must suppress any assertion of verified spare capacity.
- M1-04a calculates recorded planned load only; it is not an actual-time, skills, deadline feasibility, predictive or sustained-risk model. Expanded inputs arrive in M1-04b/c.

## Feasibility gates (M1-06)
Authorized active membership, allowed team, all verified hard required skills and experience requirements where explicitly recorded, current capacity, declared policies, assignment locks, deadlines and dependencies. Model-suggested skills/experience never become employee facts. Missing essential inputs require clarification or a labeled hypothetical scenario. Weekly capacity alone does not prove day-level deadline feasibility.

## Sustainability objectives
Among feasible scenarios, compare overload duration/magnitude, concentration of urgent/complex work, deadline impacts, recipient capacity/reserve, continuity and transfer costs. Neither raw task counts nor historical completion speed are the optimization objective. Stable tie-breaks and versioned policy make fixed validated inputs reproducible. Do not silently choose opaque numeric weights; document and evaluate policy trade-offs. Show exact before/after hours and caveats rather than a purported employee quality score.

## AI participation
Validated AI interpretation may change required skills, effort ranges, dependency proposals and contextual alternatives. Confirmed inputs feed deterministic feasibility and the optimizer; unconfirmed inputs remain visibly hypothetical. AI also assists grounded risk/forecast reasoning when evidence exists. Demonstrate meaningful influence with controlled scenarios, including Arabic and English inputs, rather than restricting AI to explaining predetermined candidates.

## Assignment and redistribution lifecycle
1. Scope and snapshot current people, work, availability and policy inputs.
2. Analyze/review task context via AI; validate schema, evidence and canonical references.
3. Evaluate feasible new assignments or transfers, including relinquished load, recipient load, transfer overhead and deadlines. Return alternatives or explicit no-fit.
4. Present six plain-language answers and before/after values, uncertainty, analysis mode and input versions.
5. Manager approves, modifies-and-recomputes or rejects (M1-07).
6. Server rechecks current scope, versions, capacity, skills and constraints, then atomically writes task-owned assignment and audit with idempotency. AI/scenario generation never executes this step.

Manual alternate assignments follow the same pipeline. Hard-constraint bypass is a separate proposed policy requiring approval, not a general edit field. Undo is a newly validated audited reversal. No assignment mutations before M1-07.

## Required scenarios
Equal counts/unequal complexity; 42h/35h overload; zero/unknown availability; leave and part-time schedules; cross-week effort; missing estimates/skills; deadlines/dependencies; active vs historical assignments; concentrated urgent work; transfer costs that outweigh a move; no-fit/insufficient staffing; scoped data; stale snapshots; duplicate approval; invalid/injected AI output; provider outages; Arabic/English; rejected recommendations and employee objections. No workload-risk diagnosis or fabricated history.
