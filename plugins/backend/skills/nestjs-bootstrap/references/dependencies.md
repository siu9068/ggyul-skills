# Phase 2 · Dependencies (§1)

Install into the api root. *Monorepo:* `pnpm add --filter api` (or edit
`apps/api/package.json`, then `pnpm install --filter api...`). *Standalone:* plain
`pnpm add` at the repo root — and no `@app/contracts` workspace dep, there is no
contracts package (layout.md).

## Version policy: newest that the stack accepts

Every package installs at its newest release, and the peer ranges then decide what steps down.
The install lines below carry no hand-written ceiling. A ceiling written here goes stale without
anyone noticing (`vitest@^4` sat here while 5 was out), and a missing one lets a too-new major
through (`@fastify/static` 11 against a `^10` peer).

1. **Framework first.** `npm view @nestjs/core version` gives the newest major, and every
   `@nestjs/*` goes on that one major (`^12` today). These references were measured on 12; on a
   newer major, say so in the report and let the gates decide.
2. **Everything else without a version**, so pnpm takes the newest.
3. **`pnpm peers check` names the step-downs.** It reads the lockfile and exits non-zero with one
   block per conflict:
   ```
   ✕ unmet peer typeorm
     Installed: 1.1.3
     Wanted:
       "^0.2.0 || ^0.3.0":
         typeorm-naming-strategies@4.1.0
   ```
   Re-add the named package on the newest major that every `Wanted` range accepts
   (`pnpm --filter api add 'typeorm@^0.3'`) and run the check again, until it prints
   `No peer dependency issues found`. Do not quiet it with `peerDependencyRules` or an override:
   the range is the library author saying what was tested.
4. **One pin no peer range states:** `fastify`, exact, read off the installed platform-fastify (notes).

What the check stepped down on 2026-12-01 (Nest 12.6.3, pnpm 12.25.1): `@fastify/static` 11 to
`^10`, `typeorm` 1.x to `^0.3`, `typescript` 7 to `^6`. Expect those three until the peers move, and
keep the newer major the day the check stops naming one.

## Minimal runtime bundle

Every `@nestjs/*` package on **major 12** (`^12`). Nest 12 went GA on 2026-08-27; the
satellites (`config`, `typeorm`, `swagger`, `terminus`, `nestjs-pino`) all publish a 12-compatible
major, and a `@nestjs/*` on a different major trips a peer conflict against `@nestjs/common`.
All of them are **ESM-only** (`"type": "module"`, no `require` export condition). The
scaffold stays CommonJS anyway — Node ≥ 22.12 `require()`s ESM natively — but that single fact
is behind two settings elsewhere: tsconfig `module: nodenext` (build-config.md) and the Node
floor in Phase 0 — and it is why the test runner is vitest, which loads ESM natively, rather
than jest, which needs `--experimental-vm-modules` to `require()` these packages.

```
@nestjs/common@^12 @nestjs/core@^12 @nestjs/config@^12 @nestjs/platform-fastify@^12
@nestjs/typeorm@^12 @nestjs/swagger@^12 @fastify/cookie @fastify/cors
@fastify/static fastify                          # see notes — both required; the peer check steps @fastify/static down, fastify is pinned exact
typeorm pg typeorm-naming-strategies typeorm-transactional
class-validator class-transformer joi qs dotenv reflect-metadata
```

## Observability extras (recommended — phases 7)

```
@nestjs/terminus@^12 nestjs-pino pino-http
```
(`nestjs-pino@5` peers `pino-http ^11` / `pino ^10`; `pino` itself comes in transitively.)

## Dev dependencies

```
@nestjs/cli@^12 @nestjs/schematics@^12 @nestjs/testing@^12 typescript ts-node ts-loader   # the peer check steps typescript down to ^6 — TS 7 is refused by the Nest CLI, see notes
@types/node@^<NODE_LTS> @types/qs vitest @vitest/coverage-v8   # @types/node major = NODE_LTS (phase 0), so the types match the runtime; vitest (nest new 12's default runner, no swc plugin needed) and its coverage package share one major
oxlint oxlint-tsgolint prettier                          # nest new 12 default lint (type-aware) — see build-config.md
```

