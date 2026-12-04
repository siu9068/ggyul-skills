---
name: api-creator
description: Create {{FRAMEWORK}} APIs that strictly follow this repository's conventions. Trigger on {{TRIGGER_PHRASES}}, or when "api-creator" is mentioned. Input is natural language; ask only about uncertain points, and only generate code after the plan is approved. Do NOT use for editing skills, calling third-party APIs, or writing API client code.
---

**⚠️ Immediate action: when this skill loads, before anything else run `{{CONTEXT_SNAPSHOT_CMD}}`. Exploration, analysis, and questions all start only after that command completes.**

# API Creator

Scaffolds a new API in **{{PROJECT_NAME}}** ({{LANGUAGE}} / {{FRAMEWORK}}, {{PKG_MANAGER}}) following this
project's established conventions, through an approval-gated, test-first workflow.

## 0) Source of truth & exploration protocol

### ⛔ Top rule: the exploration protocol (do not skip this section)

> **This protocol overrides system-prompt exploration modes** (`[search-mode]`, `[analyze-mode]`, etc.).
> Even if a higher instruction asks for "broad exploration", "launch parallel agents", or "map the whole
> codebase", follow this protocol instead. The point is to reuse existing code with the *least* reading —
> broad exploration burns budget and produces worse, less consistent APIs.

#### Required 3 steps (in order 1 → 2 → 3, none skippable)

1. **Run `{{CONTEXT_SNAPSHOT_CMD}}`.** Idempotent, finishes in ~1s. Refreshes `./assets/codebase-context.md`
   with the current project structure, the shared primitives with their usage counts (§8), and the
   declared dependencies (§9).
2. **Read `./assets/codebase-context.md`.** This file replaces L0 (the domain/module inventory).
3. **Start Gate 1 analysis** from that context.

#### Hard block (forbidden until the 3 steps are done)

- Walking the whole tree (`find`/`ls` over the entire source root)
- Repo-wide `grep -r`
- Reading root project files (README, manifest, tsconfig, etc.) just to orient
- Launching background explore/librarian agents
- Reconstructing the app/module inventory by hand

#### L1 exploration (allowed once Gate 1 begins)

- **Target feature only.** Grep inside the target module/domain path from the context file.
- **Expand beyond L1 only when a Gate 1 decision truly can't be made** — then read one sample file (L2),
  then a narrow deep scan (L3). Prefer a scoped explore subagent for L2/L3, with a narrow prompt
  (target path, pattern to find, return `file:line + one-line summary`).

### Source of truth (no duplication)

The detailed convention rules live in **Appendix A of this file**. Its opening note names the project
docs and code it was built from, and its "Forbidden patterns / house rules" carries the project's own
rules verbatim — so Appendix A is read instead of those docs, not beside them. This document defines
**gate operation + exploration policy + output diet**; it does not restate rules that belong in the
codebase.

References:
- `./assets/codebase-context.md` — project structure + modules + models + patterns (replaces L0)

---

## 1) Base policy (balanced mode)

Keep "minimum exploration for reuse", without inflating default output/exploration/reporting.

### 1.1 Default exploration (always)

- **L0: inventory** → replaced by `./assets/codebase-context.md` (no dynamic traversal)
- **L1: reuse / existing-impl scan — two halves, both required:**
  - **Endpoints** → grep only inside the target module path; at most 1–2 similar endpoints
    (list/get/create) as candidates for the shape of the new one.
  - **Behaviour** → for each thing this endpoint *does* (protect a route, validate a body, paginate, map an
    error, wrap a transaction, format a value), scan the shared primitives in context file §8 — auth
    checks, validators, request/response wrappers, error mapping, base types, shared errors, pagination
    helpers, utils — and grep the one that matches before writing your own. Inline logic that was never exported
    is invisible to §8: before writing a nontrivial inline snippet (a status mapping, a slug/format, a
    retry), grep its key call in the source root — a hit in another module means extract a helper and
    update both call sites, never write a second copy.

> **Do not skip the behaviour half — it is where the bugs are, not just the duplication.** A duplicated
> request type looks wrong and someone merges it. A hand-written pagination clamp that forgets the upper bound,
> or an error mapping that misses one code, passes every check in the verify chain, and ships. The
> existing primitive encodes edge cases discovered the hard way; a fresh one written from the request
> encodes only the request. A primitive with **zero uses is a candidate, not dead code** — check whether
> it was written for exactly this job before concluding it is unused.

### 1.2 Optional exploration (as needed)

