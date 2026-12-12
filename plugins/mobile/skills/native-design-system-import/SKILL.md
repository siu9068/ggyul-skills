---
name: native-design-system-import
description: >-
  Turns brand references into one native token set: Compose M3 theme, SwiftUI DesignSystem, docs. Not for web (design-system-import).
  Measures screenshots, brand guides, Material Theme Builder exports, Figma or Tokens Studio
  variables, or web docs/design-system, maps them to M3 color roles, type, spacing and
  shape with dark and measured contrast, previews, waits for approval, writes Android
  ui/theme, the iOS DesignSystem target and docs/design-system/mobile/. Use for "이 앱
  스크린샷처럼 안드로이드 iOS 테마 맞춰줘", "모바일 디자인시스템 만들어줘", "Material Theme Builder 내보낸 걸로
  Compose 테마 적용해줘", "Figma 토큰 SwiftUI로 옮겨줘", "웹 디자인시스템을 모바일 앱에도 적용해줘", "apply our
  brand to the Android and iOS apps". Do NOT use for: Next.js or globals.css (design-system-import),
  scaffolding an app (android-bootstrap, ios-bootstrap), generating screen skills or harvesting design
  already in code (screen-creator-bootstrap, android/ios-screen-creator-bootstrap), building a screen now
  (android/ios-screen-creator), the whole chain (project-setup), skill edits (skill-ops).
---

# Native Design System Import (references to tokens to Compose and SwiftUI)

Someone hands you references and wants the native apps to look like them. The work is three
translations, and each fails in its own way when rushed:

1. **Reference to measurement.** A screenshot says "green". `sample.js` says `#2F6B4F` on the primary
   button of a 1290 px wide, 3x capture. Only the second can be checked later.
2. **Measurement to one token set.** The vocabulary is fixed: the Material 3 color roles, shared by
   both platforms, plus type, spacing, radius and elevation. Android renders the roles through
   `MaterialTheme`; iOS maps the same roles to asset-catalog colors or to the system colors it
   already has. The job is mapping, not inventing names.
3. **Tokens to something a person can approve.** A list of 36 hex values per mode is unreviewable.
   A page with light and dark side by side and every contrast ratio printed is reviewable in a minute.

This file is the control flow. Read the referenced file at the top of each phase. `<skill>` means
this skill's directory; its scripts run from there until phase 7 copies two of them into the repo.
`<scratch>` is the session scratchpad the system prompt names, if it names one, else a fresh
`mktemp -d`. It is never inside the repo, and the report names it (`scratch=` in the Plan line).
Files another run left in `<scratch>/ds-import/` are not inputs: use a new subfolder.

## Operating principles

- **Measure, don't estimate.** Every color, size and ratio traces to a sampled pixel
  (`scripts/sample.js`), a printed value, an exported token, or `contrast.js`. An estimated ratio reads
  exactly like a measured one six weeks later, which is what makes guessing expensive.
- **Sourced and proposed stay in separate tables.** "The brand guide prints this" is a fact; "this is
  `primaryContainer`" is a proposal. Mixing them lets a guess inherit the authority of a measurement.
- **One token set, two platforms.** Both apps use the same role names and values; each platform
  expresses them its own way. The brand owns color, type, radius and spacing; the platform owns
  navigation, system controls, sheets and font scaling (synthesis.md, Brand vs platform).
- **Dark is mandatory.** Mobile users switch to dark by system setting. A reference's dark palette
  wins; otherwise derive and label it.
- **Never overwrite a filled design system.** `docs/design-system/mobile/` is shared by both platforms
  and by the screen-creator bootstraps' harvest. Markers (`TODO(shared)`, `TODO(android)`,
  `TODO(ios)`, `TODO(macos)`) say which part is still open; a part without its marker is filled, and
  gets a proposed diff, never a rewrite. A tag does not say who owns the part: this import owns every
  marker in `tokens.md` except the two under Observed in code, every platform marker in
  `inventory.md`, only `TODO(shared)` in `patterns.md` and `migration.md`, and nothing in
  `components.md` (docs-output.md, Who owns which marker). Platform markers count only for the
  platforms this run serves. `TODO(macos)` and the `macOS` column split the same way as iOS's, and a
  folder from before that column gets it added by a macOS run, only in the `tokens.md` and
  `inventory.md` tables this import fills (docs-output.md, A macOS app).
