---
name: component-checker
description: Audit this project's existing React components — find duplicated components that play the same role, design-token drift (hardcoded colors/spacing), oversized files, prop explosion, misplaced runtime boundaries, and accessibility gaps — then propose and apply commonization (reuse / promote / merge / split). Trigger on {{CHECKER_TRIGGER_PHRASES}}, or when "component-checker" is mentioned. Do NOT use to build a brand-new screen (that is the sibling `screen-creator` skill), to redesign the visual language, for native Android/iOS code (the `android-component-checker` / `ios-component-checker` skills), or for backend work.
---

# Component Checker

Audit components that **already exist** and consolidate them. This skill maintains the component layer of
**{{PROJECT_NAME}}** ({{LANGUAGE}} / {{FRAMEWORK}}) — it does not build new screens.

## Quality rules — one source of truth, shared with screen-creator

The commonization rules for this project (reuse / promote / new, the prop-explosion signal, the runtime
boundary rule, data ownership, token discipline, semantic markup) live in the sibling **`screen-creator`
skill: `.claude/skills/screen-creator/SKILL.md`, its "Quality rules" section**. Follow them; do **not**
restate or fork them here. Both skills were generated from the same project recipe, so that section is the
single authority — keeping the rules in one place is what stops the two skills from drifting apart.

The token names and the component inventory live in **{{DESIGN_SYSTEM_PATH}}**.

The catalog of defects that pass every check and still render broken — or cluttered (family I:
composition & density), or merely unfinished (family J: edges, corners & interaction states) — lives
there too:
`.claude/skills/screen-creator/assets/visual-defect-checklist.md`. Its grep block is a static audit — run
it across the components under review, not only over a diff, and report hits as findings like any other.
Composition drift is audited the same way as token drift: screens that wrap themselves in ad-hoc widths
instead of the project's page container, and tables whose header sits on a different axis than its cells,
are findings against Appendix A's "Layout & composition" rules in the sibling skill. So is an
**unchosen value**: a control row with no `gap`, an icon button under the touch minimum, an input at
14px, a toast on a 2-second timer. The bar is the sibling's
`.claude/skills/screen-creator/assets/ui-defaults.md` — the project's own value first, that file's
default second — and a value that leaves both with no recorded reason is a finding, while one with a
reason beside it is not.

## Step 0 — Refresh context

