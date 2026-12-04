# Visual defect checklist (SwiftUI on macOS): legal code that renders broken

Every defect here compiles, passes `swift-format`, passes the tests and builds. Only a render (or a hand
on the keyboard) catches it, which is why it ships. Read this while building (Gate 3) and again with the
render open (Gate 4).

## How to run the check

1. **Scan first**: `bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh <changed files>` finds
   the mechanical half (rules in brackets below), plus the greps at the bottom of this file.
2. **Then look**, at more than one render. Most of these hide on the happy path:
   - light **and** dark (`-AppleInterfaceStyle Dark` at launch, or `.environment(\.colorScheme, .dark)` in
     a render test);
   - the window at its minimum size and at a wide one;
   - long and empty content: a 40-character title, an 8-digit number, an empty list;
   - the keyboard alone: Tab through the pane, the screen's shortcuts, Return and Escape in a sheet;
   - a hover, a press and a disabled state on one control of each kind.

| # | symptom | cause | fix |
|---|---|---|---|
| **A** | **Windows and columns** | | |
| A1 | content clipped or overlapping when the window narrows | no minimum size, or a fixed `frame(width:)` in the detail | `.frame(minWidth:minHeight:)` on the root content, flexible frames inside |
| A2 | most of the window empty, one narrow column pushed in from the side | a `NavigationStack` as the window's root [stack-window-root] | a `NavigationSplitView` with a sidebar; a stack only for drill-down inside a detail |
| A3 | the sidebar collapses to nothing or eats the window | no column width | `.navigationSplitViewColumnWidth(min:ideal:max:)` |
| A4 | a sheet opens tiny, or larger than the window | a sheet sizes to its content on a Mac | `.frame(minWidth:minHeight:)` on the sheet content |
| **B** | **Text** | | |
| B1 | text clipped at the window's minimum width | fixed `frame(height:)` or `frame(width:)` around text | `frame(minHeight:)` or no frame; let it wrap |
| B2 | important text truncated to "..." | `lineLimit(1)` on a title or value | allow wrapping; truncate only secondary text, with `.help` showing the whole value |
| B3 | text that ignores the window's text style [font-size] | `.font(.system(size:))` | a text style, or `Font.custom(_:size:relativeTo:)` |
| B4 | an id or error the user cannot copy | plain `Text` | `.textSelection(.enabled)` |
| **C** | **Lists and tables** | | |
| C1 | a list renders with zero height | `List` inside a `ScrollView` | one scroll container |
| C2 | scrolling fights itself | nested `ScrollView`s on the same axis | one per axis |
| C3 | a row of several attributes reads as a wall of cards | `List` of cards for tabular data | `Table` with columns |
| C4 | long list stutters or loads everything | `VStack` + `ForEach` over a large collection | `List`, `Table` or `LazyVStack` |
| C5 | the toolbar refresh disappears on the empty or failed state | the `.toolbar` attached inside one branch of the state `switch` | attach `.toolbar` (and its Command-R) outside the switch |
| C6 | empty or failed state on a different background than the loaded list, or its button off screen | the state view in an `.overlay` on the `List` (an overlay does not scroll) | the state view as the switch's branch, filling the detail |
| **D** | **Identity and state** | | |
| D1 | rows animate wrongly, selection jumps to another row | `ForEach(items, id: \.self)` on non-unique values, or index ids | `Identifiable` with a stable id |
| D2 | view keeps old state after its input changes | `@State` initialised from a parameter | pass the value as `let`, or `.id(input)` to reset deliberately |
| D3 | a whole window re-renders on any change [legacy-observable] | `ObservableObject` with `@Published` | `@Observable` model |
| D4 | a screen reloads every time the sidebar selection changes back | the model built inline in the detail branch | the destination view owns its model in `@State` |
| **E** | **Color and theme** | | |
| E1 | white card on white, or invisible text, in dark mode [raw-color] | hardcoded light color (`Color(red:)`, `.white` background) | asset catalog color with a dark appearance, or a semantic color |
| E2 | low contrast secondary, status or error text [secondary-text] | `.secondary` (3.95:1 on white), system red or green as body text, or a system component's body-size text left in its default gray (`ContentUnavailableView` description, `ProgressView("label")`) | the DesignSystem color for the role, measured, or `.primary` with none, on the `Text` you pass it |
| E3 | tint ignored on a control [foreground-color] | `.foregroundColor(...)` overriding the style | `.foregroundStyle` / `.tint` |
| E4 | the sidebar looks flat or opaque [bar-background] | a custom `.background` on the sidebar `List`, `.toolbarBackground`, `NSWindow` appearance changes | remove them; the system draws the material |
| **F** | **Lifecycle** | | |
| F1 | loads twice, or an error after leaving the screen [onappear-task] | `.onAppear { Task { } }` (never cancelled) | `.task { }`; ignore `CancellationError` |
| F2 | data stale after switching back in the sidebar | load in `init` | `.task` (or `.task(id:)` keyed on the input) |
| **G** | **Keyboard, pointer, focus** | | |
| G1 | no way to retry on a Mac [refreshable-only] | `.refreshable` alone (there is no pull to refresh) | a toolbar button with `.keyboardShortcut("r")` calling the same method |
| G2 | a primary action only the mouse reaches | no shortcut, no menu command | `.keyboardShortcut` or a `.commands` entry |
| G3 | an icon nobody can name [icon-button-unlabeled, icon-button-no-help] | icon-only button with no label, no tooltip | `Label(...).labelStyle(.iconOnly)` plus `.help("...")` |
| G4 | a click target the keyboard cannot reach [tap-gesture] | `.onTapGesture` instead of `Button` | a `Button` |
| G5 | a sheet that Return or Escape does nothing in | no default or cancel action | `.keyboardShortcut(.defaultAction)` and `.cancelAction` |
| G6 | a custom clickable element with no hover feedback | no hover state | `.onHover` highlight, the right pointer style |
| **H** | **Layout direction** | | |
| H1 | wrong side in right-to-left languages | `.left`/`.right`, `x:` offsets | `.leading`/`.trailing`; mirror directional symbols |
| **J** | **Edges and states** | | |
| J1 | nothing happens visually on press | a `ButtonStyle` ignoring `configuration.isPressed` [button-wrapper: a wrapper has no pressed state at all] | read `isPressed` |
| J2 | a disabled control looks enabled | style ignores `@Environment(\.isEnabled)` | read it and dim |
| J3 | the pressed highlight pokes past rounded corners | background on one view, `clipShape` on another | background, border and clip on the same view |
| J4 | one card lacks the border its siblings draw | a forgotten modifier | the shared style or component, not hand-written chains |
| **K** | **Sandbox** | | |
| K1 | a save or open panel, the camera or a contact lookup silently fails in the built app, works in `swift test` | the entitlement it needs is not granted (`swift test` runs unsandboxed) | the entitlement in `Config/<App>.entitlements`, checked in the signature at Gate 4 |

## Greps for what the scan does not cover

```bash
F="<changed .swift files>"
grep -nE 'frame\((width|height|maxHeight):[[:space:]]*[0-9]' $F     # A1, B1: fixed sizes, check if text is inside
grep -nE 'lineLimit\(1\)' $F                                        # B2
grep -nE 'ForEach\([^)]*id:[[:space:]]*\\\.self' $F                 # D1
grep -nE '\.(offset|position)\(' $F                                 # H1
grep -nE 'ScrollView' $F | head; grep -nE '(^|[^A-Za-z])List[[:space:]]*[({]' $F   # C1, read both together
grep -nE '\.overlay[[:space:]]*[({]' $F                             # C6: a state view over a List
grep -nE '\.sheet\(' $F; grep -nE 'defaultAction|cancelAction' $F   # A4, G5: read both together
grep -nE 'NSOpenPanel|NSSavePanel|fileImporter|fileExporter|AVCapture|CLLocationManager|CNContactStore' $F   # K1
```

<!-- Project-specific additions: append house defects below, keeping the symptom, cause, fix shape. -->
