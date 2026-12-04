---
name: nextjs-bootstrap
description: >-
  Bootstraps a new Next.js frontend from scratch on the house convention: Next.js 16 (App
  Router) + React 19 + TypeScript(strict), Tailwind v4 + shadcn/ui under `atomics/`, TanStack
  Query + Zustand, one typed `apiClient` singleton against a separate API server, Vitest contract
  tests, Docker/compose. Standalone, or `apps/web` in a pnpm workspace monorepo when `apps/api`
  from nestjs-bootstrap already exists, sharing `packages/contracts`. Use when the user
  wants to start/set up/scaffold a new Next.js or React frontend with this stack: "새 넥스트 프로젝트
  세팅해줘", "프론트 초기 세팅해줘", "bootstrap a Next.js frontend", "set up apps/web in our monorepo", "이
  컨벤션대로 프론트 만들어줘", "Next 16 + Tailwind + shadcn 스캐폴딩". Do NOT use for: a NestJS/backend project
  (nestjs-bootstrap), adding a screen or component to an already-bootstrapped app
  (screen-creator), generating project-tailored frontend skills (screen-creator-bootstrap),
  AWS-serverless monorepo bootstrap (the `bootstrap` skill), or Vite / pure-SPA / Pages Router
  projects.
---

# Next.js Bootstrap (App Router · Tailwind v4 + shadcn · Query/Zustand)

Scaffolds a frontend that matches the house Next.js convention. This file is the
**control flow**: run the phases in order, pass each phase's **gate**, and stop
(don't cascade) on failure. The actual file contents live in `references/*.md` —
read the referenced file at the top of each phase, then write the files.

If the target repo ships `NEXTJS_CONVENTION_GUIDE.md`, that document wins on any
detail these references don't cover — they are its distilled, executable form.

## Operating principles

- **Sequential with gates.** Phases 0→11 in order. A later phase depends on
  earlier ones (the `(app)` layout can't gate a session before the auth store
  exists). Only advance when the gate passes.
- **Idempotent.** Before writing, check whether the artifact already exists. If
  it does and matches the convention, mark the phase `skipped` and move on.
  Re-running on a half-built project should finish it, not clobber it. The one
  thing you never re-run blindly is `create-next-app` over a populated directory.
- **Stay inside `WEB_ROOT` and the contracts you add.** Files owned by another
  app — the root `package.json` scripts, `apps/api/*`, existing members of
  `packages/contracts` — are read-only here, and a second run doesn't get to
  enact the "you could also…" items the first run reported. Those are the user's
  calls; repeat the suggestion instead of executing it.
- **Fallback = stop + report, never fake.** On a failing gate (install error,
  build error, wrong shadcn output path) do not proceed to dependent phases.
  Report the phase, the exact error, and the smallest next action.
- **Part B stays off.** The convention's Part B (proxy.ts, Server Actions, SSR
  prefetch, t3-env, dynamic SEO, queryOptions factory, `features/`, Cache
  Components, next-intl) is opt-in by design. Scaffold none of it; read
  `references/part-b-gates.md` only if the user describes a trigger for one of
  those gates, and say which gate they tripped before adding anything.
