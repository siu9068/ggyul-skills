---
name: android-component-checker
description: >-
  Audit this Android project's existing Jetpack Compose composables: duplicated roles, design-token
  drift (Color(0x..), raw dp and sp, hardcoded shapes), oversized files, parameter explosion, stateful
  and stateless boundary misuse, ViewModel leakage into composables, accessibility gaps,
  half-registered conventions and design-system bypass, then propose and apply commonization (reuse,
  promote, merge, split, cut). Trigger on {{CHECKER_TRIGGER_PHRASES}}, or when
  "android-component-checker" is mentioned. Do NOT use to build a new screen (that is the sibling
  android-screen-creator), to redesign the visual language, for iOS or web code, or for backend work.
---

# Android Component Checker

Audits composables that **already exist** in **{{PROJECT_NAME}}** (Kotlin, Jetpack Compose, Gradle root
`{{ANDROID_ROOT}}`) and consolidates them. It does not build screens.

## Quality rules: one source of truth, shared with android-screen-creator

The rules this audit enforces (screen anatomy, ViewModel and state, commonization and promotion, the
composable API, the lazy ladder, tokens, insets, accessibility, interaction states, paired conventions)
live in the sibling **android-screen-creator skill: `.claude/skills/android-screen-creator/SKILL.md`, its
"Quality rules" section (§5.4)**, with the Compose craft rules it points at in
`.claude/skills/android-screen-creator/assets/compose-rules.md`. The project facts (where composables live,
tokens, tests and verify status, house rules) live in that skill's Appendix A. Follow them; do not restate
or fork them here: keeping each rule and each measurement in one place is what stops the two skills
drifting.

Also from the sibling: `.claude/skills/android-screen-creator/assets/visual-defect-checklist.md` (defects
that compile clean and render broken) and `.claude/skills/android-screen-creator/assets/ui-defaults.md`
(the fallback for values the project never chose; a value that leaves both the project and that file
with no recorded reason is a finding). This skill ships no script of its own: it runs the sibling's.

## Step 0: refresh context

Reuse a current snapshot from this run. Otherwise, from the repo root run
`tmp=$(mktemp) && SNAPSHOT_ROOT="$PWD" SNAPSHOT_OUT="$tmp" bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh`.
Read the temporary output. Keep audits read-only. If the creator is installed only under `.codex/skills/`, use that root for all creator paths.

Two reconciliations before detecting anything:

- **Snapshot vs Appendix A.** Compare the snapshot's §10 (Scale) with the counts the creator's Appendix A
  and this skill's promotion line recorded at generation time. If they differ, every measured verdict in the appendix ("nothing clears the promotion
  bar yet", "the largest file is N lines") is void: re-derive it from the snapshot. A stale "not
  applicable yet" is not permission to skip a check.
- **Snapshot vs `docs/design-system/mobile/`** (when the folder exists). If `components.md`'s Android
  column names composables the snapshot does not list, or the reverse, the doc is stale: audit from the
  snapshot, and report each stale Android cell as a finding (in `components.md` or `inventory.md`: a
  `filled` cell whose element no longer resolves, an element the snapshot proves exists). Edit nothing here:
  the cells are fixed at Step 4, like every other finding. Never propose a flip from the map's own optimism,
  and never touch the iOS column or a shared row.

## Step 1: scope

If the user names a folder, feature or composable, audit only that. Otherwise the default scope is the
shared composable folder, or every feature folder while the snapshot's §4 is empty: propose it, one feature,
or what a recent branch touched, and confirm. **Non-interactive run** (nobody can answer): take the default
scope, run the audit and report. Step 4 stays gated on a human either way.

## Step 2: detect

Run `bash .claude/skills/android-screen-creator/scripts/scan-drift.sh <scope>` once; its rule names are
quoted below. Every hit, mechanical or not, is confirmed by reading the file before it is reported: a
wrong finding costs the user more than a missed one.

