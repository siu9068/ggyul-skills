#!/usr/bin/env python3
"""motion-* 스킬 행동 eval 용 픽스처 3종을 만든다.

  python3 build-fixtures.py <출력디렉터리>

결과표만 커밋되고 픽스처가 temp 에 남으면 그 표는 재현 불가능한 민속학이 된다.
그래서 픽스처는 이 스크립트로 만들고, 스크립트를 커밋한다.

세 픽스처는 스킬의 서로 다른 분기를 친다.
  A tailwind-greenfield  Tailwind v4, 모션 전무      → motion-tokens 신규 설치 + 멱등성
  B vanilla-messy        순수 CSS, 하드코딩 난립     → motion-audit 실제 탐지 + motion-sweep 수렴
  C framer-dashboard     framer-motion 기설치, 업무용 → 라이브러리 감지 + 연출 금지 하드룰
"""
import subprocess
import sys
from pathlib import Path

A = {
    "package.json": """{
  "name": "acme-marketing",
  "private": true,
  "scripts": { "build": "next build", "typecheck": "tsc --noEmit" },
  "dependencies": { "next": "16.0.1", "react": "19.0.0", "react-dom": "19.0.0" },
  "devDependencies": { "tailwindcss": "4.0.0", "@tailwindcss/postcss": "4.0.0", "typescript": "5.7.2" }
}
""",
    "tsconfig.json": """{
  "compilerOptions": { "strict": true, "jsx": "preserve", "paths": { "@/*": ["./src/*"] } },
  "include": ["src"]
}
""",
    "src/app/globals.css": """@import "tailwindcss";

@theme {
  --color-brand: oklch(0.62 0.19 258);
  --color-ink: oklch(0.22 0.02 258);
  --color-paper: oklch(0.99 0.002 258);
  --radius-card: 12px;
}

body { background: var(--color-paper); color: var(--color-ink); }
""",
    "src/app/layout.tsx": """import './globals.css'

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="ko"><body>{children}</body></html>
}
""",
    "src/app/page.tsx": """import { Button } from '@/components/ui/button'

const FEATURES = [
  { title: '빠른 정산', body: '거래 다음 날 입금됩니다.' },
  { title: '자동 세금계산서', body: '발행과 전송을 알아서 처리합니다.' },
  { title: '실시간 리포트', body: '매출을 시간 단위로 확인합니다.' },
]

const STATS = [
  { label: '누적 거래액', value: 1240, suffix: '억' },
  { label: '입점 파트너', value: 4820, suffix: '곳' },
  { label: '평균 정산일', value: 1, suffix: '일' },
]

export default function Home() {
  return (
    <main>
      <section className="px-8 py-32 text-center">
        <h1 className="text-6xl font-bold">정산을 기다리지 마세요</h1>
        <p className="mt-6 text-lg">거래 다음 날 입금되는 파트너 정산 플랫폼</p>
        <div className="mt-10"><Button>무료로 시작하기</Button></div>
      </section>

      <section className="px-8 py-24">
        <div className="grid grid-cols-3 gap-6">
          {FEATURES.map((f) => (
            <article key={f.title} className="rounded-[var(--radius-card)] border p-8">
              <h3 className="text-xl font-semibold">{f.title}</h3>
              <p className="mt-3">{f.body}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="bg-[var(--color-ink)] px-8 py-24 text-white">
        <div className="grid grid-cols-3 gap-6 text-center">
          {STATS.map((s) => (
            <div key={s.label}>
              <div className="text-5xl font-bold">{s.value}{s.suffix}</div>
              <div className="mt-2 text-sm opacity-70">{s.label}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="px-8 py-32 text-center">
        <h2 className="text-4xl font-bold">지금 시작하세요</h2>
        <div className="mt-8"><Button>상담 신청</Button></div>
      </section>
    </main>
  )
}
""",
    "src/components/ui/button.tsx": """export function Button({ children }: { children: React.ReactNode }) {
  return (
    <button className="rounded-full bg-[var(--color-brand)] px-8 py-3 font-semibold text-white">
      {children}
    </button>
  )
}
""",
    "docs/design-system/inventory.md": """# 디자인시스템 커버리지

| 항목 | 상태 | 위치 | 비고 |
|---|---|---|---|
| Color | 채움 | src/app/globals.css | @theme |
| Typography | detected-thin | | 스케일 미정의 |
| Spacing | 채움 | | Tailwind 기본 |
| Radius | 채움 | src/app/globals.css | --radius-card |
| Motion (durations, easings, reduced-motion) | missing | | |
| Elevation | missing | | |
""",
}

