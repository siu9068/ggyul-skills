# UI defaults — the values you pick while building, and where they come from

Use **while building (Gate 3)**, beside SKILL.md §5.4. `visual-defect-checklist.md` is the list of what
looks broken *after* a render; this file is what to reach for *before* one, so the render has less to
fail on. It is not a ban list: every item is a default plus the cases where leaving it is right. The only
thing it forbids is picking a value with no reason — a `gap` that happens to be 0, a `padding` that
happens to be 14px, a toast that stays 2 seconds because 2 was the first number typed.

> The case that produced it: an input and its submit button rendered touching, as one merged control.
> Nothing was wrong in the diff — `gap` was simply never set, so it was 0. A value nobody chose is still a
> value, and the eye reads it as a decision.

## Where a value comes from — in this order

1. **This project's code.** A token in the design-system docs, a class the kit's `Button`/`Input`
   already emits, a spacing step the sibling screens use, Appendix A's recipe strings. If it exists, it
   wins, and copying it is the whole job.
2. **The defaults below.** Only where the project has nothing — a greenfield repo, a value family the
   token source does not cover, an element class no sibling screen has yet.
3. **Deviate with a reason.** Either source can be left when the screen needs it, and the reason goes in
   one line in the Gate 2 plan or the Gate 4 Brief ("search bar: input and button share a border on
   purpose, one corner radius on the outer edge"). A deviation with no line is indistinguishable from an
   accident, and the next reader will fix it back.

Items marked **[fixed]** are accessibility floors or browser behaviour, not conventions: they hold even
when the project's own code breaks them. New code meets them; existing code that does not is a Finding
for `component-checker`, not something to match. Nothing else in this file is a floor — `touch.min`
44px included: a kit control that measures 40px is the project value, and the deviation line records
it.

Two edge cases of the priority rule, because both came up:
- **An Appendix A value tagged `assumed` is still the project value.** It was chosen for this project,
  even if by default; this file's default does not outrank it. If it looks wrong, that is a Finding for
  the appendix, not a reason to pick another number here.
- **A family the project does not tokenize has no drift.** SKILL.md §5.4's token rule covers the value
  families Appendix A names; for a family with no token (this project has no spacing tokens, say), the
  framework's scale *is* the default here, and using it is not drift. Declare it in the value-source
  line and move on.

## Reading map

You do not read all of this for every screen. "Priority", §0, §1, §17 and §18 apply to everything; the
rest by what the screen contains.

| building | read |
|---|---|
| anything | priority above, 0, 1, 17, 18 |
| buttons, actions | 2, 11, 12 |
| forms, inputs | 3, 12, 16 |
| page layout | 4, 5, 6, 10 |
| lists, tables, dashboards | 7, 13, 14 |
| modal, dropdown, toast | 9, 11 |
| theme support | 15 |
| more than one locale | 16 |

## Default values

The numbers the sections below refer to. A project value replaces the default column wherever the
project has one — the Spacing / Typography / Breakpoints tables in the design-system docs, and the kit's
own component sizes, are where to look first.

| key | used for | default | kind |
|---|---|---|---|
| `space.scale` | every gap, padding, margin | 4, 8, 12, 16, 24, 32, 48, 64px | convention |
| `space.max-distinct` | distinct spacing values on one screen | 5–6 | rule of thumb |
| `space.tight` | label→input, input→help text, icon→text, checkbox→label, trigger→dropdown | 4–8px | rule of thumb |
| `space.inline-min` | adjacent clickable elements, input beside button, stacked toasts | 8px | convention |
| `space.field` | between form fields | 16–24px | rule of thumb |
| `space.section` | between sections | ≥ 32px | rule of thumb |
| `space.card-padding` | inside a card | 16–24px | convention |
| `space.page-x-mobile` | page side gutter and modal inset on a phone | 16px | convention |
| `space.button-group` | between buttons / above a button group | 8–12px / ≥ 24px | rule of thumb |
| `text.lh-body` | body line-height | 1.5–1.7 (Korean toward the top) | convention |
| `text.lh-heading` | heading line-height | 1.2–1.35 | convention |
| `text.lh-ui` | button, badge, one-line UI text | 1–1.2, height from padding | convention |
| `text.lh-dense` | tables, code, dense data | 1.3–1.4 | rule of thumb |
| `text.para-gap` | between paragraphs | 0.75–1× the line box | rule of thumb |
| `text.measure` | body line length | Korean 40–45 chars, Latin 60–75 | rule of thumb |
| `text.body-min-mobile` | body text on a phone | 16px | convention |
| `touch.min` | touch target | 44×44px (Apple 44pt, Material 48dp) | convention |
| `touch.min-dense` | desktop-only dense UI (table inline actions) | 32px, never lower | rule of thumb |
| `button.padding` | button inset | vertical : horizontal ≈ 1 : 2, e.g. 12px 24px | rule of thumb |
| `icon.sizes` | icon steps | 16, 20, 24px | convention |
| `table.cell-padding` | table cell inset | 8–12px vertical, 12–16px horizontal | rule of thumb |
| `timing.response` | feedback / progress / ETA thresholds | 100ms / 1s / 10s (Nielsen) | convention |
| `timing.spinner-delay` | delay before a spinner shows | 300ms | rule of thumb |
| `timing.toast` | toast auto-dismiss | 4–8s by text length; errors never auto-dismiss | rule of thumb |
| `i18n.expansion` | room for translated strings | +30% | rule of thumb |
| `layout.breakpoints` | where layout changes | the project's; else 640, 768, 1024, 1280px | convention |
| `platform.button-order` | dialog buttons | primary rightmost (Windows convention is the reverse) | convention |
| `layer.order` | z-index scale | content, sticky, dropdown, modal backdrop, modal, toast | convention |

A **convention** is a widely used industry value; a **rule of thumb** is common but has no standard
behind it. Neither outranks a project value. `[fixed]` items are not in this table because they are not
adjustable.

---

## 0. First

Render what you built and look at it (§6.0). Most awkward layouts come from not looking, not from not
knowing. Where no render is reachable (R4), walk the **(common)** items below in the code instead.

## 1. Spacing

**Nothing touches by accident (common).**
- Every flex/grid container gets an explicit `gap`. If the answer really is none, write the zero on
  purpose — `gap-0` is a decision, a missing `gap` is an accident that renders identically.
- An input beside a button, and any two clickable elements, sit ≥ `space.inline-min` apart — the
  minimum that stops a mis-tap.
- A container with children at its edge has padding on the container, not margins on the children.
- *Leave it when:* the pair is one deliberate control — a search field with its button, a stepper, a
  segmented control. Then it is not "no gap": the two share a border, only the outer corners take the
  radius, and the seam is one 1px border. Table cells and list rows whose divider does the spacing work.

**Proximity carries structure.** People read what is close as one thing.
- Label→its input, input→its help or error text: `space.tight`.
- Field→next field: `space.field`. Section→section: `space.section`.
- The gap between an element and *its* label is always smaller than the gap to the *next* element. When
  that flips, the label reads as belonging to the neighbour.
- *Self-test:* covering the text, can you tell which label belongs to which input from spacing alone?

**Values come from one scale.**
- Pick from `space.scale`; keep to `space.max-distinct` distinct values on a screen. 14 / 18 / 22px off
  the scale read as wrong before anyone can say why.
- *Leave it when:* optical correction — an icon's built-in whitespace makes 15px look like 8; follow what
  is seen. Or the project already uses another scale — the project's scale always wins.

**Outside ≥ inside.** A container's padding is at least the gap between its children; a card whose
inner gaps exceed its edge padding reads cramped. Card inset `space.card-padding`; page gutter on a phone
`space.page-x-mobile`.

**Text spacing is spacing too.**
- Body `text.lh-body`; headings `text.lh-heading` (a two-line heading at body line-height falls apart);
  one-line UI text (button, badge) `text.lh-ui` with the height made by padding — making it with
  line-height mis-centres the glyphs.
- Heading→its body is tighter than body→next heading. A heading belongs to what follows it.
- Paragraphs `text.para-gap` apart; body measure capped with `max-width` (`text.measure`) even on a wide
  screen.
- Body text never below `text.body-min-mobile` on a phone.
- **[fixed]** Input text ≥ 16px: iOS zooms the page when a smaller input takes focus. Browser behaviour,
  not a preference.
- *Leave it when:* tables, code, dense data — `text.lh-dense`.

## 2. Buttons and click targets

**Size.**
- Touch target ≥ `touch.min`. A visually smaller button gets its hit area from padding or a pseudo-element.
- Padding vertical : horizontal ≈ `button.padding`; taller than wide looks wrong.
- Icon-only buttons are square with equal inset all round.
- *Leave it when:* desktop-only dense UI — down to `touch.min-dense`, never below.

**Placement and order.**
- One primary button per region. Two means the user has to decide which one is meant.
- Dialog buttons right-aligned, primary rightmost, cancel to its left (`platform.button-order`).
- In a full-width form, the submit matches the form's width or its left edge. A left-aligned form with a
  centred button floats.
- `space.button-group` between buttons, and above the group.
- A destructive action never sits in the primary slot.
- *Leave it when:* a phone's bottom action bar is full-width by default; a native platform convention
  beats the web one on that platform.

**Label.** The verb that will happen — "Save", "Publish" — not "OK", "Submit". The same word all the way
through the flow: a "Publish" button ends in a "Published" toast. Width follows the label; siblings in a
row share a `min-width` so they do not stagger. A minimum is not a fixed width — the label can still
grow past it, which is what §16 and the checklist's "fixed pixel width" row forbid.

## 3. Forms

- A placeholder is not a label. Text that disappears on the first keystroke is gone when it is needed.
- `label` ↔ `input` by `for`/`id` **[fixed]**.
- An input shows its edge at rest — the project's border token, or a tint where Appendix A's edge
  convention says so. Focus *adds* a ring to that edge; a field that is invisible until clicked is the
  family J defect, not a style.
- Field width reflects the expected input: a postcode field as wide as a name field is wrong.
- The error sits under its field, not in a pile at the top. Either reserve its slot so nothing moves when
  it appears, or accept the shift deliberately — the same choice as §7 and the checklist's family F.
  Pick "accept" when a permanent slot would push the field gap off `space.field` (a reserved line under
  every field turned 24px into 52px on one screen); pick "reserve" where the shift would move a control
  the user is about to press.
- Required marking is consistent; when most fields are required, mark the optional ones instead.
- Multi-line → `textarea`; single-line → `input`. Do not stretch an input to fake a textarea.
- **(common)** Label, input and error at equal spacing, so the three float apart; a checkbox and its
  label more than `space.tight` apart, so it is unclear what is being ticked.

## 4. Alignment

Mostly in SKILL.md §5.4 "Layout & composition" and measured at §6.0. The defaults it assumes:
- Same-rank elements share a left edge; container side padding is symmetric.
- Icon beside text: `items-center`, `space.tight` between.
- Numeric table columns right-aligned with tabular figures.
- Text blocks left-aligned; centring is for short, self-contained blocks (a hero, an empty state) of
  two or three lines at most.

## 5. Hierarchy and density

SKILL.md §5.4 has the rules; the defaults behind them:
- Hierarchy from one or two of size / weight / colour, never all three at once.
- Not everything is a card. A card is for a thing that can be acted on independently.
- Background tint, border, shadow — one per *container* (card, panel, section) is usually enough. This
  is about grouping devices, not about controls: an input still needs a visible resting edge (§3).
- A divider only where spacing does not already separate. Spacing first.
- *Self-test:* squint. Is the first thing you see the most important thing?

## 6. Responsive and content variation

- No horizontal page scroll at 320px **[fixed]**.
- Layout changes at the project's breakpoints (`layout.breakpoints`), never at an ad-hoc width.
- A long word or URL cannot burst the layout: `min-w-0` on flex children, `overflow-wrap: anywhere`
  where it matters. Flex children that refuse to shrink are the usual overflow.
- Images `max-width: 100%`.
- Content that cannot shrink (a table) scrolls inside its own container; the page does not.
- No fixed heights on content boxes — they clip the day the content grows.

**Survives four sizes of content (common):** zero items, one item, many items, text two or three times
longer than expected. A card built for a one-line title becomes uneven the day a title wraps — equalise
card heights in a grid.

## 7. States

- Empty: a line saying what to do and one action. Never bare space.
- Loading: no layout jump when content lands; the loading state occupies the loaded state's box.
- Error: what went wrong and what to do about it. No apology, no vagueness.
- Disabled: the reason is discoverable. A button that will not press with no reason blocks the user.

## 8. Accessibility floor — all [fixed]

- Keyboard focus is visible. Replace the default outline if you must; never remove it.
- Body text contrast ≥ 4.5:1, large text ≥ 3:1, against its actual background.
- Colour never carries meaning alone — an error is red *and* has an icon or text.
- `prefers-reduced-motion` respected.
- Clickable = `button` or `a`. A `div` with `onClick` has no keyboard path.
- Icon-only buttons carry `aria-label`.

## 9. Modals, overlays, layers

**Modal / dialog.**
- On open, focus moves inside (first control or the title); Tab is trapped while open; on close, focus
  returns to the opener. ESC closes; a visible close button exists too.
- Backdrop click closes only when nothing is being typed — a form in progress does not close by accident.
- Body scroll is locked while open, without the page shifting as the scrollbar disappears
  (`scrollbar-gutter: stable` or padding compensation).
- Taller than the viewport → the modal body scrolls, header and button row stay fixed.
- On a phone: ≥ `space.page-x-mobile` inset each side, or become a bottom sheet / full screen.
- `role="dialog"`, `aria-modal="true"`, `aria-labelledby` → the title. Prefer native `<dialog>`.
- *Leave it when:* a one-tap confirmation popover can skip the focus trap.

**Dropdown, popover, tooltip.**
- Flips or shifts so it is never clipped by the viewport edge; near the bottom it opens upward.
- Clipped by an ancestor's `overflow: hidden` → portal it to body.
- `space.tight` from its trigger. Outside click and ESC both close it.
- A tooltip never holds required information — touch devices have no way to open one.

**Toast.**
- One corner, stacked, `space.inline-min` apart, never overlapping.
- Auto-dismiss `timing.toast`, scaled to text length; errors stay until dismissed; a toast with an action
  (undo) stays while hovered or focused.
- Positioned clear of a phone's bottom action bar or tab bar. Lives in an `aria-live` region.

**z-index.**
- A fixed set of layers (`layer.order`) and nothing outside it. `z-index: 9999` is how the next person
  arrives at 99999.
- When a z-index "does not work", the parent has made a new stacking context (`transform`, `opacity`,
  `filter`, positioned + `z-index`); raising the number is not the fix.

## 10. Scroll and fixed elements

- Under a sticky header, anchor targets get `scroll-margin-top` (or `scroll-padding-top`) of the header's
  height, or headings land hidden behind it.
- Above a fixed bottom bar, the page ends with padding of the bar's height, or the last content is covered.
- Phone notch and home indicator: `env(safe-area-inset-*)`, which needs `viewport-fit=cover` in the
  viewport meta to return anything.
- Scroll inside scroll is minimised; where needed, `overscroll-behavior: contain` stops the outer page
  following the inner scroll's end.
- A horizontal scroll region shows that it scrolls — the last item half-cut is the simplest cue.
- No scroll hijacking, no scroll-speed effects.
- After navigation the scroll is where it should be: top on a new page, restored on back.
- *Leave it when:* chat and log views start at the bottom.

## 11. Mouse, touch, keyboard

- Nothing is reachable only through hover — touch has none. Hover is a hint, never the path.
- Hover styles you write yourself go inside `@media (hover: hover)`, or a tapped control keeps its hover
  state stuck on. Appendix A's pasted recipe is the project value and stays as written even when it is a
  bare `hover:`; if that sticks on touch, it is a Finding against the recipe, fixed once there.
- `cursor: pointer` on what is clickable, and not on what is not.
- Hover, focus, pressed and disabled are all distinct (SKILL.md §5.4 "Edges & interaction states"). No
  pressed state feels like no response on touch.
- Tab order matches visual order; if CSS reorders, re-check the tab sequence.
- A long page has a skip-to-content link.
- Swipe, long-press, drag-and-drop each have a button or keyboard alternative.

## 12. Async work and feedback

- The submit is disabled while in flight and shows it; a double tap does not send twice.
- Swapping the label for a spinner does not narrow the button — reserve the width.
- Feedback within 100ms; a progress indicator past 1s; progress or an estimate past 10s
  (`timing.response`).
- No spinner flash on a short task: show it after `timing.spinner-delay`, and once shown keep it a minimum
  time.
- Success is shown too. A save with no visible result gets pressed again.
- Failure keeps what the user typed and offers a retry.
- An optimistic update that fails rolls back and says so.
- Leaving a screen with unsaved input asks first.

## 13. Tables and lists

- Text left, numbers right, `font-variant-numeric: tabular-nums` on numeric columns. The header sits on
  whatever axis Appendix A's table rule gives it — a house that centres headers is a valid choice — and
  the default, where the project has no rule, is its column's own axis.
- Cell inset `table.cell-padding`; taller than wide looks wrong.
- Many rows → sticky header.
- Column widths fit content; a long-text column gets a max width and ellipsis, with the full value in a
  tooltip or the detail view.
- Narrow screens: the table scrolls inside its own container (consider pinning the first column), or
  becomes a card list.
- A clickable row highlights as a whole on hover, and its inner buttons do not fight the row click.
- Sortable columns show the current direction.
- An empty cell shows a dash, not nothing.
- Long lists paginate, load more, or scroll infinitely — and infinite scroll makes the footer
  unreachable, so avoid it where the footer matters.
- Selection shows the selected count and a clear-all.

## 14. Images, icons, media

**Images.**
- `width`/`height` or `aspect-ratio` on every image, or content below it jumps on load.
- `object-fit: cover` into a frame, and check what got cropped; portraits usually want
  `object-position` toward the top.
- Thumbnails in one list share one ratio.
- A load failure shows a placeholder (a tinted box, initials), not the broken-image glyph.
- Meaningful image → descriptive `alt`; decorative → `alt=""`.
- Off-screen images `loading="lazy"`; the first screen's hero is not.
- Text over an image sits on an overlay or gradient so it reads over any image.

**Icons.**
- One icon set per screen (Appendix A names it). Mixed stroke weights and corner styles show instantly.
- Sizes from `icon.sizes`, about the neighbouring text size or one step up.
- Beside text, `currentColor`.
- An icon whose meaning is not universal gets a text label. Search, close and menu are about the only
  ones that stand alone.

**Video, audio.** Autoplay only muted, with a way to stop it. An aspect ratio on the video box, for the
same reason as images.

## 15. Dark mode

Skip this section entirely when the project does not support a theme — but keep colours in variables
anyway; it is the one thing that makes adding a theme later cheap.

- Colours are variables switched per theme. A colour written into a component is missing in dark mode.
- Background a dark grey rather than pure black; text slightly below pure white.
- Shadows all but vanish on dark; express elevation by surface lightness — the higher, the lighter.
- Border colours are chosen separately per theme; a light-mode border on dark is either glaring or gone.
- Saturated accents hurt on dark; keep a slightly desaturated variant.
- Contrast is measured again on dark.
- Logos, diagrams and transparent PNGs with dark strokes disappear on dark backgrounds — check them.
- Set `color-scheme` so scrollbars and native form controls follow the theme.
- A user-chosen theme is applied before first paint, or the page flashes white.

## 16. Locale and text length

The single-locale case still keeps the first two: text length varies within one language.

- No fixed widths on buttons, tabs, labels; `i18n.expansion` of room. Nothing assumes one line — no
  fixed heights built for a single line of text.
- Korean: `word-break: keep-all` so words do not break mid-word, paired with `overflow-wrap` so a long
  word still cannot overflow.
- Sentences are never assembled from fragments — word order differs per language, so a fragment cannot
  be translated. A sentence with a variable is one translatable string.
- Plurals go through the locale's rules; no "1 items".
- Dates, times, numbers, currency through `Intl`, never string-built.
- A name is one field; do not force a given/family split.
- If an RTL locale is plausible, logical properties (`margin-inline-start`) over `margin-left`.
- The font has glyphs for the locale — a Latin-only stack renders Korean in the system fallback.
- No text baked into images; it cannot be translated.

## 17. The ones that bite in code

- Missing `gap` on a flex/grid, with per-child margins doing the work unevenly.
- Margin collapse: adjacent vertical margins take the larger, not the sum, so the gap is not what was
  written. One-direction margins, or `gap`, avoid it.
- A last child's `margin-bottom` doubling the container's bottom space — `:last-child` reset, or `gap`
  from the start.
- Specificity collisions cancelling section padding.
- A flex child's default `min-width: auto` pushing content out of its container.
- `height: 100vh` clipped by a phone browser's address bar — consider `100dvh`.

## 18. Before calling it done

1–7 every time; 8 onward where they apply. Anything that fails is fixed, or named with the reason it was
left, in the Gate 4 Brief.

**At the start**
- The value sources were stated in a line or two (which scale, which breakpoints, theme yes/no).

**Always**
1. Rendered and looked at.
2. Nothing touches that should not.
3. Same-rank elements share their lines.
4. Spacing values and line-heights repeat from a small scale.
5. No horizontal scroll at phone width.
6. Long text and an empty list do not break it.
7. Every action reachable by Tab, with the focus visible.

**Where applicable**
8. The modal closes on ESC, traps focus, and returns it on close.
9. Floating elements are not clipped by the viewport or an ancestor's overflow.
10. Sticky header and bottom bar cover nothing.
11. Every feature usable by touch alone, without hover.
12. Double-tapping submit sends once.
13. Images loading do not move the layout.
14. In dark mode, borders, shadows and images are still there.
15. Buttons and labels survive text `i18n.expansion` longer.