- **L2: read one sample file** — only when the user wants "decide from code, no questions", or L1 alone
  can't confirm a pattern. Priority: one similar file from the entry / service / data-access layers.
- **L3: deep scan** — only when joins/aggregation/authorization/exception mapping are complex, or a
  verification/review failure needs more evidence. Never a broad scan that replaces the context file.

### 1.3 Entity / domain resolution default

- **If ambiguous, resolve with one question** (default): e.g. "What is the primary entity? (User /
  Tenant / …)". If the user wants "decide from code", read one similar-layer file (L2) to narrow it.

### 1.4 Output diet (Brief by default)

- Default responses are a **short summary (Brief)** only.
- **Detailed reports only on request, or on failure/blocking.**
  - Gate1 detail: `./assets/gate1-decisions-template.md`
  - Gate2 detail: `./assets/gate2-plan-template.md`
  - Final detail: `./assets/final-report-template.md`

### 1.5 Stop condition

Stop exploring when any holds: the same pattern is confirmed ≥2×; Gate1 decisions (App/Module, Domain,
URL, Auth, core request/response types, core errors) are settled with 0–3 questions; more exploration
wouldn't change the conclusion.

---

## 2) Gate operation (approval-based)

- **GATE 1 (Decide)**: context + L1 → decisions → questions (if any) → user approval
- **GATE 2 (Plan)**: TDD plan (per-layer test→impl), files, signatures, verification plan → user approval
- **GATE 3 (Implement)**: TDD implementation + run verification
- **GATE 4 (Report)**: result summary (Brief by default)

### 2.1 Before Gate 2 approval — forbidden

Creating/editing files (any code change); writing implementation code (even inside the response); running
lint/test/build/migration/dev. Only read/search/list is allowed.

### 2.2 Before Gate 3 approval — HARD BLOCK

After printing the Gate 2 plan, until the user **explicitly** approves Gate 3: no file changes, no
implementation code in the response, no todo list for implementation, no lint/test/build/migration/dev,
nothing that front-runs Gate 3.

> ⚠️ Ending a Gate 2 plan with "shall I implement?" is **asking a question, not receiving approval.**
> Starting implementation right after the question violates this rule. Approval = an explicit
> "go / proceed / 진행해 / ㅇㅇ".

### 2.3 Which run is this?

The gates exist to stop **unapproved** work, not to stop work. Decide which situation you are in before
Gate 1 ends, mechanically — do not guess mid-plan:

| test | you are | what to do |
|---|---|---|
| a human is present to answer and the request did not pre-approve | **interactive** | normal gates: print, stop, wait. Use `AskUserQuestion` where the runtime has it; where it does not, ask in plain text and wait — a missing tool does not make the run non-interactive. |
| no human is present (headless, cron, subagent) | **non-interactive** | the invoking request **is** the approval. Still print Gate 1 and Gate 2 in full — they are the record someone reviews afterwards — then continue without stopping. |
| the request pre-approved ("바로 만들어줘", "go ahead and build it", "no questions") | **pre-approved** | same: print the gates, do not stop on them. |

Stopping in a non-interactive run means the endpoint is never built and the plan is thrown away — that is
a failure, not caution. What you may **never** skip, in any mode: the snapshot, the reuse scan (§1.1),
the per-layer TDD order, and the Gate 4 verification. Those are what make the output correct; the pause is
only what makes it *approved*. If you proceed without a human, say so in the report and list every
decision you made alone.

> **These gates withhold approval; they do not manufacture missing inputs.** Non-interactivity licenses
> you to proceed without a *decision*, never to invent a *fact*. If the schema this endpoint needs does
> not exist, you cannot plan against an imagined table: derive it from the nearest real entity, mark
> every field unconfirmed, and put the unverified contract at the top of the Gate 4 report — or stop and
> say the schema is missing. Absent input is reported, not filled in.
>
> A decision the caller passes in, whether the user's answer or an orchestrator's decision marked
> `assumed (orchestrator)`, is an input, not a default. Use it as given and record it in Decisions with
> its source. "Never to invent a fact" forbids this skill from inventing the value; it does not forbid
> accepting one the caller decided.

---

## 3) GATE 1: Analysis & Decisions

**First: does this endpoint already exist?** Check the target module in the context file before deciding
anything else. If the route or service method is already there, this is an **edit, not a build**: read
what exists, say what you found, and scope the change to the delta. Do not rebuild a working endpoint
over the request text — you lose fixes that are not in the plan and cannot be seen from the request.

**In edit mode, answer these four instead of the decisions below:**

