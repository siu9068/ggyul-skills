# Phase 3 · Build config (§10.4, §10.5)

All files under the api root (`apps/api/` in monorepo mode, the repo root standalone — layout.md).

## tsconfig.json

```jsonc
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "nodenext",               // CJS output (no "type":"module" in package.json); node16 refuses Nest 12's ESM-only packages — see below
    "moduleResolution": "nodenext",
    "esModuleInterop": true,            // pino-http's Options type needs it — else TS2353 on pinoHttp.level (observability.md)
    "emitDecoratorMetadata": true,      // NestJS/TypeORM decorators — required
    "experimentalDecorators": true,     // required
    "strict": true,                     // new projects start strict
    "isolatedModules": true,            // vitest transpiles file-by-file; this is the honest guard (nest new sets it too)
    "skipLibCheck": true,               // else upstream .d.ts (thread-stream via pino) breaks the build
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "declaration": false,
    "sourceMap": true,
    "outDir": "./dist",
    "rootDir": ".",                     // nest new sets it; build.json narrows it to src
    "types": ["node", "vitest/globals"] // vitest globals (describe/it/expect) — no typeRoots, or TS2688 on 'vitest/globals'
  },
  "exclude": ["node_modules", "dist"]
}
```

**Why these extras (verified against `typescript@6.0.3` — the newest TS the Nest CLI accepts, see
dependencies.md — plus a pnpm install):**
- **No `baseUrl`.** It contradicts §10.4's "no aliases" stance, so it's dropped anyway; and from
  the TS 6 native-port line on, a standalone `baseUrl` is a deprecation *error* (TS5101).
