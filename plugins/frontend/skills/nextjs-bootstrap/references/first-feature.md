# Phase 9 · First feature — the auth seed (§6.4, §11, §16)

One vertical slice, chosen because login exercises every rule that's easy to get
wrong later: schema-owned validation, the domain API module, a mutation hook,
the thin-page/client-leaf split, IME safety, a11y wiring, and the mandatory
write-endpoint tests. Copying this shape is how the next ten screens stay
consistent.

It needs no running backend — the tests mock the client, and the form fails
gracefully against a dead endpoint.

```
src/
├── api/auth/
│   ├── types.ts         # request/response zod + inferred types — the single source
│   ├── index.ts         # login()
│   ├── types.test.ts    # required: valid accepted, invalid rejected
│   └── index.test.ts    # required: correct path/method/body
├── hooks/queries/
│   └── useLogin.ts          # useMutation → authStore.setSession
└── app/(auth)/login/
    ├── page.tsx                    # thin server page
    └── _components/login-form.tsx  # "use client" leaf
```

> **Hook files are camelCase (`useLogin.ts`), component files are kebab
> (`login-form.tsx`).** The two rules differ on purpose: a hook's filename
> mirrors the hook identifier it exports, which is what makes
> `@/hooks/queries/useLogin` readable at the import site. Stores follow the same
> logic (`authStore.ts`). Components stay kebab. If the target repo already does
> it another way, match the repo and say so in the report — consistency inside
> one codebase beats correctness imported from outside it.

## `src/api/auth/types.ts`

```ts
import type { UserSummary } from "@app/contracts";   // standalone, or contracts without the name: "@/api/types" (api-layer.md)
import { z } from "zod";

export const loginRequestSchema = z.object({
  email: z.string().email(),
  password: z.string().min(8, "비밀번호는 8자 이상이어야 합니다."),
});
export type LoginRequest = z.infer<typeof loginRequestSchema>;

/** The user shape is the contract's, not this file's. `satisfies` makes a
 *  backend-side change to UserSummary fail here at compile time. */
export const userSchema = z.object({
  id: z.number(),                    // ← match the contract; number in the Nest/TypeORM stack
  email: z.string().email(),
}) satisfies z.ZodType<UserSummary>;

/** What login and the silent refresh both return. */
export const sessionSchema = z.object({
  accessToken: z.string(),
  user: userSchema,
});
export const loginResponseSchema = sessionSchema;
export type LoginResponse = z.infer<typeof loginResponseSchema>;
```

**Read the actual contracts file before writing `userSchema`** — copy its field
types rather than assuming. `id: z.number()` above matches a
`@PrimaryGeneratedColumn()` entity, which is what `nestjs-bootstrap` produces;
a UUID backend makes it `z.string().uuid()`. The `satisfies` clause is the point
of the whole exercise: it's what turns "the contract exists" into "the contract
is enforced", and without a real consumer like this one the contracts package is
decoration.

Schema first, type derived — validation and types can't drift when one produces
the other. On zod 4 the current spelling of the email check is `z.email()`;
`z.string().email()` still works. Use whichever the installed version
documents, consistently.

## `src/api/auth/index.ts`

```ts
import { apiClient } from "@/api/api-client";
import { loginResponseSchema, type LoginRequest, type LoginResponse } from "./types";

export async function login(body: LoginRequest): Promise<LoginResponse> {
  return loginResponseSchema.parse(await apiClient.post<unknown>("/api/v1/auth/login", body, { skipAuthRetry: true }));
}
```

The domain module is the only place that touches `apiClient` and the only place
a path string appears.

## `src/hooks/queries/useLogin.ts`

```ts
"use client";

import { useMutation } from "@tanstack/react-query";
import { login } from "@/api/auth";
import type { LoginRequest } from "@/api/auth/types";
import { useAuthStore } from "@/store/authStore";

export function useLogin() {
  const setSession = useAuthStore((s) => s.setSession);
  return useMutation({
    mutationFn: (body: LoginRequest) => login(body),
    onSuccess: (res) => setSession(res.accessToken, res.user),
  });
}
```