- **Don't install what the convention excludes.** axios, react-hook-form +
  shadcn `<Form>`, @testing-library/*, jsdom, next-intl, nuqs, react-markdown /
  DOMPurify all have a house alternative (`references/dependencies.md`). Adding
  one "because it's standard" is the most common way this scaffold goes wrong.

## Checklist (drive this as your todo list)

| # | Phase | Reference | Gate |
|---|-------|-----------|------|
| 0 | Preflight + **layout choice** | — | host node on the latest LTS major (`NODE_LTS`) or newer, pnpm present, `WEB_ROOT` agreed (standalone `.` vs `apps/web`) |
| 1 | Scaffold + workspace wiring | `references/scaffold.md` | app dir has `src/` + `@/*` alias; monorepo: workspace resolves, `packages/contracts` present |
| 2 | Dependencies | `references/dependencies.md` | `pnpm install` exits 0, single react version, no excluded package installed |
| 3 | Build config | `references/build-config.md` | tsconfig(+include order) · next.config(turbopack svgr) · svg.d.ts · eslint · prettier · scripts; `pnpm typecheck` exits 0 |
| 4 | Styling · assets · fonts | `references/styling.md` | one `src/styles/globals.css`; `components.json` house aliases; a primitive lands in `src/atomics/ui/` |
| 5 | App shell | `references/app-shell.md` | one root layout, `(auth)`/`(app)` groups, `Providers`, error/loading/not-found |
| 6 | Client state (Zustand) | `references/state.md` | authStore is memory-only — nothing persists `accessToken` |
| 7 | API layer + session bootstrap + env | `references/api-layer.md` | single `apiClient` export, `ApiError`, single-flight refresh, `(app)` gated on `bootstrapped`, `WEB_PORT`/`NEXT_PUBLIC_*` appended to the **repo-root** `.env.example` (no `apps/web/.env*`) |
| 8 | Test setup | `references/testing.md` | `vitest run` picks up config (0 tests is fine here) |
| 9 | First feature (auth seed) | `references/first-feature.md` | `api/auth/{types,index}.ts` + tests green, thin login page, form validates via the request schema |
| 10 | Infra | `references/infra.md` | root `docker-compose.yml` (merged, not clobbered) + Dockerfile(+debug) + root `.dockerignore`; `<WEB_ROOT>/public/.gitkeep` exists (the Dockerfile COPYs `public/` and `create-next-app --empty` never creates it); every `NEXT_PUBLIC_*` is a build `ARG` |
| 11 | Verify | — | typecheck + lint + test + build all pass, `pnpm dev` serves `/login`, `docker compose config` clean |

Create one todo per phase so progress is visible and resumable.

## Phase notes (flow control + gates)

**0 · Preflight + layout choice.** This is the branch everything else hangs off.

1. Toolchain: `node -v` and `pnpm -v`. The scaffold targets the **latest LTS major of Node**,
   resolved now and not from memory, because the answer moves every October:
   ```bash
   NODE_LTS=$(node -e 'fetch("https://nodejs.org/dist/index.json").then(r=>r.json()).then(d=>console.log(parseInt(d.find(v=>v.lts).version.slice(1))))' 2>/dev/null || echo 26)
   ```
   (`26` is the offline fallback: Node 26 "Lithium", LTS since 2026-10-28. Next 16's own minimum is
   20.9.) Three places take this value, and every `26` in the references stands for it:
   `engines.node` (`>=26`, scaffold.md), every Dockerfile `FROM node:26-alpine` (infra.md) and
   `@types/node@^26` (scaffold.md). The host's `node -v` major has to be `NODE_LTS` or newer: the
   build and test gates run on the host's Node, and a pass on an older major proves nothing about
   the runtime the project pins (pnpm only prints `Unsupported engine` on every command and
   carries on). On an older host, stop and ask the user to install it with
   their version manager (`nvm install --lts`, `fnm install --lts`); do not switch their default
   Node yourself. A repo that already pins `engines.node` keeps its pin (a backend bootstrap wrote
   it): report it when it sits below `NODE_LTS` and leave raising it to the user. TS: this convention
   runs **`typescript@^6`** (6.0.3 today, where the phase 2 peer check lands it), *not* TS 7. TS 7 passes `next build` and typecheck on
   Next ≥ 16.2.11, but `eslint-config-next` loads `typescript-eslint`, which **throws at require
   time** on TS 7 — so the lint gate in phases 3 and 11 cannot pass at all (dependencies.md).
2. Look at the target directory before asking anything:
   - `apps/api/` or `pnpm-workspace.yaml` exists → **recommend `apps/web`** and
     confirm. The two apps then share `packages/contracts`, which is the whole
     point of the contracts rule (§6.1) — a standalone web app next to an
     existing monorepo re-defines those types and they drift.
   - Empty/greenfield with no workspace → ask: **standalone** (app at the repo
     root) or **monorepo** (`apps/web` + `packages/contracts`, room for
     `apps/api` later). Recommend monorepo only if they mention a backend.
   - A Next app already exists here → this is a *resume*, not a fresh scaffold.
     Skip phase 1's `create-next-app` and let each later phase's idempotency
     check decide what's missing.
3. Record the answer as `WEB_ROOT` (`.` or `apps/web`). **Every path in the
   references is relative to `WEB_ROOT`** unless it says "repo root".

Gate: toolchain present, `WEB_ROOT` decided and stated back to the user.

**1 · Scaffold + workspace wiring.** Read `references/scaffold.md`. Runs
`create-next-app` with the house flags (`--empty` — we write our own layout and
page) and, on the monorepo path, writes `pnpm-workspace.yaml` (with
`injectWorkspacePackages: true`), root `package.json`, and `packages/contracts`. An
existing `packages/contracts` is never rewritten; axum and FastAPI generate theirs. If the
workspace already exists and its root `dev`/`build` scripts only reach the backend, ask
the one question in that file about adding `dev:web` — asking now is what stops it from becoming a
suggestion the next run tries to enact. Gate: `WEB_ROOT/package.json` +
`WEB_ROOT/src/` exist; monorepo also resolves under `pnpm -r ls`.

**2 · Dependencies.** Read `references/dependencies.md`. Add the runtime bundle
(`@tanstack/react-query zustand zod`) and devDeps (`vitest`, `@svgr/webpack`,
prettier). shadcn's runtime companions arrive with its init in phase 4 — don't
pre-install them by hand. Versions follow one rule: install the newest, then
`pnpm peers check` names what has to step down (today `typescript` to `^6`). Gate: install exits 0,
`pnpm why react` shows one version and the peer check finds no issues in the web app. *Fallback:* on a resolver error, stop — every later phase compiles
against these.

**3 · Build config.** Read `references/build-config.md`. Patch the generated
`tsconfig.json` (strict, `moduleResolution: "bundler"`, `plugins:[{name:"next"}]`,
`@/*`, and **`src/types/svg.d.ts` before `next-env.d.ts` in `include`**), write
`next.config.ts` with the Turbopack SVGR rule, `src/types/svg.d.ts`, the flat
ESLint config, `.prettierrc`, and the package scripts. Gate: `pnpm typecheck`
exits 0 — and that script is `next typegen && tsc --noEmit`, because Next 16
generates route types into the gitignored `.next/types` and a bare `tsc` passes
locally while failing on a fresh clone. Note `next lint` was removed in Next 16 —
scripts call `eslint .` directly.

**4 · Styling · assets · fonts.** Read `references/styling.md`. Order matters:
move `globals.css` to `src/styles/` **before** running `shadcn init`, run init
with `--cwd <WEB_ROOT> --no-monorepo` (without that flag the CLI detects the pnpm
workspace and tries to create a `packages/ui` package, which fights the
`atomics/` rule), then patch `components.json` to the house aliases, relocate
`lib/utils.ts` → `helper/utils.ts`, and only then add primitives. Gate: `pnpm
dlx shadcn@latest add button` writes to `src/atomics/ui/button.tsx`, and
`src/components/` and `src/lib/` do not exist. The file's `cn` import is not the proof
any more: shadcn 4.x registry items import it from the `cn` package themselves
(styling.md).

**5 · App shell.** Read `references/app-shell.md`. One root layout (`<html>`
/`<body>`, `fontVariables`, the single `globals.css` import, static `metadata` +
separate `viewport`), the `(auth)` / `(app)` route groups, `providers.tsx`
(`"use client"`, `useState(() => makeQueryClient())`), and the segment files
`error.tsx` / `global-error.tsx` / `not-found.tsx` / `loading.tsx`. Gate: exactly
one root layout, `error.tsx` starts with `"use client"`, `global-error.tsx` ships
its own `<html>`/`<body>`.

**6 · Client state.** Read `references/state.md`. `store/authStore.ts` — access
token in memory, `bootstrapped` flag — plus the server/client/URL state split
that decides where anything else goes. Gate: nothing in `src/store/` persists
`accessToken`; a token in `localStorage` is an XSS payout, so this one is worth
grepping for rather than assuming.

**7 · API layer + session bootstrap + env.** Read `references/api-layer.md`.
`api/api-client.ts` (one `apiClient` object, `ApiError`, and `apiFetch` owning
the cross-cutting concerns: auth header, 401 → single-flight refresh → one
retry, error normalization), the `"use client"` `SessionGate` the `(app)` layout
wraps children in, and `.env.example`. Phase order matters here — the store has
no imports, the client imports the store, the gate imports the client. Gate:
`apiClient` is the only network entry point exported (no `apiGet`/`apiPost`
siblings), `refreshPromise` is module-shared, `(app)` renders nothing until
`bootstrapped`.

**8 · Test setup.** Read `references/testing.md`. `vitest.config.mts` with the `@`
alias, `environment: "node"`, `include: ["src/**/*.test.ts"]`. Gate: `pnpm test`
runs and reports (zero tests is fine — phase 9 fills them).

