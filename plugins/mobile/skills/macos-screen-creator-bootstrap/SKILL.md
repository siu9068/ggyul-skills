---
name: macos-screen-creator-bootstrap
description: >-
  Generates a Mac app repo's own macos-screen-creator + macos-component-checker skills: "맥 앱 화면 생성 스킬 이 레포에 맞게 만들어줘". Not for iOS.
  Discovers THIS repo's real SwiftUI conventions for a Mac-only app (XcodeGen, SPM targets, isolation,
  @Observable models, the sidebar NavigationSplitView, keyboard shortcuts, App Sandbox entitlements,
  DesignSystem tokens) and records the design already hardcoded in Swift inside the pair. Use for "set up
  macos-screen-creator here", "맥 앱 컴포넌트 공통화 스킬 깔아줘", "apps/desktop/macos 기준으로 화면 스킬이랑
  컴포넌트 점검 스킬 만들어줘". Do NOT use to build or audit a Mac screen right now (the generated
  macos-screen-creator / macos-component-checker), to scaffold a Mac app (macos-bootstrap), for iOS
  (ios-screen-creator-bootstrap), Android (android-screen-creator-bootstrap) or Next.js
  (screen-creator-bootstrap), to import a theme from references (native-design-system-import), for the
  whole bootstrap chain (project-setup), or to edit skills (skill-ops).
---

# macOS Screen Creator Bootstrap

Generates a **pair of macOS skills tailored to the repository it runs in**: `macos-screen-creator`
(builds a new SwiftUI screen in a Mac app through four approval gates) and `macos-component-checker`
(audits existing views for duplication, design-token drift, keyboard and sandbox gaps, and
commonization). Both come from **one** discovered recipe, and the checker points at the screen creator's
quality rules instead of copying them, so the two never drift. It is the Mac twin of
`ios-screen-creator-bootstrap`: the same file layout and check design, adapted rather than shared, as
`android-screen-creator-bootstrap` is.

## Mental model

Each generated skill is two layers welded together:

