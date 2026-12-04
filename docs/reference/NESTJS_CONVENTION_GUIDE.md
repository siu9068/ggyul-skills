# NestJS 프로젝트 컨벤션 / 아키텍처 가이드

이 문서는 신규 NestJS 프로젝트를 시작할 때 그대로 적용할 수 있는 **구조·설정 컨벤션**을 정리한 것이다.
구체적인 비즈니스 로직(인증 정책, 캐시 등)은 제외하고, 어떤 프로젝트에서도 재사용 가능한 **뼈대**만 담는다.

> 적용 대상: NestJS + Fastify + TypeORM(PostgreSQL) 기반 백엔드
> 위치: **pnpm workspace 모노레포의 `apps/api`** (FE 가이드 §15.3과 한 쌍 — `packages/contracts` 공유). 패키지 매니저는 **pnpm**으로 통일한다. 단독 레포로 쓸 때도 pnpm 기준.
> 핵심 철학: **Admin / Client 이중 인터페이스(dual-interface)** + **도메인 모듈 패턴** + **fail-fast 설정**

---

## 목차

1. [기술 스택 & 핵심 의존성](#1-기술-스택--핵심-의존성)
2. [디렉토리 & 네이밍 컨벤션](#2-디렉토리--네이밍-컨벤션-) ⭐
3. [환경변수 관리](#3-환경변수-관리-) ⭐
4. [부트스트랩 컨벤션 (`main.ts`)](#4-부트스트랩-컨벤션-maints)
5. [Swagger 멀티 문서 컨벤션](#5-swagger-멀티-문서-컨벤션-) ⭐
6. [TypeORM & 마이그레이션 컨벤션](#6-typeorm--마이그레이션-컨벤션)
7. [엔티티 컨벤션](#7-엔티티-컨벤션-) ⭐
8. [공통 유틸 / DTO 컨벤션](#8-공통-유틸--dto-컨벤션-srccommon)
9. [관측성: 헬스체크 · 로깅 · 예외 처리](#9-관측성-헬스체크--로깅--예외-처리)
10. [인프라 / 빌드 설정 컨벤션](#10-인프라--빌드-설정-컨벤션)
11. [신규 프로젝트 셋업 체크리스트](#11-신규-프로젝트-셋업-체크리스트)
12. [부록: 의도적으로 제외한 것](#부록-의도적으로-제외한-것)

> ⭐ = 이 가이드의 핵심 차별점 (dual-interface 구조의 뼈대)

---

## 1. 기술 스택 & 핵심 의존성

| 영역 | 선택 | 이유 |
|------|------|------|
| Framework | NestJS + **Fastify** 어댑터 | Express보다 빠른 성능 |
| DB | PostgreSQL + **TypeORM** | 마이그레이션 기반 스키마 관리 |
| 네이밍 | `typeorm-naming-strategies` (SnakeNamingStrategy) | DB 컬럼은 snake_case, 코드는 camelCase |
| 트랜잭션 | `typeorm-transactional` | 데코레이터 기반 트랜잭션 |
| 검증/직렬화 | `class-validator` + `class-transformer` | DTO 검증 및 응답 직렬화 |
| 환경변수 검증 | `joi` | 부팅 시 env 스키마 검증(fail-fast) |
| 문서화 | `@nestjs/swagger` | Admin/Client 분리 문서 |
| 설정 | `@nestjs/config` (`.env`) | 환경변수 중앙 관리 |
| 쿼리 파서 | `qs` | 중첩 쿼리스트링 파싱 |

**복사해 올 최소 의존성 묶음**
```
@nestjs/common @nestjs/core @nestjs/config @nestjs/platform-fastify
@nestjs/typeorm @nestjs/swagger @fastify/cookie @fastify/cors
typeorm pg typeorm-naming-strategies typeorm-transactional
class-validator class-transformer joi qs dotenv reflect-metadata
```

**권장 추가 (관측성 — §9)**
```
@nestjs/terminus      # 헬스체크(readiness/liveness)
nestjs-pino pino-http # 구조적 JSON 로깅
```

> **파일 업로드는 presigned URL 방식을 기본으로 한다.** 클라이언트가 서버에 업로드 URL만 요청(`POST .../uploads/presign`)하고, 실제 파일 바이트는 클라이언트 → 스토리지(S3 등)로 **직접** 전송한다. 서버는 발급(presign)과 메타데이터만 다루고 파일 스트림을 중계하지 않는다. 그래서 서버측 멀티파트 수신이 불필요하며 `@fastify/multipart`를 기본 묶음에서 제외했다.
> 발급에는 `@aws-sdk/client-s3` + `@aws-sdk/s3-request-presigner`(`getSignedUrl`)를 쓴다. 서버가 직접 멀티파트 바이트를 받아야 하는 예외적 경우에만 `@fastify/multipart`를 추가한다.

---

## 2. 디렉토리 & 네이밍 컨벤션 ⭐

### 2.1 전체 구조
```
src/
├── main.ts                 # 부트스트랩 + Swagger 세팅
├── app.module.ts           # 루트 모듈 (전역 모듈 등록)
├── module-groups.ts        # CLIENT_MODULES / ADMIN_MODULES 공유 배열 (§5)
├── app.controller.ts       # /ping 등 헬스체크
├── config/                 # 설정·인프라 (env 검증, registerAs 타입 config 등)
│   ├── env.validation.ts   # Joi 스키마
│   ├── stage.ts            # Stage enum + isLocalLike 헬퍼 (§3.3)
│   └── namespaces/         # registerAs 타입 네임스페이스 (db.config.ts ...)
├── common/                 # 프레임워크 횡단 배선 (필터·인터셉터·데코레이터·베이스 DTO·헬스체크) — §8·§9
│   ├── filters/            # 전역 예외 필터 (§9.1)
│   └── health/             # 헬스체크 컨트롤러 (§9.2)
├── modules/                # feature 모듈 (핵심) — Admin/Client 이중 인터페이스
│   └── [domain]/
├── entities/               # TypeORM 엔티티 (도메인별 폴더)
│   ├── data-source.ts      # DataSource 정의
│   └── common/             # CoreEntity 등 공통 엔티티 (src/common과 경로가 달라 충돌 없음)
├── migrations/             # 마이그레이션 파일
└── types/                  # 전역 타입 선언 (*.d.ts)
```

> **구조 규칙 (혼동·충돌·정직성).** 아래 셋은 이름이 사고를 부르거나 내용과 어긋나던 지점을 못 박은 것이다.
> - **`module-groups.ts` (구 `app.modules.ts`)** — `app.module.ts`(루트 모듈)와 한 글자 차이는 자동완성·리뷰에서 사고를 부른다. 내용이 `CLIENT_MODULES`/`ADMIN_MODULES` 묶음 레지스트리이므로 이름을 내용에 맞춘다.
> - **`common/`은 `modules/` 밖, `src/` 최상위에 둔다** — 필터·인터셉터·데코레이터·베이스 DTO는 도메인 개념이 아니라 프레임워크 횡단 배선이다. 도메인 밖으로 빼면 `entities/common/`과의 이름 충돌도 자연 해소된다(`src/common` vs `src/entities/common`).
> - **`modules/` (구 `domain/`)** — 엔티티를 `src/entities/`로 뺐으므로 이 폴더엔 도메인 모델이 아니라 NestJS feature 모듈(controller·service·module·dto)만 산다. 정직한 이름으로 `modules/`를 쓴다.
> - **`config/namespaces/` (구 `config/configs/`)** — 부모 `config/`와 복수형 한 글자 차이(`configs/`)는 `app.module.ts`/`app.modules.ts`와 똑같은 함정이다. 내용이 `registerAs` 타입 네임스페이스이므로 이름을 내용에 맞춘다.

> 💡 **참고:** 엔티티를 `src/entities/`로 도메인과 분리하는 게 이 가이드의 기본이다. 도메인이 매우 커지고 서로 독립적으로 떼어낼 만큼 분리 가능해지면, 엔티티를 각 feature 모듈 안으로 옮겨(`modules/[x]/entities/`) 자기완결형으로 갈 수도 있다. 그 경우 "소유 = 생명주기(쓰기) 통제권, 여러 도메인이 진짜 공유하는 reference data만 공유 커널(`entities/common/`)"이라는 규칙을 따른다. 단, 데이터가 본질적으로 강하게 얽혀 있다면 현행 분리 구조가 더 정직하다 — 무리해서 바꿀 필요는 없다.

### 2.2 feature 모듈 패턴 (핵심 규칙)
각 feature 모듈은 **Admin / Client 인터페이스를 파일 단위로 분리**한다.

```
src/modules/[domain]/
├── admin.[domain].controller.ts    # Admin API 엔드포인트
├── client.[domain].controller.ts   # Client API 엔드포인트
├── admin.[domain].service.ts       # Admin 비즈니스 로직
├── client.[domain].service.ts      # Client 비즈니스 로직
├── admin.[domain].module.ts        # Admin 모듈
├── client.[domain].module.ts       # Client 모듈
├── [domain].service.ts             # (선택) Admin/Client 공용 로직
├── dtos/
│   ├── admin.[domain].dto.ts
│   └── client.[domain].dto.ts
├── guards/                         # 인증 가드
├── decorators/                     # 커스텀 데코레이터
└── constants/                      # 상수
```

> **배치 규칙 (도메인 로컬 vs `src/common`, 컨트롤러 위치).**
> - 그 도메인에서만 쓰는 가드·데코레이터·상수는 위처럼 `modules/[domain]/` 하위(`guards/`·`decorators/`·`constants/`)에 둔다. 둘 이상 도메인이 공유하는 범용 배선은 `src/common`으로 올린다(§8·§9).
> - 컨트롤러는 버전 분기가 실제로 생기기 전까지 **도메인 루트에 평면**으로 둔다. 버전이 갈릴 때만 `controllers/vN/`로 내린다(§2.4). 유스케이스 추출(§2.5)로 `use-cases/`가 생겨도 컨트롤러 위치는 그대로 도메인 루트다 — 버전 분기가 컨트롤러를 폴더로 내리는 유일한 축이다.

### 2.3 네이밍 규칙
| 대상 | 규칙 | 예시 |
|------|------|------|
| 파일/디렉토리 | kebab-case | `internal-product/` |
| Controller/Service/Module/DTO | **dot 표기** | `admin.user.controller.ts`, `admin.user.dto.ts` |
| 엔티티 파일 | `*.entity.ts` | `user.entity.ts` (glob으로 자동 로드됨) |
| 유스케이스 파일 | `[동사]-[도메인].use-case.ts` (kebab) | `suspend-user.use-case.ts` → 클래스 `SuspendUserUseCase` (§2.5) |
| 클래스 | PascalCase | `AdminUserService` |
| 변수/함수/엔티티 프로퍼티 | camelCase | `findUserById`, `deletedAt` |
| 상수/환경변수 | UPPER_CASE | `DB_HOST` |
| DB 컬럼 | snake_case (자동 변환) | `created_at` |

**규칙: 인터페이스가 다르면(Admin/Client) 파일을 합치지 말고 분리한다.** 권한 모델·응답 형태가 달라 항상 갈라지기 때문.
**규칙: 코드 프로퍼티는 항상 camelCase로 통일한다.** snake_case는 **DB 컬럼 한 곳에서만** 등장하며 `SnakeNamingStrategy`가 DB 레벨에서 자동 변환한다. API 요청·응답 JSON 키도 camelCase 그대로다(§8.3). DTO·엔티티에 `deleted_at` 같은 snake_case 프로퍼티를 직접 쓰지 않는다.

**규칙: 파일명 토큰 구분자 — dot(`.`) = 의미 경계, kebab(`-`) = 토큰 내부.** dot은 인터페이스 경계(admin/client)와 타입 suffix를 가르고, kebab은 한 토큰 안의 다중 단어(도메인명)를 잇는다. 세 축이 겹쳐도 규칙이 하나로 읽힌다.
- `admin.user.controller.ts` — `admin`(인터페이스) · `user`(도메인) · `controller`(타입)
- `admin.internal-product.dto.ts` — `admin`(인터페이스, dot) · `internal-product`(도메인 다중 단어, kebab) · `dto`(타입)

이에 따라 **DTO도 하이픈이 아니라 dot으로 쓴다**: `admin-user.dto.ts`(✗) → `admin.user.dto.ts`(✓). Controller/Service/Module과 동일한 표기다.

**규칙: 하위 폴더는 '자신이 표현하는 차원'의 접두사만 대체한다.** admin/client·버전 같은 축을 폴더로 뺄 때, 그 폴더가 나타내는 차원의 접두사만 파일명에서 없애고 **다른 차원은 dot 접두사로 남긴다.** 같은 축을 폴더와 접두사로 중복 표기하지 않으며, 서로 다른 축은 하나는 폴더·하나는 접두사로 공존한다.
- `use-cases/admin/create-user.use-case.ts` — 폴더가 admin 축 → 파일명에서 `admin.` 제거 (§2.5)
- `controllers/v1/client.post.controller.ts` — 폴더가 버전 축(v1) → admin/client는 `client.` 접두사로 유지 (§2.4)

**규칙: 도메인 응답 DTO 클래스는 인터페이스 접두사(`Admin`/`Client`)를 붙이고, 요청·액션 DTO는 붙이지 않는다.** 응답은 admin/client로 형태가 갈려 클래스가 나뉘므로 접두사로 구분한다(`AdminUserResDto`/`ClientUserResDto`). 요청·액션 DTO는 양쪽이 공유하므로 도메인명만 쓴다(`SuspendUserDto`, `PaginationDto`). 단, `src/common`의 공유 응답 골격(`PaginationMetaDto`, `PaginatedResDto` 등)은 특정 인터페이스에 속하지 않는 중립 골격이므로 접두사를 붙이지 않는다(§8.1).

### 2.4 API 버전은 폴더가 아니라 컨트롤러로 관리한다 ⭐
feature 모듈 트리를 `modules/v1/`처럼 버전 폴더 아래에 두지 **않는다.** URI 버전(`/api/v1`)은 `VersioningType.URI` + 컨트롤러 데코레이터가 결정하며, **폴더 위치와는 무관**하다.

```ts
@Controller({ path: 'admin/user', version: '1' })   // → /api/v1/admin/user
export class AdminUserController {}
```

**이유**
- v2는 보통 전체 재작성이 아니라 **일부 엔드포인트만** 바뀐다. 도메인을 버전 폴더로 나누면 안 바뀐 도메인을 복제하거나(중복) 버전 간 교차 import(결합)가 생긴다.
- 이미 Admin/Client 2분할이 있어 버전까지 폴더로 얹으면 `버전 × 인터페이스 × 도메인` 3중 중첩이 된다.

**v2가 실제로 도래하면** — 버전이 갈라지는 **컨트롤러 입도**에서만 분기한다. 서비스·엔티티는 공유한다.
```
modules/post/
├── controllers/
│   ├── v1/client.post.controller.ts   # @Controller({ version: '1' })
│   └── v2/client.post.controller.ts   # @Controller({ version: '2' }) — 바뀐 것만
└── client.post.service.ts             # 공유 (필요 시 v2 전용 메서드 추가)
```
> 예외: v1을 통째로 동결하고 v2를 병렬로 거의 전부 재작성하는 "빅뱅 버전업"이 확정된 경우에만 `v1/` 폴더 격리가 정당화된다. 그 전엔 도입하지 않는다.

### 2.5 서비스가 비대해지면 유스케이스로 분리한다 ⭐
하나의 service가 모든 유스케이스를 떠안으면 수천 줄짜리 god service로 수렴한다. **service의 메서드가 15개를 넘어가면 유스케이스(use-case) 단위 클래스로 추출**한다.

> **임계치 규칙: service 메서드 > 15개 → 유스케이스 추출.**
> 그 전에는 fat service를 유지한다. 작은 도메인까지 선제적으로 쪼개면 보일러플레이트만 늘어나는 over-engineering이다.

추출하면 **유스케이스 하나당 클래스 하나 + `execute()` 하나**로 나눈다. 여러 유스케이스가 공유하는 로직은 도메인 서비스(`[domain].service.ts`)에 두고 주입해 재사용한다.

```
modules/user/
├── admin.user.controller.ts
├── use-cases/
│   ├── admin/                      # dual-interface와 동일하게 admin/client로 분리
│   │   ├── create-user.use-case.ts
│   │   └── suspend-user.use-case.ts
│   └── client/
│       └── update-profile.use-case.ts
├── user.service.ts                 # 도메인 공용 로직 (유스케이스들이 재사용)
└── ...
```
```ts
// use-cases/admin/suspend-user.use-case.ts — 단일 책임
@Injectable()
export class SuspendUserUseCase {
  constructor(
    @InjectRepository(User) private readonly userRepo: Repository<User>,
    private readonly userService: UserService,   // 공용 로직 재사용
  ) {}

  async execute(userId: number, reason: string): Promise<void> {
    const user = await this.userService.getActiveUserOrThrow(userId);
    user.suspend(reason);
    await this.userRepo.save(user);
  }
}

// 컨트롤러는 필요한 유스케이스만 주입
@Controller({ path: 'admin/user', version: '1' })
export class AdminUserController {
  constructor(private readonly suspendUser: SuspendUserUseCase) {}

  @Post(':id/suspend')
  suspend(@Param('id') id: number, @Body() dto: SuspendUserDto) {
    return this.suspendUser.execute(id, dto.reason);
  }
}
```

**규칙**
- service 메서드가 **15개를 넘으면** 유스케이스 클래스로 추출한다. 그 전엔 추출하지 않는다.
- 유스케이스는 단일 책임 — 클래스당 `execute()` 하나.
- 공용 로직은 도메인 서비스(`[domain].service.ts`)에 두고 유스케이스가 주입해 쓴다 (중복 금지).
- 유스케이스도 dual-interface 컨벤션을 따른다 (`use-cases/admin`, `use-cases/client`).
- 더 무거운 분리(`@nestjs/cqrs`, 풀 DDD 레이어링)는 이벤트 기반·읽기쓰기 모델 분리가 **실제로 필요할 때만** 도입한다.

---

## 3. 환경변수 관리 ⭐

### 3.1 부팅 시 검증 (fail-fast)
`ConfigModule`에 **Joi 스키마를 등록해 누락·타입 오류를 부팅 단계에서 즉시 실패**시킨다. 런타임에 `undefined`가 흘러다니다 터지는 것을 막는다.

```ts
// src/config/env.validation.ts
import * as Joi from 'joi';

export const envValidationSchema = Joi.object({
  STAGE: Joi.string().valid('local', 'docker', 'prod').required(),
  PORT: Joi.number().default(9999),
  DB_HOST: Joi.string().required(),
  DB_PORT: Joi.number().default(5432),
  DB_USER: Joi.string().required(),
  DB_PASSWORD: Joi.string().required(),
  DB_NAME: Joi.string().required(),
  COOKIE_SECRET: Joi.string().min(16).required(),
  // ...
});
```
```ts
// app.module.ts
ConfigModule.forRoot({
  isGlobal: true,
  envFilePath: '.env',
  validationSchema: envValidationSchema,
  validationOptions: { abortEarly: false },   // 누락 env 전부 한 번에 보고
}),
```

### 3.2 타입 안전한 Config (registerAs)
문자열 키(`configService.get('DB_HOST')`)와 수동 `parseInt`를 흩뿌리지 말고, **네임스페이스로 묶어 타입을 부여**한다.

```ts
// src/config/namespaces/db.config.ts
export default registerAs('db', () => ({
  host: process.env.DB_HOST,
  port: parseInt(process.env.DB_PORT ?? '5432', 10),   // 변환·기본값을 한 곳에서만 (strict: env는 string | undefined)
  username: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
}));

// 사용처 — 타입 추론 + 오타 방지
constructor(@Inject(dbConfig.KEY) private db: ConfigType<typeof dbConfig>) {}
```

### 3.3 STAGE는 매직 스트링 대신 enum / 헬퍼로
`'local'`, `'docker'` 같은 문자열이 여러 파일에 흩어지지 않게 한 곳에 모은다.

```ts
// src/config/stage.ts — §4·§5·§6.1이 공유하는 stage 헬퍼가 사는 곳
export enum Stage { LOCAL = 'local', DOCKER = 'docker', PROD = 'prod' }
export const isLocalLike = (stage: string) => stage === Stage.LOCAL || stage === Stage.DOCKER;
```

**규칙**
- 모든 필수 env는 Joi 스키마에 등록한다. 등록 안 된 env는 "없는 것"으로 간주.
- 레포에 **`.env.example`을 커밋**해 필요한 변수 목록을 문서화한다. 실제 `.env`는 커밋하지 않는다.
- `.env`는 로컬·도커 전용. 운영 시크릿은 런타임 주입(환경변수/Secret Manager)으로 받는다.

---

## 4. 부트스트랩 컨벤션 (`main.ts`)

`bootstrap()`에서 아래 순서를 지킨다.

```ts
async function bootstrap() {
  initializeTransactionalContext();           // 1. 트랜잭션 컨텍스트 (가장 먼저)

  const app = await NestFactory.create<NestFastifyApplication>(
    AppModule,
    new FastifyAdapter({
      // 2. 중첩 쿼리스트링 파싱 — routerOptions 안에 둔다 (top-level querystringParser는 fastify 5에서 deprecated FSTDEP022, 6에서 제거)
      routerOptions: { querystringParser: (str) => qs.parse(str) },
    }),
  );

  const configService = app.get(ConfigService);

  // 3. 전역 ValidationPipe — DTO 검증 + 타입 변환
  app.useGlobalPipes(new ValidationPipe({ whitelist: true, transform: true }));

  // 4. CORS / Cookie 플러그인 등록 (파일 업로드는 presigned URL — §1, multipart 미등록)
  await app.register(fastifyCors, { origin: true, credentials: true });   // 운영은 도메인 화이트리스트로 교체
  await app.register(fastifyCookie, { secret: configService.get('COOKIE_SECRET') });   // Joi 검증값 (§3.1)

  // 5. 전역 prefix + 버전 관리
  app.setGlobalPrefix('api', { exclude: [{ path: '/ping', method: RequestMethod.GET }] });
  app.enableVersioning({ type: VersioningType.URI });   // → /api/v1/...

  // 6. 응답 직렬화 — @Expose 명시 필드만 노출
  app.useGlobalInterceptors(
    new ClassSerializerInterceptor(app.get(Reflector), {
      strategy: 'excludeAll',          // @Expose 붙은 필드만 응답에 나간다
      excludePrefixes: ['_'],
    }),
  );

  // 7. 전역 예외 필터 — 일관된 에러 응답 (정의는 §9.1)
  app.useGlobalFilters(new AllExceptionsFilter());

  // 8. graceful shutdown — SIGTERM 시 in-flight 요청·커넥션 정리 (K8s/ECS 롤링 배포 필수)
  app.enableShutdownHooks();

  // 9. local/docker 환경에서만 Swagger 노출 (isLocalLike 정의는 §3.3)
  if (isLocalLike(configService.get('STAGE'))) setSwagger(app);

  await app.listen({ port: configService.get('PORT'), host: '0.0.0.0' });
}
```

**핵심 규칙**
- **`strategy: 'excludeAll'`** → 엔티티·DTO에 `@Expose()`를 명시한 필드만 응답에 나간다. 민감 필드 자동 보호. (`excludeExtraneousValues`는 `excludeAll`과 효과가 중복이라 쓰지 않는다)
- **컨트롤러는 항상 클래스 인스턴스(엔티티/응답 DTO)를 반환한다.** plain object 리터럴을 반환하면 `excludeAll`이 @Expose 메타데이터 없는 키를 전부 제거해 **응답이 빈 객체 `{}`가 된다** (§8.1의 래퍼 DTO 참고).
- `ValidationPipe`의 `whitelist: true` → DTO에 없는 요청 필드는 자동 제거.
- `transform: true` → 쿼리/바디를 DTO 타입으로 자동 변환(`@Type()` 사용).
- **API wire 키는 camelCase 그대로** — DTO 프로퍼티가 곧 wire 키다. 변환 계층 없음. snake_case는 DB 컬럼에서만 (§8.3).
- URL 버전은 **URI 방식**(`/api/v1`)으로 통일. version 없는 컨트롤러(`/ping`, 헬스체크 §9.2)는 버전 세그먼트 없이 그대로 노출된다 — URI 버저닝은 version이 지정된 라우트에만 `/vN` 세그먼트를 붙이기 때문(`/api/health`는 살아 있고, `/api/v1/health`만 404).
- 헬스체크(`/ping`)는 글로벌 prefix에서 제외.
- 전역 예외 필터로 에러 응답 포맷을 통일한다 (§9).
- `enableShutdownHooks()`로 graceful shutdown을 보장한다 — terminus 헬스체크(§9.2)와 세트.

---

## 5. Swagger 멀티 문서 컨벤션 ⭐

Admin / Client / All **3개 문서를 모듈 `include`로 분리**한다.

```ts
// src/module-groups.ts — AppModule imports와 Swagger include가 '같은 배열'을 공유한다.
// 새 도메인 모듈은 이 배열에만 추가하면 앱 등록과 문서 등록이 동시에 끝난다 (등록 누락 원천 차단).
export const CLIENT_MODULES = [ClientUserModule, ClientPostModule /* ... */];
export const ADMIN_MODULES = [AdminUserModule, AdminPostModule /* ... */];

// app.module.ts
@Module({ imports: [/* 전역 모듈 */, ...CLIENT_MODULES, ...ADMIN_MODULES] })
export class AppModule {}

function setSwagger(app) {
  // 공통 빌더
  const build = (title: string) =>
    new DocumentBuilder().setTitle(title).addBearerAuth().setVersion('1.0').build();

  // All: 전체 라우트 스캔
  const documentAll = SwaggerModule.createDocument(app, build('API All'), {
    deepScanRoutes: true,
    include: [],
  });

  // Client / Admin: 공유 배열의 모듈만 포함
  const documentClient = SwaggerModule.createDocument(app, build('API Client'), {
    deepScanRoutes: false,
    include: CLIENT_MODULES,
  });

  const documentAdmin = SwaggerModule.createDocument(app, build('API Admin'), {
    deepScanRoutes: false,
    include: ADMIN_MODULES,
  });

  // Swagger UI 옵션 — 새로고침해도 입력한 Bearer 토큰 유지
  const options = { swaggerOptions: { persistAuthorization: true } };

  SwaggerModule.setup('docs/client', app, documentClient, options);
  SwaggerModule.setup('docs/admin', app, documentAdmin, options);
  SwaggerModule.setup('docs/all', app, documentAll, options);
  SwaggerModule.setup('docs', app, documentAll, options);
}
```

**규칙**
- 문서를 합치지 말고 `include` 배열로 **관심사(Admin/Client)별로 분리**한다.
- 신규 모듈은 `CLIENT_MODULES` / `ADMIN_MODULES` **공유 배열에만 추가**한다 — AppModule과 Swagger가 같은 배열을 쓰므로 문서 등록 누락이 구조적으로 불가능하다. (All은 `deepScanRoutes: true`라 자동)
- 문서의 프로퍼티 키는 DTO 프로퍼티(camelCase) 그대로이며 실제 wire와 항상 일치한다 (§8.3).
- Swagger는 **운영 환경에 노출하지 않는다** (`if (isLocalLike(stage))` 가드 — §3.3).
- `addBearerAuth()`로 JWT 토큰 입력 UI 활성화.
- 문서 경로: `/docs`, `/docs/admin`, `/docs/client`, `/docs/all`.

### 5.1 Swagger 작성 컨벤션 — 설명은 한글로 작성한다

API 설명(`@ApiOperation`)과 DTO 프로퍼티 설명(`@ApiProperty`)은 **한글로 작성**한다. 문서의 독자는 내부 FE/BE 개발자이므로, 도메인 용어를 영어로 옮기며 생기는 왜곡 없이 그대로 전달한다. (엔티티 컬럼 `comment`를 한글로 쓰는 §7, 에러 message를 한글로 쓰는 §9.3과 같은 원칙)

```ts
// 컨트롤러 — 모든 엔드포인트에 @ApiOperation summary 필수
@ApiTags('사용자')
@ApiBearerAuth()          // 인증 필요 컨트롤러에 — 빌더의 addBearerAuth()와 세트
@Controller({ path: 'admin/user', version: '1' })
export class AdminUserController {
  @Post(':id/suspend')
  @ApiOperation({
    summary: '사용자 정지',                                        // 한 문장, 명사형 종결
    description: '정지 사유를 기록하고 활성 세션을 만료시킨다.',   // 부가 맥락이 필요할 때만
  })
  @ApiOkResponse({ type: AdminUserResDto })
  suspend(@Param('id') id: number, @Body() dto: SuspendUserDto) { /* 실제 구현은 유스케이스에 위임 — §2.5 */ }
}

// DTO — 모든 프로퍼티에 description
export class SuspendUserDto {
  @ApiProperty({ description: '정지 사유', example: '약관 위반' })
  @IsString()
  reason!: string;

  @ApiPropertyOptional({ description: '정지 해제 예정일 (없으면 무기한)' })
  @IsOptional()
  @IsDateString()
  until?: string;
}
```

**규칙**
- `@ApiOperation({ summary })`는 **모든 엔드포인트에 필수.** summary는 한글 한 문장, 명사형 종결("사용자 목록 조회", "게시글 생성"). `description`은 summary로 부족한 맥락(부수효과, 권한 조건 등)이 있을 때만 추가한다.
- `@ApiProperty({ description })`는 **모든 DTO 프로퍼티에 한글로** 붙인다. 이름만으로 형식·단위가 자명하지 않으면 `example`을 함께 준다.
- 응답 DTO도 동일하게 붙인다 — `@Expose()`(직렬화, §4)와 `@ApiProperty`(문서화)는 역할이 달라 서로 대체하지 못한다.
- 옵셔널 프로퍼티는 `@ApiPropertyOptional`을 쓴다 (`required: false` 수동 지정 대신).
- enum 프로퍼티는 `enum` + `enumName`을 지정한다 — `enumName`이 없으면 스키마에 인라인 리터럴로 풀려 문서·코드젠에서 타입이 중복 생성된다.
- 응답 타입은 `@ApiOkResponse({ type })` 등으로 명시한다. 메서드 반환 타입만으로는 래퍼 DTO(§8.1) 구조가 문서화되지 않는다.
- `@ApiTags`는 컨트롤러 단위, 한글 도메인명. Admin/Client는 문서 자체가 분리되므로 태그에 'Admin' 같은 접두를 붙이지 않는다.

---

## 6. TypeORM & 마이그레이션 컨벤션

### 6.1 DataSource 정의 (`src/entities/data-source.ts`)
앱과 CLI가 **동일한 DataSource를 공유**하도록 별도 파일로 분리한다. (CLI는 Nest DI 밖에서 도므로 자체적으로 `dotenv`를 로드한다)

```ts
config();                                   // dotenv 로드 (CLI 단독 실행 대비)
const isLocal = isLocalLike(process.env.STAGE);   // §3.3 헬퍼 재사용 (매직 스트링 금지)

export const dataSourceOptions: DataSourceOptions = {
  type: 'postgres',
  host: process.env.DB_HOST,
  port: parseInt(process.env.DB_PORT ?? '5432', 10),
  username: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  entities: [join(__dirname, '**', '*.entity.{ts,js}')],   // glob 자동 로드
  migrations: [join(__dirname, '..', 'migrations', '*.{js,ts}')],
  synchronize: false,                        // 항상 false — 마이그레이션으로만 변경
  migrationsRun: false,                      // 부팅 시 자동 실행 금지 — 배포 단계에서 명시 실행
  migrationsTableName: 'migrations',
  namingStrategy: new SnakeNamingStrategy(),
  extra: { max: 20, connectionTimeoutMillis: 5000 },   // 커넥션 풀 상한
  // SSL: rejectUnauthorized: false 는 인증서 검증을 끄는 것(MITM 노출).
  //      가능하면 CA 인증서를 지정하고, 최소한 운영 배포 전 재검토할 것.
  ...(!isLocal && { ssl: { rejectUnauthorized: false } }),
};

export default new DataSource(dataSourceOptions);
```

### 6.2 모듈 등록 (`app.module.ts`)
```ts
TypeOrmModule.forRootAsync({
  useFactory: () => ({
    ...dataSourceOptions,
    autoLoadEntities: true,
    namingStrategy: new SnakeNamingStrategy(),
  }),
  async dataSourceFactory(options) {
    const dataSource = await new DataSource(options).initialize();
    return addTransactionalDataSource(dataSource);   // 트랜잭셔널 연동
  },
}),
```

### 6.3 마이그레이션 워크플로우
```jsonc
// package.json scripts
"typeorm": "typeorm-ts-node-commonjs --dataSource src/entities/data-source.ts",
"migration:generate": "ts-node generate-migration.ts",   // 헬퍼로 이름 검증
"migration:run": "pnpm typeorm migration:run",
"migration:revert": "pnpm typeorm migration:revert",
```

`generate-migration.ts` (`apps/api` 루트 — `src/` 밖, `package.json`·`nest-cli.json`과 같은 레벨) — 이름 누락을 막는 래퍼 스크립트:
```ts
const name = process.argv[2];
if (!name) { console.error('Migration name is required.'); process.exit(1); }
execSync(`pnpm typeorm migration:generate src/migrations/${name}`, { stdio: 'inherit' });
```

**규칙**
- `synchronize`는 **절대 true로 두지 않는다**. 스키마 변경은 마이그레이션으로만.
- `migrationsRun: false` — 마이그레이션은 앱 부팅이 아니라 **배포 파이프라인의 명시적 단계**에서 실행한다.
- 커넥션 풀 상한(`extra.max`)을 반드시 설정한다. 미설정 시 운영에서 커넥션 고갈 위험.
- 엔티티 파일은 `*.entity.ts`로 끝내야 glob에 잡힌다.
- 엔티티 glob은 `nest build`(tsc, 파일 1:1 방출)와 CLI(ts-node) 기준이다. 앱 런타임 엔티티는 §6.2 `autoLoadEntities: true`(각 모듈 `forFeature`)가 등록하고, glob은 사실상 CLI/마이그레이션용이다. **webpack/SWC 단일 번들로 빌드 방식을 바꾸면 glob이 깨지므로**(디스크에 개별 `.entity.js`가 없음) 그때는 명시적 엔티티 배열로 전환한다.
- 신규 세팅 순서: `pnpm install` → `docker compose up` → `pnpm migration:run`.

---

## 7. 엔티티 컨벤션 ⭐

모든 엔티티는 공통 베이스를 상속한다. 타임스탬프·소프트삭제를 중복 작성하지 않는다.

```ts
// 모든 엔티티의 기본 — TypeORM 내장 BaseEntity와 이름이 겹치지 않게 CoreEntity로 명명
// (이름이 같으면 자동 import가 엉뚱한 쪽을 잡는 사고가 잦다)
export abstract class CoreEntity {
  @PrimaryGeneratedColumn() @Expose() id!: number;
  @CreateDateColumn({ type: 'timestamptz', comment: '등록일' }) @Expose() createdAt!: Date;
  @UpdateDateColumn({ type: 'timestamptz', comment: '수정일' }) @Expose() updatedAt!: Date;
}

// 소프트 삭제가 필요한 엔티티
export abstract class SoftDeletableEntity extends CoreEntity {
  @DeleteDateColumn({ type: 'timestamptz', comment: '삭제일' })
  @Expose()
  deletedAt?: Date;       // camelCase로 통일 (DB는 deleted_at으로 자동 변환)
}
```

**규칙**
- 날짜 컬럼은 `timestamptz`(타임존 포함)로 통일.
- 프로퍼티는 camelCase(`deletedAt`). snake_case 변환은 `SnakeNamingStrategy`가 담당.
- **strict 대응**: `strict: true`(§10.4)에서는 초기화 없는 프로퍼티가 컴파일 에러다(strictPropertyInitialization). 엔티티·응답 DTO 프로퍼티는 **정의 할당 단언 `!`**(`id!: number`)을 쓴다 — 값은 TypeORM/class-transformer가 런타임에 채운다. (옵셔널 `?`이거나 초기값이 있는 프로퍼티는 해당 없음)
- `@Expose()`를 베이스에 붙여두면 `id/createdAt/updatedAt`이 응답에 자동 포함된다 (전역 `excludeAll` 전략 대응).
- 삭제는 물리 삭제 대신 **소프트 삭제**(`@DeleteDateColumn`)를 기본으로 한다.
- **소프트 삭제 엔티티의 unique 제약은 partial unique index로 건다** — `@Index(['email'], { unique: true, where: '"deleted_at" IS NULL' })`. 일반 unique로 걸면 탈퇴(소프트 삭제)한 행이 같은 이메일의 재가입을 영원히 막는다.
- 엔티티는 `src/entities/[domain]/`에 도메인별로 배치한다.
- **엔티티에 `class-validator` 데코레이터(`@IsOptional` 등)를 붙이지 않는다.** 검증은 입력 계층(DTO)의 책임이고, 엔티티는 영속 계층이다. 두 책임을 섞으면 경계가 무너진다.
- **엔티티를 응답으로 직접 반환하는 건 Admin API까지만 허용한다.** Client API 응답은 별도 응답 DTO(`plainToInstance(ClientUserResDto, entity)`)로 분리한다 — 엔티티가 곧 응답이면 API 계약이 DB 스키마에 결합되어, 컬럼 변경이 그대로 클라이언트 브레이킹 체인지가 된다.
- **모노레포에 `packages/contracts`가 있으면(FE 가이드 §6.1) 응답 DTO가 해당 인터페이스를 `implements`한다** — `export class ClientMeetingResDto implements MeetingSummary`. FE와의 계약이 어긋나면 런타임이 아니라 **BE 컴파일 타임에** 잡힌다.

---

## 8. 공통 유틸 / DTO 컨벤션 (`src/common`)

### 8.1 페이지네이션 DTO (표준)
모든 목록 API는 동일한 페이지네이션 규약을 쓴다.

```ts
export class PaginationDto {
  @IsInt() @IsOptional() @Min(1) @Max(100) @Type(() => Number)
  limit = 15;

  @IsInt() @IsOptional() @Min(0) @Type(() => Number)
  offset = 0;
}

export class PaginationMetaDto {
  @Expose() limit!: number;
  @Expose() offset!: number;
  @Expose() total!: number;
}

// 목록 응답 래퍼 — 도메인별 서브클래스가 data의 항목 타입을 지정한다
export abstract class PaginatedResDto {
  @Expose() @Type(() => PaginationMetaDto)
  pagination!: PaginationMetaDto;
}

export class ClientUserListResDto extends PaginatedResDto {
  @Expose() @Type(() => ClientUserResDto)
  data!: ClientUserResDto[];
}

// 사용 — 서비스에서 '인스턴스'로 만들어 반환
return plainToInstance(ClientUserListResDto, {
  data: users,
  pagination: { limit, offset, total },
});
```

**규칙**
- 목록 응답은 `PaginatedResDto` 서브클래스 **인스턴스**로 통일한다. `limit` 상한은 100, `@Min`으로 음수·0 차단.
- **plain object `{ data, pagination }`를 리터럴로 반환하면 안 된다.** 전역 `excludeAll` 전략(§4)은 @Expose 메타데이터가 없는 plain object의 키를 전부 제거하므로 **응답이 빈 객체 `{}`로 나간다.** 목록 응답만이 아니라 모든 컨트롤러 반환값에 적용되는 규칙이다.

### 8.2 파라미터 데코레이터 / 변환 헬퍼
재사용성 높은 변환 헬퍼 예시 (`@Transform`에 넘기는 콜백 — 데코레이터가 아니므로 함수명은 camelCase):

```ts
// 쿼리 문자열 → boolean 변환 (class-transformer @Transform과 함께)
export const stringToBoolean = <T>({ value }: { value: T }): T | boolean => {
  if (typeof value !== 'string') return value;
  const v = value.toLowerCase();
  return v === 'true' ? true : v === 'false' ? false : value;
};
```

**규칙**
- 횡단 관심사(페이지네이션, 변환, 필터, 인터셉터)는 `src/common`에 모은다.
- 공통 DTO/유틸은 도메인 모듈에서 import해 재사용한다.

### 8.3 API 본문 케이스 — 요청·응답 모두 camelCase (변환 계층 없음)
HTTP 요청·응답 바디의 **JSON 키는 camelCase 그대로**다. DTO 프로퍼티가 곧 wire 키이므로 **변환 계층이 존재하지 않고**, Swagger 문서(DTO 프로퍼티 기반)와 실제 wire가 항상 일치한다. 프론트엔드도 camelCase로 주고받는다(FE 가이드 §6.3).

| 경계 | 키 케이스 |
|------|----------|
| 요청 바디·쿼리 (FE → BE) | **camelCase** |
| 응답 바디 (BE → FE) | **camelCase** |
| DTO·엔티티 프로퍼티 (내부 코드) | **camelCase** (§2.3) |
| DB 컬럼 | snake_case — `SnakeNamingStrategy`가 **DB 레벨에서** 변환 |

> snake_case는 **DB 컬럼 한 곳에서만** 등장한다. 코드·wire는 전부 camelCase다.

**왜 wire를 snake_case로 하지 않는가 (설계 기록)**
FE(TS)·BE(TS) 모두 내부가 camelCase인 구조에서 wire만 snake_case로 두면:
- 양쪽에 변환 계층이 생긴다 — BE는 전역 파이프+인터셉터, FE는 API 클라이언트 변환. 순서 의존성(파이프가 ValidationPipe보다 먼저, 인터셉터가 Serializer보다 바깥)까지 관리해야 한다.
- **Swagger 문서가 거짓말을 하게 된다** — `@nestjs/swagger`는 DTO 프로퍼티(camelCase)로 스키마를 만들므로, 문서 후처리 없이는 문서와 실제 wire가 어긋난다.
- 변환 계층을 우회하는 경로(전역 예외 필터, multipart 폼 필드 등)마다 케이스가 새는 구멍이 생긴다.
- 사용자가 키를 정하는 자유 키(dictionary) 페이로드는 deep 변환에서 의도치 않게 키가 바뀐다.

외부 소비자(모바일 팀, 타 언어 서비스, 공개 API 스타일 요구)가 snake_case wire를 실제로 요구하는 프로젝트에서만 경계 변환 계층을 도입한다. 그 경우 위 구멍 4가지를 전부 막는 비용을 치러야 한다.

---

## 9. 관측성: 헬스체크 · 로깅 · 예외 처리

물리적으로는 §8과 같은 `src/common` 아래(`filters/`, `health/`)에 살지만, **순수 유틸(§8)과 달리 운영 인프라 성격**이라 별도 섹션으로 분리한다. K8s/ECS 같은 오케스트레이터 환경에서 필요한 횡단 관심사다.

### 9.1 전역 예외 필터 — 일관된 에러 응답
에러 응답 포맷을 한 곳에서 통일한다. 클라이언트가 항상 동일한 형태를 받는다.
`HttpException.getResponse()`는 string일 수도, 객체일 수도 있으므로(ValidationPipe 에러가 대표적) **항상 평탄한 포맷으로 정규화**한다 — 그대로 내보내면 `{ statusCode, message: { statusCode, ... } }`처럼 중첩된다.

```ts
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
    const code = (raw as { code?: string })?.code;   // 비즈니스 에러 코드 (아래 규칙)

    // 500대는 반드시 스택을 남긴다 — 로깅 없는 catch-all은 운영 장애를 블랙박스로 만든다
    if (status >= 500) {
      this.logger.error(exception instanceof Error ? exception.stack : String(exception));
    }

    res.status(status).send({
      statusCode: status,
      code,                                // 예: 'USER_NOT_FOUND' — undefined면 JSON에서 생략됨
      message,                             // string | string[] (ValidationPipe는 배열)
      path: req.url,
      timestamp: new Date().toISOString(),
    });
  }
}
```

### 9.2 헬스체크 — `@nestjs/terminus`
단순 `/ping`을 넘어 **DB·캐시 연결까지 확인**하는 readiness/liveness를 제공한다. 컨테이너 오케스트레이터의 프로브가 이 엔드포인트를 본다.

```ts
@Controller('health')                         // 전역 prefix로 실제 경로는 /api/health (§4)
@SerializeOptions({ strategy: 'exposeAll' })  // 전역 excludeAll이 terminus의 plain 결과를 {}로 비우는 것 방지 (§8.1)
export class HealthController {
  constructor(
    private readonly health: HealthCheckService,
    private readonly db: TypeOrmHealthIndicator,
  ) {}

  @Get()
  @HealthCheck()
  check() {
    return this.health.check([
      () => this.db.pingCheck('database'),
      // () => this.redis.checkHealth('cache'),
    ]);
  }
}
```
> 전역 prefix(§4) 때문에 실제 경로는 **`/api/health`**다 — K8s/ECS 프로브는 이 경로를 본다. prefix에서 제외된 `/ping`(Dockerfile HEALTHCHECK용, 프로세스 생존만 확인)과는 다른 경로이자 다른 용도다.

### 9.3 구조적 로깅 — `nestjs-pino`
기본 `Logger` + `console.log` 대신 **JSON 구조적 로깅**을 쓴다. 운영에서 로그 수집·검색이 쉬워진다.

```ts
// app.module
LoggerModule.forRoot({ pinoHttp: { level: isLocalLike(stage) ? 'debug' : 'info' } }),
// main.ts: app.useLogger(app.get(Logger));
```

**규칙**
- 에러 응답은 전역 예외 필터를 통해서만 나간다. 컨트롤러마다 try/catch로 포맷을 만들지 않는다.
- **500대 에러는 필터가 반드시 스택과 함께 로깅한다.** 로깅 없는 catch-all 필터는 운영 장애를 블랙박스로 만든다.
- **FE 분기가 필요한 에러는 머신리더블 `code`를 함께 던진다** — `throw new NotFoundException({ message: '사용자가 없습니다', code: 'USER_NOT_FOUND' })`. FE가 message 문자열을 매칭하게 하지 않는다.
- 비즈니스 코드에 `console.log`를 남기지 않는다. 주입된 로거를 쓴다.
- 헬스체크는 의존 인프라(DB/캐시)의 실제 연결을 검사한다.
- **헬스체크처럼 plain object를 반환하는 라우트는 전역 `excludeAll` 직렬화에서 예외 처리**한다(`@SerializeOptions({ strategy: 'exposeAll' })`) — 안 그러면 terminus 결과가 빈 `{}` body로 나간다 (§8.1).

---

## 10. 인프라 / 빌드 설정 컨벤션

### 10.1 멀티 스테이지 Dockerfile
빌드 의존성과 런타임을 분리해 이미지 크기를 줄인다.

```dockerfile
# 모노레포 루트가 빌드 컨텍스트다: docker build -f apps/api/docker/Dockerfile .
# 'api'는 apps/api package.json의 name — 프로젝트명에 맞게 치환
FROM node:22-alpine AS build
RUN corepack enable                    # 루트 package.json의 packageManager로 pnpm 버전 고정
WORKDIR /repo
COPY pnpm-lock.yaml pnpm-workspace.yaml package.json ./
COPY apps/api/package.json apps/api/
COPY packages/contracts/package.json packages/contracts/
RUN pnpm install --frozen-lockfile --filter api...   # api + workspace 의존성만 설치
COPY packages/contracts packages/contracts
COPY apps/api apps/api
RUN pnpm --filter api... build                       # contracts → api 순으로 빌드
# 프로덕션 의존성만 담긴 자기완결 번들 (workspace 심링크 해소)
# pnpm 10은 pnpm-workspace.yaml에 injectWorkspacePackages: true가 있어야 deploy가 동작한다
RUN pnpm --filter api deploy --prod /out

FROM node:22-alpine AS production
ENV TZ=UTC                             # 서버는 UTC 고정 — 표시 타임존은 클라이언트 책임
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
WORKDIR /app
COPY --from=build /out .
USER node                              # non-root 실행 (보안)
# 포트는 PORT 기본값(9999)과 하드코딩으로 연동 — PORT를 바꾸면 여기도 함께 수정
HEALTHCHECK --interval=30s --timeout=3s \
  CMD node -e "require('http').get('http://localhost:9999/ping',r=>process.exit(r.statusCode===200?0:1))"
CMD ["node", "dist/main.js"]
```

> **`.dockerignore` 필수** — `node_modules`, `dist`, `.git`, `.env` 를 제외해 빌드 컨텍스트를 줄이고 시크릿 유출을 막는다.

### 10.2 로컬 개발 docker-compose
앱 + Postgres를 한 번에 띄운다. 캐시(Redis/Valkey)는 부록 정책대로 프로젝트별 결정 — **도입하는 프로젝트에서만** valkey 서비스를 추가한다.

```yaml
# 모노레포 루트의 docker-compose.yml — 컨텍스트·경로가 루트 기준이다
services:
  app:
    build: { context: ., dockerfile: apps/api/docker/Dockerfile.debug }
    ports: ['9229:9229', '${PORT}:${PORT}']   # 9229 = 디버그 포트
    env_file: [apps/api/.env]
    environment: { STAGE: docker, DB_HOST: db }
    depends_on: { db: { condition: service_healthy } }   # db 준비 전 부팅 레이스 방지
    volumes:
      - .:/repo
      - /repo/node_modules             # 컨테이너 설치본 보호 — pnpm은 루트와
      - /repo/apps/api/node_modules    # 패키지별 node_modules가 모두 존재한다
    command: pnpm --filter api start:dev
  db:
    image: postgres:16           # latest 금지 — 버전 고정으로 재현성 확보
    environment: { POSTGRES_USER: ${DB_USER}, POSTGRES_PASSWORD: ${DB_PASSWORD}, POSTGRES_DB: ${DB_NAME} }
    healthcheck: { test: ['CMD-SHELL', 'pg_isready -U ${DB_USER} -d ${DB_NAME}'], interval: 5s, timeout: 3s, retries: 10 }
    volumes: [db_data:/var/lib/postgresql/data]
    ports: ['${DB_PORT}:5432']
volumes: { db_data: }
```

### 10.3 nest-cli.json — 정적 에셋 복사
`dist`에 포함시킬 비-TS 파일(이메일 템플릿 등)을 `assets`로 지정한다.

```jsonc
{
  "sourceRoot": ".",
  "compilerOptions": {
    "deleteOutDir": true,
    "assets": [{ "include": "**/*.hbs", "outDir": "dist", "watchAssets": true }]
  }
}
```
> 시크릿 파일(키, 인증정보)은 에셋으로 이미지에 굽지 않는다. 런타임 주입으로 받는다 (§3).

### 10.4 tsconfig 컨벤션
```jsonc
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "commonjs",
    "emitDecoratorMetadata": true,      // NestJS/TypeORM 데코레이터 필수
    "experimentalDecorators": true,     // 필수
    "strict": true,                     // 신규 프로젝트는 strict 기본 — 타입 안전성 확보
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "typeRoots": ["./src/types", "./node_modules/@types"]
  }
}
```
> 레거시 마이그레이션이라 `strict: true`가 당장 어려우면 `strictNullChecks`부터 단계적으로 켠다. **신규 프로젝트는 처음부터 `strict: true`로 시작한다.** 엔티티·DTO 프로퍼티의 strictPropertyInitialization 대응(정의 할당 단언 `!`)은 §7, env 접근의 `undefined` 대응(`?? '기본값'`)은 §3.2·§6.1 스니펫 참고.

> **경로 별칭(`paths`)은 쓰지 않는다 (설계 기록).** 별칭은 tsc가 재작성하지 않아서, `../../..` 제거라는 편의 하나에 `tsc-alias` 빌드 스텝 + Jest `moduleNameMapper` + typeorm CLI 해석까지 도구 3개가 따라붙고, 하나라도 빠뜨리면 dev에선 멀쩡하다가 `node dist/main`이 prod에서 부팅 실패한다. 도메인 모듈 구조상 import 대부분은 같은 폴더 안이라 상대경로로 충분하다.

### 10.5 package.json 스크립트 (표준 세트)
```jsonc
// apps/api/package.json — pnpm·Node 버전 고정은 모노레포 루트 package.json에서:
// "packageManager": "pnpm@10.x", "engines": { "node": ">=22" }
"start:dev": "nest start --debug 0.0.0.0:9229 --watch",
"start:prod": "node dist/main",
"build": "nest build",
"lint": "eslint \"{src,test}/**/*.ts\" --fix",
"format": "prettier --write \"src/**/*.ts\"",
"test": "jest",
"migration:generate": "ts-node generate-migration.ts",
"migration:run": "pnpm typeorm migration:run",
"migration:revert": "pnpm typeorm migration:revert",
```

**규칙**
- 디버그 포트(9229)는 docker-compose에서 노출 → IDE 디버거 attach 가능.
- 환경 분기는 `STAGE` 환경변수로 (`local` / `docker` / `prod`). SSL·Swagger·로깅이 여기에 묶임.
- 타임존은 Dockerfile에서 명시적으로 고정.
- 베이스 이미지·DB 이미지는 **버전 태그를 고정**한다 (`latest` 금지). Node·pnpm도 루트 `engines`/`packageManager`(corepack)로 고정한다 — Docker만 고정하고 로컬을 풀어두면 lockfile이 갈라진다.

### 10.6 테스트 컨벤션 (최소)
FE 가이드 §16(vitest)과 달리 BE는 NestJS 표준인 **jest**를 쓴다. 단위 테스트(`*.spec.ts`)는 대상 옆에 콜로케이션, e2e(`*.e2e-spec.ts`)는 `test/` 아래.

- **단위**: `Test.createTestingModule`로 서비스/유스케이스를 격리하고 리포지토리는 mock 주입. DB를 띄우지 않는다.
- **e2e — Fastify 함정**: `app.init()` 뒤 **`await app.getHttpAdapter().getInstance().ready()`**를 호출해야 라우트가 등록된다. Express와 달리 빠뜨리면 모든 요청이 404다.
- **e2e DB**: docker-compose의 Postgres를 쓰되 `DB_NAME`만 테스트 전용으로 분리. 스키마는 `migration:run`으로 구성한다 (`synchronize` 금지는 테스트에서도 동일 — §6).
- **typeorm-transactional**: jest `setupFiles`에서도 `initializeTransactionalContext()`를 먼저 호출해야 `@Transactional()` 코드가 동작한다 (§4와 같은 이유).

---

## 11. 신규 프로젝트 셋업 체크리스트

새 프로젝트에 이 컨벤션을 적용할 때 순서:

- [ ] **모노레포 배선** — pnpm workspace의 `apps/api`로 생성, `packages/contracts` 연결, 루트 `packageManager`/`engines` 고정 (FE 가이드 §15.3)
- [ ] **의존성 설치** — §1의 최소 묶음 + 권장 추가(terminus/pino)
- [ ] **tsconfig** — `strict: true`, 데코레이터 옵션 (§10.4)
- [ ] **`.env.example` + env 검증** — Joi 스키마, `ConfigModule` validationSchema (§3)
- [ ] **타입 Config** — `registerAs` 네임스페이스, `Stage` enum (§3.2, §3.3)
- [ ] **DataSource 분리** — `src/entities/data-source.ts`, `synchronize: false`, 풀 상한 (§6.1)
- [ ] **CoreEntity / SoftDeletableEntity** — camelCase, 검증 데코레이터 배제, 소프트 삭제 unique는 partial index (§7)
- [ ] **app.module** — TypeORM `forRootAsync` + 트랜잭셔널 연동 (§6.2)
- [ ] **main.ts 부트스트랩** — Pipe/Cors/Cookie/Versioning/Serializer/예외필터/ShutdownHooks (§4)
- [ ] **전역 예외 필터 + 헬스체크 + 로깅** — 관측성 인프라 (§9)
- [ ] **Swagger 멀티문서** — `setSwagger()` + `CLIENT/ADMIN_MODULES` 공유 배열(`module-groups.ts`) + `isLocalLike` 가드 (§5)
- [ ] **공통 모듈** — `src/common`에 Pagination DTO·`PaginatedResDto` 래퍼 등 (§8) · wire 키는 camelCase 그대로, 변환 계층 없음 (§8.3)
- [ ] **마이그레이션 스크립트** — `generate-migration.ts` + package.json scripts (§6.3)
- [ ] **docker-compose / Dockerfile** — 버전 고정·non-root·헬스체크·.dockerignore (§10)
- [ ] **테스트 셋업** — jest 단위/e2e, Fastify `ready()` 함정, 테스트 DB 분리 (§10.6)
- [ ] **도메인 모듈 첫 생성** — Admin/Client 분리 패턴으로 (§2.2)

---

### 부록: 의도적으로 제외한 것
이 가이드는 **재사용 가능한 뼈대**만 다룬다. 아래는 프로젝트마다 정책이 달라 별도 설계가 필요하다.
- 인증/인가 정책 (JWT 가드, 권한 모델, 토큰 무효화)
- 캐시(Redis) 전략 및 TTL 정책
- S3 업로드, 이메일 템플릿, 통계/분석 등 도메인 기능
- CI/CD 파이프라인 구성 (마이그레이션 실행 단계 포함 — §6.3은 "배포 단계에서 명시 실행"까지만 정한다)
- 보안 베이스라인 (`@fastify/helmet`, rate limiting — 노출 환경·트래픽 특성에 따라 프로젝트별 결정)
- 시드 데이터 전략

> 이 목록은 "누락"이 아니라 **결정 기록**이다. 리뷰에서 위 항목의 부재를 지적할 필요 없다 — 도입이 필요해지는 시점에 프로젝트 쪽에서 설계한다.
