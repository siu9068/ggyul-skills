# Phases 4 and 7: the preview, and the docs

Two audiences. The HTML page lets a person approve a palette in a minute. The markdown lets
`<platform>-screen-creator`, `<platform>-component-checker` and the next developer look a decision up
six months later. They are not interchangeable.

## Phase 4: the preview

One self-contained HTML file in the scratchpad, never in the repo: committing it creates a second
design-system artifact that starts drifting the day it lands.

Write the proposal as JSON in the scratchpad, then render it:

```bash
node <skill>/scripts/preview.js <scratch>/ds-import/proposal.json <scratch>/ds-import/preview.html
```

The JSON shape is in the script's header: `platforms`, the ones this run serves (`["macos"]` for a
Mac-only run; default `["android", "ios"]`); every color role with `light`, `dark`, its `swiftui` symbol
(`Color.dsPrimary + AccentColor`, `Color.dsSurface (systemBackground)`, or `not mapped`) when iOS is
served, its `macos` symbol (`Color.dsSurface (windowBackgroundColor)`) when macOS is, and its `origin`;
the typography rows from synthesis.md, with `macosSize` for a Mac; the spacing and radius steps; the
references. The script adds the Compose symbol when Android is served, runs `contrast.js` on every pair
of the phase 3 list in light and in dark (plus `onSurfaceVariant` on `surfaceVariant`, labeled extra),
and marks failures in red. It refuses a role without a dark value.

The page shows light and dark side by side (a toggle hides half the system, and dark is where derived
values fail), each role as a swatch with its hex and the symbols of the platforms served, the measured pairs, the type ramp
as full sentences, the spacing steps as bars and the radius steps as shapes. The references are named
in the header so the reviewer can judge the translation, not just the result.

What it does not show is real components: those render after phase 6, in the app. If the user wants
them before approving, say that this needs the theme applied first, and offer the post-apply
check in phase 8 instead.

## Phase 7: `docs/design-system/mobile/`

Written only after phase 6 landed and its gate passed, so the docs describe what shipped. The web
folder `docs/design-system/` is never written here.

### The folder

| State found in phase 0 | Do |
|---|---|
| absent | copy all seven files from `<skill>/assets/template-design-system/` (the five markdown files, `contrast.js`, `to-oklch.js`), then fill |
| present, file missing | copy that file from the template, then fill |
| present | fill only the parts whose marker this import owns and that are still there; for macOS, also a table with no `macOS` column (A macOS app, below) |

The two scripts produced every number in these docs; keeping them next to the markdown is what lets a
reader rerun any ratio or conversion (`node docs/design-system/mobile/contrast.js "#FFFFFF" "#2F6B4F"`).
An existing copy that differs from the template is kept and reported.

### Who owns which marker

