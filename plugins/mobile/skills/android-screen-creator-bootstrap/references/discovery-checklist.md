# Discovery checklist: the Android project recipe

The catalog of what the generated `android-screen-creator` and `android-component-checker` need to know.
Fill one profile entry per field: the **value**, the **evidence** (`file:line`), and a **status**:

- `detected`: pinned from code with `file:line`. Not asked.
- `uncertain`: two or three real candidates in code, none clearly the convention. A B2 question with those
  candidates as options.
- `assumed`: no evidence (greenfield, or no such screen yet) **and** a real choice exists. A B2 question
  with [android-baseline.md](android-baseline.md)'s default first.
- `N/A`: does not apply and there is no fork (no form screen, single locale). Recorded as "none", never
  asked.

Read economically. The whole profile comes from: the B1 dry-run snapshot (below), the settings file and
version catalog, the module build files, **one representative screen read end to end**, and the
design-system folder listing. When config and code disagree, trust the code you read.

## The B1 dry-run snapshot

The template's snapshot script runs read-only against the target when pointed at it from outside:

```bash
OUT="${TMPDIR:-/tmp}/android-screen-creator-b1"; mkdir -p "$OUT"
SNAPSHOT_ROOT=<repo root> SNAPSHOT_OUT="$OUT/context.md" \
  bash <this skill>/assets/template/scripts/update-skill-context.sh
SNAPSHOT_ROOT=<repo root> bash <this skill>/assets/template/scripts/scan-drift.sh > "$OUT/drift.tsv"
```

It writes nothing into the target or into this skill. It gives stack and declared libraries, modules,
navigation keys versus registrations, composables with use counts, ViewModels and UiState types, the data
layer, the theme, per-file raw values, string locale gaps and the test toolkit. Detection is heuristic
(no `TAILOR` lines are set yet): when it names the wrong ANDROID_ROOT, re-run with `ANDROID_ROOT=<path>`.
Use it to decide what to read, then read the code; a snapshot line is a lead, the code is the evidence.

## Defects are not conventions: keep a Findings list

Reading a screen end to end turns up things that are wrong rather than conventional: a key with no
registration, a string missing from one locale, an icon with `contentDescription = ""`, a repository that
swallows every exception. None of the four statuses fits them. Keep a **Findings** list beside the
profile (what, `file:line`, which field it touches) and:

- **do not fix it**: the bootstrap edits no application code;
- **do not copy it**: record the convention the project intends, with a "do not copy" note;
- **report it** in the B3 Brief and at the end of the generated Appendix A, under its own heading.

If a defect blocks a decision (two screens disagree because one is broken), that is a B2 question that
says so plainly.

## How to pick the representative screen

One screen that goes from navigation key to rendered data, ideally with a ViewModel test. Prefer a recent,
medium one over the most elaborate. On an `android-bootstrap` repo the seed `status/` slice is the only
one, which is enough. Read every level of that ONE screen:

```
nav host (MainActivity or a nav graph file): the key and its registration
  entry composable: hiltViewModel, collectAsStateWithLifecycle, callbacks
    ViewModel: state exposure, UiState, error handling
      repository: interface + implementation
        API interface + DTOs
    body composable: layout, states, the theme roles it reads
      one leaf composable
  the ViewModel test: runner, dispatcher rule, fakes or mocks, Turbine
```

---

## 1. Scope and stack

| Field | Where to look |
|---|---|
| **ANDROID_ROOT** (learning scope) | the snapshot header; `settings.gradle.kts` at `.`, `apps/mobile/android`, `apps/*/android`. Two or more Android roots: settle it first (SKILL.md B1.1: ask, or `assumed` first candidate), then discover; never a silent pick |
| **Install root** | always the repo root (`git rev-parse --show-toplevel`, or the directory holding `pnpm-workspace.yaml` / `.git`). Never `ANDROID_ROOT/.claude` |
| Gradle modules | `settings.gradle.kts` `include(...)`; single `:app` or `core/*` + `feature/*` |
| Pins | `gradle/libs.versions.toml`: AGP, Kotlin, Compose BOM, material3 (BOM-managed or pinned), Navigation, Hilt, Retrofit, KSP. Record the majors: they decide which APIs the generated skill may name |
| Package / namespace | `namespace =` in the app module |
| JDK the build needs | reuse the confirmed JDK or read the project toolchain, `.java-version` and `compileOptions`. Resolve `JAVA_HOME` as in `android-bootstrap` |