- **`module` + `moduleResolution: "nodenext"`** — under TS 6 the old `node10` value is a hard
  **TS5107** error (*"Option 'moduleResolution=node10' is deprecated and will stop functioning in
  TypeScript 7.0"*), which fails `nest build` before it compiles a single file. `node16` is out
  too: every `@nestjs/*@12` package is ESM-only, and `node16` models a Node that cannot
  `require()` ESM, so each import site fails with **TS1479** (*"The current file is a CommonJS
  module whose imports will produce 'require' calls; however, the referenced file is an ECMAScript
  module"*). `nodenext` models Node ≥ 22.12, where `require(esm)` is native, and still keeps CJS
  output — `package.json` has no `"type": "module"`, `dist/main.js` starts with `"use strict"`.
  Set both keys together: TS requires `module: nodenext` when `moduleResolution` is `nodenext`.
- **`isolatedModules: true` + `rootDir: "."`** — neither is strictly required on this stack
  (verified: removing both still builds and tests), but `nest new` 12 ships both and vitest
  transpiles one file at a time, so `isolatedModules` is the guard that matches how tests
  actually run. `tsconfig.build.json` narrows `rootDir` back to `./src` so `dist/main.js` lands
  where the Dockerfile expects.
- **`esModuleInterop: true`** — `nestjs-pino`'s `pinoHttp` option resolves through pino's CJS
  types; without it the `LoggerModule.forRoot({ pinoHttp: { level } })` call in observability.md
  fails to compile with **TS2353** ("`level` does not exist"). `nest new` ships this flag anyway.
- **`skipLibCheck: true`** — without it, `tsc` type-checks dependency `.d.ts` files and
  a `thread-stream` (pulled by pino) vs `@types/node` mismatch fails the build (TS2694).
- **`types: ["node", "vitest/globals"]` and no `typeRoots`** — under pnpm + TS 6 ambient
  globals are *not* auto-included, so every `*.spec.ts`/`*.e2e-spec.ts` fails `tsc` with "Cannot
  find name 'describe'" without the entry. A custom `typeRoots` makes TS skip the
  `node_modules/vitest` lookup (**TS2688: Cannot find type definition file for 'vitest/globals'**),
  so the old `typeRoots` line is gone, not moved. vitest itself never type-checks specs — `tsc
  --noEmit` over the whole tree is the only spec typecheck, which is why it stays in the Phase 13
  gate.

## tsconfig.build.json

`nest build` (and the Phase 3 typecheck gate) must target a config that **excludes
tests** — otherwise it compiles `test/*.e2e-spec.ts`. Ship the standard split, like
`nest new` does:

```jsonc
{
  "extends": "./tsconfig.json",
  "compilerOptions": { "rootDir": "./src" },   // emit dist/main.js, not dist/src/main.js
  "include": ["src"],
  "exclude": ["node_modules", "dist", "test", "**/*.spec.ts", "**/*.e2e-spec.ts"]
}
```
The base `tsconfig.json` (no `include`) still covers the root `generate-migration.ts`
and the test tree for editor/ts-node/vitest; `tsconfig.build.json` is emit-only.

**No path aliases (`paths`).** They aren't rewritten by `tsc`, so they drag in
`tsc-alias` + vitest `resolve.alias` + typeorm CLI resolution; miss one and prod
boots fail while dev looks fine. Domain modules import mostly within their own
folder, so relative paths suffice (§10.4).

`strict: true` consequences handled elsewhere: entity/DTO property init uses
definite-assignment `!` (§7 → persistence.md, common.md); env access uses
`?? 'default'` (config-env.md, persistence.md).

## nest-cli.json

```jsonc
{
  "$schema": "https://json.schemastore.org/nest-cli",
  "collection": "@nestjs/schematics",
  "sourceRoot": "src",
  "compilerOptions": {
    "deleteOutDir": true,
    "assets": [{ "include": "**/*.hbs", "outDir": "dist", "watchAssets": true }]
  }
}
```
Copies non-TS assets (email templates etc.) into `dist`. Never bake secrets in as
assets — inject at runtime (§3).

`sourceRoot` is `src`, the `nest new` default, and it has to stay that way: the asset glob
is resolved under it, so `"."` makes the watcher walk the whole api root, `node_modules`
included. Standalone, `nest build` then prints `Asset watcher failed for ".../**/*.hbs".
EMFILE: too many open files, watch`, writes `dist` and never exits (`timeout 90 pnpm build`
ended 124; with `src` it exits 0; measured 2026-12-02 on @nestjs/cli 12.0.15), and the
Dockerfile's `RUN pnpm build` would hang the same way.

## package.json scripts (api root)

```jsonc
"scripts": {
  "start:dev": "nest start --debug 0.0.0.0:9229 --watch",
  "start:prod": "node dist/main",
  "build": "nest build",
  "lint": "oxlint --type-aware src/ test/",          // nest new 12 default; add --deny-warnings if warnings (e.g. no-unused-vars) must fail CI
  "format": "prettier --write \"src/**/*.ts\" \"test/**/*.ts\"",
  "format:check": "prettier --check \"src/**/*.ts\" \"test/**/*.ts\"",
  "test": "vitest run --passWithNoTests",            // vitest exits 1 on zero spec files otherwise (Phase 11 gate needs 0-tests to pass)
  "test:watch": "vitest",
  "test:cov": "vitest run --coverage",
  "test:e2e": "vitest run --config ./vitest.config.e2e.mts",
  "typeorm": "typeorm-ts-node-commonjs --dataSource src/entities/data-source.ts",
  "migration:generate": "ts-node generate-migration.ts",
  "migration:run": "pnpm typeorm migration:run",
  "migration:revert": "pnpm typeorm migration:revert"
}
```
Node/pnpm versions are pinned at the monorepo root, not here (§10.5). Standalone,
there is no separate root — `packageManager`/`engines` sit in this same file
(layout.md).

## .oxlintrc.json + .prettierrc

Lint is **oxlint** with type-aware rules (`oxlint` + `oxlint-tsgolint`, the `nest new` 12
default) — no ESLint stack. The config is `nest new`'s verbatim; it needs no `sourceType`
for the CJS scaffold and no `--tsconfig` pointer (oxlint finds `tsconfig.json` itself). Verified
on the full decorator-heavy tree (`@Controller`, `@Entity`, `@Catch`, `@HealthCheck`, DI
constructors, `forRootAsync`): zero false positives, so nothing else is turned off.

`.oxlintrc.json`:
```json
{
  "$schema": "./node_modules/oxlint/configuration_schema.json",
  "rules": {
    "typescript/no-explicit-any": "off",
    "typescript/no-floating-promises": "error"
  },
  "env": { "node": true }
}
```
`no-floating-promises` is the one rule that bites the scaffold: a bare `bootstrap();` in
`main.ts` is an error (*"Promises must be awaited, add void operator to ignore"*), and CJS has
no top-level `await`, so `main.ts` ends with **`void bootstrap();`** (bootstrap-app.md). Two
things `nest new` leaves as-is and so does this scaffold: warnings (`no-unused-vars`) exit 0
unless you add `--deny-warnings`; `no-undef` is off, and if you ever enable it add
`"vitest": true` to `env` or every `describe`/`it` is flagged.

`.prettierrc`:
```json
{ "singleQuote": true, "trailingComma": "all" }
```

## Gate

`tsconfig.json` + `tsconfig.build.json` + `nest-cli.json` + `.oxlintrc.json` +
`.prettierrc` present and scripts added.

**Do NOT run a compile/lint gate at this phase — there is no source yet.** `src/` is still
empty here, so *every* `tsc` invocation **including `tsc --showConfig`** (under TS 6 it
runs input discovery, so it is **not** exempt — it errors instead of printing the config) and
`pnpm lint` hard-fail — `tsc` with **`error TS18003: No inputs were found`** and oxlint with
**exit 1 ("No files found to lint. Please check your paths and ignore patterns.")**. That is
the empty-tree state, not a config defect. The real compile+lint gate is **deferred until the source tree is complete**
(the Phase 13 `nest build` / `pnpm lint` run) — between phases 6 and 8 `main.ts`
forward-references `setSwagger`/`AllExceptionsFilter`, so a full typecheck only passes once
those exist. At Phase 13 the typecheck is `tsc --noEmit` over the **whole** tree (base
`tsconfig.json`, tests included) — vitest transpiles specs without type-checking them, so
nothing else ever compiles `*.spec.ts`.