1. **The portable machine**: gates, a static codebase snapshot that replaces exploration, a reuse scan
   before anything is written, a lazy ladder (house component, then SwiftUI, then an installed package,
   then new; deliberate shortcuts marked `ponytail:`), leaf-first build order, a drift scan, a render
   ladder (screenshot tests, the built app's window or `ImageRenderer`, compile-only), and Brief-by-default
   output. It ships in `assets/template/` and is copied almost verbatim.
2. **The project recipe**: what *this* app actually does: how the project is generated, which package
   targets exist and who may import whom, default isolation per target, the model shape, how the sidebar
   registers a screen, which entitlements are granted, how clients and DTOs are written, where shared UI
   and tokens live, the real verify commands and how far a render can get on this machine. It is
   **discovered**, confirmed, then written into each skill's Appendix A.

What changes from the iOS twin, because a Mac is not a big iPhone: a top-level screen is a sidebar case
plus its detail branch, not a pushed route; refresh is a toolbar button on Command-R (no pull to refresh);
the floors are keyboard, menu commands, tooltips, hover and window sizes instead of 44pt touch targets,
safe areas and haptics; the verify ladder has no simulator, signs the build so the sandbox is real, and
reads the entitlements back from the signature; and the raw-value harvest stays inside the pair (each
skill's Appendix A), while the macOS coverage parts of `docs/design-system/mobile/` (the macOS column of
`components.md` and `inventory.md`, the macOS parts of `patterns.md`) are written the way the iOS twin
writes its iOS parts.

The biggest failure is inventing conventions the project does not use. So discovery reads real code, and
nothing is written until the recipe is confirmed.

## Two locations, kept apart

| | what | value |
|---|---|---|
| `REPO_ROOT` | where the skills are **installed** | use B1.0 for each member. Nested `apps/*/.claude/skills` is never loaded |
| `MACOS_ROOT` | what the skills **learn from** | `apps/desktop/macos` (what `macos-bootstrap` makes in a monorepo) or `.` standalone; detected, never assumed |

Detect `MACOS_ROOT` by looking for `apps/desktop/macos` first, then a root `project.yml` whose app target
says `platform: macOS` (or a root `*.xcodeproj` building for `macosx`, a `Project.swift` with a macOS
destination), then any such spec up to four levels down. **Never `apps/mobile/ios`**: that is the iOS app,
and a pair generated against it is wrong in every field at once. **More than one macOS app is a B2
question**, never a silent pick. A repo with only an iOS app is not this skill's: say so and stop.

## Workflow: three gates

```
GATE B1  Discover   read the target, fill the profile, verify commands without repeating current checks
GATE B2  Confirm    show the profile, interview the gaps, get approval (stop and wait)
GATE B3  Generate   copy the machine, fill the recipe, record the harvest, write the docs' macOS parts, self-verify
```

**Hard block: write nothing into the target before B2 is approved**: not `.claude/skills/`, not
`.codex/`, not `docs/`. Before B2 only reading, searching, and the probes discovery runs (missing checks only).
Whatever those probes leave (`.build/`, a generated `.xcodeproj`) is listed in the B2 recap. A re-run is no
exception: B1 snapshots into a temp file and `evals/check.sh` writes nothing; the Refresh rewrites the
installed snapshot only after B2 approval. **In `docs/` only the macOS coverage parts of
`docs/design-system/mobile/` are written**, each while its `TODO(macos)` line is there (generation guide
section 4): never the Android or iOS column, a shared part, `tokens.md` or `migration.md`, and never the
web `docs/design-system/`.

---

## GATE B1: Discover

### B1.0 Check each installed skill

Check `macos-screen-creator` and `macos-component-checker` separately in both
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

### B1.1 Discover

1. **Read [references/discovery-checklist.md](references/discovery-checklist.md)**: the catalog of what to
   detect, where, and which fields to ask about.
2. **Snapshot the structure into a temp file, never into the target** (on a re-run too):
   `PROJECT_ROOT=<repo root> SNAPSHOT_OUT=<scratch>/macos-context.md bash <this skill>/assets/template/scripts/update-skill-context.sh`
   (it calls `scan-drift.sh` beside it). Without `SNAPSHOT_OUT` it would write into this skill's own
   directory. It gives targets, isolation per target, the sidebar enum and the detail switch's branches,
   scenes and commands, the shared-UI inventory with use counts, same-named views in two targets, models,
   clients, drift counts, entitlements against the APIs that need them, and the Scale table, so the reads
   below start from facts. Then read `project.yml` / `Project.swift` and the `Package.swift` files it
   points at.
3. **Read ONE representative screen end to end**: App entry and its scenes, the sidebar case and detail
   branch, screen view, model, client and DTOs, one leaf view, its test. One good example beats ten greps.
4. **Inventory shared UI** from the snapshot's section 4 (each DesignSystem component, style, modifier
   and `ds` token with its use count; check one or two counts by hand). The counts are load-bearing: the
   generated skill's one promotion rule (template section 5.2) and the checker's inventory-drift check
   measure against them. Section 5's same-named views are duplicates already.
5. **Design system, two separate findings.** The **token source** (`absent` / `detected-thin` /
   `detected`; system colors alone are `absent`; a `DesignSystem` target that `native-design-system-import`
   wrote for macOS uses the iOS file names) and the **applied design** (`none` / `harvestable`): run the
   scans in [references/design-harvest.md](references/design-harvest.md). Two or more **files** sharing a
   raw value makes it harvestable. `docs/design-system/mobile/` and the web `docs/design-system/` are read
   as brand inputs when present; B3 writes only the mobile folder's macOS coverage parts.
6. **Paired conventions (checklist section 17)**: for each convention, count the places satisfying it
   takes (sidebar case and detail branch; package target, product, root-target and app dependency, scheme
   test list; API and entitlement; locales; colorsets with a dark appearance). Registration rows go to
   Appendix A; half-filled instances go to Findings. Never mix them.
7. **Verify once.** Reuse an earlier check from this chain only with its passing log,
   unchanged inputs, command and toolchain.
   Run remaining commands (checklist section 15) with the selected `DEVELOPER_DIR` and Xcode is installed, logs under `MACOS_ROOT/.build/`, never piped. The
   build is signed the way the project's Debug configuration says, never `CODE_SIGNING_ALLOWED=NO`: the
   sandbox entitlements only exist in a signature. Read them back with `codesign -d --entitlements -`.
   Count tests from the xcresult. Take `git status --porcelain` before and after: a probe can rewrite a
   tracked `Package.resolved`, and the difference goes into the B2 recap. Install nothing to make a command
   pass. No Xcode: run the reduced ladder (gate4-recipes "Without Xcode") and record the Xcode rows as not
   run; a package with `#Preview` does not build there at all, which is itself a row.
