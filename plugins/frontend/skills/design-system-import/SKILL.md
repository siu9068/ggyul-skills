---
name: design-system-import
description: >-
  Builds a Next.js design system from references the user gives: site URLs, screenshots, design
  mockups, a brand guide, on the house convention (`nextjs-bootstrap`), mapping measured
  color/type/spacing/radius values onto the shadcn semantic tokens in `globals.css` and
  into design-system docs. Use whenever someone points at references and wants the
  project to look like them: "이 사이트처럼 만들어줘", "레퍼런스 사이트 주면 디자인시스템으로 뽑아줘", "토스 디자인 참고해서 토큰 만들어줘",
  "시안 이미지랑 브랜드 가이드 줄테니 globals.css에 반영해줘", "make our app look like these sites", "import a design
  system from this reference", "브랜드 컬러랑 타이포 정해서 프로젝트에 입혀줘". Do NOT use for: extracting the design
  a project ALREADY renders in its own code (`screen-creator-bootstrap`'s harvest), inventing a
  design direction with no references (`design-consultation`), building or restyling a
  screen/component (`screen-creator`, `design-review`), auditing components for design-system
  drift (`component-checker`), or scaffolding the app (`nextjs-bootstrap`). Android/iOS: `native-design-system-import`.
---

# Design System Import (references → tokens → readable docs)

Someone hands you references and wants the project to look like them. The work is
three translations, each of which fails in a specific way if rushed:

1. **Reference → measurement.** A screenshot says "blue". `getComputedStyle` says
   `oklch(0.55 0.21 258)` used on 14 elements. Only one of those can be checked
   later.
2. **Measurement → this project's tokens.** The house surface is a fixed set of
   shadcn semantic slots (`--primary`, `--muted-foreground`, `--radius`, …). The
   job is mapping, not inventing new names.
3. **Tokens → something a human can approve.** A hex list is unreviewable. A
   rendered page of the actual buttons and cards is reviewable in ten seconds.

## Operating principles

- **Measure, don't estimate.** Every color, size, and ratio in the output traces
  to a computed style, a sampled pixel, or `contrast.js`. An estimated contrast
  ratio reads exactly like a measured one six weeks later, which is what makes
  guessing expensive rather than merely sloppy.
- **Sourced and proposed stay in separate tables.** "The reference uses this" is
  a fact; "this should be `--primary`" is your proposal. Mixing them makes a
  guess inherit the authority of a measurement — the same discipline
  `screen-creator-bootstrap`'s harvest uses, for the same reason.
- **Never overwrite a filled design system.** If `docs/design-system/` exists
  with real content, someone has been here. Stop and ask before writing; the
  default is to propose a diff, not to replace.
- **Nothing touches application code before approval.** Phase 5 is a hard
  stop-and-wait (the only exception is the quoted pre-approval in phase 5): no token values, no component, no font module. Rewriting a
  palette is easy to do and tedious to undo by hand. Two things are *not* code
  and may be written earlier: the measurement scripts
  (`docs/design-system/{contrast,to-oklch}.js` — phase 3 can't run without them)
  and the preview, which lives outside the repo.
- **Take the system, not the skin.** Extract structural decisions — scale ratios,
  spacing rhythm, palette relationships, radius and elevation language. Do not
  reproduce a reference's logo, illustrations, photography, copy, or its screen
  layouts one-for-one. Those are someone else's assets, and a 1:1 clone of a
  competitor's UI is a different (and worse) deliverable than a design system.
  If the user explicitly wants a pixel copy of a specific screen, say plainly
  that this skill produces tokens and patterns, and let them decide.

## Checklist (drive this as your todo list)

| # | Phase | Reference | Gate |
|---|-------|-----------|------|
| 0 | Preflight | — | target is a house-convention app; `docs/design-system/` state known; references collected |
| 1 | Ingest | `references/ingest.md` | every reference yielded raw values (or is explicitly logged as unusable) |
| 2 | Synthesize | `references/synthesis.md` | one coherent palette/scale mapped onto shadcn slots; sourced ≠ proposed |
| 3 | Contrast | `references/synthesis.md` | every text/background pair measured by `contrast.js`; failures resolved, not laundered |
| 4 | Preview | `references/docs-output.md` | single-file HTML renders the real tokens on real components |
| 5 | **Approval** | — | **stop-and-wait** — user approves the preview before any code write |
| 6 | Apply to code | `references/apply-code.md` | `globals.css` (+ `fonts.ts` if the font changed) updated in place; no second stylesheet |
| 7 | Write docs | `references/docs-output.md` | `docs/design-system/{tokens,components,patterns,migration,inventory}.md` (the two `.js` helpers already landed in phase 2–3); inventory coverage honest — an import never flips a component row to `filled` |
| 8 | Verify | — | build passes, contrast re-checked, no hardcoded hex introduced |
| 9 | Sync DESIGN.md | `impeccable` document, bridge mode | DESIGN.md + `.impeccable/design.json` regenerated from the new docs, or skipped with the reason |

## Phase notes

**0 · Preflight.** Record the initial state of each file before the import first touches it,
including measurement helpers, font assets and layout wiring.

1. Use the supplied `WEB_ROOT` for app source paths, and repository root for docs, `DESIGN.md` and workspace commands. **Is this the right kind of project?** Look for `src/styles/globals.css` with
   `@theme inline`, a `components.json`, and `src/atomics/ui/` (or wherever
   `components.json`'s `aliases.ui` points; that directory is "the UI primitives"
   everywhere below). That's the surface this skill writes to. A repo without it can still be served, but say
   which parts you're adapting and where the tokens will actually land — don't
   silently invent a new location.
2. **What is in `docs/design-system/` already?** Absent → you're authoring it.
   Inspect individual files and sections. Fill empty template slots only.
   A `TODO` can coexist with measured values. Preserve filled sections and
   propose a diff for approval before changing them. Treat `mobile/` as separate.
3. **What are the references?** URLs, image files, a brand PDF, or prose. Ask
   for at least one if none were given — this skill has nothing to measure
   otherwise, and inventing a direction is `design-consultation`'s job, not
   this one.

Gate: project surface located, design-system state classified, references in hand.

**1 · Ingest.** Read `references/ingest.md`. Use the browser authorized by
the project to inspect computed styles. Sample images directly. Each reference
produces a raw record: colors with where they appeared, font families and sizes,
spacing steps, radii, shadows — plus the structural values a frequency tally
misses (status colors, interaction states, elevation ladder, type hierarchy
roles), which the coverage inventory enumerates (`references/ingest.md` §D).
Gate: every reference either yielded values or is logged with why it couldn't
(paywall, canvas-rendered, too low-res to sample).

**2 · Synthesize.** Read `references/synthesis.md`. Reconcile the references into
**one** system — they will disagree, and picking per-value favorites produces a
palette that looks like a ransom note. Map onto the shadcn slots, derive the
dark variant, convert to OKLCH with the supplied script rather than by eye.
Gate: every shadcn slot has a value with a traceable origin, and the
sourced-vs-proposed split is intact.

**3 · Contrast.** Same reference file. Measure every foreground/background pair
the tokens imply with `contrast.js`. Reference sites fail WCAG AA more often
than people expect, and importing a failing pair while writing "AA" next to it
is the one output of this skill that can actively harm users. Gate: every pair
measured; each failure either fixed (adjust lightness, keep hue) or recorded as
a known failure in `migration.md` — never silently passed through.

**4 · Preview.** Read `references/docs-output.md`. Build the single-file HTML
that renders the actual tokens on actual components — buttons in every variant,
cards, form fields, the type scale, the spacing rhythm, light and dark. This is
what the user actually reviews.

**5 · Approval — stop and wait.** Show the preview path and a short summary of
what changes in code; if the typeface changes, say how it will be loaded, or that
it can't be and why. Do not proceed without an explicit answer. If the user
wants changes, loop back to phase 2 — not phase 6.
The one exception is a caller passing pre-approval that quotes the user's own
upstream yes (project-setup's chain pre-approval): build the preview anyway,
record `pre-approved` with the quoted words in the final report, and continue to
phase 6.

**6 · Apply to code.** Read `references/apply-code.md`. Replace values **in
place** inside the existing `:root` / `.dark` / `@theme inline` blocks; update
`src/styles/fonts.ts` only if the typeface actually changed. Never add a second
stylesheet, never hardcode a color in a component, never restructure shadcn's
token system.

**7 · Write docs.** Read `references/docs-output.md`. Fill
`docs/design-system/{tokens,components,patterns,migration}.md` in the format
`screen-creator` and `component-checker` consume, plus `inventory.md` — the
coverage map: token and foundation rows get their status from what this import
actually measured and shipped; an import never flips a component row to `filled`, because an import
brings in values, not components, and the map saying so is what hands the gaps
to `screen-creator` to fill one screen at a time. `contrast.js` and
`to-oklch.js` are already there — phases 2 and 3 needed them to produce the
numbers these docs cite, which is the point: every ratio in the docs is
reproducible by the reader with a script sitting next to them.

**8 · Verify.** Prove it, don't assert it, with the project's verify commands and
a route that renders the changed tokens. The house spelling:
```
pnpm --filter web build          # or pnpm build, standalone
pnpm --filter web dev            # inspect a real route, e.g. /login when seeded
grep -rnE '#[0-9a-fA-F]{6}\b' "$WEB_ROOT/src" --include='*.tsx'   # should find nothing new
node docs/design-system/contrast.js "<fg>" "<bg>"     # re-check the headline pairs against tokens.md
```
Report which references contributed what, which pairs were adjusted for
contrast, and what the user still has to decide.
If the build breaks, revert only this import's edits, including fonts, assets,
layout wiring, CSS and docs. Preserve unrelated local edits. Report what failed.

**9 · Sync DESIGN.md.** Invoke the `frontend:impeccable` skill with `document`. With
a filled `docs/design-system/` it runs in **bridge mode**: it derives `DESIGN.md` and
`.impeccable/design.json` from the docs and `globals.css` and never writes back.
This is what lets impeccable's commands and its detector see the system this
import produced: with DESIGN.md present, `impeccable detect` also flags fonts,
colors, and radii outside it (`design-system-*` findings), which is how
`screen-creator` catches drift from these tokens. Do it without asking; it is part of the import, not a new
task. A hand-written DESIGN.md is the one stop: bridge mode asks before touching
it. If the skill or its engine is unavailable, report "DESIGN.md not synced" with
the reason; never write DESIGN.md by hand here.

## Where this sits

`nextjs-bootstrap` deliberately leaves the token slots at shadcn defaults, so a
freshly scaffolded project is exactly the case this skill is built for. It is the
mirror image of `screen-creator-bootstrap`'s harvest: that one reads a design out
of code the team already wrote, this one brings one in from outside. Both write
the same `docs/design-system/` format, and both refuse to overwrite it — which is
what lets them run in either order on the same repo.

Once the tokens are in, `screen-creator` builds screens against them and
`component-checker` catches drift away from them. Neither runs from here.
The coverage map (`inventory.md`) is what connects the three over time: this
import fills the token and foundation rows references can answer, the harvest
fills what code already renders, and `screen-creator` flips component rows as
real screens ship the elements — so the system gets completed by use, and its
gaps stay visible instead of silently guessed around.
