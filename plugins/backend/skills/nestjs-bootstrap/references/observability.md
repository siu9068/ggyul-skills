# Phase 7 · Observability (§9)

Exception filter, health check, structured logging. These live under
`src/common/` physically but are ops infra, not pure utils.

## src/common/filters/all-exceptions.filter.ts (§9.1)

Normalizes every error to one flat shape. `HttpException.getResponse()` may be a
string or an object (ValidationPipe returns an object) — flatten it or you get
`{ statusCode, message: { statusCode, ... } }`.

```ts
import {
  ArgumentsHost, Catch, ExceptionFilter, HttpException, HttpStatus, Logger,
} from '@nestjs/common';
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
    const code = (raw as { code?: string })?.code;   // machine-readable business code

    if (status >= 500) {                              // 5xx MUST log a stack — no black boxes
      this.logger.error(exception instanceof Error ? exception.stack : String(exception));
    }

    res.status(status).send({
      statusCode: status,
      code,                                           // undefined → omitted from JSON
      message,                                        // string | string[] (ValidationPipe = array)
      path: req.url,
      timestamp: new Date().toISOString(),
    });
  }
}
```

FE-branching errors throw a `code`:
`throw new NotFoundException({ message: '사용자가 없습니다', code: 'USER_NOT_FOUND' })`.
FE matches on `code`, never on the message string.

## src/common/health/ — @nestjs/terminus (§9.2)

```ts
import { Controller, Get, SerializeOptions } from '@nestjs/common';
import { HealthCheck, HealthCheckService, TypeOrmHealthIndicator } from '@nestjs/terminus';

@Controller('health')   // real path /api/health (global prefix) — K8s/ECS readiness probe
export class HealthController {
  constructor(private health: HealthCheckService, private db: TypeOrmHealthIndicator) {}

  @Get() @HealthCheck()
  @SerializeOptions({ strategy: 'exposeAll' })   // opt out of the global excludeAll (§4) — see below
  check() {
    return this.health.check([() => this.db.pingCheck('database')]);
  }
}
```

> **`@SerializeOptions({ strategy: 'exposeAll' })` is load-bearing here.** The global
> `ClassSerializerInterceptor({ strategy: 'excludeAll' })` (§4) strips any object with
> no `@Expose` metadata to `{}`. Terminus returns a plain `HealthCheckResult`, so
> without this override `/api/health` returns **200 with an empty body** — the liveness
> status code still passes, but the readiness diagnostic (which dependency is up/down)
> is silently gone. Any controller returning a framework/plain object under the global
> excludeAll needs the same opt-out.
`/api/health` (deep, checks DB) is distinct from `/ping` (prefix-excluded, process
liveness only, Dockerfile HEALTHCHECK).

Terminus 12 removed the legacy `HealthIndicator` base class and `HealthCheckError`. The
built-in `TypeOrmHealthIndicator.pingCheck` above is unaffected; a **custom** indicator
(Redis, an upstream API) is written against `HealthIndicatorService` (`.up()` / `.down()` /
`.attempt()`) and a timeout is chained as `.withTimeout(ms)` — the old `{ timeout }` option
is deprecated.

`src/common/health/health.module.ts` — the small module that AppModule imports:

```ts
import { Module } from '@nestjs/common';
import { TerminusModule } from '@nestjs/terminus';
import { HealthController } from './health.controller';

@Module({
  imports: [TerminusModule],
  controllers: [HealthController],
})
export class HealthModule {}
```

## Logging — nestjs-pino (§9.3)

```ts
// app.module imports:
LoggerModule.forRoot({ pinoHttp: { level: isLocalLike(process.env.STAGE) ? 'debug' : 'info' } }),
// main.ts, after create(): app.useLogger(app.get(Logger));
```
No `console.log` in business code — use the injected logger. JSON logs make
prod collection/search tractable.

## Wire the phase-7 pieces into the phase-6 files (edit them — they weren't final)

Phase 6 wrote `app.module.ts` and `main.ts` with forward references. Now edit BOTH to
add logging + health (the exception filter was already registered in phase 6's `main.ts`;
this phase only supplies its implementation).

`app.module.ts` — add the imports and three entries to the `imports` array:

```ts
import { LoggerModule } from 'nestjs-pino';
import { HealthModule } from './common/health/health.module';
import { isLocalLike } from './config/stage';
// ...
imports: [
  ConfigModule.forRoot({ /* ...phase 6... */ }),
  LoggerModule.forRoot({
    pinoHttp: { level: isLocalLike(process.env.STAGE) ? 'debug' : 'info' },
  }),
  TypeOrmModule.forRootAsync({ /* ...phase 6... */ }),
  HealthModule,
  ...CLIENT_MODULES,
  ...ADMIN_MODULES,
],
```

`main.ts` — right after `NestFactory.create(...)`, route Nest's logger through pino:

```ts
import { Logger } from 'nestjs-pino';
// ...
const app = await NestFactory.create<NestFastifyApplication>(AppModule, /* FastifyAdapter */);
app.useLogger(app.get(Logger));   // pino as the app logger
```

## Gate

`AllExceptionsFilter` registered globally in `main.ts`; `HealthController`
reachable at `/api/health` and returning a **non-empty** status object (not `{}` —
proves the `@SerializeOptions` opt-out works); pino wired in `app.module` +
`useLogger` in `main.ts`.
