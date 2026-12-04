# iOS: channels (phase 0) and the project edit (phase 3)

Edits the iOS project: `project.yml` and its xcconfigs for XcodeGen, the `.xcodeproj` through
`scripts/xcodeproj.rb` otherwise, plus the Info.plist keys below and, for a CocoaPods app, the files
`pod install` regenerates. Placeholders: `<target>` (the app target), `<id>` (a channel's bundle id),
`<Name>` (the display name), `<SETTING>` (the build setting the Info.plist host key reads),
`<DEV_HOST>`, `<STAGING_HOST>`.

Contents: Channels, XcodeGen, Plain .xcodeproj, CocoaPods, Version and encryption keys, Signing model,
Gate, Idempotency.

## Channels

Staging is optional (SKILL.md phase 0 step 5, off by default). Without it, read every staging part of
this file as absent: map and create only dev and prod (`Dev`, or `DevRelease`), add no `Staging`
configuration or xcconfig, and skip `<STAGING_HOST>`. An existing staging-like configuration then stays
unmapped, and the gate checks it as unchanged.

Read the app target's configurations with `-showBuildSettings` (detect.sh prints each one's bundle id,
signing and `SWIFT_OPTIMIZATION_LEVEL`); xcconfig files alone mislead, since a target-level setting
silently wins over them. A channel needs a **release-type** configuration (optimized, no `DEBUG`
condition, not the one the scheme's Run action uses): ad hoc and App Store builds are distribution
builds, and the configuration gets manual match signing, which would break running it from Xcode.

| The app has | dev, staging | prod | This run adds |
|---|---|---|---|
| Debug and Release only | new `Dev`, `Staging`, copies of Release | `Release` | the two configurations |
| release-type configurations named for environments, each with its own bundle id | those | the store one (`Release`) | signing and the version keys only |
| environment configurations that are debug-type (a `Dev` people run against the dev server) | new `DevRelease`, `StagingRelease`, copies of Release with that environment's bundle id and host | `Release` | the two configurations |
| several app targets, or environments split by target or scheme instead of configuration | ask | ask | as agreed |

Created configurations take `<prod id>.dev` and `<prod id>.staging`. The two platforms need not share
suffixes (Firebase registers each platform's apps separately), so an Android `qa` flavor next to an iOS
`Staging` configuration is fine. Environment names are the Android ones (android.md). Keep the names this table gives: a local Swift
package is built with the flags its configuration *name* implies (measured on Xcode 26.5: a copy named
`QA` builds the package optimized, a copy named `QADebug` unoptimized), and `Dev`, `Staging`,
`DevRelease`, `StagingRelease` all build it as release, like the copies of Release they are.

The host key is an Info.plist entry whose value is `$(<SETTING>)` with a URL-ish name (detect.sh prints
them as `host-like Info.plist keys`). Record the key as `IOS_API_KEY` and set `<SETTING>` per channel; the
lanes read the key back from the archived app. None: leave it empty (no host check, and the report says
so). A host chosen in Swift code (`#if DEBUG`, a constants file) counts as none.

## XcodeGen (`project.yml`)

The layout `mobile:ios-bootstrap` makes (target settings in `project.yml`, per-configuration
`Config/<Name>.xcconfig` with `API_BASE_URL`). Four changes; leave every other line as it is. If the
target has no `configFiles`, put what the xcconfig lines below set into `settings.configs.<Config>`
instead.

**1. Top level, after `name:`**, declare the configurations (without this XcodeGen only makes Debug and
Release):

```yaml
configs:
  Debug: debug
  Dev: release
  Staging: release
  Release: release
```

**2. App target `configFiles`**, the two new files between Debug and Release:

```yaml
    configFiles:
      Debug: Config/Debug.xcconfig
      Dev: Config/Dev.xcconfig
      Staging: Config/Staging.xcconfig
      Release: Config/Release.xcconfig
```

**3. App target `settings.base`**: the version and encryption keys (below) that are missing.

**4. App target `settings`**, a `configs:` map after `base:` (same indentation) for the per-channel ids
and names:

```yaml
      configs:
        Dev:
          PRODUCT_BUNDLE_IDENTIFIER: <dev id>
          INFOPLIST_KEY_CFBundleDisplayName: "<Name> Dev"
        Staging:
          PRODUCT_BUNDLE_IDENTIFIER: <staging id>
          INFOPLIST_KEY_CFBundleDisplayName: "<Name> Staging"
```

They go in `project.yml`, not the xcconfigs, because target settings outrank the target's xcconfig and
`PRODUCT_BUNDLE_IDENTIFIER` is already a target setting. XcodeGen matches these keys by substring,
case-insensitive, unless a configuration has exactly that name; `Dev` and `Staging` are exact.

`Config/Dev.xcconfig`:

```
// Dev: ad hoc build for Firebase App Distribution (mobile-release). Signed on CI with the
// fastlane match profile; DEVELOPMENT_TEAM is passed by the lane. Like Release, it does not include
// Local.xcconfig, so a developer's local port never ships.
API_BASE_URL = https:/$()/<DEV_HOST>
INFOPLIST_FILE = Config/Info.plist
CODE_SIGN_STYLE = Manual
CODE_SIGN_IDENTITY = Apple Distribution
PROVISIONING_PROFILE_SPECIFIER = match AdHoc $(PRODUCT_BUNDLE_IDENTIFIER)
```

`Config/Staging.xcconfig` the same with `Staging:` in the comment and `<STAGING_HOST>`. Copy the lines
Release.xcconfig has besides the host and signing (here `INFOPLIST_FILE`). `Config/Release.xcconfig`:
append the three signing lines with `match AppStore`, and when phase 0 got a real prod host, replace
the placeholder on its `API_BASE_URL` line with `https:/$()/<PROD_HOST>` and delete the `// TODO before
the first release build` comment. Keep the `/$()/`: xcconfig reads `//` as a comment even inside a value.

The signing lines live in the app target's xcconfigs (or target settings) on purpose. Passed on the
`xcodebuild` command line they would also apply to the Swift package targets and break their build; in
the xcconfig they beat XcodeGen's default `CODE_SIGN_IDENTITY = iPhone Developer` (measured with
`-showBuildSettings`). Do not touch the test target, the scheme, `options.bundleIdPrefix`, or
`projectFormat` (a newer format has been reported to make Xcode reject the `ad-hoc` export name fastlane
still uses).

## Plain .xcodeproj

`scripts/xcodeproj.rb` edits the project with the `xcodeproj` gem fastlane already bundles, so run it
through the mobile dir's bundle (phase 1 installed it). It loads and saves Xcode 16+ projects
(synchronized folders, objectVersion 77) and a re-run is a no-op. Its first save also normalizes the file
the gem's way: empty `packageProductDependencies = ( );` lists go and synchronized groups get an empty
`exceptions` list. That is harmless and the next Xcode save keeps it; leave it, don't hand-revert it.

```bash
cd <mobile dir>
x() { bundle exec ruby <this skill>/scripts/xcodeproj.rb "$@"; }   # a function, so zsh splits nothing
P=<IOS_PROJECT>
x info $P                                     # targets, configurations with ids and xcconfigs, shared schemes
x add-config $P Dev Release                   # only for configurations this run creates
x add-config $P Staging Release
x set $P <target> Dev PRODUCT_BUNDLE_IDENTIFIER=<dev id> "INFOPLIST_KEY_CFBundleDisplayName=<Name> Dev" \
  CODE_SIGN_STYLE=Manual "CODE_SIGN_IDENTITY=Apple Distribution" "PROVISIONING_PROFILE_SPECIFIER=match AdHoc <dev id>" \
  "<SETTING>=https://<DEV_HOST>" INFOPLIST_KEY_ITSAppUsesNonExemptEncryption=NO
x set $P <target> Staging ...                 # the same with the staging values
x set $P <target> Release CODE_SIGN_STYLE=Manual "CODE_SIGN_IDENTITY=Apple Distribution" \
  "PROVISIONING_PROFILE_SPECIFIER=match AppStore <prod id>" INFOPLIST_KEY_ITSAppUsesNonExemptEncryption=NO
x share-scheme $P <target>                    # only when no shared scheme builds the target
```

- `add-config` copies the source configuration for the project and every target (build settings and
  base xcconfig), which is what Xcode's "Duplicate Release Configuration" does.
- `set` writes target-level settings on one configuration. It also removes a conditional variant of a
  key it sets (`CODE_SIGN_IDENTITY[sdk=iphoneos*] = iPhone Developer`, common in older projects): that
  variant wins over the plain key where its condition matches (measured), so the value would not apply.
  It prints every change; put them in the report.
- `INFOPLIST_KEY_CFBundleDisplayName` applies only with `GENERATE_INFOPLIST_FILE = YES`. With a hand-kept
  Info.plist whose `CFBundleDisplayName` is a literal, skip the name (report that the channels share it).
- A host setting value in the project file is a plain `https://host`; the `/$()/` trick is only for
  xcconfig files. When the app keeps its hosts in per-configuration xcconfigs, the new configurations
  inherit Release's xcconfig and the channel host lives in the target settings instead: it works, but
  say in the report where each channel's host now sits. Leave the host out when the app has none, and for a mapped configuration that already
  has its own.
- Without a shared scheme `xcodebuild -list` still shows one (Xcode makes it up locally), but CI does not
  have it: check `xcshareddata/xcschemes/` on disk, which is what `verify.sh layout` does. A scheme
  `share-scheme` makes builds, runs and archives the app; it has no test action.

## CocoaPods

A Pods app is a plain `.xcodeproj` plus a workspace, so edit the project as above, then regenerate the
Pods for the new configurations right away, from the iOS dir through the mobile dir's bundle (phase 1
put `cocoapods` in it at the `Podfile.lock` version):

