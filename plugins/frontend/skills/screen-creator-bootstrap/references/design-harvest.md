# Design Harvest — extracting the design system a project already has

Read this when discovery marks the applied design `harvestable` (checklist §7). It turns the design a
project is **already rendering** into `docs/design-system/` plus a migration backlog, without editing a
line of application code.

## Why this exists

The obvious question — "does this project have a design system?" — is answered by looking for a token
file, and that answer is wrong most of the time. A project six months into life has a design: the same
blue on every primary button, the same card padding, the same three status colors. It is consistent
enough that a designer would recognise it. It just lives **in the screens** instead of in a file.

Seeding an empty template into that project is insulting and useless: it asks the team to write down what
their own code already says. Doing nothing — the old behaviour when any token source existed, however
thin — is worse, because the generated pair then points at a three-value `tailwind.config.js` and calls
it the design system, and every future screen inherits that as the reference.

Harvesting reads the design off the code and writes it down. **The values are facts; the names are a
proposal.** Keeping those two apart is the whole discipline here — see "Observed vs proposed" below.

## Two axes, not one

Discovery answers two independent questions. The old binary conflated them.

| | applied design `none` (greenfield, or one bare screen) | applied design `harvestable` |
|---|---|---|
| **token source `absent`** | seed the blank template; say plainly it is a starting point | seed, **filled from the harvest** |
| **token source `detected-thin`** | point at it; name what is missing | seed the **semantic layer** the thin source lacks; never touch the source itself |
| **token source `detected`** | point at it, one line | do not seed; produce the **backlog + coverage inventory** only (values in code that are not in the token set) |

The write rule never changes: **`docs/design-system/` is created only if it does not exist, and an
existing file is never overwritten.** The harvest changes what gets *written into* a folder being created
for the first time, and whether a backlog is produced — it never earns permission to overwrite.

## The scan

The harvest is mechanical on purpose. Discovery's economy rule ("read one screen, not ten") is about
**reading**, which costs context; a frequency scan costs one command and returns a table. That is why the
harvest can be broad where discovery is narrow — and why the judgment below is applied to the table
rather than to the files.

Run these from the web app root discovered in B1.1 (written `$SRC` here — substitute the real source dir).
Cap each listing and print the true total beside the cap, so a truncated list cannot read as a complete one.

**Every scan counts FILES, not occurrences**, which is why each one dedupes per file before tallying.
Eleven uses of a color inside one component is one decision made once; two files sharing it is a shared
decision. Counting occurrences inflates a single busy component into a project-wide convention, and the
`uniq -c` one-liner that everyone reaches for first does exactly that.

**Colors** — the strongest signal, because a repeated hex is a decision someone made twice.

```bash
find "$SRC" -type f \( -name '*.tsx' -o -name '*.ts' -o -name '*.css' -o -name '*.scss' \) \
     -not -path '*/node_modules/*' | while read -r f; do
  sed -E 's/(^|[{;])[[:space:]]*--[a-zA-Z][a-zA-Z0-9-]*[[:space:]]*:[^;}]*/\1/g' "$f" \
    | grep -oE '#[0-9a-fA-F]{3}\b|#[0-9a-fA-F]{6}\b|rgba?\([^)]*\)|hsla?\([^)]*\)' \
    | tr 'A-F' 'a-f' | sed -E 's/^#(.)(.)(.)$/#\1\1\2\2\3\3/' | sort -u
done | sort | uniq -c | sort -rn | head -40
```

The first `sed` drops custom-property declarations (`--color-brand: #2563eb` in `@theme` or `:root`): a
token source declaring a value is not a file using it, and counting it adds one file to every declared
color. A JS/TS token object under `$SRC` needs a `-not -path` of its own. The `tr` and the last `sed` are
load-bearing, not tidying: `#2563EB`, `#2563eb`, `#FFF` and `#ffffff` are two
colors written four ways, and without both normalisations they tally as four separate decisions. This
hex scan is the same pipeline the generated snapshot script runs, deliberately (the scans below are
not in the snapshot); if the two disagree, the backlog will not match the drift baseline that `component-checker` later audits against.

