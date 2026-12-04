#!/usr/bin/env bash
#
# Builds the sandbox for evals.json eval 4 (`nestjs-bootstrap-convention-migration-sibling`): a
# standalone NestJS 12 + Fastify + TypeORM app laid out the way `nestjs-bootstrap` leaves it, with one
# `products` domain that goes controller → service → repository → DTO → exception and tests the service
# layer only. Its point is the migration sibling (generation-guide §2b): BOTH marker files are present —
# `src/entities/data-source.ts` (synchronize:false, migrationsRun:false, SnakeNamingStrategy) and the
# root `generate-migration.ts` PascalCase wrapper — plus `migration:generate`/`typeorm` scripts and an
# empty `src/migrations/`. So the bootstrap must install `nestjs-migration` as a third sibling and
# `{{MIGRATION_POLICY}}` must delegate to it by bare name. `nestjs-sandbox.sh` (evals 1 and 5) is the
# negative case: no TypeORM, no markers.
#
# What is mirrored from the current nestjs-bootstrap references, so discovery reads the real convention:
#   build-config.md   CommonJS output with `module`/`moduleResolution: nodenext` (Nest 12 packages are
#                     ESM-only; Node ≥ 22.12 `require()`s them), `isolatedModules`, `rootDir: "."` narrowed
#                     to `src` in tsconfig.build.json, `types: ["node","vitest/globals"]`, no path aliases,
#                     oxlint (`.oxlintrc.json`) + prettier, TypeScript 6.0.3 (the newest the Nest CLI runs).
#   persistence.md    data-source.ts as written there (standalone: plain `config()`), CoreEntity +
#                     SoftDeletableEntity, generate-migration.ts, migration scripts.
#   testing.md        vitest 4, `vitest.config.mts` (`.mts` — a `.ts` config warns under a CJS package),
#                     globals, colocated `*.spec.ts`, `Test.createTestingModule` + `getRepositoryToken`
#                     + a typed `vi.fn()` mock, `--passWithNoTests` on the test script.
#   common.md         PaginationDto / PaginationMetaDto / abstract PaginatedResDto with `@Expose()`.
#   observability.md  AllExceptionsFilter (flattens HttpException, machine-readable `code`).
#   bootstrap-app.md  main.ts order (Fastify adapter → ValidationPipe → prefix + URI versioning →
#                     excludeAll serializer → filter → shutdown hooks → listen), module-groups.ts arrays.
#   nestjs-domain-module  `src/modules/products/client.products.*` dot-notation files, response DTOs
#                     with `@Expose()` + `@ApiProperty`, `plainToInstance` results, entity under
#                     `src/entities/products/`. Client interface only — one domain is enough to read
#                     the layer shape, and ADMIN_MODULES stays empty.
#
# Deliberately NOT here (the eval is about discovery + the migration sibling, not about booting):
# docker-compose / Dockerfile, the Swagger setup file, nestjs-pino, terminus health, Joi env validation,
# typeorm-transactional, the `nest` CLI (`build` is `tsc -p tsconfig.build.json`). `@nestjs/swagger` IS
# installed because the response DTOs carry `@ApiProperty`.
#
# The verify chain is real and was run on 2026-09-22 with pnpm 11.21.0 / node 24.15.0:
#   pnpm install && pnpm exec tsc --noEmit && pnpm lint && pnpm test && pnpm build
#   node -e "require('./dist/entities/data-source.js')"   # constructs the DataSource; no DB needed
# Resolved: @nestjs/{common,core,platform-fastify,testing} 12.0.4, @nestjs/{typeorm,swagger} 12.0.1,
# fastify 5.12.5 (pinned exact to what the installed @nestjs/platform-fastify declares — dependencies.md;
# `pnpm why fastify` shows one version), typeorm 0.3.31, typeorm-naming-strategies 4.1.0, pg 8.23.0,
# class-validator 0.14.4, class-transformer 0.5.1, dotenv 17.4.2, typescript 6.0.3, vitest 4.1.11,
# @vitest/coverage-v8 4.1.11, oxlint 1.83.0, oxlint-tsgolint 0.15.0, ts-node 10.9.2, @types/node 24.13.6.
# Re-run 2026-12-01 on node 26.14.0 after `engines.node` moved to >=26 and @types/node to ^26 (what
# nestjs-bootstrap writes now): the same chain exits 0 with @nestjs/core 12.6.3, typescript 6.0.3,
# @types/node 26.6.11.
# `pnpm-workspace.yaml` ships the pnpm 11 `allowBuilds` answer (`@scarf/scarf: false`) so the first
# install exits 0 instead of stopping with ERR_PNPM_IGNORED_BUILDS; it has no `packages:` key, so the
# project is still standalone, not a workspace.
#
# Usage:  bash evals/fixtures/nestjs-typeorm-sandbox.sh <dest-dir>
# Then:   run the bootstrap against <dest-dir>, and
#         bash evals/check.sh <dest-dir>

