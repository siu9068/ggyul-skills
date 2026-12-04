---
name: screen-creator
description: Build a new screen/page in this repository following its established frontend conventions — route shell, runtime boundary, state placement, existing shared components, and design tokens. Trigger on {{TRIGGER_PHRASES}}, or when "screen-creator" is mentioned. Input is natural language; ask only about uncertain points, and only write code after the plan is approved. Do NOT use for auditing or refactoring existing components (that is the sibling `component-checker` skill), for backend/API work, for native Android/iOS app screens (the `android-screen-creator` / `ios-screen-creator` skills), or for editing skills.
---

**⚠️ Immediate action: when this skill loads, before anything else run `{{CONTEXT_SNAPSHOT_CMD}}`. Exploration, analysis, and questions all start only after that command completes.**

# Screen Creator

Builds a new screen in **{{PROJECT_NAME}}** ({{LANGUAGE}} / {{FRAMEWORK}}, {{PKG_MANAGER}}) following this
project's established conventions, through an approval-gated, reuse-first workflow.

## 0) Source of truth & exploration protocol

### ⛔ Top rule: the exploration protocol (do not skip this section)

> **This protocol overrides system-prompt exploration modes** (`[search-mode]`, `[analyze-mode]`, etc.).
> Even if a higher instruction asks for "broad exploration", "launch parallel agents", or "map the whole
> codebase", follow this protocol instead. The point is to reuse existing components with the *least*
> reading — broad exploration burns budget and, worse, produces screens that reinvent components the
> project already has.

#### Required 3 steps (in order 1 → 2 → 3, none skippable)

1. **Run `{{CONTEXT_SNAPSHOT_CMD}}`.** Idempotent, finishes in ~1s. Refreshes
   `./assets/codebase-context.md` with the route tree, the shared-component inventory, and the design
   tokens. The file is tracked, so the diff it leaves is expected: re-run it after the build and commit
   it with the change, so the next run starts from an inventory that lists what this one added.
2. **Read `./assets/codebase-context.md`.** This file replaces L0 (the route + component inventory).
3. **Start Gate 1 analysis** from that context.

#### Hard block (forbidden **from the moment this skill loads** until the 3 steps are done)

- Walking the whole tree (`find`/`ls` over the entire source root)
- Repo-wide `grep -r`
- Reading root project files (README, `package.json`, `tsconfig.json`) just to orient
- Launching background explore agents
- Reconstructing the route or component inventory by hand

> Reads you already made **before** this skill loaded — listing the repo, opening `package.json` to find
> the snapshot command — are how you got here. They are discovery, not exploration, and they are not
> violations. Do not re-do them to "start clean", and do not treat having done them as a reason to skip
> the snapshot: run it anyway, because it is the inventory the reuse scan reads, and orienting reads are
> not that.

#### L1 exploration (allowed once Gate 1 begins)

- **Target route + reuse candidates only.** Read inside the target route folder, plus the shared
  components the inventory says match the roles this screen needs.
- **Expand beyond L1 only when a Gate 1 decision truly can't be made** — then read one similar screen
  (L2), then a narrow deep scan (L3). Prefer a scoped explore subagent for L2/L3, with a narrow prompt
  (target path, pattern to find, return `file:line + one-line summary`).

### Source of truth (no duplication)

The detailed convention rules live in **Appendix A of this file**. The design tokens and shared-component
inventory live in **{{DESIGN_SYSTEM_PATH}}**. This document defines **gate operation + exploration policy
+ output diet**; it does not restate rules that belong in the codebase.

References:
- `./assets/codebase-context.md` — route tree, shared components, tokens, scripts (replaces L0)
- **{{DESIGN_SYSTEM_PATH}}** — token names and the component inventory this screen must reuse from
- `./assets/ui-defaults.md` — the fallback for every value the project has no token or recipe for
  (gaps, insets, line-heights, touch targets, timings), read while building (§5.4)

---

## 1) Base policy (balanced mode)

Keep "minimum exploration for reuse", without inflating default output/exploration/reporting.

### 1.1 Default exploration (always)

- **L0: inventory** → replaced by `./assets/codebase-context.md` (no dynamic traversal)
- **L1: reuse scan — two halves, both required:**
  - **UI roles** → for each role this screen needs (table, form field, empty state, modal…), check the
    component inventory (context file §3) for one that already plays it — **then the route-local files of
    other routes (context file §4)**: a role match there is a **promote** candidate (§5.4), never a
    rebuild. Cross-route duplication starts exactly here, because a route-local match is invisible to the
    shared inventory. Read at most 1–2 of them.
  - **Behaviour** → for each *action* this screen performs (fetch, teardown, format, validate, convert,
    guard), scan the exported symbols in context file §6 (hooks / stores / lib). Grep the one that
    matches before writing your own. Inline logic that was never exported is invisible to §6 — before
    writing a nontrivial inline snippet (an error-message mapping, a blob-download sequence, a format),
    grep its key call (`instanceof`, `createObjectURL`, …): a hit in another screen means extract a
    helper and update both call sites, never write a second copy.

> **Do not skip the behaviour half — it is where the bugs are, not just the duplication.** A duplicated
> button looks wrong and someone deletes it. A hand-written teardown that forgets to release one stream,
> close one context, or clear one timer passes typecheck, lint, test, and build, and ships. The existing
> export encodes edge cases discovered the hard way; a fresh one written from the request text encodes
> only the request. An export with **zero call sites is a candidate, not dead code** — check whether it
> was written for exactly this job before concluding it is unused.

### 1.2 Optional exploration (as needed)

- **L2: read one similar screen** — only when the user wants "decide from code, no questions", or L1
  alone can't confirm a pattern. Priority: the closest screen by type (list / detail / form).
- **L3: deep scan** — only when permissions, complex derived data, or cross-screen state make the plan
  ambiguous. Never a broad scan that replaces the context file.

### 1.3 Ambiguity default

- **If the screen's purpose or data source is ambiguous, resolve with one question** (default). If the
  user wants "decide from code", read one similar screen (L2) to narrow it.

### 1.4 Output diet (Brief by default)

- Default responses are a **short summary (Brief)** only.
- **Detailed reports only on request, or on failure/blocking.**
  - Gate1 detail: `./assets/gate1-decisions-template.md`
  - Gate2 detail: `./assets/gate2-plan-template.md`
  - Final detail: `./assets/final-report-template.md`

### 1.5 Stop condition

Stop exploring when any holds: the same pattern is confirmed ≥2×; Gate 1 decisions (route, shell, data
contract, state placement, reuse decisions, screen states) are settled with 0–3 questions; more
exploration wouldn't change the conclusion.

---

## 2) Gate operation (approval-based)

- **GATE 1 (Decide)**: context + reuse scan → decisions → questions (if any) → user approval
- **GATE 2 (Plan)**: component tree, file list, commonization decisions, build order, verification → approval
- **GATE 3 (Build)**: leaf-first implementation + run verification
- **GATE 4 (Report)**: result summary (Brief by default)

### 2.1 Before Gate 2 approval — forbidden

Creating/editing files (any code change); writing implementation code (even inside the response); running
lint/test/build/dev. Only read/search/list is allowed — plus two things that write **outside** the repo:
`render-check.mjs --selftest` for the Gate 2 render plan, and the Gate 2 layout sketch (§4 item 2), which
copies `wireframe.html` to a scratch path. Neither touches a file the project owns.

### 2.2 Before Gate 3 approval — HARD BLOCK

After printing the Gate 2 plan, until the user **explicitly** approves Gate 3: no file changes, no
implementation code in the response, no todo list for implementation, no lint/test/build/dev.

> ⚠️ Ending a Gate 2 plan with "shall I build it?" is **asking a question, not receiving approval.**
> Approval = an explicit "go / proceed / 진행해 / ㅇㅇ".

