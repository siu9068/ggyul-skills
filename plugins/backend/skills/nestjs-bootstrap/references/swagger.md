# Phase 8 · Swagger multi-doc (§5)

Three docs — Admin / Client / All — split by module `include`, built from the
SAME shared arrays as AppModule so a registered module can't be missing from docs.

## src/swagger.ts

```ts
import { INestApplication } from '@nestjs/common';
import { DocumentBuilder, SwaggerModule } from '@nestjs/swagger';
import { ADMIN_MODULES, CLIENT_MODULES } from './module-groups';

export function setSwagger(app: INestApplication) {
  const build = (title: string) =>
    new DocumentBuilder().setTitle(title).addBearerAuth().setVersion('1.0').build();

  const documentAll = SwaggerModule.createDocument(app, build('API All'), {
    deepScanRoutes: true, include: [],
  });
  const documentClient = SwaggerModule.createDocument(app, build('API Client'), {
    deepScanRoutes: false, include: CLIENT_MODULES,
  });
  const documentAdmin = SwaggerModule.createDocument(app, build('API Admin'), {
    deepScanRoutes: false, include: ADMIN_MODULES,
  });

  // Swagger UI options — keep the entered Bearer token across page reloads
  const options = { swaggerOptions: { persistAuthorization: true } };

  SwaggerModule.setup('docs/client', app, documentClient, options);
  SwaggerModule.setup('docs/admin', app, documentAdmin, options);
  SwaggerModule.setup('docs/all', app, documentAll, options);
  SwaggerModule.setup('docs', app, documentAll, options);
}
```

Mounted only when `isLocalLike(stage)` (guarded in `main.ts`, phase 6) — never
exposed in prod.

> **Requires `@fastify/static`** (in the minimal bundle, dependencies.md).
> `SwaggerModule.setup()` on the Fastify adapter serves the UI through it. If it's
> missing, the app initializes every module and then **crashes at `setSwagger()`
> before `app.listen()`** — and because Swagger only mounts under `isLocalLike`, that
> crash happens precisely in local+docker. Typecheck/build won't catch it; only a
> boot does (Phase 13).

## Authoring rules (§5.1) — enforced by nestjs-domain-module

- `@ApiOperation({ summary })` on **every** endpoint. Korean, noun-form
  ("사용자 목록 조회"). `description` only when summary needs extra context.
- `@ApiProperty({ description })` in Korean on **every** DTO property; add
  `example` when the format isn't self-evident. `@ApiPropertyOptional` for
  optional props.
- enum props: `enum` + `enumName` (without `enumName`, the schema inlines a
  literal and codegen duplicates the type).
- Response type declared via `@ApiOkResponse({ type })` — the return type alone
  doesn't document the wrapper DTO (§8.1).
- `@ApiTags` per controller, Korean domain name. No 'Admin' prefix on tags — the
  docs are already split.
- Wire keys are camelCase (DTO property = wire key); the doc never lies (§8.3).

## Gate

`setSwagger()` imports `CLIENT_MODULES`/`ADMIN_MODULES` from `module-groups.ts`
(same source as AppModule), mounts `/docs*`, and is called behind the
`isLocalLike` guard in `main.ts`. Booting with `STAGE=local` reaches `app.listen()`
and `GET /docs` returns 200 (proves `@fastify/static` is present).
