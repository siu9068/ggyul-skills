# Compose craft rules

Part of the creator's Quality rules (SKILL.md §5.4), kept here because they are read while writing
composables, not while deciding. android-screen-creator reads this before the first composable of Gate 3;
android-component-checker audits against it. Appendix A of the creator wins where this project differs.

## Composable API (androidx Compose API guidelines)

- One problem per composable.
- Parameter order: required values, `modifier: Modifier = Modifier`, optional values, trailing `content`
  slot. The modifier is applied once, at the root.
- Stateless (value plus `onValueChange`); a hoisted `XxxState` class only when state is unavoidable.
- Variants as separate functions (`AppPrimaryButton`, `AppSecondaryButton`) sharing an `XxxDefaults`
  object, not a `variant: String`.
- Unit composables are PascalCase nouns.
- Visibility: a leaf another feature could reuse is `internal` or public, never `private`. The snapshot's
  §5 lists only non-private composables, so a private leaf is invisible to the next reuse scan and gets
  rebuilt. Previews are the opposite: always `private`.
- Previews: `@PreviewLightDark` and `@PreviewFontScale` (or the project's own multipreview annotation), with
  a `PreviewParameterProvider` over the UiState variants when states differ.

## Insets and keyboard

The app draws edge to edge. Each screen consumes insets once: `Scaffold` hands `innerPadding` to the body,
and a list takes it as `contentPadding` so content scrolls under the bars. Inputs keep the focused field
visible above the keyboard (`imePadding()` on the scrolling container, or the project's convention). Never
hardcode a status or navigation bar height.

## Accessibility

- 48dp touch targets: `minimumInteractiveComponentSize()` on custom clickables.
- `contentDescription` on informative icons, `null` on decorative ones, never `""`.
- Rows that read as one item merge: `Modifier.semantics(mergeDescendants = true) {}`, or `clickable` on the
  row.
- Section titles get `semantics { heading() }`.
- Text containers use `heightIn(min = ...)`, never a fixed height, so 200% font scale does not clip.
- Text comes from `stringResource`, never a literal.
- Custom clickables declare a `role` and an `onClickLabel` where the action is not obvious.

How to check these at Gate 4: `gate4-checks.md`, "Accessibility check".

## Interaction states

Every interactive element has resting, pressed (ripple or the project's indication), focused and disabled
states from the same source as its siblings. Material components provide them; a custom `clickable` must
not lose them. Clip before `clickable` so the ripple follows the shape. A state changes color or
elevation, never size or position.

## Effects and coroutines

`LaunchedEffect` is keyed on what should restart it. No effect that watches one state to set another:
derive it, or handle it in the event. Network and disk work run in the ViewModel's scope, never in a
composable.

## File size

Split by responsibility before a file passes about 500 lines: entry and body, a list item, a dialog.
Never "part 1 / part 2".
