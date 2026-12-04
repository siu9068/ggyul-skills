# Phase 6, iOS: the SwiftUI DesignSystem target

Runs only after the phase 5 approval. Paths are relative to `IOS_ROOT`; run `swift` and `xcodebuild`
with `DEVELOPER_DIR` set (ios-bootstrap's `references/dependencies.md`).

Contents: the shape, an existing design system, Package.swift, colorsets, Colors.swift, Tokens.swift,
Typography.swift, a brand font, AccentColor, what this phase must not do, gate.

Every file below was built on 2026-10-17 in a sandbox made from `ios-bootstrap`'s output (Xcode 26.5,
Swift 6.3.2): `swift build` on the macOS host, `swift-format lint --strict`, and `xcodebuild build`
for the iOS simulator, with the compiled catalog checked to hold the light and dark values.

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

`Components/` and `Styles/` under `DesignSystem` are created later by `ios-screen-creator`, when a
screen needs one. This phase writes tokens only.

## An existing design system

If `Packages/Sources/DesignSystem/` (or another target holding `Color` extensions and an asset
catalog) already exists, edit values in place: rewrite colorsets through the script below (it
reports `updated` per file), change constants, keep every symbol name. Add only the members a new
token needs. Record each old value beside its new one: in the report always, and in `migration.md`
`## Import decisions` when this run changes it.

**Re-run check**, for this import's own earlier target (SKILL.md, Re-run): before approval and
writing only to `<scratch>`, write the Swift files this phase would write, with the new values and
the names the existing files use, to `<scratch>/ds-import/ios/`, and the two color maps below to
`<scratch>/ds-import/`, then compare:

```bash
node <skill>/scripts/theme-check.js <scratch>/ds-import/ios Packages/Sources/DesignSystem
node <skill>/scripts/colorsets.js --check Packages/Sources/DesignSystem/Resources/Colors.xcassets <scratch>/ds-import/ios-colors.json
node <skill>/scripts/colorsets.js --check App/Assets.xcassets <scratch>/ds-import/accent.json
grep -q 'ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME: AccentColor' project.yml && grep -q '"DesignSystem"' Packages/Package.swift && echo wired
```

Every script exits 0 and the last line prints `wired`: `no change`. Members and colorsets a screen
added since are not compared: the check asks only whether what this phase writes is already there.

## `Packages/Package.swift`

Add the target and the dependency; leave everything else as it is.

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

No `.library` product: the app target reaches the tokens through `AppFeature`, and the accent color
through its own catalog. Add a `DesignSystem` product (and a `- package: Packages / product:
DesignSystem` dependency in `project.yml`) only when `App/` itself imports `DesignSystem`.

`.macOS(.v15)` stays in `platforms`; everything below compiles for macOS so `swift build` and
`swift test` keep running on the Mac host.

## Colorsets

One colorset per role in synthesis.md's colorset set (iOS mapping, Which roles get a colorset).
Write a JSON map from tokens.md in `<scratch>`, `name: [light, dark]`, PascalCase role names, then
let the script write the catalog:

```bash
cat > <scratch>/ds-import/ios-colors.json <<'JSON'
{
  "Primary": ["#2F6B4F", "#96D4B3"],
  "OnPrimary": ["#FFFFFF", "#003823"]
}
JSON
node <skill>/scripts/colorsets.js Packages/Sources/DesignSystem/Resources/Colors.xcassets <scratch>/ds-import/ios-colors.json
```

Each `<Name>.colorset/Contents.json` comes out in the shape Xcode writes: an Any entry and a Dark
entry (`"appearances": [{"appearance": "luminosity", "value": "dark"}]`), `"color-space": "srgb"`,
components as 8-bit hex strings (`"red": "0x2F"`). A High Contrast appearance is not written; add one
only when the references define one.

Plain role names are safe. For a Swift package Xcode generates `ColorResource.primary` and the like,
not `Color` extensions, so a colorset named `Primary` does not collide with SwiftUI's `Color.primary`.

## `Packages/Sources/DesignSystem/Colors.swift`

