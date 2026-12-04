# Phase 6, Android: the Compose Material 3 theme

Runs only after the phase 5 approval. Paths are relative to `ANDROID_ROOT`. `<pkg>` is the app's
`namespace` from `app/build.gradle.kts` (`com.acme.app`), `<pkg-path>` the same with `/`.

Contents: where the theme goes, an existing theme, the five files, extra roles, a brand font,
MainActivity, what this phase must not do, gate.

The code below was checked with ktlint 1.8.0 under the `.editorconfig` `android-bootstrap` writes
(`android_studio` style, 100 columns), and its material3 calls against the material3 1.4.0 sources
(Compose BOM 2026.09.00). Write it as shown; phase 8 still runs `spotlessApply` before checking.

## Where the theme goes

| Project shape | Theme package and directory | Fonts |
|---|---|---|
| one `:app` module (what `android-bootstrap` writes) | `<pkg>.ui.theme`, `app/src/main/kotlin/<pkg-path>/ui/theme/` | `app/src/main/res/font/` |
| `:core:designsystem` in `settings.gradle.kts` | `<its namespace>.theme`, `core/designsystem/src/main/kotlin/.../theme/` | `core/designsystem/src/main/res/font/` |

In the multi-module case `:app` must already depend on `:core:designsystem`. If it does not, stop and
report: module wiring is the user's structure, not a theming change.

## An existing theme: edit values in place

Phase 0 looked for one (`lightColorScheme(`, a `@Composable fun <Name>Theme(` that calls
`MaterialTheme(`, `Typography(`, `Shapes(`). If one exists:

- **Replace values; never rename.** The theme function keeps its name (`AcmeTheme` stays
  `AcmeTheme`), every `val` keeps its name, every file stays where it is. A renamed symbol breaks every
  call site and every skill that learned the old name.
- Add the roles its `lightColorScheme()` / `darkColorScheme()` leave out, in both. A role left out
  falls back to the M3 baseline purple.
- **Both schemes or neither.** A value changed in light and not in dark looks right until someone
  switches.
- Add `Spacing.kt` (and `ExtendedColors.kt` when an extra role exists) only if missing, and provide
  them from the existing theme function the way `Theme.kt` below does. Add the `object` accessor next
  to that function, named after it (`object AcmeTheme { val spacing ... }`).
- Record each value the theme held before, beside its new value: in the report always, and in
  `migration.md` `## Import decisions` when this run changes it (docs-output.md, `migration.md`).

**Re-run check**, for this import's own earlier theme (SKILL.md, Re-run): before approval and
writing only to `<scratch>`, write the files this phase would write, with the new values, to
`<scratch>/ds-import/android/` (the five below, and `ExtendedColors.kt` when tokens.md has an extra
role), then compare:

```bash
node <skill>/scripts/theme-check.js <scratch>/ds-import/android app/src/main/kotlin/<pkg-path>/ui/theme
grep -q 'AppTheme {' app/src/main/kotlin/<pkg-path>/MainActivity.kt && echo wired
```

Exit 0 and `wired`: `no change`, write nothing. Anything else: edit in place as above; each
`changed` line names the first value that moved.

Otherwise write the five files below.

## `ui/theme/Color.kt`

Every role from `tokens.md` Color, light and dark. `0xFFRRGGBB` is not a valid Kotlin literal on
purpose: a value left unfilled fails the build instead of shipping. Alpha other than `FF` only for
`scrim`-like roles that tokens.md writes as `#AARRGGBB`.

