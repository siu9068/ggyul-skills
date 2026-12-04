#!/usr/bin/env bash
#
# Builds the sandbox for evals.json eval 1 (`nestjs-single-app-pair`): a single-app NestJS service
# with one representative feature (orders) that goes controller → service → repository → DTO →
# exception, tests the service layer only (the project's real bar), and keeps its cross-cutting
# primitives under src/common/ — a guard, a pagination DTO + clamp, a base repository, a shared
# NotFound exception, a date util. Every primitive has at least one real call site, so the snapshot's
# §8 `uses` column cannot be zero, and one (`slugify`) has zero call sites on purpose: it is the
# "0 uses is a candidate, not dead code" case the generated skill must not delete.
#
# Committed rather than improvised per run, for the same reason the frontend fixtures are: the eval's
# expected output ("test bar = service only", "Appendix A lists AuthGuard with 1 use") is only
# checkable against a fixed sandbox.
#
# The verify chain is real: `npm install`, `typecheck`, `test`, `test:cov`, and `build` all exit 0 on
# a fresh build. There is deliberately NO lint script — discovery must record "none" rather than invent
# one. No TypeORM, no migration markers (that is eval 4's case): `{{MIGRATION_POLICY}}` must resolve to
# the no-tooling shape.
#
# NEST_MAJOR selects the installed NestJS major (default 10 — today's fixture, unchanged):
#   NEST_MAJOR=10|11  CommonJS, jest + ts-jest, class-validator. Same files, only the ranges differ.
#   NEST_MAJOR=12     what `@nestjs/cli@12 new` actually emits, measured 2026-09-22: every @nestjs/*
#                     12 package is ESM-only (`"type":"module"`), so the project is `"type":"module"`
#                     with `module`/`moduleResolution: nodenext`, every relative import carries a `.js`
#                     specifier (rewritten below — the source heredocs stay byte-identical to 10/11),
#                     TypeScript 6 (which refuses to build without an explicit `rootDir`, TS5011,
#                     so tsconfig sets `rootDir: src`), and the test runner is vitest 4 (`vitest.config.ts`, globals, v8
#                     coverage) instead of jest — jest + ts-jest has no supported path through an
#                     ESM-only dependency tree. class-validator still works on 12 and is kept, so the
#                     validation idiom is the same across majors and only the version axis moves.
#                     A real 12 scaffold also ships oxlint; this fixture still has NO lint script, on
#                     purpose, so eval 1's "record lint as absent" invariant holds for every major.
#
# CONSISTENT=1 closes the two forks the default fixture leaves open, so Gate B2 has nothing left to
# interview: CONVENTIONS.md's mock sentence is rewritten to match what orders.service.spec.ts actually
# does (it constructs the real in-memory repository), and an update endpoint is added so the update-DTO
# convention has a precedent instead of an absence. The interactive eval uses it to measure the OTHER
# direction of over-asking: a settled profile must reach B2's recap without inventing a question.
#
# Usage:  [NEST_MAJOR=12] [CONSISTENT=1] bash evals/fixtures/nestjs-sandbox.sh <dest-dir>
# Then:   run the bootstrap against <dest-dir>, and
#         bash evals/check.sh <dest-dir>

set -euo pipefail
DEST="${1:?usage: nestjs-sandbox.sh <dest-dir>}"
NEST_MAJOR="${NEST_MAJOR:-10}"
CONSISTENT="${CONSISTENT:-0}"
case "$NEST_MAJOR" in
  10) NEST_RANGE='^10.4.15'; TEST_RUNNER=jest ;;
  11) NEST_RANGE='^11.0.0';  TEST_RUNNER=jest ;;
  12) NEST_RANGE='^12.0.1';  TEST_RUNNER=vitest ;;
  *) echo "unsupported NEST_MAJOR=$NEST_MAJOR (10, 11, 12)" >&2; exit 2 ;;
esac
mkdir -p "$DEST"; cd "$DEST"
mkdir -p src/orders/dto src/common/guards src/common/dto src/common/exceptions src/common/repositories src/common/utils src/entities

