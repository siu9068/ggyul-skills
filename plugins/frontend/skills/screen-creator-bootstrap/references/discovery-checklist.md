# Discovery Checklist — building the Frontend Project Recipe

This is the catalog of what the generated `screen-creator` and `component-checker` need to know about the
target project. Fill a **Discovery Profile** with one entry per field below. For each field record: the
**value**, the **evidence** (`file:line` you read it from), and a **status**
(`detected` / `uncertain` / `assumed` / `N/A`).

Read economically. The whole profile should come from: the manifest + tsconfig + the route tree + **one
representative screen read end-to-end** + the shared-component folder listing. If two fields disagree,
trust the code you actually read over the config.

**When a field can't be pinned from code, it becomes an interview question at Gate B2 — not a silent
guess.** Give the 2–3 real candidates you actually saw (or, if none exist, the baseline's convention plus
common alternatives), put the most-likely one first as the recommended default, and state in one line why
it's undetermined. Good: *"Data fetching — the sample screen fetches in a client hook, but `page.tsx` for
`/settings` fetches on the server; options: (a) client hook via TanStack Query [default], (b) server
component fetch, (c) depends on the screen."* Bad: a free-text *"how do you fetch data?"*.

Conversely, if a field has **zero evidence AND zero real alternatives** — the app simply has no such
screen yet (no list screen, no modal, single locale) — mark it `N/A: none` and skip it. **Interview
genuine decision forks, not absences.**

## Defects are not conventions — keep a separate list

Reading a screen end to end reliably turns up things that are wrong rather than conventional: a dependency
imported but not declared, a form with no submit handler, an unvalidated `res.json()` cast to a type, two
half-built auth mechanisms. None of the four statuses fits them — they are not conventions in any
evidentiary state — and a profile with nowhere to put them pushes the agent to either copy the defect as
convention or silently fix code it was not asked to touch.

Keep a **Findings** list beside the profile. For each: what you saw, `file:line`, and which recipe field it
touches. Then:

- **Do not fix it.** Fixing was not the ask, and a bootstrap that edits app code is doing something the
  user cannot review from the Brief.
- **Do not copy it.** Record the convention the project *intends*, and add a "do not copy this" note
  pointing at the defect, so the generated skill does not teach the bug to every future screen.
- **Report it in the Brief**, separately from conventions, so the distinction survives.

If a defect blocks a recipe decision — the two auth mechanisms case, where you cannot record how a screen
gets its token because the repo contradicts itself — that becomes a Gate B2 question, and the question
should say plainly that the code is ambiguous because it is broken, not because it is undecided.

## How to pick the representative screen

Find one existing screen that already goes from route to rendered data and, ideally, has a test. Prefer a
recently-touched, medium-complexity one — a list or detail screen beats the app's most elaborate
dashboard. Read every level of that ONE screen:

```
layout.tsx (the shell above it)
  └── page.tsx            ← route entry: server or client? where does data come from?
      └── data hook       ← useQuery / server fetch / action
          └── view component   ← the composite that lays the screen out
              └── one leaf     ← a presentational component it renders
                  └── its test ← how is a component tested here?
```

This single example is the backbone of the recipe — most fields below are filled from it.

---

## 1. Stack & tooling

| Field | Where to look |
|-------|---------------|
| Next.js **major** version + router (App vs Pages) | `package.json`, presence of `src/app/` vs `src/pages/`. **Record the major — it selects a delta set** |
| React version | `package.json` (19 changes `ref`-as-prop, `use()`, form hooks) |
| TypeScript + `strict` | `tsconfig.json` (and any `extends` base) |
| Path alias | `tsconfig.json` `paths` — usually `@/*` |
| Package manager | lockfile (`pnpm-lock.yaml`, `yarn.lock`, `package-lock.json`, `bun.lockb`) |
| Monorepo tool | `turbo.json`, `nx.json`, `pnpm-workspace.yaml`; where the web app lives (`apps/web`?) |
| Build/dev commands | `package.json` scripts |