**Palette classes** (utility-CSS projects): a default-palette class is a raw color wearing a utility
name ("What clears the bar"), and the hex scan cannot see it.

```bash
find "$SRC" -type f \( -name '*.tsx' -o -name '*.ts' -o -name '*.css' -o -name '*.scss' \) \
     -not -path '*/node_modules/*' | while read -r f; do
  grep -hoE '\b(bg|text|border|ring|outline|fill|stroke|from|via|to|divide|placeholder|caret|accent|decoration|shadow)-((slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-[0-9]{2,3}|white|black)\b' "$f" \
    | sed -E 's/^[a-z]+-//' | sort -u
done | sort | uniq -c | sort -rn | head -30
```

One color per row whatever its utility prefix, so `bg-violet-600` in one file and `from-violet-600` in
another count as `violet-600` in two files, and `text-gray-400` spread through ten different class
strings counts as ten files, which the cluster scan below never shows. Where the token source itself defines the palette, these are
token references, not drift.

**Spacing, radius, type scale** — the same logic on the numeric literals.

```bash
find "$SRC" -type f \( -name '*.tsx' -o -name '*.css' -o -name '*.scss' \) \
     -not -path '*/node_modules/*' | while read -r f; do
  sed -E 's/(^|[{;])[[:space:]]*--[a-zA-Z][a-zA-Z0-9-]*[[:space:]]*:[^;}]*/\1/g' "$f" \
    | grep -oE '\b[0-9]+(\.[0-9]+)?(px|rem)\b' | sort -u
done | sort | uniq -c | sort -rn | head -30
```

**Repeated class clusters** (utility-CSS projects) — a class string copy-pasted across files is an
unextracted component or an unnamed token, and it is usually both.

```bash
find "$SRC" -type f -name '*.tsx' -not -path '*/node_modules/*' | while read -r f; do
  grep -hoE 'className=["'"'"'][^"'"'"'{}]+["'"'"']' "$f" \
    | sed -E 's/^className=.//; s/.$//' | sort -u
done | sort | uniq -c | sort -rn | head -20
```

This matches only literal strings — a cluster assembled with `clsx`/template literals is invisible to it,
and reordered classes read as distinct rows. Both make it under-report, never over-report, so a hit is
real and a miss proves nothing.

**Variant vocabulary — do this one before naming anything.**

```bash
grep -rhoE "(variant|tone|intent|status|kind)[[:space:]]*=[[:space:]]*[\"'][a-zA-Z-]+[\"']|(cva|tv)\(" "$SRC" \
  --include='*.tsx' --include='*.ts' | sort | uniq -c | sort -rn
```

**Both quote styles and optional whitespace around `=`, or this quietly finds almost nothing.** The same
vocabulary is written three ways in one file: a JSX call site (`<Badge tone="danger" />`), a destructured
default (`{ variant = 'primary' }`), and a type union (`variant?: 'primary' | 'danger'`). A pattern
requiring double quotes misses single-quote codebases entirely; one requiring `=` with no spaces misses
every destructured default, which is where the *defaults* — the most load-bearing names — live. Both
mistakes return a short list rather than an error, so the harvest proceeds and invents names instead of
harvesting them.

If this comes back empty or suspiciously thin, read one component before believing it. An empty result
here and a project with genuinely no variant vocabulary are indistinguishable from the output, and they
lead to opposite actions.

If the project already writes `variant="danger"`, its semantic name for that idea is **danger**, and the
token is `--color-danger`. Harvesting means writing down the vocabulary the team already speaks. A
harvest that renames it to `--color-error` because that reads better has stopped harvesting and started
redesigning, which is a different job nobody asked for.

## What clears the bar

**A raw value used in two or more files is a de-facto token. A raw value in one file is that file's
business.** Raw is the operative word: `#1f2937` and `p-[13px]` are values a backlog row can migrate
(`raw value → proposed token`); `text-ink` in four files is a token *reference*, and the token system
working as intended.

