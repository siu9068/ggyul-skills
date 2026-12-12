#!/usr/bin/env bash
# 동작 eval과 샘플용 작은 쇼핑몰 레포를 만든다. 사용: bash evals/build_fixture.sh <빈 폴더>
# 커밋 여러 개, 릴리스 태그 v1.0.0, 결함 이력(docs/history/changes.md), 배포 설정, CI, 테스트, 외부 연동, 배치 작업을 갖춘다.
set -euo pipefail
D="$1"; mkdir -p "$D"; cd "$D"
git init -q -b main
c() { git add -A && git -c user.email=dev@example.com -c user.name=dev commit -qm "$1" --date="$2" && GIT_COMMITTER_DATE="$2" git -c user.email=dev@example.com -c user.name=dev commit -q --amend --no-edit --date="$2"; }

mkdir -p src/auth src/orders src/payments src/products src/notify src/jobs src/db/migrations web/app/login web/app/products web/app/orders web/app/admin/orders test .github/workflows docs/history
cat > README.md <<'M'
# Shop

소규모 판매자를 위한 온라인 주문 서비스.

## 배경
전화와 메신저로 받던 주문을 한곳에서 받고, 결제와 배송 상태를 고객이 직접 확인하게 한다.

## 목표
- 주문 접수부터 결제 완료까지 5분 안에 끝낸다.
- 주문 문의 전화를 절반으로 줄인다.

## 실행
- `docker compose up`
- `npm test`
M
cat > package.json <<'J'
{ "name": "shop", "version": "1.1.0", "private": true,
  "scripts": { "build": "tsc -p .", "start": "node dist/main.js", "test": "vitest run", "migrate": "node dist/db/migrate.js" },
  "dependencies": { "fastify": "^5.0.0", "pg": "^8.13.0", "node-cron": "^3.0.3" },
  "devDependencies": { "typescript": "^5.6.0", "vitest": "^2.1.0" } }
