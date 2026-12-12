# Generation guide: welding the recipe into the machine

Run after B2 approval, on a first run and on a Refresh alike. It turns the confirmed profile into
`macos-screen-creator` + `macos-component-checker` at `<repo root>/.claude/skills/`, with the design
harvest recorded in their own Appendix A, and fills the macOS coverage parts of `docs/design-system/mobile/`.

Use the B1.0 paths in all commands. On partial installs, skip every write to healthy members.
If only the checker needs repair, reuse the creator's snapshot or set `SNAPSHOT_OUT` to a temporary
file. Report drift on the retained member without refreshing it. Copy whole directories only on a
fresh install or an approved regeneration. Repair unfinished files in place.

Order of work: copy, keeping the `.tpl` names (section 1); tailor the scripts and run the installed
snapshot (section 3); fill the slots from it (section 2), the harvest included (section 4); rename each
`SKILL.md.tpl` to `SKILL.md` (section 1); write the docs' macOS parts (section 4); Codex (section 5);
re-run the snapshot and self-verify (section 6).

> **Re-run first: the Refresh only recipe.** If B1.0 found an existing pair and Refresh only was chosen
> (by the user, or as the non-interactive default), skip section 1's copy: `cp -R` over a directory the team
> edited is the one irreversible thing this skill can do. A refresh goes through B2 like a first run and
> runs in **two directions, both required**:
>
> - **Repo to skill (re-measure).** B1 re-runs what these regions are measured from: the snapshot into a
>   temp file, each verify command, the render check, and the harvest scans. After approval, run the
>   installed snapshot (it rewrites the pair's own `assets/codebase-context.md`), then edit **in place**:
>   Appendix A's inventory region, the render line (take it first: its condition, an installed Xcode,
>   changes without a commit announcing it), a verify row only when its command, result or test counts
>   differ (then the table's header date becomes today's, and a changed command is rewritten in Gate 2 item 7; with no row changed the table stays byte for byte), the sandbox line when
>   snapshot section 10 changed, any measured line whose expiry condition no longer holds, and new rows in
>   the checker's design backlog (an existing row's Status is the checker's, never rewritten here), and the
  docs' macOS parts that still hold `TODO(macos)` or lack the macOS column (section 4). Leave
>   every other line, hand edits included, untouched; list the regions you rewrote in the Brief.
> - **Template to skill (port machine deltas).** Run `bash <this skill>/evals/check.sh <target>` in B1
>   (with a member missing it stops early: run it again once that member is filled, and port from that
>   run): its "machine body matches the template" item compares each generated `SKILL.md` outside
>   Appendix A and the filled slots with the current template, and its FAIL lines name the template lines
>   to port (and the generated lines the template no longer has: one the file's first commit already
>   holds, `git log --diff-filter=A -- <file>`, is a dropped rule to delete; any other, or any with no
>   history to ask, is a hand edit to keep and name; an "edited next to a slot" line is template text a
>   fill rewrote: restore it). Every other FAIL is a delta too. Port with targeted in-place edits, never a
>   wholesale re-copy of `SKILL.md`; copy a new or changed file under `assets/` from the template (they
>   are copied verbatim). A script may be replaced wholesale when its diff against the template touches
>   only the tailoring block between `tailored at generation` and `end of tailoring`; carry that block
>   over. List every ported delta in the Brief.
>
> If you edited the template in this session, run `bash <this skill>/evals/check-template.sh` before
> any of this.

## 1. File manifest

Copy with the shell, never Read-then-Write (a lossy read silently corrupts the machine text):

```bash
SK=<this skill's dir>; T=<repo root>/.claude/skills
mkdir -p "$T/macos-screen-creator" "$T/macos-component-checker"
cp -R "$SK/assets/template/." "$T/macos-screen-creator/"
cp "$SK/assets/template-component-checker/SKILL.md.tpl" "$T/macos-component-checker/"
chmod +x "$T/macos-screen-creator/scripts/"*.sh
```

The templates ship as `.tpl` and stay `.tpl` while you fill them, so a half-filled machine is never
discovered as a live skill. Rename only after every slot of that file is filled
(`grep -Ec '\{\{[A-Z][A-Z0-9_]*\}\}' <file>` prints 0):

```bash
mv "$T/macos-screen-creator/SKILL.md.tpl" "$T/macos-screen-creator/SKILL.md"
mv "$T/macos-component-checker/SKILL.md.tpl" "$T/macos-component-checker/SKILL.md"
```

