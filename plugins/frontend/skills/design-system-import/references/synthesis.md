# Phases 2–3 · Synthesis and contrast

Phase 1 produced measurements from several references that disagree with each
other. This phase produces **one** system and proves it is safe to read.

## The one rule that keeps this honest

Two kinds of statement go into the output and they must never share a table:

| | what it is | where it goes |
|---|---|---|
| **Sourced** | "reference X paints its CTA `#3b5bdb`, 14 elements" | the Sourced table, with the URL/file |
| **Proposed** | "therefore `--primary: oklch(...)`" | the Proposed table, as your decision |

A measurement that gets filed as a decision loses its provenance; a decision
filed as a measurement borrows authority it didn't earn. Six weeks later nobody
can tell which numbers were chosen and which were found, and the palette becomes
unarguable — that is the failure this split prevents.

## Reconciling several references

Do not pick a favorite per value. Averaging a blue from one site with a radius
from another and a type scale from a third yields something that belongs to
nobody.

1. **Rank the references.** Ask (or infer from how the user described them):
   which one is the primary direction? The rest are accents and tie-breakers.
2. **Take the palette from the primary reference**, as a *relationship* — the
   background/foreground contrast level, how saturated the brand color is
   relative to neutrals, whether accents are analogous or complementary.
3. **Take individual borrowings deliberately**, one at a time, and record which
   reference each came from. "Radius from B, everything else from A" is a
   coherent sentence; "a bit of each" is not.
4. **Name the conflicts** you resolved in `migration.md` — a reader six months
   out should see that the tension existed and how it was settled.

## Mapping onto the shadcn slots

The house surface is fixed. You are filling slots, not inventing names — new
token names are exactly what makes a design system stop being shared vocabulary.

