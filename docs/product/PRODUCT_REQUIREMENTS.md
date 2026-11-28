# Falay Product Requirements

Canonical intent: [PRODUCT_VISION.md](PRODUCT_VISION.md). Canonical MVP scope: [MVP_SPECIFICATION.md](MVP_SPECIFICATION.md). Roadmap: [IMPLEMENTATION_PLAN.md](../engineering/IMPLEMENTATION_PLAN.md). The corrected AI-core direction supersedes the former optional parsing/explanation-only scope.

## Problem and outcome
Ten employees can have equal task counts while three carry most complex, urgent work. Falay must reason about effort, deadlines and available capacity rather than treating counts as workload or completion speed as employee value. The goal is sustainable distribution, timely delivery and informed human choices, not maximum utilization.

## Requirements and milestone ownership
| ID | Requirement | Delivery |
|---|---|---|
| FR-01 | Secure workspace, membership, verified skills, profiles and teams | Existing M1-01/02; retain and extend |
| FR-02 | Distinguish contracted hours, task-available hours, dated commitments, leave and remaining effort; validate units, provenance and incomplete data | M1-04 |
| FR-03 | Understand Arabic/English descriptions; propose complexity, effort ranges, canonical skills/categories/dependencies; ask clarification; keep proposed versus verified facts distinct | M1-05 |
| FR-04 | AI outputs affect validated scenario inputs; evaluate feasible assignments and redistributions using capacity, skills, experience when verified, deadlines, dependencies and transfer costs | M1-06 |
| FR-05 | Prioritize reduction of sustained overload and concentrated difficult/urgent work; never optimize solely for fastest person or raw counts | M1-06/08 |
| FR-06 | Show alternatives, no-fit outcomes, before/after values, assumptions and six-question plain-language explanations | M1-06/07 |
| FR-07 | Authorized approve/modify/reject; atomic revalidation, optimistic concurrency, idempotency and audit on every assignment/reassignment | M1-07; mandatory before enabling writes |
| FR-08 | Sustained-overload/deadline/unfinished-work/concentration indicators, policy-controlled alerts and redistribution opportunities; no health diagnosis | M1-08 |
| FR-09 | Basic employee blockers/effort/workload feedback for MVP; authorized completion evidence, estimate calibration and capacity forecast validation | M1-09a feedback is MVP; M1-09b advanced prediction follows |
| FR-10 | Arabic/English, RTL/LTR, light/dark, centralized FDS, simple task creation and role-based progressive disclosure | UX-01 throughout milestones; mandatory MVP gate |
| FR-11 | One free self-hostable edition, provider-neutral intelligence and truthful deterministic fallback | All milestones |
| FR-12 | Cross-platform contracts, modular boundaries, isolation, AI data minimization, prompt-injection resistance, backups and release operations | All milestones; R1 release gate |

## Role-based experience
Employee: own tasks/schedule/workload/deadlines, assistance requests, blockers and explanations. Manager: team overview, scenarios, approval, workload warnings and reports. Executive: later aggregate department/organization planning with separately reviewed permissions and privacy thresholds. Administrator: account/workspace/security/provider/policy management. Role-specific navigation is a requirement; shared navigation in the current build is a known gap, not sufficient authorization.

## Intelligence and fairness
Contextual AI skill matching may map task language to a canonical skill or propose a new requirement for review; it cannot confer a skill on an employee. Unknown experience is unknown. Proposed effort ranges include units, assumptions, source/model version and uncertainty. Deterministic calculations enforce feasibility, optimization compares trade-offs, and AI contributes materially to interpreting context and uncertainty. Rejected proposals and employee objections are evidence for review, not automatic negative performance labels.

## Privacy and reliability
No passive surveillance, protected-attribute ranking, unsupported mental-health inference, autonomous discipline or out-of-scope model access. External providers require explicit administrative configuration and data disclosure; secrets never enter prompts. AI outputs and retrieved text are untrusted. Fallback must remain useful and honestly state that AI understanding/forecasting was unavailable.

## Success and validation
Pilot targets, not claims: 100% assignment mutations authorized and audited; zero hard-constraint violations or cross-tenant disclosures in the evaluation gate; meaningful AI influence demonstrated by controlled scenario tests; 90% unassisted core-task completion among nontechnical participants with no critical usability failures. Measure latency, cost, hallucinations, explanation quality and manager acceptance without treating acceptance as correctness. See TESTING_AND_SECURITY.md.

## Scope boundaries
MVP release includes AI understanding, optimization, redistribution, approval/audit, workload visualization/basic indicators, basic feedback, Arabic/English and both themes. Advanced forecasting, integrations, recurrence/attachments/comments/templates, departments/executive analytics and full Ask Falay are phased subsequent capabilities. Native clients and enterprise SSO are future expansion, not reasons to duplicate server rules now.