The markers are single lines at column 0 (`grep -n '^TODO(' docs/design-system/mobile/*.md` lists
them; `tokens.md`'s header comment has the protocol). The tag says which platform a part belongs to,
not which skill fills it, so ownership is per file:

| File | This import fills | Left for others |
|---|---|---|
| `tokens.md` | every `TODO(shared)`; `TODO(android)` / `TODO(ios)` / `TODO(macos)` in Color, Typography, Spacing, Radius and shape, Elevation | the two markers under Observed in code (the harvest's) |
| `inventory.md` | `TODO(android)` / `TODO(ios)` / `TODO(macos)` (the initial statuses), each only while it is still there: that platform's harvest may have set them first | nothing |
| `patterns.md` | `TODO(shared)` (Edges and interaction states, Brand vs platform boundary) | every `TODO(android)` / `TODO(ios)` / `TODO(macos)`: they describe screens that exist |
| `migration.md` | `TODO(shared)` (Import decisions) | `TODO(android)` / `TODO(ios)`: the harvest's drift scan |
| `components.md` | nothing: an import brings values, not components | every marker |

Platform markers count only for the platforms this run serves; another platform's markers stay, so
its harvest or a later import fills them. After a run that served Android and iOS on the template,
`grep -c '^TODO(' docs/design-system/mobile/*.md` counts 3 in `components.md`, 1 in `inventory.md`,
2 in `migration.md`, 12 in `patterns.md` and 7 in `tokens.md`: every `TODO(macos)` line stays, for a
later macOS run or the macOS screen skills (A macOS app, below).

A part whose marker is gone is filled: **never overwrite it.** Write the replacement you would have
written to `<scratch>/ds-import/proposed/<file>` and show `diff -u` against the current file in the
report; it is applied only when the user approves that diff. Delete each marker you fill, and the
header comment of a file once no marker is left in it, except `tokens.md`'s, which holds the
protocol the other files point to.

### A macOS app

The Mac app has its own column, `macOS`, and its own marker, `TODO(macos)`, beside the iOS ones:
`tokens.md` Color, Typography, Spacing, Radius and shape and Elevation, every `inventory.md` table,
the `components.md` table, and `patterns.md` Screen states plus a `### macOS` part under List, Detail
and Form screen. Ownership is the table above, as for iOS: this import fills the `tokens.md` and
`inventory.md` macOS parts; the `components.md` and `patterns.md` ones are left for the macOS screen
skills (`macos-screen-creator-bootstrap` and the `macos-screen-creator` and `macos-component-checker`
it generates). macOS has no part under Observed in code and no platform section in `migration.md`:
those skills keep their raw-value harvest in their own Appendix A.

- This import fills its `TODO(macos)` parts only in a run that serves macOS. A run that does not leaves
  the marker, as a Mac-only run leaves every `TODO(android)` and `TODO(ios)`. With iOS served in the
  same run, the SwiftUI column is iOS's and the `macOS` column the Mac's, even where the symbol is the
  same.
- Shared parts carry the Mac's differences as labeled lines, not as new sections: Contrast gets the
  pairs that use an AppKit color, as `#FG` on `#BG` rows labeled `macOS light` or `macOS dark`;
  `patterns.md` Edges and interaction states gets `macOS:` lines (control size, the system focus ring,
  no touch target or haptics, AccentColor only under Multicolor). A shared part an earlier run filled
  gets those lines as a proposed diff, like any filled part.
- **Docs from before the macOS column.** A folder seeded from an older template has no `macOS` column
  and no `TODO(macos)` line. A run that serves macOS adds the column only to the tables whose values
  it ships (`tokens.md` Color, Typography, Spacing, Radius and shape, Elevation, and every
  `inventory.md` table), treating each as still holding its marker: it adds the column (header,
  separator and one cell per row, right after the iOS or SwiftUI column), fills it, and adds the
  macOS line to `Where these live in code`. The `components.md` and `patterns.md` columns and macOS
  parts are added by the macOS screen skills when they first write there. It changes no existing
  cell, row or line; anything that would is a proposed diff. On an `own-import-unchanged` macOS re-run
  phase 7 still writes nothing (SKILL.md, Re-run): a missing column is named under `Next:` instead. A
  run that does not serve macOS never adds the column.
- `migration.md` gets nothing for macOS beyond `## Import decisions` (a dated entry naming
  `macos@<MACOS_ROOT>`).

### `tokens.md`

- **Where these live in code:** replace `<ANDROID_ROOT>`, `<pkg-path>`, `<IOS_ROOT>` and
  `<MACOS_ROOT>` with what phase 0 found, for the platforms this run serves.
- **Sourced:** one row per measured value: the value (`#2F6B4F`, `16 dp`, `Inter`), where it
  appeared (primary button, card padding), the reference (file and point, page, token path). Facts
  only.
- **Observed in code:** not written here. It is the harvest's (`<platform>-screen-creator-bootstrap`);
  leave its markers. Values an existing theme held before this import go to the report and, when
  this run changes them, to `migration.md` (below).
- **Color:** every role row: Light, Dark (`#RRGGBB` uppercase), Compose
  (`MaterialTheme.colorScheme.primary`, `AppTheme.extendedColors.success`), SwiftUI
  (`Color.dsPrimary + AccentColor` for primary, `Color.dsX` for any other colorset, the system color
  as `Color.dsSurface (systemBackground)`, or `not mapped` for a role outside synthesis.md's colorset
  set), Origin (`sourced: brand.md p.2`, `derived: tone 90 of #2F6B4F`,
  `default: M3 baseline (references silent)`), Used for. macOS (synthesis.md, macOS mapping):
  `Color.dsPrimary + AccentColor (Multicolor only)`, `Color.dsX`, the AppKit color as
  `Color.dsSurface (windowBackgroundColor)`, or `not mapped`. Extra roles get rows after `scrim`.
- **Contrast:** one row per measured pair, light and dark:

  ```markdown
  | Pair | Ratio | AA |
  |------|-------|----|
  | `#FFFFFF` on `#2F6B4F` (onPrimary on primary, light) | 6.29:1 | pass |
  | `#8A9A92` on `#F5FEF9` (brand secondary text on the surface, a use the guide named, not a role: not used for onSurfaceVariant) | 2.87:1 | fail, replaced |
  ```

  Both colors and the ratio on the same line, so `check-contrast.sh` recomputes it. A 3:1 pair says
  so in AA (`pass, 3:1 non-text`).
- **Typography:** the eight role rows: Compose style, iOS text style, family (`system` or the face),
  Size/Line (`16/24 sp, 17/22 pt`), Weight: one value when it applies to both platforms, `Compose / iOS`
  (`500 / semibold`) when each keeps its own convention (synthesis.md, Typography). macOS text style:
  `Font.dsBody (.body, 13/16 pt)`, the sizes from synthesis.md's macOS table, and the weight there
  when the Mac's differs (`.headline`, bold). Size/Line and Weight stay the Android and iOS values;
  a Mac-only run leaves them blank, since the macOS cell already holds both.
- **Spacing, Radius and shape:** the steps that shipped, with their Compose, SwiftUI and macOS
  symbols, each only for a platform this run serves.
- **Elevation:** the three levels as they shipped on each platform (macOS: synthesis.md, Elevation).
- **Platform boundary:** keep the table, adjust it to the references, add the brand's exceptions.
- A section the references do not answer keeps its table and gets one line saying so.

### `patterns.md`

Fill two shared sections: **Edges and interaction states** (edge style, radius by element class with
each per-component brand radius the shape scale does not carry, such as inputs 8 over an `extraSmall`
of 4, for the DS wrapper that will apply it; the pressed and disabled mechanism, keyboard focus color
as `#FG` on `#BG` with its ratio, touch targets, haptics, and the status rule synthesis.md asks for
when an extra role's hue sits near the primary's) and **Brand vs platform boundary** (the brand
guide's prohibitions as plain rules, the material3 pill-button note when the brand's buttons are not
pills, dynamic color off). Screen states and the list, detail and form sections describe screens that
exist: leave their markers.

### `components.md`

Not written. An import brings values, not components. `<platform>-screen-creator` and its bootstrap
add or update a row, with that platform's path, when they promote or build a shared component.

### `inventory.md`

For each platform this run serves:

- **Its marker is still there** (no harvest ran): set that column's initial statuses, then delete the
  marker. Token, foundation and element rows: `filled` when the value shipped in that platform's
  theme, `partial` when part did (sizes shipped, the face did not), `missing` when nothing did, with
  the measured value in Notes when a reference answered but nothing shipped (a success green, a
  pressed opacity). Component rows: `missing` when nothing in the code renders the element.
  `partial` when it is rendered by a stock M3 or SwiftUI control the import just themed (the seed's
  material3 `Button`, a SwiftUI `List`) or by a project component with one hardcoded look, with Notes
  naming what is missing; a stock control stays `partial` until a DS wrapper or style exists and
  `components.md` names it for the role.
- **Its marker is gone** (a harvest ran first): raise statuses only where this import shipped
  something; never lower a row the harvest proved from code.
- **An import never flips a component row to `filled`.** A Snackbar row marked `filled` because the
  palette has an inverse surface is the optimistic lie the status column exists to prevent.
- `N/A` carries its reason (iOS has no FAB idiom, an app with no forms). On macOS the touch rows
  (touch target, haptics, pull to refresh, bottom navigation, FAB, bottom action area, software
  keyboard) are `N/A` with `macOS: no touch`.

### `migration.md`

Fill `## Import decisions` only: references and their rank (`default precedence, assumed` when no
lead was named); conflicts and how they were settled; each contrast fix with both values and both
ratios as `#FG` on `#BG`; replaced brand values (a use the guide named, failing contrast)
with both values, for the brand owner to confirm; accepted failures with who accepted them (a value
the guide pins to a role is accepted by the guide); roles left at a default; fonts bundled,
substituted or not loaded; the values an existing theme held before this run changed them; raw values
phase 8 found outside the theme (they are `<platform>-component-checker` work, listed here so the
harvest or the checker can file them in the platform sections).

The section is a ledger, appended and never edited. The first import fills it under its marker and
starts it with the date. A later run that changes values adds a new dated entry below
(`### Re-import YYYY-MM-DD`: each changed role with its previous and new value, and why); appending
is not an overwrite, editing an earlier entry is. A run that changes no value adds nothing: its
report says `no change`.

## Gate

- The seven files exist; no marker this import owns is left (`grep -c '^TODO('` against the
  ownership table above).
- `tokens.md` keeps the template's headings exactly; Sourced holds facts and every row below the
  `---` has an Origin. A run that served macOS left a filled `macOS` cell in every row of Spacing and
  Radius and shape.
- `bash <skill>/evals/check-contrast.sh docs/design-system/mobile` reports every ratio verified.
- Spot-check two ratios by running `contrast.js` from the docs folder.
- The preview is not inside the repo.
