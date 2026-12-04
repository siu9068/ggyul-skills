# UI defaults (macOS): the values you pick while building, and where they come from

A value nobody chose is still a value: an unset stack spacing is the system's guess, a 13pt padding sits
off every scale, a fixed 15pt font ignores the text style the rest of the window uses. Each spacing, size,
radius and timing comes from, in this order:

1. **The project**: a DesignSystem token (Appendix A "Design system and tokens"), a value the style or
   component you reuse already applies, the step sibling screens use.
2. **The platform**: what the SwiftUI control does by default on a Mac (`List` and `Table` rows, `Form`
   with `.formStyle(.grouped)`, toolbar placement, sheet and alert layout). Prefer it over a number.
3. **This file**, only where the first two say nothing.

Leaving either source is fine when the screen needs it; the reason goes in one line in the Gate 2 plan or
the Brief, or the next reader "fixes" it back. Items marked **[fixed]** are floors: new code meets them
even where existing code does not. Numbers marked *measured* were read from AppKit on macOS 26.6 on
2026-10-19; the rest are this file's defaults, not Apple's published values.

## Spacing and layout

| what | default | note |
|---|---|---|
| grid | multiples of 4pt | 2pt only for hairline offsets |
| scale | 4, 8, 12, 16, 20, 24, 32 | name them with tokens once a DesignSystem exists |
| content margin | what `List`, `Form` and `Table` apply | do not add your own around them |
| related items in a stack | 8 | label above its value: 4 |
| groups within a pane | 16 to 20 | whitespace groups before borders and cards do |
| control to its button | 8 | a shared border is a deliberate 0 |

## Windows and columns **[fixed]**

- The window has a minimum size the content still works at: `.frame(minWidth:minHeight:)` on the root
  content, or `.windowResizability(.contentMinSize)` on the scene. Pick the numbers by looking at the
  screen at that size (R2a), not from this file.
- Sidebar width through `.navigationSplitViewColumnWidth(min:ideal:max:)`; the detail column takes the
  rest and lays out from the minimum window to full screen without clipping.
- A first launch size through `.defaultSize(width:height:)` on the scene.
- A second window only when Gate 1 decided one (`WindowGroup(id:)` plus `openWindow(id:)`), and its root
  is a split view or a single pane, never a bare `NavigationStack`.
- Settings live in the `Settings` scene (Command-comma for free), never in a sidebar item.

## Pointer, keyboard and focus **[fixed]**

A Mac has no touch-target floor: the pointer is precise. What it has instead:

- Every primary action has a keyboard path: a `.keyboardShortcut` on its button, or a menu command in
  `.commands` (`CommandMenu`, `CommandGroup`), which also makes it discoverable in the menu bar.
- Refresh is a toolbar button with Command-R (`.keyboardShortcut("r")`) calling the same async method as
  the first load. `.refreshable` alone leaves a Mac user no way to retry: there is no pull to refresh.
- Standard shortcuts keep their meaning (Command-N new, Command-F find through `.searchable`,
  Command-comma Settings, Command-W close); a new shortcut never takes one of them over.
- An icon-only button carries a name for VoiceOver (`Label(...)` with `.labelStyle(.iconOnly)`, or
  `.accessibilityLabel`) **and** a `.help("...")` tooltip: Mac users hover to learn what an icon does.
- A custom clickable element shows that it is one: a hover state (`.onHover`), the pointer it should have
  (`.pointerStyle(.link)` for a link; it typechecks at a macOS 15 deployment target), and keyboard focus (`.focusable()`, `@FocusState`)
  when it is not already a `Button` or a control.
- `Button`, never `.onTapGesture`: a tap gesture is unreachable from the keyboard and from VoiceOver.
- Control size from the platform (`.controlSize(.regular)` is the default); `.small` or `.large` only where
  the surrounding UI does the same (an inspector, a toolbar), never a frame scaled to look bigger.
- Text the user may want to copy (an id, an address, an error) gets `.textSelection(.enabled)`.

## Typography

Text styles, never fixed sizes **[fixed]**, so a brand font change or a future text-size setting reaches
every screen. Sizes on macOS, *measured* with `NSFont.preferredFont(forTextStyle:)`:

| style | size | use |
|---|---|---|
| `.largeTitle` | 26 | rare on a Mac; a hero number |
| `.title` / `.title2` / `.title3` | 22 / 17 / 15 | pane and section titles |
| `.headline` | 13 bold | row titles, emphasis |
| `.body` | 13 | default text |
| `.callout` | 12 | secondary body |
| `.subheadline` | 11 | row subtitles |
| `.footnote` / `.caption` / `.caption2` | 10 / 10 / 10 (caption2 medium weight) | metadata, timestamps |

Mac body text is 13pt, smaller than on a phone, so almost every text on a Mac screen is held to the body
contrast bar below. A brand font goes through DesignSystem as `Font.custom(name, size:, relativeTo:)`.
Whether a system text-size setting scales SwiftUI text styles on macOS 26 was not measured; build as if it
might.