> **Next 16 targets**: the long-form convention guide is a Next 15 document. Apply
> [`nextjs-baseline.md` "Next 16 vs 15"](nextjs-baseline.md#next-16-vs-15--the-deltas-that-reach-a-screen)
> on top of it. The one that bites hardest is `next lint` being **removed** — a verify chain that names it
> produces a generated skill whose Gate 3 can never close, and §12's "run them, don't just read them" rule
> is what catches it. Also confirm `params`/`searchParams` are awaited, since 16 dropped the sync path.

> **Pages Router projects**: record it and say so plainly in Appendix A. The generated skill's advice about
> route groups, `loading.tsx`, and server components does not apply — rewrite those sections for
> `getServerSideProps`/`_app.tsx` conventions instead of leaving App Router text in place.

**Do the imports resolve?** Reading `package.json` tells you what the project *declares*, not what it
*uses*. Diff the two — it is two commands and it catches a whole class of defect that no amount of
reading application code reveals:

```bash
# package names imported under the source root: strip relative paths and path aliases
# (./  ../  ~/  @/  #/), keep scoped packages, reduce deep imports to the package name
imports() {
  grep -rhoE "from ['\"][^'\"]+['\"]" "$1" --include='*.ts' --include='*.tsx' \
    | sed -E "s/^from ['\"]//; s/['\"]$//" \
    | grep -vE '^([.~]|@/|#/)' \
    | sed -E 's|^(@[^/]+/[^/]+).*|\1|; s|^([^@/][^/]*).*|\1|' | sort -u
}
declared() { node -e 'const p=require(process.argv[1]);
  console.log(Object.keys({...p.dependencies,...p.devDependencies}).sort().join("\n"))' "$2"; }

comm -23 <(imports src) <(declared . ./package.json)   # imported but never declared
```

Adjust `~/`, `@/` to whatever `tsconfig.json` `paths` actually defines — an alias left in the list reads
as an undeclared package.

Anything imported but not declared goes in the **Findings** list (above), not in the recipe. A clean
install fails on it, and it will look like the generated skill's fault the first time someone hits it.
`@types/*` gaps are the common invisible case — nothing in the application code hints at them.

## 2. Routing & shell structure

| Field | Where to look |
|-------|---------------|
| Route groups and what each means | `src/app/(*)/` folder names — e.g. `(auth)` vs `(app)` |
| Root layout count | how many `layout.tsx` render `<html>` |
| Where the auth guard lives | `middleware.ts` vs a session gate in a group `layout.tsx` |
| Dynamic segment style | `[id]`, `[...slug]`; are `params`/`searchParams` awaited (Next 15+)? |
| Parallel/intercepting routes in use | `@slot/` folders, `(.)` prefixes |
| Route-to-folder naming | kebab-case? nested by domain? |

## 3. Server / Client boundary

**The highest-leverage field in this whole checklist.** Getting it wrong means every generated screen
fights the codebase.

| Field | Where to look |
|-------|---------------|
| Is `page.tsx` typically a server or client component? | `"use client"` at the top of the representative `page.tsx` |
| Where does `"use client"` sit — page-level or leaf-level? | grep `"use client"` under the route folder and count |
| Provider wrapper | `providers.tsx` / `Providers` in root layout |
| Server-only isolation | `import "server-only"` usage |
| Data passed across the boundary | does the page pass serialized props down, or does the leaf fetch? |

## 4. State placement (server / client / URL)

| Field | Where to look |
|-------|---------------|
| Server-state library | `@tanstack/react-query` in deps; a `QueryClientProvider` |
| Query key convention | the representative screen's `useQuery` — literal array? key factory? constants module? |
| `staleTime` / invalidation idiom | `queryClient.invalidateQueries` call sites |
| Client-state library | `zustand`, `jotai`, Context, or plain `useState` |
| Store location + naming | `src/store/*Store.ts`? |
| What is persisted, and how | zustand `persist`, `localStorage` usage, SSR hydration guards |
| URL state | `useSearchParams`/`nuqs` for filters, paging, tabs — or is that in a store? |
| Where the session/token lives | memory store vs `localStorage` vs cookie |

> If filters/pagination live in a store rather than the URL, record that as the project's convention. The
> generated skill should follow the project, and may note the tradeoff — it must not silently "fix" it.

## 5. API communication

| Field | Where to look |
|-------|---------------|
| Central API client | `src/lib/api.ts` or similar — or do components call `fetch` directly? |
| Typed request helpers | `apiGet<T>` / `apiJson` generics, or axios instance |
| Shared contract types | a `packages/contracts` workspace, a local `types/api.ts`, or generated OpenAPI types |
| Wire key casing | camelCase both ways? snake_case with conversion in the client? **read an actual request body** |
| Error type & branching | a typed `ApiError` with `status`/`code`? how do call sites distinguish 401 from 500? |
| Auth header / refresh flow | how the token is attached; is there a single-flight refresh? |
| Base URL / env var | `NEXT_PUBLIC_API_BASE_URL` or equivalent |
| File upload idiom | presigned PUT vs multipart to the API |

## 6. Component structure & commonization (**core section**)

This is what makes the generated pair worth having. Be concrete.

| Field | Where to look |
|-------|---------------|
| Shared component folder(s) | `src/components/`, `src/components/ui/`, `src/atomics/{ui,components}/` (what `nextjs-bootstrap` scaffolds — it never creates `src/components/`), a `packages/ui` workspace |
| Route-local component convention | `_components/` inside route folders? colocated files? none? **If the repo shows none, this is an interview question, not an `N/A`** — see below |
| **Shared component inventory** | list each shared component: path · one-line role · rough import count · **house or vendored** |
| **Vendored UI kit** | `components.json` (shadcn) or an equivalent copy-in kit. Record **which folder holds it** |
| File & export naming | `PascalCase.tsx`? named vs default export? `index.ts` barrels? |
| Props typing idiom | explicit `interface XProps`? inline types? discriminated unions for variants? |
| Variant mechanism | `cva`/`tailwind-variants`, a `variant` prop with a class map, or none |
| Custom hook location & naming | `src/hooks/use*.ts` |
| Largest component files | anything already over ~500 lines is a signal about the project's real tolerance |

> Get the import count roughly right (`grep -rl "<ComponentName>" src \| wc -l`) — the generated skills use
> "used in ≥2 places" as the promotion threshold, so the counts are load-bearing, not decoration.

> **The route-local convention is the one field that hides between the two gates.** A repo with no
> route-local components looks like an absence, so it gets marked `N/A` and never interviewed — but it is
> a genuine fork (`_components/` subfolder vs colocated beside `page.tsx`), and every screen the
> generated skill builds has to put its files *somewhere*. The generation guide then fills
> `{{ROUTE_LOCAL_PATH}}` with "the convention you agreed at Gate B2", referring to an agreement the
> interview never solicited, and the value gets picked silently at generation time — after the only
> gate that could have asked. **Ask it whenever the repo shows no convention**, with colocation as the
> recommended default for a repo this small. This was caught by the first interactive run of Gate B2;
> six headless runs never surfaced it, because the non-interactive path is *supposed* to pick defaults
> silently and the missing question is invisible when every question is skipped.

> **Vendored kit components are exempt from the promotion/demotion threshold, and the recipe must say so.**
> A shadcn/ui `Button` was copied in from upstream, not extracted from this codebase. It lives in the
> shared folder because that is where the kit installs, not because it earned a second call site — so a
> single-use `Dialog` is **not** a demotion candidate, and two kit primitives that look alike are **not**
> a consolidation opportunity. Editing them is a deliberate fork of upstream, which is a decision the team
> makes, never a cleanup the audit proposes.
>
> Record the boundary explicitly — "`src/components/ui/` is vendored shadcn; `src/components/` is ours" —
> because it is invisible from the file tree and both generated skills need it: `screen-creator` reuses
> from the kit first and builds house components beside it, `component-checker` audits only the house
> half. Without the line, the audit's first pass proposes demoting the design system.

## 7. Design system & styling

**Answer two questions here, not one.** Conflating them is what makes this skill useless on a project
that already looks finished:

1. **Is there a token source?** → `absent` / `detected-thin` / `detected`. This governs the **write
   rule**, because a file someone filled in must never be overwritten.
2. **Is there an applied design worth harvesting?** → `none` / `harvestable`. This governs whether the
   **harvest** runs. A project with no token file and forty consistent hex values across its screens has
   a design system; it lives in the screens instead of in a file, and writing it down is the point.

The second question is the one the old binary never asked, and it is the common case: most repos with
real screens are `harvestable`, whatever their token source says.

| Field | Where to look |
|-------|---------------|
| Styling approach | Tailwind (which major version), CSS Modules, vanilla CSS + tokens, CSS-in-JS |
| **Token source** | `@theme` block in global CSS, `:root` custom properties, `tailwind.config.*`, `*.tokens.json` |
| **Applied design** | frequency-scan the source for repeated colors / spacing / class clusters / `variant=` names — the procedure is [design-harvest.md](design-harvest.md). Two or more **files** sharing a **raw** value (never a token reference — see design-harvest.md "What clears the bar") makes it `harvestable` |
| Token naming layers | raw values only, or primitive → semantic (`--color-brand-500` → `--color-primary`)? |
| Dark mode / theming | `class="dark"` strategy, `prefers-color-scheme`, a theme store |
| Global stylesheet entry | which file imports what, and where |
| Component catalog | `.storybook/`, a `/design` route, or none |
| shadcn/ui or another kit | `components.json`, `src/components/ui/` contents |
| Icon system | `lucide-react`, SVGR, inline SVG |
| **Hardcoded-value drift** | grep the representative screen for raw hex colors / raw `px` — how disciplined is it really? |
| **Spacing scale & breakpoints in use** | the `gap-*`/`p-*` steps (or `--space-*` vars) the representative screen actually uses, and the breakpoint prefixes it switches at. These fill `tokens.md`'s Spacing and Breakpoints tables; where the project has none, the generated skill falls back to `ui-defaults.md`'s scale — so an empty table is honest, an invented one is not |
| **Page container** | the outermost wrapper of the representative screen (or the shell layout above it): centered max-width (`mx-auto max-w-*`, a `.container` class, a layout component) or edge-to-edge? Record the exact class/component — it fills `{{LAYOUT_COMPOSITION_RULES}}` |
| **Table & list alignment** | open one table/list: which axis does each column's header sit on relative to its cells (left / center / mixed)? are numeric columns right-aligned with `tabular-nums`? A mixed answer is real drift — record what the *most recent* screen does and note the drift as a Finding |
| **Density norms** | count what a list row of the representative screen actually carries (columns, actions) and where secondary detail lives (detail route, expandable row, tooltip). This is the house's density budget — the generated skill holds new screens to it |
| **Edge conventions** | open the representative screen's card, input, and table: which border token and width draw the edge (`border border-border`? a `--color-border` var? none — spacing only?), and **which element classes draw one** (cards yes, sections no, table rows via `divide-y`). Record the exact class string per class. This fills `{{EDGE_STATE_RULES}}`; a screen that forgets one border is the single most-reported "looks unfinished" defect, and the generated skill can only enforce a rule that names the token |
| **Radius scale in use** | the `rounded-*` steps (or `--radius-*` vars) the screens actually use, and which element class takes which — control / card / overlay. Note whether nested elements follow inner = outer − padding, or repeat the outer radius (a Finding, not a rule) |
| **Interaction-state recipe** | from the kit's `Button`/`Input` (or the representative screen's), copy the **literal** class strings for hover, pressed (`active:`), `focus-visible:`, and disabled — do not paraphrase them, the generated skill pastes them. Record whether states and radius sit on the **same element**; a house pattern of a rounded wrapper around a state-bearing child is a Finding (pressed corners break). `focus:` in place of `focus-visible:` on buttons/links is a Finding too |

