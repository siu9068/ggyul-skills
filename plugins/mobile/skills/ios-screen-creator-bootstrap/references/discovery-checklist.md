# Discovery checklist: the iOS project recipe

The catalog of what the generated `ios-screen-creator` and `ios-component-checker` need to know. Fill a
profile with one entry per field: the **value**, the **evidence** (`file:line`), and a **status**:

- `detected`: pinned from code with `file:line`. No question.
- `uncertain`: two or three plausible candidates in code, none clearly the convention. A B2 question
  whose options are those candidates.
- `assumed`: no evidence (greenfield, or no screen of that kind yet) **and** a real choice exists. A B2
  question with the baseline default ([ios-baseline.md](ios-baseline.md)) first.
- `N/A`: does not apply and nothing to decide (single locale: no locale parity). Record "none", never
  interview it.

Interview genuine forks, not absences. Read economically: the profile comes from the template snapshot
run into a temp file (SKILL.md B1.1 step 2; "snapshot section N" below means that file),
**one representative screen read end to end**, and a few mechanical greps. When config and
code disagree, trust the code you read.

## Defects are not conventions: keep a Findings list

Reading a screen end to end turns up things that are wrong rather than conventional: a test target the
scheme never runs, a `Color(red:)` that is invisible in dark mode, a client that swallows errors. Keep a
**Findings** list beside the profile (what, `file:line`, which field it touches). Do not fix it (the
bootstrap does not edit app code), do not copy it (record the convention the project intends and add a
"do not copy" note), and report it in the B3 Brief. A defect that blocks a recipe decision (two
navigation styles because a migration stopped halfway) becomes a B2 question that says the code is
ambiguous because it is broken.

## The representative screen

Pick one screen that goes from navigation to rendered data and, ideally, has a model test. Prefer a
recent list or detail screen over the most elaborate one. Read every level of that one screen:

```
App entry (@main, root view, where models and clients are created)
  navigation registration (Route case + navigationDestination, tab, or sheet)
    screen view            what it switches on, which states it draws
      model                @Observable? state enum? how it gets its client?
        client protocol    + Live implementation + the DTOs it decodes
      one leaf view        a presentational subview, and the style/component it uses
        its test           Swift Testing or XCTest, fake or mock, @MainActor?
```

Most fields below are filled from this one walk.

## 1. Project generator and layout

| Field | Where to look |
|---|---|
| iOS root | `apps/mobile/ios` (what `ios-bootstrap` makes in a monorepo) or `.`; otherwise a project with an iOS app target in `project.yml`, `Project.swift` or `*.xcodeproj`. Exclude Mac-only apps. **Several apps (two `.xcodeproj` / `project.yml` roots) is a B2 question**, never a silent pick |
| Generator | `project.yml` (XcodeGen), `Project.swift` + `Tuist/` (Tuist), or a plain `*.xcodeproj`. In a plain project, `PBXFileSystemSynchronizedRootGroup` in `project.pbxproj` means buildable folders (adding a file needs no project edit) |
| Project file in git? | `git check-ignore -q <name>.xcodeproj/project.pbxproj`: ignored means generated; anyone who edits sources must regenerate (`xcodegen generate`, `tuist generate`) |
| App target, test targets, schemes | `project.yml` `targets:` / `schemes:`, or `xcodebuild -list` |
| Bundle id | `PRODUCT_BUNDLE_IDENTIFIER` in `project.yml` or the project; the render recipe needs it |

## 2. Swift packages and targets

| Field | Where to look |
|---|---|
| Local packages | every `Package.swift` under the iOS root (skip `.build/`, `checkouts/`) |
| Targets and roles | each `.target` / `.testTarget`: name, dependencies, `swiftSettings`, `resources` |
| Platforms | `platforms:`; `.macOS(...)` present means `swift test` runs on the Mac host, and package code must compile for macOS (iOS-only API behind `#if os(iOS)`) |
| Remote packages | `.package(url:)`, `project.yml` `packages:` with `url:`, `Package.resolved`. These are the "installed dependency" rung of the ladder |

## 3. Module boundaries

| Field | Where to look |
|---|---|
| Who imports whom | `grep -rh '^import ' <target dir> \| sort \| uniq -c` per target. Feature targets importing each other is a Finding (or a recorded convention, if deliberate) |
| Foundation targets | the ones every feature may import (`Core`, `DesignSystem`, a shared `Models`) |
| How a new feature target is added | the places it registers: `Package.swift` target + product, the app target's dependency in `project.yml`, the scheme test list for its tests. This is a paired convention (section 16) |

## 4. Concurrency

