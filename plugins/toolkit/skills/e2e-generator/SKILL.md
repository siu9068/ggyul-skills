---
name: e2e-generator
description: >-
  E2E 스토리 테스트를 생성한다. 컨트롤러를 분석해 순차적 시나리오 테스트를 자동 생성한다. "E2E 테스트 만들어줘", "e2e 스토리 작성", "스토리 테스트",
  "e2e story". E2E 스토리 테스트를 생성한다. 컨트롤러를 분석하여 순차적 시나리오 테스트를 자동 생성한다. 모노레포(E2EStoryBase 기반)와
  싱글레포(describe/it 기반) 모두 지원한다. "E2E 테스트 만들어줘", "e2e 스토리 작성", "e2e-generator", "E2E 테스트 생성", "스토리
  테스트", "e2e story" 등의 요청 시 사용한다. 단위 테스트·통합 테스트·목데이터 생성 요청에는 사용하지 말 것 — 그건 test-generator 담당이다.
  프로젝트 전체를 계획부터 실행, 보고서까지 테스트로 덮는 요청은 test-suite 담당이다.
---

# E2E Generator

컨트롤러 엔드포인트를 분석하여 스토리 기반 E2E 테스트를 생성한다.
모노레포(`E2EStoryBase` 클래스 상속)와 싱글레포(`describe/it` 직접 작성) 두 가지 프로젝트 구조를 지원한다.

## 0) 소스 오브 트루스

구현 규칙은 **`AGENTS.md`와 `docs/testing.md`를 1차 기준**으로 한다 (존재하는 경우). 이 문서는 규칙을 재서술하지 않고 **워크플로우 + 패턴 참조**만 정의한다.

## 스킬 내부 참조 자료

| 파일 | 설명 |
|------|------|
| `./references/e2e-patterns.md` | Part A(모노레포) / Part B(싱글레포) / Part C(공통) 패턴 레퍼런스 |
| `./references/single-repo-setup.md` | 싱글레포 E2E 환경 부트스트랩 패턴 (Testcontainers/SQLite/ManualDocker) |
| `./assets/story-template.ts` | 모노레포 스토리 템플릿 (E2EStoryBase 기반) |
| `./assets/story-template-single.ts` | 싱글레포 스토리 템플릿 (describe/it 기반) |

## 1) 워크플로우

```
Step 1: 프로젝트 타입 판별 + 타겟 식별
  → Step 2: 엔드포인트 분석
  → Step 3: 스토리 플로우 계획 (승인)
  → Step 4: 구현
  → Step 5: 검증
```

## 2) Step 1: 프로젝트 타입 판별 + 타겟 식별

### 2.1 프로젝트 타입 판별

| 조건 | 타입 | 패턴 참조 |
|------|------|-----------|
| `apps/` 디렉토리 존재 + 공용 테스트 패키지(예: `@acme/testing`) | **모노레포** | Part A (`e2e-patterns.md`) |
| `src/` + `test/` 디렉토리 (apps/ 없음) | **싱글레포** | Part B (`e2e-patterns.md`) + `single-repo-setup.md` |

```bash
# 프로젝트 타입 자동 판별
ls apps/ 2>/dev/null && echo "MONOREPO" || echo "SINGLE-REPO"
```

### 2.2 모노레포: 앱 결정

| 앱                 | E2E 디렉토리                   | Guard                    | 토큰 페이로드               | 시드 계정                                     |
| ------------------ | ------------------------------ | ------------------------ | --------------------------- | --------------------------------------------- |
| admin-api | `apps/admin-api-e2e/` | `JwtBackofficeAuthGuard` | `TokenPayload` (account_id) | `admin@example.com` / `password123` |
| api            | `apps/api-e2e/`            | `JwtApiAuthGuard`        | `ApiTokenPayload` (user_id) | `user@example.com` / `password123`            |

모호하면 질문 1개로 확정한다.

### 2.3 싱글레포: 환경 확인

```bash
# E2E 전략 확인 (test/app.e2e-spec.ts 읽어서 판별)
# - Testcontainers: PostgreSqlContainer import 존재
# - SQLite: better-sqlite3 / :memory: 사용
# - Manual Docker: E2E_PG_HOST 환경변수 사용

# HTTP 어댑터 확인
# - Fastify: FastifyAdapter import 존재
# - Express: INestApplication 사용 (FastifyAdapter 없음)
```

