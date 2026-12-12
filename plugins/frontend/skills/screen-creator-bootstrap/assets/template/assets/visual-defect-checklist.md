# Visual defect checklist — legal code that renders broken (or cluttered)

Use at **§6.0, with the render open in front of you.** This is the list of what to look for; without it
"look at the screenshot" has nothing to fail against and every render passes.

Every defect here shares one property: **lint, typecheck, test, and build all pass.** The styles are
legal, the classes exist, the component is correct. Only a human eye on a real render catches them — which
is why they ship, and why they get reported as bugs after the fact. Families A–H are things that render
*broken*; family I is things that render *cluttered* — same property, same check, and a screen that is
merely present but unreadable ships through a defect-only pass exactly the way `gap: 0` did. Family J is
the *small* stuff — a missing border, a corner that breaks when the control is pressed — which is what a
user sees first and reports as "it feels unfinished", and which a static screenshot of the resting state
cannot show at all. Family K is the one the grep block below cannot reach at all: a value that is
*absent* because the convention was registered in several places and the change filled one.

> The case that produced this file: two action buttons rendered flush against each other, reading as one
> merged control. Cause: `gap: 0` on their row. Nothing in the verify chain can see that, and the render
> check as then written said only "check it against what you intended" — so the agent looked at the
> picture, saw two buttons, and passed it.

This file is the *after* — what a render looks like when a value went wrong. The *before* — which gap,
inset, target size or timing to reach for so the render has less to fail on — is `ui-defaults.md`,
read at Gate 3. A row here whose fix says "the spacing token" or "the minimum" means the value that
file names, or the project's own where it has one.

## How to run the check

Use the approved project browser. Harness commands are optional equivalents. Apply interaction tests to new or changed control kinds, and alignment measurements to new screens, changed layouts or visible alignment risks.

1. **Grep first** (below) — it catches the mechanical half in one command, before any screenshot.
2. **Then look**, at more than one render — `node ./assets/render-check.mjs <url> --width 1280,375
   --full --wait-for '<loaded-state selector>' --out /tmp/render.png` produces them (SKILL.md §6.0 "How
   to render"; a file path in place of the URL renders the R3 harness; `--full` because a viewport-sized
   shot hides two thirds of a long list, and a state screenshot of a control already in view is the only
   time to drop it; `--wait-for` on **every** run, because a defect found on the skeleton is not a
   defect in the screen). Most of these are invisible in the happy path:
   - **narrow width** (~375px) and the real working width — wrap, overflow, and stretch defects live here
   - **empty and long content** — a name of 40 characters, a list of 0 items, a number of 8 digits
   - **keyboard focus** — tab through once; an invisible focus ring is a defect, not a preference
   - **relevant interaction states, on one control per affected kind** (button, input, row, link) — hover
     it, **press and hold** it (`mousedown` without release: this is the state where a square pressed
     background pokes out of a rounded corner), tab to it, and look at a disabled one. Screenshot each.
     A render of the resting state proves nothing about the other four; that is where family J lives.
     One `render-check.mjs` run per state, each with the same `--wait-for` as
     step 2: `--hover <sel>`, `--press <sel>` (mousedown held), `--focus <sel>` (keyboard path,
     `:focus-visible`), `--disable <sel>`. At R3 the same flags work on
     the harness file; where a state needs app logic the harness lacks, force it with a
     `data-state`/class toggle on the markup instead, and re-screenshot.
