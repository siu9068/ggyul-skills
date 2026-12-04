# Next.js Baseline — the default answer for every undecided field

Use this **only** where discovery found no evidence (greenfield, or the app has no such screen yet). A
convention read from the target's code always wins over anything here. At Gate B2 these become the
*recommended first option* of an interview question, never a silent decision.

Assumed architecture: **Next.js 16 App Router + React 19.2 + TypeScript strict**, talking to a **separate
API server**, with **client-side fetching** and a **client-owned session**. Where a project instead uses
cookie sessions, SSR prefetch, or Next's own backend, the routing-guard, fetching, and API-client defaults
below change — say so at B2 rather than forcing this shape.

**Pin the target's real major version first.** The long-form convention guide is a **Next 15** document;
everything in it still applies on 16 except the rows marked below and the deltas in "Next 16 vs 15" at the
end of this file. On a Next 15 target, ignore that section entirely. Never write advice for a version the
project does not run.

> The long-form reasoning behind the house-sourced rows lives in
> [nextjs-convention-guide.md](nextjs-convention-guide.md); the patterns to reach for only once the app
> grows (middleware guards, Server Actions, SSR prefetch, env fail-fast, dynamic SEO, `queryOptions()`
> factories, feature-based folders) live in [nextjs-scaleup-guide.md](nextjs-scaleup-guide.md). Do not pull
> a scale-up pattern into a greenfield default — that guide exists to be reached for later, not installed
> up front.

## How to read the `src` column

Every default below is one of two things, and the difference matters when a user pushes back:

| mark | meaning | how to defend it at Gate B2 |
|---|---|---|
| **§N** | **House-verified.** Read from the source repo's committed convention guide at that section. | "This is how the reference repo actually does it." |
| **fill** | **Best-practice fill.** The guide is silent, so this is a recommended default, not an observed one. Most are justified in "Best-practice fills" below. | "The guide doesn't answer this; here's the reasoning and what would change it." |

A `fill` is not weaker advice — it is *differently sourced* advice. Say which one you are quoting. A skill
that presents a fill as house convention is lying to the next reader, and it will be believed.

**These marks are for the Gate B2 conversation; they never reach the generated Appendix A.** The target
has neither this file nor the convention guide, so "baseline §4.3" or "house baseline §8.1" written there
points at nothing (and one install cited sections that do not exist even here). In Appendix A a default
from this table is written as `assumed` plus its reason in one line, in the target's own words.