if [ "$NEST_MAJOR" = 12 ]; then
sed "s|@NEST_RANGE@|$NEST_RANGE|g" <<'JSON' > package.json
{
  "name": "orders-api",
  "version": "0.0.1",
  "private": true,
  "type": "module",
  "scripts": {
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "test:cov": "vitest run --coverage",
    "build": "tsc -p tsconfig.build.json",
    "start": "node dist/main.js"
  },
  "dependencies": {
    "@nestjs/common": "@NEST_RANGE@",
    "@nestjs/core": "@NEST_RANGE@",
    "@nestjs/platform-express": "@NEST_RANGE@",
    "class-transformer": "^0.5.1",
    "class-validator": "^0.14.1",
    "reflect-metadata": "^0.2.2",
    "rxjs": "^7.8.1"
  },
  "devDependencies": {
    "@types/node": "^24.0.0",
    "@vitest/coverage-v8": "^4.1.2",
    "typescript": "^6.0.2",
    "vitest": "^4.1.2"
  }
}
JSON

cat > tsconfig.json <<'JSON'
{
  "compilerOptions": {
    "module": "nodenext",
    "moduleResolution": "nodenext",
    "target": "ES2023",
    "strict": true,
    "experimentalDecorators": true,
    "emitDecoratorMetadata": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "outDir": "dist",
    "rootDir": "src",
    "types": ["vitest/globals", "node"]
  },
  "include": ["src/**/*.ts"]
}
JSON

cat > vitest.config.ts <<'TS'
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    globals: true,
    include: ['src/**/*.spec.ts'],
    coverage: { include: ['src/**/*.service.ts'] },
  },
});
TS
else
sed "s|@NEST_RANGE@|$NEST_RANGE|g" <<'JSON' > package.json
{
  "name": "orders-api",
  "version": "0.0.1",
  "private": true,
  "scripts": {
    "typecheck": "tsc --noEmit",
    "test": "jest",
    "test:cov": "jest --coverage",
    "build": "tsc -p tsconfig.build.json",
    "start": "node dist/main.js"
  },
  "dependencies": {
    "@nestjs/common": "@NEST_RANGE@",
    "@nestjs/core": "@NEST_RANGE@",
    "@nestjs/platform-express": "@NEST_RANGE@",
    "class-transformer": "^0.5.1",
    "class-validator": "^0.14.1",
    "reflect-metadata": "^0.2.2",
    "rxjs": "^7.8.1"
  },
  "devDependencies": {
    "@types/jest": "^29.5.14",
    "@types/node": "^22.10.2",
    "jest": "^29.7.0",
    "ts-jest": "^29.2.5",
    "typescript": "^5.7.2"
  },
  "jest": {
    "preset": "ts-jest",
    "testEnvironment": "node",
    "rootDir": "src",
    "testRegex": ".*\\.spec\\.ts$",
    "collectCoverageFrom": ["**/*.service.ts"]
  }
}
JSON

cat > tsconfig.json <<'JSON'
{
  "compilerOptions": {
    "module": "commonjs",
    "target": "ES2022",
    "strict": true,
    "experimentalDecorators": true,
    "emitDecoratorMetadata": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "outDir": "dist",
    "baseUrl": ".",
    "paths": { "@app/*": ["src/*"] },
    "types": ["jest", "node"]
  },
  "include": ["src/**/*.ts"]
}
JSON
fi
cat > tsconfig.build.json <<'JSON'
{ "extends": "./tsconfig.json", "exclude": ["src/**/*.spec.ts"] }
JSON

sed "s|@TEST_RUNNER@|$TEST_RUNNER|g" <<'MD' > CONVENTIONS.md
# Conventions

- Layers: Controller → Service → Repository → DTO → Exception. One folder per resource under `src/`.
- Cross-cutting code lives in `src/common/` and is imported, never copied.
- Tests: the **service layer only**, `*.spec.ts` beside the source, `@TEST_RUNNER@` with a hand-built mock
  repository. Controllers and repositories are not unit-tested.
- Errors: throw the shared `EntityNotFoundException`; never `new NotFoundException('...')` inline.
- Pagination: `PaginationQueryDto` + `paginate()` from `src/common/dto/pagination.dto.ts`, always.
- Routes: plural nouns, versioned under `/v1`.
- Never hand-write a migration; this project has no migration tooling yet — schema changes are applied
  by the DBA from the entity diff in the PR.
MD

cat > src/main.ts <<'TS'
import 'reflect-metadata';
import { NestFactory } from '@nestjs/core';
import { ValidationPipe } from '@nestjs/common';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  app.useGlobalPipes(new ValidationPipe({ whitelist: true, transform: true }));
  app.setGlobalPrefix('v1');
  await app.listen(3000);
}
void bootstrap();
TS

cat > src/app.module.ts <<'TS'
import { Module } from '@nestjs/common';
import { OrdersModule } from './orders/orders.module';

@Module({ imports: [OrdersModule] })
export class AppModule {}
TS

