# Phase 5 · Persistence (§6, §7)

DataSource shared by app + CLI, base entities, migration wrapper. Under the api root (`apps/api/` in monorepo mode, the repo root standalone — layout.md).

## src/entities/data-source.ts (§6.1)

App and CLI share ONE DataSource. The CLI runs outside Nest DI, so it loads
`dotenv` itself — and it must be pointed at the repo-root `.env` explicitly
(config-env.md), because bare `config()` looks in cwd and finds nothing.

```ts
import { config } from 'dotenv';
import { join } from 'path';
import { DataSource, DataSourceOptions } from 'typeorm';
import { SnakeNamingStrategy } from 'typeorm-naming-strategies';
import { isLocalLike } from '../config/stage';

// monorepo: repo-root .env, resolved from this file so `pnpm migration:run` works
// from any cwd. src/entities and dist/entities sit at the same depth, so one path
// covers both. Standalone: plain `config()`.
config({ path: join(__dirname, '../../../../.env') });
const isLocal = isLocalLike(process.env.STAGE);  // §3.3 helper — no magic strings

export const dataSourceOptions: DataSourceOptions = {
  type: 'postgres',
  host: process.env.DB_HOST,
  port: parseInt(process.env.DB_PORT ?? '5432', 10),
  username: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  entities: [join(__dirname, '**', '*.entity.{ts,js}')],       // glob auto-load
  migrations: [join(__dirname, '..', 'migrations', '*.{js,ts}')],
  synchronize: false,        // ALWAYS false — schema changes via migration only
  migrationsRun: false,      // not at boot — explicit deploy step
  migrationsTableName: 'migrations',
  namingStrategy: new SnakeNamingStrategy(),     // camelCase ↔ snake_case at DB level
  extra: { max: 20, connectionTimeoutMillis: 5000 },  // pool cap — required, else prod exhaustion
  // rejectUnauthorized:false disables cert verification (MITM). Prefer a CA cert; revisit before prod.
  ...(!isLocal && { ssl: { rejectUnauthorized: false } }),
};

export default new DataSource(dataSourceOptions);
```

## src/entities/common/core.entity.ts (§7)

```ts
import {
  CreateDateColumn, DeleteDateColumn, PrimaryGeneratedColumn, UpdateDateColumn,
} from 'typeorm';
import { Expose } from 'class-transformer';

// Named CoreEntity (not BaseEntity) so auto-import never grabs TypeORM's BaseEntity.
export abstract class CoreEntity {
  @PrimaryGeneratedColumn() @Expose() id!: number;
  @CreateDateColumn({ type: 'timestamptz', comment: '등록일' }) @Expose() createdAt!: Date;
  @UpdateDateColumn({ type: 'timestamptz', comment: '수정일' }) @Expose() updatedAt!: Date;
}

export abstract class SoftDeletableEntity extends CoreEntity {
  @DeleteDateColumn({ type: 'timestamptz', comment: '삭제일' })
  @Expose()
  deletedAt?: Date;   // camelCase; DB column deleted_at via SnakeNamingStrategy
}
```

Baked-in rules: `timestamptz` dates, camelCase props, `!` for strict init,
`@Expose()` so id/createdAt/updatedAt auto-appear under global `excludeAll`,
soft-delete by default, NO `class-validator` decorators on entities (validation
is the DTO layer's job).

## generate-migration.ts (api root — outside `src/`, next to `package.json`/`nest-cli.json`, §6.3)

```ts
import { execFileSync } from 'child_process';

const name = process.argv[2];
if (!name || !/^[A-Z][A-Za-z0-9]*$/.test(name)) {
  throw new Error('Expected a PascalCase migration name');
}
execFileSync('pnpm', ['typeorm', 'migration:generate', `src/migrations/${name}`], { stdio: 'inherit' });
```
This is what `nestjs-migration` (phase 12) drives.

## Gate

`data-source.ts` (synchronize:false, migrationsRun:false, pool cap, Stage helper
imported, `dotenv` pointed at the repo-root `.env`), `core.entity.ts` (both base
classes), `generate-migration.ts`, and an empty `src/migrations/` dir exist.
The connection check — `pnpm --filter api migration:run` from a clean shell — is what
catches a wrong `.env` path, since a booted app proves nothing about the CLI; but the db
only exists after phase 10's compose, so run it as the first step of phase 13, not here.