| File | Portable? | What to change |
|---|---|---|
| `macos-screen-creator/SKILL.md` | machine verbatim, slots filled | the `{{...}}` slots, Appendix A body |
| `scripts/update-skill-context.sh` | portable | only the tailoring block: `MACOS_ROOT_FIXED`, `DS_DIRS`, `FOUNDATION_TARGETS` |
| `scripts/scan-drift.sh` | portable | only the tailoring block: `MACOS_ROOT_FIXED`, `DS_DIRS`, `FOUNDATION_TARGETS`, `ROOT_TARGETS`, `EXEMPT` |
| `assets/plan-format.md` | copy verbatim | nothing: the detailed Gate 2 a plan round writes |
| `assets/gate4-recipes.md` | copy verbatim | nothing: values come from Appendix A "Test convention" at the point of use |
| `assets/ui-defaults.md` | copy verbatim | nothing; project values live in DesignSystem and Appendix A, and a second copy would drift |
| `assets/visual-defect-checklist.md` | copy verbatim | optional: a house defect appended under the marked comment at the bottom |
| `assets/codebase-context.md` | not copied | produced by the first snapshot run (section 3) |
| `macos-component-checker/SKILL.md` | machine verbatim, slots filled | the `{{...}}` slots, Appendix A body (the design backlog included); it ships no script |

Not ported from the web skill, on purpose: the wireframe editor, the browser render harness, the
alignment probe and the gate report templates. Their jobs on a Mac are done by previews, the built app and
`ImageRenderer` recipes in `assets/gate4-recipes.md`, and the Brief fields each gate lists inline.

## 2. Slot rules

**Copy, then fill in place.** Edit only `{{...}}` slots and the Appendix A region. Paraphrasing machine
text from memory silently drops words and weakens the gates.

**Nothing from this bootstrap's vocabulary enters a generated file.** The developer who opens the pair has
never seen this skill: `B1`, `B2`, `B3`, "Discovery Profile", "the recipe", "discovery section N",
`macos-baseline`, "house baseline", "house-verified", "best-practice fill", "measured here", "contract
section" resolve to nothing there. Write what the pointer meant: an assumed field is tagged `assumed` with
its one-line reason inline; a failing command is "pre-existing blocker: `<cmd>` fails (<reason>); Gate 3's
verify sequence cannot close until it is fixed". `check.sh` greps for these.

**Budget: about 144 lines of Appendix A**, marker to marker: the template's 45 lines around the slots
plus the Lines column of the Appendix A slot table below, each cap counting every line its fill adds
(blank lines and table rows included). The caps follow the iOS twin's measured fill of a seed-screen
project, with room for the sandbox and keyboard sections; a section runs over its cap only by lines
another section leaves unused. Over budget, cut a restated machine rule, then a repeat, then wording;
never a decision. Measure the filled file.
`check.sh` warns past 600 lines and fails past 700, and warns when Appendix A passes 150.
One bullet per fact, cited; never restate a machine
rule (the cancellation rule, the Command-R refresh, the destination owning its model are already in
sections 1 to 6); a path or rule that holds for several sections is written once, where it belongs, and
the others say nothing.

**Every sentence in Appendix A is cited (`file:line`) or tagged `assumed`.** The provenance line does not
cover a fill slipped into an otherwise detected section. Open the file at the line **after** writing the
sentence; a line number from memory is a guess with a colon in it. `grep -rF` every backticked literal
you present as repo content; zero hits means delete it or reword it as the generalisation it was.

**Measurements expire, so write them as conditions.** The inventory, the verify table, the render rung,
"the largest file is N lines", "no repeated role yet": each is true when written and wrong later. Write
it against the snapshot's section 11 row, quoting its label and value verbatim:

> Duplicate-role check: measured 2026-10-19, snapshot section 11 `views (struct ...: View outside
> DesignSystem and tests) | 6` and `shared UI entries (section 4 rows) | 0`. If either row now reads
> differently, this line is void: re-derive it.