```bash
cd <ios dir> && BUNDLE_GEMFILE=<mobile dir>/Gemfile bundle exec pod install > <mobile dir>/.mobile-release/pod-install.log 2>&1; echo "rc=$?"
```

Measured with CocoaPods 1.17 and Xcode 26.5:
- Until `pod install` runs, a new configuration does not build (`Unable to load contents of file list:
  ...Pods-<target>-frameworks-Staging-input-files.xcfilelist`), and nothing warns about it.
- `pod install` treats every configuration not named exactly `Debug` as release, which is right for
  copies of Release, so the Podfile needs no `project ... 'Dev' => :release` line. Adding one would change
  the Podfile checksum and make CI's install fail in deployment mode until `Podfile.lock` is refreshed.
- It writes `Pods-<target>.dev.xcconfig` and `.staging.xcconfig` under the untracked `Pods/` and points the
  new configurations' base xcconfig at them: an 8-line `project.pbxproj` change that belongs in the
  commit with the configurations. `Podfile.lock` and the workspace do not change.
- The lanes run the same install (`cocoapods` action) before each build, so CI works from a clean
  checkout with `Pods/` untracked.
- `verify.sh baseline` runs this install too, before any edit. If that alone changes a tracked file, the
  bundle's CocoaPods differs from the one that last integrated the project: report the change as
  CocoaPods' own, separate from this skill's edits.

