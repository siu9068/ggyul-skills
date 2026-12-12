---
name: ios-screen-creator-bootstrap
description: >-
  Generates an iOS repo's own ios-screen-creator + ios-component-checker skills: "iOS 화면 생성 스킬 이 레포에 맞게 만들어줘". Not an app scaffold.
  Discovers THIS repo's real SwiftUI conventions (XcodeGen, Tuist or xcodeproj, SPM targets, concurrency
  settings, @Observable models, navigation, URLSession clients, DesignSystem components and styles) and
  harvests the design already hardcoded in Swift into docs/design-system/mobile/, iOS sections only. Use
  for "set up ios-screen-creator here", "SwiftUI 컴포넌트 공통화 스킬 깔아줘", "iOS 화면 스킬이랑 컴포넌트 점검 스킬
  한번에 만들어줘", "bootstrap the iOS screen + component skills for apps/mobile/ios". Do NOT use to build
  or audit a screen right now (the generated ios-screen-creator / ios-component-checker), to scaffold an
  iOS app (ios-bootstrap), for Next.js (screen-creator-bootstrap), for Android
  (android-screen-creator-bootstrap), to import a design system from references
  (native-design-system-import; design-system-import is web), for the whole bootstrap chain
  (project-setup), or to edit skills (skill-ops).
---

# iOS Screen Creator Bootstrap

Generates a **pair of iOS skills tailored to the repository it runs in**: `ios-screen-creator` (builds a
new SwiftUI screen through four approval gates) and `ios-component-checker` (audits existing views for
duplication, design-token drift and commonization). Both come from **one** discovered recipe, and the
checker points at the screen creator's quality rules instead of copying them, so the two never drift.
It is the native twin of `screen-creator-bootstrap` (Next.js), and `android-screen-creator-bootstrap` is
its Android sibling.

## Mental model

Each generated skill is two layers welded together:

1. **The portable machine**: gates, a static codebase snapshot that replaces exploration, a reuse scan
   before anything is written, a lazy ladder (house component, then SwiftUI, then an installed package,
   then new; deliberate shortcuts marked `ponytail:`), leaf-first build order, a drift scan, a render
   ladder (screenshot tests, simulator or `ImageRenderer`, compile-only), and Brief-by-default output.
   It ships in `assets/template/` and is copied almost verbatim.
2. **The project recipe**: what *this* app actually does: how the project is generated, which package
   targets exist and who may import whom, default isolation per target, the model shape, how navigation
   registers a screen, how clients and DTOs are written, where shared UI and tokens live, the real verify
   commands and how far a render can get on this machine. It is **discovered**, confirmed, then written
   into each skill's Appendix A.

The biggest failure is inventing conventions the project does not use. Two SwiftUI apps disagree on
almost everything that matters (MV vs `@Observable` models vs TCA, a Route enum vs bare stacks, one
package vs ten targets), and a skill that guesses produces screens that look foreign in their own
codebase. So discovery reads real code, and nothing is written until the recipe is confirmed.

## Two locations, kept apart

| | what | value |
|---|---|---|
| `REPO_ROOT` | where the skills are **installed** | use B1.0 for each member. Nested `apps/*/.claude/skills` is never loaded |
| `IOS_ROOT` | what the skills **learn from** | `apps/mobile/ios` (what `ios-bootstrap` makes in a monorepo) or `.` standalone; detected, never assumed |

In a monorepo the pair lives at the repo root and its scripts point into `IOS_ROOT`. Detect `IOS_ROOT`
by looking for `apps/mobile/ios`, then `project.yml` (XcodeGen), `Project.swift` (Tuist), `*.xcodeproj`,
and `Packages/*/Package.swift` / `Package.swift`. Count only iOS app targets. Exclude macOS-only projects, even if a package also supports iOS. **More than one iOS app is a B2
question**, never a silent pick: a pair generated against the wrong app is wrong in every field at once.

## Workflow: three gates

```
GATE B1  Discover   read the target, fill the profile, verify commands without repeating current checks
GATE B2  Confirm    show the profile, interview the gaps, get approval (stop and wait)
GATE B3  Generate   copy the machine, fill the recipe, write the iOS docs, self-verify
```

**Hard block: write nothing into the target before B2 is approved**: not `.claude/skills/`, not
`docs/design-system/mobile/`, not `.codex/`. Before B2 only reading, searching, and the probes discovery
runs (missing checks only, a simulator this run creates for the test command). Whatever those probes
leave (`.build/`, a generated `.xcodeproj`) is listed in the B2 recap. A re-run is no exception: B1
snapshots into a temp file and `evals/check.sh` writes nothing; the Refresh rewrites the installed
snapshot only after B2 approval.

