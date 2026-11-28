# UI / UX Design System — Teams × Apple inspired (not a clone)

## Creative brief
Use **Microsoft Teams-like information architecture** for workplace collaboration (persistent workspace navigation, clear team/task context, activity/notifications, predictable list/detail navigation) blended with **Apple Human Interface Guidelines-inspired craft** (clarity, depth used sparingly, generous white space, strong typography, native-feeling controls, purposeful motion, accessibility, consistency and polish). Create Falay's own distinct identity; do NOT reuse Teams/Apple names, icons, logos, exact pixel layouts, proprietary fonts or artwork. Falay is a Zorvak Labs product; branding belongs to Zorvak Labs.

## Experience goals
- Feels calm, capable and professional, not like a flashy AI chatbot.
- Show the most important problem (capacity/risk) first, with obvious next actions.
- Data-heavy on desktop but comfortably scannable on small devices.
- Workplace familiar, with fast keyboard-driven operations where appropriate.
- Progressive disclosure: show summary first, expand for reasoning, uncertainty and details.

## Information architecture
Desktop: slim global sidebar with the Falay mark, Overview, Tasks, Team, Intelligence, My Work, Settings; workspace switcher at top; identity/help at bottom. Central workspace header has page title, team/week switcher and primary action. A secondary right-side inspector opens on task/person/recommendation selection without navigating away. Contextual activity panel optional later; avoid overcrowding MVP.
Mobile responsive web: app header, condensed bottom navigation for key destinations or accessible navigation drawer; list/detail and full-screen overlays instead of dense side-by-side panes. Respect safe areas and touch targets. Future native apps should use platform-native navigation, not embed desktop UI unchanged.

## Brand foundations — Falay (brand reference v1, Nov 2026)
Product name **Falay** (Arabic فلي), "Workload Intelligence by Zorvak Labs". Tagline: *Work. Beautifully balanced.* Inspired by the Emirati aflaj (channels that distribute water); the flowing F symbolizes intelligent distribution of work. Personality: precise, calm, confident and human. Reference sheet: `docs/design/brand/falay-brand-reference-v1.png`.

**Monochrome by design.** Palette: Black `#000000`, Graphite `#1D1D1F`, Space gray `#86868B`, Silver `#D2D2D7`, Porcelain `#F5F5F7`, White `#FFFFFF`. Primary actions are graphite (light) / porcelain (dark). Semantic status colours (success/warning/danger) are used **only** to communicate state, always paired with a text label.

**Logo usage.** Keep clear space around the mark; never stretch, recolour (other than black/white reversal) or add effects. The approved artwork is a raster concept; the vector master and exact wordmark are pending — until then the UI uses the extracted raster mark (`apps/web/public/brand/`) and sets the wordmark "falay" in Inter. App icon: black mark on a white rounded square.

### Semantic design tokens (source of truth: `packages/design-tokens/tokens.json`)
| Token | Light | Dark |
|---|---|---|
| background (canvas) | `#F5F5F7` | `#000000` |
| surface (card) | `#FFFFFF` | `#1C1C1E` |
| surface-subtle | `#F5F5F7` | `#2C2C2E` |
| text | `#1D1D1F` | `#F5F5F7` |
| text-muted (secondary) | `#6E6E73` | `#A1A1A6` |
| border | `#D2D2D7` | `#38383A` |
| accent / accent-contrast | `#1D1D1F` / `#FFFFFF` | `#F5F5F7` / `#000000` |
| success / warning / danger | `#1F7A55` / `#8A5A00` / `#C0362C` | `#4CD68E` / `#FFBF4D` / `#FF7A70` |

Spacing on an **8px grid**. Corners: cards 16–24px (`--radius-lg` 20px), buttons/inputs 10–14px (`--radius-sm` 10px, `--radius-md` 14px). Motion 180–300ms with reduced-motion support. Depth: subtle elevation; glass/translucency on overlays only. Themes: light/dark; RTL/LTR. Every text/background pair is checked for WCAG AA (4.5:1) by `tokens.test.mjs`.

