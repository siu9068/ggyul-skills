---
name: macos-component-checker
description: >-
  Audit this repository's existing macOS SwiftUI views: duplicated components playing one role across
  features, design-token drift (raw colors, fixed font sizes, off-scale spacing), wrappers that should be
  styles, prop explosion, oversized files, model leakage, keyboard and accessibility gaps, refreshes with
  no Command-R, missing sandbox entitlements, half-registered conventions, then propose and apply
  commonization (reuse, promote, merge, split, cut) after approval. Trigger on
  {{CHECKER_TRIGGER_PHRASES}}, or when "macos-component-checker" is mentioned. Do NOT use to build a new
  screen (the sibling macos-screen-creator), to redesign the visual language or import a design system,
  or for iOS, Android, web or backend work.
---

# macOS Component Checker

Audits views that **already exist** in **{{PROJECT_NAME}}** ({{SWIFT_STACK}}) and consolidates them. It
does not build new screens. Every command here runs from the repo root; one that needs another directory
carries its own `(cd ... && ...)`, so no command depends on where the previous one left the shell.

## Quality rules: one source, shared with macos-screen-creator

The commonization rules (reuse / promote / new, the one promotion rule, prop explosion, styles over
wrappers, the ladder, data ownership, navigation, concurrency, tokens, window chrome, keyboard and
accessibility floors, the sandbox) live in the sibling skill
**`.claude/skills/macos-screen-creator/SKILL.md`, section "5.2 Quality rules"**, and its Appendix A holds
this project's conventions. Follow them; do not restate or fork them here. One authority is what keeps
the two skills from drifting apart.