---

## GATE B1: Discover

### B1.0 Check each installed skill

Check `ios-screen-creator` and `ios-component-checker` separately in both
`.claude/skills/` and `.codex/skills/` at the repo root. A missing or empty `SKILL.md`, a mismatched
frontmatter `name` or an unfilled slot matching `\{\{[A-Z][A-Z0-9_]*\}\}` needs repair. Literal
lowercase braces are fine. If two copies differ, preserve both and report the conflict.

- On setup or feature dispatch, return the paths immediately when both members are healthy.
- For a partial install, repair only missing or unfinished members. Keep the other member intact,
  including its snapshot. Use the existing location for each member throughout B1 to B3. Add a
  missing sibling beside the installed member. With neither present, use `.claude/skills/`.
  Inspect local edits first and never overwrite user changes without explicit approval.
- Only a standalone re-run on a complete pair uses the choices below. Honor a choice already made.
  In non-interactive mode, choose Refresh only. Regenerate requires explicit approval.

| choice | what happens |
|---|---|
| **Refresh only** (the default; the pair "works" when `bash <this skill>/evals/check.sh <repo root>` passes, and when it fails its FAIL lines are what the Refresh ports) | two directions, both required: re-measure the repo into the snapshot and Appendix A, **and** port the machine deltas the template gained since (`evals/check.sh <target>` diffs the machine half against the template). It goes through B2 like a first run: the recap lists the regions to rewrite and the deltas to port, then approval. Recipe in [generation-guide.md](references/generation-guide.md) "Re-run first" |
| **Regenerate** | full re-copy of both skills. Say that hand edits are lost, and confirm the tree is committed first |
| **Stop** | report the current state and exit |

`docs/design-system/mobile/` is never overwritten on any choice: only iOS parts still holding `TODO(ios)`
get filled.

### B1.1 Discover

1. **Read [references/discovery-checklist.md](references/discovery-checklist.md)**: the catalog of what to
   detect, where, and which fields to ask about.
2. **Snapshot the structure into a temp file, never into the target** (on a re-run too):
   `PROJECT_ROOT=<repo root> SNAPSHOT_OUT=<scratch>/ios-context.md bash <this skill>/assets/template/scripts/update-skill-context.sh`
   (it calls `scan-drift.sh` beside it). Without `SNAPSHOT_OUT` it would write into this skill's own
   directory. It gives targets, isolation per target, navigation, the shared-UI inventory with use counts,
   same-named views in two targets, models, clients, drift counts and the Scale table, so the reads below
   start from facts. Then read `project.yml` / `Project.swift` and the `Package.swift` files it points at.
3. **Read ONE representative screen end to end**: App entry, navigation registration, screen view,
   model, client and DTOs, one leaf view, its test. One good example beats ten greps.
4. **Inventory shared UI** from the snapshot's section 4 (each DesignSystem component, style, modifier
   and `ds` token with its use count; check one or two counts by hand). The counts are load-bearing: the
   generated skill's one promotion rule (template section 5.2) and the checker's inventory-drift check
   measure against them. Section 5's same-named views are duplicates already.
5. **Design system, two separate findings.** The **token source** (`absent` / `detected-thin` /
   `detected`; system colors alone are `absent`) and the **applied design** (`none` / `harvestable`): run
   the scans in [references/design-harvest.md](references/design-harvest.md) (raw `Color(red:)` and hex
   inits, named system colors used as brand, numeric padding / spacing / radius, `.system(size:)`,
   repeated modifier chains, variant vocabulary). Two or more **files** sharing a raw value makes it
   harvestable. Also read which parts of `docs/design-system/mobile/` still hold `TODO(ios)`, and whether
   the web `docs/design-system/` exists (an input for brand values, never written).
6. **Paired conventions (checklist section 16)**: for each convention, count the places satisfying it
   takes (Route case and destination; package target, product, app dependency and scheme test list;
   locales; colorsets with a dark appearance). Registration rows go to Appendix A; half-filled instances
   go to Findings. Never mix them.
7. **Verify once.** Reuse an earlier check from this chain only with its passing log,
   unchanged inputs, command and toolchain.
   Run remaining commands (checklist section 14) with the selected `DEVELOPER_DIR`, logs under `IOS_ROOT/.build/`, never piped. Take `git status --porcelain`
   before and after: a probe can rewrite a tracked `Package.resolved` or a committed project file, and
   the difference goes into the B2 recap. Record declared vs observed
   with the date. Install nothing to make a command pass; a failing command is a precondition for the
   Brief. For `xcodebuild test`, create a simulator (`xcrun simctl create`), boot it by UDID, delete it
   afterwards; never boot, shut down or reconfigure a device this run did not create.
