# Phase 7 · API layer, session bootstrap, env (§6, §7, §8.2)

Every network call goes through one client. Components and hooks never call
`fetch` themselves — not because indirection is virtuous, but because auth
headers, 401 recovery, and error normalization have to happen in exactly one
place or they happen inconsistently in twenty.

## Where the shared error type comes from

- **Monorepo:** `packages/contracts`. Import `ApiErrorBody` from `@app/contracts`
  when the package exports it: the one phase 1 wrote does, and so does axum's
  alias-only `src/index.ts` (`ApiErrorBody`, `UserSummary`, `Paginated`,
  `PaginationMeta`). A generated package without those names (FastAPI's
  `"types": "src/api.d.ts"` exports only `components`/`paths`) stays untouched. Write
  the short names in `src/api/types.ts` as aliases of its schemas, and import from
  `@/api/types` wherever the snippets below say `@app/contracts`:

  ```ts
  // src/api/types.ts — short names for the generated contracts (`pnpm codegen:api`).
  // The backend owns these shapes; regenerate there, never edit packages/contracts.
  import type { components } from "@app/contracts";

  type Schemas = components["schemas"];

  // Use the schema names api.d.ts actually has (FastAPI's page meta is `PageMeta`).
  export type PaginationMeta = Schemas["PageMeta"];
  export interface Paginated<T> { data: T[]; pagination: PaginationMeta; }
  export type UserSummary = Schemas["ClientUserRes"];

  // FastAPI's error envelope is not in its OpenAPI document, so this one shape is
  // copied from the backend's exception handler. Alias it instead when a schema exists.
  export interface ApiErrorBody { code: string; message: string; detail?: unknown; }
  ```

  The client reads only `code` and `message` from the error body, so a body with no
  `path`, `statusCode` or `timestamp` works unchanged. Verified 2026-11-30: typecheck,
  tests and `next build` pass both ways, importing axum's names from `@app/contracts`
  and aliasing a types-only `api.d.ts` (with axum's schema names) in `src/api/types.ts`.
- **Standalone:** no contracts package — the same shapes live in
  `src/api/types.ts`, so promoting them to a contracts package later is a file
  move plus an import rewrite:

  ```ts
  // src/api/types.ts — the cross-boundary shapes, standalone edition.
  // Identical to what packages/contracts holds in the monorepo layout.
  export interface PaginationMeta { limit: number; offset: number; total: number; }
  export interface Paginated<T> { data: T[]; pagination: PaginationMeta; }

  export interface ApiErrorBody {
    statusCode: number;
    code?: string;               // machine-readable branch code
    message: string | string[];  // validation errors arrive as an array
    path: string;
    timestamp: string;
  }

  /** Session user. Match the API's actual id type — number for a serial PK,
   *  string for a UUID. Everything else imports this, never a second copy. */
  export interface UserSummary { id: number; email: string; }
  ```

  This file is **domain-agnostic**: only shapes that cross the network boundary
  and are used by more than one domain. Per-domain request/response types stay
  in `api/<domain>/types.ts` (§6.4).

## `src/api/api-client.ts`

```ts
import type { ApiErrorBody, UserSummary } from "@app/contracts";   // standalone, or contracts without the name: "@/api/types"
import { useAuthStore } from "@/store/authStore";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:9999";

export interface ApiRequestOptions {
  signal?: AbortSignal;
  headers?: Record<string, string>;
  /** Public endpoints such as login must not refresh and retry on a 401. */
  skipAuthRetry?: boolean;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public payload: unknown,
    message: string,
    /** the API's `x-request-id`, when it sends one: the error body carries no request id */
    public requestId?: string,
  ) {
    super(message);
    this.name = "ApiError";
    Object.setPrototypeOf(this, new.target.prototype);
  }

  /** machine-readable branch code from the backend's exception filter */
  get code(): string | undefined {
    return (this.payload as ApiErrorBody | undefined)?.code;
  }
}

async function toApiError(res: Response, context: string): Promise<ApiError> {
  let payload: unknown;
  try {
    payload = await res.json();
  } catch {
    // non-JSON error body (gateway HTML, empty 502) — keep payload undefined
  }
  const body = payload as ApiErrorBody | undefined;
  const message = Array.isArray(body?.message)
    ? body.message.join(", ")
    : (body?.message ?? `${context} failed (${res.status})`);
  return new ApiError(res.status, payload, message, res.headers.get("x-request-id") ?? undefined);
}

/* ---------- single-flight session refresh ---------- */

let refreshPromise: Promise<boolean> | null = null;

async function refreshSessionOnce(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
      method: "POST",
      credentials: "include", // sends the httpOnly refresh cookie
    });
    if (!res.ok) {
      useAuthStore.getState().clear();
      return false;
    }
    // typed cast until phase 9 writes `sessionSchema` (first-feature.md), which replaces it
    // with `sessionSchema.parse(...)`: a bare `await res.json()` is `any`
    const { accessToken, user } = (await res.json()) as {
      accessToken: string;
      user: UserSummary;
    };
    useAuthStore.getState().setSession(accessToken, user);
    return true;
  } catch {
    useAuthStore.getState().clear();
    return false;
  }
}

/** Concurrent 401s share one refresh — otherwise five parallel queries fire
 *  five refreshes and four of them race the rotated cookie into a logout. */
export function refreshSession(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = refreshSessionOnce().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

/* ---------- the single interceptor point ---------- */

async function apiFetch(
  path: string,
  init: RequestInit,
  options: ApiRequestOptions,
): Promise<Response> {
  const send = () => {
    const token = useAuthStore.getState().accessToken;
    return fetch(`${API_BASE_URL}${path}`, {
      ...init,
      // the API is another origin: without this the browser neither stores the httpOnly
      // refresh cookie a login response sets nor sends it back
      credentials: "include",
      signal: options.signal,
      headers: {
        ...(init.headers as Record<string, string> | undefined),
        ...options.headers,
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
    });
  };

  const res = await send();
  if (res.status !== 401 || options.skipAuthRetry) return res;

  const refreshed = await refreshSession();
  return refreshed ? send() : res;
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  options: ApiRequestOptions = {},
): Promise<T> {
  const res = await apiFetch(
    path,
    {
      method,
      body: body === undefined ? undefined : JSON.stringify(body),
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    },
    options,
  );
  if (!res.ok) throw await toApiError(res, `${method} ${path}`);
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

async function requestForm<T>(
  path: string,
  form: FormData,
  options: ApiRequestOptions = {},
): Promise<T> {
  // no Content-Type header: the browser sets the multipart boundary
  const res = await apiFetch(path, { method: "POST", body: form }, options);
  if (!res.ok) throw await toApiError(res, `POST ${path}`);
  return res.json() as Promise<T>;
}

export const apiClient = {
  get:    <T>(path: string, options?: ApiRequestOptions) => request<T>("GET", path, undefined, options),
  post:   <T>(path: string, body?: unknown, options?: ApiRequestOptions) => request<T>("POST", path, body, options),
  put:    <T>(path: string, body?: unknown, options?: ApiRequestOptions) => request<T>("PUT", path, body, options),
  patch:  <T>(path: string, body?: unknown, options?: ApiRequestOptions) => request<T>("PATCH", path, body, options),
  delete: <T>(path: string, options?: ApiRequestOptions) => request<T>("DELETE", path, undefined, options),
  /** multipart — only when the server must receive the bytes itself (see uploads below) */
  upload: <T>(path: string, form: FormData, options?: ApiRequestOptions) => requestForm<T>(path, form, options),
} as const;
```

### Rules this file encodes

- **`apiClient` is the only export used by callers.** No `apiGet`/`apiJson`
  siblings, no second instance.
- **Every request sends `credentials: "include"`.** The API is another origin (`localhost:9999`
  from a page on `localhost:3000`), so the login response's `Set-Cookie` for the refresh token is
  dropped unless the request that receives it carries credentials. The refresh call alone sending
  them is not enough: it can only send a cookie something stored first. The API must answer with
  `Access-Control-Allow-Credentials: true` and an explicit origin, which the house backends do.
- **Paths always start `/api/v1/…`** — the backend's global prefix plus URI
  version. A path without it hits a route that doesn't exist.
- **Generic in, typed out:** `apiClient.get<PostDetail>(…)`. No `any`.
- **Branch on `err.status` and `err.code`, never on message text.** Messages are
  copy; codes are contract.
- **camelCase on the wire in both directions**, so there is no case-conversion
  layer at all — `JSON.stringify(payload)` and `res.json()` go through
  untouched, and the contracts type *is* the wire shape. FormData field names
  match backend DTO properties too. A snake_case key showing up in a response is
  a backend bug, not something to paper over on the client.
- **Screens and hooks import `api/<domain>`, not `apiClient`.** Only the domain
  module imports the client.

### File uploads (§6.5)

Presigned URL is the default and `apiClient.upload` is the exception: ask the
API for an upload URL, `PUT` the bytes straight to storage with a bare `fetch`
(auth headers or credentials on a presigned URL break the signature and trip
CORS), then notify the API with the file key. Bytes never transit the API server.

## Session bootstrap gate (§8.2)

For a bare skeleton, skip the SessionGate and layout wrapper below. Render the shell
directly on `/`. Enable the gate together with the login route.

The access token is memory-only, so every reload starts logged-out-looking.
Branching to "unauthenticated" on the first render would bounce a logged-in
user to `/login` on every refresh. Instead, attempt one silent refresh and hold
the protected shell until it settles.

```tsx
// src/app/(app)/_components/session-gate.tsx
"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { refreshSession } from "@/api/api-client";
import { useAuthStore } from "@/store/authStore";

export function SessionGate({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const bootstrapped = useAuthStore((s) => s.bootstrapped);
  const accessToken = useAuthStore((s) => s.accessToken);

  // mount-once sync with the API session; skipped when a login already settled it
  useEffect(() => {
    if (useAuthStore.getState().bootstrapped) return;
    refreshSession().finally(() => useAuthStore.getState().setBootstrapped(true));
  }, []);

  useEffect(() => {
    if (bootstrapped && !accessToken) router.replace("/login");
  }, [bootstrapped, accessToken, router]);

  if (!bootstrapped) return null;      // same output on server and first client render
  return accessToken ? <>{children}</> : null;
}
```

Then wrap the authenticated shell (the layout stays a server component; only the
gate is a client leaf):

```tsx
// src/app/(app)/layout.tsx
import { SessionGate } from "./_components/session-gate";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-svh">
      <SessionGate>{children}</SessionGate>
    </div>
  );
}
```

`_components/` is excluded from routing by the leading underscore, which is also
why it can never collide with a future Next reserved filename.

**This gate hides UI; it does not authorize.** The server already rendered the
page before the client decided not to paint it, so the content still travels in
the RSC payload and is readable by anyone who looks at the response. That's
acceptable for a shell whose real data arrives later from the API — the base
convention's whole premise — but it means authorization has to be enforced by
the API on every request. Never let "the route is gated" stand in for "the
endpoint checks permissions", and don't render genuinely sensitive values in a
server component behind this gate.

## Environment (§7)

**One `.env`, at the repo root — never `apps/web/.env.local`.** In standalone mode the
repo root *is* `WEB_ROOT`, so this is where it already was; monorepo mode is the
change. `apps/web`, `apps/api`, and `docker-compose.yml` share the API port and the
base URL, and two files holding the same numbers drift into "the page loads but every
fetch 404s". Compose also interpolates `${VAR}` only from a `.env` next to itself
(infra.md), so a root file has to exist regardless.

In a monorepo the API bootstrap usually wrote that file first. **Append to it**; do
not create a second one and do not rewrite what is there:

```bash
# <repo root>/.env.example — committed; documents what the app needs
WEB_PORT=3000
NEXT_PUBLIC_API_BASE_URL=http://localhost:9999
NEXT_PUBLIC_SITE_URL=http://localhost:3000
```

**`WEB_PORT`, not `PORT`.** One file means one namespace, and `PORT` is the name that
bites: Next reads it directly, so an api-side `PORT=9999` in the shared file moves
`next dev`/`next start` off 3000 and the only symptom is `localhost:3000` not
answering while the container reports healthy. Nothing logs a conflict. Same rule for
`HOST`, `SECRET`, `DEBUG` — prefix anything a framework claims by convention. Compose
maps `WEB_PORT` onto the web service's own `PORT` (infra.md), which is where that name
is safe because it is scoped to one service. On the host, the `dev`/`start` scripts
read `WEB_PORT` from this file and pass it as `-p` (build-config.md); Next never reads
`WEB_PORT` by itself.

**Next does not read a parent-directory `.env`.** It only looks in `WEB_ROOT`, so in
monorepo mode the root file must be loaded explicitly in `next.config.ts`
(build-config.md). Skip that and every `NEXT_PUBLIC_*` silently falls back to its `??`
default — the app runs, pointed at the wrong API.

**Un-ignore the example file, or it never gets committed.** `create-next-app`
writes a blanket `.env*` into `WEB_ROOT/.gitignore`, which swallows
`.env.example` too — the file exists on disk, looks fine in the report, and is
invisible to everyone who clones the repo. The negation has to sit next to the file
it protects, so in monorepo mode put both at the **repo root**:

```gitignore
# env files (can opt-in for committing if needed)
.env*
!.env.example
```

`WEB_ROOT/.gitignore` keeps its blanket `.env*` with no negation — nothing there is
meant to be committed any more.

Verify rather than assume — but use the right command:

```bash
git check-ignore -q <repo root>/.env.example   # exit 1 = not ignored = correct
```

Not `check-ignore -v`: in verbose mode git reports the *matching pattern* and
exits 0 even when the match is the negation itself (`.gitignore:35:!.env.example`),
so a passing setup looks like a failing one. `git status --porcelain --ignored --
<path>` is the readable alternative — a `!!` prefix means ignored, `??` means
tracked-able.

- `.env` files live at the repo root, never inside `src/` and never per-app.
- `NEXT_PUBLIC_*` values are **inlined as string literals at build time**, not
  read at runtime. So `process.env[name]` or destructuring breaks the static
  replacement and yields `undefined` in the browser — always write the full
  literal `process.env.NEXT_PUBLIC_API_BASE_URL`.
- Same reason one Docker image can't serve staging and prod with different
  public values: changing them means rebuilding the web image.
- Never put a secret behind `NEXT_PUBLIC_`. A server-side secret goes in a
  module that starts with `import "server-only";`, which turns an accidental
  client import into a build error instead of a silent `undefined`.
- `NODE_ENV` stays `development` / `production` / `test`. Deployment tiers get
  their own variable (`NEXT_PUBLIC_APP_ENV`).

## Gate

- `apiClient` is the only network entry point exported from
  `src/api/api-client.ts` (grep for `export const api` / `export function api`).
- `refreshPromise` is module-scoped and shared — concurrent 401s must not each
  start a refresh.
- `apiFetch` passes `credentials: "include"`, and `setSession` sets `bootstrapped`
  (state.md) — phase 9's tests pin both.
- With the auth seed, `(app)` renders nothing until `bootstrapped` is true. A bare skeleton renders `/` without a login redirect.
- A **repo-root** `.env.example` exists, carries the `WEB_PORT` / `NEXT_PUBLIC_*`
  block, and is not gitignored (`git check-ignore -q <repo root>/.env.example`
  exits 1). No `apps/web/.env*` exists at all — not `.env.local`, not `.env.example`.
- The example contains no bare `PORT` (or `HOST`/`SECRET`/`DEBUG`).
- In monorepo mode, `next.config.ts` loads the root `.env` (build-config.md) —
  check by running `pnpm --filter web dev` with a changed
  `NEXT_PUBLIC_API_BASE_URL` and confirming the client uses the new host. With no seeded request, inspect the resolved client config instead.
- `pnpm --filter web typecheck` exits 0.
