# Phases 2 and 3: synthesis and contrast

Phase 1 produced measurements from references that disagree. This phase produces **one** token set
that both platforms render, and proves every text and icon pair in it is readable.

Contents: the one rule, ranking references, color roles, deriving roles (tone recipe), dark,
iOS mapping, macOS mapping, typography, units spacing radius, elevation, interaction and touch, brand
vs platform, phase 3 contrast, gate.

`<skill>` below is this skill's directory. Before approval the scripts run from there; phase 7
copies them into `docs/design-system/mobile/` so readers can rerun every number.

## The one rule that keeps this honest

| | what it is | where it goes |
|---|---|---|
| **Sourced** | "brand guide prints `#2F6B4F` for primary actions" | `tokens.md` Sourced, with the reference |
| **Proposed** | "therefore `primary` light `#2F6B4F`, dark `#96D4B3` (derived)" | the sections below the `---`, with an Origin |

A measurement filed as a decision loses its provenance; a decision filed as a measurement borrows
authority it did not earn. Six weeks later nobody can tell which colors were chosen and which were
found. Every proposed value carries an Origin: `sourced: <reference>`, `derived: <how>`, or
`default: <M3 baseline or iOS system> (references silent)`.

## Ranking the references

Do not pick a favorite per value. A blue from one app, a radius from another and a type scale from a
third belongs to nobody.

1. **Rank them.** A single reference is the direction (`lead=<ref>`) in every mode. With several,
   ask, or infer from how the user described them, which one is (`lead=<ref>`). The rest are
   tie-breakers. Non-interactive and pre-approved runs do not ask: they take the default precedence
   below, which ranks values by kind and names no single reference, and write `lead=default(assumed)`
   in the Plan line.
2. **Default precedence** when the user gave no ranking: values the brand guide prints, then design
   tool exports (Material Theme Builder, Figma or Tokens Studio variables), then an existing web
   `docs/design-system/tokens.md`, then screenshot measurements, then derivation. A Material Theme
   Builder export always beats derivation for the roles it contains.
3. **Take the palette as a relationship** from the lead, or under the default precedence from the
   reference that supplies the most color roles (an export over a guide that prints three colors):
   how saturated the brand is against the neutrals, how far surfaces step apart, whether accents are
   analogous or complementary.
