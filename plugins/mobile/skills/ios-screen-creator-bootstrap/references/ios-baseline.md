# iOS baseline: the greenfield defaults

Used for every field no screen demonstrates: all of them when there is no screen at all, and on an
untouched `ios-bootstrap` seed everything its one screen does not show (discovery checklist "Seed only,
or no screen at all"). Every value here becomes an `assumed` B2 question with this default as the
recommended option, never a silent fill.

Each row says where the default comes from:

- **house**: what `ios-bootstrap` scaffolds, cited by its reference file at the sibling path
  `../ios-bootstrap/references/<file>` (relative to this skill's directory; same plugin). Measured there on
  Xcode 26.5. Open it to confirm a house claim during discovery.
- **fill**: current best practice (Swift 6.2, SwiftUI, iOS 18+ deployment, Xcode 26, Liquid Glass). Never
  present a fill as observed house convention.

These citations are for this bootstrap's own discovery and stay in the conversation. The generated
Appendix A writes `assumed` plus the reason, never a pointer into this file or into `ios-bootstrap`: the
target repo has neither.

## Project and modules

| Field | Default | Source |
|---|---|---|
| Generator | XcodeGen `project.yml`; the `.xcodeproj` is generated and gitignored; `syncedFolder` sources (buildable folders), so a new Swift file needs no project edit | house: `project.md` |
| iOS root | `apps/mobile/ios` in a monorepo, `.` standalone | house: `config-env.md` |
| App target | thin `App/`: entry point, `AppConfig`, assets; the composition root that builds `Live*` clients | house: `project.md` |
| Package | one local package `Packages/`: `Core` (networking, models, no default isolation), `AppFeature` (UI, `.defaultIsolation(MainActor.self)`), `AppFeatureTests`; `platforms: [.iOS(.v18), .macOS(.v15)]` so `swift test` runs on the host | house: `app.md` |
| A new screen goes | into `AppFeature`, beside the seed screen that already has its model and client there. A separate `<Area>Feature` target is a Gate 1 module-placement decision the user approves, never a default (it registers as a target + product in `Package.swift`, an app dependency and a scheme test target in `project.yml`, then `xcodegen generate`) | house direction ("add targets as features grow", `app.md`); when to split is a fill |
| Imports | features import `Core` (and `DesignSystem` once it exists), never each other; the app imports everything | fill |

## Concurrency

| Field | Default | Source |
|---|---|---|
| Language mode | `swift-tools-version: 6.2`, `SWIFT_VERSION` 6.0 | house: `dependencies.md` "Swift settings" |
| Isolation | app and UI targets `MainActor` by default; `Core` nonisolated, its types `Sendable` | house: `dependencies.md`, `app.md` |
| Approachable concurrency | `SWIFT_APPROACHABLE_CONCURRENCY = YES` | house: `project.md` |
| Async work | `.task` to load, `.refreshable` to refresh; on `CancellationError` a first load returns to `.idle` and a later one keeps its state; no `Task.detached` | `.task`/`.refreshable` house (`app.md` seed view); the rest fill |

## Screen architecture

| Field | Default | Source |
|---|---|---|
| Model | `@Observable public final class XModel` with nested `enum State: Equatable` (`idle`, `loading`, `loaded(...)`), `public private(set) var state`, async methods | house: `app.md` |
| Failed state | `failed(String)` for failures outside the contract, plus one case per error code the contract lists; the seed has none (its client returns `.unreachable`) | fill |
| Ownership | the owner holds the model in `@State`; children take `let` (re-render still works) or `@Bindable` | house: `app.md` |
| Display-only screens | plain view with `let` values, no model | fill |
| DI | init injection of `any XClient` (a `Sendable` protocol in `Core`), `Live*` struct implementation, hand-written fakes in tests | house: `app.md`, `dependencies.md` "Deliberately not installed" |

## Navigation

| Field | Default | Source |
|---|---|---|
| What the seed has | one bare `NavigationStack` in the App around the seed view | house: `project.md` |
| Recommended | typed `enum Route: Hashable` + `NavigationStack(path:)` + `navigationDestination(for: Route.self)` with an exhaustive switch, the path and the switch in the App; the enum in the package target of the screens that push it (`AppFeature` on the seed, a foundation target once several features push), since package code cannot import `App/`; destinations take ids, not models, and each destination view creates its own model in `@State` | fill |
| Presentations | `.sheet(item:)` with an `Identifiable` value | fill |

## Networking

| Field | Default | Source |
|---|---|---|
| Client | `URLSession` async/await behind a protocol in `Core`; no Alamofire | house: `app.md`, `dependencies.md` |
| Base URL | `AppConfig.apiBaseURL` from `Info.plist`, fed by `Config/*.xcconfig` and the root `.env` `API_PORT` | house: `project.md`, `config-env.md` |
| Backend routes | `/ping` outside the `/api` prefix; feature routes under `/api` in both house backends. A client path still comes from the contract, or the controller and its global prefix, verbatim: never prepend a prefix the code does not show | house: `app.md`; the verbatim rule is a fill |
| Codable | DTOs in `Core`: a response DTO `Decodable, Sendable` (a request body `Encodable`); property names match the JSON (house backends speak camelCase); explicit `CodingKeys` only where they differ; a union is an enum with an `unknown` case and a custom `init(from:)` | fill |

## Design system

| Field | Default | Source |
|---|---|---|
| Seed state | none: system colors (`.green`, `.red`) and literals only. Token source `absent` | house: `app.md` seed view |
| Where one goes | a `DesignSystem` target in `Packages/` (`.defaultIsolation(MainActor.self)`, `resources: [.process("Resources")]`): `Tokens.swift` (`enum Spacing`, `enum Radius`), `Colors.swift` (`Color.dsX` reading a colorset by name, `Color("X", bundle: .module)`, `nonisolated`), `Typography.swift` (`Font.dsX` with `relativeTo:`), `Resources/Colors.xcassets`; components in `Components/`, styles in `Styles/`; `ds` member prefix, `DS` type prefix only on a collision; an `AccentColor` colorset needs `ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME` in `project.yml` | fill: the layout `native-design-system-import` writes and the generated screen creator follows (created by the import or by the first screen that needs it, never by this bootstrap) |
| Docs | `docs/design-system/mobile/`, shared with Android: iOS parts are filled only while they hold a `TODO(ios)` marker, never a shared or Android part | fill: the folder `native-design-system-import` seeds (its `assets/template-design-system/`) |

## States, strings, accessibility

| Field | Default | Source |
|---|---|---|
| Loading | inline `ProgressView` | house: `app.md` seed |
| Empty | `ContentUnavailableView` | fill |
| Failed | inline message with a retry button | fill |
| Strings | literals in the seed; no String Catalog, so locale parity is `N/A` | house: `app.md` |
| When localizing | a String Catalog per package target with `Text("key", bundle: .module)`, or one in the app for app-target views | fill |
| A11y | 44pt targets, labelled icon buttons, `Button` not `onTapGesture`, combined rows, headers | fill |

## Tests and verification

| Field | Default | Source |
|---|---|---|
| Framework | Swift Testing (`import Testing`, `@Test`, `#expect`), `@MainActor` suites for MainActor models; XCTest only for UI tests | house: `testing.md`, `app.md` |
| Bar | model tests with a fake client; views are not unit-tested (previews instead) | house: the seed tests the model only |
| Snapshot tests | none (so R1 is unavailable until a project adds them) | house: `testing.md` (its ladder has no snapshot step) |
| Lint | `xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests` (with `.swift-format` pinning 4-space indent) | house: `testing.md`, `project.md` |
| Full ladder | lint; `(cd Packages && swift test)`; `xcodegen generate`; `xcodebuild ... -destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO build`; `xcodebuild test` on an iPhone this run creates, boots by UDID and deletes; counts read from the xcresult | house: `testing.md`, plus `swift test` (the package also lists macOS, which only a host run compiles) and a created device (`testing.md` boots one already there, which parallel runs must not touch) |
| Reduced ladder (no runtime) | lint; `(cd Packages && swift test)`; `swift build --sdk <sim sdk> --triple arm64-apple-ios18.0-simulator`; `swiftc -typecheck -parse-as-library` of `App/` | house: `testing.md` |
| Environment | `DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer` when `xcode-select -p` is CommandLineTools | house: `dependencies.md` |

## Default build order

The `{{BUILD_ORDER}}` fill for this layout, in the target's names:

```
   1. Core: DTOs (`Decodable, Sendable` for responses), the client protocol method, its `Live*` implementation, built to the API contract
   2. Leaf views and styles: feature-local, or DesignSystem when shared; each with a `#Preview` fed by fakes
   3. Model: `@Observable` with its `State` enum; Swift Testing tests against a fake client, written first
   4. Screen: switches on the model's state once; loading, empty, failed, loaded
   5. Registration, built even while the entry point is blocked: the Route case, its `navigationDestination` branch and the App-level `Live*` client, plus `Package.swift` / `project.yml` when a target was added (then `xcodegen generate`)
```