Every count names what it counted (quote the row, or put the command in the sentence), and every
superlative names its ties (the snapshot's "largest Swift source file" row lists them).

### macos-screen-creator slots

| Slot | Fill with |
|---|---|
| `{{TRIGGER_PHRASES}}` | phrases a developer of this repo says: "맥 앱에 주문 화면 만들어줘", "macOS 앱 사이드바에 설정 화면 추가", "add a reports screen to the Mac app", "SwiftUI 맥 화면 하나 붙여줘". It renders inside a `>-` block scalar, where quotes and colons are safe; angle brackets are not (the frontmatter validator rejects them) |
| `{{PROJECT_NAME}}` | the app's name (`project.yml` `name:` or the scheme) |
| `{{SWIFT_STACK}}` | one line, no parentheses of its own (it renders inside some): `Swift 6.2 tools, Swift 6 mode, macOS 15.0+, SwiftUI, XcodeGen, App Sandbox` |
| `{{MACOS_ROOT}}` | `apps/desktop/macos` or `.`, bare path at every site (each is already in backticks or a command: the intro and the scope-ledger grep) |
| `{{TREE_EXAMPLE}}` | a view tree in this project's vocabulary, first line `(example shape: Invoices is illustrative and does not exist)`, from the sidebar case and detail branch down, using real DesignSystem names where they exist and an obviously fictional screen. It sits inside an existing fence: no fence of its own |
| `{{BUILD_ORDER}}` | a numbered list indented three spaces (it nests under Gate 2 item 5). Default for the house layout in [macos-baseline.md](macos-baseline.md) "Default build order"; rename levels to this project's targets, drop levels it does not have. A level that names a package the project does not declare is a silent install |
| `{{VERIFY_SEQUENCE}}` | the real chain in order, each command a code span runnable from the repo root (a directory change is its own subshell), e.g. `` `(cd apps/desktop/macos && xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests)` then `(cd apps/desktop/macos/Packages && swift test)` then `(cd apps/desktop/macos && xcodegen generate)` then `(cd apps/desktop/macos && xcodebuild -project AcmeDesk.xcodeproj -scheme AcmeDesk -configuration Debug -destination "platform=macOS,arch=$(uname -m)" -derivedDataPath .build/DerivedData build)` then `codesign -d --entitlements - apps/desktop/macos/.build/DerivedData/Build/Products/Debug/AcmeDesk.app` then `(cd apps/desktop/macos && rm -rf .build/test.xcresult && xcodebuild ... -resultBundlePath .build/test.xcresult test)` ``: never `CODE_SIGNING_ALLOWED=NO`; the test command removes its result bundle first. Without Xcode the chain is the reduced ladder (`.claude/skills/macos-screen-creator/assets/gate4-recipes.md` "Without Xcode"), and the Xcode commands stay in it named as not runnable here. It may wrap over several lines; keep each code span on one line. Fill only Gate 2 item 7. Gate 4 and the checker read that list. |
| `{{RECIPE_PROVENANCE}}` | one true sentence, one of three (discovery checklist "Seed only, or no screen at all"). Read from real screens: "It was generated from the project's actual code and convention docs." Seed only: "It was generated from the project's config and its one seed screen (`<SeedView>`); everything that screen does not demonstrate (drill-down, failed and empty states, DTO decoding, design tokens, localization, previews) is **assumed** and provisional until the first real screen lands." A part other code shows, such as the `DesignSystem` target a design-system import wrote, is named beside `<SeedView>` as a source. No screen at all: "Most of it was **assumed** at generation rather than read from existing screens; treat it as provisional and revisit it once the first real screen lands." |

Appendix A sections, one per slot. Walk the headings in the file rather than this list; the file wins.
Every subsection stays (`check.sh` requires each one filled): an absent field says so in one sentence.

| Slot | Lines | What it says |
|---|---|---|
| `{{MODULE_RULES}}` | 7 | generator and whether the project file is generated; each target's role; who may import whom (the root target that composes the sidebar named); the exact places a new feature target registers (also a Paired conventions row) and the regenerate command |
| `{{FOLDER_LAYOUT}}` | 7 | the tree for a new screen's files with real paths (inside an existing fence). Every path in it exists, or is marked `(created by the first screen that needs it)` |
| `{{CONCURRENCY_RULES}}` | 4 | language mode; default isolation **per target**; approachable concurrency; Sendable conventions; how async work starts and is cancelled here |
| `{{ARCHITECTURE_RULES}}` | 5 | the model shape with the real naming (`State` cases, `refresh` vs `load`), DI style, when a plain view is enough. Cite the representative screen. Ownership: name the screen the App holds (the seed, if any) as that one screen's arrangement; new screens own their model (5.2 "Navigation"), so never write the root's `@State` plus `let model` as the rule |
| `{{NAVIGATION_RULES}}` | 6 | the sidebar enum's file, the detail switch's file and line, whether it ends in `default:` (if so, a Finding too), where `Live*` clients are built and how the root view receives them; the scenes and command blocks present; the drill-down convention (an existing `Route` enum cited, or the direction tagged `assumed`, never in `App/`, which package code cannot import) |
| `{{API_RULES}}` | 7 | client protocol location, `Live*` naming, base URL source, Codable strategy, error mapping, auth, **where the backend code lives** (the generated skill reads it when no API contract is passed) |
| `{{COMPONENT_LOCATION_RULES}}` | 6 | where shared UI lives (DesignSystem path, `Components/`, `Styles/`), naming prefixes, where domain-aware shared UI goes, where feature-local views go. Same text in both skills |
| `{{SHARED_COMPONENT_INVENTORY}}` | 3 | never the table: the screen creator reads section 4 itself before every Gate 1, and a pasted copy is stale on the next commit. One measured line, dated: the section 11 row `shared UI entries (section 4 rows)` with its value, quoted verbatim, how many of the N have 2+ uses, and the expiry clause. Empty inventory (`<!-- inventory: empty -->`): say whether the scan looked in the wrong folder (fix `DS_DIRS` and re-run) or the project has no shared UI yet |
| `{{DESIGN_TOKEN_RULES}}` | 9 | where tokens are defined in Swift (file paths), their naming, which value families are tokenized, the system semantic colors used as tokens, the icon rule ("SF Symbols only; a second icon source is a defect"), and the harvest's observed values that cleared the bar (section 4), dated against snapshot section 8. No DesignSystem yet: say so, name `ui-defaults.md` as the fallback, tag `assumed`. Never points at `docs/design-system/mobile/` as a place to write |
| `{{SANDBOX_RULES}}` | 3 | the entitlements file and `CODE_SIGN_ENTITLEMENTS` line, the keys granted (snapshot section 10), the local signing setting; the rule that a feature adds its entitlement in the same change lives in the machine, so not here |
| `{{PAIRED_CONVENTIONS}}` | 7 | the registration rows (checklist section 17): convention, every place by `file:line`, enforcement (`none` where nothing pins it); the sidebar row's places are the enum's file and the detail switch's file; an entitlement row names the file and the signature check. Half-filled instances go to Findings, never here |
| `{{SCREEN_STATE_RULES}}` | 3 | the loading / empty / failed / refresh idioms, cited (the toolbar refresh and its shortcut) |
| `{{A11Y_L10N_RULES}}` | 4 | string location and the `bundle:` rule, locales that move together, the shortcuts and menu commands in use, a11y conventions in evidence; `N/A` single-locale lines stated, not dropped |
| `{{TEST_CONVENTION_RULES}}` | 20 | framework, fakes, each test target's default isolation and the `@MainActor` rule it implies (discovery checklist section 13, one line), the preview form (`#Preview` or `PreviewProvider`, and why), the bar, where client and DTO tests go when the client's module has no test target, the **observed verify table** (`command / declared / observed`, dated, "re-run rather than trust"; no Mac model, macOS or Xcode version, cache or timing in it), and the **render line**: rung today, the condition, the read-only check that voids it, the rung once cleared, plus the project, scheme, app product, bundle id and how to reach a screen (the sidebar item, a temporary initial selection) |
| `{{FORBIDDEN_PATTERNS}}` | 2 | rules the project's own docs state. None: "this project documents no conventions of its own; the rules above are what the code shows." Findings never go here |
| `{{FINDINGS}}` | 6 | the defect list from discovery, each with `file:line` and its one-line fix, introduced as observations (a hidden sidebar case, a missing entitlement, a refresh with no Command-R, a stack-rooted window, a failed contrast ratio). "None found." if none |

### macos-component-checker slots

| Slot | Fill with |
|---|---|
| `{{CHECKER_TRIGGER_PHRASES}}` | audit phrases: "맥 앱 SwiftUI 컴포넌트 정리해줘", "macOS 중복 뷰 찾아줘", "맥 앱 디자인 드리프트 점검", "consolidate duplicated macOS SwiftUI views" |
| `{{DEFAULT_SCOPE}}` | the folder or targets audited when the user names none (feature targets, then DesignSystem) |
| `{{TOKEN_EXEMPTIONS}}` | places a raw literal is correct (a generated file, a third-party brand color). Mirror them as `EXEMPT` lines in `scan-drift.sh`. "None found." if none |
| `{{TOKEN_EXAMPLE}}` | bare (the slot is already in backticks), first that applies: the text token this project defines for that dark text color (never a brand one); else the text-color name approved at B2 (a backlog row names it); else the fixed example name `Color.dsOnSurface`, which the block's "illustrative" line already covers. Never invent a name, and never edit the text around the slot: `check.sh` flags it |
| `{{VERIFY_TYPECHECK}}` | the fastest compile check after each fix, bare, runnable from the repo root: `(cd apps/desktop/macos/Packages && swift build)` with Xcode, or the reduced ladder's `swift build` with the Command Line Tools' flags |
| `{{COMPONENT_LOCATION_RULES}}`, `{{DESIGN_TOKEN_RULES}}`, `{{FORBIDDEN_PATTERNS}}` | the same text as in `macos-screen-creator`, so write any path in them from the repo root (`.claude/skills/macos-screen-creator/assets/ui-defaults.md`), never `./assets/...`: the checker ships no assets and a relative path there resolves to nothing |
| `{{PROMOTION_RULES}}` | **never the rule sentence itself**: a pointer ("the one promotion rule in macos-screen-creator section 5.2; this project follows it unchanged") plus the measurement with its expiry, or a recorded override when the codebase demonstrably keeps a different rule |
| `{{DESIGN_BACKLOG}}` | the harvest's backlog table (section 4 and [design-harvest.md](design-harvest.md) "The backlog"), dated with the command that re-derives it; or "No raw values found (date, command)." |

## 3. Tailoring and first run of the scripts

Edit only the tailoring block of each script, the same values in both:

- `MACOS_ROOT_FIXED`: the confirmed macOS root (always set it; detection is the fallback).
- `DS_DIRS`: the shared UI folders as `find -path` globs, no trailing slash, space-separated
  (`*/Sources/DesignSystem`, or `*/Sources/DesignSystem */Sources/SharedUI`).
- `FOUNDATION_TARGETS`: targets any feature may import.
- `ROOT_TARGETS` (scan only): the target allowed to import features because it composes them (the one
  whose `RootView` holds the sidebar; `AppFeature` in the house shape); empty when only the app target
  does that.
- `EXEMPT` (scan only): `<rule or *><TAB><path glob>` per line, one per `{{TOKEN_EXEMPTIONS}}` entry.

Then run the installed snapshot from the repo root **before filling the slots** (they quote its
sections 3, 4, 5, 8, 10 and 11), and once more at the end of B3:

```bash
bash .claude/skills/macos-screen-creator/scripts/update-skill-context.sh
bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh | tail -1
```

Sanity checks: section 3 lists the sidebar enum and the detail switch you read, section 4 has rows (or
the empty marker for an honest reason), section 5 lists the views you read, section 10 names the
entitlements file, section 11 has non-zero counts, and section 4's `uses` column is not all zero once a
file outside DesignSystem names one of its entries. A zero where you read code means the script is
pointed at the wrong folder: fix the tailoring, re-run. A `cross-feature-import` on the root target means
`ROOT_TARGETS` is not set.

There is no package manifest to wire in a native app: the snapshot command in the generated skill is the
`bash` line itself.

## 4. Recording the harvest, and the docs' macOS parts

The rules are in [design-harvest.md](design-harvest.md). In short, the raw values stay in the pair:

| what | where | filled from |
|---|---|---|
| token source, observed values | `macos-screen-creator` `{{DESIGN_TOKEN_RULES}}` (and the same text in the checker) | the snapshot's section 8 and the harvest scans, dated with the command; or "none observed (date, command)" |
| backlog | `macos-component-checker` `{{DESIGN_BACKLOG}}` | the harvest, in the Status vocabulary the checker template names |
| defects | `macos-screen-creator` `{{FINDINGS}}` | a failed ratio, a colorset with no dark appearance |

Every ratio written anywhere names both colors on its line (`#9CA3AF` on `#FFFFFF` = 2.54:1) and was
computed with `contrast.js`, never estimated.

### Writing `docs/design-system/mobile/` (macOS parts only)

The rules are in [design-harvest.md](design-harvest.md) "The shared folder: macOS coverage parts".

| folder state | do |
|---|---|
| absent | copy `../native-design-system-import/assets/template-design-system/` (relative to this skill) to `docs/design-system/mobile/`, then fill macOS parts below |
| present | fill only macOS parts still holding `TODO(macos)` |
| present, seeded before the macOS column (no `macOS` column in `components.md`, `inventory.md` or `patterns.md`) | treat each such table as still holding its marker: add the column (header, separator, one cell per row, right after the iOS column) or the `### macOS` subsection, fill it, change no existing cell |
| template missing from the plugin | write nothing under `docs/`; say so in the Brief |

| macOS part (filled only while its `TODO(macos)` line is there; delete the line after) | filled from |
|---|---|
| `components.md` macOS column, macOS rows in "Promotion candidates" and "Known duplicates" | the DesignSystem entries per role from the snapshot's section 4 (Role, Variants and macOS cells; Variants and Notes text prefixed `macOS:`); duplicates from its section 5 list, Platform `macOS`. No DesignSystem entry yet: the column's `TODO(macos)` line stays. The two lists carry no marker, so on a re-run add a row only when no row names the same component |
| `inventory.md` macOS column | statuses from evidence (design-harvest.md "Seeding the coverage inventory (macOS column)") |
| `patterns.md` Screen states `macOS` column, `### macOS` under List, Detail and Form screen | the screen that is that pattern: its path, sidebar case, `List` or `Table`, how loading and errors are gated, empty state, toolbar refresh, form idioms. No such screen: the line stays. A part the screen only partly answers: fill what it shows, keep the `TODO(macos)` line and rewrite it to name what remains |

A filled part (its marker gone) is never overwritten: the change goes to the Brief as a proposed diff.

Never written: `tokens.md` (its macOS value columns are `native-design-system-import`'s), `migration.md`,
the Android and iOS columns and every shared part, and the web `docs/design-system/`.

## 5. Codex

When `.codex/` exists or `codex` is on PATH, preserve any existing links and files.
If `.codex/skills` is absent, create `.codex/` and link `.codex/skills` to `../.claude/skills`.
For a real directory, link only missing members present in `.claude/skills`, from `.codex/skills/<name>`
to `../../.claude/skills/<name>`. Check both `-e` and `-L` before creating a link. On a conflicting
entry, report it and leave it untouched. If links are unavailable, copy only missing members.
Verify that both generated skills resolve and report stale copies.

## 6. Self-verify (before the Brief)

Mechanical half: `bash <this skill>/evals/check.sh <repo root>`. It grades frontmatter, unfilled slots,
`.tpl` files, executable scripts and verbatim assets, the snapshot running with non-zero counts and
reproducing byte for byte, the drift scan's output format, the machine body against the current template,
the single verification command list in Gate 2, negative triggers, leaked bootstrap vocabulary, provenance, `file:line`
citations, the checker's cross-reference, the design backlog, no unsigned build in the verify sequence,
and the docs: the macOS markers answered, and no Android, iOS or shared marker removed and no Android or
iOS cell changed against the last commit. Fix every FAIL; do not argue with it.

Judgement half, which no grep settles:

- [ ] Every Appendix A sentence is cited or tagged `assumed`, and the citations point at the right line.
- [ ] The provenance sentence matches reality (confident only when read from code).
- [ ] The build order matches how this project composes a screen (no `Core` level in a project without
      one; no model level in an MV project; the sidebar registration last).
- [ ] The verify commands are the project's, and the observed table matches what you ran.
- [ ] The render line carries its condition and voiding check, not a bare rung.
- [ ] Both skills use the same component paths, token source, Gate 2 verification commands and test bar.
- [ ] Findings are under Findings, never under Forbidden patterns or Paired conventions.
- [ ] The checker's promotion section points at the screen creator's rule or overrides it; it never
      repeats it.
- [ ] Only `TODO(macos)` parts of the docs changed: in `git diff docs/design-system/mobile`, in each changed
      table row only the macOS cell changed, and the shared Variants and Notes cells only gained `macOS:` text.

## 7. Brief

Short unless something failed:

- the two generated skill paths, and the snapshot command
- the conventions they were tuned to (generator, targets, isolation, model shape, sidebar navigation, DI,
  sandbox, tests, preview form)
- every `assumed` field, for the user to double-check, and every decision deferred (contrast questions
  answered "leave unset")
- the harvest: colors found, how many cleared the two-file bar, files scanned, backlog size, described as
  **input to `macos-component-checker`**, which applies it at its Step 4 under approval
- `docs/design-system/mobile/`: seeded or pre-existing (and whether the macOS column was added), which
  macOS parts were filled, which keep their `TODO(macos)` line and why, and every proposed diff
- the observed verify table; each failing or not-run command as a pre-existing precondition (no Xcode
  installed is the common one)
- the render rung today, its condition, and what lifts it
- Findings, separately from conventions
- every file written outside `.claude/skills/` (docs, `.codex/skills`), and every probe write (`.build/`, a
  generated `.xcodeproj`)
