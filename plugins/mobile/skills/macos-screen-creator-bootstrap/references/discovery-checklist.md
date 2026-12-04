# Discovery checklist: the macOS project recipe

The catalog of what the generated `macos-screen-creator` and `macos-component-checker` need to know. Fill a
profile with one entry per field: the **value**, the **evidence** (`file:line`), and a **status**:

- `detected`: pinned from code with `file:line`. No question.
- `uncertain`: two or three plausible candidates in code, none clearly the convention. A B2 question
  whose options are those candidates.
- `assumed`: no evidence (greenfield, or no screen of that kind yet) **and** a real choice exists. A B2
  question with the baseline default ([macos-baseline.md](macos-baseline.md)) first.
- `N/A`: does not apply and nothing to decide (single locale: no locale parity). Record "none", never
  interview it.

Interview genuine forks, not absences. Read economically: the profile comes from the template snapshot
run into a temp file (SKILL.md B1.1 step 2; "snapshot section N" below means that file),
**one representative screen read end to end**, and a few mechanical greps. When config and
code disagree, trust the code you read.

## Defects are not conventions: keep a Findings list

Reading a screen end to end turns up things that are wrong rather than conventional: a test target the
scheme never runs, a `Color(red:)` that is invisible in dark mode, a sidebar case a `default:` hides, an
API whose entitlement the file lacks, a refresh with no Command-R. Keep a **Findings** list beside the
profile (what, `file:line`, which field it touches). Do not fix it (the bootstrap does not edit app code),
do not copy it (record the convention the project intends and add a "do not copy" note), and report it in
the B3 Brief. A defect that blocks a recipe decision (two navigation styles because a migration stopped
halfway) becomes a B2 question that says the code is ambiguous because it is broken.

## The representative screen

Pick one screen that goes from navigation to rendered data and, ideally, has a model test. Prefer a
recent list or detail screen over the most elaborate one. Read every level of that one screen:

```
App entry (@main, scenes: WindowGroup, Settings, MenuBarExtra, .commands; where models and clients are created)
  navigation registration (sidebar enum case + RootView detail branch, or Route case + navigationDestination)
    screen view            what it switches on, which states it draws, where its toolbar and shortcuts sit
      model                @Observable? state enum? how it gets its client?
        client protocol    + Live implementation + the DTOs it decodes
      one leaf view        a presentational subview, and the style/component it uses
        its test           Swift Testing or XCTest, fake or mock, @MainActor?
```

Most fields below are filled from this one walk.

## 1. Project generator and layout

| Field | Where to look |
|---|---|
| macOS root | `apps/desktop/macos` (what `macos-bootstrap` makes in a monorepo) or `.`; otherwise a dir holding a `project.yml` whose app target says `platform: macOS`, a `Project.swift` with a macOS destination, or a `*.xcodeproj` with `SDKROOT = macosx`. Never `apps/mobile/ios`: that is the iOS app. **Several macOS apps is a B2 question**, never a silent pick |
| Generator | `project.yml` (XcodeGen), `Project.swift` + `Tuist/` (Tuist), or a plain `*.xcodeproj`. In a plain project, `PBXFileSystemSynchronizedRootGroup` in `project.pbxproj` means buildable folders |
| Project file in git? | `git check-ignore -q <name>.xcodeproj/project.pbxproj`: ignored means generated; anyone who edits sources must regenerate (`xcodegen generate`, `tuist generate`) |
| App target, test targets, schemes | `project.yml` `targets:` / `schemes:`, or `xcodebuild -list` |
| Bundle id, deployment target | `PRODUCT_BUNDLE_IDENTIFIER`; `options.deploymentTarget.macOS` or `MACOSX_DEPLOYMENT_TARGET` (snapshot section 1) |
| Multiplatform | a target or package that also lists iOS: Mac-only API then goes behind `#if os(macOS)`. A Mac Catalyst or "Designed for iPad" app is not this skill's shape: say so at B2 |

## 2. Swift packages and targets

