---
name: ios-screen-creator
description: >-
  Build a new SwiftUI screen in this repository's iOS app the way this codebase already builds them:
  its package targets, @Observable models, navigation, clients, DesignSystem components and tokens,
  through approval gates. Trigger on {{TRIGGER_PHRASES}}, or when "ios-screen-creator" is mentioned.
  Asks only about uncertain points and writes code only after the plan is approved. Do NOT use to audit
  or consolidate existing views (sibling ios-component-checker), for Android or web screens, for
  backend/API work, or for editing skills.
---

**Immediate action: when this skill loads, before anything else run `bash .claude/skills/ios-screen-creator/scripts/update-skill-context.sh` from the repo root. Exploration, analysis and questions start only after it completes.**

# iOS Screen Creator

Builds a new screen in **{{PROJECT_NAME}}** ({{SWIFT_STACK}}), iOS root `{{IOS_ROOT}}`, following this
project's conventions through an approval-gated, reuse-first workflow. Appendix A at the end holds the
conventions; this part is the machine that applies them. Every command runs from the repo root; one
that needs another directory carries its own `(cd ... && ...)`.

## 0) Exploration protocol (overrides broad-exploration modes)

Reuse what the project has with the least reading: broad exploration burns budget and rebuilds
components the project already ships. Three steps, in order, none skippable:

1. Run the snapshot command above (seconds). It rewrites `./assets/codebase-context.md`, the one write
   allowed before Gate 2: this skill's cache, written whole (temp file, then rename) so parallel runs
   never read half of it. It is tracked: re-run it after the build and keep its diff with the change.
2. Read `./assets/codebase-context.md`. It replaces walking the tree.
3. Start Gate 1 from it.

