---
name: android-screen-creator-bootstrap
description: >-
  Generates an Android repo's own android-screen-creator + android-component-checker pair from its real Compose code. Not for scaffolding.
  Android twin of screen-creator-bootstrap: discovers THIS Kotlin + Compose repo's conventions
  (modules, Nav3 or Nav2, Hilt, ViewModel and UiState, stateful/stateless split, Retrofit DTOs,
  theme, shared composables, tests, Gradle verify chain) and welds them into a gated screen
  builder and a composable auditor, harvesting design hardcoded in Kotlin (Color(0x..), raw dp)
  into the Android sections of docs/design-system/mobile/. Use for "안드로이드 화면 생성 스킬 이
  레포에 맞게 만들어줘", "set up android-screen-creator here", "컴포즈 컴포넌트 공통화 스킬 만들어줘".
  Do NOT use to scaffold an app (android-bootstrap), for Next.js (screen-creator-bootstrap) or
  iOS (ios-screen-creator-bootstrap), to import a design reference (native-design-system-import,
  design-system-import), for a whole new project (project-setup), to build a screen now (the
  generated android-screen-creator), or to edit skills (skill-ops).
---

# Android Screen Creator Bootstrap

Generates a **pair of Android skills tailored to the repo it runs in**: `android-screen-creator` (builds a
new Compose screen through approval gates) and `android-component-checker` (audits existing composables
for duplication, design-system drift and commonization). Both come from **one** discovered recipe, and the
checker points at the creator's quality rules instead of copying them, so the two never drift.

## Mental model

Each generated skill is two layers welded together:

1. **The portable machine** (`assets/template/`, copied almost verbatim): four gates (GATE 1 decide,
   GATE 2 plan, GATE 3 build, GATE 4 report), a snapshot that replaces exploring the tree, a reuse scan
   before anything is written, a lazy ladder (inventory, then Compose and the platform, then an installed
   library, then new code, with deliberate shortcuts marked `ponytail:`), leaf-first build order, a scope
   ledger, a drift scan, a render ladder (R1 screenshot tests, R2 emulator, R3 compiles, R4 not built),
   run modes for orchestrators, and Brief-by-default reports.
2. **The project recipe** (Appendix A, discovered here): how this repo lays out a feature, which
   navigation library and key style it uses, how ViewModels expose state, what its stateful and stateless
   composables are called, how it talks to its API, where shared composables and the theme live, and the
   verify commands that actually run.

Your job is to **discover the recipe once, confirm it, then weld it into both machines.** The biggest
failure mode is inventing conventions the repo does not use, so discovery reads real code and nothing is
generated before the recipe is confirmed.

**Why Android needs its own discovery even after `android-bootstrap`:** the scaffold fixes the starting
shape (single `:app`, Navigation 3 keys in `MainActivity`, Hilt modules per feature, `XScreen` + `XContent`,
Retrofit + kotlinx.serialization, fakes not mocks), but repos move. A second module appears, Nav2 comes in
with a library, someone adopts `XRoute` + `XScreen`, a theme lands. A generated skill that assumes the
scaffold where the repo has moved writes screens that look foreign in their own codebase.

## Workflow: three gates

```
B1  Discover   read the target, fill the profile (read-only, plus one verify run)
B2  Confirm    show the profile, interview the gaps, get approval (stop and wait)
B3  Generate   weld the recipe into the machine, write the docs' Android parts, self-verify
```

**Hard block:** create or edit nothing in the target (not `.claude/skills/`, not `docs/design-system/mobile/`,
not `.codex/`) until B2 is approved; a `.codex/skills` link an earlier step made is accepted as found. Before
B2: reading, the read-only dry-run snapshot, and running the verify chain once. Whatever that run leaves
(`build/`, a filled Gradle cache) is listed in the B2 recap.

---

## B1: Discover

### B1.0 Is this a re-run? (first, before reading anything else)

Generation copies directories and fills docs. Overwriting a skill the team hand-edited destroys work,
which is worse than generating something wrong. So first, from the repo root:

```bash
ls -d .claude/skills/android-screen-creator .claude/skills/android-component-checker docs/design-system/mobile 2>/dev/null
grep -n 'TODO(android)' docs/design-system/mobile/*.md 2>/dev/null | head
```