| Field | Where to look |
|---|---|
| Language mode | `swift-tools-version` in each `Package.swift`; `SWIFT_VERSION` in the project |
| Default isolation | app: `SWIFT_DEFAULT_ACTOR_ISOLATION`; packages: `.defaultIsolation(MainActor.self)` per target. Record **per target**; Core is often deliberately nonisolated |
| Approachable concurrency | `SWIFT_APPROACHABLE_CONCURRENCY`, upcoming-feature flags in `swiftSettings` |
| Annotations in use | explicit `@MainActor`, `nonisolated`, `Sendable` on DTOs, `@unchecked Sendable` (the last is a Finding unless justified) |

## 5. Screen architecture

| Field | Where to look |
|---|---|
| Pattern | `@Observable` models (house default), MV (state in views, no models), TCA (`import ComposableArchitecture`, `Reducer`), legacy `ObservableObject`. A mix is `uncertain`, with the newest screen's pattern first |
| Model shape | `final class`, `private(set) var state`, nested `enum State` cases and naming (`loaded` vs `success`), async methods |
| Ownership | who creates the model (`@State` in App, a parent, a factory) and how children receive it (`let`, `@Bindable`, `@Environment`) |

## 6. Dependency injection

| Field | Where to look |
|---|---|
| Style | init injection of a protocol (`any XClient`, `Live*` + fakes, the house default); closure structs; `@Environment` with `@Entry` keys; swift-dependencies; Factory/Resolver |
| Where Live instances are built | the App entry, a composition root, or an environment default |

## 7. Navigation

| Field | Where to look |
|---|---|
| Stack style | `NavigationStack(path:)` with a `Route` enum and `navigationDestination(for:)` (exhaustive switch); an `@Observable` router holding the path; bare stacks per tab; UIKit coordinators. Snapshot section 3 lists them |
| Where destinations are registered | the file and line of the `navigationDestination` switch; App level or per feature |
| Presentations | `.sheet(item:)` vs `.sheet(isPresented:)`, `fullScreenCover`, `confirmationDialog` |
| Deep links | `onOpenURL`, URL types in `Info.plist` or `project.yml`. The render recipe can use one |

A bare stack with no Route enum (what `ios-bootstrap` seeds) is not a convention to copy forever; it is
`assumed` with the baseline's typed Route enum as the recommended B2 option.

## 8. Networking and data contract

| Field | Where to look |
|---|---|
| Client | URLSession async/await behind a protocol (house), Alamofire, generated OpenAPI client |
| Base URL | `AppConfig` reading `Info.plist` from xcconfig (house), hardcoded (a Finding) |
| Codable conventions | key strategy (`convertFromSnakeCase` or explicit `CodingKeys`), date strategy, where DTOs live (`Core`?) |
| Errors | a typed error enum, `LocalizedError`, how the model maps them to `failed(...)`, whether cancellation is ignored |
| Auth | header injection, token storage (Keychain), refresh; `N/A` when the backend has no auth yet |
| Backend in the repo | `apps/api` (or wherever); route prefix (`/api`); the generated skill reads it when no API contract is passed |

## 9. Design system: two questions, not one

1. **Is there a token source?** `absent` / `detected-thin` / `detected`.
   - `absent`: no Swift tokens and no asset-catalog colors beyond `AccentColor`; only system colors and
     literals. System colors alone are `absent`, not a design system.
   - `detected-thin`: some tokens exist but the core roles the screens render (background/surface,
     text, primary, separator) or the spacing scale have none, or there are primitives with no semantic
     layer. A short list alone is only a hint.
   - `detected`: Color + Font + Spacing (Radius optional) tokens the screens actually use, colors with
     dark appearances. `native-design-system-import` writes them into a `DesignSystem` package target
     (`Packages/Sources/DesignSystem/` with `Tokens.swift`, `Colors.swift`, `Typography.swift`,
     `Resources/Colors.xcassets`); detect what is there, never assume the path.
2. **Is there applied design worth harvesting?** `none` / `harvestable`: run
   [design-harvest.md](design-harvest.md). Two or more files sharing a raw value makes it harvestable.

| Field | Where to look |
|---|---|
| DS location | a `DesignSystem` target, a `*UI` target, a `Theme/` folder; snapshot section 4 |
| Component and style inventory | each shared `View`, `ButtonStyle`/`LabelStyle`/`ToggleStyle`, `ViewModifier`, `ds` member: file, one-line role, use count (the snapshot counts). Load-bearing: the generated skill's one promotion rule (template section 5.2) measures against these counts |
| Naming | type prefix (`DS`), member prefix (`.dsPrimary`), none |
| Colorsets | DesignSystem colors are colorsets read by name (`Color("Name", bundle: .module)`: `swift build` generates no asset symbols) behind `nonisolated` static members. Each colorset has a Dark appearance? |
| Accent wired | `AccentColor.colorset` **and** `ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME: AccentColor` in `project.yml` (XcodeGen does not set it). Snapshot section 8 prints both; a colorset with no setting is a Finding |
| Icons | SF Symbols, custom symbol assets, an icon enum |
| Docs | `docs/design-system/mobile/` present? Which sections still hold `TODO(ios)`, `TODO(android)`, `TODO(shared)` |
| Web design docs | `docs/design-system/` (web) present? It is an input for brand values, never written |

