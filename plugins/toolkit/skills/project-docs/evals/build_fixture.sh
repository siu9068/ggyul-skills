#!/usr/bin/env bash
# 동작 eval용 작은 쇼핑몰 레포를 만든다. 사용: bash evals/build_fixture.sh <빈 폴더>
set -euo pipefail
D="$1"; mkdir -p "$D"; cd "$D"
mkdir -p src/orders src/payments src/jobs src/auth web/app/orders web/app/login
cat > package.json <<'J'
{ "name": "shop", "private": true, "scripts": { "start": "node dist/main.js", "test": "vitest run" } }
J
cat > src/orders/order.entity.ts <<'T'
export type OrderStatus = 'PENDING' | 'PAID' | 'SHIPPED' | 'CANCELLED';
export class Order { id: number; userId: number; status: OrderStatus; amount: number; paidAt?: Date; }
export class OrderItem { id: number; orderId: number; productName: string; qty: number; }
T
cat > src/orders/orders.controller.ts <<'T'
// POST /orders 주문 생성, POST /orders/:id/cancel 결제 전이나 결제 후 배송 전에만 취소
import { Order } from './order.entity';
export class OrdersController {
  create(userId: number, items: { productName: string; qty: number }[]): Order { return { id: 1, userId, status: 'PENDING', amount: 0 }; }
  cancel(order: Order) {
    if (order.status === 'SHIPPED') throw new Error('ORDER_ALREADY_SHIPPED');
    if (order.status === 'PAID') { /* 결제 취소를 PG에 요청한다 */ }
    order.status = 'CANCELLED';
  }
}
T
cat > src/payments/pg.client.ts <<'T'
// 외부 결제 대행사(PG) 연동. 결제 승인과 취소를 HTTPS로 요청하고 실패하면 3번까지 다시 시도한다.
export async function approve(orderId: number, amount: number) { /* POST https://pg.example.com/v1/approve */ }
export async function cancel(orderId: number) { /* POST https://pg.example.com/v1/cancel */ }
T
cat > src/payments/payments.controller.ts <<'T'
// POST /payments/:orderId 결제. PG 승인이 되면 주문을 PAID로 바꾼다.
import { approve } from './pg.client';
export class PaymentsController { async pay(order: any) { await approve(order.id, order.amount); order.status = 'PAID'; order.paidAt = new Date(); } }
T
cat > src/jobs/expire-pending.job.ts <<'T'
// 10분마다 돈다. 30분 넘게 PENDING인 주문을 CANCELLED로 바꾼다.
export const schedule = '*/10 * * * *';
export function run(orders: any[]) { for (const o of orders) if (o.status === 'PENDING') o.status = 'CANCELLED'; }
T
cat > src/auth/auth.controller.ts <<'T'
// POST /auth/login 이메일과 비밀번호, 성공하면 세션 쿠키. 역할: CUSTOMER, ADMIN
export class AuthController { login() {} }
T
cat > web/app/login/page.tsx <<'T'
export default function LoginPage() { return <form>로그인</form>; }
T
cat > web/app/orders/page.tsx <<'T'
export default function OrdersPage() { return <main>내 주문 목록. 주문마다 상세 보기, 취소 버튼</main>; }
T
git init -q && git add -A && git -c user.email=e@x -c user.name=e commit -qm "초기 쇼핑몰"
echo "FIXTURE OK $D"