- **Nothing exists:** first run; continue to B1.1.
- **Only `docs/design-system/mobile/` exists:** also a first run. The folder's only consequence is the
  marker rule: fill only parts still holding `TODO(android)` (design-harvest.md).
- **One skill of the pair exists:** a partial install. Say so, then do both: first-run copy for the
  missing one, Refresh for the existing one.
- **Both exist:** report what is there (any `{{` left, the Appendix A provenance line, `git status
  --porcelain .claude/skills/android-*` for hand edits), then ask and **wait**; this is a blocking
  question, not a B2 batch item, because the wrong answer deletes work:

| choice | what happens |
|---|---|
| **Refresh only** (the default) | two directions, both required: re-measure the repo into the snapshot and Appendix A, **and** port machine deltas the template gained since (`evals/check.sh <repo>` decides which, its template-drift check included). Recipe in [generation-guide.md](references/generation-guide.md) section 0 |
| **Regenerate** | full re-copy of both skills. Say plainly that hand edits are lost; confirm the tree is committed first |
| **Stop** | report the current state and exit |

In a non-interactive or pre-approved run ("기본값으로 진행해" pre-approves this question too), take
**Refresh only** and say so in the Brief. Regenerate is never a default: it deletes work.

### B1.1 Scope: which app, and where the skills go

Two variables, never one:

- **Install root** = the repo root (`git rev-parse --show-toplevel`, or the directory with
  `pnpm-workspace.yaml` / `.git`). The pair always installs at `<repo root>/.claude/skills/`; a nested
  `apps/*/.claude/skills` is never loaded.
- **ANDROID_ROOT** = the Gradle root the conventions are learned from: `apps/mobile/android` in a monorepo
  (what `android-bootstrap` creates beside `apps/api`), `.` standalone. Detect it: a settings file plus the
  Android application plugin at `.`, `apps/mobile/android`, `apps/*/android`. **Two or more Android apps:
  pick the scope now, before discovery**, because every later field is learned from it: interactive, ask
  ("which app is this pair for?") and wait; non-interactive, take the first one found in the order above,
  mark it `assumed`, and name the others in the B2 recap and the Brief. Never a silent pick: a pair
  tuned to the wrong app is wrong in every field at once. No Android root at all: stop and say this skill
  needs an existing app (`android-bootstrap` creates one).

### B1.2 Discover

1. **Read [references/discovery-checklist.md](references/discovery-checklist.md).** It lists every field,
   where to look, and which to ask about.
2. **Run the dry-run snapshot and drift scan** (checklist, "The B1 dry-run snapshot"): the template
   scripts pointed at the target with `SNAPSHOT_ROOT`, output to a temp directory. They write nothing into
   the target or this skill. Never run them from this skill's directory without those variables: the
   snapshot derives its output path from its own location.
3. **Read ONE representative screen end to end**: key and registration, entry composable, ViewModel,
   repository, API and DTOs, body, one leaf, the ViewModel test. One good example beats ten greps.
4. **Inventory the shared composables** (snapshot §4): path, role, use count, prefix, which material3
   functions they wrap. The generated creator reuses from this list and the checker audits against it.
5. **Locate the token source, then harvest the applied design.** Two findings: the token source
   (`absent` / `detected-thin` / `detected`; a bare `MaterialTheme {}` is `absent`) and the applied design
   (`none` / `harvestable`: a raw value in two or more files). The scan is the snapshot's §8; the
   procedure, matrix and contrast rules are [references/design-harvest.md](references/design-harvest.md).
6. **Map the paired conventions** (checklist section 14): every convention registered in more than one
   place (key and registration, string and every locale, repository and its binding, light and dark
   scheme). Registration rows go to Appendix A; half-filled instances go on the Findings list.
7. **Run the verify chain once**, with `--rerun-tasks --no-daemon` so it measures this tree and leaves no
   daemon, and record `command | declared | observed` (checklist section 11): command, pass/fail and test
   counts only (no device, no cache, no timing). Then probe the render rung without booting anything (section 12).
8. **Fill the profile.** Each field `detected` (`file:line`), `uncertain`, `assumed` or `N/A`. Interview
   only `uncertain` and `assumed`. Keep defects on a separate **Findings** list: never fixed, never copied
   as convention.

