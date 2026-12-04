# Phase 4: Verify

Prove it runs; do not assert it. All commands from `IOS_ROOT`, with `DEVELOPER_DIR` exported when xcode-select points at
CommandLineTools (`references/dependencies.md`). Timings are from 2026-10-16 on Xcode 26.5, Apple silicon.
Re-measured 2026-10-21 on Xcode 27.1 (Swift 6.4, iOS SDK 27.1), fresh fixture: `swift test` 17 s
cold, simulator build 9 s cold, `xcodebuild test` 34 s on its first run on a just-booted iPhone
and 4 to 13 s after, the iOS package build 5 s, the typecheck under 1 s.

Test layout recap: Swift Testing everywhere (`import Testing`, `@Test`, `#expect`).
`Packages/Tests/AppFeatureTests` covers the logic and runs both on the Mac host (`swift
test`) and on the simulator (it is in the scheme). `AppTests/` holds tests that need the
built app bundle, such as reading `Info.plist`.

## Phase 0 probes (SKILL.md phase 0 runs these; kept here so the skill text holds no shell `$` fields)

`min=18.0` below is `project.md`'s `deploymentTarget`; bump both together (`scripts/run.sh` reads
`project.yml` itself). Versions compare part by part, so 18.4 beats 18.0 and 26.5.1 beats 26.5.

```bash
# A usable runtime: prints the newest available iOS runtime at or above the deployment target,
# exits 1 when there is none (an iOS 17 runtime does not count: the app cannot install on it)
xcrun simctl list runtimes available | awk -v min=18.0 '
  function cmp(a, b,   x, y, i) {
    split(a, x, "."); split(b, y, ".")
    for (i = 1; i <= 3; i++) if (x[i] + 0 != y[i] + 0) return x[i] + 0 < y[i] + 0 ? -1 : 1
    return 0
  }
  /^iOS / && cmp($2, min) >= 0 { r = $NF }
  END { if (r == "") exit 1; print r }'
```

The test simulator is picked with step 4's `UDID=...` command below, in phase 0, so the `Plan:`
line can say whether it will be booted or created.

## Full ladder (a simulator runtime is installed)

```bash
case $(xcode-select -p) in */CommandLineTools) export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer ;; esac

# 1. Lint (about 0.1 s). Lists paths explicitly so .build/ checkouts are never linted.
xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests

# 2. Build for the simulator, no signing (about 12 s cold)
xcodebuild -project MyApp.xcodeproj -scheme MyApp -configuration Debug \
  -destination 'generic/platform=iOS Simulator' -derivedDataPath .build/DerivedData \
  CODE_SIGNING_ALLOWED=NO build > .build/build.log 2>&1; echo "rc=$?"

# 3. The env value really reached the bundle
plutil -p .build/DerivedData/Build/Products/Debug-iphonesimulator/MyApp.app/Info.plist \
  | grep API_BASE_URL                       # "http://localhost:<API_PORT>"

# 4. The simulator: phase 0's UDID, or the pick when that is empty or no longer listed. The pick
#    is the first iPhone simctl lists on the newest runtime at or above the deployment target;
#    phase 0 runs this same block with UDID empty. Boot it, test (about 10 s on a booted device)
UDID="<phase 0's UDID; leave empty in phase 0>"
if [ -z "$UDID" ] || ! xcrun simctl list devices available | grep -qF "$UDID"; then
UDID=$(xcrun simctl list devices available | awk -v min=18.0 '
  function cmp(a, b,   x, y, i) {
    split(a, x, "."); split(b, y, ".")
    for (i = 1; i <= 3; i++) if (x[i] + 0 != y[i] + 0) return x[i] + 0 < y[i] + 0 ? -1 : 1
    return 0
  }
  /^-- iOS [0-9.]+ --/ { v = cmp($3, min) >= 0 ? $3 : ""; next }
  /^-- / { v = ""; next }
  v != "" && /iPhone/ && match($0, /\([0-9A-F-]+\)/) && (best == "" || cmp(v, best) > 0) {
    best = v; udid = substr($0, RSTART + 1, RLENGTH - 2)
  }
  END { print udid }')
fi
WAS_BOOTED=$(xcrun simctl list devices | grep "$UDID" | grep -c '(Booted)' || true)   # grep -c exits 1 when it counts 0
xcrun simctl bootstatus "$UDID" -b > .build/boot.log 2>&1; echo "rc=$?"
rm -rf .build/test.xcresult
xcodebuild -project MyApp.xcodeproj -scheme MyApp -destination "id=$UDID" \
  -derivedDataPath .build/DerivedData -resultBundlePath .build/test.xcresult \
  CODE_SIGNING_ALLOWED=NO test > .build/test.log 2>&1; echo "rc=$?"
xcrun xcresulttool get test-results summary --path .build/test.xcresult > .build/test-summary.json
plutil -extract totalTestCount raw .build/test-summary.json   # 5 on a fresh scaffold; at least 5 on a resume
plutil -extract failedTests raw .build/test-summary.json      # 0

# 5. The run script installs and launches the app on the same simulator (seconds: the build is
#    incremental), and the app is still running two seconds later (it did not crash at launch)
SIM_UDID="$UDID" NO_SIMULATOR_WINDOW=1 scripts/run.sh > .build/run.log 2>&1; echo "rc=$?"
grep '^Launched ' .build/run.log                               # Launched <BUNDLE_ID> on <UDID>
sleep 2; xcrun simctl spawn "$UDID" launchctl list | grep -cF "UIKitApplication:com.example.myapp["   # 1
if [ "$WAS_BOOTED" = 0 ]; then xcrun simctl shutdown "$UDID"; fi   # leave a simulator someone else booted alone
```