A class cluster counts when it contains **either** an arbitrary-value literal (`p-[13px]`, `text-[#1f2937]`)
**or** a framework default-palette / default-scale class the project's own token source does not define
(`bg-white`, `text-gray-500`, `rounded-lg`, `shadow-sm`) — those are raw values wearing a utility name,
and `rounded-lg border bg-white p-4 shadow-sm` repeated across files is exactly the card recipe a token
should own. Spacing is the exception, by the same rule the generated skill applies: the framework's
default numeric spacing scale (`p-4`, `gap-4`) is the project's spacing system unless the token source
defines a spacing scale of its own, so only arbitrary (`p-[13px]`) and off-scale spacing counts as raw.
A cluster of pure token references (`bg-surface text-ink rounded-card p-gutter`) does **not**
count, however many files share it: there is no raw value to propose, and harvesting it produces an empty
`migration.md`.
This is deliberately the same threshold the pair already uses to promote a component at its second call
site — one rule, two materials, and a reviewer who has internalised one already understands the other.

Count **files, not occurrences.** Eleven uses of a color inside one component is one decision made once;
two uses across two components is a shared decision, which is exactly what a token is for.

Everything under the bar still goes in the backlog as a one-off, so the count is visible without
implying a token. Values that are obviously not design — `#000` inside an SVG path, a `1px` border
hairline — go in as noise or not at all; say which convention you took.

## Observed vs proposed — keep them structurally apart