8. **Render reachability (checklist section 15)**: runtime installed, `simctl ui` options present,
   snapshot tests present, how a screen is reached. Record the rung today, its condition, the read-only
   check that voids it, and the rung once cleared.
9. **Fill the profile.** Each field `detected` (with `file:line`), `uncertain` (2 or 3 candidates seen),
   `assumed` (no evidence and a real choice), or `N/A` (nothing to decide). Keep **Findings** (defects:
   wrong, not conventional) in a separate list: never fix them, never copy them.

Stop when every field is filled and every convention has a citation. The inventory lists shared UI, not
every view in the app.

**Three starting points**, each with its own provenance sentence (generation guide, `{{RECIPE_PROVENANCE}}`):

- **Real screens**: discovery as above; fields are `detected` wherever code shows them.
- **Seed only** (an `ios-bootstrap` seed: one screen with its model, client and test in `AppFeature`, a
  bare `NavigationStack`, and a `DesignSystem` target only if a design-system import wrote one): that
  screen is real code, so its model shape, DI, client, fake and test style are `detected` from it, as are
  the tokens of a `DesignSystem` target; everything no code demonstrates (navigation, failed and empty
  states, DTO decoding, tokens or their use on a screen, localization) comes from
  [references/ios-baseline.md](references/ios-baseline.md) as `assumed`.
- **No screen at all**: project, targets and concurrency from config, every other field `assumed` from the
  baseline.

`assumed` fields are interviewed at B2 with the baseline first. Quote whether each default is **house**
(what `ios-bootstrap` scaffolds) or a **best-practice fill**; never present a fill as observed. The
generated Appendix A says `assumed` and why, never a pointer into the baseline.

**Not the house shape:** a UIKit-first app, a TCA app, or a Tuist workspace still gets the portable
machine (gates, reuse scan, leaf-first order, drift scan, render ladder). Say at B2 which machine rules
change meaning (a TCA reducer plays the model's role; a UIKit screen has no `#Preview` unless wrapped)
and write Appendix A in the project's own vocabulary. A project with no SwiftUI at all: say the
generated skill would fight it, and offer to stop.

---

## GATE B2: Interview the gaps, then confirm (stop and wait)

1. **`detected` fields**: one compact table (field, value, `file:line`). Not interviewed.
2. **`uncertain` / `assumed` fields**: one multiple-choice question each, first option the recommended
   default (labelled), plus one line on why it is undetermined. Where a structured question tool exists
   (`AskUserQuestion`), batch up to 4 fields per call; otherwise ask the same numbered questions in plain
   text.

**Which run am I in?** Decide mechanically, before asking anything:

| test | you are | what to do |
|---|---|---|
| a human is there to answer **and** the prompt did not pre-approve | **interactive** | combine open questions with the recap and request approval once |
| nobody is there to answer (headless, cron, subagent), with no approval channel | **non-interactive** | do not ask, do not stop: take every recommended default, tag it `assumed`, generate, list every auto-decision in the Brief |
| the prompt already granted approval ("기본값으로 진행해", "all defaults, go", "질문 없이") | **pre-approved** | same as non-interactive |

Ending a non-interactive run on a question is a failure, not caution: nobody answers, and the run
produces no skill. Non-interactive means no human present, not "this runtime lacks a question tool". One
exception to taking defaults: in a non-interactive run a contrast **replacement** question resolves to the
passing token the code already defines for that role, or to "leave it unset" when there is none
(design-harvest.md), because a new color the team lives with is not a default to take alone.

The recap always surfaces, because they change files outside the generated skills:

- **Design docs**: whether `docs/design-system/mobile/` will be seeded from the template or already
  exists, and exactly which iOS parts will be filled (`tokens.md` `### iOS`, iOS columns, `migration.md`
  `## iOS`). Shared and Android parts are never touched.
- **Proposed token names**, if a harvest ran: values are facts, names are a recommendation the user can
  rename (`#F2F5FA` in 2 files proposed as `Color.dsSurfaceSecondary`).
- **Contrast replacement questions**, built with measured options (never `.secondary` or system red for
  body text: they measure 3.44:1 and 3.55:1 on white), and the mandatory "leave it unset" option. A token with no value in code at all stays a note for
  the first real surface; inventing a color is designing, not harvesting.
- **Other writes**: the `.codex/skills` link when Codex is present.
- **Probe writes**: the `git status --porcelain` difference across the probes (`.build/` logs, a
  generated `.xcodeproj`, a rewritten `Package.resolved`), and the simulator created and deleted.
- **Several apps**: which `IOS_ROOT` the pair is for, if discovery found more than one.

Apply approvals already given for this scope, including those forwarded by the caller.
Wait only for decisions and writes still awaiting approval. A new overwrite needs explicit approval.

---

## GATE B3: Generate

Apply these steps only to B1.0 targets. Paths below show a first install.
Follow [references/generation-guide.md](references/generation-guide.md); in short:

1. **Copy** `assets/template/` to `<repo root>/.claude/skills/ios-screen-creator/` and
   `assets/template-component-checker/SKILL.md.tpl` to `<repo root>/.claude/skills/ios-component-checker/`,
   keeping the `.tpl` names. Use `cp`, never Read-then-Write. Skip this copy on Refresh.
2. **Tailor the scripts' tailoring blocks only** (`IOS_ROOT_FIXED`, `DS_DIRS`, `FOUNDATION_TARGETS`,
   `ROOT_TARGETS`, `EXEMPT`), then **run the installed snapshot**: the slots quote its sections. There is
   no package manifest to wire: the snapshot command is the `bash` line itself.
