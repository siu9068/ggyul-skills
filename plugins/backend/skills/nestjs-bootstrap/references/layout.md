# Phase 1 · Layout (§2.1, §10)

Two layouts, decided in phase 0:

- **monorepo** (default) — pnpm workspace; the api lives at `apps/api`, FE/BE shared
  contracts at `packages/contracts`.
- **standalone** — one Nest package; the repo root *is* the api.

**Everything in the other `references/*.md` is relative to the "api root"** —
`apps/api` in monorepo mode, the repo root standalone. Package manager is **pnpm**
either way; build orchestration is plain `pnpm --filter` (no Turborepo — the guide
keeps the toolchain to pnpm workspace only).

---

# Monorepo mode

## Files at repo root

`pnpm-workspace.yaml`: `injectWorkspacePackages` is **required for `pnpm deploy`** (§10.1 Dockerfile).
```yaml
packages:
  - 'apps/*'
  - 'packages/*'
injectWorkspacePackages: true
```

> **This must be the `pnpm-workspace.yaml` key, not `.npmrc`.** pnpm 11 does not read
> this setting from `.npmrc`; an `inject-workspace-packages=true` line there is
> silently ignored: `pnpm config get injectWorkspacePackages` prints `undefined`, the
> lockfile records nothing, and `pnpm --filter api deploy --prod /out` fails
> `ERR_PNPM_DEPLOY_NONINJECTED_WORKSPACE`, so the production image never builds.
> Measured 2026-09-23 on pnpm 11.21.0 in a clean two-package workspace: `.npmrc` gives
> `undefined` and the deploy error; the yaml key gives `true`, `injectWorkspacePackages: true` in the
> lockfile's settings block, deploy succeeds. The setting also has to be present **when
> the lockfile is generated**; adding it later needs one plain `pnpm install` to rewrite the
> lockfile settings, or the Docker `--frozen-lockfile` install fails
> `ERR_PNPM_LOCKFILE_CONFIG_MISMATCH`. So: write it into `pnpm-workspace.yaml` **before**
> the first `pnpm install`. Do not create a `.npmrc` for it.

`package.json` (root)
```jsonc
{
  "name": "monorepo-root",
  "private": true,
  "packageManager": "pnpm@11.21.0",    // corepack pins pnpm — write the host's `pnpm -v`; a 10.x here makes the Docker build run a pnpm that reads allowBuilds differently
  "engines": { "node": "<NODE_LTS>.x" },       // NODE_LTS from phase 0, the latest LTS major; keep a pin the repo already has
  "scripts": {
    "build": "pnpm --filter api... build",   // contracts → api in dependency order (matches Dockerfile)
    "dev": "pnpm --filter api start:dev"
  }
}
```

## packages/contracts

The shared type contract package (§7). Response DTOs in `apps/api` `implements`
these interfaces so an FE/BE mismatch fails at BE compile time.

`packages/contracts/package.json`
```jsonc
{
  "name": "@app/contracts",
  "version": "0.0.0",
  "main": "src/index.ts",
  "types": "src/index.ts"
}
```
`packages/contracts/src/index.ts` — start empty (or one sample interface):
```ts
export interface UserSummary { id: number; email: string; }
```

`apps/api/package.json` depends on it via the workspace protocol:
```jsonc
{ "dependencies": { "@app/contracts": "workspace:*" } }
```

---

# Standalone mode

No `pnpm-workspace.yaml`, no `apps/`, no `packages/contracts` — one package at the
repo root. (The `pnpm-workspace.yaml` phase 2 writes for the build-script answers carries only
`allowBuilds` / `minimumReleaseAgeExclude`, no `packages:` — dependencies.md. It does not
make this a workspace; don't add a `packages:` key to it.) The root fields that live in the monorepo root `package.json`
(`packageManager`, `engines`, `private`) merge into the api's own `package.json`;
the scripts are the ones from build-config.md, unprefixed.

`package.json` (repo root — the only one)
```jsonc
{
  "name": "api",
  "private": true,
  "packageManager": "pnpm@11.21.0",    // corepack pins pnpm — write the host's `pnpm -v`; a 10.x here makes the Docker build run a pnpm that reads allowBuilds differently
  "engines": { "node": "<NODE_LTS>.x" },       // NODE_LTS from phase 0, the latest LTS major; keep a pin the repo already has
  "scripts": { /* build-config.md — start:dev, build, test, migration:* … */ }
}
```

**No `injectWorkspacePackages`.** It exists solely to make `pnpm deploy`
resolve `workspace:*` symlinks; with no workspace links there is nothing to inject,
and the standalone Dockerfile uses `pnpm prune --prod` instead of `pnpm deploy`
(infra.md). Writing it anyway costs a lockfile settings entry for no behavior.

**No contracts package.** `@app/contracts` only earns its keep when a sibling app in
the same repo consumes the types. Standalone, response DTOs are plain classes — pass
`useContracts: false` to `nestjs-domain-module` (phase 12).

## Upgrading to a monorepo later

Not a one-way door — if a Next.js FE joins (`nextjs-bootstrap` wants `apps/web` +
a shared `packages/contracts`), convert:

```bash
mkdir -p apps/api && git mv <src test package.json tsconfig*.json nest-cli.json …> apps/api/
# prepend to the pnpm-workspace.yaml phase 2 wrote (keep its allowBuilds block)
printf "packages:\n  - 'apps/*'\n  - 'packages/*'\ninjectWorkspacePackages: true\n" | cat - pnpm-workspace.yaml > ws.tmp && mv ws.tmp pnpm-workspace.yaml
rm pnpm-lock.yaml && pnpm install                  # regenerate — the old lockfile has no settings block
```
Then split the root fields back out into a `monorepo-root` `package.json` per the
monorepo section above, and switch the Dockerfile to the `pnpm deploy` variant.

---

## Gate

**Monorepo:** `pnpm-workspace.yaml` (with `injectWorkspacePackages: true`), root `package.json`
(packageManager + engines), `apps/api/`, `packages/contracts/` all exist, `pnpm -r ls`
resolves the workspace without error, and `pnpm config get injectWorkspacePackages`
prints `true`.

**Standalone:** a single root `package.json` carrying `packageManager` + `engines`,
**no** `apps/`, and `pnpm ls` runs. No `pnpm-workspace.yaml` yet either — phase 2
creates one for the `allowBuilds` answers, and it must stay a `packages:`-less `allowBuilds` file (see above).

## Idempotency

If the workspace (or the standalone package) already exists, only add what's missing
— e.g. create `apps/api` inside an existing monorepo. Never rewrite an existing root
`package.json` wholesale; merge the needed fields.