**9 · First feature (auth seed).** Read `references/first-feature.md`. Seeds one
vertical slice — `api/auth/{types,index}.ts` + colocated tests, a
`hooks/queries/useLogin.ts` mutation, a thin `(auth)/login/page.tsx`, and the
`"use client"` form. This is the proof that the convention actually runs
end to end: schema-owned form validation (§11.1), IME guard (§11.2), a11y
wiring (§11.3), and the mandatory request/response schema tests (§16.1).
It needs no live backend — the tests mock `apiClient`.
Gate: `pnpm test` green, `pnpm typecheck` clean.
*If the user asked for a bare skeleton, skip this phase and say so in the report
— but then say which convention rules are consequently unproven.*

**10 · Infra.** Read `references/infra.md`. Write the multi-stage `Dockerfile`
(+ `Dockerfile.debug`) under `<WEB_ROOT>/docker/`, the root `docker-compose.yml` (`web`
on 3000 — no `db`, a frontend has none), and the root `.dockerignore`. Compose and
`.dockerignore` sit at the **repo root with context `.` in both layouts**; in standalone
mode the repo root *is* `WEB_ROOT`.

Two things this phase gets wrong if rushed. **`NEXT_PUBLIC_*` must be build `ARG`s** —
they are inlined by `next build`, so a runtime `-e` is silently ignored and the browser
keeps the build-time value (api-layer.md); one image therefore cannot serve two tiers.
And **`output: "standalone"` must be set in `next.config.ts`** (build-config.md), or
`.next/standalone` never exists for the runtime stage to copy — note the entrypoint is
`apps/web/server.js` in a workspace build but `server.js` standalone, and the wrong one
fails at container start, never at build.