- **Nothing in the repo before approval.** Phase 5 is a hard stop. Before it, the only files written
  are in the session scratchpad: reference records, the proposal JSON, the preview, the colorset map,
  and on a re-run the theme files rendered for the re-run check.
  A palette rewrite is quick to do and tedious to undo by hand.
- **Take the system, not the skin.** Extract palette relationships, the type scale, spacing rhythm,
  radius and elevation language. Never copy a reference's logo, illustrations, copy or screen layouts.
  If the user wants a pixel copy of a screen, say that this skill produces tokens, and let them decide.
- **Stay in the theme.** The apply phases write the theme files and the lines that wire them in, and
  nothing else: no component, no screen, no new dependency. A screen that hardcodes a color is drift
  for `<platform>-component-checker`, reported, not patched.

## Run modes

| Mode | When | Behavior |
|---|---|---|
| interactive | a user is answering in this session | phases 0 to 9; phase 5 waits for an explicit yes |
| non-interactive | a subagent, `claude -p`, a scheduled run, with no approval in the request | phases 0 to 4, then stop and report: the preview path, the proposed tables, the exact file list phase 6 would write. Nothing in the repo changes |
| pre-approved | the request itself says to apply without asking ("확인 없이 적용까지 해줘", a caller passing approval) | phase 5 records `pre-approved` with the quoted words and continues; the preview is still built |

Approval to apply is not approval to overwrite: a filled section still gets only a proposed diff,
in every mode. Non-interactive and pre-approved runs ask nothing: where a phase says "ask" or "let
the user decide", take the documented default, mark it `assumed` in the Plan line, and go on. An ask
with no default (an sRGB export, screenshots of a site) makes that reference unusable, with the
request under `Next:`.

**Re-run.** Phase 0 recognizes this import's own earlier output: theme files whose header comment
reads `Values: docs/design-system/mobile/tokens.md`, and a `tokens.md` whose Color section holds no
marker this run would own (a platform the run does not serve keeps its own: `TODO(android)` stays in a
Mac-only repo). Phases 1 to 4 run as usual. Then, still writing only to `<scratch>`, each such platform runs
its apply reference's re-run check against everything phase 6 would write: every role in light and
dark, type, spacing, radius, the colorsets and `Colors.swift` members, `AccentColor`, and the
`MainActivity`, `Package.swift` and `project.yml` wiring. Elevation has no code: compare it with
`tokens.md`'s Elevation table. All equal: that platform is
`own-import-unchanged`: phase 5 has nothing to approve for it, phase 6 is `no change`, phase 7 writes
nothing for it, and phase 8 runs. When values do change, phase 6 edits them in place like any existing
theme; the report lists each previous value, `migration.md` `## Import decisions` gets a new dated
entry below the earlier ones (docs-output.md, `migration.md`), and other filled parts get proposed
diffs.

## Checklist (drive this as your todo list)

| # | Phase | Reference | Gate |
|---|---|---|---|
| 0 | Preflight | none | platforms and roots found, theme and docs state classified, references in hand, `Plan:` line composed |
| 1 | Ingest | `references/ingest.md` | every reference yielded values with provenance, or is logged as unusable |
| 2 | Synthesize | `references/synthesis.md` | every role has light and dark with an Origin; iOS colorset set decided; type, spacing, radius, elevation set |
| 3 | Contrast | `references/synthesis.md` | every pair measured by `contrast.js`, light and dark; failures fixed or recorded |
| 4 | Preview | `references/docs-output.md` | `preview.html` in the scratchpad shows both modes, all roles, all ratios |
| 5 | **Approval** | none | **stop and wait** for an explicit yes (or pre-approved, quoted) |
| 6 | Apply | `references/apply-android.md`, `references/apply-ios.md`, `references/apply-macos.md` | only the theme files and their wiring changed, per platform served |
| 7 | Docs | `references/docs-output.md` | `docs/design-system/mobile/` filled where this import owns a marker; nothing filled was overwritten |
| 8 | Verify | below | builds green, contrast recomputed, no new raw color outside the theme; what could not run is named |
| 9 | Report | below | the report block, every skip and failure with a row |