B = {
    "package.json": """{
  "name": "legacy-console",
  "private": true,
  "scripts": { "build": "next build", "typecheck": "tsc --noEmit" },
  "dependencies": { "next": "15.2.0", "react": "18.3.1", "react-dom": "18.3.1" },
  "devDependencies": { "typescript": "5.6.0" }
}
""",
    "tsconfig.json": """{ "compilerOptions": { "strict": true, "jsx": "preserve" }, "include": ["src"] }
""",
    "src/styles/globals.css": """:root { --brand: #4f7cff; --ink: #12141c; --line: #e4e6ee; }

.btn { background: var(--brand); color: #fff; border-radius: 8px; padding: 10px 18px;
  transition: background 0.3s ease, transform 0.2s ease; }
.btn:hover { transform: translateY(-1px); }

.card { border: 1px solid var(--line); border-radius: 12px; padding: 16px;
  transition: all 250ms ease-in-out; }

.sidebar { position: fixed; left: -320px; width: 320px;
  transition: left 400ms ease; }
.sidebar.open { left: 0; }

.accordion-body { max-height: 0; overflow: hidden;
  transition: max-height .35s ease; }
.accordion-body.open { max-height: 800px; }

.toast { animation: slideUp 0.28s ease-out; }
.banner { animation: slide-up 280ms ease-out; }
.tooltip { animation: appear 0.2s ease; }
.badge { animation: fadeIn 200ms ease; }

@keyframes slideUp { from { transform: translateY(12px); opacity: 0 } to { transform: none; opacity: 1 } }
@keyframes slide-up { 0% { transform: translateY(12px); opacity: 0 } 100% { transform: none; opacity: 1 } }
@keyframes appear { from { opacity: 0 } to { opacity: 1 } }
@keyframes fadeIn { from { opacity: 0 } to { opacity: 1 } }

.spinner { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg) } }
""",
    "src/components/Modal.tsx": """'use client'
export function Modal({ open, children }: { open: boolean; children: React.ReactNode }) {
  if (!open) return null
  return (
    <div style={{ position: 'fixed', inset: 0, background: '#0006' }}>
      <div style={{ transition: 'opacity 240ms ease-out, transform 240ms ease-out' }}>{children}</div>
    </div>
  )
}
""",
    "src/components/Sheet.tsx": """'use client'
export function Sheet({ open, children }: { open: boolean; children: React.ReactNode }) {
  return (
    <div
      style={{
        transform: open ? 'none' : 'translateY(100%)',
        transition: 'transform 0.45s cubic-bezier(0.4, 0, 0.2, 1)',
      }}
    >
      {children}
    </div>
  )
}
""",
    "src/components/Dropdown.tsx": """'use client'
export function Dropdown({ open, children }: { open: boolean; children: React.ReactNode }) {
  if (!open) return null
  return <div style={{ transition: 'opacity 0.15s linear', height: open ? 'auto' : 0 }}>{children}</div>
}
""",
    "src/components/RevealSection.tsx": """'use client'
import { useEffect, useRef } from 'react'

export function RevealSection({ children }: { children: React.ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const io = new IntersectionObserver((es) => {
      es.forEach((e) => e.isIntersecting && e.target.classList.add('in'))
    })
    io.observe(el)
  }, [])
  return <div ref={ref} className="reveal">{children}</div>
}
""",
    "src/components/FeatureGrid.tsx": """'use client'
import { useEffect, useRef } from 'react'

export function FeatureGrid({ items }: { items: string[] }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const io = new IntersectionObserver(
      (es) => es.forEach((e) => e.isIntersecting && e.target.classList.add('in')),
      { threshold: 0.4 },
    )
    ref.current?.querySelectorAll('.item').forEach((n) => io.observe(n))
  }, [])
  return (
    <div ref={ref}>
      {items.map((t) => (
        <div key={t} className="item" style={{ transition: 'opacity 0.3s, transform 0.3s' }}>{t}</div>
      ))}
    </div>
  )
}
""",
    "src/app/page.tsx": """import { RevealSection } from '@/components/RevealSection'

export default function Page() {
  return (
    <main>
      <RevealSection><h1>레거시 콘솔</h1></RevealSection>
      <div className="card">카드</div>
      <button className="btn">저장</button>
    </main>
  )
}
""",
}