**If a root `docker-compose.yml` already exists** — the common case here, since
`apps/api` is usually bootstrapped first — merge into it: add only the `web` service,
reuse its `db` and network, never rewrite it wholesale (infra.md → "Merging into an
existing root `docker-compose.yml`"). Gate: images version-pinned (no `latest`), every
`${VAR}` carries a `:-default`, container runs as non-root, pre-existing compose services
survive with no host port bound twice, and the prod image serves `/`.

**11 · Verify.** The final gate — prove it runs, don't assert it:
```
pnpm install
pnpm --filter web typecheck     # or plain `pnpm typecheck` standalone
pnpm --filter web exec eslint .
pnpm --filter web test
pnpm --filter web build
pnpm --filter web dev                   # must print Local: http://localhost:<WEB_PORT>; open /login there
docker compose config                   # from the repo root — where compose lives
```
Then check: `/login` renders the form, `/` (the `(app)` group) shows the session
gate's loading state and does not crash, the build emits no hydration or
`metadataBase` warnings, and `src/components/` does not exist (that directory
reappearing means a shadcn command ran with unpatched aliases). On the monorepo
path also check that **`@app/contracts` is actually imported** by `src/`
(`grep -rn "@app/contracts" src | head`) — a contracts package nobody imports
passes every other gate here and still lets FE and BE drift, which is the one
failure the monorepo path was chosen to prevent. Also confirm `docker compose config`
lists `web` **alongside** any service that was already there — a compose file that lost
the API's services is the phase-10 merge having clobbered instead of merged. Report
which checks passed with evidence. *Fallback:* if the build fails, report the error and
the phase most likely responsible — do not claim completion.

Close the report by naming what the project should reach for next rather than
leaving it implied: `screen-creator-bootstrap` generates repo-tailored screen and
component skills — and owns the design system this scaffold deliberately left
empty — while `nestjs-bootstrap` fills `apps/api` if the monorepo path was chosen
and the backend isn't there yet. Neither runs from here; bootstrapping a frontend
is a complete unit of work on its own.

## Standalone vs monorepo — what actually differs

Only four things. Everything else in `src/` is identical, which is why the
choice is a phase-0 variable and not two skills.

| | standalone (`WEB_ROOT=.`) | monorepo (`WEB_ROOT=apps/web`) |
|--|--|--|
| shared types | `src/api/<domain>/types.ts` only | `packages/contracts` (`@app/contracts`), re-exported by domain types |
| install/run | `pnpm add`, `pnpm dev` | `pnpm --filter web add`, `pnpm --filter web dev` |
| root files | app's own `package.json` | `pnpm-workspace.yaml` (+ `injectWorkspacePackages`), root `package.json`, optional `turbo.json` |
| tsconfig | self-contained | may `extends "../../tsconfig.base.json"` if one exists |

## Out of scope (by convention, §부록)

Auth/authz **policy** (roles, scopes — token storage and refresh shape *are* in
scope, §4.2/§6/§8.2), analytics/error-reporting SDKs, full i18n routing + TMS,
UI/component/E2E/visual-regression tests, and backend contracts or deploy infra.
These are per-project decisions — don't scaffold them and don't flag their
absence as a gap.

**The design system is out of scope too, and it has a specific owner.** This
skill wires the *plumbing* — shadcn's CSS variables, `@theme`, the font
singleton, `cn()` — and stops there. The palette, type scale, spacing rhythm,
and `docs/design-system/` itself belong to `screen-creator-bootstrap`, which
harvests them from what the project actually renders and then hands
`screen-creator` / `component-checker` a system to enforce. Inventing brand
values here would give that harvest a fake baseline to discover. See
`references/styling.md` for what to do when a design system is already present.
