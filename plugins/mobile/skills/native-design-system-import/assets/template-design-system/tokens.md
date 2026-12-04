# Mobile design tokens

<!-- Template from mobile:native-design-system-import (assets/template-design-system/). One folder,
     docs/design-system/mobile/, shared by the Android, iOS and macOS apps. The web folder
     docs/design-system/ is a different system and is never edited from here.

     Marker protocol. A line starting with TODO(shared), TODO(android), TODO(ios) or TODO(macos) says
     who still owes part of the section it sits in:
       TODO(shared)   native-design-system-import (values every platform uses)
       TODO(android)  the import, android-screen-creator-bootstrap's harvest, or android-screen-creator
                      for a pattern a screen first built (Compose side)
       TODO(ios)      the import, ios-screen-creator-bootstrap's harvest, or ios-screen-creator
                      for a pattern a screen first built (SwiftUI side)
       TODO(macos)    the import (every macOS column in this file), macos-screen-creator-bootstrap's
                      harvest, or macos-screen-creator for a pattern a screen first built (the Mac
                      app's SwiftUI side); the macOS harvest of raw values stays in those skills'
                      own Appendix A, so Observed in code has no macOS marker
     Each marker is one line at column 0, so `grep -n '^TODO(' docs/design-system/mobile/*.md` lists
     what is still open. Fill your part, then delete your marker line. A part whose marker is gone
     is filled: never overwrite it, propose a diff instead. Never write another owner's part.
     Colors are #RRGGBB uppercase (#AARRGGBB only where alpha is needed). 1 web px = 1 dp = 1 pt.
     This comment stays after the last marker is gone: the other files here point to it. -->

Where these live in code:
- Android: `<ANDROID_ROOT>/app/src/main/kotlin/<pkg-path>/ui/theme/` (`Color.kt`, `Type.kt`,
  `Shape.kt`, `Spacing.kt`, `Theme.kt`), or `core/designsystem/.../theme/` in a multi-module app.
- iOS: `<IOS_ROOT>/Packages/Sources/DesignSystem/` (`Tokens.swift`, `Colors.swift`,
  `Typography.swift`, `Resources/Colors.xcassets`) and `App/Assets.xcassets/AccentColor.colorset`.
- macOS: `<MACOS_ROOT>/Packages/Sources/DesignSystem/` and `App/Assets.xcassets/AccentColor.colorset`,
  the iOS file set.

**Rule:** screens reference semantic names (`MaterialTheme.colorScheme.primary`, `Color.dsPrimary`).
Only the theme files above, and this document, hold raw values. That split is what lets a rebrand
touch one place per platform.

## Sourced

TODO(shared): what the references actually use, measured by native-design-system-import.

Facts only; the mapping to roles goes below the `---`.

| value | where it appeared | reference |
|-------|-------------------|-----------|
| | | |

## Observed in code

What the apps hardcode or theme today, harvested from code. Measurement, not proposal: a value here
exists in code; it is not a token until a row below the `---` names it. macOS has no part here: its
harvest lives in the macOS screen skills' own Appendix A.

### Android

TODO(android): harvest from `ANDROID_ROOT` (theme files, `Color(0x...)`, raw `N.dp`, `N.sp`).

| value | files | one call site | reads as |
|-------|-------|---------------|----------|
| | | | |

### iOS

TODO(ios): harvest from `IOS_ROOT` (asset catalogs, `Color(red:`, numeric `.padding(N)`, `.font(.system(size:`).

| value | files | one call site | reads as |
|-------|-------|---------------|----------|
| | | | |

---

Everything below is **proposed**: mapped from the evidence above, approved on the import's preview,
and shipped in the theme code.

## Color

TODO(shared): Light, Dark, Origin, Used for.
TODO(android): Compose column (`MaterialTheme.colorScheme.<role>`, or `AppTheme.extendedColors.<role>` for extra roles).
TODO(ios): SwiftUI column (`Color.dsX`, `Color.dsPrimary + AccentColor` for primary, the system semantic color it maps to, or `not mapped`).
TODO(macos): macOS column (`Color.dsX`, `Color.dsPrimary + AccentColor (Multicolor only)` for primary, the AppKit color it maps to, or `not mapped`).

Vocabulary is the Material 3 color roles. Every role below gets a value, because a role left out of
`lightColorScheme()` silently falls back to the M3 baseline purple. Extra roles (success, warning,
info) are added as rows only when the references or the app actually render that state.

| Role | Light | Dark | Compose | SwiftUI | macOS | Origin | Used for |
|------|-------|------|---------|---------|-------|--------|----------|
| primary | | | | | | | main actions, active state, links |
| onPrimary | | | | | | | text and icons on primary |
| primaryContainer | | | | | | | selected or tonal fills |
| onPrimaryContainer | | | | | | | content on primaryContainer |
| inversePrimary | | | | | | | actions on inverseSurface (snackbar action) |
| secondary | | | | | | | quieter actions |
| onSecondary | | | | | | | |
| secondaryContainer | | | | | | | tonal buttons, selected chips, nav indicator |
| onSecondaryContainer | | | | | | | |
| tertiary | | | | | | | contrasting accent |
| onTertiary | | | | | | | |
| tertiaryContainer | | | | | | | |
| onTertiaryContainer | | | | | | | |
| error | | | | | | | destructive actions, error text |
| onError | | | | | | | |
| errorContainer | | | | | | | error banners |
| onErrorContainer | | | | | | | |
| background | | | | | | | screen canvas |
| onBackground | | | | | | | |
| surface | | | | | | | default surface |
| onSurface | | | | | | | primary text |
| surfaceVariant | | | | | | | |
| onSurfaceVariant | | | | | | | secondary text, icons |
| surfaceTint | | | | | | | tonal elevation tint (usually primary) |
| surfaceDim | | | | | | | |
| surfaceBright | | | | | | | |
| surfaceContainerLowest | | | | | | | |
| surfaceContainerLow | | | | | | | cards |
| surfaceContainer | | | | | | | nav bar, grouped background |
| surfaceContainerHigh | | | | | | | menus, raised cards |
| surfaceContainerHighest | | | | | | | text field fill |
| inverseSurface | | | | | | | snackbar, toast |
| inverseOnSurface | | | | | | | |
| outline | | | | | | | text field border, meaningful lines |
| outlineVariant | | | | | | | dividers, decorative borders |
| scrim | | | | | | | behind modals |

### Contrast

TODO(shared): every pair in the import's `references/synthesis.md` pair list, light and dark.

Measured with `node docs/design-system/mobile/contrast.js "<fg>" "<bg>"`, never estimated. Both
colors go on the same line as the ratio (`#FFFFFF` on `#3B5BDB`), ratio written `N.NN:1`, so
`check-contrast.sh` can recompute it. AA is 4.5:1 for text, 3:1 for icons, large text and
meaningful lines.

| Pair | Ratio | AA |
|------|-------|----|
| | | |

## Typography

TODO(shared): Family, Size/Line, Weight.
TODO(android): Compose style column (`MaterialTheme.typography.<style>`), sizes in sp.
TODO(ios): iOS text style column (`Font.dsX` and the text style it is relative to), sizes in pt.
TODO(macos): macOS text style column (`Font.dsX`, its text style and the size/line it resolves to on a Mac, in pt).

| Role | Compose style | iOS text style | macOS text style | Family | Size/Line | Weight |
|------|---------------|----------------|------------------|--------|-----------|--------|
| Display / hero | | | | | | |
| Page title | | | | | | |
| Section title | | | | | | |
| Emphasized body | | | | | | |
| Body | | | | | | |
| Supporting | | | | | | |
| Caption | | | | | | |
| Label (buttons, chips) | | | | | | |

## Spacing

TODO(shared): Token and Value (a 4-grid unless the references say otherwise).
TODO(android): Compose column (`AppTheme.spacing.<token>`).
TODO(ios): SwiftUI column (`Spacing.<token>`).
TODO(macos): macOS column (`Spacing.<token>`).

| Token | Value | Compose | SwiftUI | macOS |
|-------|-------|---------|---------|-------|
| | | | | |

## Radius and shape

TODO(shared): Token and Value.
TODO(android): Compose column (`MaterialTheme.shapes.<step>`).
TODO(ios): SwiftUI column (`Radius.<token>`, drawn with `.continuous` corners).
TODO(macos): macOS column (`Radius.<token>`).

| Token | Value | Compose | SwiftUI | macOS |
|-------|-------|---------|---------|-------|
| | | | | |

## Elevation

TODO(shared): Used for.
TODO(android): Android column (tonal `surfaceContainer*` role plus `shadowElevation`).
TODO(ios): iOS column (background color, material or `.shadow` values).
TODO(macos): macOS column (the window background, the container, what the system draws for menus, popovers and sheets).

Three levels, no CSS shadow strings.

| Level | Android | iOS | macOS | Used for |
|-------|---------|-----|-------|----------|
| flat | | | | |
| raised | | | | |
| overlay | | | | |

## Platform boundary

TODO(shared): confirm against the references, add the brand guide's exceptions and prohibitions.

The brand themes what it owns and leaves the rest to the platform, so the app feels native on both.

| Brand owns | Platform owns |
|------------|---------------|
| color roles, type family and scale, radius, spacing rhythm | navigation bars, tab bars, back gestures, sheets, alerts |
| content components: card, list row, chip, button look | switches, pickers, text field behavior, keyboard |
| illustration, brand icons | system icons (Material Symbols, SF Symbols), pull to refresh, scroll physics |
| tint of platform controls (primary, AccentColor) | font scaling, dynamic color (off by default), Liquid Glass and M3 Expressive surfaces |

## Raw values still hardcoded

The backlog lives in [`migration.md`](migration.md), one section per platform. Keeping a second copy
here gives one list two refresh paths. If the two disagree, `migration.md` is the live one.