The `rm -rf .build/test.xcresult` before the test is not optional: `xcodebuild` refuses to
overwrite a result bundle, so without it every re-run (and every resume) fails here.

Exit codes: run each build and test command above as
`<command> > .build/<step>.log 2>&1; echo "rc=$?"` (Operating principles in SKILL.md), never
piped. The `plutil -p ... | grep` value lookup is fine as is.

Why each piece is there:

- **UDID, never a device name.** `name=iPhone 16` breaks with every Xcode release that
  ships a different device list. The UDID comes from what is installed right now. Runtimes
  below the deployment target (`min=18.0`, `IPHONEOS_DEPLOYMENT_TARGET`) are skipped, so the
  app can always install on the pick; versions compare part by part, so 26.5.1 beats 26.5.
  Among the iPhones on that runtime the first one simctl lists wins, which keeps the pick the
  same for a given Xcode instead of depending on UDID order. `scripts/run.sh` uses this pick.
- **No iPhone listed** (fresh runtime, deleted devices): create one, with the user's yes
  (it is a side effect):

  ```bash
  RUNTIME=$(<the "usable runtime" command from Phase 0 probes above>)
  for DTYPE in $(xcrun simctl list devicetypes | grep -oE 'com\.apple\.CoreSimulator\.SimDeviceType\.iPhone-[0-9A-Za-z-]+'); do
    UDID=$(xcrun simctl create "iPhone (bootstrap)" "$DTYPE" "$RUNTIME" 2>/dev/null) && break
  done
  ```

  The newest usable runtime, and the first iPhone type it accepts. A runtime supports only some
  types: on Xcode 27.1 the iOS 27.1 runtime takes only `iPhone Duo`, and the first listed
  type (`iPhone 18 Pro`) fails with `Incompatible device` (measured 2026-10-21).

- **Boot first.** Measured 2026-10-16: letting `xcodebuild test` boot a shut-down simulator
  passed on some runs and failed on others with `Simulator device failed to launch
  com.example.myapp ... reason: Busy ("Application failed preflight checks")`. With
  `simctl bootstatus -b` first, 4 of 4 consecutive runs passed, in about 5 s each instead of
  20 to 40 s. If that error still appears, `xcrun simctl shutdown "$UDID"`, boot again,
  and retry once; report it if the retry fails too. It is a simulator state problem, not a
  project defect, so do not edit the project over it.
- **`CODE_SIGNING_ALLOWED=NO`.** Simulator builds need no team; this keeps a missing
  `DEVELOPMENT_TEAM` from failing the gate.
