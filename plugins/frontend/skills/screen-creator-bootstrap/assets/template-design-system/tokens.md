# Design Tokens

<!-- Seeded by screen-creator-bootstrap. Fill every table from values the code ACTUALLY uses — the
     harvest scan, the representative screen, the global stylesheet. Keep the two halves of this file
     apart: "Observed" is measurement, everything below it is proposal. An invented palette is worse
     than a `TODO`, because the first real use should get to decide. Delete this comment once filled. -->

Where these are defined in code: `<path to the global stylesheet / theme block, or "nowhere yet — the
values below live inline in the screens">`

**Rule:** screens reference **semantic** names. Only this file (and the stylesheet it documents)
references primitives. That split is what lets a rebrand touch one file instead of every screen.

## Observed — what the code uses today

<!-- Harvested, not chosen. Keep this table separate from the proposals below: mixing them reads six
     weeks later as though the tokens exist. Drop this section only if the project had no applied
     design to harvest. -->

Measured `<date>` by the harvest scan — **re-run it rather than trusting this table**, the same way you
would re-run the component snapshot:

```bash
# Counts FILES, not occurrences, and normalises 3-digit hexes — the same pipeline the harvest ran.
# A plain `grep -rho … | uniq -c` counts occurrences and reports #fff and #ffffff separately, which
# inflates one busy component into a project-wide convention and cannot reproduce the Files column.
find <src> -type f \( -name '*.tsx' -o -name '*.ts' -o -name '*.css' -o -name '*.scss' \) \
     -not -path '*/node_modules/*' | while read -r f; do
  grep -hoE '#[0-9a-fA-F]{3}\b|#[0-9a-fA-F]{6}\b|rgba?\([^)]*\)|hsla?\([^)]*\)' "$f" \
    | tr 'A-F' 'a-f' | sed -E 's/^#(.)(.)(.)$/#\1\1\2\2\3\3/' | sort -u
done | sort | uniq -c | sort -rn | head -40
```

| Value | Files | One call site | Reads as |
|-------|-------|---------------|----------|
| | | | |

Values used in only **one** file are one-offs, not tokens — list them in `migration.md`, not here.

---

Everything below is **proposed**: names suggested from the observed values and approved at bootstrap.
Nothing here exists in code until `migration.md` is applied.

## Color

| Semantic token | Primitive | Used for |
|----------------|-----------|----------|
| `--color-primary` | | primary actions, active nav |
| `--color-surface` | | page and card backgrounds |
| `--color-border` | | dividers, input borders |
| `--color-text` / `--color-text-muted` | | body / secondary text |
| `--color-danger` | | destructive actions, error text |
| `--color-success` | | confirmations |
| `--color-warning` | | non-blocking warnings |

### Contrast

WCAG AA is 4.5:1 for body text, 3:1 for large text and focus indicators. A token that fails contrast
fails on every screen at once, so measure before adding one — **do not estimate the ratio.** Run:

```
node docs/design-system/contrast.js "#616e7c" "#ffffff"
```

Record the measured pairs below. Every number here must have come from that command; a ratio nobody
computed is worse than no ratio, because it reads as verified and gets quoted.

| Pair | Ratio | AA body text |
|------|-------|--------------|
| | | |

## Spacing

| Token | Value | Used for |
|-------|-------|----------|
| `--space-1` … | | the scale the layouts actually step through |

Leave this empty rather than invent a scale: `screen-creator` falls back to the 4px scale in its
`assets/ui-defaults.md` until the first real screen fills it.

## Radius, border, elevation

| Token | Value | Used for |
|-------|-------|----------|

## Typography

| Token | Size / weight / line-height | Used for |
|-------|-----------------------------|----------|
| `--text-heading-1` | | one per screen |
| `--text-body` | | |

## Breakpoints

| Token | Min width | Notes |
|-------|-----------|-------|

Strategy: <mobile-first | desktop-first> — state which, because unstated it gets re-decided per screen.

## Theme / dark mode

How the theme is switched, and which tokens change: …

## Raw values still hardcoded

**The backlog lives in [`migration.md`](migration.md), not here.** Keeping a second copy in this file
gives one list two refresh paths, which is how a document ends up authoritative-looking and wrong — the
same reason `components.md` defers the inventory to the snapshot. `component-checker` works the backlog
down as it applies fixes; if the two disagree, `migration.md` is the live one.