### 2.2b Small deltas: one gate, one approval

When the change is **3 files or fewer, adds no route, and adds no data contract**, print Gate 1 and
Gate 2 in a single message and take **one** approval for both. Everything else holds unchanged: both
gates are printed in full, and no file is touched before that one approval.

Two stops for a two-line change is ceremony, and a rule that feels like ceremony gets skipped — along
with the rules next to it that were load-bearing. This exception exists so the gate that actually
matters (nothing is written before a human says go) survives on small work instead of being quietly
abandoned. If you are unsure whether the delta is small, it is not: print them separately.

### 2.3 When there is nobody to approve

The gates exist to stop **unapproved** work, not to stop work. Decide which situation you are in before
Gate 1 ends, mechanically — do not guess mid-plan:

| test | you are | what to do |
|---|---|---|
| a human is there to answer and the request did not pre-approve | **interactive** | normal gates: print, stop, wait. |
| nobody is there to answer (headless, cron, subagent) | **non-interactive** | the invoking request **is** the approval. Still print Gate 1 and Gate 2 in full — they are the record someone reviews afterwards — then continue to Gate 3 without pausing. |
| the request pre-approved ("바로 만들어줘", "go ahead and build it", "no questions") | **pre-approved** | same: print the gates, do not stop on them. |

The test is whether a human is present to answer, not whether a particular tool name exists. Where the
runtime offers a structured question tool (`AskUserQuestion`), use it; where it does not but a person is
there, ask the same questions in plain text and wait for the answer.

Stopping in a non-interactive run means the screen is never built and the plan is thrown away — that is a
failure, not caution. What you may **never** skip, in any mode: the snapshot, the reuse scan (§1.1),
leaf-first order, and the Gate 4 verification. Those are what make the output correct; the pause is only
what makes it *approved*. If you proceed without a human, say so in the report and list every decision you
made alone, so the review that did not happen up front can happen after.

> **These gates withhold approval; they do not manufacture missing inputs.** Non-interactivity licenses
> you to proceed without a *decision*, never to invent a *fact*. Gate 1 decision #3 still stands: if the
> endpoint this screen needs does not exist, you cannot plan against an imagined payload. Derive the
> contract from the nearest real response type, mark every field unconfirmed, build against it, and put
> the unverified contract at the top of the Gate 4 report — or stop and say the API is missing. What you
> may not do is quietly invent a response shape and report the screen as done. The same holds for a
> design token that does not exist and a permission model nobody has defined: absent input is reported,
> not filled in.

---

## 3) GATE 1: Analysis & Decisions

From the context file, settle the screen's shape. **The reuse scan is the point of this gate** — a screen
built without it silently duplicates components that already exist.

**First: does this screen already exist?** Check the route in the context file before deciding anything
else. If files are already there, this is an **edit, not a build**: read what exists, say what you found,
and scope the change to the delta. Do not recreate a screen from scratch over working code — you will lose
fixes that are not in the plan and cannot be seen from the request. If the existing screen contradicts the
request, that is a Gate 1 question, not a licence to replace it.

**In edit mode, answer these four instead of the seven below.** The seven are shaped for a screen that
does not exist yet; forcing them onto a delta produces a table of "N/A" and hides the questions that
actually decide whether the edit is safe:

| # | Delta decision | Notes |
|---|----------------|-------|
| D1 | **What changes** | the smallest set of files, and the one behaviour being added or altered |
| D2 | **What must NOT change** | which existing behaviours the touched code already provides. Name them explicitly — they are what a regression will be measured against |
| D3 | **Blast radius** | every other caller/screen reaching the code you touch (grep the symbol, do not guess). A shared component, store action, or CSS rule has call sites the request never mentions. This feeds the §3.1 scope ledger — listing the callers is not the deliverable, deciding each one in/out is. **A symptom is fixed at its root, once:** when the request names a broken behaviour, the fix goes in the shared function or component every caller routes through — one guard there is a smaller diff than one per caller, and patching only the path the request names leaves the sibling callers broken |
| D4 | **Interaction with existing states** | how the delta behaves during the states the screen already has — in flight, paused, disabled, error, mid-submit. Most edit bugs live here, not in the happy path |
| D5 | **Paired registration** | every convention this delta touches that is registered in **more than one place**, and whether all of them are filled. Appendix A "Paired conventions" holds this project's list; a row there is not a style note, it is N edits that must land together. This is the one check a clean diff, a green verify chain, and a grep all miss at once, because the defect is an **absent** declaration and absence has no string to search for |