| Field | Where to look |
|---|---|
| Local packages | every `Package.swift` under the macOS root (skip `.build/`, `checkouts/`) |
| Targets and roles | each `.target` / `.testTarget`: name, dependencies, `swiftSettings`, `resources` |
| Platforms | `platforms:`; `.macOS(...)` alone is the house shape |
| Remote packages | `.package(url:)`, `project.yml` `packages:` with `url:`, `Package.resolved`. These are the "installed dependency" rung of the ladder |

## 3. Module boundaries

| Field | Where to look |
|---|---|
| Who imports whom | `grep -rh '^import ' <target dir> \| sort \| uniq -c` per target. Feature targets importing each other is a Finding, except the root target whose `RootView` composes the sidebar (`AppFeature` in the house shape): it goes into `ROOT_TARGETS` |
| Foundation targets | the ones every feature may import (`Core`, `DesignSystem`, a shared `Models`) |
| How a new feature target is added | the places it registers: `Package.swift` target + product, the root target's dependency (it composes the sidebar), the app target's dependency in `project.yml`, the scheme test list for its tests. This is a paired convention (section 17) |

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
| Pattern | `@Observable` models (house default), MV (state in views, no models), TCA (`import ComposableArchitecture`), legacy `ObservableObject`. A mix is `uncertain`, with the newest screen's pattern first |
| Model shape | `final class`, `private(set) var state`, nested `enum State` cases and naming (`loaded` vs `success`), async methods |
| Ownership | who creates the model (`@State` in App, the destination view, a factory) and how children receive it (`let`, `@Bindable`, `@Environment`). A model built inline in a detail branch is a Finding |

## 6. Dependency injection

| Field | Where to look |
|---|---|
| Style | init injection of a protocol (`any XClient`, `Live*` + fakes, the house default); closure structs; `@Environment` with `@Entry` keys; swift-dependencies; Factory/Resolver |
| Where Live instances are built | the App entry, a composition root, or an environment default; how `RootView` receives them |

## 7. Navigation and scenes

| Field | Where to look |
|---|---|
| Window shape | `NavigationSplitView` with a sidebar enum (house), a `TabView`, a single pane. Snapshot section 3 lists the sidebar enum's cases and each detail switch's branches, and flags a case with no branch |
| Where a top-level screen registers | the sidebar enum's file and the detail switch's file and line; whether the switch ends in `default:` (a Finding: it lets a new case compile without a branch) |
| Drill-down | a `NavigationStack(path:)` inside the detail with a `Route` enum, `NavigationLink(value:)`, or none yet |
| Scenes | `WindowGroup` (with ids and `openWindow`), `Window`, `Settings`, `MenuBarExtra`, `.commands` (`CommandMenu`, `CommandGroup`, `SidebarCommands`); snapshot section 3. A window whose root is a `NavigationStack` is a Finding |
| Presentations | `.sheet(item:)` vs `.sheet(isPresented:)`, `.inspector`, `confirmationDialog` |
| Keyboard | `.keyboardShortcut` count and which actions have one; menu commands; whether refresh is on Command-R |
| Deep links | `onOpenURL`, URL types. The render recipe can use one |

A seed with one sidebar case and no drill-down is not a convention to copy forever for drill-down; the
`Route` direction is `assumed` with the baseline as the recommended B2 option.

## 8. Networking and data contract

| Field | Where to look |
|---|---|
| Client | URLSession async/await behind a protocol (house), Alamofire, generated OpenAPI client |
| Base URL | `AppConfig` reading `Info.plist` from xcconfig (house), hardcoded (a Finding) |
| Codable conventions | key strategy, date strategy, where DTOs live (`Core`?) |
| Errors | a typed error enum, `LocalizedError`, how the model maps them to `failed(...)`, whether cancellation is ignored |
| Auth | header injection, token storage (Keychain), refresh; `N/A` when the backend has no auth yet |
| Backend in the repo | `apps/api` (or wherever); route prefix (`/api`); the generated skill reads it when no API contract is passed |