4. **Borrow deliberately**, one value at a time, naming the source ("radius from B, everything else
   from A").
5. **Name every conflict** you settled in `migration.md` `## Import decisions`. A brand guide that
   prints primary `#2F6B4F` while the Material Theme Builder export says `#2D694D` (its tone 40 when
   "color match" is off) is a conflict. The guide assigns that value to a role, so it wins and is
   pinned (phase 3, rule 2); record both. A value the guide prints for a use instead of a role
   ("Secondary text: `#8A9A92`") is weaker: which role it fills is our mapping, so it is not pinned,
   and when it fails contrast it is not used (phase 3, rule 3).

## Color roles: the vocabulary

The names are the Material 3 color roles, on both platforms, so one table describes both apps. You
fill slots; you never invent names.

| Role family | Meaning | Common mistake |
|---|---|---|
| `primary`, `onPrimary` | main action fill and the content on it | taking the most frequent color (that is text) |
| `primaryContainer`, `onPrimaryContainer` | tonal, selected, less prominent fills | using primary at low alpha instead |
| `secondary*`, `tertiary*` | quieter actions; a contrasting accent | duplicating primary under a new name |
| `error*` | destructive actions, error text, error banners | inventing one when the references have no error state (say so, use the M3 baseline) |
| `background`, `surface`, `onSurface` | canvas and the primary text on it | pure `#FFFFFF` / `#000000` when the brand tints its neutrals |
| `surfaceVariant`, `onSurfaceVariant` | quieter surface; secondary text and icons | making `onSurfaceVariant` too light to read |
| `surfaceContainerLowest` to `Highest`, `surfaceDim`, `surfaceBright` | the tonal elevation ladder | leaving them unset: they fall back to the M3 baseline purple tint |
| `outline`, `outlineVariant` | meaningful borders (text field), decorative dividers | one gray for both |
| `inverseSurface`, `inverseOnSurface`, `inversePrimary` | snackbar and toast | skipping them because no screen shows one yet |
| `scrim` | behind modals | brand-tinting it |

`surfaceTint` equals `primary`. The fixed roles (`primaryFixed` and the rest) are not set: no stock
material3 1.4.0 component reads them (checked in the 1.4.0 sources); custom code must not read them
either.

**Extra roles** (`success`, `warning`, `info`, each with `on*` and container pairs) are added only when
a reference or the app actually renders that state. They go to Compose `ExtendedColors` and to iOS
colorsets. A measured success green with no screen using it stays in the Sourced table and in
`inventory.md` Notes, so the first screen that needs it starts from a measurement.

The app renders a state when its code shows it, raw color or not, in either app: the token set is
one, so a state only the iOS app draws still gets the role on both platforms, and Android gets
`ExtendedColors` for it. The seed's `ServerStatusView` draws online in `.green` and unreachable in
`.orange`: that is a rendered success and a rendered warning, so both roles are added. Waiting for
a token-based screen would be circular, since the raw `.green` is drift that `ios-component-checker`
can only move to a token that exists. The value comes from a reference when one has it. Otherwise
the raw color the app renders is the seed, at its own chroma: `to-oklch.js --tones "#34C759"` with
no chroma argument for iOS system green, `"#FF9500"` for orange, then the primary tones from the
recipe below, containers capped as it says, labeled
`derived: tones of #34C759 (the .green ServerStatusView renders)`. Never pass the primary's C here:
it turns the green into a second primary (tone 40 `#3C6842`, C 0.078, against `#2F6B4F`). A raw red
is the `error` role already there.

Tone 40 sits at the primary's lightness whatever the seed (`#006E27` on `#2F6B4F` is 1.02:1), so only
hue and chroma tell success from primary. When an extra role's hue is within 30 degrees of the
primary's (the H `to-oklch.js` prints: success 147.44 against 161.08 here), color alone cannot carry
the status: the report gets `Decide: status is not conveyed by color alone`, and `patterns.md` (Edges
and interaction states) requires every status to show an icon or a text label next to its color.

## Deriving roles from a few brand colors

Most references give one to three brand colors, not thirty-six roles. Derive the rest with a tone
ladder instead of an HCT library:

```bash
node <skill>/assets/template-design-system/to-oklch.js --tones "#2F6B4F"          # primary palette
node <skill>/assets/template-design-system/to-oklch.js --tones "#2F6B4F" 0.035    # secondary
node <skill>/assets/template-design-system/to-oklch.js --tones "#2F6B4F" 0        # neutral and neutral variant, gray
```

A tone is CIE L*, the lightness Material 3 tones are defined on, so the recipe below keeps M3's
contrast behavior. Hue stays the brand's OKLCH hue; chroma drops only where sRGB cannot hold it.
Tertiary takes the same command on a hue 60 degrees away (`oklch(L C H+60)` with the primary's L, C
and H, converted with `node contrast.js --hex`), or the brand's accent if it has one.

**Neutrals are gray unless a reference tints them.** A reference tints them when it shows it, with a
canvas or card that samples at OKLCH C 0.008 or more or an export whose surface roles carry chroma,
or says it ("warm grays", "neutrals take the brand hue"). iOS system grays stay below that bar:
`#F2F2F7` is C 0.0066. Then the neutral ladder runs at C 0.012 and the neutral variant at 0.025, or
at the C that reproduces the values shown (Mixing an export, below). Otherwise both run at C 0. A
tone is a lightness, so every ratio stays what the tinted ladder gives, and iOS keeps its system
colors for the neutral roles (iOS mapping). Origin says which: `derived: neutral tone 98, gray
(references show no tint)`.

| Role | Palette | Light tone | Dark tone |
|---|---|---|---|
| primary / onPrimary | primary | 40 / 100 | 80 / 20 |
| primaryContainer / onPrimaryContainer | primary | 90 / 30 | 30 / 90 |
| inversePrimary | primary | 80 | 40 |
| secondary, tertiary families | secondary, tertiary | same tones as primary | same |
| background, surface / onSurface | neutral | 98 / 10 | 6 / 90 |
| surfaceDim / surfaceBright | neutral | 87 / 98 | 6 / 24 |
| surfaceContainerLowest, Low, (base), High, Highest | neutral | 100, 96, 94, 92, 90 | 4, 10, 12, 17, 22 |
| inverseSurface / inverseOnSurface | neutral | 20 / 95 | 90 / 20 |
| surfaceVariant / onSurfaceVariant | neutral variant | 90 / 30 | 30 / 80 |
| outline / outlineVariant | neutral variant | 50 / 80 | 60 / 30 |
| error family | M3 baseline unless the brand has a red | `#B3261E`, `#FFFFFF`, `#F9DEDC`, `#8C1D18` | `#F2B8B5`, `#601410`, `#8C1D18`, `#F9DEDC` |
| scrim | black | `#000000` | `#000000` |

Containers stay soft: the container rows (the container and its `on` role, both modes) take C at most
0.08. When a palette's C is higher, run its ladder again with `0.08` as the chroma and take those four
tones from it: tone 90 at a vivid seed's own chroma glows (system green gives `#74FE8D`; capped,
`#BDEFC2`). A tone is a lightness, so the cap leaves the pair's contrast as it was.