The hook delegates; it never builds a path or calls `fetch`. Read pending state
as `isPending` — in Query v5 `isLoading` means something narrower than it used
to.

## `src/app/(auth)/login/page.tsx`

```tsx
import type { Metadata } from "next";
import { LoginForm } from "./_components/login-form";

export const metadata: Metadata = { title: "로그인" };

export default function LoginPage() {
  return (
    <div className="w-full max-w-sm space-y-6">
      <h1 className="text-2xl font-semibold">로그인</h1>
      <LoginForm />
    </div>
  );
}
```

## `src/app/(auth)/login/_components/login-form.tsx`

```tsx
"use client";

import { useId, useState, type FormEvent, type KeyboardEvent } from "react";
import { useRouter } from "next/navigation";
import { loginRequestSchema } from "@/api/auth/types";
import { useLogin } from "@/hooks/queries/useLogin";
import { Button } from "@/atomics/ui/button";
import { Input } from "@/atomics/ui/input";
import { Label } from "@/atomics/ui/label";

export function LoginForm() {
  const router = useRouter();
  const emailId = useId();
  const passwordId = useId();
  const errorId = useId();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const { mutateAsync, isPending } = useLogin();

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const parsed = loginRequestSchema.safeParse({ email, password });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "입력값을 확인해 주세요.");
      return;
    }
    setError(null);
    try {
      await mutateAsync(parsed.data);
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "로그인에 실패했습니다.");
    }
  }

  // Korean/Japanese/Chinese input: Enter confirms the composition. Without this
  // guard the form submits a half-typed value and the user loses their input.
  function onKeyDown(e: KeyboardEvent<HTMLFormElement>) {
    if (e.key === "Enter" && e.nativeEvent.isComposing) e.preventDefault();
  }

  return (
    <form onSubmit={onSubmit} onKeyDown={onKeyDown} noValidate className="w-full max-w-sm space-y-4">
      <div className="space-y-2">
        <Label htmlFor={emailId}>이메일</Label>
        <Input
          id={emailId}
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor={passwordId}>비밀번호</Label>
        <Input
          id={passwordId}
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
        />
      </div>

      {error && (
        <p id={errorId} role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}

      <Button type="submit" disabled={isPending}>
        {isPending ? "로그인 중…" : "로그인"}
      </Button>
    </form>
  );
}
```

What this form is demonstrating:

- **No react-hook-form, no shadcn `<Form>`** — `useState` plus one `safeParse`
  at submit. Primitives (`Input`/`Label`/`Button`) are shadcn; the form engine
  isn't.
- **Validation reuses the request schema.** A field renamed in `types.ts`
  breaks here immediately, which is the point. A form-local schema would let the
  two drift until production.
- **`noValidate`** because JS owns validation now — leaving browser validation
  on produces two competing error UIs.
- **A11y by hand:** `useId` for collision-free ids, `htmlFor` on every label,
  `aria-invalid` and `aria-describedby` only while an error exists,
  `role="alert"` so the message is announced.
- **The error message is text**, not just a red border — color alone isn't
  information.
- **`text-destructive` carries a contrast caveat.** Destructive/status tokens
  are usually picked for buttons, icons, and borders; as body text many fail
  WCAG AA (the classic shadcn red `#ef4444` measures 3.76:1 on white; 4.5:1 is
  required). Measure the theme's value once — if it fails, the design system
  names a darker error-text token and error copy uses that, while
  `--destructive` stays on icons, borders, and filled buttons.

## Tests

```ts
// src/api/auth/types.test.ts
import { describe, expect, it } from "vitest";
import { loginRequestSchema, loginResponseSchema } from "./types";

describe("loginRequestSchema", () => {
  it("accepts a valid login payload", () => {
    const body = { email: "a@b.com", password: "password1" };
    expect(loginRequestSchema.parse(body)).toEqual(body);
  });

  it("rejects a short password", () => {
    expect(() => loginRequestSchema.parse({ email: "a@b.com", password: "" })).toThrow();
  });

  it("rejects a malformed email", () => {
    expect(() => loginRequestSchema.parse({ email: "nope", password: "password1" })).toThrow();
  });
});

describe("loginResponseSchema", () => {
  it("accepts the API success shape", () => {
    const res = { accessToken: "tok", user: { id: 1, email: "a@b.com" } };
    expect(loginResponseSchema.parse(res)).toEqual(res);
  });
});
```

