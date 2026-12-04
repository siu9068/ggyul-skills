# Generation Guide — welding the recipe into the machine

Run this after Gate B2 approval. It turns the confirmed Discovery Profile into the generated
`screen-creator` + `component-checker` pair.

> **Re-run first — the full Refresh recipe.** If Gate B1.0 found an existing pair and the user chose
> **Refresh only**, do not run section 1 or 5's copy step at all. `cp -R` over a directory the team has
> edited is the one irreversible thing this skill can do. A refresh runs in **two directions, both
> required**, and stopping after the first is the mistake this block exists to prevent.
>
> **Repo → skill (re-measure).** Re-run the snapshot script, then edit **in place**: `codebase-context.md`,
> Appendix A's `{{SHARED_COMPONENT_INVENTORY}}` region, the design-token section, and any Appendix A line
> whose recorded condition no longer holds. Take **the render-reachability line first** — its condition (an
> install, a browser, a dev server) usually sits outside the repo, so it goes stale without a commit to
> announce it. Leave every other line — including hand edits — untouched, and say in the Brief which
> regions you rewrote.
>
> **Template → skill (port the machine deltas).** The template keeps evolving after a pair is generated, so
> a refresh that only re-measures leaves the machine stale. Run `evals/check.sh <target>`; a mechanical FAIL
> whose remedy already exists in the current template is a generation-vintage gap, not a repo problem — port
> it with **targeted in-place edits**, never a wholesale re-copy of `SKILL.md`. (`scripts/update-skill-context.sh`
> may be replaced wholesale when its diff against the template shows only the documented tailoring strings —
> the design-doc paths.) Porting is additive from the template, so hand edits to the machine sections survive.
> Tailor each ported section to the project's vocabulary exactly as section 2's placeholder rules require —
> a ported render ladder names *this* repo's dev command and stylesheet paths, not the template's generic
> ones. List every ported delta in the Brief.
>
> **`check.sh` is the arbiter of which machine deltas matter — do not free-diff the whole `SKILL.md`
> against the template.** A generated file legitimately differs from the template on every filled slot, so a
> free diff buries the four or five lines that are actually stale. This direction exists because the first
> real refresh of a generated pair re-measured the repo faithfully and still left four machine defects in
> place (no exported-symbol listing, no render ladder, no "NOT verified" line, no class-name warning) — all
> four were already fixed in the template, and the refresh as then defined had no step that could carry them
> over.
>
> If you edited the template itself in the same session, run `evals/check-template.sh` **before** any of
> this. It needs no target, and a machine defect is cheaper to catch there than in every install that
> inherits it.

## 1. File manifest

Copy `assets/template/` into `<target>/.claude/skills/screen-creator/`, producing:

| File | Portable? | What to change |
|------|-----------|----------------|
| `SKILL.md` | machine verbatim + Appendix A filled | top variables, description triggers, build order, Appendix A body |
| `scripts/update-skill-context.sh` | mostly portable | tailor the shared-component folder list to the target; adjust output path |
| `assets/gate1-decisions-template.md` | structure portable | name this project's shells, state tools, and screen states |
| `assets/gate2-plan-template.md` | structure portable | fill `{{BUILD_ORDER}}` / `{{VERIFY_SEQUENCE}}` / `{{TEST_SCENARIO_TABLE}}`; rename the tree levels |
| `assets/final-report-template.md` | structure portable | verify-command rows, the commonization tally |
| `assets/wireframe.html` | **fully portable — copy verbatim** | nothing. It consumes the Gate 2 component tree, which every generated pair produces, so it knows nothing about the target's router, styling, or folders. Do not "tailor" it; the only thing rewritten is its `wf-boxes` JSON, and that happens per screen at Gate 2, in a scratch copy, never in this file |
| `assets/visual-defect-checklist.md` | **fully portable — copy verbatim** | nothing is required. It is the symptom → cause → fix catalog for defects that pass lint/type/test/build and still render broken (zero gaps, flex overflow, clipped overlays, the `0 &&` leak), cluttered (family I — composition & density, judged against Appendix A's "Layout & composition" rules), or unfinished (family J — edges, corners & interaction states, judged against Appendix A's "Edges & interaction states"), and it is written against CSS properties *and* utility-class spellings so it fits either styling system — a CSS-Modules project simply gets no hits from the utility patterns. Optional: if discovery found a house-specific look-broken defect (something in Appendix A's forbidden patterns that shows up visually), append it to the marked "Project-specific additions" comment at the bottom, keeping the symptom → cause → fix shape |
| `assets/ui-defaults.md` | **fully portable — copy verbatim** | nothing. The defaults for every value a screen has to pick and the project may have no token for — gaps, insets, line-heights, touch targets, toast timings, modal/overlay behaviour — each as a default plus the cases where leaving it is right. It carries no project values on purpose: its priority rule sends the reader to the design-system docs and Appendix A first and uses itself only as the fallback, so tailoring it would create a second copy of the project's tokens that drifts. Project values live where they already live (`tokens.md` Spacing / Typography / Breakpoints, Appendix A's recipes) |
| `assets/render-check.mjs` | **fully portable — copy verbatim** | nothing. The §6.0 render tool — screenshot at N widths, a forced hover/press/focus/disabled state, and in-page eval — driving whatever Chrome/Chromium/Edge the machine has over the DevTools protocol through a pipe (Node ≥ 18): no browser library, no external skill. It knows nothing about the target's framework; URL, widths and selectors are arguments. Run `node assets/render-check.mjs --selftest` once after copying so a missing browser is found at generation time, not at Gate 4 |
| `assets/measure-alignment.js` | **fully portable — copy verbatim** | nothing. A plain IIFE over `getBoundingClientRect` that `render-check.mjs --eval` runs in the page (or DevTools, pasted); it knows nothing about the target's framework. The `targets` map is edited per screen at Gate 4, never in this file. It exists because the eye cannot say *which* element in a row is off or by how much, and the fix depends on exactly that — §6.0 requires its numbers at two widths and the Brief carries them as a table |

`assets/codebase-context.md` is not copied — it is produced the first time the snapshot script runs.

## 2. Placeholder rules

### Measurements need an expiry, not a full stop

Several slots are filled with a **measurement of the target as it is right now** — the shared-component
inventory, the verify-status table, the capability table telling `component-checker` which checks are worth
running, the largest-file line, the token count. Every one of them is true when written and quietly wrong
later, and the failure is silent in the worst way: a stale "not yet — only two routes, no repeated role"
reads as an instruction to skip the check, and the skill then reports a clean scan for work it never did.
On the run that exposed this, one new screen made that line wrong and the skipped category held the audit's
strongest findings.

So never write a measurement as a present-tense fact. Write it as **a condition the skill re-derives**,
next to the number, against something Step 0 regenerates:

> Duplicate-role check: usable once two or more screens render the same role. At generation time
> (2026-08-11) the snapshot's §9 read `screens (page files …) | 2` and `shared components | 5`, and none
> repeated — **re-derive this from the Step 0 snapshot; if either §9 row differs from these, this line
> is void.**

The snapshot prints those counts for exactly this purpose. **Quote the §9 row label and value verbatim,
never a paraphrase**: the `screens` row counts page files only, and a line written against "routes" was
compared to a metric that also counted layouts — the table voided itself on day one and every audit
skipped it. The rule applies to every measured slot:
`{{SHARED_COMPONENT_INVENTORY}}`, the verify-status table, the capability table, and any "the largest X
is N" sentence. A number without its expiry condition is a future instruction to skip work.

### Every number names what it counted, and every superlative names its ties

An expiry condition only helps a number that means something in the first place.

**Name the metric, and re-run it at the moment you write the sentence.** One appendix carried "2 of 13
source files" (`.ts`/`.tsx`, exact) two lines from "the whole app is 13 files" — the same 13, relabelled;
`src/` held 14 files and the whole sandbox 20. Both sentences are about *something* true, neither is
re-derivable, and a reader acts on the looser one. So: quote the snapshot's §9 row label verbatim where a
row exists, and where you counted something the snapshot does not, put the command in the sentence
(``14 files under `src/` (`find src -type f | wc -l`)``) so the next reader re-runs it instead of trusting
it. Pick a command that works in *this* target — `git ls-files` returns nothing in a checkout that is not
a git repo, and a target need not be one.
Never carry a number forward from earlier in the session, and never paraphrase the one in the sentence
above.

**A superlative names every item that ties.** "The largest source file is 13 lines (`OrdersTable.tsx`)"
was false the moment a second file also measured 13 — and the file sharing the record is precisely the
one a reader opens. Re-run the sort, look at every row equal to the top value, and either name them all
or drop the parenthetical and keep the number.

