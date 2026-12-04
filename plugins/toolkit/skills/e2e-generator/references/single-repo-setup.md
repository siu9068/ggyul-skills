# Single-Repo E2E 환경 설정 레퍼런스

싱글레포 NestJS 프로젝트(`src/` + `test/` 구조, `E2EStoryBase` 미사용)에서 E2E 스토리 테스트를 위한 환경 부트스트랩 패턴.

> 이 프로젝트에는 `E2EStoryBase`, `E2ETestEnvironment`, 공용 테스트 패키지(예: `@acme/testing`) 등의 모노레포 인프라가 **없다**.
> 대신 `test/` 디렉토리에서 직접 `supertest` + NestJS Testing 모듈을 사용한다.

## 1. 프로젝트 구조

```
project-root/
├── src/
│   ├── app.module.ts
│   ├── common/
│   │   └── setup.ts          # setupApp() — 글로벌 설정
│   ├── domains/
│   │   └── {domain}/
│   │       └── v1/
│   │           └── controllers/
│   ├── auth/
│   │   ├── guards/
│   │   │   └── jwt-auth.guard.ts   # JwtAuthGuard (단일 가드)
│   │   └── strategies/
│   │       └── jwt.strategy.ts
│   └── testing/                    # 테스트 유틸리티
│       ├── create-testing-module.ts
│       └── mock-repository.ts
├── test/
│   ├── app.e2e-spec.ts             # 기본 E2E (health check)
│   └── stories/                    # ← 스토리 E2E 테스트 디렉토리 (생성 필요)
│       └── {domain-feature}.story.e2e-spec.ts
└── package.json
```

## 2. E2E 부트스트랩 패턴

싱글레포에서는 `beforeAll` / `afterAll`에서 직접 앱을 부트스트랩한다.

### 2.1 Testcontainers (Fastify)

```typescript
import { Test, TestingModule } from '@nestjs/testing';
import {
  FastifyAdapter,
  NestFastifyApplication,
} from '@nestjs/platform-fastify';
import * as request from 'supertest';
import {
  PostgreSqlContainer,
  StartedPostgreSqlContainer,
} from '@testcontainers/postgresql';
import { initializeTransactionalContext } from 'typeorm-transactional';
import { AppModule } from '../../src/app.module';
import { setupApp } from '../../src/common/setup';

describe('{스토리 이름}', () => {
  let app: NestFastifyApplication;
  let postgres: StartedPostgreSqlContainer;
  let httpServer: ReturnType<NestFastifyApplication['getHttpServer']>;
  const originalEnv = { ...process.env };

  beforeAll(async () => {
    initializeTransactionalContext();

    postgres = await new PostgreSqlContainer().start();

    process.env.PG_HOST = postgres.getHost();
    process.env.PG_PORT = postgres.getPort().toString();
    process.env.PG_DATABASE = postgres.getDatabase();
    process.env.PG_USERNAME = postgres.getUsername();
    process.env.PG_PASSWORD = postgres.getPassword();
    process.env.JWT_SECRET_KEY = 'test-secret-key-minimum-32-chars!!';
    process.env.COOKIE_SECRET = 'test-cookie-secret-minimum-32-chars!!';
    process.env.CORS_ORIGINS = 'http://localhost:3000';
    process.env.RUN_MIGRATIONS = 'true';

    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleFixture.createNestApplication<NestFastifyApplication>(
      new FastifyAdapter(),
    );
    setupApp(app);
    await app.init();
    await app.getHttpAdapter().getInstance().ready();
    httpServer = app.getHttpServer();
  }, 60000);

  afterAll(async () => {
    await app.close();
    await postgres.stop();
    process.env = { ...originalEnv };
  });

  // 스토리 시나리오 작성
});
```

### 2.2 Testcontainers (Express)