## 10. Screen states

How the representative screen draws loading (`ProgressView`, redacted placeholders), empty
(`ContentUnavailableView`, custom), failed (inline with retry, alert), and refresh (`.refreshable`).
Shared state views in DesignSystem? Where loading is gated (the screen, never re-checked in children)?

## 11. Accessibility and localization

| Field | Where to look |
|---|---|
| Strings | String Catalog (`*.xcstrings`: in the app or in a package, which then needs `bundle: .module`), `Localizable.strings`, or literals. Snapshot section 1 |
| Locales | `sourceLanguage` and the languages in the catalog, `knownRegions`. Single locale is `N/A` for parity |
| A11y in evidence | `accessibilityLabel` count, `.isHeader`, `.accessibilityElement(children:)`, icon-only buttons without labels (a Finding) |

## 12. Tests

| Field | Where to look |
|---|---|
| Framework | `import Testing` vs `import XCTest` counts (snapshot section 9) |
| Fakes | hand-written structs conforming to the client protocol (house), a mocking library |
| Isolation | each test target's default isolation (snapshot section 2 `settings`; an Xcode test target inherits the project's `SWIFT_DEFAULT_ACTOR_ISOLATION`) and what it asks of a test. A package `testTarget` with no `defaultIsolation` is nonisolated even when the target it tests is `MainActor`: every suite, test or file-scope helper in it that touches a `MainActor` type is `@MainActor` (the helper extension is the one that gets missed). Under a `MainActor` default an `XCTestCase` subclass does not compile (its initializers are nonisolated): that target sets `SWIFT_DEFAULT_ACTOR_ISOLATION: nonisolated` and marks its tests `@MainActor` |
| Snapshot tests | swift-snapshot-testing in manifests: only then is R1 available |
| UI tests | `XCUIApplication` targets |
| The bar | which levels the project actually tests. A project with model tests and no view tests sets that bar; the generated skill must not mandate more |

## 13. Lint and format

`.swift-format` (run as `xcrun swift-format lint --strict -r <paths>`, house), `.swiftlint.yml`, a
`Makefile`/`mise` task. Record the exact command with the explicit paths it lints, so `.build/` is never
linted.

## 14. Verify commands: reuse matching evidence and run missing checks

Pull the commands from the project (`Makefile`, CI, README), else from the house ladder
([ios-baseline.md](ios-baseline.md) "Full ladder"), then run missing checks with the selected `DEVELOPER_DIR`. Run build and test commands as
`<command> > <ios root>/.build/<step>.log 2>&1; echo "rc=$?"`, never piped. Record per command:

| command | declared | observed (date) |
|---|---|---|
| `xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests` | `Makefile:4` | pass |
| `(cd Packages && swift test)` | `.github/workflows/ios.yml:21` | pass, 3 tests |
| `xcodebuild ... -destination 'generic/platform=iOS Simulator' build` | none | fails: no iOS runtime installed |

**declared** is where the project itself states the command (`file:line` in a Makefile, CI config,
README or contributor doc), or `none` when it states none and the command comes from the house ladder.
**observed** is pass or fail plus the test counts, nothing else: no device model, runtime, Xcode version,
cache state or timing, so the same result on another machine reads the same. Counts come from where
`assets/template/assets/gate4-recipes.md` "Running a command" says: `swift test`'s log for package tests,
the xcresult for `xcodebuild test`, never its log's `Executed N tests`, which reads 0 for Swift Testing.

Rules:
- Appendix A carries the observed status, dated, with "re-run rather than trust" beside it.
- A failing command stays in the chain and is named as a pre-existing blocker; a chain that cannot
  close is better admitted than hidden.
- Do not install anything to make a command pass (xcodegen, a simulator runtime, packages): record it as
  a precondition. `xcodegen generate` writes the gitignored `.xcodeproj`, and builds write `.build/`:
  both are probe writes listed in the B2 recap.
- A Mac-host `swift build` / `swift test` compiles neither `#if os(iOS)` branches nor asset catalogs:
  it is a fast check, never the iOS proof. The simulator build is, whenever a runtime is installed.
