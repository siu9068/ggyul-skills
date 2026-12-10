# Phase 6 · Client state — Zustand (§4, §4.2, §8.3)

State is split by **origin**, and that split removes most sync bugs by
construction:

| origin | owner | examples |
|---|---|---|
| server (remote data) | TanStack Query | lists, details, polling, post-mutation revalidation |
| client (browser-owned) | Zustand | session token, modal open/closed, UI preferences |
| URL (shareable, bookmarkable) | `useSearchParams` | filters, pagination, active tab, search, sort |

Never copy server data into Zustand. That creates a second source of truth that
drifts from the cache. When a Zustand value determines *what* to fetch, pass it
into the `queryKey` instead — then a change to it refetches automatically.

Likewise, state that must survive a refresh or be shareable via link belongs in
the URL, not in a store.

## `src/store/authStore.ts`

The session user type is **not declared here.** In a monorepo it comes from
`packages/contracts` — read what's actually in there (`UserSummary` in a repo
bootstrapped by `nestjs-bootstrap`) and import it. Declaring a third copy is how
`id: number` on the backend and `id: string` on the frontend coexist for a month
without a type error. Standalone repos have no contracts package, so the shape
lives in `src/api/types.ts` and is imported from there — one module either way.
A generated contracts package that exports no `UserSummary` (FastAPI) gets the alias
in `src/api/types.ts` too (api-layer.md).

```ts
import type { UserSummary } from "@app/contracts";   // standalone, or contracts without the name: "@/api/types" (api-layer.md)
import { create } from "zustand";

interface AuthState {
  accessToken: string | null;
  user: UserSummary | null;
  /** true once the initial silent refresh has settled (success or failure) */
  bootstrapped: boolean;
  setSession: (accessToken: string, user: UserSummary) => void;
  clear: () => void;
  setBootstrapped: (v: boolean) => void;
}

export const useAuthStore = create<AuthState>()((set) => ({
  accessToken: null,
  user: null,
  bootstrapped: false,
  // an established session is settled: SessionGate must not run its silent refresh over it
  setSession: (accessToken, user) => set({ accessToken, user, bootstrapped: true }),
  clear: () => set({ accessToken: null, user: null }),
  setBootstrapped: (v) => set({ bootstrapped: v }),
}));
```

**`setSession` also sets `bootstrapped`.** A login settles the session as surely as the silent
refresh does. Without it, the redirect after login mounts `SessionGate` with `bootstrapped: false`, the
gate runs the refresh again, and a refresh that fails (no cookie yet, or a backend without one) calls
`clear()` on the token the login just stored: the user lands on `/` and is bounced back to `/login`.

**The access token lives in memory only, and this is not negotiable.** Anything
in `localStorage` is readable by any script that gets injected into the page, so
a persisted token is an XSS payout. The refresh token is a httpOnly + Secure +
SameSite cookie that JS cannot read at all; the server manages it. A page reload
therefore starts with an empty token and recovers via one silent refresh (phase
7). That flow is what `bootstrapped` exists to gate.

Zustand v5 specifics worth remembering:

- Named import only — `import { create } from "zustand"`. There is no default
  export in v5.
- Selectors that build a new object or array need `useShallow`, because v5
  dropped the equality-function argument and a fresh reference every render
  re-renders forever:
  ```ts
  import { useShallow } from "zustand/shallow";
  const { a, b } = useStore(useShallow((s) => ({ a: s.a, b: s.b })));
  ```
- Module-singleton stores (`export const useStore = create(...)`) are safe here
  because the state is browser-owned and never rendered from server state. A
  store the *server* seeds per request would need the
  `createStore` + Context + `useState(() => createStore(init))` pattern instead,
  or requests would leak into each other.

## Persisted UI preference stores (only when needed)

Theme and locale are the legitimate `persist` cases. Two hydration hazards come
with it: `localStorage` doesn't exist during SSR, and rendering a persisted
value on the first client pass makes the DOM disagree with the server HTML.

```ts
const noopStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {} };

persist(
  (set) => ({ /* … */ }),
  {
    name: "ui-prefs",
    storage: createJSONStorage(() => (typeof window !== "undefined" ? localStorage : noopStorage)),
    partialize: (s) => ({ theme: s.theme }),          // only what's genuinely persistent
    onRehydrateStorage: () => (s) => s?.setHasHydrated(true),
  },
)
```

Consumers render a skeleton (or `null`) until `hasHydrated`. `skipHydration:
true` plus an explicit `store.persist.rehydrate()` in an effect is an equally
good alternative — either way the goal is "first client render === server HTML".

Don't create this store at bootstrap. Add it when the first preference exists.

## Gate

- `src/store/authStore.ts` exists and nothing in `src/store/` persists
  `accessToken` (`grep -rn "persist\|localStorage" src/store` should be empty at
  this point).
- `pnpm --filter web typecheck` exits 0.