- **Count the tests.** An exit code of 0 with zero tests is possible when the scheme lost
  its test targets; the summary's top-level `totalTestCount` must be 5 (4 package, 1 app) on a
  fresh scaffold, and at least 5 on a resume, where the team may have added tests, with
  `failedTests` 0. Read them with `plutil -extract` as above, not by grepping the
  summary: its keys are alphabetical, so the per-device block (`devicesAndConfigurations`,
  which can count the same tests twice) comes before the top-level counts.
- **The run script last, on the same UDID.** It is the only rung that installs and launches the
  app the way a developer will, and on a booted simulator with warm DerivedData it costs
  seconds. Its "nothing answers .../ping" warning is expected when no backend runs; it is not a
  failure (run-script.md). `simctl launch` returns once the process starts, so the `launchctl`
  line two seconds later is what shows the app survived launch: a bad `API_BASE_URL` hits
  `AppConfig`'s `fatalError` right there. The label is `UIKitApplication:<BUNDLE_ID>[<hex>]...`;
  matching the id as a fixed string up to its `[` keeps `com.example.myapp.tests` or a
  `com.example.myappclip` from counting.

## Reduced ladder (no simulator runtime, by the user's choice)

These need no runtime and still catch most mistakes. Report the simulator build and test as
**not run**, with the reason.

```bash
xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests
(cd Packages && swift test) > .build/swift-test.log 2>&1; echo "rc=$?"     # host run, about 13 s cold

SDK=$(xcrun --sdk iphonesimulator --show-sdk-path)
(cd Packages && swift build --sdk "$SDK" --triple arm64-apple-ios18.0-simulator \
  --scratch-path .build/ios-sim) > .build/ios-sim-build.log 2>&1; echo "rc=$?"   # package compiled for iOS, about 7 s
BIN=$(cd Packages && swift build --sdk "$SDK" --triple arm64-apple-ios18.0-simulator \
  --scratch-path .build/ios-sim --show-bin-path)                  # same args; prints the products dir
xcrun swiftc -typecheck -parse-as-library -swift-version 6 -default-isolation MainActor \
  -target arm64-apple-ios18.0-simulator -sdk "$SDK" \
  -I "$BIN" -I "$BIN/Modules" App/*.swift \
  > .build/typecheck.log 2>&1; echo "rc=$?"                                 # about 3 s

xcodebuild -project MyApp.xcodeproj -target MyApp -configuration Debug -showBuildSettings \
  | grep -E '^ +API_BASE_URL = '                                  # env bridge still checkable
bash -n scripts/run.sh; echo "rc=$?"                              # the run script parses; launching it needs a runtime
```

Two `-I` paths because the module layout depends on SwiftPM's build system. Xcode 26.5
(measured 2026-10-16) used the native one, which writes `AppFeature.swiftmodule` to `$BIN/Modules`
(`.build/ios-sim/arm64-apple-ios-simulator/debug/Modules`). Xcode 27.1 defaults to Swift Build,
which writes it to `$BIN` itself (`.build/ios-sim/out/Products/Debug-iphonesimulator`); the
old hard-coded `Modules` path fails there with `no such module 'AppFeature'`. swiftc ignores
the path that does not exist. Measured 2026-10-21 on Xcode 27.1, both engines
(`--build-system native` for the first).

`-parse-as-library` is required: without it `swiftc` treats the files as scripts and
rejects `@main` (`'main' attribute cannot be used in a module that contains top-level code`). The `-default-isolation MainActor` flag mirrors the app
target's build setting so the typecheck sees what Xcode would.

## Non-macOS host

Nothing above runs. Write the files, then report every check as not run and name the
command to run on a Mac (`xcodegen generate`, then the full ladder).

## Gate

Full ladder: all five steps green, the test summary shows the expected count, the run log has
a `Launched` line, and the app is still running two seconds later. Reduced ladder: every command green, and the report names the simulator
build, test and launch as not run.
*Fallback:* on a build error, report the error and the phase most likely responsible
(missing package product: phase 2's `dependencies`; `http:` URL: phase 2's xcconfig `//`;
missing module `Testing`: phase 0's `DEVELOPER_DIR`). Do not claim completion.