Stop when every field is filled and every convention has a real citation. **Greenfield** (no screen to
learn from): fall back to [references/android-baseline.md](references/android-baseline.md), mark every
convention `assumed`, and offer the baseline's choice first at B2, saying whether it is house-verified
or a best-practice fill. **Not Compose** (Views and XML layouts only): say so at B2; the machine's gates
apply, but its Compose rules do not, and generating them anyway would teach the wrong toolkit. Offer to
stop.

---

## B2: Interview the gaps, then confirm (stop and wait)

1. **`detected` fields:** one compact table (field, value, `file:line`). Not asked.
2. **`uncertain` / `assumed` fields:** one multiple-choice question each. Options are the real candidates
   (for `uncertain`) or the baseline plus common alternatives (for `assumed`); the first option is the
   recommended default; one line says why it is open. Use a structured question tool when the runtime has
   one (up to 4 per call), plain numbered questions otherwise.

**Which run am I in? Decide mechanically, before asking anything.**

| test | you are | do |
|---|---|---|
| a human can answer and the prompt did not pre-approve | **interactive** | ask the batch, then **stop and wait**. Write nothing |
| nobody can answer (headless, cron, subagent), or a question comes back empty | **non-interactive** | do not ask, do not stop: take every recommended default, mark it `assumed`, generate, list every auto-decision in the Brief |
| the prompt pre-approved ("기본값으로 진행해", "all defaults, go") | **pre-approved** | same as non-interactive |

Ending a non-interactive run on a question is a failure, not caution: nobody answers, and no skill gets
made. Non-interactive means no human is present, not "this runtime lacks a question tool"; a person in
front of a plain-text runtime is asked in plain text. **The exception:** a contrast replacement question's
non-interactive answer is "leave it unset" (design-harvest.md), not option 1.

Always surface in the recap:

- **ANDROID_ROOT** and the install root, and any other Android app found.
- **The entry/body suffix pair** that will be written into both skills, and the entry suffix the drift scan
  keys on (`ENTRY_SUFFIX` in `scripts/config.sh`; the scan needs no body suffix).
- **Design system:** token source, applied design, what will be written into `docs/design-system/mobile/`
  (create the folder or not; which `TODO(android)` parts get filled; which are already filled and will
  only get a proposed diff), and the backlog size.
- **Proposed token mappings** (`#1E88E5` in 2 files : `MaterialTheme.colorScheme.primary`): values are
  facts, names are a recommendation the user may rename.
- **Contrast failures** as replacement questions with measured options and a mandatory "leave it unset".
- **Files outside `.claude/skills/`** this run will write (the design docs, the `.codex/skills` link) and
  what B1's verify run already left behind.
- **Verify commands observed failing**: they stay in the chain as named pre-existing blockers.

Then show the final recap and, interactively, wait for an explicit "진행해 / go / looks right".

---

## B3: Generate

Follow [references/generation-guide.md](references/generation-guide.md). In short:

1. **Copy the machine** with the shell: `assets/template/` to
   `<repo root>/.claude/skills/android-screen-creator/`, rename `SKILL.md.tpl` to `SKILL.md` (the `.tpl`
   keeps the unfilled template from being registered as a live skill), `chmod +x scripts/*.sh`. On
   **Refresh only**, skip the copy and edit in place.
2. **Fill the slots and Appendix A** in this repo's own vocabulary; every sentence cited or tagged
   `assumed`; a `### Findings` section at the end of Appendix A. Appendix A targets about 130 lines, at most
   150, written to the guide's per-subsection budgets (short path-suffix citations, no machine rule
   restated, every B2 decision kept as one line), so the creator lands near 540.
3. **Tailor the scripts:** the `TAILOR` lines in `scripts/config.sh` (ANDROID_ROOT, the design-system,
   shared-UI and theme folders Appendix A names, entry suffix) and `scripts/scan-drift.sh` (grid,
   exemptions). Spacing tokens are detected at run time, not tailored.
4. **Write the design docs:** create `docs/design-system/mobile/` from
   `../native-design-system-import/assets/template-design-system/` (relative to this skill) when the matrix
   says so and it does not exist; then replace only `TODO(android)` markers with harvested content. Never a
   `TODO(shared)`, `TODO(ios)` or `TODO(macos)` section, never a filled one. The bootstrap writes the backlog and never
   applies it: that is `android-component-checker`'s Step 4, under user approval.
