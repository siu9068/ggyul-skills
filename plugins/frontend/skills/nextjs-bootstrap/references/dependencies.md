# Phase 2 · Dependencies (§1)

Run from the repo root. Monorepo prefixes every command with `--filter web`.

## Version policy: newest that the stack accepts

`create-next-app@latest` brings the newest Next together with the React, Tailwind and ESLint
versions that release was cut against. Keep those as the CLI wrote them. Everything this skill
adds installs without a version, so pnpm takes the newest, and the peer ranges then decide what
steps down:

- **`pnpm peers check` names the step-downs.** It reads the lockfile and exits non-zero with one
  block per conflict:
  ```
  ✕ unmet peer typescript
    Installed: 7.0.2
    Wanted:
      ">=4.8.4 <6.1.0":
        typescript-eslint@8.74.0
  ```
  Re-add the named package on the newest major that every `Wanted` range accepts
  (`pnpm --filter web add -D 'typescript@^6'`) and run the check again, until it prints
  `No peer dependency issues found`. Do not quiet it with `peerDependencyRules` or an override.
  In a monorepo the check covers the whole lockfile: a block that names only another app's
  packages belongs to that app, so report it and leave it.
- **Two ranges the CLI writes are behind this stack:** `"typescript": "^5"` and
  `"@types/node": "^20"`. Raise both with
  `pnpm --filter web add -D typescript@latest @types/node@^<NODE_LTS>` and let the check step
  `typescript` down, to `^6` on 2026-12-01.

## Runtime

```bash
pnpm --filter web add @tanstack/react-query zustand zod
```

`next`, `react`, `react-dom`, `tailwindcss`, `@tailwindcss/turbopack`, and
`typescript` + `@types/*` already came from `create-next-app`.

**`typescript` lands on `^6` (6.0.3 today). TS 7 breaks `eslint` outright — verified, not theoretical.**
`eslint-config-next` requires `typescript-eslint`, which **throws while loading** on TS 7:

```
Error: typescript-eslint does not support TS 7.0.
  at typescript-eslint/dist/index.js:52:11
  ← required by eslint-config-next/dist/index.js:5:64
Exit status 2
```

`typescript-eslint` declares `peerDependencies.typescript: ">=4.8.4 <6.1.0"` (8.67.0, and still 8.74.0 on 2026-12-01), and pnpm
installs across that mismatch with only a warning — so the break surfaces at lint time, not at
install time. Reproduced on Next 16.3.2 + eslint 9.39.5 + typescript 7.0.2 (`pnpm --filter web
lint` → exit 2); the same tree on typescript 6.0.3 lints clean (exit 0). This is why phases 3
and 11 gate on lint: **TS 7 cannot pass them**, no matter how green `next build` is.

TS 6 is stable at 6.0.3 despite npm's `beta` dist-tag still pointing at `6.0.0-beta`.

Everything below is why TS 7 is tempting and what it would additionally require — keep it for
context, but the lint gate above settles the choice until `typescript-eslint` ships TS 7 support.

**TypeScript 7 would also need Next ≥ 16.2.11 — check the pair, not just the TS version.**
TS 7 is the native (Go) port: it ships the `tsc` executable and *drops the programmatic
compiler API*. Next uses that API both to load a `next.config.ts` and to typecheck during
`next build`, so on an older Next the failure is a build error, not a type error:

```
TypeScript 7.0.2 is not supported by this version of Next.js. The TypeScript 7 native
compiler does not provide the JavaScript compiler API that Next.js requires. Install
TypeScript 6 (e.g. npm install --save-dev typescript@^6) or upgrade to a Next.js
v16.2.11 or later to get support for TypeScript 7.
```

On Next 15 with a `next.config.ts` it is even less legible — `Failed to load
next.config.ts … TypeError: Cannot read properties of undefined (reading 'fileExists')`
— because the config loader hits the missing API before the friendly check runs. Verified
green on **Next 16.3.2 + typescript 7.0.2** (`next build` clean, `next.config.ts` loaded,
typecheck 225ms) — but that check covered `next build` and typecheck only, never `eslint`,
which is how the lint break above went unnoticed.

The backend lands in the same place for a different reason: `nestjs-bootstrap` **cannot** take
TS 7 either — `@nestjs/cli` refuses it outright. So in a monorepo holding both, `apps/web` and
`apps/api` are **both on TS 6**, and a single root pin is fine. shadcn's runtime
companions (`class-variance-authority`, `lucide-react`, `tw-animate-css`, plus `cn` on
shadcn 4.x or `clsx` + `tailwind-merge` on older CLIs) are installed by `shadcn init` in phase 4 —
installing them by hand first only risks a version that disagrees with the CLI's
output.

## Dev

```bash
pnpm --filter web add -D vitest @svgr/webpack prettier eslint-config-prettier
```

- `vitest` — the only test runner (§16). No jsdom, no React Testing Library:
  this convention tests API/hook/form **objects**, never rendered components.
- `@svgr/webpack` — the loader behind `turbopack.rules` so `*.svg` imports
  become React components (§2.8). Dev-only; it runs at build time.
- `prettier` + `eslint-config-prettier` — formatting is the formatter's job,
  linting is ESLint's (§15.4). Biome instead of both is a fine substitute if the
  user asks; don't run both formatters.

## Deliberately not installed

Each of these has a house alternative. Installing one is a convention violation,
not a preference — and once it's in `package.json` the pattern spreads.

| Package | Why not | Instead |
|---|---|---|
| `axios` | duplicate HTTP layer | native `fetch` inside `apiClient` (§6.2) |
| `react-hook-form`, `@hookform/resolvers`, shadcn `<Form>` | pulls a whole form engine into one-screen CRUD | `useState` + zod `safeParse` at submit (§11.1) |
| `@testing-library/*`, `jsdom`, `vitest-axe`, `@vitejs/plugin-react` | UI render tests are out of scope | schema/API/hook object tests (§16) |
| `next-intl` | competes with the base i18n pattern | English-key colocated dictionaries — and only when multi-locale is real (§10.3) |
| `nuqs` | `useSearchParams` covers 1–2 query keys | Next's own hook (§4.3) |
| `@t3-oss/env-nextjs` | overkill for one `NEXT_PUBLIC_*` var | `?? default` guard (§7) |
| `react-markdown`, `rehype-sanitize`, `isomorphic-dompurify` | raw-HTML injection paths | `streamdown`, only if markdown is actually rendered (§9.9) |
| `next-themes` | needed only for a dark **toggle** | `.dark` class alone if the theme is fixed (§10.1) |
| `styled-components`, `emotion` | runtime CSS-in-JS is RSC-incompatible | Tailwind + CSS variables |

Several of these are legitimate later — `streamdown` when markdown appears,
`next-themes` when a toggle ships, `nuqs` when query-param plumbing gets noisy.
The rule is "not at bootstrap", not "never".

## Gate

- `pnpm install` exits 0.
- `pnpm peers check` prints `No peer dependency issues found`, or only blocks that name
  another app's packages.
- `pnpm --filter web why react` shows a single version (a second React copy
  breaks hooks at runtime and is invisible until the app boots).
- `grep -E '"(axios|react-hook-form|next-intl|jsdom)"' WEB_ROOT/package.json`
  finds nothing.

*Fallback:* a resolver error stops the run. Everything downstream compiles
against these versions, so a "mostly installed" tree produces confusing type
errors three phases later.