`@nestjs/schematics` is a peer the CLI needs for `nest build`/`nest g`; `nest new` ships it, so
a hand-written `package.json` has to list it. Skip `@nestjs/mau` (CLI 12's `nest deploy`
target) — nothing here deploys through it.

## Notes

- **`@fastify/static` is required, not optional.** `SwaggerModule.setup()` on the
  Fastify adapter needs it to serve the UI. Swagger mounts under the `isLocalLike`
  guard (§5/main.ts), so **without it the app crashes on boot in local+docker** —
  exactly the environments where Swagger is enabled. It passes typecheck/build and
  only fails at runtime, so the Phase 13 boot gate is what catches it.
  **The peer check steps it down to `^10` today.** Its newest release, 11.0.0, misses the peer
  range of both `@nestjs/platform-fastify` 12.6.3 (`^10.1.10`) and `@nestjs/swagger` 12.1.3
  (`^8 || ^9 || ^10`). `pnpm install` prints one warning line about it and still exits 0, which
  is why the gate runs `pnpm peers check` instead of trusting the exit code (measured 2026-12-01).
- **`fastify` must be a direct dep, pinned to the version `@nestjs/platform-fastify`
  bundles.** The filter imports `{ FastifyReply, FastifyRequest } from 'fastify'`
  (§9.1) and `main.ts` calls `app.register(...)`, so under pnpm's isolated linking
  `fastify` must be declared. Add it **unpinned and you get two fastify copies**
  (platform-fastify's + the newer one) — `@fastify/cookie`/`cors` augment one while
  `app.register` expects the other → `TS2345 … missing serializeCookie/parseCookie`.
  **Pin it to the exact version `@nestjs/platform-fastify` itself depends on — with no
  caret.** platform-fastify declares `fastify` as an *exact* version, so `^` re-opens the
  drift the pin exists to close: the moment fastify ships a patch, `^5.12.5` resolves to
  5.12.6 while platform-fastify still wants 5.12.5, and you are back to two copies. Read
  the version off the platform-fastify **pnpm actually installed**, not off npm's `latest`:
  ```
  # from the repo root, either layout (standalone: drop `--filter api`, as everywhere in this skill)
  # 1. first install WITHOUT a direct `fastify` dep (leave it out of package.json)
  pnpm install
  # 2. read the pin from the installed copy — plain file read; `require('@nestjs/platform-fastify/package.json')`
  #    fails on 12 (its exports map does not expose package.json). The copy sits under the api root's
  #    node_modules, so the `$(...)` prefixes `apps/api/` in a monorepo and nothing standalone.
  node -p "JSON.parse(require('fs').readFileSync('$(test -d apps/api && echo apps/api/)node_modules/@nestjs/platform-fastify/package.json','utf8')).dependencies.fastify"
  # 3. pin exactly that (no ^), then install again
  pnpm --filter api add fastify@<that version> --save-exact
  ```
  `npm view @nestjs/platform-fastify@^12 dependencies.fastify` is **not** a substitute: pnpm 11's
  `minimumReleaseAge` holds back a platform-fastify patch published inside the window, so npm
  can report a newer pin than the platform-fastify pnpm installs (seen once on 2026-09-22 with a
  patch a day old: npm said `5.12.5`, pnpm installed `5.12.4` → `Found 2 versions of fastify`;
  the same day later both agreed). Whether they differ depends on the day, which is why the
  installed copy is the source. Never a bare `fastify@latest` or a caret.
  After install, run `pnpm --filter api why fastify` (standalone: `pnpm why fastify`) and
  confirm a single version — it must print the same version under `@nestjs/platform-fastify`
  and at top level.
- **`typeorm` lands on `^0.3` through the peer check.** TypeORM's `latest` is 1.x;
  `@nestjs/typeorm`/`typeorm-transactional` accept it, but `typeorm-naming-strategies`
  still declares `^0.3`, so the check names `typeorm`. The step-down has to be written into
  the top-level range: the lockfile only freezes the *first* resolution.
- **`typescript` lands on `^6` (6.0.3 today), and `typescript@latest` (7.x) does NOT work here.**
  The peer check names it: `@nestjs/schematics` wants `^6`, `@nestjs/swagger` `^5.5 || ^6`.
  TS 7 is the native (Go) port: it ships the `tsc` executable and *drops the programmatic
  compiler API*. The Nest CLI drives the compiler through that API, so it refuses outright —
  this is the actual message, not a paraphrase:
  ```
  The installed TypeScript version (7.0.2) does not expose the programmatic compiler API
  that the Nest CLI requires. TypeScript 7.0 ships the "tsc" executable only; the compiler
  API is expected to return in 7.1. Please install TypeScript 6 (e.g. "npm i -D
  typescript@^6") until then.
  ```
  So **6.0.3 is the newest TS this stack can run** — verified end-to-end on a scaffold built by
  this skill: `nest build` emits `dist/main.js`, `pnpm test` and `pnpm lint` pass, no peer
  warnings. TS 6 *is* stable despite npm's `beta` dist-tag still pointing at `6.0.0-beta`.
  Moving to 6 is what rules out `moduleResolution: node10` in build-config.md — under TS 6 it is a
  hard **TS5107** error, not a warning (and Nest 12's ESM-only packages then push `node16` to
  `nodenext`).

  **Re-check the ceiling before pinning**, the same way as `fastify` above — the blocker lifts
  when the CLI's own `typescript` dependency moves off `~6.0.x`:
  ```
  npm view @nestjs/cli version dependencies.typescript   # 12.0.15 / ~6.0.2 on 2026-12-01 — 12 did NOT lift the TS 7 block
  npm view typescript version                            # 7.0.2 today; the compiler API returns in 7.1
  ```
  Until that changes, do not "upgrade" this pin. There is no compile gate at Phase 3 (`src/` is
  empty), so a bad TS version isn't caught until the first real `nest build` / `tsc --noEmit`.
  Keep the `@nestjs/*` packages on one major too (12): a `@nestjs/swagger` on a
  different major trips a peer conflict against `@nestjs/common`.

  > A sibling `apps/web` from `nextjs-bootstrap` is on TS 6 as well: `typescript-eslint`'s peer
  > range stops below 6.1, so its peer check steps `typescript` down the same way.
- **No `@fastify/multipart`** by default. File upload uses presigned URLs
  (client → S3 directly); the server only issues the URL. Add
  `@aws-sdk/client-s3 @aws-sdk/s3-request-presigner` when upload is actually
  needed, and `@fastify/multipart` only if the server must receive bytes itself.
- Reproducibility comes from the lockfile and the root `packageManager`, not from ranges in
  this file: the install takes the newest, the lockfile freezes what it took.
- **pnpm 11 and 12 pause on build scripts and on freshly published packages.** The first install
  **exits 1** with `ERR_PNPM_IGNORED_BUILDS`, naming each package with a build script (with this
  bundle that is `@scarf/scarf`; the eslint-era bundle also pulled `@parcel/watcher` and
  `unrs-resolver`). It writes **no** `allowBuilds` block: measured 2026-10-17 on pnpm 11.28.6 and 2026-12-01 on 12.25.1, in a
  workspace and standalone, where it does not even create `pnpm-workspace.yaml`. Write the answers
  yourself, one entry per named package, into `pnpm-workspace.yaml` (standalone: create it):
  ```yaml
  allowBuilds:
    '@scarf/scarf': false   # telemetry; a native build such as @parcel/watcher or unrs-resolver gets true
  ```
  Until each named package has a `true`/`false` entry, **every** `pnpm <script>` fails the same way,
  including `pnpm install --frozen-lockfile` inside the Dockerfile (infra.md ships the file for that
  reason). Then run `pnpm install` once more. When a `@nestjs/*` is younger than the release-age
  window, pnpm may add a `minimumReleaseAgeExclude` list to the same file; leave it alone, it is how
  pnpm let the install through. Standalone, this file is **not** a workspace: it has no `packages:`
  key, so layout.md's "no workspace file" rule still holds.

## Gate

`pnpm install --filter api...` (standalone: `pnpm install`) exits 0 and the api's
`node_modules` is populated. `pnpm --filter api why fastify` (standalone: `pnpm why
fastify`) shows a single fastify version (no dual copy). `pnpm peers check` prints
`No peer dependency issues found`. A second `pnpm install` exits 0 with no `allowBuilds`
prompt left (proves the `allowBuilds` answer landed).

## Fallback

On a resolver/peer-dependency error, surface the exact pnpm output and stop —
every later phase compiles against these deps, so a broken install must be fixed
before proceeding, not worked around.
