# Phase 4 · Config / env (§3)

Fail fast: validate env at boot with Joi, give env typed namespaces, and keep
`STAGE` strings in one enum. All under `<api root>/src/config/` unless noted — the api root is `apps/api/` in
monorepo mode, the repo root standalone (layout.md).

## One env file, at the repo root

There is exactly **one** `.env`, and it sits at the **repo root** in both layouts —
never `apps/api/.env`. Standalone that is where it already was; monorepo mode is the
change. `apps/api`, `apps/web`, and `docker-compose.yml` all need the same `DB_*` and
the same ports, and two files holding the same numbers drift into "it builds but it
won't connect", which is slow to find because nothing errors. Compose also
interpolates `${VAR}` only from a `.env` next to itself (infra.md), so a root file has
to exist regardless — a per-app one on top of it just makes the count three.

**One file means one namespace: no bare framework names.** Every var here is visible
to every app that `env_file:`s it. `PORT` is the one that bites — Next.js reads it, so
an api `PORT=9999` silently moves the web container off 3000 and the only symptom is
`localhost:3000` not answering while both containers report healthy. Prefix anything a
framework claims by convention: `API_PORT`, `WEB_PORT`, `DEBUG_PORT`, `DB_PORT_HOST`.
Never `PORT`, `HOST`, `SECRET`, or `DEBUG` bare.

Nothing finds this file by default, so three places point at it explicitly. All three
are required — miss one and only that entry point breaks, at a different time:

| Where | What | Why |
|---|---|---|
| `src/app.module.ts` | `envFilePath` (bootstrap-app.md) | `pnpm --filter api start:dev` runs with cwd `apps/api` |
| `src/entities/data-source.ts` | `config({ path })` (persistence.md) | the typeorm CLI never goes through Nest |
| `docker-compose.yml` | `env_file: [{ path: .env, required: false }]` (infra.md) | containers get vars, not the file |

Already-set environment variables win over the file — in `dotenv` and in
`ConfigModule` alike — so compose's `environment:` block still overrides it per
service (that is how `STAGE: docker` works).

## src/config/env.validation.ts

```ts
import * as Joi from 'joi';

export const envValidationSchema = Joi.object({
  STAGE: Joi.string().valid('local', 'docker', 'prod').required(),
  API_PORT: Joi.number().default(9999),
  DB_HOST: Joi.string().required(),
  DB_PORT: Joi.number().default(5432),
  DB_USER: Joi.string().required(),
  DB_PASSWORD: Joi.string().required(),
  DB_NAME: Joi.string().required(),
  COOKIE_SECRET: Joi.string().min(16).required(),
});
```

Registered in `app.module.ts` (phase 6) with `validationOptions: { libraryOptions:
{ abortEarly: false } }` so every missing var is reported at once. `@nestjs/config` 12
validates through Standard Schema (Joi 18 implements it natively), so Joi's own options
live under `libraryOptions` — a top-level `abortEarly` fails to compile (**TS2353**) and,
if forced through, is silently ignored. The 12 defaults for a Joi schema are already
`abortEarly: false, allowUnknown: true`, so the line documents intent more than it changes
behaviour. The error reads `Config validation error: DB_HOST: "DB_HOST" is required | …`.

Leave `allowUnknown` alone — `ConfigModule` defaults it to `true` (under `libraryOptions`), which is what lets
the frontend's `WEB_PORT` / `NEXT_PUBLIC_*` share the same root file without failing
this schema. Setting it to `false` turns a shared `.env` into a boot failure.

## src/config/stage.ts (§3.3)

```ts
export enum Stage { LOCAL = 'local', DOCKER = 'docker', PROD = 'prod' }
export const isLocalLike = (stage?: string) =>
  stage === Stage.LOCAL || stage === Stage.DOCKER;
```
Reused by `main.ts` (Swagger guard), `data-source.ts` (SSL), and logging level —
so magic strings never spread.

## src/config/namespaces/db.config.ts (§3.2)

```ts
import { registerAs } from '@nestjs/config';

export default registerAs('db', () => ({
  host: process.env.DB_HOST,
  port: parseInt(process.env.DB_PORT ?? '5432', 10), // parse + default in one place (strict: env is string|undefined)
  username: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
}));

// usage: constructor(@Inject(dbConfig.KEY) private db: ConfigType<typeof dbConfig>) {}
```
Add one `*.config.ts` per concern (db, cookie, ...). Never scatter
`configService.get('DB_HOST')` string keys + manual `parseInt`.

## `<repo root>/.env.example` (committed) — the real `.env` is NOT committed

```dotenv
STAGE=local
API_PORT=9999
DEBUG_PORT=9229
DB_HOST=localhost
DB_PORT=5432
DB_PORT_HOST=5432
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=app
COOKIE_SECRET=change-me-at-least-16-chars
```

`DB_PORT` is what a **host** process (`pnpm start:dev`, `pnpm migration:run`, the typeorm
CLI) dials; `DB_PORT_HOST` is what compose publishes the container on. So they are the same
number, and both change together when 5432 is already taken on the host — which is the case
worth being able to fix in one file. Inside the compose network the app never uses either:
the api service overrides `DB_HOST: db, DB_PORT: 5432` (infra.md). Measured 2026-09-22: with
only `DB_HOST` overridden and `DB_PORT_HOST=5499`, the host CLI dialed `localhost:5432` and
the container dialed `db:5499` — both wrong.

In a monorepo the frontend bootstrap **appends** its `WEB_PORT` / `NEXT_PUBLIC_*`
block to this same file rather than writing its own. Ensure the root `.gitignore` has
`.env*` with a `!.env.example` negation under it, and verify with
`git check-ignore -q .env.example` (exit 1 = correctly not ignored).

## Rules

- Every required env is in the Joi schema — unregistered vars are treated as
  non-existent.
- `.env` is local/docker only. Prod secrets are injected at runtime
  (env vars / Secret Manager), never committed, never baked into the image.
- One env file per repo. If you find yourself writing `apps/api/.env`, the reason is
  almost always "the path from `apps/api` was annoying" — fix the path, not the count.
  (The one case that genuinely justifies splitting is api and web deploying from
  different secret stores; revisit then, not before.)

## Gate

`env.validation.ts`, `stage.ts`, at least `db.config.ts`, and a **repo-root**
`.env.example` exist and are internally consistent (schema keys ↔ config reads ↔
example keys). No `apps/api/.env*` exists. No key in the example is a bare
framework name (`PORT`, `HOST`, `SECRET`, `DEBUG`).