The single most valuable thing this harvest produces is the distinction between what the code says and
what you are recommending, and it survives only if the document keeps them in separate tables under
separate headings. Prose that mixes them ("the primary color is `#2563eb`, which should be
`--color-primary`") reads six weeks later as though the token exists.

- **Observed** — the value, how many files use it, and one `file:line`. This is a measurement. It is
  true when written and stale afterwards, so it carries a date and the re-derivation command, exactly
  like the shared-component inventory.
- **Proposed** — the semantic name you suggest and what it maps to. This is a recommendation nobody has
  approved yet. Mark it as one, in the document, in words.

Proposed names are confirmed at Gate B2, not written silently. Naming is taste, and a token set the team
did not choose is one they will work around rather than adopt.

**Measure contrast before proposing any color pair for text.** `docs/design-system/contrast.js` ships for
this. A harvested palette makes ratios look endorsed when they were merely observed — if the project's
muted gray fails AA on white, the harvest is where that gets caught, and it must not be silently proposed
as `--color-text-muted`. Resolve a palette class with the project's own Tailwind version: the examples
here use v3 hex (`gray-400` is `#9ca3af`), while v4 defines the palette in oklch
(`oklch(70.7% 0.022 261.325)`, about `#99a1af`), so measure the value in `tailwindcss/theme.css` directly.

### A blocked token with live call sites is a question, not a TODO

Catching the failure is half the job. The other half is deciding whether to **ask**, and the checklist's
existing test settles it: interview genuine forks, leave absences as `TODO`.

The discriminator is **what kind of decision it is**, not how many call sites exist:

| the harvest could not fill a token because… | the decision is | do |
|---|---|---|
| a value **is** in place and it is wrong — the only candidate fails contrast while already rendering text | **replacing** a bad value: there is a concrete before and after, and the user can settle it now | **ask at Gate B2** |
| there is **no value at all** to replace — the code speaks `danger` in a prop nothing branches on | **inventing** a value: that is designing, not fixing | leave `TODO`; the first real surface decides |

Do not use "does it have live call sites" as the test, which is the obvious phrasing and is wrong. A
fixture here has `<Badge tone="danger" />` at a real call site while `Badge` ignores `tone` entirely — a
live call site for a token that has no value and no visual behaviour behind it. Counting call sites says
ask; the replace-versus-invent test says leave it, which is right: choosing this project's danger red is
a design decision that a bootstrap has no business extracting from someone mid-setup. Meanwhile the
muted-gray case has a wrong value on screen in four files, and picking a passing one is a repair.

A `TODO` written into a file reports a problem to nobody. Four files rendering `#9ca3af` text at 2.54:1
on `#ffffff` is not a future decision waiting on more information — it is a bug the person running the
bootstrap can settle in one tap, and the information needed to settle it is already on screen.

Build the question with **measured** options, never adjectives. "A slightly darker gray" is not an
option; a hex with its ratio is:

> `#9ca3af` fails AA on `#ffffff` (measured 2.54:1) and is the body color in 4 files. What should
> `--color-text-muted` be?
> 1. `#6b7280` — measured **4.83:1** on `#ffffff`, passes AA. Nearest in tone, so the visual change is smallest. *(recommended)*
> 2. `#4b5563` on `#ffffff` — measured **7.56:1**, passes AAA. Safer, but visibly darker.
> 3. Leave it unset — record the finding in `migration.md` and hand it to a designer.

**In a non-interactive run, option 3 is the answer** — not option 1, even though it is marked
*(recommended)*. The run-mode table's "take the recommended default" applies to fields where a default is
a working answer; a color the team has to live with is not one of those, and this question's own next
paragraph says so. So: record the finding in `migration.md`, leave the token unset, and list it in the
Brief as a decision deferred rather than as an auto-decision taken.

**Option 3 is mandatory and must never be dropped.** A bootstrap does not get to force a palette
decision, and the person running it may not be the person who owns the color. But *asking and then
deferring* is a different outcome from *never asking* — the first leaves a decision the team declined on
the record, the second leaves a `TODO` nobody knew existed. Record a declined option as declined, so the
next audit does not re-propose it as if it were new.

Offer replacement candidates from the project's own palette first if one qualifies. When the token source
already defines a passing token for that role, it is option 1 and the question becomes "migrate these
files to it?", not what a new token should be. Inventing a color is
the last resort, and when you do, say plainly that it is new rather than harvested.

## The backlog, and who applies it

The harvest produces `docs/design-system/migration.md`: every raw value that should become a token, and
where it is used.

**It goes there even when nothing else does** — including the `detected` × `harvestable` **cell** of the
matrix (the row's other cell, `detected` × `none`, writes no folder at all), where the
project has a real token set and no folder gets seeded. Creating a directory that does not exist is not
overwriting anything, so the write rule permits it; putting the backlog beside the token source instead
(in `packages/ui/`, next to `tailwind.config.js`) splits it across repos and leaves `component-checker`
with no fixed place to look. One path, always.

**Do not write it as `{{DESIGN_SYSTEM_PATH}}/migration.md`.** That variable frequently resolves to a
*file* — a `globals.css` holding the `@theme` block, a `tailwind.config.js` — so it does not compose with
a filename, and a project whose design system lives in `packages/ui/` would send the backlog somewhere
`component-checker` never looks. Composing the path at read time is the thing to avoid.

**But "one path, always" is about the generated pair, not about every repo.** The path must be fixed and
unambiguous *inside the skills you generate* — that is what `{{BACKLOG_PATH}}` gives you: resolved once at
generation time, written into `component-checker` as a literal. `docs/design-system/migration.md` is the
default and the usual answer. Deviate only when the target's own docs conventions forbid it:

> A repo whose design system is documented in one folder under an explicit single-source rule, with a
> file-naming convention (`UPPER_SNAKE_CASE`) and a "update the nearest `README.md` index in the same
> change" rule, cannot take `docs/design-system/migration.md` without breaking three of its own rules and
> creating a second competing design-system location. Observed on the first real repo this ran against;
> the honest answer there was `docs/arch/frontend-architecture/TOKEN_DRIFT_BACKLOG.md`.

Ask this at Gate B2 rather than deciding it silently — it writes a file outside `.claude/skills/`, and the
recap is required to surface those anyway. Then fill `{{BACKLOG_PATH}}` with the answer and **verify the
path resolves after generation.** A hardcoded default that does not exist in the target is worse than
either option: `component-checker`'s check 2 opens nothing and quietly re-derives the whole backlog every
audit, which looks like it worked.

| raw value | files | proposed token | notes |
|---|---|---|---|
| `#2563eb` | 6 (`Button.tsx:14`, +5) | `--color-primary` | primary actions |
| `#9ca3af` | 4 (`Table.tsx:31`, +3) | `--color-text-muted` | **2.54:1 on `#ffffff` — fails AA body** |
| `rounded-lg border bg-white p-4 shadow-sm` | 5 | — | repeated cluster; candidate `Card` component |

**The bootstrap does not apply any of it.** It reads the target and writes documentation; editing
application code is a change the user cannot review from the Brief, and it is the one thing this skill
has consistently refused to do. The apply pass belongs to `component-checker`, which already does exactly
this work under user approval (its check 2 is token drift, its Step 4 applies what was approved) and
already runs the verify chain per fix. So the handoff is: harvest writes the backlog, Appendix A points
`component-checker` at it, the user runs it when they want the change.

Say this explicitly in the Brief. A backlog that looks like a to-do list the bootstrap abandoned reads as
an unfinished job; the same backlog described as input to the next skill reads as a handoff, which is
what it is.

## Seeding the coverage inventory

`inventory.md` (template beside the others in `assets/template-design-system/`) is the coverage map:
every element a mature design system eventually answers — foundation, tokens, interaction, and eight
component categories — one status per row (`filled` / `partial` / `missing` / `N/A`). The backlog and
the inventory answer the two halves of one question: `migration.md` says "these values exist and
deserve names", `inventory.md` says "these elements exist, these don't". So it is **written whenever
`migration.md` is** — including the `detected` × `harvestable` cell, and never on `detected` × `none`,
which writes nothing — under the same never-overwrite rule.

Setting statuses is mechanical, from evidence already in hand:

- the **shared-component inventory** (B1.1 step 4) decides the component rows: a Toast in the shared
  folder makes Feedback · Toast `filled` with its path; a Button whose variants exist but whose
  disabled state nothing renders is `partial`, with the gap named in Notes;
- the **harvest scan** decides the token rows: a two-file green that reads as a success color makes
  Color · status `partial`; no `box-shadow` anywhere leaves the elevation row `missing`;
- **discovery §7's edge/state findings decide the "Interaction states", "Focus ring", and "Disabled
  treatment" rows** — a kit `Button` with literal `hover:`/`active:`/`focus-visible:`/`disabled:`
  strings makes them `filled` with that file as Where; a repo whose controls use `focus:` or draw
  states on a wrapper gets `partial` with the Finding in Notes. The same strings fill
  `{{EDGE_STATE_RULES}}`, so the map and the appendix cannot disagree — and a ring ratio quoted in
  a Notes cell names both colors (hex or `oklch(...)`) on that line, or it is unverifiable to `check.sh`;
- **discovery §7's icon-system finding decides the Icon rows** — a repo using `lucide-react` gets
  Icon set `filled` with the library named, not `missing`. Left unseeded, the map tells the generated
  skill to build an icon system the repo already has;
- everything with no evidence stays `missing`. That is the honest default, and most rows in a young
  repo will carry it — the map exists to make that visible, not to fix it.

Two disciplines carry over unchanged from the rest of the harvest. **Statuses come from evidence,
never taste** — a `filled` row cites where. And **nothing is built to fill a row**: the inventory
exists so the generated `screen-creator` can fill gaps one real screen at a time (its quality rules
flip a row when a screen builds the element); a bootstrap that pre-builds components for coverage has
started designing, the same overreach as inventing a palette. An optimistic `filled` is the worst
seed of all — it cancels the reuse-vs-build decision that row exists to inform.

## What a harvest must not do

- **Do not edit application code.** Not one hex value. See above.
- **Do not invent a palette.** If the project has no success color, the harvest has no success token.
  A blank row with `TODO` is more useful than a value nobody chose, because the first real use gets to
  decide.
- **Do not overwrite an existing token source.** A thin `tailwind.config.js` is still the team's file.
  Add the semantic layer beside it and say where the primitives live.
- **Do not report proposed names as observed convention.** This is the failure the observed/proposed
  split exists to prevent, and it is the one that survives longest, because a confident document is not
  re-checked.