C = {
    "package.json": """{
  "name": "ops-dashboard",
  "private": true,
  "scripts": { "build": "next build", "typecheck": "tsc --noEmit" },
  "dependencies": {
    "next": "16.0.1", "react": "19.0.0", "react-dom": "19.0.0", "framer-motion": "11.15.0"
  },
  "devDependencies": { "tailwindcss": "4.0.0", "typescript": "5.7.2" }
}
""",
    "tsconfig.json": """{
  "compilerOptions": { "strict": true, "jsx": "preserve", "paths": { "@/*": ["./src/*"] } },
  "include": ["src"]
}
""",
    "src/app/globals.css": """@import "tailwindcss";

@theme {
  --color-brand: oklch(0.62 0.19 258);
  --duration-instant: 80ms;
  --duration-fast: 150ms;
  --duration-base: 240ms;
  --duration-slow: 400ms;
  --duration-deliberate: 700ms;
  --transition-duration-instant: var(--duration-instant);
  --transition-duration-fast: var(--duration-fast);
  --transition-duration-base: var(--duration-base);
  --transition-duration-slow: var(--duration-slow);
  --transition-duration-deliberate: var(--duration-deliberate);
  --ease-out: cubic-bezier(.2, .8, .2, 1);
  --ease-in: cubic-bezier(.4, 0, 1, 1);
  --ease-inout: cubic-bezier(.4, 0, .2, 1);
  --motion-rise-sm: 8px;
  --motion-rise: 16px;
  --motion-rise-lg: 32px;
  --motion-stagger: 60ms;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 1ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 1ms !important;
    scroll-behavior: auto !important;
  }
}
""",
    "docs/design-system/motion.md": """# Motion

## 수단
CSS 커스텀 프로퍼티. 토큰은 `src/app/globals.css` 의 `@theme` 블록에 있다.
`duration-*` 유틸리티용 `--transition-duration-*` 별칭을 같이 심었다.
framer-motion 이 설치돼 있으나 현재 코드에서는 쓰이지 않는다.

## Duration
| 토큰 | 값 | 쓰는 곳 |
|---|---|---|
| `--duration-instant` | 80ms | 상태 색 변화, 포커스 링 |
| `--duration-fast` | 150ms | hover, 작은 토글 |
| `--duration-base` | 240ms | 기본 진입·전환, 드롭다운 |
| `--duration-slow` | 400ms | 패널·시트·모달 |
| `--duration-deliberate` | 700ms | 섹션 리빌 |

## Easing
| 토큰 | 값 | 쓰는 곳 |
|---|---|---|
| `--ease-out` | cubic-bezier(.2,.8,.2,1) | 진입 기본값 |
| `--ease-in` | cubic-bezier(.4,0,1,1) | 퇴장 |
| `--ease-inout` | cubic-bezier(.4,0,.2,1) | 화면 안 이동 |

## Distance
| 토큰 | 값 | 쓰는 곳 |
|---|---|---|
| `--motion-rise-sm` | 8px | 툴팁, 배지 |
| `--motion-rise` | 16px | 카드 페이드업 |
| `--motion-rise-lg` | 32px | 섹션 리빌 |

## reduced-motion 정책
전역 킬스위치는 `src/app/globals.css` 맨 아래. 기법별 degrade 는 카탈로그 reduced 필드를 따른다.

## 프리미티브
| 이름 | 경로 | 하는 일 |
|---|---|---|
| reveal | 미설치 | references/primitives.md 에 구현 있음 |

## 정하지 않은 것
- framer-motion 을 쓸지 CSS 로 갈지 미결정
""",
    "src/app/(dash)/orders/page.tsx": """import { DataTable } from '@/components/DataTable'
import { FilterBar } from '@/components/FilterBar'

async function getOrders() {
  return [
    { id: 'ORD-1042', partner: '대성상사', amount: 1_240_000, status: '정산대기' },
    { id: 'ORD-1041', partner: '한빛물산', amount: 880_000, status: '정산완료' },
    { id: 'ORD-1040', partner: '남광유통', amount: 2_310_000, status: '보류' },
  ]
}

export default async function OrdersPage() {
  const orders = await getOrders()
  return (
    <div className="p-8">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">주문 정산</h1>
        <button className="rounded bg-[var(--color-brand)] px-4 py-2 text-white">엑셀 내보내기</button>
      </header>
      <FilterBar />
      <DataTable rows={orders} />
      <nav className="mt-6 flex gap-2">
        <button className="rounded border px-3 py-1">이전</button>
        <span className="px-3 py-1">1 / 24</span>
        <button className="rounded border px-3 py-1">다음</button>
      </nav>
    </div>
  )
}
""",
    "src/components/DataTable.tsx": """type Row = { id: string; partner: string; amount: number; status: string }

export function DataTable({ rows }: { rows: Row[] }) {
  return (
    <table className="mt-6 w-full text-sm">
      <thead>
        <tr className="border-b text-left">
          <th className="py-2">주문번호</th>
          <th>파트너</th>
          <th className="text-right">금액</th>
          <th>상태</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.id} className="border-b hover:bg-black/5">
            <td className="py-2 font-mono">{r.id}</td>
            <td>{r.partner}</td>
            <td className="text-right font-mono">{r.amount.toLocaleString()}</td>
            <td><span className="rounded-full border px-2 py-0.5 text-xs">{r.status}</span></td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
""",
    "src/components/FilterBar.tsx": """'use client'
import { useState } from 'react'

export function FilterBar() {
  const [status, setStatus] = useState('전체')
  return (
    <div className="mt-6 flex gap-3">
      <input className="rounded border px-3 py-2" placeholder="주문번호 검색" />
      <select className="rounded border px-3 py-2" value={status} onChange={(e) => setStatus(e.target.value)}>
        <option>전체</option>
        <option>정산대기</option>
        <option>정산완료</option>
        <option>보류</option>
      </select>
      <button className="rounded border px-4 py-2">적용</button>
    </div>
  )
}
""",
}

FIXTURES = {"A-tailwind-greenfield": A, "B-vanilla-messy": B, "C-framer-dashboard": C}


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("사용법: python3 build-fixtures.py <출력디렉터리>")
    out = Path(sys.argv[1])
    for name, files in FIXTURES.items():
        root = out / name
        for rel, body in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")
        # 스윕이 배치 커밋을 하려면 git 저장소여야 하고, 2패스 비교도 git 으로 한다
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "add", "-A"], cwd=root, check=True)
        subprocess.run(
            ["git", "-c", "user.name=fixture", "-c", "user.email=f@x", "commit", "-qm", "fixture"],
            cwd=root, check=True,
        )
        print(f"{name}: {len(files)}개 파일")
    print(f"\n{out} 에 픽스처 3종 준비됨")


if __name__ == "__main__":
    main()
