# Phase 4: Verify

Prove it runs; do not assert it. All commands from `MACOS_ROOT`, with `DEVELOPER_DIR`
exported when xcode-select points at CommandLineTools and Xcode is installed
(`references/dependencies.md`).

Test layout recap: Swift Testing everywhere (`import Testing`, `@Test`, `#expect`).
`Packages/Tests/AppFeatureTests` covers the logic (`swift test`, and it is in the scheme).
`AppTests/` holds tests that need the built app bundle, such as reading `Info.plist`. No
simulator is involved: the Mac is the destination.

## Full ladder (Xcode installed)

```bash
case $(xcode-select -p) in */CommandLineTools) export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer ;; esac
DEST="platform=macOS,arch=$(uname -m)"
APP=.build/DerivedData/Build/Products/Debug/MyApp.app

# 1. Lint. Lists paths explicitly so .build/ checkouts are never linted.
xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests

# 2. Build, signed to run locally (CODE_SIGN_IDENTITY = - from Config/Debug.xcconfig)
xcodebuild -project MyApp.xcodeproj -scheme MyApp -configuration Debug -destination "$DEST" \
  -derivedDataPath .build/DerivedData build > .build/build.log 2>&1; echo "rc=$?"

# 3. The env value really reached the bundle
plutil -p "$APP/Contents/Info.plist" | grep API_BASE_URL     # "http://localhost:<API_PORT>"

# 4. The sandbox and the network entitlement are in the signature
ENT=$(codesign -d --entitlements - "$APP" 2>/dev/null)
echo "$ENT" | grep -q com.apple.security.app-sandbox && echo "$ENT" | grep -q com.apple.security.network.client \
  && echo "entitlements ok"

# 5. Test: package tests plus the hosted app test
rm -rf .build/test.xcresult
xcodebuild -project MyApp.xcodeproj -scheme MyApp -destination "$DEST" \
  -derivedDataPath .build/DerivedData -resultBundlePath .build/test.xcresult \
  test > .build/test.log 2>&1; echo "rc=$?"
xcrun xcresulttool get test-results summary --path .build/test.xcresult > .build/test-summary.json
plutil -extract totalTestCount raw .build/test-summary.json   # 4
plutil -extract failedTests raw .build/test-summary.json      # 0
```

Exit codes: run each build and test command above as
`<command> > .build/<step>.log 2>&1; echo "rc=$?"` (Operating principles in SKILL.md), never
piped. The `plutil -p ... | grep` value lookup is fine as is.

Why each piece is there:

- **`arch=$(uname -m)` in the destination.** A bare `platform=macOS` can match both the
  native and the Rosetta destination on Apple silicon; `xcodebuild` then warns and picks
  one. Naming the host's architecture removes the guess, and an Intel Mac gets `x86_64`.
- **Signed, not `CODE_SIGNING_ALLOWED=NO`.** The entitlements only exist in a signature,
  so an unsigned build tests an unsandboxed app (`references/project.md`). The ad-hoc
  identity needs no Apple team. If the build fails with a signing error, look for a
  `CODE_SIGN_IDENTITY` or `DEVELOPMENT_TEAM` line in `Config/Local.xcconfig` before
  touching the project.
- **The entitlement check reads the signature, not the file.** `Config/MyApp.entitlements`
  existing proves nothing if `CODE_SIGN_ENTITLEMENTS` is not wired; `codesign -d` shows
  what the built app actually carries.
- **`rm -rf .build/test.xcresult` first.** `xcodebuild` refuses to overwrite a result
  bundle, so without it every re-run (and every resume) fails here.
- **Count the tests.** An exit code of 0 with zero tests is possible when the scheme lost
  its test targets; the summary's top-level `totalTestCount` must be 4 (3 package, 1 app;
  the same suite counts 4 in `ios-bootstrap`'s measured run, so parameterized cases count once)
  with `failedTests` 0. Read them with `plutil -extract` as above, not by grepping the
  summary: its keys are alphabetical, so the per-device block (`devicesAndConfigurations`)
  comes before the top-level counts.
- **No window opens.** `xcodebuild test` launches the app as the test host and quits it;
  nothing needs a logged-in GUI beyond the user's session.

## Reduced ladder (no Xcode, by the user's choice)

Command Line Tools alone cannot run `xcodebuild`, but they can lint, test the package and
typecheck the app sources. Measured on 2026-10-19 with Command Line Tools for Swift 6.3.3 on
macOS 26.6: a plain `swift test` fails with `no such module 'Testing'`, because the CLT keeps
Swift Testing outside the default search paths. Pointing the compiler and the loader at it
works:

```bash
xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests

CLT=/Library/Developer/CommandLineTools/Library/Developer
(cd Packages && swift test -Xswiftc -F$CLT/Frameworks \
  -Xlinker -rpath -Xlinker $CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/usr/lib) \
  > .build/swift-test.log 2>&1; echo "rc=$?"                 # "3 tests in 1 suite passed"

xcrun swiftc -typecheck -parse-as-library -swift-version 6 -default-isolation MainActor \
  -target "$(uname -m)-apple-macos15.0" -sdk "$(xcrun --sdk macosx --show-sdk-path)" \
  -I Packages/.build/debug/Modules App/*.swift > .build/typecheck.log 2>&1; echo "rc=$?"

grep '^API_BASE_URL' Config/Local.xcconfig                   # env bridge, by file
```

The typecheck reads the modules the `swift test` line just built, so run it after that line.
It mirrors only the default isolation, not every flag Xcode passes, so a clean typecheck makes
a build failure unlikely, not impossible; that is one more reason the build stays `not run`.
Both rpaths are needed: with only the `Frameworks` one, the test bundle builds and then dies
loading `lib_TestingInterop.dylib`, which lives in `$CLT/usr/lib`. `-parse-as-library` is
required: without it `swiftc` treats the files as scripts and rejects `@main`. The
`-default-isolation MainActor` flag mirrors the app target's build setting.

Report `xcodebuild build`, the entitlement check and `xcodebuild test` as **not run**, with
the reason, `AppTests/` as not compiled, and the env bridge as `partial` (the file is
right, but nothing resolved the xcconfig include chain), and name the full ladder as the next step once Xcode is installed. The sandbox
in particular is unverified on this ladder: nothing here signs the app.

## Non-macOS host

Nothing above runs. Write the files, then report every check as not run and name the
command to run on a Mac (`xcodegen generate`, then the full ladder).

## Gate

Full ladder: all five steps green and the test summary shows the expected count. Reduced
ladder: every command green, and the report names the three Xcode checks as not run.
*Fallback:* on a build error, report the error and the phase most likely responsible
(missing package product: phase 2's `dependencies`; `http:` URL: phase 2's xcconfig `//`;
missing module `Testing`: phase 0's `DEVELOPER_DIR`, or the reduced ladder's flags;
entitlements missing from the signature: phase 2's `CODE_SIGN_ENTITLEMENTS`). Do not claim
completion.