```kotlin
package <pkg>.ui.theme

import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.ui.graphics.Color

// Values: docs/design-system/mobile/tokens.md (Color). Every role is set on purpose: a role left
// out of lightColorScheme() falls back to the Material 3 baseline purple.

internal val lightScheme =
    lightColorScheme(
        primary = Color(0xFFRRGGBB),
        onPrimary = Color(0xFFRRGGBB),
        primaryContainer = Color(0xFFRRGGBB),
        onPrimaryContainer = Color(0xFFRRGGBB),
        inversePrimary = Color(0xFFRRGGBB),
        secondary = Color(0xFFRRGGBB),
        onSecondary = Color(0xFFRRGGBB),
        secondaryContainer = Color(0xFFRRGGBB),
        onSecondaryContainer = Color(0xFFRRGGBB),
        tertiary = Color(0xFFRRGGBB),
        onTertiary = Color(0xFFRRGGBB),
        tertiaryContainer = Color(0xFFRRGGBB),
        onTertiaryContainer = Color(0xFFRRGGBB),
        error = Color(0xFFRRGGBB),
        onError = Color(0xFFRRGGBB),
        errorContainer = Color(0xFFRRGGBB),
        onErrorContainer = Color(0xFFRRGGBB),
        background = Color(0xFFRRGGBB),
        onBackground = Color(0xFFRRGGBB),
        surface = Color(0xFFRRGGBB),
        onSurface = Color(0xFFRRGGBB),
        surfaceVariant = Color(0xFFRRGGBB),
        onSurfaceVariant = Color(0xFFRRGGBB),
        surfaceTint = Color(0xFFRRGGBB),
        inverseSurface = Color(0xFFRRGGBB),
        inverseOnSurface = Color(0xFFRRGGBB),
        outline = Color(0xFFRRGGBB),
        outlineVariant = Color(0xFFRRGGBB),
        scrim = Color(0xFF000000),
        surfaceBright = Color(0xFFRRGGBB),
        surfaceDim = Color(0xFFRRGGBB),
        surfaceContainerLowest = Color(0xFFRRGGBB),
        surfaceContainerLow = Color(0xFFRRGGBB),
        surfaceContainer = Color(0xFFRRGGBB),
        surfaceContainerHigh = Color(0xFFRRGGBB),
        surfaceContainerHighest = Color(0xFFRRGGBB)
    )

internal val darkScheme =
    darkColorScheme(
        // the same 36 roles, dark values
    )
```

`darkScheme` lists the same 36 named arguments in the same order. Named arguments only, so each line
can be checked against its tokens.md row.

## `ui/theme/Type.kt`

```kotlin
package <pkg>.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.font.FontFamily

// Values: docs/design-system/mobile/tokens.md (Typography). Sizes and line heights are the
// Material 3 defaults unless a style below says otherwise. fontFamily is set on every style:
// Typography() has no single default family to swap, so a style left alone keeps the platform face.

private val appFontFamily = FontFamily.Default

private val baseline = Typography()

internal val appTypography =
    Typography(
        displayLarge = baseline.displayLarge.copy(fontFamily = appFontFamily),
        displayMedium = baseline.displayMedium.copy(fontFamily = appFontFamily),
        displaySmall = baseline.displaySmall.copy(fontFamily = appFontFamily),
        headlineLarge = baseline.headlineLarge.copy(fontFamily = appFontFamily),
        headlineMedium = baseline.headlineMedium.copy(fontFamily = appFontFamily),
        headlineSmall = baseline.headlineSmall.copy(fontFamily = appFontFamily),
        titleLarge = baseline.titleLarge.copy(fontFamily = appFontFamily),
        titleMedium = baseline.titleMedium.copy(fontFamily = appFontFamily),
        titleSmall = baseline.titleSmall.copy(fontFamily = appFontFamily),
        bodyLarge = baseline.bodyLarge.copy(fontFamily = appFontFamily),
        bodyMedium = baseline.bodyMedium.copy(fontFamily = appFontFamily),
        bodySmall = baseline.bodySmall.copy(fontFamily = appFontFamily),
        labelLarge = baseline.labelLarge.copy(fontFamily = appFontFamily),
        labelMedium = baseline.labelMedium.copy(fontFamily = appFontFamily),
        labelSmall = baseline.labelSmall.copy(fontFamily = appFontFamily)
    )
```

A style whose size differs from the M3 default (tokens.md says so) overrides only that style, in the
shape ktlint wants once the line passes 100 columns:

