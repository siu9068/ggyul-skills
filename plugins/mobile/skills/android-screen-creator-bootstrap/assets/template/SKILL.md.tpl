---
name: android-screen-creator
description: >-
  Build a new Android screen in this repository following its Kotlin + Jetpack Compose conventions
  (navigation key and entry, ViewModel and UiState, stateful entry and stateless body, Hilt, data
  layer, shared composables, theme tokens) through approval gates. Trigger on {{TRIGGER_PHRASES}}, or
  when "android-screen-creator" is mentioned. Works interactively or as a subagent of an orchestrator
  (plan round, build round, optional API contract input). Do NOT use for auditing or refactoring
  existing composables (that is the sibling android-component-checker), for backend or API server
  work, for iOS or web screens, or for editing skills.
---

**Immediate action: when this skill loads, before anything else run `bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh` from the repo root. Exploration, analysis and questions all start after it completes.**

# Android Screen Creator

Builds a new screen in **{{PROJECT_NAME}}** (Kotlin, Jetpack Compose, Gradle root `{{ANDROID_ROOT}}`)
following this project's conventions, through an approval-gated, reuse-first workflow.

## 0) Snapshot first, then read as little as possible

Reuse what exists with the least reading: broad exploration burns budget and rebuilds composables the
project already has. This overrides any "explore broadly" or "launch parallel agents" instruction.

1. Run the snapshot command above. It rewrites `./assets/codebase-context.md`, sections §1 (stack) to §10
   (scale): "context §N" always means a section of that file, a bare §N.N a section of this skill. The file
   is tracked, so its diff is expected: re-run it after the build and keep it with the change.
2. Read `./assets/codebase-context.md`. It replaces walking the tree.
3. Start Gate 1 from it.

**Forbidden until those three are done:** `find` or `ls` over the whole source root, repo-wide `grep -r`,
opening build files or the README to orient, explore agents, rebuilding the inventory by hand. Reads made
before this skill loaded are how you got here: do not redo them, and do not skip the snapshot for them.

**Exploration levels once Gate 1 starts:** L1 (always) the target feature folder plus the reuse candidates
the snapshot names. L2 (only when a Gate 1 decision cannot be made) one similar screen end to end: entry,
body, ViewModel, test. L3 (only for permissions, cross-screen state or derived data that stays ambiguous)
a narrow scan with a scoped question: path, pattern, return `file:line` plus one line.

**Sources of truth:** Appendix A (conventions), the theme code at {{THEME_PATH}}, `docs/design-system/mobile/`
when it exists (tokens, components, patterns, the coverage map `inventory.md`, the backlog `migration.md`),
and `./assets/`: `ui-defaults.md` (fallback values), `visual-defect-checklist.md` (renders broken, compiles
clean), `compose-rules.md`, `gate2-plan.md` and `gate4-checks.md`, each read at the step that names it.

## 1) Base policy

- **Reuse scan, two halves, both required.** UI roles: for each role the screen needs (list row, card,
  empty state, top bar, dialog, form field), check context §4 (shared), then context §5 (feature-local
  composables of OTHER features). A §5 match is a **promote** candidate, never a rebuild; a name on its
  "same name defined in more than one file" line is a duplicate already, so do not add a third.
  Behaviour: for each action (load, refresh, paginate, format a price or date, map a DTO, map an error),
  check context §6 and §7 and grep the one call that would implement it before writing your own. A helper
  with zero call sites is a candidate, not dead code.
- **Ambiguity:** if the purpose or data source is ambiguous, ask one question. If the caller wants "decide
  from code", read one similar screen (L2) instead.
- **Output diet:** Brief by default. The detailed Gate 2 only on request, on failure, or in a plan round. A
  non-interactive run's gate record is the Gate 4 report's "Decisions" and "Plan" sections (§6.1).
- **Stop exploring when** the same pattern is confirmed twice, the Gate 1 decisions are settled with 0 to 3
  questions, or more reading would not change the plan.

## 2) Gates and run modes