- `xcodebuild test` needs a simulator: create one with the `RUNTIME` and `TYPE` selection of
  `assets/template/assets/gate4-recipes.md` "R2a" (an iPhone listed under an installed iOS runtime;
  `xcrun simctl list devicetypes` also lists types a runtime rejects, such as iPhone 6s Plus on iOS 26.5),
  boot it (`xcrun simctl bootstatus <udid> -b`), delete it afterwards. Remove a `-resultBundlePath`
  bundle before the run (`rm -rf <bundle> && xcodebuild ...`): `xcodebuild` exits 64 on an existing one,
  such as the one `ios-bootstrap` left. Never boot, shut down
  or reconfigure a device the run did not create: parallel runs share the machine. No runtime installed:
  run the reduced ladder (`swift test`,
  `swift build` for the simulator triple, a `swiftc -typecheck` of the app sources) and record the
  simulator rows as not run, with that reason.

## 15. Render reachability: answer by trying

The generated skill wants every screen seen before it is called done. Whether that is reachable is a
property of this repo and this machine:

- `xcrun simctl list runtimes`: any iOS runtime? `xcrun simctl help ui`: does this Xcode have the
  `appearance` and `content_size` options?
- Does the app reach a screen without a backend or login? Is there a URL scheme for deep links?
- Are there snapshot tests (R1)?
- Can a view render in a host `swift test` with `ImageRenderer` (it can whenever the package builds for
  macOS; it proves layout and dark mode, not Dynamic Type)?

Record the rung **today**, the **condition** behind it, the **read-only check that voids it**
(`xcrun simctl list runtimes | grep -q '^iOS'`), and the rung once the condition clears:

> Render: **R2b today** (`ImageRenderer`: leaf views and cards; a whole list screen is R3), no iOS
> runtime installed. Void this line when `xcrun simctl list runtimes | grep -q '^iOS'` succeeds: then
> R2a on the simulator, project `Acme.xcodeproj`, scheme `Acme`, app `Acme.app`, bundle id
> `com.acme.app`, reached from the Orders tab.

## 16. Paired conventions: what registers in more than one place

The recurring failure is not doing a convention wrong but filling one of its places. An absent
declaration passes the compiler, the linter, the tests and `git diff` at once. Map these mechanically:

```bash
# a) package test targets vs the scheme's test list (snapshot section 2 prints the misses)
# b) Route cases vs navigationDestination switch cases
grep -rn 'case ' <Route enum file>; grep -rn -A20 'navigationDestination(for:' <file>
# c) a new package target: Package.swift target + product, project.yml app dependency, scheme tests
# d) strings: untranslated entries in the catalog (Xcode writes it pretty-printed, so grep it directly;
#    a key with no entry at all for a locale shows only in Xcode's catalog editor)
grep -c '"state" : "new"' <Catalog>.xcstrings
# e) colorsets with no dark appearance
grep -L '"dark"' $(find <ios root> -name Contents.json -path '*.colorset/*')
# f) a feature added to the app: the App root wiring (tab, route) and its model's Live client
```

Two outputs, never mixed: the **registration rows** (convention, every place it registers by
`file:line`, the test that pins it or `none`) go to Appendix A "Paired conventions"; the **half-filled
instances** found go to Findings. Greenfield: keep only the rows the stack forces (new target, scheme
tests, Route plus destination) and tag them `assumed`.

## 17. House rules

`CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md` at the repo root and the iOS root: carry explicit rules into
Appendix A "Forbidden patterns". For a rule that names a specific helper, grep the places the rule
applies but the helper cannot be used, and write both branches. Record contradictions between docs and
code as B2 questions.

## Seed only, or no screen at all

Two cases, kept apart because their Appendix A provenance differs:

- **Seed only**: an `ios-bootstrap` seed is one real screen (`ServerStatusView` with its `@Observable`
  model, its `Live*` client in `Core`, a hand-written fake and a Swift Testing suite) in `AppFeature`,
  inside a bare `NavigationStack`, with no Route enum and no String Catalog, and a `DesignSystem` target
  only once a design-system import wrote one. Use it as the representative screen: its model shape, DI,
  client, fake and test style are `detected`, and so are the tokens of a `DesignSystem` target that
  exists. Everything no code shows (navigation, failed and empty states, DTO decoding, tokens or their
  use on a screen, localization) comes from [ios-baseline.md](ios-baseline.md), `assumed`.
- **No screen at all**: sections 1 to 4 from config (always possible), every other field `assumed` from
  the baseline.

Both are interviewed at B2 with the baseline first. Their provenance sentences are in the generation
guide's `{{RECIPE_PROVENANCE}}` row.
