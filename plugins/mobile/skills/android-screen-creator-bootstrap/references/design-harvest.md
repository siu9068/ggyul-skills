# Design harvest (Android): writing down the design the code already applies

Read this when discovery marks the applied design `harvestable`. It turns values the Compose code already
renders into the Android parts of `docs/design-system/mobile/` plus a migration backlog, without editing a
line of application code.

## Why

"Does this app have a design system?" is usually answered by looking for a theme, and the answer is
usually wrong. An app a few screens old has a design: the same blue on every accent, the same 12dp card
corner, the same gray caption. It lives in `Color(0xFF...)` literals inside the screens instead of in
`ui/theme/`. Writing that down is the job. **The values are facts; the names are a proposal.** Keeping
them apart is the whole discipline.

## Two axes, and the shared folder

| | applied design `none` | applied design `harvestable` |
|---|---|---|
| token source `absent` (bare `MaterialTheme`) | seed the folder if missing; Android sections record "nothing cleared the bar" | seed if missing; Android sections filled from the harvest |
| token source `detected-thin` | seed if missing; record which roles the theme leaves at Material defaults | seed if missing; backlog proposes the semantic roles the theme lacks; never edit the theme |
| token source `detected` | do not create a missing folder (an existing one gets its `TODO(android)` parts filled, as in every cell); Appendix A points at the theme | seed if missing; backlog maps raw values to the **existing** tokens |

**The folder is shared with iOS and with `native-design-system-import`**, so the never-overwrite rule
works per part, through marker lines. The template (copied, never referenced, from
`../native-design-system-import/assets/template-design-system/` relative to this skill) puts a line
starting `TODO(android):`, `TODO(ios):`, `TODO(macos):` or `TODO(shared):` in every part still owed, saying what the part
is. A part whose marker line is gone is filled. This bootstrap:

- **fills only parts whose marker line starts `TODO(android)`**, from evidence, then deletes that marker
  line. A part only partly backed by evidence is filled that far and keeps its marker line, rewritten to
  name what remains (`TODO(android): empty and error rows, no screen renders them yet.`), so the next writer
  knows the part is still owed. In the template those are: `tokens.md` "Observed in code" `### Android`; the Compose column of the
  shared tables (Color, Typography, Spacing, Radius and shape, Elevation), filled only where the row
  exists and the theme code already defines the expression, otherwise the marker stays for the import;
  `migration.md` `## Android`; `inventory.md`'s initial Android statuses (every Android cell set from
  evidence, `missing` where unproven); `components.md`'s Android column; the Android lines of
  `patterns.md` (reference screen path, list container, loading and error gating, input handling),
  from the representative screen;
- **may append** rows to `components.md` (a role with its Android composable, the iOS cell left empty),
  and rows with Platform `Android` to its "Promotion candidates" and "Known duplicates" tables, which
  carry no marker because each row names its platform;
- **never writes** a `TODO(shared)`, `TODO(ios)` or `TODO(macos)` part, an iOS or macOS cell, or a part whose marker is already
  gone. A change it would make to a filled part goes in the Brief as a proposed diff;
- **creates the folder** (every template file, `contrast.js` included) only when the matrix above says so
  and the folder does not exist. Creating is not overwriting.

Shared rows the harvest would propose (a color role, a spacing step) are listed in the Brief as input for
`native-design-system-import`, which owns shared sections. If the template folder is missing (the mobile
plugin is incomplete), write no docs at all: put the observed table into Appendix A "Design system &
tokens" as a dated measurement and say so in the Brief.

Colors are written `#RRGGBB` uppercase (`#AARRGGBB` only when alpha is not FF). 1 dp = 1 web px = 1 pt;
text sizes in sp.

## The scan

Mechanical on purpose: reading stays narrow, a frequency scan costs one command. **Every scan counts
files, not occurrences:** eleven uses inside one composable is one decision; two files sharing a value is
a shared decision.

**Colors, dimensions, shapes, text sizes:** the dry-run snapshot's §8 already ran them with the same
pipeline the generated snapshot uses, so the backlog and the later drift baseline agree. Read §8 rather
than re-scanning. Named constants it does not count:

```bash
find <ANDROID_ROOT> -name '*.kt' -not -path '*/build/*' -not -path '*/src/test*' | while read -r f; do
  grep -oE 'Color\.(Red|Blue|Green|Black|White|Gray|Grey|Yellow|Cyan|Magenta|DarkGray|LightGray)\b' "$f" | sort -u
done | sort | uniq -c | sort -rn
```

**Repeated modifier chains:** a chain copied between files is an unextracted composable or an unnamed
token, usually both. This joins multi-line chains per file and counts files sharing one:

```bash
find <ANDROID_ROOT> -name '*.kt' -not -path '*/build/*' -not -path '*/src/test*' | while read -r f; do
  awk '{ t = $0; sub(/^[ \t]+/, "", t) }
       t ~ /^\.[a-z][A-Za-z]*\(/ { c = c t; next }
       { if (c ~ /\)\.[a-z]/) print c; c = "" }' "$f" | sort -u
done | sort | uniq -c | sort -rn | awk '$1 >= 2' | head -20
```

It sees only chains written one call per line, and a reordered chain reads as a different one: it
under-reports, never over-reports.

**Variant vocabulary, before naming anything:**

```bash
grep -rhoE 'enum class [A-Z][A-Za-z]*|(variant|tone|kind|emphasis|style|intent)[[:space:]]*:[[:space:]]*[A-Z][A-Za-z]*' \
  <ANDROID_ROOT> --include='*.kt' | sort | uniq -c | sort -rn
```

