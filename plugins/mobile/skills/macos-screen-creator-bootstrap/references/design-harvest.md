# Design harvest (macOS): writing down the design the Swift code already applies

Read this when discovery marks the applied design `harvestable` (checklist section 10). It turns what the
screens already render into an observed table and a migration backlog **inside the generated pair**, and
fills the **macOS coverage parts** of `docs/design-system/mobile/`, without editing a line of app code.

A project six months in has a design: the same blue on every primary button, the same 12pt card radius,
the same caption gray. It lives in `Color(red:)` literals and `.padding(13)` instead of a DesignSystem
target. Harvesting reads it off the code. **The values are facts; the names are a proposal.** Keeping
those apart is the whole discipline.

## Where the harvest goes, and where it never goes

The raw values (what the scans below find, and the backlog built from them) live in the pair they
describe:

| what | where |
|---|---|
| the token source in one line, and the observed values that cleared the bar | `macos-screen-creator` Appendix A "Design system and tokens" (`{{DESIGN_TOKEN_RULES}}`), dated, with the command that re-derives it |
| the backlog: each raw value, its files, what replaces it, its status | `macos-component-checker` Appendix A "Design backlog" (`{{DESIGN_BACKLOG}}`); the checker applies it at its Step 4 |
| defects (a failed contrast ratio, a colorset with no dark appearance) | the screen creator's Findings, and the backlog row's Status |

`docs/design-system/mobile/` and the web `docs/design-system/` are inputs when they exist: a brand color
there that matches a harvested value, or a `Spacing.x` / `Radius.x` name in the macOS column, is
evidence for the proposed name. The web folder is never written. The mobile folder is shared with the
Android and iOS apps, so ownership is by marker, not by folder; see "The shared folder: macOS coverage
parts" below.

| token source (Swift) | applied design `none` | applied design `harvestable` |
|---|---|---|
| `absent` | token line says so with the date; backlog "no raw values found (date, command)" | observed values in the token line; backlog rows from the harvest |
| `detected-thin` | point at the tokens; name the missing roles as backlog rows | observed values + backlog proposing the missing semantic layer; never edit the token source |
| `detected` | point at the tokens, one line | backlog only: raw values that should use an existing token, or deserve a new one |

## The shared folder: macOS coverage parts

The template marks every unfilled part with a **marker line** (`TODO(shared): ...`, `TODO(android): ...`,
`TODO(ios): ...` or `TODO(macos): ...`) at the top of the section or above the table whose column it owes.
This skill fills a part only while its `TODO(macos)` line is still there, then deletes that line. A part
whose marker is gone is filled: never overwrite it, propose a diff in the Brief instead.

- **macOS parts written here**: the `macOS` column of `components.md` (Role, Variants and macOS cells)
  and its macOS rows in "Promotion candidates" and "Known duplicates" (a row whose Platform is `macOS`);
  the `macOS` column of `inventory.md`; the macOS parts of `patterns.md` (the Screen states `macOS`
  column, the `### macOS` subsections under List, Detail and Form screen).
- **Never written here**: a `TODO(shared)` part, anything Android or iOS, all of `tokens.md` (its macOS
  value columns are `native-design-system-import`'s, and the raw-value harvest stays in the pair's
  Appendix A, so `Observed in code` has no macOS part), and `migration.md`.
- A `components.md` row is added only for a role the code already answers (snapshot section 4), never
  ahead of use. With no DesignSystem entry yet, the column's `TODO(macos)` line stays (a removed marker
  would say "filled" forever). The two lists below the table carry no marker, so on a re-run add a row
  only when no row names the same component; duplicates come from snapshot section 5.
- `patterns.md`: a part is filled from a screen that **is** that pattern (a List screen lists a
  collection, so a one-row status `List` is none): its path, the sidebar case it sits under, `List` or
  `Table`, how loading and errors are gated, the empty state, the toolbar refresh and its shortcut. No
  such screen: the marker stays. A part the screen only partly answers: fill what it shows, keep the
  `TODO(macos)` line and rewrite it to name what remains (`TODO(macos): empty and failed states; no
  screen shows them yet`).