## 9. App Sandbox and entitlements

| Field | Where to look |
|---|---|
| Entitlements file | snapshot section 10: the file, `CODE_SIGN_ENTITLEMENTS`, the keys granted |
| APIs that need one | the same section's table: each API in code, the entitlement it needs, granted or not. A `no` is a Finding (the app fails at runtime while `swift test` passes) |
| Signing for local builds | `CODE_SIGN_IDENTITY` in `Config/*.xcconfig`; a `CODE_SIGNING_ALLOWED=NO` in a script or CI file (section 10 prints it) is a Finding: such a build carries no entitlements |
| Hardened Runtime, distribution | `ENABLE_HARDENED_RUNTIME`, a release pipeline; record only, it is not a screen concern |

## 10. Design system: two questions, not one

1. **Is there a token source?** `absent` / `detected-thin` / `detected`.
   - `absent`: no Swift tokens and no asset-catalog colors beyond `AccentColor`; only system colors and
     literals. System colors alone are `absent`, not a design system.
   - `detected-thin`: some tokens exist but the core roles the screens render (background/surface,
     text, primary, separator) or the spacing scale have none, or there are primitives with no semantic
     layer.
   - `detected`: Color + Font + Spacing (Radius optional) tokens the screens actually use, colors with
     dark appearances. `native-design-system-import` writes them into a `DesignSystem` package target
     (`Packages/Sources/DesignSystem/` with `Tokens.swift`, `Colors.swift`, `Typography.swift`,
     `Resources/Colors.xcassets`, the same file names for macOS as for iOS); detect what is there, never
     assume the path.
2. **Is there applied design worth harvesting?** `none` / `harvestable`: run
   [design-harvest.md](design-harvest.md). Two or more files sharing a raw value makes it harvestable.

| Field | Where to look |
|---|---|
| DS location | a `DesignSystem` target, a `*UI` target, a `Theme/` folder; snapshot section 4 |
| Component and style inventory | each shared `View`, `ButtonStyle`/`LabelStyle`/`ToggleStyle`, `ViewModifier`, `ds` member: file, one-line role, use count (the snapshot counts). Load-bearing: the generated skill's one promotion rule (template section 5.2) measures against these counts |
| Naming | type prefix (`DS`), member prefix (`.dsPrimary`), none |
| Colorsets | DesignSystem colors are colorsets read by name (`Color("Name", bundle: .module)`) behind `nonisolated` static members. Each colorset has a Dark appearance? |
| Accent wired | `AccentColor.colorset` **and** `ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME: AccentColor` in `project.yml`. Snapshot section 8 prints both; a colorset with no setting is a Finding |
| Icons | SF Symbols, custom symbol assets, an icon enum |
| Shared docs | `docs/design-system/mobile/`: absent (B3 seeds it from the template) or present; whether `components.md`, `inventory.md` and `patterns.md` have a `macOS` column (a folder seeded before it gets the column added); which parts still hold `TODO(macos)` (`grep -n '^TODO(macos)' docs/design-system/mobile/*.md`). Only those macOS coverage parts are written, by this skill and the pair it generates. The web `docs/design-system/`: an input for brand values, **never written** |

## 11. Screen states

How the representative screen draws loading (`ProgressView`, redacted placeholders), empty
(`ContentUnavailableView`, custom), failed (inline with retry, alert), and refresh (the toolbar button and
its shortcut; `.refreshable` alone is a Finding). Where the toolbar sits relative to the state `switch`.

## 12. Accessibility, keyboard and localization

| Field | Where to look |
|---|---|
| Strings | String Catalog (`*.xcstrings`: in the app or in a package, which then needs `bundle: .module`), `Localizable.strings`, or literals. Snapshot section 1 |
| Locales | `sourceLanguage` and the languages in the catalog, `knownRegions`. Single locale is `N/A` for parity |
| A11y in evidence | `accessibilityLabel`, `.help` and `.keyboardShortcut` counts, `.isHeader`, icon-only buttons without a label or tooltip (a Finding) |

