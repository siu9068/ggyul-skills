# Phase 4 · Styling · assets · fonts (§10.1, §2.7, §2.8, §2.9)

Three things that all resolve through the same CSS entry point, which is why
they share a phase. All paths relative to `WEB_ROOT`.

## Design system ownership — plumbing here, decisions downstream

This phase installs the **mechanism** and stops: the Tailwind v4 pipeline, the
token variables shadcn generates, `@theme`, `cn()`, and the font singleton. It
does not decide a palette, a type scale, or a spacing rhythm.

That split isn't modesty, it's sequencing. `screen-creator-bootstrap` builds the
project's design system by **harvesting what the code already renders** —
repeated colors, spacing clusters, variant names — into `docs/design-system/`,
and then `screen-creator` and `component-checker` enforce it. A brand palette
invented at bootstrap would be a fake baseline for that harvest to discover:
values nobody chose, indistinguishable from values someone did.

So:

- **Keep shadcn's generated tokens as they are.** Change a value only when the
  user hands you a concrete one (a brand hex, a font file, a radius). Leaving
  the defaults visible is what makes later drift detectable.
- **Never create `docs/design-system/`.** That folder existing means "someone
  has been here" to the harvest, and it refuses to overwrite — a seeded stub
  would permanently block the real design system from ever being written.
- **If it already exists, it wins.** Read it and write its documented values
  into `:root` / `.dark` / `@theme` instead of the shadcn defaults, then say in
  the report which tokens came from there. A repo can also arrive with plumbing
  and no design system at all; that's the normal state after this skill runs.

## Order of operations (this is the whole trick)

`shadcn init` inspects the project and writes tokens into whichever CSS file it
finds. Move the file to the house location **first**, so init's output lands
where it belongs and no second CSS file is ever created.

1. `mv src/app/globals.css src/styles/globals.css` (if `create-next-app` didn't
   emit one, create it with a single line: `@import "tailwindcss";`)
2. In `src/app/layout.tsx`, change the import to `@/styles/globals.css`
3. `pnpm dlx shadcn@latest init --cwd <WEB_ROOT> --no-monorepo -b radix -p nova --yes`
4. Patch `components.json` to the house aliases (table below)
5. `mv src/lib/utils.ts src/helper/utils.ts` and `rm -r src/lib`
6. `pnpm dlx shadcn@latest add button input label`

**`--yes` does not make init non-interactive** — it only skips the confirmation
step. Two selection prompts still block, and in a headless run the command hangs
on the first one with no error:

- *Select a component library* → `-b base | radix | aria`
- *Which preset would you like to use?* → `-p nova | vega | maia | lyra | mira | luma | sera | rhea`

`-b radix -p nova` is the house pick: the convention's dependency list names the
classic Radix-era companions (`class-variance-authority`, `clsx`,
`tailwind-merge`, `lucide-react`), and Nova is the Lucide/Geist preset that
matches. `--defaults` is the CLI's own shortcut (Base UI + `base-nova`) and is a
fine substitute if the project prefers Base UI — but decide once. Re-initializing
later needs `--force` and rewrites the token block.

Preset names drift between CLI versions. If `-p nova` errors, the message lists
the valid ones (`Invalid preset: x. Available presets: …`) — take one from there
rather than guessing, and note the substitution in the report.

`--no-monorepo` matters on the `apps/web` path: the CLI detects
`pnpm-workspace.yaml` and otherwise offers to scaffold a shared `packages/ui`
workspace, which directly contradicts the rule that all UI lives in
`src/atomics/`. If your CLI version doesn't know the flag, run init interactively
and decline the monorepo prompt.

Init also runs an "Updating fonts" step (the Nova preset wires Geist). If it
touched `layout.tsx`, move the font call into `src/styles/fonts.ts` so the
singleton rule below still holds. Init maps only `--font-sans` in `@theme inline`; when
`fonts.ts` exports a mono font (the placeholder below does), add `--font-mono: var(--font-mono);`
beside it, or `font-mono` silently falls back to Tailwind's default stack.

**Check where init put the `shadcn` package.** It adds its own CLI to
`dependencies`, which ships a build-time tool in the production bundle. Move it
to `devDependencies` — it is only ever invoked as `pnpm dlx shadcn add`.

**Then re-run `pnpm install` (no `--frozen-lockfile`).** Moving a package between `dependencies`
and `devDependencies` changes that importer's block in `pnpm-lock.yaml`, so a hand-edit to
`package.json` alone leaves the lockfile stale — and every Dockerfile in infra.md installs with
`--frozen-lockfile`, which then dies with:

