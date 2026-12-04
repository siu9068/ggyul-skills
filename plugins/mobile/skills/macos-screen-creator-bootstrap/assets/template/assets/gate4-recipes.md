# Gate 3 and Gate 4 recipes: running a command, and each render rung

Values in angle brackets come from SKILL.md (its intro names the macOS root; Appendix A "Test convention"
the project, scheme, app product, bundle id and how a screen is reached). Everything starts at the repo
root. There is no simulator: the Mac is the build, run and test destination.

## Running a command

- One command per log, never piped (a pipe reports the pipe's exit code), each as Appendix A writes it:
  `mkdir -p <macOS root>/.build; <command> > <macOS root>/.build/<step>.log 2>&1; echo "rc=$?"`. Read the
  whole log, not its tail.
- `export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer` first when `xcode-select -p` points at
  CommandLineTools and Xcode is installed.
- The destination names the host's architecture: `-destination "platform=macOS,arch=$(uname -m)"`. A bare
  `platform=macOS` can match both the native and the Rosetta destination on Apple silicon, and
  `xcodebuild` then picks one with a warning.
- **Signed, never `CODE_SIGNING_ALLOWED=NO`.** On a Mac an unsigned build still launches, but without its
  entitlements: the App Sandbox is off in every check that uses it, and a file or network bug only the
  sandboxed app has stays invisible. The project's Debug signing (an ad-hoc `CODE_SIGN_IDENTITY = -`
  needs no Apple team) is what the build uses.
- **The entitlement check reads the signature, not the file**:
  `codesign -d --entitlements - <macOS root>/.build/DerivedData/Build/Products/Debug/<App>.app 2>/dev/null`,
  then one `grep -q` per key Appendix A "Paired conventions" lists (`com.apple.security.app-sandbox`,
  `com.apple.security.network.client`, and any key this change added). A key in
  `Config/<App>.entitlements` proves nothing if `CODE_SIGN_ENTITLEMENTS` does not wire it in.
- Test counts: package tests from `swift test`'s log line `Test run with N tests`, plus `Executed N tests`
  when the package has XCTest suites; `xcodebuild test` from the top-level `totalTestCount` and
  `failedTests` of `xcrun xcresulttool get test-results summary --path <bundle>`, read with
  `plutil -extract totalTestCount raw <summary.json>`, not by grepping it (its keys are alphabetical, so the
  per-device block comes first). Never a per-device count, memory of an earlier run, or `xcodebuild`'s own
  `Executed N tests` line: it counts XCTest only and reads 0 for Swift Testing.
- `xcodebuild` exits 64 when the `-resultBundlePath` bundle already exists: remove it in the same command
  (`rm -rf .build/test.xcresult && xcodebuild ... -resultBundlePath .build/test.xcresult ... test`).
- `xcodebuild test` launches the app as the test host and quits it; it needs the logged-in user session,
  nothing else.

### Without Xcode (the reduced ladder)

Measured on 2026-10-19 with the Command Line Tools for Swift 6.3.3 on macOS 26.6, no Xcode installed:

- A plain `swift test` fails with `no such module 'Testing'`. The Command Line Tools keep Swift Testing
  outside the default search paths:
  `(cd <macOS root>/Packages && swift test -Xswiftc -F$CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/usr/lib)`
  with `CLT=/Library/Developer/CommandLineTools/Library/Developer`.
- The app sources typecheck against the modules that line built, from `<macOS root>`:
  `xcrun swiftc -typecheck -parse-as-library -swift-version 6 -default-isolation MainActor -target "$(uname -m)-apple-macos<deployment target>" -sdk "$(xcrun --sdk macosx --show-sdk-path)" -I Packages/.build/debug/Modules App/*.swift`.
- **`#Preview` does not compile there**: `plugin for module 'PreviewsMacros' not found`, because the macro
  plugin ships with Xcode only. A package holding one `#Preview` no longer builds on that machine. A
  `PreviewProvider` struct compiles; Appendix A says which one this project uses.
- An asset catalog in a package is copied uncompiled, so `Color("Name", bundle: .module)` renders nothing.

The build, the entitlement check and the hosted test are then **not run**, and the report says so: the
sandbox in particular is unverified, since nothing on this ladder signs the app.

## R1: the project's own screenshot tests

Only when Appendix A says the project has them (swift-snapshot-testing or similar). Run them like any
test; a new or changed baseline is shown to the reviewer, never recorded and accepted in the same run.

## R2a: the running app, its window captured