## 2. Package layout and file naming

| Field | Where to look |
|---|---|
| By feature or by layer | `<pkg>/<feature>/` holding Api, Repository, Module, ViewModel, Screen (android-bootstrap) versus `ui/`, `data/`, `di/` at the top |
| Where a new feature's files go | the representative screen's folder |
| File naming | `XScreen.kt` holding entry, body and private preview together, or one composable per file |
| Feature-local composables | beside the screen, or a `components/` subfolder. **If the repo shows none, this is a B2 question**, not `N/A`: every new screen puts its leaves somewhere |

## 3. Navigation

| Field | Where to look |
|---|---|
| Library | Navigation 3 (`NavKey`, `NavDisplay`, `entryProvider`) versus Navigation Compose 2 (`NavHost`, `composable<T>`, `@Serializable` routes, `toRoute()`) versus none |
| Key style | `@Serializable data object X : NavKey`, `data class X(val id: String) : NavKey` |
| Where keys and registrations live | all in `MainActivity.kt`, or per-feature `EntryProviderScope` extensions / nav-graph builders |
| Arguments to the ViewModel | `SavedStateHandle`, Hilt assisted injection (`hiltViewModel<VM, VM.Factory>(key = id) { it.create(id) }`), or passed into a function |
| Navigation from a screen | callbacks on the entry composable (`onBack`, `onOpenDetail`) versus a navigator passed down |
| Start destination | the initial back stack key; how a screen behind login is reached |

## 4. Dependency injection

| Field | Where to look |
|---|---|
| Framework | Hilt (`@HiltAndroidApp`, `@HiltViewModel`), Koin, manual |
| Module per feature | `XModule.kt` beside the feature, or one `di/` package |
| Binding style | `@Provides` functions returning `NetworkXRepository(api)` versus `@Binds` |
| Shared infrastructure | `NetworkModule` providing one `Retrofit` |

## 5. ViewModel and UiState

| Field | Where to look |
|---|---|
| State exposure | `MutableStateFlow` + `asStateFlow()` driven by `load()`/`refresh()`, or `stateIn(viewModelScope, WhileSubscribed(5_000), Loading)` from upstream flows |
| UiState shape | `sealed interface XUiState` and its variant names (`Loading`/`Success`/`Error`, or domain ones like `Online`/`Offline`) |
| One-off events | state fields cleared by a call, or `Channel`/`SharedFlow` (a Finding against the house rule, recorded as what exists) |
| Error handling | which exceptions are expected (`IOException` = offline in android-bootstrap) and which crash |
| Dispatchers | injected or hardcoded |

## 6. Screen anatomy

| Field | Where to look |
|---|---|
| **Stateful/stateless naming** | android-bootstrap writes `XScreen` (stateful, gets the ViewModel) + `XContent` (stateless). The androidx guidance and Now in Android write `XRoute` + `XScreen`. Record the suffix pair **in use**; it fills `{{ENTRY_SUFFIX}}`/`{{BODY_SUFFIX}}` and `ENTRY_SUFFIX` in `config.sh`. Mixed usage is `uncertain` |
| Scaffold placement | in the body (android-bootstrap) or in a shared app shell |
| Previews | private, which annotations (`@Preview`, `@PreviewLightDark`, `@PreviewFontScale`, a custom multipreview), wrapped in which theme |

## 7. Networking and data layer

| Field | Where to look |
|---|---|
| HTTP client | Retrofit (3 in android-bootstrap) or Ktor |
| Serialization | kotlinx.serialization (`@Serializable` DTOs), Moshi, Gson |
| DTO location and naming | `OrderDto` beside the API interface, or a `model/` package; DTO used directly in UiState or mapped to a domain model |
| Repository pattern | `interface XRepository` + `NetworkXRepository`, the interface existing for test fakes |
| Base URL | `BuildConfig.API_BASE_URL` from root `.env` `API_PORT` (`http://10.0.2.2:<port>/` in debug) |
| Backend source | is `apps/api` in the repo? The generated skill reads a missing contract from there (contract input rule) |
| Auth | interceptor, token storage, or none (android-bootstrap seeds no auth) |

## 8. Theme and token source