J
cat > src/auth/auth.controller.ts <<'T'
import { Role } from './roles';
// 이메일과 비밀번호가 맞으면 세션 쿠키를 준다. 5번 틀리면 15분 잠근다.
export class AuthController {
  login(email: string, password: string, user: { password: string; failCount: number; lockedUntil?: Date; role: Role }) {
    if (user.lockedUntil && user.lockedUntil > new Date()) throw new Error('ACCOUNT_LOCKED');
    if (user.password !== password) { user.failCount += 1; if (user.failCount >= 5) user.lockedUntil = new Date(Date.now() + 15 * 60_000); throw new Error('INVALID_CREDENTIALS'); }
    user.failCount = 0; return { session: 'cookie', role: user.role };
  }
}
T
cat > src/auth/roles.ts <<'T'
export type Role = 'CUSTOMER' | 'ADMIN';
export function requireAdmin(role: Role) { if (role !== 'ADMIN') throw new Error('FORBIDDEN'); }
T
cat > src/products/products.controller.ts <<'T'
import { requireAdmin, Role } from '../auth/roles';
export class Product { id: number; name: string; price: number; stock: number; }
// GET /products 누구나 조회, POST /products 관리자만 등록
export class ProductsController {
  list(products: Product[]) { return products.filter(p => p.stock > 0); }
  create(role: Role, p: Product) { requireAdmin(role); if (p.price <= 0) throw new Error('INVALID_PRICE'); return p; }
}
T
cat > src/orders/order.entity.ts <<'T'
export type OrderStatus = 'PENDING' | 'PAID' | 'SHIPPED' | 'DELIVERED' | 'CANCELLED';
export class Order { id: number; userId: number; status: OrderStatus; amount: number; createdAt: Date; paidAt?: Date; }
export class OrderItem { id: number; orderId: number; productId: number; qty: number; price: number; }
T
cat > src/orders/orders.controller.ts <<'T'
import { Order } from './order.entity';
import { requireAdmin, Role } from '../auth/roles';
import { cancel as pgCancel } from '../payments/pg.client';
import { sendMail } from '../notify/mailer';
// POST /orders, POST /orders/:id/cancel, POST /admin/orders/:id/ship, POST /admin/orders/:id/deliver
export class OrdersController {
  create(userId: number, items: { productId: number; qty: number; price: number }[]): Order {
    if (items.length === 0) throw new Error('EMPTY_ORDER');
    return { id: 1, userId, status: 'PENDING', amount: items.reduce((s, i) => s + i.qty * i.price, 0), createdAt: new Date() };
  }
  async cancel(order: Order, userId: number) {
    if (order.userId !== userId) throw new Error('FORBIDDEN');
    if (order.status === 'SHIPPED' || order.status === 'DELIVERED') throw new Error('ORDER_ALREADY_SHIPPED');
    if (order.status === 'PAID') await pgCancel(order.id);
    order.status = 'CANCELLED';
  }
  async ship(role: Role, order: Order) { requireAdmin(role); if (order.status !== 'PAID') throw new Error('INVALID_STATE'); order.status = 'SHIPPED'; await sendMail(order.userId, '배송 시작'); }
  deliver(role: Role, order: Order) { requireAdmin(role); if (order.status !== 'SHIPPED') throw new Error('INVALID_STATE'); order.status = 'DELIVERED'; }
}
T
cat > src/payments/pg.client.ts <<'T'
// 결제 대행사(PG) HTTPS API. 실패하면 1초 간격으로 3번까지 다시 시도한다.
const BASE = process.env.PG_BASE_URL;
async function call(path: string, body: object) {
  for (let i = 0; i < 3; i++) { const r = await fetch(`${BASE}${path}`, { method: 'POST', headers: { Authorization: `Bearer ${process.env.PG_API_KEY}` }, body: JSON.stringify(body) }); if (r.ok) return r.json(); await new Promise(s => setTimeout(s, 1000)); }
  throw new Error('PG_UNAVAILABLE');
}
export const approve = (orderId: number, amount: number) => call('/v1/approve', { orderId, amount });
export const cancel = (orderId: number) => call('/v1/cancel', { orderId });
T
cat > src/payments/payments.controller.ts <<'T'
import { approve } from './pg.client';
import { Order } from '../orders/order.entity';
// POST /payments/:orderId 결제 대기 주문만 결제한다
export class PaymentsController { async pay(order: Order) { if (order.status !== 'PENDING') throw new Error('INVALID_STATE'); await approve(order.id, order.amount); order.status = 'PAID'; order.paidAt = new Date(); } }
T
cat > src/notify/mailer.ts <<'T'
// SMTP로 알림 메일을 보낸다. 실패해도 주문 처리는 막지 않는다.
export async function sendMail(userId: number, subject: string) { try { /* nodemailer SMTP_HOST */ } catch { /* 무시 */ } }
T
cat > src/jobs/expire-pending.job.ts <<'T'
import { Order } from '../orders/order.entity';
export const schedule = '*/10 * * * *';
// 결제 대기 30분이 지난 주문을 취소한다
export function run(orders: Order[], now = new Date()) {
  for (const o of orders) if (o.status === 'PENDING' && now.getTime() - o.createdAt.getTime() > 30 * 60_000) o.status = 'CANCELLED';
}
T
cat > src/db/migrations/001_init.sql <<'S'
CREATE TABLE users (id serial PRIMARY KEY, email text UNIQUE NOT NULL, password text NOT NULL, role text NOT NULL DEFAULT 'CUSTOMER', fail_count int NOT NULL DEFAULT 0, locked_until timestamptz);
CREATE TABLE products (id serial PRIMARY KEY, name text NOT NULL, price int NOT NULL CHECK (price > 0), stock int NOT NULL DEFAULT 0);
CREATE TABLE orders (id serial PRIMARY KEY, user_id int NOT NULL REFERENCES users(id), status text NOT NULL, amount int NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), paid_at timestamptz);
CREATE TABLE order_items (id serial PRIMARY KEY, order_id int NOT NULL REFERENCES orders(id), product_id int NOT NULL REFERENCES products(id), qty int NOT NULL, price int NOT NULL);
S
cat > web/app/login/page.tsx <<'T'
export default function LoginPage() { return <form><label>이메일<input name="email" /></label><label>비밀번호<input type="password" /></label><button>로그인</button></form>; }
T
cat > web/app/products/page.tsx <<'T'
export default function ProductsPage() { return <main><h1>상품</h1><ul><li>상품 이름, 가격, 장바구니 담기</li></ul><button>주문하기</button></main>; }
T
cat > web/app/orders/page.tsx <<'T'
export default function OrdersPage() { return <main><h1>내 주문</h1><table><tr><th>주문 번호</th><th>상태</th><th>금액</th><th></th></tr></table><button>결제</button><button>취소</button></main>; }
T
cat > web/app/admin/orders/page.tsx <<'T'
export default function AdminOrdersPage() { return <main><h1>주문 관리</h1><button>배송 시작</button><button>배송 완료</button></main>; }
T
cat > test/orders.test.ts <<'T'
import { describe, it, expect } from 'vitest';
import { OrdersController } from '../src/orders/orders.controller';
describe('주문', () => {
  it('빈 주문은 거절한다', () => { expect(() => new OrdersController().create(1, [])).toThrow('EMPTY_ORDER'); });
  it('배송된 주문은 취소할 수 없다', async () => { await expect(new OrdersController().cancel({ id: 1, userId: 1, status: 'SHIPPED', amount: 0, createdAt: new Date() }, 1)).rejects.toThrow('ORDER_ALREADY_SHIPPED'); });
});
T
cat > Dockerfile <<'D'
FROM node:22-alpine
WORKDIR /app
COPY . .
RUN npm ci && npm run build
ENV TZ=Asia/Seoul
CMD ["node", "dist/main.js"]
D
cat > docker-compose.yml <<'Y'
services:
  api: { build: ., ports: ["3000:3000"], env_file: .env, depends_on: [db] }
  worker: { build: ., command: ["node", "dist/jobs/main.js"], env_file: .env, depends_on: [db] }
  db: { image: "postgres:16", environment: { POSTGRES_DB: shop, POSTGRES_PASSWORD: example }, volumes: ["pgdata:/var/lib/postgresql/data"] }
