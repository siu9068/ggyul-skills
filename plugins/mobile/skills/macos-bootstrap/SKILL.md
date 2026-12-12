---
name: macos-bootstrap
description: >-
  Scaffolds a native macOS app (Swift 6, SwiftUI, XcodeGen) from zero, standalone or apps/desktop/macos in a monorepo. Not for iOS.
  House convention: XcodeGen `project.yml` (no committed .xcodeproj), macOS 15+, a sidebar
  NavigationSplitView window, App Sandbox with the outgoing-network entitlement (without it a
  sandboxed app cannot reach even localhost), a local Swift package, Swift Testing, API URL from
  the root `.env`, a /ping seed. Use when the user wants to start, set up or scaffold a
  new Mac app: "맥 앱 세팅해줘", "맥북용 프로그램 만들어줘", "macOS 앱 프로젝트 만들어줘",
  "apps/desktop/macos 만들어줘", "모노레포에 맥 앱 추가해줘", "SwiftUI로 데스크톱 앱 시작하고 싶어",
  "bootstrap a macOS app", "scaffold a Mac SwiftUI app". Do NOT use for: an iPhone or iPad app,
  or an iOS app that should also run on Mac (ios-bootstrap), a whole project or two or more
  bootstrap legs at once (toolkit:project-setup), screens for an existing Mac app
  (macos-screen-creator-bootstrap), its theme (native-design-system-import) or release
  (macos-release), Catalyst, Electron, Tauri.
---

# macOS Bootstrap (Swift 6, SwiftUI, XcodeGen)

Scaffolds a native, Mac-only app that matches the house convention. It is `ios-bootstrap`'s
sibling: same package layout, same env bridge, same XcodeGen spec, with the Mac's own window
shape, sandbox and test destination. This file is the **control flow**: run the phases in
order, pass each phase's **gate**, and stop (don't cascade) on failure. File contents live in
`references/*.md`; read the referenced file at the top of each phase, then write the files.

Every file in the references uses three placeholders. Replace them everywhere, file and
folder names included: `MyApp` (PRODUCT, the PascalCase target name), `My App`
(DISPLAY_NAME), `com.example.myapp` (BUNDLE_ID).

## What a naive Mac scaffold gets wrong

These are the reasons this skill exists; each is handled in the phase noted.

- **The sandbox blocks the network.** An App Sandbox app has no outgoing connections until
  `com.apple.security.network.client` is granted, `localhost` included. `swift test` runs
  unsandboxed, so the bug only shows in the app (phase 2).
- **Unsigned builds hide it.** `CODE_SIGNING_ALLOWED=NO`, the iOS simulator habit, builds an
  app with no entitlements, so the sandbox is off in every check. This skill signs to run
  locally (ad-hoc, no Apple team) and reads the entitlements back from the signature (phase 4).
- **iPhone navigation on a wide window.** A pushed `NavigationStack` leaves most of a Mac
  window empty; the seed uses a sidebar `NavigationSplitView` and a toolbar refresh with
  Command-R, since a Mac has no pull-to-refresh (phase 1).

## Operating principles

- **Sequential with gates.** Phases 0 to 4 in order. `xcodegen generate` fails on a
  missing source folder, so the sources must exist before the project spec is generated.
- **Idempotent.** Check before writing. A file that exists and matches the convention
  (byte-equal to the reference after placeholder substitution and the layout's `REPO_ROOT`
  line in `sync-env.sh`; a standalone `.gitignore` matches when it holds every reference line) means the step is
  `skipped`; a file that exists and differs is left alone and reported as `differs`.
  `project.yml` is the source of truth and is never regenerated over; the `.xcodeproj` is
  derived output, and `xcodegen generate` may be re-run any time.
- **Stay inside `MACOS_ROOT`.** Repo-root files (`.gitignore`, `package.json`,
  `pnpm-workspace.yaml`, `.env*`) and sibling apps are read-only here, except appending
  missing ignore lines in standalone mode. Root `package.json` scripts are a suggestion in
  the report, not an edit.
- **One `.env`, at the repo root.** No new env keys and no `.env*` file under `MACOS_ROOT`.
  The debug base URL is derived from `API_PORT` (`references/config-env.md`).
