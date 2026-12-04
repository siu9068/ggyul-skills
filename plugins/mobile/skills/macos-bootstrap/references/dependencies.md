# Phase 0: Toolchain, pins, and what stays out

The project files follow `ios-bootstrap`'s measured setup (Xcode 26.5, XcodeGen 2.46.0);
what differs for macOS is noted where it applies. The reduced ladder was measured on
2026-10-19 with Command Line Tools (Swift 6.3.3) on macOS 26.6, without Xcode.

## Toolchain

| Tool | Floor | Why this floor |
|---|---|---|
| macOS | 15 or newer to run the app | the deployment target; the toolchain itself needs whatever Xcode 26 needs |
| Xcode | 26.0 | `swift-tools-version: 6.2` (`.defaultIsolation`) needs Swift 6.2. Xcode 27.x works unchanged. Without Xcode only the reduced ladder runs |
| XcodeGen | 2.46.0 | `syncedFolder` sources generate Xcode 16+ buildable folders (objectVersion 77), so new files never touch the project. It runs without Xcode |

No simulator runtime: the Mac itself is the run and test destination. No Ruby, CocoaPods or
Node tooling is involved. `swift-format` ships with both Xcode and the Command Line Tools
(`xcrun swift-format`); nothing to install.

### `DEVELOPER_DIR`, not `xcode-select`

When `xcode-select -p` prints `/Library/Developer/CommandLineTools` but Xcode is installed,
the CLT toolchain still wins and `xcodebuild` refuses to run:

```
$ xcodebuild -version
xcode-select: error: tool 'xcodebuild' requires Xcode, but active developer directory
'/Library/Developer/CommandLineTools' is a command line tools instance
```

Switching globally needs `sudo xcode-select -s`. Exporting the env var for the session does
not, and it is what this skill does:

```bash
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
xcodebuild -version              # Xcode 26.x
xcodebuild -checkFirstLaunchStatus || echo 'first launch pending: ask before xcodebuild -runFirstLaunch'
```

If several Xcodes are installed (`ls -d /Applications/Xcode*.app`), ask which one. If none is
(`xcrun: error: missing DEVELOPER_DIR path` after the export), Xcode is absent, not
misconfigured: ask whether the user will install it (App Store or developer.apple.com, a
large download they start themselves) or accept the reduced ladder.

## Swift settings

| Setting | Value | Where |
|---|---|---|
| `SWIFT_VERSION` | `6.0` | `project.yml` base. Xcode's own template still defaults to 5.0, which leaves strict concurrency off; spell it out |
| `SWIFT_DEFAULT_ACTOR_ISOLATION` | `MainActor` | `project.yml` base (app + app tests), matching the Xcode 26 template |
| `SWIFT_APPROACHABLE_CONCURRENCY` | `YES` | same |
| `MACOSX_DEPLOYMENT_TARGET` | `15.0` | `project.yml` `options.deploymentTarget`; matches `.macOS(.v15)` in the package |
| `swift-tools-version` | `6.2` | `Packages/Package.swift`; the UI target uses `.defaultIsolation(MainActor.self)` |

## Runtime libraries

None. The seed uses only Apple frameworks: SwiftUI, Observation, Foundation (URLSession
async/await). Dependency injection is plain initializer injection.

## Deliberately not installed

Each has a house answer already; adding one "because it is standard" is how this scaffold
drifts:

| Package or setting | Instead |
|---|---|
| Alamofire, Moya | `URLSession` async/await behind a protocol (`Core`) |
| swift-dependencies, Factory, Resolver | initializer injection; revisit when a graph gets deep |
| The Composable Architecture | `@Observable` models + SwiftUI |
| SwiftLint | `xcrun swift-format lint --strict` (bundled, no install) |
| Tuist | XcodeGen (single binary, no account, slower release churn) |
| CocoaPods, Carthage | Swift Package Manager |
| Hand-written `.pbxproj` | `project.yml` + `xcodegen generate` |
| AppKit `NSApplicationDelegate` shell | SwiftUI `App` + scenes; add `@NSApplicationDelegateAdaptor` only when a feature needs a delegate callback |
| Sparkle (auto-update) | a release-time decision for Developer ID distribution; the Mac App Store updates on its own |
| Hardened Runtime, extra entitlements | release signing and the feature that needs them (`references/project.md`) |
| swift-openapi-generator | next step once `packages/contracts/openapi.json` exists (SKILL.md, Out of scope) |
| XCTest for unit tests | Swift Testing (`import Testing`); XCTest only for future UI tests |

## Gate

`xcodegen --version` prints a version, and either `xcodebuild -version` reports 26 or newer
with `DEVELOPER_DIR` set, or the user chose the reduced ladder.