Then reuse the seven below **only for what the delta genuinely touches** (typically #3 data contract and
#5 reuse), and write "unchanged" for the rest rather than re-deciding settled things.

For a new screen, decide these seven, then ask only what code can't settle (0–3 questions max):

| # | Decision | Notes |
|---|----------|-------|
| 1 | **Purpose & audience** | what the user accomplishes here; which role(s) can see it. **If the request asks for more than the purpose needs, say so in one line** — "request: a dashboard with five charts; the purpose is served by a table and one chart" — as an option the user picks, never a cut you make alone. The lazier version that still meets the purpose is usually the right screen, and naming it here costs one line; discovering it at Gate 4 costs the build |
| 2 | **Route & shell** | path, which shell/section it belongs in, how it is guarded |
| 3 | **Data contract** | which endpoint(s) and response type. **If the API does not exist yet: stop only when the shape cannot be responsibly derived** (novel domain, no sibling endpoint, correctness hangs on field semantics). Otherwise derive a provisional type from the nearest real endpoint, quarantine it — one commented block in one file, naming what was guessed — and put it at the **top** of every gate output and the final report as the thing to review. Never scatter guessed fields through the code, and never report the screen as done without flagging the unconfirmed contract (§2.3) |
| 4 | **State placement** | split every piece of state: server (query) / client (store or local) / URL (shareable). Filters, the active tab, the selected item — anything a shared link or refresh must restore — go to the URL, not `useState`; this is the split most often silently skipped |
| 5 | **Reuse decisions** | per UI role: reuse / promote / new (see §5.4 "Commonization") |
| 6 | **Screen states** | which of loading, empty, error, unauthorized, success this screen actually has |
| 7 | **Tokens & layout** | which design tokens and layout primitives it uses from {{DESIGN_SYSTEM_PATH}}, and which page container it renders inside (Appendix A "Layout & composition"). If an `inventory.md` coverage map lives there, check the rows for every element role this screen needs: a `filled` row names what to reuse, a `missing`/`partial` row means this screen builds the element — and flips the row (§5.4) |

### 3.1 Scope ledger (required output, both modes)

The request names one screen. The change usually does not stay in it. **Produce the ledger before the
Brief** — one row per *other* screen this change can reach — and end it with the scope choice. Skip it only
when the ledger comes out empty.

Two inputs, both mechanical. Do not reason about reach; grep it.

1. **Shared-code reach.** For every shared file the plan edits — a shared component, a CSS rule or design
   token, a store action, a hook — list its call sites (`grep -rln "<Symbol>" <source root>`). Reach
   classes differ by an order of magnitude, so name which one applies: a component mounted from a shared
   layout or root shell is live on **every** route beneath it; an area-scoped stylesheet stops at its
   area; a token in the global theme crosses areas while one in an area sheet does not.
2. **Cross-cutting axis.** If the request names a *property* rather than a feature — responsive, dark
   mode, i18n, a11y, performance — its natural scope is every screen that shares the touched code, and
   the request as written covers one of them. Name the axis and say "1 of N".

| screen / route | why it is reachable | default |
|---|---|---|
| … | shares `<Symbol>` | out |

Default every row **out** except the screen the user named, then present the choice. **This is required
output, not one of the ≤3 ambiguity questions** — the cap is on questions about the target screen's own
shape, and a scope question that competes with a data-contract question loses every time:

1. only the screen this request named — the out rows stay out, under the guarantee below
2. every affected screen
3. pick from the list

**An `out` row is a promise that the screen comes out unchanged, and a clean diff is not evidence for a
shared-code edit.** That is the whole point of writing it down. When the edit lands in shared CSS or a
shared component, the out screen's own files do not change and it still renders differently — so
`git diff` is empty and the screen is broken. The only check that holds is seeing it: render every `out`
row at the same rung as the target (§6.0). If there are more than three, render one per shell/area and
say in the report which you sampled and which you did not. If an out screen *cannot* be left unchanged,
it is not out — bring it in scope or change the approach, and say so at Gate 1 rather than discovering it
at Gate 4.

**Brief output:** analysis summary (1–3 lines); the seven decisions (settled/open); the §3.1 scope ledger
and its choice; questions (if any, ≤3); "Shall I write the Gate 2 plan?"

Detailed report (on request/failure): `./assets/gate1-decisions-template.md`.

---

## 4) GATE 2: Implementation Plan

Break the screen into a component tree, a file list, and a verification plan.

**Brief output:**

1. **Component tree** — a small ASCII tree from route down to leaves, marking each node
   `[reuse] / [promote] / [new]` and, where this project has more than one runtime side, which side it
   runs on:
   ```
   {{COMPONENT_TREE_EXAMPLE}}
   ```
2. **Layout** — *where* the boxes sit, which the tree above does not say. The branch is decided by the
   mode Gate 1 already settled, **not** by how novel the layout feels:
   - **edit mode** (§3 found the route already there) → the layout is already on screen. One line on
     what moves, and stop.
   - **new screen** (the route does not exist yet) → **offer the sketch editor.**
     **Every new screen, no exceptions** — before the rest of this plan is written.
     Copy `./assets/wireframe.html` to a scratch path, rewrite its `wf-boxes` JSON block from the
     tree above (one entry per node — `id`, `tag` = reuse/new/promote, `note`), print the
     absolute path, and **STOP and wait**: "열어서 박스를 끌어다 놓고, 회색 글씨를 클릭해 각 박스에
     들어갈 내용을 적은 뒤 완성 → JSON 붙여넣기, 건너뛰려면 `skip`."

     **`note` is a seed, not a label.** It becomes the box's editable content slot in the editor, so
     write your best guess at what goes *inside* — `"컬럼: 이름 / 상태 / 등록일 / 액션"`, not
     `"목록"`. A restatement of the component name wastes the one field where the user can be
     specific without knowing any code, and a wrong guess is cheap: they click it and fix it.
     Seed **within the density budget** (§5.4 "Layout & composition"): propose the columns and fields
     the screen's purpose needs, not everything the response type carries — a seed that lists every
     API field anchors the user to a cluttered screen, because people prune a default far less often
     than they extend one. Adding a field back costs the user one click; a wall of them costs the
     screen its readability.

     A sibling screen with the same shape is a **default to put inside the offer** ("보통 `/…`처럼
     header → filter → list인데 그대로 갈까요?"), never a reason to withhold it. That call is the
     user's — the point of this step is that they make it with a mouse. Declining costs one word; not
     asking is the defect.

     Only two things skip it, and both get said out loud: a **non-interactive** run (§2.3 — nobody can
     paste JSON back) or an explicit `skip`. A pre-approved run ("바로 만들어줘") still gets the
     offer: that pre-approval covers *approval*, and a sketch is an *input* (§2.3, last paragraph).
   - **Required output line, either branch:** `Layout: mirrors /…` or `Layout sketch: pasted / skipped
     by user / skipped (non-interactive)`. An offer nobody recorded is an offer that did not happen —
     that is how this step goes missing.
   - **Composition line, either branch:** name the page container this screen renders inside (from
     Appendix A "Layout & composition") and, for a list/table screen, the column set — what is shown in
     the row versus deliberately deferred to the detail view. A sketch records *where* boxes sit; this
     line records the two composition decisions a sketch cannot show, and writing them here is what lets
     the approver push back on density before anything is built (§5.4 "Layout & composition").

   **What a sketch records — these, and nothing else:**

   | field | meaning |
   |---|---|
   | row order | which row comes first. The one thing a component tree cannot express |
   | `span` / `spanSm` | width out of 12 at two breakpoints. Desktop: a row's spans always sum to 12, and they are a **ratio** — a box hidden in some state gives its columns back to its row-mates in proportion, so build the row with `flex: <span>` or `fr`, never a hardcoded 12-column span per state. Mobile: widths **wrap** instead of summing, so `spanSm: 12` means "its own line" — which is what stacking is |
   | `height` | row height intent — `auto` / `fill` / `fixed`. An intent, never a number |
   | nested rows | present only on a box that holds its own rows |
   | `role` | semantic landmark — `header` / `nav` / `main` / `aside` / `section` / `form` / `footer`. Set where it matters, absent where it does not, so the build emits landmarks instead of div soup |
   | `states` + `hiddenIn` | which screen states the sketch covers, and which boxes are absent from each. This is Gate 1 decision #6 made visible |
   | `content` | what goes **inside** the box — columns, form fields, the primary action's label. The one thing neither the tree nor the boxes can show, and the field a non-frontend approver can fill most precisely. Seeded from `note`, click-to-edit in place, multi-line. Treat a returned `content` as a **requirement**, not a hint: a table whose sketch says four columns ships four columns |

   It has no pixels and you must not invent any: the spec feeds ordinary flex/grid built from this
   project's tokens, never absolute positioning or magic `px`. `content` is the same deal one level
   in — it says *what* is in the box, never how it looks; colour, weight, and spacing still come from
   {{DESIGN_SYSTEM_PATH}}. `fixed` means "a set height taken from
   this project's spacing scale" — *which* step is a build decision, not a sketch one.

   **Nesting is optional and narrow.** The component tree already says what contains what, so nest a
   box only when *where its children sit inside it* is the thing being decided. A sketch that mirrors
   the whole tree one level at a time is just the tree again with worse ergonomics.

   **One layout, several states.** The layout is decided once, in the `success` tab; the other state
   tabs toggle **presence only**, and the editor locks layout editing outside `success` so four states
   cannot drift into four contradictory layouts. An empty state that "replaces the table" is recorded
   as the table hidden and the `EmptyState` box shown *in the same slot at the same width* — which is
   what the code will do anyway. Without this, §6.0's "check the render against what you intended" has
   no recorded intent for any state but the happy path, which is exactly where screens ship broken.

   **A sketch is re-editable, so never make the user redraw one.** 완성's JSON goes back in through
   불러오기, and ⌘Z/Ctrl+Z undoes. When the layout changes later — at Gate 3, or after a render check —
   hand back the spec they pasted and ask them to adjust it. Re-opening a blank editor throws away a
   decision they already made.

   **The mobile column is not optional filler.** A screen sketched at one width ships a responsive
   guess, and responsive is exactly the cross-cutting axis §3.1 warns about — one screen sketched wide
   is "1 of N" on every breakpoint. Flip the editor to 모바일 before pressing 완성, even if the answer
   is "everything stacks": stacking recorded is a decision, stacking assumed is a bug waiting.
3. **File list** — expected create/modify, with the full path each will live at — **and any new
   dependency, named with the ladder rung it failed** (§5.4: why neither the inventory, the platform, nor
   an installed package covers it). A dependency that appears first in the diff was never approved.
4. **Commonization decisions** — one line per `[promote]`/`[new]`, with the reason (§5.4). A `[new]`
   component that has no reason recorded is a red flag: re-check the inventory.
5. **Build order** — leaf-first: {{BUILD_ORDER}}.
6. **Test scenarios** — per the project's real test bar (Appendix A "Test convention"), which may be
   "no component render tests at all". That convention decides which levels get a test; the scenarios
   below are for the levels it covers, so a level it leaves untested gets none here. Cover the screen
   states decided in Gate 1, not just the happy path:
   {{TEST_SCENARIO_CHECKLIST}}
7. **Verification commands** — {{VERIFY_SEQUENCE}}.
8. **Render plan** — which rung of the §6.0 ladder this screen can reach, and how: the
   `./assets/render-check.mjs` invocation (URL or harness file, the `--wait-for` selector that proves
   the loaded state, and any `--cookie` a gated route needs). Run `--selftest` once here — it is not a
   build; "no browser found" makes the plan say R4. Decide it *here*, not after the build: if only R3 is reachable, that is a Gate 2 fact the
   approver should see, and knowing it early is what makes the §5.4 class-name discipline non-optional. The plan covers **every row of the
   §3.1 ledger** — `in` rows are built and verified, `out` rows are rendered to prove they did not move.

   **Read the rung from Appendix A "Test convention"'s render-reachability line — then check the
   condition that line was measured under, because a rung is a measurement and measurements expire.**
   Where it caps the rung on something outside the code — no `node_modules`, no browser on this
   machine, a stylesheet that exists only after a build, a dev server that would not start — the line
   names the read-only check that voids it (`test -d node_modules`, `ls <stylesheet>`,
   `render-check.mjs --selftest`). Run that check. **Reads are allowed here; starting the dev server is
   not, until Gate 3 (§2.2)** — that ban stands, and this step works inside it.
   If the condition still holds, the recorded rung stands. If it has cleared, the recorded rung is
   **void, not authoritative**: plan the rung the line names for the cleared case, say in the plan that
   Appendix A's line is stale and must be rewritten, and confirm the rung at Gate 3 where the server may
   run. A rung that outlives its condition turns half of §6.0 off — every interaction state reports
   "not exercised (R4)" and every `out` row reports "unverified" — on a screen that renders fine.
9. "Shall I proceed to Gate 3 with this plan?"

Detailed plan (on request/failure): `./assets/gate2-plan-template.md`.

---

## 5) GATE 3: Build (leaf-first)

### 5.1 Todos

Gate 3 is multi-step: split it into per-level todos, one `in_progress` at a time.

### 5.2 Why leaf-first

Build inward-out — a leaf that takes plain props can be rendered and tested with no route, no provider,
and no network. Starting at the route entry means nothing is verifiable until everything exists, so
mistakes surface last instead of first. Trace requests outside-in; build inside-out.

### 5.3 Build order

In the Gate-2-approved order. This project's levels, innermost-first:

{{BUILD_ORDER}}

Where this project tests a level, write its test first (🔴 Red: failing test → 🟢 Green: minimum
implementation → 🔵 Refactor). Do not exceed the project's real test bar (Appendix A "Test convention").

Final step every time: **integration verification** — {{VERIFY_SEQUENCE}}.

### 5.4 Quality rules

**Commonization — reuse before you write.** Before creating any component, check the inventory for one
that plays the same *role*. Names differ; roles repeat. Then choose one of three:

- **Reuse** — the existing component fits, or fits with one added optional prop. Add the prop as an
  optional field or a discriminated-union variant so existing call sites keep compiling.
  **Open the file before composing with it.** "Reuse `Button`" without reading `Button` means writing its
  prop names and class names from memory, which is the same act as inventing them. Its variant list, its
  defaults, and the class strings it emits are all things you will otherwise guess.
  **A kit component that is itself a Finding is still the reuse target.** When the inventory's control
  for the role carries a defect Appendix A lists — a hardcoded colour, an inline style contradicting its
  classes, a missing state — the answer is reuse **by fixing it there, once**: the fix is a Gate 2 line
  item, its other call sites go in the §3.1 ledger, and the screen composes with the repaired component.
  A parallel hand-written control beside a broken kit one is the duplication this whole section exists
  to stop, and it leaves the defect in place for the next screen. Rewriting the kit wholesale is the
  other failure — fix the named defect and keep its API.
- **Promote** — a route-local component is now needed by a **second** screen. Move it to the shared folder
  and update both call sites in the same change. The same rule covers behaviour: inline logic about to be
  written a second time (§1.1) moves to the project's helper location, both call sites updated.
- **New** — the role is genuinely new. Create it **route-local** ({{ROUTE_LOCAL_PATH}}), not shared.

> Why default to route-local: the shared folder is a one-way door. A component with a single call site
> that lives in `shared/` absorbs every screen's requirements and its props swell until nobody can change
> it safely. The second call site is what reveals the real abstraction — waiting for it is cheaper than
> guessing it. Promote on evidence, not on anticipation.

> **Prop-explosion signal:** more than ~8 props, or more than ~3 boolean props, usually means two
> components wearing one name. Split by role rather than adding the ninth flag.

**The ladder before anything new — stop at the first rung that holds.** Reuse/promote/new above decides
*where* a component lives; this decides whether anything gets written at all, and what. It runs after the
reuse scan, never instead of it — read first, then be lazy:

1. **Does it need to exist?** An element outside the Gate 1 purpose and the density budget is skipped and
   said so in one line, not built "while we are here".
2. **Already in this codebase?** The inventory (context file §3/§4) and the exported symbols (§6) — the
   reuse scan above. A house `Dialog` beats everything below it, because it carries the house look.
3. **The platform does it?** `<dialog>` with `showModal()`, `<details>`, `<datalist>`, the `popover`
   attribute, `<input type="date|number|email">`, `required`/`pattern`/`min`, CSS `:has()`,
   `position: sticky`, `scroll-snap`, `text-balance`, `field-sizing`. **Only below the inventory** — native
   beats a new component or library, never a house component that already exists.
4. **An installed dependency does it?** Read the declared dependencies in the context file (§8) before
   reaching for a new one. **A new dependency is a Gate 2 line item with a reason, approved by name** —
   never a silent install. Most "we need a library for this" cases fail rung 3 first.
5. **Only then, the minimum that works** — the props this screen actually passes, no `size`/`variant`
   axes for callers that do not exist, no state the screen does not have (Gate 1 #6).

**No unrequested structure.** No `index.ts` barrel for one file, no `types.ts` for one type, no
`utils.ts` for one function, no wrapper component that only forwards props, no hook wrapping a single
`useState`/`useQuery` with nothing added, no context for a value with one consumer. Fewest files the
project's convention allows: leaf-first (§5.2) is a build *order*, not a file count — a level with
nothing at it gets no file. Deletion beats addition; boring beats clever.

**Deliberate shortcuts are marked, never hidden.** When a simplification cuts a real corner with a known
ceiling — client-side filter or sort, no virtualization, no optimistic update, polling where push would
do, a naive `includes` search — mark it where it lives with a comment naming the ceiling **and** the
trigger to revisit: `// ponytail: client-side sort, move server-side when the list passes ~200 rows`.
A marker with no trigger is how "later" becomes never; a shortcut with no marker is a bug report waiting.
The Gate 4 Brief lists every marker as `skipped: X, add when Y` (§6.1), and `component-checker` keeps
the ledger. **Never marked, never simplified away:** validation at a trust boundary, error handling that
prevents data loss, the a11y basics (§ Semantic markup), an interaction state (§ Edges & interaction
states), anything Gate 1 decided or the user asked for by name.

**Runtime boundary** — {{BOUNDARY_QUALITY_RULE}}

**Data ownership** — the component that owns the fetch owns the loading, empty, and error branches, and it
handles them once. Children then receive **non-nullable** props (`order: Order`, never `order?: Order`).
The type is the contract that says "this data is already resolved" — re-checking `isPending` or writing
`order?.` in a child means the gate above it is not doing its job.

**Design tokens** — colors, spacing, radii, and typography come from the token names in
{{DESIGN_SYSTEM_PATH}}. A raw hex color or a magic `px` value in a new file is a defect: it is invisible
to theming and to every future design change. If a needed token doesn't exist, add it to the design system
and say so in the report, rather than hardcoding. On a utility-CSS project the framework's **default
palette classes are raw values too** — `bg-red-50 text-red-600` for an error state is a hex color wearing
a class name, and it bypasses this rule while looking compliant. Status and emphasis colors go through
the project's semantic tokens, or get added to them.

**The rule covers the value families this project tokenizes, and stops there** — Appendix A
"Design system & tokens" names which those are, so nobody has to guess. Inside a covered family, a utility
that resolves to the framework's default scale instead of a token is drift exactly like a hex. Spacing
is the exception: the framework's default numeric scale (`py-2`, `gap-4`) is the project's spacing system
unless the token source defines a spacing scale of its own (one named token like `gutter` is not a
scale), and then only arbitrary values (`p-[13px]`) and values off that scale are drift. A family
the token source defines nothing for (outline width and offset, opacity, z-index) has no token to reach
for, and inventing one to satisfy the rule is designing, not building. **A class pasted verbatim from
Appendix A's "Edges & interaction states" recipe is never drift**: that recipe *is* this project's
convention, and a class in it that is wrong gets fixed once there rather than deviated from per control.

A semantic token can still be the wrong one: the
design system may restrict a token to one surface — a status color documented as icon/border-only
because it fails contrast as text — so check the token's documented role (and AA contrast, 4.5:1)
before putting it on text.

**Layout & composition — the screen must read clean, not just render correct.** The container, alignment
axes, and density norms for this project live in Appendix A "Layout & composition"; they are conventions
exactly like the state split, and a screen that ignores them looks foreign beside its siblings even when
every check passes. The invariants behind that appendix, whatever the project's specifics:

- **One container.** Page content sits in the project's page container (typically a centered max-width
  wrapper); rendering straight into the viewport is a decision to record (in the Gate 2 composition
  line and §6.1's "defaults deviated from"), never a default that happened.
- **One axis per column.** In a table or list, each column's alignment — for the header **and** its
  cells — comes from the project's table-alignment rule (Appendix A), decided together per column and
  applied uniformly across the table. The rule may put headers on their own axis (a house that centers
  headers over left-aligned text cells is a valid, deliberate choice); what reads as a defect is
  alignment nobody chose — headers ragged against their neighbours, or a column deviating from the rule
  the rest of the table follows. Numeric columns align right with tabular figures so values can be
  compared. Controls sharing a row are vertically centered; left edges of labels and sections line up
  on the container grid.
- **Centre, do not edge-align.** Things that must read as one row sit in one parent under
  `items-center`. Giving each group its own padding and meeting them at the bottom (`items-end`) lines
  up edges the eye never looks at, and comes apart the first time one padding or line-height changes —
  the header case in `visual-defect-checklist.md` step 3 was 6.5px off this way. When the parent is
  fixed, the padding arithmetic ("edge padding + content height ÷ 2 is equal for every group, at every
  breakpoint") goes in a comment beside the classes, so the next edit can see what it must preserve.
  A column's start line is reserved whether or not the row has an icon (an empty `span` of the icon's
  width); a card's meta line is pinned with `mt-auto` so a two-line title does not move it.
- **Density is budgeted, not accumulated.** The screen answers its Gate 1 purpose, not the whole response
  type: every column, field, and stat must earn its place, and what doesn't goes to the detail view, an
  expandable row, or a tooltip — removal is the default answer to "where does this go?", not a smaller
  font. One primary action per region; whitespace does the grouping before borders and cards do.
- **Hierarchy comes from the scale.** Emphasis uses the project's type scale and stays scarce — ad-hoc
  `font-bold` sprinkled to make things "stand out" is how a screen becomes a wall where nothing does.

The render-time symptoms of breaking these are `./assets/visual-defect-checklist.md` family I — read it
while building, the same way as the defect families.

**Every value has a source — a value nobody chose is still a value.** A `gap` that was never set is
0, and two buttons at 0px read as one merged control; a padding typed as 14px sits off every scale the
screen uses; a toast that lasts 2 seconds is gone before it is read. None of that is caught by a diff,
because nothing in it is wrong — it is just unchosen. So each spacing, inset, line-height, target size,
and timing comes from one of two places, in this order: **the project first** — a token in
{{DESIGN_SYSTEM_PATH}}, a class the kit's control already emits, the step the sibling screens use,
Appendix A's recipe — and only where the project has nothing, the defaults in
`./assets/ui-defaults.md` (`space.inline-min` 8px between an input and its button, `touch.min` 44px,
and the rest — defaults, so a kit `Button` that measures 40px is the project value and wins). Read that
file's reading map at the start of Gate 3 and the sections it points at for what the screen contains. Leaving either source is fine when the screen needs it — a
search field whose button shares its border is a deliberate zero gap — but the reason goes in one line
in the plan or the Brief, because a deviation with no line is indistinguishable from an accident and
gets "fixed" back. Items the file marks `[fixed]` (contrast, focus visibility, 320px, iOS input zoom)
are floors, not conventions: new code meets them even where existing code does not.

**A value can also be absent because the convention lives somewhere else you did not open.** The rule
above covers a value nobody chose; this covers a value that *was* chosen, in a rule, list or registry
your change never touched. A screen registered in the shared container rule and not in the shared
stack-gap rule gets its width right and every child touching. Nothing catches it: the declaration is
absent, so there is no string to grep, no type to fail, and no diff to read — the diff is correct as
far as it goes. Before writing, check Appendix A "Paired conventions" for every row this change touches
and fill **all** of that row's places in the same change.

**Edges & interaction states are the component, not polish — the small stuff is what users notice
first.** A card missing the border its neighbours have, a button whose corner turns square for the
instant it is pressed, a ring that flashes on every mouse click: none of it breaks layout, all of it reads
as "unfinished", and none of it is visible in a resting-state screenshot. The project's border token,
radius scale, and state recipe live in Appendix A "Edges & interaction states"; the invariants behind it:

- **Every interactive element ships all five states** — resting, hover, pressed (`active:`),
  `focus-visible:`, disabled (plus loading where the action is async) — from the same recipe as its
  siblings. A control from the kit and a hand-written one beside it must not differ by a state.
- **Radius, border, and every state background live on the same element.** A rounded wrapper around a
  state-bearing inner element (or the reverse) draws the state in a box of a different shape than the one
  the eye sees — this is the pressed-corner defect. A full-bleed child inside a rounded parent needs
  `overflow-hidden` on the parent. Nested radius = outer radius − padding.
- **A state changes colour, shadow, or opacity — never geometry.** No border that appears only on hover,
  no `active:scale-*`, no hover weight change: the control and its neighbours must not move by a pixel.
- **Edges are consistent within a region.** A container draws the edge Appendix A gives its class (card /
  input / table row / section) in every state, and its siblings draw the same one. A missing border is a
  forgotten class, not a variant — unless Appendix A names the variant.
- **`focus-visible:`, not `focus:`, on buttons, links, and rows;** the ring on the element that owns the
  radius, `outline-offset` ≥ 0, and the ring token measured against the surface it sits on (3:1).

Copy the project's recipe strings verbatim from Appendix A (the same rule as class names, below);
`./assets/visual-defect-checklist.md` family J is the symptom list, and its "How to run the check" step 2
is where these get *seen* — hover, press-and-hold, tab, disabled, one screenshot each.

**Fill the coverage map as you build.** When {{DESIGN_SYSTEM_PATH}} carries an `inventory.md`, it is the
map of which design-system elements exist and which don't. A screen that adds a token or builds a
component listed there as `missing`/`partial` flips that row **in the same change** — status, where it
now lives, which states it covers — and records the element's variants in the design-system docs so the
next screen reuses instead of rebuilding. This is how the system gets filled: not by a big-bang component
library, but one screen at a time, each leaving the map truer than it found it. Never the reverse — do
not build extra elements just to flip rows; a `missing` row waits for the first screen that genuinely
needs it. No `inventory.md` in the folder → skip this rule; do not create one mid-screen.

**Class names are unchecked strings — verify every one you write.** This is the one defect class that
passes *every* command in the verify chain. A typo'd or invented class name (`btn--danger` where the
project writes `btn-danger`) type-checks, lints, tests, and builds cleanly, then renders unstyled in
production. Nothing in the toolchain can catch it, because to the compiler it is just text.

So for each class you newly reference, do one of these before Gate 4:
1. **Grep the definition** — confirm the exact string exists in the stylesheet, or that the component you
   pass it to emits it. Copy it; never retype from memory.
2. **Prefer the typed path** — pass a component's `variant`/`size` prop instead of hand-writing the class
   it maps to. A wrong variant fails typecheck; a wrong class does not.
3. **See it rendered** — the §6.0 render check is the only other thing that catches this, which is why a
   wrong class and a skipped render check tend to ship together.

**Legal styles that render broken — the other defect class no command catches.** A wrong class name is
text the toolchain cannot read; this one is worse, because every value is real. `gap: 0` between two
buttons, `truncate` inside a flex row with no `min-w-0`, `overflow-hidden` on the ancestor of a dropdown,
`{items.length && <List/>}` printing a literal `0` — all legal, all green through lint, typecheck, test,
and build, all visibly broken on screen. The catalog of these, with the symptom you would see and the fix,
is `./assets/visual-defect-checklist.md`. Its grep block runs in one command and catches the mechanical
half **before** any render; the rest is what §6.0 looks for. Read it while building, not only at Gate 4 —
a defect you designed out costs nothing.

**Forms** — validation and error wiring follow Appendix A "Forms & accessibility". The two recurring
misses: validating with an ad-hoc check when the API layer already defines a request schema (validate
with that schema at submit, so a renamed field breaks loudly instead of drifting), and rendering the
error as red text without wiring it to the field (`aria-invalid` + `aria-describedby` on the input,
`role="alert"` on the message). A defined-but-never-called schema is this defect's signature.

**Semantic markup** — build the screen so it can be found by role: real `<button>`/`<a>`/`<table>`,
headings in order, inputs tied to labels. This is not decoration: it is what makes the screen usable by
keyboard and screen reader, and wherever this project's tests render components (Appendix A "Test
convention") it is what lets them find the screen by role instead of by test id. A `<div onClick>` fails
both at once.

**Effects** — every timer, subscription, stream, and `AbortController` is released in the cleanup. Do not
write effects that watch one piece of state to `set` another; compute during render, or handle it in the
event that caused the change.

**File size** — split by role/responsibility before a file passes ~500 lines. The split axis is
responsibility (data owner / layout / item), never "part 1 / part 2".

**Mock strategy per level** — never mock the level under test; mock only what it depends on:

{{LEVEL_MOCK_TABLE}}

### 5.5 Debugging branch (on unexpected failure)

No improvised debugging. Root cause before any fix:
(1) **Reproduce** — run the exact failing command once more and read the whole output; the error text
and stack are the evidence, not the summary of them. If the re-run passes, the failure is intermittent —
that is a finding (order or timing dependence), not a pass: run it several more times and isolate the
order, then carry that dependence into (2)–(4) as the thing to locate. A check that failed once and
passed once is never reported as passing, and it never gets a fix that skipped (2)–(4) either.
(2) **Locate** — start from your own diff since the last green run — `git diff <last-green-ref>`, or
`git diff HEAD~N` after a mid-build commit; a `git diff` that prints nothing means the wrong base, not
a clean tree — then find where the observed behaviour diverges from the expected one (a log line at the
boundary, the smallest input that still fails). A bad value is traced *up* the call chain to where it
is produced — that is the root, not where the error surfaces. If the same shape works elsewhere in the
codebase, note how the working case differs. (3) **Hypothesise** — state 1–2 causes in one line each,
with the single check that would confirm or refute the first. (4) **Verify, then fix** — run that
check; only a confirmed hypothesis gets a fix, applied at the source of the bad value (where the fix is
a guard, once in the shared function rather than in each caller), then re-run the original failing
command. A fix that did not clear it is reverted before the next hypothesis — one change in the tree at
a time, nothing bundled. Three failed fixes in a row is not a fourth guess — it is a wrong model of the
problem: stop, re-read, and report what is known and what is not.

---

## 6) GATE 4: Final Report

### 6.0 Completion verification (required)

Before reporting, confirm every reported item is an **actually-executed** result: the command was run
after the last edit, its full output was read, and the claim matches that output. No output, no claim — a
check that was not run is reported as "not run", never as "pass". A fix made during the visual-defect or
alignment pass below puts lint/type/test/build back to "not run" until they are re-executed. The same
rule applies to any mid-build claim — a commit, a level's Green, "moving on" — not only the final report.
Then confirm:
- [ ] lint / type check / test / build actually run?
- [ ] exit codes and outputs checked?
- [ ] no failing check reported as "pass"?
- [ ] the screen was **seen rendered** at the highest rung reachable below — and the rung you used, the
      `render-check.mjs` invocation(s), and every run's `errors` (empty, or each entry listed) are in the
      report? Where no harness run exists — R3 through the project's own preview path, or R4 — the report
      says "no harness run" and why, rather than leaving the line out.
- [ ] every row of the §3.1 scope ledger accounted for — `in` rows built and verified, `out` rows
      **rendered** and confirmed unmoved? A clean diff is not evidence for a shared-code edit. **At R4
      nothing renders**, so an `out` row is reported as `out (unverified — no render reachable)` and
      repeated in §6.1's "not verified" line; it is never reported as `out (rendered, unchanged)`.
- [ ] the render checked against the Gate 2 layout — the sibling screen it was said to mirror, or the
      pasted sketch spec? This is the "what you intended" the screenshot is compared against; without it
      you are looking at a picture with nothing to fail against.
- [ ] the render walked against `./assets/visual-defect-checklist.md`, and its grep block run **with a
      non-empty `scanned:` line** covering every source file of the Gate 2 file list (§4 item 3), never
      its docs? The git fallback sees uncommitted and untracked files only, so after a mid-build commit
      feed it that list through `GATE2_FILES`. These are
      the defects that pass every command above and still render broken (zero gaps, overflow, clipped
      overlays, invisible focus) **or cluttered** (family I: uncontained width, a header off its column's
      axis, density nothing budgeted, hierarchy from ad-hoc bold). Any hit is fixed, or named in §6.1 —
      never silently left. A hit on a line this change did not edit is named, not fixed, unless
      Gate 1 put it in scope. A defect the change created, or one its new element sits on (a zero gap at
      the boundary a new element lands on), or one on a user path the change adds (a state its new
      control produces, like the empty list a new filter returns into a branch nothing handled),
      belongs to the change even in an unedited file: add that file
      to the Gate 2 list and fix it.
- [ ] `DESIGN.md` fresh before the detector reads it. A DESIGN.md with the `Derived from docs/design-system/`
      marker records the files it was derived from and their fingerprint; this prints `stale` or nothing,
      and always exits 0. `stale` means one of them changed since: any edit to the design-system docs or the
      token stylesheet, this screen's own token additions and inventory flips included:
      ```sh
      grep -q "Derived from docs/design-system/" DESIGN.md 2>/dev/null && { src=$(sed -n "s/.*sources: \(.*\) sha: .*/\1/p" DESIGN.md); want=$(sed -n "s/.* sha: \([0-9a-f]*\).*/\1/p" DESIGN.md)
      [ -z "$want" ] || [ "$(sh -c "cat $src" 2>/dev/null | shasum -a 256 | cut -c1-16)" != "$want" ]; } && echo stale || :
      ```
      On `stale`, invoke the `impeccable` skill's `document` first, which re-derives it without questions. No
      such skill installed → put "DESIGN.md stale" beside the detect result, since its `design-system-*`
      findings then judge against old tokens.
- [ ] impeccable's anti-pattern detector run **once** over the source files of the Gate 2 file list (§4 item 3,
      never its docs), and at R1/R2 also
      over the rendered URL at the wide width and `--viewport 390x844`. `detect` takes no cookie, so a
      gated route redirects and it silently scans the login page instead: scan a URL only when it renders
      without a session, and otherwise say "URL scan: not run (gated route)". Command:
      `~/.impeccable/bin/impeccable detect --json <files or url>`; it exits 2 when it reports findings (a
      result, not a failure) and 0 when clean. Besides AI-slop patterns and contrast, with a
      `DESIGN.md` present it flags fonts, colors, and radii outside the recorded system (`design-system-*`). Each finding is fixed, or kept and named in §6.1
      with its reason. A finding on a line this change did not edit is named, not fixed, unless
      Gate 1 put it in scope; one the change created, or its new element sits on, is the change's to fix,
      as with the visual-defect hits. One pass, then re-run only if you changed code for a finding; no loop. No binary at
      that path → report "impeccable detect: not run (engine not installed)" rather than skipping the line.
- [ ] every **paired convention** this change touched filled on all sides (Appendix A "Paired
      conventions")? Name each row the change touched and the places filled. A row left half-filled is
      reported by name in §6.1, never assumed complete because the verify chain went green — a green
      chain is this defect's normal state
- [ ] `./assets/ui-defaults.md` §18 walked — the seven always-on items, plus the applicable ones for
      what this screen contains (a modal, a sticky bar, images, a theme)? Every value that left a
      project value or a default has its one-line reason recorded, and every `[fixed]` item holds?
- [ ] at least one control of each kind **exercised through its states** — hovered, pressed and held,
      tabbed to, and a disabled one (or, for a kind with none, such as link tabs, the words "no disabled
      state for this control kind") — with the edges and corners checked in each (checklist family J,
      "How to run the check" step 2)? A resting-state screenshot cannot show a corner that breaks on
      press or a ring that flashes on click; at R3 the same `--hover/--press/--focus/--disable` flags run
      against the harness file, and only a state the harness markup cannot produce is forced with a
      `data-state`/class toggle. **At R4 there is no render**: report "not exercised (R4)" rather than
      leaving the line blank or ticking it.
- [ ] alignment **measured, not eyeballed** — `./assets/measure-alignment.js` run in the render through
      `render-check.mjs --eval` at the wide width **and** ~375px, with `midY` compared across every row
      (groups against groups, not only siblings), `left` down every column, every card/list gap laid side
      by side, and the screen's own root run in `stack` mode so **every boundary between its direct
      children** is measured (checklist "How to run the check" step 3)? A `series` target only compares
      siblings that share one selector, so it never sees the header-to-tabs-to-panel boundaries where an
      unset gap sits at 0 (family K); any `zeroGaps` entry is a defect unless its reason is recorded, and one
      at a boundary this change's new element sits on is fixed even where that file was not otherwise edited. A screenshot tells you a row looks off; it cannot tell you which element
      is off or by how much, and the fix depends on exactly that. The thresholds: on a row, `midY` within
      1px passes and over 2px is a defect — 1–2px is the re-check band, where you look again at
      `--scale 3` before deciding (the checklist's step 3 says the same); 0.5px on
      a column or a gap; anything over is fixed with the padding arithmetic left in a comment, then
      re-measured. At R4 there is no render to measure — say so.

#### The render-verification ladder

"Rendered in the running app" is often **not reachable locally**: the screen may sit behind an auth gate
that needs an API server and credentials, behind a feature flag, or behind state that only a real session
produces. That is normal, and it is not a reason to skip the check or to quietly report success.

Climb to the highest rung you can actually reach, then **state which rung in the Gate 4 report**.
The Gate 2 plan's rung is where you start, not a ceiling: one recorded under a condition that has
since cleared is void (§4 item 8), and R4 is only R4 if it is still true right now.

| rung | what it proves | when to use it |
|---|---|---|
| **R1 — real app, real flow** | everything: markup, styles, data, interaction | the screen is reachable locally. Always prefer this |
| **R2 — real app, forced state** | markup, styles, and the component's own logic | the route renders but the state is hard to reach — force it (seed the store, stub the query, temporarily bypass the gate **without committing that bypass**). A temporary route added for this leaves its generated types in `.next/types` after it is deleted: remove them, or run build, before typecheck re-runs |
| **R3 — static harness** | markup and styles only | the route cannot render locally at all. Write a standalone HTML file containing the exact markup, link the app's **real** stylesheet, and screenshot it. Verifies class names and visual hierarchy; proves nothing about logic. **Works only where class names are literal in source** (utility CSS, plain/global CSS) — where classes are compiled (CSS Modules, CSS-in-JS) a hand-written harness renders unstyled and proves nothing: use the project's own preview path instead (Storybook, a test-renderer screenshot), and if none exists this screen is R4 and the report says so |
| **R4 — compile only** | nothing about appearance | last resort. The change is not visually verified, and the report must say exactly that |

#### How to render — `./assets/render-check.mjs`

The rungs need three things — a screenshot at two widths, a forced interaction state, and a script run
inside the page — and the harness does all three with nothing to install: it drives the Chrome /
Chromium / Edge already on the machine over the DevTools protocol, through a pipe (Node ≥ 18).
No browser library, no external skill. `node ./assets/render-check.mjs --selftest` proves it
works on this machine before Gate 4 depends on it. Paths below are relative to this skill's directory;
from the repo root the harness is `.claude/skills/screen-creator/assets/render-check.mjs`.

```bash
# R1/R2 — the running app (start the dev server first — Appendix A "Test convention" names the command
# and port; a gated route takes the session cookie, and an https dev server with a self-signed
# certificate takes --insecure). --wait-for names the element that proves the
# loaded state, so a query still in flight is not screenshotted as a skeleton; --full captures the
# whole page, which is where long lists and narrow-width overflow live
node ./assets/render-check.mjs http://localhost:<port>/<route> --width 1280,375 --full --wait-for '<loaded-state selector>' --out /tmp/render.png [--cookie session=<value>]
# R3 — the static harness
node ./assets/render-check.mjs ./harness.html --width 1280,375 --full --out /tmp/render.png
# one run per interaction state, on one control of each kind (a mousedown moves focus, so never combine them).
# EVERY run against a screen whose content arrives after load takes the same --wait-for as the R1/R2 line
# at the top of this block — a state forced on the skeleton, or a measurement of it, is not evidence: the
# control is not there yet. A static R3 harness has nothing to wait for, so it takes no --wait-for.
node ./assets/render-check.mjs <url> --width 1280 --wait-for '<sel>' --out /tmp/hover.png    --hover   '<selector>'
node ./assets/render-check.mjs <url> --width 1280 --wait-for '<sel>' --out /tmp/press.png    --press   '<selector>'   # mousedown held — where a square pressed background pokes out of a rounded corner
node ./assets/render-check.mjs <url> --width 1280 --wait-for '<sel>' --out /tmp/focus.png    --focus   '<selector>'   # keyboard path, so :focus-visible matches; the JSON says whether it did
node ./assets/render-check.mjs <url> --width 1280 --wait-for '<sel>' --out /tmp/disabled.png --disable '<selector>'
# alignment by number: copy measure-alignment.js to a scratch path, edit its `targets` for this screen,
# and run it in the page — the probe's return value comes back as JSON per width. A `missing` entry means
# the probe ran against a page that does not have that element yet: fix --wait-for, do not report the run
node ./assets/render-check.mjs <url> --width 1280,375 --wait-for '<sel>' --eval /tmp/measure-<screen>.js
node ./assets/render-check.mjs <url> --width 1280 --scale 3 --wait-for '<sel>' --out /tmp/render-3x.png   # a 1–2px midY delta: look at the glyphs at 3×. The numbers do not change with --scale (CSS px), so re-measuring proves nothing
```

With several widths the screenshot file is suffixed — `render-1280.png`, `render-375.png` — so open the
path each JSON line's `screenshot` field actually names, not the one you passed.

**A repo the framework has never built has a first-run side effect, and the render plan names it.**
Next's first `dev` or `build` rewrites `tsconfig.json`, writes `next-env.d.ts`, and may install
`@types/*` on its own — real changes to the repo that no gate approved. Where Appendix A's
render-reachability line says the app has never run, say so in the Gate 2 render plan (item 8) before
starting the server, and in the Gate 4 Brief list what the run wrote and which of it you kept or
reverted. Reported, it is the framework's known behaviour; unreported, it is a silent install.

Every run prints one JSON line per width: the screenshot path, the eval result, the state that was
forced, and `errors` — page exceptions, `console.error` output, failed resource loads and HTTP 4xx/5xx,
which is a finding when non-empty (a hydration mismatch, or a harness linking the wrong stylesheet,
shows up here before it shows in the picture). One blind spot to know: a dev server with SPA fallback
(Vite, CRA, Next dev) answers a wrong asset path with `200 index.html`, so a missing stylesheet or image
is invisible to `errors` and shows only in the picture — at R3, and for a suspicious render at R1, check
it with `--eval '[...document.styleSheets].map(s => s.href)'`. Widths under 768 render as a phone (touch,
no hover media), and the colour scheme is pinned to light unless `--scheme dark` — the host OS theme
never leaks into the picture. Without a browser on the machine the
harness says so and the ladder stops at R4 — report that, do not work around it. A scripted login or a
multi-step interaction to reach a state is beyond `--cookie`: reach it by forcing the state in code
(R2), or through the project's own E2E tooling if Appendix A names one.

**A screenshot is evidence only if you look at it — and looking needs something to fail against.** Open
the image and check it against two things: what you intended (the Gate 2 layout), and
`./assets/visual-defect-checklist.md` (what commonly looks broken). A saved PNG nobody read is not
verification, and a read one with no checklist passes anything that is merely *present* — two buttons at
`gap: 0` are still two buttons in the picture.

**One render is one width, in one screen state, in one interaction state.** Most checklist defects only
appear off the happy path, so at R1 and R2 also look at the narrow width (~375px) and at least one awkward
state — empty list, a 40-character name, an 8-digit number — then hover, press-and-hold, and tab to one
control of each kind, and find a disabled one: family J lives entirely in those four states. At R3 the
static harness can be re-screenshotted at both widths for near-zero cost with the same state flags; only
a state the harness markup cannot produce is forced with a class or `data-state` toggle.

**Rungs below R1 leave a gap, and the gap gets reported, not hidden.** Name the specific thing still
unproven ("the mic actually releases on cancel"), not a vague hedge. A required check with no reachable
path is what turns an honest report into a false one — the ladder exists so there is always a truthful
answer available.

### 6.1 Brief output

- what was built (route + files), 3–7 lines
- **commonization outcome**: reused N, promoted M, new K — and where the new ones live
- which checks passed (lint/type/test/build) with results
- **render rung reached** (R1–R4, §6.0), the `render-check.mjs` invocation(s) run, and their `errors`
  (empty, or each entry) — always state it, including R1, and "no harness run" plus why at R4 or an
  R3 taken through the project's preview path; if Gate 2 named a layout
  (sibling screen or sketch spec), say whether the render matches it and name any row or width it does not
- **visual-defect pass** — the widths, screen states, **and interaction states** actually looked at
  (hover / pressed / focus / disabled, on which controls), plus any checklist defect found: what it was
  and whether it was fixed. "None found" is a valid result and still gets the line; the widths and states
  are what make it checkable
- **impeccable detect** — the targets scanned and the finding count, each finding fixed or kept with its
  reason, or "not run" and why
- **paired conventions touched** — one line per row of Appendix A "Paired conventions" this change
  reached, with the places actually filled (`section root: container + stack gap + header margin`), or
  the words "none touched". A row named here with one place filled is a finding, not a note
- **defaults deviated from** — one line per value that left a project value or a `ui-defaults.md`
  default, with the reason (`search bar: input+button share a border, zero gap on purpose`), or the words
  "no deviations". A deviation that is not named here is one the next reader fixes back
- **alignment measurements** — a small table (element · axis · value, per width) from
  `measure-alignment.js`, with the largest row/column/gap delta named. Numbers, not the word
  "aligned": a reviewer can re-run the script against a table, and cannot against an adjective
- **skipped:** one line per `ponytail:` marker this change left behind — `skipped: X, add when Y` — or
  the words "nothing deferred". A shortcut the Brief does not name is one the next reader inherits as a
  bug
- **scope ledger outcome** — one line per §3.1 row: `in` (verified at rung X) / `out` (rendered,
  unchanged) / `out but changed`. That last one is a finding, not a footnote: name the screen and what
  moved, because a collateral screen half-changed and left out of scope is exactly what this ledger exists
  to stop
- **what was NOT verified** — required, every run, in every mode. One line naming what remains unproven
  and who should check it, or the explicit words "everything in scope was verified" when nothing does.
  Omitting this line is how a partially-verified change gets read as a fully-verified one
- any token added to the design system, and any `inventory.md` coverage row flipped
  (`missing`/`partial` → `filled`, with where the element now lives)
- remaining issues (if any) + next action

Detailed report (on request/failure): `./assets/final-report-template.md`.

---

<!-- APPENDIX-A:START — project conventions (source of truth). Rewrite every subsection from the
     confirmed conventions, in this project's own vocabulary. Delete subsections that don't apply. -->

## Appendix A: {{PROJECT_NAME}} frontend conventions

> This appendix is the detailed source of truth for how screens are built in this project.
> {{RECIPE_PROVENANCE}}
> Keep it in sync as conventions evolve.

### Folder layout & naming

Where a new screen's files go:

```
{{FOLDER_LAYOUT}}
```

File naming: {{FILE_NAMING}}. Route-local components: {{ROUTE_LOCAL_PATH}}. Shared components:
{{SHARED_COMPONENT_PATH}}.

### Route & shell structure

{{ROUTE_SHELL_RULES}}

### Runtime boundary

{{BOUNDARY_RULES}}

### State placement (server / client / URL)

{{STATE_RULES}}

### API communication

{{API_RULES}}

### Component structure & commonization

{{COMPONENT_LOCATION_RULES}}

**Shared component inventory** (the reuse baseline — refresh it with the snapshot script):

{{SHARED_COMPONENT_INVENTORY}}

### Design system & tokens

{{DESIGN_TOKEN_RULES}}

Any token list above is a measurement: the snapshot's §5 regenerates it, and where the two disagree
the snapshot is right and this list is stale.

### Layout & composition

{{LAYOUT_COMPOSITION_RULES}}

### Edges & interaction states

{{EDGE_STATE_RULES}}

### Paired conventions

{{PAIRED_CONVENTIONS}}

### Screen states (loading / empty / error / unauthorized)

{{SCREEN_STATE_RULES}}

### Forms & accessibility

{{FORM_A11Y_RULES}}

### i18n, formatting, timezone

{{I18N_FORMAT_RULES}}

### Permission & visibility

{{PERMISSION_RULES}}

### Test convention

{{TEST_CONVENTION_RULES}}

### Screen spec documents

{{SPEC_DOC_RULES}}

### Forbidden patterns / house rules

{{FORBIDDEN_PATTERNS}}

<!-- APPENDIX-A:END -->
