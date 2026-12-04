# Phase 2: configurations, signing and the version keys

Edits the Mac app that `mobile:macos-bootstrap` made: `project.yml`, `Config/Release.xcconfig` and a new
`Config/DeveloperID.xcconfig`. All paths are relative to the mac dir (the one holding `project.yml`).
Placeholders: `<target>` (the app target), `<id>` (its bundle id). Leave every other line as it is.

Contents: Why a DeveloperID configuration, project.yml, Release.xcconfig, DeveloperID.xcconfig, Signing
model, Gate, Idempotency.

## Why a DeveloperID configuration

The two outputs need different signing on the same target: Mac App Store builds are signed with Apple
Distribution and an App Store profile, Developer ID builds with Developer ID Application, a Developer ID
profile and the hardened runtime. One configuration holds one set of signing settings, so a single Release
cannot serve both. The two ways around that both break something:

- **Signing on the `xcodebuild` command line** (`CODE_SIGN_IDENTITY=... PROVISIONING_PROFILE_SPECIFIER=...`
  per lane) applies to every target in the build, the local Swift package targets included, and those
  reject a provisioning profile. mobile-release measured this on iOS (its references/ios.md, signing
  lines); the Mac app links the same kind of local package, so the same applies here (not re-measured
  on macOS).
- **Re-signing after the archive** (`codesign --force` on the exported app) skips Xcode's export checks and
  means getting entitlements, nested code and the timestamp right by hand.

A third configuration, `DeveloperID`, costs one xcconfig of eight lines that includes Release, so the API
host and every other Release value live in one place. Its name contains neither `Debug` nor `Release`,
which matters twice: XcodeGen matches `settings.configs` keys by substring (mobile-release's ios.md), so a
`Release:` key there never leaks onto it, and Xcode builds the local Swift package with the flags the configuration name implies,
optimized for a name without `Debug` (measured by mobile-release on iOS with copies named `QA` and
`QADebug`). Release stays the Mac App Store configuration because it already is what Xcode's Archive
action uses.

Hardened runtime goes on `DeveloperID` only: notarization requires it, the Mac App Store does not. Turning it
on for Release as well is harmless and can be done later; it is left off to keep the App Store build as it
was apart from signing.

## project.yml

**1. Top level, after `options:`**, declare the configurations (without this XcodeGen only makes Debug and
Release):

```yaml
configs:
  Debug: debug
  Release: release
  DeveloperID: release
```

**2. App target `configFiles`**, the new file after Release:

```yaml
    configFiles:
      Debug: Config/Debug.xcconfig
      Release: Config/Release.xcconfig
      DeveloperID: Config/DeveloperID.xcconfig
```

**3. App target `settings.base`**, the keys that are missing:

```yaml
        MARKETING_VERSION: "1.0.0"
        CURRENT_PROJECT_VERSION: "1"
        INFOPLIST_KEY_ITSAppUsesNonExemptEncryption: NO
```

- With `GENERATE_INFOPLIST_FILE` and neither version setting the built Info.plist has no version at all
  (measured by mobile-release on iOS), and App Store Connect rejects it. The lanes pass
  `CURRENT_PROJECT_VERSION=<epoch minutes>` on the command line, which outranks the `"1"` here.
- `ITSAppUsesNonExemptEncryption = NO` keeps TestFlight uploads from stopping at the export compliance
  question. Right for an app that only uses HTTPS; RELEASE.md says when to change it.
- `INFOPLIST_KEY_LSApplicationCategoryType` is already there (the Mac App Store requires it); the seed's
  `public.app-category.productivity` is a placeholder the report lists.

The test target needs nothing: it gets a `DeveloperID` configuration with XcodeGen's defaults, and no lane
builds it in that configuration.

## Config/Release.xcconfig

Replace the bootstrap's comment line `// Distribution signing (Mac App Store or Developer ID) is set up by the release
pipeline.` and the `CODE_SIGN_IDENTITY = -` line after it with:

```
// Mac App Store build (mobile:macos-release): signed with Apple Distribution and the fastlane match
// App Store profile; DEVELOPMENT_TEAM is passed by the lane. Config/DeveloperID.xcconfig includes this file.
CODE_SIGN_STYLE = Manual
CODE_SIGN_IDENTITY = Apple Distribution
PROVISIONING_PROFILE_SPECIFIER = match AppStore $(PRODUCT_BUNDLE_IDENTIFIER) macos
```

When phase 0 got a real API host, replace the placeholder on the `API_BASE_URL` line with
`https:/$()/<host>` and delete its `// TODO before the first release build` comment. Keep the `/$()/`:
xcconfig reads `//` as a comment even inside a value.

## Config/DeveloperID.xcconfig

```
// Developer ID build (mobile:macos-release): Release with Developer ID signing and the hardened runtime,
// which notarization requires. Shipped as a notarized .dmg outside the Mac App Store. Like Release, it does
// not include Local.xcconfig, so a developer's local port never ships.
#include "Release.xcconfig"

CODE_SIGN_IDENTITY = Developer ID Application
PROVISIONING_PROFILE_SPECIFIER = match Direct $(PRODUCT_BUNDLE_IDENTIFIER) macos
ENABLE_HARDENED_RUNTIME = YES
```

Later assignments win in an xcconfig, so these three lines override Release's and `CODE_SIGN_STYLE = Manual`
and `API_BASE_URL` come from Release unchanged.

The profile names are match's: `match <AppStore|Direct> <id> macos` (fastlane's
`match/lib/match/generator.rb`, 2.241.1: the platform is appended for every platform but iOS, and
`Direct` is its name for Developer ID). A sandboxed Developer ID app could do without a profile; it
gets one anyway so a later capability that needs a profile (push, iCloud) does not change the signing
setup.

