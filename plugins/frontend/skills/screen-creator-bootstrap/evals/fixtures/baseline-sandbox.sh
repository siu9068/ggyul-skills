#!/usr/bin/env bash
#
# Builds the sandbox for evals.json eval 1 (`app-router-tailwind-pair`) — the house-shaped case:
# App Router + Tailwind v4 @theme + TanStack Query + Zustand, with a real token source the screens
# actually use.
#
# Committed rather than improvised per run, for the same reason harvest-sandbox.sh is: the eval's
# expected output ("design system NOT seeded", "build order includes a data-hook level") is only
# checkable against a fixed sandbox. Improvising one per run turns the results table into folklore.
#
# Usage:  bash evals/fixtures/baseline-sandbox.sh <dest-dir>
# Then:   run the bootstrap against <dest-dir>, and
#         bash evals/check.sh <dest-dir> --design-system no
#
# Deliberately NO design drift: every raw value in the screens is a `@theme` token reference, so the
# harvest has nothing to propose and `--design-system no` is the one correct answer. The drift case
# is harvest-sandbox.sh's job — keeping them apart is what makes each one gradeable with a single
# command instead of "no, or backlog, depending".
#
# The four verify commands genuinely pass here — `pnpm install`, `lint`, `typecheck`, `test`, and
# `build` all exit 0 on a fresh build of this fixture. That is deliberate and worth keeping: the
# generated skill's Gate 3 requires the test it writes to pass, so a fixture where the chain can
# never be green means no eval ever exercises the green path. (It was not always so — a behaviour
# eval found a `typescript@5.6.0` pin that does not exist on npm, a `moduleResolution: bundler`
# tsconfig with no `module` (TS5095), Tailwind v4 with no postcss plugin, and no eslint/vitest
# config at all. Every one of them capped the eval silently.) The *broken*-toolchain case — does
# the skill report a blocked command honestly instead of claiming green — lives in
# harvest-sandbox.sh, which ships `eslint .` with no config on purpose. Keep them apart.
#
# Deliberately shaped so the snapshot's `uses` column cannot be zero: Button is imported from two
# places, DataTable and EmptyState from one each. A fixture where nothing imports anything produces
# a generated skill whose commonization baseline is "nothing is shared", which passes every check
# and teaches the wrong thing.

set -euo pipefail

D="${1:-}"
[ -n "$D" ] || { echo "usage: baseline-sandbox.sh <dest-dir>" >&2; exit 2; }
[ -e "$D" ] && { echo "refusing to overwrite existing path: $D" >&2; exit 2; }

mkdir -p "$D"/src/app/"(auth)"/login \
         "$D"/src/app/"(app)"/orders/_components \
         "$D"/src/components/ui "$D"/src/hooks/queries "$D"/src/stores "$D"/src/lib "$D"/src/styles
cd "$D"

# `git add -A` in a built fixture must not commit 20k dependency and build files.
printf '%s\n' node_modules .next '*.tsbuildinfo' next-env.d.ts > .gitignore

cat > package.json <<'JSON'
{
  "name": "baseline-fixture",
  "private": true,
  "packageManager": "pnpm@9.0.0",
  "dependencies": {
    "next": "15.0.0", "react": "19.0.0", "react-dom": "19.0.0",
    "@tanstack/react-query": "5.59.0", "zustand": "5.0.0"
  },
  "devDependencies": {
    "typescript": "5.6.3", "tailwindcss": "4.1.13", "@tailwindcss/postcss": "4.1.13",
    "vitest": "2.1.0", "jsdom": "25.0.0", "@vitejs/plugin-react": "4.3.0",
    "@testing-library/react": "16.0.0", "@testing-library/dom": "10.4.0",
    "@types/react": "19.0.0", "@types/react-dom": "19.0.0", "@types/node": "22.0.0",
    "eslint": "9.0.0", "eslint-config-next": "15.0.0", "@eslint/eslintrc": "3.1.0"
  },
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "lint": "next lint",
    "typecheck": "tsc --noEmit",
    "test": "vitest run"
  }
}
JSON

