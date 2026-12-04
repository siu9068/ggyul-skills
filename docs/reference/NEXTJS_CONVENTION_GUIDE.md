# Next.js Convention Guide

Next.js(App Router) · TypeScript · React 프론트엔드 **구조·설정·렌더링 컨벤션**이다.
구체적인 비즈니스 화면이나 디자인 토큰 자체는 제외하고 재사용 가능한 **뼈대**만 담는다. 다만 *범용 만능 가이드는 아니다* — 아래 **기준 아키텍처**를 전제로 한 컨벤션이며, 전제가 다른 프로젝트(SSR·쿠키 세션·Next 자체 백엔드)는 해당 섹션을 **Part B**로 대체한다.

> 적용 대상: **Next.js 16 (App Router) + React 19.2 + TypeScript(strict)** 기반 프론트엔드  
> 런타임: **Node.js ≥ 20.9** (Next 16 최소 요구). 기본 번들러는 **Turbopack** (`next dev` / `next build`).
> 기준 아키텍처: **별도 API 서버 + 클라이언트 페칭(SSR 프리페치 없음) + 클라이언트 소유 세션(토큰)**. 이 전제가 §2.5(가드)·§5(페칭)·§6(API 클라이언트)의 선택을 좌우한다 — 쿠키 세션·SSR·Next 자체 백엔드 모델은 [Part B](#part-b--조건부-확장)로 분리.
> 데이터/상태: **TanStack Query v5(서버 상태) + Zustand v5(클라이언트 상태)** + 공유 **contracts 패키지**  
> UI: **Tailwind CSS v4 + shadcn/ui** — 전부 `atomics/` 아래 (`ui` + `components`)   
> 핵심 철학: **Server-first 렌더링** + **상태 이원화(서버/클라이언트)** + **타입 안전 경계** + **하이드레이션 안전성** + **fail-fast 설정**

> 자매편 — 백엔드는 [`NESTJS_CONVENTION_GUIDE.md`](./NESTJS_CONVENTION_GUIDE.md)를 따른다. 이 가이드의 예시는 동일 모노레포의 `apps/web`(Next.js)에서 가져왔고, 백엔드 가이드는 `apps/api`(NestJS)에서 가져왔다.

> 📦 **이 문서는 Next를 고른 뒤**, 기준 레포(순수 클라이언트 렌더 + 별도 API)가 쓰는 컨벤션만 담는다.  
> **프레임워크 선택(하우스):**  
> - **순수 SPA** (앞으로도 SSR·SEO HTML·서버 기능 없음) → **Vite + React** — 이 문서 적용 대상 아님  
> - **SPA인데** 나중에 SSR / SEO / `proxy`·Server Action 등 서버 기능 가능성 → **Next.js** — 이 문서  
> Next 안에서 SPA식 데이터 vs SSR은 [`§B10`](#b10-렌더링-모델--spa--ssr). `proxy.ts`·Server Action·SSR 프리페치·env fail-fast·동적 SEO·`features/`·Cache Components·`next-intl` 등은 필요할 때만 Part B에서 가져온다.


> ### ⚡ 5분 Quick Start
> 1. `pnpm create next-app@latest` → App Router · TypeScript · `src/` · **Tailwind** 선택
> 2. `tsconfig`에 `@/*` 별칭 + `strict`(§2.4, §15.2) · `pnpm dlx shadcn@latest init`(§10.1)
> 3. `(auth)`/`(app)` 라우트 그룹 + 루트 레이아웃 1개(§2.2), `"use client"` `Providers` 래퍼(§8.1)
> 4. 상태 이원화 — 서버=TanStack Query / 클라=Zustand(§4), `api/api-client.ts`의 `apiClient` 싱글톤(§6)
> 5. **Tailwind v4 + shadcn/ui** init(§10.1) → `error`/`loading`/`not-found`(§12) + `NEXT_PUBLIC`(§7) + 정적 `metadata`(§13)
>
> 전체 적용 순서는 **§17 셋업 체크리스트** 참고.

---

## 목차

### Part A — 베이스 컨벤션 (무조건 적용)

1. [기술 스택 & 핵심 의존성](#1-기술-스택--핵심-의존성)
2. [디렉토리 & 네이밍 컨벤션](#2-디렉토리--네이밍-컨벤션-) ⭐
3. [Server / Client Component 경계](#3-server--client-component-경계-) ⭐
4. [상태 관리: 서버 상태 vs 클라이언트 상태](#4-상태-관리-서버-상태-vs-클라이언트-상태-) ⭐
5. [데이터 페칭 & 뮤테이션](#5-데이터-페칭--뮤테이션)
6. [타입 안전한 API 통신 (contracts)](#6-타입-안전한-api-통신-contracts-) ⭐
7. [환경변수 관리](#7-환경변수-관리-) ⭐
8. [하이드레이션 안전성](#8-하이드레이션-안전성-서버-html--첫-클라-렌더-) ⭐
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

### Part B — 조건부 확장 (기본 꺼짐 · `도입 시점` 게이트 통과 시에만)

- [B1. 라우팅 레벨 가드 — `proxy.ts`](#b1-라우팅-레벨-가드--proxyts) — 쿠키 세션 / SSR 보호 라우트
- [B2. 서버에서 쓰기 — Server Action + React 19 폼 훅](#b2-서버에서-쓰기--server-action--react-19-폼-훅) — Next 자체 백엔드
- [B3. SSR 프리페치 — `HydrationBoundary`](#b3-ssr-프리페치--hydrationboundary) — 첫 HTML에 데이터
- [B4. 환경변수 fail-fast 검증 — `@t3-oss/env-nextjs`](#b4-환경변수-fail-fast-검증--t3-ossenv-nextjs) — 서버 시크릿 다수
- [B5. 동적 메타데이터 · 파일 기반 SEO](#b5-동적-메타데이터--파일-기반-seo) — 공개 SEO 페이지
- [B6. `queryOptions()` 팩토리](#b6-queryoptions-팩토리) — prefetch/invalidate가 키 공유
- [B7. 폴더 구조 스케일링 — 타입 기반에서 기능 기반으로](#b7-폴더-구조-스케일링--타입-기반에서-기능-기반으로) — 도메인 십수 개
- [B8. Cache Components (`"use cache"`)](#b8-cache-components-use-cache) — 서버 캐시 단위 필요
- [B9. 로케일 라우팅 i18n — `next-intl`](#b9-로케일-라우팅-i18n--next-intl) — URL/SEO/ICU i18n
- [B10. 렌더링 모델 — SPA · SSR](#b10-렌더링-모델--spa--ssr) — 라우트별 렌더 모드 고정

---

# Part A — 베이스 컨벤션

## 1. 기술 스택 & 핵심 의존성

| 영역 | 선택 | 이유 |
|------|------|------|
| Framework | **Next.js 16 (App Router)** | RSC · 스트리밍 · Turbopack 기본 · 파일 기반 라우팅 |
| UI | **React 19.2** | Server Components, `use()`, Actions, `ref` as prop, `useEffectEvent` |
| 언어 | **TypeScript 5.5+ (strict)** | 타입 안전성 — 신규 프로젝트는 처음부터 `strict: true` |
| 스타일 · 컴포넌트 | **Tailwind CSS v4 + shadcn/ui** | `atomics/ui`(shadcn) + `atomics/components`(공용 조합) |
| 서버 상태 | **@tanstack/react-query v5** | 캐싱·재검증·백그라운드 refetch·뮤테이션 |
| 클라이언트 상태 | **zustand v5** | 가벼운 전역 UI/세션 상태 |
| 타입 공유 | **contracts 패키지** (`zod` + TS) | FE/BE 응답·DTO 타입을 한 곳에서 공유 |
| 테스트 | **vitest** (API·훅·폼 객체) | UI 렌더 없음. request/response zod 검증 필수(§16) |
| 패키지/모노레포 | **pnpm + Turborepo** | workspace 의존성, 캐시된 빌드 |

**복사해 올 최소 의존성 묶음**
```
next react react-dom
@tanstack/react-query zustand zod
tailwindcss @tailwindcss/postcss
class-variance-authority clsx tailwind-merge lucide-react   # shadcn/ui 런타임 동반
typescript @types/react @types/react-dom
```
```
# 초기화 (의존성·globals·components.json·helper/utils는 CLI가 맞춤)
pnpm dlx shadcn@latest init
# 이후 프리미티브는 필요할 때만 추가
pnpm dlx shadcn@latest add button input label dialog
```
```
# devDependencies (테스트 — UI 렌더 테스트 없음, §16)
vitest
@svgr/webpack                     # SVG → 컴포넌트 (Turbopack rules, §2.7·§15.1)
```
```
# 아래는 기준 스택에 넣지 않는다 (UI 테스트 제외)
# @testing-library/react @testing-library/jest-dom @testing-library/user-event
# vitest-axe jsdom @vitejs/plugin-react  — 컴포넌트 렌더/a11y 단언용
```

**프로젝트 성격에 따라 추가 (각 섹션 참고)** — 최소 묶음과 **역할이 겹치지 않게** 고른다.
```
# --- 필요할 때만. 같은 줄끼리·주석의 "또는"은 동시 설치 금지 ---

@t3-oss/env-nextjs                  # §B4. 시크릿이 많을 때. zod는 이미 최소 묶음 —
                                    #   env 한 줌이면 env.ts에서 z.object().parse로 충분(라이브러리 불필요)

next-intl                         # §B9. locale URL·SEO·ICU가 필요할 때. 베이스 §10.3과 병행 금지

react-hook-form @hookform/resolvers # §11. **예외만.** 하우스는 네이티브+zod. shadcn <Form>도 쓰지 않음(RHF 전제)

nuqs                              # §4.3. searchParams 파서·동기화 보일러플레이트가 늘 때.
                                    #   쿼리 1~2개면 useSearchParams + 얇은 헬퍼로 충분

# XSS/콘텐츠 렌더 — MD가 필요할 때만
streamdown                        # §9.9. MD → React. Tailwind v4면 globals에 @source 필수 · shadcn 토큰 공유

next-themes                       # §10.1. 다크 토글·FOUC 방지. Tailwind `.dark`만으로는 토글/SSR 부족.
                                    #   토글 없는 고정 테마면 불필요(직접 class로 충분)
```

> ⚠️ **중복·과잉으로 보이기 쉬운 쌍**
> - `zod` ↔ `@t3-oss/env-nextjs`: zod는 **스키마**, t3-env는 **env 래퍼**. env가 단순하면 래퍼 생략.
> - **폼:** 네이티브 + zod ↔ RHF/`@hookform/resolvers` ↔ shadcn `<Form>` — **한 스택만.** 하우스는 네이티브+zod. RHF를 끌면 shadcn Form까지 같이 커진다(§11).
> - `useSearchParams` ↔ `nuqs`: 대체재. 기본은 Next API, 복잡도↑일 때만 nuqs.
> - 영문 키 `useTranslations` ↔ `next-intl`: 대체재. 동시 사용 금지 (베이스 §10.3 · 승격 §B9).
> - 콘텐츠 렌더: **`streamdown`만** (MD). `react-markdown` / `rehype-sanitize` / `isomorphic-dompurify` / `dangerouslySetInnerHTML` 하우스는 쓰지 않음 (§9.9).

> 💡 이 가이드는 **App Router**만 다룬다. `pages/`(Pages Router)의 `getServerSideProps`/`getStaticProps`/`_app.tsx`/`pages/api`는 모두 App Router의 Server Component·Server Action·Route Handler로 대체됐다. Pages Router 기반 조언은 이 문서에 적용되지 않는다.

---

## 2. 디렉토리 & 네이밍 컨벤션 ⭐

### 2.1 전체 구조
```
apps/web/
├── components.json           # shadcn/ui CLI 설정 (§10.1)
├── next.config.ts            # Next 설정 (reactStrictMode 등)
├── postcss.config.mjs        # @tailwindcss/postcss
├── tsconfig.json             # paths(@/*), bundler resolution
├── vitest.config.ts          # 테스트 러너
└── src/
    ├── app/                  # 라우팅 전용 — 특수 파일만 둔다
    │   ├── layout.tsx        # 루트 레이아웃 (Providers, globals.css, <html>/<body>)
    │   ├── (auth)/           # 라우트 그룹: 비인증 셸 (URL에 안 들어감)
    │   │   ├── login/page.tsx
    │   │   └── register/page.tsx
    │   └── (app)/            # 라우트 그룹: 인증된 셸
    │       ├── layout.tsx    # 세션 가드 + 네비게이션
    │       └── page.tsx
    ├── atomics/              # 도메인 무관 공용 UI 루트 (§2.7) — 아이콘/폰트 아님
    │   ├── ui/               # shadcn CLI 생성물만 (§10.1) — aliases.ui
    │   └── components/       # 공용 조합 (EmptyState, AppShell …) — 파일은 kebab
    │       ├── empty-state.tsx
    │       ├── page-header.tsx
    │       ├── app-shell.tsx
    │       └── …
    ├── assets/               # 정적 원본 + 아이콘 배럴 (§2.8)
    │   ├── fonts/            # *.woff2
    │   ├── icons/
    │   │   ├── *.svg
    │   │   └── index.ts      # `import { … } from "@/assets/icons"`
    │   └── images/           # *.png|jpg|webp|avif
    ├── styles/
    │   ├── fonts.ts          # next/font 싱글톤 (§2.9) — `@/styles/fonts`
    │   └── globals.css
    ├── hooks/                # 커스텀 훅 (useXxx.ts) — 로직 전용, JSX 미반환
    │   └── queries/          # API 전용 쿼리/뮤테이션 훅 (useQuery/useMutation 래퍼) — §16 테스트 대상
    ├── store/                # Zustand 스토어 (xxxStore.ts)
    ├── api/                  # 네트워크 계층 — lib 없음 (§6)
    │   ├── api-client.ts     # apiClient 싱글톤 (get/post/put/delete, §6.2)
    │   └── auth/             # 도메인별 (§6.4 · §16) — 도메인마다 폴더
    │       ├── types.ts      # request/response 타입 + zod (폼 검증 단일 출처)
    │       └── index.ts      # register/login 등 호출 함수
    ├── helper/               # 순수 유틸 — `src/lib` 없음 (§2.1)
    │   ├── utils.ts          # cn() 등 일반 헬퍼 (clsx + tailwind-merge)
    │   └── formatters.ts     # 금액·환율·숫자/날짜 표시·문자열 파싱 포맷 (§2.1)
    ├── providers.tsx         # QueryClient · I18n 등 클라 Provider (§8.1)
    ├── i18n/                 # (opt-in) 훅·interpolate만 — 문장 사전 창고 아님 (§10.3)
    ├── types/
    │   └── svg.d.ts          # *.svg 모듈 선언 (§2.8) — next-env보다 include 앞
    └── docs/                 # API별 · 화면별 spec 문서 (docs/<feature>/spec.md)
```

> 💡 **참고:** `src/app/`은 **라우팅 전용**으로 두고, 공유 코드(`atomics`, `hooks`, `store`, `api`, `helper`)는 `app/` 밖 `src/` 직속에 둔다. 도메인/기능이 커지면 라우트 폴더 안에 **private 폴더**(`_components/`)로 콜로케이션할 수 있다 — `_` 접두 폴더는 라우팅에서 제외되고, 향후 추가될 Next 예약 파일명과 충돌하지 않는다. 단, 무리하게 라우트별로 쪼개기보다 **공유 셸은 직속, 라우트 전용만 콜로케이션**하는 하이브리드가 2~10인 팀에 가장 잘 맞는다.

> 📦 위는 `atomics`/`hooks`/`store`를 **종류별로** 모으는 **타입 기반(type-based)** 분류로, 도메인이 소수일 때 가장 단순하다. 도메인이 십수 개로 늘어 `atomics/components`가 수백 파일로 비대해지면 **기능/도메인 기반**(`src/features/<domain>/...`, *bulletproof-react* 스타일)으로 전환한다 → [`§B7`](#b7-폴더-구조-스케일링--타입-기반에서-기능-기반으로). **이 가이드 본문은 의도적으로 타입 기반만 다룬다** — 미리 쪼개지 않는다.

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
| 컴포넌트 파일 | **kebab-case** | `job-row.tsx` `app-shell.tsx` `empty-state.tsx` |
| 훅 파일 | `use` + camelCase | `useJobStream.ts` |
| 스토어 파일 | camelCase + `Store` | `authStore.ts` |
| 유틸 | `helper/utils.ts` | `cn` 등 일반 헬퍼 |
| 포맷·파싱 | `helper/formatters.ts` | 금액·환율·숫자/날짜 표시, 문자열↔숫자 파싱 — **여기로 모은다** |
| API 모듈 | `api/<domain>/` | `api/auth/index.ts` `api/auth/types.ts` |
| 테스트 파일 | 대상 옆에 콜로케이션 (로직만) | `api/auth/types.test.ts` |
| 컴포넌트/타입 **식별자** | **PascalCase** | `export function AppShell` · `MeetingDetail` |
| 변수/함수/훅 | camelCase | `useTranslations`, `apiClient.get` |
| 아이콘 SVG 파일 | kebab-case | `chevron-right.svg` |
| 아이콘 export | PascalCase | `ChevronRight` (`@/assets/icons`) |
| 래스터 이미지 | kebab-case | `empty-inbox.webp` |
| atomics 공용 컴포넌트 | 파일 kebab · export Pascal | `empty-state.tsx` → `export function EmptyState` · import `@/atomics/components/empty-state` |

> ⚠️ **파일 vs 식별자를 혼동하지 않는다.** 컴포넌트 **파일**은 kebab-case(`empty-state.tsx`), **export/JSX 이름**은 반드시 PascalCase(`EmptyState`)다 — React JSX 규칙. shadcn `atomics/ui`도 동일(`button.tsx` → `Button`).  
> NestJS 가이드의 kebab 파일 관례와 맞춘다. `app/` 라우트 특수 파일은 프레임워크 예약 소문자다.

**`helper/` 규칙**
- **`utils.ts`** — `cn()` · 클래스/일반 순수 헬퍼. shadcn `aliases.utils` = `@/helper/utils`.
- **`formatters.ts`** — **표시용 문자열·숫자 변환은 전부 여기.** 금액 포맷, 환율 변환, 퍼센트, 날짜/시간 표시 문자열, `"1,234"` ↔ number 파싱 등. 화면·훅에 ad-hoc `formatXxx` / `parseMoney`를 두지 않는다.
- helper 아래 파일을 늘리지 않는다. 애매하면 `formatters` vs `utils`만 고른다. 도메인 API는 `api/<domain>`(§6).

### 2.4 경로 별칭은 `@/*` 하나로 통일
깊은 상대경로(`../../../api/api-client`)를 금지하고 `tsconfig.json`의 `paths`로 절대경로 별칭을 쓴다.
```jsonc
// tsconfig.json
"paths": { "@/*": ["./src/*"] }
```
```ts
import { apiClient } from "@/api/api-client";
import { useAuthStore } from "@/store/authStore";
// 도메인 호출은 apiClient 직접보다 @/api/<domain>
```
> vitest도 동일 별칭을 인식하도록 `vitest.config.ts`의 `resolve.alias`(또는 `vite-tsconfig-paths`)에 `@`를 맞춘다 (§16).

### 2.5 라우팅 레벨 가드 — 레이아웃 게이트
우리 레포는 `proxy.ts` 없이 `(app)` 레이아웃의 세션 게이트(§8.2)로 가드한다 — 별도 API 서버 기반이고 토큰이 클라이언트 소유라서다. 데이터·세션을 읽어 UI를 분기하는 일은 **레이아웃/페이지**(서버 컴포넌트)에서 처리한다.

> 📦 쿠키 세션·SSR 보호 라우트가 생겨 **요청 경계에서 URL 진입 자체를 막아야 하면** `proxy.ts`를 도입한다 → [`§B1`](#b1-라우팅-레벨-가드--proxyts). (Next 16: 구 `middleware.ts`는 deprecated.)

### 2.6 동적 · 병렬 · 인터셉팅 라우트
파일·폴더 이름 규약만으로 동적 경로와 고급 라우팅 구조를 표현한다.

**동적 세그먼트** — 폴더명을 대괄호로 감싼다. Next 16에서 `params`·`searchParams`는 **Promise**이며 sync 접근은 제거됐다 — 반드시 `await`(§3.2).

| 폴더 | 매칭 | `params` 타입 |
|------|------|--------------|
| `[id]` | 단일 세그먼트 (`/posts/1`) | `Promise<{ id: string }>` |
| `[...slug]` | catch-all (`/docs/a/b`) | `Promise<{ slug: string[] }>` |
| `[[...slug]]` | optional catch-all (부모 경로 `/docs`까지 매칭) | `Promise<{ slug?: string[] }>` |

```tsx
// app/posts/[id]/page.tsx — Next 16: params·searchParams 둘 다 await (필수)
export default async function Page({
  params, searchParams,
}: { params: Promise<{ id: string }>; searchParams: Promise<{ tab?: string }> }) {
  const { id } = await params;
  const { tab } = await searchParams;
  // ...
}
```
> 동적 세그먼트는 **기본기**다. 병렬·인터셉팅은 필요할 때만(§2.6 본문). 데이터 렌더 모드(SPA식 vs SSR)는 [`§B10`](#b10-렌더링-모델--spa--ssr).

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

### 2.7 공용 UI 루트 (`atomics/`) ⭐

도메인 무관 UI는 **`atomics/` 한곳에 통합**한다. shadcn 프리미티브와 앱 공용 조합을 형제로 두고, 루트 `src/components/`는 쓰지 않는다.

| 경로 | 역할 | 예 |
|------|------|-----|
| **`atomics/ui/*`** | shadcn CLI 생성물만 (프리미티브) — `aliases.ui` | `button`, `dialog` |
| **`atomics/components/*`** | 도메인 무관 **공용 조합** (ui를 묶은 분자·유기체) | `EmptyState`, `PageHeader`, `AppShell` |
| 라우트 `_components/` | 그 라우트 전용 | 페이지 조각 |
| (스케일업) `features/<d>/components/` | 도메인 전용 | → §B7 |

```
src/
└── atomics/
    ├── ui/                 # shadcn only — components.json aliases.ui = @/atomics/ui
    └── components/         # 공용 조합 — ui를 import해 조립
```

```tsx
// ✅ 파일 kebab · export/import 식별자 Pascal
import { EmptyState } from "@/atomics/components/empty-state";
import { AppShell } from "@/atomics/components/app-shell";
import { Button } from "@/atomics/ui/button";

// empty-state.tsx
export function EmptyState() { /* … */ }

// ❌ src/components/ 를 만들지 않는다 — 전부 atomics 아래
// ❌ atomics 루트에 파일을 흩뿌리지 않는다 → ui/ 또는 components/
// ❌ atomics에 아이콘/폰트 배럴을 두지 않는다 → §2.8 · §2.9
// ❌ ui가 components(조합)를 import하면 안 된다
// ❌ EmptyState.tsx (Pascal 파일명) — 하우스는 kebab
```

**규칙**
- **`src/components/`는 두지 않는다.** shadcn·공용 조합 모두 `atomics/` 하위.
- 두 개 이상 라우트/도메인에서 쓰이면 `atomics/components` 후보. 한 화면만 쓰면 라우트 `_components/`.
- 의존 방향: `atomics/ui` → (없음) · `atomics/components` → `atomics/ui` · 페이지 → 둘 다.
- 비즈니스 도메인 fetching을 atomics 안에 넣지 않는다 — 표시용 props만 (얇은 프레젠테이션).
- init 후 `components.json`의 `aliases.ui` / `aliases.components`를 아래 §10.1 값으로 맞춘다(CLI 기본 `@/components/ui`를 덮어쓴다).

### 2.8 정적 에셋 · 아이콘 배럴 (`@/assets/icons`) ⭐

번들에 실리는 정적 파일은 **`src/assets/`** 아래에 둔다. 아이콘 public API는 **`assets/icons/index.ts` 배럴**이다. `public/`은 URL로만 노출할 파일(루트 favicon은 `app/` 규약, 다운로드용 PDF 등)에 한정한다.

```
src/
├── assets/
│   ├── icons/
│   │   ├── chevron-right.svg
│   │   ├── logo-mark.svg
│   │   └── index.ts              # 유일한 아이콘 레지스트리
│   ├── images/
│   │   └── empty-inbox.webp
│   └── fonts/                    # 폰트 파일 (§2.9)
└── types/
    └── svg.d.ts                  # *.svg → React 컴포넌트 모듈 선언 (필수)
```

**세팅 3종 (전부 필요 — 하나라도 빠지면 TS/린트 또는 런타임이 깨짐)**

| # | 무엇 | 왜 |
|---|------|-----|
| 1 | `next.config` `turbopack.rules` + `@svgr/webpack` | 번들러가 `.svg`를 React 컴포넌트로 변환 (§15.1) |
| 2 | `src/types/svg.d.ts` | TS/ESLint가 `import X from "*.svg"`를 컴포넌트 타입으로 인식 |
| 3 | `tsconfig` `include`에 **`svg.d.ts`를 `next-env.d.ts`보다 앞** | Next 기본 `*.svg`는 `any`(URL 가정) — 우리 선언이 덮어써야 함 |

**1) Turbopack SVGR** — §15.1. Next 16 공식 패턴이며 **가이드대로 import 사용 가능**.

**2) 타입 선언 (`svg.d.ts`) — React 19에서도 여전히 필요**

React 19 / `@types/react@19`가 `.svg` 모듈 타입을 내장 제공하지 않는다. SVGR은 빌드 타임 변환이라 **React 버전과 무관**하고, ambient 선언은 **그대로 유지**한다 ([SVGR Next docs](https://react-svgr.com/docs/next/)).

```ts
// src/types/svg.d.ts — next-env.d.ts를 직접 수정하지 않는다(빌드가 덮어씀)
import type { FC, SVGProps } from "react";

declare module "*.svg" {
  /** SVGR default export — <Icon className="…" /> */
  const ReactComponent: FC<SVGProps<SVGSVGElement>>;
  export default ReactComponent;
}

declare module "*.svg?url" {
  /** URL/에셋으로 쓸 때만 (아이콘 배럴에서는 보통 불필요) */
  const src: string;
  export default src;
}
```

> `FC` / `SVGProps` / `SVGSVGElement`는 React 19 타입에서도 유효하다. `next-env.d.ts` 안에 `declare module '*.svg'`를 넣지 말 것.

**3) tsconfig `include` 순서** — §15.2와 동일하게 `src/types/svg.d.ts`를 `next-env.d.ts`보다 앞에 둔다.

**아이콘 배럴 (필수 패턴)**
```ts
// src/assets/icons/index.ts — 새 아이콘은 여기에만 추가
import ChevronRight from "@/assets/icons/chevron-right.svg";
import LogoMark from "@/assets/icons/logo-mark.svg";

export { ChevronRight, LogoMark };
```
```tsx
import { ChevronRight, LogoMark } from "@/assets/icons";

<LogoMark className="size-6 text-foreground" aria-hidden />
<ChevronRight className="size-4" />
```

**교차 검증 (Next.js 16 + React 19)**

| 방식 | 가능? | 비고 |
|------|-------|------|
| **배럴 `@/assets/icons` + named export** | ✅ | 경로 단일화. **하우스 권장** |
| **`import Icon from "*.svg"` → React 컴포넌트** | ✅ | 위 세팅 3종 필요. Turbopack 공식 지원 |
| **SVG를 `.tsx`로 수동 변환** | ✅ | 로더·d.ts 불필요. 소수·고정 아이콘만 |
| **`public/icons` + `<img>`** | ✅ | UI 아이콘·`currentColor` 테마엔 비권장 |
| **lucide-react** | ✅ | 범용 UI 아이콘 1순위. 브랜드·커스텀만 `assets/icons` |

**규칙**
- 사용처는 `import { … } from "@/assets/icons"`. 개별 `.svg` 경로를 화면에서 직접 import하지 않는다.
- 새 SVG → `assets/icons/` 파일 추가 → **`index.ts`에 import/export** — 배럴이 레지스트리다.
- 파일명 **kebab** · export **Pascal** (`chevron-right.svg` → `ChevronRight`) — §2.3과 동일.
- 범용 아이콘은 **lucide-react**, 브랜드/커스텀만 배럴.
- 래스터는 `assets/images/` + **`next/image` static import**(§14).
- **`svg.d.ts`는 린트 땜빵이 아니라 타입 계약**이다. React를 올려도 제거하지 않는다.
- 큰 사진·다운로드 전용만 `public/`.

### 2.9 폰트 싱글톤 (`next/font` + `@/styles/fonts`) ⭐

**현재 스펙:** Next.js 16에서도 폰트는 **`next/font`** 가 표준이다. 공식 문서는 **font definitions file에서 한 번만** 로드하라고 한다 → **`src/styles/fonts.ts` 싱글톤**.

```
src/assets/fonts/           # 사용자가 넣은 원본 (경로·파일명 자유)
src/styles/fonts.ts         # localFont 호출은 여기만
src/styles/globals.css      # @theme 로 --font-* 연결
```

```ts
// src/styles/fonts.ts — localFont / google 호출은 이 파일에서만
import localFont from "next/font/local";

export const fontSans = localFont({
  src: [
    {
      path: "../assets/fonts/BrandSans-Variable.woff2",
      style: "normal",
      weight: "100 900",
    },
  ],
  variable: "--font-sans",
  display: "swap",
  fallback: ["system-ui", "Segoe UI", "Arial", "sans-serif"],
  preload: true,
});

export const fontMono = localFont({
  src: [
    { path: "../assets/fonts/BrandMono-Regular.woff2", style: "normal", weight: "400" },
    { path: "../assets/fonts/BrandMono-Bold.woff2", style: "normal", weight: "700" },
  ],
  variable: "--font-mono",
  display: "swap",
  fallback: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
  preload: false,
});

export const fontVariables = `${fontSans.variable} ${fontMono.variable}`;
```

```tsx
// app/layout.tsx
import { fontVariables } from "@/styles/fonts";
import "@/styles/globals.css";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko" className={fontVariables}>
      <body className="font-sans antialiased">{children}</body>
    </html>
  );
}
```

```css
/* globals.css */
@theme inline {
  --font-sans: var(--font-sans), system-ui, sans-serif;
  --font-mono: var(--font-mono), ui-monospace, monospace;
}
```

**Variation:** Variable은 `weight: "100 900"` 범위; static은 `src` 배열에 `{ path, weight, style }`; Google은 `next/font/google` + subsets. CDN `<link>` 금지.

**규칙**
- `localFont` 호출은 **`styles/fonts.ts` 한곳** — 레이아웃에서 재호출 금지.
- 파일 경로·패밀리 구성은 프로젝트 자유. 고정하는 것은 싱글톤 모듈 + `--font-*` 계약.
- 사용처는 `font-sans` / `var(--font-*)`만.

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
- 다음 중 하나라도 쓰면 **반드시** 클라이언트여야 한다: `useState`/`useReducer`/`useEffect`/`useLayoutEffect`, `onClick` 등 이벤트 핸들러, `window`/`localStorage`/`navigator`, 또는 이들을 쓰는 커스텀 훅. (Server Component에서 쓸 수 있는 훅은 React 19.x 기준 `use()`와 `useId()`뿐이다. React 19.2의 `useEffectEvent`는 클라이언트 Effect와 함께 쓴다.)

### 3.2 "얇은 서버 페이지 → 클라이언트 컴포넌트" 패턴
`page.tsx`는 서버에서 데이터를 받아 직렬화 가능한 값만 클라이언트 잎으로 내려준다. 우리 레포는 페이지를 얇게 유지한다:
```tsx
// app/(app)/page.tsx — Server Component (지시어 없음)
import { AppShell } from "@/atomics/components/app-shell";

export default function HomePage() {
  return <AppShell />;   // 상호작용은 "use client" 컴포넌트가 담당
}
```
서버 데이터가 필요하면 async Server Component에서 직접 await하고, 그 결과(직렬화 가능 값)를 prop으로 내린다:
```tsx
// app/posts/[id]/page.tsx — Next.js 16: params는 Promise → await 필수 (sync 제거)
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
- DB 쿼리·시크릿을 읽는 모듈 맨 위에 `import "server-only";` — 클라이언트가 실수로 import하면 **빌드 타임 에러**. (없으면 비공개 env가 클라이언트 번들에서 `undefined`로 조용히 대체되어 무음 실패한다.)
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
["history"]                  // 목록
["history", meetingId]       // 상세
["history", meetingId, "comments"]  // 중첩
```
```ts
// 뮤테이션/업로드 성공 후 — 접두로 한 번에 무효화
queryClient.invalidateQueries({ queryKey: ["history"] });
```
**규칙**
- 쿼리 키에는 `queryFn`이 의존하는 **모든 변수**(필터/ID/locale 등)를 넣는다. 빠지면 변수가 바뀌어도 refetch가 안 된다.
- 키 상수화(또는 factory)는 **기본**이다. 한 곳에서만 쓰는 키도 리터럴 중복·오타를 막게 상수로 둔다. 같은 키를 `useQuery`+`prefetchQuery`+`invalidateQueries`가 **공유**하게 되면(주로 SSR 프리페치 도입 후) 그때 `queryOptions()` 팩토리로 한 단계 더 모은다 → [`§B6`](#b6-queryoptions-팩토리). (factory를 미리 과설계하지 않는다.)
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
- persist의 `storage`는 SSR에서 `localStorage`가 없으므로 **`noopStorage`로 폴백**한다 (§8.3이 참조하는 패턴):
  ```ts
  const noopStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {} };
  storage: createJSONStorage(() => (typeof window !== "undefined" ? localStorage : noopStorage)),
  ```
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

### 5.0 렌더링 모델 한 줄 (베이스 = SPA식 데이터)

**프레임워크(프로젝트 시작 시 한 번)**

| 판단 | 선택 |
|------|------|
| 순수 SPA — 앞으로도 SSR·SEO HTML·서버 기능 없음 | **Vite + React** (이 가이드 밖) |
| SPA인데 나중에 SSR / SEO / 서버 기능 가능성 있음 | **Next.js** (이 가이드) |

이 문서 본문은 **Next를 고른 경우**만 다룬다. 베이스는 **RSC로 셸만 서버 렌더**하고, **비즈니스 데이터는 클라 TanStack Query**로 채운다(**SPA식 데이터**). Pages Router식 SSR/SSG API와 같은 말로 부르지 않는다.

| | 베이스 (이 문서 · Next) | 필요할 때 |
|--|------------------------|-----------|
| 셸 HTML | Server Component | 동일 |
| 목록·상세 **데이터** | SPA식 CSR (`useQuery`) | **SSR** 요청 시 서버 페치 (§B10) |
| 하이드레이션 §8 | 서버 HTML ↔ 첫 클라 트리 일치 | 데이터 SSR과 별개 |

**규칙 (가짜 SPA 금지)**
- 데이터는 Query인데 SC에서 **같은 리소스를 또 fetch**하지 않는다(이중 진실).
- SEO·첫 HTML 데이터가 없는데 **전 라우트 `force-dynamic` + 서버 페칭**만 올려 복잡도를 키우지 않는다.
- 셸=서버, 데이터=클라 Query — 라우트별 SSR이 필요하면 §B10·§B3만 연다.

Next **안** SPA식 vs SSR → [`§B10`](#b10-렌더링-모델--spa--ssr). 프리필은 §3.

### 5.1 읽기: 어디서 페칭하나
- **정적/요청당 1회 데이터** → async Server Component에서 직접 `fetch`/ORM 호출. 클라이언트 워터폴이 없고 시크릿이 노출되지 않는다.
- **라이브 데이터**(폴링, 포커스 시 갱신, 낙관적 업데이트, 뮤테이션 연동) → 클라이언트에서 **TanStack Query**.

> ⚠️ **Next.js 16에서도 `fetch()`는 기본으로 영속 캐시되지 않는다**(요청 시 실행에 가깝다). 영속 캐시가 필요하면 명시적으로 opt-in 한다:
> ```ts
> fetch(url, { cache: "force-cache" });                 // 지속 캐시
> fetch(url, { next: { revalidate: 60 } });             // 시간 기반 재검증 (하우스 SPA식 데이터와 별개)
> fetch(url, { next: { tags: ["posts"] } });            // 태그 → revalidateTag("posts", profile) — Next 16은 cacheLife 프로필 인자 필요
> ```
> - `{ revalidate, cache: "no-store" }`처럼 **충돌 옵션은 둘 다 무시**된다.
> - 라우트 전체를 동적으로 하려면 개별 `no-store`보다 `export const dynamic = "force-dynamic"`.
> - `fetch`가 아닌 ORM/DB 호출의 **요청 내 중복 제거**는 React `cache()`로 감싼다.
> - 컴포넌트/함수 단위의 명시적 캐시(`"use cache"`, Cache Components)는 베이스 전제(클라 페칭)에선 보통 불필요하다 — 필요해지면 [`§B8`](#b8-cache-components-use-cache).

> 📌 **클라이언트 라우터 캐시(Next 16):** 동적 페이지 세그먼트는 기본 `staleTime: 0`(뒤로 가기 시 재요청), 정적 세그먼트는 300초. 바꾸려면 `next.config`의 `experimental.staleTimes`(버전별 키 확인).

### 5.2 쓰기: 타입드 fetch + `useMutation`
우리 레포는 **별도 NestJS API**를 호출하므로 타입드 fetch + `useMutation` 패턴이 주력이다(§6). 교차 컴포넌트 뮤테이션 상태/낙관적 롤백/재시도가 필요할 때도 이 경로다.

> 📦 **Next 자체 백엔드**(별도 API 서버 없음)를 쓰면 폼 제출·표준 뮤테이션은 **Server Action**(`"use server"`)이 기본이 되고, 서버 렌더 시 스피너를 없애려면 **SSR 프리페치 + `HydrationBoundary`** 를 쓴다 → [`§B2·§B3`](#b2-서버에서-쓰기--server-action--react-19-폼-훅). SPA식 vs SSR은 [`§B10`](#b10-렌더링-모델--spa--ssr). 순수 클라 렌더 앱은 프리페치 없이 `useQuery`로 충분하다.

### 5.3 스트리밍(SSE) — 진행 상태
장시간 작업의 진행률은 SSE 스트림을 직접 파싱한다(우리 레포 `streamJob`). 비정상 끊김 시 **폴링 폴백** + `AbortController` 정리(§9.3).

### 5.4 로딩·null 처리는 데이터를 소유한 페이지에서 (하위로 내리지 않는다)
**페칭을 소유한 페이지(컨테이너)** 가 로딩 상태와 null/빈 데이터 처리를 책임진다. 하위 컴포넌트는 **이미 해소된(non-null) 데이터**를 prop으로 받아 그리기만 하고, 로딩·null을 **다시 검사하지 않는다** — §3.2의 "얇은 페이지 → 잎 컴포넌트" 흐름의 연장이다.
```tsx
// ✅ 페이지: 로딩·null을 한곳에서 게이트하고, 해소된 데이터만 내린다
function MeetingDetailPage({ id }: { id: string }) {
  const { data, isPending } = useMeetingDetail(id);   // 데이터 소유 = 페이지
  if (isPending) return <Spinner />;                  // 로딩은 여기서 (isPending, §4.1)
  if (!data) return <EmptyState />;                   // null/빈 데이터도 여기서
  return <MeetingDetailView meeting={data} />;        // 하위는 non-null만 받음
}
// ✅ 하위: prop이 항상 채워져 있다고 가정 — 로딩·옵셔널 체이닝 불필요
function MeetingDetailView({ meeting }: { meeting: MeetingDetail }) {
  return <h1>{meeting.title}</h1>;                     // meeting?.title 아님
}
```
**규칙**
- 스피너/스켈레톤, `data == null`·빈 배열 분기는 **페칭을 소유한 페이지에 한 번만** 둔다. 하위 컴포넌트에서 `isPending`을 다시 구독하거나 `?.`로 null을 방어하지 않는다.
- 하위 컴포넌트의 데이터 prop은 **non-nullable**로 타이핑한다(`meeting: MeetingDetail`, `| null`/`?` 금지). 타입이 곧 "이 데이터는 이미 해소됐다"는 계약이 된다.
- 독립적인 비동기 영역이 여럿이면 페이지에서 각각 게이트하거나 §12의 `<Suspense>`로 병렬 스트리밍한다 — 로딩 책임을 하위로 떠넘기지 않는다.

> 📌 §9.7과 구분: §9.7은 **이미 로드된** 리스트 항목의 *값* 예외(형식 깨짐)를 항목 단위로 격리하는 규칙이고, 여기는 **페칭 자체의 로딩·null** 책임을 페이지에 두는 규칙이다. 둘은 층위가 다르다.

---

## 6. 타입 안전한 API 통신 (contracts) ⭐

FE/BE가 **같은 타입을 공유**하고, 모든 네트워크 호출은 **얇은 타입드 클라이언트**를 통과한다. 이것이 NestJS 가이드의 "인터페이스 분리"에 대응하는 프론트엔드의 경계 규약이다.

### 6.1 공유 contracts 패키지
응답·DTO·열거형 타입을 `packages/contracts`에 모아 FE/BE가 import한다.
```ts
// packages/contracts/src/pagination.ts — BE 표준 목록 응답(백엔드 가이드 §8.1)과 같은 모양
export interface PaginationMeta { limit: number; offset: number; total: number; }
export interface Paginated<T> { data: T[]; pagination: PaginationMeta; }

// packages/contracts/src/error.ts — BE 전역 예외 필터(백엔드 가이드 §9.1)와 같은 모양
export interface ApiErrorBody {
  statusCode: number;
  code?: string;               // 머신리더블 분기 코드 (예: 'USER_NOT_FOUND')
  message: string | string[];  // ValidationPipe 검증 에러는 배열
  path: string;
  timestamp: string;
}
```
```ts
// 프론트에서
import type { MeetingDetail, Paginated, JobView } from "@app/contracts";
// ↑ packages/contracts — 패키지 스코프(@app 등)는 모노레포 이름에 맞게 정한다
```
**규칙**
- 응답 모양이 바뀌면 contracts에서 한 번 바꾸고 FE/BE가 동시에 타입 에러로 잡힌다.
- **BE(NestJS)는 응답 DTO 클래스가 contracts 인터페이스를 `implements`한다** — `export class ClientMeetingResDto implements MeetingSummary`. 계약이 어긋나면 FE 런타임이 아니라 **BE 컴파일 타임에** 잡힌다(백엔드 가이드 §7 규칙과 짝).
- 런타임 검증이 필요한 입력 경계(폼·외부 입력)는 `zod` 스키마를 contracts에 두고 `z.infer<>`로 타입을 파생해 **검증과 타입이 한 출처**가 되게 한다.

### 6.2 중앙 API 클라이언트 (`api/api-client.ts` · `apiClient` 싱글톤)
컴포넌트·도메인 모듈이 `fetch`를 직접 부르지 않는다. **axios는 쓰지 않고** 네이티브 `fetch`를 쓰되, **`apiClient` 객체 하나**에 HTTP 메서드를 모은다 — `apiGet`/`apiPost` 같은 흩어진 함수명 대신 `apiClient.get` / `apiClient.post`로 통일한다.

```ts
// api/api-client.ts
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:9999"; // BE PORT 기본값(백엔드 가이드 §3)과 일치

export class ApiError extends Error {
  constructor(public status: number, public payload: unknown, message: string) {
    super(message);
    this.name = "ApiError";
    Object.setPrototypeOf(this, new.target.prototype);
  }
}

async function request<T>(method: string, path: string, body?: unknown, options: ApiRequestOptions = {}): Promise<T> {
  const res = await apiFetch(path, {
    method,
    signal: options.signal,
    body: body === undefined ? undefined : JSON.stringify(body),
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
  }, options);
  if (!res.ok) throw await toApiError(res, `${method} ${path}`);
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const apiClient = {
  get:    <T>(path: string, options?: ApiRequestOptions) => request<T>("GET", path, undefined, options),
  post:   <T>(path: string, body?: unknown, options?: ApiRequestOptions) => request<T>("POST", path, body, options),
  put:    <T>(path: string, body?: unknown, options?: ApiRequestOptions) => request<T>("PUT", path, body, options),
  patch:  <T>(path: string, body?: unknown, options?: ApiRequestOptions) => request<T>("PATCH", path, body, options),
  delete: <T>(path: string, options?: ApiRequestOptions) => request<T>("DELETE", path, undefined, options),
  /** multipart — 서버가 바이트를 직접 받을 때만(§6.5). presigned가 기본 */
  upload: <T>(path: string, form: FormData, options?: ApiRequestOptions) =>
    requestForm<T>(path, form, options),
} as const;
```

**규칙**
- **진입점은 `apiClient` 싱글톤만.** `apiGet`/`apiJson` 같은 개별 export를 만들지 않는다. 앱 전역에서 `new`하거나 인스턴스를 여러 개 두지 않는다.
- **request/response 공통 처리(axios interceptor에 해당)는 `apiFetch`에만 둔다.** Authorization·로케일 헤더 주입, 401→refresh 후 1회 재시도, `ApiError` 정규화는 여기 한곳. 도메인 `index.ts`·훅·화면에 흩뿌리지 않는다.
- 호출부는 `apiClient.get<MeetingDetail>("/api/v1/...")`처럼 **제네릭으로 응답 타입**을 받는다. `any` 금지.
- **경로는 항상 `/api/v1/...`** — BE의 글로벌 prefix(`/api`) + URI 버전(백엔드 가이드 §4)을 그대로 쓴다. prefix 없는 경로를 만들지 않는다.
- **에러 분기는 `err.status`와 `(err.payload as ApiErrorBody).code`로 한다** — message 문자열 매칭 금지(백엔드 가이드 §9와 짝, 타입은 §6.1 contracts).
- 401 → **단일 비행(single-flight) 토큰 갱신** 후 1회 재시도, 실패 시 로그인으로. 갱신 요청은 **`credentials: "include"`로 httpOnly refresh 쿠키를 자동 전송**하고, 받은 새 access token을 **메모리(authStore)에 set**한다. 동시 요청이 갱신을 중복 트리거하지 않게 `refreshPromise`를 공유한다.
  ```ts
  let refreshPromise: Promise<boolean> | null = null;
  export function refreshSession(): Promise<boolean> {
    if (!refreshPromise) refreshPromise = refreshSessionOnce().finally(() => { refreshPromise = null; });
    return refreshPromise;
  }
  // refreshSessionOnce(): fetch(`${API_BASE_URL}/api/v1/auth/refresh`, { method: "POST", credentials: "include" })
  //   → 성공 시 useAuthStore.getState().setSession(newAccessToken, user)
  // apiFetch 내부에서 401 시 refreshSession() 후 1회 재시도
  ```
- 에러 메시지·로케일 헤더 주입·401 갱신은 위 **`apiFetch` 공통 처리**로만 한다(컴포넌트마다 재구현 금지).
- 화면·훅은 **`api/<domain>`만** 부르고, `apiClient`는 도메인 `index.ts`에서만 import한다.

### 6.3 네트워크 경계의 케이스 — 요청·응답 모두 camelCase (변환 없음)
**wire(전송) JSON 키는 양방향 모두 camelCase**다. 컴포넌트·훅·스토어·contracts 타입(§6.1)도 전부 camelCase이므로 **케이스 변환이 아예 존재하지 않는다** — `apiClient`는 `JSON.stringify(payload)` / `res.json()`을 그대로 쓴다. 백엔드도 같은 규약이다(백엔드 가이드 §8.3): 백엔드 DTO 프로퍼티가 곧 wire 키이고, DB 컬럼의 snake_case는 백엔드 ORM이 DB 레벨에서 따로 처리한다.

| 방향 | wire 키 케이스 |
|------|----------|
| **FE → BE** (요청 바디·쿼리) | **camelCase** |
| **BE → FE** (응답) | **camelCase** |
| 컴포넌트·훅·contracts 타입 (FE 내부) | **camelCase** |

**규칙**
- contracts 타입(§6.1)은 camelCase 단일 출처를 유지한다. `apiClient.get<MeetingDetail>`이 받는 JSON이 곧 그 타입이다 — 변환이 없으므로 타입과 wire가 항상 일치한다.
- snake_case 키를 만들거나 기대하는 코드를 작성하지 않는다. 백엔드 응답에 snake_case가 보이면 그쪽 규약 위반이니 BE에서 고친다 — FE에서 케이스를 덮어 맞추지 않는다.
- 외부 서드파티 API가 snake_case를 쓰는 경우에만, 해당 API 전용 어댑터 함수 안에서 국소적으로 매핑한다. 전역 변환 계층을 되살리지 않는다.

> 💡 **FormData 필드명도 camelCase** — 백엔드 DTO 프로퍼티명과 동일하게 맞춘다(서버 multipart 수신은 드묾 — §6.5의 presigned가 기본).
> ```ts
> const form = new FormData();
> form.append("displayName", name);    // ✅ camelCase — 백엔드 DTO 프로퍼티명 그대로
> form.append("avatarFile", file);
> await apiClient.upload<UploadResult>("/api/v1/upload", form);
> ```

### 6.4 도메인 API 모듈 (`api/<domain>/`) ⭐
도메인별 요청·응답 계약과 호출 함수를 **한 폴더**에 둔다. 폼 submit 페이로드·훅 인자·테스트의 **단일 출처**다.

```
api/<domain>/
├── types.ts   # Request / Response 타입 + zod 스키마 (필수)
└── index.ts   # apiClient를 감싼 도메인 함수 (register, login, create, update…)
```

```ts
// api/auth/types.ts — 폼·와이어 객체의 단일 출처
import { z } from "zod";

export const loginRequestSchema = z.object({
  email: z.string().email(),
  password: z.string().min(8),
});
export type LoginRequest = z.infer<typeof loginRequestSchema>;

export const loginResponseSchema = z.object({
  accessToken: z.string(),
  user: z.object({ id: z.string(), email: z.string().email() }),
});
export type LoginResponse = z.infer<typeof loginResponseSchema>;

// register / createXxx / updateXxx 도 동일 패턴: *RequestSchema + *ResponseSchema
```

```ts
// api/auth/index.ts
import { apiClient } from "@/api/api-client";
import type { LoginRequest, LoginResponse } from "./types";

export async function login(body: LoginRequest): Promise<LoginResponse> {
  return apiClient.post<LoginResponse>("/api/v1/auth/login", body);
}
```

**규칙**
- **회원가입·로그인·생성·갱신**처럼 바디가 있는 쓰기 API는 `types.ts`에 **request + response 스키마(및 타입)를 필수**로 둔다. 컴포넌트/`useState` 옆에 ad-hoc 인터페이스를 만들지 않는다.
- 폼은 submit 직전에 **`types.ts`의 request 스키마**로 검증한다 — UI 필드 이름과 request 키가 어긋나면 여기서 걸린다(§11·§16). RHF resolver에 의존하지 않는다.
- contracts 패키지(`@app/contracts`)와 모양이 겹치면 **contracts를 import해 재export**하거나 zod를 contracts에 두고 `types.ts`에서 재사용한다. 도메인 `types.ts`에 다른 모양을 복제하지 않는다.
- `hooks/queries/*` 훅은 `api/<domain>/index.ts`만 호출한다. 훅 안에서 `fetch`/경로 문자열을 직접 쓰지 않는다.

### 6.5 파일 업로드 — presigned URL이 기본 (백엔드 가이드 §1과 짝)
파일 바이트는 API 서버를 거치지 않는다. **① 업로드 URL 발급 → ② 스토리지로 직접 PUT → ③ 완료 통지** 3단계다.
```ts
// ① 발급 — 일반 API 호출 (인증 포함)
const { uploadUrl, fileKey } = await apiClient.post<PresignRes>("/api/v1/uploads/presign", {
  fileName: file.name, contentType: file.type,
});
// ② 스토리지(S3 등)로 직접 PUT — apiClient를 쓰지 않는다
//    (presigned URL에 인증 헤더·credentials를 붙이면 서명 불일치/CORS 오류가 난다)
await fetch(uploadUrl, { method: "PUT", body: file, headers: { "Content-Type": file.type } });
// ③ 완료 통지 — 메타데이터만 서버로
await apiClient.post("/api/v1/uploads/complete", { fileKey });
```
`apiClient.upload`(multipart FormData, §6.3)는 서버가 바이트를 직접 받아야 하는 **예외**에서만 쓴다.

---

## 7. 환경변수 관리 ⭐

### 7.1 `NEXT_PUBLIC_`은 빌드 타임에 번들로 구워진다
`process.env.NEXT_PUBLIC_*`는 `next build` 시점에 **문자열 리터럴로 인라인**된다. 런타임 조회가 아니다.
```ts
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:9999"; // BE PORT 기본값(백엔드 가이드 §3)과 일치
```
**규칙**
- 브라우저에 보여도 되는 값만 `NEXT_PUBLIC_` 접두. **시크릿은 절대 `NEXT_PUBLIC_`에 넣지 않는다.**
- **동적 접근 금지** — `process.env[name]`이나 구조분해는 인라인 정적 분석을 깨서 브라우저에서 `undefined`가 된다. 항상 `process.env.NEXT_PUBLIC_X` 리터럴.
- ⚠️ **Docker 멀티 환경 주의:** `NEXT_PUBLIC_*`는 이미지 빌드 시점에 굳으므로 **한 이미지로 stage/prod를 다르게** 못 띄운다. 값이 바뀌면 web 이미지를 **재빌드**한다. (런타임 가변값이 필요하면 동적 렌더 Server Component에서 서버 `process.env`를 읽거나 런타임 주입 패턴을 쓴다.)

### 7.2 서버 시크릿은 `server-only`로 격리
- 시크릿을 읽는 모듈은 `import "server-only";`로 클라이언트 유입을 빌드 타임에 차단(§3.6).
- `.env*` 파일은 **프로젝트 루트**에 두고(`/src` 안은 무시됨), `.env*.local`은 `.gitignore`. `.env.example`만 커밋해 필요한 변수를 문서화한다.
- `NODE_ENV`에 커스텀 값(`staging`) 금지 — `development`/`production`/`test`만. 배포 티어는 별도 변수(`NEXT_PUBLIC_APP_ENV`)로.

> 📦 env가 `NEXT_PUBLIC_API_BASE_URL` 한 줌이면 위 `?? "http://localhost:9999"` 기본값으로 충분하다(베이스 레포). 서버 시크릿이 **여러 개**가 되어 부팅 시 누락을 즉시 실패시켜야 하면 `@t3-oss/env-nextjs` + zod 단일 검증 모듈을 도입한다 → [`§B4`](#b4-환경변수-fail-fast-검증--t3-ossenv-nextjs). (변수 한 줌에 미리 깔지 않는다.)

---

## 8. 하이드레이션 안전성 (서버 HTML ↔ 첫 클라 렌더) ⭐

서버가 만든 HTML과 클라이언트 첫 렌더가 **달라지면** 하이드레이션 에러가 난다. 영속 상태(localStorage)·브라우저 전용 값이 주범이다.  
여기의 주제는 **불일치 방지**이지, 비즈니스 데이터 SSR이 아니다 — SPA식 vs SSR은 [`§B10`](#b10-렌더링-모델--spa--ssr).

### 8.1 Provider는 클라이언트, QueryClient는 마운트당 1회
```tsx
// providers.tsx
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

### 8.3 하이드레이션 안전 규칙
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
재사용 로직·이펙트는 `hooks/use-xxx.ts`(파일 kebab, §2.3)로 추출한다.
```ts
// hooks/use-translations.ts — locale은 스토어, 사전은 호출부가 넘김 (§10.3)
export function useTranslations(dicts: Dicts) {
  const locale = useSettingsStore((s) => s.locale);
  return useMemo(() => makeT(dicts, locale), [dicts, locale]);
}
```
글로벌 i18n을 켠 화면에서만 쓰고, 단일 로케일이면 훅 자체를 두지 않는다(§10.3 opt-in).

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
- ✅ **2곳 이상**에서 같은 로직을 쓰는 순간 `helper/utils.ts` 또는 **표시/파싱이면 `helper/formatters.ts`**에 모은다(도메인 API는 `api/<domain>`).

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
한 페이지/컴포넌트 파일이 커지면 **역할과 책임 단위로 쪼갠다.** 한 파일은 **최대 500줄을 넘기지 않는다.** 분리 축은 §2.1 폴더 분류와 같다 — 표현(컴포넌트), 로직·상태(`hooks/useXxx.ts`, §9.2), 순수 계산(`helper/utils.ts` · `helper/formatters.ts`).

**규칙**
- 500줄을 넘기면 ① 화면 조각을 **별도 컴포넌트**로(§9.6), ② 상태·이펙트를 **커스텀 훅**으로(§9.2), ③ 순수 계산을 **유틸**로 뺀다.
- 단, **줄 수를 맞추려고 단일 호출 헬퍼를 만들지 않는다.** 분리는 **책임 경계**를 따르며, 참조처가 2곳 미만인 추출은 §9.5대로 인라인을 유지한다 — 500줄은 "무조건 쪼개라"가 아니라 "한 파일에 책임이 너무 뭉쳤는지 보라"는 신호다.
- 페이지가 비대하면 대개 §5.4(데이터 소유·로딩/null은 페이지, 표현은 하위 컴포넌트)대로 나누는 것만으로 충분히 작아진다.

### 9.9 신뢰할 수 없는 콘텐츠는 `streamdown`으로만 렌더한다
React는 JSX의 `{값}`을 **자동 이스케이프**하지만, `dangerouslySetInnerHTML`은 이 보호를 우회한다. 하우스에서는 **원시 HTML 주입 경로를 두지 않는다.**

**현재 스택과의 정합 (검증됨)**

| 하우스 스펙 | streamdown | 판정 |
|-------------|------------|------|
| React 19.2 | peer `react`/`react-dom` `^18 \|\| ^19` | ✅ |
| Next 16 App Router | 클라이언트 컴포넌트에서 사용 (스트림·인터랙션) | ✅ |
| Tailwind v4 | 공식: `globals.css`에 `@source`로 dist 스캔 + `clsx`/`tailwind-merge` | ✅ (설정 1줄 필수) |
| shadcn 토큰 (`--background` 등) | 디자인 토큰을 shadcn 변수에 맞춤 | ✅ (우리 init 산출물과 동일 계열) |
| 보안 방침 (DOMPurify 미사용) | `rehype-harden` 등 내장 harden | ✅ |

**마크다운이 필요할 때 (opt-in): `streamdown` 단일**
```bash
pnpm add streamdown
```

```css
/* src/styles/globals.css — Tailwind v4가 streamdown 유틸을 보게 함 (경로: CSS→node_modules) */
@import "tailwindcss";
/* apps/web + 루트 hoist 모노레포 예: 상대경로를 루트 node_modules에 맞게 조정 */
@source "../../node_modules/streamdown/dist/*.js";
```

```tsx
"use client";
import { Streamdown } from "streamdown";
import "streamdown/styles.css";

<Streamdown mode="static">{markdown}</Streamdown>
<Streamdown isAnimating={status === "streaming"}>{chunk}</Streamdown>
```

**규칙**
- 사용자·외부 본문은 **MD 문자열 → `Streamdown`** 만. `dangerouslySetInnerHTML` 금지.
- **`react-markdown` · `rehype-sanitize` · `isomorphic-dompurify`는 스택에 넣지 않는다.**
- 신뢰할 수 있는 고정 UI 카피는 JSX / §10.3 `t()` — MD 라이브러리 불필요.
- MD를 쓰는 앱만 `@source` + (선택) `streamdown/styles.css`를 켠다. 안 쓰면 패키지·`@source` 모두 생략.
- 플러그인(`@streamdown/code` 등)을 쓰면 **설치한 패키지마다** 해당 `@source`를 추가한다.
- 외부 URL을 `href`/`src`에 꽂을 때 `javascript:`·`data:` 스킴을 거른다.

---

## 10. 스타일링 · 디자인 시스템 · i18n

### 10.1 기준: Tailwind CSS v4 + shadcn/ui ⭐

신규 프로젝트의 **기본 UI 스택**은 Tailwind v4 + shadcn/ui다. shadcn은 npm에 잠긴 컴포넌트 라이브러리가 아니라 **소스 코드를 `atomics/ui`에 복사**하는 방식이다 — 소유권·커스터마이즈는 프로젝트에 있고, CLI로 추가·갱신한다.

**초기화**
```bash
# create-next-app 시 Tailwind 선택 권장. 기존 프로젝트면 Tailwind v4 + @/* 별칭을 먼저 맞춘 뒤:
pnpm dlx shadcn@latest init
# init 직후 components.json aliases를 §아래 하우스 값으로 수정 (§2.7)
# 모노레포 apps/web 기준이면 CLI 프롬프트/플래그로 앱 루트를 지정한다 (--monorepo 등).
```

**CLI 경로·별칭은 `components.json`으로 수정 가능** ([공식 docs](https://ui.shadcn.com/docs/components-json))
- `aliases.ui` — **`npx shadcn add`가 파일을 쓸 위치**. 하우스는 **`@/atomics/ui`**.
- `aliases.components` — CLI import rewrite·조합 루트. 하우스는 **`@/atomics/components`**.
- `aliases.utils` / `hooks` — 보조 파일 위치.
- `tailwind.css` — CSS 토큰을 주입할 파일 경로(우리 기본: `src/styles/globals.css`).
- 별칭은 **`tsconfig.json` `paths`(또는 `package.json#imports`)와 일치**해야 한다. CLI만 바꾸고 TS paths를 안 맞추면 빌드가 깨진다.
- **하우스 규칙:** shadcn·공용 조합을 **`atomics/` 아래로 통합**. 루트 `src/components/`는 만들지 않는다 (§2.7).

**권장 `components.json` 값 (요지)**
| 키 | 값 | 이유 |
|----|-----|------|
| `rsc` | `true` | App Router Server Components |
| `tsx` | `true` | TypeScript |
| `tailwind.config` | `""` (빈 문자열) | **Tailwind v4는 JS config 없음** — CSS-first |
| `tailwind.css` | `src/styles/globals.css` (또는 실제 경로) | 토큰·import 단일 파일 |
| `tailwind.cssVariables` | `true` | semantic 토큰(`background`/`primary`…) |
| `aliases.ui` | `@/atomics/ui` | CLI 생성물 → `atomics/ui` |
| `aliases.components` | `@/atomics/components` | 공용 조합 · CLI rewrite |
| `aliases.utils` | `@/helper/utils` | `cn()` — `src/lib` 쓰지 않음 |

```css
/* src/styles/globals.css — 형태 예시 (정확한 토큰은 init이 생성) */
@import "tailwindcss";
/* shadcn이 넣는 tw-animate 등 애니메이션 import는 CLI 산출을 따른다 */

@custom-variant dark (&:is(.dark *));

@theme inline {
  /* CSS 변수 → Tailwind 토큰 매핑 (init 산출물 유지) */
}

:root {
  /* OKLCH 등 semantic 변수 — 브랜드색만 프로젝트에서 조정 */
}
.dark {
  /* 다크 팔레트 */
}
```

```tsx
// app/layout.tsx — 전역 스타일은 루트에서 한 번만
import "@/styles/globals.css";
```

```ts
// helper/utils.ts — shadcn 표준. 클래스 병합은 여기만 통과
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

```ts
// helper/formatters.ts — 금액·환율·표시 문자열·파싱은 여기로만
export function formatKRW(amount: number): string {
  return new Intl.NumberFormat("ko-KR", { style: "currency", currency: "KRW" }).format(amount);
}
export function parseAmountInput(raw: string): number | null {
  const n = Number(raw.replace(/,/g, "").trim());
  return Number.isFinite(n) ? n : null;
}
// convertFx · formatPercent · formatDateTime 등도 이 파일에 모은다
```

**역할 분리 (충돌 방지의 전제)**

| 레이어 | 하는 일 | 하지 않는 일 |
|--------|---------|--------------|
| **Next** | 루트 `layout.tsx`에서 **글로벌 CSS를 1회 import** (App Router는 글로벌 CSS를 레이아웃/루트에서만 허용) | 페이지·컴포넌트에서 `globals.css` 재import |
| **Tailwind v4** | 그 CSS 안의 `@import "tailwindcss"` + PostCSS(`@tailwindcss/postcss`)로 유틸 생성 | v3식 `@tailwind base/components/utilities` 병행, 별도 `tailwind.config.js` content 스캔에 의존 |
| **shadcn** | **같은 CSS 파일**에 토큰(`:root`/`.dark`)·`@theme inline`·애니메이션 import를 주입. `components.json` → `tailwind.css`가 그 경로를 가리킴 | 두 번째 테마 CSS, v3 `tailwindcss-animate` 플러그인 재도입 |

즉 `layout`에 `globals.css`를 넣는 것은 **Tailwind 전용 스펙이 아니라 Next App Router 표준**이고, Tailwind·shadcn은 그 파일을 **단일 진입점**으로 공유한다. 충돌은 대개 “파일이 둘”이거나 “v3/v4·플러그인이 섞일 때” 난다.

**충돌 방지 체크리스트 (필수)**
1. **CSS 파일은 하나.** `src/styles/globals.css`만. `app/globals.css`와 이중 두지 않는다. `components.json`의 `tailwind.css` = 실제 import 경로와 **문자 그대로 동일**.
2. **진입 import는 루트 layout 한곳.** `import "@/styles/globals.css"` — 하위 layout/페이지/컴포넌트에서 다시 넣지 않는다.
3. **v4만.** `@import "tailwindcss"` 사용. `@tailwind base` 등과 **동시 사용 금지**. `tailwind.config.js/ts`는 비우거나 삭제하고 `components.json`의 `tailwind.config`는 `""`.
4. **init 산출물을 깨지 않는다.** `:root` / `.dark` / `@theme inline` / `@import "tw-animate-css"`(또는 CLI가 넣는 애니 import) / `@import "shadcn/tailwind.css"`(버전에 따라)는 **shadcn이 쓴 블록을 유지**하고, 브랜드 색·폰트 변수만 조정한다. 손으로 토큰 체계를 다시 짜지 않는다.
5. **애니메이션 이중 설치 금지.** v3 `tailwindcss-animate` + v4 `tw-animate-css`를 같이 쓰지 않는다. CLI가 넣은 쪽만.
6. **커스텀 CSS는 `@layer` 안.** `globals.css`에 레이어 밖 선택자 규칙을 쌓으면 Tailwind 유틸을 덮어쓴다 → 리셋·base만 `@layer base { … }`. 컴포넌트 전용 클래스/ID 스타일은 `globals`에 넣지 않는다.
7. **PostCSS는 `@tailwindcss/postcss`만.** 구 `tailwindcss` + `autoprefixer` 파이프와 섞지 않는다.
8. **다크모드는 class 하나.** `@custom-variant dark` + `.dark` 변수. `media` 전략과 `class`를 동시에 쓰지 않는다.
9. init **후** aliases(`@/atomics/ui` 등)를 바꾼다. CSS·토큰 경로는 init이 잡은 `tailwind.css`를 유지한 채 alias만 수정.
10. **`streamdown` 사용 시** `globals.css`에 `@source "…/streamdown/dist/*.js"`를 추가한다(§9.9). 없으면 유틸이 purge되어 스타일이 비어 보인다.

**규칙**
- **UI는 `atomics/`만.** `atomics/ui`=shadcn · `atomics/components`=공용 조합 · 도메인은 (스케일업 시) `features/*/components`. ui를 직접 대량 수정하기보다 `className`/`cn()`으로 확장한다.
- 프리미티브는 **필요할 때만** 추가한다: `pnpm dlx shadcn@latest add button`. 미리 전 카탈로그를 깔지 않는다.
- Dialog·Dropdown 등 인터랙션 컴포넌트는 생성물에 이미 `"use client"`가 있다. 서버 페이지에서 **import만** 하고, 페이지 전체를 클라이언트로 올리지 않는다(§3).
- 색·라디우스·폰트는 **`globals.css`의 CSS 변수 / `@theme`** 에서만 바꾼다. 컴포넌트마다 하드코딩 hex·`font-family` 문자열을 뿌리지 않는다. 폰트 패밀리는 **`@/styles/fonts` 싱글톤 → `--font-*` → `@theme`**(§2.9).

- 다크모드는 **`class` 전략** (`.dark`). 토글이 필요하면 `next-themes` + `"use client"` ThemeProvider를 Providers에 깊게 넣는다(§3.5·§8.1).
- PostCSS는 `@tailwindcss/postcss`만으로 충분하다. Tailwind v3식 `@tailwind base/components/utilities` 세 줄은 쓰지 않는다.
- ⚠️ **런타임 CSS-in-JS(styled-components·emotion)는 쓰지 않는다** — RSC와 비호환. 스타일은 Tailwind/CSS 변수만.
- CSS 청크 순서는 **JS import 순서**를 따른다. 전역 `globals.css` import는 루트 레이아웃 한곳 — import 자동 정렬이 순서를 흐트러뜨리지 않게 한다.

> 💡 v4의 이점은 **빠른 빌드·CSS-first 설정**이지 무조건 더 작은 번들이 아니다. `optimizePackageImports`에 `lucide-react` 등이 잡히는지 확인한다(§14).

### 10.2 대안 (예외적으로만)

기준 스택을 쓸 수 없을 때만 고려한다. **신규 하우스 보일러플레이트는 10.1을 기본으로 한다.**

| 방식 | 언제 |
|------|------|
| **vanilla CSS + 토큰** | 디자인 시스템이 이미 CSS 파일로 고정돼 있고 Tailwind 도입 비용이 클 때 |
| **CSS Modules** | 레거시/서드파티와 클래스 충돌을 국소 스코프로 막을 때 |
| **Tailwind만 (shadcn 없음)** | 초소형 랜딩·프로토타입 — 곧 UI 키트가 필요하면 10.1로 승격 |

### 10.3 i18n — 글로벌 서비스 **opt-in** (영문 키 · 화면 콜로케이션) ⭐

**기본값은 “번역 없음”이다.** 단일 로케일(예: ko만)이면 JSX에 문자열을 그대로 둔다. 다국어·국가별 UI가 **실제로 필요해질 때**만 아래 패턴을 켠다 — 미리 `next-intl`이나 중앙 JSON 카탈로그를 깔지 않는다.

#### 왜 라이브러리 키 체계를 기본으로 안 쓰나
`next-intl` 등 관례는 `t("home.hero.cta")`처럼 **의미 없는 키** → 사전 파일에서 레이어를 추적한다. 키가 무엇을 뜻하는지 화면과 떨어져 있어, 경로를 타고 확인하는 비용이 커진다.  
하우스 기본(opt-in)은 **영문 원문을 키로 쓰고**, 사전은 **그 화면 파일에 인라인(콜로케이션)** 한다.

#### 기준 패턴: `useTranslations` + 영문 키 + 스토어 locale
```ts
// hooks/use-translations.ts (또는 i18n/use-translations.ts) — 공유는 훅만
"use client";
import { useMemo } from "react";
import { useSettingsStore } from "@/store/settings-store"; // locale | country 등

type Dict = Record<string, string>;
type Dicts = { en?: Dict; ko?: Dict; [locale: string]: Dict | undefined };

/** JSX에서는 영어 문자열을 키로 넘긴다. 현재 locale 사전 → en → key 자체 순으로 폴백. */
export function useTranslations(dicts: Dicts) {
  const locale = useSettingsStore((s) => s.locale); // 유저 설정·전역 상태 (country 매핑도 여기)
  return useMemo(() => {
    const active = dicts[locale] ?? dicts.en;
    return (key: string, vars?: Record<string, string | number>) => {
      let raw = active?.[key] ?? dicts.en?.[key] ?? key;
      if (!vars) return raw;
      for (const [k, v] of Object.entries(vars)) {
        raw = raw.replaceAll(`{${k}}`, String(v));
      }
      return raw;
    };
  }, [dicts, locale]);
}
```

> 훅은 **locale만 스토어에서 읽고**, 사전은 **호출부가 인자로 넘긴다**. 보간은 공통 헬퍼로 빼도 된다.

```tsx
// features 또는 라우트 화면 — 사전을 같은 파일에 둔다 (권장)
"use client";
import { useTranslations } from "@/hooks/use-translations";

const en = {
  Hello: "Hello",
  "Save changes": "Save changes",
} as const;

const ko: Record<keyof typeof en, string> = {
  Hello: "안녕하세요",
  "Save changes": "변경 사항 저장",
};

export function SettingsHeader() {
  const t = useTranslations({ ko, en });
  return (
    <>
      <h1>{t("Hello")}</h1>
      <button type="button">{t("Save changes")}</button>
    </>
  );
}
```

**규칙**
- **Opt-in:** 글로벌/다국어 요구가 없으면 i18n 훅·사전·locale 스토어를 만들지 않는다.
- **키 = 영어 원문**(또는 en 사전의 값과 동일한 문자열). `home.cta.primary` 같은 opaque 키를 기본으로 쓰지 않는다.
- **사전은 사용 화면에 콜로케이션.** `const ko = { … }` / `const en = { … }`를 같은 파일(또는 같은 폴더의 `messages.ts` 한 파일)에 둔다. `i18n/locales/**` 트리를 타고 확인하는 중앙 카탈로그를 기본으로 두지 않는다.
- **공유는 훅·포맷터만.** `i18n/`(또는 `hooks/use-translations.ts`)에는 `useTranslations` · `interpolate` · `<html lang>` 동기화 정도만. 문장 사전 전체를 모으지 않는다.
- **locale 출처:** Zustand(또는 설정 스토어)의 `locale` / country→locale 매핑. 훅 안에서 구독하고, 변경 시 `<html lang>`을 맞춘다(§8 persist·hydration과 함께).
- **타입:** `en`을 `as const`로 두고 `ko`를 `Record<keyof typeof en, string>`로 맞추면 **화면 단위**로 키 누락을 컴파일 타임에 잡을 수 있다. 전역 `WebDictionaryKey` 유니온은 필수가 아니다.
- **폴백:** 활성 locale 없음 → `en` → **key 문자열 자체**(영문이 그대로 UI에 나옴).
- 여러 화면이 **동일 문장**을 반복하면 그때만 작은 공유 모듈로 끌어올린다(§9.5: 2곳 이상). 미리 공통 사전을 키우지 않는다.

#### Trade-off (알고 쓰기)

| 이득 | 비용 |
|------|------|
| 화면에서 문장·번역이 한눈에 보임 | 번역 대행/TMS용 JSON 추출이 약함 |
| opaque 키 추적 불필요 | 같은 영문 문구 복제 시 수정 누락 가능 → 2곳+면 공유 모듈 |
| 라이브러리 없음 · 스토어와 단순 결합 | ICU 복수·포맷·로케일 라우팅(`/en/…`)은 직접 또는 승격 필요 |
| 단일 로케일은 코드 경로 자체가 없음(opt-in) | SEO·정적 locale 세그먼트가 커지면 **next-intl 등으로 승격** |

#### 승격 조건 → `next-intl`
로케일 **URL 라우팅**, 메타데이터/SEO per-locale, ICU MessageFormat, 번역 파일·TMS가 **필요해지면** `next-intl`로 옮긴다 → [`§B9`](#b9-로케일-라우팅-i18n--next-intl).  
승격 후에는 **영문 키 콜로케이션 패턴과 병행하지 않는다**(§1 대체재 규칙).

---

## 11. 폼 & 접근성

### 11.1 폼: **네이티브 + zod** (기본) — RHF/shadcn Form은 예외 ⭐

하우스 기본은 **제어 컴포넌트(`useState`) + submit 시 zod parse**다. `react-hook-form`과 shadcn **`<Form>`**(내부가 RHF)는 **기본 스택에 넣지 않는다** — 로그인·회원가입·CRUD 한 장짜리에도 RHF 계층은 대체로 과하다.

```tsx
// ✅ 기준: shadcn은 Input/Label/Button만 — Form/FormField 미사용
"use client";
import { useState } from "react";
import { loginRequestSchema, type LoginRequest } from "@/api/auth/types";
import { login } from "@/api/auth";
import { Input } from "@/atomics/ui/input";
import { Label } from "@/atomics/ui/label";
import { Button } from "@/atomics/ui/button";

export function LoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const parsed = loginRequestSchema.safeParse({ email, password } satisfies LoginRequest);
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid");
      return;
    }
    setError(null);
    await login(parsed.data); // api/auth — 스키마 통과분만
  }

  return (
    <form onSubmit={onSubmit} noValidate>
      <Label htmlFor="email">Email</Label>
      <Input id="email" value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={!!error} />
      {/* … password, role="alert" 에러 (§11.3) */}
      <Button type="submit">Sign in</Button>
    </form>
  );
}
```

**규칙**
- **UI:** shadcn `Input` / `Label` / `Button` / `Checkbox` 등 **프리미티브만**. **`Form` · `FormField` · `FormMessage` · `useForm` 경로를 기본으로 쓰지 않는다** — 넣으면 RHF + resolvers가 따라온다.
- **검증:** submit(또는 blur 정책이 있으면 그때)에 **`api/<domain>/types.ts` request 스키마** `safeParse` / `parse`. 폼 전용 zod를 컴포넌트 옆에 새로 만들지 않는다(§6.4·§16).
- **상태:** 필드 수는 `useState`(또는 작은 객체 state)로 충분. 키 입력마다 전역 리렌더가 문제일 정도로 거대한 폼이 아니면 RHF를 끌어오지 않는다.
- submit 핸들러는 UI 상태를 정리한 뒤 **스키마 통과분**만 `api/<domain>/index.ts`에 넘긴다.
- JS 검증을 쓰면 `<form noValidate>`로 브라우저 기본 검증을 끄고 ARIA 피드백을 직접 책임진다(§11.3).

**RHF를 꺼도 되는 예외 (드묾)**  
필드 수십 개·필드 배열(`useFieldArray`)·다단계 마법사가 **동시에** 있고, 네이티브 state로 리렌더·등록 비용이 측정으로 증명될 때만 `react-hook-form` + `@hookform/resolvers/zod`를 검토한다. 그때도 **프로젝트 전역 기본으로 올리지 말고** 해당 화면만. shadcn `<Form>` 래퍼는 필수가 아니다 — RHF를 쓰더라도 Input에 `register`/`Controller`만 연결해도 된다.

> ⚠️ **충돌 방지:** “shadcn을 쓰니 Form도 깔자” → RHF 잠입. **프리미티브 ≠ Form 패키지.** 검증은 이미 최소 묶음의 **zod**로 한다.

> 📌 **RHF vs shadcn `<Form>` (검증)**  
> 역할이 **같지 않고 계층이 다르다.** shadcn `Form`은 별도 폼 엔진이 아니라 **RHF 위의 UI/a11y 래퍼**다(`Form`≈`FormProvider`, `FormField`≈`Controller` + Label/`aria-*` 배선).  
> - **범용성(엔진):** RHF ≫ shadcn Form — 등록·리렌더·field array·resolver는 전부 RHF. Form만으로는 동작하지 않는다.  
> - **범용성(UI 조합):** 네이티브/`Input`에 `register`만 붙이는 쪽이 Form 래퍼보다 자유롭다. Form은 `FormField`→`FormItem`→`FormControl` 패턴에 묶인다.  
> - **a11y 편의:** shadcn Form이 `aria-invalid`/`describedby`를 자동 주입 — 그 대가로 RHF 필수. 하우스는 같은 a11y를 §11.3대로 **직접** 단다.  
> 결론: Form을 쓴다 = RHF를 쓴다. “더 가벼운 shadcn Form만”은 없다. 하우스 기본은 **네이티브 + zod + 프리미티브**.


### 11.2 IME(한국어/일본어/중국어) 입력 보호 — 필수
조합 중 Enter로 글자를 확정할 때 폼이 조기 제출되는 버그를 막는다. **`e.nativeEvent.isComposing`** 을 검사한다(우리 레포 `requestSubmitOnEnter`).
```ts
export function requestSubmitOnEnter(e: KeyboardEvent<HTMLFormElement>, disabled = false) {
  if (disabled || e.key !== "Enter" || e.shiftKey || e.altKey) return;
  if (e.nativeEvent.isComposing) return;   // ← IME 조합 중이면 제출 안 함
  // ...
}
```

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

### 13.1 정적 메타데이터 (기준 구성)
```tsx
// app/layout.tsx — 정적 metadata (Server Component에서만)
import type { Metadata } from "next";
export const metadata: Metadata = {
  metadataBase: new URL("https://example.com"),                 // 상대 OG/canonical URL 해석 기준 (없으면 빌드 경고)
  title: { default: "App", template: "%s · App" },              // 자식 page의 title을 템플릿에 끼움 — 제품명으로 치환
  description: "…",
};
```

### 13.2 viewport/themeColor는 별도 export
`viewport`·`themeColor`·`colorScheme`은 **`metadata`에서 분리**됐다(Next 14+). `metadata` 안에 두면 deprecated 경고가 난다.
```tsx
import type { Viewport } from "next";
export const viewport: Viewport = { themeColor: "#0a0a0a", width: "device-width", initialScale: 1 };  // themeColor는 브랜드색으로 치환
```

**규칙**
- **`metadata`는 Server Component 전용**이다. `"use client"` 파일에서 export하면 무시되므로, metadata는 **서버 부모(layout/page)** 로 끌어올린다.
- `metadataBase`를 루트 레이아웃에 **한 번** 설정한다 — 상대 OG 이미지 URL이 절대 URL로 해석되고 경고가 사라진다.
- `viewport`/`themeColor`는 **`viewport` export**로 분리한다(§13.2). `metadata`에 넣지 않는다.

> 📦 우리 레포는 루트 `layout.tsx`에 **정적 `metadata`만** 둔다(순수 클라이언트 렌더). SEO가 중요한 **공개 페이지**(블로그·상세)가 생기면 그 라우트에만 동적 `generateMetadata` + 파일 기반 OG/sitemap/robots를 도입한다 → [`§B5`](#b5-동적-메타데이터--파일-기반-seo).

---

## 14. 성능

**규칙**
- **이미지는 `next/image`** + 명시적 `width`/`height`(또는 `fill` + `sizes`)로 CLS를 막는다. LCP 이미지 **한 장에만 `priority`**. 소스는 **`@/assets/images` static import**(§2.8) 또는 원격 URL. 원격 호스트는 `next.config`의 `remotePatterns`로 허용(`domains`는 deprecated).
- **커스텀 아이콘은 `@/assets/icons` 배럴**(§2.8). 범용 UI 아이콘은 **lucide-react**. `public/` URL로 UI 아이콘을 뿌리지 않는다.
- **폰트는 `next/font` 싱글톤** (`@/styles/fonts`, §2.9). 빌드 타임 셀프호스팅·`variable` + `@theme`. CDN `<link>`/`@import` 금지.
- **무거운 클라이언트 위젯**(에디터·차트·모달)은 `next/dynamic`으로 분할. `ssr: false`는 **클라이언트 컴포넌트 파일에서만** 가능(Server Component에서 쓰면 빌드 에러).
- **무거운 데이터→UI 변환**(마크다운 파싱·신택스 하이라이트)은 Server Component에서 처리해 라이브러리를 클라이언트 번들에서 뺀다.
- **`"use client"` 경계를 잎에 유지**(§3)하는 것이 가장 큰 번들 절감이다.
- 번들 분석을 정기적으로 한다. Next 16 기본 번들러는 **Turbopack**이므로, webpack 전용 `@next/bundle-analyzer`를 쓰려면 `next build --webpack`(또는 동등 옵션)으로 옵트아웃하거나 Turbopack 지원 분석 도구를 쓴다. 익스포트가 많은 아이콘/유틸 라이브러리는 `next.config`의 **`experimental.optimizePackageImports`** 에 등록(`lucide-react`·`date-fns` 등 다수는 기본 최적화됨).

---

## 15. 빌드 · 설정 · 모노레포

### 15.1 `next.config.ts` (또는 `.mjs`)
```ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // typedRoutes: true,
  // SVG → React 컴포넌트 (@/assets/icons 배럴용). Next 16 Turbopack 공식 패턴.
  turbopack: {
    rules: {
      "*.svg": {
        loaders: [{ loader: "@svgr/webpack", options: { icon: true } }],
        as: "*.js",
      },
    },
  },
};

export default nextConfig;
```
> `reactStrictMode: true`로 이펙트 이중 호출 등 잠재 버그를 개발 단계에서 드러낸다. Next 16은 **Turbopack이 `next dev`/`next build` 기본**이다. **구 `webpack()` SVGR 설정은 Turbopack에서 무시**되므로 `turbopack.rules`를 쓴다(§2.8). `webpack()` 키가 남아 있으면 기본 빌드가 실패할 수 있다 — 옮기거나 `next build --webpack`으로 옵트아웃. `@svgr/webpack`은 devDependency. **타입은 `src/types/svg.d.ts` + tsconfig include 순서**(§2.8·§15.2)가 짝이다 — config만으로는 TS/린트 에러가 남는다.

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
  "include": [
    "src/types/svg.d.ts",             // *.svg → FC — next-env보다 먼저 (§2.8)
    "next-env.d.ts",
    "src/**/*",
    ".next/types/**/*.ts"
  ]
}
```
**규칙**
- 신규 프로젝트는 **`strict: true`** (base에서 상속). `moduleResolution: "bundler"` + `isolatedModules`가 App Router 표준.
- **`next-env.d.ts`는 직접 수정·커밋하지 않는다**(자동 생성·덮어쓰기). 전역/모듈 타입은 `src/types/*.d.ts`에 두고 `include`에 추가. SVG는 **반드시 `next-env.d.ts`보다 앞에** 넣어 Next 기본 `any`를 덮는다(§2.8).
- 라우트 href를 컴파일 타임 검증하려면 `next.config`의 **`typedRoutes: true`**(최상위)를 켠다. (구 `experimental.typedRoutes`는 이전 메이저 이야기 — Next 16에서는 최상위 키를 쓴다.)

### 15.3 모노레포 (pnpm + Turborepo)
```
apps/web        # 이 가이드 (Next.js)
apps/api        # NestJS (NESTJS_CONVENTION_GUIDE.md)
packages/contracts  # 공유 타입 (§6.1)
```
**규칙**
- 공유 타입은 `packages/contracts`(`workspace:*`)로 참조. FE/BE 중복 정의 금지.
- 타임존·베이스 이미지·DB 이미지 버전 고정 등 빌드/배포 컨벤션은 백엔드 가이드 §10을 공유한다.
- **Node.js ≥ 20.9**, 패키지 매니저는 **pnpm**으로 BE와 통일한다.

### 15.4 린팅 & 포매팅
- **ESLint:** `eslint-config-next` + flat config(`eslint.config.mjs`)를 쓴다. Core Web Vitals·React Hooks 규칙을 포함한다. **Next 16에서 `next lint` 커맨드는 제거됐다** — CI/로컬은 `eslint` CLI를 직접 호출한다(예: `eslint .`).
- **import 순서:** §10.1의 경고대로 자동 import 정렬이 전역 CSS import 순서를 흐트러뜨릴 수 있다. 정렬 규칙을 쓰면 **전역 스타일 import는 한 진입점(루트 레이아웃)에 모아** 정렬 영향에서 분리한다.
- **포매팅:** Prettier 또는 Biome 중 하나를 택해 **포매팅과 린팅 책임을 분리**한다(ESLint=코드 품질, 포매터=스타일). 모노레포는 루트에 설정 1개 + `turbo run lint`로 캐시(§15.3).
- **타입 게이트:** `tsc --noEmit`(또는 `next build`)을 CI에서 린트와 함께 돌려 타입 에러를 머지 전에 막는다.

---

## 16. 테스트 컨벤션

**기준: Vitest로 API·훅·(폼) 객체 계약을 검증한다. UI/컴포넌트 렌더 테스트는 하지 않는다.**

의도적으로 제외하는 것:
- `@testing-library/react`로 컴포넌트 `render` / `userEvent` 상호작용
- `vitest-axe` 등 DOM a11y 단언
- 시각 회귀·스냅샷·레이아웃 테스트
- Playwright 등 **E2E/UI E2E** (필요해지면 프로젝트별로 별도 설계 — 부록)

접근성·폼 UX(라벨, 포커스)는 **구현 규칙(§11) + 코드 리뷰**로 지킨다. 폼의 **페이로드 객체**는 아래 객체 검증으로 커버한다.

**스택: Vitest + `environment: "node"`.** 테스트는 대상 옆에 콜로케이션(`types.test.ts`, `index.test.ts`, `useXxx.test.ts`). JSX를 렌더하지 않으므로 jsdom/`@vitejs/plugin-react`는 기본 묶음에 넣지 않는다.
```ts
// vitest.config.ts
import path from "node:path";
import { defineConfig } from "vitest/config";

export default defineConfig({
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  test: {
    globals: true,
    environment: "node",
    include: ["src/**/*.test.ts"],   // .tsx UI 테스트 파일을 의도적으로 포함하지 않음
  },
});
```

### 16.1 주력 대상: API · 훅 · 폼 객체

| 우선순위 | 대상 | 파일 | 검증 내용 |
|----------|------|------|-----------|
| **필수** | 도메인 **request / response 객체** | `api/<domain>/types.ts` (+ `types.test.ts`) | zod parse/reject, 키·타입 모양 |
| **필수(쓰기)** | 회원가입 · 로그인 · 생성 · 갱신 | 위 types + `index.ts` | 폼 submit에 쓰는 request, API가 기대하는 response |
| 주력 | API 함수 | `api/<domain>/index.ts` | 올바른 path/method/body로 호출하는지 (fetch mock) |
| 주력 | 쿼리/뮤테이션 훅 | `hooks/queries/*.ts` | queryKey, `mutationFn`이 API 모듈을 쓰는지, 성공 시 invalidate 접두 |

**폼 객체 검증은 필수다.** UI를 클릭하지 않는다. submit에 실릴 plain object가 `types.ts`의 request 스키마를 통과하는지·실패 케이스가 거절되는지 단언한다. 스키마 출처는 항상 `api/<domain>/types.ts`(또는 contracts 재export) — 테스트 전용 스키마를 만들지 않는다(§6.4·§11.1).

```ts
// api/auth/types.test.ts — 로그인 request/response 객체 검증 (필수 패턴)
import { loginRequestSchema, loginResponseSchema } from "./types";

describe("loginRequestSchema", () => {
  it("accepts a valid login payload", () => {
    const body = { email: "a@b.com", password: "password1" };
    expect(loginRequestSchema.parse(body)).toEqual(body);
  });
  it("rejects empty password", () => {
    expect(() => loginRequestSchema.parse({ email: "a@b.com", password: "" })).toThrow();
  });
});

describe("loginResponseSchema", () => {
  it("accepts API success shape", () => {
    const res = { accessToken: "tok", user: { id: "1", email: "a@b.com" } };
    expect(loginResponseSchema.parse(res)).toEqual(res);
  });
});
```

동일 패턴을 **register / createXxx / updateXxx**의 `*RequestSchema` · `*ResponseSchema`에 적용한다. 목록 조회(GET) response는 필요 시 추가하고, **바디 있는 쓰기(회원가입·로그인·생성·갱신)는 빠짐없이** 둔다.

```ts
// api/auth/index.test.ts — API 함수가 types의 객체를 그대로 보내는지
import { beforeEach, describe, expect, it, vi } from "vitest";

const post = vi.fn();
vi.mock("@/api/api-client", () => ({ apiClient: { post: (...args: unknown[]) => post(...args) } }));

describe("login", () => {
  beforeEach(() => { post.mockReset(); });
  it("POSTs LoginRequest body to /api/v1/auth/login", async () => {
    const { login } = await import("./index");
    const body = { email: "a@b.com", password: "password1" };
    post.mockResolvedValue({ accessToken: "tok", user: { id: "1", email: "a@b.com" } });
    await login(body);
    expect(post).toHaveBeenCalledWith("/api/v1/auth/login", body);
  });
});
```

```ts
// hooks/queries/useLogin.test.ts — 훅은 API 모듈에 위임 (DOM 없음)
// mutationFn / 인자 매핑만 검증. renderHook이 필요하면 로직을 순수 함수로 추출해 *.test.ts로 옮긴다.
```

### 16.2 그 밖의 로직 테스트 (선택)

| 대상 | 예 |
|------|-----|
| 순수 유틸 | `helper/utils.ts` · `helper/formatters.ts`(금액·환율·표시/파싱) |
| i18n (opt-in) | 화면 단위 `en`/`ko` 키 집합 동일 · opaque 키 카탈로그 없음 |
| query key 팩토리 | 키 배열·무효화 접두 형태 |

### 16.3 규칙

- **`*.test.tsx` / `render(<Component />)` 를 추가하지 않는다.**
- request/response 스키마·타입은 **`types.ts` / `index.ts`가 단일 출처**. 테스트·폼·훅이 각자 다른 모양을 정의하면 안 된다.
- 모듈 모킹은 **`vi.mock()` + `vi.hoisted()`**. 네트워크는 mock하고, 스토어에 묶인 UI는 테스트하지 않는다.
- 타이머가 있는 순수 로직만 `vi.useFakeTimers()` ↔ `vi.useRealTimers()`를 짝짓는다.
- CI 게이트: `vitest run` + `tsc --noEmit` (+ eslint). UI 테스트 job은 두지 않는다.
- **체크리스트 (쓰기 API마다):** `types.ts`에 Req/Res 스키마 → `types.test.ts`로 유효·무효 객체 → `index.ts` 호출 → (있으면) 훅이 index를 쓰는지.

---

## 17. 신규 프로젝트 셋업 체크리스트

새 프로젝트에 이 컨벤션을 적용할 때 순서:

- [ ] **의존성 설치** — §1의 최소 묶음 + 성격별 추가 (`next@16` · `react@19.2` 라인, Node ≥ 20.9)
- [ ] **tsconfig** — `strict: true`, `moduleResolution: bundler`, `isolatedModules`, next 플러그인, `@/*` 별칭 (§15.2)
- [ ] **next.config** — `reactStrictMode`, (선택) `typedRoutes`; Turbopack 기본 전제, 커스텀 webpack 시 `--webpack` (§15.1)
- [ ] **app 구조 + 라우트 그룹** — `(auth)`/`(app)` 셸 분리, 루트 레이아웃 1개, 레이아웃 세션 게이트, 동적 세그먼트(`[id]`/`[...slug]`)·필요 시 병렬/인터셉팅 라우트 (§2.2·§2.5·§2.6)
- [ ] **Providers** — `src/providers.tsx` `"use client"` 래퍼, `useState(() => makeQueryClient())`, I18n/Query 묶기 (§8.1)
- [ ] **상태 이원화** — 서버=TanStack Query, 클라이언트=Zustand, **공유·북마크 상태=URL**(`useSearchParams`/`nuqs`). 키 규약·invalidate 규칙 (§4·§4.3)
- [ ] **세션 부트스트랩 + 하이드레이션 게이트** — silent refresh, persist + `hasHydrated` (§8) · SPA식 vs SSR은 §B10
- [ ] **contracts + 도메인 API 모듈** — `api/api-client.ts`(`apiClient`) + `api/<domain>/{types,index}.ts`, camelCase wire (§6) · **회원가입/로그인/생성/갱신 request·response 스키마 필수** (§6.4)
- [ ] **helper · lib 금지** — `helper/utils.ts`(`cn`) + `helper/formatters.ts`(금액·환율·표시/파싱) · **`src/lib` 없음** · shadcn `aliases.utils`=`@/helper/utils` (§2.1·§10.1)
- [ ] **환경변수** — `NEXT_PUBLIC_` 빌드타임 인라인 이해, `server-only` 격리, `.env.example` (§7) · 시크릿 다수면 fail-fast 검증 (§B4)
- [ ] **에러·로딩 특수 파일** — `error.tsx`(`"use client"`)/`global-error`/`not-found`/`loading` + Suspense 입도 (§12) · 로딩·null은 데이터 소유 페이지에서 게이트, 하위는 non-null prop (§5.4)
- [ ] **메타데이터 · SEO** — 루트 정적 `metadata`+`metadataBase`+`viewport` (§13) · 공개 SEO 페이지면 `generateMetadata`/`sitemap`/OG (§B5)
- [ ] **스타일링 (Tailwind v4 + shadcn)** — CSS 파일 1개(`styles/globals.css`) · layout 1회 import · `components.json` `tailwind.css` 경로 일치 · v3 지시어/이중 animate 금지 · aliases `@/atomics/*` · `utils`=`@/helper/utils` (§10.1)
- [ ] **i18n (opt-in)** — 다국어 시에만: 영문 키 + 화면 콜로케이션 (§10.3) · URL/SEO/ICU면 §B9(`next-intl`)
- [ ] **폼 & 접근성** — 네이티브+zod(`types.ts` request) · shadcn Form/RHF 기본 금지 · IME·a11y 리뷰 (§11) — **UI 테스트 없음**
- [ ] **컴포넌트·훅 규칙** — 훅 JSX 미반환, render 헬퍼 남발 금지, 리스트 항목 컴포넌트화, 2곳 미만 유틸 인라인, 파생 동기화 이펙트 금지, 파일 500줄, MD는 `streamdown`만 (§9·§9.9)
- [ ] **공용 UI 통합** — 전부 `atomics/` (`ui`=shadcn · `components`=조합). 루트 `src/components/` 없음 (§2.7)
- [ ] **컴포넌트 네이밍** — 파일 kebab(`empty-state.tsx`) · export/JSX Pascal(`EmptyState`) · shadcn ui와 동일 (§2.3)
- [ ] **정적 에셋 · 아이콘** — `assets/icons` 배럴 + SVGR(`turbopack.rules`) + `src/types/svg.d.ts`(include 순서) + lucide 범용 (§2.8·§15.1·§15.2)
- [ ] **폰트 싱글톤** — `assets/fonts` + `@/styles/fonts`(`localFont` 1회), `--font-*` → `@theme`, 루트 `fontVariables` (§2.9)
- [ ] **성능 기본기** — `next/image`(assets static import), `next/font`(위 싱글톤), 잎 단위 `"use client"` (§14)
- [ ] **린팅·포매팅** — `eslint-config-next` + **`eslint` CLI**(`next lint` 제거됨), import-order, Prettier/Biome, CI `tsc --noEmit` 게이트 (§15.4)
- [ ] **테스트 셋업** — Vitest(`node`), API·훅·**폼 request/response 객체 검증 필수**(회원가입·로그인·생성·갱신), UI 렌더 없음 (§16)
- [ ] **모노레포 배선** — pnpm workspace + Turborepo, `packages/contracts` 참조 (§15.3)

---

## 부록: 의도적으로 제외한 것

이 가이드는 **재사용 가능한 뼈대**만 다룬다. 아래는 프로젝트마다 정책이 달라 별도 설계가 필요하다.
- 인증/인가 정책 중 **권한 모델**(역할·스코프) — 토큰 *저장 위치*(쿠키 Refresh + 메모리 Access)와 *갱신 형태*는 §4.2·§6·§8.2에서 본문 채택
- **브랜드 토큰의 실제 값**(최종 색·타이포 스케일) — 구조는 shadcn CSS 변수(§10.1), 수치·브랜딩은 프로젝트에서 채움
- 분석/추적(Analytics)·에러 리포팅 SDK 연동
- 본격 i18n 라우팅·TMS 워크플로우 — 베이스는 §10.3 · 승격은 §B9(`next-intl`)
- **UI/컴포넌트 테스트·E2E·시각 회귀** — 기준 스택에서 제외(§16). API·훅·폼 **request/response 객체** 검증은 필수
- 백엔드 계약·배포 인프라 — [`NESTJS_CONVENTION_GUIDE.md`](./NESTJS_CONVENTION_GUIDE.md) 참고

> 이 목록은 "누락"이 아니라 **결정 기록**이다. 리뷰에서 위 항목의 부재를 지적할 필요 없다 — 도입이 필요해지는 시점에 프로젝트 쪽에서 설계한다.

---

# Part B — 조건부 확장

Part A(베이스 컨벤션)가 **의도적으로 본문에서 뺀** 패턴을 모았다. 베이스가 추출된 레포(`apps/web`)는
**순수 클라이언트 렌더 + 별도 NestJS API** 모델이라 아래를 쓰지 않는다.

> ⚠️ **기본 상태는 "꺼짐"이다.** Part A는 무조건 적용하지만, Part B의 각 절은 맨 앞의
> **`도입 시점:`** 게이트를 통과했을 때만 연다. 작은 앱에 미리 깔면 과설계다.
> 절 단위로만 가져오며, 전부를 한꺼번에 적용하지 않는다.

> 📌 일부 절은 **추가가 아니라 교체**다 — §B2(Server Action)는 별도 API 서버가 없을 때,
> §B9(`next-intl`)는 베이스 §10.3을 걷어내고 갈아끼운다(병행 금지). 승격하면 베이스 쪽 규칙은 끈다.

---

## B1. 라우팅 레벨 가드 — `proxy.ts`

> **도입 시점:** 쿠키 세션 기반 인증, SSR 보호 라우트가 생길 때. (베이스 레포는 토큰이 클라이언트 소유라 `(app)` 레이아웃 세션 게이트로만 가드한다 — 베이스 §8.2.)

> **Next 16:** 구 `middleware.ts`는 **`proxy.ts`로 개명**됐다. 네트워크 경계를 명확히 하고, 기본 런타임은 **Node.js**다. `middleware.ts`(Edge)는 deprecated이며 향후 제거 예정 — 신규 코드는 `proxy.ts`를 쓴다.

요청이 라우트에 닿기 전(네트워크 경계)에서 처리할 일 — 미인증 리다이렉트, 로케일 분기, 헤더 주입 — 은 `src/proxy.ts`에 둔다. 레이아웃 가드(`(app)/layout.tsx`)와 역할이 다르다.
```ts
// src/proxy.ts
import { NextResponse, type NextRequest } from "next/server";

export function proxy(req: NextRequest) {
  if (!req.cookies.get("session")) return NextResponse.redirect(new URL("/login", req.url));
  return NextResponse.next();
}

export const config = { matcher: ["/((?!_next|api|.*\\..*).*)"] };  // 정적 자산·API 제외
```
**규칙**
- **레이아웃 가드 vs proxy:** 데이터·세션을 읽어 UI를 분기하면 **레이아웃/페이지**(서버 컴포넌트)에서, URL 진입 자체를 막거나 리다이렉트하면 **`proxy.ts`**에서 한다.
- proxy 인증은 **1차 방어선**일 뿐 실제 인가는 Server Component/Server Action/API에서 다시 확인한다(아래 §B2 보안 규칙). 쿠키 존재 여부만으로 신뢰하지 않는다.
- `matcher`로 `_next`·정적 자산·`api`를 제외해 불필요한 실행을 줄인다.
- 설정 플래그 이름도 따라간다(예: `skipMiddlewareUrlNormalize` → `skipProxyUrlNormalize`). 기존 프로젝트를 올릴 때는 `npx @next/codemod@canary upgrade latest`가 rename을 돕는다.

---

## B2. 서버에서 쓰기 — Server Action + React 19 폼 훅

> **도입 시점:** Next.js 자체 백엔드를 쓸 때(별도 API 서버가 없을 때). 별도 API 서버를 호출하면 베이스 §5.2의 **타입드 fetch + `useMutation`** 이 주력이고, 아래는 불필요하다.

### B2.1 Server Action vs 클라이언트 fetch
| 방식 | 언제 |
|------|------|
| **Server Action** (`"use server"`) | 폼 제출·표준 뮤테이션. POST 전용 + Origin/Host 검증으로 CSRF 방어, 캐시 재검증과 연동 |
| **클라이언트 fetch + `useMutation`** | 별도 API 서버를 호출하거나, 교차 컴포넌트 뮤테이션 상태/낙관적 롤백/재시도가 필요할 때 |

Next 자체 백엔드가 있다면 Server Action을 기본으로 한다.

### B2.2 Server Action 보안 규칙
모든 `"use server"` 함수는 **공개 HTTP 엔드포인트**다:
- 함수 맨 위에서 **인증·인가를 다시 확인**한다(proxy만 믿지 않는다).
- 인자를 **Zod 등으로 검증**한다(TS 타입은 런타임에 강제되지 않는다). 검증 실패는 `throw`하지 말고 `{ errors }`로 **반환**해 `useActionState`로 인라인 표시한다.
- `redirect()`/`notFound()`는 내부적으로 throw로 동작하므로 **`try/catch` 밖에서** 호출한다(catch가 삼킨다).
- 캐시 무효화는 `revalidateTag`(태그) 우선, 광범위 무효화에만 `revalidatePath`. **렌더 중 호출 금지** — Action/Route Handler에서만.
- **Next 16:** `revalidateTag`는 cacheLife 프로필이 필요하다 — 예: `revalidateTag("posts", "max")`. read-your-writes가 필요하면 `updateTag()`, 캐시 없이 새로고침은 `refresh()`.
- **`cookies()` / `headers()` / `draftMode()` / `params` / `searchParams`는 전부 async** — sync 접근은 Next 16에서 제거됐다. 반드시 `await`.

### B2.3 React 19 폼 훅
```tsx
"use client";
import { useActionState } from "react";       // ❗ useFormState(react-dom)는 deprecated
import { useFormStatus } from "react-dom";

function SubmitButton() {                      // 폼의 자식이어야 pending이 읽힌다
  const { pending } = useFormStatus();
  return <button disabled={pending}>{pending ? "저장 중…" : "저장"}</button>;
}

export function CreateForm() {
  const [state, action, isPending] = useActionState(createPost, null);  // [상태, 디스패처, pending]
  return (
    <form action={action}>
      <input name="title" />
      {state?.errors?.title && <p role="alert">{state.errors.title[0]}</p>}
      <SubmitButton />
    </form>
  );
}
```
> ⚠️ `useFormState`(from `react-dom`)는 React 19에서 **deprecated**(제거 아님) → `useActionState`(from `react`). 단, **폼의 자식 컴포넌트**에서 pending을 읽으려면 `useFormStatus`는 여전히 필요하다(둘은 상호보완).

---

## B3. SSR 프리페치 — `HydrationBoundary`

> **도입 시점:** **요청 시 서버에서 데이터를 채워** 첫 페인트 스피너를 없애고 싶을 때(렌더링 모델 전체는 §B10). 순수 클라이언트 렌더 앱(베이스)은 프리페치 없이 클라 `useQuery`만으로 충분하다.

서버 렌더 시 로딩 스피너를 없애려면 Server Component에서 prefetch 후 `HydrationBoundary`로 넘긴다. 서버 `QueryClient`는 **요청별**이어야 한다(모듈 싱글톤 금지 — 사용자 간 데이터 누수).
```tsx
const queryClient = getQueryClient();                       // 요청별 인스턴스
await queryClient.prefetchQuery(postsOptions);
return <HydrationBoundary state={dehydrate(queryClient)}><Posts /></HydrationBoundary>;
```
> 💡 프리페치한 데이터는 `useQuery`로도 즉시 표시된다. `useSuspenseQuery`는 추가로 **`data`가 절대 `undefined`가 아님**을 보장해 널 체크를 없앤다.

---

## B4. 환경변수 fail-fast 검증 — `@t3-oss/env-nextjs`

> **도입 시점:** 서버 시크릿이 여러 개일 때. env가 `NEXT_PUBLIC_API_BASE_URL` 한 줌이고 기본값이 있으면(베이스 레포) 한 줄 `?? default` 가드로 충분하고, 아래는 과설계다.

부팅 시 누락을 즉시 실패시키려면 **단일 검증 모듈**을 두고(예: `@t3-oss/env-nextjs` + `zod`), `next.config.ts`에서 import해 `next build` 단계에서 검증이 돌게 한다.
```ts
// src/env.ts — 단일 출처, 빌드 타임 검증
export const env = createEnv({
  server: { DATABASE_URL: z.string().url(), NODE_ENV: z.enum(["development","production","test"]) },
  client: { NEXT_PUBLIC_API_BASE_URL: z.string().url() },     // 번들에 인라인 — 시크릿 금지
  experimental__runtimeEnv: { NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL },
  emptyStringAsUndefined: true,                               // PORT= → default 적용 (NaN 방지)
});
```
**규칙**
- `process.env`를 코드 곳곳에서 직접 읽지 말고 **검증된 `env` 객체 하나**를 import한다(오타는 TS 에러).
- 시크릿을 읽는 모듈은 `import "server-only";`로 클라이언트 유입을 빌드 타임에 차단(베이스 §3.6).

---

## B5. 동적 메타데이터 · 파일 기반 SEO

> **도입 시점:** SEO가 중요한 **공개 페이지**(블로그·상세)가 생길 때. 인증 게이트 뒤 앱은 루트 `layout.tsx`의 정적 `metadata`만으로 충분하다(베이스 §13).

### B5.1 동적 메타데이터 — `generateMetadata`
```tsx
// app/posts/[id]/page.tsx — 동적: generateMetadata (Next 16: params는 Promise, await 필수)
import { cache } from "react";
const getPost = cache(async (id: string) => /* … */);   // page 렌더와 중복 fetch 제거

export async function generateMetadata(
  { params }: { params: Promise<{ id: string }> },
): Promise<Metadata> {
  const { id } = await params;
  const post = await getPost(id);                        // cache()로 page 본문과 결과 공유
  return { title: post.title, openGraph: { title: post.title } };
}
```

### B5.2 파일 기반 메타데이터
`app/` 안의 **약속된 파일명**이 자동으로 메타데이터가 된다 — 코드로 생성하거나 정적 파일로 둘 수 있다.

| 파일 | 역할 |
|------|------|
| `app/icon.png` · `app/apple-icon.png` | 파비콘 / 터치 아이콘 |
| `app/opengraph-image.(tsx\|png)` · `app/twitter-image.*` | OG / 트위터 카드 (동적은 `next/og`의 `ImageResponse`) |
| `app/sitemap.ts` | `sitemap()`이 URL 배열 반환 → `/sitemap.xml` |
| `app/robots.ts` | `robots()`가 규칙 반환 → `/robots.txt` |
| `app/manifest.ts` | PWA 매니페스트 |

**규칙**
- **`metadata`/`generateMetadata`는 Server Component 전용**이다. `"use client"` 파일에서 export하면 무시되므로, metadata는 **서버 부모(layout/page)** 로 끌어올린다.
- `generateMetadata`와 페이지 본문이 같은 데이터를 받으면 **React `cache()`** 로 감싸 요청 내 중복 fetch를 없앤다(베이스 §5.1).
- canonical은 `alternates: { canonical }`, 색인 제어는 `robots: { index, follow }`로 선언한다. `sitemap.ts`/`robots.ts`는 정적 파일 대신 **코드로** 둔다.

---

## B6. `queryOptions()` 팩토리

> **도입 시점:** 같은 쿼리 키를 `useQuery` + `prefetchQuery` + `invalidateQueries`가 **공유**하게 될 때(주로 SSR 프리페치 도입 후). 순수 클라이언트 렌더 + 키가 한 곳에서만 쓰이면 베이스 §4.1의 배열 키로 충분하다.

키 드리프트를 막으려면 `queryOptions()` 팩토리로 `queryKey`+`queryFn`+`staleTime`을 한곳에 모아 `useQuery`/`prefetchQuery`/`invalidateQueries`가 같은 키를 공유하게 한다.
```ts
import { queryOptions } from "@tanstack/react-query";

export const postsOptions = queryOptions({
  queryKey: ["posts"],
  queryFn: fetchPosts,
  staleTime: 30_000,
});
// useQuery(postsOptions) / queryClient.prefetchQuery(postsOptions) / invalidateQueries({ queryKey: postsOptions.queryKey })
```

---

## B7. 폴더 구조 스케일링 — 타입 기반에서 기능 기반으로

> **도입 시점:** 도메인이 십수 개로 늘어 `atomics/components`·`hooks/`가 수백 파일로 비대해지고, "이 파일이 어느 기능 소속인지" 찾기 어려워질 때. 도메인이 소수면 베이스 [§2.1](#2-디렉토리--네이밍-컨벤션-)의 **타입 기반** 레이아웃으로 충분하다. 미리 쪼개지 않는다.

베이스 가이드는 코드를 **종류별**(`atomics/ui`, `atomics/components`, `hooks`, `store`, `api`, `helper`)로 모은다. 도메인이 늘면 한 기능을 고치는 데 폴더를 여러 곳 오가야 하고, 공유·도메인 UI 경계가 흐려진다. 이때 **기능/도메인 기반**으로 옮긴다 — 한 도메인의 UI·훅·쿼리·상태를 **한 폴더**에 모은다.

```
src/
├── app/                      # 여전히 라우팅 전용 — 특수 파일만 (베이스 §2.1)
├── features/
│   ├── meeting/
│   │   ├── components/       # 이 도메인 전용 UI
│   │   ├── hooks/            # 이 도메인 전용 훅
│   │   ├── api/              # 이 도메인 queryOptions (베이스 `src/api/<domain>`에서 이전·또는 재export)
│   │   ├── store/            # 이 도메인 전용 Zustand
│   │   ├── types.ts
│   │   └── index.ts          # public API — 밖에서는 이것만 import
│   └── auth/
│       └── …
├── atomics/
│   ├── ui/                   # shadcn 프리미티브 (베이스 §2.7 · §10.1)
│   └── components/           # 진짜 공유 조합 UI — 도메인 무관
├── hooks/                    # 진짜 공유 훅 (useT, useDebounce)
├── store/                    # 앱 전역 상태 (authStore 등)
├── api/
│   └── api-client.ts         # apiClient 싱글톤 — 도메인 무관 (베이스 §6.2)
└── helper/
    ├── utils.ts              # cn() 등 (베이스 §2.1)
    └── formatters.ts         # 금액·환율·표시/파싱 (베이스 §2.1)
```

**규칙**
- **기능 모듈은 서로의 내부를 깊게 import하지 않는다.** `features/a`가 `features/b/components/X`를 직접 당기면 경계가 무너진다. 각 feature는 `index.ts`로 **public API**만 노출하고, 교차 참조는 그 배럴만 통한다. ESLint `no-restricted-imports`(또는 `import/no-internal-modules`)로 deep import를 빌드에서 막는다.
- **"공유 vs 도메인" 판단은 소비자 수로 한다.** 두 개 이상 도메인이 쓰면 `atomics/components`(조합) 또는 `atomics/ui`(프리미티브)·공유 `hooks`/`api`/`helper`로, 한 도메인만 쓰면 그 feature 안에. **애매하면 feature 안에 두고**, 두 번째 소비자가 생기는 순간 끌어올린다(미리 공유화하지 않는다).
- **`app/`은 그대로 라우팅 전용.** 페이지는 얇게 유지하고 feature의 컴포넌트를 조합만 한다(베이스 §3.2). `features/`는 라우팅이 아니라 도메인 묶음이다.
- **라우트 1회성 코드는 `features/`가 아니다.** 한 라우트에서만 쓰는 컴포넌트는 베이스 §2.1대로 라우트 폴더 안 `_components/` 콜로케이션으로 충분하다. `features/`는 **여러 라우트가 공유하는 도메인**일 때만 만든다.
- **전환은 빅뱅이 아니다.** 가장 비대한 도메인 하나부터 `features/`로 떼어내고 점진 이주한다 — 타입 기반과 기능 기반이 한동안 공존해도 된다. `@/features/*` 별칭을 추가하면(`tsconfig`의 `paths`, 베이스 §2.4) import가 깔끔하다.

> 💡 베이스의 상태·페칭 규칙은 그대로다 — feature 안의 `api/`는 §B6의 `queryOptions()` 팩토리를, `store/`는 베이스 §4.2의 Zustand 규칙을 따른다. 폴더만 도메인별로 묶을 뿐 **레이어 규칙은 바뀌지 않는다.**

---

## B8. Cache Components (`"use cache"`)

> **도입 시점:** 서버에서 페이지·컴포넌트·함수를 **명시적으로** 캐시하고 싶을 때(공개 SEO 페이지, 부분 정적 셸). 베이스(클라 Query + 별도 API)만 쓰면 보통 불필요하다. SPA식 vs SSR은 §B10.

Next 16의 Cache Components는 암시적 fetch 캐시 대신 **`"use cache"` 옵트인**으로 캐시한다. `next.config`에서 켠다:
```ts
// next.config.ts
const nextConfig = { cacheComponents: true };
export default nextConfig;
```
구 `experimental.ppr` / `experimental.dynamicIO` 플래그는 제거됐다. PPR·캐시 모델이 바뀌므로, 예전 canary PPR에 의존 중이면 공식 Cache Components 마이그레이션 가이드를 따른 뒤 올린다.

---

## B9. 로케일 라우팅 i18n — `next-intl`

> **도입 시점:** `/en/...`·`/ko/...` 같은 **URL 로케일**, per-locale 메타데이터/SEO, ICU MessageFormat, 번역 파일·TMS 워크플로우가 **필요해질 때**.  
> 베이스는 라이브러리 없이 **영문 키 + 화면 콜로케이션 `useTranslations({ ko, en })` + 설정 스토어 locale**(베이스 §10.3). 단일 로케일·인앱 언어 전환만이면 베이스로 충분하다 — 미리 `next-intl`을 깔지 않는다.

### 베이스 → 승격 시 규칙
- **병행 금지.** 영문 키 콜로케이션 훅과 `next-intl`의 `useTranslations`/`getTranslations`를 한 앱에 섞지 않는다(베이스 §1 대체재 규칙). 승격하면 화면 사전·커스텀 훅 경로를 걷어내고 next-intl로 통일한다.
- App Router에는 **빌트인 i18n 라우팅이 없다**(`next.config`의 `i18n` 키는 Pages Router 전용). 로케일 세그먼트·미들웨어/proxy 분기는 **next-intl(또는 동급) + 라우트 구조**로 만든다.
- 쿠키 세션·로케일 리다이렉트를 요청 경계에서 하면 베이스 가드와 맞춰 **`proxy.ts`**(§B1)와 역할을 나눈다 — next-intl 플러그인/미들웨어 문서의 Next 16(`proxy`) 명칭을 따른다.

### 채택 시 최소 골격 (요지)
공식 설치·App Router 가이드를 따른다. 하우스에서 고정할 것만:

| 구분 | 규칙 |
|------|------|
| Server Component | `getTranslations()` / `setRequestLocale()` (정적 렌더가 필요할 때) |
| Client Component | `useTranslations()` + `NextIntlClientProvider` |
| 메시지 | 로케일별 메시지 모듈(JSON/TS). **opaque 키**(`home.hero.cta`)가 기본이 됨 — 베이스 영문 키 철학과 다름을 팀과 합의 |
| SEO | 로케일별 `generateMetadata` — §B5와 함께 설계 |
| 설정 스토어 | UI locale을 URL/next-intl과 **이중 진실**로 두지 않는다. URL(또는 next-intl)이 소스가 되게 스토어를 맞추거나 제거 |

```tsx
// 개념 예시 — API·폴더명은 next-intl 현재 문서 기준
import { getTranslations, setRequestLocale } from "next-intl/server";

export default async function Page({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("Home");
  return <h1>{t("title")}</h1>;
}
```

> 📦 메시지 키 체계·네임스페이스·TMS 연동은 프로젝트 정책이다다(베이스 부록). 이 절은 **언제 next-intl로 승격할지·베이스와 무엇을 끊을지**만 고정한다.

---

## B10. 렌더링 모델 — SPA · SSR

> **도입 시점:** “데이터를 서버 HTML에 실을지(SSR), 클라에서만 채울지(SPA식)”를 라우트·제품 단위로 고정해야 할 때.  
> **프레임워크**는 베이스 §5.0: 순수 SPA → Vite+React / 확장 가능성 → Next. 이 절은 **Next를 고른 뒤** SPA식 vs SSR만 다룬다. Pages Router SSG 스펙은 **다루지 않는다**.

### B10.1 용어 (하우스)

| 말 | 의미 | 베이스 |
|----|------|--------|
| **SPA식 데이터 (CSR)** | 마운트 후 TanStack Query로 Nest API 호출. HTML에 비즈니스 데이터 없음 | ✅ 기본 |
| **Next RSC 셸** | Server Component로 레이아웃·가드·정적 UI HTML/스트림 | ✅ 기본 |
| **SSR** | 요청 시 서버가 데이터까지 넣어 HTML을 만듦 | ❌ 기본 아님 → §B10.3 · 프리필 §B3 |

> ⚠️ 베이스 §8 「하이드레이션」은 서버 HTML↔첫 클라 트리 **불일치 방지**이지, 데이터 SSR이 아니다.

### B10.2 SPA식 (베이스 기본) — 언제 유지하나
- `(app)` 뒤 CRUD·대시보드·인증 게이트 앱
- SEO가 HTML 본문 데이터에 거의 의존하지 않음
- 별도 Nest API + 클라 토큰/세션(베이스 전제)

**규칙:** 데이터 소유는 Query. 서버 SC에서 같은 도메인 데이터를 또 fetch해 **이중 진실**을 만들지 않는다. 셸만 서버, 데이터는 클라.

### B10.3 SSR — 요청마다 서버에서 데이터+HTML
**언제:** 쿠키/세션·개인화·매 요청 최신가가 필요하고, **첫 페인트에 데이터가 보여야** 할 때.

**동적 신호 (하나라도 있으면 SSR/동적 쪽에 가깝다)**
- `await cookies()` / `headers()` / `draftMode()`
- `searchParams` 의존
- `fetch(..., { cache: "no-store" })` 또는 비캐시 서버 호출
- `export const dynamic = "force-dynamic"`

**클라 Query와 같이 쓸 때** → §B3 `prefetchQuery` + `HydrationBoundary`(요청별 `QueryClient`).  
Query 없이 서버만 쓰면 SC에서 await 후 prop으로 내린다.

```tsx
export default async function Page() {
  const data = await fetch(url, { cache: "no-store" }).then((r) => r.json());
  return <Article data={data} />;
}
```

### B10.4 고르는 법

| 화면 | 선택 |
|------|------|
| `(app)` CRUD·대시보드 | **SPA식 데이터** (베이스) |
| 로그인·쿠키 필수 + 첫 HTML에 데이터 | **SSR** (± §B3) |
| 정적 셸 + 일부만 서버 동적 | §B8 Cache Components + Suspense (여지) |

라우트 단위로 섞을 수 있다. 베이스 라우트에 서버 페칭을 몰래 섞지 않는다.  
프레임워크(Vite vs Next)는 베이스 §5.0. Vite면 이 Part B도 적용 대상이 아니다.
