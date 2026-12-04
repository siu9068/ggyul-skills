---
name: nestjs-domain-module
description: >-
  Adds a domain module to an existing NestJS project: "add a user module", "새 도메인 추가", "admin +
  client 엔드포인트 만들어". Scaffold a new domain module in an existing NestJS project that follows the
  Admin/Client dual-interface convention (Fastify + TypeORM + dot-notation file naming). Use this
  whenever the user wants to add a domain/feature/resource to a Nest project set up with this
  convention — phrases like "add a user module", "새 도메인 추가", "create the post feature", "scaffold
  an orders resource", "admin + client 엔드포인트 만들어". Generates controllers, services, modules, DTOs,
  and (optionally) the entity, then registers the module in the shared CLIENT_MODULES /
  ADMIN_MODULES arrays so Swagger and AppModule pick it up automatically. Do NOT use this for: the
  initial project bootstrap/setup from scratch (use nestjs-bootstrap instead), extracting
  use-cases out of a fat service (that is a refactor, not a new module), writing the migration for
  the new entity (hand off to nestjs-migration), or non-NestJS / non-TypeORM stacks.
---

# NestJS Domain Module (Admin/Client dual-interface)

Generate one vertical slice of a domain following the dual-interface convention:
**Admin and Client are split at the file level** because their auth model and
response shape almost always diverge. Merging them forces conditional branches
that rot; splitting them keeps each interface honest.

## Inputs (contract)

```jsonc
{
  "domainName": "user",                 // kebab-case; used for folder + file names + URL path
  "interfaces": ["admin", "client"],    // subset — generate only what's asked
  "entity": {                           // omit entirely if the domain has no own table yet
    "softDeletable": true,              // extends SoftDeletableEntity vs CoreEntity
    "fields": [
      { "name": "email", "type": "varchar", "unique": true, "nullable": false }
    ]
  },
  "useContracts": true                  // response DTO `implements` a packages/contracts interface (§7)
}
```

If the caller (or user) omits fields, ask only for what blocks generation:
domain name and which interfaces. Everything else has a safe default
(`interfaces: ["admin","client"]`, no entity, `useContracts` = true only if
`packages/contracts` exists in the repo).

## Outputs (contract)

```jsonc
{
  "createdFiles": ["src/modules/user/...", "src/entities/user/user.entity.ts"],
  "registeredIn": "src/module-groups.ts", // module added to CLIENT_MODULES / ADMIN_MODULES
  "migrationNeeded": true               // true iff an entity was created/changed
}
```

When `migrationNeeded` is true, tell the caller to run **nestjs-migration** next
(name suggestion: `Create<Pascal>` e.g. `CreateUser`). Do not generate the
migration here — that is a separate, safety-gated step.

## Procedure

1. **Locate the api root.** Find the package whose `package.json` has the Nest
   deps (usually `apps/api`, or repo root for a single-repo). All paths below are
   relative to that root's `src/`.
2. **Verify the target is free.** If `src/modules/<domain>/` already exists, stop
   and report — do not overwrite an existing module. (Idempotency: adding a
   missing interface to an existing domain is fine; overwriting is not.)
3. **Create the folder tree** under `src/modules/<domain>/` and, if an entity is
   requested, `src/entities/<domain>/`.
4. **Write files** from the templates below for each requested interface.
5. **Register** the generated module(s) in `src/module-groups.ts` (see step 6).
6. **Report** the output contract. If an entity was created, flag
   `migrationNeeded: true`.

## File layout produced

```
src/modules/<domain>/
├── admin.<domain>.controller.ts     # if "admin"
├── admin.<domain>.service.ts        # if "admin"
├── admin.<domain>.module.ts         # if "admin"
├── client.<domain>.controller.ts    # if "client"
├── client.<domain>.service.ts       # if "client"
├── client.<domain>.service.spec.ts  # if "client" — seed unit test (establishes the test convention)
├── client.<domain>.module.ts        # if "client"
├── <domain>.service.ts              # (선택) shared logic — ONLY when non-trivial logic is genuinely shared, NOT for a trivial findAndCount
└── dtos/
    ├── admin.<domain>.dto.ts       # if "admin"
    └── client.<domain>.dto.ts      # if "client"
src/entities/<domain>/<domain>.entity.ts   # if entity requested
```

## Templates

Use PascalCase for the class prefix (`user` → `User`). URL path is
`admin/<domain>` / `<domain>` with `version: '1'` (URI versioning — the folder
never encodes the version, §2.4).

### Entity — `src/entities/<domain>/<domain>.entity.ts`

