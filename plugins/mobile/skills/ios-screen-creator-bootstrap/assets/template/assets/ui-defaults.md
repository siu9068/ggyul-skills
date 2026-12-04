# UI defaults (iOS): the values you pick while building, and where they come from

A value nobody chose is still a value: an unset stack spacing is the system's guess, a 13pt padding sits
off every scale, a fixed 15pt font never grows. Each spacing, size, radius and timing comes from, in this
order:

1. **The project**: a DesignSystem token (Appendix A "Design system and tokens"), a value the style or
   component you reuse already applies, the step sibling screens use.
2. **The platform**: what the SwiftUI control does by default (`List` insets, `Form` rows, sheet and
   alert layout). Prefer it over a number.
3. **This file**, only where the first two say nothing.

Leaving either source is fine when the screen needs it; the reason goes in one line in the Gate 2 plan or
the Brief, or the next reader "fixes" it back. Items marked **[fixed]** are floors: new code meets them
even where existing code does not.

## Spacing and layout

| what | default | note |
|---|---|---|
| grid | multiples of 4pt | 2pt only for hairline offsets |
| scale | 4, 8, 12, 16, 20, 24, 32, 40 | name them with tokens once a DesignSystem exists |
| screen side margin | system layout margins (16pt iPhone, 20pt wider) | a `List`/`Form` already applies them; do not add your own |
| related items in a stack | 8 | label above its value: 4 |
| groups within a screen | 16 to 24 | whitespace groups before borders and cards do |
| control to its button | 8 | a shared border is a deliberate 0 |
| safe area **[fixed]** | content stays inside it | a background may extend with `.ignoresSafeArea(edges:)`, content never |

## Touch targets **[fixed]**

Every tappable element, custom or system, is at least 44x44pt including its content shape: anything
smaller (an icon, a short text `Button`) gets `.frame(minWidth: 44, minHeight: 44).contentShape(.rect)` on
its label. At least 8pt between adjacent targets.

## Typography

Text styles, never fixed sizes **[fixed]**, so Dynamic Type works. Sizes at the default (Large) setting:

| style | size | use |
|---|---|---|
| `.largeTitle` | 34 | navigation large title (the system draws it) |
| `.title` / `.title2` / `.title3` | 28 / 22 / 20 | section and card titles |
| `.headline` | 17 semibold | row titles, emphasis |
| `.body` | 17 | default text |
| `.callout` | 16 | secondary body |
| `.subheadline` | 15 | row subtitles |
| `.footnote` | 13 | metadata |
| `.caption` / `.caption2` | 12 / 11 | labels on images, timestamps |

A brand font goes through DesignSystem as `Font.custom(name, size:, relativeTo:)`. A dimension that must
grow with text (an icon beside a label, a badge) is `@ScaledMetric`. At accessibility sizes a horizontal
row may need to stack: `ViewThatFits` or `dynamicTypeSize.isAccessibilitySize`.

## Radius

Controls 8 to 10, cards 12 to 16, sheets and alerts: the system's. A nested shape uses the outer radius
minus the padding between them, or reads as a mistake.

## Color **[fixed]**

Every color has a dark appearance (asset catalog Any/Dark, or a semantic system color). Text contrast
4.5:1; large text and icons 3:1, large meaning 24pt and up, or 19pt and up when bold (WCAG's 18pt and
14pt bold at 1pt = 1 web px: `.title` and larger, or `.title3` and larger in bold); measured, not estimated. Prefer
`.primary`, `.tint`, `.separator`, `.background` (shape styles) where the brand does not differ. **Not for
body-size text**: `.secondary` / `Color(.secondaryLabel)` (`#8A8A8E` on `#FFFFFF` = 3.44:1) and system
red (`#FF3B30` on `#FFFFFF` = 3.55:1) both fail AA, and so does the system blue tint on text
(`#007AFF` on `#FFFFFF` = 4.02:1, iOS 26 `#0088FF` on `#F2F2F7` = 3.15:1: a borderless retry button's label); use the DesignSystem color for the role, or keep them
to large text, icons and decoration.

## Sheets, alerts, dialogs

- Sheets: `.presentationDetents([.medium, .large])` when content is short; show the drag indicator with
  more than one detent; no custom sheet background (Liquid Glass).
- Alerts: for critical, blocking decisions only; at most two buttons, three at the very most. The action
  is a verb ("Delete", "Discard"), never "OK/Yes". `role: .destructive` on the destructive one,
  `role: .cancel` on cancel; the system decides their order, so do not reorder by hand.
- A destructive action from a menu or row confirms with `.confirmationDialog`, not an alert.
- Load failures render inline with a retry, not only as an alert someone dismisses.

## Lists and states

- Row height: let content decide, never below 44pt. Swipe actions: destructive on the trailing edge.
- A `Button` inside a `List` row takes `.buttonStyle(.borderless)` or the whole row becomes its target.
- Loading: an inline `ProgressView`, or the loaded layout with `.redacted(reason: .placeholder)`.
- Empty: `ContentUnavailableView` with a title, an SF Symbol, one line of description (`.primary`: the
  default secondary gray fails AA at body size), and the action that fills it when there is one. Make it
  the only row of the `List` carrying `.refreshable` (`.listRowBackground(Color.clear)`), or the content
  of that `ScrollView`, never an overlay: it scrolls at large type and pull to refresh still works.

## Motion and feedback

- System animations; custom ones 0.2 to 0.35s. Respect `accessibilityReduceMotion` **[fixed]**.
- Completed actions: `.sensoryFeedback(.success, trigger:)`. No custom toast unless DesignSystem has one.

## Keyboard and forms

`Form` or a `ScrollView` so the keyboard never covers the focused field; `@FocusState` moves between
fields; `.submitLabel(.next / .done)`; `.textContentType` and `.keyboardType` set for email, phone,
one-time codes; `.scrollDismissesKeyboard(.interactively)`. `.keyboardType` and
`.textInputAutocapitalization` are iOS-only: in a package that also builds for macOS, wrap them in
`#if os(iOS)`.

## Before calling it done

Always:
1. Every value came from a token, the platform, or this file, and deviations have a reason.
2. Dark mode looked at.
3. The largest accessibility text size looked at (simulator), or named as not seen.
4. Every tappable thing is a `Button` (or a control) and at least 44x44pt including its content shape.
5. Icon-only buttons have labels; rows read as one element; headers are headers.
6. Loading, empty and failed states exist where Gate 1 said they would.
7. Nothing custom sits behind a navigation bar, toolbar, tab bar or sheet.

When present: a form (keyboard never covers the field, submit labels); a list (borderless row buttons,
stable identity); a sheet (detents); a destructive action (confirmation, `role: .destructive`).