When the brand prints its primary exactly, use the exact value as light `primary` (the ladder supplies
the rest) as long as `onPrimary` on it passes. Every derived value is labeled `derived` in Origin, and
phase 3 measures it like any other.

**Mixing an export with the recipe.** A partial export (no surface ladder, no tertiary, no inverse
roles) leaves gaps the recipe fills. Export values win role by role and are never re-derived. A
derived role then has to sit right against its exported neighbors, because the recipe's tones assume
its own neutrals, not the export's:

- **Ladder order holds.** Light: `surfaceDim` below every container step, the steps ordered Lowest to
  Highest by darkening, and `surfaceBright` never darker than `surface`. Dark: `surfaceDim` never
  lighter than `surface`, the steps lightening Lowest to Highest, `surfaceBright` above them. Compare
  OKLCH L from `to-oklch.js`. A derived tone that breaks the order takes the exported neighbor's value
  (an export `surface` at tone 99 makes light `surfaceBright` equal `surface`, not tone 98).
- **Cross-mode identities hold.** Light `inversePrimary` equals dark `primary`, dark `inversePrimary`
  equals light `primary`, and `surfaceTint` equals `primary` in each mode. When the export lacks a role
  these define, copy its partner instead of taking the recipe's tone (dark `inversePrimary` is the
  printed light primary `#2F6B4F`, not tone 40 `#2D694D`).
