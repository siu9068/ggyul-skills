---
name: member-withdrawal
created: 2026-06-29
status: not-started
---

# Goal: 회원 탈퇴 API가 soft delete 방식으로 동작하고, 개인정보(이메일·전화번호)는 마스킹되며, 작성 게시글은 익명 처리되어 모든 관련 e2e 테스트가 통과한다.

## Context

NestJS + TypeORM 기반 프로젝트에서 회원 탈퇴 기능이 아직 없다. 현재 `User` 엔티티는 실제 데이터를 그대로 보유하며 삭제 처리 필드가 없다. 법적 요건(개인정보보호법)에 따라 탈퇴 후 개인 식별 정보는 남겨선 안 되고, 그 사람이 쓴 게시글은 "익명" 작성자로 표시돼야 한다.

**가정 사항 (비대화형 실행으로 인한 자동 추론):**
- `User` 엔티티에 `deletedAt: Date | null` 컬럼을 추가하는 soft delete 방식. TypeORM의 `@DeleteDateColumn()` 데코레이터 사용.
- 탈퇴 API 엔드포인트: `DELETE /users/me` — 인증된 사용자가 본인 계정 탈퇴.
- 마스킹 규칙: `email` → `deleted_<userId>@deleted.invalid`, `phoneNumber` → `000-0000-0000` (없으면 스킵).
- 게시글 익명 처리: `Post` 엔티티의 `authorId` 외래 키는 유지하고, 조회 시 `author`가 soft-deleted면 "탈퇴한 사용자"로 표시하는 방식(서비스 레이어 처리). 또는 `Post.authorName` 컬럼이 있다면 해당 값을 "탈퇴한 사용자"로 덮어씀.
- 탈퇴는 되돌릴 수 없음(재가입은 별도 프로세스, 본 goal 범위 밖).
- 관련 주요 파일: `src/users/user.entity.ts`, `src/users/users.service.ts`, `src/users/users.controller.ts`, `src/posts/post.entity.ts`, `src/posts/posts.service.ts`.
- 테스트: Jest 기반 유닛 테스트 + TypeORM 메모리 DB(sqlite in-memory) e2e 테스트.

## Constraints

- TypeORM `@DeleteDateColumn()` + `withDeleted()` 패턴만 사용한다 — 직접 `WHERE deleted_at IS NULL` 쿼리를 추가하지 않는다.
- 기존 `GET /users/:id`, `GET /posts` 등 기존 엔드포인트의 응답 구조를 변경하지 않는다(탈퇴한 사용자는 조회 결과에서 자연스럽게 제외 또는 익명 처리만).
- 마스킹된 값은 실제 복구할 수 없어야 한다 — 원본을 별도 테이블에 보존하지 않는다.
- `UserModule`, `PostModule` 외 모듈은 건드리지 않는다.
- 기존 인증(JWT Guard) 방식을 그대로 사용한다 — 탈퇴 API도 동일한 Guard로 보호한다.
- DB 마이그레이션 파일은 TypeORM CLI 방식으로 생성한다(`ts-node` + `typeorm migration:generate`).

## Non-goals

- 탈퇴 후 재가입 프로세스
- 탈퇴 사유 수집 또는 통계
- 탈퇴 전 이메일/SMS 확인 단계 (2-factor 탈퇴 확인)
- 게시글 일괄 삭제 옵션 (익명 처리만 하며, 삭제는 하지 않음)
- 관리자(Admin)가 회원을 강제 탈퇴시키는 기능
- 탈퇴 후 쿠키/세션 무효화 로직 (기존 JWT 만료 메커니즘에 위임)

## Dependencies / Prerequisites

- NestJS 프로젝트가 이미 셋업되어 있고 `npm run start:dev`로 실행 가능한 상태.
- TypeORM 연결이 설정되어 있고 `User`, `Post` 엔티티가 존재.
- JWT 기반 인증 Guard(`JwtAuthGuard` 또는 동등한 것)가 이미 구현되어 있음.
- DB 마이그레이션 실행 환경(`npm run migration:run` 또는 동등한 스크립트)이 존재.
- Jest + supertest 기반 테스트 환경이 이미 구성되어 있음.

## Risks & Unknowns

- **`Post` 익명화 전략 불확실**: `Post` 엔티티에 `authorName: string` 같은 비정규화 컬럼이 있는지, 또는 순수 FK만 있는지 확인이 필요. FK만 있다면 조회 레이어에서 "탈퇴한 사용자" 텍스트를 주입해야 하며, 이 로직이 모든 `Post` 조회 쿼리에 일관되게 적용되는지 검증이 필요.
- **`deletedAt` 컬럼 추가 시 기존 쿼리 영향**: TypeORM의 soft delete는 `find*` 계열 메서드에 자동으로 `WHERE deleted_at IS NULL`을 주입한다. 기존 코드에 `withDeleted: true`가 필요한 관리자용 쿼리가 있다면 영향을 받을 수 있음.
- **마이그레이션 환경**: CI/CD 파이프라인에 마이그레이션 자동 실행이 없다면 배포 시 수동 실행이 필요. 이 goal은 로컬 마이그레이션 생성·검증까지만 다룸.