> **The two axes crossed.** The write rule never changes — create `docs/design-system/` only if it does
> not exist, never overwrite a file — but what gets written into a new folder, and whether a migration
> backlog is produced, depends on both answers:
>
> | token source | applied design `none` | applied design `harvestable` |
> |---|---|---|
> | `absent` (no token source at all) | seed the blank template; call it a starting point | seed **filled from the harvest** |
> | `detected-thin` (the core roles the screens actually render, of surface / text / primary / border / muted, have no tokens, so a repo that draws no borders is not thin for lacking a border token; primitives with no semantic layer included; a short list, say under ~8 values, is only a hint. A raw value for a role that has a token is drift, and a repeated value outside every existing role is a backlog row proposing a new token: both stay `detected`) | point Appendix A at it; name what is missing | seed the **semantic layer** the thin source lacks; never touch the source. **This is the case the old rule dropped on the floor** |
> | `detected` (a real token set) | point and move on, one line | do not seed; produce the **backlog + coverage inventory** only — values in code that are not in the token set |
>
> A three-colour `tailwind.config.js` used to suppress seeding *and* the harvest, so the generated pair
> inherited a near-empty reference while the Brief reported a design system as present — worse than
> either honest outcome. **Do not** mark the token source absent just because there is no Storybook: a
> `@theme` block or a `:root` variable set is a token source, however thin. And do not mark the applied
> design `none` just because the token source is thin — those are the two different questions.
>
> Record the harvest's own numbers (colors found, how many clear the two-file bar, how many files
> scanned) so the Brief can state them. Like every measurement in this profile, they are true when taken
> and stale afterwards, so they carry a date and the command that re-derives them.