```ts
import { Column, Entity, Index } from 'typeorm';
import { Expose } from 'class-transformer';
import { SoftDeletableEntity } from '../common/core.entity'; // or CoreEntity if not soft-deletable

// Soft-deletable + unique column → partial unique index so a deleted row does
// not block re-registration with the same value (§7).
@Index(['email'], { unique: true, where: '"deleted_at" IS NULL' })
@Entity()
export class User extends SoftDeletableEntity {
  @Column({ type: 'varchar', comment: '이메일' })
  @Expose()
  email!: string;
}
```

Rules baked in (§7): camelCase properties, `!` definite-assignment for strict
mode, `@Expose()` on every field that should reach the client, Korean `comment`,
no `class-validator` decorators on entities. Non-unique fields drop the `@Index`.

### Admin controller — `admin.<domain>.controller.ts`

Admin may return entities directly (§7). Every endpoint needs `@ApiOperation`
with a Korean, noun-form summary.

```ts
import { Controller, Get, Query } from '@nestjs/common';
import { ApiOkResponse, ApiOperation, ApiTags } from '@nestjs/swagger';
import { PaginationDto } from '../../common/dtos/pagination.dto';
import { AdminUserService } from './admin.user.service';
import { AdminUserListResDto } from './dtos/admin.user.dto';

@ApiTags('사용자')
@Controller({ path: 'admin/user', version: '1' }) // → /api/v1/admin/user
export class AdminUserController {
  constructor(private readonly adminUserService: AdminUserService) {}

  @Get()
  @ApiOperation({ summary: '사용자 목록 조회' })
  @ApiOkResponse({ type: AdminUserListResDto })
  list(@Query() dto: PaginationDto): Promise<AdminUserListResDto> {
    return this.adminUserService.list(dto);
  }
}
```

### Client controller — `client.<domain>.controller.ts`

Client responses go through a dedicated response DTO (never the raw entity, §7).

```ts
import { Controller, Get, Query } from '@nestjs/common';
import { ApiOkResponse, ApiOperation, ApiTags } from '@nestjs/swagger';
import { PaginationDto } from '../../common/dtos/pagination.dto';
import { ClientUserService } from './client.user.service';
import { ClientUserListResDto } from './dtos/client.user.dto';

@ApiTags('사용자')
@Controller({ path: 'user', version: '1' }) // → /api/v1/user
export class ClientUserController {
  constructor(private readonly clientUserService: ClientUserService) {}

  @Get()
  @ApiOperation({ summary: '사용자 목록 조회' })
  @ApiOkResponse({ type: ClientUserListResDto })
  list(@Query() dto: PaginationDto): Promise<ClientUserListResDto> {
    return this.clientUserService.list(dto);
  }
}
```

Neither controller carries `@ApiBearerAuth()`. nestjs-bootstrap leaves auth out of scope, and the
decorator makes Swagger say a token is required while nothing checks one. Add it only to a controller
that an auth guard in the project actually protects (`@UseGuards(...)` on it, or a global `APP_GUARD`).

### Services

```ts
// client.user.service.ts — returns response-DTO *instances* (plainToInstance),
// never plain object literals (global excludeAll would blank them out, §8.1).
import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { plainToInstance } from 'class-transformer';
import { Repository } from 'typeorm';
import { User } from '../../entities/user/user.entity';
import { PaginationDto } from '../../common/dtos/pagination.dto';
import { ClientUserListResDto } from './dtos/client.user.dto';

@Injectable()
export class ClientUserService {
  constructor(@InjectRepository(User) private readonly userRepo: Repository<User>) {}

  async list({ limit, offset }: PaginationDto): Promise<ClientUserListResDto> {
    const [data, total] = await this.userRepo.findAndCount({ take: limit, skip: offset });
    return plainToInstance(ClientUserListResDto, { data, pagination: { limit, offset, total } });
  }
}
```

`admin.user.service.ts` mirrors this (Admin may return entities directly). The two
interface services legitimately return different shapes, so a trivial one-liner like
`findAndCount` is NOT "shared logic" — leave it in each service; do not force a shared
service (or an untemplated file) just for it. **Only when genuinely non-trivial logic is
shared** (validation, state transitions, a reused query such as `getActiveUserOrThrow`)
extract it into the optional `<domain>.service.ts` and inject it into both — that file is
"(선택)" per §2.2, and §2.5's "do not duplicate" is about that non-trivial shared logic,
not a one-line repository call.

### Service spec — `client.<domain>.service.spec.ts`