| 항목 | 확인 대상 | 비고 |
|------|-----------|------|
| E2E 전략 | `test/app.e2e-spec.ts` | Testcontainers / SQLite / ManualDocker |
| HTTP 어댑터 | `src/main.ts` 또는 `test/app.e2e-spec.ts` | Fastify / Express |
| 인증 가드 | `src/auth/guards/` | `JwtAuthGuard` (단일 가드) |
| 시드 계정 | `src/database/seeders/` 또는 `prisma/seed.ts` | 프로젝트마다 다름 |

### 2.4 도메인/컨트롤러 확인

```bash
# 모노레포
ls apps/{app}/src/domains/{domain}/v1/controllers/

# 싱글레포
ls src/domains/{domain}/v1/controllers/
```

컨트롤러를 읽어 엔드포인트, DTO, 예외 클래스를 파악한다.

### 2.5 기존 E2E 확인

```bash
# 모노레포
ls apps/{app}-e2e/src/stories/

# 싱글레포
ls test/stories/ 2>/dev/null || echo "stories 디렉토리 없음 — 생성 필요"
```

## 3) Step 2: 엔드포인트 분석

컨트롤러에서 추출할 정보:

| 항목               | 소스                                                                            |
| ------------------ | ------------------------------------------------------------------------------- |
| HTTP 메서드 + 경로 | `@Get()`, `@Post()`, `@Patch()`, `@Delete()` + `@Controller({ path, version })` |
| 인증 여부          | `@UseGuards()`, `@ApiBearerAuth()`                                              |
| Request DTO        | 메서드 파라미터의 `@Body()`, `@Query()`, `@Param()`                             |
| Response DTO       | 리턴 타입, `@ApiSuccessResponse()`, `@ApiPaginatedResponse()`                   |
| 에러 코드          | `@ApiErrorResponses([...])` 내 예외 클래스                                      |
| 상태 코드          | 200(기본), 201(생성), 204(삭제)                                                 |

필요시 서비스/예외 클래스 파일도 읽어 에러 식별자(error string)를 확인한다.

## 4) Step 3: 스토리 플로우 계획

**구현 전에 반드시 사용자 승인을 받는다.**

### 4.1 계획 출력 형식

```
프로젝트 타입: {모노레포 | 싱글레포}
스토리: {스토리 이름}

모노레포 → 파일: apps/{app}-e2e/src/stories/{name}.story.e2e-spec.ts
싱글레포 → 파일: test/stories/{name}.story.e2e-spec.ts

[정상 흐름]
1단계: {동작} → {기대 상태코드} / {검증 포인트}
2단계: ...

[실패 흐름]
N단계: {동작} → {기대 상태코드} / {에러 코드}

[Teardown]
{복원 전략}

이 플랜대로 구현할까요?
```

### 4.2 스토리 설계 원칙

- **정상 흐름 우선**: CRUD 순서대로 (생성 → 조회 → 수정 → 재조회 → 삭제)
- **데이터 의존성**: 이전 단계 결과를 다음 단계에 전달
  - 모노레포: `setTestData()` / `getTestData()`
  - 싱글레포: `testData` 클로저 객체
- **실패 흐름 후행**: 정상 흐름 완료 후 에러 케이스 검증
- **Teardown 필수**: 테스트에서 변경한 데이터는 반드시 원복

### 4.3 인증 처리

모든 인증 필요 API 테스트는 **첫 단계에서 로그인**하여 토큰을 획득한다.

- 모노레포 Backoffice: `access_token` + `refresh_token` 쿠키
- 모노레포 API: `access_token` + `set-cookie` 헤더
- 싱글레포: `access_token` (단일 `JwtAuthGuard`)

## 5) Step 4: 구현

### 5.1 파일 생성

| 타입 | 경로 | 템플릿 |
|------|------|--------|
| 모노레포 | `apps/{app}-e2e/src/stories/{name}.story.e2e-spec.ts` | `./assets/story-template.ts` |
| 싱글레포 | `test/stories/{name}.story.e2e-spec.ts` | `./assets/story-template-single.ts` |

패턴 참조: `./references/e2e-patterns.md`

### 5.2 모노레포 핵심 규칙