```
ERR_PNPM_OUTDATED_LOCKFILE  Cannot install with "frozen-lockfile" because
pnpm-lock.yaml is not up to date with apps/web/package.json
```

Local `pnpm dev`, typecheck, lint, and `next build` all stay green with the stale lockfile, so
this survives all the way to the phase 10/11 docker gate before it surfaces. Commit the refreshed
lockfile with the `package.json` change, never one without the other.

## `components.json`

Init writes CLI defaults (`@/components/ui`, `@/lib/utils`). Patch these keys:

| key | house value | why |
|---|---|---|
| `rsc` | `true` | App Router server components |
| `tsx` | `true` | TypeScript |
| `tailwind.config` | `""` | Tailwind v4 has no JS config — it's CSS-first |
| `tailwind.css` | `src/styles/globals.css` | must match the layout's import *character for character* |
| `tailwind.cssVariables` | `true` | semantic tokens (`background`, `primary`, …) |
| `aliases.ui` | `@/atomics/ui` | where `shadcn add` writes primitives |
| `aliases.components` | `@/atomics/components` | shared compositions; also drives CLI import rewriting |
| `aliases.utils` | `@/helper/utils` | `cn()` lives in `helper/`, there is no `src/lib` |
| `aliases.hooks` | `@/hooks` | |
| `aliases.lib` | `@/helper` | keeps any CLI-generated lib file out of a new `src/lib` |

Aliases must agree with `tsconfig.json` `paths`. Changing one and not the other
produces imports that typecheck in the editor and fail at build.

## The UI root (§2.7)

```
src/atomics/
├── ui/          # shadcn CLI output only — primitives
└── components/  # shared compositions built from ui/ — files kebab, exports Pascal
```

- No `src/components/`. If it reappears, a shadcn command ran before the alias
  patch — move the files and re-check `components.json`.
- Dependency direction: `atomics/ui` → nothing, `atomics/components` →
  `atomics/ui`, pages → both. A primitive importing a composition is a cycle
  waiting to happen.
- `atomics/components` holds presentation only. Domain fetching there turns a
  "shared" component into one that can only be used on one screen.
- Add primitives when a screen needs them. Installing the whole catalog now
  means reviewing dozens of files nobody imports.

## CSS single-entry rules

Keep shadcn's generated `:root` / `.dark` / `@theme inline` / animation import
blocks intact and change only brand values. The token system is a coherent set;
hand-rewriting it is how projects end up with colors that don't respond to dark
mode.

1. One CSS file: `src/styles/globals.css`. Never also `src/app/globals.css`.
2. One import site: the root layout. Not in child layouts, pages, or components.
3. v4 syntax only — `@import "tailwindcss"`. Never the v3 `@tailwind
   base/components/utilities` trio, and no `tailwind.config.js`.
4. One animation library — whichever the CLI installed (`tw-animate-css`).
   Never alongside v3's `tailwindcss-animate`.
5. Custom CSS goes inside `@layer base { … }`. Bare selectors at the top level
   outrank Tailwind utilities and produce "my class doesn't apply" bugs.
6. Tailwind compiles through the `@tailwindcss/turbopack` loader that `create-next-app`
   wires into `next.config.ts` (build-config.md). No `postcss.config`, no
   `autoprefixer` pipeline.
7. Dark mode is the class strategy (`@custom-variant dark` + `.dark`). Don't
   also enable the media strategy.

Font variables plug into the same file:
```css
@theme inline {
  --font-sans: var(--font-sans), system-ui, sans-serif;
  --font-mono: var(--font-mono), ui-monospace, monospace;
}
```

**Mark the slot in the file itself.** Everything above is a rule that lives in
this skill; the repo that ships shows a stock shadcn stylesheet with nothing
saying "this is the one place tokens go." Put a short header at the top of
`globals.css`, above shadcn's blocks, so the next person — or
`screen-creator-bootstrap`'s harvest — lands in the right file without guessing:

```css
/* Design tokens live here and only here.
 * :root / .dark  → semantic color variables (shadcn init generated these)
 * @theme inline  → the Tailwind token mapping, incl. --font-* from @/styles/fonts
 * Brand values (palette, radius, type scale) replace the defaults in place —
 * don't add a second stylesheet, and don't hardcode hex or font-family in
 * components. When a design-system doc exists (docs/design-system/, from
 * design-system-import or screen-creator-bootstrap's harvest), this file is
 * where its decisions get applied; until then this file is the source.
 */
```

