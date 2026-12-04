# Phase 1: fastlane, the workflow and the runbook

Contents: Render inputs, Ruby and the lockfile, What the lanes do, Facts the lanes encode, Workflow design.

## Render inputs

`scripts/render.sh <ROOT> KEY=VALUE...` writes five files from `assets/`, never overwriting one, and adds
the missing lines to `<MACOS_DIR>/.gitignore` (the repo root's in a standalone app, the app's own in a
monorepo). Values come from phase 0:

| Key | Value |
|---|---|
| `MACOS_DIR` | the directory holding `project.yml`, relative to ROOT: `.` standalone, `apps/desktop/macos` in a monorepo. `fastlane/`, `Gemfile` and `RELEASE.md` go here |
| `PROJECT` | the generated `<name>.xcodeproj`, relative to `MACOS_DIR` |
| `SCHEME`, `TARGET` | the scheme that builds the app (XcodeGen's `schemes:` entry) and the application target |
| `APP_ID` | the app target's `PRODUCT_BUNDLE_IDENTIFIER` |
| `APP_NAME` | the display name (`INFOPLIST_KEY_CFBundleDisplayName`) |
| `API_KEY` | the Info.plist key carrying the API host (`API_BASE_URL`), or empty |
| `TAG_PREFIX` | `macos-v` by default |
| `XCODE_APP` | `Xcode_<version>.app` on GitHub's `macos-26` image (SKILL.md phase 0 step 6) |
| `CRON`, `TIMEZONE` | both empty by default (no scheduled check); both set to add one |
| `APPLE_TEAM_ID`, `MATCH_GIT_URL` | only if the user already has them; otherwise omit and they render as `TODO` |

A `differs` line means the file exists with other content. Read the rendered copy it names, tell the user
what differs, and leave their file alone. A `Gemfile` that is the user's own gets the `fastlane` line added
if it lacks it; report the line.

## Ruby and the lockfile

From the mac dir, with the phase 0 Ruby first on `PATH`:

```bash
mkdir -p .macos-release
bundle config set --local path vendor/bundle
bundle lock --add-platform arm64-darwin > .macos-release/bundle-lock.log 2>&1; echo "rc=$?"
bundle install > .macos-release/bundle-install.log 2>&1; echo "rc=$?"
```

Every job runs on macOS, so `arm64-darwin` is the one platform CI needs (`ruby/setup-ruby` installs in
deployment mode and refuses a platform the lockfile lacks). Bundler also lists the local platform and
`ruby`; leave them. `Gemfile`, `Gemfile.lock` and `.ruby-version` belong in git; the user commits them.
Measured 2026-10-19: fastlane 2.241.1 installs (104 gems) and lists its lanes on Ruby 4.0.7.

## What the lanes do

Every lane checks its inputs before building, in this order: the `CONFIG` values it needs (`still TODO`),
then the environment variables (`Missing environment variables: ...`, all names at once). That order lets
`verify.sh` prove each lane parses and reaches its own checks with no credentials.

| Lane | Builds | Then | Needs |
|---|---|---|---|
| `mac testflight` | `xcodegen generate`, match `appstore` (+ installer cert), archive Release, export `app-store` to a `.pkg` | `upload_to_testflight(pkg:, app_platform: "osx")`, no wait for processing | `MATCH_*`, `ASC_*`; stops first if there is no app icon |
| `mac developer_id` | match `developer_id`, archive DeveloperID, export `developer-id` to the re-signed `.app`, check the hardened runtime flag | notarize and staple the app, wrap it in a `.dmg` (`hdiutil`, with an Applications link), sign the dmg with `--timestamp`, notarize and staple the dmg | `MATCH_*`, `ASC_*` |
| `mac certs` | nothing | creates the App Store and installer certificates and both profiles in the match repo | `MATCH_PASSWORD`, `ASC_*`, write access, the Developer ID certificate already imported |

`upload:false` on the first two builds and signs (match still needs `MATCH_PASSWORD`) but skips the upload
and both notarizations; `developer_id upload:false` still produces the signed dmg. After building, each lane
prints `<output>: <API key> = ...` and refuses to upload against a placeholder, reserved or local host.

## Facts the lanes encode

Checked against the fastlane source (2.241.1, cloned 2026-10-19) and, where marked, measured. None of the
uploads, signing with real certificates or notarizations has run; they need the accounts.

- gym's `export_method` accepts `app-store` and `developer-id` (`gym/lib/gym/options.rb`). For a Mac app
  it exports through `xcodebuild -exportArchive` and returns the `.pkg` it finds, else the exported `.app`
  (`package_command_generator_xcode7.rb`, `binary_path`), so the lanes check the extension.
- The `.pkg` is signed with the installer certificate Xcode picks: gym only passes `installerSigningCertificate`
  when `installer_cert_name` is set, and Xcode is expected to default to an automatic selector matching the
  method. Neither read from `xcodebuild -help` here (no Xcode on the machine) nor measured; if the export
  complains about the installer identity, set `installer_cert_name: "3rd Party Mac Developer Installer"`.
- pilot takes `pkg:` and `app_platform: "osx"` (`pilot/lib/pilot/options.rb`). Without `app_platform`, pilot
  prefers an `.ipa` in the working directory when both exist (`build_manager.rb` warns about it).
- match: `platform: "macos"`, `type: "appstore"` with `additional_cert_types: ["mac_installer_distribution"]`,
  `type: "developer_id"` (`match/lib/match/options.rb`, `module.rb`). Profiles are named
  `match AppStore <id> macos` and `match Direct <id> macos` (`generator.rb`). After a `developer_id` run
  match sets `sigh_<id>_developer_id_macos_certificate-name`, the identity the lane signs the dmg with
  (`utils.rb`). Developer ID certificates are not renewable with an API key (`runner.rb`); whether one can
  be created with one was not measured.
- `notarize(package:, api_key:)` runs `xcrun notarytool submit --wait` with the key, zips an `.app` first,
  and staples unless `skip_stapling` (`fastlane/lib/fastlane/actions/notarize.rb`). A `.dmg` goes up as is.
  The app is notarized and stapled before it goes in the dmg, so it opens offline after being copied out;
  the dmg is notarized too, so the download itself passes Gatekeeper. Two submissions per release.
- `codesign -dv` prints the hardened runtime as a flag list, `flags=0x10002(adhoc,runtime)` for an ad hoc
  signature (measured with `codesign -o runtime`), so the lane matches `flags=...runtime`, not one spelling.
- `hdiutil create -srcfolder <dir> -format UDZO` with an `/Applications` symlink, then `codesign` of the dmg:
  measured with a stub app and an ad hoc signature.
- The App Store Connect key travels as `ASC_KEY_*`, never `APP_STORE_CONNECT_API_KEY` (pilot reads that
  name as a Hash option; mobile-release's pipeline.md).
- XcodeGen 2.46 gives a `DeveloperID: release` configuration the release presets (`-O` at project level) and
  `Config/DeveloperID.xcconfig` as the app target's base (measured from the generated project).

## Workflow design

- **One workflow, `macos-release.yml`, on `macos-26`.** A `macos-v*` tag runs `testflight` and `developer-id`
  in parallel; `workflow_dispatch` picks `both`, one of them, or `check`. The tag run attaches the dmg to the
  GitHub Release of that tag (`gh release create --verify-tag --generate-notes` when there is none yet, then
  `gh release upload --clobber`, so a re-run replaces the asset). Only that job gets `contents: write`. A
  manual run builds and notarizes but publishes nothing, so a test run never creates a release.
- **The check job** builds and tests Debug with no account (`xcodegen generate`, `xcodebuild test`). It runs
  on `check`, and on a schedule only when `CRON` was rendered: there is no beta channel to feed nightly,
  and macOS minutes are the expensive ones.
- **No skip-unchanged logic** like mobile-nightly's: a release attempt before the one-time setup fails at the
  lane's `still TODO` check on purpose.
- **Pinned versions** as mobile-release's pipeline.md: `actions/checkout@v7`, `ruby/setup-ruby@v1`, an explicit
  `DEVELOPER_DIR`. xcodegen comes from Homebrew on the runner.
- **Concurrency per ref**, never cancelled: two tags can release in parallel, a re-run of the same tag waits.
- **Coexisting with mobile-release.** Different directory, workflow, tag prefix and Fastfile marker
  (`written by mobile:macos-release`), so neither skill's detection takes the other's files. The same secret
  names on purpose: one App Store Connect key and one match repo serve both.
