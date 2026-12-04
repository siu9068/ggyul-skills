# Phase 0: Toolchain, pins, and what stays out

Measured on 2026-10-16 with Xcode 26.5 (17F42, Swift 6.3.2, iOS SDK 26.5), the iOS 26.5
simulator runtime, and XcodeGen 2.46.0 on macOS 26.6. Re-measured 2026-10-21 on Xcode 27.1
(27A9275, Swift 6.4, iOS SDK 27.1) with the iOS 27.0 and 27.1 runtimes and XcodeGen 2.46.0:
the full phase 4 ladder passes with the floors and settings below unchanged.

## Toolchain

| Tool | Floor | Why this floor |
|---|---|---|
| macOS | any that runs Xcode 26 | `xcodebuild` and the simulator exist only on macOS |
| Xcode | 26.0 | App Store uploads need the iOS 26 SDK since 2026-04-28; `swift-tools-version: 6.2` (`.defaultIsolation`) needs Xcode 26. Xcode 27.x works unchanged |
| XcodeGen | 2.46.0 | `syncedFolder` sources generate Xcode 16+ buildable folders (objectVersion 77), so new files never touch the project |
| iOS simulator runtime | any iOS 18+ | needed for `xcodebuild build` and `test`; `xcodebuild -downloadPlatform iOS` (about 8 GB) |

No Ruby, CocoaPods, Homebrew bundle or Node tooling is involved. `swift-format` ships inside
Xcode (`xcrun swift-format`, 6.3.0 in Xcode 26.5; in 27.1 `--version` prints `main`); nothing to install.

### `DEVELOPER_DIR`, not `xcode-select`

When `xcode-select -p` prints `/Library/Developer/CommandLineTools`, the CLT toolchain wins:

```
$ swift test                # CLT only
error: no such module 'Testing'
$ xcodebuild -version
xcode-select: error: tool 'xcodebuild' requires Xcode, but active developer directory
'/Library/Developer/CommandLineTools' is a command line tools instance
```

Switching globally needs `sudo xcode-select -s`. Exporting the env var for the session does
not, and it is what this skill does:

```bash
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
xcodebuild -version              # Xcode 26.5
xcodebuild -checkFirstLaunchStatus || echo 'first launch pending: ask before xcodebuild -runFirstLaunch'
```

All of this, the choice of Xcode included, applies only when `xcode-select -p` ends in
`CommandLineTools`. A working xcode-select already names an Xcode; that is the user's choice,
so export nothing and ask nothing. Only in the CommandLineTools case, with several Xcodes
installed (`ls -d /Applications/Xcode*.app`), ask which one; non-interactively, take
`/Applications/Xcode.app` if it is there, else the one with the highest `xcodebuild -version`,
and name it in the `Plan:` line (SKILL.md phase 0).

### Simulator runtime

```bash
xcrun simctl list runtimes            # what is installed; "== Runtimes ==" alone means nothing
```

Whether a runtime is usable is decided by testing.md's "usable runtime" probe, not by this
listing: an installed iOS 17 runtime shows here but cannot run an iOS 18 app, and the probe
treats it as none.

With no runtime, `xcodebuild build -destination 'generic/platform=iOS Simulator'` fails with
`iOS 26.5 is not installed. Please download and install the platform from Xcode > Settings >
Components.`, and `-sdk iphonesimulator` fails with `Found no destinations for the scheme`.
Neither is a project defect. Download only with the user's yes:

```bash
xcodebuild -downloadPlatform iOS      # about 8 GB, several minutes
```

## Swift settings

| Setting | Value | Where |
|---|---|---|
| `SWIFT_VERSION` | `6.0` | `project.yml` base. Xcode 26.5's own template still defaults to 5.0, which leaves strict concurrency off; spell it out. Xcode 27.1's iOS App template still inherits 5.0 from `Base_ProjectSettings` |
| `SWIFT_DEFAULT_ACTOR_ISOLATION` | `MainActor` | `project.yml` base (app + app tests), matching the Xcode 26 template |
| `SWIFT_APPROACHABLE_CONCURRENCY` | `YES` | same |
| `IPHONEOS_DEPLOYMENT_TARGET` | `18.0` | `project.yml` `options.deploymentTarget` |
| `swift-tools-version` | `6.2` | `Packages/Package.swift`; the UI target uses `.defaultIsolation(MainActor.self)` |

## Runtime libraries

None. The seed uses only Apple frameworks: SwiftUI, Observation, SwiftData, Foundation
(URLSession async/await). Dependency injection is plain initializer injection.

Key-value settings go in `UserDefaults` or `@AppStorage`. Both are built into the OS, so the
seed wires and seeds nothing for them.

## Deliberately not installed

Each has a house answer already; adding one "because it is standard" is how this scaffold
drifts:

| Package | Instead |
|---|---|
| Alamofire, Moya | `URLSession` async/await behind a protocol (`Core`) |
| swift-dependencies, Factory, Resolver | initializer injection; revisit when a graph gets deep |
| The Composable Architecture | `@Observable` models + SwiftUI |
| Core Data stack, GRDB, Realm | SwiftData: `@Model` types in `Core`, one `ModelContainer` in the app |
| SwiftLint | `xcrun swift-format lint --strict` (bundled, no install) |
| Tuist | XcodeGen (single binary, no account, slower release churn) |
| CocoaPods, Carthage | Swift Package Manager |
| Hand-written `.pbxproj` | `project.yml` + `xcodegen generate` |
| swift-openapi-generator | next step once `packages/contracts/openapi.json` exists (SKILL.md, Out of scope) |
| XCTest for unit tests | Swift Testing (`import Testing`); XCTest only for future UI tests |

## Gate

`xcodebuild -version` reports 26 or newer with `DEVELOPER_DIR` set, `xcodegen --version`
prints a version, and the simulator runtime question has an answer.