Keep it factual and short. It's a signpost for whoever fills the values in, not
documentation of the design system — that lives in `docs/design-system/`, which
this skill never creates.

## `helper/` (§2.1)

`shadcn init` generates `cn()`; it just needs to live in the house location. Keep
whatever body the installed CLI wrote. shadcn 4.x writes a one-line re-export of its
`cn` package (drop-in for `clsx` + `tailwind-merge`); older CLIs write the function:

```ts
// src/helper/utils.ts (shadcn 4.x)
export { cn } from "cn";
```

```ts
// src/helper/utils.ts (older CLIs)
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

House code (screens, `atomics/components`) imports `cn` from `@/helper/utils`. Kit files
in `atomics/ui` keep the import the CLI generated: on shadcn 4.x the registry item itself
says `import { cn } from "cn"` (checked 2026-09-23 with `shadcn view badge` on 4.21.0), so
`aliases.utils` never reaches them. Do not rewrite kit files to the alias; the next
`shadcn add` would bring the package import back.

```ts
// src/helper/formatters.ts — every display-string / parse conversion lands here
export function formatKRW(amount: number): string {
  return new Intl.NumberFormat("ko-KR", { style: "currency", currency: "KRW" }).format(amount);
}

export function parseAmountInput(raw: string): number | null {
  const n = Number(raw.replace(/,/g, "").trim());
  return Number.isFinite(n) ? n : null;
}
```

Two files, and they stay two. When something doesn't obviously fit, pick between
`formatters` (display/parse) and `utils` (everything else) rather than adding a
third file — domain logic belongs in `api/<domain>` anyway. Seed
`formatters.ts` only with what the project will actually call; a single-caller
helper should stay inline (§9.5).

## Assets + icon barrel (§2.8)

```
src/assets/
├── icons/           # kebab-case *.svg  +  index.ts (the registry)
├── images/          # kebab-case raster, imported statically for next/image
└── fonts/           # *.woff2 (§2.9)
```

```ts
// src/assets/icons/index.ts — new icons are registered here and nowhere else
// import ChevronRight from "@/assets/icons/chevron-right.svg";
// export { ChevronRight };
export {};   // empty barrel until the project has a brand icon
```

Screens import `{ ChevronRight } from "@/assets/icons"`, never a raw `.svg`
path. File names are kebab, exports are Pascal. Generic UI icons come from
`lucide-react`; the barrel is for brand and custom marks. Three pieces make this
work and all three are already in place: the Turbopack SVGR rule (phase 3),
`svg.d.ts` (phase 3), and the `include` order (phase 3).

## Font singleton (§2.9)

`next/font` is called in exactly one module. Re-calling `localFont` in a layout
creates a second font instance and a second preload.

```ts
// src/styles/fonts.ts — with brand files in src/assets/fonts/
import localFont from "next/font/local";

export const fontSans = localFont({
  src: [{ path: "../assets/fonts/BrandSans-Variable.woff2", style: "normal", weight: "100 900" }],
  variable: "--font-sans",
  display: "swap",
  fallback: ["system-ui", "Segoe UI", "Arial", "sans-serif"],
  preload: true,
});

export const fontVariables = `${fontSans.variable}`;
```

No brand files yet? Use a Google font — same module, same `--font-*` contract,
so swapping later touches one file:

```ts
// src/styles/fonts.ts — placeholder until brand fonts arrive
import { Geist, Geist_Mono } from "next/font/google";

export const fontSans = Geist({ subsets: ["latin"], variable: "--font-sans", display: "swap" });
export const fontMono = Geist_Mono({ subsets: ["latin"], variable: "--font-mono", display: "swap" });
export const fontVariables = `${fontSans.variable} ${fontMono.variable}`;
```

Never point `localFont` at a `.woff2` that doesn't exist — the build fails with
a confusing module-resolution error. Never load fonts via a CDN `<link>`; that
gives up the build-time self-hosting `next/font` exists for.

## Gate

- `pnpm dlx shadcn@latest add button` writes `src/atomics/ui/button.tsx`, and
  `src/components/` and `src/lib/` do not exist. Together that proves the `ui` alias
  and the utils relocation. The button's `cn` import proves nothing on shadcn 4.x
  (it comes from the `cn` package whatever `aliases.utils` says); on older CLIs it
  must read `@/helper/utils`.
- `src/helper/utils.ts` exports `cn`, and `pnpm --filter web typecheck` passes, which
  proves the `@/*` paths agree with `components.json`.
- Exactly one `globals.css` in the tree, imported once (grep for
  `globals.css`).