```swift
import SwiftUI

// Semantic colors. Values: docs/design-system/mobile/tokens.md (Color). Brand roles come from
// Resources/Colors.xcassets (Any + Dark); roles the brand leaves to the platform map to iOS system
// colors, which also adapt to increased contrast and to elevated (sheet) backgrounds.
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

    // Platform roles. The macOS branch exists only so the package builds and tests on the Mac host.
    #if os(iOS)
        public static let dsSurface = Color(uiColor: .systemBackground)
        public static let dsSurfaceContainer = Color(uiColor: .secondarySystemBackground)
        public static let dsOnSurface = Color(uiColor: .label)
        public static let dsOutlineVariant = Color(uiColor: .separator)
    #else
        public static let dsSurface = Color(nsColor: .windowBackgroundColor)
        public static let dsSurfaceContainer = Color(nsColor: .controlBackgroundColor)
        public static let dsOnSurface = Color(nsColor: .labelColor)
        public static let dsOutlineVariant = Color(nsColor: .separatorColor)
    #endif
}
```

One `ds` member per mapped role, named `ds` + the role in PascalCase, whichever side of the mapping
it lands on; a `not mapped` role gets no member. Move a role between the two groups when the mapping
says so; its name never changes. When the brand tints its neutrals, every platform role becomes a
colorset and no system color is left: drop the `#if os(iOS)` block and its comment (phase 8 says what
the simulator build still proves). Notes on the shape:

- `nonisolated` because these are Sendable constants: a view's property initializer
  (`@ScaledMetric private var gap = Spacing.md`), a `ButtonStyle` and a nonisolated helper can all
  read them under the target's `MainActor` default isolation.
- Members go `public` one by one. swift-format's `--strict` lint rejects `public extension`.
- `#if` bodies are indented: swift-format indents conditional compilation blocks.
- `import SwiftUI` is enough for `UIColor` and `NSColor`; a separate `#if os(iOS) import UIKit` trips
  the indentation lint for nothing.
- Catalog colors resolve in Xcode builds (app, `#Preview`, `xcodebuild test`). `swift build` on the Mac
  copies `Colors.xcassets` without compiling it, so a host `swift test` must not assert on catalog
  colors.

## `Packages/Sources/DesignSystem/Tokens.swift`

```swift
import CoreGraphics

// Spacing and radius scales in points. Values: docs/design-system/mobile/tokens.md.
// `nonisolated` because these are plain constants: any context may read them, including
// property initializers such as `@ScaledMetric private var gap = Spacing.md`.

nonisolated public enum Spacing {
    public static let xs: CGFloat = 4
    public static let sm: CGFloat = 8
    public static let md: CGFloat = 12
    public static let lg: CGFloat = 16
    public static let xl: CGFloat = 24
    public static let xxl: CGFloat = 32
}

/// Corner radii. Draw them with `.continuous` corners:
/// `RoundedRectangle(cornerRadius: Radius.md, style: .continuous)`.
nonisolated public enum Radius {
    public static let xs: CGFloat = 4
    public static let sm: CGFloat = 8
    public static let md: CGFloat = 12
    public static let lg: CGFloat = 16
    public static let xl: CGFloat = 28
}
```

Same step names as Android (`AppTheme.spacing.md` is `Spacing.md`). Radius names follow tokens.md;
the defaults mirror the M3 scale (`xs` is `extraSmall` ... `xl` is `extraLarge`).

## `Packages/Sources/DesignSystem/Typography.swift` (system font)

```swift
import SwiftUI

// Type roles. Values: docs/design-system/mobile/tokens.md (Typography). System font: each role is
// a system text style, so Dynamic Type works with no extra code. Never `.system(size:)` for text.
nonisolated extension Font {
    /// Display / hero.
    public static let dsDisplay = Font.largeTitle.weight(.bold)
    /// Page title.
    public static let dsTitle = Font.title2.weight(.semibold)
    /// Section title.
    public static let dsSectionTitle = Font.title3.weight(.semibold)
    /// Emphasized body.
    public static let dsBodyEmphasized = Font.headline
    /// Body.
    public static let dsBody = Font.body
    /// Supporting.
    public static let dsSupporting = Font.subheadline
    /// Caption.
    public static let dsCaption = Font.caption
    /// Label (buttons, chips).
    public static let dsLabel = Font.body.weight(.semibold)
}
```

Weights follow tokens.md; the text styles follow its iOS column.

## A brand font: registered from the package

Decision: the font files live in the package and register themselves on first use, instead of
`UIAppFonts` in the app's Info.plist. `#Preview` canvases of package views and package tests never
read the app's Info.plist, so an app-registered font would be missing exactly where components are
designed and checked; it would also need a `project.yml` edit. Package registration needs neither.

