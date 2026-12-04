# Android baseline: greenfield defaults

Use this only for fields discovery could not pin from code. Each default is the recommended B2 option,
marked:

- **house-verified**: what `android-bootstrap` scaffolds and has built green (the citation names its
  reference file under `plugins/mobile/skills/android-bootstrap/references/`);
- **best-practice fill**: current androidx guidance, not yet proven in a house repo.

Quote which one you are offering at B2. In the generated Appendix A, write `assumed` plus the reason;
never cite this file or a reference path, because the target has neither.

On a repo `android-bootstrap` produced, most of these are **detected**, not assumed: the seed slice
demonstrates them. Read the code first; this file is for what the code does not show.

## Layout and build

| Field | Default | Mark |
|---|---|---|
| ANDROID_ROOT | `apps/mobile/android` in a monorepo (pnpm workspace or `apps/` present), `.` standalone | house-verified (SKILL.md layout table) |
| Modules | single `:app`; introduce `core/designsystem` + `core/ui` only when a second module appears | house-verified (dependencies.md "Deliberately not installed") |
| Package layout | by feature: `<pkg>/<feature>/` with `XApi.kt`, `XRepository.kt`, `XModule.kt`, `XViewModel.kt`, `XScreen.kt`; shared infrastructure in `<pkg>/di/` | house-verified (app.md phase 4) |
| File naming | `XScreen.kt` holds the stateful entry, the stateless body and a private preview | house-verified (app.md `StatusScreen.kt`) |
| Feature-local composables | colocated beside the screen in the feature folder | best-practice fill |
| Shared composables | `<pkg>/ui/component/`, prefix `App` | best-practice fill (the mobile set's theme convention) |

## Navigation, DI, state

| Field | Default | Mark |
|---|---|---|
| Navigation | Navigation 3: `@Serializable data object X : NavKey` in `MainActivity.kt`, `entry<X> { XScreen() }` in its `entryProvider`, ViewModel store decorator per entry | house-verified (app.md `MainActivity.kt`) |
| Navigation out of a screen | callbacks on the entry composable, wired in the `entry<X>` lambda | best-practice fill |
| ViewModel arguments | a `data class` key passed to Hilt assisted injection, `hiltViewModel<VM, VM.Factory>(key = id) { it.create(id) }` | best-practice fill |
| DI | Hilt on KSP; one `@Module @InstallIn(SingletonComponent::class) object XModule` per feature with `@Provides` for the API and the repository; one `Retrofit` in `di/NetworkModule` | house-verified (app.md `StatusModule`, `NetworkModule`) |
| State exposure | private `MutableStateFlow<XUiState>` + `asStateFlow()`, loaded in `init` and by `refresh()`; `stateIn(viewModelScope, WhileSubscribed(5_000), Loading)` when the source is a flow | house-verified for the first (app.md `StatusViewModel`), best-practice fill for the second |
| UiState | `sealed interface XUiState` with one variant per screen state | house-verified (app.md) |
| One-off events | state fields cleared by a call, never `Channel`/`SharedFlow` | best-practice fill |
| Entry / body | `XScreen` (stateful: `hiltViewModel()`, `collectAsStateWithLifecycle()`) calls `XContent(state, onX, modifier)` (stateless). The alternative pair `XRoute` + `XScreen` is offered second | house-verified (app.md `StatusScreen` + `StatusContent`) |

## Data layer

| Field | Default | Mark |
|---|---|---|
| HTTP | Retrofit 3 + `converter-kotlinx-serialization`, `Json { ignoreUnknownKeys = true }` | house-verified (dependencies.md, app.md) |
| DTOs | `@Serializable data class` beside the feature's API interface | best-practice fill |
| Repository | `interface XRepository` + `class NetworkXRepository(api)`; the interface exists so the ViewModel test can use a fake | house-verified (app.md) |
| Errors | `IOException` is an expected offline state; every error code an API contract lists is a UiState variant; anything else crashes in debug and maps to a generic error variant in release | house-verified for `IOException` (app.md `NetworkStatusRepository`), best-practice fill for the rest |
| Base URL | `BuildConfig.API_BASE_URL`; debug `http://10.0.2.2:<API_PORT>/` from the repo-root `.env`; endpoints are relative paths `api/v1/...` | house-verified (config-env.md) |

## Design system

| Field | Default | Mark |
|---|---|---|
| Token source | `absent`: bare `MaterialTheme { }` in `MainActivity.kt` | house-verified (app.md) |
| Theme location once created | `<pkg>/ui/theme/{Color,Type,Shape,Spacing,Theme}.kt`, `AppTheme(darkTheme, dynamicColor = false, content)`; `AppTheme.extendedColors` only when the brand has extra roles; created by `native-design-system-import`, never by a screen | best-practice fill (the mobile set's theme convention) |
| Button radius | through the shared wrapper's `shape =`; a raw material3 `Button` is a full pill regardless of `MaterialTheme.shapes` | best-practice fill (native-design-system-import's apply notes) |
| Spacing | 4dp grid, no tokens yet, so raw dp on the grid is allowed | best-practice fill |
| Icons | Material Symbols vector drawables behind an `AppIcons` object; no `material-icons-*` artifact | best-practice fill |

## Tests, lint, verify

| Field | Default | Mark |
|---|---|---|
| ViewModel tests | JUnit 4, `runTest`, `Dispatchers.setMain(StandardTestDispatcher())` in `@Before`, Turbine, hand-written fakes; `app/src/test/kotlin/<pkg>/<feature>/XViewModelTest.kt` | house-verified (app.md test) |
| Mocking library | none (no MockK) | house-verified (dependencies.md) |
| Compose UI tests | none yet; when added, target the stateless body | best-practice fill |
| Screenshot tests | none (AGP 9.5 screenshot test suites were alpha on 2026-10-16), so R1 is unavailable | house-verified (quality.md) |
| Format | Spotless + ktlint 1.8 with `ktlint_function_naming_ignore_when_annotated_with = Composable`; run `spotlessApply` before `spotlessCheck` | house-verified (scaffold.md, quality.md) |
| Verify chain | `./gradlew assembleDebug testDebugUnitTest lintDebug spotlessCheck --continue` from ANDROID_ROOT, `JAVA_HOME` set on every call, exit code from a log file | house-verified (quality.md) |
| Fast check | `./gradlew compileDebugKotlin` | best-practice fill |
| Lint warnings | `MissingApplicationIcon` expected; other warnings listed, never failing | house-verified (quality.md) |

## Strings and render

| Field | Default | Mark |
|---|---|---|
| Strings | `res/values/strings.xml` only (single locale) | house-verified (app.md) |
| Render rung | R2 when an emulator exists (debug build reaches the host API at `10.0.2.2`), otherwise R3 | best-practice fill |