If a todo tool is available, create one todo per phase.

## Phase notes

**0. Preflight.** Look before asking.

1. **Platforms and roots.** Android: a `settings.gradle.kts` that includes `:app`, at
   `apps/mobile/android` (monorepo) or the repo root; note the `namespace` in `app/build.gradle.kts`
   and whether `:core:designsystem` exists. iOS: `project.yml` whose app target says
   `platform: iOS`, plus `Packages/Package.swift`, at `apps/mobile/ios` or the root; note the app
   target name. macOS: `project.yml` whose app target says `platform: macOS`, plus
   `Packages/Package.swift`, at `apps/desktop/macos` or the root; note the app target name. Read the
   `platform:` line, never the file name: both apps have a `project.yml`, and a Mac app themed as
   iOS gets UIKit colors that do not compile. These are what `android-bootstrap`, `ios-bootstrap` and
   `macos-bootstrap` write. None found: stop, the app has to exist first (those skills scaffold it).
   Only some found: this run serves those, and the others' markers stay in the docs.
   **A caller's platform list wins.** When the caller names the platforms (the native design step in project-setup
   passes only those whose scaffold succeeded, with their roots, as `android@<ANDROID_ROOT>`,
   `ios@<IOS_ROOT>`, `macos@<MACOS_ROOT>`), serve exactly those, even if another platform's files
   exist: a half-scaffolded app is not a target, and its markers stay open.