set -euo pipefail
DEST="${1:?usage: nestjs-typeorm-sandbox.sh <dest-dir>}"
mkdir -p "$DEST"; cd "$DEST"
mkdir -p src/config src/entities/common src/entities/products src/migrations \
  src/common/dtos src/common/guards src/common/filters src/common/exceptions \
  src/modules/products/dtos

cat > package.json <<'JSON'
{
  "name": "products-api",
  "version": "0.0.1",
  "private": true,
  "packageManager": "pnpm@11.21.0",
  "engines": { "node": ">=26" },
  "scripts": {
    "build": "tsc -p tsconfig.build.json",
    "start:prod": "node dist/main",
    "lint": "oxlint --type-aware src/",
    "format": "prettier --write \"src/**/*.ts\"",
    "format:check": "prettier --check \"src/**/*.ts\"",
    "test": "vitest run --passWithNoTests",
    "test:watch": "vitest",
    "test:cov": "vitest run --coverage",
    "typeorm": "typeorm-ts-node-commonjs --dataSource src/entities/data-source.ts",
    "migration:generate": "ts-node generate-migration.ts",
    "migration:run": "pnpm typeorm migration:run",
    "migration:revert": "pnpm typeorm migration:revert"
  },
  "dependencies": {
    "@nestjs/common": "^12.0.1",
    "@nestjs/core": "^12.0.1",
    "@nestjs/platform-fastify": "^12.0.1",
    "@nestjs/swagger": "^12.0.1",
    "@nestjs/typeorm": "^12.0.0",
    "class-transformer": "^0.5.1",
    "class-validator": "^0.14.1",
    "dotenv": "^17.0.0",
    "fastify": "5.12.5",
    "pg": "^8.16.0",
    "reflect-metadata": "^0.2.2",
    "rxjs": "^7.8.1",
    "typeorm": "^0.3.20",
    "typeorm-naming-strategies": "^4.1.0"
  },
  "devDependencies": {
    "@nestjs/testing": "^12.0.1",
    "@types/node": "^26.0.0",
    "@vitest/coverage-v8": "^4.1.2",
    "oxlint": "^1.60.0",
    "oxlint-tsgolint": "^0.15.0",
    "prettier": "^3.6.0",
    "ts-node": "^10.9.2",
    "typescript": "6.0.3",
    "vitest": "^4.1.2"
  }
}
JSON

# pnpm 11 stops the first install to ask about build scripts; this is the answered form.
cat > pnpm-workspace.yaml <<'YAML'
allowBuilds:
  '@scarf/scarf': false
YAML

cat > tsconfig.json <<'JSON'
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "nodenext",
    "moduleResolution": "nodenext",
    "esModuleInterop": true,
    "emitDecoratorMetadata": true,
    "experimentalDecorators": true,
    "strict": true,
    "isolatedModules": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "declaration": false,
    "sourceMap": true,
    "outDir": "./dist",
    "rootDir": ".",
    "types": ["node", "vitest/globals"]
  },
  "exclude": ["node_modules", "dist"]
}
JSON