cat > src/entities/order.entity.ts <<'TS'
export type OrderStatus = 'pending' | 'paid' | 'shipped' | 'cancelled';

export interface Order {
  id: string;
  customerId: string;
  status: OrderStatus;
  total: number;
  createdAt: Date;
}
TS

cat > src/common/guards/auth.guard.ts <<'TS'
import { CanActivate, ExecutionContext, Injectable, UnauthorizedException } from '@nestjs/common';

/** Reads the `x-api-key` header. Every non-public route uses this guard. */
@Injectable()
export class AuthGuard implements CanActivate {
  canActivate(ctx: ExecutionContext): boolean {
    const req = ctx.switchToHttp().getRequest<{ headers: Record<string, string | undefined> }>();
    if (!req.headers['x-api-key']) throw new UnauthorizedException();
    return true;
  }
}
TS

cat > src/common/dto/pagination.dto.ts <<'TS'
import { IsInt, IsOptional, Max, Min } from 'class-validator';
import { Type } from 'class-transformer';

export class PaginationQueryDto {
  @IsOptional() @Type(() => Number) @IsInt() @Min(1)
  page = 1;

  @IsOptional() @Type(() => Number) @IsInt() @Min(1) @Max(100)
  limit = 20;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
}

/** Clamps page/limit and wraps a (rows, total) pair. The only pagination shape in this codebase. */
export function paginate<T>(items: T[], total: number, q: PaginationQueryDto): Paginated<T> {
  const limit = Math.min(Math.max(q.limit, 1), 100);
  const page = Math.max(q.page, 1);
  return { items, total, page, limit };
}
TS

cat > src/common/exceptions/entity-not-found.exception.ts <<'TS'
import { NotFoundException } from '@nestjs/common';

/** The one NotFound shape every service throws — the filter maps it to 404 + { code, entity, id }. */
export class EntityNotFoundException extends NotFoundException {
  constructor(public readonly entity: string, public readonly id: string) {
    super({ code: 'ENTITY_NOT_FOUND', entity, id });
  }
}
TS

cat > src/common/repositories/base.repository.ts <<'TS'
/** In-memory base repository; real persistence is out of scope for this fixture. */
export abstract class BaseRepository<T extends { id: string }> {
  protected rows: T[] = [];

  findById(id: string): T | undefined {
    return this.rows.find((r) => r.id === id);
  }

  findAndCount(offset: number, limit: number): [T[], number] {
    return [this.rows.slice(offset, offset + limit), this.rows.length];
  }

  save(row: T): T {
    const i = this.rows.findIndex((r) => r.id === row.id);
    if (i >= 0) this.rows[i] = row; else this.rows.push(row);
    return row;
  }
}
TS

cat > src/common/utils/date.util.ts <<'TS'
/** ISO date (yyyy-mm-dd) in UTC — the only date format the API emits. */
export function toIsoDate(d: Date): string {
  return d.toISOString().slice(0, 10);
}

/** Written for the upcoming products resource; no call site yet. */
export function slugify(s: string): string {
  return s.toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
}
TS

cat > src/orders/dto/create-order.dto.ts <<'TS'
import { IsNumber, IsString, Min } from 'class-validator';

export class CreateOrderDto {
  @IsString() customerId!: string;
  @IsNumber() @Min(0) total!: number;
}
TS

cat > src/orders/dto/order-response.dto.ts <<'TS'
import { Order } from '../../entities/order.entity';
import { toIsoDate } from '../../common/utils/date.util';

export class OrderResponseDto {
  id!: string;
  customerId!: string;
  status!: string;
  total!: number;
  createdAt!: string;

  static from(o: Order): OrderResponseDto {
    return { id: o.id, customerId: o.customerId, status: o.status, total: o.total, createdAt: toIsoDate(o.createdAt) };
  }
}
TS

cat > src/orders/orders.exception.ts <<'TS'
import { BadRequestException } from '@nestjs/common';

export class OrderNotCancellableException extends BadRequestException {
  constructor(id: string, status: string) {
    super({ code: 'ORDER_NOT_CANCELLABLE', id, status });
  }
}
TS

cat > src/orders/orders.repository.ts <<'TS'
import { Injectable } from '@nestjs/common';
import { BaseRepository } from '../common/repositories/base.repository';
import { Order } from '../entities/order.entity';

@Injectable()
export class OrdersRepository extends BaseRepository<Order> {}
TS