- Put the files in `Packages/Sources/DesignSystem/Resources/` beside `Colors.xcassets`
  (`.process` places them at the bundle root). Keep the license with them.
- Add `Fonts.swift`, then write `Typography.swift` with `BrandFont.font(...)` and the style's default
  size (synthesis.md, Typography), so Dynamic Type still scales it:

```swift
import CoreText
import SwiftUI

// Brand font files sit in Resources/ next to Colors.xcassets and are registered from the package
// bundle on first use, so the app, #Preview and tests all see them with no Info.plist key.
nonisolated enum BrandFont {
    static let registered: Bool = {
        let urls = ["ttf", "otf"].flatMap { Bundle.module.urls(forResourcesWithExtension: $0, subdirectory: nil) ?? [] }
        for url in urls {
            _ = CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil)
        }
        return !urls.isEmpty
    }()

    /// A brand face that still scales with Dynamic Type, relative to `style`.
    static func font(_ postScriptName: String, size: CGFloat, relativeTo style: Font.TextStyle) -> Font {
        _ = registered
        return .custom(postScriptName, size: size, relativeTo: style)
    }
}
```

```swift
nonisolated extension Font {
    /// Body.
    public static var dsBody: Font { BrandFont.font("Inter-Regular", size: 17, relativeTo: .body) }
}
```

Members are computed (`static var`) so registration runs before the first font is built. One
PostScript name per weight (`Inter-SemiBold`), read from the file, not guessed from its name:

```bash
cat > <scratch>/ds-import/psname.swift <<'SWIFT'
import CoreText
import Foundation

for path in CommandLine.arguments.dropFirst() {
    let descriptors = CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath: path) as CFURL) as? [CTFontDescriptor] ?? []
    for d in descriptors { print(path, CTFontDescriptorCopyAttribute(d, kCTFontNameAttribute) as? String ?? "?") }
}
SWIFT
swift <scratch>/ds-import/psname.swift Packages/Sources/DesignSystem/Resources/*.ttf
```

With no files available, keep the system-font `Typography.swift`, finish the phase, and mark
`inventory.md` Type family `partial` with the reason.

## `App/Assets.xcassets/AccentColor.colorset` and `project.yml`

```bash
echo '{"AccentColor": ["#2F6B4F", "#96D4B3"]}' > <scratch>/ds-import/accent.json
node <skill>/scripts/colorsets.js App/Assets.xcassets <scratch>/ds-import/accent.json
```

XcodeGen does not set the build setting that makes `AccentColor` the app's tint (Xcode's own template
does), so a colorset alone changes nothing. Add one line to the app target's `settings.base` in
`project.yml`, next to `ASSETCATALOG_COMPILER_APPICON_NAME`:

```yaml
        ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME: AccentColor
```

Then `xcodegen generate`. The built `Info.plist` then carries `NSAccentColorName = AccentColor`
(phase 8 checks it). If `project.yml` already names another accent color, keep its name and write
that colorset instead.

## What this phase must not do

- **No view, component or style edits.** `ServerStatusView`'s `.foregroundStyle(.green)` and the like
  are drift for `ios-component-checker` (synthesis.md added `Color.dsSuccess` for it to move to); list
  them in the report.
- **No custom bar, toolbar, tab bar or sheet backgrounds**, and no `toolbarBackground`: Liquid Glass
  owns those surfaces.
- **No new package dependency**, no `UIAppFonts` key, no change to `Core` or the test targets.
- **No `docs/` writes yet** (phase 7).

## Gate

- The changed files are only `Packages/Package.swift`, `Packages/Sources/DesignSystem/**`,
  `App/Assets.xcassets/AccentColor.colorset/`, and `project.yml` (one line). Anything else needs a
  reason. Compare with phase 0's hash list, not `git status`: it shows an uncommitted tree as one
  `??` line and a staged checkpoint as every earlier step's `A ` file, so only after a commit does
  it show this run's work alone.

  ```bash
  (cd <IOS_ROOT> && git ls-files -co --exclude-standard -z | xargs -0 shasum) | diff <scratch>/ds-import/files-ios.txt - | awk '/^[<>]/ {print $3}' | sort -u
  ```
- Every `Color("<Name>", bundle: .module)` has a `<Name>.colorset` (`ls` the catalog against
  `grep -o 'Color("[A-Za-z]*"' Colors.swift`).
- `(cd Packages && swift build)` exits 0 on the Mac host.