cat > tsconfig.build.json <<'JSON'
{
  "extends": "./tsconfig.json",
  "compilerOptions": { "rootDir": "./src" },
  "include": ["src"],
  "exclude": ["node_modules", "dist", "test", "**/*.spec.ts", "**/*.e2e-spec.ts"]
}
JSON

cat > vitest.config.mts <<'TS'
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    globals: true,
    root: './',
    include: ['src/**/*.spec.ts'],
    coverage: { include: ['src/**/*.service.ts'] },
  },
});
TS

cat > .oxlintrc.json <<'JSON'
{
  "$schema": "./node_modules/oxlint/configuration_schema.json",
  "rules": {
    "typescript/no-explicit-any": "off",
    "typescript/no-floating-promises": "error"
  },
  "env": { "node": true }
}
JSON

cat > .prettierrc <<'JSON'
{ "singleQuote": true, "trailingComma": "all" }
JSON

cat > .env.example <<'ENV'
STAGE=local
API_PORT=9999
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=products
ENV

cat > .gitignore <<'EOF'
.env*
!.env.example
node_modules
dist
coverage
EOF

cat > CONVENTIONS.md <<'MD'
# Conventions

- Layers: Controller → Service → Repository → DTO → Exception. One domain per folder under
  `src/modules/<domain>/`, dot-notation file names (`client.<domain>.controller.ts`), entities under
  `src/entities/<domain>/`.
- Persistence: TypeORM `Repository<Entity>` injected with `@InjectRepository`; no hand-rolled repository
  classes. Entities extend `CoreEntity` / `SoftDeletableEntity`. DB columns are snake_case through
  `SnakeNamingStrategy`; properties stay camelCase and the wire is camelCase.
- Responses: return DTO **instances** (`plainToInstance`) with `@Expose()` + `@ApiProperty` on every
  field — the global serializer is `excludeAll`, so a plain literal comes back as `{}`. Lists extend
  `PaginatedResDto`.
- Requests: class-validator DTOs; the global `ValidationPipe` runs with `whitelist` + `transform`.
- Errors: throw the shared `EntityNotFoundException`; never `new NotFoundException('...')` inline. FE
  branches on `code`, never on the message.
- Auth: `JwtAuthGuard` from `src/common/guards/` on every mutating route.
- Tests: the **service layer only**, `*.spec.ts` beside the source, vitest with a `vi.fn()` mocked
  repository through `Test.createTestingModule` + `getRepositoryToken`. Controllers are not unit-tested.
- Migrations: never hand-write a migration; run `pnpm migration:generate <PascalName>` and review the
  DDL before `pnpm migration:run`. `synchronize` stays `false` everywhere.
MD

cat > generate-migration.ts <<'TS'
import { execSync } from 'child_process';

const name = process.argv[2];
if (!name) {
  console.error('Migration name is required.');
  process.exit(1);
}
if (!/^[A-Z][A-Za-z0-9]*$/.test(name)) {
  console.error(`Migration name must be PascalCase (got "${name}").`);
  process.exit(1);
}
execSync(`pnpm typeorm migration:generate src/migrations/${name}`, { stdio: 'inherit' });
TS

touch src/migrations/.gitkeep

cat > src/config/stage.ts <<'TS'
export enum Stage {
  LOCAL = 'local',
  DOCKER = 'docker',
  PROD = 'prod',
}
export const isLocalLike = (stage?: string) => stage === Stage.LOCAL || stage === Stage.DOCKER;
TS

cat > src/entities/data-source.ts <<'TS'
import { config } from 'dotenv';
import { join } from 'path';
import { DataSource, DataSourceOptions } from 'typeorm';
import { SnakeNamingStrategy } from 'typeorm-naming-strategies';
import { isLocalLike } from '../config/stage';

// App and the typeorm CLI share this one DataSource; the CLI runs outside Nest DI, so it loads
// dotenv itself. Standalone layout: the .env sits at the repo root, so a plain config() finds it.
config();
const isLocal = isLocalLike(process.env.STAGE);

