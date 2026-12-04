# E2E 패턴 레퍼런스

E2E 스토리 테스트 작성 시 참조하는 인프라 클래스, API, 패턴 모음.

> **프로젝트 타입 판별**: 이 문서는 모노레포와 싱글레포 두 가지 환경의 패턴을 모두 포함한다.
> Step 1에서 프로젝트 타입을 판별한 후 해당 섹션의 패턴만 참조한다.

---

# Part A: 모노레포 패턴

> `apps/` 디렉토리, 공용 테스트 패키지(예: `@acme/testing`), `E2EStoryBase` 클래스가 존재하는 모노레포 프로젝트용.

## A.1 E2EStoryBase 클래스 API

`libs/testing/src/e2e/e2e-story.base.ts`에 정의된 추상 클래스.

### 필수 구현

| 멤버                               | 타입   | 설명                             |
| ---------------------------------- | ------ | -------------------------------- |
| `get storyName(): string`          | getter | 스토리 이름 (describe 블록 제목) |
| `protected defineScenario(): void` | method | `it()` 블록으로 시나리오 정의    |

### 선택 구현

| 멤버                                          | 타입   | 설명                  |
| --------------------------------------------- | ------ | --------------------- |
| `protected async onSetup(): Promise<void>`    | method | 스토리 시작 전 초기화 |
| `protected async onTeardown(): Promise<void>` | method | 스토리 종료 후 정리   |

### 데이터 전달 API

```typescript
this.setTestData('accessToken', response.body.access_token);
const token = this.getTestData<string>('accessToken');
if (this.hasTestData('originalName')) { ... }
this.clearTestData();
```

### 컨텍스트

```typescript
this.ctx.env; // E2ETestEnvironment 인스턴스
this.ctx.env.request; // supertest 요청 객체
this.ctx.env.app; // NestFastifyApplication 인스턴스
```

### 스토리 실행 패턴

```typescript
const story = new MyStory(() => new E2ETestEnvironment());
story.run();
```

## A.2 E2ETestEnvironment 클래스

앱별로 `apps/{app}-e2e/src/support/e2e-test-environment.ts`에 정의.

### Backoffice (`apps/admin-api-e2e/`)

```typescript
import { E2ETestEnvironmentBase, getContainerInfoPath } from '@acme/testing';
import { AppModule } from '@acme/admin-api-app';

export class E2ETestEnvironment extends E2ETestEnvironmentBase {
  constructor() {
    super({
      containerInfoPath: getContainerInfoPath(__dirname),
      corsOrigins: ['http://localhost:3000'],
    });
  }
  protected getAppModule(): Type<unknown> {
    return AppModule;
  }
  protected async configureApp(): Promise<void> {
    const configService = this.app.get(ConfigService);
    const securityConfigValue = configService.get<SecurityConfig>('security');
    await this.app.register(fastifyCookie, {
      secret: securityConfigValue?.cookieSecret,
    });
  }
}
```

### API (`apps/api-e2e/`)

```typescript
import { AppModule } from '@acme/api-app';
// 나머지 구조 동일, AppModule만 다름
```

## A.3 모노레포 인증 패턴

### Backoffice 로그인

```typescript
const TEST_ACCOUNT = {
  email: 'admin@example.com',
  password: 'password123',
};

it('1단계: 로그인', async () => {
  const response = await this.ctx.env.request
    .post('/api/v1/auth/login')
    .send({ email: TEST_ACCOUNT.email, password: TEST_ACCOUNT.password });

  expect(response.status).toBe(200);
  expect(response.body).toHaveProperty('access_token');

  const setCookieHeader = response.headers['set-cookie'];
  const refreshTokenCookie = (
    Array.isArray(setCookieHeader) ? setCookieHeader : [setCookieHeader]
  ).find((cookie: string) => cookie.startsWith('refresh_token='));

  this.setTestData('accessToken', response.body.access_token);
  this.setTestData('refreshTokenCookie', refreshTokenCookie);
});
```

### API 로그인

```typescript
const TEST_USER = {
  email: 'user@example.com',
  password: 'password123',
};

it('1단계: 로그인', async () => {
  const response = await this.ctx.env.request
    .post('/api/v1/auth/login')
    .send({ email: TEST_USER.email, password: TEST_USER.password });

  expect(response.status).toBe(200);
  expect(response.body).toHaveProperty('access_token');

  this.setTestData('accessToken', response.body.access_token);
  const cookies = response.headers['set-cookie'];
  this.setTestData('cookies', cookies);
});
```