**Seeding.** If `docs/design-system/mobile/` does not exist, copy the template folder
`../native-design-system-import/assets/template-design-system/` (sibling skill in this plugin, path
relative to this skill's directory) verbatim, `contrast.js` included, then fill only macOS parts. If that
template is missing, write nothing under `docs/` (do not invent its shape) and say so in the Brief. If the
folder exists, never copy over it; fill macOS parts that still hold `TODO(macos)`.

**Docs from before the macOS column.** A folder seeded from an older template has no `macOS` column and
no `TODO(macos)` line in `components.md`, `inventory.md` or `patterns.md`. Treat each such table as still
holding its marker: add the column (header, separator and one cell per row, right after the iOS column)
or the `### macOS` subsection (after `### iOS`), fill it, and change no existing cell, row or line;
anything that would is a proposed diff. `tokens.md` is left to the import, column or not.

## The scans

Run from the repo root with `MAC=<macOS root>`. Every scan counts **files, not occurrences**: eleven uses
inside one view is one decision made once; two files sharing a value is a shared decision, which is what
a token is for. Each scan dedupes per file before tallying, and excludes tests, `.build/`, and the
DesignSystem sources (a token declaration is not a use).

```bash
MAC=apps/desktop/macos
src() { find "$MAC" -name '*.swift' -not -path '*/.build/*' -not -path '*Tests/*' -not -path '*/Tests/*' \
          -not -path '*/Sources/DesignSystem/*' -not -name Package.swift; }
```

**Colors**, normalised to `#RRGGBB` uppercase (`#AARRGGBB` when an opacity or alpha is given), so
`Color(red: 0.95, ...)`, `37/255` forms and hex inits written different ways count as one value:

```bash
src | while read -r f; do
  grep -oE '(NS)?Color\((\.sRGB, )?red:[^)]*\)|Color\(hex:[[:space:]]*("[^"]+"|0x[0-9A-Fa-f]+)[^)]*\)|#colorLiteral\([^)]*\)' "$f" \
  | awk '{ s = $0; a = ""
      if (match(s, /(opacity|alpha):[[:space:]]*[0-9.]+/)) { v = substr(s, RSTART, RLENGTH); sub(/^[a-z]+:[[:space:]]*/, "", v); if (v + 0 < 1) a = sprintf("%02X", int(v * 255 + 0.5)) }
      if (match(s, /("#?|0x)[0-9A-Fa-f]{6}/)) { h = toupper(substr(s, RSTART, RLENGTH)); sub(/^("#?|0X)/, "", h); print "#" a h; next }
      n = 0; while (match(s, /(red|green|blue):[[:space:]]*[0-9.]+([[:space:]]*\/[[:space:]]*[0-9.]+)?/)) {
        v = substr(s, RSTART, RLENGTH); s = substr(s, RSTART + RLENGTH); sub(/^[a-z]+:[[:space:]]*/, "", v)
        if (v ~ /\//) { split(v, q, "/"); v = q[1] / q[2] }; c[++n] = int(v * 255 + 0.5) }
      if (n == 3) printf "#%s%02X%02X%02X\n", a, c[1], c[2], c[3]; else print $0 }' | sort -u
done | sort | uniq -c | sort -rn | head -40
```

**Named system colors used as brand** (`.foregroundStyle(.blue)` on every primary action is a brand color
wearing a system name; `.primary` is semantic and does not count, and `.secondary` on body text is a
contrast finding, not a brand color):

```bash
src | while read -r f; do
  grep -oE '\.(foregroundStyle|foregroundColor|background|tint|fill)\((Color)?\.(red|orange|yellow|green|mint|teal|cyan|blue|indigo|purple|pink|brown|gray|black|white)' "$f" \
  | sed -E 's/.*\.//' | sort -u
done | sort | uniq -c | sort -rn
```

**Spacing, radius, type size**:

```bash
src | while read -r f; do
  grep -oE '\.padding\(([.a-zA-Z, ]*,[[:space:]]*)?[0-9.]+\)|spacing:[[:space:]]*[0-9.]+|cornerRadius:[[:space:]]*[0-9.]+|\.system\(size:[[:space:]]*[0-9.]+[^)]*\)' "$f" \
  | sed -E 's/\.padding\([.a-zA-Z, ]*,[[:space:]]*/.padding(/' | sort -u
done | sort | uniq -c | sort -rn | head -40
```

**Repeated modifier chains**: three consecutive modifier lines copied across files are an unextracted
component, a style, or an unnamed token, usually all three:

```bash
src | while read -r f; do
  awk '{ sub(/^[[:space:]]+/, "") }
       /^\./ { r[++n] = $0; if (n >= 3) print r[n-2] " " r[n-1] " " r[n]; next } { n = 0 }' "$f" | sort -u
done | sort | uniq -c | sort -rn | awk '$1 >= 2' | head -20
```

It sees only literal, line-per-modifier chains, so it under-reports and never over-reports: a hit is
real, a miss proves nothing. The snapshot's "same view name in 2+ targets" list finds the same thing
from the other side.

**Variant vocabulary, before naming anything**:

```bash
grep -rhoE 'enum[[:space:]]+[A-Za-z]*(Variant|Style|Tone|Kind|Emphasis|Size)[^{]*\{|case[[:space:]]+(primary|secondary|tertiary|destructive|danger|warning|success|info|neutral|ghost|plain)([,[:space:]]|$)|(variant|style|tone|kind|role):[[:space:]]*\.[a-z]+' \
  "$MAC" --include='*.swift' | sort | uniq -c | sort -rn | head -30
```

If the code says `.danger`, the token is `Color.dsDanger`, not `dsError`: harvesting writes down the
vocabulary the team already speaks; renaming it is redesigning. If this comes back thin, read one view
before believing it.

## What clears the bar

**A raw value in two or more files is a de facto token. In one file it is that file's business** and is
listed as a one-off, neither promoted nor dropped. Raw means a literal (`Color(red:)`, `13`,
`.system(size: 15)`); `Color.dsPrimary` in four files is the token system working and has nothing to
propose. Spacing on the 4pt grid with no Spacing token yet is still a value worth a name once two files
share it. Obvious non-design values (a `0` inset, a `1` hairline) are noise; say which convention you took.

## Observed vs proposed, structurally apart

- **Observed** (the screen creator's token line): each value that cleared the bar, its file count and
  one call site, dated, with the command that re-derives it. A measurement, stale later: write it against
  the snapshot's section 8 raw-color listing so the expiry is checkable.
- **Proposed** (the backlog's `Replace with` column): the name you suggest followed by `(proposed)`, or
  an existing token when the code already defines one for that role. Names are confirmed at B2; a token
  set the team did not choose is one they work around.

## Contrast: measured, never estimated, in both appearances

A hardcoded color has **no dark appearance**: the same value renders on the light window background and
on the dark one. On macOS 26.6 the window background measures `#FFFFFF` in the light appearance and
`#1E1E1E` in the dark one (`NSColor.windowBackgroundColor`, read through AppKit on 2026-10-19). So a
proposed text color is measured against both:

```bash
node <contrast.js> "#6B7280" "#FFFFFF"     # light window background
node <contrast.js> "#6B7280" "#1E1E1E"     # dark window background
```

`<contrast.js>` is `docs/design-system/mobile/contrast.js` when that folder exists,
otherwise the template's copy at `../native-design-system-import/assets/template-design-system/contrast.js`
(sibling skill, path relative to this skill's directory). No `node`: state no ratio at all and say so.

A **system named color** (`.green`, `.red`) does adapt: its dark variant is a different value. Measure it
by reading the color through AppKit in each appearance (`NSAppearance(named: .darkAqua)` with
`performAsCurrentDrawingAppearance`, then `usingColorSpace(.sRGB)`, compositing any alpha over the
window background) or by sampling a dark render, and say which on the line. Never reuse the light hex for
the dark side. Measured values to start from (macOS 26.6, default blue accent): `secondaryLabelColor`
`#808080` on `#FFFFFF` = 3.95:1 and `#9A9A9A` on `#1E1E1E` = 5.92:1; system red `#FF383C` on `#FFFFFF` =
3.57:1; system green `#34C759` on `#FFFFFF` = 2.22:1; accent `#007AFF` on `#FFFFFF` = 4.02:1 and on
`#1E1E1E` = 4.15:1.

| the harvest could not fill a token because | the decision is | do |
|---|---|---|
| a value **is** on screen and fails (body text under 4.5:1, or illegible in dark mode) | replacing a bad value: a concrete before and after | **ask at B2** |
| there is **no value** to replace (the code speaks `.danger` but nothing renders it) | inventing a value: designing, not fixing | leave the cell empty with a note ("no value in code yet"); the first real surface decides |

Build the question with measured options, never adjectives:

> `#9CA3AF` is caption text in 3 files: 2.54:1 on `#FFFFFF` (fails AA) and 6.57:1 on `#1E1E1E`. What
> should the caption color be?
> 1. `#6B7280` light / `#9CA3AF` dark as an asset-catalog color: 4.83:1 on `#FFFFFF`, 6.57:1 on `#1E1E1E`. New, not harvested. *(recommended)*
> 2. `.primary` (system semantic, passes everywhere) and give up the caption's lighter weight.
> 3. Leave it unset: record it as an `open` backlog row and hand it to a designer.
>
> `.secondary` is not an option: `secondaryLabelColor` composites to `#808080` on `#FFFFFF` = 3.95:1,
> which fails body text, and Mac body text is 13pt.

**Option 3 is mandatory and never dropped.** When the code already defines a token for that role that
passes on both sides (a design-system import's `Color.dsError`, `Color.dsSuccess`), it is offered as
option 1, and in a **non-interactive** run it is the answer: the backlog row names it in `Replace with`,
and no new color is chosen. Only when no such token exists is option 3 the non-interactive answer, not
option 1: a color the team has to live with is not a default to take alone. Record it as deferred in the
Brief. A declined option is recorded as declined so the next audit does not re-propose it.

## The backlog, and who applies it

The checker's "Design backlog" is `| Raw value | Files | Replace with | Status |`, one row per value
(repeated modifier chains included, `Replace with` naming the style or component they should become).
Status is one of `open`, `one-off`, `applied`, `won't fix`: the bootstrap writes `open` for a proposal
(with `(proposed)` after a token name that does not exist yet) and `one-off` for a value in one file;
`applied` and `won't fix` are the checker's, at Step 4. A failed contrast ratio goes in Status after the
word, with both colors and the ratio on the line. The bootstrap writes the backlog and never applies it.

| Raw value | Files | Replace with | Status |
|---|---|---|---|
| `#F2F5FA` (`Color(red: 0.95, green: 0.96, blue: 0.98)`) | 2 (`SummaryCard.swift:17`, +1) | `Color.dsSurfaceSecondary` (proposed) | open; no dark appearance today |
| `#2663EB` (`Color(red: 0.15, green: 0.39, blue: 0.92)`) | 1 (`PrimaryButton.swift:14`) | | one-off |
| `.padding(13)` | 2 | `Spacing.m` (12) (proposed) | open; off the 4pt grid |
| `.padding(13) .background(Color(red: ...)) .clipShape(RoundedRectangle(cornerRadius: 12))` | 2 | a `DSCard` component (proposed) | open; the duplicated `SummaryCard` |

## Seeding the coverage inventory (macOS column)

`inventory.md` lists every element a mature mobile design system answers, one status per platform
column (`filled` / `partial` / `missing` / `N/A`), seeded `missing` with a `TODO(macos)` line saying the
initial macOS statuses are not set. While that line is there, set the macOS cells from evidence, then
delete it. The template's own rule for component rows applies: a cell is `filled` only when its variants
and states are real **and** `components.md` names it as the answer for that role; a stock SwiftUI control
used as is (`ProgressView`, `ContentUnavailableView`, `Table`) counts as `filled` only once
`components.md` names it, so without that row it stays `missing` or `partial` with a note: the
snapshot's section 4 for components (a `DSPrimaryButtonStyle` with a pressed state makes the primary
button `filled`; one ignoring `isEnabled` is `partial`), the harvest and the token source for token rows,
`N/A` only where a Mac never needs the element (pull to refresh, the touch target) with the
reason in Notes prefixed `macOS:`, `missing` for everything unproven. Nothing is built to fill a row, and
an optimistic `filled` is the worst seed: it cancels the reuse-versus-build decision the row exists for.

## What a harvest must not do

- Edit app code. Not one literal.
- Invent a palette. No success color in the code means no success token.
- Overwrite a token source, a filled part, a shared part, or anything Android or iOS.
- Write `tokens.md`, `migration.md` or the web `docs/design-system/`.
- Report proposed names as observed convention.
