---
name: auth-refactor
created: 2026-06-29
status: not-started
---

# Goal: auth 모듈의 인증 로직이 단일 책임 레이어로 통합되고, 기존 API 동작은 테스트로 보장된다

## Context

현재 auth 모듈(`src/auth/`)의 인증 로직이 컨트롤러(`auth.controller.ts`), 서비스(`auth.service.ts`), 미들웨어 파일에 분산되어 있어 유지보수가 어렵다. JWT 토큰 검증, 사용자 권한 확인 같은 핵심 인증 로직이 여러 파일에 중복되거나 나뉘어 있어 변경 시 사이드이펙트 파악이 힘들다.

리팩터링 목표는 인증 핵심 로직을 단일 서비스/가드 레이어로 모으고, 컨트롤러와 미들웨어는 해당 레이어를 호출하는 형태로 정리하는 것이다. 외부에서 보이는 API 동작(엔드포인트, 응답 형식, 상태 코드)은 일절 변경하지 않는다.

**가정 (비대화형 실행으로 인해 명시):**
- 프로젝트는 NestJS 기반이며 `src/auth/` 디렉터리에 auth 모듈이 존재한다고 가정함
- 인증 로직 = JWT 검증, 사용자 세션/권한 확인 등의 핵심 판단 로직
- 기존 테스트가 부분적으로 존재하거나 없을 수 있음 — 리팩터링 전후 동작 검증은 테스트로 확인
- 실제 파일 구조가 다를 경우 실행자가 Context를 현행 구조에 맞게 보정한 뒤 진행

## Constraints

- 외부 API 동작(엔드포인트 URL, HTTP 메서드, 요청/응답 스키마, 상태 코드)을 변경하지 않는다
- 기존 NestJS 모듈 구조(module/controller/service/guard 컨벤션)를 벗어나지 않는다
- 새 외부 라이브러리를 추가하지 않는다 — 이미 설치된 의존성(`@nestjs/passport`, `passport-jwt` 등)만 사용
- 데이터베이스 스키마나 마이그레이션을 건드리지 않는다
- 다른 모듈(users, orders 등)의 코드를 auth 리팩터링 이유로 수정하지 않는다 — auth 모듈 내부만

## Non-goals

- 인증 방식 자체를 변경하는 것 (예: JWT → session, OAuth 추가)
- auth 모듈 외부 모듈의 리팩터링
- 성능 최적화 (캐싱, DB 쿼리 튜닝 등)
- 새 인증 기능 추가 (예: 2FA, refresh token 전략 교체)
- 기존 테스트 외의 전면적인 테스트 스위트 재작성

## Dependencies / Prerequisites

- `src/auth/` 디렉터리 및 관련 파일에 대한 읽기/쓰기 접근
- 프로젝트가 로컬에서 빌드·실행 가능한 상태 (`npm run build` 성공)
- 패키지 의존성 설치 완료 (`node_modules` 존재)

## Risks & Unknowns

- **실제 파일 구조 미확인:** `src/auth/` 내 파일 목록과 인증 로직이 정확히 어디에 있는지는 실행 시점에 탐색해야 한다. 실행자는 먼저 `find src/auth -type f` 와 `get_symbols_overview`로 현황을 파악한 뒤 리팩터링 범위를 확정한다.
- **암묵적 의존:** 다른 모듈이 auth 내부 함수를 직접 import하고 있을 가능성이 있다. 리팩터링 전 `find_referencing_symbols`로 auth 내 함수의 외부 참조를 전수 확인한다.
- **테스트 미존재 위험:** 기존 테스트가 없다면 리팩터링 전에 최소한의 smoke 테스트(e2e 또는 통합)를 먼저 작성해 동작 기준선을 확보한다.
- **미들웨어 등록 위치:** NestJS에서 미들웨어는 `AppModule`이나 `AuthModule`의 `configure()` 메서드에 등록된다. 이동 시 등록 코드도 함께 옮겨야 한다.

## Success criteria

auth 모듈의 핵심 인증 판단 로직(토큰 검증, 권한 확인)이 단일 서비스 또는 가드 클래스에 집중되고, 컨트롤러와 미들웨어는 그 클래스를 위임 호출하는 형태로 정리된다. 리팩터링 전후 모든 auth 관련 엔드포인트가 동일하게 동작함이 테스트로 확인된다. 빌드와 lint가 모두 통과한다.

## Verifiable checks

- [ ] 현재 `src/auth/` 파일 구조와 심볼 목록을 파악하고, 인증 로직이 중복·분산된 지점을 문서화한다 → verify: 실행자가 분산 지점 목록을 Progress log에 기록 (파일명 + 함수명)
- [ ] auth 관련 엔드포인트의 기준선 동작을 테스트로 확보한다 (기존 테스트가 있으면 실행 확인, 없으면 최소 smoke 테스트 작성) → verify: `npm run test -- --testPathPattern=auth` 가 exit 0이고 테스트 결과에 auth 관련 케이스가 1개 이상 포함됨
- [ ] 분산된 인증 핵심 로직을 단일 서비스 또는 가드(`AuthCoreService` 또는 `JwtAuthGuard` 등)로 통합한다 → verify: `find_referencing_symbols`로 중복 로직이 제거됐음을 확인; 컨트롤러·미들웨어에 인증 판단 코드(토큰 파싱/검증)가 직접 남아 있지 않음
- [ ] 컨트롤러는 통합된 서비스/가드를 주입·호출하는 형태로 정리한다 → verify: `get_symbols_overview`로 컨트롤러 내 메서드가 인증 로직 대신 가드 데코레이터 또는 서비스 호출만 포함함을 확인
- [ ] 미들웨어가 있다면 동일하게 통합 레이어를 위임 호출하도록 수정하고, 등록 위치(모듈 `configure()`)를 보존한다 → verify: 앱 기동 시 미들웨어 오류 없음 (`npm run start:dev` 기동 로그에 에러 없음)
- [ ] 빌드가 통과한다 → verify: `npm run build` exit 0, TypeScript 컴파일 에러 없음
- [ ] lint가 통과한다 → verify: `npm run lint` exit 0
- [ ] 기준선 테스트(2번 단계)가 리팩터링 후에도 모두 통과한다 → verify: `npm run test -- --testPathPattern=auth` exit 0, 모든 테스트 green
- [ ] (e2e 환경이 구성된 경우) auth 엔드포인트 e2e 테스트가 통과한다 → verify: `npm run test:e2e -- --testPathPattern=auth` exit 0

## Rollback / Stop criteria

- 중단 조건: 빌드 실패(`npm run build` 에러)가 한 번이라도 발생하면 즉시 중단하고 원인을 Progress log에 기록한 뒤 사용자에게 보고한다. 기준선 테스트(2번)가 리팩터링 도중 추가 실패 없이 green을 유지하지 못하면 해당 단계에서 멈춘다.
- 되돌리기: 각 체크 단계 전에 `git stash` 또는 별도 브랜치(`git checkout -b auth-refactor`)로 작업한다. 중단 시 `git checkout .` 또는 `git stash pop`으로 원복한다. 브랜치 전략: `git checkout -b auth-refactor` → 작업 → PR 방식을 권장.

## Progress log
<!-- execute 모드가 실행 중 날짜와 함께 덧붙인다. 처음엔 비워 둔다. -->
