# Design System Inventory — coverage map

<!-- Seeded by screen-creator-bootstrap. Set each row's Status from evidence — the harvest scan or the
     shared-component inventory — never from taste. `missing`
     is the honest default and a valid long-term state. Delete this comment once statuses are set. -->

Every element a product-grade design system eventually answers, one row each, so gaps are **visible**
instead of discovered mid-screen. The category structure follows what mature systems (Wanted/Montage
and peers) actually ship; the *values* are this project's own — this file records coverage, it never
prescribes a look.

**Status vocabulary** — every row carries exactly one:

| status | meaning |
|---|---|
| `filled` | exists in this project; Where points at the file/token that proves it |
| `partial` | some variants or states exist; Notes names what is missing |
| `missing` | nothing yet. **Not a to-do** — the first screen that needs it fills it |
| `N/A` | this product will never need it; Notes says why (an unexplained N/A is a dodge) |

**The one rule: nobody builds an element to fill a row.** A `missing` row is a decision deferred to
the first real use. `screen-creator` fills it when a screen actually needs the element, then flips
the row in the same change; pre-building components for coverage produces a library no screen has
tested, with variants nobody asked for.

**Who touches this file:**

- The bootstrap harvest set the **initial** statuses from measurements.
- `screen-creator` reads it at Gate 1 (a `filled` row names what to reuse) and flips the rows it
  fills at Gate 3, reporting the flip at Gate 4.
- `component-checker` verifies `filled` rows still resolve to real files/tokens during its pass, and
  downgrades rows whose element drifted or was deleted.

## 1 · Foundation

| element | status | where | notes |
|---|---|---|---|
| Brand / logo usage (variants, clear space, min size) | missing | | |
| Icon set (source library or custom, naming convention) | missing | | |
| Icon sizes & weights (size steps; regular / thick / fill variants) | missing | | |

## 2 · Tokens

| element | status | where | notes |
|---|---|---|---|
| Color · primary / action | missing | | |
| Color · text hierarchy (default / secondary / muted / disabled) | missing | | |
| Color · surfaces (page / raised / overlay) | missing | | |
| Color · fills (subtle backgrounds behind controls) | missing | | |
| Color · lines & borders (default / subtle) | missing | | |
| Color · status (success / warning / error / info) | missing | | |
| Color · inverse (light-on-dark flip surfaces) | missing | | |
| Color · static white/black, dimmer/scrim | missing | | |
| Color · accent palette (multi-hue: charts, badges) | missing | | |
| Typography hierarchy (heading / headline / body / label / caption, with weights) | missing | | |
| Type scale values (size / line-height / letter-spacing per step) | missing | | |
| Spacing scale | missing | | |
| Radius scale | missing | | |
| Elevation / shadow ladder | missing | | |
| Opacity steps | missing | | |
| Breakpoints & responsive strategy | missing | | |
| Dark mode | missing | | |

## 3 · Elements & interaction

| element | status | where | notes |
|---|---|---|---|
| Interaction states (hover / focus / pressed treatment) | missing | | |
| Disabled treatment | missing | | |
| Focus ring | missing | | |
| Motion (durations, easings, reduced-motion) | missing | | |
| Gradients / masks / scrims | missing | | |
| Aspect ratios for media | missing | | |
| Platform safe areas | missing | | web-only products mark this `N/A` |

## 4 · Components

A component row is `filled` only when its variants **and** states (hover/disabled/loading as
applicable) are real and documented in `components.md`, or, where this folder has no `components.md`,
wherever Appendix A says components are documented. A component that exists with one hardcoded look is
`partial`.

### Presentation

| element | status | where | notes |
|---|---|---|---|
| Tooltip | missing | | |
| Dropdown menu | missing | | |

### Feedback

| element | status | where | notes |
|---|---|---|---|
| Toast (status variants) | missing | | |
| Snackbar (toast with an action) | missing | | |
| Alert / confirm dialog | missing | | |
| Modal | missing | | |

### Navigation

| element | status | where | notes |
|---|---|---|---|
| Tabs | missing | | |
| Category / filter chips | missing | | |
| Pagination (numbered) | missing | | |
| Page indicator (dots / counter) | missing | | |

### Loading

| element | status | where | notes |
|---|---|---|---|
| Spinner | missing | | |
| Skeleton (text / rectangle / circle) | missing | | |

### Content

| element | status | where | notes |
|---|---|---|---|
| Icon component (slot + responsive sizes) | missing | | |
| Content badge | missing | | |
| Thumbnail | missing | | |
| Avatar (+ group) | missing | | |
| List cell / item | missing | | |
| Card | missing | | |

### Selection & input

| element | status | where | notes |
|---|---|---|---|
| Text field (status / focus / disabled states) | missing | | |
| Textarea | missing | | |
| Select | missing | | |
| Checkbox | missing | | |
| Radio | missing | | |
| Check mark (standalone) | missing | | |
| Switch | missing | | |
| Segmented control | missing | | |
| Framed selection (selectable card) | missing | | |

### Action

| element | status | where | notes |
|---|---|---|---|
| Button (variant × size × disabled) | missing | | |
| Text button | missing | | |
| Icon button | missing | | |
| Chip (actionable) | missing | | |
| Toggle icon | missing | | |
| Action area (bottom CTA bar) | missing | | |

### Layout

| element | status | where | notes |
|---|---|---|---|
| Divider | missing | | |
| Page shell / app frame | missing | | |

Rows this taxonomy lacks that this product needs (a data grid, a file uploader, a date picker) get
**added**, not squeezed into the nearest label — the map serves the product, not the other way round.