Seed **one** colocated unit test for the client service. This is deliberate: a fresh domain
that ships zero tests forces every downstream tool (e.g. `api-creator`/`test-checker`) to
*guess* the test convention instead of *detecting* it. This one spec pins the convention —
NestJS `Test` module + `getRepositoryToken`, a **typed mock** (not a raw `as any` cast), one
call-assertion for the passthrough plus one on the mapped result shape. The admin service gets
its own spec only if its logic diverges; do **not** seed a second near-identical spec.

```ts
import { vi, type Mocked } from 'vitest';   // vitest is the house runner (nestjs-bootstrap testing.md); describe/it/expect are globals
import { Test } from '@nestjs/testing';
import { getRepositoryToken } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { User } from '../../entities/user/user.entity';
import { ClientUserService } from './client.user.service';

describe('ClientUserService', () => {
  let service: ClientUserService;
  let repo: Mocked<Pick<Repository<User>, 'findAndCount'>>;

  beforeEach(async () => {
    repo = { findAndCount: vi.fn() };
    const moduleRef = await Test.createTestingModule({
      providers: [
        ClientUserService,
        { provide: getRepositoryToken(User), useValue: repo },
      ],
    }).compile();
    service = moduleRef.get(ClientUserService);
  });

  it('list() paginates via findAndCount and returns a DTO with pagination meta', async () => {
    const rows = [Object.assign(new User(), { id: 1 })];
    repo.findAndCount.mockResolvedValue([rows, 1]);

    const res = await service.list({ limit: 10, offset: 0 });

    expect(repo.findAndCount).toHaveBeenCalledWith({ take: 10, skip: 0 });
    expect(res.pagination).toEqual({ limit: 10, offset: 0, total: 1 });
  });
});
```

### DTOs — `dtos/client.<domain>.dto.ts`

```ts
import { ApiProperty } from '@nestjs/swagger';
import { Expose, Type } from 'class-transformer';
import { PaginatedResDto } from '../../../common/dtos/pagination.dto';
// import type { UserSummary } from '@app/contracts'; // when useContracts

export class ClientUserResDto /* implements UserSummary */ {
  @ApiProperty({ description: '사용자 ID' }) @Expose() id!: number;
  @ApiProperty({ description: '이메일' })     @Expose() email!: string;
}

export class ClientUserListResDto extends PaginatedResDto {
  @ApiProperty({ type: [ClientUserResDto], description: '사용자 목록' })   // every DTO property, the list too (swagger.md)
  @Expose() @Type(() => ClientUserResDto) data!: ClientUserResDto[];
}
```

`dtos/admin.<domain>.dto.ts` is the same shape with `Admin` names: `AdminUserResDto` exposes
the admin-visible columns (usually more than the client's, such as `createdAt`; no `deletedAt`, since the
mirrored `findAndCount` never loads soft-deleted rows and the field would always be null),
`AdminUserListResDto extends PaginatedResDto` with the same `@ApiProperty({ type: [...] })`
`data` line. Write it; do not leave the admin controller importing a DTO that does not exist.

Every property gets a Korean `@ApiProperty({ description })` (§5.1) AND `@Expose()`
(§4) — the two are not interchangeable. Request DTOs additionally carry
`class-validator` decorators.

### Modules — `client.<domain>.module.ts`

```ts
import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { User } from '../../entities/user/user.entity';
import { ClientUserController } from './client.user.controller';
import { ClientUserService } from './client.user.service';

@Module({
  imports: [TypeOrmModule.forFeature([User])],
  controllers: [ClientUserController],
  providers: [ClientUserService],
})
export class ClientUserModule {}
```

`admin.<domain>.module.ts` is the Admin mirror.

## Registration — the one non-obvious step

Add the generated module classes to the **shared arrays** in `src/module-groups.ts`.
This is the whole point of the convention: AppModule imports and Swagger `include`
read the same arrays, so registering here wires up the app AND all three Swagger
docs at once — registration can never silently drift (§5).

```ts
// src/module-groups.ts
export const CLIENT_MODULES = [ClientUserModule /* , ... */];
export const ADMIN_MODULES  = [AdminUserModule  /* , ... */];
```

Insert the new module into the matching array(s) and add the import. If
`module-groups.ts` does not exist, the project was not bootstrapped with this
convention — stop and point the user at **nestjs-bootstrap**.

## Done criteria

- Files compile against `strict: true` (all entity/DTO props use `!` or `?`).
- A client `*.service.spec.ts` was seeded; `pnpm --filter api test` runs it green (this seed
  test establishes the project's test convention for later tooling to detect, not guess).
- Module(s) appear in the correct shared array with imports added.
- Output contract reported, including `migrationNeeded`.
- If an entity changed, the user is told to run **nestjs-migration** next.
