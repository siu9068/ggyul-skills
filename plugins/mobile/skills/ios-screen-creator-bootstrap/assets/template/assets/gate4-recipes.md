# Gate 3 and Gate 4 recipes: running a command, and each render rung

Values in angle brackets come from SKILL.md (its intro names the iOS root; Appendix A "Test convention"
the project, scheme, app product, bundle id and how a screen is reached). Everything starts at the repo root.

## Running a command

- One command per log, never piped (a pipe reports the pipe's exit code), each as Appendix A writes it:
  `mkdir -p <iOS root>/.build; <command> > <iOS root>/.build/<step>.log 2>&1; echo "rc=$?"`. Read the
  whole log, not its tail.
- `export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer` first when `xcode-select -p` points at
  CommandLineTools.
- Test counts: package tests from `swift test`'s log line `Test run with N tests`, plus `Executed N tests`
  when the package has XCTest suites; `xcodebuild test` from the top-level `totalTestCount` and
  `failedTests` of `xcrun xcresulttool get test-results summary --path <bundle>` (the `-resultBundlePath`,
  or the bundle the log's last lines name). Never a per-device count (a `devicesAndConfigurations` entry
  counts each parameterized case: 17 where the top level reads 13), memory of an earlier run, or
  `xcodebuild`'s own `Executed N tests` line: it counts XCTest only and reads 0 for Swift Testing.
- A Mac-host `swift build` / `swift test` compiles neither `#if os(iOS)` branches nor asset catalogs: a
  fast check, never the iOS proof. The simulator build is, whenever a runtime is installed.
- `xcodebuild test` needs a simulator: a device this run creates, never one already there. In
  `<iOS root>`, run R2a's `RUNTIME=`, `TYPE=` and `UDID=` lines, then `xcrun simctl bootstatus "$UDID" -b`
  and `echo "$UDID" > .build/udid`. A later command may get a fresh shell: it starts with
  `UDID=$(cat <iOS root>/.build/udid)`. `xcrun simctl delete "$UDID"` after the last command that needs it.
- `xcodebuild` exits 64 when the `-resultBundlePath` bundle already exists: remove it in the same command
  (`rm -rf .build/test.xcresult && xcodebuild ... -resultBundlePath .build/test.xcresult ... test`).

## R1: the project's own screenshot tests

Only when Appendix A says the project has them (swift-snapshot-testing or similar). Run them like any
test; a new or changed baseline is shown to the reviewer, never recorded and accepted in the same run.

## R2a: the simulator, on a device this run creates

Parallel runs share the machine: never boot, shut down or reconfigure a device this run did not create.
Save the block as `<iOS root>/.build/render.sh` and run it from the repo root as one script
(`bash <iOS root>/.build/render.sh`), so `exit` and the trap end the script, not your shell. A temporary
edit of a tracked file for the shot is restored with `git checkout -- <file>`. The install runs only
after a successful build.

```bash
IOS_ROOT=<iOS root>; PROJECT=<project>; SCHEME=<scheme>; APP=<App>.app; BUNDLE=<bundle id>
SHOT=.build/render   # inside <iOS root> (gitignored), never a directory outside the repo
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer   # when xcode-select points at CommandLineTools
cd "$IOS_ROOT" || exit 1; mkdir -p .build "$SHOT"
RUNTIME=$(xcrun simctl list runtimes | grep -oE 'com\.apple\.CoreSimulator\.SimRuntime\.iOS-[0-9-]+' | tail -1)
TYPE=$(xcrun simctl list devices available | awk '/^-- iOS/{s=1; next} /^--/{s=0} s && /iPhone/{n=$0}
  END{sub(/^[[:space:]]+/, "", n); sub(/ \([0-9A-F]+-[0-9A-F-]+\) \(.*$/, "", n); print n}')
UDID=$(xcrun simctl create "render-$$" "$TYPE" "$RUNTIME") || exit 1
trap 'xcrun simctl shutdown "$UDID" >/dev/null 2>&1; xcrun simctl delete "$UDID" >/dev/null 2>&1' EXIT
xcrun simctl bootstatus "$UDID" -b > .build/render-boot.log 2>&1 || exit 1
sleep 30   # a first boot keeps setting up after bootstatus returns; its system banners land on early shots
xcodebuild -project "$PROJECT.xcodeproj" -scheme "$SCHEME" -destination "id=$UDID" -derivedDataPath .build/DerivedData \
  CODE_SIGNING_ALLOWED=NO build > .build/render-build.log 2>&1 || { echo "build failed: .build/render-build.log"; exit 1; }
xcrun simctl install "$UDID" ".build/DerivedData/Build/Products/Debug-iphonesimulator/$APP" \
  && xcrun simctl launch "$UDID" "$BUNDLE" || exit 1
sleep 3; xcrun simctl io "$UDID" screenshot "$SHOT/light.png"
xcrun simctl ui "$UDID" appearance dark && sleep 2 && xcrun simctl io "$UDID" screenshot "$SHOT/dark.png"
xcrun simctl ui "$UDID" appearance light && xcrun simctl ui "$UDID" content_size accessibility-extra-extra-extra-large && sleep 2 \
  && xcrun simctl io "$UDID" screenshot "$SHOT/ax.png"
# the trap shuts the device down and deletes it; no shared simulator was touched, so nothing to restore
```

Open every PNG (`<iOS root>/.build/render/`) before it counts: a system banner or alert over the app
voids that shot, and the fix is a retake (re-run the script; the build is cached), never reading around
it. The `appearance` and `content_size` options exist on Xcode 26.5 (`xcrun simctl help ui`); check that
command once on another Xcode before relying on them. The same created device serves `xcodebuild test`
(`-destination "id=$UDID"`).

**Reaching the screen.** Its normal path when the app opens near it; a deep link
(`xcrun simctl openurl "$UDID" <url>`) when Appendix A names a URL scheme; otherwise point the app's root
at the screen with fake clients temporarily, **never committed**, and revert before the verify sequence
runs again. Each state you need to see (empty, failed, a long title) is a fake client returning it, one
launch per state: the temporary root picks the fake from a launch argument
(`xcrun simctl launch "$UDID" "$BUNDLE" -renderState empty`), so one build serves every state, and reaches
a state that needs a second load (a failed refresh) by calling the model's load twice. `simctl` cannot
tap: a link that has to be tapped to be proven goes through R2c, or is reported unverified.

## R2b: `ImageRenderer` in a test, no dependency

Render the view with fake data at a fixed width, write a PNG, open it. It draws only what SwiftUI renders
itself (text, images, shapes, stacks): `List`, `Form`, `ScrollView`, `TextField`, `Toggle` and other
platform-backed views come out as placeholders, so it suits leaf views and cards, never a whole list
screen. Measured on Xcode 26.5 under `swift test` on the Mac host: dark mode renders, `dynamicTypeSize`
is ignored (identical output at `.xSmall` and `.accessibility3`), and colorset colors come out missing
(the host build compiles no asset catalogs). Run the same test through `xcodebuild test` on a created
simulator for asset colors and large type.

## R2c: the tap-through from the real entry point

Once the entry point exists, a throwaway UI test proves that tapping it opens the screen. It runs in a
copy outside the repo, so the repo never gains a UI-test target and none of the copy is left in it. This
is the one flow-check procedure, whoever runs it (this skill at Gate 4, an orchestrator checking the entry
flow). XcodeGen projects only; otherwise report the tap-through unverified. What the copy needs, each one
a step an earlier run missed:

- **Outside the repo**: a `mktemp -d` directory, removed by the script's trap however it ends.
- **Everything but build output**: `rsync` without `.build`, `DerivedData` and the generated
  `.xcodeproj`. `rsync` copies gitignored files too, so a machine-local `Config/Local.xcconfig` (the API
  port) comes along; a copy made with `git ls-files` or `git archive` drops it and the app calls the
  committed default port. When `<iOS root>` itself lacks it, run the script that writes it
  (`scripts/sync-env.sh`) there first, never in the copy: it finds the repo root at `../../..`, which
  outside the repo is the wrong directory.
- **`project.yml` untouched**: the UI-test target comes from a second spec, `flow.yml`, that includes it
  (XcodeGen appends the new test target to the scheme's list), and sets
  `SWIFT_DEFAULT_ACTOR_ISOLATION: nonisolated`: under a `MainActor` default `XCTestCase`'s initializers
  do not compile.
- **Only the UI test runs**: `-only-testing:${TARGET}UITests`, on a device the script creates and deletes.

Save the block as `<iOS root>/.build/flow.sh` (`ENTRY` is the entry's label, `TITLE` the destination's
navigation title, `TARGET` the app target, which XcodeGen names the app product after) and run it from the
repo root: `bash <iOS root>/.build/flow.sh > <iOS root>/.build/flow.log 2>&1; echo "rc=$?"`.

```bash
IOS_ROOT=<iOS root>; PROJECT=<project>; SCHEME=<scheme>; TARGET=<App>; BUNDLE=<bundle id>
ENTRY="Orders"; TITLE="Orders"
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer   # when xcode-select points at CommandLineTools
cd "$IOS_ROOT" || exit 1; mkdir -p .build/render; SHOT="$PWD/.build/render/flow.png"
RUNTIME=$(xcrun simctl list runtimes | grep -oE 'com\.apple\.CoreSimulator\.SimRuntime\.iOS-[0-9-]+' | tail -1)
TYPE=$(xcrun simctl list devices available | awk '/^-- iOS/{s=1; next} /^--/{s=0} s && /iPhone/{n=$0}
  END{sub(/^[[:space:]]+/, "", n); sub(/ \([0-9A-F]+-[0-9A-F-]+\) \(.*$/, "", n); print n}')
FLOW=$(mktemp -d) || exit 1   # outside the repo
UDID=$(xcrun simctl create "flow-$$" "$TYPE" "$RUNTIME") || { rm -rf "$FLOW"; exit 1; }
trap 'rm -rf "$FLOW"; xcrun simctl shutdown "$UDID" >/dev/null 2>&1; xcrun simctl delete "$UDID" >/dev/null 2>&1' EXIT
rsync -a --exclude .build --exclude DerivedData --exclude '*.xcodeproj' ./ "$FLOW/" || exit 1
mkdir -p "$FLOW/UITests"
cat > "$FLOW/UITests/FlowUITests.swift" <<EOF
import XCTest

final class FlowUITests: XCTestCase {
    @MainActor func testEntryOpensScreen() throws {
        let app = XCUIApplication()
        app.launch()
        let entry = app.buttons["$ENTRY"]
        XCTAssertTrue(entry.waitForExistence(timeout: 30))
        entry.tap()
        XCTAssertTrue(app.navigationBars["$TITLE"].waitForExistence(timeout: 15))
        sleep(3)  // the first load settles into its state before the shot
        try XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "$SHOT"))
    }
}
EOF
cat > "$FLOW/flow.yml" <<EOF
include: [project.yml]
targets:
  ${TARGET}UITests:
    type: bundle.ui-testing
    platform: iOS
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
xcodebuild -project "$FLOW/$PROJECT.xcodeproj" -scheme "$SCHEME" -destination "id=$UDID" \
  -derivedDataPath "$FLOW/DerivedData" -only-testing:"${TARGET}UITests" CODE_SIGNING_ALLOWED=NO test
```

rc=0 with `** TEST SUCCEEDED **` in the log proves the tap-through; then open
`<iOS root>/.build/render/flow.png` like any shot. Whatever state the first load reached (loaded, empty,
failed, offline) proves the link; a state the flow must reach, or a deeper path, is another test method in
the heredoc. On a failure read the whole log: the copy is already gone, so nothing needs cleaning up.

## R3 and R4

R3: the build passed and previews exist, nothing was seen; the report says which states were never
looked at. R4: the build itself could not run; the report says exactly that and why.