## 13. Tests

| Field | Where to look |
|---|---|
| Framework | `import Testing` vs `import XCTest` counts (snapshot section 9) |
| Fakes | hand-written structs conforming to the client protocol (house), a mocking library |
| Isolation | each test target's default isolation and what it asks of a test. A package `testTarget` with no `defaultIsolation` is nonisolated even when the target it tests is `MainActor`: every suite, test or file-scope helper in it that touches a `MainActor` type is `@MainActor`. Under a `MainActor` default an `XCTestCase` subclass does not compile: that target sets `SWIFT_DEFAULT_ACTOR_ISOLATION: nonisolated` and marks its tests `@MainActor` |
| Previews | `#Preview` vs `PreviewProvider` counts. `#Preview` needs Xcode's macro plugin (measured: the Command Line Tools alone fail with `plugin for module 'PreviewsMacros' not found`); record which the project uses and whether it must build without Xcode |
| Snapshot tests | swift-snapshot-testing in manifests: only then is R1 available |
| UI tests | `XCUIApplication` targets |
| The bar | which levels the project actually tests. A project with model tests and no view tests sets that bar; the generated skill must not mandate more |

## 14. Lint and format

`.swift-format` (run as `xcrun swift-format lint --strict -r <paths>`, house), `.swiftlint.yml`, a
`Makefile`/`mise` task. Record the exact command with the explicit paths it lints, so `.build/` is never
linted.

## 15. Verify commands: pull them, then run them once

Pull the commands from the project (`Makefile`, CI, README), else from the house ladder
([macos-baseline.md](macos-baseline.md) "Full ladder"), then run each one once with `DEVELOPER_DIR` set when
`xcode-select -p` points at CommandLineTools and Xcode is installed. Run build and test commands as
`<command> > <macOS root>/.build/<step>.log 2>&1; echo "rc=$?"`, never piped. Record per command:

| command | declared | observed (date) |
|---|---|---|
| `xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests` | `Makefile:4` | pass |
| `(cd Packages && swift test)` | `.github/workflows/macos.yml:21` | pass, 4 tests |
| `xcodebuild ... -destination "platform=macOS,arch=$(uname -m)" build` | none | not run: no Xcode installed |
| `codesign -d --entitlements - <app>` (the entitlement check) | none | not run: nothing built |

**declared** is where the project itself states the command (`file:line`), or `none` when the command
comes from the house ladder. **observed** is pass, fail or not run plus the test counts, nothing else: no
Mac model, macOS or Xcode version, cache state or timing, so the same result on another machine reads the
same. Counts come from where `assets/template/assets/gate4-recipes.md` "Running a command" says.

Rules:
- Appendix A carries the observed status, dated, with "re-run rather than trust" beside it.
- A failing command stays in the chain and is named as a pre-existing blocker; a chain that cannot
  close is better admitted than hidden.
- Do not install anything to make a command pass (Xcode, xcodegen, packages): record it as a
  precondition. `xcodegen generate` writes the gitignored `.xcodeproj`, and builds write `.build/`: both
  are probe writes listed in the B2 recap.
- The build is signed the way the project's Debug configuration says; never add `CODE_SIGNING_ALLOWED=NO`
  to make it pass, since that build has no entitlements. A signing failure is a precondition to report
  (often a `DEVELOPMENT_TEAM` in `Config/Local.xcconfig`).
- `swift test` runs unsandboxed and compiles no asset catalog: a fast check, never the proof of the app.
- No Xcode: run the reduced ladder of `gate4-recipes.md` "Without Xcode" (the Command Line Tools' Testing
  flags, the app typecheck) and record the build, the entitlement check and `xcodebuild test` as not run,
  with that reason. A project with `#Preview` does not build there at all: record that too.
- `xcodebuild test`: remove a `-resultBundlePath` bundle before the run (`xcodebuild` exits 64 on an
  existing one). It launches the app as the test host in the current user session and quits it.

## 16. Render reachability: answer by trying

