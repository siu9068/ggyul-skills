# Design harvest (iOS): writing down the design the Swift code already applies

Read this when discovery marks the applied design `harvestable` (checklist section 9). It turns what the
screens already render into the **iOS sections** of `docs/design-system/mobile/` plus an iOS migration
backlog, without editing a line of app code.

A project six months in has a design: the same blue on every primary button, the same 12pt card radius,
the same caption gray. It lives in `Color(red:)` literals and `.padding(13)` instead of a DesignSystem
target. Harvesting reads it off the code. **The values are facts; the names are a proposal.** Keeping
those apart is the whole discipline.

## Two axes, and the shared folder

| token source (Swift) | applied design `none` | applied design `harvestable` |
|---|---|---|
| `absent` | seed the folder if missing; iOS sections say "none observed" with the date | seed if missing; fill the iOS observed table and the iOS backlog from the harvest |
| `detected-thin` | point Appendix A at the tokens; name the missing roles in the iOS backlog | iOS observed table + backlog proposing the missing semantic layer; never edit the token source |
| `detected` | point at the tokens, one line | iOS backlog only: raw values that should use an existing token, or deserve a new one |

`docs/design-system/mobile/` is **shared with Android**, so ownership is by marker, not by folder:

- The template marks every unfilled part with a **marker line**: `TODO(shared): ...`, `TODO(android): ...`,
  `TODO(ios): ...` or `TODO(macos): ...`, placed at the top of the section or above the table whose column it owes. This
  skill fills a part only while its `TODO(ios)` line is still there, then deletes that line. A part whose
  marker is gone is filled: never overwrite it, propose a diff in the Brief instead.
- **iOS-owned parts**: `tokens.md` `### iOS` under "Observed in code"; the `SwiftUI` column of Color,
  Spacing and Radius, the `iOS text style` column of Typography, the `iOS` column of Elevation;
  the `iOS` column of `components.md` and its iOS rows in "Promotion candidates" and "Known
  duplicates" (a row whose Platform is iOS); the `iOS` column of `inventory.md`; the iOS parts of
  `patterns.md` (screen states, list, detail, form: the reference screen and its idioms);
  `migration.md` `## iOS`.
- **Never written here**: a `TODO(shared)` part (Sourced, Light / Dark / Origin / Used for, Value,
  Contrast, Platform boundary, Import decisions), anything Android, and the `macOS` columns with their
  `TODO(macos)` lines and `### macOS` parts (the import's and the macOS screen skills', even where the
  SwiftUI symbol is the same).
- A platform column is filled only on rows that already exist and only with tokens the code actually
  defines. When the code defines none, the column's `TODO(ios)` line stays for the import or the first
  screen that creates a token. Proposed names go to the backlog, never into the shared tables.