## Signing model

fastlane match with git storage, the same as mobile-release, so a repo with both pipelines keeps every
certificate in one encrypted repo behind one `MATCH_PASSWORD`. match's macOS support covers all of it
(fastlane 2.241.1 source): `platform: "macos"`, `type: "appstore"` with
`additional_cert_types: ["mac_installer_distribution"]` (the installer certificate that signs the
`.pkg`), and `type: "developer_id"` for the Developer ID Application certificate and its profile. CI fetches
read-only (`setup_ci` sets `MATCH_READONLY`), so builds need no App Store Connect key for signing; the key is
for the upload and for notarytool.

Importing `.p12` files into a CI keychain by hand was the alternative. It would need its own secrets per
certificate and a keychain script, and would split signing between two mechanisms in a repo that already
uses match for iOS. Nothing about macOS blocks match, so it stays.

The one asset match cannot make is the **Developer ID Application certificate**: Apple lets only the
Account Holder create it, and match does not renew it with an API key (`match/lib/match/runner.rb`: "Can't
renew developer_id certs with Connect API token. Account holder access is required."). Whether an Admin
API key can create one at all was not measured; plan for no. The Account Holder makes it once in Xcode and
`fastlane match import --type developer_id --platform macos` puts it in the match repo (RELEASE.md 3-2).
Only then can the `certs` lane create the Developer ID profile.

Debug keeps its ad hoc signing (`CODE_SIGN_IDENTITY = -`), so running from Xcode and `xcodebuild test`
work exactly as before. Archiving Release or DeveloperID from Xcode now needs the matching profile on that
Mac (RELEASE.md 3-4).

## Gate

`bash <this skill>/scripts/verify.sh <ROOT> project`. Without Xcode it checks the files: the `configs:`
section, the DeveloperID `configFiles` entry, the version, category and encryption keys, the entitlements
file (app-sandbox, network.client), each xcconfig's signing lines read the way xcconfig resolves them, and
that Debug is still ad hoc. With Xcode it also runs `xcodegen generate` and reads `-showBuildSettings` for
Release and DeveloperID (bundle id, manual signing, identity, profile name, hardened runtime on DeveloperID,
entitlements set, optimized) and Debug. Then `verify.sh <ROOT> build` archives Release unsigned with
`CURRENT_PROJECT_VERSION=4242` and reads the built Info.plist back (id, version, build number, encryption
key, category, the host key).

## Idempotency

`Config/DeveloperID.xcconfig` that exists: compare it with the block above and report differences instead of
rewriting it. A `configs:` section that already lists `DeveloperID`, or a Release.xcconfig whose signing lines
already name `match AppStore`, means this phase ran: check each line separately and add only what is missing.
Signing that names something else (another profile, Xcode automatic signing, a team's own setup) is the
user's: leave it, stop, and report it.
