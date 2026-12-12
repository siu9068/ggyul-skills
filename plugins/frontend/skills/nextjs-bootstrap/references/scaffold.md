# Phase 1 · Scaffold + workspace wiring (§2.1, §15.3)

`WEB_ROOT` came from phase 0: `.` (standalone) or `apps/web` (monorepo).

## A. Monorepo path — repo-root files first

Write these **before** the first `pnpm install`, then create the app inside.
Skip any file that already exists (a repo bootstrapped by `nestjs-bootstrap`
already has all three) — merge missing fields instead of rewriting.

`pnpm-workspace.yaml`
```yaml
packages:
  - 'apps/*'
  - 'packages/*'
injectWorkspacePackages: true
```
> `injectWorkspacePackages` only matters if a NestJS `apps/api` shares this repo (its
> production Dockerfile runs `pnpm deploy --prod`, which fails without it). It has to
> be present **when the lockfile is first written** — adding it later needs a plain
> `pnpm install` to rewrite the lockfile, or frozen-lockfile installs fail
> `ERR_PNPM_LOCKFILE_CONFIG_MISMATCH`. Cheap now, painful later, so write it either
> way. **It goes in `pnpm-workspace.yaml`, never `.npmrc`:** pnpm 11 ignores the
> `.npmrc` spelling (`pnpm config get injectWorkspacePackages` prints `undefined`, deploy
> fails `ERR_PNPM_DEPLOY_NONINJECTED_WORKSPACE`; measured 2026-09-23 on 11.21.0). If an
> existing repo has it only in `.npmrc`, add the yaml key and say so in the report;
> the `.npmrc` line and any Dockerfile `COPY … .npmrc` belong to the other app.

`package.json` (repo root)
```jsonc
{
  "name": "monorepo-root",
  "private": true,
  "packageManager": "pnpm@<PNPM_VERSION>",  // write the host's `pnpm -v`: corepack runs exactly this version in Docker
  "engines": { "node": "<NODE_LTS>.x" },     // NODE_LTS from phase 0, the latest LTS major; keep a pin the repo already has
  "scripts": {
    "dev": "pnpm --filter web dev",
    "build": "pnpm --filter web build"
  }
}
```

`packages/contracts` — the FE/BE shared types (§6.1). **If the directory already
exists, never rewrite it**, and skip the block below. A backend bootstrap wrote it,
and axum and FastAPI generate it: `pnpm codegen:api` writes `src/api.d.ts` from the
OpenAPI document, so a hand-written `src/index.ts` from here would replace axum's alias
file or shadow FastAPI's `types` entry. Phase 7 (api-layer.md) decides where the
frontend imports the shared names from. Create it only if absent:
```jsonc
// packages/contracts/package.json
{ "name": "@app/contracts", "version": "0.0.0",
  "main": "src/index.ts", "types": "src/index.ts" }
```
```ts
// packages/contracts/src/index.ts — the two shapes both guides already agree on
export interface PaginationMeta { limit: number; offset: number; total: number; }
export interface Paginated<T> { data: T[]; pagination: PaginationMeta; }
export interface ApiErrorBody {
  statusCode: number;
  code?: string;                // machine-readable branch code
  message: string | string[];   // ValidationPipe errors arrive as an array
  path: string;
  timestamp: string;
}
```

**Turborepo** (§15.3 names it; `pnpm --filter` alone also works). Add it when
you created the workspace in this run: root devDep `turbo` plus

```jsonc
// turbo.json
{ "$schema": "https://turbo.build/schema.json",
  "tasks": {
    "build":     { "dependsOn": ["^build"], "outputs": [".next/**", "!.next/cache/**"] },
    "lint":      {}, "test": {}, "typecheck": {}
  } }
```
**If the root `package.json` already has build/dev scripts, do not touch them —
on any run.** Those belong to whoever bootstrapped the workspace, and
`pnpm --filter api... build` is not interchangeable with `pnpm -r build`: the
first respects dependency order for one app, the second runs everything. A
frontend bootstrap changing another app's build command is out of scope even
when the change looks like an improvement, and even when a previous run left it
in the report as a suggestion. Suggest it again; don't act on it. Only an
explicit instruction from the user unlocks that edit.

This is the single most likely place for a re-run to drift, because the
"remaining work" from run 1 reads like a to-do list to run 2. It isn't — it's a
list of decisions that belong to the user.

A root with no `dev`/`build` at all is a different case. An axum or FastAPI root
carries only `codegen:api`, and the cargo/uv backend never runs through pnpm. Add the
`dev` and `build` keys from the template above as missing fields, leave `codegen:api`
as it is, and skip the question below.

**So ask once, here, instead of deferring it forever.** When root `dev`/`build`
scripts exist and none of them reaches the web app, `pnpm dev` at the root silently
starts only the backend — a papercut every developer on the repo hits. Put the
choice to the user while you're in this phase and act on the answer:

> Root `package.json` has `dev`/`build` pointing at `apps/api` only. Add a
> `dev:web` script (and leave the existing ones untouched), or leave the root
> alone and run the frontend with `pnpm --filter web dev`?

```jsonc
// what "yes" writes — additive, existing scripts unchanged
"dev:web": "pnpm --filter web dev"
```

A "leave it alone" answer is final: record it in the report and don't re-ask on
the next run. Without asking, run 1 files it as a suggestion, run 2 reads that
suggestion as work, and the skill stops being idempotent.

