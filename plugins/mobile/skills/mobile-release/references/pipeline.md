# Phase 1: fastlane, workflows and the runbook

Contents: Render inputs, Ruby and the lockfile, What the lanes do, Workflow design, Connecting
accounts later.

## Render inputs

`scripts/render.sh <ROOT> KEY=VALUE...` writes seven files from `assets/`, never overwriting one, and
adds the missing lines to `<MOBILE_DIR>/.gitignore` (see its header). Values come from phase 0. Paths
other than `MOBILE_DIR` are relative to `MOBILE_DIR`, the directory that gets `fastlane/` (the lanes run
from there):

| Key | Value |
|---|---|
| `MOBILE_DIR` | relative to ROOT, `.` for the root: `apps/mobile` for a project-setup monorepo, `.` for a repo that is one app or holds `android/` and `ios/` at its root |
| `PLATFORMS` | `android`, `ios` or `android,ios`: the apps that exist. Blocks for a missing platform are dropped from every file |
| `STAGING` | `no` (the default) or `yes`, from phase 0 step 5. `no` renders dev as the only nightly channel and drops every staging line; the `*_STAGING_*` keys and `GROUP_STAGING` are then not needed. `yes` renders exactly what this skill wrote before the choice existed |
| `ANDROID_DIR`, `ANDROID_MODULE` | the Gradle root (`gradlew`, `settings.gradle[.kts]`), and the application module's directory under it (`app`, `phone`; `.` when the root project is the app) |
| `ANDROID_DEV_VARIANT`, `ANDROID_STAGING_VARIANT`, `ANDROID_PROD_VARIANT` | Gradle variant names from android.md "Channels" (staging only with `STAGING=yes`): `dev`, `staging`, `release` when this run creates build types; `devRelease`, `qaRelease`, `prodRelease` for mapped flavors |
| `ANDROID_DEV_ID`, `ANDROID_STAGING_ID`, `ANDROID_ID` | the application id each of those variants builds (prod last), suffixes included |
| `ANDROID_API_FIELD` | the String `buildConfigField` that holds the API host, or empty |
| `JAVA_VERSION` | `17` for Gradle below 8.5, else `21` (CI's `setup-java`) |
| `IOS_DIR` | the directory holding the `.xcodeproj` (and `project.yml` for XcodeGen) |
| `IOS_PROJECT`, `IOS_WORKSPACE` | the `.xcodeproj` path (the generated one for XcodeGen), and the `.xcworkspace` path for a CocoaPods app, else empty |
| `IOS_SCHEME`, `IOS_TARGET` | the shared scheme that builds the app, and the application target |
| `IOS_XCODEGEN`, `IOS_COCOAPODS` | `yes` or `no` |
| `COCOAPODS_VERSION` | with CocoaPods, the `COCOAPODS:` version in `Podfile.lock` (`1.17.0`); the Gemfile pins `~>` it, so only patch releases come in |
| `IOS_DEV_CONFIG`, `IOS_STAGING_CONFIG`, `IOS_PROD_CONFIG` | the configurations from ios.md "Channels", staging only with `STAGING=yes` (`Dev`, `Staging`, `Release` when created) |
| `IOS_DEV_ID`, `IOS_STAGING_ID`, `IOS_ID` | the bundle id each of those configurations builds (prod last) |
| `IOS_API_KEY` | the Info.plist key that carries the API host, or empty |
| `APP_NAME`, `APP_SLUG` | Android `app_name`, else the iOS display name; slug = lowercased, alphanumerics only (`Acme Shop` gives `acmeshop`) |
| `CRON`, `TIMEZONE`, `SCHEDULE` | `17 3 * * *`, `Asia/Seoul`, `03:17 (Asia/Seoul)` by default. Use an odd minute: schedules at the top of the hour are delayed most |
| `TAG_PREFIX` | `mobile-v` by default. Not bare `v`: in a monorepo the backend may tag `v*` too |
| `GROUP_DEV`, `GROUP_STAGING` | Firebase tester group aliases, `devs` and `qa` by default; `GROUP_STAGING` only with `STAGING=yes` |
| `XCODE_APP` | `Xcode_<version>.app` from the local `xcodebuild -version` (`Xcode 26.5` gives `Xcode_26.5.app`), the path GitHub's `macos-26` image uses. Check it before rendering: `curl -fsSL https://raw.githubusercontent.com/actions/runner-images/main/images/macos/macos-26-arm64-Readme.md \| grep -c "/Applications/<XCODE_APP>"`. Not listed: the closest 26.x it lists, and say so. `verify.sh ci` checks again |
| `APPLE_TEAM_ID`, `MATCH_GIT_URL`, `FIREBASE_*` | only if the user already has them; otherwise omit and they render as `TODO` |

A `differs` line means the file exists with other content. Read the rendered copy it names, tell the
user what differs, and leave their file alone, with one exception: a `Gemfile` that is the user's own
(an iOS team often has one for CocoaPods). Add to it the lines of the rendered copy it lacks (the
`fastlane` gem, `cocoapods` when rendered, the `Pluginfile` lines at the end) and report the lines added.
A gem it already pins at another version is the user's choice: keep theirs and report it.

## Ruby and the lockfile

From the mobile dir, with the Ruby found in phase 0 first on `PATH`:

```bash
mkdir -p .mobile-release
bundle config set --local path vendor/bundle      # gems stay in the gitignored vendor/bundle
bundle lock --add-platform arm64-darwin x86_64-linux > .mobile-release/bundle-lock.log 2>&1; echo "rc=$?"
bundle install > .mobile-release/bundle-install.log 2>&1; echo "rc=$?"
```

Both platforms go in the lockfile because the Android jobs run on Linux and the iOS jobs on macOS;
`ruby/setup-ruby` installs in deployment mode and refuses a platform the lockfile lacks. The local
platform (`arm64-darwin-20` and the like) and others Bundler adds on its own (musl, aarch64) may be
listed too; that is harmless, leave them. `.ruby-version` pins
the Ruby CI installs; the Gemfile has no `ruby` line, so a different local patch is fine. `Gemfile`,
`Gemfile.lock`, `.ruby-version` and `fastlane/Pluginfile` belong in git; the user commits them, this
skill does not. Do not use `fastlane add_plugin`: it prompts and replaces its own process with
`bundle install`.

Never point this at macOS system Ruby (2.6) or a bare `gem` on `PATH` without checking what it is:
one machine had `~/.local/bin/gem` belonging to an unrelated Python CLI.

## What the lanes do

Every lane checks its inputs before building, in this order: the channel argument, the `CONFIG`
values it needs (`still TODO`), the environment variables it needs (`Missing environment
variables: ...`, all names at once). That order is what lets `verify.sh` prove each lane parses and
reaches its own checks with no credentials at all. After building, each lane prints
`<platform> <channel>: <host setting> = ...` (or that the app has no host setting, and skips the check) and refuses to upload a build against a host no tester can
reach: the `.invalid` placeholder, other RFC 2606 / 6761 names (`.test`, `.example`, `example.com`)
and local hosts. `upload:false` turns the refusal into a warning and skips the upload.

| Lane | Builds | Uploads to | Needs |
|---|---|---|---|
| `android firebase env:<dev or staging>` | `:<module>:assemble<Variant>` of that channel, APK (found through `output-metadata.json`) | Firebase, the channel's group | `ANDROID_*` signing, Firebase credentials |
| `android play` | `:<module>:bundle<Variant>` of prod, AAB (jarsigner-verified) | Play internal track, `play_release_status` | `ANDROID_*`, `PLAY_JSON_KEY_PATH` |
| `ios firebase envs:dev,staging` | ad hoc IPA per channel configuration (after `xcodegen generate` or `pod install` when the app uses them) | Firebase | `MATCH_PASSWORD` (+ repo auth on CI), Firebase credentials |
| `ios testflight` | App Store IPA of the prod configuration | TestFlight, no wait for processing | `MATCH_*`, `ASC_*`; stops first if there is no app icon |
| `ios certs` | nothing | the match repo (creates assets) | `MATCH_PASSWORD`, `ASC_*`, write access |
| `ios sync_devices` | nothing | Apple devices, the match repo | as `certs`, plus Firebase credentials |

Facts the lanes encode, so nobody "fixes" them back:
- `upload_to_play_store` defaults to the **production** track; the lane passes `track: "internal"`.
- Firebase gets **APKs**: an AAB needs the Firebase project linked to Play and a published Play app with
  the same package name, which `.dev` and `.staging` never have.
- gym only accepts the legacy export names `ad-hoc` and `app-store`; Xcode 26 still takes them as
  deprecated aliases of `release-testing` and `app-store-connect`.
- Build numbers are UTC epoch minutes for every channel and platform: no state, always increasing,
  far under Play's 2,100,000,000 cap. Firebase and TestFlight both ignore or reject a repeated number.
- The App Store Connect key travels as `ASC_KEY_*`, never `APP_STORE_CONNECT_API_KEY`: pilot reads that
  name as a Hash option and fails with `'api_key' value must be a Hash!`.
- No `fastlane/.env*` files: `--env` loads them with overload and would overwrite CI secrets of the
  same name. fastlane also loads `.env` and `.env.default` from `fastlane/`, or else from its parent
  (the mobile dir), with plain `Dotenv.load`, which never overrides a variable already set; a user's
  `.env` there is theirs, and `verify.sh hygiene` only notes it.

## Workflow design

- **Nightly skip.** The `changes` job takes the head SHA of the last successful nightly
  (`gh run list --status success`) and diffs each platform's paths plus the shared fastlane files.
  A failed night does not move that base, so the next night retries. `force` overrides.
- **Not configured yet.** The same job skips a platform, with a notice instead of a failure, while
  the Fastfile `CONFIG` ids it needs are still `TODO` or its GitHub secrets are not all set (the step
  sees only whether each secret exists). Committing the workflows before the accounts exist therefore
  costs nothing per night. The commit that fills `CONFIG` touches `fastlane/`, so the next
  night builds; secrets added later count from the next night something changed, or a `force` run.
- **iOS channels in one job.** dev and staging build back to back on one macOS runner; Android runs a
  matrix on Linux. macOS minutes cost about ten times Linux minutes on private repos.
- **Firebase credentials.** If the repo variable `GCP_WIF_PROVIDER` is set, `google-github-actions/auth`
  uses Workload Identity Federation; otherwise the base64 service account key secret is decoded to
  `GOOGLE_APPLICATION_CREDENTIALS`. Organizations created since 2024-05-03 block key creation by
  default, which is why both paths exist.
- **Pinned versions.** Action majors as of 2026-10: `actions/checkout@v7`, `actions/setup-java@v6`,
  `gradle/actions/setup-gradle@v6` with `cache-provider: basic` (the v6 default cache is a proprietary
  component), `ruby/setup-ruby@v1`, `google-github-actions/auth@v3`. `runs-on: macos-26` with an
  explicit `DEVELOPER_DIR`, because the image's default Xcode moves.
- **Paths come from the layout.** Every `working-directory` is the mobile dir, and the change check
  diffs the Android and iOS dirs from `CONFIG` (a repo whose root is the app diffs everything). The iOS
  job installs `xcodegen` only for an XcodeGen app; a CocoaPods app gets its pods from the lane
  (`cocoapods` action, through the bundle), so a local lane run does the same.
- **No `concurrency.queue`.** actionlint 1.7.12 rejects it.
- **The release workflow does not skip.** A `mobile-v*` tag pushed before the one-time setup fails at
  the lane's `still TODO` check on purpose: a release attempt should be loud, a nightly should not.

## Connecting accounts later

The scaffold is done when the gates pass; uploads start when RELEASE.md's one-time setup is done.
That setup, and filling the `CONFIG` ids it produces, is `mobile:mobile-release-connect`: it does the
CLI and console steps with the user and moves every secret through the Keychain. When the user comes
back here with new hosts, a new schedule or other values this skill owns, this is a resume: edit those
lines (the new value replaces the old; report both), re-run `verify.sh`, and report. Never ask for or
handle secret values.

A first real upload is outward-facing: run one only on an explicit yes in the current turn, never in
a non-interactive run. The way to do it is the workflow itself,
`gh workflow run mobile-nightly.yml -f channel=dev -f force=true`, then `gh run watch`, because that
exercises the secrets exactly as the nightly will.