## 8. Screen states — loading / empty / error / unauthorized

| Field | Where to look |
|-------|---------------|
| Route special files in use | `loading.tsx`, `error.tsx`, `not-found.tsx`, `global-error.tsx` |
| Where loading is gated | in the data-owning page, or re-checked in children? |
| Are child props nullable? | does the view component take `data: X` or `data: X \| null`? |
| Shared skeleton/empty/error components | do they exist, and where? |
| Toast / dialog system | `sonner`, `react-hot-toast`, a custom provider, or none |
| Suspense granularity | one boundary per page, or per async region? |

## 9. Forms & accessibility

| Field | Where to look |
|-------|---------------|
| Form library | `react-hook-form` + resolver, native `<form>`, React 19 `useActionState` |
| Validation schema | zod / valibot / yup — and whether the schema is shared with types |
| Error display idiom | `aria-describedby`, inline text, toast |
| Label/id convention | `<label htmlFor>` + `useId()`? |
| IME (Korean/Japanese/Chinese) composition guard | any `isComposing` check — critical for CJK apps. Look in **two** places, not one: form-submit handlers, **and** bare `onKeyDown` handlers on text inputs that confirm directly (`e.key === "Enter"` with no `isComposing` nearby). The second kind is usually where the guard is missing, and a form-only helper cannot fix it — see §14 on rules that name a helper |
| a11y conventions in evidence | `aria-*` usage, focus management, `role` attributes |