### 인증 헤더 설정

```typescript
const accessToken = this.getTestData<string>('accessToken');
const response = await this.ctx.env.request
  .get('/api/v1/some-endpoint')
  .set('Authorization', `Bearer ${accessToken}`);
```

## A.4 모노레포 파일 규칙

| 항목         | 규칙                              | 예시                                       |
| ------------ | --------------------------------- | ------------------------------------------ |
| 파일명       | `{도메인-기능}.story.e2e-spec.ts` | `auth-login.story.e2e-spec.ts`             |
| 경로         | `apps/{app}-e2e/src/stories/`     | `apps/admin-api-e2e/src/stories/` |
| import 경로  | `../support/e2e-test-environment` | 고정                                       |
| Swagger 타입 | `../types/api-schema`             | `pnpm generate:e2e-types:{app}` 후 사용    |

## A.5 모노레포 Teardown 패턴

### 수정 데이터 복원

```typescript
protected async onTeardown(): Promise<void> {
  const loginResponse = await this.ctx.env.request
    .post('/api/v1/auth/login')
    .send({ email: TEST_ACCOUNT.email, password: TEST_ACCOUNT.password });

  if (loginResponse.status === 200 && this.hasTestData('originalName')) {
    const originalName = this.getTestData<string>('originalName');
    await this.ctx.env.request
      .patch('/api/v1/auth/me')
      .set('Authorization', `Bearer ${loginResponse.body.access_token}`)
      .send({ name: originalName });
  }
}
```

### 생성 데이터 삭제

```typescript
protected async onTeardown(): Promise<void> {
  const loginResponse = await this.ctx.env.request
    .post('/api/v1/auth/login')
    .send({ email: TEST_ACCOUNT.email, password: TEST_ACCOUNT.password });

  if (loginResponse.status === 200 && this.hasTestData('createdId')) {
    const id = this.getTestData<string>('createdId');
    await this.ctx.env.request
      .delete(`/api/v1/resources/${id}`)
      .set('Authorization', `Bearer ${loginResponse.body.access_token}`);
  }
}
```

## A.6 모노레포 테스트 실행

```bash
pnpm test:e2e
pnpm test:e2e:backoffice:verbose
pnpm test:e2e:ivi:verbose
pnpm test:e2e -- --testPathPattern=auth-login
pnpm generate:e2e-types:backoffice
pnpm generate:e2e-types:api
```

## A.7 모노레포 시드 데이터

| 앱         | 시더 위치                                               | 테스트 계정                                   |
| ---------- | ------------------------------------------------------- | --------------------------------------------- |
| Backoffice | `libs/infrastructure/src/seeders/`                      | `admin@example.com` / `password123` |
| API    | `libs/infrastructure/src/seeders/` (10-local-test-data) | `user@example.com` / `password123`            |

---

# Part B: 싱글레포 패턴

> `src/` + `test/` 구조의 싱글레포 프로젝트용 (`apps/` 없음). `E2EStoryBase` 없이 직접 `describe/it` + `supertest`로 작성.
> 환경 부트스트랩 상세 패턴은 `./single-repo-setup.md` 참조.

## B.1 구조 개요

싱글레포에서는 모노레포의 추상 클래스(`E2EStoryBase`, `E2ETestEnvironment`) 대신 직접적인 Jest 패턴을 사용한다.

| 모노레포 | 싱글레포 |
| --- | --- |
| `E2EStoryBase` 클래스 상속 | `describe` + `it` 블록 직접 작성 |
| `this.ctx.env.request` | `request(httpServer)` (supertest) |
| `this.setTestData(k, v)` | `testData[k] = v` (클로저 객체) |
| `this.getTestData<T>(k)` | `testData[k] as T` |
| `onTeardown()` 메서드 | `afterAll()` 블록 |
| `new MyStory(() => new E2ETestEnvironment()).run()` | `beforeAll()`에서 직접 앱 부트스트랩 |
| `apps/{app}-e2e/src/stories/` | `test/stories/` |

## B.2 데이터 전달