The CocoaPods trunk stops taking new podspecs from 2026-12-02; installing existing pods keeps working,
so this pipeline is not affected. Say so if the user asks about adding pods later.

## Version and encryption keys

- **Build number.** The lanes pass `CURRENT_PROJECT_VERSION=<epoch minutes>` to `xcodebuild`. The
  archived `CFBundleVersion` follows it only when the target sets `CURRENT_PROJECT_VERSION` and its
  Info.plist (generated, or a file with `$(CURRENT_PROJECT_VERSION)`) reads it. A hand-kept Info.plist
  with a literal `CFBundleVersion` gets `$(CURRENT_PROJECT_VERSION)` instead, and `CFBundleShortVersionString`
  `$(MARKETING_VERSION)` the same way, with both settings set on the target when missing (`1` and the
  literal version it had). `verify.sh ios` archives with `4242` and reads it back, so it catches this.
  With `GENERATE_INFOPLIST_FILE` and neither setting, the built Info.plist has no version at all
  (measured), and App Store Connect rejects it: set `MARKETING_VERSION` to the version the app shows
  (the Android `versionName` when both apps exist, else `1.0.0`) and `CURRENT_PROJECT_VERSION` to `1`.
- **Encryption.** `ITSAppUsesNonExemptEncryption = NO`, so TestFlight uploads do not stop at the export
  compliance questionnaire: `INFOPLIST_KEY_ITSAppUsesNonExemptEncryption = NO` with a generated Info.plist,
  on the three channel configurations of a plain project (the others stay as they were) or in
  `settings.base` for XcodeGen, else `plutil -insert ITSAppUsesNonExemptEncryption
  -bool NO <Info.plist>` (or `-replace` when present with another value: report that one, the user
  may have a reason). `NO` is right for an app that only uses HTTPS; RELEASE.md says when to change it.