export const dataSourceOptions: DataSourceOptions = {
  type: 'postgres',
  host: process.env.DB_HOST ?? 'localhost',
  port: parseInt(process.env.DB_PORT ?? '5432', 10),
  username: process.env.DB_USER ?? '',
  password: process.env.DB_PASSWORD ?? '',
  database: process.env.DB_NAME ?? '',
  entities: [join(__dirname, '**', '*.entity.{ts,js}')],
  migrations: [join(__dirname, '..', 'migrations', '*.{js,ts}')],
  synchronize: false, // ALWAYS false — schema changes via migration only
  migrationsRun: false, // not at boot — explicit deploy step
  migrationsTableName: 'migrations',
  namingStrategy: new SnakeNamingStrategy(), // camelCase ↔ snake_case at DB level
  extra: { max: 20, connectionTimeoutMillis: 5000 },
  ...(!isLocal && { ssl: { rejectUnauthorized: false } }),
};

export default new DataSource(dataSourceOptions);
TS

cat > src/entities/common/core.entity.ts <<'TS'
import { CreateDateColumn, DeleteDateColumn, PrimaryGeneratedColumn, UpdateDateColumn } from 'typeorm';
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
  deletedAt?: Date; // camelCase; DB column deleted_at via SnakeNamingStrategy
}
TS

cat > src/entities/products/product.entity.ts <<'TS'
import { Column, Entity, Index } from 'typeorm';
import { Expose } from 'class-transformer';
import { SoftDeletableEntity } from '../common/core.entity';

@Index(['sku'], { unique: true, where: '"deleted_at" IS NULL' })
@Entity()
export class Product extends SoftDeletableEntity {
  @Column({ type: 'varchar', comment: 'SKU' })
  @Expose()
  sku!: string;

  @Column({ type: 'varchar', comment: '상품명' })
  @Expose()
  name!: string;

  @Column({ type: 'integer', comment: '가격(원)' })
  @Expose()
  unitPrice!: number; // DB column unit_price via SnakeNamingStrategy
}
TS

cat > src/common/dtos/pagination.dto.ts <<'TS'
import { ApiProperty } from '@nestjs/swagger';
import { Expose, Type } from 'class-transformer';
import { IsInt, IsOptional, Max, Min } from 'class-validator';

export class PaginationDto {
  @IsInt() @IsOptional() @Min(1) @Max(100) @Type(() => Number)
  limit = 15;

  @IsInt() @IsOptional() @Min(0) @Type(() => Number)
  offset = 0;
}

export class PaginationMetaDto {
  @ApiProperty({ description: '페이지 크기' }) @Expose() limit!: number;
  @ApiProperty({ description: '오프셋' }) @Expose() offset!: number;
  @ApiProperty({ description: '전체 개수' }) @Expose() total!: number;
}

// List wrapper — each domain subclasses and types `data`.
export abstract class PaginatedResDto {
  @Expose() @Type(() => PaginationMetaDto)
  pagination!: PaginationMetaDto;
}
TS

cat > src/common/exceptions/entity-not-found.exception.ts <<'TS'
import { NotFoundException } from '@nestjs/common';

/** The one NotFound shape every service throws — AllExceptionsFilter maps it to 404 + { code, entity, id }. */
export class EntityNotFoundException extends NotFoundException {
  constructor(
    public readonly entity: string,
    public readonly id: number,
  ) {
    super({ code: 'ENTITY_NOT_FOUND', message: `${entity} ${id} not found`, entity, id });
  }
}
TS

cat > src/common/guards/jwt-auth.guard.ts <<'TS'
import { CanActivate, ExecutionContext, Injectable, UnauthorizedException } from '@nestjs/common';
import { FastifyRequest } from 'fastify';