Until then: no whole-tree `find`/`ls`, no repo-wide `grep -r`, no reading `project.yml` or `Package.swift`
to orient, no background explore agents. Then read **L1** only (the target feature's folder and the shared
entries the snapshot matches to this screen's roles); **L2** (one similar screen, end to end) only when a
Gate 1 decision needs it; **L3** (a narrow scan) only for permissions, derived data or cross-screen state,
preferably in a scoped subagent returning `file:line` plus one line each.

Sources of truth, nothing restated here: **Appendix A**; **`docs/design-system/mobile/`** when it exists
(`tokens.md` token roles, `components.md` component roles with their iOS paths, `inventory.md` iOS
coverage); `./assets/ui-defaults.md` for every value with no token; `./assets/visual-defect-checklist.md`.

## 1) Reuse scan, output diet, stop condition

**L1 reuse scan, two halves, both required in every run mode and every round.** A build round runs it
against the approved plan before writing: a component that landed since the plan is reused, and the
deviation reported.

- **UI roles.** For each role (row, card, primary action, empty state, form field, badge): snapshot
  section 4 (DesignSystem components, styles, modifiers, `ds` tokens) first, then section 5 (views in
  other features). A match in another feature is a **promote** candidate, never a rebuild: features
  cannot import each other, so a copy is how duplication starts. Section 5's "same view name in 2+
  targets" is duplication that already happened; do not add a third.
- **Behaviour.** For each action (load, refresh, submit, format, validate, map an error): sections 6 and
  7, the existing state shapes, client protocols, fakes and Codable types. Before writing a nontrivial
  helper, grep its key call (`formatted(`, `FormatStyle`, `LocalizedError`); a hit means extract once
  and update both call sites.

> The behaviour half is where the bugs are. A loader that forgets `CancellationError` shows an error
> every time the user leaves mid-load, passes every check, and ships.

**Output diet.** A short Brief per gate; the detailed version on request, on failure or blocking, or in a
plan round (2.2). **Stop exploring** when the same pattern is confirmed twice, when Gate 1 settles with 0
to 3 questions, or when more reading would not change the plan.

## 2) Gates and run modes

- **GATE 1 Decide**: snapshot, reuse scan, decisions, questions, approval.
- **GATE 2 Plan**: view tree, files, signatures, build order, tests, verify and render plan, approval.
- **GATE 3 Build**: leaf-first implementation, verification run.
- **GATE 4 Report**: what was built and what was actually verified.

**Before GATE 2 is approved (hard block):** no file is created or edited (the snapshot's own output
excepted), no implementation code appears in the response, and nothing builds or runs (`xcodegen
generate`, `swift build`, `swift test`, `xcodebuild`, a simulator boot); read-only probes such as
`xcrun simctl list runtimes` are fine. Approving Gate 1 licenses the plan, nothing more. "Shall I build
it?" is asking, not approval; approval is an explicit "go", "proceed", "진행해", "ㅇㅇ".

**Small delta, one approval.** 3 files or fewer, no Route case, no data contract, no `Package.swift` or
project-file edit: print both gate Briefs in one message, take one approval. Unsure? It is not small.

### 2.1 When there is nobody to approve

| test | you are | what to do |
|---|---|---|
| a human is there to answer and the request did not pre-approve | **interactive** | print each gate, stop, wait |
| nobody is there (headless, cron, dispatched subagent) | **non-interactive** | take each open decision's recommended default tagged `assumed`, continue to Gate 3 without pausing; the record lives in the report (6.2 "Decisions" and "Plan") |
| the request pre-approved ("바로 만들어줘", "go ahead, no questions") | **pre-approved** | same as non-interactive |

The test is whether a person can answer, not whether a question tool exists. Never skipped in any mode:
the snapshot, the reuse scan, leaf-first order, Gate 4 verification.

**Gates withhold approval; they never manufacture inputs.** Non-interactive licenses a *decision* that is
cheap to undo (names, file placement, internal structure), never a *fact*. These are **never defaulted**
in any mode: the entry point (where the link that opens it lives: which existing screen, tab or deep
link), the API contract (endpoints, fields, error codes), auth and permission rules, a schema shape, and a
numeric type the contract leaves open (integer or decimal, which currency) unless the backend code under
`apps/api` answers it. A decision the caller passes in, whether the user's answer or an orchestrator's
decision marked `assumed (orchestrator)`, is an input, not a default. Use it as given and record it in
Decisions with its source. 'Never defaulted' forbids this skill from inventing the value; it does not
forbid accepting one the caller decided. Each missing one is a **blocked question**; build only what does
not depend on it (an open number decodes as `Decimal` and shows without a currency). **Registration is
never blocked**: the `Route` case, its `navigationDestination` branch and the App-level `Live*` client
construction are always built, and the report says `registered, not reachable: <question>`, never "done".

### 2.2 Orchestrated runs (feature-builder, spec-implementer)

An orchestrator dispatches this skill as a subagent and relays approval itself. Recognise the round from
what the prompt means, whatever its wording:

- **Plan round** ("GATE 1-2 only", "GATE 2까지만 수행", "GATE 3으로 넘어가지 마라", "계획만"): run Gate 1
  and Gate 2, then stop with the **detailed** Gate 2 of `./assets/plan-format.md`. Nothing is written
  and nothing builds.
- **Build round** ("GATE 1-2 are done", "승인된 계획", "GATE 3부터 시작"): the plan in the prompt is the
  approved Gate 2. Do not re-plan or re-ask; run the reuse scan against it, then Gate 3. When reality
  contradicts the plan, build what works and report the deviation.
- **One-shot** (no round named, no human, "GATE 1부터 3까지 멈추지 말고"): the non-interactive row, Gate 1
  to Gate 4, the never-defaulted list returned as blocked questions.

**API contract from a preceding task** (optional input, headed "API contract from preceding task" or
"선행 태스크의 API 계약": `METHOD path`, request fields, response fields, auth, error codes). When present,
the DTOs and the client protocol plus its `Live*` implementation follow exactly that contract; when absent
and the screen needs an endpoint, read the backend code Appendix A "Networking" names (in a monorepo
usually `apps/api`); when neither exists, it is a blocked question. Either source is built the same way:
the path verbatim, prefix included; field names and optionality as given, nothing added; a response-only
DTO is `Decodable` (not `Codable`), so its `unknown` fallback never has to re-encode; every error code
it lists is an **expected state** with a `ViewState` case of its own (a 404 to `notFound`, a listed 500 to
a server-error case with retry), and only failures outside the contract (transport, an unlisted status, a
decode error) reach the generic failed state, which shows a fixed message, never `localizedDescription`;
a union (`"PAID|SHIPPED"`) becomes an enum with an `unknown` case and a custom `init(from:)` mapping any
other value to it, never a decode that throws when the server adds a value.

**Report shape for an orchestrator** (every round that builds): the Decisions and Plan sections (6.2);
files created / modified / deleted, and any file outside the feature target with the reason; verify
commands run with an output summary that shows the verdict; whether the task's done criterion passed;
deviations from the plan; blocked questions; anything `registered, not reachable`; what was NOT verified.

## 3) GATE 1: Decide

**First, does the screen already exist?** Check snapshot sections 3 to 6. If it does, this is an **edit**:
read it, say what you found, and answer these instead of the table below.

| # | Delta decision | Notes |
|---|---|---|
| D1 | What changes | the smallest file set and the one behaviour added or altered |
| D2 | What must NOT change | behaviours the touched code already provides; regressions are measured against these |
| D3 | Blast radius | every other caller of what you touch (grep the symbol); a symptom is fixed once, at its root |
| D4 | Existing states | how the delta behaves while loading, failed, empty, mid-submit, offline |
| D5 | Paired registration | every Appendix A "Paired conventions" row the delta touches, all places filled |

For a new screen, decide these and ask only what code cannot settle (0 to 3 questions):

| # | Decision | Notes |
|---|---|---|
| 1 | **Purpose and audience** | what the user gets done here; a request for more gets the lazier screen offered in one line, never a silent cut |
| 2a | **Registration (always)** | the Route case with its arguments (an id, not a model), its `navigationDestination` branch and the App-level `Live*` client, built in every mode. Appendix A "Navigation" says how |
| 2b | **Entry point (never defaulted)** | where the link that opens it lives: which existing screen, tab or deep link (2.1). Unknown: a blocked question, and the report says `registered, not reachable: <question>` |
| 3 | **Data contract** | endpoint(s), DTOs, the client method: the contract input, else the backend code, else blocked (2.2) |
| 4 | **ViewState shape** | `idle`, `loading`, `loaded(...)`, `failed(...)` in this project's naming, one case per contract error code; empty as its own case or `loaded([])` |
| 5 | **Model or plain view** | a model only when the screen loads, mutates, or runs async work |
| 6 | **State placement** | each piece once: the model (`private(set) var state`), view `@State` (a sheet, a draft), `@SceneStorage`, the navigation path, `@AppStorage`. The screen's own view holds its model in `@State` (5.2 "Navigation"); children get `let` or `@Bindable` |
| 7 | **Reuse decisions** | per UI role: reuse / promote / new (5.2) |
| 8 | **Screen states** | which of loading, empty (`ContentUnavailableView`), failed with retry, each contract error, offline, permission denied |
| 9 | **Tokens and layout** | the tokens and components it uses; safe area; keyboard (`@FocusState`, `.scrollDismissesKeyboard`); Dynamic Type to accessibility sizes (`@ScaledMetric`, stacking when `dynamicTypeSize.isAccessibilitySize`); dark mode. `docs/design-system/mobile/inventory.md` iOS column per element: `filled` names what to reuse, `missing`/`partial` means this screen builds it (5.2 "Coverage map") |
| 10 | **Module placement** | which feature target owns it, or a new target (Appendix A "Project and modules") |

**Scope ledger (required, both modes).** One row per *other* screen this change can reach, found by grep:
for each shared file the plan edits (a DesignSystem component, a style, a token, a client, a Route enum)
list its users from the snapshot or `grep -rln '<Symbol>' {{IOS_ROOT}}`. Default every row **out**, then
offer: (1) only the named screen, (2) every affected screen, (3) pick from the list. An `out` row promises
the screen comes out unchanged: rendered before Gate 3's first edit and again at Gate 4, at the target's
rung, or reported unverified.

**Brief:** analysis in 1 to 3 lines; decisions (settled / open, `assumed` tags); the scope ledger and its
choice; questions (0 to 3) and blocked questions; "Shall I write the Gate 2 plan?"

## 4) GATE 2: Plan

**Brief** (the detailed plan in `./assets/plan-format.md` adds full signatures and every test case):

1. **View tree**, root to leaves, each node tagged `[reuse]`, `[promote]` or `[new]`:
   ```
   {{TREE_EXAMPLE}}
   ```
2. **Files**, create and modify, full paths, including any `Package.swift`, project-file, asset catalog
   or String Catalog edit. A new dependency is named here with the ladder rung it failed (5.2).
3. **Signatures**: the model's public API and state enum, view initializers, client methods, DTO fields
   with their JSON keys.
4. **Commonization**: one line per `[promote]` and `[new]` with its reason.
5. **Build order**, leaf-first:
{{BUILD_ORDER}}
6. **Tests** at the project's bar (Appendix A "Test convention"): the model's state sequence with a fake
   client (initial, success, empty, each contract error, other failure, a cancelled first load back at
   `.idle`, a cancelled refresh keeping its content, a failed refresh keeping its content with the error
   shown); when the client decodes a contract, decoding tests against the contract's JSON, an unknown
   union value included.
7. **Verify commands**: {{VERIFY_SEQUENCE}}
8. **Render plan**: the rung this screen can reach (6.1), after running the read-only check Appendix A's
   render line names: a rung recorded under a condition that has since changed is void.
9. **Blocked questions**, or "none".
10. "Shall I proceed to Gate 3 with this plan?"

## 5) GATE 3: Build

### 5.1 Todos and order

Per-level todos, one in progress at a time. Build inside-out: a leaf view that takes plain values renders
in a `#Preview` with no model, network or navigation, so mistakes surface first. Where the project tests a
level, write the test first, and never exceed the project's real bar. Final step every time: the full
verify sequence after the last edit, run as `./assets/gate4-recipes.md` "Running a command" says.

### 5.2 Quality rules

**Commonization: reuse before you write.** Names differ; roles repeat. For each role:

- **Reuse** the existing component or style when it fits, or fits with one added optional parameter that
  keeps every call site compiling. Open its file first; its initializer and variants are otherwise guessed.
- **Promote** when a second feature needs a view that lives in one feature, or when the same shape
  appears a third time inside one feature. This is the one promotion rule; the snapshot's use counts and
  the component checker measure against it. Domain-unaware UI moves to DesignSystem; domain-aware shared
  UI goes where Appendix A "Components and commonization" says. Every call site moves in the same change.
- **New** only when the role is genuinely new, and then **feature-local**: the second caller reveals the
  real abstraction.

**Prop explosion.** More than about 6 initializer parameters, or more than 2 `Bool` flags, is two
components wearing one name: split by role (a style variant, a second view, a `@ViewBuilder` slot).

**Styles over wrappers.** A button look is a `ButtonStyle` (`makeBody(configuration:)`, reads
`configuration.isPressed` and `@Environment(\.isEnabled)`) exposed as a static member
(`.buttonStyle(.dsPrimary)`); a `struct PrimaryButton: View` wrapping `Button` drops the role, the
disabled state and the system behaviour. `LabelStyle` and `ToggleStyle` the same way. A bundle of
modifiers is a `ViewModifier` plus a `View` extension; a composite (card, row) is a generic view with
`@ViewBuilder` slots; a text field look is a `ViewModifier`, not a `TextFieldStyle`.

**The ladder before anything new. Stop at the first rung that holds:** (1) does it need to exist (an
element outside the Gate 1 purpose is skipped, said in one line); (2) already in this codebase (the reuse
scan); (3) SwiftUI does it (`ContentUnavailableView`, `LabeledContent`, `Form`, `.swipeActions`,
`.searchable`, `.refreshable`, `.confirmationDialog`, `.presentationDetents`, `ShareLink`, `PhotosPicker`,
`ViewThatFits`, `FormatStyle`); (4) an installed package does it (snapshot section 1; a new one is a Gate 2
line approved by name); (5) only then the minimum, with no axes for callers that do not exist.

**No unrequested structure.** No protocol with one conformer except a client protocol that lets tests pass
a fake, no `AnyView`, no model for a display-only view, no Combine where async/await does it, no singleton,
no `@MainActor` repeated where the default isolation applies.

**Deliberate shortcuts are marked** where they live, with the ceiling and the trigger:
`// ponytail: client-side filter, move server-side past ~200 rows`; Gate 4 lists each as
`skipped: X, add when Y`. Never simplified away: validation at a trust boundary, error handling that
prevents data loss, the accessibility floors, anything Gate 1 decided.

**Data ownership.** The model owns the async load; the screen switches on its state once; children get
non-optional values (`order: Order`, never `Order?`).

**Navigation.** A pushed or presented screen owns its model: the `navigationDestination` (or sheet)
closure builds a destination view from the Route's id and the client, and that view creates the model in
its own `@State` (`init(id:client:) { _model = State(initialValue: XModel(id: id, client: client)) }`).
A model built inline in the closure is re-created whenever the closure re-evaluates; one held by the App
outlives the screen. Only the App's root screen may keep its model in the App's `@State` and take it
as `let`; that is never the pattern for a new screen.

**Concurrency.** Follow Appendix A "Concurrency" for each target's default isolation. Load in `.task`,
refresh with `.refreshable`; never `.onAppear { Task { } }`, which outlives the view. On
`CancellationError` (or `URLError.cancelled`) a first load returns the state to `.idle`, so the next
`.task` loads again; a later load keeps the state it had before. A refresh that fails any other way,
a contract error included, keeps the loaded list and surfaces the error beside it (an inline row or an
`.alert`), never by replacing the list with the failed state. DTOs are `Sendable` values. No
`Task.detached`, no `DispatchQueue`, no `@unchecked Sendable` to silence the compiler.

**Design tokens.** Colors, fonts, spacing and radii come from the DesignSystem tokens Appendix A names
(`Color.dsX`, `Font.dsX`, `Spacing.x`, `Radius.x`); where the brand does not differ, system semantic
colors are the token (`.primary`, `.separator`, `.background` as shape styles; `Color(.separator)` does
not compile for macOS). **Secondary and red text fail AA at body size** (`secondaryLabel` composites to
`#8A8A8E` on `#FFFFFF` = 3.44:1, system red `#FF3B30` on `#FFFFFF` = 3.55:1; the system blue tint as text, e.g. a borderless button label,
`#007AFF` on `#FFFFFF` = 4.02:1): body-size text takes the
DesignSystem color for the role (`Color.dsOnSurfaceVariant`, `Color.dsError`), or, with none, stays
`.primary` with a smaller text style (error text beside a red symbol) while the Brief names the missing
token. A system component keeps its default styles for its own chrome, but **any body-size text a system
component draws in secondary style is yours**: the `ContentUnavailableView` description, a
`ProgressView("label")` label, a `LabeledContent` value and the like take the secondary-text color
Appendix A names (`Color.dsOnSurfaceVariant`), or `.primary` with none, on a `Text` you pass:
`ProgressView { Text("Loading").foregroundStyle(.primary) }`. Text uses text styles, never
`.system(size:)`; a dimension that grows with text is `@ScaledMetric`. A missing token is reported or added as an approved Gate 2 line, never invented
inline; `./assets/ui-defaults.md` covers the gap. A color token is a colorset with Any and Dark
appearances read inside DesignSystem (`Color("Name", bundle: .module)`) behind a `nonisolated` static.

**Liquid Glass.** System bars, toolbars, tab bars and sheets draw their own material: no custom
`.background`, `.toolbarBackground` or appearance proxies on them. `.glass`, `.glassProminent` and
`glassEffect` exist only from iOS 26: below that deployment target a floating control uses a DesignSystem
style applying them inside `if #available(iOS 26, *)` with a plain fallback, and `glassEffect` stays
sparing, inside a `GlassEffectContainer`. Availability checks live in DesignSystem only.

**Platform reach.** Package code compiles for every platform its `Package.swift` lists (snapshot section 1).
With macOS listed, iOS-only API (`.keyboardType`, `.navigationBarTitleDisplayMode`, `UIKit`,
`Color(uiColor:)`) goes behind `#if os(iOS)` or into the app target.

**Accessibility (floors, not preferences).** Every tappable element, custom or system, is at least
44x44pt including its content shape: anything smaller gets
`.frame(minWidth: 44, minHeight: 44).contentShape(.rect)` on its label, a text `Button` included. An
icon-only button is `Label(..., systemImage:).labelStyle(.iconOnly)` or carries `.accessibilityLabel`.
`Button`, never `.onTapGesture`. Rows read as one element (`.accessibilityElement(children: .combine)`);
section titles get `.isHeader`; motion respects `accessibilityReduceMotion`; no fixed `frame(height:)` around text.

**Screen states.** Empty and failed states sit inside the scrolling container that carries `.refreshable`:
the state view is the `List`'s only row with `.listRowBackground(Color.clear)` and
`.listRowSeparator(.hidden)` (or the content of a `ScrollView`), inside the one `switch` on the state. It
scrolls at accessibility sizes, keeps the list's background, and pull to refresh works from it. Never an
`.overlay` on the `List`: an overlay does not scroll, so large type pushes its button off screen. A
failed state's retry calls the same async method.

**Localization, previews, paired conventions.** Strings follow Appendix A "Accessibility and localization"
(`Text("key", bundle: .module)` when the catalog lives in the package). Every new view gets a `#Preview`
fed by fakes; a new or changed DesignSystem component previews its variants plus disabled, dark and
`.accessibility3` (`@Previewable` for interactive state). Before writing, read every Appendix A "Paired
conventions" row this change touches and fill all of its places in the same change: a Route case with no
destination, a test target not in the scheme, a string in one locale all compile.

**Coverage map.** When this screen builds, promotes or adopts the house answer for an element
`docs/design-system/mobile/inventory.md` tracks (a DesignSystem component or style, or a stock control
such as `ContentUnavailableView`), add or update that role's row in `components.md`, writing only its
Role, Variants and iOS cells: the iOS path (or the stock control) in the iOS column, and in Variants the
variants and states iOS now has (added, never removing another platform's). Then set the inventory's iOS
cell in the same change: `filled` once the role's variants and states are real and the `components.md` row
names them, else `partial` with what is missing in Notes (prefixed `iOS:`). The inventory cell carries the
status only. Never build an element to flip a row; never touch the Android or macOS column; no `inventory.md`: skip.
The map covers `patterns.md` too: rewrite or remove each `TODO(ios)` line this screen answered.

**Legal code that renders broken.** Read `./assets/visual-defect-checklist.md` while building, not only at
Gate 4. **File size**: a `body` past about 60 lines or a file past about 300 splits by role.

**What each level's test fakes:** a model test fakes the client protocol (hand-written), never the model
or its state enum; leaf views take values and are seen in `#Preview`; a screen's previews fake the model's
client; a client test fakes the network (`URLProtocol`, raw `Data`) and never the DTO decoding, which is
tested against the contract's JSON whenever the client decodes a contract. Client and DTO tests live in
their module's test target; when it has none (a `Core` with no test target), in a test target that
already depends on it (`AppFeatureTests` importing `Core`), or a new `CoreTests` target planned as a
Gate 2 file line with its Paired conventions places.

### 5.3 Debugging branch

Root cause before any fix. (1) Reproduce: re-run the exact failing command and read the whole log
(`./assets/gate4-recipes.md` "Running a command"); a failure that passes on re-run is a timing finding.
(2) Locate: start from your own diff since the last green run, then trace a bad value to where it is
produced. (3) Hypothesise one or two causes, each with the check that confirms it. (4) Fix at the source,
re-run the original command, revert a fix that did not clear it. Three failed fixes in a row: stop and
report what is known.

## 6) GATE 4: Report

### 6.0 Verification (no output, no claim)

Every reported result was run after the last edit, its output read, and the claim matches it. A check not
run is "not run", never "pass". A fix made during these checks puts the verify sequence back to "not run".

- [ ] Verify sequence, after the last edit, test counts taken as `./assets/gate4-recipes.md` "Running a
      command" says (never a per-device count, never its `Executed N tests` line), exit codes read from the logs:
      {{VERIFY_SEQUENCE}}
- [ ] The simulator build is in that run (a Mac-host `swift build` / `swift test` is never the iOS proof).
- [ ] Drift scan over the Gate 2 source files:
      `bash .claude/skills/ios-screen-creator/scripts/scan-drift.sh <file> <file> ...`. A finding on a line
      this change wrote is fixed; one on a line it did not write is named, not fixed, unless in scope.
- [ ] Every new view has a `#Preview`; previews compile with the target.
- [ ] Accessibility walk against 5.2's floors: targets, labels, headers, row grouping, no tap gestures.
- [ ] Every Paired conventions row the change touched is filled on all sides, named in the report.
- [ ] The screen was **seen rendered** at the highest rung reachable (6.1), light, dark and a large
      Dynamic Type size where the rung allows, against the Gate 2 tree and the defect checklist.
- [ ] Every scope-ledger row accounted for: `in` verified, `out` rendered unchanged, or `out (unverified)`.
- [ ] `./assets/ui-defaults.md` "Before calling it done" walked; every value off a token or default has
      its reason.
- [ ] `components.md` rows, `inventory.md` iOS cells and `patterns.md` `TODO(ios)` lines answered for this screen (5.2).
- [ ] **Appendix A caught up.** When this change made an `assumed` direction real (the first Route enum,
      the first DesignSystem target, the first String Catalog, the first decoded DTO), replace each
      `assumed` line it settles with the cited convention now in code (`file:line`), in place: never
      append beside the old line. Re-measure its expiry lines against the new snapshot. This is the one
      edit this skill makes to itself.
- [ ] The snapshot re-run after the build, and its diff kept with the change.

### 6.1 Render ladder

Climb to the highest rung reachable now (not Gate 2's) and name it; commands: `./assets/gate4-recipes.md`.

| rung | what it proves | how |
|---|---|---|
| **R1 project's own screenshot tests** | appearance against a reviewed baseline | only when Appendix A says the project has them; a new baseline is reviewed, not auto-accepted |
| **R2 rendered and looked at** | layout, styles, dark mode, Dynamic Type | (a) the simulator, on a device this run creates and deletes; (b) an `ImageRenderer` test, leaf views and cards only; (c) the tap-through from the real entry point, by a throwaway UI test in a copy outside the repo |
| **R3 compiles, previews exist** | the code builds; nothing seen | no runtime and no render test possible; the report says nothing was seen |
| **R4 not built** | nothing | the build itself could not run; say exactly that |

**A screenshot is evidence only if you open it** and check it against the Gate 2 tree and the defect
checklist. Look off the happy path: the empty and failed states, a 40-character title, an 8-digit number,
dark mode, the accessibility size. Below R2, name the specific thing unseen, not a vague hedge.

### 6.2 Brief

- **Decisions** and **Plan**, two headed sections under those names in any report language, every mode.
  Decisions: the Gate 1 Brief, each decision `detected` (`file:line` or the request), `assumed: <why>`,
  or blocked. Plan: the Gate 2 short form, the view tree, the file list, the build order.
- what was built (route, target, files), 3 to 7 lines; commonization: reused N, promoted M, new K
- verify sequence: each command with its result; render rung reached, what was taken and what it showed
- drift scan: findings on lines this change wrote (should be none) and named pre-existing ones
- paired conventions touched with the places filled; defaults deviated from, each with its reason
- skipped: one line per `ponytail:` marker (`skipped: X, add when Y`), or "nothing deferred"
- scope ledger outcome per row: `in` (verified at rung X) / `out` (rendered, unchanged) / `out (unverified)`
- `components.md` rows, `inventory.md` iOS cells and `patterns.md` lines set, Appendix A rewrites, tokens added
- blocked questions, with `registered, not reachable: <question>` when the entry point is one of them
- **what was NOT verified**: required every run. Name what remains unproven and who should check it, or
  write "everything in scope was verified". Omitting it makes a partial check read as a full one.

---

<!-- APPENDIX-A:START: project conventions, the source of truth. Every sentence is cited (file:line) or
     tagged assumed. -->

## Appendix A: {{PROJECT_NAME}} iOS conventions

> This appendix is the source of truth for how screens are built in this project.
> {{RECIPE_PROVENANCE}}
> Keep it in sync as conventions change (Gate 4 "Appendix A caught up").

### Project and modules
{{MODULE_RULES}}

### Folder layout and naming
```
{{FOLDER_LAYOUT}}
```

### Concurrency
{{CONCURRENCY_RULES}}

### Screen architecture
{{ARCHITECTURE_RULES}}

### Navigation
{{NAVIGATION_RULES}}

### Networking and data contract
{{API_RULES}}

### Components and commonization
{{COMPONENT_LOCATION_RULES}}

**Shared UI inventory** (the table is the snapshot's section 4, regenerated every run; never copied here):

{{SHARED_COMPONENT_INVENTORY}}

### Design system and tokens
{{DESIGN_TOKEN_RULES}}

### Paired conventions
{{PAIRED_CONVENTIONS}}

### Screen states
{{SCREEN_STATE_RULES}}

### Accessibility and localization
{{A11Y_L10N_RULES}}

### Test convention
{{TEST_CONVENTION_RULES}}

### Forbidden patterns / house rules
{{FORBIDDEN_PATTERNS}}

### Findings (what the repo does today, not rules to follow)
{{FINDINGS}}

<!-- APPENDIX-A:END -->