## Typography
**Inter** (Regular 400, Medium 500, Semibold 600) for the English UI; **IBM Plex Sans Arabic** for the Arabic UI. Both are SIL Open Font License fonts, self-hosted at build time via `next/font` (no runtime third-party requests). Fallback stack: `-apple-system`, `BlinkMacSystemFont`, `Segoe UI`, `Arial`, `sans-serif`; never bundle proprietary Apple or Microsoft fonts. Base ~15px body, modest hierarchy, tabular numerals for hours/percentages, good line height, max-width reading columns. RTL uses `dir="rtl"` with logical CSS properties; the logo mark is never mirrored.

## Key components
WorkspaceSwitcher, AppSidebar, PageHeader, Search/CommandEntry (later), StatTile, TeamCapacityRow, CapacityBar, WorkloadTrend, TaskTable, TaskInspector, SkillChip, AvailabilityPicker, RecommendationCard, ExplanationDrawer, ApprovalDialog, Toast, EmptyState, ErrorState, LoadingSkeleton, AuditTimeline. Build from accessible primitives, maintain shared component contracts; avoid every screen hand-rolling controls.

## Five screen compositions
1. **Overview:** title + week/team filter; 3–4 compact stat cards; ranked list of capacity risks with non-judgmental labels; weekly distribution bars; recent changes; single "Review assignments" CTA.
2. **Tasks:** segmented filters (All/Mine/Unassigned/At risk), search, sortable task list with due date/effort/status/assignee; open right inspector to edit; unassigned task has "Find suitable teammate" action.
3. **Team:** clear people rows, role, skill chips, weekly hours and availability; private/uncertain values marked; manager can inspect permitted profile, employee sees own details.
4. **Intelligence:** task/context at top; ranked **recommendations, not commands**, projected capacity before/after, reasons, constraints, confidence in DATA QUALITY (not algorithmic certainty); manager review and explicit confirm.
5. **My Work:** personal to-do, blockers and estimates, lightweight status controls, correction request; avoid comparisons with coworkers.
6. **Settings:** member permissions, team schedules, timezone, AI disabled/local/provider, support/privacy/export.

## Critical interaction: recommendation review
Task selected → `Analyze options` → loading skeleton → candidate cards with rationale and projected hours → manager optionally adjusts estimate/schedule → review dialog with exact change → **Confirm assignment** button → success + audit event. AI's role appears as small helper explanation, not an anthropomorphized autonomous manager. Candidate card must always explain if input is missing or stale. If no fit, explicitly say so and present non-personal alternatives.

## Visual semantics
Capacity bars have **text labels**, available/committed figures and accessible color-independent indicators; avoid green=good/red=bad judgments about people. Don't use employee leaderboards or gamified speed rankings. Display 'Estimated capacity' and 'Potential overload', not 'lazy', 'low productivity' or 'burnout diagnosed'.

## Layout / responsive rules
- Base grid 8px rhythm derived from 4px token; dense tables only where usable.
- Desktop sidebar ~220–260px, content max ~1440px; tablet collapsible sidebar; mobile <768px cards/stacked details, never horizontal micro-text tables without alternative view.
- Tap targets ideally >=44x44px; keyboard tab order, focus-visible, Escape closes overlays, clear form errors; support reduced motion.
- Transitions ~120–220ms for navigation and disclosure, no decorative loading delays.
- Keep primary action visible in contextual workflow; destructive actions need confirmation.

## Do / don't
DO: explicit labels, transparent explanations, predictable navigation, accessible contrast, searchable tasks, calm whitespace, responsive density, edit-before-approve, human authorization.
DON'T: clone Teams/Apple assets/UI pixel-for-pixel, floating generic AI chat as main screen, glossy excessive gradients, confetti, shame-based employee scores, hidden approvals, auto assignment, unreadable charts.

## Design acceptance
Visual review at widths ~375, 768, 1280; dark mode + 200% zoom; keyboard-only and screen-reader smoke tests; every chart has numeric/table alternative; approved recommendation state clearly distinguishable from proposed state. Component snapshots and accessibility checks in CI when feasible.