/** Requires `Authorization: Bearer <jwt>`. Every mutating route uses this guard. */
@Injectable()
export class JwtAuthGuard implements CanActivate {
  canActivate(ctx: ExecutionContext): boolean {
    const req = ctx.switchToHttp().getRequest<FastifyRequest>();
    const [scheme, token] = (req.headers.authorization ?? '').split(' ');
    if (scheme !== 'Bearer' || !token) throw new UnauthorizedException({ code: 'UNAUTHORIZED' });
    return true;
  }
}
TS

cat > src/common/filters/all-exceptions.filter.ts <<'TS'
import { ArgumentsHost, Catch, ExceptionFilter, HttpException, HttpStatus, Logger } from '@nestjs/common';
import { FastifyReply, FastifyRequest } from 'fastify';

@Catch()
export class AllExceptionsFilter implements ExceptionFilter {
  private readonly logger = new Logger(AllExceptionsFilter.name);

  catch(exception: unknown, host: ArgumentsHost) {
    const ctx = host.switchToHttp();
    const res = ctx.getResponse<FastifyReply>();
    const req = ctx.getRequest<FastifyRequest>();

    const isHttp = exception instanceof HttpException;
    const status = isHttp ? exception.getStatus() : HttpStatus.INTERNAL_SERVER_ERROR;
    const raw = isHttp ? exception.getResponse() : null;
    const message =
      typeof raw === 'string'
        ? raw
        : ((raw as { message?: string | string[] })?.message ?? 'Internal server error');
    const code = (raw as { code?: string })?.code; // machine-readable business code

    if (status >= 500) {
      this.logger.error(exception instanceof Error ? exception.stack : String(exception));
    }

    void res.status(status).send({
      statusCode: status,
      code,
      message,
      path: req.url,
      timestamp: new Date().toISOString(),
    });
  }
}
TS

cat > src/modules/products/dtos/client.products.dto.ts <<'TS'
import { ApiProperty } from '@nestjs/swagger';
import { Expose, Type } from 'class-transformer';
import { IsInt, IsString, Min } from 'class-validator';
import { PaginatedResDto } from '../../../common/dtos/pagination.dto';

export class CreateProductDto {
  @ApiProperty({ description: 'SKU' }) @IsString() sku!: string;
  @ApiProperty({ description: '상품명' }) @IsString() name!: string;
  @ApiProperty({ description: '가격(원)' }) @IsInt() @Min(0) unitPrice!: number;
}

export class ClientProductResDto {
  @ApiProperty({ description: '상품 ID' }) @Expose() id!: number;
  @ApiProperty({ description: 'SKU' }) @Expose() sku!: string;
  @ApiProperty({ description: '상품명' }) @Expose() name!: string;
  @ApiProperty({ description: '가격(원)' }) @Expose() unitPrice!: number;
}

export class ClientProductListResDto extends PaginatedResDto {
  @ApiProperty({ type: [ClientProductResDto], description: '상품 목록' })
  @Expose() @Type(() => ClientProductResDto) data!: ClientProductResDto[];
}
TS

cat > src/modules/products/client.products.service.ts <<'TS'
import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { plainToInstance } from 'class-transformer';
import { Repository } from 'typeorm';
import { Product } from '../../entities/products/product.entity';
import { PaginationDto } from '../../common/dtos/pagination.dto';
import { EntityNotFoundException } from '../../common/exceptions/entity-not-found.exception';
import { ClientProductListResDto, ClientProductResDto, CreateProductDto } from './dtos/client.products.dto';

@Injectable()
export class ClientProductsService {
  constructor(@InjectRepository(Product) private readonly productRepo: Repository<Product>) {}

  async list({ limit, offset }: PaginationDto): Promise<ClientProductListResDto> {
    const [data, total] = await this.productRepo.findAndCount({ take: limit, skip: offset });
    return plainToInstance(ClientProductListResDto, { data, pagination: { limit, offset, total } });
  }

  async get(id: number): Promise<ClientProductResDto> {
    const product = await this.productRepo.findOneBy({ id });
    if (!product) throw new EntityNotFoundException('Product', id);
    return plainToInstance(ClientProductResDto, product);
  }