## B. Create the app (both paths)

```bash
# monorepo — create the parent dir first, or the CLI dies with "path is not writable"
mkdir -p apps
pnpm create next-app@latest apps/web \
  --ts --tailwind --eslint --app --src-dir --import-alias "@/*" \
  --use-pnpm --empty --skip-install --no-cache-components

# standalone (run in the target directory's parent, or pass ".")
pnpm create next-app@latest <name> \
  --ts --tailwind --eslint --app --src-dir --import-alias "@/*" \
  --use-pnpm --empty --skip-install --no-cache-components
```

- Any `--flag` puts the CLI in non-interactive mode, so it won't prompt.
- `--empty` skips the demo landing page — phase 5 writes the real shell.
- `--skip-install` because phase 2 adds more deps and installs once.
- No `--turbopack` flag: Turbopack is the default bundler in Next 16.
- `--no-cache-components` because the CLI turns Cache Components on by default since 16.4
  (`cacheComponents: true` and `partialPrefetching: true` in `next.config.ts`), and this
  convention keeps it off (SKILL.md, Part B). The CLI also writes an `AGENTS.md` by default; keep it.
- The CLI's `README.md` describes `npm run dev` on port 3000. Replace it with this app's real
  commands (`pnpm --filter web dev|lint|typecheck|test|build` in a monorepo, plain `pnpm …`
  standalone), the port from `WEB_PORT` in the root `.env`, and the one-`.env` rule (api-layer.md).
- Phase 2 aligns Node types with the selected runtime and checks TypeScript compatibility.
  Standalone, add `"engines": { "node": "<NODE_LTS>.x" }` using the phase 0 major
  when `WEB_ROOT/package.json` has no project pin.
- If a flag errors out (the CLI's option set moves), run
  `pnpm create next-app@latest --help` and map to the current names rather than
  guessing — then note the substitution in the report.

**Monorepo: delete the `packageManager` field the CLI wrote into `apps/web/package.json`.**
The root `package.json` already carries it, and a second pin drifts the day the root one moves.

**Monorepo: delete the nested `pnpm-workspace.yaml` the CLI just wrote.**
`create-next-app` emits `apps/web/pnpm-workspace.yaml` (it assumes it's making a
standalone project), and a workspace file inside a package **shadows the root
one** — pnpm then treats `apps/web` as its own workspace root and
`@app/contracts: workspace:*` stops resolving. Remove it, and if it carried build-script
answers (commonly `sharp`, `unrs-resolver`), merge them into the root
`pnpm-workspace.yaml` before deleting. On pnpm 11 they are an `allowBuilds` map; keep
every entry the root already has (`@scarf/scarf` from the api, for instance):

```yaml
# pnpm-workspace.yaml (root), after merging
packages:
  - 'apps/*'
  - 'packages/*'
allowBuilds:
  sharp: false
  unrs-resolver: false
injectWorkspacePackages: true
```

Without the answers pnpm 11 stops every install with `ERR_PNPM_IGNORED_BUILDS`,
including the Dockerfile's `--frozen-lockfile` install. pnpm 10 wrote the same answers as
an `ignoredBuiltDependencies` list; the root `packageManager` above is what decides which
spelling the Docker build reads, so keep it equal to the host's `pnpm -v`.

The app's package name comes from the directory, so the monorepo filter is
`--filter web`. If it isn't, use the actual `name` from `WEB_ROOT/package.json`
in every later command.

**An existing contracts file is backend-owned. Add to it; never alter it.** This holds
for a hand-written package (NestJS: no `src/api.d.ts`). A generated package gets no
additions at all; its missing names go in `src/api/types.ts` instead (api-layer.md). If
`UserSummary.id` is already `number`, the frontend adapts — the backend entity
(`@PrimaryGeneratedColumn()`) is what makes it a number, and "correcting" it
here breaks that app's compile while your own typecheck stays green. When a
shape you need genuinely disagrees with what's there, stop and report the
conflict instead of picking a side.

The flip side matters just as much: **what you add has to be imported by the
frontend**, or the monorepo path bought nothing. A contracts package with zero
consumers passes every gate in this skill and still lets FE and BE drift —
exactly the failure it exists to prevent. Phase 9's auth seed is where the first
real consumer comes from, and phase 10 checks that it's there.

**Monorepo only** — add the contracts dependency:
```jsonc
// apps/web/package.json
{ "dependencies": { "@app/contracts": "workspace:*" } }
```

## C. Gitignore

`create-next-app` writes an app-level `.gitignore`. On the monorepo path make
sure the repo root ignores `node_modules`, `.next`, `.turbo`, and `.env*` with a
`!.env.example` negation under it — the root is where both files now live (§7.2,
api-layer.md), so the negation has to be there too or the example never gets
committed. Leave `WEB_ROOT/.gitignore`'s blanket `.env*` as generated; nothing under
`apps/web` is meant to be committed any more.

## Gate

- `WEB_ROOT/package.json` and `WEB_ROOT/src/app/layout.tsx` exist.
- Monorepo: `pnpm -r ls` resolves without error and lists both `web` and
  `@app/contracts`.

## Idempotency

An existing Next app in `WEB_ROOT` means resume: **do not** re-run
`create-next-app` over it. Verify `src/`, the `@/*` alias, and Tailwind are
present; whatever is missing gets fixed by phases 3–4 rather than by
re-scaffolding.