```ts
// src/api/auth/index.test.ts
import { beforeEach, describe, expect, it, vi } from "vitest";

const post = vi.fn();
vi.mock("@/api/api-client", () => ({
  apiClient: { post: (...args: unknown[]) => post(...args) },
}));

describe("login", () => {
  beforeEach(() => {
    post.mockReset();
  });

  it("POSTs the LoginRequest body to /api/v1/auth/login", async () => {
    const { login } = await import("./index");
    const body = { email: "a@b.com", password: "password1" };
    post.mockResolvedValue({ accessToken: "tok", user: { id: 1, email: "a@b.com" } });

    await login(body);

    expect(post).toHaveBeenCalledWith("/api/v1/auth/login", body, { skipAuthRetry: true });
  });

  it("rejects a response that does not match the session shape", async () => {
    const { login } = await import("./index");
    post.mockResolvedValue({ accessToken: "tok" });

    await expect(login({ email: "a@b.com", password: "password1" })).rejects.toThrow();
  });
});
```

The two cross-cutting rules phase 6 and 7 wrote get one test each, because nothing else fails when
they break — the app runs, and the user is logged out on the next page:

```ts
// src/store/authStore.test.ts
import { beforeEach, describe, expect, it } from "vitest";
import { useAuthStore } from "./authStore";

describe("authStore", () => {
  beforeEach(() => {
    useAuthStore.setState({ accessToken: null, user: null, bootstrapped: false });
  });

  it("marks the session bootstrapped when one is established", () => {
    // without this, SessionGate re-runs the refresh after login and its failure clears the new token
    useAuthStore.getState().setSession("tok", { id: 1, email: "a@example.com" });

    expect(useAuthStore.getState()).toMatchObject({ accessToken: "tok", bootstrapped: true });
  });
});
```

```ts
// src/api/api-client.test.ts
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiClient } from "./api-client";

const fetchMock = vi.fn();
vi.stubGlobal("fetch", fetchMock);

afterEach(() => {
  fetchMock.mockReset();
});

describe("apiClient", () => {
  it("sends credentials so the API's httpOnly refresh cookie is stored and sent cross-origin", async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));

    await apiClient.post("/api/v1/auth/login", { email: "a@example.com" });

    expect(fetchMock.mock.calls[0][1]).toMatchObject({ credentials: "include" });
  });

  it("does not refresh or retry rejected credentials", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 401 }));
    await expect(apiClient.post("/api/v1/auth/login", {}, { skipAuthRetry: true }))
      .rejects.toMatchObject({ status: 401 });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("carries the error code and the x-request-id of a failed request", async () => {
    const body = { statusCode: 404, code: "USER_NOT_FOUND", message: "사용자를 찾을 수 없습니다" };
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify(body), { status: 404, headers: { "x-request-id": "req-1" } }),
    );

    const err = await apiClient.get("/api/v1/user/1").catch((e: unknown) => e);

    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 404, code: "USER_NOT_FOUND", requestId: "req-1" });
  });
});
```

**Now replace the refresh cast in `src/api/api-client.ts`** (api-layer.md wrote it before this schema
existed). The refresh returns the same session shape as login, so it parses with the same schema, and a
malformed body throws into the `catch` that clears the session:

```ts
import { sessionSchema } from "@/api/auth/types";
// …inside refreshSessionOnce, replacing the `as { accessToken; user }` cast:
    const { accessToken, user } = sessionSchema.parse(await res.json());
```

Drop the `UserSummary` import from `api-client.ts` if nothing else there uses it, or lint fails on it.

Apply the same pair to every write endpoint added later — register, create,
update. Read endpoints get a response schema when the shape is worth pinning.

## Gate

- `pnpm --filter web test` — all tests pass.
- `pnpm --filter web typecheck` exits 0.
- The form imports its schema from `@/api/auth/types` (no second schema
  definition anywhere), and `login()` and the refresh both `parse` the response with it.
- `/login` renders in `pnpm dev`.
