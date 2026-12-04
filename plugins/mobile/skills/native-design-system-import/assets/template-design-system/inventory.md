# Mobile design system inventory: coverage map

<!-- Template from mobile:native-design-system-import. Set each status from evidence (the theme
     code, the shared components, a harvest scan), never from taste. `missing` is the honest default
     and a valid long-term state. Delete this comment once no TODO( marker is left. -->

TODO(android): initial Android statuses not set; the first writer for Android sets them from evidence, then deletes this line.
TODO(ios): initial iOS statuses not set; the first writer for iOS sets them from evidence, then deletes this line.
TODO(macos): initial macOS statuses not set; the first writer for macOS sets them from evidence, then deletes this line.

The first writer per platform is the import or that platform's screen-creator-bootstrap harvest, whichever runs
first. After that, a status moves only with evidence (see Who touches below).

Every element a product-grade mobile design system eventually answers, one row each, so gaps are
**visible** instead of discovered mid-screen. The file records coverage; it never prescribes a look.

**Status vocabulary**, one per cell:

| status | meaning |
|---|---|
| `filled` | exists on that platform; Notes or `tokens.md` / `components.md` point at the code that proves it |
| `partial` | some variants or states exist; Notes names what is missing |
| `missing` | nothing yet. **Not a to-do**: the first screen that needs it fills it |
| `N/A` | that platform or this product will never need it; Notes says why |

**The one rule: nobody builds an element to fill a row.** `<platform>-screen-creator` fills a row
when a screen actually needs the element and flips only its own platform's cell in the same change.
`<platform>-component-checker` downgrades a `filled` cell whose element drifted or was deleted.
`native-design-system-import` sets token and foundation rows from what it shipped, and never flips a
component row to `filled`: an import brings values, not components.

## 1. Foundation

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Brand and logo usage (variants, clear space, min size) | missing | missing | missing | |
| Icon set (Material Symbols behind `AppIcons`, SF Symbols, brand icons) | missing | missing | missing | |
| Icon sizes and weights | missing | missing | missing | |
| App icon and launch screen | missing | missing | missing | |

## 2. Tokens

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Color: primary / action | missing | missing | missing | |
| Color: text hierarchy (onSurface / onSurfaceVariant / disabled) | missing | missing | missing | |
| Color: surfaces and containers (surface, surfaceContainer ladder) | missing | missing | missing | |
| Color: lines (outline / outlineVariant, separator) | missing | missing | missing | |
| Color: error | missing | missing | missing | |
| Color: extra status (success / warning / info) | missing | missing | missing | |
| Color: inverse (snackbar, toast) | missing | missing | missing | |
| Color: scrim | missing | missing | missing | |
| Typography hierarchy (roles mapped to M3 styles and iOS text styles) | missing | missing | missing | |
| Type family (brand font loaded, or system font by decision) | missing | missing | missing | |
| Spacing scale | missing | missing | missing | |
| Radius and shape scale | missing | missing | missing | |
| Elevation (flat / raised / overlay) | missing | missing | missing | |
| Opacity steps (pressed, disabled) | missing | missing | missing | |
| Dark scheme | missing | missing | missing | |

## 3. Elements and interaction

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Pressed state (ripple / highlight) | missing | missing | missing | |
| Disabled state | missing | missing | missing | |
| Keyboard focus (hardware keyboard, switch access) | missing | missing | missing | |
| Touch target (48dp / 44pt) | missing | missing | missing | |
| Safe area and insets (edge-to-edge, system bars) | missing | missing | missing | |
| Keyboard / IME (insets, actions, scroll to field) | missing | missing | missing | |
| Dynamic type / font scale (200%, accessibility sizes) | missing | missing | missing | |
| Dark mode (every screen checked) | missing | missing | missing | |
| Reduce motion | missing | missing | missing | |
| Haptics (which events, which feedback type) | missing | missing | missing | |
| Motion (durations, easing, springs) | missing | missing | missing | |

## 4. Components

A component cell is `filled` only when its variants **and** states (pressed, disabled, loading as
applicable) are real and `components.md` has a row naming it, with its path on that platform. The
path to `filled` is explicit: `<platform>-screen-creator` and `<platform>-screen-creator-bootstrap` add
or update that `components.md` row when they promote or build a shared component, or when they name a
stock control (material3 `Button`, SwiftUI `.borderedProminent`) as the answer for the role, and flip
this cell in the same change. Until that row exists the cell is `partial` (rendered, by a stock
control or with one hardcoded look) or `missing`. Cells here carry the status only; the path lives in
`components.md`.

### Presentation

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Tooltip / popover | missing | missing | missing | |
| Menu (dropdown, context menu) | missing | missing | missing | |

### Feedback

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Snackbar / toast | missing | missing | missing | |
| Alert / confirm dialog | missing | missing | missing | |
| Banner (inline status) | missing | missing | missing | |

### Navigation

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Top app bar / navigation bar | missing | missing | missing | |
| Bottom navigation bar / tab bar | missing | missing | missing | |
| Back (system back, predictive back, edge swipe) | missing | missing | missing | |
| Tabs (in-screen) | missing | missing | missing | |

### Loading

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Progress indicator (circular, linear) | missing | missing | missing | |
| Placeholder / skeleton | missing | missing | missing | |
| Pull to refresh | missing | missing | missing | |

### Content

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Card | missing | missing | missing | |
| List row | missing | missing | missing | |
| Avatar | missing | missing | missing | |
| Badge | missing | missing | missing | |
| Empty state | missing | missing | missing | |

### Selection and input

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Text field (label, error, disabled) | missing | missing | missing | |
| Switch | missing | missing | missing | |
| Checkbox / radio | missing | missing | missing | |
| Segmented control | missing | missing | missing | |
| Picker (date, time, menu) | missing | missing | missing | |
| Chip (filter, input) | missing | missing | missing | |

### Action

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Button (primary, secondary, text, destructive; disabled, loading) | missing | missing | missing | |
| Icon button | missing | missing | missing | |
| FAB / floating action | missing | missing | missing | |
| Bottom action area (CTA above the keyboard and home indicator) | missing | missing | missing | |

### Layout

| Row | Android | iOS | macOS | Notes |
|---|---|---|---|---|
| Bottom sheet / sheet | missing | missing | missing | |
| Dialog / full-screen modal | missing | missing | missing | |
| Divider | missing | missing | missing | |
| Screen scaffold (bars, insets, content) | missing | missing | missing | |

Rows this taxonomy lacks that this product needs (a map, a media player, a chart) get **added**, not
squeezed into the nearest label.