## Success criteria

1. `DELETE /users/me` 호출 후 해당 User 레코드의 `deletedAt`이 설정되고, `email`과 `phoneNumber`가 마스킹된 값으로 변경된다.
2. 탈퇴한 사용자가 작성한 게시글의 작성자 정보가 "탈퇴한 사용자"로 표시된다.
3. 탈퇴한 사용자의 JWT로 다시 `DELETE /users/me`를 호출하면 `404` 또는 `403`이 반환된다 (이미 탈퇴된 계정).
4. 기존 `GET /users`, `GET /posts` 엔드포인트의 응답이 탈퇴 기능 추가 전과 동일하게 동작한다 (탈퇴 사용자는 목록에서 제외).
5. `npm run test` 및 `npm run test:e2e`가 전부 통과한다.

## Verifiable checks

- [ ] `User` 엔티티에 `@DeleteDateColumn() deletedAt: Date | null`과 마스킹용 필드(`email`, `phoneNumber`)가 선언되어 있다.
  → verify: `grep -n "DeleteDateColumn\|deletedAt" src/users/user.entity.ts` 결과에 해당 데코레이터와 필드가 출력됨.

- [ ] TypeORM 마이그레이션 파일이 생성되어 `deletedAt` 컬럼 추가 SQL을 포함한다.
  → verify: `ls src/migrations/` 에 새 마이그레이션 파일이 존재하고, 파일 내용에 `ALTER TABLE "user" ADD COLUMN "deletedAt"` 또는 동등한 DDL이 있음.

- [ ] `UsersService.withdraw(userId)` 메서드가 존재하고, 호출 시 (1) 이메일·전화번호 마스킹, (2) `softRemove` 또는 `softDelete` 실행을 순서대로 수행한다.
  → verify: `grep -n "withdraw\|softRemove\|softDelete\|deleted_.*@deleted" src/users/users.service.ts` 에 해당 로직이 출력됨.

- [ ] `DELETE /users/me` 컨트롤러 핸들러가 `JwtAuthGuard`로 보호되고 `UsersService.withdraw()`를 호출한다.
  → verify: `grep -n "Delete\|withdraw\|JwtAuthGuard" src/users/users.controller.ts` 에 해당 데코레이터와 호출이 출력됨.

- [ ] `PostsService`(또는 Post 조회 레이어)가 탈퇴한 사용자의 게시글 작성자를 "탈퇴한 사용자"로 반환한다.
  → verify: `grep -n "탈퇴한 사용자\|deleted_user\|anonymous" src/posts/posts.service.ts` 에 익명화 처리 로직이 출력됨.

- [ ] `UsersService.withdraw()` 유닛 테스트가 존재하고 마스킹 결과를 검증한다.
  → verify: `npx jest src/users/users.service.spec.ts --no-coverage` 가 `PASS`로 종료됨.

- [ ] e2e 테스트가 탈퇴 플로우 전체(탈퇴 → 마스킹 확인 → 게시글 익명화 확인 → 재탈퇴 시 오류)를 커버한다.
  → verify: `npx jest test/member-withdrawal.e2e-spec.ts --no-coverage` 가 `PASS`로 종료되고 4개 이상의 테스트 케이스가 통과함.

- [ ] 기존 테스트 전체가 깨지지 않는다.
  → verify: `npm run test` 실행 시 신규 실패(기존에 없던 FAIL)가 0개.

- [ ] (선택) 마이그레이션이 실제 DB에 적용 가능하다.
  → verify: `npm run migration:run` 이 에러 없이 종료됨 (로컬 개발 DB 기준).

## Rollback / Stop criteria

- **중단 조건**: 기존 통과하던 테스트가 2개 이상 새로 실패하거나, `User` 엔티티 변경이 인증 플로우(`login`, `register`)를 깨뜨리는 경우 즉시 중단하고 사용자에게 보고한다.
- **되돌리기**: 
  - 엔티티/서비스/컨트롤러 변경은 `git checkout -- src/users/ src/posts/`로 되돌린다.
  - 마이그레이션 파일은 `npm run migration:revert`로 적용 취소 후 파일 삭제한다.
  - 새로 추가된 테스트 파일은 `git clean -f test/member-withdrawal.e2e-spec.ts src/users/users.service.spec.ts`로 제거한다.

## Progress log
<!-- execute 모드가 실행 중 날짜와 함께 덧붙인다. 처음엔 비워 둔다. -->