- **GATE 1 (decide):** snapshot, reuse scan, decisions, questions, approval.
- **GATE 2 (plan):** composable tree, files, signatures, build order, verification, approval.
- **GATE 3 (build):** leaf-first implementation, tests, verify chain.
- **GATE 4 (report):** verified results, Brief by default.

### 2.1 Before Gate 2 is approved

No file created or edited, no implementation code in the response, no Gradle task, no emulator, no
`adb install`. Reading and searching only. The one allowed write is the snapshot rewriting its own tracked
`./assets/codebase-context.md`.

### 2.2 Before Gate 3 is approved (hard block)

After printing the plan, nothing is written until an explicit "go / proceed / 진행해 / ㅇㅇ". Ending the plan
with "shall I build it?" is asking, not receiving approval. **Small delta** (3 files or fewer, no new
navigation key, no data contract): print Gate 1 and Gate 2 together, both in full, and take one approval.

### 2.3 When there is nobody to approve

| test | you are | do |
|---|---|---|
| a human can answer and the request did not pre-approve | **interactive** | print, stop, wait at each gate |
| nobody can answer (subagent, headless, cron) | **non-interactive** | take the recommended default for every open decision the code can settle and tag it `assumed`, continue without pausing; the record lives in the report (§6.1 "Decisions" and "Plan") |
| the request pre-approved ("바로 만들어줘", "no questions") | **pre-approved** | same as non-interactive |

Never skipped in any mode: the snapshot, the reuse scan, leaf-first order, Gate 4 verification. **Run modes
withhold approval; they never manufacture inputs.** Defaults cover what the code can settle (layout,
spacing, copy, state placement, file split). **External decisions are never defaulted:** the entry point
(which existing screen, tab or deep link opens it), the API contract (endpoints, field names, error codes),
permissions and auth, a database or storage schema. A missing one is a **blocked question** (§3 decision #3
says where a contract may legitimately come from): build what does not depend on it and name what is cut
off. A decision the caller passes in, whether the user's answer or an orchestrator's decision marked
`assumed (orchestrator)`, is an input, not a default. Use it as given and record it in Decisions with its
source. 'Never defaulted' forbids this skill from inventing the value; it does not forbid accepting one the
caller decided. Registration is never blocked by a missing entry point: the NavKey, its entry registration
and the DI wiring are still built, and the report says `registered, not reachable: <question>`.

### 2.4 Called by an orchestrator

Orchestrators (feature-builder, spec-implementer and the like) dispatch this skill in rounds. Recognise the
round from the prompt, whatever its language:

- **Plan round** ("GATE 1-2 only", "plan only, do not write files", "GATE 2까지만"): run Gates 1 and 2
  non-interactively, print the **detailed** Gate 2 (§4), then stop. No file is written.
- **Build round** (the prompt says Gates 1 and 2 are done and carries an approved plan): do not re-plan or
  re-ask. Run the snapshot, then start at Gate 3 from that plan. If the plan turns out wrong (a planned file
  already exists in another shape), build the closest thing that honours its intent and list the deviation
  in the report; never deviate silently.
- **Full round** (one prompt, already approved, straight through): non-interactive Gates 1 to 4.
- **API contract input** ("API contract from preceding task": `METHOD path`, request fields, response
  fields, auth, error codes): the Retrofit interface and DTOs are built to exactly that contract, field
  names and nullability included, typed by §5.4 "Data contract". It outranks anything inferred from code.

Every round's report ends with the §6.1 fields; in a plan round the "blocked questions" line is the one the
orchestrator reads first.

## 3) GATE 1: decide

**First: does the screen already exist?** Check context §3 (keys) and §5 (composables). If it does, this is
an **edit**: read it, state what is there, and answer these instead of the table below.

| # | Delta decision | Notes |
|---|---|---|
| D1 | What changes | the smallest file set and the one behaviour added or altered |
| D2 | What must NOT change | behaviours the touched code already provides; regressions are measured against these |
| D3 | Blast radius | every caller of what you touch (grep the symbol). A broken behaviour is fixed once at its root, in the shared function every caller routes through |
| D4 | Interaction with existing states | loading, error, refreshing, empty, mid-submit |
| D5 | Paired registration | every Appendix A "Paired conventions" row the delta touches, all places filled |