**Seeding.** If `docs/design-system/mobile/` does not exist, copy the template folder
`../native-design-system-import/assets/template-design-system/` (sibling skill in this plugin, path
relative to this skill's directory) verbatim, `contrast.js` included, then fill only iOS-owned parts.
If that template is missing, write nothing under `docs/` (do not invent its shape) and say so in the
Brief. If the folder exists, never copy over it; fill iOS-owned parts that still hold `TODO(ios)`.

The web folder `docs/design-system/` is never touched. If it exists it is an input: a web brand color
that matches a harvested value is evidence for the proposed name.

## The scans

Run from the repo root with `IOS=<ios root>`. Every scan counts **files, not occurrences**: eleven uses
inside one view is one decision made once; two files sharing a value is a shared decision, which is what
a token is for. Each scan dedupes per file before tallying, and excludes tests, `.build/`, and the
DesignSystem sources (a token declaration is not a use).

```bash
IOS=apps/mobile/ios
src() { find "$IOS" -name '*.swift' -not -path '*/.build/*' -not -path '*Tests/*' -not -path '*/Tests/*' \
          -not -path '*/Sources/DesignSystem/*' -not -name Package.swift; }
```

**Colors**, normalised to `#RRGGBB` uppercase (`#AARRGGBB` when an opacity or alpha is given, so a
translucent color never merges with its opaque twin), so `Color(red: 0.95, ...)`, `37/255` forms and
hex inits written different ways count as one value:

```bash
src | while read -r f; do
  grep -oE '(UI)?Color\((\.sRGB, )?red:[^)]*\)|Color\(hex:[[:space:]]*("[^"]+"|0x[0-9A-Fa-f]+)[^)]*\)|#colorLiteral\([^)]*\)' "$f" \
  | awk '{ s = $0; a = ""
      if (match(s, /(opacity|alpha):[[:space:]]*[0-9.]+/)) { v = substr(s, RSTART, RLENGTH); sub(/^[a-z]+:[[:space:]]*/, "", v); if (v + 0 < 1) a = sprintf("%02X", int(v * 255 + 0.5)) }
      if (match(s, /("#?|0x)[0-9A-Fa-f]{6}/)) { h = toupper(substr(s, RSTART, RLENGTH)); sub(/^("#?|0X)/, "", h); print "#" a h; next }
      n = 0; while (match(s, /(red|green|blue):[[:space:]]*[0-9.]+([[:space:]]*\/[[:space:]]*[0-9.]+)?/)) {
        v = substr(s, RSTART, RLENGTH); s = substr(s, RSTART + RLENGTH); sub(/^[a-z]+:[[:space:]]*/, "", v)
        if (v ~ /\//) { split(v, q, "/"); v = q[1] / q[2] }; c[++n] = int(v * 255 + 0.5) }
      if (n == 3) printf "#%s%02X%02X%02X\n", a, c[1], c[2], c[3]; else print $0 }' | sort -u
done | sort | uniq -c | sort -rn | head -40
```

**Named system colors used as brand** (`.foregroundStyle(.blue)` on every primary action is a brand
color wearing a system name; `.primary` is semantic and does not count, and `.secondary` on body text
is a contrast finding, not a brand color):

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
  "$IOS" --include='*.swift' | sort | uniq -c | sort -rn | head -30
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

- **Observed** (`tokens.md` `### iOS`): `| value | files | one call site | reads as |`, one row per
  value that cleared the bar, dated, with the command that re-derives it. A measurement, stale later.
- **Proposed** (`migration.md` `## iOS`, `Replace with` column): the name you suggest followed by
  `(proposed)`, or an existing token when the code already defines one for that role.
  Names are confirmed at B2; a token set the team did not choose is one they work around.

## Contrast: measured, never estimated, in both appearances

A hardcoded iOS color has **no dark appearance**: the same value renders on a light background and on a
dark one. So a proposed text color is measured against both:

```bash
node <contrast.js> "#6B7280" "#FFFFFF"     # light: systemBackground
node <contrast.js> "#6B7280" "#000000"     # dark: systemBackground in dark mode
```

`<contrast.js>` is `docs/design-system/mobile/contrast.js` once the folder exists, otherwise the
template's copy at `../native-design-system-import/assets/template-design-system/contrast.js`. No `node`:
state no ratio at all and say so.

A **system named color** (`.green`, `.red`) does adapt: its dark variant is a different value. Measure
the dark side with either the value Apple publishes for the dark appearance (the Human Interface
Guidelines color table for the SDK in use) or a pixel sampled from a dark-mode render of the view, and say
which on the line (`dark: published value` or `dark: sampled from a render`). Never reuse the light hex
for the dark side.

| the harvest could not fill a token because | the decision is | do |
|---|---|---|
| a value **is** on screen and fails (body text under 4.5:1, or illegible in dark mode) | replacing a bad value: a concrete before and after | **ask at B2** |
| there is **no value** to replace (the code speaks `.danger` but nothing renders it) | inventing a value: designing, not fixing | leave the cell empty with a note ("no value in code yet"); the first real surface decides |

Build the question with measured options, never adjectives:

> `#9CA3AF` is caption text in 3 files: 2.54:1 on `#FFFFFF` (fails AA) and 8.27:1 on `#000000`. What
> should the caption color be?
> 1. `#6B7280` light / `#9CA3AF` dark as an asset-catalog color: 4.83:1 on `#FFFFFF`, 8.27:1 on `#000000`. New, not harvested. *(recommended)*
> 2. `.primary` (system semantic, passes everywhere) and give up the caption's lighter weight.
> 3. Leave it unset: record the finding in `migration.md` `## iOS` and hand it to a designer.
>
> `.secondary` is not an option: `secondaryLabel` composites to `#8A8A8E` on `#FFFFFF` = 3.44:1, which
> fails body text too (measured by native-design-system-import).

**Option 3 is mandatory and never dropped.** When the code already defines a token for that role that
passes on both sides (a design-system import's `Color.dsError`, `Color.dsSuccess`, `Color.dsWarning`), it
is offered as option 1, and in a **non-interactive** run it is the answer: the backlog row names it in
`Replace with`, and no new color is chosen. Only when no such token exists is option 3 the non-interactive
answer, not option 1: a color the team has to live with is not a default to take alone. Record it as
deferred in the Brief. A
declined option is recorded as declined so the next audit does not re-propose it. A system semantic color is offered only where it measures as
passing (`.primary`); `.secondary` and system red do not, at body size.

## The backlog, and who applies it

`migration.md` `## iOS` is the backlog: `| Raw value | Files | Replace with | Status |`, one row per
value (repeated modifier chains included, `Replace with` naming the style or component they should
become). Status takes the vocabulary the seeded `migration.md` defines above its sections (the template's
four: `open`, `one-off`, `applied`, `won't fix`; read the file, it wins over this list). The bootstrap
writes `open` for a proposal (with `(proposed)` after a token name that does not exist yet) and `one-off`
for a value in one file; `applied` and `won't fix` are the checker's, at Step 4. A failed contrast ratio
goes in Status after the word, with both colors and the ratio on the line, the only kind of row that
records a defect. The file's header names who applies it:
**`ios-component-checker`, at its Step 4, under user approval.** The bootstrap writes the backlog and
never applies it.

| Raw value | Files | Replace with | Status |
|---|---|---|---|
| `#F2F5FA` (`Color(red: 0.95, green: 0.96, blue: 0.98)`) | 2 (`SummaryCard.swift:17`, +1) | `Color.dsSurfaceSecondary` (proposed) | open; no dark appearance today |
| `#2663EB` (`Color(red: 0.15, green: 0.39, blue: 0.92)`) | 1 (`PrimaryButton.swift:14`) | | one-off |
| `.padding(13)` | 2 | `Spacing.m` (12) (proposed) | open; off the 4pt grid |
| `.padding(13) .background(Color(red: ...)) .clipShape(RoundedRectangle(cornerRadius: 12))` | 2 | a `DSCard` component (proposed) | open; the duplicated `SummaryCard` |

## Seeding the coverage inventory (iOS column)

`inventory.md` lists every element a mature mobile design system answers, one status per platform
column (`filled` / `partial` / `missing` / `N/A`), seeded `missing` with a `TODO(ios)` line saying the
initial iOS statuses are not set. While that line is there, set the iOS cells from evidence, then delete
it. The template's own rule for component rows applies: a cell is `filled` only when its variants and
states are real **and** `components.md` names it as the answer for that role; a stock SwiftUI control
used as is (`ProgressView`, `ContentUnavailableView`) counts as `filled` only once `components.md` names
it, so without that row it stays `missing` or `partial` with a note: the snapshot's section 4 for components (a `DSPrimaryButtonStyle` with a pressed state makes
the primary button `filled`; one ignoring `isEnabled` is `partial`), the harvest for token
rows, `missing` for everything unproven. Nothing is built to fill a row, and an optimistic `filled` is
the worst seed: it cancels the reuse-versus-build decision the row exists for.

## What a harvest must not do

- Edit app code. Not one literal.
- Invent a palette. No success color in the code means no success token.
- Overwrite a token source, a filled section, a shared section, or anything Android.
- Report proposed names as observed convention.