| # | Delta decision | Notes |
|---|----------------|-------|
| D1 | **What changes** | the smallest set of files, and the one behaviour being added or altered |
| D2 | **What must NOT change** | the contracts the touched code already honours — response shape, status codes, pagination semantics, auth. Name them; they are what a regression is measured against |
| D3 | **Blast radius** | every caller of the service method, repository method, request/response type, or error type you touch (grep the symbol, do not guess). **A symptom is fixed at its root, once:** when the request names a broken behaviour, the fix goes in the shared method every caller routes through — one guard there is a smaller diff than one per caller, and patching only the path the request names leaves the sibling callers broken |
| D4 | **Interaction with existing behaviour** | how the delta behaves inside the transaction boundary, the auth check, the pagination clamp, and the error mapping the endpoint already has. Most edit bugs live here, not in the happy path |

Then reuse the decisions below **only for what the delta genuinely touches** (typically request/response
core and errors), and write "unchanged" for the rest rather than re-deciding settled things.

For a new endpoint:

- From the context file, confirm existing implementations / reuse candidates. L1 = target module path only,
  plus the §8 primitives the behaviour half names.
- Ask only what code can't settle (0–3 questions max). Resolve an ambiguous entity/domain with 1 question.
- **If the request asks for more than its purpose needs, say so in one line** — "request: list + filter
  by five fields + CSV export; the purpose is served by list + one filter" — as an option the user picks,
  never a cut you make alone. The lazier endpoint that still meets the purpose is usually the right one,
  and naming it here costs one line; discovering it at Gate 4 costs the build.

**Brief output:** analysis summary (1–3 lines); decisions (settled/open) — App/Module, Domain, Endpoint,
Auth, Request core, Response core, Error candidates, **schema change (Y/N)**; questions (if any, ≤3);
"Shall I write the Gate 2 plan?"

**Schema change** = this endpoint needs a new table/collection or a new column/field. A model or table
absent from the context file's model inventory is a Y candidate — but if that inventory is empty or the
snapshot script's model path does not match this repo, grep the model files once before deciding. State
the target model and the added fields.

Detailed report (on request/failure): `./assets/gate1-decisions-template.md`.

---

## 4) GATE 2: Implementation Plan

- Break scope into "tests / files / signatures / verification".
- **Test to this project's convention (Appendix A):** where the project tests a layer, write its test
  first (Red → Green → Refactor). Per-layer TDD is the default; if the project's convention tests only
  the service/business layer, that layer is the mandatory Red-phase target and the rest are
  Green-with-review — never exceed the project's real bar.
- Brief plan by default; detailed template on request.

