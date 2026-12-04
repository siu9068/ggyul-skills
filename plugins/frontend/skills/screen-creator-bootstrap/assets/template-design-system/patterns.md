# Screen Patterns

<!-- Seeded by screen-creator-bootstrap. Fill each section from a screen this project ALREADY has. Where
     there is no example yet, leave the TODO — a blank is more useful than a fabricated standard, because
     the first real screen of that type gets to decide. Delete this comment once filled. -->

How each type of screen is built here, so screens of the same type look and behave the same.

## Layout & composition (every screen)

- Page container: `<the wrapper class or layout component, and which shell layout defines it>` —
  screens render inside it, never straight into the viewport
- Content max width / centering: …
- Density budget: a list row here carries <identity + status + N metrics + one action>; secondary
  detail lives in <detail route | expandable row | tooltip>

## Edges & interaction states (every interactive element)

- Border: `<token + width, e.g. border border-border>` — drawn on cards / inputs / table rows / section
  boundaries: <which of these draw an edge here, and which rely on spacing>
- Radius by element class: controls `<step>` / cards `<step>` / overlays `<step>`; nested = outer − padding
- Focus ring, copied verbatim from `<kit Button or the representative screen>`: `<the exact class string>`
  — ring colour on its surface: `<#fg>` on `<#bg>` = `<ratio>` (both colors, hex or `oklch(...)`, on this line; the
  checker recomputes it, and 3:1 is the bar for a focus indicator)
- Hover / pressed / disabled treatment: `<token or opacity per state>` — colour only, never geometry
- States live on the element that owns the radius (never a rounded wrapper around a state-bearing child)

## List / table screen

Reference screen: `<path>` — or `TODO: no list screen yet`

- Sort / filter / page state lives in: <URL query string | store> — pick one and keep it
- Column alignment: one axis per column, header **and** cells together — headers: <center | follow
  cells>; text cells: left; numeric cells: right + `tabular-nums`
- Columns a row carries (the density budget above, made concrete): … — a column is added by an
  argument, not by existing in the response type
- Empty state component: …
- Row actions: …
- Selection state: local (it is not shareable, so it does not belong in the URL)
- Column definitions live: …

## Detail screen

Reference screen: `<path>` — or `TODO`

- Where the fetch lives, and which component gates loading/empty/error: …
- Sub-sections and their Suspense granularity: …

## Form screen

Reference screen: `<path>` — or `TODO`

- Form library and schema: …
- Where validation errors render, and how they are announced: …
- Enter-to-confirm IME guard — record **both** shapes: the in-`<form>` helper, and what to do on an
  input with no `<form>` (a form-shaped helper cannot reach those): …
- Unsaved-changes behavior: …

## Overlays — modal, drawer, toast, confirm

- Modals with their own URL: <route-driven | not used>
- Everything else: one app-level provider at `<path>`
- Focus goes to the dialog on open and returns to the trigger on close
- Confirmation for destructive actions: …

## Screen states

Shared components, so "no data" does not get re-invented per screen:

| State | Component | Notes |
|-------|-----------|-------|
| loading | | skeleton matching the loaded layout, not a spinner over the whole page |
| empty | | says what to do next, not just "no data" |
| error | | distinguishes retryable from terminal |
| unauthorized | | omit the action entirely if the user may never do it; disable with a reason if not right now |

## Accessibility baseline for every screen

- One `h1`; headings descend without skipping
- Landmarks: `main`, `nav` where applicable
- Focus visible on every interactive element
- Async status announced in a live region
- Every screen is reachable and operable by keyboard alone

## Formatting

- Dates: `<library>`, rendered in `<UTC | viewer's timezone>` — state which; an unstated choice produces
  bugs only users in other offsets ever see
- Numbers / currency: `<shared util path>`
