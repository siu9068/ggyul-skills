<!-- PROVENANCE — read this before trusting any line below.
     Body: a verbatim copy of the source repo's committed `guide/NEXTJS_CONVENTION_GUIDE.md`
     (HEAD as of 2026-08-10). It is the *observed* convention of a real repo, not a wishlist.
     Three mechanical edits were applied on copy, and nothing else:
       1. `NEXTJS_SCALEUP_GUIDE.md` links -> `nextjs-scaleup-guide.md` (this skill's filename)
       2. the NestJS sibling guide de-linked (not shipped with this skill)
       3. §6.2 refresh path `/auth/refresh` -> `/api/v1/auth/refresh` — the guide was stale;
          the repo's `lib/api.ts:103` uses the versioned path
     One section was ADDED where the repo has no code at all (§6.4, presigned upload); it carries
     an inline ADDED-BY-SKILL marker. Every other line is the source repo's own text.
     `lime-note` in the examples is the source repo's name — a placeholder, per the guide's own note.

     Rejected on purpose: a 2026-08-11 paste proposed §6.3 camelCase-with-no-conversion and an
     `API_BASE_URL` default of :9999. Both are contradicted by the repo's live code
     (`lib/api.ts` imports `camelifyKeys`/`snakeifyKeys`; the default is :8000), so they were
     not applied. The same paste prescribed Testing Library + jsdom component tests in §16; the
     repo forbids UI render tests and has neither dependency installed, so §16 stays as the repo
     writes it. That test question is a *greenfield default*, not an observed convention — it is
     answered, with its tradeoff, in `nextjs-baseline.md` §12 instead.

     To update: replace the body with the source repo's file again and re-apply the three edits. -->

# Next.js · TypeScript · React 프론트엔드 컨벤션 / 아키텍처 가이드

> ⚠️ **이 문서는 Next 15 기준이다.** 기준 레포가 Next 15를 돌리므로 본문은 그대로 유지한다 — 관찰
> 기록이지 권고문이 아니기 때문이다. **타깃이 Next 16이면** 라우트 그룹·레이아웃·`loading.tsx`/
> `error.tsx`·`"use client"` 경계 등 본문 대부분은 그대로 유효하지만, 몇 가지가 바뀐다(`next lint` 제거,
> `params`/`cookies()` 동기 호환 경로 소멸, Cache Components, Turbopack 기본값 등).
> 전체 목록은 [`nextjs-baseline.md` "Next 16 vs 15"](./nextjs-baseline.md#next-16-vs-15--the-deltas-that-reach-a-screen)를
> 보고, 충돌하면 그쪽이 이긴다. 타깃이 Next 15면 그 절은 무시한다.

이 문서는 신규 Next.js(App Router) 프론트엔드를 시작할 때 그대로 적용할 수 있는 **구조·설정·렌더링 컨벤션**을 정리한 것이다.
구체적인 비즈니스 화면이나 디자인 토큰 자체는 제외하고 재사용 가능한 **뼈대**만 담는다. 다만 *범용 만능 가이드는 아니다* — 아래 **기준 아키텍처**를 전제로 한 컨벤션이며, 전제가 다른 프로젝트(SSR·쿠키 세션·Next 자체 백엔드)는 해당 섹션을 SCALEUP 가이드로 대체한다.

> 적용 대상: **Next.js 15 (App Router) + React 19 + TypeScript(strict)** 기반 프론트엔드
> 기준 아키텍처: **별도 API 서버 + 클라이언트 페칭(SSR 프리페치 없음) + 클라이언트 소유 세션(토큰)**. 이 전제가 §2.5(가드)·§5(페칭)·§6(API 클라이언트)의 선택을 좌우한다 — 쿠키 세션·SSR·Next 자체 백엔드 모델은 [`nextjs-scaleup-guide.md`](./nextjs-scaleup-guide.md)로 분리.
> 데이터/상태: **TanStack Query v5(서버 상태) + Zustand v5(클라이언트 상태)** + 공유 **contracts 패키지**
> 핵심 철학: **Server-first 렌더링** + **상태 이원화(서버/클라이언트)** + **타입 안전 경계** + **하이드레이션 안전성** + **fail-fast 설정**

> 자매편 — 백엔드는 `NESTJS_CONVENTION_GUIDE.md` (해당 레포 참조 — 이 스킬에는 미포함)를 따른다. 이 가이드의 예시는 동일 모노레포의 `apps/web`(Next.js)에서 가져왔고, 백엔드 가이드는 `apps/api`(NestJS)에서 가져왔다.

> 📦 **이 문서는 기준 레포(순수 클라이언트 렌더 + 별도 API)가 실제로 쓰는 컨벤션만 담는다.** 미들웨어·Server Action·SSR 프리페치·env fail-fast·동적 SEO처럼 **앱이 커지면 도입**하는 패턴은 [`nextjs-scaleup-guide.md`](./nextjs-scaleup-guide.md)로 분리했다. 미리 깔지 말고 필요해진 순간에 가져온다.

> ℹ️ **플레이스홀더 안내:** 예시의 `lime-note`(`@lime-note/contracts`, `lime-note-auth` 등)는 이 가이드가 추출된 레포의 실제 이름이다. 새 프로젝트로 옮길 때는 프로젝트명으로 치환한다.

> ### ⚡ 5분 Quick Start
> 1. `pnpm create next-app@latest` → App Router · TypeScript · `src/` 선택
> 2. `tsconfig`에 `@/*` 별칭 + `strict`(§2.4, §15.2)
> 3. `(auth)`/`(app)` 라우트 그룹 + 루트 레이아웃 1개(§2.2), `"use client"` `Providers` 래퍼(§8.1)
> 4. 상태 이원화 — 서버=TanStack Query / 클라=Zustand(§4), `lib/api.ts` 타입드 클라이언트(§6)
> 5. `error.tsx`/`loading.tsx`/`not-found.tsx`(§12) + 환경변수 `NEXT_PUBLIC` 이해(§7) + 루트 정적 `metadata`(§13)
>
> 전체 적용 순서는 **§17 셋업 체크리스트** 참고.

---

## 목차

1. [기술 스택 & 핵심 의존성](#1-기술-스택--핵심-의존성)
2. [디렉토리 & 네이밍 컨벤션](#2-디렉토리--네이밍-컨벤션-) ⭐
3. [Server / Client Component 경계](#3-server--client-component-경계-) ⭐
4. [상태 관리: 서버 상태 vs 클라이언트 상태](#4-상태-관리-서버-상태-vs-클라이언트-상태-) ⭐
5. [데이터 페칭 & 뮤테이션](#5-데이터-페칭--뮤테이션)
6. [타입 안전한 API 통신 (contracts)](#6-타입-안전한-api-통신-contracts-) ⭐
7. [환경변수 관리](#7-환경변수-관리-) ⭐
8. [SSR · 하이드레이션 안전성](#8-ssr--하이드레이션-안전성-) ⭐
9. [컴포넌트 & 훅 컨벤션](#9-컴포넌트--훅-컨벤션)
10. [스타일링 · 디자인 시스템 · i18n](#10-스타일링--디자인-시스템--i18n)
11. [폼 & 접근성](#11-폼--접근성)
12. [에러 처리 & 로딩 UX](#12-에러-처리--로딩-ux)
13. [메타데이터 · SEO](#13-메타데이터--seo)
14. [성능](#14-성능)
15. [빌드 · 설정 · 모노레포](#15-빌드--설정--모노레포)
16. [테스트 컨벤션](#16-테스트-컨벤션)
17. [신규 프로젝트 셋업 체크리스트](#17-신규-프로젝트-셋업-체크리스트)
18. [부록: 의도적으로 제외한 것](#부록-의도적으로-제외한-것)

> ⭐ = 이 가이드의 핵심 차별점 (Next.js 프론트엔드의 척추)

---

## 1. 기술 스택 & 핵심 의존성

| 영역 | 선택 | 이유 |
|------|------|------|
| Framework | **Next.js 15 (App Router)** | RSC · 스트리밍 · 파일 기반 라우팅 |
| UI | **React 19** | Server Components, `use()`, Actions, `ref` as prop |
| 언어 | **TypeScript 5.5+ (strict)** | 타입 안전성 — 신규 프로젝트는 처음부터 `strict: true` |
| 서버 상태 | **@tanstack/react-query v5** | 캐싱·재검증·백그라운드 refetch·뮤테이션 |
| 클라이언트 상태 | **zustand v5** | 가벼운 전역 UI/세션 상태 |
| 타입 공유 | **contracts 패키지** (`zod` + TS) | FE/BE 응답·DTO 타입을 한 곳에서 공유 |
| 테스트 | **vitest (node)** | 순수 로직·스토어·CSS 계약 — **UI 렌더 테스트 금지** |
| 패키지/모노레포 | **pnpm + Turborepo** | workspace 의존성, 캐시된 빌드 |

**복사해 올 최소 의존성 묶음**
```
next react react-dom
@tanstack/react-query zustand
typescript @types/react @types/react-dom
```
```
# devDependencies (테스트)
vitest
```

**프로젝트 성격에 따라 추가 (각 섹션 참고)**
```
@t3-oss/env-nextjs zod            # 환경변수 fail-fast 검증 — 시크릿 다수일 때 (SCALEUP §4)
next-intl                         # 본격 i18n (§10) — 라이브러리형
react-hook-form @hookform/resolvers # 복잡한 폼 (§11)
tailwindcss @tailwindcss/postcss  # 유틸리티 스타일 (§10) — vanilla CSS 대안
nuqs                              # 타입 안전 URL 상태 (§4.3) — searchParams 보일러플레이트 증가 시
react-markdown rehype-sanitize    # 마크다운 안전 렌더 (§9.9)
isomorphic-dompurify              # 원시 HTML sanitize (§9.9) — dangerouslySetInnerHTML 불가피할 때
```

> 💡 이 가이드는 **App Router**만 다룬다. `pages/`(Pages Router)의 `getServerSideProps`/`getStaticProps`/`_app.tsx`/`pages/api`는 모두 App Router의 Server Component·Server Action·Route Handler로 대체됐다. Pages Router 기반 조언은 이 문서에 적용되지 않는다.

---

## 2. 디렉토리 & 네이밍 컨벤션 ⭐

### 2.1 전체 구조
```
apps/web/
├── next.config.mjs           # Next 설정 (reactStrictMode 등)
├── tsconfig.json             # paths(@/*), bundler resolution
├── vitest.config.ts          # 테스트 러너
└── src/
    ├── app/                  # 라우팅 전용 — 특수 파일만 둔다
    │   ├── layout.tsx        # 루트 레이아웃 (Providers, <html>/<body>)
    │   ├── (auth)/           # 라우트 그룹: 비인증 셸 (URL에 안 들어감)
    │   │   ├── login/page.tsx
    │   │   └── register/page.tsx
    │   └── (app)/            # 라우트 그룹: 인증된 셸
    │       ├── layout.tsx    # 세션 가드 + 네비게이션
    │       └── page.tsx
    ├── components/           # 공유 UI 컴포넌트 (admin/ 등 기능 하위폴더)
    ├── hooks/                # 커스텀 훅 (useXxx.ts) — 로직 전용, JSX 미반환
    │   └── queries/          # API 전용 쿼리 캐시 훅 (useQuery/useMutation 래퍼)
    ├── store/                # Zustand 스토어 (xxxStore.ts)
    ├── lib/                  # 프레임워크 비종속 유틸 + API 클라이언트
    ├── i18n/                 # 번역 사전 · 포매팅
    ├── styles/               # 전역 CSS / 디자인 시스템
    └── docs/                 # API별 · 화면별 spec 문서 (docs/<feature>/spec.md)
```

> 💡 **참고:** `src/app/`은 **라우팅 전용**으로 두고, 공유 코드(`components`, `hooks`, `store`, `lib`)는 `app/` 밖 `src/` 직속에 둔다. 도메인/기능이 커지면 라우트 폴더 안에 **private 폴더**(`_components/`, `_lib/`)로 콜로케이션할 수 있다 — `_` 접두 폴더는 라우팅에서 제외되고, 향후 추가될 Next 예약 파일명과 충돌하지 않는다. 단, 무리하게 라우트별로 쪼개기보다 **공유 셸은 직속, 라우트 전용만 콜로케이션**하는 하이브리드가 2~10인 팀에 가장 잘 맞는다.

> 📦 위는 `components`/`hooks`/`store`를 **종류별로** 모으는 **타입 기반(type-based)** 분류로, 도메인이 소수일 때 가장 단순하다. 도메인이 십수 개로 늘어 `components/`가 수백 파일로 비대해지면 **기능/도메인 기반**(`src/features/<domain>/...`, *bulletproof-react* 스타일)으로 전환한다 → [`nextjs-scaleup-guide.md` §7](./nextjs-scaleup-guide.md#7-폴더-구조-스케일링--타입-기반에서-기능-기반으로). **이 가이드 본문은 의도적으로 타입 기반만 다룬다** — 미리 쪼개지 않는다.

### 2.2 라우트 그룹으로 "셸"을 가른다 (핵심 규칙)
권한 모델·레이아웃이 다른 영역은 **라우트 그룹 `(group)`** 으로 분리한다. 폴더명은 **URL에 들어가지 않으므로**, 레이아웃 트리만 나누고 경로는 그대로 유지된다. (NestJS 가이드의 Admin/Client 분리에 대응하는 프론트엔드 패턴이다.)

```
src/app/
├── (auth)/   # 로그인·회원가입 — 네비게이션 없는 셸
└── (app)/    # 로그인 후 화면 — 세션 가드 + 사이드바/헤더가 있는 셸
```

**규칙**
- 인증 여부·셸 구조가 갈리면 라우트 그룹으로 나눈다. 합치지 않는다.
- 라우트 그룹은 **URL을 바꾸지 않는다.** 서로 다른 그룹이 같은 경로(`/about`)로 귀결되면 빌드 에러가 난다 — 그룹 재편 시 경로 충돌을 점검한다.
- 루트 레이아웃(`<html>`/`<body>`)은 **하나만** 둔다. 여러 루트 레이아웃은 그룹 간 이동 시 전체 새로고침을 유발하므로, 진짜로 독립된 사이트(마케팅 vs 앱)일 때만 쓴다.

### 2.3 네이밍 규칙
| 대상 | 규칙 | 예시 |
|------|------|------|
| 라우트 특수 파일 | **소문자 고정** (프레임워크 예약어) | `page.tsx` `layout.tsx` `loading.tsx` `error.tsx` `not-found.tsx` `route.ts` |
| 컴포넌트 파일 | **PascalCase** | `JobRow.tsx` `AppShell.tsx` |
| 훅 파일 | `use` + camelCase | `useJobStream.ts` |
| 스토어 파일 | camelCase + `Store` | `authStore.ts` |
| 유틸 파일 | camelCase | `api.ts` `passwordValidation.ts` |
| 테스트 파일 | 대상 옆에 콜로케이션 (`*.test.ts`만) | `billingErrors.test.ts` |
| 컴포넌트/타입 | PascalCase | `AppShell`, `PostDetail` |
| 변수/함수/훅 | camelCase | `useT`, `apiGet` |
| 상수/환경변수 | UPPER_CASE | `API_BASE_URL`, `NEXT_PUBLIC_*` |

> ⚠️ 백엔드(NestJS) 가이드는 컨트롤러/서비스에 **kebab-case + dot 표기**를 쓴다. 프론트는 React 관례를 따라 **컴포넌트 파일은 PascalCase**다. 두 컨벤션을 섞지 않는다 — `app/` 안의 라우트 파일만 소문자 예약어다.

### 2.4 경로 별칭은 `@/*` 하나로 통일
깊은 상대경로(`../../../lib/api`)를 금지하고 `tsconfig.json`의 `paths`로 절대경로 별칭을 쓴다.
```jsonc
// tsconfig.json
"paths": { "@/*": ["./src/*"] }
```
```ts
import { apiGet } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";
```
> vitest도 동일 별칭을 인식하도록 `vitest.config.ts`의 `resolve.alias`(또는 `vite-tsconfig-paths`)에 `@`를 맞춘다 (§16).

### 2.5 라우팅 레벨 가드 — 레이아웃 게이트
우리 레포는 미들웨어 없이 `(app)` 레이아웃의 세션 게이트(§8.2)로 가드한다 — 별도 API 서버 기반이고 토큰이 클라이언트 소유라서다. 데이터·세션을 읽어 UI를 분기하는 일은 **레이아웃/페이지**(서버 컴포넌트)에서 처리한다.

> 📦 쿠키 세션·SSR 보호 라우트가 생겨 **엣지에서 URL 진입 자체를 막아야 하면** `middleware.ts`를 도입한다 → [`nextjs-scaleup-guide.md` §1](./nextjs-scaleup-guide.md#1-라우팅-레벨-가드--middlewarets).

### 2.6 동적 · 병렬 · 인터셉팅 라우트
파일·폴더 이름 규약만으로 동적 경로와 고급 라우팅 구조를 표현한다.

**동적 세그먼트** — 폴더명을 대괄호로 감싼다. Next 15에서 `params`·`searchParams`는 **Promise**다(§3.2).

| 폴더 | 매칭 | `params` 타입 |
|------|------|--------------|
| `[id]` | 단일 세그먼트 (`/posts/1`) | `Promise<{ id: string }>` |
| `[...slug]` | catch-all (`/docs/a/b`) | `Promise<{ slug: string[] }>` |
| `[[...slug]]` | optional catch-all (부모 경로 `/docs`까지 매칭) | `Promise<{ slug?: string[] }>` |

```tsx
// app/posts/[id]/page.tsx — Next 15: params·searchParams 둘 다 await
export default async function Page({
  params, searchParams,
}: { params: Promise<{ id: string }>; searchParams: Promise<{ tab?: string }> }) {
  const { id } = await params;
  const { tab } = await searchParams;
  // ...
}
```
> 빌드 타임에 경로를 미리 렌더(SSG)하려면 같은 파일에 `generateStaticParams()`를 둔다 — 정적 공개 페이지가 생길 때만(순수 클라 렌더 앱에선 불필요).

**병렬 라우트 `@slot`** — `@`로 시작하는 폴더는 **URL에 안 들어가고**, 같은 레벨 `layout.tsx`에 **이름 붙은 prop**으로 주입된다. 한 레이아웃에서 독립적으로 렌더·로딩·에러되는 여러 영역(대시보드 패널, 모달 슬롯)을 둘 때 쓴다.
```tsx
// app/layout.tsx — children 외에 modal 슬롯을 prop으로 받는다
export default function Layout({ children, modal }: {
  children: React.ReactNode; modal: React.ReactNode;
}) {
  return <>{children}{modal}</>;
}
```
> ⚠️ 매칭되지 않은 슬롯은 **전체 페이지 로드 시 404**가 난다 → 슬롯마다 `default.tsx`(폴백)를 둔다. 소프트 내비게이션에선 직전 활성 상태가 유지된다.

**인터셉팅 라우트 `(.)`** — 다른 위치의 라우트를 **현재 레이아웃 안에서 가로채** 렌더한다. 병렬 라우트와 묶어 **route-driven 모달**(피드에서 클릭하면 모달, URL 직접 진입·새로고침하면 전체 페이지)을 만드는 표준 패턴이다.

| 표기 | 기준 위치 |
|------|----------|
| `(.)folder` | 같은 레벨 |
| `(..)folder` | 한 단계 위 |
| `(..)(..)folder` | 두 단계 위 |
| `(...)folder` | app 루트부터 |

```
app/
├── feed/page.tsx
├── photo/[id]/page.tsx         # 직접 진입·새로고침 → 전체 페이지
└── @modal/
    ├── default.tsx             # 평소엔 아무것도 안 그림
    └── (.)photo/[id]/page.tsx  # feed에서 클릭 → 모달로 가로챔
```
> 📦 동적 세그먼트는 **기본기**다. 병렬·인터셉팅 라우트는 route-driven 모달/병렬 패널이 **실제로 필요해질 때** 도입한다 — 단순 모달은 §4(Zustand `isOpen`)로 충분하다. 미리 깔지 않는다.

---

## 3. Server / Client Component 경계 ⭐

App Router의 **모든 컴포넌트는 기본이 Server Component**다. `"use client"`를 붙인 파일과 그 파일이 **정적으로 import하는 모든 것**이 클라이언트 번들로 들어간다. 이 경계를 어디에 긋느냐가 Next.js 아키텍처의 가장 중요한 결정이다.

### 3.1 핵심 원칙: "use client"는 잎(leaf)에만
```tsx
// ❌ 레이아웃/페이지 최상단에 "use client" → 하위 트리 전체가 번들로
// ✅ 상호작용이 필요한 작은 잎 컴포넌트에만 "use client"
```
**규칙**
- `"use client"`는 **상태/이펙트/이벤트 핸들러/브라우저 API**가 필요한 컴포넌트(=클라이언트 모듈 그래프의 진입점)에만 붙인다.
- 한 번 클라이언트 경계 안에 들어간 파일이 import하는 컴포넌트는 자동으로 클라이언트가 된다 — **하위 컴포넌트마다 중복으로 `"use client"`를 붙이지 않는다.**
- 다음 중 하나라도 쓰면 **반드시** 클라이언트여야 한다: `useState`/`useReducer`/`useEffect`/`useLayoutEffect`, `onClick` 등 이벤트 핸들러, `window`/`localStorage`/`navigator`, 또는 이들을 쓰는 커스텀 훅. (Server Component에서 쓸 수 있는 훅은 React 19 기준 `use()`와 `useId()`뿐이다.)

### 3.2 "얇은 서버 페이지 → 클라이언트 컴포넌트" 패턴
`page.tsx`는 서버에서 데이터를 받아 직렬화 가능한 값만 클라이언트 잎으로 내려준다. 우리 레포는 페이지를 얇게 유지한다:
```tsx
// app/(app)/page.tsx — Server Component (지시어 없음)
import { AppShell } from "@/components/AppShell";

export default function HomePage() {
  return <AppShell />;   // 상호작용은 "use client" 컴포넌트가 담당
}
```
서버 데이터가 필요하면 async Server Component에서 직접 await하고, 그 결과(직렬화 가능 값)를 prop으로 내린다:
```tsx
// app/posts/[id]/page.tsx — Next.js 15: params는 Promise다 → await 필수
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const post = await getPost(id);            // 서버에서 직접 (DB/시크릿 접근 가능)
  return <LikeButton likes={post.likes} postId={post.id} />;  // 잎만 클라이언트
}
```

### 3.3 경계를 넘는 prop은 직렬화 가능해야 한다
Server → Client로 넘기는 prop은 직렬화 가능 타입만 허용된다: 원시값(`string`/`number`/`bigint`/`boolean`/`null`/`undefined`/전역 심볼), 평범한 객체·배열, `Date`/`Map`/`Set`/`Promise`/JSX 등. **일반 함수·클래스 인스턴스는 넘길 수 없다.** 콜백이 필요하면 클라이언트 컴포넌트 내부에서 정의하거나, **Server Function(`"use server"`)** 을 prop으로 넘긴다.

### 3.4 서버 컴포넌트를 클라이언트 안으로 "주입"하기
클라이언트 컴포넌트 안에서 서버 컴포넌트를 **import하면** 그것도 클라이언트가 된다. 대신 부모 서버 컴포넌트에서 `children`/prop으로 **주입**하면 서버에서 먼저 렌더되어 RSC 페이로드로 전달된다 — 번들에 안 들어간다.
```tsx
// Modal은 "use client"지만, Cart는 서버에서 렌더되어 children으로 꽂힌다
<Modal><Cart /></Modal>
```

### 3.5 Provider는 클라이언트 래퍼로, 가능한 깊게
React Context는 Server Component에서 못 만든다. Provider는 `"use client"` 래퍼로 만들고 `{children}`만 감싸, 정적 서버 출력이 경계 밖에 남게 한다 (§8.1의 `Providers`가 이 패턴).

### 3.6 서버 전용 / 클라이언트 전용 격리
- DB 쿼리·시크릿을 읽는 모듈 맨 위에 `import "server-only";` — 클라이언트가 실수로 import하면 **빌드 타임 에러**. (없으면 Next는 비공개 env를 빈 문자열로 조용히 바꿔 무음 실패한다.)
- 브라우저 API를 쓰는 모듈에는 `import "client-only";`.

> 💡 Next.js에서 `server-only`/`client-only` **npm 패키지 설치는 선택**이다(Next가 내부 처리). 단, 린터가 미설치 의존성을 경고하거나 `noUncheckedSideEffectImports`를 켠 경우 설치하면 깔끔하다. 어느 쪽이든 `import "server-only";` **구문 자체는 작성**한다.

> 📌 흔한 혼동: `"use server"`는 **Server Action(클라이언트가 호출하는 서버 함수)** 표시이지 "서버 컴포넌트" 표시가 아니다. Server Component는 지시어가 필요 없다(App Router 기본).

---

## 4. 상태 관리: 서버 상태 vs 클라이언트 상태 ⭐

상태를 **출처**로 가른다. 이 분리가 동기화 버그의 대부분을 없앤다.

| 종류 | 도구 | 예시 |
|------|------|------|
| **서버 상태**(원격 데이터) | **TanStack Query** | 목록/상세 조회, 폴링, 뮤테이션 후 재검증 |
| **클라이언트 상태**(브라우저 소유) | **Zustand** | 인증 토큰/세션, 모달 on/off, 진행 중 작업, UI 선호 |
| **URL 상태**(공유·북마크 가능) | **`useSearchParams` / `nuqs`** | 필터, 페이지네이션, 활성 탭, 검색어, 정렬 |

**규칙: 서버에서 온 데이터를 Zustand에 복제하지 않는다.** 두 번째 진실 공급원이 생겨 캐시와 어긋난다. 페칭·캐싱·재검증은 TanStack Query가, 휘발성 UI 상태는 Zustand가 소유한다. Zustand 값이 쿼리를 좌우하면 그 값을 **queryKey 의존성**으로 넘긴다.

### 4.1 TanStack Query (서버 상태)
**쿼리 키는 배열로 계층화**한다 — 접두 기반 무효화가 가능해진다. 오타·중복 같은 human error를 막기 위해 **키 리터럴을 컴포넌트에 흩뿌리지 말고** 모듈 상수 또는 **query key factory**로 한곳에 모은다.
```ts
["posts"]                    // 목록
["posts", postId]            // 상세
["posts", postId, "comments"]  // 중첩
```
```ts
// 뮤테이션/업로드 성공 후 — 접두로 한 번에 무효화
queryClient.invalidateQueries({ queryKey: ["posts"] });
```
**규칙**
- 쿼리 키에는 `queryFn`이 의존하는 **모든 변수**(필터/ID/locale 등)를 넣는다. 빠지면 변수가 바뀌어도 refetch가 안 된다.
- 키 상수화(또는 factory)는 **기본**이다. 한 곳에서만 쓰는 키도 리터럴 중복·오타를 막게 상수로 둔다. 같은 키를 `useQuery`+`prefetchQuery`+`invalidateQueries`가 **공유**하게 되면(주로 SSR 프리페치 도입 후) 그때 `queryOptions()` 팩토리로 한 단계 더 모은다 → [`nextjs-scaleup-guide.md` §6](./nextjs-scaleup-guide.md#6-queryoptions-팩토리). (factory를 미리 과설계하지 않는다.)
- 로딩 표시는 **`isPending`** (캐시 없음 + 페칭 중)을 쓴다. v5에서 `isLoading`은 `isPending && isFetching`으로 의미가 바뀌었다.
- 뮤테이션 무효화는 `onSettled`(성공·실패 모두 발화)에서 하고, **invalidateQueries의 Promise를 `return`** 해 refetch가 끝날 때까지 뮤테이션을 pending으로 유지한다. (`onSuccess`도 공식 예시에 쓰이지만, 실패 후에도 캐시를 갱신하려면 `onSettled`가 더 견고하다.)

```ts
// 우리 레포 기본값 — makeQueryClient() 안에서 생성한다 (§8.1)
new QueryClient({ defaultOptions: { queries: { staleTime: 30_000 } } });
```

### 4.2 Zustand (클라이언트 상태)
스토어는 `store/xxxStore.ts`에 두고 selector로 구독한다.
```ts
// store/authStore.ts — 세션 상태(메모리 전용). 토큰은 persist 하지 않는다.
export const useAuthStore = create<AuthState>()((set) => ({
  accessToken: null,    // 메모리에만 보관 — 새로고침 시 사라지고 cookie refresh로 복구(§8.2)
  user: null,
  bootstrapped: false,  // 최초 silent refresh 완료 여부 (§8.2 게이트)
  setSession: (accessToken, user) => set({ accessToken, user }),
  clear: () => set({ accessToken: null, user: null }),
  setBootstrapped: (v) => set({ bootstrapped: v }),
}));
// Refresh Token은 JS가 만지지 않는다 — 서버가 httpOnly·Secure·SameSite 쿠키로 관리.
// persist는 테마·로케일 같은 비민감 UI 선호 스토어에만 사용한다(아래 ⚠️).
```
> ⚠️ **토큰을 localStorage에 저장하지 않는다:** access/refresh 토큰을 `persist`로 localStorage에 두면 **XSS에 노출**된다(악성 스크립트가 읽음). 그래서 이 가이드는 **Refresh Token은 httpOnly·Secure·SameSite 쿠키**(JS에서 못 읽음)에 두고 서버가 갱신을 관리하며, **Access Token은 Zustand 메모리에만** 보관한다. 흐름: *웹 진입 → 쿠키의 Refresh Token으로 Access Token 재발급(§8.2) → 메모리에 저장 → 이후 API 호출*. 새로고침으로 메모리가 비면 silent refresh로 복구한다. 권한 모델 등 나머지 정책은 부록 참조.

**규칙**
- **객체/배열을 반환하는 selector는 `useShallow`로 감싼다.** v5는 `create()`의 두 번째 인자(equality fn)를 받지 않으므로, 매번 새 참조를 반환하면 불필요한 리렌더(심하면 무한 루프)가 난다.
  ```ts
  import { useShallow } from "zustand/shallow";
  const { a, b } = useStore(useShallow((s) => ({ a: s.a, b: s.b })));
  ```
- `partialize`로 **저장할 필드만** 추린다(파생/휘발/서버값 제외).
- v5는 **default export가 없다.** `import { create } from "zustand";`(named import).

> 💡 **모듈 싱글톤 vs Provider 패턴.** 위처럼 `export const useStore = create(...)`(모듈 싱글톤)는 **스토어 상태가 브라우저 소유이고 서버에서 그 상태를 렌더하지 않을 때** 안전하다 — 우리 레포처럼 인증 게이트 뒤에서 클라이언트 렌더되는 앱이 그렇다. 반대로 **서버가 요청별·사용자별 상태를 스토어에 주입해 렌더**한다면, 요청 간 상태 누수를 막기 위해 `createStore`(`zustand/vanilla`) + React Context + `useState(() => createStore(initState))` **Provider 패턴**으로 바꿔야 한다.

### 4.3 URL 상태 (공유·북마크 가능한 상태)
**새로고침·공유·뒤로가기로 복원돼야 하는 상태는 Zustand가 아니라 URL 쿼리스트링에 둔다.** 필터·페이지네이션·활성 탭·검색어·정렬이 대표적이다 — URL이 단일 출처가 되면 링크 공유·북마크·브라우저 히스토리가 공짜로 따라온다.
```tsx
"use client";
import { useSearchParams, usePathname, useRouter } from "next/navigation";

const params = useSearchParams();                 // 읽기 (readonly URLSearchParams)
const page = Number(params.get("page") ?? "1");
const router = useRouter(); const pathname = usePathname();
// 쓰기: 기존 파라미터 보존 + 히스토리 누적 없이 갱신
const next = new URLSearchParams(params); next.set("page", "2");
router.replace(`${pathname}?${next}`);
```
**규칙**
- **URL 상태를 Zustand/`useState`에 복제하지 않는다** — §4의 "두 번째 진실 공급원 금지"가 그대로 적용된다. URL 값은 TanStack Query **`queryKey`로 바로 흘려보낸다**(§4.1).
- `useSearchParams()`를 쓰는 클라이언트 컴포넌트는 **`<Suspense>`로 감싼다**(§8.3) — 안 그러면 상위 트리가 통째로 클라이언트 렌더로 폴백된다.
- 키 입력형 필터·검색어는 갱신을 **debounce**하고, 히스토리 오염을 막게 `push`가 아닌 **`replace`**를 쓴다.
- 타입 안전·파싱·동기화 보일러플레이트가 늘면 **`nuqs`**(`useQueryState`)로 옮긴다 — 파서·기본값·debounce를 선언적으로 처리한다.

---

## 5. 데이터 페칭 & 뮤테이션

### 5.1 읽기: 어디서 페칭하나
- **정적/요청당 1회 데이터** → async Server Component에서 직접 `fetch`/ORM 호출. 클라이언트 워터폴이 없고 시크릿이 노출되지 않는다.
- **라이브 데이터**(폴링, 포커스 시 갱신, 낙관적 업데이트, 뮤테이션 연동) → 클라이언트에서 **TanStack Query**.

> ⚠️ **Next.js 15에서 `fetch()`는 기본 캐시되지 않는다.** 영속 캐시가 필요하면 명시적으로 opt-in 한다:
> ```ts
> fetch(url, { cache: "force-cache" });                 // 지속 캐시
> fetch(url, { next: { revalidate: 60 } });             // 시간 기반 ISR
> fetch(url, { next: { tags: ["posts"] } });            // 태그 → revalidateTag("posts")
> ```
> - `{ revalidate, cache: "no-store" }`처럼 **충돌 옵션은 둘 다 무시**된다.
> - 라우트 전체를 동적으로 하려면 개별 `no-store`보다 `export const dynamic = "force-dynamic"`.
> - `fetch`가 아닌 ORM/DB 호출의 **요청 내 중복 제거**는 React `cache()`로 감싼다. 요청 **간** 영속 캐시는 별개이며 `unstable_cache`(태그·revalidate 지원)를 쓴다.

> 📌 **클라이언트 라우터 캐시(Next 15):** 동적 페이지 세그먼트는 기본 `staleTime: 0`(뒤로 가기 시 재요청), 정적 세그먼트는 300초. 바꾸려면 `next.config`의 `experimental.staleTimes`.

### 5.2 쓰기: 타입드 fetch + `useMutation`
우리 레포는 **별도 NestJS API**를 호출하므로 타입드 fetch + `useMutation` 패턴이 주력이다(§6). 교차 컴포넌트 뮤테이션 상태/낙관적 롤백/재시도가 필요할 때도 이 경로다.

> 📦 **Next 자체 백엔드**(별도 API 서버 없음)를 쓰면 폼 제출·표준 뮤테이션은 **Server Action**(`"use server"`)이 기본이 되고, 서버 렌더 시 스피너를 없애려면 **SSR 프리페치 + `HydrationBoundary`** 를 쓴다. 둘 다 보안·요청별 인스턴스 규칙이 있으니 → [`nextjs-scaleup-guide.md` §2·§3](./nextjs-scaleup-guide.md#2-서버에서-쓰기--server-action--react-19-폼-훅). 순수 클라이언트 렌더 앱은 프리페치 없이 `useQuery`로 충분하다.

### 5.3 스트리밍(SSE) — 진행 상태
장시간 작업의 진행률은 SSE 스트림을 직접 파싱한다(우리 레포 `streamJob`). 비정상 끊김 시 **폴링 폴백** + `AbortController` 정리(§9.3).

### 5.4 로딩·null 처리는 데이터를 소유한 페이지에서 (하위로 내리지 않는다)
**페칭을 소유한 페이지(컨테이너)** 가 로딩 상태와 null/빈 데이터 처리를 책임진다. 하위 컴포넌트는 **이미 해소된(non-null) 데이터**를 prop으로 받아 그리기만 하고, 로딩·null을 **다시 검사하지 않는다** — §3.2의 "얇은 페이지 → 잎 컴포넌트" 흐름의 연장이다.
```tsx
// ✅ 페이지: 로딩·null을 한곳에서 게이트하고, 해소된 데이터만 내린다
function PostDetailPage({ id }: { id: string }) {
  const { data, isPending } = usePostDetail(id);      // 데이터 소유 = 페이지
  if (isPending) return <Spinner />;                  // 로딩은 여기서 (isPending, §4.1)
  if (!data) return <EmptyState />;                   // null/빈 데이터도 여기서
  return <PostDetailView post={data} />;              // 하위는 non-null만 받음
}
// ✅ 하위: prop이 항상 채워져 있다고 가정 — 로딩·옵셔널 체이닝 불필요
function PostDetailView({ post }: { post: PostDetail }) {
  return <h1>{post.title}</h1>;                        // post?.title 아님
}
```
**규칙**
- 스피너/스켈레톤, `data == null`·빈 배열 분기는 **페칭을 소유한 페이지에 한 번만** 둔다. 하위 컴포넌트에서 `isPending`을 다시 구독하거나 `?.`로 null을 방어하지 않는다.
- 하위 컴포넌트의 데이터 prop은 **non-nullable**로 타이핑한다(`post: PostDetail`, `| null`/`?` 금지). 타입이 곧 "이 데이터는 이미 해소됐다"는 계약이 된다.
- 독립적인 비동기 영역이 여럿이면 페이지에서 각각 게이트하거나 §12의 `<Suspense>`로 병렬 스트리밍한다 — 로딩 책임을 하위로 떠넘기지 않는다.

> 📌 §9.7과 구분: §9.7은 **이미 로드된** 리스트 항목의 *값* 예외(형식 깨짐)를 항목 단위로 격리하는 규칙이고, 여기는 **페칭 자체의 로딩·null** 책임을 페이지에 두는 규칙이다. 둘은 층위가 다르다.

---

## 6. 타입 안전한 API 통신 (contracts) ⭐

FE/BE가 **같은 타입을 공유**하고, 모든 네트워크 호출은 **얇은 타입드 클라이언트**를 통과한다. 이것이 NestJS 가이드의 "인터페이스 분리"에 대응하는 프론트엔드의 경계 규약이다.

### 6.1 공유 contracts 패키지
응답·DTO·열거형 타입을 `packages/contracts`에 모아 FE/BE가 import한다.
```ts
// packages/contracts/src/pagination.ts
export interface Paginated<T> { items: T[]; total: number; page: number; pageSize: number; }
```
```ts
// 프론트에서
import type { PostDetail, Paginated, JobView } from "@lime-note/contracts";
```
**규칙**
- 응답 모양이 바뀌면 contracts에서 한 번 바꾸고 FE/BE가 동시에 타입 에러로 잡힌다.
- 런타임 검증이 필요한 입력 경계(폼·외부 입력)는 `zod` 스키마를 contracts에 두고 `z.infer<>`로 타입을 파생해 **검증과 타입이 한 출처**가 되게 한다.

### 6.2 중앙 API 클라이언트 (`lib/api.ts`)
컴포넌트가 `fetch`를 직접 부르지 않는다. **`fetch`는 응답에 제네릭 타입을 주지 못하고 axios도 쓰지 않으므로**, 타입드 응답을 위한 **얇은 제네릭 래퍼**를 둔다 — 제네릭 헬퍼로 **타입드 응답 + 일관된 에러 + 토큰 갱신**을 한곳에서 처리한다.
```ts
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(public status: number, public payload: unknown, message: string) {
    super(message);
    this.name = "ApiError";
    Object.setPrototypeOf(this, new.target.prototype);
  }
}

export async function apiGet<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const res = await apiFetch(path, { method: "GET", signal: options.signal }, options);
  if (!res.ok) throw await apiError(res, `GET ${path}`);
  return res.json() as Promise<T>;
}
// apiJson<T>(method, path, body), apiUpload<T>(path, form) 도 동일 패턴
```
**규칙**
- 호출부는 `apiGet<PostDetail>("/api/...")`처럼 **제네릭으로 응답 타입**을 받는다. `any` 금지.
- 401 → **단일 비행(single-flight) 토큰 갱신** 후 1회 재시도, 실패 시 로그인으로. 갱신 요청은 **`credentials: "include"`로 httpOnly refresh 쿠키를 자동 전송**하고, 받은 새 access token을 **메모리(authStore)에 set**한다. 동시 요청이 갱신을 중복 트리거하지 않게 `refreshPromise`를 공유한다.
  ```ts
  let refreshPromise: Promise<boolean> | null = null;
  export function refreshSession(): Promise<boolean> {
    if (!refreshPromise) refreshPromise = refreshSessionOnce().finally(() => { refreshPromise = null; });
    return refreshPromise;
  }
  // refreshSessionOnce(): fetch(`${API_BASE_URL}/api/v1/auth/refresh`, { method: "POST", credentials: "include" })
  //   → 성공 시 useAuthStore.getState().setSession(newAccessToken, user)
  ```
- 에러 메시지·로케일 헤더 주입을 클라이언트가 일관 처리한다(컴포넌트마다 재구현 금지).

### 6.3 네트워크 경계의 케이스 — 요청·응답 모두 snake_case (클라이언트 변환)
**wire(전송) JSON 키는 양방향 모두 snake_case**다. 반면 컴포넌트·훅·스토어·contracts 타입(§6.1)은 **전부 camelCase**로 유지한다 — JS/TS 관례를 깨지 않는다. 둘을 잇는 변환은 **중앙 API 클라이언트(`lib/api.ts`, §6.2) 한 곳에서만** 일어난다: 보낼 때 camelCase → snake_case, 받을 때 snake_case → camelCase. 백엔드도 같은 규약으로 받고 보낸다(백엔드 가이드 §8.3). DB 컬럼의 snake_case는 백엔드 ORM이 DB 레벨에서 따로 처리한다.

| 방향 | wire 키 케이스 |
|------|----------|
| **FE → BE** (요청 바디·쿼리) | **snake_case** |
| **BE → FE** (응답) | **snake_case** |
| 컴포넌트·훅·contracts 타입 (FE 내부) | **camelCase** |

**규칙**
- 변환은 **`lib/api.ts`에만** 둔다. 호출부(컴포넌트·훅)는 항상 camelCase 객체를 주고받고, snake_case를 직접 만들지 않는다.
  ```ts
  // apiJson: 보낼 때 camel→snake
  body: JSON.stringify(snakecaseKeys(payload, { deep: true })),
  // apiGet/apiJson: 받을 때 snake→camel
  return camelcaseKeys(await res.json(), { deep: true }) as T;
  ```
- contracts 타입(§6.1)은 camelCase 단일 출처를 유지한다. `apiGet<PostDetail>`도 camelCase 타입 그대로 받는다 — 변환이 클라이언트 안에서 끝나기 때문이다.
- **자유 키(dictionary) 페이로드 주의** — 사용자가 키를 정하는 맵은 deep 변환에서 제외한다(백엔드 §8.3과 동일 주의).

> 💡 **FormData는 snake_case 키로 직접 `append` 한다.** FormData는 평범한 객체가 아니라 자동 변환을 안 타므로, 필드명을 백엔드가 받는 wire 이름(snake_case)에 직접 맞춘다(서버 multipart 수신은 드묾 — 백엔드 §8.3·§1).
> ```ts
> const form = new FormData();
> form.append("display_name", name);    // ✅ snake_case — wire 필드명에 직접 맞춤
> form.append("avatar_file", file);
> await apiUpload<UploadResult>("/api/upload", form);
> ```

### 6.4 파일 업로드 — presigned URL이 기본

<!-- ADDED-BY-SKILL (2026-08-11): 기준 레포에 업로드 플로우가 아직 없어 원본 가이드에는 이 절이 없다.
     모순되는 코드가 없고 백엔드 가이드 §1과 짝이 맞아 베스트 프랙티스로 채웠다. 기준 레포가 실제로
     업로드를 구현하면 그 코드로 교체한다. -->

파일 바이트는 API 서버를 거치지 않는다. **① 업로드 URL 발급 → ② 스토리지로 직접 PUT → ③ 완료 통지** 3단계다.
```ts
// ① 발급 — 일반 API 호출 (인증 포함)
const { uploadUrl, fileKey } = await apiJson<PresignRes>("POST", "/api/v1/uploads/presign", {
  fileName: file.name, contentType: file.type,
});
// ② 스토리지(S3 등)로 직접 PUT — apiGet/apiJson을 쓰지 않는다
//    (presigned URL에 인증 헤더·credentials를 붙이면 서명 불일치/CORS 오류가 난다)
await fetch(uploadUrl, { method: "PUT", body: file, headers: { "Content-Type": file.type } });
// ③ 완료 통지 — 메타데이터만 서버로
await apiJson("POST", "/api/v1/uploads/complete", { fileKey });
```
`apiUpload`(multipart FormData, §6.3)는 서버가 바이트를 직접 받아야 하는 **예외**에서만 쓴다.

---

## 7. 환경변수 관리 ⭐

### 7.1 `NEXT_PUBLIC_`은 빌드 타임에 번들로 구워진다
`process.env.NEXT_PUBLIC_*`는 `next build` 시점에 **문자열 리터럴로 인라인**된다. 런타임 조회가 아니다.
```ts
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
```
**규칙**
- 브라우저에 보여도 되는 값만 `NEXT_PUBLIC_` 접두. **시크릿은 절대 `NEXT_PUBLIC_`에 넣지 않는다.**
- **동적 접근 금지** — `process.env[name]`이나 구조분해는 인라인 정적 분석을 깨서 브라우저에서 `undefined`가 된다. 항상 `process.env.NEXT_PUBLIC_X` 리터럴.
- ⚠️ **Docker 멀티 환경 주의:** `NEXT_PUBLIC_*`는 이미지 빌드 시점에 굳으므로 **한 이미지로 stage/prod를 다르게** 못 띄운다. 값이 바뀌면 web 이미지를 **재빌드**한다. (런타임 가변값이 필요하면 동적 렌더 Server Component에서 서버 `process.env`를 읽거나 런타임 주입 패턴을 쓴다.)

### 7.2 서버 시크릿은 `server-only`로 격리
- 시크릿을 읽는 모듈은 `import "server-only";`로 클라이언트 유입을 빌드 타임에 차단(§3.6).
- `.env*` 파일은 **프로젝트 루트**에 두고(`/src` 안은 무시됨), `.env*.local`은 `.gitignore`. `.env.example`만 커밋해 필요한 변수를 문서화한다.
- `NODE_ENV`에 커스텀 값(`staging`) 금지 — `development`/`production`/`test`만. 배포 티어는 별도 변수(`NEXT_PUBLIC_APP_ENV`)로.

> 📦 env가 `NEXT_PUBLIC_API_BASE_URL` 한 줌이면 위 `?? "http://localhost:8000"` 기본값으로 충분하다(베이스 레포). 서버 시크릿이 **여러 개**가 되어 부팅 시 누락을 즉시 실패시켜야 하면 `@t3-oss/env-nextjs` + zod 단일 검증 모듈을 도입한다 → [`nextjs-scaleup-guide.md` §4](./nextjs-scaleup-guide.md#4-환경변수-fail-fast-검증--t3-ossenv-nextjs). (변수 한 줌에 미리 깔지 않는다.)

---

## 8. SSR · 하이드레이션 안전성 ⭐

서버가 만든 HTML과 클라이언트 첫 렌더가 **달라지면** 하이드레이션 에러가 난다. 영속 상태(localStorage)·브라우저 전용 값이 주범이다.

### 8.1 Provider는 클라이언트, QueryClient는 마운트당 1회
```tsx
// lib/queryClient.tsx
"use client";
export function makeQueryClient() {
  return new QueryClient({ defaultOptions: { queries: { staleTime: 30_000 } } });
}
export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(() => makeQueryClient());   // 마운트당 1회 (요청 간 공유 금지)
  return (
    <I18nProvider>
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    </I18nProvider>
  );
}
```
```tsx
// app/layout.tsx — 루트 레이아웃에서 Providers로 감싼다
<body><Providers>{children}</Providers></body>
```

### 8.2 세션 부트스트랩 게이트 + 영속 상태 하이드레이션
**(1) 세션 부트스트랩.** access token은 메모리 전용(§4.2)이라 새로고침하면 비어 있다. 첫 렌더에서 곧장 "비로그인"으로 분기하지 말고, **쿠키의 refresh token으로 silent refresh**(§6.2)를 1회 시도하는 동안 로딩을 보여준다. 완료 플래그(`bootstrapped`)가 서기 전까지 보호 화면을 보류한다.
```tsx
// 진입 시 1회: 쿠키 → 메모리 access token 복구 (마운트 부트스트랩, §9.3 예외)
useEffect(() => {
  refreshSession().finally(() => useAuthStore.getState().setBootstrapped(true));
}, []);
// 소비 측 게이트
if (!bootstrapped) return null;                       // silent refresh 끝날 때까지 렌더 보류
return accessToken ? <>{children}</> : <LoginRedirect />;
```
**(2) 영속 상태 하이드레이션.** 테마·로케일 같은 **persist된 UI 선호 스토어**를 첫 렌더에 그대로 그리면 서버 HTML과 어긋난다. `hasHydrated` 플래그로 준비 전까지 스켈레톤/`null`을 보여준다.
```ts
onRehydrateStorage: () => (s) => s?.setHasHydrated(true),  // UI 선호 스토어
```
> 💡 대안으로 zustand persist의 **`skipHydration: true` + `useEffect`에서 `store.persist.rehydrate()`** 호출도 1급 해법이다. 어느 쪽이든 "첫 클라이언트 렌더 = 서버 HTML"을 보장하는 게 목적이다.

### 8.3 SSR 안전 규칙
- `localStorage`/`window`는 **`typeof window !== "undefined"`** 가드 뒤에서만 접근. persist `storage`는 서버에서 `noopStorage`로 대체(§4.2).
- 서버에서 알 수 없는 값(로케일·테마)으로 첫 렌더가 갈리면 해당 요소에 `suppressHydrationWarning`을 쓰거나, 인라인 부트스트랩 스크립트로 `<html lang>`을 먼저 세팅한다(우리 레포 루트 레이아웃).
- SSR/멀티 인스턴스에서 안정적인 DOM id가 필요하면 **`useId()`** (랜덤 id 금지).
- `useSearchParams()`를 쓰는 클라이언트 컴포넌트는 **`<Suspense>`로 감싼다** — 안 그러면 페이지 트리 상위 전체가 클라이언트 렌더로 폴백된다.

---

## 9. 컴포넌트 & 훅 컨벤션

### 9.1 props 타이핑 (React 19)
```tsx
interface PaginationProps {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
}
export function Pagination({ page, pageSize, total, onPageChange }: PaginationProps) { /* ... */ }
```
**규칙**
- props는 **명시적 `interface`/`type`** 으로. `React.FC`는 쓰지 않는다(암시적 children 등 안티패턴). children은 `children: React.ReactNode`로 명시.
- 상호배타 변형은 **판별 유니온**으로 모델링(`{ variant: "primary"; ... } | { variant: "danger"; ... }`).
- `as any`/`as unknown as T`로 타입 에러를 덮지 않는다. 모양 검증엔 **`satisfies`**, 변형엔 판별 유니온, 필요하면 명시적 제네릭.
- **React 19: `ref`는 일반 prop**으로 받는다 — 함수 컴포넌트에 `forwardRef`가 더는 필요 없다(향후 버전에서 deprecate 후 제거 예정).
  ```tsx
  function Input({ ref, ...props }: { ref?: React.Ref<HTMLInputElement> } & React.InputHTMLAttributes<HTMLInputElement>) {
    return <input ref={ref} {...props} />;
  }
  ```

### 9.2 커스텀 훅
재사용 로직·이펙트는 `hooks/useXxx.ts`로 추출한다(우리 레포 `useT`, `useJobStream`, `useUpload`).
```ts
// i18n/useT.ts — 안정 참조를 위해 useMemo
export function useT() {
  const uiLocale = useLocaleStore((s) => s.uiLocale);
  return useMemo(() => createTranslator(uiLocale), [uiLocale]);
}
```

### 9.3 이펙트 정리(cleanup)는 필수
타이머·구독·스트림·`AbortController`는 cleanup에서 반드시 해제한다. 리렌더로 이펙트가 재실행되지 않게 의존성을 정확히 적고, 비반응 값은 `ref`에 담는다.
```ts
useEffect(() => {
  const ctrl = new AbortController();
  streamJob(serverId, handlers, ctrl.signal).catch(/* 폴백 폴링 */);
  return () => { ctrl.abort(); /* 타이머 clear */ };   // 언마운트/재실행 시 정리
}, [localId, serverId, updateJob, qc]);
```

**규칙: 파생/동기화 이펙트를 만들지 않는다.**
- ❌ useEffect에서 **다른 상태를 구독해 그 변화로 또 다른 상태를 `set`** 하지 않는다(파생 상태 동기화 이펙트). 렌더 중 계산으로 충분하거나, 변경 원인이 이벤트면 그 핸들러에서 처리한다.
- ✅ 상태 변경은 **변경을 일으킨 이벤트 핸들러**(`onClick`/`onChange` 등)에서 정의한다.
```tsx
// ❌ count가 바뀔 때마다 doubled를 동기화하는 이펙트
useEffect(() => { setDoubled(count * 2); }, [count]);
// ✅ 렌더 중 파생 (이펙트 불필요)
const doubled = count * 2;
// ✅ 이벤트에서 직접 set
<button onClick={() => setCount((c) => c + 1)}>+1</button>
```
> 단, **마운트 시 1회 데이터 페치/부트스트랩**(§8.2의 silent refresh 등)처럼 외부와 동기화하는 이펙트는 정상 용법이다. 금지 대상은 "상태→상태"를 잇는 동기화 이펙트다.

### 9.4 메모이제이션은 측정 후에만
`React.memo`/`useMemo`/`useCallback`을 기본 코딩 스타일로 모든 곳에 붙이지 않는다. 인라인 객체·화살표 함수는 매 렌더 새 참조라 memo가 무력화되고, 복잡도만 는다. **프로파일링으로 "같은 props인데 자주·비싸게 리렌더"가 확인된 곳**에만 적용한다.
> 💡 React Compiler v1.0(안정)는 대부분의 수동 메모이제이션을 자동화한다. 도입하려면 별도 설치(`babel-plugin-react-compiler`)하고, 켠 뒤에는 수동 memo를 **중복 적용하지 말고 제거**한다.

### 9.5 과도한 추상화를 하지 않는다
- ❌ 포맷터·유틸 함수의 **참조처가 2곳 미만**이면 별도 함수로 빼지 않고 **사용처에 인라인**한다. 단일 호출 지점을 위한 헬퍼는 추상화 비용만 늘린다.
- ✅ **2곳 이상**에서 같은 로직을 쓰는 순간 `lib/`(또는 가까운 공용 위치)로 추출한다.

### 9.6 훅은 JSX를 반환하지 않는다 · render 함수를 남발하지 않는다
- ❌ **커스텀 훅(`useXxx`)은 JSX를 반환하지 않는다.** 훅은 로직·상태만 돌려주고, UI는 컴포넌트가 그린다.
- ❌ 클라이언트 컴포넌트에서 **`renderXxx()` 헬퍼를 남발하지 않는다.** 조건 분기·반복은 **JSX 안에서** 직접 처리한다(`{cond ? <A/> : <B/>}`, `{items.map(...)}`).
  - 이벤트 핸들러(`onClick`/`onBlur` 등)는 함수로 둔다. 그 외 "JSX를 만들어 반환하는 render 헬퍼를 JSX에서 호출"하는 패턴은 지양 — 분리가 필요하면 **별도 컴포넌트**로 뽑는다.

### 9.7 리스트 순환은 값 예외에 안전하게
JSX에서 객체 배열을 `map`으로 그릴 때, 특정 객체의 특정 값(boolean/number/string)이 없거나 형식이 어긋나 **렌더 중 예외**가 날 수 있으면, **JSX 인라인 `map`에서 가공하지 말고** — DRY를 다소 포기하더라도 — **항목을 별도 컴포넌트로 분리**해 그 레벨에서 검증·분기한다. 한 항목의 예외가 리스트 전체(상위 트리)를 깨뜨리지 않게 한다.
```tsx
// ❌ 인라인 map에서 값 가공 — 한 항목의 잘못된 값이 전체 렌더를 깨뜨림
<ul>{rows.map((r) => <li key={r.id}>{r.price.toFixed(2)}</li>)}</ul>
// ✅ 항목 컴포넌트로 분리 → 값 검증/분기를 컴포넌트 레벨에서
<ul>{rows.map((r) => <PriceRow key={r.id} row={r} />)}</ul>
function PriceRow({ row }: { row: Row }) {
  if (typeof row.price !== "number") return null;   // 값 예외를 항목 단위로 격리
  return <li>{row.price.toFixed(2)}</li>;
}
```

### 9.8 한 파일은 역할·책임으로 분리하고 500줄을 넘기지 않는다
한 페이지/컴포넌트 파일이 커지면 **역할과 책임 단위로 쪼갠다.** 한 파일은 **최대 500줄을 넘기지 않는다.** 분리 축은 §2.1 폴더 분류와 같다 — 표현(컴포넌트), 로직·상태(`hooks/useXxx.ts`, §9.2), 순수 계산(`lib/`).

**규칙**
- 500줄을 넘기면 ① 화면 조각을 **별도 컴포넌트**로(§9.6), ② 상태·이펙트를 **커스텀 훅**으로(§9.2), ③ 순수 계산을 **유틸**로 뺀다.
- 단, **줄 수를 맞추려고 단일 호출 헬퍼를 만들지 않는다.** 분리는 **책임 경계**를 따르며, 참조처가 2곳 미만인 추출은 §9.5대로 인라인을 유지한다 — 500줄은 "무조건 쪼개라"가 아니라 "한 파일에 책임이 너무 뭉쳤는지 보라"는 신호다.
- 페이지가 비대하면 대개 §5.4(데이터 소유·로딩/null은 페이지, 표현은 하위 컴포넌트)대로 나누는 것만으로 충분히 작아진다.

### 9.9 신뢰할 수 없는 HTML은 sanitize 후 렌더한다
React는 JSX의 `{값}`을 **자동 이스케이프**하지만, `dangerouslySetInnerHTML`(과 `javascript:` href 등 일부 sink)은 이 보호를 우회한다. 사용자·외부가 만든 HTML/마크다운을 그대로 주입하면 **저장형 XSS**가 된다.

**규칙**
- 가능하면 **원시 HTML을 주입하지 않는다.** 마크다운은 `react-markdown`처럼 **React 엘리먼트로 렌더**하는 경로를 쓴다(`dangerouslySetInnerHTML` 미사용 · 원시 HTML은 기본 이스케이프). 원시 HTML 허용이 꼭 필요하면 `rehype-raw` + **`rehype-sanitize`**를 파이프라인에 끼운다.
- `dangerouslySetInnerHTML`이 불가피하면 **sanitize한 결과만** 넘긴다 — **DOMPurify**(SSR도 거치면 `isomorphic-dompurify`).
  ```tsx
  import DOMPurify from "isomorphic-dompurify";
  <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(userHtml) }} />
  ```
- 무거운 파싱·sanitize는 **Server Component에서** 처리해 라이브러리를 클라이언트 번들에서 빼고(§14), 신뢰 가능한 HTML만 prop으로 내린다.
- 외부에서 받은 URL을 `href`/`src`에 꽂을 때 `javascript:`·`data:` 스킴을 거른다.

---

## 10. 스타일링 · 디자인 시스템 · i18n

### 10.1 스타일링: 세 가지 선택지
| 방식 | 적합 |
|------|------|
| **vanilla CSS + 디자인 토큰** (우리 레포) | 단일 디자인 시스템 CSS, 클래스 명명 규약 |
| **CSS Modules** | 컴포넌트 국소 스코프(클래스 충돌 방지) |
| **Tailwind CSS v4** | 유틸리티 우선 + `@theme` 토큰 |

**규칙**
- 전역 CSS/디자인 시스템은 **루트 레이아웃에서 한 번** import한다.
  ```tsx
  // app/layout.tsx
  import "@/styles/lime-note.css";
  ```
- CSS 청크 순서는 **JS import 순서**를 따른다. import 자동 정렬(ESLint/Prettier sort-imports)이 스타일 순서를 흐트러뜨려 prod에서만 나는 특이성 버그를 만들 수 있으니 전역 스타일 import는 한 진입점에 모은다.
- ⚠️ **런타임 주입형 CSS-in-JS(styled-components·emotion 등)는 Server Component와 비호환**이다. Server Component 스타일은 CSS Modules/Tailwind/vanilla CSS로 한다.
- 현재 레포는 **vanilla CSS + 디자인 토큰** 단일 시스템이다. **반응형이 본격화**(브레이크포인트·유틸 조합 증가)되어 vanilla CSS로 변형 관리가 버거워지면 **Tailwind v4를 1순위 전환 후보**로 본다(아래 💡).

> 💡 **Tailwind v4를 택하면:** CSS 우선 — `@import 'tailwindcss';` 한 줄, 설정은 `@theme {}` 블록(JS config 파일 불필요), PostCSS 플러그인은 `@tailwindcss/postcss`. 다크모드는 **`@custom-variant dark (...)`**(`@variant` 아님)로 정의한다. v4의 이점은 **빠른 빌드**이지 더 작은 번들이 아니다(오히려 커질 수 있음).

### 10.2 i18n: 타입 안전한 키
**규칙: 번역 키는 컴파일 타임에 검증되게 한다.** 잘못된 키가 빌드를 통과하면 안 된다.

우리 레포는 **경량 타입드 사전** 방식이다(라이브러리 없이):
```ts
// i18n/dictionary.ts — 키 타입은 ko 사전에서 파생, locale별 사전 + 폴백(en→key)
export function createTranslator(locale: Locale) {
  return function t(key: WebDictionaryKey, values?: TranslationValues): string {
    const dict = dictionaries[locale] ?? dictionaries.en;
    return interpolate(dict[key] ?? dictionaries.en[key] ?? key, values);
  };
}
```
```tsx
const t = useT();
<button aria-label={t("pagination.next")}>…</button>
```
**규칙**
- 키는 `WebDictionaryKey`처럼 **타입으로 제약**한다(오타·미번역 키 차단). locale별 키 정합성은 테스트로 검증한다(§16).
- locale은 Zustand persist로 보관하고, 변경 시 `<html lang>`을 동기화한다(`I18nProvider`).
- 본격적인 라우팅·SEO·ICU 메시지가 필요하면 **`next-intl`**(App Router 표준)으로 간다: Server Component는 `getTranslations()`, Client Component는 `useTranslations()` + `NextIntlClientProvider`, 정적 렌더가 필요하면 `setRequestLocale()`. App Router에는 **빌트인 i18n 라우팅이 없다**(`next.config`의 `i18n` 키는 Pages Router 전용).

---

## 11. 폼 & 접근성

### 11.1 폼: 단순하면 네이티브, 복잡하면 RHF + zod
- **단순 폼**: 제어 컴포넌트(`useState`) + 네이티브 제약 검증 + 작은 헬퍼(우리 레포 `lib/form.ts`).
- **복잡 폼**(다단계·동적 필드): `react-hook-form` + `@hookform/resolvers/zod`. 비제어(`register`)로 키 입력당 리렌더를 피하고, 제어(`Controller`)는 서드파티 UI에만. zod 스키마는 `z.infer<>`로 타입을 파생해 **클라이언트·서버 검증을 한 스키마**로 공유한다. JS 검증을 쓰면 `<form noValidate>`로 브라우저 기본 검증을 끄고 ARIA 피드백을 직접 책임진다.

### 11.2 IME(한국어/일본어/중국어) 입력 보호 — 필수

**불변식은 하나, 수단은 둘이다.** 조합 중 Enter로 글자를 확정할 때 그 Enter가 확인 동작까지
실행해버리는 버그를 막는다. 지켜야 할 것은 "텍스트 입력의 **모든** Enter-to-confirm이
**`e.nativeEvent.isComposing`** 에서 빠져나온다"이고, 폼 제출은 그 중 한 경우일 뿐이다.

**(1) 입력이 `<form>` 안에 있을 때** — 폼의 `onKeyDown`에 헬퍼를 물린다:
```ts
export function requestSubmitOnEnter(e: KeyboardEvent<HTMLFormElement>, disabled = false) {
  if (disabled || e.key !== "Enter" || e.shiftKey || e.altKey) return;
  if (e.nativeEvent.isComposing) return;   // ← IME 조합 중이면 제출 안 함
  // ...
}
```

**(2) `<form>`이 없고 Enter가 핸들러를 직접 호출할 때** — 모달 저장, 인라인 제목 편집, 일괄 치환
필드처럼 실제로 더 흔한 경우다. 위 헬퍼는 **쓸 수 없다**: 시그니처가
`KeyboardEvent<HTMLFormElement>`이고 `requestSubmit()`을 호출하므로 제출할 폼이 필요하다.
핸들러 **첫 줄**에서 직접 가드한다:
```tsx
<input
  onKeyDown={(e) => {
    if (e.nativeEvent.isComposing) return;   // ← 반드시 key 검사보다 먼저
    if (e.key === "Enter") void handleConfirm();
  }}
/>
```

> **헬퍼를 쓰려고 `<form>`으로 감싸지 마라.** 이 경우엔 인라인 가드가 정답이다.
> 반대로 `role="button"` 요소의 `e.key === " "`(스페이스 활성화)는 텍스트 입력이 아니므로
> 가드가 필요 없다.
>
> 리뷰·감사에서의 판정 기준은 **"가드가 없다"** 이지 **"헬퍼를 안 썼다"** 가 아니다. 후자로
> 규칙을 적으면 (2)에 해당하는 호출부에는 따를 수 있는 답이 없고, 지킬 수 없는 규칙은 무시되면서
> 옆에 있는 규칙들까지 같이 무시된다.

### 11.3 접근성 규칙
- 모든 입력은 `<label htmlFor>`와 연결하고, 중복 렌더에서 충돌 없는 id는 **`useId()`** 로 만든다.
- 에러는 `aria-describedby`로 입력과 연결하고 에러 시 `aria-invalid="true"`. (에러 없으면 `aria-invalid`는 생략한다.)
- 에러 알림은 **`role="alert"`**(즉시 안내), 성공/상태 메시지는 **`aria-live="polite"`** 또는 `role="status"`.
- 색만으로 정보를 전달하지 않는다 — 텍스트 에러 메시지를 항상 동반.
- 라디오/체크박스 묶음은 `<fieldset>` + `<legend>`.
- 포커스 표시를 없애지 않는다 — `outline: none`만 두지 말고 **`:focus-visible`** 스타일을 제공한다(WCAG 2.1 SC 2.4.7 Focus Visible, AA).
- 버튼/제어에는 의미 있는 `aria-label`·`aria-current`를, 장식 요소에는 `aria-hidden`을 단다(우리 레포 `Pagination`).

---

## 12. 에러 처리 & 로딩 UX

App Router의 특수 파일로 에러·로딩 상태를 **세그먼트 단위**로 처리한다.

| 파일 | 역할 | 주의 |
|------|------|------|
| `loading.tsx` | 세그먼트 Suspense 폴백 | `layout.tsx`는 감싸지 못함 |
| `error.tsx` | 세그먼트 에러 경계 | **`"use client"` 필수**, `reset()` 제공 |
| `global-error.tsx` | 루트 레이아웃 에러 | **자체 `<html>`/`<body>` 필요** |
| `not-found.tsx` | 404 UI | 서버에서 `notFound()` 호출로 트리거 |

```tsx
// error.tsx — 세그먼트 에러 경계
"use client";
export default function Error({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => { console.error("[digest]", error.digest); }, [error]);  // prod 메시지는 일반화됨
  return <button onClick={() => reset()}>다시 시도</button>;
}
```
**규칙**
- `error.tsx`는 **같은 세그먼트의 `layout.tsx` 에러를 못 잡는다**(트리에서 layout 아래에 있음). 레이아웃 에러는 상위 세그먼트의 `error.tsx` 또는 `global-error.tsx`가 받는다.
- **prod에서 Server Component 에러 메시지는 일반화**되어 클라이언트로 간다. 추적은 **`error.digest`**(서버 로그와 매칭되는 해시)를 로깅한다. `error.message`에 실제 원인이 있다고 가정하지 않는다.
- **예상된 에러**(검증 실패·404)는 에러 경계로 던지지 말고, 폼 검증은 `useActionState`로 인라인 반환, 없는 리소스는 `notFound()`로 분리한다. `throw`는 **예상 못한 실패**에만.
- 독립적인 비동기 영역은 각자 **`<Suspense fallback>`** 으로 감싸 병렬 스트리밍한다. 한 페이지를 하나의 큰 Suspense로 감싸면 가장 느린 페칭이 전체를 막는다.
- 클라이언트 fetch에는 **타입드 `ApiError`**(HTTP status 포함, §6.2)를 써서 401(로그인 이동) vs 500(재시도 UI)을 `instanceof`로 구분한다.

> 📌 **`reset()`의 한계:** `error.tsx`의 `reset()`은 **에러 상태만 클리어**하고 서버 데이터를 다시 받아오지는 않는다 — 데이터 페칭 실패라면 재시도해도 같은 에러가 날 수 있다. 이때는 `router.refresh()`나 페이지 재요청을 함께 쓴다. (Next 16 계열에서 서버 데이터까지 재요청하는 전용 API가 논의·도입되는 흐름이 있으니, 채택 전 해당 버전의 공식 문서로 API 이름과 안정화 여부를 확인한다.)

---

## 13. 메타데이터 · SEO

App Router는 Pages Router의 `<Head>`/`next/head`를 **Metadata API**로 대체한다. `<title>`·OG·canonical·아이콘·사이트맵을 **export + 파일 규약**으로 선언하면 서버에서 `<head>`가 생성된다. (`next/head`는 App Router에서 동작하지 않는다.)

### 13.1 정적 메타데이터 (우리 레포)
```tsx
// app/layout.tsx — 정적 metadata (Server Component에서만)
import type { Metadata } from "next";
export const metadata: Metadata = {
  metadataBase: new URL("https://example.com"),                 // 상대 OG/canonical URL 해석 기준 (없으면 빌드 경고)
  title: { default: "Lime Note", template: "%s · Lime Note" },  // 자식 page의 title을 템플릿에 끼움
  description: "…",
};
```

### 13.2 viewport/themeColor는 별도 export
`viewport`·`themeColor`·`colorScheme`은 **`metadata`에서 분리**됐다(Next 14+). `metadata` 안에 두면 deprecated 경고가 난다.
```tsx
import type { Viewport } from "next";
export const viewport: Viewport = { themeColor: "#0e3a3a", width: "device-width", initialScale: 1 };
```

**규칙**
- **`metadata`는 Server Component 전용**이다. `"use client"` 파일에서 export하면 무시되므로, metadata는 **서버 부모(layout/page)** 로 끌어올린다.
- `metadataBase`를 루트 레이아웃에 **한 번** 설정한다 — 상대 OG 이미지 URL이 절대 URL로 해석되고 경고가 사라진다.
- `viewport`/`themeColor`는 **`viewport` export**로 분리한다(§13.2). `metadata`에 넣지 않는다.

> 📦 우리 레포는 루트 `layout.tsx`에 **정적 `metadata`만** 둔다(순수 클라이언트 렌더). SEO가 중요한 **공개 페이지**(블로그·상세)가 생기면 그 라우트에만 동적 `generateMetadata` + 파일 기반 OG/sitemap/robots를 도입한다 → [`nextjs-scaleup-guide.md` §5](./nextjs-scaleup-guide.md#5-동적-메타데이터--파일-기반-seo).

---

## 14. 성능

**규칙**
- **이미지는 `next/image`** + 명시적 `width`/`height`(또는 `fill` + `sizes`)로 CLS를 막는다. LCP 이미지 **한 장에만 `priority`**. 원격 호스트는 `next.config`의 `remotePatterns`로 허용(`domains`는 deprecated).
- **폰트는 `next/font`** (Google/local)로 빌드 타임 셀프호스팅 → 서드파티 요청 제거, `font-display: swap` 자동, 레이아웃 시프트 제거. (CDN `<link>`/`@import`는 차선 — 변수폰트라 자체호스팅이 까다로운 경우의 트레이드오프로만.)
- **무거운 클라이언트 위젯**(에디터·차트·모달)은 `next/dynamic`으로 분할. `ssr: false`는 **클라이언트 컴포넌트 파일에서만** 가능(Server Component에서 쓰면 빌드 에러).
- **무거운 데이터→UI 변환**(마크다운 파싱·신택스 하이라이트)은 Server Component에서 처리해 라이브러리를 클라이언트 번들에서 뺀다.
- **`"use client"` 경계를 잎에 유지**(§3)하는 것이 가장 큰 번들 절감이다.
- 번들 분석을 정기적으로(`@next/bundle-analyzer`(webpack)). 익스포트가 많은 아이콘/유틸 라이브러리는 `next.config`의 **`experimental.optimizePackageImports`** 에 등록(`lucide-react`·`date-fns` 등 다수는 기본 최적화됨).

---

## 15. 빌드 · 설정 · 모노레포

### 15.1 `next.config.mjs`
```js
/** @type {import('next').NextConfig} */
const nextConfig = { reactStrictMode: true };
export default nextConfig;
```
> `reactStrictMode: true`로 이펙트 이중 호출 등 잠재 버그를 개발 단계에서 드러낸다. (Next 15부터 `next.config.ts`도 1급 지원 — env 검증 모듈을 타입 안전하게 import할 수 있다.)

### 15.2 `tsconfig.json` (App Router 표준)
```jsonc
{
  "extends": "../../tsconfig.base.json",   // strict: true 등은 루트 base에서 상속
  "compilerOptions": {
    "module": "esnext",
    "moduleResolution": "bundler",          // 번들러 해석 모델 (node 아님)
    "jsx": "preserve",
    "lib": ["DOM", "DOM.Iterable", "ES2022"],
    "noEmit": true,
    "allowJs": true,
    "incremental": true,
    "isolatedModules": true,
    "plugins": [{ "name": "next" }],        // 잘못된 use client/세그먼트 설정을 에디터에서 경고
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["next-env.d.ts", "src/**/*", ".next/types/**/*.ts"]
}
```
**규칙**
- 신규 프로젝트는 **`strict: true`** (base에서 상속). `moduleResolution: "bundler"` + `isolatedModules`가 App Router 표준.
- **`next-env.d.ts`는 직접 수정·커밋하지 않는다**(자동 생성·덮어쓰기, `.gitignore`). 전역 타입은 별도 `global.d.ts`에 두고 `include`에 추가.
- 라우트 href를 컴파일 타임 검증하려면 `typedRoutes`를 켠다 — **Next 15.0~15.4는 `experimental.typedRoutes`**, 15.5+에서 최상위 `typedRoutes`로 승격됐다(버전 확인).

### 15.3 모노레포 (pnpm + Turborepo)
```
apps/web        # 이 가이드 (Next.js)
apps/api        # NestJS (NESTJS_CONVENTION_GUIDE.md)
packages/contracts  # 공유 타입 (§6.1)
```
**규칙**
- 공유 타입은 `packages/contracts`(`workspace:*`)로 참조. FE/BE 중복 정의 금지.
- 타임존·베이스 이미지·DB 이미지 버전 고정 등 빌드/배포 컨벤션은 백엔드 가이드 §10을 공유한다.

### 15.4 린팅 & 포매팅
- **ESLint:** App Router는 `eslint-config-next`(`next lint`)를 기본으로 — Core Web Vitals 규칙 + React Hooks 규칙을 포함한다. Next 15는 flat config(`eslint.config.mjs`)를 지원하며, `next lint`는 향후 제거 방향이라 `eslint` CLI 직접 호출로 이전하는 흐름이다(버전 확인).
- **import 순서:** §10.1의 경고대로 자동 import 정렬이 전역 CSS import 순서를 흐트러뜨릴 수 있다. 정렬 규칙을 쓰면 **전역 스타일 import는 한 진입점(루트 레이아웃)에 모아** 정렬 영향에서 분리한다.
- **포매팅:** Prettier 또는 Biome 중 하나를 택해 **포매팅과 린팅 책임을 분리**한다(ESLint=코드 품질, 포매터=스타일). 모노레포는 루트에 설정 1개 + `turbo run lint`로 캐시(§15.3).
- **타입 게이트:** `tsc --noEmit`(또는 `next build`)을 CI에서 린트와 함께 돌려 타입 에러를 머지 전에 막는다.

---

## 16. 테스트 컨벤션

**스택: Vitest (`environment: "node"`).** 테스트는 대상 옆에 콜로케이션(`Foo.test.ts`)한다. **`.test.tsx`(컴포넌트·페이지 렌더)는 금지** — mock이 많아지면 가짜 자신감만 주고 유지비만 든다.

```ts
// vitest.config.ts
export default defineConfig({
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  test: {
    globals: true,
    environment: "node",
    setupFiles: ["./vitest.setup.ts"],
    include: ["src/**/*.test.ts"],
  },
});
```

**무엇을 테스트하는가**
- **`lib/`** — 순수 함수·API 클라이언트 경계(`api.ts`, `caseConvert`, `billingErrors` 등)
- **`store/`** — Zustand 상태 전이
- **`i18n/`** — 사전 키 parity·로케일 해석
- **`styles/`** — CSS 토큰·레이아웃 **계약**(파일 읽기 + 정규식, DOM 렌더 없음)

**무엇을 테스트하지 않는가**
- React 컴포넌트·페이지·레이아웃 렌더 (`@testing-library/react`, jsdom **사용 금지**)
- “버튼 role 있는지”·카피 `getByText` 같은 UI 스모크

**UI·플로우 검증**은 **Playwright E2E**(또는 sandbox 수동 QA)로 한다. async Server Component도 E2E 대상.

**기타 규칙**
- 타이머: `vi.useFakeTimers()` ↔ `vi.useRealTimers()`를 `beforeEach`/`afterEach`로 짝지어 정리. 프로미스 스케줄 시 `vi.advanceTimersByTimeAsync()`.
- HTTP·모듈 mock: `vi.mock()` + 필요 시 `vi.hoisted()`.
- a11y: §11 수동 점검 + E2E. RTL/axe 단위 테스트로 대체하지 않는다.

---

## 17. 신규 프로젝트 셋업 체크리스트

새 프로젝트에 이 컨벤션을 적용할 때 순서:

- [ ] **의존성 설치** — §1의 최소 묶음 + 성격별 추가
- [ ] **tsconfig** — `strict: true`, `moduleResolution: bundler`, `isolatedModules`, next 플러그인, `@/*` 별칭 (§15.2)
- [ ] **app 구조 + 라우트 그룹** — `(auth)`/`(app)` 셸 분리, 루트 레이아웃 1개, 레이아웃 세션 게이트, 동적 세그먼트(`[id]`/`[...slug]`)·필요 시 병렬/인터셉팅 라우트 (§2.2·§2.5·§2.6)
- [ ] **Providers** — `"use client"` 래퍼, `useState(() => makeQueryClient())`, I18n/Query 묶기 (§8.1)
- [ ] **상태 이원화** — 서버=TanStack Query, 클라이언트=Zustand, **공유·북마크 상태=URL**(`useSearchParams`/`nuqs`). 키 규약·invalidate 규칙 (§4·§4.3)
- [ ] **세션 부트스트랩 + 하이드레이션 게이트** — 진입 시 silent refresh(쿠키→메모리 Access), UI 선호 스토어 persist + `hasHydrated`(또는 `skipHydration`), `typeof window` 가드 (§8)
- [ ] **contracts 패키지 + API 클라이언트** — 공유 타입, `apiGet<T>`/`ApiError`/`credentials:"include"` single-flight refresh (§6) · API 본문 양방향 snake_case(클라이언트 경계 변환), contracts 타입은 camelCase (§6.3)
- [ ] **환경변수** — `NEXT_PUBLIC_` 빌드타임 인라인 이해, `server-only` 격리, `.env.example` (§7) · 시크릿 다수면 fail-fast 검증 (SCALEUP §4)
- [ ] **에러·로딩 특수 파일** — `error.tsx`(`"use client"`)/`global-error`/`not-found`/`loading` + Suspense 입도 (§12) · 로딩·null은 데이터 소유 페이지에서 게이트, 하위는 non-null prop (§5.4)
- [ ] **메타데이터 · SEO** — 루트 정적 `metadata`+`metadataBase`+`viewport` (§13) · 공개 SEO 페이지면 `generateMetadata`/`sitemap`/OG (SCALEUP §5)
- [ ] **스타일링 + i18n** — 전역 CSS 루트 1회 import, 타입 안전 번역 키 (§10)
- [ ] **폼 & 접근성** — IME `isComposing` 가드, `useId` 라벨, `role="alert"`, `:focus-visible` (§11)
- [ ] **컴포넌트·훅 규칙** — 훅 JSX 미반환, render 헬퍼 남발 금지(JSX 분기), 리스트 항목 컴포넌트화, 2곳 미만 유틸 인라인, 파생 상태 동기화 이펙트 금지, 파일 500줄·책임 분리, 신뢰 못 할 HTML sanitize (§9.3·§9.5~§9.9)
- [ ] **성능 기본기** — `next/image`(priority/sizes), `next/font`, 잎 단위 `"use client"` (§14)
- [ ] **린팅·포매팅** — `eslint-config-next`, import-order, Prettier/Biome, CI `tsc --noEmit` 게이트 (§15.4)
- [ ] **테스트 셋업** — vitest(node), `*.test.ts` 콜로케이션, lib/store/i18n/styles 계약, UI 렌더 테스트 없음, E2E는 Playwright (§16)
- [ ] **모노레포 배선** — pnpm workspace + Turborepo, `packages/contracts` 참조 (§15.3)

---

## 부록: 의도적으로 제외한 것

이 가이드는 **재사용 가능한 뼈대**만 다룬다. 아래는 프로젝트마다 정책이 달라 별도 설계가 필요하다.
- 인증/인가 정책 중 **권한 모델**(역할·스코프) — 토큰 *저장 위치*(쿠키 Refresh + 메모리 Access)와 *갱신 형태*는 §4.2·§6·§8.2에서 본문 채택
- 디자인 시스템의 실제 토큰·컴포넌트 라이브러리 (색·타이포·간격 값)
- 분석/추적(Analytics)·에러 리포팅 SDK 연동
- 본격 i18n 라우팅·번역 운영 워크플로우 (라이브러리 선택 가이드만 §10)
- E2E 테스트 시나리오·CI 파이프라인 세부 (전략만 §16)
- 백엔드 계약·배포 인프라 — `NESTJS_CONVENTION_GUIDE.md` (해당 레포 참조 — 이 스킬에는 미포함) 참고