cat > src/orders/orders.service.ts <<'TS'
import { Injectable } from '@nestjs/common';
import { OrdersRepository } from './orders.repository';
import { CreateOrderDto } from './dto/create-order.dto';
import { OrderResponseDto } from './dto/order-response.dto';
import { OrderNotCancellableException } from './orders.exception';
import { EntityNotFoundException } from '../common/exceptions/entity-not-found.exception';
import { paginate, Paginated, PaginationQueryDto } from '../common/dto/pagination.dto';
import { Order } from '../entities/order.entity';

@Injectable()
export class OrdersService {
  constructor(private readonly repo: OrdersRepository) {}

  list(q: PaginationQueryDto): Paginated<OrderResponseDto> {
    const [rows, total] = this.repo.findAndCount((q.page - 1) * q.limit, q.limit);
    return paginate(rows.map(OrderResponseDto.from), total, q);
  }

  get(id: string): OrderResponseDto {
    const o = this.repo.findById(id);
    if (!o) throw new EntityNotFoundException('Order', id);
    return OrderResponseDto.from(o);
  }

  create(dto: CreateOrderDto): OrderResponseDto {
    const o: Order = { id: `ord_${Date.now()}`, customerId: dto.customerId, status: 'pending', total: dto.total, createdAt: new Date() };
    return OrderResponseDto.from(this.repo.save(o));
  }

  cancel(id: string): OrderResponseDto {
    const o = this.repo.findById(id);
    if (!o) throw new EntityNotFoundException('Order', id);
    if (o.status === 'shipped') throw new OrderNotCancellableException(id, o.status);
    return OrderResponseDto.from(this.repo.save({ ...o, status: 'cancelled' }));
  }
}
TS

cat > src/orders/orders.controller.ts <<'TS'
import { Body, Controller, Get, Param, Post, Query, UseGuards } from '@nestjs/common';
import { AuthGuard } from '../common/guards/auth.guard';
import { PaginationQueryDto } from '../common/dto/pagination.dto';
import { OrdersService } from './orders.service';
import { CreateOrderDto } from './dto/create-order.dto';

@Controller('orders')
@UseGuards(AuthGuard)
export class OrdersController {
  constructor(private readonly orders: OrdersService) {}

  @Get() list(@Query() q: PaginationQueryDto) { return this.orders.list(q); }
  @Get(':id') get(@Param('id') id: string) { return this.orders.get(id); }
  @Post() create(@Body() dto: CreateOrderDto) { return this.orders.create(dto); }
  @Post(':id/cancel') cancel(@Param('id') id: string) { return this.orders.cancel(id); }
}
TS

cat > src/orders/orders.module.ts <<'TS'
import { Module } from '@nestjs/common';
import { OrdersController } from './orders.controller';
import { OrdersService } from './orders.service';
import { OrdersRepository } from './orders.repository';

@Module({ controllers: [OrdersController], providers: [OrdersService, OrdersRepository] })
export class OrdersModule {}
TS

cat > src/orders/orders.service.spec.ts <<'TS'
import { OrdersService } from './orders.service';
import { OrdersRepository } from './orders.repository';
import { EntityNotFoundException } from '../common/exceptions/entity-not-found.exception';
import { OrderNotCancellableException } from './orders.exception';
import { PaginationQueryDto } from '../common/dto/pagination.dto';