2. **Existing theme.** Android: `lightColorScheme(` or a `@Composable fun <Name>Theme(` calling
   `MaterialTheme(`; a bare `MaterialTheme {` in `MainActivity.kt` (the bootstrap's) means none. iOS: a
   `DesignSystem` target, a `Color` extension over an asset catalog, an `AccentColor.colorset`;
   macOS: the same.
   Classify each platform as `none`, `<Name>@<path>` (someone else's theme), or `own-import` (Run
   modes, Re-run): phase 6 edits an existing theme in place and never renames it.
3. **Docs state.** `docs/design-system/mobile/` absent, or per file: which markers remain. A web
   `docs/design-system/tokens.md` is an input (ingest.md, section E), never a target.
4. **References.** Screenshots, captures, a brand guide or PDF, prose, a Material Theme Builder
   export, Figma or Tokens Studio JSON, a reference app to run, a website. Ask for at least one if none
   came (non-interactive or pre-approved: report that and stop): without references there is nothing
   to measure, and inventing a direction is a design consultation, not an import. A single reference
   leads (`lead=<ref>`, in every mode). Ask which one leads when there are several; non-interactive
   and pre-approved runs take synthesis.md's default precedence instead and write
   `lead=default(assumed)`.
5. **Baselines for phases 6 and 8.** For phase 6's gate, hash every file under each platform root
   served (`ANDROID_ROOT`, `IOS_ROOT`, `MACOS_ROOT`; never the repo root), from inside that root so
   the paths are relative to it, exactly as the gate's command re-hashes them:
   `(cd <ROOT> && git ls-files -co --exclude-standard -z | xargs -0 shasum) > <scratch>/ds-import/files-<android|ios|macos>.txt`.
   Count raw colors outside the theme now, so phase 8 can show it added none:
   `grep -rnE 'Color\(0x[0-9A-Fa-f]{8}\)' <ANDROID_ROOT>/app/src/main/kotlin | grep -v /ui/theme/ | wc -l`
   and, counting SwiftUI named colors too (`.foregroundStyle(.green)`, `.foregroundColor(.red)`, `Color.orange`),
   `grep -rnE 'Color\(red:|UIColor\(red:|#colorLiteral|\b(UI)?Color\.(black|blue|brown|cyan|gray|green|indigo|mint|orange|pink|purple|red|teal|white|yellow)\b|\(\.(black|blue|brown|cyan|gray|green|indigo|mint|orange|pink|purple|red|teal|white|yellow)\b' <IOS_ROOT>/App <IOS_ROOT>/Packages/Sources | grep -v /DesignSystem/ | wc -l`.
   macOS: the same command on `<MACOS_ROOT>/App <MACOS_ROOT>/Packages/Sources`, with
   `NSColor\((calibrated|srgb|device)?[rR]ed:|NSColor\.system[A-Z]` added to the pattern.
6. **What phase 8 can run.** Android: the project JDK (reuse the confirmed `JAVA_HOME` or resolve the toolchain as in `android-bootstrap`), the SDK with its
   license file, `gradlew` present. iOS: macOS, the selected `DEVELOPER_DIR`,
   `xcodegen`, an iOS simulator runtime (`xcrun simctl list runtimes`). macOS: Xcode as for iOS (no
   simulator needed), `xcodegen`; without Xcode, the Command Line Tools for the reduced ladder in
   phase 8. Missing pieces do not block the import; they decide which checks phase 8 reports as not
   run.

Compose the Plan line in the exact format of the report's first line (phase 9) and show it
(interactive). Its `theme=` states are known now except `-unchanged`, which the re-run check
decides; the report carries the line as it finally ran.

Gate: roots, theme state, docs state and references known; Plan line composed.

**1. Ingest.** Read `references/ingest.md`. Screenshots are converted to sRGB PNG, their scale is
detected from the pixel width, and colors come from `sample.js`, not from looking. Exports are read by
their keys and modes. Each reference gets a record in `<scratch>/ds-import/` with provenance per value
and an explicit list of what it cannot tell (pressed, disabled, motion, dark from light shots). Gate:
as in the checklist; at least one reference produced colors, or stop and say so.

**2. Synthesize.** Read `references/synthesis.md`. Rank the references, take the palette as a
relationship from the lead one, fill all 36 M3 roles in light and dark (a Material Theme Builder
export wins over derivation, role by role; derivation uses `to-oklch.js --tones` and keeps its order
against exported neighbors), add extra roles for states a reference or the app's code renders,
decide the iOS colorset set, and map type, spacing, radius and elevation. Gate: every role has a
value and an Origin, sourced and proposed are separate.

**3. Contrast.** Same file. Run `contrast.js` on every pair in its list, light and dark. Fix failures
by moving lightness and keeping hue. A value the guide assigns to a role ("Primary color", "Error") is
pinned: the other side of the pair moves, and a pair that still fails is an accepted failure, recorded
with its ratio and colors, never labeled AA. A brand color whose role is our mapping ("Secondary
text") is not pinned: when it fails it is replaced and recorded. Gate: every pair measured, no
failure passed silently.

**4. Preview.** Read `references/docs-output.md`. Write `<scratch>/ds-import/proposal.json`, render it
with `node <skill>/scripts/preview.js`, and look at it before showing it: a swatch that reads wrong to
you will read wrong to the user. Headless, open it with a browser screenshot tool if the session has
one (serve `<scratch>` with `python3 -m http.server` when the tool refuses `file://`, and delete any
folder the tool writes into the repo); with no such tool, the report says the preview was not
visually checked.

**5. Approval: stop and wait.** Show the preview path and a short summary:

- per platform, the exact files phase 6 will create or edit (from the apply references), including
  `MainActivity.kt` and the one `project.yml` line;
- how the type face will be loaded (system font, or which files get bundled where), or why it cannot be;
- which docs parts are already filled and will only get a proposed diff;
- what stays unknown (pressed, motion, dark if derived) and goes to `inventory.md` as `missing`.

Do not continue without an explicit answer. Changes requested: back to phase 2, not phase 6.
Non-interactive without pre-approval: report here and stop (Run modes).

**6. Apply.** For each platform served, read its reference and follow it exactly:
`references/apply-android.md` (`ui/theme/{Color,Type,Shape,Spacing,Theme}.kt`, `AppTheme`,
`MainActivity`'s `MaterialTheme {` to `AppTheme {`) and `references/apply-ios.md` (the `DesignSystem`
target, `Tokens.swift`, `Colors.swift`, `Typography.swift`, colorsets via `scripts/colorsets.js`,
`AccentColor`, one `project.yml` line). A macOS app follows `references/apply-macos.md`: the iOS
file set, with AppKit system colors and the Mac's own rules. An existing theme is edited in place
with its names kept.
Gate: each reference's own gate. Return the actual theme paths and wiring for each platform
to the caller. On multi-module Android, use the detected theme module in every path check.

**7. Docs.** Read `references/docs-output.md`. Copy the template files that are missing (the two
scripts included), fill the parts whose markers this import owns, add the `macOS` column to a
folder from before it when a macOS app is served (docs-output.md, A macOS app), propose diffs for
filled parts. An
import never marks a component row `filled`: it brings values, not components, and the coverage map
saying so is what hands the gaps to the screen creators.

**8. Verify.** For an unchanged platform, reuse a passing command from this chain if its log,
inputs and toolchain still match. Run every missing or affected check and return the evidence. Logs go to a file and the exit code is echoed, never
piped (`| tail` reports tail's exit code).

Android, from `ANDROID_ROOT`, each command prefixed with the `JAVA_HOME` chosen in phase 0:

```bash
mkdir -p build
./gradlew assembleDebug testDebugUnitTest lintDebug spotlessCheck --continue --rerun-tasks --no-daemon > build/ds-verify.log 2>&1; echo "rc=$?"
grep -rn 'RRGGBB' app/src/main/kotlin                         # nothing: every placeholder filled
grep -rnE 'Color\(0x[0-9A-Fa-f]{8}\)' app/src/main/kotlin | grep -v /ui/theme/ | wc -l   # not above phase 0
```

No `./gradlew --stop`: it stops every daemon in the shared Gradle home, a sibling build's included.
Run `spotlessCheck` without a global `spotlessApply`. Fix only formatting introduced by this
import. Report unrelated findings separately. `testDebugUnitTest` keeps the gate android-bootstrap left green
(its seed tests) green after the theme lands, the way `swift test` does on iOS. No `gradlew`, no JDK
or no SDK license: report the four Gradle gates as not run, with the reason. `--rerun-tasks` is
on for the same reason as in `android-bootstrap` and `android-screen-creator-bootstrap`: the scaffold
enables the build cache, so without it a task can report `UP-TO-DATE` or `FROM-CACHE` and pass a
gate that never ran on this tree. `--no-daemon` leaves no daemon from the verify behind.

iOS, from `IOS_ROOT`, with the selected `DEVELOPER_DIR`:

```bash
mkdir -p .build
xcrun swift-format lint --strict -r Packages/Package.swift Packages/Sources > .build/ds-swift-format.log 2>&1; echo "rc=$?"
(cd Packages && swift build) > .build/ds-swift-build.log 2>&1; echo "rc=$?"
(cd Packages && swift test) > .build/ds-swift-test.log 2>&1; echo "rc=$?"
xcodegen generate > .build/ds-xcodegen.log 2>&1; echo "rc=$?"
xcodebuild -project <P>.xcodeproj -scheme <P> -configuration Debug \
  -destination 'generic/platform=iOS Simulator' -derivedDataPath .build/DerivedData \
  CODE_SIGNING_ALLOWED=NO build > .build/ds-build.log 2>&1; echo "rc=$?"
APP=.build/DerivedData/Build/Products/Debug-iphonesimulator/<P>.app
plutil -p "$APP/Info.plist" | grep NSAccentColorName           # "AccentColor"
xcrun assetutil --info "$APP/Packages_DesignSystem.bundle/Assets.car" | node -e 'for (const x of JSON.parse(require("fs").readFileSync(0, "utf8"))) if (x["Color components"]) console.log(x.Name.padEnd(24), x.Appearance ? "dark " : "light", "#" + x["Color components"].slice(0, 3).map((c) => Math.round(c * 255).toString(16).padStart(2, "0")).join("").toUpperCase())'
grep -rnE 'Color\(red:|UIColor\(red:|#colorLiteral|\b(UI)?Color\.(black|blue|brown|cyan|gray|green|indigo|mint|orange|pink|purple|red|teal|white|yellow)\b|\(\.(black|blue|brown|cyan|gray|green|indigo|mint|orange|pink|purple|red|teal|white|yellow)\b' App Packages/Sources | grep -v /DesignSystem/ | wc -l   # not above phase 0
```

The `assetutil` line prints every compiled color, light and dark: compare it with `tokens.md`. The
macOS `swift build` compiles only the `#else` branch of `Colors.swift`, so the simulator build is the
check of the iOS branch. When every role is a colorset and no `#if os(iOS)` branch is left, the
simulator build still proves what the host cannot: actool compiles `Colors.xcassets` and `AccentColor`
(the host build copies the catalog uncompiled), `NSAccentColorName` lands in `Info.plist`, and the
`assetutil` line has something to read. With no simulator runtime, compile for it anyway
(ios-bootstrap's reduced ladder): `(cd Packages && swift build --sdk "$(xcrun --sdk iphonesimulator --show-sdk-path)" --triple arm64-apple-ios18.0-simulator --scratch-path .build/ios-sim)`,
and report the app build as not run.

macOS, from `MACOS_ROOT`, with `DEVELOPER_DIR` exported as above when Xcode is installed. Signed to
run locally as `macos-bootstrap` builds it: never `CODE_SIGNING_ALLOWED=NO` (macos-bootstrap's
`references/testing.md`):

```bash
mkdir -p .build
xcrun swift-format lint --strict -r Packages/Package.swift Packages/Sources > .build/ds-swift-format.log 2>&1; echo "rc=$?"
(cd Packages && swift build) > .build/ds-swift-build.log 2>&1; echo "rc=$?"
(cd Packages && swift test) > .build/ds-swift-test.log 2>&1; echo "rc=$?"
xcodegen generate > .build/ds-xcodegen.log 2>&1; echo "rc=$?"
xcodebuild -project <P>.xcodeproj -scheme <P> -configuration Debug \
  -destination "platform=macOS,arch=$(uname -m)" -derivedDataPath .build/DerivedData \
  build > .build/ds-build.log 2>&1; echo "rc=$?"
APP=.build/DerivedData/Build/Products/Debug/<P>.app
plutil -p "$APP/Contents/Info.plist" | grep NSAccentColorName  # "AccentColor"
find "$APP" -path '*DesignSystem*' -name Assets.car             # the catalog the assetutil line reads
```

Then the iOS `assetutil` line on that `Assets.car` and the raw-color count with phase 0's macOS
pattern. No Xcode: the reduced ladder only. Lint and `swift build` as above (both work on the
Command Line Tools), then, logged the same way, with
`CLT=/Library/Developer/CommandLineTools/Library/Developer`,
`(cd Packages && swift test -Xswiftc -F$CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/usr/lib)`
and, after it (it reads the modules that run built),
`xcrun swiftc -typecheck -parse-as-library -swift-version 6 -default-isolation MainActor -target "$(uname -m)-apple-macos15.0" -sdk "$(xcrun --sdk macosx --show-sdk-path)" -I Packages/.build/debug/Modules App/*.swift`. Report `xcodegen generate` as run if xcodegen is present, and the app
build, `NSAccentColorName` and the compiled catalog as not run: the Command Line Tools copy
`Colors.xcassets` uncompiled.

All: `bash <skill>/evals/check-contrast.sh docs/design-system/mobile` recomputes every stated ratio.
Optional, when an emulator or simulator is available: run the app in light and dark, capture it
(`adb exec-out screencap -p`, `xcrun simctl io booted screenshot`) and sample a primary-colored
control with `sample.js` against `tokens.md`. Shut down what you booted.

*Fallback:* a build broken by this import has the theme files as first suspect. Revert that
platform's phase 6 files and its phase 7 doc parts, and report; never patch components or screens to
compensate.

**9. Report.** The report starts with the Plan line itself: no sentence, heading or code fence above
it, and the line is not inside a code block. A summary sentence, if any, goes below the table. The
format, as the run finally went, is the plain text from `Plan:` to `Next:`:

Plan: mode=<interactive|non-interactive|pre-approved> platforms=<android@ANDROID_ROOT,ios@IOS_ROOT,macos@MACOS_ROOT> theme=<android:STATE,ios:STATE,macos:STATE> docs=<absent|open:N> refs=<ref,ref,...> lead=<ref|default>[(assumed)] scratch=<path> verify=<checks phase 8 could run, comma-separated>
모바일 디자인시스템 적용: <platforms> (<mode>)

| Step | Result | Evidence |
|---|---|---|
| references | <n> used, <m> unusable | lead: <ref or default>; unusable: <ref> (why) |
| roles | 36 + <extra> | sourced <a>, derived <b>, default <c> |
| contrast | <N> required pairs per mode (extras listed separately) | fixed <k>, replaced <r> (both values in migration.md), accepted <j> |
| approval | approved / pre-approved ("<quote>") / not given / nothing to approve | |
| preview | <path> | looked at (how) / not visually checked |
| android apply | <files> / no change | theme: new AppTheme / edited <Name>; previous values: <role old to new, or none> |
| android verify | assembleDebug, testDebugUnitTest, lintDebug, spotlessCheck rc | raw colors outside theme <before> to <after> |
| ios apply | <files> / no change | DesignSystem target, <k> colorsets, AccentColor; previous values: <...> |
| ios verify | swift build, swift test, xcodebuild rc | NSAccentColorName, catalog colors match tokens.md |
| macos apply | <files> / no change | DesignSystem target, <k> colorsets, AccentColor (Multicolor only); previous values: <...> |
| macos verify | swift build, swift test, xcodebuild rc (or reduced ladder) | NSAccentColorName, catalog colors match tokens.md |
| docs | <files filled> | markers left: <list>; diffs proposed: <paths> |
| check-contrast | <N>/<N> verified | |

Unverified: <checks not run and why>
Unknown from references: <pressed, motion, ...> (inventory.md missing)
Decide: <font license, dark window background, dynamic color, ...>
Next: <smallest next action>

The four labels `Unverified:`, `Unknown from references:`, `Decide:` and `Next:` are written verbatim,
in English, whatever language the rest of the report uses; the text after each label is in the
report's language. `STATE` is `none`, `<Name>@<path>` (an existing theme, edited in place),
`own-import` (this import's earlier output, values changed) or `own-import-unchanged` (phase 6
`no change`). When every platform served is `own-import-unchanged`, the approval row is
`nothing to approve`, even in a pre-approved run. A platform the run does not serve is left out of
`platforms=` and `theme=`. `docs=open:N` counts the `^TODO(` lines phase 0 found. Every skip and
failure gets a row. Close with what comes next, without running it:
`<platform>-screen-creator-bootstrap` to generate the screen skills (its harvest fills the
`Observed in code` and `migration.md` platform parts), then `<platform>-screen-creator` to build
screens against these tokens and `<platform>-component-checker` to catch drift from them. macOS has
all three (`macos-screen-creator-bootstrap`); they fill the `macOS` parts of `components.md` and
`patterns.md`, and keep their raw-value harvest in their own Appendix A instead of `Observed in code`.

## Where this sits

`android-bootstrap` and `ios-bootstrap` leave the theme at platform defaults (a bare `MaterialTheme {}`,
no `DesignSystem` target), so a freshly scaffolded app is exactly the case this skill is built for. It
is the native twin of `frontend:design-system-import`, which writes a Next.js app's `globals.css` and
`docs/design-system/`; the two share the method and never each other's files. It is also the mirror of
the screen-creator bootstraps' harvest: the harvest reads a design out of code the team already wrote,
this skill brings one in from outside. Both write `docs/design-system/mobile/` under the same marker
protocol, which is what lets them run in either order without one erasing the other.

`inventory.md` connects them over time: this import fills the token and foundation rows references
can answer, the harvest fills what code already renders, and the screen creators flip component rows
as real screens ship the elements, so the system is completed by use and its gaps stay visible.