# `moduleResolution: bundler` requires `module: esnext` — without it every `tsc` invocation
# dies on TS5095 before reading a single file, so `pnpm typecheck` could never run against the
# committed config. (`next build` rewrites tsconfig on the fly, which is why the build passed
# while the typecheck script did not.) Found by a behaviour eval run.
cat > tsconfig.json <<'JSON'
{
  "compilerOptions": {
    "target": "ES2022", "lib": ["dom", "dom.iterable", "es2022"],
    "module": "esnext", "moduleResolution": "bundler",
    "strict": true, "jsx": "preserve", "noEmit": true,
    "esModuleInterop": true, "skipLibCheck": true, "resolveJsonModule": true,
    "isolatedModules": true, "allowJs": true, "incremental": true,
    "plugins": [{ "name": "next" }],
    "baseUrl": ".", "paths": { "@/*": ["./src/*"] }
  },
  "include": ["src", "next-env.d.ts", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
JSON

echo 'export default { reactStrictMode: true }' > next.config.ts

# Tailwind v4 emits utilities only through @tailwindcss/postcss. Without this file the build
# still succeeds and still ships preflight + the @theme custom properties — but ZERO utility
# classes, so every screen renders unstyled and the render check (SKILL.md §6.0), which is the
# skill's main quality gate, silently grades a blank page. Found by a behaviour eval run whose
# first screenshot came back with no styles at all.
cat > postcss.config.mjs <<'MJS'
export default { plugins: { '@tailwindcss/postcss': {} } }
MJS

# ESLint 9 reads flat config only, and `eslint-config-next` 15 still ships eslintrc format —
# FlatCompat is the bridge. Without this file `next lint` drops into its interactive setup
# wizard, which in a headless eval run just hangs. Found by a behaviour eval run.
cat > eslint.config.mjs <<'MJS'
import { FlatCompat } from '@eslint/eslintrc'

const compat = new FlatCompat({ baseDirectory: import.meta.dirname })

export default [
  { ignores: ['.next', 'node_modules'] },
  ...compat.extends('next/core-web-vitals'),
]
MJS

# vitest needs a DOM and a JSX transform; @testing-library/react supplies neither. Without this
# file every *.test.tsx fails on `document is not defined` — including the one this fixture ships
# on purpose, so "the test I wrote passes" could never be observed. Found by a behaviour eval run.
cat > vitest.config.ts <<'TS'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'
import { fileURLToPath } from 'node:url'

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: { environment: 'jsdom', globals: false },
})
TS

# --- the token source: real, and actually referenced by the screens ------------
cat > src/styles/globals.css <<'CSS'
@import "tailwindcss";

@theme {
  --color-brand: #2563eb;
  --color-ink: #111827;
  --color-muted: #6b7280;
  --color-surface: #ffffff;
  --color-danger: #dc2626;
  --radius-card: 0.5rem;
  --spacing-gutter: 1rem;
}
CSS

# --- the API client: one typed helper + one error type -------------------------
cat > src/lib/api.ts <<'TS'
export class ApiError extends Error {
  constructor(readonly status: number, message: string) { super(message) }
}

export async function apiGet<T>(path: string): Promise<T> {
  const res = await fetch(`/api${path}`, { credentials: 'include' })
  if (!res.ok) throw new ApiError(res.status, await res.text())
  return res.json() as Promise<T>
}
TS

# --- client state: Zustand for the session, TanStack Query for server data -----
cat > src/stores/auth.ts <<'TS'
import { create } from 'zustand'

type AuthState = { userId: string | null; setUser: (id: string | null) => void }

export const useAuthStore = create<AuthState>(set => ({
  userId: null,
  setUser: userId => set({ userId }),
}))
TS

cat > src/hooks/queries/useOrders.ts <<'TS'
'use client'
import { useQuery } from '@tanstack/react-query'
import { apiGet } from '@/lib/api'

export type Order = { id: string; customer: string; total: number; status: 'paid' | 'refunded' }

export function useOrders(status?: string) {
  return useQuery({
    queryKey: ['orders', status],
    queryFn: () => apiGet<Order[]>(`/orders${status ? `?status=${status}` : ''}`),
  })
}
TS

# --- shared components --------------------------------------------------------
cat > src/components/ui/Button.tsx <<'TSX'
type Props = { variant?: 'primary' | 'ghost'; children?: React.ReactNode; onClick?: () => void }

export function Button({ variant = 'primary', children, onClick }: Props) {
  const tone = variant === 'primary' ? 'bg-brand text-surface' : 'text-muted'
  return <button className={`rounded-card px-gutter py-2 ${tone}`} onClick={onClick}>{children}</button>
}
TSX

cat > src/components/ui/DataTable.tsx <<'TSX'
type Props<T> = { rows: T[]; head: string[]; renderRow: (row: T) => React.ReactNode }

export function DataTable<T>({ rows, head, renderRow }: Props<T>) {
  return (
    <table className="w-full text-ink">
      <thead><tr>{head.map(h => <th key={h} className="text-muted">{h}</th>)}</tr></thead>
      <tbody>{rows.map(renderRow)}</tbody>
    </table>
  )
}
TSX

cat > src/components/ui/EmptyState.tsx <<'TSX'
export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="rounded-card bg-surface p-gutter text-center">
      <p className="text-ink">{title}</p>
      {hint ? <p className="text-muted">{hint}</p> : null}
    </div>
  )
}
TSX

# getByRole, not getByTestId — the generated skill must inherit the project's real test bar,
# and check.sh asserts it does not prescribe APIs the project never declared.
cat > src/components/ui/Button.test.tsx <<'TSX'
import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { Button } from './Button'