For a new screen, decide these, and ask only what code cannot settle (0 to 3 questions):

| # | Decision | Notes |
|---|---|---|
| 1 | **Purpose & audience** | what the user accomplishes; who can reach it. If the request asks for more than the purpose needs, offer the smaller screen in one line |
| 2a | **Registration (always)** | the key (args included), its entry registration (Appendix A "Navigation") and the DI wiring, built in every mode whatever the entry point. Navigation is a callback on the entry composable, never a navigator passed into the body |
| 2b | **Entry point (never defaulted)** | which existing screen, tab or deep link opens it, and so how back works (§2.3). Unknown: a blocked question, and the screen ships `registered, not reachable` |
| 3 | **Data contract** | endpoints, DTOs, error codes. Source in this order: the caller's API contract (§2.4); the backend code under `apps/api` if the repo has it (the controller and its DTO); an existing Retrofit interface in context §7. None of those: a **blocked question**, never an invented payload |
| 4 | **UiState shape** | one sealed interface, one variant per state from #7, and every error code the contract lists mapped to a variant (§5.4 "Data contract"). Appendix A "ViewModel and state" names this project's shape |
| 5 | **State placement** | ViewModel: screen data, loading, errors. Navigation arguments: on Navigation 3 the key reaches the ViewModel through Hilt assisted injection; on Navigation 2 through `SavedStateHandle` (`toRoute<Key>()`); context §3 "Style" says which this project uses. `SavedStateHandle` also holds what the ViewModel needs after process death. `rememberSaveable`: UI state that survives rotation (text input, selected tab). `remember`: transient |
| 6 | **Reuse decisions** | per UI role: reuse / promote / new (§5.4) |
| 7 | **Screen states** | which of loading, empty, error, offline, success, partial (refreshing with data) this screen has |
| 8 | **Tokens & layout** | theme roles used (color, type, shape, spacing), the scaffold (top bar, insets, IME behaviour, scroll container). If `docs/design-system/mobile/inventory.md` exists, read its Android cell per element: `filled` names what to reuse; `missing`/`partial` means build it only if this screen actually needs it |

### 3.1 Scope ledger (required whenever it is non-empty)

For every shared symbol the plan changes (a shared composable, the theme, a repository, a Hilt module), list
the other screens that call it (`grep -rln "<Symbol>" {{ANDROID_ROOT}}`). A purely added line (a new key and
entry in the nav host, a new string, a new `@Provides`) opens no row; an existing screen edited to host the
entry point (a new `onX` parameter) is a row set **in**. Default every other row **out**, then offer: 1) only
the named screen, 2) every affected screen, 3) pick. An `out` row promises that screen comes out unchanged; a
clean `git diff` of its own files is not evidence for a shared-code edit, so out rows render at the target's rung.

| screen | why reachable | default |
|---|---|---|
| ... | shares `<Symbol>` | out |

**Brief:** analysis (1 to 3 lines), the decisions (settled / open / `assumed`), blocked questions, the
ledger, "Shall I write the Gate 2 plan?"

## 4) GATE 2: plan

1. **Composable tree**, entry at the top, leaves at the bottom, each node `[reuse]` / `[promote]` / `[new]`:
   ```
   {{COMPONENT_TREE_EXAMPLE}}
   ```
2. **Files**, full paths, create or modify, including the nav host, the Hilt module and every `strings.xml`
   locale. A new dependency names the ladder rung it failed (§5.4).
3. **Signatures**: the key, the entry, the body (the UiState value, `onX` callbacks,
   `modifier: Modifier = Modifier`), the UiState, the ViewModel's public functions, repository and API
   functions, DTOs.
4. **Commonization**: one line per `[promote]` / `[new]` with its reason. A `[new]` without a reason means
   the inventory was not checked.
