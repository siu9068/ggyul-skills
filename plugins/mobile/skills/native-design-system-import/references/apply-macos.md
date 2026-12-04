# Phase 6, macOS: the SwiftUI DesignSystem target in a Mac app

Runs only after the phase 5 approval, for a Mac-only app made by `macos-bootstrap`. Paths are
relative to `MACOS_ROOT`. The file set is `apply-ios.md`'s; this file says what differs on a Mac
and points to `apply-ios.md` for the parts that are the same, so read that file too.

Contents: what differs, the shape, an existing design system, Package.swift, colorsets,
Colors.swift, Tokens.swift, Typography.swift, a brand font, AccentColor, what this phase must not
do, gate.

Measured on 2026-10-19 with Command Line Tools for Swift 6.3.3 on macOS 26.6, in a copy of
`macos-bootstrap`'s package with the files below added: `swift-format lint --strict`, `swift build`,
`swift test` with the Command Line Tools flags (3 tests passed), a `swiftc` typecheck of `App/`, and
`xcodegen generate` with the `project.yml` line below (the generated project carries the setting in
Debug and Release). **Not measured:** an `xcodebuild` build of the app, so actool compiling the
catalogs, `NSAccentColorName` in the built `Info.plist` and the `assetutil` read in phase 8 are the
iOS behavior assumed to hold on macOS until a run with Xcode confirms it.

## What differs from iOS

- **No `#if os(iOS)`.** `Package.swift` lists only `.macOS(.v15)`, so `Colors.swift` uses AppKit
  colors directly and every file compiles for the one platform the app ships on.
- **Type sizes.** The same SwiftUI text styles are smaller on a Mac: `.body` is 13 pt, not 17
  (synthesis.md, Typography, macOS). A brand font is sized from the macOS column.
- **AccentColor is a default, not a guarantee.** macOS uses an app's accent color only while the
  user's system accent (System Settings, Appearance) is Multicolor, the default; any other choice
  replaces it in every app. Controls tinted by `AccentColor` may therefore show the user's color.
  UI that must be the brand color (a primary button fill, a brand badge) uses `Color.dsPrimary`.
- **The window belongs to the platform.** Sidebar, toolbar, title bar, menus, popovers and sheets
  draw their own materials and vibrancy: no tokens for them, no backgrounds on them.
- **No touch rules.** No 44 pt target, haptics, safe area or software keyboard: control sizes come
  from `.controlSize`, focus rings and hover are the system's (synthesis.md, Interaction, macOS).

## The shape

```
Packages/Package.swift                                   + DesignSystem target, AppFeature depends on it
Packages/Sources/DesignSystem/Colors.swift               Color.dsX
Packages/Sources/DesignSystem/Tokens.swift               Spacing, Radius
Packages/Sources/DesignSystem/Typography.swift           Font.dsX
Packages/Sources/DesignSystem/Resources/Colors.xcassets  one colorset per brand role, Any + Dark
App/Assets.xcassets/AccentColor.colorset                 primary, light + dark
project.yml                                              + ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME
```

`Components/` and `Styles/` under `DesignSystem` are created later by `macos-screen-creator`, when a
screen needs one. This phase writes tokens only.

## An existing design system

As in `apply-ios.md` (An existing design system), including its **Re-run check**, with
`<scratch>/ds-import/macos/` and `<scratch>/ds-import/macos-colors.json` in place of the iOS paths.

## `Packages/Package.swift`

Add the target and the dependency; leave everything else as it is. `macos-bootstrap`'s
`AppFeature` has no `DesignSystem` dependency yet:

```swift
        .target(name: "Core"),
        .target(
            name: "DesignSystem",
            resources: [.process("Resources")],
            swiftSettings: [.defaultIsolation(MainActor.self)]
        ),
        .target(
            name: "AppFeature",
            dependencies: ["Core", "DesignSystem"],
            swiftSettings: [.defaultIsolation(MainActor.self)]
        ),
```

`platforms` stays `[.macOS(.v15)]`. Never add `.iOS(...)`: an iOS app is `ios-bootstrap`'s own
package, and listing iOS here would put every AppKit color behind an `#if`. No `.library` product,
for the reason `apply-ios.md` gives.

## Colorsets

Same script, same set: synthesis.md's colorset set, with the macOS mapping's changes (synthesis.md,
macOS mapping).

```bash
node <skill>/scripts/colorsets.js Packages/Sources/DesignSystem/Resources/Colors.xcassets <scratch>/ds-import/macos-colors.json
```

`swift build` copies the catalog without compiling it (its log prints `Copying Colors.xcassets`),
both with Xcode and with the Command Line Tools alone, so a host `swift test` must not assert on
catalog colors.

## `Packages/Sources/DesignSystem/Colors.swift`

