# Phase 6 · App bootstrap (§4, §5, §6.2)

Three files: `main.ts`, `app.module.ts`, `module-groups.ts`. Under `<api root>/src/` — the api root (`apps/api/` in monorepo mode, the repo root standalone — layout.md).

## src/main.ts — the order matters (§4)

```ts
import 'reflect-metadata';
import { initializeTransactionalContext } from 'typeorm-transactional';
import { NestFactory, Reflector } from '@nestjs/core';
import {
  ClassSerializerInterceptor, RequestMethod, ValidationPipe, VersioningType,
} from '@nestjs/common';
import { FastifyAdapter, NestFastifyApplication } from '@nestjs/platform-fastify';
import { ConfigService } from '@nestjs/config';
import fastifyCookie from '@fastify/cookie';
import fastifyCors from '@fastify/cors';
import * as qs from 'qs';
import { AppModule } from './app.module';
import { AllExceptionsFilter } from './common/filters/all-exceptions.filter';
import { isLocalLike } from './config/stage';
import { setSwagger } from './swagger';

async function bootstrap() {
  initializeTransactionalContext();                                    // 1. first

  const app = await NestFactory.create<NestFastifyApplication>(
    AppModule,
    new FastifyAdapter({ routerOptions: { querystringParser: (str) => qs.parse(str) } }), // 2. nested querystring (under routerOptions — top-level is deprecated FSTDEP022 in fastify 5, removed in 6)
    {
      bufferLogs: true,   // hold Nest's own boot lines until useLogger() hands them to pino (phase 7) — else the first ~13 lines are plain-text
      routeConflictPolicy: { duplicate: 'error', shadow: 'warn' }, // Nest 12 opt-in: a future `user/:id` next to `user/me` is flagged at boot, not found in prod
    },
  );
  const config = app.get(ConfigService);

  app.useGlobalPipes(new ValidationPipe({ whitelist: true, transform: true })); // 3.

  await app.register(fastifyCors, { origin: true, credentials: true });         // 4. (prod: whitelist)
  await app.register(fastifyCookie, { secret: config.get<string>('COOKIE_SECRET') });

  app.setGlobalPrefix('api', { exclude: [{ path: '/ping', method: RequestMethod.GET }] }); // 5.
  app.enableVersioning({ type: VersioningType.URI });                           // → /api/v1

  app.useGlobalInterceptors(                                                    // 6. serialize
    new ClassSerializerInterceptor(app.get(Reflector), {
      strategy: 'excludeAll', excludePrefixes: ['_'],
    }),
  );

  app.useGlobalFilters(new AllExceptionsFilter());                             // 7. (phase 7)
  app.enableShutdownHooks();                                                    // 8. graceful

  if (isLocalLike(config.get<string>('STAGE'))) setSwagger(app);                // 9. (phase 8)

  await app.listen({ port: config.get<number>('API_PORT') ?? 9999, host: '0.0.0.0' });
}
void bootstrap();   // `void`, not bare: oxlint no-floating-promises is an error, and CJS has no top-level await
```

> **Type the `config.get` calls.** Under `strict: true` + `@nestjs/config` 12,
> `config.get<string>('X')` is `string | undefined` — assigning it to a plain `string`
> is **TS2322**. Pass the generic and either accept `undefined` (the `isLocalLike` /
> `secret` params above do) or `?? default` it; where a value is truly required use
> `config.getOrThrow<string>('X')`. It is `API_PORT`, not `PORT`: the repo-root `.env`
> is shared with the web app and Next.js reads a bare `PORT` (config-env.md).

> **Boot log on Nest 12 is clean.** The Nest 11 `LegacyRouteConverter: Unsupported route
> path "/api/*"` warning is gone; the only pre-pino noise in `node dist/main.js` is dotenv's
> one-line `injected env (N) from .env` banner. (`nest build`/`nest start` additionally
> print `No files matched the asset pattern "**/*.hbs"` — that is nest-cli.json's asset glob
> on a tree with no templates yet, CLI output, not the app.) Anything else at startup is a
> real finding.

Key consequences of `strategy: 'excludeAll'`: only `@Expose()` fields go out, and
**controllers must return class instances** (entities/response DTOs), never plain
object literals — a literal comes back as `{}` (§4, §8.1).

## src/app.module.ts (§3.1, §6.2)

```ts
import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { DataSource } from 'typeorm';
import { SnakeNamingStrategy } from 'typeorm-naming-strategies';
import { addTransactionalDataSource } from 'typeorm-transactional';
import { dataSourceOptions } from './entities/data-source';
import { envValidationSchema } from './config/env.validation';
import dbConfig from './config/namespaces/db.config';
import { ADMIN_MODULES, CLIENT_MODULES } from './module-groups';
import { AppController } from './app.controller';

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
      envFilePath: '../../.env',        // monorepo: repo-root .env; standalone: '.env'
      load: [dbConfig],
      validationSchema: envValidationSchema,
      validationOptions: { libraryOptions: { abortEarly: false } },   // @nestjs/config 12: Joi options live under libraryOptions (config-env.md); a top-level abortEarly is TS2353
    }),
    TypeOrmModule.forRootAsync({
      useFactory: () => ({ ...dataSourceOptions, autoLoadEntities: true, namingStrategy: new SnakeNamingStrategy() }),
      async dataSourceFactory(options) {
        const ds = await new DataSource(options!).initialize();
        return addTransactionalDataSource(ds);     // transactional wiring
      },
    }),
    ...CLIENT_MODULES,
    ...ADMIN_MODULES,
  ],
  controllers: [AppController],
})
export class AppModule {}
```

## src/module-groups.ts (§5) — the shared arrays

```ts
// AppModule imports AND Swagger include read these SAME arrays. A new domain
// module added here is registered everywhere at once — no drift possible.
export const CLIENT_MODULES = [/* ClientUserModule, ... */];
export const ADMIN_MODULES  = [/* AdminUserModule,  ... */];
```
Start empty; phase 12 (nestjs-domain-module) fills them.

## src/app.controller.ts — /ping (prefix-excluded, §4)

```ts
import { Controller, Get } from '@nestjs/common';
@Controller()
export class AppController {
  @Get('ping') ping() { return 'pong'; }   // liveness; Dockerfile HEALTHCHECK hits this
}
```

## Gate

`envFilePath` is relative to **cwd**, not to this file. `pnpm --filter api start:dev`
runs from `apps/api`, so the repo-root `.env` is `'../../.env'` in monorepo mode and
plain `'.env'` standalone. Get it wrong and nothing throws — Joi reports every required
var as missing instead, which reads like a broken `.env` rather than a wrong path.

`main.ts` follows the 9-step order; `app.module.ts` wires ConfigModule (Joi) +
TypeOrmModule.forRootAsync (transactional); `module-groups.ts` arrays are imported
by BOTH AppModule and Swagger.

> **These two files are NOT final — phase 7 edits both.** It adds `LoggerModule.forRoot`
> + `HealthModule` to `app.module.ts`'s `imports`, and `app.useLogger(app.get(Logger))`
> to `main.ts` (see observability.md → "Wire the phase-7 pieces into the phase-6 files").
> `setSwagger` (phase 8) and `AllExceptionsFilter` (phase 7) are forward references —
> `main.ts` imports them now; their implementations land in those later phases. A full
> `tsc`/`nest build` therefore only passes after phase 8, which is why the compile gate
> is deferred there (build-config.md).