### Every claim about the repo is re-derived at the moment it is written

Appendix A is read as observation. A `file:line` and a backticked span are both quotations, and a reader
who spot-checks one and finds it right stops checking the rest — which is what makes a single wrong one
expensive. Both of the following shipped inside otherwise-accurate paragraphs, and each was credible
because its neighbours were right:

- **A citation off by a few lines.** `tsconfig.json:14` in a 13-line file, the cited content on line 9.
  Open the file **at that line after writing the sentence**, not from the memory of having read it
  earlier; a number written from memory is a guess with a colon in it.
- **A quoted string that exists nowhere.** A Finding read "`총액`/`금액` renders left with no
  `tabular-nums`" — `총액` appears in no file in the repo. It sat in backticks among accurate citations,
  so it read as quoted code. **`grep -rF` every backticked literal you present as repo content** — a
  class string, a column header, a UI label, an identifier. Zero hits means it does not exist: delete it,
  or reword the claim as the generalisation it actually was.

`check.sh` grades both mechanically against the target — run it before reporting, and treat a hit as a
wrong sentence rather than a checker to argue with.

**Copy, don't retype.** Use a real file copy
(`cp -R assets/template/. <target>/.claude/skills/screen-creator/` followed by
`mv <target>/.claude/skills/screen-creator/SKILL.md.tpl <target>/.claude/skills/screen-creator/SKILL.md`),
then edit only the `{{…}}` slots and
the Appendix A region **in place**. Never regenerate the machine sections from memory — paraphrasing
silently drops words and degrades the gating logic. The portable methodology text must survive
byte-for-byte. Copy with the shell (`cp`), **never Read-then-Write** — the Read tool may lossily compress
large files, so a Read→Write round-trip can silently corrupt the machine text.

**Nothing from this skill's own vocabulary or library enters the generated file.** The developer who
opens the generated pair has never seen this bootstrap and does not have its references: `Gate B1/B2/B3`,
"Discovery Profile", "the recipe", "discovery §12", "baseline §4.3", "house baseline", `nextjs-baseline.md`,
`nextjs-convention-guide.md`, `house-verified` / `fill` all resolve to nothing there — the generated skill
has Gates 1–4 and Appendix A, and that is all a pointer may name. One generated Appendix A cited five
baseline sections (two of which did not exist) and called `npm install` a "Gate B3 precondition"; no
reader of that file could follow any of it. Write what the pointer *meant* instead: an assumed field is
tagged `assumed` with its one-line reason inline; a failing verify command is "pre-existing repo
blocker — `pnpm lint` fails (no eslint config); Gate 3's chain cannot close until it is fixed". Before
reporting, `grep -nE 'Gate B[123]\b|Discovery Profile|discovery §|baseline §|house baseline|nextjs-baseline|convention-guide|house-verified'`
over both generated files must return nothing (`check.sh` fails on a hit).

Filling rules for the `{{DOUBLE_BRACE}}` tokens:

- **Top variables** (`{{PROJECT_NAME}}`, `{{FRAMEWORK}}`, `{{LANGUAGE}}`, `{{PKG_MANAGER}}`,
  `{{CONTEXT_SNAPSHOT_CMD}}`): direct substitution from the profile. `{{FRAMEWORK}}` should carry the
  router too — "Next.js 15 App Router", not just "Next.js".
- **`{{CONTEXT_SNAPSHOT_CMD}}` is already wrapped in backticks at every render site** (two in
  `screen-creator`, one in `component-checker`), so fill it with a
  **bare single command and nothing else** — `pnpm update:skill-context`, not `` `pnpm x` (or `bash y`) ``.
  A value carrying its own backticks or an "or" alternative nests them and the skill's mandatory first
  instruction renders as garbage (observed in testing on a yarn/Pages-Router target). If a fallback
  invocation is worth documenting, add it as a following sentence, outside the code span.
