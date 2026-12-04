# Phases 4 & 7 · The preview, and the readable docs

Two audiences, two artifacts, and they are not interchangeable. The HTML page
exists so a human can approve a palette in ten seconds. The markdown exists so
`screen-creator` and `component-checker` — and the next developer — can look up
a decision six months later.

## Phase 4 · The HTML preview

One self-contained file. Put it somewhere disposable
(`/tmp/ds-import/preview.html` or the scratchpad) — it is a review aid, not a
deliverable, and committing it creates a second design-system artifact that
immediately starts drifting.

It has to show the tokens **doing their job**, not listed:

- **Swatch rows** — every semantic pair rendered as foreground-on-background,
  with the measured contrast ratio printed on each. A number next to the color
  is what makes a bad pair obvious.
- **Real components** — buttons in every variant and state (default, hover,
  disabled, focus-visible with the actual ring), an input with a label and an
  error, a card, a badge, a table row. Copy the markup shape from the UI
  primitives directory (`src/atomics/ui/`, or `components.json`'s `aliases.ui`) so what's on screen is what will render.
- **Type scale** — each step at its real size and weight, with a full sentence
  rather than "Aa", because line length and rhythm are the point. Show it in the
  brand family if that loads (a CDN link is fine here, the preview is not the
  app); if it doesn't, label the fallback on screen.
- **Spacing rhythm** — the steps as stacked bars, so an off-scale value shows up.
- **Light and dark side by side.** Not a toggle — a toggle hides half the
  system, and dark is where derived values fail.
- **The references** — thumbnail or URL next to what came from them, so the user
  can judge the translation and not just the result.

Define the tokens as CSS variables at the top of the file, exactly as they'll
land in `globals.css`. If the preview needs a value the tokens don't have, that's
a missing token, not a preview problem.

## Phase 7 · `docs/design-system/`

Five files, in the format `screen-creator-bootstrap` seeds and
`component-checker` reads. Writing a different shape means the generated skills
can't consume it, which is the whole reason the format is fixed. Each file starts
from its template in `screen-creator-bootstrap/assets/template-design-system/`
(same sharing rule as `contrast.js`): delete its `Seeded by` comment, and leave a
section the import has nothing for as the template has it; `tokens.md` also adds
one line there saying the references don't answer it.

**Write these only after phase 6 has landed the code and its gate passed**, so
they describe what shipped rather than what was proposed. Phase 8 then verifies
code and docs together.

### `tokens.md`

The load-bearing one. Keep the seeded template's shape
(`screen-creator-bootstrap/assets/template-design-system/tokens.md`): impeccable's
bridge and the generated skills look for its per-category sections. The
references' measurements go where the template's Observed table is, as the
Sourced table; the proposal fills the sections below the `---`, with shadcn slot
names in place of the template's `--color-*` placeholders, which under
`@theme inline` are build-time aliases with no runtime variable. The two never
merge:

```markdown
# Design Tokens

Where these are defined in code: `src/styles/globals.css` (`:root` / `.dark` / `@theme inline`).

**Rule:** screens reference semantic names. Only this file and the stylesheet it
documents reference raw values. That split is what lets a rebrand touch one file.

## Sourced — what the references actually use

Measured <date> from the references below. Re-measure rather than trusting this
table; sites change.

| value | where it appeared | reference |
|---|---|---|
| `#3b5bdb` | primary CTA, 14 elements | https://example.com |
| `#8b95a1` | secondary text, input borders | https://example.com |
| `Inter` | body and headings | https://example.com |

---

Everything below is **proposed**: mapped from the values above, approved on the
preview, and shipped in `globals.css`. A value the stylesheet has no slot for (a
type scale, a second radius, shadows) is marked `documented, not in code`.

## Color

| Semantic token | Primitive | Origin | Used for |
|---|---|---|---|
| `--primary` | `oklch(0.5256 0.1988 268.04)` / `#3b5bdb` | example.com CTA, as measured | primary actions |
| `--muted-foreground` | `oklch(0.56 0.0212 252.95)` / `#6c7581` | example.com `#8b95a1`, lightness lowered: it measured 3.04:1 on `#ffffff` | secondary text |
| `--input` | `oklch(0.6657 0.0212 252.95)` / `#8b95a1` | example.com field border, as measured | input borders |
| `--destructive` | shadcn default | references have no error state | destructive actions, error text |

### Contrast

| Pair | Ratio | AA body text |
|---|---|---|
| `#ffffff` on `#3b5bdb` (`--primary-foreground` on `--primary`) | 5.67:1 | pass |
| `#6c7581` on `#ffffff` (`--muted-foreground` on `--background`) | 4.67:1 | pass |
| `#8b95a1` on `#ffffff` (`--input` on `--background`) | 3.04:1 | non-text, 3:1: pass |

Every ratio here comes from `node docs/design-system/contrast.js "<fg>" "<bg>"`.

## Spacing
## Radius, border, elevation
## Typography
## Breakpoints
## Theme / dark mode
## Raw values still hardcoded
```

Every template section stays, filled or saying in one line that the references
don't answer it.

**Record both notations for every color.** The stylesheet holds OKLCH, and
`contrast.js` measures either `oklch(...)` or hex; so does `check-contrast.sh`
(`screen-creator-bootstrap`'s check, which re-verifies every ratio these docs
state). Every cited ratio names its color pair on the same line (`#fg` on `#bg`,
or the two `oklch(...)` values), since a ratio nothing can re-verify is the exact
thing this file exists to prevent. Sourced rows keep the measured hex; proposed
rows carry the shipped `oklch(...)` and its hex equivalent from
`node contrast.js --hex "<value>"` (pass the background as a second argument for
a translucent value, so the hex is the composited color).