Two questions, not one (details in [design-harvest.md](design-harvest.md)):

1. **Token source** `absent` / `detected-thin` / `detected`. A bare `MaterialTheme { }` with no project
   theme composable is `absent` (android-bootstrap's state). A `ui/theme/` with `Color.kt` primitives and
   no `colorScheme` mapping, or a scheme that leaves the roles the screens render (surface, onSurface,
   primary, outline, onSurfaceVariant) at Material defaults, is `detected-thin`. A project theme composable
   wrapping `MaterialTheme` with its own scheme, typography and shapes is `detected`.
2. **Applied design** `none` / `harvestable`: raw values shared by two or more files.

| Field | Where to look |
|---|---|
| Theme composable and folder | `fun XTheme(` in `ui/theme/` or `core/designsystem/theme/`; where it wraps the app |
| Extended tokens | `staticCompositionLocalOf` + an accessor object (`AppTheme.spacing`; `AppTheme.extendedColors` only when the brand has extra roles such as success, never as an empty class). Record exactly which exist: the generated skill may name only those |
| Button shape | does a wrapper pass `shape =`? material3 `Button` is a full pill whatever `MaterialTheme.shapes` says, so the brand button radius lives only in the wrapper |
| Dynamic color | `dynamicColor` default; brand colors lost on Android 12+ when it is on |
| Spacing tokens | present or not: decides the drift scan's `SPACING_TOKENS` |
| Fonts | `res/font/`, `FontFamily` in `Type.kt` |
| Icons | `material-icons-*` artifact (deprecated), an `AppIcons` object over vector drawables, `painterResource` |
| `docs/design-system/mobile/` | exists? which sections still hold `TODO(android)`, `TODO(shared)`, `TODO(ios)` |
| Web docs `docs/design-system/` | exists? Read-only input; never written by this skill |

## 9. Shared composables (core section)

| Field | Where to look |
|---|---|
| Design-system folder | `<pkg>/ui/component/` (single module), `core/designsystem/.../component/` (multi-module), or none yet |
| Prefix | `App` (`AppPrimaryButton`) or the house prefix in use |
| Inventory | name, path, use count (snapshot §4). "Used in 2+ places" is the promotion threshold, so the counts are load-bearing |
| Wrapped material3 functions | which `androidx.compose.material3.*` names the wrappers import: the design-system bypass map |
| Domain-aware shared UI | `core/ui` or a `ui/common/` package, or none. Whatever Appendix A will name goes into `SHARED_UI_DIRS_DEFAULT` |

## 10. Screen states, strings, accessibility

| Field | Where to look |
|---|---|
| Loading / empty / error idiom | the representative body's `when (state)` branches; a shared error or empty composable? |
| Snackbar host | in the body's Scaffold, or app level |
| Strings | `res/values/strings.xml`, `values-*/` locales; snapshot §9 lists keys missing per locale |
| Formatting | `java.time`, `NumberFormat`, a shared formatter |
| a11y in evidence | `contentDescription`, `semantics`, `heading()`, `minimumInteractiveComponentSize` |
| Forms (if any) | `TextField` state style (value + `onValueChange`, or `TextFieldState`), validation location, `KeyboardOptions` |

## 11. Tests, lint, verify (pull them, then run them)

| Field | Examples |
|---|---|
| Unit runner | JUnit 4 (`org.junit.Test`) or JUnit 5 |
| Coroutines | `runTest`, `Dispatchers.setMain(StandardTestDispatcher())` |
| Flow assertions | Turbine `test { awaitItem() }` |
| Doubles | hand-written fakes (`class FakeXRepository`; android-bootstrap's house rule: no MockK) or MockK/Mockito |
| Compose UI tests | `createComposeRule` under `src/androidTest` or Robolectric, targeting the stateless body |
| Screenshot tool | Roborazzi or Paparazzi, only if already present (decides render rung R1) |
| Lint and format | Spotless + ktlint (`.editorconfig` with the Composable naming key), detekt, compose-lints, Android lint |

**Run each verify command missing current evidence** from ANDROID_ROOT, with `JAVA_HOME` set (Gradle reads no shell state):

```bash
mkdir -p build && ./gradlew assembleDebug testDebugUnitTest lintDebug spotlessCheck --continue --rerun-tasks --no-daemon > build/b1-verify.log 2>&1; echo "rc=$?"
```

`--rerun-tasks` makes it measure
this tree rather than replay the build cache, so a Refresh re-measuring later gets the same answer;
`--no-daemon` leaves nothing running. Never `./gradlew --stop`: it kills every build sharing this
`GRADLE_USER_HOME`, a parallel one included. On a cold machine this downloads the Gradle distribution and
about 1 GB of dependencies into `~/.gradle`: in an interactive run, ask once unless this download was approved; in
a non-interactive run, run it and list it in the Brief. Never install a JDK or accept an SDK license to make
it pass. Record per command: command, pass/fail and test counts only (no device, no cache, no timing):

| command | declared | observed |
|---|---|---|
| `./gradlew assembleDebug` | yes (AGP) | `passes`, or the first error line |
| `./gradlew testDebugUnitTest` | yes | `passes: 2 tests, 0 failures` |
| `./gradlew spotlessCheck` | yes (plugin applied) | `fails: 3 files need formatting` |

The table is a measurement: date it in Appendix A and say to re-run rather than trust it. A command that
is declared but fails is a pre-existing blocker the Brief names; it stays in the chain.

## 12. Render reachability (answer by probing, never by booting)

| rung | condition to record |
|---|---|
| R1 | a screenshot-test task exists (Roborazzi `recordRoborazziDebug`, Paparazzi `recordPaparazziDebug`) |
| R2 | a device or an AVD exists (`emulator -list-avds`; `adb devices` only if an adb server already runs) and the new screen is reachable without credentials the agent lacks |
| R3 | the build passes; previews exist |
| R4 | the build cannot run here (no JDK, no SDK license, failing build) |

Do not boot an emulator during discovery: it is slow and holds the user's resources. **`adb devices` is
not read-only:** with no adb server running it starts one (a daemon on port 5037). Check first with
`lsof -nP -iTCP:5037 -sTCP:LISTEN >/dev/null 2>&1` (exit 0 means one runs); if none runs, use
`emulator -list-avds` alone, or stop the server you started (`adb kill-server`). `adb` and `emulator` are often not on PATH: they live in
`$ANDROID_HOME/platform-tools/` and `$ANDROID_HOME/emulator/` (`~/Library/Android/sdk` on macOS). Record
the rung today, the **read-only probe that voids it** (`emulator -list-avds`, `test -d $ANDROID_HOME`,
`ls <the screenshot task's config>`), and the rung reached once the condition clears.

## 13. House rules

`CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md` at the repo root and ANDROID_ROOT. Carry their rules into
Appendix A "Forbidden patterns" verbatim. For a rule that names a helper, grep for places the rule applies
but the helper cannot be used, and write both branches. A doc rule the code contradicts is a B2 question.

## 14. Paired conventions: what is registered in more than one place

The recurring failure is not a wrong convention but one filled in one place out of two or three: the
defect is an **absent** line, so build, lint and `git diff` all pass. For each row, record every place and
the test or tool that enforces it (or `none`). Mechanical probes (the dry-run snapshot covers the first
two):

| Row | Places | Probe |
|---|---|---|
| navigation key | key declaration + registration in the entry provider / nav graph | snapshot §3 "keys with no registration" |
| user-visible string | `values/strings.xml` + every `values-<locale>/strings.xml` | snapshot §9 "missing in" |
| repository | interface + implementation + DI binding + test fake | §7 repositories vs DI modules |
| theme color | `lightColorScheme` + `darkColorScheme` (+ extended light/dark) | read `Theme.kt` |
| shared composable | file + previews + `inventory.md` Android cell (when the docs exist) | `ds-no-preview` in the drift scan |
| API endpoint | Retrofit interface + DTOs, checked against the backend controller (`apps/api`) | read both. The controller column is read-only: the generated creator verifies it, never writes it (a missing route is a blocked question for the backend task) |

Rows with no real second place are dropped. Half-filled instances found here are **Findings**, never
rows. Greenfield: keep the rows the stack forces (key, string, repository) and mark them `assumed`.

---

## Greenfield fallback

No representative screen (an empty `:app`, or only the seed slice when the user wants different
conventions): detect the stack from config, take every other field from
[android-baseline.md](android-baseline.md), mark them `assumed`, and interview them at B2 with the
baseline's choice first. Appendix A then says the conventions are provisional until the first real
screen lands.