8. **Render reachability (checklist section 16)**: Xcode present, snapshot tests present, how a screen is
   reached, which permissions the capture will ask for. Record the rung today, its condition, the
   read-only check that voids it, and the rung once cleared.
9. **Fill the profile.** Each field `detected` (with `file:line`), `uncertain` (2 or 3 candidates seen),
   `assumed` (no evidence and a real choice), or `N/A` (nothing to decide). Keep **Findings** (defects:
   wrong, not conventional) in a separate list: never fix them, never copy them.

Stop when every field is filled and every convention has a citation. The inventory lists shared UI, not
every view in the app.

**Three starting points**, each with its own provenance sentence (generation guide, `{{RECIPE_PROVENANCE}}`):

- **Real screens**: discovery as above; fields are `detected` wherever code shows them.
- **Seed only** (a `macos-bootstrap` seed: one screen with its model, client and test in `AppFeature`,
  registered as a `SidebarItem` case with its `RootView` detail branch, a Command-R toolbar refresh, the
  sandbox with the network entitlement, and a `DesignSystem` target only if a design-system import wrote
  one): that screen is real code, so its model shape, DI, client, fake, test style, sidebar registration
  and refresh are `detected`; everything no code demonstrates (drill-down, failed and empty states, DTO
  decoding, tokens or their use on a screen, localization, the preview form) comes from
  [references/macos-baseline.md](references/macos-baseline.md) as `assumed`.
- **No screen at all**: project, targets and concurrency from config, every other field `assumed` from the
  baseline.

`assumed` fields are interviewed at B2 with the baseline first. Quote whether each default is **house**
(what `macos-bootstrap` scaffolds) or a **best-practice fill**; never present a fill as observed. The
generated Appendix A says `assumed` and why, never a pointer into the baseline.

**Not the house shape:** a `TabView` window, a single-pane utility, a `MenuBarExtra`-only app, a TCA app,
or a Tuist workspace still gets the portable machine (gates, reuse scan, leaf-first order, drift scan,
render ladder). Say at B2 which machine rules change meaning (a menu bar app's "sidebar case" is a menu
section; a TCA reducer plays the model's role) and write Appendix A in the project's own vocabulary. A Mac
Catalyst or "Designed for iPad" app is an iOS app: offer `ios-screen-creator-bootstrap` and stop. An
AppKit-only app: say the generated skill would fight it, and offer to stop.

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

The recap always surfaces:

- **The harvest**: what goes into the pair's Appendix A (observed values, backlog rows).
- **The docs**: `docs/design-system/mobile/` seeded from the template or present (one seeded before the
  macOS column gets the column added), which macOS parts still hold `TODO(macos)` and get filled, and
  which keep their marker and why.
- **Proposed token names**, if a harvest ran: values are facts, names are a recommendation the user can
  rename (`#F2F5FA` in 2 files proposed as `Color.dsSurfaceSecondary`).
- **Contrast replacement questions**, built with measured options (never `.secondary` or system red for
  body text: on a Mac they measure 3.95:1 and 3.57:1 on the white window background), and the mandatory
  "leave it unset" option. A token with no value in code stays a note for the first real surface.
- **The preview form**, when the code shows none: `#Preview` (needs Xcode) or `PreviewProvider` (builds
  with the Command Line Tools too).
- **Other writes**: the `.codex/skills` link when Codex is present.
- **Probe writes**: the `git status --porcelain` difference across the probes (`.build/` logs, a
  generated `.xcodeproj`, a rewritten `Package.resolved`).
- **Several apps**: which `MACOS_ROOT` the pair is for, if discovery found more than one.

Apply approvals already given for this scope, including those forwarded by the caller.
Wait only for decisions and writes still awaiting approval. A new overwrite needs explicit approval.

---

## GATE B3: Generate

Apply these steps only to B1.0 targets. Paths below show a first install.
Follow [references/generation-guide.md](references/generation-guide.md); in short:

1. **Copy** `assets/template/` to `<repo root>/.claude/skills/macos-screen-creator/` and
   `assets/template-component-checker/SKILL.md.tpl` to
   `<repo root>/.claude/skills/macos-component-checker/`, keeping the `.tpl` names. Use `cp`, never
   Read-then-Write. Skip this copy on Refresh.
2. **Tailor the scripts' tailoring blocks only** (`MACOS_ROOT_FIXED`, `DS_DIRS`, `FOUNDATION_TARGETS`,
   `ROOT_TARGETS`, `EXEMPT`), then **run the installed snapshot**: the slots quote its sections.
