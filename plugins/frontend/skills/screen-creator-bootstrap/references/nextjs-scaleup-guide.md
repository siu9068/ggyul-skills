# Next.js 확장 시 참고 — Scale-up Patterns

이 문서는 [`nextjs-convention-guide.md`](./nextjs-convention-guide.md)(베이스 컨벤션)가 **의도적으로 본문에서 뺀** 패턴을 모은 것이다.
베이스 가이드가 추출된 레포(`apps/web`)는 **순수 클라이언트 렌더 + 별도 NestJS API** 모델이라 아래 패턴을 쓰지 않는다. 앱이 커지거나 모델이 바뀌면(아래 "도입 시점" 참고) 그때 해당 섹션만 가져온다.

> 핵심: 작은 앱에 아래를 미리 깔면 과설계다. **필요해진 순간**에만 도입한다.

---

## 목차
1. [라우팅 레벨 가드 — `middleware.ts`](#1-라우팅-레벨-가드--middlewarets)
2. [서버에서 쓰기 — Server Action + React 19 폼 훅](#2-서버에서-쓰기--server-action--react-19-폼-훅)
3. [SSR 프리페치 — `HydrationBoundary`](#3-ssr-프리페치--hydrationboundary)
4. [환경변수 fail-fast 검증 — `@t3-oss/env-nextjs`](#4-환경변수-fail-fast-검증--t3-ossenv-nextjs)
5. [동적 메타데이터 · 파일 기반 SEO](#5-동적-메타데이터--파일-기반-seo)
6. [`queryOptions()` 팩토리](#6-queryoptions-팩토리)
7. [폴더 구조 스케일링 — 타입 기반에서 기능 기반으로](#7-폴더-구조-스케일링--타입-기반에서-기능-기반으로)

---

## 1. 라우팅 레벨 가드 — `middleware.ts`

> **도입 시점:** 쿠키 세션 기반 인증, SSR 보호 라우트가 생길 때. (베이스 레포는 토큰이 클라이언트 소유라 `(app)` 레이아웃 세션 게이트로만 가드한다 — 베이스 §8.2.)

요청이 라우트에 닿기 전(엣지)에서 처리할 일 — 미인증 리다이렉트, 로케일 분기, 헤더 주입 — 은 `src/middleware.ts`에 둔다. 레이아웃 가드(`(app)/layout.tsx`)와 역할이 다르다.
```ts
// src/middleware.ts
import { NextResponse, type NextRequest } from "next/server";
export function middleware(req: NextRequest) {
  if (!req.cookies.get("session")) return NextResponse.redirect(new URL("/login", req.url));
  return NextResponse.next();
}
export const config = { matcher: ["/((?!_next|api|.*\\..*).*)"] };  // 정적 자산·API 제외
```
**규칙**
- **레이아웃 가드 vs 미들웨어:** 데이터·세션을 읽어 UI를 분기하면 **레이아웃/페이지**(서버 컴포넌트)에서, URL 진입 자체를 막거나 리다이렉트하면 **미들웨어**에서 한다. 미들웨어는 엣지 런타임이라 Node API·무거운 로직·DB 직접 호출에 부적합하다.
- 미들웨어 인증은 **1차 방어선**일 뿐 실제 인가는 Server Component/Server Action/API에서 다시 확인한다(아래 §2 보안 규칙). 쿠키 존재 여부만으로 신뢰하지 않는다.
- `matcher`로 `_next`·정적 자산·`api`를 제외해 불필요한 실행을 줄인다.

---

## 2. 서버에서 쓰기 — Server Action + React 19 폼 훅

> **도입 시점:** Next.js 자체 백엔드를 쓸 때(별도 API 서버가 없을 때). 별도 API 서버를 호출하면 베이스 §5.3의 **타입드 fetch + `useMutation`** 이 주력이고, 아래는 불필요하다.

### 2.1 Server Action vs 클라이언트 fetch
| 방식 | 언제 |
|------|------|
| **Server Action** (`"use server"`) | 폼 제출·표준 뮤테이션. POST 전용 + Origin/Host 검증으로 CSRF 방어, 캐시 재검증과 연동 |
| **클라이언트 fetch + `useMutation`** | 별도 API 서버를 호출하거나, 교차 컴포넌트 뮤테이션 상태/낙관적 롤백/재시도가 필요할 때 |

Next 자체 백엔드가 있다면 Server Action을 기본으로 한다.

### 2.2 Server Action 보안 규칙
모든 `"use server"` 함수는 **공개 HTTP 엔드포인트**다:
- 함수 맨 위에서 **인증·인가를 다시 확인**한다(미들웨어만 믿지 않는다).
- 인자를 **Zod 등으로 검증**한다(TS 타입은 런타임에 강제되지 않는다). 검증 실패는 `throw`하지 말고 `{ errors }`로 **반환**해 `useActionState`로 인라인 표시한다.
- `redirect()`/`notFound()`는 내부적으로 throw로 동작하므로 **`try/catch` 밖에서** 호출한다(catch가 삼킨다).
- 캐시 무효화는 `revalidateTag`(외과적) 우선, 광범위 무효화에만 `revalidatePath`. (Next 15: 렌더 중 호출 금지 — Action/Route Handler에서만.)
- Next 15에서 `cookies()`/`headers()`는 **async** → `await` 필수.

### 2.3 React 19 폼 훅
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

## 3. SSR 프리페치 — `HydrationBoundary`

> **도입 시점:** 서버 렌더 시 로딩 스피너를 없애고 싶을 때. 순수 클라이언트 렌더 앱(베이스 레포)은 프리페치 없이 클라이언트에서만 `useQuery`로 충분하다.

서버 렌더 시 로딩 스피너를 없애려면 Server Component에서 prefetch 후 `HydrationBoundary`로 넘긴다. 서버 `QueryClient`는 **요청별**이어야 한다(모듈 싱글톤 금지 — 사용자 간 데이터 누수).
```tsx
const queryClient = getQueryClient();                       // 요청별 인스턴스
await queryClient.prefetchQuery(postsOptions);
return <HydrationBoundary state={dehydrate(queryClient)}><Posts /></HydrationBoundary>;
```
> 💡 프리페치한 데이터는 `useQuery`로도 즉시 표시된다. `useSuspenseQuery`는 추가로 **`data`가 절대 `undefined`가 아님**을 보장해 널 체크를 없앤다.

---

## 4. 환경변수 fail-fast 검증 — `@t3-oss/env-nextjs`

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

## 5. 동적 메타데이터 · 파일 기반 SEO

> **도입 시점:** SEO가 중요한 **공개 페이지**(블로그·상세)가 생길 때. 인증 게이트 뒤 앱은 루트 `layout.tsx`의 정적 `metadata`만으로 충분하다(베이스 §13).

### 5.1 동적 메타데이터 — `generateMetadata`
```tsx
// app/posts/[id]/page.tsx — 동적: generateMetadata (Next 15: params는 Promise)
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

### 5.2 파일 기반 메타데이터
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

## 6. `queryOptions()` 팩토리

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

## 7. 폴더 구조 스케일링 — 타입 기반에서 기능 기반으로

> **도입 시점:** 도메인이 십수 개로 늘어 `components/`·`hooks/`가 수백 파일로 비대해지고, "이 파일이 어느 기능 소속인지" 찾기 어려워질 때. 도메인이 소수면 베이스 [§2.1](./nextjs-convention-guide.md)의 **타입 기반** 레이아웃(`components`/`hooks`/`store`를 종류별로 모음)으로 충분하다. 미리 쪼개지 않는다.

베이스 가이드는 코드를 **종류별**(`components`, `hooks`, `store`, `lib`)로 모은다. 도메인이 늘면 한 기능을 고치는 데 폴더 4~5개를 오가야 하고, `components/`가 수백 파일로 부풀어 경계가 사라진다. 이때 **기능/도메인 기반**으로 옮긴다 — 한 도메인의 UI·훅·쿼리·상태를 **한 폴더**에 모은다.

```
src/
├── app/                      # 여전히 라우팅 전용 — 특수 파일만 (베이스 §2.1)
├── features/
│   ├── post/
│   │   ├── components/       # 이 도메인 전용 UI
│   │   ├── hooks/            # 이 도메인 전용 훅
│   │   ├── api/              # 이 도메인의 queryOptions/뮤테이션 (§6)
│   │   ├── store/            # 이 도메인 전용 Zustand
│   │   ├── types.ts
│   │   └── index.ts          # public API — 밖에서는 이것만 import
│   └── auth/
│       └── …
├── components/               # 진짜 공유 UI (Button, Pagination) — 도메인 무관
├── hooks/                    # 진짜 공유 훅 (useT, useDebounce)
├── store/                    # 앱 전역 상태 (authStore 등)
└── lib/                      # API 클라이언트·유틸 — 도메인 무관
```

**규칙**
- **기능 모듈은 서로의 내부를 깊게 import하지 않는다.** `features/a`가 `features/b/components/X`를 직접 당기면 경계가 무너진다. 각 feature는 `index.ts`로 **public API**만 노출하고, 교차 참조는 그 배럴만 통한다. ESLint `no-restricted-imports`(또는 `import/no-internal-modules`)로 deep import를 빌드에서 막는다.
- **"공유 vs 도메인" 판단은 소비자 수로 한다.** 두 개 이상 도메인이 쓰면 `src/` 직속 공유(`components`/`hooks`/`lib`)로, 한 도메인만 쓰면 그 feature 안에. **애매하면 feature 안에 두고**, 두 번째 소비자가 생기는 순간 끌어올린다(미리 공유화하지 않는다).
- **`app/`은 그대로 라우팅 전용.** 페이지는 얇게 유지하고 feature의 컴포넌트를 조합만 한다(베이스 §3.2). `features/`는 라우팅이 아니라 도메인 묶음이다.
- **라우트 1회성 코드는 `features/`가 아니다.** 한 라우트에서만 쓰는 컴포넌트는 베이스 §2.1대로 라우트 폴더 안 `_components/` 콜로케이션으로 충분하다. `features/`는 **여러 라우트가 공유하는 도메인**일 때만 만든다.
- **전환은 빅뱅이 아니다.** 가장 비대한 도메인 하나부터 `features/`로 떼어내고 점진 이주한다 — 타입 기반과 기능 기반이 한동안 공존해도 된다. `@/features/*` 별칭을 추가하면(`tsconfig`의 `paths`, 베이스 §2.4) import가 깔끔하다.

> 💡 베이스의 상태·페칭 규칙은 그대로다 — feature 안의 `api/`는 §6의 `queryOptions()` 팩토리를, `store/`는 베이스 §4.2의 Zustand 규칙을 따른다. 폴더만 도메인별로 묶을 뿐 **레이어 규칙은 바뀌지 않는다.**