3. **Measure alignment for layout changes, new screens and alignment risks.** A screenshot, even at 3×, says only "something is
   off"; the eye knows *where* a row looks wrong and cannot tell *which* element is wrong or by how
   much. (The case: a header date "sat higher than the logo". Measured, date and logo were level and
   the whole left group was 6.5px above the right icons — a different element, a different fix.) Run
   `./assets/measure-alignment.js` in the rendered page — copy it to a scratch path, edit `targets` for
   *this* screen, and `node ./assets/render-check.mjs <url> --width 1280,375 --wait-for '<loaded-state
   selector>' --eval <that copy>` prints the result as JSON per width (or paste it into the DevTools
   console) — at **both widths** — a
   `hidden sm:block` element changes a group's height, so a margin that is right wide is wrong narrow.
   Compare:
   - **same row** → `midY` within 1px. 1–2px may be font metrics: re-check at 3×. Over 2px is a defect.
     Groups too: the left cluster's `midY` against the right cluster's, not only siblings.
   - **same column** → `left` within 0.5px, with and without a leading icon. Right-pinned meta (time,
     count) → `right` within 0.5px.
   - **cards / list rows** → every gap in the `series` output equal within 0.5px; title start lines
     equal across cards; the meta line does not move between a one-line and a two-line title.
   - ignore 0.2–0.4px from fractional image heights (`height={24}` renders 23.63px).
   Almost every miss has one cause: siblings with different padding and different content height,
   aligned by an **edge** (`items-end` / `items-start`) when the eye reads their **centres**. Fix by
   centring in one parent (`items-center`); when the parent cannot change, make "edge padding +
   content-height/2" equal across every sibling, at every breakpoint where a height changes, and leave
   the arithmetic in a comment so the next padding edit does not undo it. Then re-measure.
   The numbers go into the Gate 4 report as a table (element · axis · value) — "aligned" is not a result.
4. Walk the families below against each render. Anything found gets **fixed or reported by name** in the
   Gate 4 output — "checked the render" with a silent defect in it is the failure this file exists to stop.