| slot | what the reference value should be | common mistake |
|---|---|---|
| `--background` / `--foreground` | page canvas + default text | using pure `#fff`/`#000` when the reference doesn't |
| `--card` / `--card-foreground` | raised surface; often equals background with a border | inventing a card tint the reference has no trace of |
| `--popover` / `--popover-foreground` | overlay surface | letting it drift from `--card` for no reason |
| `--primary` / `--primary-foreground` | the CTA color and the text ON it | picking the most frequent color (that's body text) |
| `--secondary` / `--secondary-foreground` | quieter action surface | duplicating `--muted` |
| `--muted` / `--muted-foreground` | subdued surface + secondary text | making `--muted-foreground` too light to read (see contrast) |
| `--accent` / `--accent-foreground` | hover/selected surface | using the brand color here as well as `--primary` |
| `--destructive` | error/delete | inventing one when the reference has no error state — say so instead |
| `--border` / `--input` / `--ring` | hairlines, field borders, focus ring | a focus ring that fails contrast (WCAG 2.4.7) |
| `--radius` | the dominant corner value | taking the largest radius on the page (usually a pill button) |

Slots the references genuinely don't answer stay at the shadcn default, and that
gets said out loud in `tokens.md`. That includes a slot the project lacked
(`--ring`, `--accent`) when a component in the project already uses it (a `ring-*` or `bg-accent` class), not merely because the phase 3 pair list names it: add it at the
shadcn default, measure it like any other, and name it as a default. A default you can name is better than an
invention you can't defend.

**Dark mode.** If a reference you kept has a dark theme, measure it (phase 1). If not,
derive: keep hue and chroma, invert lightness relationships rather than colors —
`--background` goes dark, `--foreground` light, and brand hue usually needs
slightly *higher* lightness and *lower* chroma to stay readable on dark. Derived
dark values are proposals; label them.

**Type.** Take the family, the scale ratio, and the weights actually used. The
family goes into `src/styles/fonts.ts` (phase 6), never into a component. If the
reference uses a font that needs a license the project doesn't have, say so and
propose the nearest available — do not silently substitute. A free (OFL) family
is kept as named; phase 6 self-hosts it.

**Spacing.** Look for the step (4px, 8px, or a 1.5 ratio). Record the step, not
the forty values it generates.

**Status and interaction values — measured, but outside the slots.** The shadcn
set has one status slot (`--destructive`); references usually answer more —
success/warning/info colors, a hover/pressed mechanism, an elevation ladder.
Do not force these into slots that don't exist, and do not add extension tokens
by default: keep them in the Sourced table, and let `inventory.md` (phase 7)
carry the rows as `missing` with the measured value in Notes (`partial` means part of it shipped in code). Add an extension
token (`--success`, …) only when the project already renders that state
somewhere. Otherwise the first screen that needs it inherits a *measured* value
instead of a guess — which is exactly what the coverage map is for.

## Converting to OKLCH

`shadcn init` writes OKLCH, and mixing hex into that block makes the palette
impossible to reason about — you can no longer tell two colors apart by reading
them. Convert, and **convert arithmetically**: estimating OKLCH from hex by eye
produces plausible, wrong numbers.

Write this once as `docs/design-system/to-oklch.js` and use it for every value:

```js
#!/usr/bin/env node
// hex → oklch(L C H) for shadcn token blocks.  node to-oklch.js "#3b5bdb"
// Ottosson's sRGB→Oklab transform; the same math browsers use for oklch().
const hex2rgb = (s) => {
  const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(s.trim());
  if (!m) throw new Error(`not a hex colour: ${s}`);
  const h = m[1].length === 3 ? m[1].replace(/./g, (c) => c + c) : m[1];
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
};
const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);

function oklch(hex) {
  const [r, g, b] = hex2rgb(hex).map(lin);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
  const A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
  const B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
  const C = Math.hypot(A, B);
  let H = C < 1e-4 ? 0 : (Math.atan2(B, A) * 180) / Math.PI; // achromatic: hue is noise
  if (H < 0) H += 360;
  return `oklch(${L.toFixed(4)} ${C.toFixed(4)} ${H.toFixed(2)})`;
}

const [, , ...args] = process.argv;
if (!args.length) { console.error('usage: node to-oklch.js "#rrggbb" [...]'); process.exit(2); }
for (const a of args) console.log(`${a}  →  ${oklch(a)}`);
```

Computed styles come back as `rgb(...)`, so convert those to hex first (or feed
the channels straight in — the math starts from 0–1 RGB either way).

## Phase 3 · Contrast — measured, never asserted

Reference sites fail WCAG AA more often than their design polish suggests, and a
palette imported with a failing pair ships an accessibility bug wearing a
designer's endorsement. This is the one output of this skill that can actively
harm users, so it gets arithmetic rather than judgment.

Ship `docs/design-system/contrast.js` (copy it from
`screen-creator-bootstrap/assets/template-design-system/contrast.js` if that
skill is installed — same script, and sharing it keeps the two docs comparable)
and run **every** pair the tokens imply:

```
foreground        on background
--foreground      --background        AA 4.5
--card-foreground --card              AA 4.5
--muted-foreground --background       AA 4.5   ← fails most often
--muted-foreground --muted            AA 4.5
--primary-foreground --primary        AA 4.5
--secondary-foreground --secondary    AA 4.5
--accent-foreground --accent          AA 4.5
--destructive     --background        AA 4.5 (as text) / 3.0 (as icon or border)
--ring            --background        AA 3.0   ← focus visibility, WCAG 2.4.7
--input           --background        AA 3.0   field border, WCAG 1.4.11
--border          --background        3.0 only if the border carries meaning
```

For a 3.0 threshold, always a non-text pair here, read the `AA large/focus`
verdict; the `AA body text` one that `contrast.js` also prints does not apply.

When a pair fails:

1. **Adjust lightness, keep hue and chroma** (`contrast.js` takes the `oklch(...)` value directly, so measure each step as written). The brand stays recognizable; the
   text becomes readable. Record the original and the adjusted value side by
   side — the delta is information, not an embarrassment. A translucent token
   (shadcn's dark `--input: oklch(1 0 0 / 15%)`) often has no lightness left to
   move; raise its alpha instead, and measure the value as written, which
   composites it over the background.
2. **If the user insists on the exact reference value** (a value the brand guide
   itself prints counts as insisting: the guide outranks the references), first adjust the side the guide did not pin (usually the `-foreground` label); when no label color passes either, keep the pinned value and record the
   measured ratio as a known failure in `migration.md`. Do not write "AA" next
   to a number that doesn't reach it.
3. **Never** fix contrast by changing the pairing rule (e.g. "we'll just not use
   muted text on muted backgrounds") without writing that rule down where
   `component-checker` can enforce it.

## Gate

- Every shadcn slot the project defines, and any slot this import added, has a
  value, or an explicit "left at default because the references don't answer it".
- Sourced and Proposed remain in separate tables, each sourced row citing its
  reference.
- Every pair above has a ratio from `contrast.js` — computed, with the command
  reproducible by the reader.
- Failures are fixed or recorded. None are passed through silently.