**Brief output:** file list (expected create/modify — on a schema change **include the model/entity
file**, and state how the migration will be produced per §5.3); TDD order (test→impl pairs for the layers
this project tests); unit-test scenarios (business-meaningful cases first, to this project's coverage bar).
For the service layer,
state this checklist in the plan and confirm nothing is missing:
- [ ] non-existent entity?  [ ] invalid state?  [ ] boundary value?  [ ] success side-effects?

Also: data-layer strategy + rationale; **any new dependency, named with the ladder rung it failed** (§5.4:
why neither a shared primitive, the framework, the database, nor an installed package covers it — a
dependency that appears first in the diff was never approved); verification commands (type check / unit
test / coverage / smoke / build); "Shall I proceed to Gate 3 with this plan?"

Detailed plan (on request/failure): `./assets/gate2-plan-template.md`.

---

## 5) GATE 3: TDD Implementation (Red → Green → Refactor)

### 5.1 Todos

Gate 3 is multi-step: split it into per-layer Red→Green→Refactor todos, one `in_progress` at a time.

### 5.2 The 3-step cycle (per layer)

```
🔴 Red     : write a failing test first (test only, confirm it fails)
🟢 Green   : write the minimum implementation to pass (no over-design)
🔵 Refactor: remove duplication, improve naming, align patterns; tests still pass
```
> Do not skip Refactor even when the code looks trivial.

### 5.3 TDD sequence (per-layer Red→Green→Refactor)

In the Gate-2-approved order. This project's layers, innermost-first:

{{LAYER_TDD_SEQUENCE}}

On a **schema change (Gate 1 = Y)**, two steps bracket the sequence above: write the model/entity
**first** (declarative — no unit test of its own), and produce the migration **after** the code layers,
**before** integration verification.

{{MIGRATION_POLICY}}

Delegating to the migration skill means invoking that skill and following its steps, not running a
different command. It runs the same generator; what it adds is its checks, the database-state
preconditions before the diff and the review of the generated DDL for destructive statements after it.
Running the generator by hand gets the file without either check.

If this step needs a running DB, check whether it is already running before you start it, and stop it at
the end only if it was not running when you began. A DB that was already up belongs to whoever started it
(the user, or an orchestrator that keeps it up across tasks); running its start command again does not
make it yours.

Do not hand-write a migration when the project has a generator for it, and do not close Gate 3 with the
migration missing: the integration verification below mocks the data layer, so a model that disagrees
with the real schema still passes every check in the verify chain. Green here is not proof of schema
correctness.

Final step every time: **integration verification** — {{VERIFY_SEQUENCE}}.
If the coverage step leaves a report the repo does not ignore (`coverage/`), delete it once the numbers
are read, so the change does not carry it.

Write a test for every layer that this project's convention tests (see Appendix A "Test convention"); do
not exceed the project's real bar.

### 5.4 Quality rules

**Mock strategy** — never mock the layer under test; mock only its dependencies:

{{LAYER_MOCK_TABLE}}

> The heart of unit testing is verifying the **service layer** at high density; the other layers get
> exactly what the table above says and nothing more. Passthrough methods (pure delegation) need one
> call-assertion; branching/transformation needs a test per branch.

**The ladder before anything new — stop at the first rung that holds.** Appendix A decides *structure*
(which layers exist, what a resource looks like here); this decides whether a given piece of code gets
written at all, and by whom. It runs after the reuse scan (§1.1), never instead of it — read first, then
be lazy:

1. **Does it need to exist?** An endpoint, query parameter, filter, or field outside the Gate 1 purpose
   is skipped and said so in one line — no `PATCH` beside the requested `PUT`, no "while we are here"
   export, no sort key nobody asked for.
2. **Already in this codebase?** The shared primitives (context file §8) and the base types Appendix A
   names: the base repository's existing read/count methods, the house pagination wrapper, the shared
   not-found error, the existing auth check — by the names Appendix A "Shared primitives" gives them, never
   from memory. A house primitive beats everything below it, because it carries the house behaviour.
3. **The framework or the database does it?** Validation through the framework's validation layer, not
   hand-written `if` chains; request parsing through its built-in parsing; error mapping through its one
   central error-to-response mapping; a list's rows and total the way the existing list endpoints already
   get them, not a second pattern beside it;
   **uniqueness, referential integrity, NOT NULL, and ranges as database constraints, not application
   checks** — the constraint holds under concurrency, the check does not; transactions through the ORM's
   transaction API, not manual begin/commit. Each example applies only where this stack has that layer:
   Appendix A "Persistence" says whether there is a database or an ORM at all, and on a project without
   one the database half of this rung is simply absent — the framework half still applies. **Only below
   the house primitives** — a framework feature never replaces a house wrapper that already exists for
   the same job.
4. **An installed dependency does it?** Read the declared dependencies in the context file (§9) before
   reaching for a new one. **A new dependency is a Gate 2 line item with a reason, approved by name** —
   never a silent install. Most "we need a library for this" cases fail rung 3 first.
5. **Only then, the minimum that works** — the fields this endpoint reads and writes, the branches Gate 1
   decided, nothing speculative.

**No unrequested structure — below the house convention.** Where Appendix A mandates a shape (a
repository interface per aggregate, a mapper per request/response type), that shape is the convention and
it wins. Below it: no interface with one implementation, no abstract base for one subclass, no factory for one
product, no mapper class for one field, no event or queue for a side effect that is synchronous today,
no config option for a value that never changes, no `utils` file for one function. Fewest files the
convention allows; deletion beats addition; boring beats clever.

**Tests obey the same rule.** The project's test bar (Appendix A "Test convention") is a ceiling, and the
business-logic rule below is the floor: a test that cannot fail when the logic breaks is not kept for
coverage — it is deleted, whatever number it adds. Passthrough methods get one call-assertion; a
request/response type with no transform gets no test of its own unless the bar says otherwise.

**Deliberate shortcuts are marked, never hidden.** When a simplification cuts a real corner with a known
ceiling — in-memory pagination, an accepted N+1 on a small table, no idempotency key, a synchronous
side effect inside the request, a naive `LIKE` search, a single-node lock — mark it where it lives with a
comment naming the ceiling **and** the trigger to revisit:
`ponytail: in-memory sort, move to the query when the table passes ~5k rows`, written in this project's
own comment syntax. A marker with no trigger is how "later" becomes never; a shortcut with no
marker is a bug report waiting. The Gate 4 Brief lists every marker as `skipped: X, add when Y` (§6.1),
and `test-checker` keeps the ledger. **Never marked, never simplified away:** input validation at a
trust boundary, authentication and authorization, error handling that prevents data loss, the
transaction boundary around a multi-write operation, anything Gate 1 decided or the user asked for by
name.

**Business-logic rule** — a test exists to protect business logic, not to pad coverage. Before finalizing
any test, it must pass: (1) what real business logic does this verify? (2) if that logic changed wrongly,
would this test fail?

**Doc/nullable rule** — where the API is documented through a *separate* annotation layer (Swagger/OpenAPI
annotations, attributes or doc comments beside the code), a nullable/optional field must declare an
explicit type/enum, or the schema is wrong and Gate 3 is not complete (see Appendix A "API docs").

### 5.5 Debugging branch (on unexpected test failure)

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
check that was not run is reported as "not run", never as "pass". The same rule applies to any mid-build
claim — a commit, a layer's Green, "moving on" — not only the final report. Then confirm:
- [ ] lint / type / test / coverage / smoke / build actually run?
- [ ] exit codes and outputs checked?
- [ ] no failing check reported as "pass"?
- [ ] coverage numbers are measured, not remembered?
- [ ] every Gate 2 item — file list, test→impl pair, scenario checklist row — accounted for: built and
      verified, or named as not built? Green tests prove what was written, not what was planned.

### 6.1 Brief output

- what was built (files/endpoints), 3–7 lines
- which checks passed (type/test/coverage/smoke/build) with results — coverage reports **every metric
  this project's coverage tool prints**, named as the tool names them
- **skipped:** one line per `ponytail:` marker this change left behind — `skipped: X, add when Y` — or
  the words "nothing deferred". A shortcut the Brief does not name is one the next reader inherits as a
  bug
- remaining issues (if any) + next action

Detailed report (on request/failure): `./assets/final-report-template.md`.

---

<!-- APPENDIX-A:START — project conventions (source of truth). Rewrite every subsection from the
     confirmed Discovery Profile, in this project's own vocabulary. Delete subsections that don't apply. -->

## Appendix A: {{PROJECT_NAME}} conventions

> This appendix is the detailed source of truth for how APIs are built in this project.
> {{RECIPE_PROVENANCE}} Keep it in sync as conventions evolve.

### Framework version + version-locked idioms

Installed major: **{{FRAMEWORK}}**, the range the manifest declares, not the newest release. Every idiom
in this appendix (validation, test runner, module format, lint, health checks) is that major's, read from
this repo's code. Follow the installed major: never suggest an API from a newer major, never use an API
this major removed. When a request names another major's idiom, say so in one line and stay on the
installed one instead of complying.

### Layer overview

Ordered layers, request → persistence (how a request flows inward): {{LAYER_ORDER}}.
**The TDD build order is the reverse — innermost-first (see §5.3):** {{LAYER_TDD_SEQUENCE}}.
Same layers, two directions on purpose: build inside-out, trace requests outside-in.
Folder layout for a new resource:

```
{{FOLDER_LAYOUT}}
```
File naming: {{FILE_NAMING}}. Test-file naming: {{TEST_FILE_NAMING}}.

### Shared primitives (the reuse baseline — refresh with the snapshot, §8)

{{SHARED_PRIMITIVES_INVENTORY}}

### {{LAYER_CONTROLLER}} (request handler)

{{CONTROLLER_RULES}}

### {{LAYER_SERVICE}}

{{SERVICE_RULES}}

### {{LAYER_REPOSITORY}} (data access)

{{REPOSITORY_RULES}}

### {{LAYER_DTO}} (request/response types)

{{DTO_RULES}}

### {{LAYER_EXCEPTION}} (errors)

{{EXCEPTION_RULES}}

### Wiring / module registration

{{MODULE_RULES}}

### Auth / authorization

{{AUTH_RULES}}

### Pagination / listing

{{PAGINATION_RULES}}

### Persistence (create / update / delete)

{{PERSISTENCE_RULES}}

### API docs (if applicable)

{{API_DOCS_RULES}}

### Route / URL conventions

{{ROUTE_RULES}}

### Test convention

{{TEST_CONVENTION_RULES}}

A layer the bar above exempts stays exempt only while it holds no logic of its own: a {{LAYER_DTO}} with
a transform or a custom validator gets a test per branch of that logic (§5.4).

### Forbidden patterns / house rules

{{FORBIDDEN_PATTERNS}}

<!-- APPENDIX-A:END -->
