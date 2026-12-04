# Visual defect checklist (Compose): code that compiles clean and renders broken

Every item here passes the build, unit tests, lint and formatting. They show only on screen, usually off
the happy path: dark mode, 200% font, an empty list, the keyboard open, a long name. Read this while
building, and walk it at Gate 4 against what the screen contains.

## How to run the check

1. **Mechanical half first:** `bash .claude/skills/android-screen-creator/scripts/scan-drift.sh <files>`
   over the Kotlin files of the Gate 2 list, plus these two greps the scan does not cover:
   ```bash
   # a fixed height around text (clips at 200% font); heightIn(min = ...) is the fix
   grep -nE '\.height\([0-9]+\.dp\)' <files>
   # list items with no stable key (state jumps between rows on insert or delete)
   grep -nE '\bitems\([^)]*\)[[:space:]]*\{' <files> | grep -v 'key ='
   ```
2. **Render:** at the highest rung reached, look at light, dark, and font scale 2.0, then one awkward
   state (empty list, 40-character name, error), then the keyboard open on any input screen.
3. **Interaction states:** press and hold one control of each kind, and find a disabled one.

## A. Insets and keyboard

| symptom | cause | fix |
|---|---|---|
| title under the status bar, last item under the navigation bar | `Scaffold`'s `innerPadding` ignored | apply it once on the body's root, or as a list's `contentPadding` |
| a double gap above the content | insets applied twice (Scaffold padding plus `statusBarsPadding()`) | consume once (`consumeWindowInsets`) |
| the focused field hidden by the keyboard | no IME handling on the scrolling container | `imePadding()` on it, or the project's convention |
| list content does not scroll under the bars | `padding(innerPadding)` on the `LazyColumn` instead of `contentPadding` | `contentPadding = innerPadding` |

## B. Text and font scale

| symptom | cause | fix |
|---|---|---|
| text cut in half at 200% font | fixed `height` around text | `heightIn(min = ...)` |
| a long name pushes the trailing icon off screen | text in a `Row` without `weight(1f)` | `Modifier.weight(1f)` on the text, `maxLines` + `overflow = TextOverflow.Ellipsis` |
| a label wraps to one letter per line | sibling took `fillMaxWidth()` inside a `Row` | `weight` instead of `fillMaxWidth` inside rows |
| numbers jump width while updating | proportional digits | `fontFeatureSettings = "tnum"` where values update in place |

## C. Size, fill and scroll

| symptom | cause | fix |
|---|---|---|
| crash or blank: "infinity maximum height constraints" | `fillMaxSize`/`LazyColumn` inside `verticalScroll` | one scroll container; put the rest in `item {}` |
| content stretched or squashed | `weight` on a child of a non-Row/Column scope, or `fillMaxWidth` plus fixed width | one sizing rule per element |
| ripple square on a rounded card | `clickable` applied before `clip` | `clip(shape)` first, then `clickable` |
| a smaller-than-expected touch area | `padding` before `clickable` | `clickable` first, then inner padding |

## D. Lists

| symptom | cause | fix |
|---|---|---|
| a checked row's state moves to the next row after delete | `items` without `key` | `key = { it.id }` |
| the empty list shows a blank screen | `when` has no empty branch | an explicit empty state with a message and, if useful, an action |
| "0 items" header over an empty state | count rendered unconditionally | render the count only with data, or not at all in the empty state |

## E. Theme and color

| symptom | cause | fix |
|---|---|---|
| invisible text in dark mode | hardcoded `Color.Black`/`Color(0x..)` text | `MaterialTheme.colorScheme.onSurface` and friends |
| icons the wrong tint on a colored surface | content placed outside a `Surface`, so `LocalContentColor` is wrong | wrap in `Surface(color = ...)` or pass `contentColor` |
| a gray caption fails contrast | an observed gray never measured | measure with `contrast.js`, pick a passing role |
| buttons are full pills although the theme sets a smaller radius | raw material3 `Button`: its default shape ignores `MaterialTheme.shapes` | the shared button wrapper, which passes `shape =` |
| a white frame flashes on launch in dark mode | the manifest window theme is a light platform theme | a theme and manifest change (DayNight window theme), not a screen fix; name it, do not patch it per screen |
| status bar icons vanish in night mode | `enableEdgeToEdge()` follows the system's dark mode while the app draws only a light scheme | a theme-level fix (a dark scheme, or a light `SystemBarStyle` passed to `enableEdgeToEdge`), not a screen fix; name it |

## F. Interaction states and edges

| symptom | cause | fix |
|---|---|---|
| no feedback on press | custom `clickable(indication = null)` or a `pointerInput` tap | keep the indication; use `clickable`/`combinedClickable` with a `role` |
| the control jumps when pressed | a state changes size, padding or border width | change color or elevation only |
| one card has an edge, its neighbor does not | border or elevation set per call site | put it in the shared card, or record the variant |
| a disabled button looks enabled | custom colors with no disabled variant | `ButtonDefaults.buttonColors(...)` with disabled colors, or the shared wrapper |

## G. Accessibility

| symptom | cause | fix |
|---|---|---|
| TalkBack reads "unlabelled" or nothing | `contentDescription = ""` or a missing label | a real description, or `null` when decorative |
| TalkBack reads a row as five separate items | children not merged | `semantics(mergeDescendants = true)` or `clickable` on the row |
| no way to jump between sections | titles not marked | `semantics { heading() }` |
| small icon buttons hard to hit | custom clickable under 48dp | `minimumInteractiveComponentSize()` |

## H. Right to left

| symptom | cause | fix |
|---|---|---|
| back arrow points the wrong way in Arabic or Hebrew | non-mirrored directional icon | an auto-mirrored icon |
| padding on the wrong side | `absolutePadding(left = ...)` | `padding(start = ...)` |

## I. Partial registration: the convention lives in N places and you filled one

| symptom | cause | fix |
|---|---|---|
| the screen exists but nothing opens it | key declared, no entry registered (snapshot §3 lists these) | register it where Appendix A says |
| English text in a Korean build | string added to `values/` only (snapshot §9 lists these) | add it to every locale folder |
| crash on first open: missing binding | repository interface with no `@Provides`/`@Binds` | add it to the feature's DI module |
| a shared composable nobody can see in the IDE | no preview | `@PreviewLightDark` + `@PreviewFontScale` |

<!-- Project-specific additions (symptom, cause, fix) go below this line. -->