Partly measured: the window-id lookup (`swift -e` over `CGWindowListCopyWindowInfo`) ran on macOS 26.6
with the Command Line Tools; the build, launch and capture did not (no Xcode there). Treat the first run as
a probe and say so in the report. Save the block as `<macOS root>/.build/render.sh` and run it from the repo root
(`bash <macOS root>/.build/render.sh`), so `exit` ends the script, not your shell. A temporary edit of a
tracked file for the shot is restored with `git checkout -- <file>`.

```bash
MACOS_ROOT=<macOS root>; PROJECT=<project>; SCHEME=<scheme>; APP=<App>
SHOT=.build/render   # inside <macOS root> (gitignored), never a directory outside the repo
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer   # when xcode-select points at CommandLineTools
cd "$MACOS_ROOT" || exit 1; mkdir -p .build "$SHOT"
xcodebuild -project "$PROJECT.xcodeproj" -scheme "$SCHEME" -configuration Debug -destination "platform=macOS,arch=$(uname -m)" \
  -derivedDataPath .build/DerivedData build > .build/render-build.log 2>&1 || { echo "build failed: .build/render-build.log"; exit 1; }
BIN="$PWD/.build/DerivedData/Build/Products/Debug/$APP.app"
# quits only the copy this script launched (its path is unique), never another running instance
trap 'pkill -f "$BIN/Contents/MacOS/" >/dev/null 2>&1' EXIT
shot() {   # shot <name> <launch args...>
  pkill -f "$BIN/Contents/MacOS/" >/dev/null 2>&1; sleep 1
  open -n "$BIN" --args "${@:2}" || exit 1; sleep 4
  WID=$(swift -e 'import CoreGraphics
let l = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] ?? []
let w = l.first { ($0[kCGWindowOwnerName as String] as? String) == CommandLine.arguments[1] && ($0[kCGWindowLayer as String] as? Int) == 0 }
print(w?[kCGWindowNumber as String] as? Int ?? 0)' "$APP")
  [ "${WID:-0}" -gt 0 ] || { echo "no window for $APP"; exit 1; }
  screencapture -x -o -l "$WID" "$SHOT/$1.png"
}
shot light
shot dark -AppleInterfaceStyle Dark
```

Open every PNG (`<macOS root>/.build/render/`) before it counts. The capture needs the Screen Recording
permission for the terminal that runs it; without it the PNG holds the desktop or an empty frame, which
voids the shot, and the fix is granting it (System Settings, Privacy and Security), never reading around
it. `-AppleInterfaceStyle Dark` sets the appearance for that launch only, through the argument domain.

**Window sizes.** Look at the screen at the window's minimum size and at a wide one: the minimum is where
columns collapse and text truncates. Reach each with a temporary `.defaultSize` or `.frame(width:height:)`
on the root, **never committed**, reverted before the verify sequence runs again.

**Reaching the screen.** Its normal path when the app opens near it (the sidebar selection the app
restores); otherwise point the root's initial selection at it, or the root at the screen with fake clients
temporarily, **never committed**. Each state you need to see (empty, failed, a long title) is a fake
client returning it, one launch per state: the temporary root picks the fake from a launch argument
(`shot empty -renderState empty`), so one build serves every state.

## R2b: `ImageRenderer` in a test, no dependency

Render the view with fake data at a fixed size, write a PNG, open it. Measured on 2026-10-19 under
`swift test` on the Command Line Tools (Swift 6.3.3, macOS 26.6): text, shapes and stacks render, dark
mode renders through `.environment(\.colorScheme, .dark)`, and `List` comes out as a placeholder (a
yellow box with a no-entry sign), so it suits leaf views and cards, never a whole list screen. A colorset
color renders nothing under `swift test` (the asset catalog is not compiled); run the same test through
`xcodebuild test` for asset colors.

```swift
import AppKit
import SwiftUI
import Testing

@testable import <Feature>

@MainActor
@Test func renderCard() throws {
    let renderer = ImageRenderer(content: SummaryCard(title: "Total", value: "1,200").frame(width: 320).padding())
    renderer.scale = 2
    let image = try #require(renderer.cgImage)
    let png = try #require(NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]))
    try png.write(to: URL(fileURLWithPath: "<absolute macOS root>/.build/render/card.png"))
}
```

A throwaway test: delete it after the shot, or keep it only when Appendix A says the project keeps
render tests.

## R2c: the click-through from the real entry point