3. **Fill the slots** and the Appendix A body of both `.tpl` files from the same recipe, in this
   project's vocabulary. Every Appendix A sentence is cited (`file:line`) or tagged `assumed`;
   measurements carry the snapshot row they expire against; Findings get their own section. **Only then
   rename** each `SKILL.md.tpl` to `SKILL.md`: a half-filled skill never appears in a session.
4. **Write the iOS design docs** per the generation guide section 4 and
   [design-harvest.md](references/design-harvest.md): seed `docs/design-system/mobile/` from
   `../native-design-system-import/assets/template-design-system/` when the folder is absent, then fill
   only parts holding `TODO(ios)`. The bootstrap writes the backlog and never applies it: that is
   `ios-component-checker`'s Step 4, under approval.
5. **Codex**: use the generation guide section 5 for this pair.
6. **Re-run the snapshot**, then **self-verify**:
   `bash <this skill>/evals/check.sh <repo root>` for the mechanical half, then the judgement checklist
   in the generation guide section 6.

Return the installed snapshot path and verification output to the caller for reuse.

Report the **Brief** (generation guide section 7): both skill paths, conventions tuned to, every
`assumed` field and deferred decision, what was written under `docs/design-system/mobile/` with the
harvest numbers and backlog size (input to `ios-component-checker`), the observed verify table with
failing commands as preconditions, the render rung with its condition, Findings, and every file written
outside `.claude/skills/`.

## Output

```
<repo root>/
├── .claude/skills/
│   ├── ios-screen-creator/
│   │   ├── SKILL.md                         machine + Appendix A
│   │   ├── scripts/update-skill-context.sh  snapshot (tailoring block only)
│   │   ├── scripts/scan-drift.sh            drift report: RULE<TAB>path:line<TAB>snippet, "# total N"
│   │   └── assets/
│   │       ├── codebase-context.md          written by the snapshot
│   │       ├── plan-format.md               copied verbatim: the detailed Gate 2
│   │       ├── gate4-recipes.md             copied verbatim: running commands, render rungs
│   │       ├── ui-defaults.md               copied verbatim
│   │       └── visual-defect-checklist.md   copied verbatim
│   └── ios-component-checker/
│       └── SKILL.md                         audit machine + Appendix A; reuses the scripts above
└── docs/design-system/mobile/               shared with Android; iOS parts only, by TODO(ios) marker
```

## Where this sits

```
ios-bootstrap  ->  ios-screen-creator-bootstrap  ->  ios-screen-creator (build screens)
  (scaffold)          (this skill)                    ios-component-checker (audit)
native-design-system-import: references to tokens, writes the DesignSystem code and shared docs
feature-builder / spec-implementer: dispatch ios-screen-creator for tasks classified `ios`
```

- The upstream is a default, not a prerequisite. `ios-bootstrap`'s shape (XcodeGen, `Packages/` with
  `Core` / `AppFeature` / `AppFeatureTests`, bare `NavigationStack`, no DesignSystem) is the expected
  discovery result; if the repo differs, follow the repo.
- Tokens are applied to code by `native-design-system-import`, not here. This skill documents what the
  code already does and proposes names; the generated screen creator builds components one real screen
  at a time.
- The generated `ios-screen-creator` speaks the orchestrator contract: plan round ("GATE 1-2 only"),
  build round ("GATE 1-2 are done"), and an optional API contract from a preceding backend task.
