---
name: nestjs-migration
description: >-
  Generate and safety-review a TypeORM migration in a NestJS project that uses this convention
  (DataSource in src/entities/data-source.ts, generate-migration.ts wrapper, synchronize:false):
  it runs the auto-generate step and then gates on a review of the generated DDL to catch
  destructive operations (DROP COLUMN, DROP TABLE, type narrowing) before they are ever applied.
  Use this whenever an entity was added or changed and a migration is needed, phrases like
  "generate a migration", "마이그레이션 만들어", "I changed the User entity, migrate it", "create the
  migration for the new column", "diff the schema". Do NOT use this for: actually applying an
  already-generated migration in production/CI (that is a deploy step: `pnpm migration:run`),
  writing a hand-authored data-backfill migration by hand, reverting (`migration:revert`), or
  non-TypeORM stacks (Prisma, Drizzle, raw SQL, Django); those have their own tooling.

---

# NestJS TypeORM Migration (generate + safety gate)

Auto-generated migrations are convenient and dangerous: TypeORM emits `DROP`
statements whenever the entity no longer matches the DB, and a blindly-run
generated migration can delete a column (and its data) that someone just
forgot to annotate. This skill generates the migration **and forces a review
gate** before it is considered safe to apply.

## Inputs (contract)

```jsonc
{
  "name": "CreateUser",   // migration name, PascalCase verb+subject; TypeORM appends a timestamp
  "apiRoot": "apps/api"   // package containing src/entities/data-source.ts (default: auto-detect)
}
```

## Outputs (contract)

```jsonc
{
  "migrationFile": "src/migrations/1700000000000-CreateUser.ts",
  "verdict": "safe" | "needs-review",
  "destructiveOps": []    // e.g. ["DROP COLUMN \"user\".\"legacy_flag\""] — non-empty ⇒ gate STOP
}
```

## Procedure

1. **Locate the api root** — the package whose `package.json` exposes the
   `migration:generate` script and holds `src/entities/data-source.ts`.
   Default to `apps/api`; fall back to repo root.

2. **Preconditions.** The generate step diffs entities against a *live* DB, so:
   - the DB must be reachable — any Postgres the `.env` points at (local: `docker compose up -d db`, or a native/other cluster; no-Docker envs just point `DB_HOST`/`DB_PORT` at whatever is running), and
   - the schema must be at the latest applied migration, otherwise the diff includes the pending ones
     too. `pnpm --filter <api-pkg> typeorm migration:show` lists them as `[ ] <Name>` lines. If any are
     pending, run `pnpm --filter <api-pkg> migration:run` first, unless the caller said not to run
     migrations (an orchestrator that owns `migration:run`): then do not generate against the stale
     schema; stop and report `blocked: pending migrations <names>`, and
   - the DB holds this repo's schema: `pnpm --filter <api-pkg> typeorm query "SELECT name FROM migrations"`
     returns only names declared in `src/migrations/` (`CreateUser1792205458130` is the `name` in
     `1792205458130-CreateUser.ts`; no such table yet is a fresh DB, fine). A name with no file is another
     project's schema, often a reused compose volume; stop and report, since a diff against it means nothing.
   If the DB is unreachable, stop and report; do not fabricate a migration.

3. **Generate.** Use the project's wrapper so the name is validated:
   ```bash
   pnpm --filter <api-pkg> migration:generate <Name>
   # wrapper runs: pnpm typeorm migration:generate src/migrations/<Name>
   ```
   If the wrapper (`generate-migration.ts`) is absent, the project predates the
   convention — fall back to the raw command but note it.

   TypeORM exits non-zero with "No changes in database schema were found" when
   the entities already match the DB. That is a valid outcome, not an error:
   report `verdict: "safe"`, `migrationFile: null`, and stop.

   Otherwise format the new file with the formatter the project's `format` script runs, scoped to
   that one file (skip if there is no `format` script):
   ```bash
   pnpm --filter <api-pkg> exec prettier --write src/migrations/<timestamp>-<Name>.ts
   ```
   TypeORM writes the file in its own style, which fails `format:check` every time; formatting
   only this file keeps the rest of the tree out of the change.

4. **Review the generated DDL — the gate.** Open the new file in
   `src/migrations/` and read its `up()` method. Classify every statement:

   | Pattern in `up()` | Meaning | Verdict |
   |-------------------|---------|---------|
   | `CREATE TABLE`, `ADD COLUMN`, `CREATE INDEX` | additive | safe |
   | `ALTER COLUMN ... TYPE` (widening, e.g. varchar(50)→varchar(255)) | safe-ish | safe, note it |
   | `DROP COLUMN`, `DROP TABLE` | data loss | **needs-review** |
   | `ALTER COLUMN ... TYPE` (narrowing) or `SET NOT NULL` on populated table | may fail / truncate | **needs-review** |
   | `DROP ... ADD` recreating an FK/index | usually fine but verify intent | note it |

   Collect every data-loss / risky statement into `destructiveOps`.

5. **Decide.**
   - `destructiveOps` empty → `verdict: "safe"`. Report the file and tell the
     caller they can apply it with `pnpm --filter <api-pkg> migration:run` (which is a deploy step,
     not this skill's job).
   - `destructiveOps` non-empty → `verdict: "needs-review"`. **STOP.** Show the
     user each destructive statement and ask whether it is intended:
     - *Intended* (the column really is being removed) → keep, proceed.
     - *Unintended* (someone dropped a `@Column` by accident, or renamed a
       property so TypeORM sees drop+add instead of rename) → fix the entity /
       hand-write a rename, delete the bad migration, regenerate.

## Common gotcha: rename looks like drop+add

TypeORM has no notion of a column rename. Renaming an entity property emits
`DROP COLUMN old` + `ADD COLUMN new`, silently discarding the old data. When a
`DROP`/`ADD` pair matches a recent property rename, flag it as needs-review and
suggest hand-editing the migration to `RENAME COLUMN` instead.

## Notes

- Never set `synchronize: true` to avoid writing a migration — the convention
  forbids it (§6); it is how production data gets silently mangled.
- Migrations are **not** run at boot (`migrationsRun: false`); running them is an
  explicit deploy-pipeline step. This skill stops at "generated + reviewed".
- The DataSource is shared by app and CLI via `src/entities/data-source.ts`; the
  CLI loads `.env` itself, so the same env vars must be present in the shell.