## 10. i18n, formatting, timezone

| Field | Where to look |
|-------|---------------|
| i18n approach | `next-intl`, a typed dictionary + translator, or single-locale |
| Key typing | is the key union-typed, or a bare string? |
| Date formatting | `date-fns` / `dayjs` / `Intl` — and **which timezone** (server UTC → local?) |
| Number/currency formatting | shared util or ad-hoc `toFixed` |

## 11. Permission / visibility on screen

| Field | Where to look |
|-------|---------------|
| Role/permission model in the client | a `user.role` check, a `can()` helper, a permission store |
| How a screen hides an action | conditional render, disabled state, a `<Can>` wrapper |
| Route-level authorization | guard in layout/middleware vs per-screen check |

> If the app has no roles yet, mark `N/A`. If it has roles but no consistent UI convention, that is
> `uncertain` and worth one interview question — inconsistent permission UI is a real bug source.

## 12. Tests & verification commands (**pull them, then run them**)

Pull these from `package.json` scripts / CI — do not invent them. Then **execute each one once** and
record what happened, including any file the run left in the target (`.next/`, `next-env.d.ts`,
`*.tsbuildinfo`) for the B2 recap.
A declared script is not a runnable one, and the gap is not rare: a script can be
declared and still fail because dependencies were never installed, because the package manager aborts in
its own preflight before reaching the script, or because the tool it names has no config file in this
repo. Those are three independent layers and reading the manifest sees none of them.

Record per command, not just the name:

| command | declared | observed |
|---|---|---|
| `pnpm lint` | ✅ | `fails: no eslint.config.js (ESLint 9 needs flat config)` |
| `pnpm test` | ✅ | `passes` |
| `pnpm typecheck` | ✅ | `not runnable: node_modules absent` |

Then:

- **Appendix A carries the observed status, not a bare command list.** A generated skill that tells Gate 3
  to run four commands, two of which cannot run, produces a build that can never close its own gate.
- **Every failing command goes in the Gate B3 Brief as a precondition** the team must fix — it is a
  pre-existing repo problem, not something the bootstrap introduced, and saying so is the difference
  between a useful report and a mysterious one.
- **Stamp the table with today's date** and tell the reader to re-run rather than trust it. This is a
  measurement, exactly like the shared-component inventory, and it goes stale the same way.