Run `{{CONTEXT_SNAPSHOT_CMD}}` (the sibling skill's snapshot; this skill ships none of its own), then read
`.claude/skills/screen-creator/assets/codebase-context.md` for the current component inventory. Auditing
from a stale inventory produces findings about components that moved or no longer exist.

Two reconciliations before detecting anything:

- **Snapshot vs Appendix A.** Compare the snapshot's `Scale` section to any counts Appendix A recorded at
  generation time. If they differ, every measured verdict in the appendix ("no repeated role yet", "the
  largest file is N lines") is void — re-derive from the snapshot. A stale "not applicable yet" is not
  permission to skip a check; on this pair's first real audit, the strongest findings were in exactly the
  category a stale line said to skip.
- **Snapshot vs {{DESIGN_SYSTEM_PATH}}.** If the snapshot lists components absent from the design-system
  doc (or the reverse), the doc is stale: audit from the snapshot, and **update the doc as part of this
  pass** — its role lines and known-duplicates table are this audit's output as much as the report is.
  If the folder carries an `inventory.md` coverage map, reconcile it the same way: a `filled` row whose
  Where no longer resolves gets downgraded, and an element the snapshot proves exists but the map still
  calls `missing` gets its row filled. Never flip a row to `filled` from the map's own optimism — only
  from a component the snapshot lists.

## Step 1 — Scope

If the user names a folder, route, or component, audit only that. **In a non-interactive run** (nobody is
there to answer: headless, cron, subagent — not merely a runtime that lacks `AskUserQuestion`) do not
stop: take the default scope (the shared component folder), run the audit, and report. Step 4 stays gated on a human either way — the report is the
deliverable, and nothing is applied without approval. Otherwise propose a scope and confirm
before proceeding — a whole-repo component audit produces a report nobody reads. Good default scopes: one
route section, the shared component folder, or the components a recent branch touched.

## Step 2 — Detect

Run these checks over the scope. Each is a grep-able signal; confirm every hit by reading the file
before reporting it, because the cheap signal has false positives and a wrong finding costs the user more
than a missed one.

| # | Check | Signal to look for | Why it matters |
|---|-------|--------------------|----------------|
| 1 | **Duplicate role** | two components with similar JSX shape / prop sets under different names | the reason the same button exists five times |
| 2 | **Token drift** | **start at `{{BACKLOG_PATH}}` if it exists** — that backlog is already scanned, counted and named, so working it beats re-deriving it, and it also records what is *deliberately* not drift. Then scan the scope for what it misses: raw hex or `rgb(`/`rgba(` in component files and in stylesheets **outside the token-declaration blocks**, a Tailwind palette class (`bg-violet-600`, `text-gray-400`) or `font-[…]` where the project has semantic tokens, plus a magic `px`/`rem` where a spacing/radius/type token already exists. Scope per the sibling's "Quality rules" — the token rule reaches only the value families this project tokenizes, and a class pasted from its interaction-state recipe is convention, not drift. {{TOKEN_EXEMPTIONS}} | invisible to theming; breaks on the next design change |
| 3 | **Oversized file** | files over ~500 lines, or a component with 3+ distinct responsibilities | the split axis is responsibility, never "part 1/2" |
| 4 | **Prop explosion** | >8 props or >3 boolean props | usually two components wearing one name |
| 5 | **Boundary misuse** | {{BOUNDARY_CHECK_ROW}} |
| 6 | **Data-ownership leak** | nullable data props (`data?:`/`\| null`), `isPending` re-checked in a child, `?.` chains on fetched data | means the loading gate above is not doing its job |
| 7 | **A11y / semantics** | `<div onClick>`, inputs with no associated label, images with no `alt`, headings out of order | fails keyboard users and makes the component untestable by role |
| 8 | **Over-engineering** | a wrapper component that only forwards props; a hook wrapping one `useState`/`useQuery` with nothing added; a prop or variant **no call site passes** (grep it); a barrel re-exporting one file; a context with one consumer; a hand-rolled `formatDate`/`groupBy`/`debounce`/`clamp` where `Intl`, `Object.groupBy`, `Map`, `Math` do it; a dependency doing what the platform does (`<dialog>`, `<details>`, `popover`, `<input type=date>`, CSS `:has()`) **when the house has no component for the role** | the best code is the code never written — every line here is one the next reader decodes at 3am, and the deletion is the whole fix |
| 9 | **Deferred shortcuts** | `grep -rnE '(//|/\*|\{/\*) ?ponytail:' <scope>` — every marker `screen-creator` left is a ledger row: what was simplified, its ceiling, its upgrade trigger. Two findings: a marker with **no trigger** (`no-trigger` — it will rot), and a marker whose trigger **has been met** (the list it capped at ~200 rows now has 800) — that one is work due now, not later | a deferral nobody tracks becomes permanent by accident; the ledger is what keeps "later" honest |
| 10 | **Edge & state drift** | an interactive component missing one of the five states (resting / hover / pressed / `focus-visible` / disabled); `focus:` instead of `focus-visible:` on a button, link, or row; `rounded-*` on one element and `hover:`/`active:` on another; a border that exists only in a state; `active:scale-*`; a card in a region whose siblings draw a border while it draws none; a radius off the project's scale (`rounded-[7px]`). The checklist's family J is the symptom list and its grep block finds the mechanical half | the "small stuff" — a missing edge, a corner that breaks on press — is what users notice first and report as unfinished; it never fails a build, so this audit is the only place it gets caught |
| 11 | **Partial registration** | a convention the sibling's Appendix A "Paired conventions" lists as registered in N places, filled in fewer. Mechanical passes: `var(--x)` referenced with no declaration anywhere; a selector in a base list and missing from the responsive / sizing / surface list beside it; an `animation: … infinite` absent from the `prefers-reduced-motion` suppression list; a dictionary key in one locale file and not the other, or a user-visible string (`aria-label` included) never routed through the translate call; a registry entry (icon name, barrel export, query key) with zero call sites, or a call site with no entry; an invalidated query key that is not a prefix of any mounted one; a route group missing `loading`/`error`. Then by reading: a fetch owner without all of loading / empty / error, a mutation without failure feedback, a non-native clickable without `role` + `tabIndex` + `onKeyDown`, an overlay without Escape **and** outside-click **and** focus return, a text-input Enter handler without the IME guard | the only defect class where typecheck, lint, the contract tests, `git diff` and grep all pass at once, because the defect is an **absent** declaration and absence has no string to match. It reaches the user as a zero: a gap of 0, a hover that does nothing, a balance that never updates |

Two more, only where the project's own conventions apply:
- **Effect hygiene** — effects that watch state to `set` other state; timers/subscriptions/`AbortController`
  with no cleanup.
- **Inventory drift** — shared components with **one** call site (should they be route-local?) and
  route-local components with **two or more** call sites from different routes (promotion candidates).

> **Skip everything vendored.** If Appendix A names a copy-in UI kit folder (shadcn/ui and friends), those
> components are upstream's, not this codebase's: they live in the shared folder because that is where the
> kit installs, not because they earned a call site. Never propose demoting a single-use kit primitive,
> never propose consolidating two of them, and never "fix" their tokens or a11y — editing one is a
> deliberate fork of upstream that the team decides, not a cleanup this audit proposes. Audit the house
> half only, and say in the report which folder you excluded and why, so a reader does not read the
> silence as a clean bill of health.

## Step 3 — Report

Group findings by **fix**, not by file — the reader wants to act, not to browse:

```
## Consolidate
- `StatusBadge` ({{SHARED_COMPONENT_PATH}}) ⟷ `OrderStatusBadge` ({{ROUTE_LOCAL_PATH}}) — same role, 2 variants
  → merge into one shared component with a `tone` variant; 6 call sites to update

## Promote
- `EmptyState` ({{ROUTE_LOCAL_PATH}}) — used by 3 routes → {{SHARED_COMPONENT_PATH}}

## Split
- `OrderDetailView.tsx` (740 lines) — owns fetch + layout + row rendering
  → OrderDetailView (data owner) / OrderDetailLayout / OrderRow

## Token drift
- `#1f2937` in 4 files → `{{TOKEN_EXAMPLE}}`

## A11y
- `<div onClick>` in `FilterChip.tsx:42` → `<button type="button">`

## Edges & states
- `OrderRow.tsx:18` — `focus:ring-2` on a clickable row → `focus-visible:ring-2`; ring flashes on every click
- `PlanCard.tsx:9` — no `border` while sibling `UsageCard` draws `border border-border` → add the edge, or record the variant

## Partial registration
- `theme.css` — `var(--hover)` used in 3 rules, declared nowhere → the whole declaration is invalid; those controls have no hover state. Use `--surface-soft` (what the siblings use) or declare it
- `#reports-section` — in the shared max-width rule, not in the shared stack-gap rule → every child boundary is 0px. Add it to both, plus the header-margin list
- `useJobStream.ts:68` — invalidates `["billing","credits"]`; the mounted query is `["billing","overview"]` → the balance never refreshes. Invalidate the key that is actually mounted

## Cut
- `SectionCard.tsx:L1-24`: yagni: wrapper that forwards `className` and children to `Card`. Use `Card` at the 3 call sites.
- `useOrders.ts:L6-14`: shrink: `useQuery` wrapped in a hook that adds nothing. Inline the `useQuery` call, 1 line.
- `date.ts:L3-22`: stdlib: hand-rolled `formatDate`. `Intl.DateTimeFormat`, 0 lines.
- `package.json`: native: `react-modal` for one confirm dialog and no house `Dialog`. `<dialog>` + `showModal()`, −1 dep.

## Deferred (ponytail: ledger)
- `OrderTable.tsx:41`, client-side sort. ceiling: ~200 rows. upgrade: server-side sort — **trigger met** (list now pages 1,200)
- `Search.tsx:12`, `includes` match. ceiling: none named. upgrade: none named → `no-trigger`
```

**Cut** rows are one line each — `<file>:L<n>: <tag> <what>. <replacement>.` — with the tag one of
`delete:` (nothing replaces it) / `native:` (the platform does it) / `stdlib:` (the language does it) /
`yagni:` (one implementation, one caller, one consumer) / `shrink:` (same logic, fewer lines). Rank them
biggest cut first. A smoke test or a single self-check is never a `Cut` finding — the ponytail minimum
is not bloat.

Summary line: `scanned: N | duplicate: A | drift: B | oversized: C | props: D | boundary: E | ownership: F | a11y: G | edge/state: H | cut: I (net −J lines, −K deps) | deferred: L (M no-trigger, P trigger-met) | proposed fixes: Q`.

If the whole audit finds nothing, the report is one line — `Lean already. Ship.` — not an empty set of
headings.

**Report before you edit.** These are cross-cutting changes with many call sites; the user decides what
gets applied. Present the findings and wait — then apply only what they pick.

## Step 4 — Apply (only what the user approved)

For each approved fix:

1. Change the component and **every call site in the same edit** — a promotion that leaves the old import
   path behind is worse than no promotion.
2. Keep the public prop shape compiling where you can; when it must change, update all callers rather
   than leaving a compatibility shim.
3. Run {{VERIFY_TYPECHECK}} after each fix, not once at the end — a rename that breaks 20 files is far
   easier to unwind immediately.
4. Then run the full chain: {{VERIFY_SEQUENCE}}.
5. **If the fix came from `{{BACKLOG_PATH}}`, strike the row in the same edit.** That file
   is the tokenization backlog the bootstrap handed over; a row applied but still listed sends the next
   audit to redo work that is already done, and the file stops being trusted the first time that happens.
   Rows the user declined get a one-line note saying so, not deletion — a decision recorded is what stops
   it being re-proposed every pass.

   That path is a **literal in this file**, resolved once at generation time — never composed at read time
   from the design-system path, which may itself be a *file* (a `globals.css` holding the `@theme` block)
   and would not take a filename. One fixed place to look is the whole point; the path is written in above
   so that place is unambiguous even when it is not the default `docs/design-system/migration.md`.
   {{BACKLOG_INDEX_RULE}}

If a component has tests, they must still pass unchanged where behavior is unchanged. A test that needed
editing during a pure consolidation is a signal that behavior moved — stop and check.

## Rules

1. Consolidate on **role**, not on visual similarity. Two things that look alike but mean different things
   should stay apart; merging them creates a component that must satisfy both futures.
2. Never delete a component in the same pass that introduces its replacement — land the migration, verify,
   then remove.
3. Do not "improve" adjacent code that no finding named. Every changed line should trace to an approved
   finding.
4. Preserve this project's existing idioms even where you would write them differently. Consistency with
   the codebase beats consistency with your taste.
5. If a fix would touch more than ~20 files, split it into staged changes and say so — an unreviewable
   diff does not get reviewed.
6. A `Cut` finding is applied as a deletion, not a rewrite — if the replacement is longer than what it
   replaces, it was not a `Cut`. A `Deferred` row whose trigger is met is applied as the upgrade the
   marker named, and the marker is removed in the same edit; a `no-trigger` row gets its trigger written
   in, never silently deleted.

<!-- APPENDIX-A:START — project conventions (source of truth). Rewrite from the confirmed recipe;
     delete subsections that do not apply. -->

## Appendix A: {{PROJECT_NAME}} component conventions

### Where components live

{{COMPONENT_LOCATION_RULES}}

### Promotion threshold

{{PROMOTION_RULES}}

### Design tokens

{{DESIGN_TOKEN_RULES}}

### Test convention

{{TEST_CONVENTION_RULES}}

### Verify commands

{{VERIFY_COMMANDS_BLOCK}}

### Forbidden patterns / house rules

{{FORBIDDEN_PATTERNS}}

<!-- APPENDIX-A:END -->