5. **Build order**: the §5.2 order.
6. **Test scenarios**, per Appendix A "Test convention", covering the states from decision #7 and every
   contract error code:
   {{TEST_SCENARIO_CHECKLIST}}
7. **Verification**: `{{VERIFY_SEQUENCE}}` from `{{ANDROID_ROOT}}`, plus the caller's done criterion.
8. **Render plan**: the rung this screen can reach, from Appendix A's render-reachability line re-checked
   with the read-only probe in `./assets/gate2-plan.md`. A cleared condition voids the recorded rung.
9. "Shall I proceed to Gate 3 with this plan?"

**Detailed Gate 2** (plan rounds, or on request): the format in `./assets/gate2-plan.md`, sections Decisions,
Composable tree, Files, Signatures, Build order, Verify plan, Blocked, so another agent builds without asking.

## 5) GATE 3: build, leaf-first

### 5.1 Why leaf-first

A stateless leaf takes plain values, so it previews and tests with no Hilt, no navigation and no network.
Starting at the nav host means nothing is checkable until everything exists. Split Gate 3 into per-level
todos, one in progress at a time.

### 5.2 Build order

{{BUILD_ORDER}}

Where Appendix A's test convention covers a level, write its test first (failing test, minimum
implementation, refactor). Do not exceed the project's real test bar.

Final step every time: `{{VERIFY_SEQUENCE}}` from `{{ANDROID_ROOT}}`, then the snapshot command again.

### 5.3 Run commands so the exit code survives

Run Gradle from `{{ANDROID_ROOT}}` as `mkdir -p build && ./gradlew <tasks> > build/gate3.log 2>&1; echo "rc=$?"`
and read the log tail on failure. Never run `./gradlew --stop`: it stops a parallel agent's build too.
`./assets/gate4-checks.md` has the rest ("Running Gradle") and, on any unexpected failure, root cause before
any fix ("When something fails").

### 5.4 Quality rules

**Screen anatomy.** The entry composable (`<Feature>{{ENTRY_SUFFIX}}`) is stateful: it gets the ViewModel
(`hiltViewModel()`), collects with `collectAsStateWithLifecycle()`, and passes plain values and callbacks
down. The body (`<Feature>{{BODY_SUFFIX}}`) is stateless: the UiState value, `onX` callbacks, `modifier`.
Only the entry touches the ViewModel; navigation leaves the screen as a callback parameter of the entry.
ViewModel arguments: on Navigation 3 the entry passes the key's fields through Hilt assisted injection
(`hiltViewModel<VM, VM.Factory>(key = id) { it.create(id) }`); on Navigation 2 the ViewModel reads them
from `SavedStateHandle`. Follow the one Appendix A "Navigation" records.

**ViewModel and state.** One public `StateFlow<XUiState>`. Derive it with
`stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), XUiState.Loading)` from upstream flows; a
private `MutableStateFlow` driven by explicit `load()`/`refresh()` calls is fine for request-shaped screens.
Follow whichever Appendix A records. A one-off message is state, never a `Channel` or `SharedFlow`: a
`@StringRes val userMessage: Int?` on the variant that shows it, cleared by a `userMessageShown()` call. The
ViewModel never builds a user-visible `String`; the body resolves it with `stringResource`.

**Data contract.** Every error code the contract lists is an expected state, mapped and tested. The ViewModel
maps what the repository throws, unless Appendix A "Data layer" records the project's own rule: `IOException`
to offline; an `HttpException` to its own variant when the screen shows that code differently, otherwise to
the error variant, which carries the code (`Error(code: Int?)`) so a test asserts it; a code the contract
does not list lands there too (a contract-first flow often hits 404 before the backend exists). Log only through a
logger Appendix A names, never `android.util.Log` in a ViewModel (JVM unit tests throw on it). Debug rethrow
is kept only for a decoding failure (`SerializationException`): rethrown when `BuildConfig.DEBUG`, the error
variant in release. A union field (`"PAID|SHIPPED"`) is a `String` mapped to an enum with an unknown fallback
(`UNKNOWN`), never a bare enum that throws on a value the backend adds later. A contract given as a JSON
example leaves types open: decode a number it leaves ambiguous as `Double` (money as `String` or `BigDecimal`
when the backend says so), mark nullability `assumed` non-null, and list each ambiguity as blocked in the
report.

