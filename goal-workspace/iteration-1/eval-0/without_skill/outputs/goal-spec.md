# Goal: 회원 탈퇴 기능 구현 (Soft Delete + 개인정보 마스킹)

## 목표 (Goal)

NestJS + TypeORM 프로젝트에 회원 탈퇴 기능을 구현한다.
탈퇴는 soft delete 방식으로, 계정은 삭제되지 않고 비활성화되며 개인정보는 마스킹, 게시글은 익명 처리된다.

---

## 완료 조건 (Acceptance Criteria)

### 1. Soft Delete
- [ ] `User` 엔티티에 `deletedAt: Date | null` 컬럼이 존재한다 (TypeORM `@DeleteDateColumn` 또는 수동 관리).
- [ ] 탈퇴 API 호출 시 `deletedAt`에 현재 시각이 기록된다.
- [ ] 탈퇴된 유저는 로그인 시 인증이 거부된다.
- [ ] 탈퇴된 유저는 일반 조회 쿼리에서 제외된다 (TypeORM `SoftDelete` 또는 쿼리 조건).

### 2. 개인정보 마스킹
- [ ] 탈퇴 시 `email`이 복원 불가능한 값으로 마스킹된다 (예: `deleted_<userId>@deleted.invalid`).
- [ ] 탈퇴 시 `phone`(전화번호)이 복원 불가능한 값으로 마스킹된다 (예: `000-0000-0000` 또는 null).
- [ ] 마스킹은 원본 복원이 불가능해야 한다 (평문 저장 금지, 해시 사용 가능).

### 3. 게시글 익명 처리
- [ ] 탈퇴 유저가 작성한 모든 게시글(`Post`)의 작성자 표시가 익명으로 변경된다.
- [ ] 구현 방식: `authorId`를 null로 설정하거나, `isAnonymized: boolean` 컬럼을 true로 설정한다.
- [ ] 게시글 목록/상세 조회 시 탈퇴 유저 게시글의 작성자명은 "알 수 없음" 또는 "탈퇴한 사용자"로 표시된다.

### 4. API 엔드포인트
- [ ] `DELETE /users/me` 또는 `POST /users/me/withdraw` 엔드포인트가 존재한다.
- [ ] 인증된 사용자만 호출 가능하다 (JWT Guard 적용).
- [ ] 성공 응답: `200 OK` 또는 `204 No Content`.
- [ ] 이미 탈퇴한 계정으로 재요청 시 적절한 에러 응답(`400` 또는 `404`)을 반환한다.

### 5. 트랜잭션
- [ ] 개인정보 마스킹 + 게시글 익명 처리 + soft delete가 단일 트랜잭션으로 처리된다.
- [ ] 중간에 실패하면 전체가 롤백된다.

---

## 기술 스택 및 가정 (Assumptions)

- **Framework**: NestJS
- **ORM**: TypeORM
- **Auth**: JWT (현재 유저 ID는 `@CurrentUser()` 또는 `req.user`에서 추출)
- **User 엔티티**: `id`, `email`, `phone`, `deletedAt` 컬럼 존재
- **Post 엔티티**: `authorId` (User FK) 컬럼 존재
- 게시글 익명화 방식: `authorId = null` (FK nullable 허용) — 대안: `isAnonymized` 컬럼 추가 (기존 스키마에 따라 선택)
- 탈퇴 시 비밀번호 재확인은 이 범위에서 제외 (필요 시 별도 AC 추가)

---

## 구현 범위 (Scope)

### In-scope
- `UserService.withdraw(userId)` 메서드
- 트랜잭션 내 마스킹 + 익명화 + soft delete 로직
- `DELETE /users/me` 컨트롤러 엔드포인트
- JWT 인증 가드 적용

### Out-of-scope
- 탈퇴 전 비밀번호 재확인
- 탈퇴 유예 기간 (즉시 처리)
- 탈퇴 후 데이터 영구 삭제 배치 작업
- 이메일/SMS 탈퇴 확인 발송
- 댓글(`Comment`) 익명 처리 (게시글과 동일 패턴으로 별도 추가 가능)

---

## 검증 방법 (Verification)

1. **유닛 테스트** (`user.service.spec.ts`)
   - `withdraw()` 호출 시 `save()`에 마스킹된 값이 전달되는지 확인
   - Post 업데이트 쿼리가 실행되는지 확인
   - 트랜잭션 실패 시 롤백이 호출되는지 확인

2. **E2E 테스트** (`user.e2e-spec.ts`)
   - 인증 토큰으로 `DELETE /users/me` 호출 → `200/204` 응답
   - 탈퇴 후 동일 자격증명으로 로그인 시도 → `401` 응답
   - 탈퇴 유저의 게시글 조회 → 작성자 "탈퇴한 사용자" 표시

---

## 참고 구현 패턴

```typescript
// UserService.withdraw()
async withdraw(userId: number): Promise<void> {
  await this.dataSource.transaction(async (manager) => {
    await manager.update(Post, { authorId: userId }, { authorId: null });
    await manager.update(User, userId, {
      email: `deleted_${userId}@deleted.invalid`,
      phone: null,
      deletedAt: new Date(),
    });
  });
}
```

```typescript
// UsersController
@Delete('me')
@UseGuards(JwtAuthGuard)
async withdraw(@CurrentUser() user: User): Promise<void> {
  await this.usersService.withdraw(user.id);
}
```