```typescript
import { Test, TestingModule } from '@nestjs/testing';
import { INestApplication } from '@nestjs/common';
import * as request from 'supertest';
import {
  PostgreSqlContainer,
  StartedPostgreSqlContainer,
} from '@testcontainers/postgresql';
import { initializeTransactionalContext } from 'typeorm-transactional';
import { AppModule } from '../../src/app.module';
import { setupApp } from '../../src/common/setup';

describe('{스토리 이름}', () => {
  let app: INestApplication;
  let postgres: StartedPostgreSqlContainer;
  let httpServer: ReturnType<INestApplication['getHttpServer']>;
  const originalEnv = { ...process.env };

  beforeAll(async () => {
    initializeTransactionalContext();

    postgres = await new PostgreSqlContainer().start();

    process.env.PG_HOST = postgres.getHost();
    process.env.PG_PORT = postgres.getPort().toString();
    process.env.PG_DATABASE = postgres.getDatabase();
    process.env.PG_USERNAME = postgres.getUsername();
    process.env.PG_PASSWORD = postgres.getPassword();
    process.env.JWT_SECRET_KEY = 'test-secret-key-minimum-32-chars!!';
    process.env.COOKIE_SECRET = 'test-cookie-secret-minimum-32-chars!!';
    process.env.CORS_ORIGINS = 'http://localhost:3000';
    process.env.RUN_MIGRATIONS = 'true';

    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleFixture.createNestApplication();
    setupApp(app);
    await app.init();
    httpServer = app.getHttpServer();
  }, 60000);

  afterAll(async () => {
    await app.close();
    await postgres.stop();
    process.env = { ...originalEnv };
  });

  // 스토리 시나리오 작성
});
```

### 2.3 SQLite In-Memory (Fastify)

```typescript
import { Test, TestingModule } from '@nestjs/testing';
import {
  FastifyAdapter,
  NestFastifyApplication,
} from '@nestjs/platform-fastify';
import * as request from 'supertest';
import { initializeTransactionalContext } from 'typeorm-transactional';
import { TypeOrmModule } from '@nestjs/typeorm';
import { AppModule } from '../../src/app.module';
import { setupApp } from '../../src/common/setup';

describe('{스토리 이름}', () => {
  let app: NestFastifyApplication;
  let httpServer: ReturnType<NestFastifyApplication['getHttpServer']>;
  const originalEnv = { ...process.env };

  beforeAll(async () => {
    initializeTransactionalContext();

    process.env.JWT_SECRET_KEY = 'test-secret-key-minimum-32-chars!!';
    process.env.COOKIE_SECRET = 'test-cookie-secret-minimum-32-chars!!';
    process.env.CORS_ORIGINS = 'http://localhost:3000';

    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    })
      .overrideModule(TypeOrmModule)
      .useModule(
        TypeOrmModule.forRoot({
          type: 'better-sqlite3',
          database: ':memory:',
          synchronize: true,
          autoLoadEntities: true,
        }),
      )
      .compile();

    app = moduleFixture.createNestApplication<NestFastifyApplication>(
      new FastifyAdapter(),
    );
    setupApp(app);
    await app.init();
    await app.getHttpAdapter().getInstance().ready();
    httpServer = app.getHttpServer();
  }, 30000);

  afterAll(async () => {
    await app.close();
    process.env = { ...originalEnv };
  });

  // 스토리 시나리오 작성
});
```

### 2.4 Manual Docker (Fastify)

```typescript
import { Test, TestingModule } from '@nestjs/testing';
import {
  FastifyAdapter,
  NestFastifyApplication,
} from '@nestjs/platform-fastify';
import * as request from 'supertest';
import { initializeTransactionalContext } from 'typeorm-transactional';
import { AppModule } from '../../src/app.module';
import { setupApp } from '../../src/common/setup';

describe('{스토리 이름}', () => {
  let app: NestFastifyApplication;
  let httpServer: ReturnType<NestFastifyApplication['getHttpServer']>;
  const originalEnv = { ...process.env };

  beforeAll(async () => {
    initializeTransactionalContext();

    process.env.PG_HOST = process.env.E2E_PG_HOST || 'localhost';
    process.env.PG_PORT = process.env.E2E_PG_PORT || '5432';
    process.env.PG_DATABASE = process.env.E2E_PG_DATABASE || 'myapp_test';
    process.env.PG_USERNAME = process.env.E2E_PG_USERNAME || 'postgres';
    process.env.PG_PASSWORD = process.env.E2E_PG_PASSWORD || 'password';
    process.env.JWT_SECRET_KEY = 'test-secret-key-minimum-32-chars!!';
    process.env.COOKIE_SECRET = 'test-cookie-secret-minimum-32-chars!!';
    process.env.CORS_ORIGINS = 'http://localhost:3000';
    process.env.RUN_MIGRATIONS = 'true';

    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleFixture.createNestApplication<NestFastifyApplication>(
      new FastifyAdapter(),
    );
    setupApp(app);
    await app.init();
    await app.getHttpAdapter().getInstance().ready();
    httpServer = app.getHttpServer();
  }, 30000);

  afterAll(async () => {
    await app.close();
    process.env = { ...originalEnv };
  });

  // 스토리 시나리오 작성
});
```

