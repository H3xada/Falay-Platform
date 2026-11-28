# Falay | فلي — Master Product Vision

Owner direction accepted 2026-11-28. This is the canonical product intent, superseding the former optional-AI framing. Requirements and release scope are in PRODUCT_REQUIREMENTS.md and MVP_SPECIFICATION.md; the executable roadmap is docs/engineering/IMPLEMENTATION_PLAN.md. These files serve the requested PRODUCT_VISION/ROADMAP roles without duplicate competing documents.

**Zorvak Labs · AI-powered Workload Intelligence Platform · Work. Beautifully balanced.**

Falay helps organizations understand, distribute and manage work intelligently, equitably and sustainably. It combines AI understanding, deterministic calculations and optimization to identify overload, find suitable alternatives, explain trade-offs and support human decisions. It is neither a conventional task tracker with a chatbot nor an employee surveillance or assessment system. Equal task counts do not mean equal workloads. Reliable or fast employees must not be repeatedly burdened simply because they finish work quickly.

## Product outcomes
- Understand declared workload and available capacity, including effort, complexity, skills, verified experience, responsibilities, schedules, leave, meetings, deadlines, dependencies and reported blockers.
- Generate suitable assignment and redistribution scenarios, show before/after workload, and require manager approval for every live change.
- Identify sustained excessive workload and upcoming capacity pressure, including assignment concentration, repeated deadlines, unfinished work and authorized employee feedback. These are workload indicators, never mental-health diagnoses.
- Eventually forecast capacity shortages, project/department feasibility and staffing needs; support what-if questions about deadlines, new work and leave.
- Improve estimates using validated completion information, revised estimates and accepted/rejected recommendations, with provenance and human correction. Do not infer employee worth or silently change verified facts.
- Reduce unnecessary administration while keeping decisions understandable, auditable and reversible where practical. Do not claim measured productivity or burnout reductions without evidence.

## Three interconnected engines
1. **Deterministic:** authoritative mathematics, calendars, hours, permissions, policies, hard constraints and validation.
2. **Optimization:** feasible assignments and redistributions, sustainability objectives, alternatives, transfer costs, dependencies and deadline impact. Evaluate constraint-based methods against the actual workload before selecting a solver.
3. **AI intelligence:** task understanding, contextual analysis, complexity and effort ranges, skill requirement proposals, pattern/risk analysis, forecasting assistance and reasoning. Validated structured outputs must materially influence scenario inputs and recommendations; AI is not restricted to narrating a fixed ranking.

AI is a core product capability. Providers are replaceable, including self-hosted options. A clearly labeled deterministic fallback is required for unavailable/unconfigured AI; it preserves safe planning and never claims equivalent AI analysis. No mandatory paid edition or provider. No paid feature gates. The initial pilot targets 5–30 people; boundaries support enterprise growth without prematurely building enterprise infrastructure.

## Human control and privacy
Managers can approve, modify or reject proposals after reviewing impact, uncertainty, reasons and trade-offs. Deterministic validation and current permissions always gate writes. AI may suggest an effort range with assumptions; it must never invent verified employee skills, availability, work hours or historical performance. Never autonomously assign, redistribute, discipline, diagnose, access another workspace or treat productivity as the sole measure of a person's value. Historical information is authorized, purpose-limited and contestable; no covert monitoring.

## Experience
Maximum capability, minimum complexity. A sixth-grade student should understand the main interface without formal training. Target one to three interactions for common actions where practical; safety/approval steps remain explicit. Start task creation with what needs doing, due date and a person preference or recommendation request; the person preference is a proposal, never a direct assignment. Reveal priority, effort, skills, dependencies, recurring schedules, attachments and constraints as advanced options when implemented. Do not show dead controls for future features.

Plain-language recommendations answer: what is happening, why it matters, what to do, why it fits, expected impact and the manager's next action. Advanced evidence remains available on demand. Employee, manager, executive and administrator experiences expose only authorized relevant functions. The current admin role includes operational management; a distinct executive/department access model requires a later reviewed permission design.

## Long-term product map (not a claim of implementation)
- **Home:** daily/personal overview, deadlines, alerts, recommendations and quick actions.
- **Tasks:** subtasks, recurrence, dependencies, attachments, comments, templates, views and recommendations alongside the existing lifecycle.
- **People:** profiles, teams/departments, verified skills/experience, capacity, schedules, leave and feedback.
- **Workload:** person/team/department distribution, history, capacity planning and before/after redistribution.
- **Falay Intelligence:** task analysis, effort ranges, risk, alternatives, forecasting, simulations and recommendations.
- **Calendar:** work deadlines, approved leave, schedules, commitments and later integrations.
- **Reports:** workload/capacity trends, risks, delivery context, exports and executive summaries; no surveillance leaderboards.
- **Settings:** organization, permissions, policies, security, integrations, notifications, AI, retention, languages, appearance and audit.
- **Ask Falay:** eventual Arabic/English authorized natural-language queries and proposals, complementing the GUI. Requests such as “Organize next week's workload” or “وزع مهام الأسبوع بطريقة أفضل” produce reviewable scenarios, not autonomous writes.

## Identity and design
Premium, calm, international and monochrome, inspired by the organized distribution of water through Emirati aflaj. Preserve the approved logo/wordmark. Centralized Falay Design System (FDS), Inter/IBM Plex Sans Arabic, light/dark, Arabic RTL/English LTR, accessible contrast, responsive layouts, 8-point spacing, restrained motion and reduced-motion support. See docs/design/UI_UX_DESIGN_SYSTEM.md for tokens and component rules.

## Completion standard
Technical functionality is necessary but insufficient. Verify discoverability, permissions, reliability, both languages/directions and themes, keyboard/screen-reader behavior and recovery. Measure nontechnical-user unassisted core-task completion against a **90% target with no critical usability errors**; this is not an achieved metric. Preserve working code; never equate a document, prototype, test fixture or stub with a shipped capability.