Also from the sibling: `.claude/skills/macos-screen-creator/assets/visual-defect-checklist.md` (legal
SwiftUI that renders broken; audit against it like any other finding) and
`.claude/skills/macos-screen-creator/assets/ui-defaults.md` (a value that leaves both the project's token
and that file's default with no recorded reason is a finding).

## Step 0: Refresh context

Reuse a current snapshot from this run. Otherwise, from the repo root run
`tmp=$(mktemp) && SNAPSHOT_OUT="$tmp" bash .claude/skills/macos-screen-creator/scripts/update-skill-context.sh`.
Read the temporary output. Keep audits read-only. If the creator is installed only under `.codex/skills/`, use that root for all creator paths.

Two reconciliations before detecting anything:

- **Snapshot vs Appendix A.** Compare the snapshot's section 11 "Scale" rows with the counts the sibling's
  Appendix A recorded at generation time. Where a row differs, every measured verdict quoting it ("no
  repeated role yet", "the largest file is N lines") is void: re-derive from the snapshot. A stale "not
  applicable yet" is never permission to skip a check.
- **Snapshot vs this skill's design backlog** (Appendix A below). A backlog row whose raw value the
  snapshot's section 8 no longer lists is stale: propose `applied` or `won't fix` for it in the report's
  **Backlog** group, applied at Step 4 like any other fix, never silently here. A raw value in two or more
  files that no row names is a new row to propose.
- **Snapshot vs `docs/design-system/mobile/`.** If `components.md` or the macOS column of `inventory.md`
  disagrees with the snapshot's section 4 about what exists, the docs are stale: audit from the snapshot,
  and put the corrections in the report's **Docs** group (a `filled` cell whose location no longer
  resolves is downgraded; an element the snapshot proves exists gets its cell filled). They are applied
  at Step 4 like any other fix, never silently here. Only macOS cells; never the Android or iOS column
  or a shared section.

## Step 1: Scope

If the user names a target, folder or view, audit only that. Otherwise propose one and confirm: the
default is {{DEFAULT_SCOPE}}. A whole-repo audit produces a report nobody reads. **Non-interactive**
(nobody there to answer, not merely no question tool): take the default scope, audit, report. Step 4
stays gated on a human in every mode.

## Step 2: Detect

Run the sibling's drift scan over the scope first; it is the mechanical half of checks 2, 5, 6, 7, 9, 12
and 14:

```bash
bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh <scope paths>
```

Then confirm every hit by reading the file before reporting it. The cheap signal has false positives, and
a wrong finding costs the user more than a missed one.

| # | Check | Signal | Why it matters |
|---|---|---|---|
| 1 | **Duplicate role** | snapshot section 5 "same view name in 2+ targets"; views in different features with the same modifier chain or the same parameter set; a feature view doing what a DesignSystem entry does | the same card exists three times and drifts three ways |
| 2 | **Token drift** | **start at the design backlog in Appendix A below**: it is already counted and named, and records what was deliberately left. Then the scan's `raw-color`, `system-color`, `font-size`, `font-custom`, `raw-spacing`, `corner-radius` rows for what it misses. Exemptions in this project: {{TOKEN_EXEMPTIONS}} | invisible to dark mode and to the next design change |
| 3 | **Oversized file** | a file past about 300 lines, a `body` past about 60, or a view with 3+ responsibilities | split by role (data owner, layout, row), never "part 1/2" |
| 4 | **Prop explosion** | an initializer with more than about 6 parameters or more than 2 `Bool` flags | two components wearing one name |
| 5 | **Wrapper instead of style** | scan `button-wrapper`; any `struct ...: View` whose body is one `Button`, `Label`, `Toggle` or `TextField` plus modifiers | a `ButtonStyle` keeps the role, the pressed and disabled states and the default-action key; a wrapper drops them |
| 6 | **Model leakage** | a child view taking the whole model, or `Optional` data a parent already resolved, or re-switching on loading state; scan `legacy-observable` (`ObservableObject`, `@StateObject`, `@Published`), `onappear-task`; a model built inline in a detail branch | the loading gate above is not doing its job; legacy observation re-renders too much |
| 7 | **Keyboard and accessibility** | scan `icon-button-unlabeled`, `icon-button-no-help`, `refreshable-only`, `tap-gesture`, `secondary-text` (`.secondary` on body text, 3.95:1 on white; a contrast risk to read, not an automatic defect: fine on large text and icons); by reading: a primary action with no shortcut or menu command, a standard shortcut taken over, a sheet with no default or cancel action, a custom clickable element with no hover or focus, a system component's body-size text left in its default gray, rows not combined, headers without `.isHeader`, fixed `frame(height:)` around text | fails keyboard, VoiceOver and pointer users, and nothing else catches it |
| 8 | **Over-engineering** | `anyview`; a protocol with one conformer that is not a test seam; a model for a display-only view; a parameter or variant no call site passes (grep it); a hand-rolled formatter where `FormatStyle` does it; AppKit where SwiftUI does it; a package doing what SwiftUI does (`ContentUnavailableView`, `Table`, `.searchable`) when the house has no component for it | the deletion is the whole fix |
| 9 | **Platform drift** | scan `navigation-view`, `foreground-color`, `bar-background` (custom sidebar, toolbar or window backgrounds fight the system material), `stack-window-root` (a window whose root is a `NavigationStack`), `no-preview`, `text-literal` (a package view whose string never reaches its String Catalog) | deprecated or platform-fighting API, the iPhone shape on a Mac window, and views nobody can see without running the app |
| 10 | **Deferred shortcuts** | `grep -rn 'ponytail:' <scope>`: a marker with no trigger (`no-trigger`), or one whose trigger has been met (the list it capped now has 800 rows: work due now) | the ledger keeps "later" honest |
| 11 | **Edges and states** | a custom control with no pressed or disabled look (a `ButtonStyle` that ignores `isPressed` or `isEnabled`); a card without the border or radius its siblings draw; a list with no empty state; a load with no failed state; a toolbar refresh attached inside one state branch | the small stuff users notice first, never a build failure |
| 12 | **Partial registration** | a convention the sibling's Appendix A "Paired conventions" lists in N places, filled in fewer: a sidebar case with no detail branch (snapshot section 3 prints it), a test target in `Package.swift` and not in the scheme (section 2), an API that needs an entitlement the file lacks (section 10), a string in one locale, a colorset with no dark appearance | the one defect class every check passes, because the defect is an absent declaration |
| 13 | **Inventory drift** | a DesignSystem entry with 0 or 1 users (snapshot section 4 `uses`: should it live in a feature?); a feature view that meets the promotion rule of the sibling's section 5.2 (a promotion candidate); an `inventory.md` macOS cell the snapshot contradicts (a Docs row) | the inventory is the reuse baseline; a wrong one makes the next screen rebuild |
| 14 | **Cross-feature import** | scan `cross-feature-import` | features import each other only through what the sibling's Appendix A allows (the root target that composes the sidebar); anything else is a cycle waiting to happen |

## Step 3: Report

Group by **fix**, not by file. The names below are illustrative and do not refer to files in this repo:

```
## Consolidate
- `PromoTile` (FeatureA) and `OfferTile` (FeatureB): same role, same chain -> one DesignSystem `DSTile` with a slot; 5 call sites

## Promote
- `RatingStars` (FeatureA): needed by FeatureC -> DesignSystem/Components; 2 call sites move in the same change

## Split
- `CheckoutScreen.swift` (410 lines): owns load + layout + rows -> CheckoutScreen / CheckoutSummary / CheckoutRow

## Token drift
- `Color(red: 0.12, green: 0.12, blue: 0.14)` in 3 files -> `{{TOKEN_EXAMPLE}}` (design backlog row)

## Wrappers to styles
- `CTAButton: View` wraps `Button` -> `DSPrimaryButtonStyle` + `.buttonStyle(.dsPrimary)`; 4 call sites

## Keyboard and a11y
- `FilterBar.swift:22`: icon-only button, no label, no tooltip -> `Label("Filter", systemImage: ...).labelStyle(.iconOnly)` + `.help("Filter")`
- `InvoicesView.swift:40`: `.refreshable` only -> toolbar Refresh with `.keyboardShortcut("r")`

## Edges and states
- `PillStyle.swift:9`: ignores `configuration.isPressed` -> add the pressed opacity the siblings use

## Partial registration
- `SidebarItem.reports`: no detail branch, hidden by `default:` -> add the branch, drop the `default:`
- `ExportView.swift:12`: `NSSavePanel` with no `files.user-selected.read-write` entitlement -> add it, check the signature

## Cut
- `AnyCard.swift:L1-18`: yagni: `AnyView` wrapper with one caller. Inline it.
- `Formatting.swift:L3-20`: stdlib: hand-rolled price string. `.formatted(.currency(code:))`, 0 lines.

## Deferred (ponytail: ledger)
- `FeedModel.swift:41`: client-side filter, ceiling ~200 rows, **trigger met** (feed now pages 1,200)

## Backlog
- `#F2F5FA` row: no file uses it any more -> `applied`

## Docs
- `docs/design-system/mobile/inventory.md` Card, macOS: `filled` points at a file that no longer exists -> `partial`
```

**Cut** rows are one line each, `<file>:L<n>: <tag> <what>. <replacement>.`, tag one of `delete:`,
`native:` (SwiftUI does it), `stdlib:`, `yagni:` (one implementation, one caller), `shrink:`. Biggest cut
first. A smoke test or a single self-check is never a Cut finding.

Summary line: `scanned: N files | duplicate: A | drift: B | oversized: C | props: D | wrappers: E | leakage: F | keyboard/a11y: G | edge/state: H | partial: I | cut: J | deferred: K (L no-trigger, M trigger-met) | proposed fixes: P`.

If the audit finds nothing, the report is one line: `Lean already. Ship.`

**Report before you edit.** These are cross-cutting changes; the user picks what gets applied.

## Step 4: Apply (only what the user approved)

For each approved fix:

1. **In order, all inside the one approved fix:** change or create the component, migrate every call
   site, then delete the old one before final verification. A promotion that leaves a copy behind is
   worse than none.
2. A promotion into DesignSystem may need the feature target to depend on it (`Package.swift`) and a new
   preview with disabled and dark variants (the sibling's quality rules). An entitlement fix edits the
   entitlements file and is checked in the signature, not in the file.
3. Run `{{VERIFY_TYPECHECK}}` after each fix, not once at the end; a rename that breaks 20 files is easier
   to unwind immediately.
4. After all approved edits and deletions run the full chain once, from the sibling creator's Gate 2 item 7.
5. Re-run the drift scan over the touched files.
6. **A fix that came from the design backlog sets its row's Status in Appendix A below to `applied`
   (with the change) in the same edit.** A row the user declined becomes `won't fix` with the reason,
   never deleted, so the next audit does not re-propose it. The backlog stays in Appendix A; in
   `docs/design-system/mobile/` only the macOS cells of item 7 are written.
7. A fix that creates, promotes or removes a shared component, or adds a token, updates the sibling's
   Appendix A "Design system and tokens" line it changes, in place. A shared-component fix also updates
   its `docs/design-system/mobile/components.md` row (Role, Variants and macOS cells only, the macOS path
   in the macOS column) and the status in the macOS cell of `inventory.md` (status only; the location
   lives in `components.md`; an element with no inventory row gets none), then applies the approved rows of the report's Docs group.

Tests that cover a component must still pass unchanged where behaviour is unchanged. A test that needed
editing during a pure consolidation means behaviour moved: stop and check.

## Rules

1. Consolidate on **role**, not looks. Two things that look alike but mean different things stay apart.
2. Step 4's order is the rule. "Never delete in the pass that introduces the replacement" applies only
   when a different implementation replaces it and its call sites are not all migrated in this fix (a
   staged change past about 20 files): the old one stays until the last call site moves.
3. Do not improve code no finding named. Every changed line traces to an approved finding.
4. Keep this project's idioms even where you would write them differently.
5. A fix touching more than about 20 files is staged, and you say so.
6. A Cut is applied as a deletion; if the replacement is longer, it was not a Cut. A Deferred row whose
   trigger is met is applied as the upgrade its marker named, and the marker goes in the same edit.

<!-- APPENDIX-A:START: project conventions, the same as macos-screen-creator's. -->

## Appendix A: {{PROJECT_NAME}} component conventions

### Where components live

{{COMPONENT_LOCATION_RULES}}

### Promotion threshold

{{PROMOTION_RULES}}

### Design tokens

{{DESIGN_TOKEN_RULES}}

### Design backlog

Who applies it: this skill, at Step 4, under user approval. Status is one of `open`, `one-off`,
`applied`, `won't fix`.

{{DESIGN_BACKLOG}}

### Forbidden patterns / house rules

{{FORBIDDEN_PATTERNS}}

<!-- APPENDIX-A:END -->
