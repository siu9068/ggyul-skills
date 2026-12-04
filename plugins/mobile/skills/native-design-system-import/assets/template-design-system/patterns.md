# Mobile screen patterns

<!-- Template from mobile:native-design-system-import. Marker protocol as in tokens.md. Fill each
     platform part from a screen that platform ALREADY has; where there is no example yet, leave the
     marker. A blank is more useful than a fabricated standard, because the first real screen of
     that type gets to decide. Delete this comment once no TODO( marker is left. -->

How each type of screen is built, so screens of one type look and behave the same on each platform,
and the two platforms tell the same story in their own idiom.

## Screen states

TODO(android): Android column, from a screen that renders the state.
TODO(ios): iOS column, same.
TODO(macos): macOS column, same.

| State | Android | iOS | macOS | Rule |
|-------|---------|-----|-------|------|
| loading | | | | placeholder or inline progress shaped like the loaded content, not a full-screen spinner over it |
| empty | | | | says what to do next, not just "no data" |
| error | | | | distinguishes retryable from terminal; retry is a real action |
| offline | | | | names the cause; cached content stays visible when there is some |

## List screen

Shared rule: rows are one tap target each, at least 48dp / 44pt tall, with the whole row read as one
accessibility element. Pull to refresh is the platform's own control.

### Android

TODO(android): reference screen path, list container (`LazyColumn` + keys), row component, empty state.

### iOS

TODO(ios): reference screen path, `List` style (plain, inset grouped), row view, empty state (`ContentUnavailableView`).

### macOS

TODO(macos): reference screen path, the sidebar case it sits under, `List` or `Table`, row view, selection, empty state, refresh (toolbar button with Command-R; a Mac has no pull to refresh).

## Detail screen

### Android

TODO(android): reference screen path, where loading and error are gated, top app bar behavior.

### iOS

TODO(ios): reference screen path, where loading and error are gated, title display mode.

### macOS

TODO(macos): reference screen path, where loading and error are gated, toolbar items, window title and subtitle.

## Form screen

Shared rule: the field label stays visible while typing, errors render under the field and are
announced, the primary action stays reachable above the keyboard, and Return moves to the next field.

### Android

TODO(android): reference screen path, text field component, IME actions, `imePadding` placement.

### iOS

TODO(ios): reference screen path, field styling modifier, `@FocusState` chain, submit label.

### macOS

TODO(macos): reference screen path, `Form` style, `@FocusState` chain, the default action (Return) and cancel action (Escape).

## Edges and interaction states

TODO(shared): fill from the references the import measured.

- Edges: tonal surface steps or hairlines (`outlineVariant`), and where each is used
- Radius by element class: controls `<token>` / cards `<token>` / sheets and dialogs `<token>`
- Pressed: Android ripple in `<role>`; iOS highlight `<opacity or role>` read from `isPressed`
- Disabled: `<opacity or role>` on both platforms, content and container
- Keyboard focus (hardware keyboard, switch access): platform default indicator unless the brand sets one;
  its color on its surface as `<#fg>` on `<#bg>` = `<ratio>`, 3:1 being the bar
- Touch targets: 48dp Android, 44pt iOS, measured on the tappable area, not the glyph
- Haptics: which events vibrate (`HapticFeedbackType.<x>`, `.sensoryFeedback(.<x>)`), and none on scroll

## Brand vs platform boundary

TODO(shared): confirm against the references; write the brand guide's prohibitions here as plain rules.

Which elements the brand themes and which stay platform-owned is the table in `tokens.md`
(Platform boundary). The behavior rules that go with it:

- Platform navigation stays platform: Android system back and predictive back, iOS edge swipe and
  `NavigationStack` bars. The brand tints them, never rebuilds them.
- iOS 26 Liquid Glass: no custom backgrounds on navigation bars, toolbars, tab bars or sheets;
  `.buttonStyle(.glass)` / `.glassProminent` only for floating controls; `glassEffect` sparingly,
  inside a `GlassEffectContainer`, behind `if #available(iOS 26, *)` in DesignSystem only.
- M3 Expressive: shape morphing, spring motion and the new components are adopted per component,
  when a screen needs one, not as a theme switch.
- Dynamic color (Material You) is off (`dynamicColor = false`): the brand palette is the product.
  Turning it on is a product decision; record it here if made.

## Accessibility baseline for every screen

- Text scales: Android sp with font scale up to 200%, iOS Dynamic Type through accessibility sizes.
  No fixed heights around text (`heightIn(min =)`, not `height()`).
- Icon-only controls carry a label (`contentDescription`, `accessibilityLabel`); decorative images do not.
- One heading per screen marked as such (`semantics { heading() }`, `.accessibilityAddTraits(.isHeader)`).
- Motion respects reduce motion (`accessibilityReduceMotion`, the system animator scale).
- Dark mode is checked on every screen; it is a scheme, not an inversion.
- Safe areas and insets: edge-to-edge content on Android with insets applied, iOS content inside the
  safe area unless it is a background.
