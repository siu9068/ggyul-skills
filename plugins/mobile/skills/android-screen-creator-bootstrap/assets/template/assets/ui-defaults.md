# UI defaults (Compose): the values you pick while building, and where they come from

A screen sets dozens of values nobody specified: a gap, a padding, a target size, a snackbar duration.
A value nobody chose is still a value. A `Row` with no `Arrangement.spacedBy` puts its children at 0dp;
a 14dp padding sits off every scale the screen uses. None of it fails a build. This file gives each such
value a default, so nothing is improvised per screen.

## Where a value comes from, in this order

1. **This project's code.** A theme token, a shared composable's `XxxDefaults`, the value the sibling
   screen uses, Appendix A of the skill. A project value always wins over this file, and doing without one
   counts: a sibling that shows its spinner at once means no progress delay. One exception: a platform
   component's own defaults (`ListItem`'s 16dp content padding, `TopAppBar`'s height) win over a sibling
   screen's value, and its neighbours in the same container follow it so edges align, unless the project
   overrides that component consistently (every call site passes the same value, or a wrapper does).
2. **The defaults below**, only where the project has nothing.
3. **Deviate with a reason.** Either source can be left when the screen needs it; the reason goes in one
   line in the plan or the Brief.

Items marked **[fixed]** are floors (accessibility, platform behaviour), not conventions: new code meets
them even where existing code does not.

## Spacing and layout

| key | default | notes |
|---|---|---|
| `space.scale` | 4dp grid: 4, 8, 12, 16, 24, 32, 48 | a value off the grid needs a reason; `scripts/scan-drift.sh` defines exactly what it allows (its header) |
| `space.screen-edge` | 16dp horizontal | 24dp on a wide window (`WindowSizeClass` medium and up) |
| `space.stack` | 8dp between related items, 16dp between groups, 24dp between sections | `Arrangement.spacedBy`, not padding on each child |
| `space.inline-min` | 8dp between a field and its button, an icon and its label | every `Row`/`Column` with 2+ children sets its arrangement explicitly |
| `list.item-min-height` | 56dp one line, 72dp two lines, 88dp three | `heightIn(min = ...)`, never `height(...)` |
| `card.padding` | 16dp | 12dp in dense lists |

## Touch and controls

| key | default | notes |
|---|---|---|
| `touch.min` | 48dp x 48dp **[fixed]** | `minimumInteractiveComponentSize()` on custom clickables; Material components already comply |
| `icon.size` | 24dp; 20dp inside a dense chip | the icon may be smaller than its 48dp target |
| `button.height` | M3 default (40dp visual, 48dp target) | do not override per screen |
| `disabled.alpha` | M3 values (content 0.38) | from the component, not hand-set |
| `pressed` | the component's ripple or the project's indication | a state changes color or elevation, never size |

## Type

Use `MaterialTheme.typography` roles, never `fontSize =`:

| role | for |
|---|---|
| `headlineSmall` / `titleLarge` | screen title when there is no top app bar title |
| `titleMedium` | card and section titles |
| `bodyLarge` / `bodyMedium` | primary and secondary body text |
| `labelLarge` | buttons and tabs (Material components set it) |
| `labelSmall` / `bodySmall` | captions, metadata |

Text scales with the user's font size **[fixed]**: never `TextUnit` in dp, never a fixed height around
text. Check 200% font scale.

## Timing and feedback

| key | default |
|---|---|
| `timing.snackbar` | `SnackbarDuration.Short` (about 4s) for confirmations; `Long` or `Indefinite` with an action (Undo, Retry) |
| `timing.progress-delay` | show a spinner only if loading passes about 300ms; keep it at least about 500ms once shown, so it does not flash |
| `timing.motion` | M3 motion tokens: 100 to 200ms for small changes, 250 to 400ms for screen-level ones |
| `timing.debounce` | 300ms for search-as-you-type |

## Dialogs, sheets, feedback

- Dialog buttons: dismiss then confirm, confirm at the end (M3 `AlertDialog` `dismissButton` /
  `confirmButton`). A destructive confirm names the action ("Delete"), never "OK".
- Prefer a snackbar for a reversible result, a dialog only when the user must decide before continuing.
- Bottom sheets for contextual choices; full screens for flows with their own back stack.
- Errors: inline next to the field (`supportingText` + `isError`) for input, a retry state for a failed
  load, a snackbar for a failed background action.

## Platform floors

- **Edge to edge** **[fixed]**: content handles system bar insets; `Scaffold` padding applied once;
  lists use `contentPadding` so the last item clears the navigation bar.
- **Keyboard** **[fixed]**: a focused input is never covered by the IME; `KeyboardOptions` sets the right
  `keyboardType` and `imeAction`, and the action does something (`onDone`, `onNext`, `onSearch`).
- **Contrast** **[fixed]**: 4.5:1 for body text, 3:1 for large text and icons that carry meaning, in light
  and dark. Measure, never estimate.
- **Dark mode** **[fixed]**: every color from the scheme; no `Color.White` text that disappears on a light
  surface.
- **RTL**: `start`/`end`, never `left`/`right`; directional icons auto-mirror.
- **Haptics**: `HapticFeedbackType` for long press and confirmations only, if the project uses them.

## Before calling it done

Always:
1. Rendered and looked at (the skill's render ladder), light and dark.
2. 200% font scale: nothing clipped, nothing overlapping.
3. Every touch target at least 48dp.
4. Spacing values repeat from one small scale.
5. Insets: nothing under the status bar or navigation bar, nothing hidden by the keyboard.
6. Empty list, very long text, and an error state all handled.
7. Every informative icon has a description; decorative ones have `null`.

Where it applies:
8. A list keeps scroll position and item state across rotation (`key` on items, `rememberSaveable`).
9. A double tap on submit sends once (disable while in flight).
10. Images reserve their size before loading, so the layout does not jump.
11. Pull to refresh and the loading state do not both spin.
12. Strings exist in every locale the project ships.