- If nothing runs at all (fresh clone, no install), say that plainly rather than reporting the commands
  as verified. Do **not** run an install to make them pass: that is a heavier change to the user's repo
  than this skill is allowed to make, and it hides the precondition instead of reporting it.

| Field | Examples |
|-------|----------|
| Unit/component test runner | `vitest`, `jest` + which environment (`jsdom`, `happy-dom`) |
| Testing Library setup | `@testing-library/react` version, `setupFiles`, jest-dom matchers |
| Testing Library cleanup | automatic only where `afterEach` is a global (Jest, Vitest `globals: true`). With Vitest `globals: false` and no `afterEach(cleanup)` in a `setupFiles` file, every `render` stays in the DOM, so a second test in the file finds duplicates with `getByRole`. Appendix A says which, and names that fix where it is missing |
| Test file location & naming | `Foo.test.tsx` colocated, `__tests__/`, `*.spec.tsx` |
| Query style in existing tests | `getByRole` first, or `getByTestId` everywhere? |
| a11y assertions | `vitest-axe` / `jest-axe` present? |
| E2E | Playwright / Cypress — and whether it is expected for new screens |
| Lint / format | `next lint`, `eslint`, `biome` |
| Type check | `tsc --noEmit` |
| Build | `next build` |
| Coverage policy | the numbers the project holds itself to, or "none configured" |

### 12b. Can a new screen actually be **seen** locally? (**do not skip — answer by trying**)

> **On a target with no `node_modules`, "trying" is blocked by §12's "do not run an install".** Read the
> two rules together: do not install to raise the rung — an install is a change to the target, and a rung
> that only exists after one is not this repo's rung today. Record the install as a Gate B3 precondition,
> and then answer the rung from the table below **on its own terms**. R3 needs two things, and only the
> first is readable without installing: class names that are literal in source, **and a stylesheet a
> static harness can link and have actually apply.** On a utility-CSS project the second one is usually
> the *compiled* output, not the source file — a Tailwind `@theme` source is a dozen lines of `@import`
> and custom properties, and a harness linking it renders unstyled, exactly like the CSS-Modules case R3
> already excludes. So: name the file a harness would link and say whether it exists **today** or only
> after a build. Existing today → R3, with the install as a Gate B3 precondition. Only after a build, or
> no such file at all → R4.
>
> **A rung capped this way is recorded with its cap and with what lifts it, never as a bare verdict.**
> "R4" written flat outlives the `pnpm install` that made it false by an afternoon, and the generated
> skill keeps reading it as settled. Record: the rung today, the condition behind it, the **read-only**
> check that voids it (`test -d node_modules`, `ls <stylesheet>`), and the rung this repo reaches once
> the condition clears. The same applies to every cap that is about the machine rather than the code —
> no browser found, a dev server that would not start.

The generated skill requires the screen to be seen rendered before it is reported done. Whether that is
reachable is a property of *this* repo, and it is frequently **no**. Find out now, not while a screen is
being built:

- Start the dev server and open the route group a new screen would live in. What happens?
- Is there an auth gate (middleware, layout bootstrap, session check)? Does it need a **separate API
  server** and real credentials? Are those available to someone working only in this repo?
- Are there seeded/dev credentials, a mock server, an `msw` setup, a storybook, or a test-render path?
- Do env vars gate it (`.env.example` present and sufficient)?

Record the honest answer as the **highest reachable rung** for a typical authed screen:

| observed | rung to record |
|---|---|
| route renders and the flow is usable locally | R1 |
| route renders but real state needs forcing (seed store / stub query) | R2 |
| route cannot render locally at all (API required, no credentials) | R3 — static harness against the real stylesheet (literal class names), or the project's preview path (Storybook / test-renderer) where classes are compiled (CSS Modules, CSS-in-JS); neither available → record R4 |
| dev server does not start | R4, and it is a Gate B3 precondition |

Write this into Appendix A's test-convention section, in the project's own terms, together with **how**
to reach that rung here (which command, **which port it serves on**, which stylesheet path a harness
should link, which store to seed) — and, where the rung was capped by the machine or the checkout
rather than by the code, with the condition and its voiding check attached, in the form above.
A generated skill that demands a render check without saying how to get one in this repo produces either
an improvised check that differs every run, or a skipped one reported as done.

