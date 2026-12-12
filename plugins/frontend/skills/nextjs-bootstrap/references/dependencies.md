# Phase 2 · Dependencies (§1)

Run from the repo root. Monorepo prefixes every command with `--filter web`.

## Version policy: newest that the stack accepts

On a new app use the latest supported LTS for SDKs and the latest compatible stable
release for dependencies without LTS. Keep explicit user choices and existing pins.
Use the selected Node major for `@types/node`. For example, in a new workspace:

```bash
pnpm --filter web add -D typescript@latest "@types/node@^${NODE_LTS}"
pnpm peers check
```

If a package conflicts, select the newest stable version satisfying all reported
peer ranges, then check again. Never suppress the warning with an override.
Report conflicts confined to sibling apps without changing them.

## Runtime

```bash
pnpm --filter web add @tanstack/react-query zustand zod
```

`next`, `react`, `react-dom`, `tailwindcss`, `@tailwindcss/turbopack`, and
`typescript` + `@types/*` already came from `create-next-app`.

Verify both lint and build. A TypeScript version accepted by Next may still
fail while loading `typescript-eslint`. Keep the version compatible with both.
Phase 4 installs shadcn's runtime
companions (`class-variance-authority`, `lucide-react`, `tw-animate-css`, plus `cn` on
shadcn 4.x or `clsx` + `tailwind-merge` on older CLIs). Let `shadcn init` choose those versions.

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