**Data ownership.** The body branches on the UiState once (`when (uiState)`), and each branch passes non-null
values to its leaves (`orders: List<Order>`, never `List<Order>?`). A leaf re-checking loading or writing `?.`
on loaded data means the branch above is not doing its job.

**Commonization: reuse before you write.** Names differ; roles repeat.
- **Reuse:** an existing composable fits, or fits with one optional parameter added so existing call sites
  keep compiling. Open its file first: its parameters, defaults and `XxxDefaults` are things you will
  otherwise guess. A shared composable with a defect Appendix A lists is still the reuse target: fix it
  there once (a Gate 2 line item, its callers in the ledger), never shadow it.
- **Promote:** a feature-local composable is now needed by a **second feature**. Promotion is a move: move it
  in the same change and update both call sites, domain-unaware to {{SHARED_COMPONENT_PATH}}, domain-aware to
  the shared UI location Appendix A names. Add its previews. When `docs/design-system/mobile/` exists, add or
  update its `components.md` row (the new path in the Android column) and set its `inventory.md` Android
  cell's status; the cell carries the status only, the location lives in `components.md` and Notes.
- **New:** create it feature-local, in {{FEATURE_LOCAL_PATH}}. The shared folder is a one-way door: a
  single-caller component there absorbs every screen's needs; the second caller reveals the real abstraction.
- **Design-system bypass:** where a wrapper exists for a role, features call the wrapper, not raw material3:
  material3 `Button` draws the full pill whatever `MaterialTheme.shapes` says, so the brand radius exists only
  as the wrapper's `shape =`. Context §4 lists the wrapped names; `scan-drift.sh` reports a bypass.
- **Prop explosion:** more than about 8 parameters, or more than about 3 Boolean ones, is usually two
  composables under one name. Split by role or use a slot.

**Compose craft.** Composable API (parameter order, one modifier at the root, stateless, variants as
functions, leaf visibility, previews), insets and keyboard, accessibility, interaction states, effects and
file size: `./assets/compose-rules.md`, read before the first composable of Gate 3. Its floors hold in every
mode: 48dp targets, `contentDescription` real or `null` (never `""`), `heading()` on titles, `heightIn` not a
fixed height around text, `stringResource` not literals, a reusable leaf `internal` or public (context §5
cannot see a private one), previews private with `@PreviewLightDark` and `@PreviewFontScale`.

**The ladder before anything new: stop at the first rung that holds.**
1. Does it need to exist? Anything outside the Gate 1 purpose is skipped and said in one line.
2. Already in this codebase? Context §4, §5, §6, §7. A house composable beats everything below.
3. Does Compose or the platform do it? `LazyColumn` with `key` and `stickyHeader`, `PullToRefreshBox`,
   `ModalBottomSheet`, `SnackbarHost`, `DatePicker`, `SearchBar`, `AnimatedVisibility`, `rememberSaveable`,
   `ActivityResultContracts`, the share sheet, `NumberFormat`; `java.time` only if context §1 shows minSdk
   26+ or desugaring on (else lint fails `NewApi`). Native beats new, never a house component that exists.
4. Does an installed library do it? Context §1 "Declared libraries". A new dependency is a Gate 2 line item
   with a reason, approved by name, never a silent catalog edit. With nobody to approve (§2.3), take a route
   that needs none; failing that, a first-party toolchain or AndroidX addition (desugaring) goes in, `assumed`
   in the report's Decisions, and a third-party library is a blocked question.
5. Only then the minimum: the parameters this screen passes, no variant axes for callers that do not exist,
   no state the screen does not have.

**No unrequested structure.** No use-case class around one repository call, no mapper class for one field,
no base ViewModel, no `Result` wrapper the project does not already use, no new module for one screen, no
interface with one implementation unless a test fake needs it (Appendix A "Data layer").