```swift
import SwiftUI

// Semantic colors. Values: docs/design-system/mobile/tokens.md (Color, macOS). Brand roles come from
// Resources/Colors.xcassets (Any + Dark); roles the brand leaves to the platform map to AppKit system
// colors, which also follow Increase Contrast.
// Catalog names are strings on purpose: `swift build` does not generate asset symbols.
nonisolated extension Color {
    // Brand roles, from the asset catalog: the 14 every app gets.
    public static let dsPrimary = Color("Primary", bundle: .module)
    public static let dsOnPrimary = Color("OnPrimary", bundle: .module)
    public static let dsPrimaryContainer = Color("PrimaryContainer", bundle: .module)
    public static let dsOnPrimaryContainer = Color("OnPrimaryContainer", bundle: .module)
    public static let dsSecondary = Color("Secondary", bundle: .module)
    public static let dsOnSecondary = Color("OnSecondary", bundle: .module)
    public static let dsSecondaryContainer = Color("SecondaryContainer", bundle: .module)
    public static let dsOnSecondaryContainer = Color("OnSecondaryContainer", bundle: .module)
    public static let dsError = Color("Error", bundle: .module)
    public static let dsOnError = Color("OnError", bundle: .module)
    public static let dsErrorContainer = Color("ErrorContainer", bundle: .module)
    public static let dsOnErrorContainer = Color("OnErrorContainer", bundle: .module)
    public static let dsOnSurfaceVariant = Color("OnSurfaceVariant", bundle: .module)
    public static let dsOutline = Color("Outline", bundle: .module)

    // Platform roles, from AppKit.
    public static let dsSurface = Color(nsColor: .windowBackgroundColor)
    public static let dsSurfaceContainer = Color(nsColor: .controlBackgroundColor)
    public static let dsOnSurface = Color(nsColor: .labelColor)
    public static let dsOutlineVariant = Color(nsColor: .separatorColor)
}
```

The member names are the iOS ones, so a screen reads `Color.dsSurface` on either platform. Move a
role between the two groups when the mapping says so; its name never changes. When every platform
role becomes a colorset, drop the AppKit group and its comment. The notes in `apply-ios.md`
(`nonisolated`, members `public` one by one) hold here too.

## `Packages/Sources/DesignSystem/Tokens.swift`

The same file as `apply-ios.md`'s, member for member, with the values the synthesis chose: points
are points on a Mac, and the steps do not change.

## `Packages/Sources/DesignSystem/Typography.swift` (system font)

The same file as `apply-ios.md`'s: the same eight members on the same text styles. The sizes they
resolve to are the macOS column in synthesis.md (Typography, macOS), and `.headline` resolves to
bold, not semibold, as Apple ships it on the Mac. Write that in `tokens.md`'s `macOS text style`
column, not in code.

## A brand font

As in `apply-ios.md` (A brand font), with one change: the `size:` argument is the macOS default size
of the style (13 for `.body`, synthesis.md), not the iOS one.

```swift
nonisolated extension Font {
    /// Body.
    public static var dsBody: Font { BrandFont.font("Inter-Regular", size: 13, relativeTo: .body) }
}
```

## `App/Assets.xcassets/AccentColor.colorset` and `project.yml`

```bash
echo '{"AccentColor": ["#2F6B4F", "#96D4B3"]}' > <scratch>/ds-import/accent.json
node <skill>/scripts/colorsets.js App/Assets.xcassets <scratch>/ds-import/accent.json
```

`macos-bootstrap`'s catalog holds only `AppIcon`. Add one line to the app target's `settings.base`
in `project.yml`, the target with `platform: macOS` and `type: application`, next to
`ASSETCATALOG_COMPILER_APPICON_NAME` (never in the `...Tests` bundle target):

```yaml
        ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME: AccentColor
```

Then `xcodegen generate`. If `project.yml` already names another accent color, keep its name and
write that colorset instead. The report says that the accent shows only under the Multicolor system
accent (What differs, above).

## What this phase must not do

- **No view, component or style edits.** `ServerStatusView`'s `.foregroundStyle(.green)` and the
  like are drift, listed in the report. The report lists them for `macos-component-checker`.
- **No sidebar, toolbar or window backgrounds**: no `.scrollContentBackground(.hidden)` plus a
  color on the sidebar `List`, no `toolbarBackground`, no `.containerBackground` on the window, no
  custom material. The platform owns their vibrancy.
- **No new package dependency**, no `ATSApplicationFontsPath` or other Info.plist font key, no
  change to `Core`, the test targets, the entitlements or `Config/`.
- **No `docs/` writes yet** (phase 7).

## Gate

- The changed files are only `Packages/Package.swift`, `Packages/Sources/DesignSystem/**`,
  `App/Assets.xcassets/AccentColor.colorset/`, and `project.yml` (one line), against phase 0's hash
  list:

  ```bash
  (cd <MACOS_ROOT> && git ls-files -co --exclude-standard -z | xargs -0 shasum) | diff <scratch>/ds-import/files-macos.txt - | awk '/^[<>]/ {print $3}' | sort -u
  ```
- Every `Color("<Name>", bundle: .module)` has a `<Name>.colorset`.
- `(cd Packages && swift build)` exits 0, with `DEVELOPER_DIR` set when Xcode is installed and
  xcode-select points at the Command Line Tools.