- **The export's chroma holds.** A role missing from a palette the export partly covers (secondary,
  neutral, neutral variant) is derived with the C argument that reproduces that palette's exported
  members at their tones. Not the recipe's default, and not the C one member prints: 8-bit rounding
  scatters it (the export's four neutrals print 0.0115 to 0.0134). Count how many members each C
  reproduces:

  ```bash
  for c in $(seq -f '%.3f' 0.005 0.001 0.040); do
    echo "$c $(node <skill>/assets/template-design-system/to-oklch.js --tones "#2F6B4F" "$c" | grep -cE '#F5FEF9|#161D19|#0E1511|#DCE5DF')"
  done
  ```

  The C that reproduces every member is the argument: 0.012 for these four neutrals, and the same scan
  gives 0.016 for the neutral variant and 0.025 for the secondary (whose `#526259` prints 0.0243).
  When no C reproduces them all, take the one that reproduces most and name the misses in Origin.

Write each such choice in Origin (`derived: = surface, export tone 99 is above recipe tone 98`).

## Dark is mandatory

Mobile users switch to dark by system setting, so a light-only theme ships a broken app to them.

- A reference's own dark palette wins (a kept reference only: a rejected one contributes nothing).
- Otherwise derive with the recipe's dark column: the brand hue stays, lightness relationships invert
  (surfaces dark, text light), and the brand color goes lighter and less saturated (tone 80) so it
  reads on dark. Label every value `derived`.
- Light-only screenshots tell you nothing about dark. Never sample a dark value from a light shot.

## iOS mapping

Same roles, expressed the way iOS expects. Prefer a system semantic color where the brand does not
differ: it already adapts to dark, increased contrast and elevated (sheet) backgrounds.

| Role | iOS default | Use a brand colorset when |
|---|---|---|
| primary | `AccentColor` (app catalog, global tint) and `Color.dsPrimary` | always (it is the brand) |
| onPrimary, primaryContainer, onPrimaryContainer, the secondary family | `Color.dsX` colorsets | always |
| tertiary family | not mapped | a reference gives a tertiary or accent color |
| error family | `Color.dsError` colorset, same value as Android | always: system red `#FF3B30` on `#FFFFFF` is 3.55:1, below AA for text |
| surface, surfaceContainer | `systemBackground`, `secondarySystemBackground` | the brand tints its neutrals |
| background, onBackground, surfaceVariant, the other four container steps | not mapped: screens use `dsSurface` and `dsSurfaceContainer`, and iOS elevates sheets and grouped lists itself | the brand tints its neutrals |
| onSurface | `label` (`Color.primary`) | the brand tints its neutrals, or a "no pure black" rule |
| onSurfaceVariant | colorset | always: `secondaryLabel` composites to `#8A8A8E` on `#FFFFFF`, which is 3.44:1 |
| outline | colorset | always (no system counterpart) |
| outlineVariant | `separator` | a reference gives a divider color, or the brand tints its neutrals |
| extra roles (`success` ...) | colorsets | always (they exist only because the app renders them) |
| inverse roles, scrim, surfaceTint, surfaceDim, surfaceBright | not mapped | iOS has no snackbar, sheets dim themselves, and there is no tonal tint or dim/bright step; add only for a component that needs one |

**Which roles get a colorset.** A fresh app renders no token yet, so "the roles the app uses" cannot
decide; the table does. The fixed set is the 14 "always" roles (`Primary`, `OnPrimary`,
`PrimaryContainer`, `OnPrimaryContainer`, `Secondary`, `OnSecondary`, `SecondaryContainer`,
`OnSecondaryContainer`, `Error`, `OnError`, `ErrorContainer`, `OnErrorContainer`, `OnSurfaceVariant`,
`Outline`), plus every role whose condition holds, plus the extra roles. "The brand tints its
neutrals" means a reference does (Deriving roles, Neutrals); then the 11 neutral roles conditioned on
it (`Background`, `OnBackground`, `Surface`, `OnSurface`, `SurfaceVariant`, the five container steps,
`OutlineVariant`) get colorsets together, because a tinted canvas under system-gray containers reads
as two systems. Every other role keeps its tokens.md values with SwiftUI `not mapped`, and the first
component that needs one adds its colorset from those values.

A system color used in a pair is measured like any other, with its published sRGB value
(`label` `#000000` / `#FFFFFF`, `systemBackground` `#FFFFFF` / `#000000`, `secondarySystemBackground`
`#F2F2F7` / `#1C1C1E`, `separator` light composites to `#C6C6C8`). If a pair is borderline, sample a
simulator screenshot instead (ingest.md, section A).

## macOS mapping

A Mac app made by `macos-bootstrap` takes the iOS mapping and the iOS colorset set, with AppKit
system colors in place of UIKit ones. Values below were read with `NSColor.usingColorSpace(.sRGB)`
under the Aqua and Dark Aqua appearances on macOS 26.6, and the alpha colors composited over the
window background:

| Role | AppKit color | Light | Dark |
|---|---|---|---|
| surface | `windowBackgroundColor` | `#FFFFFF` | `#1E1E1E` |
| surfaceContainer | `controlBackgroundColor` | `#FFFFFF` | `#1E1E1E` |
| onSurface | `labelColor` (black or white at 85%) | composites to `#272727` | composites to `#DDDDDD` |
| outlineVariant | `separatorColor` (10%) | composites to `#E6E6E6` | composites to `#343434` |

- **Same colorsets.** `secondaryLabelColor` composites to `#808080` on `#FFFFFF`, which is 3.95:1,
  so `onSurfaceVariant` stays a colorset; `systemRed` `#FF383C` on `#FFFFFF` is 3.57:1, so the error
  family does too.
- **Surface and container are equal on macOS 26.** The two system colors resolved to the same value
  in both modes. When a reference shows cards or panels distinct from the canvas, `SurfaceContainer`
  gets a colorset on macOS, even with gray neutrals; otherwise a raised container is not visible.
- **AccentColor** is shown only while the user's system accent is Multicolor (apply-macos.md), so
  the `macOS` column says `Color.dsPrimary + AccentColor (Multicolor only)` for primary.
- **Status seeds are the Mac's own.** Measured the same way: `systemGreen` `#34C759` / `#30D158`,
  `systemOrange` `#FF8D28` / `#FF9230`, `systemRed` `#FF383C` / `#FF4245` (light / dark). Pass the
  light value to `to-oklch.js --tones` for a Mac-only run; iOS's `#FF9500` is not what a Mac renders.
- The pairs with system colors are measured like iOS's, with the values above.

## Typography

Take the family, the weights actually used, and the relationships. Map by role, not by size.

| Brand role | Compose M3 style (sp, size/line) | iOS text style (pt, size/line at default size) |
|---|---|---|
| Display / hero | `displaySmall` 36/44 | `.largeTitle` 34/41 |
| Page title (in content; bar titles belong to the platform) | `headlineSmall` 24/32 | `.title2` 22/28 |
| Section title | `titleLarge` 22/28 | `.title3` 20/25 |
| Emphasized body | `titleMedium` 16/24, medium | `.headline` 17/22, semibold |
| Body | `bodyLarge` 16/24 | `.body` 17/22 |
| Supporting | `bodyMedium` 14/20 | `.subheadline` 15/20 |
| Caption | `bodySmall` 12/16 | `.caption` 12/16 |
| Label (buttons, chips) | `labelLarge` 14/20, medium | `.body` semibold |

- **Weight:** one weight for both platforms when the brand states one for the role (the brand's
  rule beats either platform's convention). When the references are silent, Compose keeps M3's
  (display, headline and `titleLarge` 400, `titleMedium` and labels 500) and iOS keeps this skill's,
  which `Typography.swift` writes: Display bold, Page title, Section title and Label semibold,
  `.headline` semibold as Apple ships it, the rest regular. tokens.md writes `Compose / iOS` in the
  Weight column (`500 / semibold`). A single value means both platforms, 400 being iOS regular.
- **Android:** sizes in sp. M3 `Typography()` has no single default family to swap, so `fontFamily`
  is set on every one of the 15 styles; brand sizes that differ from the table override `fontSize`
  and `lineHeight` on that style only.
- **iOS, system font:** text styles stay untouched (`Font.body`, `.weight(.semibold)` for emphasis).
  A brand size that differs maps to the nearest text style, because a fixed `.system(size:)` stops
  scaling with Dynamic Type.
- **iOS, brand font:** `Font.custom(<PostScript name>, size: <the style's default size>, relativeTo: <style>)`.
- **Licensing:** a face the project has no license for stops the plan: propose the nearest available
  family and let the user decide. Non-interactive and pre-approved runs take that family and name
  the face under `Decide:`. A free (OFL) face is kept; phase 6 bundles its files.
- M3 Expressive's emphasized styles are internal to material3 1.4.0 and keep the platform face.
  That is a rule to know, not a token to set.

### macOS

The same eight roles on the same SwiftUI text styles, so `Typography.swift` is the iOS file. The
sizes they resolve to on a Mac (`Font.resolve(in:)` and `NSFont.preferredFont(forTextStyle:)` on
macOS 26.6; line from `NSLayoutManager.defaultLineHeight`):

| Brand role | Text style | macOS pt, size/line |
|---|---|---|
| Display / hero | `.largeTitle` | 26/32 |
| Page title | `.title2` | 17/22 |
| Section title | `.title3` | 15/20 |
| Emphasized body | `.headline` | 13/16, bold as Apple ships it |
| Body | `.body` | 13/16 |
| Supporting | `.subheadline` | 11/14 |
| Caption | `.caption` | 10/13 |
| Label (buttons, chips) | `.body` semibold | 13/16 |

A brand font uses these sizes in `Font.custom(_:size:relativeTo:)`. A reference measured from a Mac
capture maps to this column, never to the iOS one: a 13 pt body is the default here, not a sign of
a reduced text size. tokens.md writes them in its Typography `macOS text style` column.

## Units, spacing, radius

- **Units:** 1 web px = 1 dp = 1 pt; `rem` times 16. Screenshot px divide by the detected scale
  (ingest.md). Round to the 4-grid after converting, and keep the raw value in Sourced.
- **Spacing:** record the step, not every value: `xs` 4, `sm` 8, `md` 12, `lg` 16, `xl` 24, `xxl` 32
  by default, all on the 4-grid. Keep these six (screens need the neighbors of the steps the references
  show), and add a step only for a value a reference prints that none of them covers. A 1 dp hairline
  is a border width, not a spacing step. Compose `AppTheme.spacing.md`, SwiftUI `Spacing.md`.
- **Radius:** the M3 shape scale, `extraSmall` 4, `small` 8, `medium` 12, `large` 16, `extraLarge` 28,
  adjusted by what the brand's components use, not by the largest radius on screen (that is usually a
  pill). Material 3 assigns steps by component: text fields, menus and snackbars `extraSmall`, chips
  `small`, cards `medium`, FAB `large`, dialogs and bottom sheets `extraLarge`. A brand value moves a
  step only when it speaks for the step's whole class ("cards 16" sets `medium` 16). Two steps may
  then hold the same value (`medium` and `large` both 16): that is allowed, and the next step is never
  bumped to keep the scale rising. A value for one component that shares its step with others does not
  move the step: "inputs 8" as `extraSmall` would round every menu and snackbar too, so `extraSmall`
  stays 4 and the 8 belongs to the text field's DS wrapper. Buttons are the same case: the stock
  material3 `Button` is always a pill (`ButtonDefaults.shape`), whatever `Shapes` says. Write each
  per-component radius in `patterns.md` (Radius by element class) for the screen creators' wrappers;
  do not edit components here. iOS draws every radius with `.continuous` corners (`Radius.md`).

## Elevation

Three levels, never a ported CSS `box-shadow` string.

| Level | Android | iOS |
|---|---|---|
| flat | `surface`, no shadow | `systemBackground` or the brand surface |
| raised | a tonal step (`surfaceContainerLow` for cards), `shadowElevation` 0 to 1 dp only if the brand uses shadows | `secondarySystemBackground` or the brand container; a `.shadow` only if the brand uses one, sparingly |
| overlay | `surfaceContainerHigh` plus the component's own elevation (menus, sheets) | system sheet, menu and popover backgrounds or a material, never a custom bar or sheet background |

**macOS.** flat is the window background; raised is the container (a colorset when the reference
shows one, macOS mapping above), a `.shadow` only if the brand uses one; overlay is what the system
draws for menus, popovers and sheets. Sidebar, toolbar and title bar are vibrancy materials the
platform owns: no level, no token.

## Interaction, touch and the rest of mobile

- **Drop** hover, cursor, web breakpoints, `rem`, and CSS shadow strings. Record that they were dropped.
- **Pressed:** Android ripple from the content color (M3 default); iOS highlight read from
  `isPressed` in a `ButtonStyle`, as an opacity or a darker container. Write the mechanism, not a
  list of values.
- **Disabled:** M3 uses `onSurface` at 38% for content and 12% (buttons 10%) for containers; iOS
  dims controls itself. A brand rule replaces these only when the references show one.
- **Touch targets:** 48dp on Android, 44pt on iOS, measured on the tappable area.
- **Haptics:** which events get feedback (`HapticFeedbackType.Confirm` / `.sensoryFeedback(.success)`
  for a completed action, `.LongPress` / `.selection` for selection). None on scroll.
- **Safe areas and insets, keyboard, font scale to 200%, reduce motion:** behavior rules for
  `patterns.md`, not tokens.
- **What screenshots cannot answer** (pressed, disabled, motion, dark from light shots) stays
  unknown and goes to `inventory.md` as `missing`; it is not guessed here.

**macOS.** A pointer and a hardware keyboard, no touch. Keep hover and cursor out of the tokens all
the same: system controls draw their own hover and pressed states. No touch target, haptics, safe
area or software keyboard rule: control size comes from `.controlSize` (`.small`, `.regular`,
`.large`), the keyboard focus ring is the system's, and shortcuts belong to menus and toolbar items.

## Brand vs platform

The brand owns color roles, type, radius, spacing rhythm, content components (card, row, chip, button
look), illustration and brand icons. The platform owns navigation bars, tab bars, back gestures,
sheets, alerts, switches, pickers, text field behavior, the keyboard, pull to refresh, scroll physics,
system icons and font scaling. The brand tints platform controls (primary, `AccentColor`); it does not
rebuild them.

- **Liquid Glass (iOS 26) and M3 Expressive get rules, not tokens.** No custom backgrounds on
  navigation bars, toolbars, tab bars or sheets; glass for floating controls only; Expressive
  components adopted per component when a screen needs one.
- **macOS:** the platform owns the window chrome as well: sidebar, toolbar, title bar, menus and the
  menu bar, popovers, sheets and their vibrancy materials. The brand tints content and controls
  (`Color.dsPrimary`, `AccentColor` under Multicolor) and never paints those surfaces.
- **Dynamic color is off** (`dynamicColor = false`). Material You replaces the brand palette with the
  wallpaper's; turning it on is a product decision, recorded in `patterns.md` if made.

A brand guide's prohibitions ("never pill buttons", "no pure black text") are rules: they go to
`patterns.md` as written, and they constrain the proposal here.

## Phase 3: contrast, measured never asserted

Screenshots of polished apps fail WCAG AA more often than their polish suggests, and a failing pair
imported with "AA" next to it is the one output of this skill that can hurt users. Measure every pair,
light and dark, with the script:

```bash
node <skill>/assets/template-design-system/contrast.js "<fg>" "<bg>"
```

| Foreground | Background | Bar |
|---|---|---|
| onPrimary, onSecondary, onTertiary, onError | its base role | 4.5 |
| onPrimaryContainer and the other `on*Container` | its container | 4.5 |
| onSurface, onSurfaceVariant | surface, and each surfaceContainer step text sits on | 4.5 (onSurfaceVariant fails most often) |
| onBackground | background | 4.5 |
| inverseOnSurface, inversePrimary | inverseSurface | 4.5 |
| primary as text or link | surface | 4.5 |
| error as text | surface | 4.5; 3.0 when it only colors an icon or border |
| outline | surface | 3.0 when it carries meaning (text field border) |
| extra roles (`onSuccess` ...) | their base and container | 4.5 |
| extra roles as text (`success` ...) | surface | 4.5, like error (the seed's status label is text) |

For a 3.0 pair read the `AA large/focus` verdict; the body-text verdict does not apply. These are the
required pairs; `preview.js` measures exactly these, plus `onSurfaceVariant` on `surfaceVariant`,
which it labels as extra.

When a pair fails:

1. **Adjust lightness, keep hue** (a nearer tone from the same `--tones` ladder, or `oklch(L C H)`
   with a new L, measured as written). Record the original and the adjusted value side by side.
2. **A value the guide assigns to a role is pinned.** "Primary color: `#2F6B4F`" and "Error:
   `#B3261E`" pin `primary` and `error`. Adjust the side the guide did not pin (usually the `on*`
   color). When nothing passes, keep the pinned value and record the measured ratio, with its color
   pair, as an accepted failure in `migration.md` `## Import decisions`. Never write "AA" next to a
   number that does not reach it.
3. **A value the guide prints for a use is not pinned.** "Secondary text: `#8A9A92`" names a use;
   that it is `onSurfaceVariant` is our mapping. When it fails, it is not used: take the export's value
   for that role when an export has one, else the same hue with lightness adjusted (rule 1). The
   original goes into Contrast as `fail, replaced` with its pair and ratio, and both values into
   Import decisions, for the brand owner to confirm.
4. **Never fix contrast by changing a pairing rule** ("we will not put secondary text on containers")
   without writing that rule in `patterns.md`, where the component checkers can enforce it.

Write each ratio as `#FG` on `#BG`, then the ratio as `N.NN:1`, on one line, so
`<skill>/evals/check-contrast.sh` can recompute it in phase 8.

## Gate

- Every role in the `tokens.md` Color table has a light and a dark value with an Origin, or the line
  "left at default because the references do not answer it".
- Sourced and proposed are in separate tables; each sourced row cites its reference.
- Every pair above has a ratio from `contrast.js`, light and dark; failures are fixed or recorded.
- The iOS column says, for every role, colorset, which system color, or `not mapped`, following the
  colorset set above; every system color used in a pair was measured too. A macOS run says the same
  in tokens.md's Color `macOS` column, with the macOS mapping.