**A library named here is a default only where the target already installs it.** This file is the
fallback for fields with *no* evidence, and an absent dependency is evidence. The generated skill's ladder
puts an installed dependency before a new one, so on a target without `@tanstack/react-query` the
server-state default is the zero-dependency path (fetch in the server component, resolved props down; or
the project's own API client in a plain hook), and adding Query is a Gate B2 question that names the rung
it fails — never the recommended first option. Zustand the same: `useState`, URL state, or context until a
second screen needs the same client state. When the house default and the ladder disagree, **the ladder
wins** — a first screen that silently adds two packages is the exact thing the generated skill forbids.

## Defaults by discovery-checklist section

| § | Field | Baseline default | src |
|---|-------|------------------|-----|
| 1 | Structure | `src/` layout, `@/*` path alias, `strict: true`, `reactStrictMode: true` | §2.1, §15.2 |
| 1 | Version | Next **16** + React **19.2**; `typedRoutes: true` (stable, top-level in `next.config.ts`) | fill — see "Next 16 vs 15" |
| 2 | Route shells | route groups by shell — `(auth)` unauthenticated, `(app)` authenticated; exactly one root layout | §2.2 |
| 2 | Guard | session gate in the `(app)` layout (a client-owned token can't be read by middleware) | §2.5 |
| 3 | Client boundary | `"use client"` on leaves that need state/effects/handlers/browser APIs — never hoisted to the page | §3, §14 |
| 4 | Server state | **where `@tanstack/react-query` is installed:** TanStack Query; keys as module constants including every variable the fetch depends on. **Otherwise:** server-component fetch in `page.tsx`, resolved props down — adding Query is a Gate B2 line item, not the default | §4, §5.1 |
| 4 | Client state | **where `zustand` is installed:** a store per concern in `src/store/*Store.ts`; `useShallow` for object selectors. **Otherwise:** `useState` / URL state; no store until a second screen needs the same client state | §4, §2.3 |
| 4 | URL state | filters, paging, sort, active tab live in the query string, not in a store | §4.3 |
| 4 | Session token | access token in memory only; refresh via httpOnly cookie; never `localStorage` | §4.2, §8.2 |
| 5 | API client | one typed wrapper (`src/lib/api.ts`) with `apiGet<T>`, a typed `ApiError` carrying `status`, and single-flight refresh on 401 | §6.2 |
| 5 | Contract types | shared types in a `contracts` package (monorepo) or `src/types/api.ts` (single repo) | §6.1 |
| 5 | Wire casing | **read the project's client before assuming.** The reference repo converts camelCase↔snake_case in `lib/api.ts` alone; call sites only ever see camelCase | §6.3 |
| 5 | Error branching | branch on `err.status` via a typed `ApiError` (401 → sign-in, 500 → retry UI), never on message text | §12 |
| 6 | New components | route-local (`_components/`) by default; promote to shared at the **second** call site | fill |
| 6 | Props | explicit `interface XProps`; mutually exclusive variants as a discriminated union; no `React.FC` | §9.1 |
| 6 | File size | split by responsibility before ~500 lines | §9.8 |
| 7 | Styling | one system, chosen once. Tailwind v4 (`@theme` tokens), CSS Modules, or vanilla CSS + custom properties — never runtime CSS-in-JS, which is incompatible with server components | §10.1 |
| 7 | Token layering | primitive → semantic → component; screens reference semantic names only | fill |
| 7 | Page container | one centered max-width content wrapper per shell (e.g. `mx-auto w-full max-w-5xl px-6`), defined once in the shell layout — screens never re-invent their own width | fill |
| 7 | Table alignment | decided per column, header and cells **together**, uniformly across the table. House default: the header sits on **its column's own axis** — left over text cells, right over numeric cells + `tabular-nums`. A house that centres headers is a valid deliberate choice, but it is not the fill: an eval run that followed a centred fill literally put centred headers over right-aligned numbers, which the visual-defect checklist calls a defect. Recorded so the render check fails deviation from the rule rather than the choice itself | fill |
| 7 | Edge convention | cards, inputs, and table headers draw a resting 1px edge from the border token (`border border-border`, the shadcn name for the `--border` variable); table rows separate with `divide-y`; sections separate with spacing, not lines. An edge is drawn in every state and changes only colour | fill |
| 7 | Radius by element class | controls `rounded-md`, cards `rounded-lg`, overlays `rounded-xl` (the shadcn `--radius` ladder); nested = outer − padding. Radius, border, and every state background on the **same element** | fill |
| 7 | Interaction-state recipe | copy the kit `Button`'s strings verbatim once it exists; until then `hover:bg-accent`, `active:bg-accent/80` (colour, never `active:scale-*`), `focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring` (`outline` follows the radius in every current browser; `focus:` is reserved for text inputs), `disabled:pointer-events-none disabled:opacity-50`. Only the colour halves translate to another project's tokens — `outline-2`, `outline-offset-2` and `opacity-50` come from Tailwind's default **scale**, which most token sets do not replace, so the token rule must say which families it covers rather than flag them | fill |
| 7 | Density budget | a list row carries identity + status + 1–2 metrics + one action; everything else lives on the detail view or an expandable row | fill |
| 8 | Screen states | `loading.tsx` / `error.tsx` (`"use client"`) / `not-found.tsx` per segment; loading and empty gated **once** in the data-owning component, children take non-nullable props | §12, §5.1 |
| 9 | Forms | native `<form>` + `useState` when simple; React Hook Form + zod when validation gets real | §11.1 |
| 9 | IME | guard `e.nativeEvent.isComposing` before **any** Enter-to-confirm, not only form submit — required for Korean/Japanese/Chinese input. A form-shaped helper cannot reach an input with no `<form>` (modal save, inline title edit); those guard inline. Never add a `<form>` just to reach the helper | §11.2 |
| 9 | Form a11y | `useId` labels, `role="alert"` for errors, visible `:focus-visible` ring | §11.3 |
| 10 | i18n | typed dictionary keys (compile-time checked); `next-intl` once routing or ICU messages are needed | §10.2 |
| 12 | Tests | **two legitimate answers — see "The test bar fork" below.** Default offered first: Vitest + Testing Library + jsdom, colocated, role queries first | fill |
| 12 | Verify chain | `lint → tsc --noEmit → test → build`. On 16 the lint step is **`eslint .`** — `next lint` was removed | §15.4 + fill |

---

## The test bar fork

This is the one field where the reference repo and common frontend practice genuinely disagree, so it gets
its own section instead of a one-line default. **Ask it at Gate B2. Do not pick silently.**

**Option A — component tests (offered first for greenfield).** Vitest + `@testing-library/react` v16.1+ +
jsdom, colocated `Foo.test.tsx`, `getByRole` → `getByLabelText` → `getByText`, `getByTestId` last;
`userEvent.setup()` for interaction; async Server Components go to E2E because jsdom can't render them.

*Why offer it first for a new project:* the generated `screen-creator` builds leaf-first, and a leaf that
takes plain props is testable with **no mocks at all** — no provider, no network, no route. That is the
cheap, high-signal half of component testing, and it is what makes the leaf-first build order verifiable at
each step instead of only at the end. Role queries additionally make the a11y rules above enforceable
rather than aspirational.

**Option B — node-only unit tests + E2E (the reference repo's actual policy, §16).** Vitest with
`environment: "node"`, `include: ["**/*.test.ts"]`; test `lib/` (pure functions, the API client boundary),
`store/` (state transitions), `i18n/` (dictionary parity), and CSS contracts. Component and page render
tests are **forbidden**; UI and flows are verified by Playwright E2E.

*Why a team lands here:* the expensive half of component testing is the mock-heavy part — view components
that need a `QueryClientProvider`, a mocked API client, and a mocked store. Those tests break on refactors
that change nothing a user can see, and they give false confidence about integration the E2E would have
caught for real. Forbidding the whole category is a blunt rule, but it is a rule the team can hold, and it
avoids arguing about the line on every PR.

**How to decide at B2:** if the project already has Playwright and no RTL, take B — it is coherent and it is
theirs. If it has neither, offer A, because leaf tests are nearly free and the build order is designed
around them. Whatever is chosen, `{{TEST_CONVENTION_RULES}}` must record the project's **real** bar: the
template says "do not exceed the project's real test bar", and a skill that mandates tests the repo doesn't
write will contradict the very screen it points at as the reference.

---

## Best-practice fills — the reasoning

These have no answer in the long-form guide, so they are recommendations, not observations. Each one says
what would change the call, so a target project can overrule it with evidence rather than argument.

**Commonization threshold (§6 above).** The guide's "inline anything used in fewer than 2 places" is a rule
about *utility functions*, and applying it to components is wrong: a component with one call site is often
still worth its own file, because it isolates a render branch. The component rule is about *location*, not
existence — one call site means route-local, two means shared. Promote on the second, not in anticipation.
*Overrule it when:* the team already keeps single-use components in the shared folder. Record what they do
and note the tradeoff; do not impose a rule the codebase contradicts.

**Prop explosion.** More than ~8 props, or more than ~3 booleans, is the signal to split by role. This is a
heuristic, not a lint rule — the real signal is two sets of props that are never passed together.

**Design-token layering (§7 above).** Primitive (`--blue-600`) → semantic (`--color-primary`) → component
(`--button-bg`). Screens reference semantic names; only the token file references primitives. Without this
split, a rebrand touches every screen. *Overrule it when:* the project has a flat token set and fewer than
~30 tokens — the layering costs more than it saves until the palette is worth renaming.

**List/table screens.** The most common screen type and the guide is silent on it. Baseline: URL-owned
sort/filter/page state, an explicit empty state, a column definition kept beside the screen, row actions as
a shared component, and selection state as local state (it is not shareable — a shared selection is a bug
waiting for a second table).

**Layout composition (§7 above — container, table alignment, density).** The guide is silent on how a
screen *reads*, and an unstated default here is where generated screens get their "AI-built" look:
edge-to-edge sprawl, ragged headers, every API field on screen at once. The fills: one centered
max-width container per shell, defined in the shell layout so every screen inherits it rather than
choosing a width. Tables decide each column's alignment for header and cells *together*, uniformly
across the table — the house default is **each header on its column's own axis**: left over text
cells, right over numeric cells with `tabular-nums`. Centred headers is a valid deliberate
choice; what is non-negotiable is that the choice is made once, recorded, and followed by every column
— the render check (family I) fails deviation from the recorded rule, never the rule itself. The
density budget keeps a list row to what the row-level task needs (identity, status, a metric or two, one
action) and pushes the rest to the detail view — a column is added by an argument, not by existing in
the response type. *Overrule any of these when:* the project's existing screens demonstrate a different
convention — record that instead; these fills are for repos with no screen to learn from.

**Shared empty / error / skeleton components.** The guide covers *where* to gate these (once, in the
fetch owner — §5.1) but not whether the markup itself is shared. Define them once at the design-system
level. Every screen having its own "no data" markup is the most common source of visual drift in a
back-office app.

**Screen-level accessibility.** §11 covers forms only. A screen also needs: landmarks (`main`, `nav`),
headings in order with one `h1`, focus moved to the dialog on open and restored on close, live regions for
async status, and a visible focus ring. These are also what make role-based tests possible, so this fill and
the test fork above are the same decision seen twice.

**Overlays — partial.** The guide *does* cover the routing mechanics: route-driven modals via parallel +
intercepting routes when the modal deserves its own URL (§2.6), and a plain Zustand `isOpen` for simple
ones (§4). What it does not say is where the dialog component itself lives. Baseline: one app-level
dialog/toast provider. What is not acceptable is per-screen ad-hoc overlays, which stack unpredictably and
trap focus wrong.

**Permission-driven UI.** The guide's appendix explicitly defers the role model, so a screen skill must
decide the UI half: omit vs disable — **omit** for "you may never", **disable with a reason** for "not right
now". Treat the client check as UX only; the server check is the real one.

**Dates, numbers, timezone.** One formatting module. Decide explicitly whether timestamps render in UTC or
the viewer's zone — an unstated choice here produces bugs that only appear for users in other offsets.

**Client error reporting and analytics.** Whether `error.tsx` reports to a service (the guide covers
logging `error.digest` locally — §12 — but not shipping it anywhere), and the event naming convention if
the screen tracks anything.

**Responsive strategy.** Mobile-first or desktop-first, and which breakpoint tokens exist. The guide
mentions responsiveness only as a reason to migrate to Tailwind (§10.1). Unstated, every screen invents its
own breakpoints.

**Version drift.** Pin what the target actually runs — read `package.json`, do not infer from the docs it
happens to have. React 18 vs 19 changes real things (`ref` as a prop, form hooks); Next 15 vs 16 is the
table below.

---

## Next 16 vs 15 — the deltas that reach a screen

The convention guide is a Next 15 document. On a **Next 16** target these override it; on a Next 15 target
ignore this section. Verified against a running Next 16.2.6 app and the official upgrade guide.

| area | Next 15 | Next 16 | reaches a screen? |
|---|---|---|---|
| **Lint command** | `next lint` | **removed** — call `eslint .` directly | **Yes.** It is in the verify chain, so a generated skill that names `next lint` produces a Gate that can never close. |
| **ESLint config** | `.eslintrc.*` or flat | flat only: `defineConfig`/`globalIgnores` from `eslint/config`, `eslint-config-next/core-web-vitals` + `/typescript` subpaths. Delete legacy `.eslintrc.*` | Only via the chain. |
| **Dev server** | `next dev --turbo` opt-in | Turbopack is the default; drop `--turbo` | No — but do not copy a stale `--turbo` into scripts. |
| **`params` / `searchParams`** | Promise (15 kept a sync compat path) | Promise, **no sync fallback** — `const { id } = await params` in a server component, `use(params)` in a client one | **Yes.** Every dynamic-segment screen. |
| **`cookies()` / `headers()` / `draftMode()`** | async, sync deprecated | async only | Yes, wherever a screen reads them. |
| **Caching** | implicit App Router caching | opt-in **Cache Components** via the `"use cache"` directive | Yes, if the project opted in — read whether it did before advising anything about caching. |
| **PPR** | `experimental.ppr` | flag removed; folded into `experimental.cacheComponents` | Rarely. |
| **`typedRoutes`** | `experimental.typedRoutes` | stable, top-level in `next.config.ts` | Mildly — a typo'd `href` becomes a type error, which is worth having. |
| **`next/image`** | — | defaults changed | Yes, if the screen renders images: check the project's actual `next.config` rather than assuming. |

**Unchanged, and this is most of what a screen skill cares about:** route groups, layout nesting,
`loading.tsx` / `error.tsx` / `not-found.tsx`, the `"use client"` boundary, Server vs Client Components,
`useSearchParams` needing a Suspense boundary, metadata exports. Do not rewrite those sections for 16.

**Upgrading an existing target is not this skill's job.** If discovery finds a Next 15 app, generate a
Next 15 recipe. Mention `npx @next/codemod@canary upgrade latest` in the Brief if it seems useful, and
stop there — a bootstrap that migrates the framework under the user is doing something they did not ask
for and cannot review from a skill-generation report.

Sources: [Upgrading: Version 16](https://nextjs.org/docs/app/guides/upgrading/version-16) ·
[Next.js 16](https://nextjs.org/blog/next-16)