  async create(dto: CreateProductDto): Promise<ClientProductResDto> {
    const saved = await this.productRepo.save(this.productRepo.create(dto));
    return plainToInstance(ClientProductResDto, saved);
  }
}
TS

cat > src/modules/products/client.products.controller.ts <<'TS'
import { Body, Controller, Get, Param, ParseIntPipe, Post, Query, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiCreatedResponse, ApiOkResponse, ApiOperation, ApiTags } from '@nestjs/swagger';
import { PaginationDto } from '../../common/dtos/pagination.dto';
import { JwtAuthGuard } from '../../common/guards/jwt-auth.guard';
import { ClientProductsService } from './client.products.service';
import { ClientProductListResDto, ClientProductResDto, CreateProductDto } from './dtos/client.products.dto';

@ApiTags('상품')
@Controller({ path: 'products', version: '1' }) // → /api/v1/products
export class ClientProductsController {
  constructor(private readonly clientProductsService: ClientProductsService) {}

  @Get()
  @ApiOperation({ summary: '상품 목록 조회' })
  @ApiOkResponse({ type: ClientProductListResDto })
  list(@Query() dto: PaginationDto): Promise<ClientProductListResDto> {
    return this.clientProductsService.list(dto);
  }

  @Get(':id')
  @ApiOperation({ summary: '상품 단건 조회' })
  @ApiOkResponse({ type: ClientProductResDto })
  get(@Param('id', ParseIntPipe) id: number): Promise<ClientProductResDto> {
    return this.clientProductsService.get(id);
  }

  @Post()
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({ summary: '상품 등록' })
  @ApiCreatedResponse({ type: ClientProductResDto })
  create(@Body() dto: CreateProductDto): Promise<ClientProductResDto> {
    return this.clientProductsService.create(dto);
  }
}
TS

cat > src/modules/products/client.products.module.ts <<'TS'
import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { Product } from '../../entities/products/product.entity';
import { ClientProductsController } from './client.products.controller';
import { ClientProductsService } from './client.products.service';

@Module({
  imports: [TypeOrmModule.forFeature([Product])],
  controllers: [ClientProductsController],
  providers: [ClientProductsService],
})
export class ClientProductsModule {}
TS

cat > src/modules/products/client.products.service.spec.ts <<'TS'
import { vi, type Mock } from 'vitest'; // describe/it/expect are globals (vitest.config.mts)
import { Test } from '@nestjs/testing';
import { getRepositoryToken } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Product } from '../../entities/products/product.entity';
import { EntityNotFoundException } from '../../common/exceptions/entity-not-found.exception';
import { ClientProductsService } from './client.products.service';

describe('ClientProductsService', () => {
  let service: ClientProductsService;
  // Keyed on Repository's method names, typed as vitest Mocks — no `as any`. TypeORM's overloaded
  // create/save do not fit `Mocked<Pick<Repository<Product>, ...>>` under TS 6, so this is the honest shape.
  let repo: Record<keyof Pick<Repository<Product>, 'findAndCount' | 'findOneBy' | 'create' | 'save'>, Mock>;

  beforeEach(async () => {
    repo = { findAndCount: vi.fn(), findOneBy: vi.fn(), create: vi.fn(), save: vi.fn() };
    const moduleRef = await Test.createTestingModule({
      providers: [ClientProductsService, { provide: getRepositoryToken(Product), useValue: repo }],
    }).compile();
    service = moduleRef.get(ClientProductsService);
  });

  it('list() paginates via findAndCount and returns a DTO with pagination meta', async () => {
    const rows = [Object.assign(new Product(), { id: 1, sku: 'A-1', name: 'a', unitPrice: 100 })];
    repo.findAndCount.mockResolvedValue([rows, 1]);

    const res = await service.list({ limit: 10, offset: 0 });

    expect(repo.findAndCount).toHaveBeenCalledWith({ take: 10, skip: 0 });
    expect(res.pagination).toEqual({ limit: 10, offset: 0, total: 1 });
    expect(res.data[0].sku).toBe('A-1');
  });

  it('get() throws EntityNotFoundException for an unknown id', async () => {
    repo.findOneBy.mockResolvedValue(null);

    await expect(service.get(999)).rejects.toThrow(EntityNotFoundException);
  });

  it('create() saves the entity built from the DTO and returns the response DTO', async () => {
    const dto = { sku: 'B-2', name: 'b', unitPrice: 200 };
    const entity = Object.assign(new Product(), dto);
    repo.create.mockReturnValue(entity);
    repo.save.mockResolvedValue(Object.assign(entity, { id: 2 }));

    const res = await service.create(dto);

    expect(repo.create).toHaveBeenCalledWith(dto);
    expect(repo.save).toHaveBeenCalledWith(entity);
    expect(res).toMatchObject({ id: 2, sku: 'B-2' });
  });
});
TS