- **Confirm side effects first.** Installing a tool (`brew install xcodegen`), running
  `xcodebuild -runFirstLaunch` (it installs system packages), or writing into a non-empty
  `MACOS_ROOT` needs a yes from the user in this turn. Installing Xcode is the user's own
  step; never start that download. Interactively, show the phase 0 `Plan:` line and wait for
  a yes before the first write. In a non-interactive run (subagent, `claude -p`, cron), print
  the `Plan:` line and stop unless the caller explicitly said to proceed. A blanket "proceed
  without asking" covers writing files only; installing xcodegen and `-runFirstLaunch` still
  need their own yes, and without one a non-interactive run reports the gap and stops before
  the phase that needs the tool.
- **Exit codes come from logs, not pipes.** From phase 1 on, redirect every build and test
  command (`swift test`, `swiftc -typecheck`, `xcodebuild build` and `test`; `xcodegen`,
  `swift-format` and `sync-env.sh` print little and run directly) and echo the code:
  `<command> > .build/<step>.log 2>&1; echo "rc=$?"`, then read the log tail on failure.
  Never pipe a build or test command: `| tail` reports tail's exit code. Piping a value
  lookup into `grep` (`-showBuildSettings`, `plutil -p`, `codesign -d`) is fine. Phase 0
  probes run directly, since `MACOS_ROOT` may not exist yet. Logs live in
  `MACOS_ROOT/.build/` (gitignored), never in `/tmp`.
- **Fallback = stop + report, never fake.** On a failing gate, report the phase, the exact
  error, and the smallest next action. A check that did not run is reported as not run,
  never as passed.

## Checklist (drive this as your todo list)

| # | Phase | Reference | Gate |
|---|-------|-----------|------|
| 0 | Preflight, layout, inputs | `references/dependencies.md` | macOS host (or the files-only path noted), xcodegen, Xcode 26+ or the reduced ladder chosen, `Plan:` line composed |
| 1 | Swift package + seed slice | `references/app.md` | `swift test` in `Packages/` green |
| 2 | App target + project spec | `references/project.md` | `xcodegen generate` exits 0; `git check-ignore` confirms the `.xcodeproj` is ignored |
| 3 | Env bridge | `references/config-env.md` | `Config/Local.xcconfig` written; Debug `API_BASE_URL` resolves to `http://localhost:<API_PORT>` (without Xcode: the file holds it, reported `partial`); no app-local `.env*` in a monorepo |
| 4 | Verify | `references/testing.md` | lint clean, build + entitlement check + test green (or the reduced ladder, with the gap reported) |

Create one todo per phase so progress is visible and resumable.

## Phase notes (flow control + gates)

**Phase 0: Preflight, layout, inputs.** Read `references/dependencies.md`.

