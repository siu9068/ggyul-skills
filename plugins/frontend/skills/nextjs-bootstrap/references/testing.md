# Phase 8 · Test setup — Vitest (§16)

The convention tests **contracts, not pixels**: request/response schemas, API
functions, query/mutation hooks, and pure helpers. No component rendering, no
DOM assertions, no visual regression, no E2E. Accessibility and form UX are held
by the implementation rules in §11 plus code review — which is why phase 9's
form wires ARIA by hand rather than trusting a test to catch it.

That scope decision is what keeps the test dependency list to one package.

## `vitest.config.mts` (at `WEB_ROOT`)

```ts
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

export default defineConfig({
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  test: {
    globals: true,
    environment: "node",
    include: ["src/**/*.test.ts"],   // .tsx is excluded on purpose
  },
});
```

The `.mts` extension and `import.meta.url` are one decision: `.mts` is always
ESM, so this config resolves the same way whether or not the app's
`package.json` sets `"type": "module"`. The `__dirname` form works too, right up
until someone adds that field.

The `@` alias has to be repeated here — Vitest reads this config, not
`tsconfig.json`, so a missing alias shows up as "cannot resolve @/api/…" in
tests only. (`vite-tsconfig-paths` is the alternative if the alias list grows,
but with one alias the explicit line is less machinery.)

`environment: "node"` because nothing renders. `include` deliberately stops at
`.ts` so a stray `*.test.tsx` fails to run instead of quietly pulling jsdom into
the project.

## What gets a test

| priority | target | file | asserts |
|---|---|---|---|
| **required** | domain request/response objects | `api/<domain>/types.test.ts` | zod accepts valid, rejects invalid; key/type shape |
| **required** | writes — register, login, create, update | those types + `index.ts` | the object the form submits, the object the API returns |
| main | API functions | `api/<domain>/index.test.ts` | correct path, method, body (fetch or client mocked) |
| main | query/mutation hooks | `hooks/queries/*.test.ts` | queryKey, that `mutationFn` delegates to the API module, invalidate prefix |
| optional | pure helpers | `helper/*.test.ts` | formatters, parsers |

Every write endpoint gets schema tests — that's the checklist item, and it's
what makes the form/API/type triangle provable without touching UI. The schema
under test always comes from `api/<domain>/types.ts` (or a contracts re-export).
A test that defines its own copy of the schema tests nothing.

## Conventions

- Colocate: `types.test.ts` next to `types.ts`.
- Mock modules with `vi.mock()` (+ `vi.hoisted()` when the factory needs a
  variable). Network is always mocked.
- Pair `vi.useFakeTimers()` with `vi.useRealTimers()`, and only for pure
  timer logic.
- If a hook test seems to need `renderHook`, that's a signal the logic should be
  extracted into a pure function and tested there.
- CI gate is `vitest run` + `pnpm typecheck` + `eslint .`. There is no UI test job.

## Gate

`pnpm --filter web test` runs and reports. Zero tests is the expected result
here — phase 9 adds the first ones.
