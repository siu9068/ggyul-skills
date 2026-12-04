/**
 * {스토리 제목} E2E 스토리 테스트 (싱글레포)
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

import { Test, TestingModule } from '@nestjs/testing';
import {
  FastifyAdapter,
  NestFastifyApplication,
} from '@nestjs/platform-fastify';
// Express 사용 시:
// import { INestApplication } from '@nestjs/common';
import * as request from 'supertest';
import {
  PostgreSqlContainer,
  StartedPostgreSqlContainer,
} from '@testcontainers/postgresql';
import { initializeTransactionalContext } from 'typeorm-transactional';
import { AppModule } from '../../src/app.module';
import { setupApp } from '../../src/common/setup';

// 시더에서 생성되는 테스트 계정 정보
const TEST_ACCOUNT = {
  email: '{시드_계정_이메일}',
  password: 'password123',
};

describe('{스토리 이름}', () => {
  let app: NestFastifyApplication;
  // Express 사용 시: let app: INestApplication;
  let postgres: StartedPostgreSqlContainer;
  let httpServer: ReturnType<NestFastifyApplication['getHttpServer']>;
  const originalEnv = { ...process.env };

  // ─────────────── 단계 간 공유 데이터 ───────────────
  const testData: Record<string, unknown> = {};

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
    // Express 사용 시:
    // app = moduleFixture.createNestApplication();
    setupApp(app);
    await app.init();
    await app.getHttpAdapter().getInstance().ready();
    // Express 사용 시: ready() 호출 불필요
    httpServer = app.getHttpServer();
  }, 60000);

  afterAll(async () => {
    // ─────────────── Teardown: 데이터 원복 ───────────────
    if (testData.accessToken) {
      // {데이터 원복 로직}
      // 예: 생성한 리소스 삭제
      // if (testData.createdId) {
      //   await request(httpServer)
      //     .delete(`/api/v1/resources/${testData.createdId}`)
      //     .set('Authorization', `Bearer ${testData.accessToken}`);
      // }
    }

    await app.close();
    await postgres.stop();
    process.env = { ...originalEnv };
  });

  // ─────────────── 정상 흐름 ───────────────

  it('1단계: 로그인하여 access_token을 발급받습니다', async () => {
    const response = await request(httpServer)
      .post('/api/v1/auth/login')
      .send({
        email: TEST_ACCOUNT.email,
        password: TEST_ACCOUNT.password,
      });

    expect(response.status).toBe(200);
    expect(response.body).toHaveProperty('access_token');

    testData.accessToken = response.body.access_token;
  });

  // {추가 시나리오 단계}

  // ─────────────── 실패 흐름 ───────────────

  // {에러 케이스 단계}
});
