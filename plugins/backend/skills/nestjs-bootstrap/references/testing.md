# Phase 11 · Test setup (§10.6)

BE uses **vitest** (5.1 on 2026-12-01) — the `nest new` 12 default, and the runner that loads Nest 12's
ESM-only packages from a CommonJS scaffold with no flags and no swc plugin (verified:
`emitDecoratorMetadata` DI resolves under plain vitest, so `unplugin-swc` is not needed).
Unit `*.spec.ts` colocated with the target; e2e `*.e2e-spec.ts` under `test/`. Under the api
root (`apps/api/` in monorepo mode, the repo root standalone — layout.md).

## vitest.config.mts + vitest.config.e2e.mts

```ts
// vitest.config.mts
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    globals: true,
    root: './',
    include: ['src/**/*.spec.ts'],
    setupFiles: ['./test/setup.ts'],
  },
});
```
`vitest.config.e2e.mts` is identical except `include: ['test/**/*.e2e-spec.ts']`.

**The extension is `.mts`, not `.ts`.** The scaffold has no `"type": "module"`, so Vite loads
a `.ts` config as CommonJS and prints on every run: *"Your Vite config uses features that are
unsupported by `configLoader: 'native'` … ESM syntax in a file loaded as CommonJS
(vitest.config.ts:1:1). Use a `.mjs` extension"*. `.mts` is silent. (`nest new` gets away with
`.ts` only because its scaffold is ESM.)

**Two gotchas (verified on Nest 12 / vitest 4.1 and 5.1 / TS 6.0.3):**
- **`"types": ["node", "vitest/globals"]` in `tsconfig.json`, and no `typeRoots`**
  (build-config.md). Without the entry `tsc` fails every spec with "Cannot find name
  'describe'"; with a custom `typeRoots` it fails with TS2688 on `vitest/globals`. vitest
  itself never type-checks — `tsc --noEmit` at Phase 13 is the only thing that does.
- **`test` script must be `vitest run --passWithNoTests`** (build-config.md). Plain `vitest
  run` exits 1 with *"No test files found, exiting with code 1"* on a fresh scaffold, so the
  Phase 11 gate would fail before any domain exists.

## test/setup.ts — transactional context

```ts
import { initializeTransactionalContext } from 'typeorm-transactional';
initializeTransactionalContext();   // same reason as main.ts — @Transactional() needs it
```

## Unit test shape

`Test.createTestingModule` isolates the service/use-case; inject mocked
repositories. Do NOT spin up a DB for unit tests. `describe`/`it`/`expect` are globals;
`vi` and the `Mocked` type are imported: `import { vi, type Mocked } from 'vitest';`.

```ts
const module = await Test.createTestingModule({
  providers: [
    ClientUserService,
    { provide: getRepositoryToken(User), useValue: { findAndCount: vi.fn() } },
  ],
}).compile();
```

## e2e — the Fastify trap

After `app.init()` you MUST call `ready()`, or every route 404s (Fastify differs
from Express here):

```ts
await app.init();
await app.getHttpAdapter().getInstance().ready();   // ← without this, all requests 404
```

The scaffold ships one real e2e spec so `pnpm test:e2e` proves the pipeline instead of
skipping — `test/app.e2e-spec.ts`, **controller-only, no `AppModule`**:

```ts
import { Test } from '@nestjs/testing';
import { FastifyAdapter, NestFastifyApplication } from '@nestjs/platform-fastify';
import { AppController } from '../src/app.controller';

describe('AppController (e2e)', () => {
  let app: NestFastifyApplication;

  beforeAll(async () => {
    const moduleRef = await Test.createTestingModule({ controllers: [AppController] }).compile();
    app = moduleRef.createNestApplication<NestFastifyApplication>(new FastifyAdapter());
    await app.init();
    await app.getHttpAdapter().getInstance().ready();   // Fastify trap
  });
  afterAll(async () => { await app.close(); });

  it('/ping (GET)', async () => {
    const res = await app.inject({ method: 'GET', url: '/ping' });
    expect(res.statusCode).toBe(200);
    expect(res.body).toBe('pong');
  });
});
```
Not a `describe.skip` — a skipped suite passes `test:e2e` without proving anything. And not
`imports: [AppModule]` either: the DataSource's entity glob (`*.entity.{ts,js}`, persistence.md)
makes TypeORM `require()` the raw `.ts` entity files outside Vite's transform, which dies with
`SyntaxError: Invalid or unexpected token … loadESMFromCJS` (verified). A DB-backed e2e needs
the entities listed as classes on a test DataSource instead of the glob — add that when a
domain actually needs an e2e, not in the scaffold.

## e2e DB

Reuse the compose Postgres but split `DB_NAME` to a test-only database. Build the
schema with `migration:run` (never `synchronize`, same as §6). Init the
transactional context in the e2e `setupFiles` too.

## Gate

`vitest.config.mts` + `vitest.config.e2e.mts` present; `test/setup.ts` calls
`initializeTransactionalContext()`; `pnpm --filter api test` (standalone: `pnpm test`)
runs (0 tests is
fine). The e2e `ready()` reminder is documented in the e2e spec scaffold.