**Deliberate shortcuts are marked.** A simplification with a known ceiling gets a comment naming the ceiling
and the trigger: `// ponytail: client-side filter, move to the API query when the list passes ~200 rows`.
The Gate 4 Brief lists each as `skipped: X, add when Y`; the markers are the ledger android-component-checker audits.
Never shortcut: validation at a trust boundary, error handling that prevents data loss, the accessibility
floors above, anything Gate 1 decided or the user named.

**Tokens.** Color from `MaterialTheme.colorScheme.*` (plus `AppTheme.extendedColors.*` only when Appendix A
says the theme defines extra roles such as success), text from `MaterialTheme.typography.*`, shapes from
`MaterialTheme.shapes.*`, spacing from the project's spacing tokens when they exist (Appendix A "Design
system & tokens" says which families are tokenized). In a feature file, `Color(0x...)`, `Color.Red`-style
constants, `fontSize = N.sp` and `RoundedCornerShape(N.dp)` are drift; raw `N.dp` is drift off the 4dp grid,
or at all once spacing tokens exist (`scan-drift.sh` decides both). A needed token that does not exist is
added to the theme and named in the report; with no project theme yet, use the closest Material role and
name the missing token (a theme is created deliberately, never as one screen's side effect).
Check a color's role and measured contrast before using it for text. Icons follow Appendix A; the
`Icons.Default`/`Filled`/`Outlined` artifact is deprecated.

**Every value has a source.** Each padding, gap, size, duration and text style comes from the order in
`./assets/ui-defaults.md` "Where a value comes from" (the project first, a platform component's own defaults
over a sibling screen's value, that file last). Leaving it is fine with a one-line reason in the plan or the
Brief; an unexplained deviation gets "fixed" back by the next reader.

**Paired conventions.** Fill every place of each Appendix A "Paired conventions" row this change touches, in
the same change. A key with no registration, a string in one locale: each compiles and none shows in a diff,
because the defect is an absent line. A place outside this app (a backend route) is verified, never written:
a missing or different route is a report line, and the caller's contract still wins.

**Coverage map.** When `docs/design-system/mobile/inventory.md` exists and this screen builds an element it
actually needs whose Android cell is `missing`/`partial`, set it in the same change: `partial` for a
feature-local or stock-control build, `filled` only once its `components.md` row exists (Promote above). Only
the Android column. Never build an element just to fill a row. The map covers `patterns.md` too: rewrite or
remove each `TODO(android)` line this screen answered (its empty and error rows, for instance).

**Mock strategy per level.** Never fake the level under test; fake only what it depends on.

{{LEVEL_MOCK_TABLE}}

## 6) GATE 4: report

### 6.0 Completion verification

Every reported item is an executed result: run after the last edit, output read, claim matching the output.
No output, no claim: a check not run is reported as "not run", never "pass". A fix made here puts the verify
chain back to "not run" until it runs again. The commands for each line are in `./assets/gate4-checks.md`.

- [ ] `{{VERIFY_SEQUENCE}}` run from `{{ANDROID_ROOT}}`, exit code and failures read from the log.
- [ ] The caller's done criterion (if any) run, and its result quoted.
- [ ] `scan-drift.sh` over every Kotlin file in the Gate 2 list, `# scanned` non-zero, each finding fixed or
      named (a finding on a line this change did not touch is named, not fixed, unless Gate 1 scoped it).
- [ ] `./assets/visual-defect-checklist.md` walked for what this screen contains.
- [ ] Rendered at the highest rung reachable, light, dark (or `no dark scheme (token source absent)`) and
      font scale 2.0 where the rung allows.
- [ ] Accessibility checked with a named method (targets, descriptions, headings, merged rows, 200% font).
- [ ] Every scope-ledger row accounted for: `in` rows verified, `out` rows rendered unchanged (at R3 or R4,
      reported as `out (unverified, no render)`).
- [ ] Every paired-convention row this change touched filled on all sides, named in the report.
- [ ] `inventory.md` Android cells set and `patterns.md` `TODO(android)` lines answered for what this screen built.
- [ ] `./assets/ui-defaults.md` final list walked; every deviation has its reason.
- [ ] **Appendix A caught up.** An `assumed` line this change made real (the first argument key, the first shared
      composable) is replaced by the cited convention, one line for one; never append parallel text, and a screen
      that only followed §5.4 adds nothing. Every `file:line` in Appendix A or the design docs that points into
      a file this change edited is re-opened and moved to that line's new number.

**The render ladder.** Climb as high as you can reach right now and **name the rung in the report**; the
Gate 2 rung is a start, not a ceiling. **R1** the project's screenshot tests: the pixels of each state,
repeatably. **R2** emulator or device: the real app, its insets and keyboard (real data only if the report
does not say `mock data`). **R3** compiles and previews exist: nothing about appearance. **R4** not built:
nothing. How to reach each, and what a screenshot must be compared with: `./assets/gate4-checks.md`.

### 6.1 Report (every field in every mode; Brief keeps each to one line where one holds it)

- **Decisions** and **Plan**, two headed sections under those names in any report language. Decisions: the
  Gate 1 brief, each decision `detected` (`file:line` or the caller's prompt) or `assumed: <why>`. Plan: the
  Gate 2 short form, the composable tree, the file list, the build order.
- **Files changed**: created / modified / deleted, full paths; files outside the feature folder with why.
- **Verify commands run** with an output summary (task results, test counts, lint errors), and whether the
  caller's **done criterion passed**.
- **Deviations from the plan**, or "none".
- **Commonization**: reused N, promoted M, new K, and where the new ones live.
- **Render rung** reached (R1 to R4), light / dark / font scale seen or not, `mock data` if it was.
- **Drift scan**: findings count after fixes, each remaining one named.
- **Accessibility**: the method used, the items checked, anything left.
- **Paired conventions touched**, with the places filled, or "none touched".
- **skipped:** one line per `ponytail:` marker (`skipped: X, add when Y`), or "nothing deferred".
- **Scope ledger outcome** per row; an `out` row that changed is a finding.
- **Tokens added**, **inventory cells** and **`patterns.md` lines** set, and Appendix A lines rewritten, if any.
- **Blocked questions**, with `registered, not reachable: <question>` when the entry point is one of them.
- **What was NOT verified**: one line naming what remains unproven, or "everything in scope was verified".

<!-- APPENDIX-A:START: project conventions. Rewrite every subsection from the confirmed conventions in
     this project's own vocabulary; delete a subsection only when the whole field is absent. -->

## Appendix A: {{PROJECT_NAME}} Android conventions

> The detailed source of truth for how screens are built here, kept in sync by Gate 4 "Appendix A caught up".
> {{RECIPE_PROVENANCE}}

### Folder layout & naming

```
{{FOLDER_LAYOUT}}
```

File naming: {{FILE_NAMING}}. Feature-local composables: {{FEATURE_LOCAL_PATH}}. Shared composables:
{{SHARED_COMPONENT_PATH}}.

### Screen anatomy

{{SCREEN_ANATOMY_RULES}}

### Navigation

{{NAVIGATION_RULES}}

### ViewModel and state

{{STATE_RULES}}

### Data layer and API

{{API_RULES}}

### Dependency injection

{{DI_RULES}}

### Component structure & commonization

{{COMPONENT_LOCATION_RULES}}

**Shared composable inventory:** context §4, never copied here. {{SHARED_COMPONENT_INVENTORY}}

### Design system & tokens

{{DESIGN_TOKEN_RULES}}

A token list here is a measurement: where it and context §8 disagree, context §8 is right.

### Paired conventions

{{PAIRED_CONVENTIONS}}

### Screen states

{{SCREEN_STATE_RULES}}

### Strings, accessibility, formatting

{{STRINGS_A11Y_RULES}}

### Test convention

{{TEST_CONVENTION_RULES}}

### Forbidden patterns / house rules

{{FORBIDDEN_PATTERNS}}

<!-- APPENDIX-A:END -->
