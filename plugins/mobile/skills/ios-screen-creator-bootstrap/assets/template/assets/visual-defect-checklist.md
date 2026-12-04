# Visual defect checklist (SwiftUI): legal code that renders broken

Every defect here compiles, passes `swift-format`, passes the tests and builds. Only a render catches it,
which is why it ships. Read this while building (Gate 3) and again with the render open (Gate 4).

## How to run the check

1. **Scan first**: `bash .claude/skills/ios-screen-creator/scripts/scan-drift.sh <changed files>` finds
   the mechanical half (rules in brackets below), plus the greps at the bottom of this file.
2. **Then look**, at more than one render. Most of these hide on the happy path:
   - light **and** dark (`xcrun simctl ui <udid> appearance dark`, or `.environment(\.colorScheme, .dark)`
     in a render test);
   - the largest accessibility text size (`xcrun simctl ui <udid> content_size accessibility-extra-extra-extra-large`;
     a render test on the Mac host ignores Dynamic Type, so this one needs the simulator), every title
     whole, the empty state's included (B6);
   - long and empty content: a 40-character title, an 8-digit number, an empty list;
   - the keyboard up, on any screen with a text field;
   - a press and a disabled state on one control of each kind.

| # | symptom | cause | fix |
|---|---|---|---|
| **A** | **Safe area and keyboard** | | |
| A1 | content under the notch, home indicator or a bar | `.ignoresSafeArea()` on content, not only its background | ignore safe area on the background layer only |
| A2 | the keyboard covers the focused field | fields in a plain `VStack` | `Form` or `ScrollView`; `@FocusState`; `.scrollDismissesKeyboard` |
| A3 | a bottom button hidden behind the keyboard or home indicator | `.position`/`.offset` or a fixed bottom padding | `.safeAreaInset(edge: .bottom)` |
| **B** | **Text and Dynamic Type** | | |
| B1 | text clipped or overlapping at accessibility sizes | fixed `frame(height:)` around text | `frame(minHeight:)` or no frame |
| B2 | important text truncated to "..." | `lineLimit(1)` on a title or value | allow wrapping; truncate only secondary text |
| B3 | a row squeezes text into one letter per line | `HStack` that never stacks | `ViewThatFits`, or stack when `dynamicTypeSize.isAccessibilitySize` |
| B4 | text that never grows [font-size] | `.font(.system(size:))` | a text style, or `Font.custom(_:size:relativeTo:)` |
| B5 | an icon stays tiny beside large text | fixed icon frame | `@ScaledMetric` size, or let the symbol follow the font |
| B6 | an empty state's title cut to "..." at accessibility sizes | `ContentUnavailableView` sizing its own title (seen on iOS 26.5: "No orders yet" cut, a longer title wrapped) | pass the title as a `Label` whose `Text` has `.fixedSize(horizontal: false, vertical: true)`, or a custom empty state |
| **C** | **Scroll and lists** | | |
| C1 | a list renders with zero height | `List` inside a `ScrollView` | one scroll container: the `List`, or `LazyVStack` in the `ScrollView` |
| C2 | scrolling fights itself | nested `ScrollView`s on the same axis | one per axis |
| C3 | a tap anywhere in a row fires its button | `Button` in a `List` row with the default style | `.buttonStyle(.borderless)` on the row's buttons |
| C4 | long list stutters or loads everything | `VStack` + `ForEach` over a large collection | `List` or `LazyVStack` |
| C5 | pull to refresh dead on the empty or failed state | the state view replaces the `List` that carries `.refreshable` | the state view as the `List`'s only row, or inside the `ScrollView` (C6) |
| C6 | empty or failed state clipped at accessibility sizes, its button pushed off screen, or on a different background than the loaded list | the state view in an `.overlay` on the `List` (an overlay does not scroll) | the `List`'s only row with `.listRowBackground(Color.clear)` and `.listRowSeparator(.hidden)`, its retry button `.buttonStyle(.bordered)` tinted with the DesignSystem accent token, or `.tint(.primary)` when none (a borderless tint label fails AA, ui-defaults Color); or the content of a `ScrollView` |
| **D** | **Identity and state** | | |
| D1 | rows animate wrongly, state jumps to another row | `ForEach(items, id: \.self)` on non-unique values, or index ids | `Identifiable` with a stable id |
| D2 | view keeps old state after its input changes | `@State` initialised from a parameter | pass the value as `let`, or `.id(input)` to reset deliberately |
| D3 | a whole screen re-renders on any change [legacy-observable] | `ObservableObject` with `@Published` | `@Observable` model |
| **E** | **Color and theme** | | |
| E1 | white card on white, or invisible text, in dark mode [raw-color] | hardcoded light color (`Color(red:)`, `.white` background) | asset catalog color with a dark appearance, or a semantic color |
| E2 | low contrast secondary or error text [secondary-text] | a gray picked by eye, `.secondary` / `.red` on body text (3.44:1 and 3.55:1 on white), or a system component's body-size text left in its default gray (`ContentUnavailableView` description, `ProgressView("label")`, a `LabeledContent` value) | the DesignSystem color for the role, measured, or `.primary` with none, on the `Text` you pass it; a second `Text` in a `LabeledContent` label stays gray whatever its style, so one `VStack` holds both |
| E3 | tint ignored on a control [foreground-color] | `.foregroundColor(...)` overriding the style | `.foregroundStyle` / `.tint` |
| **F** | **Lifecycle** | | |
| F1 | loads twice, or an error banner after leaving the screen [onappear-task] | `.onAppear { Task { } }` (never cancelled) | `.task { }`; ignore `CancellationError` |
| F2 | data stale after returning to a tab | load in `init` | `.task` (or `.task(id:)` keyed on the input) |
| **G** | **Bars and Liquid Glass** | | |
| G1 | navigation or tab bar looks opaque, flat or doubled [bar-background] | custom `.background`, `.toolbarBackground`, appearance proxies | remove them; the system draws the material |
| G2 | a floating button looks pasted on | custom background and shadow | the DesignSystem glass style (`.glass` inside `if #available(iOS 26, *)`, plain fallback) |
| G3 | glass on glass, smeared | several `glassEffect`s with no container | one `GlassEffectContainer` |
| **H** | **Layout direction** | | |
| H1 | wrong side in right-to-left languages | `.left`/`.right`, `x:` offsets | `.leading`/`.trailing`; mirror directional symbols |
| **I** | **Touch** | | |
| I1 | a small control is hard to hit | target under 44pt | `.frame(minWidth: 44, minHeight: 44).contentShape(.rect)` |
| I2 | tap ignored on empty space [tap-gesture] | `.onTapGesture` with no content shape, or instead of `Button` | a `Button` |
| I3 | VoiceOver reads "button" with no name [icon-button-unlabeled] | icon-only button with no label | `Label(...).labelStyle(.iconOnly)` or `.accessibilityLabel` |
| **J** | **Edges and states** | | |
| J1 | nothing happens visually on press | a `ButtonStyle` ignoring `configuration.isPressed` [button-wrapper: a wrapper has no pressed state at all] | read `isPressed`; dim or scale-free highlight |
| J2 | a disabled control looks enabled | style ignores `@Environment(\.isEnabled)` | read it and dim |
| J3 | the pressed highlight pokes past rounded corners | background on one view, `clipShape` on another | background, border and clip on the same view |
| J4 | one card lacks the border its siblings draw | a forgotten modifier | the shared style or component, not hand-written chains |

## Greps for what the scan does not cover

```bash
F="<changed .swift files>"
grep -nE 'frame\((height|maxHeight):[[:space:]]*[0-9]' $F          # B1: fixed heights, check if text is inside
grep -nE 'lineLimit\(1\)' $F                                        # B2
grep -nE 'ForEach\([^)]*id:[[:space:]]*\\\.self' $F                 # D1
grep -nE 'ignoresSafeArea|edgesIgnoringSafeArea' $F                 # A1, and the deprecated spelling
grep -nE '\.(offset|position)\(' $F                                 # A3, H1
grep -nE 'ScrollView' $F | head; grep -nE '(^|[^A-Za-z])List[[:space:]]*[({]' $F   # C1, read both together
grep -nE '\.overlay[[:space:]]*[({]' $F                             # C6: a state view over a List
```

<!-- Project-specific additions: append house defects below, keeping the symptom, cause, fix shape. -->
