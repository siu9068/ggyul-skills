# macOS baseline: the greenfield defaults

Used for every field no screen demonstrates: all of them when there is no screen at all, and on an
untouched `macos-bootstrap` seed everything its one screen does not show (discovery checklist "Seed only,
or no screen at all"). Every value here becomes an `assumed` B2 question with this default as the
recommended option, never a silent fill.

Each row says where the default comes from:

- **house**: what `macos-bootstrap` scaffolds, cited by its reference file at the sibling path
  `../macos-bootstrap/references/<file>` (relative to this skill's directory; same plugin). Its project
  files follow `ios-bootstrap`'s measured setup (Xcode 26.5); its reduced ladder was measured on
  2026-10-19 with the Command Line Tools for Swift 6.3.3. Open the file to confirm a house claim.
- **fill**: current best practice (Swift 6.2, SwiftUI, macOS 15+ deployment, Xcode 26). Never present a
  fill as observed house convention.
- **measured here**: run while writing this skill on macOS 26.6 with the Command Line Tools for Swift
  6.3.3, no Xcode, on 2026-10-19.

These citations are for this bootstrap's own discovery and stay in the conversation. The generated
Appendix A writes `assumed` plus the reason, never a pointer into this file or into `macos-bootstrap`: the
target repo has neither.

## Project and modules

| Field | Default | Source |
|---|---|---|
| Generator | XcodeGen `project.yml`; the `.xcodeproj` is generated and gitignored; `syncedFolder` sources (buildable folders), so a new Swift file needs no project edit | house: `project.md` |
| macOS root | `apps/desktop/macos` in a monorepo, `.` standalone | house: `config-env.md` (`sync-env.sh` repo root per layout) |
| App target | thin `App/`: entry point, `AppConfig`, assets; the composition root that builds `Live*` clients | house: `project.md` |
| Package | one local package `Packages/`: `Core` (networking, models, no default isolation), `AppFeature` (UI, `.defaultIsolation(MainActor.self)`, holds `SidebarItem` and `RootView`), `AppFeatureTests`; `platforms: [.macOS(.v15)]` only, so Mac API needs no `#if os(macOS)` guard | house: `app.md` |
| A new screen goes | into `AppFeature`, beside the seed screen and the sidebar it registers in. A separate `<Area>Feature` target is a Gate 1 module-placement decision the user approves, never a default (it registers as a target + product in `Package.swift`, an `AppFeature` dependency because `RootView` composes it, an app dependency and a scheme test target in `project.yml`, then `xcodegen generate`) | house direction (`app.md`); when to split is a fill |
| Imports | features import `Core` (and `DesignSystem` once it exists), never each other; `AppFeature` imports a feature only to compose it in `RootView` (it is the root target); the app imports everything | fill, shaped by the house `RootView` |

## Concurrency

| Field | Default | Source |
|---|---|---|
| Language mode | `swift-tools-version: 6.2`, `SWIFT_VERSION` 6.0 | house: `dependencies.md` "Swift settings" |
| Isolation | app and UI targets `MainActor` by default; `Core` nonisolated, its types `Sendable` | house: `dependencies.md`, `app.md` |
| Approachable concurrency | `SWIFT_APPROACHABLE_CONCURRENCY = YES` | house: `project.md` |
| Async work | `.task` to load; refresh is a toolbar button with `.keyboardShortcut("r")` calling the same method; on `CancellationError` a first load returns to `.idle` and a later one keeps its state; no `Task.detached` | `.task` and the Command-R toolbar refresh house (`app.md` seed view); the rest fill |

## Screen architecture

| Field | Default | Source |
|---|---|---|
| Model | `@Observable public final class XModel` with nested `enum State: Equatable` (`idle`, `loading`, `loaded(...)`), `public private(set) var state`, async methods | house: `app.md` |
| Failed state | `failed(String)` for failures outside the contract, plus one case per error code the contract lists; the seed has none (its client returns `.unreachable`) | fill |
| Ownership | the App holds the seed model in `@State` and passes it through `RootView`; a new screen's view owns its model in `@State`, built from the client its detail branch passes | house for the seed (`app.md`, `project.md`); the new-screen rule is a fill |
| Display-only screens | plain view with `let` values, no model | fill |
| DI | init injection of `any XClient` (a `Sendable` protocol in `Core`), `Live*` struct implementation, hand-written fakes in tests | house: `app.md`, `dependencies.md` "Deliberately not installed" |

## Navigation and scenes

| Field | Default | Source |
|---|---|---|
| What the seed has | one `WindowGroup` with `.defaultSize(width: 800, height: 500)` around `RootView`: a `NavigationSplitView` whose sidebar lists `SidebarItem.allCases` and whose detail switches on the selection, `case nil` showing `ContentUnavailableView` | house: `app.md`, `project.md` |
| A new top-level screen | a `SidebarItem` case (title, SF Symbol) plus its branch in `RootView`'s detail switch, no `default:` so the compiler points at every place | house: `app.md` (`SidebarItem` doc comment) |
| Drill-down | a `NavigationStack(path:)` inside the detail column with a typed `enum Route: Hashable` and `navigationDestination(for:)`, the enum in the package target of the screens that push it; destinations take ids, not models | fill |
| More scenes | a `Settings` scene, `.commands`, a `MenuBarExtra`, a second `WindowGroup(id:)`: added with the feature that needs them, never ahead | fill (the house seed has none of them) |
| Presentations | `.sheet(item:)` with an `Identifiable` value and a minimum frame; `.inspector` for side editing | fill |

## Networking

| Field | Default | Source |
|---|---|---|
| Client | `URLSession` async/await behind a protocol in `Core`; no Alamofire | house: `app.md`, `dependencies.md` |
| Base URL | `AppConfig.apiBaseURL` from `Info.plist`, fed by `Config/*.xcconfig` and the root `.env` `API_PORT` through `scripts/sync-env.sh` | house: `project.md`, `config-env.md` |
| Backend routes | `/ping` outside the `/api` prefix; feature routes under `/api` in both house backends. A client path still comes from the contract, or the controller and its global prefix, verbatim | house: `app.md`; the verbatim rule is a fill |
| Codable | DTOs in `Core`: a response DTO `Decodable, Sendable`; property names match the JSON (house backends speak camelCase); explicit `CodingKeys` only where they differ; a union is an enum with an `unknown` case and a custom `init(from:)` | fill |

## Sandbox

| Field | Default | Source |
|---|---|---|
| Entitlements | `Config/<App>.entitlements` with `com.apple.security.app-sandbox` and `com.apple.security.network.client`, wired by `CODE_SIGN_ENTITLEMENTS`; more only when a feature needs them | house: `project.md` |
| Signing | Debug signs to run locally (`CODE_SIGN_IDENTITY = -`), so the entitlements are real in every local build; never `CODE_SIGNING_ALLOWED=NO` | house: `project.md`, `testing.md` |

## Design system

| Field | Default | Source |
|---|---|---|
| Seed state | none: system colors (`.green`, `.red`, `.orange`) and literals only. Token source `absent`. The seed's status labels are colored text: system green `#34C759` on `#FFFFFF` measures 2.22:1 | house: `app.md` seed view; the ratio measured here |
| Where one goes | a `DesignSystem` target in `Packages/` (`.defaultIsolation(MainActor.self)`, `resources: [.process("Resources")]`): `Tokens.swift` (`enum Spacing`, `enum Radius`), `Colors.swift` (`Color.dsX` reading a colorset by name, `Color("X", bundle: .module)`, `nonisolated`), `Typography.swift` (`Font.dsX` with `relativeTo:`), `Resources/Colors.xcassets`; components in `Components/`, styles in `Styles/`; `ds` member prefix | fill: the iOS layout `native-design-system-import` writes, which its macOS support keeps file for file (created by the import or by the first screen that needs it, never by this bootstrap) |
| Record | the token source and the harvest live in the generated pair's own Appendix A (the screen creator's token line, the checker's design backlog). In `docs/design-system/mobile/` this skill and the pair write only the macOS coverage parts (`components.md` and `inventory.md` macOS columns, `patterns.md` macOS parts), each while its `TODO(macos)` line is there; `tokens.md` macOS value columns are `native-design-system-import`'s | fill: the iOS twin's split, mirrored |

## States, strings, accessibility, keyboard

| Field | Default | Source |
|---|---|---|
| Loading | inline `ProgressView` | house: `app.md` seed |
| Empty | `ContentUnavailableView` | house: `app.md` `RootView` nil selection |
| Failed | inline message with a retry button | fill |
| Refresh | toolbar `Button("Refresh", systemImage: "arrow.clockwise")` with `.keyboardShortcut("r")` and a `.help` tooltip, disabled while loading | house: `app.md` seed view |
| Strings | literals in the seed; no String Catalog, so locale parity is `N/A` | house: `app.md` |
| A11y and keyboard | labelled icon buttons with `.help`, `Button` not `onTapGesture`, a shortcut or menu command per primary action, combined rows, headers | fill |

## Tests and verification

| Field | Default | Source |
|---|---|---|
| Framework | Swift Testing (`import Testing`, `@Test`, `#expect`), `@MainActor` suites for MainActor models; XCTest only for UI tests | house: `testing.md`, `app.md` |
| Bar | model tests with a fake client; views are not unit-tested (previews instead) | house: the seed tests the model only |
| Previews | the seed has none. `#Preview` does not compile with the Command Line Tools alone (`plugin for module 'PreviewsMacros' not found`); a `PreviewProvider` struct does. Recommend `#Preview` when the team builds with Xcode, `PreviewProvider` when the reduced ladder is the team's real ladder | measured here |
| Snapshot tests | none (so R1 is unavailable until a project adds them) | house: `testing.md` (its ladder has no snapshot step) |
| Lint | `xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests` (with `.swift-format` pinning 4-space indent) | house: `testing.md`, `project.md` |
| Full ladder | lint; `(cd Packages && swift test)`; `xcodegen generate`; signed `xcodebuild ... -destination "platform=macOS,arch=$(uname -m)" -derivedDataPath .build/DerivedData build`; the entitlement check with `codesign -d --entitlements -`; `rm -rf .build/test.xcresult && xcodebuild ... test`; counts read from the xcresult (4 on the seed: 3 package, 1 app) | house: `testing.md` |
| Reduced ladder (no Xcode) | lint; `swift test` with the Command Line Tools' Testing flags; `swiftc -typecheck -parse-as-library ... -default-isolation MainActor` of `App/`; build, entitlement check and hosted test not run | house: `testing.md` |
| Environment | `DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer` when `xcode-select -p` is CommandLineTools and Xcode is installed | house: `dependencies.md` |

## Default build order

The `{{BUILD_ORDER}}` fill for this layout, in the target's names:

```
   1. Core: DTOs (`Decodable, Sendable` for responses), the client protocol method, its `Live*` implementation, built to the API contract
   2. Leaf views and styles: feature-local, or DesignSystem when shared; each with a preview fed by fakes
   3. Model: `@Observable` with its `State` enum; Swift Testing tests against a fake client, written first
   4. Screen: switches on the model's state once; loading, empty, failed, loaded; the toolbar refresh with Command-R outside the switch
   5. Registration, built even while the entry point is blocked: the `SidebarItem` case and its `RootView` detail branch (or the Route case and its destination), the App-level `Live*` client, any entitlement the feature needs, plus `Package.swift` / `project.yml` when a target was added (then `xcodegen generate`)
```