5. **Run the snapshot** from the repo root (after step 4, so it sees the backlog):
   `bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh`, then `scan-drift.sh` once.
6. **Generate the checker:** copy `assets/template-component-checker/SKILL.md.tpl` to
   `.claude/skills/android-component-checker/SKILL.md`, fill its few slots, check its Step 3 example names
   collide with nothing in the repo, confirm its pointers to the creator's "Quality rules" (§5.4) and
   Appendix A resolve. It copies no project fact and ships no script of its own.
7. **Codex:** keep a `.codex/skills` that already links `../.claude/skills`. Otherwise, if `.codex/` exists or
   `codex` is on PATH, `mkdir -p .codex && ln -sfn ../.claude/skills .codex/skills`.

Then **self-verify**: `bash <this skill>/evals/check.sh <repo root> --design-system yes|no` (`no` only when
the folder was neither found nor created; mechanical: no `{{` left, the machine text identical to the
template outside the slots, scripts executable, snapshot runs with non-zero counts and no absolute path,
drift scan format, negative triggers, no bootstrap vocabulary, provenance, citations, size, design-doc
markers), plus the judgement checklist in the generation guide section 7.

**Brief:** both skill paths; ANDROID_ROOT and the conventions tuned to; the design docs (created, filled
parts, skipped parts, harvest numbers, backlog size) with the backlog described as input to
`android-component-checker`; every `assumed` field, deferred decision and Finding; files written outside
`.claude/skills/`; the snapshot command.

---

## Output

```
<repo root>/
├── .claude/skills/
│   ├── android-screen-creator/
│   │   ├── SKILL.md                      machine + Appendix A
│   │   ├── scripts/config.sh             shared project facts (TAILOR lines)
│   │   ├── scripts/update-skill-context.sh   the snapshot
│   │   ├── scripts/scan-drift.sh         drift scan, used by both skills
│   │   └── assets/
│   │       ├── codebase-context.md       snapshot output
│   │       ├── ui-defaults.md            fallback values (verbatim)
│   │       ├── visual-defect-checklist.md    Compose render defects (verbatim)
│   │       ├── compose-rules.md          Compose craft rules, part of §5.4 (verbatim)
│   │       ├── gate2-plan.md             detailed Gate 2 format, render probe (verbatim)
│   │       └── gate4-checks.md           Gradle, render ladder, a11y check recipes (verbatim)
│   └── android-component-checker/
│       └── SKILL.md                      audit machine + Appendix A, no scripts
└── docs/design-system/mobile/            created only per the matrix; Android parts only
```

Left out on purpose, because they have no mobile meaning: the web skill's wireframe editor, its
headless-browser render harness and alignment probe (the render ladder uses screenshot tests and `adb`
instead), and its Next.js guides. The gate recipes are kept, as Compose-specific assets the creator reads
at the step that needs them.

## Where this sits

The order a repo usually meets these skills (none calls another):

1. `android-bootstrap` scaffolds the app.
2. `native-design-system-import`, when there are design references: it turns them into a Compose theme and
   fills the shared sections of `docs/design-system/mobile/` (`project-setup` runs it before the generators).
3. This skill generates `android-screen-creator` (build screens) and `android-component-checker` (audit),
   learning the theme step 2 wrote. `ios-screen-creator-bootstrap` is this machine for SwiftUI and fills only
   the iOS sections.

- **`android-bootstrap` is the expected upstream, not a prerequisite.** Its shape is the likely discovery
  result; follow what the repo actually has.
- **`feature-builder` and `spec-implementer`** check for `.claude/skills/android-screen-creator/SKILL.md`
  and dispatch it for `android` tasks in plan rounds ("GATE 1-2 only") and build rounds, passing the
  preceding backend task's API contract. The generated creator's §2.4 is written for exactly that.
- **Theme ownership is not here.** This skill harvests and documents; creating `ui/theme/` from a
  reference is `native-design-system-import`, and the Brief says so when the token source is `absent`. An
  import run after this skill needs no regeneration: the drift scan detects the new spacing tokens itself,
  and a Refresh re-measures the rest.