## 3. 데이터 전달 패턴

싱글레포에서는 `E2EStoryBase`의 `setTestData` / `getTestData`가 없으므로, **클로저 변수**로 단계 간 데이터를 전달한다.

```typescript
describe('인증 스토리', () => {
  // ─────────────── 단계 간 공유 데이터 ───────────────
  const testData: Record<string, unknown> = {};

  // ─────────────── 정상 흐름 ───────────────

  it('1단계: 로그인하여 access_token을 발급받습니다', async () => {
    const response = await request(httpServer)
      .post('/api/v1/auth/login')
      .send({ email: 'admin@example.com', password: 'password123' });

    expect(response.status).toBe(200);
    expect(response.body).toHaveProperty('access_token');

    testData.accessToken = response.body.access_token;
  });

  it('2단계: 내 정보를 조회합니다', async () => {
    const response = await request(httpServer)
      .get('/api/v1/auth/me')
      .set('Authorization', `Bearer ${testData.accessToken}`);

    expect(response.status).toBe(200);
    expect(response.body).toHaveProperty('email');
  });
});
```

## 4. 인증 패턴

싱글레포 프로젝트는 단일 `JwtAuthGuard`를 사용한다 (모노레포의 `JwtBackofficeAuthGuard` / `JwtApiAuthGuard`와 다름).

```typescript
// 싱글레포 인증 가드: src/auth/guards/jwt-auth.guard.ts
// → @UseGuards(JwtAuthGuard) 하나만 존재

it('1단계: 로그인', async () => {
  const response = await request(httpServer)
    .post('/api/v1/auth/login')
    .send({ email: TEST_ACCOUNT.email, password: TEST_ACCOUNT.password });

  expect(response.status).toBe(200);
  expect(response.body).toHaveProperty('access_token');

  testData.accessToken = response.body.access_token;
});
```

## 5. Teardown 패턴

`onTeardown()` 메서드 대신 `afterAll` 블록 또는 마지막 `it` 단계에서 정리한다.

### 5.1 afterAll에서 정리

```typescript
afterAll(async () => {
  // 생성한 데이터 삭제
  if (testData.createdId) {
    await request(httpServer)
      .delete(`/api/v1/resources/${testData.createdId}`)
      .set('Authorization', `Bearer ${testData.accessToken}`);
  }

  await app.close();
  await postgres?.stop();
  process.env = { ...originalEnv };
});
```

### 5.2 DataSource 직접 접근

```typescript
import { DataSource } from 'typeorm';

afterAll(async () => {
  // API로 정리할 수 없는 경우 DataSource 직접 사용
  const dataSource = app.get(DataSource);
  await dataSource.query(`DELETE FROM resources WHERE name = 'test-resource'`);

  await app.close();
  await postgres?.stop();
  process.env = { ...originalEnv };
});
```

## 6. 테스트 실행 명령어

```bash
# package.json에 정의된 스크립트 사용
npm run test:e2e

# 또는 직접 실행
npx jest --config test/jest-e2e.json

# 특정 스토리만 실행
npx jest --config test/jest-e2e.json --testPathPattern=auth-login

# Verbose 모드
npx jest --config test/jest-e2e.json --verbose
```

## 7. 시드 데이터

싱글레포 프로젝트에서는 시드 데이터를 다음 위치에서 관리한다:

| 위치 | 설명 |
|------|------|
| `src/database/seeders/` | TypeORM 시더 파일 |
| `prisma/seed.ts` | Prisma 시더 (Prisma 사용 시) |

시드 데이터가 없는 경우, E2E 테스트의 `beforeAll` 또는 첫 번째 `it` 단계에서 직접 테스트 데이터를 생성한다.