1. **import**: `E2EStoryBase` from `@acme/testing` + `E2ETestEnvironment` from `../support/e2e-test-environment`
2. **클래스 구조**: `E2EStoryBase<E2ETestEnvironment>` 상속
3. **시나리오**: `defineScenario()` 내에서 `it('N단계: {한국어 설명}')` 형식
4. **요청**: `this.ctx.env.request`로 HTTP 요청
5. **데이터 전달**: `this.setTestData(key, value)` / `this.getTestData<T>(key)`
6. **Teardown**: `onTeardown()`에서 재로그인 → 변경 데이터 원복
7. **실행**: 파일 하단에 `new MyStory(() => new E2ETestEnvironment()).run()`

### 5.3 싱글레포 핵심 규칙

1. **import**: `Test`, `TestingModule` from `@nestjs/testing` + `supertest` + `AppModule` from `../../src/app.module`
2. **구조**: `describe` + `beforeAll` (앱 부트스트랩) + `it` 블록 + `afterAll` (정리)
3. **시나리오**: `it('N단계: {한국어 설명}')` 형식
4. **요청**: `request(httpServer)`로 HTTP 요청
5. **데이터 전달**: `const testData: Record<string, unknown> = {}` 클로저 객체
6. **Teardown**: `afterAll`에서 데이터 원복 + 앱 종료 + 컨테이너 정리
7. **E2E 전략별 부트스트랩**: `./references/single-repo-setup.md` 참조

### 5.4 공통 규칙

1. **시나리오 형식**: `it('N단계: {한국어 설명}', async () => { ... })`
2. **상태 코드 검증**: `expect(response.status).toBe(N)`
3. **응답 필드 검증**: `expect(response.body).toHaveProperty(key, value)`
4. **페이지네이션 응답 검증**:
   ```typescript
   expect(response.body).toHaveProperty('items');
   expect(response.body).toHaveProperty('meta');
   expect(Array.isArray(response.body.items)).toBe(true);
   ```

### 5.5 Swagger 타입 사용 (선택)

타입 안전성이 필요한 경우 → `e2e-patterns.md` C.4 참조.

## 6) Step 5: 검증

### 모노레포

```bash
pnpm generate:e2e-types:{app-name}
pnpm test:e2e:{app-name}:verbose
```

### 싱글레포

```bash
npm run test:e2e
# 또는
npx jest --config test/jest-e2e.json --verbose
```

### 검증 체크리스트

- [ ] 모든 단계가 순차적으로 통과
- [ ] 정상 흐름 + 실패 흐름 모두 포함
- [ ] Teardown에서 데이터 원복 확인
- [ ] 기존 스토리와 충돌 없음
- [ ] (싱글레포) `test/stories/` 디렉토리가 jest-e2e.json에 포함되어 있는지 확인

## 7) 규칙

1. Step 3 승인 전까지 코드 생성 금지
2. 스토리 파일명은 `{도메인-기능}.story.e2e-spec.ts` 형식
3. 시드 데이터 계정만 사용 (하드코딩된 테스트 계정 금지)
4. JSDoc 주석으로 스토리 시나리오 설명 포함
5. Teardown에서 반드시 데이터 원복 (모노레포: `onTeardown()`, 싱글레포: `afterAll`)
6. 한국어로 단계 설명 작성 (`it('1단계: ...')`)
7. (싱글레포) `test/stories/` 디렉토리가 없으면 생성

## 8) 에러 복구

| 실패 | 조치 |
| --- | --- |
| 시드 데이터 계정 정보 불일치 | 모노레포: `libs/infrastructure/src/seeders/` 확인. 싱글레포: `src/database/seeders/` 또는 `prisma/seed.ts` 확인 |
| Swagger 타입 없음 | 모노레포: `pnpm generate:e2e-types:{app-name}` 실행. 싱글레포: Swagger 타입 생성 스크립트 확인 |
| 컨테이너 시작 실패 | Docker 실행 확인, E2E 테스트 재시도 |
| 인증 401 | 시더 계정 이메일/비밀번호 확인, 쿠키 처리 확인 |
| 테스트 간 데이터 충돌 | Teardown 복원 로직 점검 |
| (싱글레포) stories 디렉토리 미인식 | `jest-e2e.json`의 `testRegex` 또는 `roots` 설정에 `test/stories` 경로 포함 확인 |
