/**
 * {스토리 제목} E2E 스토리 테스트
 *
 * {시나리오 요약}:
 *
 * [정상 흐름]
 *  1단계: {설명}
 *  2단계: {설명}
 *
 * [실패 흐름]
 *  N단계: {설명}
 *
 * [Teardown]
 *  {복원 전략}
 */

import { E2EStoryBase } from '@acme/testing';
import { E2ETestEnvironment } from '../support/e2e-test-environment';

// 시더에서 생성되는 테스트 계정 정보
// Backoffice: admin@example.com / password123
// API: user@example.com / password123
const TEST_ACCOUNT = {
  email: '{시드_계정_이메일}',
  password: 'password123',
};

class MyStory extends E2EStoryBase<E2ETestEnvironment> {
  get storyName(): string {
    return '{스토리 이름}';
  }

  protected defineScenario(): void {
    // ─────────────── 정상 흐름 ───────────────

    it('1단계: 로그인하여 access_token을 발급받습니다', async () => {
      const response = await this.ctx.env.request
        .post('/api/v1/auth/login')
        .send({
          email: TEST_ACCOUNT.email,
          password: TEST_ACCOUNT.password,
        });

      expect(response.status).toBe(200);
      expect(response.body).toHaveProperty('access_token');

      this.setTestData('accessToken', response.body.access_token);
    });

    // {추가 시나리오 단계}

    // ─────────────── 실패 흐름 ───────────────

    // {에러 케이스 단계}
  }

  /**
   * 스토리 종료 후 테스트에서 변경한 데이터를 원복합니다.
   */
  protected async onTeardown(): Promise<void> {
    // 복원을 위해 재로그인
    const loginResponse = await this.ctx.env.request
      .post('/api/v1/auth/login')
      .send({
        email: TEST_ACCOUNT.email,
        password: TEST_ACCOUNT.password,
      });

    if (loginResponse.status === 200) {
      // {데이터 원복 로직}
    }
  }
}

// 스토리 실행
const story = new MyStory(() => new E2ETestEnvironment());
story.run();
