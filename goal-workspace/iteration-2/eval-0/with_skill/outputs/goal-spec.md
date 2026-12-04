---
name: account-deletion
created: 2026-06-29
status: not-started
---

# Goal: 회원 탈퇴 API가 완성돼 soft delete + 개인정보 마스킹 + 게시글 익명 처리가 하나의 트랜잭션으로 실행되고, E2E 테스트로 검증된다.

## Context

NestJS + TypeORM(PostgreSQL) 프로젝트에 회원 탈퇴 기능이 없다. 탈퇴 처리는 세 가지 작업을 원자적으로 수행해야 한다: (1) `users` 테이블에 `deleted_at` 기록(soft delete), (2) 해당 유저의 `email`·`phone_number` 마스킹, (3) 해당 유저가 작성한 게시글의 익명 처리. 규정상 탈퇴 후에도 게시글 레코드 자체는 보존해야 하므로 하드 delete는 사용하지 않는다.

**가정 (비대화형 실행 환경에서 명시):**
- DB: PostgreSQL, TypeORM Entity에 `@DeleteDateColumn() deletedAt` 이미 있거나 이번에 추가한다.
- `users` 컬럼: `email VARCHAR`, `phoneNumber VARCHAR`, `deletedAt TIMESTAMP NULL`.
- `posts` 테이블: `authorId` FK, `isAnonymous BOOLEAN DEFAULT false` 컬럼이 있거나 이번에 추가한다.
- 탈퇴한 사용자의 게시글은 `isAnonymous = true`로 표시하며, 조회 시 작성자명을 "탈퇴한 사용자"로 렌더링하는 책임은 프론트엔드·조회 API에 있다(이번 goal 범위 아님).
- 마스킹 형식: email → `***@***.***`, phoneNumber → `***-****-****`.
- 엔드포인트: `DELETE /users/me` (JWT 가드, 본인만 가능).
- 관리자가 타인 계정을 삭제하는 기능은 범위 밖.

## Constraints
- 세 작업(soft delete, 마스킹, 익명 처리)은 **단일 TypeORM 트랜잭션** 안에서 실행한다 — 부분 성공 상태가 DB에 남으면 안 된다.
- TypeORM soft delete 컨벤션(`@DeleteDateColumn`)을 따른다; 커스텀 `isDeleted` 플래그는 추가하지 않는다.
- 기존 엔티티의 다른 컬럼과 비즈니스 로직은 건드리지 않는다.
- NestJS 기존 모듈 구조(AuthGuard, 트랜잭션 패턴)를 그대로 따른다.
- 탈퇴 완료 후 응답: `204 No Content`.

## Non-goals
- 하드 delete (레코드 물리 삭제)
- 탈퇴 사용자의 게시글 조회 시 "탈퇴한 사용자" 표시 로직 (프론트·조회 API 담당)
- 관리자가 타인 계정 삭제하는 기능
- 탈퇴 이메일 발송 / 알림
- 탈퇴 후 재가입 블랙리스트 처리
- 댓글, 좋아요 등 posts 외 연관 데이터 처리

## Dependencies / Prerequisites
- `users`, `posts` 테이블이 DB에 존재하고 마이그레이션이 최신 상태
- JWT 인증 가드(`JwtAuthGuard`)가 프로젝트에 이미 구현돼 있음
- TypeORM `DataSource` 또는 `EntityManager` DI 패턴이 프로젝트에 확립돼 있음
- `posts.isAnonymous` 컬럼이 없으면 마이그레이션 생성이 선행돼야 함

## Risks & Unknowns
- `posts` 테이블에 `isAnonymous` 컬럼이 없을 경우: 마이그레이션 추가 필요 — 실행 전 `\d posts` 로 확인한다.
- 게시글 수가 매우 많은 유저의 경우 UPDATE 쿼리 성능 이슈 가능 — 이번 goal에서는 단순 bulk UPDATE로 처리하고, 필요 시 배치 처리는 별도 goal로 분리한다.
- 탈퇴 즉시 해당 유저의 JWT를 무효화하지 않으면 탈퇴 후에도 API 호출 가능 — 이번 범위에서는 토큰 블랙리스트를 다루지 않는다(Risk로 남겨 둠).

## Success criteria

`DELETE /users/me` 호출 후: 해당 유저의 `deletedAt`이 기록되고 `email`·`phoneNumber`가 마스킹되며, 그 유저가 작성한 모든 게시글의 `isAnonymous`가 `true`로 바뀐다. 세 작업 중 하나라도 실패하면 전체가 롤백되고 500이 반환된다. E2E 테스트로 정상 경로와 비인증 요청 거부를 확인한다.

## Verifiable checks

- [ ] `posts` 엔티티에 `isAnonymous: boolean` 컬럼 추가 및 마이그레이션 생성
  → verify: `npm run migration:generate -- --name=add-is-anonymous-to-posts` 성공, 생성된 마이그레이션 파일에 `isAnonymous` 컬럼 DDL 포함

- [ ] `npm run migration:run` 성공 → verify: DB에 `posts.is_anonymous` 컬럼 존재 (`\d posts` 또는 `information_schema.columns` 조회)

- [ ] `UsersService.deleteAccount(userId)` 구현: 트랜잭션 내에서 soft delete + 마스킹 + `posts.isAnonymous = true` UPDATE
  → verify: 단위 테스트 `users.service.spec.ts` — mock EntityManager로 세 쿼리가 모두 한 트랜잭션 안에서 호출됨을 assert

- [ ] `DELETE /users/me` 컨트롤러 엔드포인트 추가 (`JwtAuthGuard` 적용, `204` 반환)
  → verify: `npm run test` 통과 (기존 테스트 포함)

- [ ] E2E 테스트 작성 및 통과
  → verify: `npm run test:e2e -- --testPathPattern=account-deletion` — (a) 유효한 JWT로 호출 시 204, DB에 `deletedAt` not null + email 마스킹 + `isAnonymous = true` 확인; (b) 인증 없이 호출 시 401 확인

- [ ] 트랜잭션 롤백 검증
  → verify: E2E 테스트에서 `posts` UPDATE 직전 에러를 강제 주입했을 때 `users.deletedAt`이 null로 유지됨을 확인 (또는 통합 테스트에서 mock으로 검증)

- [ ] `npm run lint` exit 0 → verify: 린트 오류 없음

## Rollback / Stop criteria

- **중단 조건:** 마이그레이션 실행 실패, 또는 기존 E2E/단위 테스트가 이 변경으로 깨지는 경우 — 즉시 중단하고 원인 보고.
- **되돌리기:** 마이그레이션은 `npm run migration:revert`로 롤백. 새로 추가한 파일(`*.service`, `*.controller`, `*.spec` 수정분)은 `git checkout` 으로 복원. DB 데이터는 soft delete + 마스킹이므로 레코드 자체는 보존돼 있어 수동 UPDATE로 원복 가능.

## Progress log
<!-- execute 모드가 실행 중 날짜와 함께 덧붙인다. 처음엔 비워 둔다. -->