```kotlin
        bodyLarge = baseline.bodyLarge.copy(
            fontFamily = appFontFamily,
            fontSize = 17.sp,
            lineHeight = 24.sp
        ),
```

(import `androidx.compose.ui.unit.sp`).

## `ui/theme/Shape.kt`

```kotlin
package <pkg>.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Shapes
import androidx.compose.ui.unit.dp

// Values: docs/design-system/mobile/tokens.md (Radius and shape).

internal val appShapes =
    Shapes(
        extraSmall = RoundedCornerShape(4.dp),
        small = RoundedCornerShape(8.dp),
        medium = RoundedCornerShape(12.dp),
        large = RoundedCornerShape(16.dp),
        extraLarge = RoundedCornerShape(28.dp)
    )
```

The public `Shapes` constructor takes these five; the Expressive steps (`largeIncreased` and up) stay
at their defaults.

## `ui/theme/Spacing.kt`

```kotlin
package <pkg>.ui.theme

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

// Values: docs/design-system/mobile/tokens.md (Spacing). Read through AppTheme.spacing.

@Immutable
data class Spacing(
    val xs: Dp = 4.dp,
    val sm: Dp = 8.dp,
    val md: Dp = 12.dp,
    val lg: Dp = 16.dp,
    val xl: Dp = 24.dp,
    val xxl: Dp = 32.dp
)

internal val LocalSpacing = staticCompositionLocalOf { Spacing() }
```

Keep the steps tokens.md lists, with the same names on iOS (`Spacing.md`).

## `ui/theme/Theme.kt`

```kotlin
package <pkg>.ui.theme

import android.os.Build
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.ui.platform.LocalContext

/**
 * The app's theme: brand color scheme, type, shapes and spacing on top of Material 3.
 * dynamicColor stays false unless the product decides otherwise: the brand palette is the product.
 */
@Composable
fun AppTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    dynamicColor: Boolean = false,
    content: @Composable () -> Unit
) {
    val colorScheme =
        when {
            dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S -> {
                val context = LocalContext.current
                if (darkTheme) dynamicDarkColorScheme(context) else dynamicLightColorScheme(context)
            }

            darkTheme -> darkScheme

            else -> lightScheme
        }
    CompositionLocalProvider(LocalSpacing provides Spacing()) {
        MaterialTheme(
            colorScheme = colorScheme,
            typography = appTypography,
            shapes = appShapes,
            content = content
        )
    }
}

/** Tokens Material 3 has no slot for. Colors, type and shapes stay on MaterialTheme. */
object AppTheme {
    val spacing: Spacing
        @Composable
        @ReadOnlyComposable
        get() = LocalSpacing.current
}
```

The function and the object share the name, like `MaterialTheme` does: `AppTheme { }` wraps content,
`AppTheme.spacing.md` reads a token. The blank lines between the `when` branches are ktlint's rule
once one branch spans several lines.

## Extra roles: `ui/theme/ExtendedColors.kt`

Only when tokens.md has an extra role (`success` and the rest). Without one there is no
`ExtendedColors` and no `AppTheme.extendedColors`. Each extra role adds its four properties (`warning`,
`onWarning`, `warningContainer`, `onWarningContainer`) in the same order to the class and to both
value sets.

```kotlin
package <pkg>.ui.theme

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

// Roles Material 3 has no slot for, added because the app renders these states.
// Values: docs/design-system/mobile/tokens.md (Color). Read through AppTheme.extendedColors.

@Immutable
data class ExtendedColors(
    val success: Color,
    val onSuccess: Color,
    val successContainer: Color,
    val onSuccessContainer: Color
)

internal val lightExtendedColors =
    ExtendedColors(
        success = Color(0xFFRRGGBB),
        onSuccess = Color(0xFFRRGGBB),
        successContainer = Color(0xFFRRGGBB),
        onSuccessContainer = Color(0xFFRRGGBB)
    )

internal val darkExtendedColors =
    ExtendedColors(
        success = Color(0xFFRRGGBB),
        onSuccess = Color(0xFFRRGGBB),
        successContainer = Color(0xFFRRGGBB),
        onSuccessContainer = Color(0xFFRRGGBB)
    )

internal val LocalExtendedColors = staticCompositionLocalOf { lightExtendedColors }
```