```typescript
describe('스토리 이름', () => {
  const testData: Record<string, unknown> = {};

  it('1단계: 로그인', async () => {
    const response = await request(httpServer)
      .post('/api/v1/auth/login')
      .send({ email: TEST_ACCOUNT.email, password: TEST_ACCOUNT.password });

    expect(response.status).toBe(200);
    testData.accessToken = response.body.access_token;
  });

  it('2단계: 리소스 조회', async () => {
    const response = await request(httpServer)
      .get('/api/v1/resources')
      .set('Authorization', `Bearer ${testData.accessToken}`);

    expect(response.status).toBe(200);
  });
});
```

## B.3 싱글레포 인증 패턴

싱글레포는 단일 `JwtAuthGuard`를 사용한다 (모노레포의 앱별 가드와 다름).

```typescript
const TEST_ACCOUNT = {
  email: '{시드_계정_이메일}',
  password: 'password123',
};

it('1단계: 로그인', async () => {
  const response = await request(httpServer)
    .post('/api/v1/auth/login')
    .send({ email: TEST_ACCOUNT.email, password: TEST_ACCOUNT.password });

  expect(response.status).toBe(200);
  expect(response.body).toHaveProperty('access_token');

  testData.accessToken = response.body.access_token;
});
```

### 인증 헤더 설정

```typescript
const response = await request(httpServer)
  .get('/api/v1/some-endpoint')
  .set('Authorization', `Bearer ${testData.accessToken}`);
```

## B.4 싱글레포 파일 규칙

| 항목       | 규칙                              | 예시                                    |
| ---------- | --------------------------------- | --------------------------------------- |
| 파일명     | `{도메인-기능}.story.e2e-spec.ts` | `auth-login.story.e2e-spec.ts`          |
| 경로       | `test/stories/`                   | `test/stories/auth-login.story.e2e-spec.ts` |
| import 경로 | `../../src/app.module`            | AppModule 직접 import                   |
| setup 경로 | `../../src/common/setup`          | `setupApp()` 직접 import               |

## B.5 싱글레포 Teardown 패턴

### afterAll에서 정리

```typescript
afterAll(async () => {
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

### DataSource 직접 접근

```typescript
import { DataSource } from 'typeorm';