## Radius

Controls follow the control style (do not round a system button by hand), cards 8 to 12, sheets and
alerts: the system's. A nested shape uses the outer radius minus the padding between them.

## Color **[fixed]**

Every color has a dark appearance (asset catalog Any/Dark, or a semantic system color). Text contrast
4.5:1; large text and icons 3:1, large meaning 24pt and up, or 19pt and up when bold (WCAG's 18pt and
14pt bold at 1pt = 1 web px: `.largeTitle` only, or `.title` in bold, on a Mac); measured, not estimated.
Prefer `.primary`, `.tint`, `.separator`, `.background` (shape styles) where the brand does not differ.
**Not for body-size text**, *measured* in the default light appearance on the `#FFFFFF` window
background: `.secondary` (`NSColor.secondaryLabelColor` composites to `#808080` on `#FFFFFF` = 3.95:1),
system red (`#FF383C` on `#FFFFFF` = 3.57:1), the default blue accent used as text (`#007AFF` on `#FFFFFF`
= 4.02:1; the accent follows the user's System Settings choice), system blue (`#0088FF` on `#FFFFFF` =
3.52:1), and system green and orange (`#34C759` on `#FFFFFF` = 2.22:1, `#FF8D28` on `#FFFFFF` = 2.31:1,
below even the large-text bar). The link color passes (`#0068DA` on `#FFFFFF` = 5.26:1). In the dark
appearance (`#1E1E1E` window background) most of them pass (`#9A9A9A` on `#1E1E1E` = 5.92:1 for secondary
text), so a dark-mode-only look misses them; the blue accent fails there too (`#007AFF` on `#1E1E1E` =
4.15:1). Use the DesignSystem color for the role, or keep these to large text, icons and decoration.

## Window chrome

The sidebar, the toolbar and the window background draw their own material (sidebar vibrancy; the
toolbar's glass on macOS 26): no custom `.background` on the sidebar `List`, no `.toolbarBackground`, no
`NSWindow` appearance changes. Toolbar items go in `.toolbar` with a placement when the default is wrong
(`.primaryAction`, `.navigation`); a pane's own buttons go in that pane, not in the window toolbar.

## Sheets, alerts, dialogs

- A sheet on a Mac sizes to its content: give it a `.frame(minWidth:minHeight:)` and the buttons a
  `.keyboardShortcut(.defaultAction)` (Return) and `.keyboardShortcut(.cancelAction)` (Escape).
- Prefer an inspector (`.inspector(isPresented:)`) or a detail pane over a sheet for anything the user
  edits while looking at the window.
- Alerts: for critical, blocking decisions only; the action is a verb ("Delete", "Discard"), never
  "OK/Yes". `role: .destructive` on the destructive one, `role: .cancel` on cancel; the system orders them.
- A destructive action from a menu, a context menu or a row confirms with `.confirmationDialog`.
- Load failures render inline with a retry, not only as an alert someone dismisses.

## Lists, tables and states

- A collection with several attributes per item is a `Table` (sortable columns), not a `List` of cards.
- Rows support selection where the window acts on a selected item, and a `.contextMenu` for row actions
  (with the same actions reachable from the toolbar or a menu).
- Loading: an inline `ProgressView`, or the loaded layout with `.redacted(reason: .placeholder)`.
- Empty: `ContentUnavailableView` with a title, an SF Symbol, one line of description (`.primary`: the
  default secondary gray fails AA at body size), and the action that fills it when there is one.
- The toolbar, with its refresh and Command-R, is attached outside the state `switch`, so it exists in
  the loading, empty and failed states too.

## Motion and feedback

- System animations; custom ones 0.2 to 0.35s. Respect `accessibilityReduceMotion` **[fixed]**.
- No haptics: a Mac has none worth designing for. Completion shows in the content itself.

## Forms

`Form` with `.formStyle(.grouped)` for settings-like panes; `@FocusState` moves between fields; Return
submits through the default action; `.textContentType` where it applies. No keyboard-avoidance work: the
keyboard never covers a Mac window.

## Before calling it done

Always:
1. Every value came from a token, the platform, or this file, and deviations have a reason.
2. Dark mode looked at.
3. The window looked at at its minimum size and at a wide one.
4. Every primary action reachable from the keyboard (a shortcut or a menu command), refresh on Command-R.
5. Icon-only buttons have a label and a `.help` tooltip; rows read as one element; headers are headers.
6. Loading, empty and failed states exist where Gate 1 said they would.
7. Nothing custom painted behind the sidebar, the toolbar or the window background.

When present: a form (default and cancel actions); a table (sortable where it helps, selection); a sheet
(minimum frame); a destructive action (confirmation, `role: .destructive`); a feature that reaches files,
the camera or other protected resources (its entitlement, in the same change).