Then in `Theme.kt` provide it beside spacing and add the accessor:

```kotlin
    CompositionLocalProvider(
        LocalSpacing provides Spacing(),
        LocalExtendedColors provides if (darkTheme) darkExtendedColors else lightExtendedColors
    ) {
```

```kotlin
    val extendedColors: ExtendedColors
        @Composable
        @ReadOnlyComposable
        get() = LocalExtendedColors.current
```

## A brand font

Bundle the files; do not add the downloadable-fonts artifact (it needs Play services at runtime and a
certificate array, and fails silently offline).

- Copy one file per weight into `res/font/`, renamed to lowercase letters, digits and `_`
  (`brand_regular.ttf`, `brand_medium.ttf`, `brand_bold.ttf`). The license file stays with the
  project's other third-party notices.
- Replace `appFontFamily` and import `androidx.compose.ui.text.font.Font`,
  `androidx.compose.ui.text.font.FontWeight` and `<pkg>.R`:

```kotlin
private val appFontFamily =
    FontFamily(
        Font(R.font.brand_regular, FontWeight.Normal),
        Font(R.font.brand_medium, FontWeight.Medium),
        Font(R.font.brand_bold, FontWeight.Bold)
    )
```

A weight the styles use but no file provides is synthesized (faux bold); list each weight the type
table uses and ship a file for it. With no files available, keep `FontFamily.Default`, finish the rest
of the phase, and mark `inventory.md` Type family `partial` with the reason.

## `MainActivity.kt`

The only edit outside `ui/theme/`: the bare `MaterialTheme {` that `android-bootstrap` writes becomes
`AppTheme {`, and its import follows:

- delete `import androidx.compose.material3.MaterialTheme` (now unused; ktlint fails on it);
- add `import <pkg>.ui.theme.AppTheme` in lexicographic order (after `<pkg>.status.StatusScreen`).

If `MainActivity` already wraps content in a project theme, leave it. If it calls `MaterialTheme(`
with arguments, stop and report: someone themed it by hand, and that is an existing theme to merge,
not a line to replace.

## What this phase must not do

- **No component or screen edits.** A screen that hardcodes a color, or a `@Preview` that wraps
  content in bare `MaterialTheme { }` (the seed `StatusContentPreview` does), is reported to
  `android-component-checker` through the report, not patched here.
- **No new dependency.** `material3`, `ui` and their transitive `foundation` and `runtime` are already
  in the catalog.
- **No manifest or XML theme edit.** The bootstrap's window theme is light; in dark mode the window
  shows a light frame before Compose draws. Name it in the report as a follow-up
  (`values-night` window background), do not fix it here.
- **No `docs/` writes yet.** Phase 7 runs after this gate, so the docs describe what shipped.

## Gate

- The changed files are only `ui/theme/*.kt`, `MainActivity.kt`, and `res/font/*` when a font was
  bundled. Anything else needs a reason you can state. Compare with phase 0's hash list, not
  `git status`: it shows an uncommitted tree as one `??` line and a staged checkpoint as every
  earlier step's `A ` file, so only after a commit does it show this run's work alone.

  ```bash
  (cd <ANDROID_ROOT> && git ls-files -co --exclude-standard -z | xargs -0 shasum) | diff <scratch>/ds-import/files-android.txt - | awk '/^[<>]/ {print $3}' | sort -u
  ```
- `grep -rn 'RRGGBB' app/src/main/kotlin` prints nothing.
- `lightScheme` and `darkScheme` name the same 36 roles.
- `grep -rn 'MaterialTheme {' app/src/main/kotlin/<pkg-path>/MainActivity.kt` prints nothing.