afterAll(async () => {
  const dataSource = app.get(DataSource);
  await dataSource.query(`DELETE FROM resources WHERE name = 'test-resource'`);

  await app.close();
  await postgres?.stop();
  process.env = { ...originalEnv };
});
```

## B.6 싱글레포 테스트 실행

```bash
npm run test:e2e
npx jest --config test/jest-e2e.json
npx jest --config test/jest-e2e.json --testPathPattern=auth-login
npx jest --config test/jest-e2e.json --verbose
```

## B.7 싱글레포 시드 데이터

| 위치 | 설명 |
|------|------|
| `src/database/seeders/` | TypeORM 시더 파일 |
| `prisma/seed.ts` | Prisma 시더 (Prisma 사용 시) |

시드 데이터가 없는 경우, `beforeAll` 또는 첫 번째 `it` 단계에서 직접 테스트 데이터를 생성한다.

---

# Part C: 공통 패턴

프로젝트 타입과 무관하게 동일한 패턴.

> **요청 객체 표기**: 모노레포 `this.ctx.env.request`, 싱글레포 `request(httpServer)` — 이하 `{request}`로 표기.

## C.1 HTTP 요청 패턴

### GET (단건 조회)

```typescript
it('N단계: 리소스를 조회합니다', async () => {
  const response = await {request}
    .get(`/api/v1/resources/${id}`)
    .set('Authorization', `Bearer ${accessToken}`);

  expect(response.status).toBe(200);
  expect(response.body).toHaveProperty('id', id);
});
```

### GET (목록 + 페이지네이션)

```typescript
it('N단계: 리소스 목록을 조회합니다', async () => {
  const response = await {request}
    .get('/api/v1/resources')
    .query({ page: 1, limit: 10 })
    .set('Authorization', `Bearer ${accessToken}`);

  expect(response.status).toBe(200);
  expect(response.body).toHaveProperty('items');
  expect(response.body).toHaveProperty('meta');
  expect(Array.isArray(response.body.items)).toBe(true);
});
```

### POST (생성)

```typescript
it('N단계: 리소스를 생성합니다', async () => {
  const response = await {request}
    .post('/api/v1/resources')
    .set('Authorization', `Bearer ${accessToken}`)
    .send({ name: '테스트 리소스', description: '설명' });

  expect(response.status).toBe(201);
  expect(response.body).toHaveProperty('id');
  expect(response.body).toHaveProperty('name', '테스트 리소스');
});
```

### PATCH (수정)

```typescript
it('N단계: 리소스를 수정합니다', async () => {
  const response = await {request}
    .patch(`/api/v1/resources/${id}`)
    .set('Authorization', `Bearer ${accessToken}`)
    .send({ name: '수정된 이름' });

  expect(response.status).toBe(200);
  expect(response.body).toHaveProperty('name', '수정된 이름');
});
```

### DELETE (삭제)

```typescript
it('N단계: 리소스를 삭제합니다', async () => {
  const response = await {request}
    .delete(`/api/v1/resources/${id}`)
    .set('Authorization', `Bearer ${accessToken}`);

  expect(response.status).toBe(204);
});
```

## C.2 에러 검증 패턴

### 인증 실패 (401)

```typescript
it('N단계: 토큰 없이 요청하면 401을 반환합니다', async () => {
  const response = await {request}.get('/api/v1/auth/me');
  expect(response.status).toBe(401);
});
```

### 잘못된 자격증명 (401)

```typescript
it('N단계: 잘못된 비밀번호로 로그인하면 401을 반환합니다', async () => {
  const response = await {request}
    .post('/api/v1/auth/login')
    .send({ email: TEST_ACCOUNT.email, password: 'wrong_password' });

  expect(response.status).toBe(401);
  expect(response.body).toHaveProperty('error', 'INVALID_CREDENTIALS');
});
```

### 리소스 미발견 (404)

```typescript
it('N단계: 존재하지 않는 리소스를 조회하면 404를 반환합니다', async () => {
  const response = await {request}
    .get('/api/v1/resources/00000000-0000-0000-0000-000000000000')
    .set('Authorization', `Bearer ${accessToken}`);

  expect(response.status).toBe(404);
  expect(response.body).toHaveProperty('error', 'RESOURCE_NOT_FOUND');
});
```

### 요청 검증 실패 (400)

```typescript
it('N단계: 잘못된 데이터로 생성하면 400을 반환합니다', async () => {
  const response = await {request}
    .post('/api/v1/resources')
    .set('Authorization', `Bearer ${accessToken}`)
    .send({});

  expect(response.status).toBe(400);
  expect(response.body).toHaveProperty('message');
});
```

### 중복 (409)

```typescript
it('N단계: 이미 존재하는 리소스를 생성하면 409를 반환합니다', async () => {
  const response = await {request}
    .post('/api/v1/resources')
    .set('Authorization', `Bearer ${accessToken}`)
    .send({ name: '중복된 이름' });

  expect(response.status).toBe(409);
  expect(response.body).toHaveProperty('error', 'RESOURCE_ALREADY_EXISTS');
});
```

## C.3 DataSource 직접 접근 패턴

API로 데이터를 준비/정리할 수 없는 경우 DataSource를 직접 사용한다.

### 모노레포

```typescript
protected async onSetup(): Promise<void> {
  const dataSource = this.ctx.env.app.get(DataSource);
  await dataSource.query(`INSERT INTO ...`);
}
```

### 싱글레포

```typescript
beforeAll(async () => {
  // ... 앱 부트스트랩 후
  const dataSource = app.get(DataSource);
  await dataSource.query(`INSERT INTO ...`);
});
```

> 가능하면 API를 통한 데이터 준비/정리를 우선한다. DataSource 직접 접근은 API가 불가능한 경우에만 사용.

## C.4 Swagger 타입 활용 (선택)

```typescript
import { components } from '../types/api-schema';

type LoginRequest = components['schemas']['LoginRequestDto'];
type LoginResponse = components['schemas']['LoginResponseDto'];

it('N단계: 로그인', async () => {
  const loginData: LoginRequest = {
    email: 'user@example.com',
    password: 'password123',
  };

  const response = await {request}
    .post('/api/v1/auth/login')
    .send(loginData);

  expect(response.status).toBe(200);
  const data = response.body as LoginResponse;
  expect(data.access_token).toBeDefined();
});
```

> 모노레포: `pnpm generate:e2e-types:{app}` 으로 타입 생성.
> 싱글레포: Swagger 타입 생성 스크립트가 있다면 사용, 없으면 수동 타입 선언.
