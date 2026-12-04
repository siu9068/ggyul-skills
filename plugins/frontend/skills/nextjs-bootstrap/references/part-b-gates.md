# Part B — conditional extensions (all OFF at bootstrap)

The convention splits itself in two on purpose. Part A is unconditional; Part B
is a set of patterns that are correct *later* and over-engineering *now*. The
base repo this convention was extracted from — client-rendered app behind an
auth gate, talking to a separate NestJS API — uses none of them.

**Scaffold none of these during bootstrap.** Read this table only when the user
describes a situation that trips one of the gates, and when it does, say which
gate they tripped before adding anything. "It's standard" is not a gate.

| § | Extension | Opens when | Replaces / adds |
|---|---|---|---|
| B1 | `src/proxy.ts` route guard | cookie-session auth, or an SSR-protected route where URL entry itself must be blocked | adds to the `(app)` layout gate. (Next 16 renamed `middleware.ts` → `proxy.ts`; the old name is deprecated) |
| B2 | Server Actions + React 19 form hooks | Next itself is the backend (no separate API server) | **replaces** the typed-fetch + `useMutation` path |
| B3 | SSR prefetch via `HydrationBoundary` | first paint must already show data | adds to client `useQuery`; needs a per-request `QueryClient` |
| B4 | `@t3-oss/env-nextjs` | several server secrets that must fail fast at boot | replaces the `?? default` guard |
| B5 | `generateMetadata` + file-based SEO | public SEO pages (blog, public detail) exist | adds to the root static `metadata` |
| B6 | `queryOptions()` factory | one key is shared by `useQuery` + `prefetchQuery` + `invalidateQueries` (usually after B3) | replaces bare array keys for those queries |
| B7 | `src/features/<domain>/` | a dozen-plus domains; `atomics/components` and `hooks/` have grown to hundreds of files | replaces type-based folders, incrementally — one domain at a time |
| B8 | Cache Components (`"use cache"`) | explicit server-side caching of pages/components is needed | adds `cacheComponents: true`; the old `experimental.ppr`/`dynamicIO` flags are gone |
| B9 | `next-intl` | locale URLs (`/en/…`), per-locale SEO, ICU messages, or a TMS workflow | **replaces** the base English-key colocated dictionaries — never run both |
| B10 | Per-route SSR | a route needs cookies/personalization in the first HTML | replaces SPA-style data on that route only |

Two of these are swaps rather than additions — B2 and B9. Promoting them means
removing the base pattern, not layering on top of it; running both at once is
where the two-sources-of-truth bugs come from.

The framework choice sits upstream of all of this: a UI that will never need
SSR, SEO HTML, or server functions should be Vite + React, and then neither this
convention nor this skill applies.
