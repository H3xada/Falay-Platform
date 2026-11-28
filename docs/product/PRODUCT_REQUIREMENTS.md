# Product Requirements Document (PRD)

## Product
**Falay — Workload Intelligence** (by Zorvak Labs; tagline "Work. Beautifully balanced.") — a transparent, open-source team-capacity and task-assignment decision support system from Zorvak Labs.

## The real problem
Teams can inadvertently concentrate hard/urgent work on a few reliable people. Task counts alone do not reveal complexity, deadlines or realistic capacity. Employees may have invisible blockers, and managers may make decisions from incomplete information. We must neither presume every imbalance is unfair nor claim a software estimate measures employee competence.

## Desired outcome
Managers can see capacity, discover potential overload, explore feasible assignments and explicitly approve a change. Employees can see and correct their own task and effort information. The product should be approachable enough for a small business but structured enough to extend to larger organizations.

## Primary personas and permissions
- **Organization admin:** manage workspace, membership, configuration, audit access within authority.
- **Manager:** configure team/task data for permitted teams, review suggestions, approve assignments, resolve estimate disputes.
- **Employee:** view own work, update own task status, flag blockers, propose effort corrections, inspect relevant assignment explanation. Never see other employees' private data without explicit permissions.
- **Optional observer/read-only role:** defer beyond MVP unless needed.

## Core user journeys
1. Admin creates workspace and invites users; admins assign manager/employee roles.
2. Manager records verified skills and task-work capacity; employee can review/correct their own availability through an approval workflow.
3. Manager enters/imports tasks manually; sets estimated hours, required skill, due date, priority and optional team.
4. Dashboard calculates weekly committed effort and alerts on potential overload; no moral judgments.
5. Manager opens an unassigned task; system returns 0–3 explainable candidate recommendations or an explicit no-feasible-match outcome.
6. Manager accepts, rejects or changes a candidate; API rechecks current capacity and permissions at approval time and logs the decision.
7. Employee sees new work, updates status, flags blockers or unrealistic estimates; dashboard refreshes.
8. Optional AI can structure messy task descriptions and explain recommendations using provided verified facts; user must confirm generated fields before saving.

## Out of scope
Payroll, attendance/location surveillance, productivity ranking, automated personnel decisions, autonomous task changes, recruitment, HR discipline, large-enterprise SSO, deep integrations, machine-learning performance predictions, native mobile/desktop apps in v1.

## Operating principles
- Fairness is contextual, not equal task counts.
- Be explicit about incomplete information and estimated hours.
- Consistent rules, deterministic outcomes and audit trail.
- Managers cannot silently override employee privacy or ignore access boundaries.
- AI can be switched off without loss of core value.
- One edition available to everyone, locally/self-hostable.

## MVP success measures (proposed pilot, not promises)
- 100% of assignment changes require authorized user action and leave an audit record.
- 100% of displayed recommendations have a human-readable reason and any caveat.
- Key workflows work with AI disabled.
- Pilot managers understand why an employee is suggested and can decline; employees can challenge estimates.
- Manual scenario tests for 10 people / 3 overloaded workers produce correct warning and realistic alternatives.
- Zero unauthorized cross-tenant access in automated tests.

## Ethical constraints
Do not label people lazy, low-performers, burned out, incompetent, or clinically at risk. Do not base skills or ability on protected traits. Avoid algorithmic discipline. Recommendations are advisory, require current data, and must never be portrayed as objective truth.