| # | Check | Signal | Why it matters |
|---|---|---|---|
| 1 | **Duplicate role** | context §5's "same name defined in more than one file" line; two composables with the same parameter shape and layout under different names | the reason the same card exists in three features |
| 2 | **Token drift** | **start at the `## Android` section of `docs/design-system/mobile/migration.md` if that file exists**: it is already counted and named, and it records what is deliberately not drift. Then the scan's `color-literal`, `color-named`, `raw-dp`, `raw-sp`, `raw-shape`, `icons-artifact`, `m2-import` over the scope for what the backlog misses. Scan exemptions: {{TOKEN_EXEMPTIONS}}. | invisible to theming, dark mode and the next rebrand |
| 3 | **Oversized file** | over about 500 lines, or one file owning state collection, layout and item rendering | split by responsibility, never "part 1 / part 2" |
| 4 | **Parameter explosion** | more than about 8 parameters or more than about 3 Boolean ones | usually two composables under one name |
| 5 | **Entry / body boundary** | `vm-outside-entry`; a body (`<Feature>{{BODY_SUFFIX}}`) that takes a ViewModel, a back stack or a NavController; navigation performed inside the body; `collect-no-lifecycle` | the body stops being previewable and testable, and state collection keeps running in the background |
| 6 | **ViewModel leakage** | `ui-event-stream` (one-off UI events as `Channel` / `SharedFlow`); a ViewModel passed below the entry; network or disk work started from a composable; nullable loaded data re-checked in leaves | state that cannot be previewed, events lost on rotation, loading logic duplicated per leaf |
| 7 | **Accessibility** | `empty-content-description`, `text-literal`; a custom `clickable` under 48dp or with no `role`; a fixed `height` around text; a section title with no `heading()`; a row whose children are read one by one | fails TalkBack users and 200% font scale |
| 8 | **Over-engineering** | a composable that only forwards its parameters to another; a use-case class around one repository call; an interface with one implementation and no fake; a mapper for one field; a parameter or variant **no call site passes** (grep it; `modifier` and an entry's `hiltViewModel()` default are exempt); a library doing what Compose or the platform already does | every line here is one the next reader decodes; the deletion is the fix |
| 9 | **Deferred shortcuts** | `grep -rn 'ponytail:' {{ANDROID_ROOT}} --include='*.kt'`: each marker is a ledger row. Findings: a marker with **no trigger**, and a marker whose trigger **has been met** | a deferral nobody tracks becomes permanent by accident |
| 10 | **Edges & states** | a custom clickable with no indication, `clip` applied after `clickable`, a state that changes size or position, a card with no border or elevation while its siblings have one, insets consumed twice or not at all, an input screen with no IME handling | the small stuff users report as "unfinished"; it never fails a build |
| 11 | **Partial registration** | context §3 "keys with no registration"; context §9 "missing in values-xx"; a repository interface in context §7 with no binding in any DI module; `ds-no-preview`; a shared composable with no `inventory.md` Android cell | compiles, passes lint, and shows up as an unreachable screen, an English string in a Korean UI, or a crash at injection time |
| 12 | **Inventory drift** | context §4 rows with `uses` 1 (should it be feature-local?); context §5 rows with `elsewhere` 1 or more (a second feature already depends on it: promote) | the shared folder fills with single-use code while real duplicates hide in features |
| 13 | **Design-system bypass** | `m3-bypass`: a feature importing a material3 function a shared wrapper already wraps | two looks for one role, and brand values carried only by the wrapper are lost (a raw material3 `Button` is always a full pill, whatever `MaterialTheme.shapes` says; the brand radius is the wrapper's `shape =`) |

Never audit library code (material3, accompanist, generated sources); only this repo's composables.

## Step 3: report

Group findings by **fix**, not by file. The example below is illustrative: its names do not exist here.

```
## Consolidate
- `PromoBadge` ({{SHARED_COMPONENT_PATH}}) and `CatalogTagChip` ({{FEATURE_LOCAL_PATH}}): same role, 2 tones
  : one shared composable with two variant functions; 5 call sites to update

## Promote
- `RatingRow` ({{FEATURE_LOCAL_PATH}}): called from 2 features : move to {{SHARED_COMPONENT_PATH}}, add previews

## Split
- `CheckoutContent.kt` (640 lines): collects state, lays out, renders line items
  : CheckoutContent (body) / CheckoutLineItem / CheckoutSummary

## Token drift
- `#1F2937` in 4 files : `{{TOKEN_EXAMPLE}}`

## A11y
- `WishlistToggle.kt:31`: icon button 32dp, contentDescription "" : 48dp target, a real description

## Edges & states
- `CouponTile.kt:18`: clip after clickable, ripple ignores the rounded corner : clip first

## Partial registration
- `GiftCards` key declared, no entry registered : the screen is unreachable

## Stale docs
- `components.md` Android cell names `LegacyChip`, which no longer exists : clear the cell

## Cut
- `CouponLabel.kt:L1-14`: yagni: forwards text and modifier to Text. Call Text at the 2 call sites.

## Deferred (ponytail: ledger)
- `HistoryList.kt:40`, client-side sort. ceiling ~200 rows. **trigger met** (the API now returns 900)
```

**Cut** rows are one line each: `<file>:L<n>: <tag> <what>. <replacement>.`, tag one of `delete:` /
`native:` / `stdlib:` / `yagni:` / `shrink:`, biggest cut first. A test or a preview is never a Cut.

Summary line: `scanned: N | duplicate: A | drift: B | oversized: C | params: D | boundary: E | leakage: F |
a11y: G | edge/state: H | registration: I | bypass: J | stale docs: S | cut: K (net -L lines) | deferred: M |
proposed fixes: P`.

If nothing is found, the whole report is one line: `Lean already. Ship.`

**Report before you edit.** Present the findings and wait; apply only what the user picks.

## Step 4: apply (only what the user approved)

For each approved fix:

1. Change the composable and **every call site in the same edit**; a promotion that leaves the old import
   behind is worse than none.
2. Keep the public signature compiling where you can; when it must change, update every caller instead of
   leaving a shim.
3. Run `{{VERIFY_FAST}}` from `{{ANDROID_ROOT}}` after each fix, not once at the end.
4. After all approved edits and deletions run the full chain once, from the sibling creator's Gate 2 item 7.
   Run the drift scan on the files you touched.
5. If the fix came from `docs/design-system/mobile/migration.md`, set its row's Status in the `## Android`
   section to `applied` with the change that applied it, in the same edit (the words are the file's own
   "Status vocabulary"). A row the user declined becomes
   `won't fix` with the reason, never deleted, so the next audit does not propose it again.
   Never edit the iOS section.
6. A promotion or a new shared composable also adds or updates its `components.md` row (the new path in the
   Android column) and sets its `inventory.md` Android cell's status; the cell carries the status only, the
   location lives in `components.md` and Notes. An approved stale-docs finding is fixed the same way.

Tests that cover a composable must pass unchanged when behaviour is unchanged; a test that needed editing
during a pure consolidation means behaviour moved: stop and check.

## Rules

1. Consolidate on **role**, not on looks. Two things that look alike but mean different things stay apart.
2. A promotion is a move: the composable changes folder and every call site follows in one change (Step 4).
3. Do not improve code no finding named. Every changed line traces to an approved finding.
4. Keep this project's idioms even where you would write them differently.
5. A Cut is applied as a deletion; if the replacement is longer, it was not a Cut. A Deferred row whose
   trigger is met is applied as the upgrade its marker named, and the marker goes in the same edit.

<!-- APPENDIX-A:START: project conventions. The facts live in the sibling's Appendix A; this one holds only
     what the audit adds. -->

## Appendix A: {{PROJECT_NAME}} composable conventions

The project facts this audit uses are the sibling's, read from
`.claude/skills/android-screen-creator/SKILL.md`, Appendix A: "Component structure & commonization" (where
composables live, the shared inventory), "Design system & tokens", "Test convention" (with its dated verify
status), and "Forbidden patterns / house rules". They are not copied here, so a refresh updates one place.

### Promotion threshold

{{PROMOTION_RULES}}

### Verify commands

Run both the fast check and the full chain from
`{{ANDROID_ROOT}}`, as `mkdir -p build && <command> > build/check.log 2>&1; echo "rc=$?"` so the exit code
survives. Never `./gradlew --stop`: it stops every daemon sharing this `GRADLE_USER_HOME`.

<!-- APPENDIX-A:END -->
