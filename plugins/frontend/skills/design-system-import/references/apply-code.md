# Phase 6 · Applying tokens to code

Only runs after the phase 5 approval. Everything here is an **in-place value
replacement** inside blocks that already exist — the structure was set by
`shadcn init` and is not yours to redesign.

## `src/styles/globals.css`

Three blocks, and nothing else in this file changes:

```css
:root {
  --background: oklch(…);      /* replace values, keep every key */
  --foreground: oklch(…);
  --primary: oklch(…);
  /* … */
  --radius: 0.5rem;
}

.dark {
  /* the dark variant of the same keys */
}

@theme inline {
  /* the Tailwind mapping — include aliases for approved additions */
}
```

Rules that keep this from going wrong:

- **Replace values; never rename or remove keys.** A missing key doesn't error; it
  silently falls back and one component goes off-palette in a way nobody traces
  for a month. Adding a shadcn slot the project lacks is allowed when synthesis
  gave it a value, in `:root` and `.dark` together, with its `@theme inline`
  alias beside the others.
- **Both blocks or neither.** A key updated in `:root` but not `.dark` produces
  a theme that looks right until someone toggles.
- **One stylesheet.** Never add a second CSS file, never re-import `globals.css`
  anywhere but the root layout, never reintroduce a `tailwind.config.js` to hold
  colors — Tailwind v4 is CSS-first and `components.json` has `tailwind.config`
  as `""` for that reason.
- **Custom rules go in `@layer base`.** A bare selector at the top level
  outranks Tailwind utilities and produces "my class doesn't apply" bugs that
  look like a build problem.
- **Keep the header comment** `nextjs-bootstrap` puts at the top of the file
  (the one naming this as the single token home) and update it if the ownership
  story changed. If it isn't there, this is a good moment to add it.

## `src/styles/fonts.ts` — only if the typeface changed

The font singleton is the only place `next/font` is called, and the `--font-*`
contract is what `@theme inline` maps. Swapping a family is a one-file change.
A project with no font module yet gets one in this shape, plus two wiring edits:
the root layout applies the font's variable class on `<html>`, and `@theme inline`
maps it (`--font-sans: var(--font-sans), system-ui, sans-serif;`, the house line). Those files (and a self-hosted font file) are
then the expected diff:

```ts
// Google font
import { Inter } from "next/font/google";
export const fontSans = Inter({ subsets: ["latin"], variable: "--font-sans", display: "swap" });
export const fontVariables = `${fontSans.variable}`;
```

```ts
// self-hosted brand font — files go in src/assets/fonts/
import localFont from "next/font/local";
export const fontSans = localFont({
  src: [{ path: "../assets/fonts/BrandSans-Variable.woff2", style: "normal", weight: "100 900" }],
  variable: "--font-sans", display: "swap",
  fallback: ["system-ui", "Segoe UI", "Arial", "sans-serif"],
});
export const fontVariables = `${fontSans.variable}`;
```

- Never point `localFont` at a file that doesn't exist — the build fails with a
  module-resolution error that reads like a config problem.
- Never load a font by CDN `<link>`; that gives up the build-time self-hosting
  `next/font` exists for.
- If the reference's font needs a license the project doesn't have, stop and
  say so. Propose the closest available family and let the user decide — a
  silent substitution is a design decision made on someone else's behalf.
- A free (OFL) family the brand names that is neither in the repo nor on
  `next/font/google` (Pretendard, say) does not stop this phase: put its woff2
  in `src/assets/fonts/` and load it with `localFont`, as the phase 5 summary
  said. If you can't get the files, there is no loader path: leave `fonts.ts`
  unchanged and finish the rest of this phase; phase 7 marks `inventory.md`'s
  Typography hierarchy row `partial`, naming the family and the reason.

## What this phase must not do

- **No component edits.** If a button looks wrong after the tokens land, the
  token is wrong or the component was hardcoded. Fix the token; report the
  hardcoded component to `component-checker` rather than patching it here.
- Use the existing semantic slots. Add a proposed extension token only for a
  state this project already renders, with approval, as in synthesis.md.
  Keep its light, dark and theme aliases together.
- **No layout, spacing utility, or component-structure changes.** This skill
  changes what things look like, not how screens are built.
- **No `docs/design-system/` writes yet** — that's phase 7, after this phase's
  gate passes, so the docs describe what shipped rather than what was planned.

## Gate

- `:root` and `.dark` carry the same color key set, both updated (`--radius` and
  other non-color keys live in `:root` only).
- `grep -c '@import "tailwindcss"' src/styles/globals.css` returns 1, and the
  file is imported exactly once (root layout).
- No `tailwind.config.{js,ts}` reappeared holding colors.
- `git status --short` (which, unlike `git diff --stat`, lists new files) touches `globals.css` and at most `fonts.ts` (on a first font
  wiring, also the root layout and the font file) — anything else
  in the diff needs a reason you can state.