## Signing model

fastlane match with git storage: one Apple Distribution certificate shared by the App Store and ad hoc
profiles, encrypted in a private repo. CI fetches it read-only (`setup_ci` turns on `MATCH_READONLY`),
so nightly builds need no App Store Connect key. The channel configurations name match's profiles
(`match AdHoc <id>`, `match AppStore <id>`) with manual signing; Debug and every configuration no channel
uses keep their automatic signing, so Xcode and the simulator work exactly as before. The prod
configuration is also what a scheme's Archive and Profile actions use, so archiving from Xcode on a Mac
needs the App Store profile installed once (`fastlane match appstore --readonly` with the app id, match
repo and team from `CONFIG`); RELEASE.md
says so. The `certs` lane
creates the assets once from a Mac; `sync_devices` refreshes the ad hoc profiles when testers add
iPhones, because a read-only CI run ignores `force_for_new_devices`.

Not Xcode automatic signing with an API key: cloud signing needs an Admin key on every CI run, and
automatic archives create a new "Created via API" development certificate on each fresh runner.

Firebase on iOS is ad hoc only: an ad hoc build installs only on devices whose UDID is in the profile,
100 per product family per membership year. TestFlight needs no UDIDs, which is why prod goes there.
App extensions (widgets, notification services) need their own profiles: out of scope; stop and report
when the app target embeds one.

## Gate

`bash <this skill>/scripts/verify.sh <ROOT> ios`. It regenerates the project (XcodeGen) or installs the
pods (CocoaPods) the way the lanes do, reads `-showBuildSettings` for each channel configuration (bundle
id, manual signing, the match profile name) and checks every configuration no channel uses is as the
baseline recorded it, archives the staging configuration (dev without staging) unsigned for `generic/platform=iOS` with
`CURRENT_PROJECT_VERSION=4242` and reads the built Info.plist (id, version, build number, encryption
key, the host key when there is one), and runs a Debug simulator `build-for-testing` when the app has a
Debug configuration. No simulator runtime is needed for any of it.

## Idempotency

A channel configuration that already has `PROVISIONING_PROFILE_SPECIFIER = match ...`: this phase ran
before. Check each setting separately; `add-config` and `set` skip what is already there. Configurations
with other names, or a channel configuration with other signing (another profile, a team's own match
setup), are the user's: leave them and report. The host values are the exception: a new host from the
user replaces the old one, and the report lists both.