describe('OrdersService', () => {
  let repo: OrdersRepository;
  let service: OrdersService;

  beforeEach(() => {
    repo = new OrdersRepository();
    service = new OrdersService(repo);
  });

  it('get throws EntityNotFoundException for an unknown id', () => {
    expect(() => service.get('nope')).toThrow(EntityNotFoundException);
  });

  it('create stores a pending order and returns an ISO date', () => {
    const r = service.create({ customerId: 'c1', total: 10 });
    expect(r.status).toBe('pending');
    expect(r.createdAt).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it('cancel refuses a shipped order', () => {
    const r = service.create({ customerId: 'c1', total: 10 });
    repo.save({ ...repo.findById(r.id)!, status: 'shipped' });
    expect(() => service.cancel(r.id)).toThrow(OrderNotCancellableException);
  });

  it('list paginates through the shared clamp', () => {
    service.create({ customerId: 'c1', total: 1 });
    const q = Object.assign(new PaginationQueryDto(), { page: 1, limit: 500 });
    expect(service.list(q).limit).toBe(100);
  });
});
TS

# ESM-only 12: nodenext resolution needs the `.js` specifier on every relative import. Rewritten here
# so the source heredocs above stay identical across majors — the only diff is the version axis.
if [ "$NEST_MAJOR" = 12 ]; then
  find src -name '*.ts' | while read -r f; do
    sed -E "s#(from '\.{1,2}/[^']+)'#\1.js'#" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
  done
fi

# ---- CONSISTENT=1: close the two undetermined fields ------------------------
if [ "$CONSISTENT" = 1 ]; then
  # (a) the doc disagreed with the only spec. Make the doc describe the code.
  perl -0pi -e 's/ with a hand-built mock\n  repository\./ constructing the real in-memory repository directly (`new XRepository()`, no mocks)./' CONVENTIONS.md
  # (c) an alias declared with 0 uses and no jest moduleNameMapper is a real fork (measured
  #     2026-09-23: the run asked which import style to use). Drop it; every file uses relative paths.
  perl -0pi -e 's/\n?\s*"paths": \{ "\@app\/\*": \["src\/\*"\] \},//' tsconfig.json
  # (d) no lockfile is committed, so the package manager was undetermined. Declare it in the manifest —
  #     the checklist's "declared, no lockfile" path, which is a detected value rather than a question.
  perl -0pi -e 's/  "private": true,/  "private": true,\n  "packageManager": "npm\@10.8.2",/' package.json

  # (b) no update endpoint meant no precedent for the update DTO. Give it one.
  cat > src/orders/dto/update-order.dto.ts <<'TSX'
import { IsNumber, IsOptional, Min } from 'class-validator';

export class UpdateOrderDto {
  @IsOptional() @IsNumber() @Min(0) total?: number;
}
TSX
  python3 - <<'PYX'
import pathlib
svc = pathlib.Path('src/orders/orders.service.ts'); s = svc.read_text()
s = s.replace("import { CreateOrderDto } from './dto/create-order.dto';",
              "import { CreateOrderDto } from './dto/create-order.dto';\nimport { UpdateOrderDto } from './dto/update-order.dto';")
s = s.replace("  cancel(id: string)",
              "  update(id: string, dto: UpdateOrderDto): OrderResponseDto {\n"
              "    const o = this.repo.findById(id);\n"
              "    if (!o) throw new EntityNotFoundException('Order', id);\n"
              "    return OrderResponseDto.from(this.repo.save({ ...o, ...dto }));\n"
              "  }\n\n  cancel(id: string)")
svc.write_text(s)

ctl = pathlib.Path('src/orders/orders.controller.ts'); c = ctl.read_text()
c = c.replace("import { Body, Controller, Get, Param, Post, Query, UseGuards }",
              "import { Body, Controller, Get, Param, Patch, Post, Query, UseGuards }")
c = c.replace("import { CreateOrderDto } from './dto/create-order.dto';",
              "import { CreateOrderDto } from './dto/create-order.dto';\nimport { UpdateOrderDto } from './dto/update-order.dto';")
c = c.replace("  @Post(':id/cancel')",
              "  @Patch(':id') update(@Param('id') id: string, @Body() dto: UpdateOrderDto) { return this.orders.update(id, dto); }\n"
              "  @Post(':id/cancel')")
ctl.write_text(c)

# the bar is service-only, so an untested new method would itself read as a convention fork
spec = pathlib.Path('src/orders/orders.service.spec.ts'); t = spec.read_text()
t = t.replace("  it('cancel refuses a shipped order'",
              "  it('update applies a partial change', () => {\n"
              "    const r = service.create({ customerId: 'c1', total: 10 });\n"
              "    expect(service.update(r.id, { total: 42 }).total).toBe(42);\n"
              "  });\n\n  it('cancel refuses a shipped order'")
spec.write_text(t)
PYX
  if [ "$NEST_MAJOR" = 12 ]; then
    for f in src/orders/dto/update-order.dto.ts src/orders/orders.service.ts src/orders/orders.controller.ts src/orders/orders.service.spec.ts; do
      sed -E "s#(from '\.{1,2}/[^']+)'#\1.js'#; s#\.js\.js'#.js'#g" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
    done
  fi
fi

cat > .gitignore <<'EOF'
node_modules
dist
coverage
EOF

echo "sandbox built at $DEST (NestJS $NEST_MAJOR, $TEST_RUNNER)"
echo "  representative feature   src/orders (controller → service → repository → dto → exception)"
echo "  test bar                 service only (orders.service.spec.ts) — controller/repository untested"
echo "  primitives (src/common)  AuthGuard 1 use, paginate 1, PaginationQueryDto 3, EntityNotFoundException 2, BaseRepository 1, toIsoDate 1, slugify 0"
echo "  verify commands          npm run typecheck / test / test:cov / build (all real; no lint script)"
echo "  migration tooling        none — MIGRATION_POLICY must take the no-tooling shape"
