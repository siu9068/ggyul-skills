# Phase 5 · App shell (§2.2, §3, §8.1, §12, §13)

`src/app/` is routing only. Everything shared (`atomics`, `hooks`, `store`,
`api`, `helper`) sits beside it under `src/`, not inside it.

## Route groups (§2.2)

```
src/app/
├── layout.tsx          # the one root layout: <html>/<body>, fonts, globals.css, Providers
├── error.tsx           # "use client" segment boundary
├── global-error.tsx    # catches root-layout errors — ships its own <html>/<body>
├── not-found.tsx
├── loading.tsx
├── (auth)/             # unauthenticated shell — no nav
│   └── layout.tsx
└── (app)/              # authenticated shell — session gate + nav
    ├── layout.tsx
    └── page.tsx
```

Group folders don't appear in the URL — they exist to give two areas different
layouts while keeping paths flat. Two routes must never resolve to the same
path (`(a)/about` + `(b)/about` is a build error).

**Delete `src/app/page.tsx` when you add `(app)/page.tsx`.** `create-next-app`
leaves a root page behind even with `--empty`, and since a group folder
contributes nothing to the URL, both files claim `/`. The build fails with a
duplicate-route error that names two paths looking nothing alike. Same check
applies to the generated `src/app/globals.css` if phase 4 moved it — a leftover
copy is the other half of this trap.

**One root layout.** Multiple `<html>` roots force a full page reload when
navigating between groups, which is only acceptable for genuinely separate sites
(marketing vs app).

## `src/app/layout.tsx`

```tsx
import type { Metadata, Viewport } from "next";
import { fontVariables } from "@/styles/fonts";
import { Providers } from "@/providers";
import "@/styles/globals.css";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000"),
  title: { default: "App", template: "%s · App" },
  description: "…",
};

export const viewport: Viewport = {
  themeColor: "#ffffff", // the light --background; a dark value here tints the browser bar on a white page
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko" className={fontVariables} suppressHydrationWarning>
      <body className="font-sans antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
```

Replace `"App"` and the theme color with the real product name and brand color —
a shipped `title: { default: "App" }` is a bug users can see.

`metadataBase` set once here makes relative OG/canonical URLs resolve and
silences the build warning. `viewport` / `themeColor` are a **separate export**;
inside `metadata` they're deprecated and ignored. Both are server-only — a
`"use client"` file exporting `metadata` silently does nothing, so metadata
always lives on the server parent.

## `src/providers.tsx` (§8.1)

```tsx
"use client";

import { useState, type ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

export function makeQueryClient() {
  return new QueryClient({ defaultOptions: { queries: { staleTime: 30_000 } } });
}

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(() => makeQueryClient());
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
```

`useState(() => …)` rather than a module-level client: on the server a shared
instance would leak one user's cached data into another user's request, and on
the client a new instance per render would throw the cache away. Keep the
wrapper thin (`{children}` only) so the static server output stays outside the
client boundary.

## Group layouts

```tsx
// src/app/(auth)/layout.tsx — centered, no navigation
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return <main className="flex min-h-svh items-center justify-center p-6">{children}</main>;
}
```

```tsx
// src/app/(app)/layout.tsx — phase 7 wraps this in <SessionGate>
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return <div className="min-h-svh">{children}</div>;
}
```

```tsx
// src/app/(app)/page.tsx — thin server page (§3.2)
export default function HomePage() {
  return <main className="p-6">Home</main>;
}
```

Pages stay server components with no directive. `"use client"` goes on the leaf
that needs state, effects, event handlers, or browser APIs — everything a client
file statically imports joins the client bundle with it.

## Error and loading files (§12)

```tsx
// src/app/error.tsx
"use client";

import { useEffect } from "react";
import { Button } from "@/atomics/ui/button";

export default function Error({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error("[digest]", error.digest);
  }, [error]);

  return (
    <div className="space-y-4 p-6">
      <p>문제가 발생했습니다.</p>
      <Button type="button" onClick={() => reset()}>다시 시도</Button>
    </div>
  );
}
```

```tsx
// src/app/global-error.tsx — the root layout's own errors land here, so it needs a document
"use client";

import { Button } from "@/atomics/ui/button";
// global-error replaces the root layout, so the layout's stylesheet import is gone with it
import "@/styles/globals.css";

export default function GlobalError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="ko">
      <body className="space-y-4 p-6 antialiased">
        <p>문제가 발생했습니다.</p>
        <Button type="button" onClick={() => reset()}>다시 시도</Button>
      </body>
    </html>
  );
}
```

```tsx
// src/app/not-found.tsx
export default function NotFound() {
  return <main className="p-6">페이지를 찾을 수 없습니다.</main>;
}
```

```tsx
// src/app/loading.tsx
export default function Loading() {
  return <div className="p-6">불러오는 중…</div>;
}
```

Two behaviors worth knowing before relying on these: `error.tsx` sits *below*
its own segment's `layout.tsx` in the tree, so it cannot catch that layout's
errors — those go to the parent segment or `global-error`. And in production a
Server Component's error message is generalized before it reaches the client, so
log `error.digest` (which matches the server log) rather than assuming
`error.message` names the cause.

`reset()` only clears the error state; it does not refetch server data. For a
fetch failure pair it with `router.refresh()`.

## Gate

- Exactly one file matches `src/app/layout.tsx` (no second root layout), and
  `src/app/page.tsx` is gone (it would collide with `(app)/page.tsx` on `/`).
- `error.tsx` and `global-error.tsx` both start with `"use client"`, and
  `global-error.tsx` renders `<html>`/`<body>`.
- `pnpm --filter web typecheck` still exits 0.