cat > src/module-groups.ts <<'TS'
// AppModule imports AND Swagger include read these SAME arrays. A new domain module added here is
// registered everywhere at once — no drift possible.
import { ClientProductsModule } from './modules/products/client.products.module';

export const CLIENT_MODULES = [ClientProductsModule];
export const ADMIN_MODULES = [];
TS

cat > src/app.controller.ts <<'TS'
import { Controller, Get } from '@nestjs/common';

@Controller()
export class AppController {
  @Get('ping') ping() {
    return 'pong'; // liveness; prefix-excluded in main.ts
  }
}
TS

cat > src/app.module.ts <<'TS'
import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { dataSourceOptions } from './entities/data-source';
import { ADMIN_MODULES, CLIENT_MODULES } from './module-groups';
import { AppController } from './app.controller';

@Module({
  imports: [
    TypeOrmModule.forRoot({ ...dataSourceOptions, autoLoadEntities: true }),
    ...CLIENT_MODULES,
    ...ADMIN_MODULES,
  ],
  controllers: [AppController],
})
export class AppModule {}
TS

cat > src/main.ts <<'TS'
import 'reflect-metadata';
import { NestFactory, Reflector } from '@nestjs/core';
import { ClassSerializerInterceptor, RequestMethod, ValidationPipe, VersioningType } from '@nestjs/common';
import { FastifyAdapter, NestFastifyApplication } from '@nestjs/platform-fastify';
import { AppModule } from './app.module';
import { AllExceptionsFilter } from './common/filters/all-exceptions.filter';

async function bootstrap() {
  const app = await NestFactory.create<NestFastifyApplication>(AppModule, new FastifyAdapter());

  app.useGlobalPipes(new ValidationPipe({ whitelist: true, transform: true }));
  app.setGlobalPrefix('api', { exclude: [{ path: '/ping', method: RequestMethod.GET }] });
  app.enableVersioning({ type: VersioningType.URI }); // → /api/v1
  app.useGlobalInterceptors(
    new ClassSerializerInterceptor(app.get(Reflector), { strategy: 'excludeAll', excludePrefixes: ['_'] }),
  );
  app.useGlobalFilters(new AllExceptionsFilter());
  app.enableShutdownHooks();

  await app.listen({ port: parseInt(process.env.API_PORT ?? '9999', 10), host: '0.0.0.0' });
}
void bootstrap(); // `void`, not bare: oxlint no-floating-promises is an error, and CJS has no top-level await
TS

echo "sandbox built at $DEST (NestJS 12, CommonJS/nodenext, vitest 4 + oxlint, TypeORM 0.3)"
echo "  representative feature   src/modules/products (controller → service → Repository<Product> → dto → exception)"
echo "  test bar                 service only (client.products.service.spec.ts, vi.fn() mocked repository)"
echo "  primitives (src/common)  JwtAuthGuard 1 use, PaginationDto 2, PaginatedResDto 1, EntityNotFoundException 1, AllExceptionsFilter 1"
echo "  migration markers        src/entities/data-source.ts + generate-migration.ts (both present) — nestjs-migration sibling expected"
echo "  verify commands          pnpm exec tsc --noEmit / lint / test / test:cov / build"