Adjusted values keep both numbers — the reference's and yours. That delta is the
most useful line in the file when someone later asks "why isn't this exactly the
brand blue?".

### `components.md`

The template's Roles table, one row per UI primitive that exists: its Role
names which slot drives which part (button background = `--primary`, its label =
`--primary-foreground`, its focus ring = `--ring`), its Variants the ones the
project has. Do not invent variants. Promotion, Demotion, and Known duplicates
come from auditing code, so the import leaves them as the template has them.

### `patterns.md`

The import fills one section, **Edges & interaction states**, from what the
references showed: border vs shadow, radius by element class, the focus ring
pair (hex on hex, 3:1), and the hover / pressed / disabled mechanism. This is
where "take the system, not the skin" gets written down. The brand guide's
prohibitions ("never use purple", "no pill buttons") go here too, as plain rules
under that section, so the Do's and Don'ts that impeccable's bridge derives from
this file carry them. The other sections describe screens this project already
has, so the import leaves them as the template has them.

### `migration.md`

The template's backlog, which `component-checker` works down at its check 2, so
keep its header naming `component-checker` as the applier and its tables:

- **Values the codebase still hardcodes** go in Colors or Spacing, radius, type,
  with the slot they should become as the Proposed token.
- **An accepted contrast failure** is a Colors row whose Notes carry the measured
  ratio with its color pair and who accepted it (a value pinned by the brand guide is accepted by the guide; say so).
- **Repeated class clusters** and **One-offs** come from a code scan the import
  does not run: leave them as the template has them.

The import's own ledger goes in one section after those tables,
`## Import decisions`: conflicts between references and how they were settled,
contrast fixes with the delta, slots left at shadcn defaults, and fonts that
were substituted or not loaded.

### `inventory.md`

The coverage map — every element a full design system eventually answers
(foundation, tokens, interaction, eight component categories), one status per
row: `filled` / `partial` / `missing` / `N/A`. Copy the template from
`screen-creator-bootstrap/assets/template-design-system/inventory.md` (same
plugin — the same sharing rule as `contrast.js`), then set statuses from what
this import actually established:

- **Token and foundation rows** — `filled` when the value shipped in code
  (Where points at `tokens.md` / `globals.css`); `partial` only in the
  template's sense, when part of it shipped (sizes landed but the family did
  not); `missing` when nothing shipped, and when a reference answered but
  nothing landed the measured value goes in Notes (a hover mechanism, a success
  green) so the first screen that needs it starts from a measurement.
- **An import never flips a component row to `filled`.** Component rows take the
  status the template defines from what the code already has (a component that
  exists with one hardcoded look is `partial`), and the import never raises one.
  An import brings in values, not components — a Toast row marked `filled` because the palette has a red is the
  optimistic lie the status column exists to prevent. `screen-creator` flips
  these rows one real screen at a time.
- **`N/A` carries its reason** (web-only product → platform safe areas).

This file is the handoff: the import fills what references can answer, the map
shows what remains, and the generated `screen-creator` works the gaps down as
screens actually need the elements. If `inventory.md` already exists (a harvest
ran first), **update statuses upward only where this import shipped something** —
never downgrade a row the harvest proved from code.

### The two `.js` helpers

`contrast.js` and `to-oklch.js` are already in place — phases 2 and 3 wrote them
because they produced the numbers these docs cite. Leave them next to the
markdown so every ratio and every color conversion stays reproducible by the
reader. Copy `contrast.js` from
`screen-creator-bootstrap/assets/template-design-system/contrast.js` when that
skill is installed rather than writing a second implementation.

## The overwrite rule

`docs/design-system/` is **created only if it does not exist**, and an existing
file is never silently replaced. If the folder is already filled, phase 0 should
have caught it — propose a diff and let the user decide. This is the same rule
`screen-creator-bootstrap` follows, and it is what lets the two skills run in
either order on the same repo without one erasing the other's work.

## Gate

- All five markdown files exist and none still carries a template marker
  (`TODO`, `Seeded by`, `<date>`) — except `inventory.md`'s `missing` rows,
  which are the point, not a marker, and a `TODO` inside a section the import
  left as the template has it.
- `tokens.md` keeps the template's sections, with the Sourced table where its
  Observed table sits and the proposal only in the sections below the `---`;
  every sourced row cites a reference and every proposed row an origin.
- Every contrast figure in the docs is reproducible with the shipped
  `contrast.js` — spot-check two of them by actually running it.
- The preview file is **not** inside `docs/` or committed.