Once the entry point exists, a throwaway UI test proves that clicking it opens the screen. It runs in a
copy outside the repo, so the repo never gains a UI-test target. XcodeGen projects only; otherwise report
the click-through unverified. Not measured on the machine this recipe was written on. What the copy
needs:

- **Outside the repo**: a `mktemp -d` directory, removed by the script's trap however it ends.
- **Everything but build output**: `rsync` without `.build`, `DerivedData` and the generated
  `.xcodeproj`. `rsync` copies gitignored files too, so a machine-local `Config/Local.xcconfig` comes
  along; when `<macOS root>` lacks it, run the script that writes it (`scripts/sync-env.sh`) there first,
  never in the copy: it finds the repo root at `../../..`, which outside the repo is the wrong directory.
- **`project.yml` untouched**: the UI-test target comes from a second spec, `flow.yml`, that includes it
  and sets `SWIFT_DEFAULT_ACTOR_ISOLATION: nonisolated` (under a `MainActor` default `XCTestCase`'s
  initializers do not compile).
- **Signed like the app**: no `CODE_SIGNING_ALLOWED=NO`, so the app under test is sandboxed.
- **Only the UI test runs**: `-only-testing:${TARGET}UITests`.

Save the block as `<macOS root>/.build/flow.sh` (`ENTRY` is the sidebar row's or button's label, `TITLE`
the destination's navigation title, `TARGET` the app target) and run it from the repo root:
`bash <macOS root>/.build/flow.sh > <macOS root>/.build/flow.log 2>&1; echo "rc=$?"`.

```bash
MACOS_ROOT=<macOS root>; PROJECT=<project>; SCHEME=<scheme>; TARGET=<App>; BUNDLE=<bundle id>
ENTRY="Orders"; TITLE="Orders"
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer   # when xcode-select points at CommandLineTools
cd "$MACOS_ROOT" || exit 1; mkdir -p .build/render; SHOT="$PWD/.build/render/flow.png"
FLOW=$(mktemp -d) || exit 1   # outside the repo
trap 'rm -rf "$FLOW"' EXIT
rsync -a --exclude .build --exclude DerivedData --exclude '*.xcodeproj' ./ "$FLOW/" || exit 1
mkdir -p "$FLOW/UITests"
cat > "$FLOW/UITests/FlowUITests.swift" <<EOF
import XCTest

final class FlowUITests: XCTestCase {
    @MainActor func testEntryOpensScreen() throws {
        let app = XCUIApplication()
        app.launch()
        let entry = app.outlines.staticTexts["$ENTRY"].firstMatch
        XCTAssertTrue(entry.waitForExistence(timeout: 30))
        entry.click()
        XCTAssertTrue(app.windows.firstMatch.staticTexts["$TITLE"].waitForExistence(timeout: 15))
        sleep(3)  // the first load settles into its state before the shot
        try app.windows.firstMatch.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "$SHOT"))
    }
}
EOF
cat > "$FLOW/flow.yml" <<EOF
include: [project.yml]
targets:
  ${TARGET}UITests:
    type: bundle.ui-testing
    platform: macOS
    sources: [UITests]
    dependencies: [{target: $TARGET}]
    settings:
      base:
        PRODUCT_BUNDLE_IDENTIFIER: $BUNDLE.uitests
        GENERATE_INFOPLIST_FILE: YES
        TEST_TARGET_NAME: $TARGET
        SWIFT_DEFAULT_ACTOR_ISOLATION: nonisolated
schemes:
  $SCHEME:
    test:
      targets: [${TARGET}UITests]
EOF
(cd "$FLOW" && xcodegen generate --spec flow.yml) || exit 1
xcodebuild -project "$FLOW/$PROJECT.xcodeproj" -scheme "$SCHEME" -destination "platform=macOS,arch=$(uname -m)" \
  -derivedDataPath "$FLOW/DerivedData" -only-testing:"${TARGET}UITests" test
```

rc=0 with `** TEST SUCCEEDED **` in the log proves the click-through; then open
`<macOS root>/.build/render/flow.png` like any shot. A sidebar row is found under `outlines` in the
accessibility tree the way the seed's `List(selection:)` draws it; another entry (a toolbar button, a menu
command) needs its own query, and a failed query is a finding about the test, not about the screen. The
first run of a UI test may ask for the Accessibility permission for the test runner.

## R3 and R4

R3: the build passed and previews exist, nothing was seen; the report says which states were never
looked at. R4: the build itself could not run; the report says exactly that and why.