- **`{{RECIPE_PROVENANCE}}`** (Appendix A's opening blockquote): one sentence stating where these
  conventions came from, and it must be true. When they were read from real code: "It was generated from
  the project's actual code and convention docs." When most fields were `assumed` because the project had
  no screen to learn from: say so plainly and mark them provisional — "Most of it was **assumed** at
  bootstrap rather than read from existing screens, so treat it as provisional and revisit it once the
  first real screen lands." A greenfield target that inherits the confident wording tells every future
  reader these conventions were observed when they were guessed.
- **`{{TRIGGER_PHRASES}}`** in the description: natural phrases a developer of *this* project would say
  ("화면 만들자", "주문 목록 페이지 추가", "add a settings screen", "새 페이지"). Add a negative trigger so it
  does not fire for component refactors (that's `component-checker`) or for API work.
- **`{{CHECKER_TRIGGER_PHRASES}}`**: audit-flavored phrases ("컴포넌트 정리", "중복 컴포넌트 찾아줘",
  "공통화해줘", "design system drift"), plus a negative trigger pointing at `screen-creator`.
- **`{{LANGUAGE}}` and `{{FRAMEWORK}}` render inside a parenthesised clause in both generated skills**
  — `screen-creator` adds `{{PKG_MANAGER}}` (`{{PROJECT_NAME}} ({{LANGUAGE}} / {{FRAMEWORK}},
  {{PKG_MANAGER}})`), `component-checker` does not — so a fill that carries its own
  parentheses nests them: "TypeScript (strict) / Next.js 15". Put the qualifier outside the parens or
  drop it — "TypeScript strict" reads, "TypeScript (strict)" does not. Same class as the
  `{{CONTEXT_SNAPSHOT_CMD}}` backtick-nesting rule below.
- **`{{BUILD_ORDER}}` has three render sites in two shapes**, so a blind find/replace breaks two of
  them: §5.3 wants a numbered block (`1. Leaf presentational component : test → impl` …), while
  SKILL.md §4 item 5 (`Build order — leaf-first: …`) and the gate2 template's §4 both want the short
  inline arrow-chain (`leaf → hook → view → page`). Fill each site in its own shape.
  A reasonable default for a Next.js app that **already fetches client-side with a query library**,
  adapted to what the profile actually shows:

  ```
  1. Types/contract   : reuse the existing response type, or add it where the project keeps them
  2. Leaf component   : props-only, no fetching — test with role queries first
  3. Data hook        : useQuery/useMutation + the project's query-key convention — mock the API client
  4. View component   : owns loading/empty/error gating, passes non-nullable props down
  5. Route wiring     : page.tsx / layout, route-group placement, metadata, special files
  ```

  If the project fetches in server components instead, the hook level becomes "server fetch in page.tsx"
  and the view level receives already-resolved props — rewrite the ladder, do not keep a hook step the
  project never uses. **A level that names a library the manifest does not declare is a silent install.**
  `useQuery` appears in the build order only where the snapshot's declared dependencies list the query
  library; on a repo with no fetching library the default is the server-fetch ladder (zero dependencies),
  and the same holds for the state-placement section — `useState`/URL, not a store the repo does not
  have. The generated §5.4 ladder puts an installed dependency before a new one, and a build order that
  installs two packages on the first screen contradicts it in the same file
  ([nextjs-baseline.md](nextjs-baseline.md) "A library named here is a default only where …").
- **`{{COMPONENT_TREE_EXAMPLE}}`** (two render sites: `SKILL.md` §4 and the gate2 template's §2): the
  example component tree, written in **this project's** route vocabulary. **Label it as hypothetical on
  the first line inside the fence** — `(example shape — /payments is illustrative and does not exist)` —
  because an example route is otherwise indistinguishable from a claim about where files live, both to a
  reader and to anyone auditing the paths. Prefer inventing an obviously-fictional route over reusing a
  real one, so the example cannot be mistaken for a description of the repo. An App Router target gets
  `app/(app)/orders/page.tsx [new] [server]` with `[client]` leaves; a Pages Router target gets
  `pages/orders/index.tsx` with `getServerSideProps` and **no** `[server]`/`[client]` markers, because
  there is only one runtime side. It sits inside an existing fence — fill it with the bare tree, no fence
  of its own.
- **`{{BOUNDARY_QUALITY_RULE}}`** (§5.4): one paragraph stating where this project's runtime boundary
  sits, in the project's own terms. App Router: `"use client"` marks the entry point of a client subtree,
  so it goes on the leaves that need state, effects, event handlers, or browser APIs — everything imported
  below becomes client code automatically, repeating it on children adds nothing, and hoisting it to the
  page drags the whole screen into the bundle. Pages Router: there is no such directive; the split is
  *data fetching* (`getServerSideProps`/`getStaticProps` run server-side only) versus the component tree,
  which hydrates in full on the client. **A code-routed SPA (Vite / React Router / CRA) has one runtime
  and therefore no boundary**: delete §5.4's "Runtime boundary" line and this slot with it, in the same
  breath as Appendix A's `### Runtime boundary` section (SKILL.md's Gate B2 rule says to delete that one;
  the two go together, and leaving the §5.4 half behind ships a literal `{{BOUNDARY_QUALITY_RULE}}`).
  Never leave RSC advice on a Pages Router target, and never leave either on an SPA.
- **`{{LEVEL_MOCK_TABLE}}`**: what each level's test mocks. Default shape, adjusted to the real test setup:

  | level | mocks | does not mock |
  |-------|-------|---------------|
  | leaf component | nothing — props only | itself |
  | data hook | the API client module | the query library (use a real `QueryClientProvider`) |
  | view component | the data hook, or the API client behind a real provider | the leaves it renders |
  | route/page | covered by E2E if the project has it, else not unit-tested | — |

- **`{{VERIFY_SEQUENCE}}`** (**four** render sites: `SKILL.md` §4 item 7 and §5.3, the gate2 template,
  and `component-checker` step 4). **A step the project does not have is dropped everywhere the chain is
  written out, not just where the slot renders.** A step that *exists but was observed failing* is a
  different case and is **kept**: discovery §12 records it as a Gate B3 precondition the team must fix,
  and Appendix A names the blocker **in the target's own terms** — "pre-existing: `pnpm lint` fails, no
  eslint config; Gate 3 cannot close until fixed" — never as a "Gate B3 precondition", which is this
  skill's phrase and means nothing to a reader who has Gates 1–4 (see the vocabulary rule above).
  Deleting it would hide the finding and leave the chain looking
  green — the opposite of what §12 asks for. (On a target with no `node_modules` every command "fails";
  that is the install, not the chain.) Four more
  sites spell it out with no token: `SKILL.md` §6.0's checkbox ("lint / type check / test / build
  actually run?"), §6.0's re-run sentence ("puts lint/type/test/build back to 'not run'"), §6.1's Brief
  line ("which checks passed (lint/type/test/build)"), `final-report-template.md`'s row per step, and the
  gate2 template's own "Checklist:" line, one line under the slot it must agree with. Make all nine read
  back the same list, and delete the report rows for steps that do not exist. **The count is a floor:**
  `grep -n 'lint\|typecheck\|type check\|coverage\|smoke'` across the template and both gate files, and
  judge each hit. Hits that are **not** chain sites and stay untouched: §2.1/§2.2's "no lint/test/build/dev
  before approval" (which forbids running things rather than requiring them) and every *narrative*
  sentence describing how a bad change slips through a typical chain — §1.1's behaviour blockquote and
  §5.4's two ("type-checks, lints, tests, and builds cleanly"; "all green through lint, typecheck, test,
  and build"). Fill the slot itself with the profile's real
  chain (lint → type check → test → build), never invented commands. Appendix A's test-convention section
  carries the **observed** status table from discovery §12 — `command · declared · observed` — dated, with
  one line telling the reader to re-run rather than trust it. A verify status and a component inventory
  are the same kind of claim: a measurement, true when taken, quietly stale afterwards. Give them the
  same warning. If a command was observed to fail, Appendix A says so and names the blocker; a generated
  skill whose Gate 3 cannot close is worse than one that admits the chain is broken.
- **Render reachability** (no placeholder — it goes into Appendix A's test-convention prose): discovery
  §12b's observed rung, plus the concrete recipe for reaching it *here*. Name the dev command **and the
  port it serves on** (the §6.0 harness needs the URL), and for an R3
  project name the stylesheet a static harness must link and where the app injects it — unless the
  project's class names are compiled (CSS Modules, CSS-in-JS), where a stylesheet-link harness renders
  unstyled and proves nothing: name the project's preview path instead (Storybook, a test-renderer
  screenshot), or record R4 honestly. The template's
  §6.0 ladder is generic on purpose; this is the project-specific half that makes it executable.

  **A rung is a measurement, and it is the one whose condition usually lives outside the repo — so it
  takes the expiry treatment above, in a stronger form.** A rung capped by the machine or the checkout
  rather than by the code (no `node_modules`, no Chrome, a stylesheet that exists only after a build, a
  dev server that would not start) is true this afternoon and false after one install, while the
  generated Gate 2 goes on reading the line as settled fact. So never write a bare rung. Write the rung
  **today**, the **condition** that produced it, the **read-only check that voids it** (one that needs no
  running app, since Gate 2 may not start one: a `curl` against the dev server is not read-only), and the rung the
  repo reaches **once that condition clears** — that last one is the number the developer will actually
  work at:

  > Render reachability: **R4 today** — this checkout has no `node_modules`, and the only stylesheet a
  > static harness could link is built output that does not exist yet. **Void this line the moment
  > `test -d node_modules` succeeds**: with the install, `pnpm dev` serves the route on :3000 → **R1**;
  > behind the auth gate with no seeded credentials → **R3** against the CSS under `.next/static/css/`
  > (`find .next/static/css -name '*.css'`; dev nests it in `app/`). Re-check before planning a render,
  > and rewrite this line once it changes.

  Without the condition and its check, an R4 recorded on an uninstalled checkout outlives the install
  and quietly disables half of the generated Gate 4 — every interaction state reports "not exercised
  (R4)", every scope-ledger `out` row reports "unverified" — on screens that render fine. The template's
  Gate 2 render-plan step runs that check before it trusts the line; a line with no check in it gives
  that step nothing to run. If discovery found R3 or R4, say so plainly in the Gate B3 Brief too, with
  the condition attached — an R4 the team lifts with one install is a different report from an R4 nobody
  can lift, and both are findings about the repo rather than about the skill.
- **`{{LAYOUT_COMPOSITION_RULES}}`** (Appendix A "Layout & composition"): the project's answers to the
  three composition fields discovery §7 reads — the **page container** (the exact wrapper class or layout
  component, and which shell defines it), the **table/list alignment rule** (which axis each column's
  header and cells share; how numeric columns align), and the **density budget** (what a list row carries
  here, and where secondary detail lives — detail route, expandable row, tooltip). Fill from the
  representative screen with `file:line` evidence; on a greenfield target take the
  [nextjs-baseline.md](nextjs-baseline.md)'s **Page container**, **Table alignment** and
  **Density budget** rows (its §7 block) composition fills and mark them `assumed` like any other
  baseline default. **Tag per field, not per section.** A repo whose screens show a container but no
  table gives a `detected` container with its `file:line` and an `assumed` alignment rule — the tag sits
  on that sentence. Any sentence in this slot with no `file:line` behind it carries `assumed`; "numeric
  cells right + `tabular-nums` is the rule the render check enforces" is baseline reasoning, not a
  reading of the repo, and one install shipped it untagged between two cited neighbours. Two rules carry
  over from the rest of this guide: an observed value is a
  **measurement** (date it, name the screen it was read from, void it if the snapshot's §9 `screens` row
  changes), and drift is recorded as drift — if two screens disagree on header alignment, say which one
  is the convention and which is the Finding, never average them into a rule no screen follows. The
  machine's §5.4 "Layout & composition" invariants (one container, one axis per column, budgeted
  density, scale-based hierarchy) stay verbatim; this slot supplies only the project's specifics.
- **`{{PAIRED_CONVENTIONS}}`** (Appendix A "Paired conventions"): the table discovery §15 produced —
  one row per convention that is registered in **more than one place**, with every place named by
  `file:line` and the enforcing test (or `none`). This slot is not a restatement of the other slots: the
  rest of Appendix A says *what* each convention is, this one says *how many edits* satisfying it takes,
  which is the thing a person doing an edit gets wrong. Rules for filling it:
  - **A row earns its place by having a real second location.** "Add the component and use it" is one
    place and a file listing, not a pair. Drop rows the repo does not actually split; a padded table
    trains the reader to skim the real rows.
  - **Name the places, do not describe them.** `lime-note.css:1256 / :2513 / :6750` is usable at the
    moment of editing; "register it in the layout rules" is not, and is how the row gets half-filled by
    someone who believed they had followed it.
  - **Record the legitimate second way.** Most rows have an exception — a section that delegates its gap
    to a child wrapper, a control that suppresses the global focus ring because it draws its own. Write
    the exception with its condition, or the generated skill flags the exception as a violation on every
    run and gets ignored.
  - **Enforcement is part of the row.** Where a contract test pins the pair, cite it; where none does,
    write `none` — that word is what tells the next reader which rows are load-bearing on attention
    alone. Propose one test per unenforced row at Gate B2 rather than generating it silently.
  - **Half-filled instances found during discovery are Findings, not rows.** They go to the defect list
    handed back at B3 with the one-line fix each. A row in Appendix A describes the convention; a repo's
    current violation of it belongs where the other Findings are, or the generated skill will teach the
    violation as the rule.
  - **Greenfield / single-screen targets:** most layout rows do not exist yet — there is no shared rule
    with two members. Keep only the rows the stack itself forces (route-group `loading`/`error`, i18n
    dictionary parity, the component-level fetch / mutation / overlay / keyboard pairs), mark them
    `assumed`, and say that the layout rows appear with the second screen that shares a rule.
- **`{{EDGE_STATE_RULES}}`** (Appendix A "Edges & interaction states"): the project's answers to the
  three edge/state fields discovery §7 reads — the **edge convention** (border token + width, and which
  element classes draw one: card / input / table row / section), the **radius scale by element class**
  (control / card / overlay, and the nested rule), and the **interaction-state recipe** — the literal
  hover / `active:` / `focus-visible:` / `disabled:` class strings from the kit's `Button` and `Input`
  (or the representative screen's), **pasted verbatim, never paraphrased**: the generated skill copies
  these strings into every new control, so a paraphrase here is a typo'd class on every screen. State
  which element carries the states and the radius (the same one, or record the wrapper pattern as a
  Finding). Fill with `file:line` evidence. Two targets have no strings to paste, and they take different
  paths: a **greenfield** target (no kit at all) takes [nextjs-baseline.md](nextjs-baseline.md)'s
  **Edge convention**, **Radius by element class** and **Interaction-state recipe** rows (its §7 block)
  edge/state fills verbatim and marks them `assumed`; a target that **has** a kit whose controls simply
  ship no hover/active/focus/disabled classes takes those same fills but **translated into this project's
  own token vocabulary** — the baseline names shadcn tokens (`bg-accent`, `outline-ring`, `border-border`)
  that a project defining its own `@theme` does not have, and pasting an undefined class is a silent
  no-op on every screen. Say which of the three you did, and mark a translated fill `assumed` too. §6's
  "must be a string that exists in the repo" check applies only to the first case, where one does. **A ring or
  border contrast ratio follows the same rule as every other ratio in this guide: both colors (hex or
  `oklch(...)`) on the same line** (`#2563eb` on `#ffffff` = 5.17:1), wherever it is stated — Appendix A, `patterns.md`,
  `inventory.md`. `check.sh` recomputes every ratio under `docs/design-system/` and grades a bare
  "measures 5.17:1" as unverifiable; the first eval run of this slot produced exactly that, twice. Drift is
  recorded as drift — if the kit's `Button` uses `focus-visible:` and a hand-written control uses
  `focus:`, the kit is the convention and the other is the Finding. The machine's §5.4 "Edges &
  interaction states" invariants (five states from one recipe, radius + border + states on one element,
  colour-not-geometry, consistent edges per region) stay verbatim; this slot supplies only the
  project's strings. This is the slot that turns "the screen missed a border" from a taste complaint
  into a rule the render check can fail.

  **Then run this project's own token rule against the recipe you just wrote — the two are drafted a
  few subsections apart and contradict each other by default.** §5.4 tells the reader to paste the
  recipe verbatim onto every new control, and Appendix A "Design system & tokens" tells
  `component-checker` what counts as drift; a shadcn-shaped recipe carries `outline-2`, `outline-offset-2` and
  `opacity-50`, which are default-**scale** utilities rather than palette ones, so a token rule
  written as "the framework's default classes are drift" flags the exact string the same file says to
  paste. **Resolve it in "Design system & tokens", never by softening the recipe**: name the value
  families this project actually tokenizes (colour, spacing, radius, type scale — whatever the token
  source defines), and say that families with nothing behind them (outline width and offset, opacity,
  z-index) are out of scope, because a token invented to satisfy the rule is a design decision nobody
  made. Then check it class by class: every class in the recipe resolves to a project token, or sits
  in a family the rule does not cover.
- **Icon system** (no placeholder — one line inside Appendix A's "Design system & tokens" subsection):
  weld discovery §7's icon-system finding into the recipe, because a building model choosing icons for
  an empty state or row action with no rule is exactly where emoji-as-icons and a second icon library
  get emitted. The line: "Icons: `<discovered library, or inline SVG>` only — emoji used as icons, and
  any second icon library, are defects (visual-defect-checklist family I)." If discovery found more
  than one library, record the dominant one as the convention and the other as a Finding — drift is
  recorded as drift, never averaged. Greenfield (no icon usage found): "pick one library at the first
  icon-bearing screen and record it here", marked `assumed` like every baseline default.
- **The harvest bar counts raw values, never token references.** "Two or more files share a value →
  `harvestable`" is about `#1f2937` and `p-[13px]`, the things a backlog row can migrate (`raw value →
  proposed token`). `text-ink` in four files is the token system *working*: it has no raw value to
  propose, and harvesting it produces an empty `migration.md`. Count a class cluster only when the
  cluster contains a literal the token source does not define. A repo whose every value resolves to a
  token is `applied design: none`, however many files share the class names.
- **`detected` vs `detected-thin` is a judgement, and the numeric bar is the weaker half.** "Under ~8
  values" is a hint; "primitives with no semantic layer" is the real test. Seven fully semantic tokens
  covering everything the screens render is `detected`, not `detected-thin` — a set is thin when the
  core roles the screens actually render (of surface, text, primary, border, muted) have no tokens, not
  when it is short. A raw value for a role the set already names is drift, and a repeated value outside
  every existing role (`violet-600` in 2 files) is a backlog row proposing a new token: either way the
  source stays `detected`. When the two readings disagree, the semantic test wins;
  say so in one line, because on a repo *with* drift they pick different cells.
- **`{{SHARED_COMPONENT_INVENTORY}}` has an empty case.** When the snapshot emits
  `<!-- inventory: empty -->`, decide which of two things it means and say so in Appendix A: the scan
  looked in the wrong folder (fix the script's folder list and re-run) or this repo genuinely keeps no
  shared components yet (some house rules forbid the folder outright). Record it with the same expiry
  condition as a filled table, because an unexplained empty inventory makes §5.4's second rung blind —
  the generated skill cannot reuse what it was never shown.
- **`{{DESIGN_SYSTEM_PATH}}`**: the detected design-system location, or `docs/design-system/` if you
  seeded it in step 6. Both skills reference this — keep them identical. **Whenever a docs folder exists,
  it is that folder, never the token source file** — do not reuse it to mean "the stylesheet that
  declares the tokens". Those are two different things and one slot cannot carry both (a
  `component-checker` shipped with "scan for raw px outside `<docs folder>`" is the observed result of
  trying).

  **The `detected` × `harvestable` cell is its own case**: a folder IS written (`migration.md` +
  `inventory.md` + `contrast.js`) but the tokens still live in the source file. Point the slot at the
  **folder** — it is the docs location, which is what every sentence below assumes — and let Appendix A
  name the token source separately, in the sentence that says where tokens are defined. The grep below
  still applies there, with the halves swapped: that folder holds the backlog and the coverage map but
  no tokens and no component doc, so every hit saying tokens or components live in or come from the
  slot goes false and is rewritten to name the token source (and the snapshot's §3 for components),
  while the `inventory.md` sentences hold.

  **The do-not-seed cells take the table as written** (§4's matrix: a real token source, no applied drift),
  where no folder is written and the only thing that exists *is* the token source. There the slot points
  at that file — and because the machine text around it assumes a docs folder, **several sentences must
  be rewritten by hand, not filled.** Do not count them from this table; find them with the grep below.
  These are the ones known to go false (the two that merely say tokens come from the path are fine — a
  stylesheet does hold tokens):

  | where | why it goes false against a stylesheet | rewrite it to |
  |---|---|---|
  | `screen-creator` §0 "the design tokens and shared-component inventory live in …" | a CSS file holds no component inventory | name the token source for tokens, and the context snapshot's §3 for the component inventory |
  | `screen-creator` §0 reference list, "token names and the component inventory this screen must reuse from" | same | "token names"; drop the inventory half |
  | `component-checker` Step 0 "If the snapshot lists components absent from the design-system doc … update the doc as part of this pass" | a stylesheet cannot take a component row | say plainly that this project keeps no component doc, so the reconciliation is snapshot-only |
  | `screen-creator` Gate 1 decision #7 ("if an `inventory.md` coverage map lives there …") | a stylesheet holds no coverage map | drop the clause, or say the project keeps no coverage map |
  | `screen-creator` §5.4 "Fill the coverage map as you build" ("when {{DESIGN_SYSTEM_PATH}} carries an `inventory.md` …") | same | same |
  | `component-checker` line 19 "The token names and the component inventory live in …" | same defect as `screen-creator` §0 above | name the token source for tokens; the snapshot's §3 for components |

  **This table is a starting point, not the authority.** Run `grep -n DESIGN_SYSTEM_PATH` over both
  generated files and read **every** hit as a sentence about a CSS file; rewrite each one that goes
  false, and add it here. **Then grep `inventory.md` as well** — two sentences assume a coverage map
  without naming the slot, so the first grep misses them. `grep -n inventory.md` over both generated
  files and read every hit: §6.1's Brief bullet and `final-report-template.md`'s matching line both ask
  for a coverage row in a file the do-not-seed branch never creates and must be rewritten;
  `screen-creator` §5.4 and `component-checker` Step 0 already self-guard ("No `inventory.md` in the
  folder → skip this rule") and need no edit. Judge each hit rather than counting. (An exclusion path is the same
  trap in reverse: a rule written as "scan for raw `px` outside `<docs folder>`" has to exclude the token
  source file instead.)
- **`{{BACKLOG_PATH}}`** (component-checker): where the drift backlog actually got written. Default and
  usual answer: `docs/design-system/migration.md`. Use a different path **only** when the target's own docs
  conventions forbid that one — a repo with a single-source design-system folder and an `UPPER_SNAKE_CASE`
  file rule is the case that forces it (observed: `docs/arch/frontend-architecture/TOKEN_DRIFT_BACKLOG.md`).
  **Relocating it moves its companions with it**: `inventory.md` and `contrast.js` live beside the
  backlog, wherever it lands, and the `node <dir>/contrast.js …` invocation lines inside `migration.md`
  and `tokens.md` are rewritten to that directory — they ship spelled `docs/design-system/`. `check.sh`
  only knows the default path, so a relocated backlog is graded by reading, not by the script: say so in
  the Brief rather than reporting a clean mechanical pass you did not get.
  Whatever you choose, it is resolved **once, here**, into a literal in the generated file. Never emit
  `{{DESIGN_SYSTEM_PATH}}/migration.md` — see [design-harvest.md](design-harvest.md) "The backlog, and who
  applies it" for why composing it at read time breaks. **The path must resolve after generation**; a
  `component-checker` whose check 2 opens a file that does not exist starts every audit by re-deriving work
  that was already done. **When the harvest wrote no backlog at all** (no drift found), do not leave the
  default path standing as if it existed — rewrite check 2's "start at" clause to say plainly that no
  `migration.md` was written and that check 2 scans fresh, naming where a future backlog would land.
- **`{{BACKLOG_INDEX_RULE}}`** (component-checker): one sentence, or nothing. If the target requires a doc
  index to be updated when docs change (many repos do: "adding or moving a doc updates the nearest
  `README.md` in the same change"), say so here so applying a backlog row does not silently violate it.
  When the project has no such rule — do not invent one — **delete the whole line the token sits on**,
  not just the token: the slot ends a numbered item, and substituting an empty string leaves a trailing
  blank line that reads as a dropped sentence.
- **`{{TOKEN_EXEMPTIONS}}`** (component-checker, check 2): the places in *this* project where a raw literal
  is correct and must never be reported. Every real app has some, and they are invisible from a grep:
  browser-chrome metadata read before CSS exists (`viewport.themeColor`), a root-level error page that
  replaces the layout and cannot rely on stylesheets being loaded, and any code generating a standalone
  document that leaves the app (a PDF/email export). Name the files. Without this, the audit's first pass
  reports three findings that are all correct code, and the user stops trusting it. Write "None found." if
  genuinely none.
- **`{{TEST_SCENARIO_TABLE}}`** (gate2 template) and **`{{TEST_SCENARIO_CHECKLIST}}`** (`SKILL.md` §4):
  the test plan **in this project's testing vocabulary**. These used to be hard-coded to
  `getByRole(...)`/`userEvent...`, which silently prescribed React Testing Library to every target — a
  project whose own docs *forbid* component render tests then got a generated skill teaching the forbidden
  thing. So fill them from the observed test bar, not from the default:
  - **Project has RTL / render tests** → keep the familiar shape: level (leaf / view) · scenario
    (renders with data, empty, error, primary interaction) · the query or event API it really uses.
    One trap to write into the row itself: a leaf that renders a table or list *fragment* (`<tr>`/`<td>`,
    `<li>`, `<option>`) cannot be rendered bare — React warns about invalid DOM nesting and the element
    has no `row`/`cell`/`listitem` role outside its parent, so `getByRole('row')` on a bare `<tr>` is a
    warning and a miss. The scenario names the wrapper the test renders it inside
    (`<table><tbody>…</tbody></table>`), or tests the fragment through the parent that renders it.
  - **Project forbids render tests** (`environment: "node"`, no Testing Library — see
    [discovery-checklist.md](discovery-checklist.md) §12 "the test bar fork") → **do not emit a render-test
    table.** Emit what the project actually does: unit rows for logic extracted to its util layer, store
    transitions, i18n key parity — then a separate manual-QA block for the screen states, naming the
    command that runs the app. Say in the table that render tests are forbidden, so the next reader does
    not add them back.
  - **Project has no tests at all** → say so, and make the checklist a manual-QA list. Do not invent a bar.
- **`{{ROUTE_LOCAL_PATH}}` / `{{SHARED_COMPONENT_PATH}}`**: the real paths, e.g.
  `src/app/(app)/<route>/_components/` and `src/components/ui/`. If the project has no route-local
  convention, say so and set `{{ROUTE_LOCAL_PATH}}` to the convention you agreed at Gate B2 — do not leave
  a path the repo doesn't use.
- **Gate-template generator comments**: each of the three gate templates opens with a
  `<!-- Generated by screen-creator-bootstrap … -->` comment addressed to **you**, not to the end user.
  After tailoring each template, delete its comment. Left in, it tells whoever opens the file that it was
  never tailored — and in testing the models that remembered to delete it and the one that didn't were
  running the same instructions, so this only happens reliably when it is written down and checked.
- **`{{SHARED_COMPONENT_INVENTORY}}`**: paste the inventory table from the first snapshot run (component ·
  path · uses). Add a line telling the reader to re-run the snapshot rather than trusting a stale table.
  **Completeness is load-bearing:** if the appendix curates a shorter "well-used" table instead of the
  full list, it must include **every** component the snapshot shows at 2+ uses — count them and say "all
  N are listed". Never write "the rest sit at 1" as a summary of rows you did not check: on the first
  real refresh that sentence was false at generation time (7 of 19 multi-call-site components were
  missing, including a whole area cluster), and the reuse scan trusted it — the exact failure the
  inventory exists to prevent. A curated subset with an honest "and M more at 2+, see the snapshot" is
  fine; a curated subset passed off as the whole bar is not.
- **`{{PROMOTION_RULES}}`** (component-checker only): **what only this repo can say about the threshold
  — never the threshold sentence itself.** `screen-creator`'s "Quality rules" already states the shared
  default (promote at the second call site, converting the first in the same change), and
  `component-checker`'s own header forbids restating the rules it points at. A fill that repeats that
  sentence puts one rule in two files, one of which says it must not be there — and the two then drift
  apart on the first edit, which is the whole failure the single-source arrangement exists to prevent.
  So where this project follows the default, the fill is a pointer plus the measurement:

  > Threshold: as stated in the sibling `screen-creator` skill's "Quality rules" — this project follows
  > it unchanged. Measured (2026-08-12): 0 of 2 shared components have 2+ call sites, so it is
  > forward-looking here rather than a verdict on existing duplication — **re-derive from the Step 0
  > snapshot; if its §9 `shared components` or `screens` row differs from these, this sentence is void.**

  Where the project genuinely disagrees — the team already keeps single-use components in the shared
  folder — that is an **override**, not a restatement: record what the codebase does, say plainly that it
  supersedes the sibling's default, and note the tradeoff instead of imposing a rule the codebase
  contradicts. A pointer and an override are both allowed here; a copy is not.

  **If nothing in the repo clears the bar yet, say so in the rule itself.** The snapshot detects this and
  prints "Nothing clears the promotion bar yet…" — carry that into the generated text with its expiry
  condition (the example above does), because a threshold no component currently meets is a rule
  `component-checker` installs and cannot exercise. Written flat, it reads as a check that ran and found
  nothing, when in fact there was nothing to check.

  One generated pair wrote this limitation into itself unprompted, which is the signal that it belongs
  in the guide rather than depending on the model noticing. It is the same expiry rule the measured
  slots above already carry — a count without its condition is a future instruction to skip work.
- **Appendix A body** (between the `<!-- APPENDIX-A:START -->` / `:END -->` markers): rewrite **every**
  `###` subsection from the confirmed recipe. These are the remaining slots — `{{FOLDER_LAYOUT}}`,
  `{{FILE_NAMING}}`, `{{ROUTE_SHELL_RULES}}`, `{{BOUNDARY_RULES}}`, `{{STATE_RULES}}`, `{{API_RULES}}`,
  `{{PAIRED_CONVENTIONS}}`, `{{SCREEN_STATE_RULES}}`, `{{FORM_A11Y_RULES}}`, `{{I18N_FORMAT_RULES}}`, `{{PERMISSION_RULES}}`,
  `{{SPEC_DOC_RULES}}` — one per subsection. Walk the headings in the file rather than this list — if the
  two disagree, the file wins. Carry any house-rule bullets from the project's own convention docs
  verbatim. Delete subsections that do not apply (no i18n section for a single-locale app; no permission
  section for an app with no roles). **Every sentence in Appendix A is either cited (`file:line`) or
  tagged `assumed`** — the provenance blockquote at the top does not cover a fill slipped into an
  otherwise-detected section, and a fill without its tag is read as observed convention by everyone after
  you.

**Delete a subsection only when the whole field is absent, not when only its usual shape is.** "No
permission section for an app with no roles" means no authorization at all. An app with route-level or
middleware authorization but no role model still has an answer to give — say where the gate lives and
that there is no role model yet — and deleting the section drops a field checklist §11 asks for. The
test: can you write one true sentence about this field in this repo? Then it stays.

Prefer **rewriting a section in the project's own vocabulary** over mechanically substituting words. A
section that still reads like Tailwind in a CSS-Modules project is a failure even if no `{{}}` remains.

## 3. Tailoring the snapshot script

The shipped `update-skill-context.sh` detects the web app root (single-app or monorepo child), the route
tree, the shared-component inventory with import counts, design tokens, hooks/stores, tests, and scripts.
Adjust:

- The shared-component folder list in section 3 if this project keeps them somewhere else
  (`src/ui/`, `packages/design-system/src/`).
- The route-local folder name in section 4 if the project uses something other than `_components`.
- Wire the run trigger: add a package script
  (`"update:skill-context": "bash .claude/skills/screen-creator/scripts/update-skill-context.sh"`).
  **Add the line, do not rewrite the file.** Parsing `package.json` and re-serialising it reformats
  every line — key order, indentation, the compact one-line `"scripts": { … }` many repos use — and the
  user's diff then shows the whole manifest changed for a one-line addition, which is both alarming and
  a merge conflict waiting to happen. Edit the text in place.

Run the script once after generating, after §4 has written the design-system files (an earlier run
records "No drift backlog is written" beside a backlog that exists), so `codebase-context.md` exists and
the first real invocation is fast. **Sanity-check the `uses` column** — if every component reads 0, the name extraction is not matching
this project's file naming and the reuse baseline is worthless; fix it before reporting.

> Adding this run-trigger is one of the few changes the bootstrap makes outside
> `<target>/.claude/skills/`. The others: seeding `docs/design-system/`, the `DESIGN.md` and
> `.impeccable/` that the DESIGN.md sync writes, and the `.codex/skills` link when that step runs. Call
> each one that happened out in the Brief report so the user knows which files outside the skills were touched.

## 4. Writing the design system (token source × applied design)

**The write rule first, because it is the one that destroys work.** If `<target>/docs/design-system/`
already exists, **do not write into it** — a filled-in tokens file overwritten by a template is silent
data loss, and the folder existing at all means someone has been here. Point `{{DESIGN_SYSTEM_PATH}}` at
it and move on. Nothing below earns permission to overwrite.

Otherwise, what you write depends on **both** discovery findings, not just the token source
(the matrix and the harvest procedure are in [design-harvest.md](design-harvest.md)):

| token source | applied design `none` | applied design `harvestable` |
|---|---|---|
| `absent` | copy the template, fill what the one representative screen shows, leave the rest `TODO` | copy the template and **fill it from the harvest** |
| `detected-thin` | do not copy; point at the source and name what it lacks | copy the template and fill it as the **semantic layer** the thin source lacks — say in `tokens.md` where the primitives live, and never edit that source |
| `detected` | do not copy; point at the source | do not copy the template; write **`migration.md`** (drift backlog) **+ `inventory.md`** (coverage map) — **and copy `contrast.js` beside them** |

**Whenever `docs/design-system/` is created at all, `contrast.js` goes into it.** Every cell above except
the two "do not copy; point at the source" ones writes files that invoke it by path
(`node docs/design-system/contrast.js "#616e7c" "#ffffff"` is a literal line in `migration.md`, and
`tokens.md` has one too), so a folder without it ships a command that cannot run. It is copied verbatim
from `assets/template-design-system/contrast.js` and needs no tailoring.

Fill from evidence, not from taste:

- `tokens.md` — **two tables, not one.** *Observed*: the value, how many files use it, one `file:line`,
  dated with the command that re-derives it. *Proposed*: the semantic name and what it maps to, marked in
  words as a recommendation the user approved at Gate B2. Mixing them into prose ("the primary color is
  `#2563eb`, which should be `--color-primary`") reads six weeks later as though the token exists. Reuse
  the project's own `variant=`/`tone=` vocabulary for the names — if the code says `danger`, the token is
  `--color-danger`, and renaming it to `error` because that reads better has stopped harvesting and
  started redesigning. Where a value did not clear the two-file bar, list it as a one-off rather than
  promoting it or dropping it silently.
- `migration.md` — the backlog: raw value · files · proposed token · notes, one row each, including the
  repeated class clusters that are really unextracted components. Head it with the sentence that says who
  applies it: **`component-checker` does, at Step 4, under user approval; the bootstrap never edits
  application code.** Without that line the file reads as a to-do the bootstrap abandoned.
- `components.md` — one line of **role** per component: what it is for, and the promotion plan. Do **not**
  restate the inventory here as a table of record. The snapshot regenerates that on every run and this
  file does not, so two inventories with one refresh path is not redundancy — it is a stale document in
  an authoritative-looking format, and it fails hardest on exactly the checks that depend on remembering
  what used to be there. Say at the top, in these words: *"the component list lives in
  `screen-creator/assets/codebase-context.md` and is regenerated by the snapshot; this file holds the
  judgments that cannot be derived — roles, promotion plans, known duplicates worth watching. If the two
  disagree about what exists, the snapshot is right and this file is out of date."* Then have
  `component-checker`'s Step 0 diff them and update this file as part of its pass, which turns doc
  maintenance into a byproduct of the audit instead of a separate chore nobody does.
- `patterns.md` — the screen-type conventions the project already demonstrates (how its list screen does
  paging, how its forms report errors). Its "Layout & composition" section is filled from the same
  discovery §7 fields that fill `{{LAYOUT_COMPOSITION_RULES}}` — same facts, stated once each place, and
  if the two ever disagree the appendix is the one the generated skill reads. Leave a section blank with
  a `TODO` when the project has no example yet; an honest blank is more useful than a fabricated standard.
- `inventory.md` — the coverage map: one row per design-system element (foundation, tokens,
  interaction, eight component categories), each with a status set from evidence — the
  shared-component inventory for component rows, the harvest scan for token rows, `missing` for
  everything unproven. Written whenever `migration.md` is, under the same never-overwrite rule; the
  fill rules are in [design-harvest.md](design-harvest.md) "Seeding the coverage inventory". This is
  the file the generated `screen-creator` flips rows in as screens fill gaps, so seed statuses
  honestly — an optimistic `filled` cancels the reuse-vs-build decision the row exists to inform.

**Contrast is measured, never estimated.** Any harvested color you propose for text gets a real ratio from
`docs/design-system/contrast.js` — which is why the matrix above copies that file into **every** folder it
creates, the backlog-only cell included: that cell writes `migration.md`, `migration.md` proposes tokens,
and a proposal carries a ratio. Only the two "do not copy; point at the source" cells end with no folder.
There, if you state a ratio anywhere (Appendix A included), measure it with this bootstrap's own copy at
`assets/template-design-system/contrast.js` and say in Appendix A that the target ships no measuring tool.
Never state a ratio you did not compute. A harvested palette makes ratios look endorsed when they were only
observed — if the project's muted gray fails AA on white, this is where that gets caught, and it belongs
in `migration.md` as a finding rather than in `tokens.md` as a proposal.

When you write no folder at all, point `{{DESIGN_SYSTEM_PATH}}` at what exists and say in Appendix A
where tokens are defined.

## 5. Generating the component-checker sibling

`component-checker` is emitted from the **same** recipe, so the two never drift.

1. **Copy** `assets/template-component-checker/SKILL.md.tpl` to
   `<target>/.claude/skills/component-checker/SKILL.md` (verbatim; edit slots in place).
2. **Fill** its slots from the confirmed recipe: `{{PROJECT_NAME}}`, `{{LANGUAGE}}`, `{{FRAMEWORK}}`,
   `{{CHECKER_TRIGGER_PHRASES}}`, `{{CONTEXT_SNAPSHOT_CMD}}`, `{{DESIGN_SYSTEM_PATH}}`,
   `{{BACKLOG_PATH}}`, `{{BACKLOG_INDEX_RULE}}`, `{{TOKEN_EXEMPTIONS}}`,
   `{{COMPONENT_LOCATION_RULES}}`, `{{PROMOTION_RULES}}`, `{{DESIGN_TOKEN_RULES}}`,
   `{{TEST_CONVENTION_RULES}}`, `{{VERIFY_TYPECHECK}}`, `{{VERIFY_SEQUENCE}}`,
   `{{VERIFY_COMMANDS_BLOCK}}`, `{{FORBIDDEN_PATTERNS}}`, `{{TOKEN_EXAMPLE}}`,
   `{{SHARED_COMPONENT_PATH}}`, `{{ROUTE_LOCAL_PATH}}` — then `grep -n '{{' ` the file, because this
   list goes stale before the template does.
   `{{TOKEN_EXAMPLE}}` is the token the example's dark-gray **text** colour (`#1f2937`) would map to in
   *this* project — a text/foreground/ink token, never a brand or primary one: a gray mapped to `bg-brand`
   (observed) reads as a wrong finding before the audit starts. If the project has no such token, change
   the hex in the same row to a raw value that genuinely maps to the token you pick — the first row of
   `{{BACKLOG_PATH}}` is the honest source when a backlog exists — and re-read the row: the slot is already
   wrapped in backticks, so a fill carrying its own leaves an odd count (`check.sh` fails the line).
   `{{FORBIDDEN_PATTERNS}}` carries the rules the project's **own** convention doc states (`CLAUDE.md`,
   `AGENTS.md`, `CONTRIBUTING.md`, `.cursorrules`). A repo that ships none is the common case, not a gap:
   say so in one line ("this project documents no conventions of its own; the rules above are what the
   code shows") and stop. Do not promote Findings into it — a Finding is what the repo does, a forbidden
   pattern is what the repo forbids, and merging them turns an observation into a rule nobody wrote.
3. **The Step 3 report example is illustrative, and its filenames must not exist in the target.** Its
   rows (`OrderDetailView.tsx (740 lines)`, `useOrders.ts:L6-14`, `SectionCard.tsx`, `date.ts`) read as
   findings, and an auditor that opens the generated skill sees a finished verdict about a file it has
   not looked at. Where a name collides with a real file — `useOrders.ts` in a repo that keeps one query
   hook per resource is the observed case, and that hook is the project's *convention*, not bloat —
   rename the row to something the repo does not contain, and keep the line sizes plausible for this
   codebase (a "740 lines" example in a repo whose largest file is 13 lines teaches the wrong bar). The
   Split row alone stays over the ~500-line split bar, since under it there is no finding; where no file
   here comes near that size, say so in the row instead of shrinking the number.
   Nothing here is a slot, so the placeholder grep will not catch it. Check it mechanically instead:
   pull **every** backticked name out of the example — with or without an extension, because the
   colliding ones are usually bare component names (`EmptyState`, `StatusBadge`, `Card`) rather than
   `Something.tsx` — and grep each against the target:

   ```bash
   awk '/^## Step 3/{f=1} f&&/^```/{c++; if(c==2) exit} f' <the checker> \
     | grep -oE '`([A-Z][A-Za-z0-9_]*(\.[a-z]+)?|[a-z][A-Za-z0-9_]*\.[a-z]+)[`:]|(^|[ (/])[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*\b' \
     | tr -d '`:( /' | sort -u | while read n; do
       grep -rqs --include='*.tsx' --include='*.ts' -w "${n%%.*}" <src> && echo "COLLIDES: $n"
     done
   ```

   The `awk` keeps it to the Step 3 example block, because Appendix A names real files on purpose
   (`Button`, `globals.css`) and those are not collisions; the `:` ending catches `useOrders.ts:L6-14`,
   and the bare PascalCase alternative catches unquoted names like the Split row's `OrderRow`.
   Every `COLLIDES:` line is a row to rename. A real component named in a finished verdict is worse than
   a made-up one: `EmptyState` is a component many repos have, and if it is already shared, the example's
   Promote row ("used by 3 routes → shared") is a false claim about a file the auditor has not opened.
4. **`{{BOUNDARY_CHECK_ROW}}`** — the boundary-misuse detector row, in this project's terms. App Router:
   `` `"use client"` on a page/layout whose children could stay server; the directive repeated on children
   | drags the subtree into the client bundle ``. Pages Router / a single-runtime SPA has no such boundary
   — delete the whole row rather than filling it with something that can never fire.
5. **Do not** give component-checker its own snapshot script or gate templates. It reuses
   `screen-creator`'s snapshot output and **references** `screen-creator`'s quality rules rather than
   copying them — that shared reference is what keeps the pair consistent. If you renamed
   `screen-creator`'s quality section heading, update the reference in component-checker to match.
6. Drop the detector table's rows that cannot apply rather than leaving checks that will never fire,
   then **renumber the rows that remain** so the table reads 1..n with no hole. The table ships with ten
   numbered checks plus two unnumbered conditional ones below it, so do not go by a remembered count —
   read it. When a row goes, check the skill's frontmatter `description:` too: it advertises what this
   checker finds, and a description still promising "misplaced runtime boundaries" after that row was
   dropped keeps routing work to a check that no longer exists. The description's list is the one to
   trim: "…oversized files, prop explosion, misplaced runtime boundaries, and accessibility gaps…".

## 6. Self-verification checklist (do this before reporting)

> Most of this list is mechanical, and `bash <this-skill>/evals/check.sh <target> [--design-system
> yes|backlog|no]` runs that half for you — `backlog` is the matrix's `detected` × `harvestable` cell,
> where `migration.md` + `inventory.md` + `contrast.js` are written and nothing else is; passing `no`
> there fails a correctly-generated install. It grades placeholders, generator comments, the snapshot command's code span,
> the snapshot run and its `uses` column, the cross-reference, the negative triggers, and whether every
> path named in Appendix A resolves. Run it, then read the rest of this list yourself: the judgement
> items below (vocabulary, provenance, build-order fit) are the ones that actually decide whether the
> generated pair is any good, and no grep settles them.

- [ ] `<target>/.claude/skills/screen-creator/SKILL.md` and `component-checker/SKILL.md` both exist with
      valid YAML frontmatter and a `description:` carrying triggers.
- [ ] **No `{{…}}` placeholder tokens remain** anywhere (`grep -R "{{" <dir>` returns nothing).
- [ ] **No generator comments remain** (`grep -R "Generated by screen-creator-bootstrap" <dir>` returns
      nothing) — a leftover one means that gate template was copied but never tailored.
- [ ] **No bootstrap vocabulary or bootstrap-document citation leaked** —
      `grep -nE 'Gate B[123]\b|Discovery Profile|discovery §|baseline §|house baseline|nextjs-baseline|convention-guide|house-verified'`
      over both generated `SKILL.md` files returns nothing (§2's vocabulary rule). The target has none of
      those documents, so each hit is a pointer the developer cannot follow.
- [ ] **The snapshot command's code span is not nested** —
      `grep -n 'Immediate action' <dir>/SKILL.md | grep '``'` returns nothing. A filled slot that carried
      its own backticks breaks the span it was dropped into. Scope the grep to that line: a bare
      `grep '``'` matches every ordinary ``` fence in the file and cries wolf.
- [ ] The snapshot command in the "Immediate action" line **actually runs** from the project root. If it
      names a package script, that script exists in the manifest you edited.
- [ ] Appendix A's provenance sentence matches reality — provisional wording if the fields were assumed,
      confident wording only if they were read from code.
- [ ] The discovery **Findings** list (discovery-checklist.md, "Defects are not conventions — keep a
      separate list") is in the generated file. The template has no heading for it, so **add one** at the
      end of Appendix A — this is the one place §2's "walk the headings in the file, the file wins" does
      not apply, because the section is required output the template simply does not pre-declare. Put it
      under its own
      heading at the end of Appendix A, introduced as observations rather than conventions — "these are
      what the repo currently does, not rules to follow". Findings are not `{{FORBIDDEN_PATTERNS}}`: that
      slot carries the project's own convention-doc rules, which is the opposite kind of claim. A Finding
      with nowhere to live gets silently promoted to a house rule by the next reader.
- [ ] **Every `file:line` in the pair resolves** — the file exists and has at least that many lines.
      `check.sh` grades this; a citation that survives it can still point at the wrong line, so re-open
      the ones you wrote from memory. One install cited `tsconfig.json:14` in a 13-line file.
- [ ] **Every backticked literal presented as repo content is in the repo** (`grep -rF`) — a class
      string, a column header, a UI label, an identifier. `check.sh` grades the non-ASCII ones, which is
      where the observed fabrication was (a Korean column header in no file in the repo). A quoted
      string with zero hits is deleted or reworded, never left because the sentence around it is right.
- [ ] **Every count says what it counted, and every superlative names its ties.** Re-run the command
      as you write the sentence; "the whole app is N files" beside "M of N source files" is one number
      wearing two meanings, and "the largest file is N lines (`X`)" is false when a second file is also N.
- [ ] **The interaction-state recipe passes this project's own token rule.** Take Appendix A's recipe
      class by class: each resolves to a project token, or sits in a value family Appendix A
      "Design system & tokens" says the rule does not cover. A recipe the same file tells you to paste and
      `component-checker` then flags is a contradiction that ships to every screen.
- [ ] Every path named in Appendix A's **folder-layout block** exists in the repo (route-local path,
      shared component path, design-system path, spec doc path). A path that does not resolve sends every
      generated screen to the wrong folder. Paths in Appendix A **prose** are not held to this: a
      future-convention path ("extract to `src/lib/format.ts` at the second call site") is correct
      precisely because it does not exist yet. `check.sh` grades the block and only notes the prose.
- [ ] The build order's levels match how this project actually composes a screen — no hook level in a
      server-fetching app, no server-component level in a Pages Router app.
- [ ] Verification commands are the project's real commands (spot-check one actually runs, e.g. lint).
- [ ] `node <target>/.claude/skills/screen-creator/assets/render-check.mjs --selftest` ran. The selftest
      answers one question only — can this machine drive a browser — and it is **not** the render rung.
      A passing selftest on a target that cannot serve a page (no `node_modules`, no dev command, an
      unreachable route) is still R3 or R4: the rung comes from §12b, and Appendix A records both, in
      those words. "no browser found" is not a generation failure — it goes into Appendix A's render-reachability sentence as R4
      on this machine, so Gate 2 plans with it instead of discovering it at Gate 4.
- [ ] **A rung capped by the machine or the checkout carries its condition and the read-only check that
      voids it** (no `node_modules`, no browser, a stylesheet that only exists after a build), plus the
      rung the repo reaches once that condition clears. Gate 2 runs that check before trusting the line;
      a bare "R4" is a verdict about one afternoon that turns half of Gate 4 off for good.
- [ ] **`component-checker`'s promotion-threshold section points at `screen-creator`'s rule or overrides
      it — it never repeats it.** The same sentence in both files is the drift the pair is built to
      avoid, and the checker's own header forbids it.
- [ ] The snapshot runs clean, writes `assets/codebase-context.md`, and its `uses` column is non-zero for
      at least one component.
- [ ] `component-checker`'s quality-rules cross-reference names a section that actually exists in the
      generated `screen-creator/SKILL.md`.
- [ ] **`{{BACKLOG_PATH}}` resolves to a file that exists** (or the backlog genuinely was not written and
      the row says so). This is the one dangling reference the pair cannot detect at runtime — it just
      silently re-derives the backlog every audit. **Every mention of that file in component-checker is
      the full path** — a bare `` `migration.md` `` inside a folder listing ("docs in `docs/design-system/`:
      `tokens.md`, `migration.md`…") is graded dangling by `check.sh`, and one such listing in an
      Appendix A prose line failed an otherwise clean install.
- [ ] **§5.4's route-local guidance does not contradict itself.** On a project with no route-local tier,
      `{{ROUTE_LOCAL_PATH}}` gets filled with the shared folder, and the machine sentence then reads
      "create it route-local (`<the shared folder>`), not shared" — with a blockquote underneath arguing
      against doing what it just told you to do. Rewrite the "New" bullet and the "Why default to
      route-local" block in the project's own terms (what *is* the one-way door here? usually the
      vendored/atomic layer), or interview the field at Gate B2. **`component-checker`'s Step 3 example
      breaks the same way and is not covered by that rewrite**: its Promote row reads "used by 3 routes →
      `<the shared folder>`" from `<the shared folder>`, and its Consolidate row pairs two identical
      paths. Rewrite or drop both rows when there is no route-local tier. `check.sh` now fails on the
      contradiction; it cannot tell you the rewrite is *good*.
- [ ] **The test-scenario table and checklist match the project's real test bar.** If the target forbids
      component render tests, `grep -rn 'getByRole\|userEvent\|testing-library' <target>/.claude/skills`
      returns nothing outside the snapshot script's detection branches. A generated skill that teaches a
      forbidden practice is worse than one that says nothing about testing.
- [ ] **No unfilled design-system template survived** — `grep -RIl 'Seeded by screen-creator-bootstrap'
      <target>/docs/design-system` returns nothing. Each template carries a "delete this comment once
      filled" marker precisely so a copied-but-untouched file is detectable; a surviving one means the
      folder exists and reports a design system that is entirely placeholder.
- [ ] If a harvest ran, `tokens.md` keeps **observed values and proposed names in separate tables**, and
      the observed table carries its date and re-derivation command. A file that states a proposed token
      as fact is the one error here that never gets re-checked, because it reads as settled.
- [ ] If a harvest ran, `migration.md` exists, its rows are real values from the scan, and its opening
      names `component-checker` as the applier. A backlog with no owner reads as abandoned work.
- [ ] Every proposed color token used for text has a **measured** contrast ratio (from `contrast.js`),
      not an estimated one — and any pair failing AA is recorded as a finding in `migration.md` rather
      than proposed in `tokens.md`. `check.sh` now enforces this by recomputing every ratio the docs
      state, so do not hand-write one: **a ratio must name both colors (hex or `oklch(...)`) on the same line**, or it is
      unverifiable by the script, by a reviewer, and by you in six weeks. This became a script because
      the prose version of the rule was written, actioned, and then broken by the next author one day
      later — a rule only holds where it intercepts the action, and prose intercepts reading.
- [ ] Both descriptions include at least one negative trigger, and they do not overlap: "build a new
      screen" must route to `screen-creator`, "clean up duplicated components" to `component-checker`.
- [ ] No leftover *source-project vocabulary* (this repo's names, `lime-note`, sample route names) unless
      the target genuinely uses them. NOTE: the shipped `update-skill-context.sh` intentionally keeps
      multi-library **detection branches** (it sniffs for `zustand`, `jotai`, `jest`, … to stay
      reusable). Those literals inside the script are expected — do not strip them.
- [ ] **Grep the whole generated file, not just Appendix A**, for terms wrong for this target (on a
      CSS-Modules project: `tailwind|@theme`; on a Pages Router project: `use client|route group|
      loading.tsx`). If the machine prose carries them, that is a source-template defect — fix it
      upstream, not just in the copy.
- [ ] **Appendix A "Edges & interaction states" carries literal class strings, not descriptions.** The
      focus-ring line must be a string the generated skill can paste — never "a visible focus ring",
      which is a paraphrase, and which is exactly how one screen ends up with `focus:` and the next with
      `focus-visible:`. **Where the string comes from depends on which of §2's three cases you were in.**
      Only the first is grep-able: if the kit's controls carry state classes, `grep -rF '<the string>'
      <src>` must hit the kit `Button` or the representative screen. On a greenfield target, or a kit
      whose controls ship no state classes at all, the string is a baseline fill (translated into this
      project's tokens) and **grep will not find it** — that is correct, not a failure; what §6 requires
      there is that it is marked `assumed` and that every **colour** in it is one the project actually
      defines. Check that instead: each `bg-*` / `text-*` / `outline-<colour>` / `border-<colour>` names
      a token in the source. Width, offset and opacity utilities (`outline-2`, `outline-offset-2`,
      `opacity-50`) are **not** graded here — they sit in value families most projects tokenize nothing
      for, and §5.4's token rule says so explicitly. Demanding a token for them is how the recipe you
      just told the reader to paste becomes drift the moment it is pasted. `check.sh` fails the section when it is the literal slot or is empty; only you
      can tell a real string from a plausible one.
- [ ] **Cross-skill consistency**: both Appendix A sections state the same substantive facts the same way
      — same component paths, same token source, same verify commands, same test bar.

## 7. Brief report

Report: both generated skill paths; the design-system path (seeded or pre-existing); the conventions they
were tuned to (router, boundary, state split, styling); which fields were `assumed`; the manifest line you
added; and the one-line command to regenerate the snapshot. Keep it short unless something failed.