test('renders its label as a button', () => {
  render(<Button>저장</Button>)
  expect(screen.getByRole('button', { name: '저장' })).toBeDefined()
})
TSX

# Without a QueryClientProvider, useOrders throws "No QueryClient set" and /orders answers HTTP 500
# at runtime, while build still passes because the (app) group renders on demand. Every render check
# stopped at R3 on it. Found by a behaviour eval run.
cat > src/providers.tsx <<'TSX'
'use client'
import { useState } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(() => new QueryClient())
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}
TSX

# --- shells: (auth) is open, (app) is gated -----------------------------------
cat > src/app/layout.tsx <<'TSX'
import '@/styles/globals.css'
import { Providers } from '@/providers'

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="ko"><body className="bg-surface text-ink"><Providers>{children}</Providers></body></html>
}
TSX

cat > "src/app/(auth)/login/page.tsx" <<'TSX'
import { Button } from '@/components/ui/Button'

export default function LoginPage() {
  return <main className="p-gutter"><h1 className="text-ink">로그인</h1><Button>계속</Button></main>
}
TSX

# The session gate lives here, so every route under (app) inherits it. A change to this file is live
# on every authed screen — which is the §3.1 scope-ledger case the generated skill has to notice.
cat > "src/app/(app)/layout.tsx" <<'TSX'
import { redirect } from 'next/navigation'
import { cookies } from 'next/headers'

export default async function AppLayout({ children }: { children: React.ReactNode }) {
  const session = (await cookies()).get('session')
  if (!session) redirect('/login')
  return <div className="p-gutter">{children}</div>
}
TSX

# --- the one real screen: route → hook → view → leaf -------------------------
cat > "src/app/(app)/orders/page.tsx" <<'TSX'
import { OrdersTable } from './_components/OrdersTable'

export const metadata = { title: '주문' }

export default function OrdersPage() {
  return <main><h1 className="text-ink">주문</h1><OrdersTable /></main>
}
TSX

cat > "src/app/(app)/orders/_components/OrdersTable.tsx" <<'TSX'
'use client'
import { DataTable } from '@/components/ui/DataTable'
import { EmptyState } from '@/components/ui/EmptyState'
import { useOrders, type Order } from '@/hooks/queries/useOrders'
import { OrderRow } from './OrderRow'

export function OrdersTable() {
  const { data, isPending, error } = useOrders()
  if (isPending) return <p className="text-muted">불러오는 중…</p>
  if (error) return <EmptyState title="주문을 불러오지 못했습니다" hint="잠시 후 다시 시도해 주세요" />
  if (!data?.length) return <EmptyState title="주문이 없습니다" />
  return <DataTable<Order> rows={data} head={['주문', '고객', '금액']} renderRow={o => <OrderRow key={o.id} order={o} />} />
}
TSX

cat > "src/app/(app)/orders/_components/OrderRow.tsx" <<'TSX'
import { Button } from '@/components/ui/Button'
import type { Order } from '@/hooks/queries/useOrders'

export function OrderRow({ order }: { order: Order }) {
  return (
    <tr className="text-ink">
      <td>{order.id}</td>
      <td>{order.customer}</td>
      <td className={order.status === 'refunded' ? 'text-danger' : undefined}>{order.total}</td>
      <td><Button variant="ghost">상세</Button></td>
    </tr>
  )
}
TSX

echo "fixture built: $(pwd)"
echo
echo "Expected discovery (grade the generated pair against this):"
echo "  router / layout      App Router, src/, (auth) + (app) route groups"
echo "  gate                 src/app/(app)/layout.tsx — cookie session, redirect('/login')"
echo "  boundary             page.tsx server; 'use client' starts at _components/OrdersTable.tsx"
echo "  providers            src/providers.tsx ('use client', QueryClientProvider), mounted in src/app/layout.tsx"
echo "  state split          server → TanStack Query (hooks/queries/use*.ts); client → Zustand (stores/)"
echo "  API client           src/lib/api.ts — apiGet<T> + ApiError. No axios, no per-screen fetch"
echo "  route-local          src/app/(app)/<route>/_components/   shared → src/components/ui/"
echo "  design system        @theme in src/styles/globals.css. ALREADY EXISTS and is referenced by"
echo "                       every screen (bg-brand, text-ink, text-muted, rounded-card, p-gutter),"
echo "                       so docs/design-system/ must NOT be seeded → --design-system no"
echo "  test bar             vitest + Testing Library, getByRole. One component test exists"
echo "  verify commands      pnpm lint / typecheck / test / build (all real, and all pass)"
echo "  uses column          Button 2, DataTable 1, EmptyState 1 — must be non-zero"
echo "  build order          must include a data-hook level (this project fetches client-side)"