1. Toolchain. A macOS host is required: on any other host, write the files, skip phase 4,
   and say every check is unverified. Then:
   - Preserve explicit project toolchain pins. For new apps, check Apple's
     [SDK matrix](https://developer.apple.com/support/xcode/) for the latest stable Xcode
     compatible with the host and deployment target. Exclude previews and release candidates.
     Match `xcodebuild -version` (minimum 26) and `xcrun --sdk macosx --show-sdk-version`.
     Set `DEVELOPER_DIR=<chosen Xcode>/Contents/Developer` per command. Leave global settings
     alone. If the release cannot be confirmed or is unavailable, use an older confirmed stable
     installation only with explicit approval and report the version.
   - `xcodebuild -checkFirstLaunchStatus` non-zero means `-runFirstLaunch` is
     needed: a side effect that needs its own yes.
   - No Xcode at all: ask whether the user installs it first or accepts the reduced ladder
     (lint, package tests and an app typecheck on the Command Line Tools; no app build, no
     signature check, no hosted test). Record the answer; do not decide it silently.
   - `xcodegen --version`. Missing: offer `brew install xcodegen` (or
     `mise use xcodegen@2.46.0`) and wait for a yes if the user has not approved it yet.
2. Layout. Look before asking:
   - `pnpm-workspace.yaml` or `apps/` exists: **monorepo**, `MACOS_ROOT=apps/desktop/macos`.
     State it back instead of asking.
   - `project.yml` or a `*.xcodeproj` already at the target: this is a **resume**. Each
     later phase's idempotency check decides what is missing. When every file is already
     present, still run the full verify ladder, and the report gets a
     `files | skipped (N present, matching)` row. A `project.yml` whose app target says
     `platform: iOS` is an iOS app, not a resume: stop and say so.
   - Empty directory with no workspace: ask standalone (`MACOS_ROOT=.`) or monorepo.
     Recommend standalone unless they mention a backend or a second app.
   - Files but no workspace signal (a backend at the repo root, say): ask; neither layout
     follows from the evidence.
3. Inputs, asked once and only if the caller did not pass them: DISPLAY_NAME, PRODUCT
   (PascalCase, letters and digits), BUNDLE_ID (default `com.example.<app name, lowercased,
   alphanumerics only>`, never the checkout directory, which differs across clones and
   worktrees; allowed characters are letters, digits, `-`, `.`). Given one name,
   DISPLAY_NAME is that name verbatim and PRODUCT keeps its letters and digits, uppercases
   the first letter of each word and keeps the rest as typed (`My Notes` gives `MyNotes`,
   `acme desk` gives `AcmeDesk`). PRODUCT must start with a letter (it is a Swift module
   name) and must not be `Core`, `AppFeature`, `AppFeatureTests` or `Packages`: those are the
   package's own names.
4. Compose the plan as one line:

   ```
   Plan: MACOS_ROOT=apps/desktop/macos (monorepo), PRODUCT=MyApp, DISPLAY_NAME=My App, BUNDLE_ID=com.example.myapp, ladder: full, side effects: none
   ```

   `ladder` is `full` or `reduced (no Xcode)`. List under side effects what this run will
   actually do: tool install, first launch. Things already present are not listed; if
   nothing applies, write `none`. Interactively, show it and wait for a yes; with permission
   to proceed, continue without waiting. The report's plan row quotes it.

When `toolkit:project-setup` calls this skill it passes `ROOT`, `LAYOUT`, `MACOS_ROOT`, the
app name and the bundle id, and says not to re-ask. Use those inputs. Check for a resume and verify the toolchain.
Compose the plan using the caller's approval for writing, any explicitly approved commands and
the agreed verification level. Ask only for new decisions.

Gate: macOS host (on any other host, the files-only path in step 1 instead), xcodegen
present, the Xcode question answered, and the `Plan:` line composed.

**Phase 1: Swift package + seed slice.** Read `references/app.md`. In the monorepo layout,
write `MACOS_ROOT/.gitignore` first (content in `references/project.md`, section
`.gitignore`), so the `.build/` that `swift test` creates is ignored even if phase 1 fails.
Then write `Packages/` (one package, targets `Core` and `AppFeature`, test target
`AppFeatureTests`): a `ServerStatusClient` protocol and URLSession implementation in `Core`;
`SidebarItem`, `RootView` (the split view), an `@Observable` model and its view in
`AppFeature`; Swift Testing tests against a fake client. Gate: `swift test` in `Packages/`
is green, with the reduced ladder's flags when there is no Xcode
(`references/testing.md`). If an existing `Packages/Package.swift` differs and lacks
`Core`, `AppFeature` or `AppFeatureTests`, report which and stop here: `project.yml` depends
on the first two and its test scheme on the third.
*Fallback:* `no such module 'Testing'` means `DEVELOPER_DIR` is not set (phase 0), or, with
no Xcode, the reduced ladder's `-F` and rpath flags are missing.

**Phase 2: App target + project spec.** Read `references/project.md`. Write `App/`
(`MyAppApp.swift`, `AppConfig.swift`, `Assets.xcassets`), `AppTests/`, `project.yml`,
`Config/{Debug,Release}.xcconfig`, `Config/MyApp.entitlements`, `Config/Info.plist`,
`Config/Info-Debug.plist`, `.gitignore` (standalone; monorepo wrote it in phase 1), and
`.swift-format`, then run `xcodegen generate`. Gate: exit 0, and
`git check-ignore -q MyApp.xcodeproj/project.pbxproj` exits 0. In standalone mode
`MACOS_ROOT` is the repo root, so append missing lines to an existing `.gitignore` instead
of replacing it.

**Phase 3: Env bridge.** Read `references/config-env.md`. Write `scripts/sync-env.sh` and
run it. Before running it, look at an existing `Config/Local.xcconfig`: if it holds a
hand-set `API_BASE_URL`, say that the script will replace it. Gate: the checks in
config-env.md's Gate (`-showBuildSettings` with Xcode, the file itself without), and
`git check-ignore -q Config/Local.xcconfig` exits 0. In the monorepo layout, also
`find . -name '.env*' -not -path '*/.build/*'` from `MACOS_ROOT` prints nothing.

**Phase 4: Verify.** Read `references/testing.md` and run its ladder. With Xcode: lint, a
signed Debug build for `platform=macOS,arch=$(uname -m)`, the built `Info.plist` holds the
resolved `API_BASE_URL`, the signature carries the sandbox and network entitlements, then
`xcodebuild test` with 4 tests counted from the result bundle. Without Xcode: lint, the
package tests, a `swiftc` typecheck of `App/`, and the report says the build, the
entitlement check and the hosted test did not run, that `AppTests/` was not compiled, and
that the env bridge was checked in the file only (`env bridge | partial`).
*Fallback:* if the build fails, report the error and the phase most likely responsible.

Finish with the report:

```
macOS bootstrap: <MACOS_ROOT> (<standalone|monorepo>)

| Check | Result | Evidence |
|---|---|---|
| plan | as run | Plan: MACOS_ROOT=apps/desktop/macos (monorepo), PRODUCT=MyApp, ... |
| xcodegen generate | pass | MyApp.xcodeproj generated, ignored by git |
| env bridge | pass | Config/Local.xcconfig: API_BASE_URL = http://localhost:9999 (from .env.example) |
| swift test (Packages) | pass | 3 tests, 1 suite |
| swift-format lint --strict | pass | no findings |
| xcodebuild build (macOS) | pass | Info.plist API_BASE_URL = http://localhost:9999 |
| entitlements in signature | pass | app-sandbox, network.client |
| xcodebuild test (macOS) | pass | totalTestCount 4, failedTests 0 |

Not verified: the app reaching a live backend /ping (no test does), plus anything skipped, and why
Placeholders to fill: Release API_BASE_URL (Config/Release.xcconfig), app icon, LSApplicationCategoryType (project.yml)
Next:
- optional: DEVELOPMENT_TEAM and CODE_SIGN_IDENTITY = Apple Development in Config/Local.xcconfig to sign local builds with a team
- after every clone: scripts/sync-env.sh, then xcodegen generate
- when API_PORT changes: scripts/sync-env.sh only (Local.xcconfig is read at build time)
- export DEVELOPER_DIR=<selected Xcode>/Contents/Developer (when it differs from xcode-select)
- <root script suggestions, such as "macos:gen">
- <the Out of scope items that apply>
- theme from references: mobile:native-design-system-import; screens: mobile:macos-screen-creator-bootstrap once, then macos-screen-creator; release: mobile:macos-release
```

## Standalone vs monorepo

Only three things differ. Everything under `MACOS_ROOT` is otherwise identical.

| | standalone (`MACOS_ROOT=.`) | monorepo (`MACOS_ROOT=apps/desktop/macos`) |
|--|--|--|
| `.gitignore` | the repo root's; append missing lines | `MACOS_ROOT/.gitignore`, owned by this skill |
| `sync-env.sh` repo root | `MACOS_DIR` itself | `MACOS_DIR/../../..` |
| workspace | none | no `package.json` under `MACOS_ROOT`, so pnpm ignores the app; a root script such as `"macos:gen": "cd apps/desktop/macos && xcodegen generate"` is a suggestion only |

## Out of scope

Name these as next steps in the report; do not scaffold them and do not flag their
absence as a gap:

- **Distribution.** Mac App Store upload through TestFlight, and Developer ID signing with
  Hardened Runtime, notarization and a stapled dmg: `mobile:macos-release`, once the app
  exists. Auto-update (Sparkle) is a later step it names.
- **OpenAPI client.** Once the backend commits `packages/contracts/openapi.json`, add
  Apple's swift-openapi-generator as a build plugin on a `Packages` target. Headless
  builds then need `-skipPackagePluginValidation`.
- More scenes and Mac idioms: a `Settings` scene, menu `.commands`, a `MenuBarExtra`,
  document-based apps, more windows. Add them with the feature that needs them.
- New screens and a brand theme. Adding a screen is not a re-run of this skill: generate the
  repo's `macos-screen-creator` once with `mobile:macos-screen-creator-bootstrap` and build
  screens with it. A custom theme from references is `mobile:native-design-system-import`
  (its macOS platform); run it before the screen-creator bootstrap so the harvest reads real
  tokens. The `ios-screen-creator` skills do not apply.
- CI workflows, UI tests (XCTest `XCUIApplication`), snapshot tests.
- An iOS app in the same repo is `ios-bootstrap` at `apps/mobile/ios`; this skill does not
  make a multiplatform target.
- Libraries the convention leaves out: see "Deliberately not installed" in
  `references/dependencies.md`.
