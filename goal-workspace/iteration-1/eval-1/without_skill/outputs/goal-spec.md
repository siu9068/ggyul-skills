# Goal: Auth 모듈 리팩터링 — 인증 로직 단일 책임 집중화

## 목표 (Goal)

컨트롤러, 서비스, 미들웨어에 흩어진 인증 로직을 Auth 모듈 내 단일 책임 구조로 통합한다.
리팩터링 완료 후 외부 동작(API 응답, 에러 코드, Guard 적용 범위)은 변경되지 않아야 한다.

---

## 완료 조건 (Acceptance Criteria)

### 1. 인증 로직 단일화

- [ ] JWT 검증 로직이 `AuthService` 또는 `JwtStrategy` 한 곳에만 존재한다.
- [ ] 토큰 파싱·서명 검증·만료 확인이 중복 구현 없이 한 곳에서 처리된다.
- [ ] 컨트롤러에 직접 작성된 인증 코드(`req.headers.authorization` 수동 파싱 등)가 제거된다.

### 2. Guard 일관 적용

- [ ] 인증이 필요한 모든 엔드포인트에 `JwtAuthGuard`가 적용된다 (`@UseGuards` 또는 전역 Guard).
- [ ] 미들웨어에서 수행하던 인증 검사가 Guard로 이전되거나, 미들웨어 역할이 명시적으로 구분된다 (토큰 추출만 담당 등).
- [ ] 퍼블릭 엔드포인트는 `@Public()` 데코레이터(또는 동등한 메커니즘)로 명시적으로 표시된다.

### 3. 현재 유저 추출 일관화

- [ ] 컨트롤러에서 현재 유저를 꺼낼 때 `@CurrentUser()` 커스텀 데코레이터를 사용한다.
- [ ] `req.user`를 직접 참조하는 코드가 컨트롤러에 남아 있지 않다.

### 4. 토큰 발급·갱신 로직 집중

- [ ] 액세스 토큰 및 리프레시 토큰 발급이 `AuthService` 내 메서드(`signToken`, `refreshToken` 등)로 집중된다.
- [ ] 컨트롤러는 `AuthService`를 호출하고 결과를 반환하는 역할만 수행한다.

### 5. 외부 동작 불변

- [ ] 리팩터링 전후 모든 인증 관련 API 엔드포인트의 응답 형식·상태 코드가 동일하다.
- [ ] 유효하지 않은 토큰 요청에 대한 에러 응답(`401 Unauthorized`)이 동일하게 반환된다.
- [ ] 기존 테스트가 전부 통과한다 (없으면 리팩터링 전 핵심 케이스 테스트를 먼저 작성한다).

---

## 기술 스택 및 가정 (Assumptions)

- **Framework**: NestJS
- **Auth 방식**: JWT (액세스 토큰, 옵션으로 리프레시 토큰)
- **현재 상태**: 인증 로직이 컨트롤러, 서비스, 미들웨어 3곳 이상에 분산되어 있음
- 리팩터링은 기능 추가 없이 구조 개선만 목적으로 한다
- 데이터베이스 스키마 변경 없음
- `@nestjs/passport` + `passport-jwt` 사용 가정 (없으면 `JwtService` 직접 사용 패턴으로 동일 원칙 적용)

---

## 구현 범위 (Scope)

### In-scope

- `JwtAuthGuard` 통합 및 전역/로컬 적용 정리
- `JwtStrategy` 또는 `AuthService.validateToken()` 단일화
- `@CurrentUser()` 데코레이터 생성 또는 기존 것으로 통일
- `@Public()` 데코레이터로 퍼블릭 라우트 명시
- 컨트롤러에서 인증 코드 제거 → Guard/데코레이터 위임
- 미들웨어 역할 재정의 (토큰 추출 only, 또는 제거)

### Out-of-scope

- 새로운 인증 방식 추가 (OAuth, MFA 등)
- 권한(Authorization/RBAC) 로직 변경
- 토큰 만료 시간·정책 변경
- 프론트엔드 변경

---

## 검증 방법 (Verification)

1. **리팩터링 전 기준선 확보**
   - 기존 인증 흐름(로그인 → 토큰 발급 → 보호 라우트 접근 → 토큰 무효 거부)에 대한 테스트가 통과하는지 확인
   - 없으면 `auth.e2e-spec.ts` 또는 `auth.service.spec.ts`에 최소 케이스 먼저 작성

2. **단위 테스트** (`auth.service.spec.ts`)
   - `validateToken()` 유효 토큰 → user 객체 반환
   - `validateToken()` 만료·위조 토큰 → `UnauthorizedException` throw
   - `signToken()` 호출 시 올바른 페이로드로 JWT 발급

3. **E2E 테스트** (`auth.e2e-spec.ts`)
   - 유효 토큰으로 보호 라우트 접근 → `200`
   - 토큰 없이 보호 라우트 접근 → `401`
   - 만료·위조 토큰으로 접근 → `401`
   - 퍼블릭 라우트는 토큰 없이 → `200`

4. **정적 확인**
   - `grep -r "req.headers.authorization" src/` 결과 없음
   - `grep -r "jwt.verify\|jwt.sign" src/` 결과가 `auth/` 디렉터리에만 존재

---

## 참고 구현 패턴

```typescript
// auth/decorators/public.decorator.ts
export const IS_PUBLIC_KEY = 'isPublic';
export const Public = () => SetMetadata(IS_PUBLIC_KEY, true);

// auth/guards/jwt-auth.guard.ts
@Injectable()
export class JwtAuthGuard extends AuthGuard('jwt') {
  constructor(private reflector: Reflector) { super(); }

  canActivate(context: ExecutionContext) {
    const isPublic = this.reflector.getAllAndOverride<boolean>(IS_PUBLIC_KEY, [
      context.getHandler(),
      context.getClass(),
    ]);
    if (isPublic) return true;
    return super.canActivate(context);
  }
}

// auth/decorators/current-user.decorator.ts
export const CurrentUser = createParamDecorator(
  (_: unknown, ctx: ExecutionContext) => ctx.switchToHttp().getRequest().user,
);

// 컨트롤러 — 인증 코드 없음, Guard·데코레이터만
@Get('profile')
getProfile(@CurrentUser() user: User) {
  return user;
}

// 퍼블릭 라우트
@Public()
@Post('login')
login(@Body() dto: LoginDto) {
  return this.authService.login(dto);
}
```
