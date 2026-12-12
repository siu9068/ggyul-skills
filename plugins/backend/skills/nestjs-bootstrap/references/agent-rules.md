# Phase 14: Agent rules (AGENTS.md)

Phases 1 to 12 put the convention into code only. This phase writes it down at the repo
root, so every agent session in the project starts from the rules, and `convention-audit`
has a file to check the code against. The section holds rules, not explanations: the
reasons stay in this skill's references.

## Where

- `AGENTS.md` at the **repo root** in both layouts, one section between the two marker
  lines below. A sibling bootstrap adds its own section to the same file.
- `CLAUDE.md` at the repo root makes Claude Code load it. If there is none, write one
  holding the single line `@AGENTS.md`. If one exists and does not mention `AGENTS.md`,
  append that line and leave the rest alone.

If `AGENTS.md` exists, keep everything outside the markers. No markers yet: append the
section at the end. Markers present: replace only what is between them, and mark the phase
`skipped` when the text already matches.

## The section

Copy it verbatim and change one line: `Scope` is `apps/api/` in the monorepo and
`the repo root` standalone. The commands carry no `--filter api` because they run from the
scope directory, which is the api package in both layouts. The rule sentences start with
Always or Never on purpose: `convention-audit` extracts rules by those words and by the
code blocks under them.

````markdown
<!-- nestjs-api:start -->
## API conventions (NestJS, Fastify + TypeORM)

Scope: `apps/api/`. Paths below are relative to it, and `pnpm` commands run from it. For new domains, use the repo’s `api-creator` if installed. Otherwise use `nestjs-domain-module` for scaffolding. Follow `nestjs-migration` for schema changes.

### Verify before calling a change done

```bash
pnpm exec tsc --noEmit      # the only typecheck of the specs
pnpm lint
pnpm format:check
pnpm test
```

Never add `paths` aliases, `baseUrl`, `typeRoots` or an ESLint stack. Never quiet
`pnpm peers check` with `peerDependencyRules` or an override.

### Layers: one domain is `src/modules/<domain>/`

| File | Owns | Never contains |
|------|------|----------------|
| `admin.<domain>.controller.ts`, `client.<domain>.controller.ts` | one interface's routes | the other interface's routes |
| `admin.<domain>.service.ts`, `client.<domain>.service.ts` | one interface's logic and response shape | |
| `<domain>.service.ts`, optional | non-trivial logic both interfaces share | a one-line repository call such as `findAndCount` |
| `dtos/admin.<domain>.dto.ts`, `dtos/client.<domain>.dto.ts` | request and response DTOs | |
| `src/entities/<domain>/<domain>.entity.ts` | the TypeORM table model | `class-validator` decorators |

Always register a domain's modules in `src/module-groups.ts`, the client module in
`CLIENT_MODULES` and the admin module in `ADMIN_MODULES`. Never add a domain module to
`AppModule` or `src/swagger.ts` directly: both read those arrays.

### Controllers

- Always declare a controller as `@Controller({ path: '<domain>', version: '1' })`, with
  `path: 'admin/<domain>'` for admin. Never encode the version in a folder name.
- Always give a controller `@ApiTags` with the Korean domain name, never prefixed with
  `Admin`, and every endpoint `@ApiOperation({ summary })` in Korean noun form, such as
  `'사용자 목록 조회'`, plus `@ApiOkResponse({ type })`.
- Never add `@ApiBearerAuth()` to a controller that no auth guard protects.
- Always return a response DTO from a client endpoint, never the raw entity. An admin
  endpoint may return entities.
- Always put `@SerializeOptions({ strategy: 'exposeAll' })` on a handler that returns a
  framework or plain object, as `HealthController` does.

### Errors and logging

- An error the frontend branches on always carries a `code`, never only a message:
  `throw new NotFoundException({ message: '사용자가 없습니다', code: 'USER_NOT_FOUND' })`.
- Never use `console.log` in business code. Always log with the injected logger.

### DTOs and serialization

Always return class instances: entities, or response DTOs built with `plainToInstance`.
Never an object literal: the global `excludeAll` serializer sends it as `{}`.

```ts
// Never
return { data, pagination: { limit, offset, total } };
// Always
return plainToInstance(ClientUserListResDto, { data, pagination: { limit, offset, total } });
```

- Always put both `@Expose()` and a Korean `@ApiProperty({ description })` on every DTO
  property under `src/modules/`, `@ApiPropertyOptional` when optional, `enum` plus `enumName` on an enum.
- Always add `class-validator` decorators to a request DTO. Never to an entity.
- Always page a list with `PaginationDto` and make its response extend `PaginatedResDto`.
- Where `packages/contracts` exists, a response DTO always `implements` its interface from
  `@app/contracts`.

### Config and env

Always read config in a provider through a `registerAs` namespace in
`src/config/namespaces/`. Never scatter `configService.get` string keys and manual `parseInt`.

```ts
// Never
const host = this.configService.get('DB_HOST');
// Always
constructor(@Inject(dbConfig.KEY) private db: ConfigType<typeof dbConfig>) {}
```

- Always add a new env variable to the Joi schema in `src/config/env.validation.ts`, to its
  config namespace and to the repo-root `.env.example`. Never set `allowUnknown` to `false`.
- Always keep exactly one `.env`, at the repo root, uncommitted. Never name a variable
  `PORT`, `HOST`, `SECRET` or `DEBUG`: the api's port is `API_PORT`.
- Never compare `STAGE` with a string literal. Always use `src/config/stage.ts`.

### Entities and migrations

- Always extend `SoftDeletableEntity`, the default, or `CoreEntity` from
  `src/entities/common/core.entity.ts`. Never TypeORM's `BaseEntity`.
- Always write entity properties in camelCase, with a Korean `comment` on every column,
  `@Expose()` on every field that should reach the client and `timestamptz` for dates.
- A unique column on a soft-deletable entity always takes a partial unique index:
  `@Index(['email'], { unique: true, where: '"deleted_at" IS NULL' })`.
- Always change the schema with a migration. Never set `synchronize: true`, and never run
  migrations when the app boots.
- Always generate a migration with `pnpm migration:generate <Name>`, then read its `up()`.
  Never apply `DROP COLUMN`, `DROP TABLE`, a narrowing `ALTER COLUMN ... TYPE` or
  `SET NOT NULL` on a populated table until the user confirms it is intended. A renamed
  property is generated as drop plus add: always hand-edit it to `RENAME COLUMN`.

### Tests

- Always colocate a unit test as `*.spec.ts` and put e2e tests in `test/*.e2e-spec.ts`.
- Always build a unit test with `Test.createTestingModule` and a typed repository mock,
  never an `as any` cast. Never start a database for a unit test.
- Always call `await app.getHttpAdapter().getInstance().ready()` after `app.init()` in an
  e2e test. Never import `AppModule` there, and never use `describe.skip`.
- Always give e2e its own `DB_NAME`, its schema built by `migration:run`, never `synchronize`.
<!-- nestjs-api:end -->
````

Every rule above restates a decision made in another reference of this skill, in
`nestjs-domain-module` or in `nestjs-migration`; when one of those changes, change the line
here too.

## Gate

From the repo root: `grep -c 'nestjs-api:start' AGENTS.md` and `grep -c 'nestjs-api:end'
AGENTS.md` both print 1, the `Scope` line names the layout's api root, text that was in
`AGENTS.md` before is still there, and `grep -c '@AGENTS.md' CLAUDE.md` prints 1 or more.