The generated skill wants every screen seen before it is called done. Whether that is reachable is a
property of this repo and this machine:

- `xcodebuild -version` with `DEVELOPER_DIR` set: is there an Xcode to build the app? Without one the
  rung is R2b at best (`ImageRenderer` under `swift test`, leaf views and cards), and only when the package
  builds on the Command Line Tools (no `#Preview`).
- Does the app reach a screen without a backend or login? Which sidebar item opens it?
- Are there snapshot tests (R1)?
- The window capture of R2a needs the Screen Recording permission for the terminal; a UI test (R2c) may
  ask for the Accessibility permission. Record that the first run will ask; never grant it yourself.

Record the rung **today**, the **condition** behind it, the **read-only check that voids it**
(`xcodebuild -version` succeeding with `DEVELOPER_DIR` set), and the rung once the condition clears:

> Render: **R2b today** (`ImageRenderer` under `swift test`: leaf views and cards; a whole list screen is
> R3), no Xcode installed. Void this line when
> `DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer xcodebuild -version` succeeds: then R2a on the
> built app, project `AcmeDesk.xcodeproj`, scheme `AcmeDesk`, app `AcmeDesk.app`, bundle id
> `com.acme.desk`, reached from the Orders sidebar item.

## 17. Paired conventions: what registers in more than one place

The recurring failure is not doing a convention wrong but filling one of its places. An absent
declaration passes the compiler, the linter, the tests and `git diff` at once. Map these mechanically:

```bash
# a) package test targets vs the scheme's test list (snapshot section 2 prints the misses)
# b) sidebar enum cases vs the detail switch's branches (snapshot section 3 prints a case with none)
# c) Route cases vs navigationDestination switch cases, where drill-down exists
# d) APIs vs entitlements (snapshot section 10 prints a missing one)
# e) a new package target: Package.swift target + product, the root target's dependency,
#    project.yml app dependency, scheme tests
# f) strings: untranslated entries in the catalog
grep -c '"state" : "new"' <Catalog>.xcstrings
# g) colorsets with no dark appearance
grep -L '"dark"' $(find <macOS root> -name Contents.json -path '*.colorset/*')
# h) a primary action: its button, its shortcut or menu command
```

Two outputs, never mixed: the **registration rows** (convention, every place it registers by
`file:line`, the test that pins it or `none`) go to Appendix A "Paired conventions"; the **half-filled
instances** found go to Findings. Greenfield: keep only the rows the stack forces (new target, scheme
tests, sidebar case plus detail branch, entitlements) and tag them `assumed`.

## 18. House rules

`CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md` at the repo root and the macOS root: carry explicit rules into
Appendix A "Forbidden patterns". For a rule that names a specific helper, grep the places the rule
applies but the helper cannot be used, and write both branches. Record contradictions between docs and
code as B2 questions.

## Seed only, or no screen at all

Two cases, kept apart because their Appendix A provenance differs:

- **Seed only**: a `macos-bootstrap` seed is one real screen (`ServerStatusView` with its `@Observable`
  model, its `Live*` client in `Core`, a hand-written fake and a Swift Testing suite) in `AppFeature`,
  registered as `SidebarItem.serverStatus` with its `RootView` detail branch, refreshed by a toolbar
  button on Command-R, inside an App Sandbox with the network entitlement, with no Route enum, no String
  Catalog, no preview, and a `DesignSystem` target only once a design-system import wrote one. Use it as
  the representative screen: its model shape, DI, client, fake, test style, sidebar registration and
  refresh are `detected`, and so are the tokens of a `DesignSystem` target that exists. Everything no code
  shows (drill-down, failed and empty states, DTO decoding, tokens or their use on a screen, localization,
  the preview form) comes from [macos-baseline.md](macos-baseline.md), `assumed`.
- **No screen at all**: sections 1 to 4 from config (always possible), every other field `assumed` from
  the baseline.

Both are interviewed at B2 with the baseline first. Their provenance sentences are in the generation
guide's `{{RECIPE_PROVENANCE}}` row.