3. **Fill the slots** and the Appendix A body of both `.tpl` files from the same recipe, in this
   project's vocabulary, the harvest included (the token line in the screen creator, the backlog in the
   checker). Every Appendix A sentence is cited (`file:line`) or tagged `assumed`; measurements carry the
   snapshot row they expire against; Findings get their own section. **Only then rename** each
   `SKILL.md.tpl` to `SKILL.md`: a half-filled skill never appears in a session.
4. **Write the docs' macOS parts** (generation guide section 4): seed `docs/design-system/mobile/` from
   the template when it is absent, then fill each macOS part still holding `TODO(macos)` from evidence
   and delete its line; a filled part gets a proposed diff in the Brief, never an overwrite.
5. **Codex**: use the generation guide section 5 for this pair.
6. **Re-run the snapshot**, then **self-verify**: `bash <this skill>/evals/check.sh <repo root>` for the
   mechanical half, then the judgement checklist in the generation guide section 6.

Return the installed snapshot path and verification output to the caller for reuse.

Report the **Brief** (generation guide section 7): both skill paths, conventions tuned to, every `assumed`
field and deferred decision, the harvest numbers and backlog size (input to `macos-component-checker`),
the observed verify table with failing or not-run commands as preconditions, the render rung with its
condition, Findings, the macOS docs parts filled (and the folder seeded or not), and every file written
outside `.claude/skills/`.

## Output

```
<repo root>/
└── .claude/skills/
    ├── macos-screen-creator/
    │   ├── SKILL.md                         machine + Appendix A (token line, sandbox, Findings)
    │   ├── scripts/update-skill-context.sh  snapshot (tailoring block only)
    │   ├── scripts/scan-drift.sh            drift report: RULE<TAB>path:line<TAB>snippet, "# total N"
    │   └── assets/
    │       ├── codebase-context.md          written by the snapshot
    │       ├── plan-format.md               copied verbatim: the detailed Gate 2
    │       ├── gate4-recipes.md             copied verbatim: running a command, render rungs
    │       ├── ui-defaults.md               copied verbatim
    │       └── visual-defect-checklist.md   copied verbatim
    └── macos-component-checker/
        └── SKILL.md                         audit machine + Appendix A (the design backlog); reuses the scripts above
docs/design-system/mobile/                   seeded from the template if absent; only the macOS parts written
    ├── components.md                        macOS column, macOS rows of the two lists below it
    ├── inventory.md                         macOS column statuses
    └── patterns.md                          macOS column of Screen states, the `### macOS` subsections
```

## Where this sits

```
macos-bootstrap  ->  macos-screen-creator-bootstrap  ->  macos-screen-creator (build screens)
  (scaffold)            (this skill)                       macos-component-checker (audit)
native-design-system-import: references to tokens, writes the DesignSystem code
feature-builder / spec-implementer: dispatch macos-screen-creator for tasks classified `macos`
```

- The upstream is a default, not a prerequisite. `macos-bootstrap`'s shape (XcodeGen, `Packages/` with
  `Core` / `AppFeature` / `AppFeatureTests`, a `SidebarItem` plus `RootView` split view, App Sandbox with
  the network entitlement, no DesignSystem) is the expected discovery result; if the repo differs, follow
  the repo.
- Tokens are applied to code by `native-design-system-import`, not here. This skill documents what the
  code already does and proposes names; the generated screen creator builds components one real screen
  at a time.
- The generated `macos-screen-creator` speaks the orchestrator contract: plan round ("GATE 1-2 only"),
  build round ("GATE 1-2 are done"), and an optional API contract from a preceding backend task.