If the code says `Tone.Danger`, the token is `danger`; renaming it `error` because it reads better is
redesigning, not harvesting. An empty result and a project with no vocabulary look identical: read one
component before believing it.

## What clears the bar

A **raw** value in **two or more files** is a de facto token; in one file it is that file's business and
goes in the backlog as a one-off. Raw means a literal: `Color(0xFF1E88E5)`, `RoundedCornerShape(12.dp)`,
`fontSize = 15.sp`. `MaterialTheme.colorScheme.primary` in four files is the token system working and is
never harvested.

Spacing is the exception, and its rule has one definition: the `TAILOR` header of
`assets/template/scripts/scan-drift.sh` (multiples of `DP_GRID`, 4dp, plus the `DP_HAIRLINE` values 0, 1 and
2dp, while the theme has no spacing tokens). With no spacing tokens, values the scan allows are the
project's spacing scale in use: record which steps appear (that is the observed scale) but do not list them
as drift. Values it reports as `raw-dp` (`13.dp`, `6.dp`) are backlog rows. Hairlines are noise. Appendix A
points at the script for the rule instead of restating the list.

## Observed vs proposed

- **Observed** goes in `tokens.md` `### Android`: value, files, one call site (`file:line`), what it reads
  as (accent, caption text, card surface). Date it and name the command that re-derives it (the
  snapshot's §8).
- **Proposed** goes in `migration.md` `## Android`, column "Replace with": the Compose expression the raw
  value should become, marked as a proposal approved at B2. Prefer an existing role:
  `MaterialTheme.colorScheme.primary` when the value plays the primary role, `MaterialTheme.shapes.medium`
  for the common card corner. Name a new token only when no role fits, and say it is new. An extra color
  role (`AppTheme.extendedColors.success`) is proposed only when the code renders that state; if the theme
  has no `extendedColors` yet, adding it is a theme change for `native-design-system-import`, not
  something to point builders at.

Never write a proposed name as if it existed. The names are shown at B2 as a mapping (`#1E88E5` in 2
files : `MaterialTheme.colorScheme.primary`) so the user can rename.

## Contrast is measured, never estimated

Any harvested color used for text or for a meaningful icon gets a measured ratio against the surface it
sits on: the theme's surface, or for a bare `MaterialTheme` the M3 baseline light surface `#FEF7FF` (and
`#FFFFFF` where the code paints white). Use `node docs/design-system/mobile/contrast.js` once the folder
exists; before B3, the template's copy at
`../native-design-system-import/assets/template-design-system/contrast.js`. A ratio always names both
colors on the same line (`#9E9E9E` on `#FEF7FF` = 2.55:1), or nobody can re-check it.

### A failing color with live call sites is a question, not a TODO

| the harvest could not fill a token because | the decision is | do |
|---|---|---|
| a value is on screen and wrong (fails contrast while rendering text) | a replacement: a concrete before and after | **ask at B2** |
| there is no value at all (a `Tone.Danger` nothing renders) | an invention: designing | leave it out of the backlog's proposals and say so in the Brief; the first real screen decides |

Build the question from **measured** options, the project's own palette first (with a bare
`MaterialTheme`, that is the M3 baseline scheme):

> `#9E9E9E` is caption text in 2 files and measures 2.55:1 on `#FEF7FF` (fails AA). What should it become?
> 1. `MaterialTheme.colorScheme.onSurfaceVariant` (`#49454F` on `#FEF7FF` = 8.88:1). Already in the
>    theme, so nothing new is introduced. *(recommended)*
> 2. `#707070` on `#FEF7FF` = 4.71:1, a new value, nearest to the current gray.
> 3. Leave it unset: record the finding in `migration.md` and hand it to a designer.

**Option 3 is mandatory and is the answer in a non-interactive run.** A color the team must live with is
not a default to take silently: record the finding, leave the token unset, and list it in the Brief as a
decision deferred. A declined option is recorded as declined so the next audit does not re-propose it.

## The backlog, and who applies it

`migration.md` `## Android`: `| Raw value | Files | Replace with | Status |`, one row per value that
cleared the bar, then the one-offs below them. The Status words, and how a failed contrast ratio is written
into Status, are the ones the template's "Status vocabulary" line defines
(`../native-design-system-import/assets/template-design-system/migration.md`); use exactly those and do not
restate them here. A value the user declined at B2 takes the declined word with its reason. The file's
header line already says who applies it: `android-component-checker`, at its Step 4, under user approval.
**The bootstrap applies none of it.** Say so in the Brief: a backlog described as input to the next skill
reads as a handoff; the same list unexplained reads as abandoned work.

## Seeding the Android column of the coverage map

`inventory.md` ships every cell `missing` and one `TODO(android)` line saying Android's initial statuses
are not set. The first Android writer sets them from evidence and deletes that line: the shared composable inventory decides component rows (a shared button with
no disabled state is `partial`, the gap named); the harvest decides token rows (a two-file accent with no
theme token is `partial`); the icon finding decides the icon row. A stock material3 control used as is
(`CircularProgressIndicator`, a bare `Button`) is `partial`, Notes "stock, no `components.md` row": naming it
the role's answer is a design decision for the first screen that needs the role. Everything unproven
stays `missing`. Nothing is built to fill a row, and an optimistic `filled` is the worst seed: it cancels
the reuse-or-build decision the row exists for.

## What a harvest must not do

- Edit application code or the theme. Not one literal.
- Invent a palette. No success color in the code means no success token.
- Touch iOS sections, shared sections, or anything already filled.
- Report proposed names as observed convention.