volumes: { pgdata: {} }
Y
cat > .env.example <<'E'
DATABASE_URL=postgres://postgres:example@db:5432/shop
PG_BASE_URL=https://pg.example.com
PG_API_KEY=
SMTP_HOST=smtp.example.com
SESSION_SECRET=
E
cat > .github/workflows/ci.yml <<'Y'
name: ci
on: { pull_request: {}, push: { branches: [main, dev] } }
jobs:
  test: { runs-on: ubuntu-latest, steps: [ { uses: actions/checkout@v4 }, { run: npm ci }, { run: npm test } ] }
  image: { needs: test, if: "startsWith(github.ref, 'refs/tags/v')", runs-on: ubuntu-latest, steps: [ { uses: actions/checkout@v4 }, { run: "docker build -t ghcr.io/example/shop:${GITHUB_REF_NAME} ." } ] }
Y
c "feat: 상품, 주문, 결제, 로그인 첫 버전" "2026-10-01T10:00:00+09:00"
cat > docs/history/changes.md <<'M'
# 결함 및 변경 기록

## 2026-10-08-01 배송된 주문이 취소되던 결함

| 항목 | 내용 |
|---|---|
| 유형 | 결함 |
| 일자 | 2026-10-08 |
| 이슈 | SHOP-12 |
| 증상 | 배송이 시작된 주문도 고객이 취소할 수 있었다 |
| 원인 | 취소할 때 주문 상태를 보지 않았다 |
| 조치 | 배송 중과 배송 완료 주문은 취소를 거절한다 |
| 영향 | 주문 취소, 내 주문 화면 |
| 상태 | 반영 |
M
c "fix(SHOP-12): 배송된 주문 취소 막기" "2026-10-08T15:00:00+09:00"
git tag v1.0.0
git checkout -q -b dev
cat >> docs/history/changes.md <<'M'

## 2026-11-03-01 로그인 5회 실패 시 잠금

| 항목 | 내용 |
|---|---|
| 유형 | 변경 |
| 일자 | 2026-11-03 |
| 이슈 | SHOP-20 |
| 증상 | 기록 없음 |
| 이유 | 비밀번호 대입 공격 대응 |
| 조치 | 5번 연속 틀리면 15분 동안 로그인을 막는다 |
| 영향 | 로그인 |
| 상태 | 반영 |
M
c "feat(SHOP-20): 로그인 5회 실패 잠금" "2026-11-03T11:00:00+09:00"
git checkout -q main && git merge -q --no-ff dev -m "Merge dev: v1.1.0" && git tag v1.1.0
echo "FIXTURE OK $D"