**When trying is itself disruptive, asking the user IS the measurement.** "Answer by trying" assumes a
dev server you can start and stop without side effects. A stack behind `docker compose` (ports the user
may already hold, containers left running), a login that is third-party OAuth only, or anything that
touches external services makes an unprompted trial heavier than a bootstrap should be — in an
interactive run, ask the user which rung they reach in their daily development instead (they log in
locally every day; they know). Record the answer as **user-attested with a date** and give it the same
expiry treatment as any measurement ("confirmed 2026-08-13; if login stops working locally, this row is
stale"). In a headless run, do not start the stack either — record the rung the *evidence* supports
(auth gate + OAuth-only login and no trial ⇒ record R3 as the floor, note that R1 is likely but
unattested), and flag it in the Brief for the human to upgrade.

> If the project's existing screens have **no component tests**, say so. The generated skill must not
> mandate a test bar the project doesn't hold — it will contradict the very screen it points at as the
> reference. Offer tests as the default, set the mandate to the project's real bar.
>
> **This is a genuine fork, not a gap.** A repo with `environment: "node"` and no Testing Library may be
> *deliberately* forbidding component render tests, not merely lacking them — check the project's own
> convention docs before deciding. [nextjs-baseline.md](nextjs-baseline.md) "The test bar fork" states
> both positions and their reasoning; make it a Gate B2 question rather than assuming either.

## 13. Screen spec documents

| Field | Where to look |
|-------|---------------|
| Per-screen spec docs | `docs/<feature>/spec.md`, Figma links in comments, or none |
| Format if present | copy the shape so the generated skill writes matching specs |

## 14. Forbidden patterns / house rules

Anything the project's own docs (`CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, `.cursorrules`) explicitly
forbid or mandate — carry these into Appendix A. These are gold: they encode hard-won conventions no
amount of code-reading reveals.

**But verbatim copying also copies the rule's blind spots.** A house rule is written from the cases its
author had in mind; the codebase usually contains cases they did not. Copied unchanged, the rule becomes
unfollowable in those cases — and an unfollowable rule is not obeyed, it is ignored, taking the rules next
to it along with it.

So for every rule that **names a specific helper, component, or API**, do one extra check before carrying
it over: **grep the codebase for places the rule applies but the named thing cannot be used.**

- Read the helper's signature. What does it require — a particular element type, a parent, a context?
- Grep for the *behaviour* the rule governs, not the helper's name. Count the call sites that do not
  satisfy that requirement.
- If any exist, Appendix A must state **both** branches: use the helper where it fits, and what to do
  where it does not. Separate the *invariant* from the *mechanism* — the invariant is the rule; the named
  helper is one way to satisfy it.

> Observed instance: a project mandated "use `requestSubmitOnEnter`; do not re-implement it" for the IME
> composition guard. The helper takes `KeyboardEvent<HTMLFormElement>` and calls `requestSubmit()`, so it
> cannot be used outside a `<form>` — and the repo had seven non-form Enter-to-confirm inputs across six
> files, all missing the guard entirely; the helper held the codebase's only `isComposing` check. Note the
> two counts: grepping by file undercounts, because one file had two such inputs. Carried verbatim, the
> generated skill inherited a rule with no reachable answer for
> the majority of its own call sites. The invariant was "guard on `isComposing`"; the helper was only the
> form-shaped way to get it.

Record contradictions rather than resolving them silently: if a doc rule and the code disagree, note both
and raise it as a Gate B2 question. The doc may be aspirational, or the code may be the defect — and which
one it is is the team's call, not a detail to smooth over during generation.

## 15. Paired conventions — what is registered in more than one place

**This is the section that finds the defects the other fourteen describe but cannot catch.** Sections
1–14 record *what* the conventions are. This one records, for each of them, **how many places you have
to edit to satisfy it** — because the recurring failure is not doing it wrong, it is doing it in one
place out of three.

Why it needs its own pass: a half-registered convention produces an **absent** declaration, and absence
is the one defect class that clears every automatic check at once. The type checker sees nothing (there
is no expression), lint sees nothing, the contract tests read the file and find what they assert,
`git diff` shows a small correct change, and grep has no string to match. It surfaces only on a render
or at runtime, usually as a zero — a gap that is 0, a hover that does nothing, a balance that never
updates.

> Observed instance: a repo registered `(app)` section roots in three separate CSS rules — the shared
> `max-width` column, the shared stack-gap rule, and the list that cancels the page header's own
> `margin-bottom`. A screen was added to the first only. It rendered at the right width with its tab
> strip flush against the panel below it, through a review, a full verify chain, and a *previous*
> render-defect pass that fixed eight other things on the same screen. The person fixing it knew one
> rule of the three, because only one was written down.

### How to detect (mechanical, ~10 minutes)

Run these against the repo and write down every pair that comes back non-empty:

```bash
# a) selector-list membership: which shared rules does each screen/section root appear in?
#    Take the ids/classes the screens use as roots, then grep each across the stylesheets.
grep -nE '^\s*[#.][a-z-]+(-section|-page|-root|-layout)\s*[,{]' <global stylesheets>

# b) tokens referenced but never declared — an invalid var() kills the whole declaration
comm -13 <(cat <stylesheets> | grep -oE '^\s*--[a-zA-Z0-9-]+\s*:' | tr -d ': ' | sort -u) \
         <(cat <stylesheets> | grep -oE 'var\(\s*--[a-zA-Z0-9-]+' | grep -oE '\--[a-zA-Z0-9-]+' | sort -u)

# c) animations vs the reduced-motion suppression list
grep -c 'animation:.*infinite' <stylesheet>; awk '/prefers-reduced-motion/,/^}/' <stylesheet> | grep -c ','

# d) i18n: keys in one dictionary and not the other; strings (incl. aria-label) not routed through t()
# e) registries: every union/map/barrel/key-factory entry vs its call sites, both directions
# f) route groups: which have loading/error files and which do not
# g) invalidation vs live query keys — is the invalidated key actually a prefix of a mounted one?
```

Then, from the representative screen, walk the **component** pairs by reading:
fetch owner (loading / empty / error), mutation (success / failure / pending-disabled), non-native
clickable (`onClick` / `role` / `tabIndex` / `onKeyDown`), overlay (Escape / outside click / focus
containment / focus return), text-input confirm (handler / IME guard), effect (every subscription,
timer, stream and controller released).

### What to record

| Field | Where to look |
|-------|---------------|
| **Registration rows** | one row per convention: what you are adding, and **every** place it registers. This becomes Appendix A "Paired conventions" verbatim |
| **Enforcement per row** | the test that pins the pair, or `none`. A row with `none` is where drift accumulates — say so in the row |
| **Half-filled instances found** | the concrete misses from the scan above. These are **defects, not conventions** — they go on the separate defect list (see "Defects are not conventions"), never into Appendix A as if intended |
| **The delegation exceptions** | a row is often satisfied a second legitimate way (a section that delegates its gap to a child wrapper). Record the exception with its reason, or the generated skill reports it as a violation every time |

### What to generate from it

- Appendix A gets the **registration rows** table, in the project's own vocabulary and with real
  `file:line` anchors. Rows with no real second place are dropped, not padded.
- Where the repo has a contract-test convention (a test that reads a config/stylesheet and asserts on
  it), **propose one test per unenforced row** at Gate B2 — one that fails if a member is missing from
  one list. A test that pins the pair is worth more than a rule that describes it, and it is the only
  way a row stops depending on the next person having read Appendix A.
- The half-filled instances go into the defect list handed back at Gate B3, with the one-line fix each.
  Do not fix them during generation.

**Greenfield:** a project with one screen has no N-way lists yet, so most rows are `N/A`. Record only
the ones the chosen stack forces (route-group `loading`/`error`, i18n dictionary parity, the
fetch/mutation/overlay component pairs) and note that the layout rows appear as soon as a second screen
shares a rule.

---

## Greenfield fallback

If there is no representative screen (empty/new app):

1. Detect the stack (section 1) — that much is always possible from config.
2. Fall back to [nextjs-baseline.md](nextjs-baseline.md) for the recommended convention on every other
   field, and mark them all `assumed`.
3. At Gate B2, **interview** the assumed fields (baseline choice as the recommended option) rather than
   presenting a wall of assumptions for blanket approval.
4. Note in Appendix A that conventions are provisional and should be revisited after the first real
   screen lands.