```bash
# Mechanically catchable defects in the files this change touched.
# GATE2_FILES: space-separated file list from the Gate 2 plan (SKILL.md §4 item 3) — the authoritative touched set.
# Give it the list's source files only (.tsx .jsx .ts .css .scss .html), never its docs.
# The fallback sees UNCOMMITTED changes plus untracked new files, so after a mid-build commit it misses the committed ones.
FILES=${GATE2_FILES:-$( (git diff --name-only --diff-filter=d HEAD -- '*.tsx' '*.jsx' '*.ts' '*.css' '*.scss' '*.html'; git ls-files --others --exclude-standard -- '*.tsx' '*.jsx' '*.ts' '*.css' '*.scss' '*.html') | tr '\n' ' ')}
echo "scanned: ${FILES:-NOTHING}"
[ -n "$FILES" ] && while IFS='|' read -r label re; do
  hits=$(grep -nE "$re" $(echo $FILES) 2>&1); rc=$?   # $(echo …) splits the list in zsh as well as sh/bash
  [ "$rc" -eq 0 ] && printf '\n== %s\n%s\n' "$label" "$hits"
  [ "$rc" -lt 2 ] || printf '\n!! grep failed (%s): %s\n' "$label" "$hits"   # a missing file or a bad pattern — the check did NOT run
done <<'PATTERNS'
zero gap — adjacent controls touch at 0px|gap-(x-|y-)?0\b|space-(x|y)-0\b|gap:\s*0
zero-size / invisible element left behind (w-0 beside flex-1, and opacity-0 under a hover/state variant, are idioms — see triage below)|(^|[^-])(w|h)-0\b|opacity-0\b|opacity:\s*0
focus ring removed with no replacement (a hit beside a focus-visible: replacement on the same element is the accepted pattern — check, don't auto-fix)|outline-none|outline-hidden|outline:\s*(none|0)
numeric && leak — renders a literal 0|\{[A-Za-z_$][A-Za-z0-9_.$?]*\.(length|size)\s*&&|\{[A-Za-z_$][A-Za-z0-9_.$]*[Cc]ount\s*&&
hardcoded color — invisible to theming/dark mode (token-definition files and SVG asset data: see triage below)|#[0-9a-fA-F]{3,8}\b|\brgba?\(
z-index escalation — a stacking bug patched, not fixed|z-\[?[0-9]{3,}|z-index:\s*[0-9]{3,}
viewport-height inside a nested layout — double scrollbar (min-h-* / min-height are the fine spelling)|(^|[^-])h-(screen|dvh|svh)\b|(^|[^-])(max-)?height:\s*['"]?100[ds]?vh|h-\[100[ds]?vh\]
fixed pixel width on a text-bearing box — clips longer labels|\bw-\[[0-9]{2,}px\]|width:\s*[0-9]{2,}px
transition-all — animates every property, focus ring and layout included|transition-all|transition:\s*all
gradient background — a default nobody chose (app screens: family I)|bg-gradient-to-|linear-gradient\(
hover scale on cards/rows — motion standing in for affordance|hover:scale-
press scale — subpixel resampling breaks the corners of a rounded control while held (family J)|active:scale-
inset outline — a negative offset draws the ring inside the box and clips it at rounded corners (family J)|(\s|["'])-outline-offset-|outline-offset-\[-|outline-offset:\s*-
focus: instead of focus-visible: — the ring fires on mouse click too, so every click flashes a ring (family J)|(^|[^-])focus:(ring|outline|border|shadow)
border that only exists on hover/active — the control grows 1px and its neighbours shift (family J; a colour-only change like hover:border-primary is fine — check the base element draws a border)|(hover|active):border(-[0-9]+|-[trblxyse](-[0-9]+)?)?(\s|["'}]|$)
arbitrary radius — off the project's radius scale, so it never matches the control beside it (family J)|rounded-\[[0-9]|border-radius:\s*[0-9]+px
palette color or arbitrary font — bypasses the semantic tokens, so theming and dark mode never reach it (triage 5)|(^|[[:space:]"'`:])(bg|text|border|ring|outline|fill|stroke|from|via|to|divide|placeholder|caret|accent|decoration|shadow)-(slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-[0-9]{2,3}\b|(^|[[:space:]"'`:])(bg|text|border|ring|outline|fill|stroke|from|via|to|divide|placeholder|caret|accent|decoration|shadow)-(white|black)([^-_[:alnum:]]|$)|font-\[
PATTERNS
```

**If the `scanned:` line prints `NOTHING`, or any `!! grep failed` line appears, the check did not
run** — the diff base is wrong (a mid-build commit emptied it), or a path in the list does not exist.
A non-empty line can still be short: after a mid-build commit the fallback lists only what changed since.
Feed it the source files of the Gate 2 file list (SKILL.md §4 item 3) via `GATE2_FILES` and re-run; an empty or errored
scan is a failed check, not a clean one. A run with no `==` and no `!!` lines is the only "no hits".

**Triage every hit before reporting — they fall into these classes:** (1) A color hit inside the project's token-definition file
(the `@theme` block / `:root` custom-property set / theme config) is §5.4's mandated fix — adding the
missing token — not the defect; primitives are allowed there and only there. A color inside inline
`<svg>` path data of a multi-color logo/illustration is asset data, not styling — but a monochrome
icon's hardcoded fill is a real hit: it belongs on `currentColor` (family G). (2) An `opacity-0` that
pairs with `opacity-100` under a `hover:`/`group-hover:`/`data-[state=*]:` variant is a transition
start state, not a leftover; `w-0` alongside `flex-1`/`grow` is the flex truncation idiom (family C's
sibling). Leave both — a hit on these is confirmed against the render, not auto-fixed. (3) A `focus:`
hit on a **text input, textarea or select** is not the click-flash defect — a field takes focus on click
by design and `focus-visible` matches there too — so triage those against the render; on a button, link,
row, or checkbox the hit is real. (4) A `gap-0` / `gap: 0` whose reason is recorded — a search field fused
with its button, a stepper, a segmented control (`ui-defaults.md` §1 "Leave it when") — is the
deviation case, not the defect: check the render shows one shared border and outer-only radius, and
leave it. A zero gap with no reason beside it is the original defect. (5) A palette-color hit in a
project whose Appendix A records the Tailwind palette itself as the token set is convention, not drift;
everywhere else it is a real hit, fixed with the semantic token of the same role. Every other hit is real.

A few more that grep can only hint at, so check them by reading the file:

- a file containing `truncate`/`text-ellipsis` inside a flex row but **no `min-w-0`** — truncation
  silently does nothing there, and the text overflows instead
- a file containing both `divide-y` and a per-item `border-b` — that is the double-seam defect below
- a `rounded-*` element whose child is full-bleed — an `<img>`, a `<table>`, a pressed/hover background
  on an inner `<button>`/`<a>`, a coloured header strip — with no `overflow-hidden` on that rounded
  element: the child's square corners poke out of the rounded parent, most visibly while pressed
  (family J)
- a control where `rounded-*` sits on one element and `hover:`/`active:`/`focus-visible:` sit on a
  different one (a rounded wrapper `<div>` around a state-bearing `<button>`, or the reverse): the state
  is drawn in a box of a different shape than the one the eye sees (family J)
- a region where sibling containers disagree about edges — one card with `border`, the next with none;
  a table with `border-b` on some rows and not others — unless Appendix A names that as a variant, it is
  a forgotten border, not a design (family J)
- a row with `items-end` / `items-start` whose children carry **different** `pt-`/`pb-` (or different
  text sizes without `leading-none`): the edges meet, the centres do not — measure `midY` before
  passing it (family D, "How to run the check" step 3)

## A. Spacing & grouping

| what you see | usual cause | fix |
|---|---|---|
| two buttons/chips/inputs touching, reading as one control | `gap: 0`, or no gap at all on the flex/grid row | a spacing token on the row, never per-child margins |
| everything evenly spaced, no visible grouping | one spacing value used for label→field and section→section alike | proximity carries meaning: tight inside a group, looser between groups |
| text touching a card's border | padding on the wrong element — the card has none, or a child overrides it | padding on the container that draws the border |
| oddly deep inset, content floating in the middle | double padding — a padded card wrapping an already-padded component | one owner for the inset; the inner one drops it |
| a trailing divider under the last row, or a doubled line above a footer | `divide-y` plus a per-item `border-b`, or `border-b` on the last child | pick one mechanism, and exclude the last child |

## B. Size & fill

| what you see | usual cause | fix |
|---|---|---|
| a button stretched across the whole viewport | flex/grid child with no width limit; block-level by default | `w-fit`/`self-start`, or an explicit max width |
| a button as tall as the row beside it | `items-stretch` (the flex default) | `items-center` on the row |
| a label clipped mid-word, or "…" on a short word | fixed pixel width sized to the English string | size from content; let the longest supported locale set the width |
| an input wider than anything it can hold | inherited full-width with no container max | a max width on the field or the form column |
| a control that is hard to hit on a phone — an icon button, a row action, a close × | the visible box is the hit box, and it is under 44px | the touch minimum (`ui-defaults.md` `touch.min`) as padding or a pseudo-element hit area; 32px only in desktop-only dense UI |
| the page zooms in when an input is tapped on iOS | input text under 16px | 16px on the input — browser behaviour, not a preference |

## C. Overflow & text

| what you see | usual cause | fix |
|---|---|---|
| a horizontal scrollbar on the whole page | one unbreakable string (email, ID, hash) or a fixed-width child overflowing | **in a flex row:** `min-w-0` + `truncate`, or `break-words`. **in a table cell: `break-words` does nothing** — see the row below |
| a table column crushed to a few px by a long string in a *sibling* column | auto table layout sizes every column to its min-content width, and `overflow-wrap` (Tailwind `break-words`) is excluded from that calculation by spec — so it wraps the text visually and leaves the column just as wide | `break-all` on the offending `<td>` (`word-break` *does* count toward min-content), or `table-fixed` on the table + `truncate` on the cell. Verified by A/B in a live render: `break-words` moved nothing, `break-all` took the page 401px → 375px and the neighbouring column 14px → 98px |
| text spilling past its card despite `truncate` | `truncate` inside a flex row without `min-w-0` on that child | add `min-w-0` — this is the single most common overflow cause |
| a badge or tag wrapped onto two lines | no `whitespace-nowrap` on a short label that must stay one line | `whitespace-nowrap` + let the row wrap instead |
| a heading with one lonely word on line 2 | default wrapping on a long title | `text-balance` on headings, `text-pretty` on body |
| a table with one column squashed unreadable | `table-fixed` with no per-column widths, or no `min-w` before the scroll container | widths on the columns that matter; `overflow-x-auto` on a wrapper with a table `min-w` |

## D. Alignment

| what you see | usual cause | fix |
|---|---|---|
| an icon sitting above or below its label | no cross-axis centering; icon and text have different line boxes | `items-center` on the row, fixed icon box, `shrink-0` |
| a whole group (logo + title + date) floating a few px above or below the group on the other side of the row | the row is `items-end`/`items-start` and each group has its own padding and content height — edges match, centres do not; inherited `line-height` makes a 22px label occupy 33px | `items-center` in one parent; if the parent is fixed, equalise "edge padding + content height ÷ 2" per group and per breakpoint, with the arithmetic in a comment; `leading-none` on the label. Measure `midY` (step 3) |
| the text start line jumps between rows that have an icon and rows that do not | the icon's slot exists only when the icon does | reserve the slot on every row — an empty `span` of the icon's width, or a fixed grid column |
| the meta line under a card title sits at a different height on each card | card height driven by content; a two-line title pushes everything below it | grid row alignment (`items-stretch` default) + `mt-auto` on the meta line |
| content shifts sideways when a scrollbar appears | scrollbar width taken from the content box | `scrollbar-gutter: stable` on the scroll container |
| numbers in a column not lining up | default left alignment on numeric cells | right-align numeric columns, tabular figures |
| cards in a row at different heights | `items-start`, or content-driven height with no equalizer | grid row, or `items-stretch` + `h-full` on the card |
| one orphan item alone on the last grid row | fixed column count that doesn't divide the item count | accept it, or make the column count responsive to content |
| a mobile layout with 3 squeezed columns | a grid column count with no narrow-width variant | responsive column counts, single column at the narrow width |

## E. Layering & scroll

| what you see | usual cause | fix |
|---|---|---|
| a dropdown/tooltip/menu cut off at a container edge | `overflow-hidden` on an ancestor | portal the overlay out, or drop the ancestor clip |
| an overlay behind the header, or two overlays fighting | ad-hoc z-index numbers per component | the project's layer scale; a new `z-[9999]` is the bug, not the fix |
| content visible sliding under a sticky header | sticky element with no background | an opaque background token on anything sticky |
| a sticky table header hiding its first row | `top-0` under an already-fixed nav | offset by the nav height |
| an anchor link lands with its heading hidden under the sticky header | no `scroll-margin-top` on the target | `scroll-margin-top` (or `scroll-padding-top` on the scroller) equal to the header height |
| the last row or the form's submit hidden behind a fixed bottom bar | page content ends where the bar begins | bottom padding of the bar's height on the page, plus `env(safe-area-inset-bottom)` |
| two scrollbars, or a page that never scrolls | `h-screen`/`h-dvh`/`100vh`/`100dvh` inside a layout that already owns the viewport, or `overflow-auto` with no height limit | height from the layout; a scroll container needs a bounded height |
| the page scrolling behind an open modal | no scroll lock while the overlay is open | lock body scroll on open, release on close |

## F. State-dependent

| what you see | usual cause | fix |
|---|---|---|
| a section that vanishes entirely | empty state renders nothing and the container has no minimum height | an explicit empty state with the same footprint |
| a stray `0` on the screen | `{items.length && <List/>}` — `0` is falsy **and renders**; `items?.length` and `selection.size` leak identically | `{items.length > 0 && …}` |
| layout jumping when data arrives | skeleton shaped differently from the real content | skeletons that match the real dimensions |
| a spinner squeezed or off-center | spinner sized independently of the box it loads into | the loading state occupies the loaded state's box |
| a disabled control that looks enabled (or vice versa) | disabled styling that changes nothing visible | a distinct disabled treatment, and never colour alone |
| an error message pushing everything down | error slot only exists while there is an error | reserve the slot, or accept the shift deliberately |
| a spinner that flashes and vanishes on a fast request | shown at 0ms for a 150ms task | show after `timing.spinner-delay`, then hold a minimum time |
| the button narrows while its label is replaced by a spinner | width follows the content | reserve the width (`min-w`, or keep the label and add the spinner) |
| a row action, edit icon or menu that only exists on hover | `group-hover:` reveal with no touch path | visible at rest (dimmed is fine), or a tap path to the same action; `@media (hover: hover)` for the hover polish |

## G. Colour, theme & feedback

| what you see | usual cause | fix |
|---|---|---|
| text barely readable, especially secondary text | a muted token on a muted surface — never measured | measure the pair; body text meets AA on its actual background |
| a white box in dark mode, or invisible text | a hardcoded colour beside a themed one | both sides of every pair come from tokens |
| nothing visible when tabbing | `outline-none`/`outline-hidden`/`outline: 0` with no replacement | a visible `focus-visible` ring — non-negotiable |
| hover doing nothing | hover token too close to the base | a perceptible change on every interactive element |
| status meaning carried by colour alone | red/green with no icon or text | icon or label alongside the colour |

## H. Assets & shape

| what you see | usual cause | fix |
|---|---|---|
| a stretched or squashed image | no aspect handling; intrinsic ratio ignored | fixed aspect + `object-cover` |
| an oval avatar, or one squeezed by its neighbour | flex shrink on a fixed-size element | `shrink-0` + equal width/height |
| content bleeding past a rounded corner | rounded container without `overflow-hidden`, or a square child in the corner | clip on the container, or match the inner radius |
| the layout jumping as images load | no reserved dimensions | width/height or aspect ratio on every image |

## I. Composition & density — legal styles that render cluttered

Nothing here is broken; the screen is just hard to read. The bar to check against is Appendix A's
"Layout & composition" rules (SKILL.md §5.4) — these rows are the symptoms of ignoring them.

| what you see | usual cause | fix |
|---|---|---|
| content stretched edge-to-edge on a wide window, or sitting off-center | the page renders straight into the viewport with no content container | the project's page container (Appendix A) — a centered max-width wrapper; full-bleed is a decision, not a default |
| a column header ragged against its neighbours, or aligned off the project's table-alignment rule | `th` left untouched at its browser default — which **centers** it; Preflight does not reset `th` — while cells were styled per-cell (or vice versa); or a div-table/virtualized list whose header row is a separate element with a different grid template or padding than its body rows | one alignment axis per column, applied to header **and** cells together, per the project's table-alignment rule; for div-tables, header and rows read one shared grid-template / column-width source — never two hand-kept copies |
| numbers in a column that cannot be compared at a glance | numeric cells left-aligned, proportional figures | right-align numeric columns + `tabular-nums`; header follows the same axis |
| the screen reads as a wall — every label, value, and cell at the same size and weight | no type hierarchy; emphasis added ad hoc (`font-bold` sprinkled) instead of from the scale | the project's type scale; one level of emphasis per group — when everything is bold, nothing is |
| a table carrying every field the API returns; a form showing every optional input up front | the response type dumped 1:1 into the UI | every column and field **earns its place** against the screen's Gate 1 purpose; the rest goes to the detail view, an expandable row, or a tooltip |
| two or more buttons in one region styled as primary | every action given the primary variant | one primary action per region; the rest are secondary/ghost |
| a card drawing a border **and** a shadow **and** a tinted background; cards nested inside cards | grouping devices stacked because one felt insufficient | one grouping device per level — and whitespace groups before boxes do (family A row 2 is the same rule seen as spacing) |
| decoration standing in for hierarchy — emoji icons, status pills ("New", 🔥), tinted icon tiles | filler emitted where structure was missing | delete it; hierarchy comes from type, spacing, and alignment, not ornament |
| icons from two libraries (or library + emoji) on one screen | a second library imported instead of checking the project's icon rule | use the library Appendix A names — one per project |

## J. Edges, corners & interaction states — the small stuff users notice first

Nothing here breaks layout. It is the difference between a screen that looks built and one that looks
generated: a card missing the border its neighbours have, a button whose corner turns square for the
instant it is pressed, a ring that fires on mouse click. Each is one class — and each is invisible in a
resting-state screenshot, which is why "How to run the check" step 2 exercises the states. The bar is
Appendix A "Edges & interaction states" (SKILL.md §5.4): the border token, the radius step, and the
state recipe this project already uses.

| what you see | usual cause | fix |
|---|---|---|
| a card / input / table with no visible edge while its siblings have one | the `border` class (or the border token) forgotten on this one element; or the reused component's variant draws none (`variant="ghost"`) and nobody checked | the project's border token on the same element that owns the radius; pick the variant that draws an edge, or state in the report that edge-less is the intended variant |
| an input that shows its edge only on focus | `border` missing, `focus:ring`/`focus-visible:ring` present — the field is invisible until clicked | the resting border first; focus **adds** to it, never replaces it |
| a square corner flashing while a rounded button is pressed | the pressed background (`active:bg-*`) sits on an inner element that has no radius, inside a rounded parent without `overflow-hidden`; or `active:scale-*` resamples the edge | radius and every state background on the **same element**; a pressed state is a colour change, not a transform |
| a square or clipped focus ring around a rounded control | `outline` drawn on a wrapper that has no radius; a negative `outline-offset` pulling the ring inside; `ring-*` on an element whose radius differs from the visible box | the ring on the element that draws the radius; `outline-offset` ≥ 0; the project's focus recipe verbatim (Appendix A) |
| a 1px light seam or doubled line at a corner | `border` **and** `ring` at the same edge; a nested rounded child with the *same* radius as its padded parent | one edge mechanism per element; inner radius = outer radius − padding |
| the control and its neighbours jump 1px on hover or press | a border that exists only in the hover/active state; a hover shadow that changes the box; `font-bold` on hover | always draw the border and change its colour; state changes are colour / shadow / opacity, never geometry |
| a focus ring appearing on every mouse click | `focus:` used for the ring | `focus-visible:` — the ring is for keyboard users, and it still reaches them |
| hover does nothing on one control but works on the one beside it | one hand-written control, one from the kit; or the state token differs by one step | every interactive element ships the same five states from the same recipe — resting, hover, pressed, focus-visible, disabled |
| a disabled button that still darkens on hover, or a link that never dims | `hover:` not gated by `disabled:`; disabled treatment forgotten on a non-`<button>` control | `disabled:` treatment on every control, and hover suppressed under it (`disabled:hover:…` or `pointer-events-none`) |
| a divider line missing between the table header and its first row, or between list sections | `border-b` on `<th>` forgotten while rows carry `divide-y`; a section boundary expressed by spacing alone where the project's rule draws a line | the project's edge rule for tables and sections (Appendix A) — one mechanism, applied to the header too |
| corners of an image / colour strip poking out of a rounded card | full-bleed child in a rounded parent with no `overflow-hidden` (family H's row, seen on press and hover as well) | `overflow-hidden` on the rounded container, or matching radius on the child |
| a ring or border in a colour that vanishes on the surface it sits on | ring token chosen for the light surface, control placed on a tinted one; a border token one step too close to the background | measure the pair (3:1 for focus indicators and borders of controls); use the project's border/ring token for *this* surface |
| a modal, dropdown, or card with a radius that does not match the buttons inside it | radius picked per element (`rounded-md` here, `rounded-xl` there) instead of from the project's scale by element class | the radius step Appendix A assigns to that class — control / card / overlay — and the nested-radius rule for anything inside |

## K. Partial registration — the convention lives in N places and you filled one

Families A–J are values that are **wrong**. This one is a value that is **absent**, because the
convention it belongs to is registered in more than one rule, file, or list, and the change touched
only one of them. It is the hardest family to see and the easiest to ship: the diff is clean and
correct as far as it goes, the verify chain is green, and **the grep block above cannot help you** —
there is no string to match on a declaration that was never written.

Two things find it. Open SKILL.md Appendix A "Paired conventions" (and the project doc it points at)
and check every row the change touches; then measure, because the symptom of an absent value is
usually a zero.

```js
// In the render. Any 0 is a boundary with no gap owner. Also run at ~375px.
// Point it at the screen's own root(s) — the section, the panel, the toolbar.
[...document.querySelectorAll('#page-section-root, .panel-stack')].flatMap((box) =>
  [...box.children].slice(1).map((el, i) => ({
    at: `${box.id || box.className}: ${box.children[i].className} / ${el.className}`,
    gap: +(el.getBoundingClientRect().top - box.children[i].getBoundingClientRect().bottom).toFixed(2),
  })),
).filter((g) => g.gap === 0)
```

| what you see | usual cause | fix |
|---|---|---|
| a screen whose width is right but every child touches its neighbour | the section root registered in the shared width/container rule only, not in the shared stack-gap rule. **The case that produced this family**: a tab strip flush against the panel below it | register in every rule of that row (SKILL.md Appendix A "Layout & composition" / "Paired conventions"), and pin it with a contract test |
| a gap that is right everywhere except under the header | registered in the stack-gap rule but not in the list that cancels the header's own `margin-bottom`, so gap and margin add up | the whole row, in the same change |
| a control with no hover feedback at all, while its siblings have it | `var(--x)` referencing a token that was never declared: the whole declaration is invalid, so the property falls back to its initial value. `transition` still present, so it looks deliberate | declare the token, or use the one its siblings use. Cross-check declared vs referenced in one command (Appendix A "Paired conventions") |
| one surface more transparent, rounder, or heavier-shadowed than its peers at the same elevation | the element joined the primitive's alias list but not the chrome / radius / shadow list, or copied the recipe inline instead of joining any list | add the selector to every list its peers are in; never re-declare the recipe |
| animation still running with reduced-motion on | the `animation:` declaration added, the `@media (prefers-reduced-motion: reduce)` suppression list not | both, in the same change |
| a narrow-width rule that does nothing | the `@media` block sets a property for a display mode the base rule does not use (`grid-template-columns` on a `display: flex` row) | match the mechanism the base rule actually uses |
| one row of a group not collapsing / not matching height on mobile, while its siblings do | a selector present in the base list and missing from the `@media` list, or from the height-token list | every member of a base list is in the responsive and sizing lists too, or the omission is stated |
| a contract test passes and the screen still renders the thing it asserts | the test text-matches the rule in the stylesheet; a later rule of equal specificity overrides it at runtime | the test checks the file, the render checks the cascade. When they disagree, the render is right |
| text in the wrong language, or a literal `{count}` on screen | the string hardcoded instead of registered in both dictionaries; or the key registered and the interpolation name not matching the call site | `t()` with the key in `ko.ts` **and** `en.ts`; check the placeholder names match |
| an action that succeeds but the number beside it never updates | the invalidated query key is not a prefix of the key the live query uses | invalidate the key that is actually mounted; a prefix-shape test does not prove overlap |
| a row that opens on click but not on Enter, next to a row that does both | `onClick` added without the keyboard trio (`role` + `tabIndex` + `onKeyDown` + `preventDefault`) | the neighbour already has the pattern; copy it |
| a spinner that never resolves, or an error shown as "no data" | the success branch registered, the error branch not — and where the query client does not rethrow, the route's error boundary never sees it either | loading, empty, and error in the component that owns the fetch |

<!-- Project-specific additions: append rows above, or a family below, as this project's own
     look-broken-but-compiles defects are found. Keep the symptom → cause → fix shape. -->
