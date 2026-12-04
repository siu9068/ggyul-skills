# Generation Guide — welding the recipe into the machine

Run this after Gate B2 approval. It turns the confirmed Discovery Profile into the generated
`api-creator` skill.

> **Re-run first.** If Gate B3's pre-copy check found an existing `api-creator`/`test-checker` pair and
> the user chose **Refresh only**, do not run section 1's copy step at all. `cp -R` over a directory the
> team has edited is the one irreversible thing this skill can do. A refresh runs in **two directions, both
> required**, and stopping after the first is the mistake this block exists to prevent.
>
> **Repo → skill (re-measure).** Re-run the snapshot script, then edit **in place**: `codebase-context.md`,
> Appendix A's shared-primitives region, and any recorded convention discovery found had changed. Leave
> every other line — including hand edits — untouched, and say in the Brief which regions you rewrote.
>
> **Template → skill (port the machine deltas).** The template keeps evolving after a pair is generated, so
> a refresh that only re-measures leaves the machine stale. Run `evals/check.sh <target>`; a mechanical FAIL
> whose remedy already exists in the current template is a generation-vintage gap, not a repo problem — port
> it with **targeted in-place edits**, never a wholesale re-copy of `SKILL.md`. (`scripts/update-skill-context.sh`
> may be replaced wholesale when its diff against the template shows only the documented tailoring — and then
> that tailoring is re-applied on top, and the new snapshot's §6 must list the same config files the old one
> did. Measured 2026-09-22: a copy without the re-apply silently dropped `vitest.config.ts` from §6.) Porting
> is additive from the template, so hand edits to the machine sections survive. Tailor each ported section to
> the project's vocabulary exactly as §2's placeholder rules require — a ported section names *this* repo's
> commands and layers, not the template's generic ones. List every ported delta in the Brief.
>
> **Plugin → migration sibling.** If §2b installed a `<name>-migration` sibling, re-run §2b's sync
> script against the plugin source. It re-copies an untouched copy when the plugin changed, leaves an
> edited one alone, and prints the status line the Brief reports. Do not diff or edit the sibling by hand.
>
> **`check.sh` is the arbiter of which machine deltas matter — do not free-diff the whole `SKILL.md` against
> the template.** A generated file legitimately differs from the template on every filled slot, so a free
> diff buries the handful of lines that are actually stale. An installed copy of this skill ships without
> `evals/`, so when `check.sh` is not on disk the arbiter is §4's self-verification checklist below, item
> by item — a pass-1 tailoring slip that fails one of its **runnable** items (a grep, a script, a file
> that must exist) is a legitimate Refresh edit; prose that fails none is not, however much better it
> could read, and a judgement item ("each fact in one place", "reads as this project's vocabulary") is
> never grounds for a Refresh edit on its own — write it up as a Finding and leave the text (measured
> 2026-09-22: three pass-2 runs with nothing mechanical to fix each rewrote one sentence). And if you edited the template itself in the
> same session, run `evals/check-template.sh` **before** any of this: it needs no target, and a machine
> defect is cheaper to catch there than in every install that inherits it.

## 1. File manifest

Copy `assets/template/` into `<target>/.claude/skills/api-creator/`, producing:

| File | Portable? | What to change |
|------|-----------|----------------|
| `SKILL.md` | machine verbatim + Appendix A filled | top variables, description triggers, layer order, Appendix A body |
| `scripts/update-skill-context.sh` | mostly portable | tailor detection to the target's structure; adjust output path; add this repo's shared folder to §8 if it is not one of the defaults |
| `assets/gate1-decisions-template.md` | structure portable | name this project's apps/auth/commands in the tables |
| `assets/gate2-plan-template.md` | structure portable | fill `{{LAYER_TDD_SEQUENCE}}`/`{{VERIFY_SEQUENCE}}`; rename layer rows in the test matrix; reword its two token-free migration lines (§2's manifest bullet, rows 5–6) to this project's schema-change policy |
| `assets/final-report-template.md` | structure portable | verify-command rows (one per step the project actually has — drop the rest), coverage table rows per package and its `(metric)` columns (§2's coverage-metric rule), §1's implementation table and the Architecture-rule checks table (both name this stack's layers), and the Schema change row under `{{MIGRATION_POLICY}}` shape 3 |

`assets/codebase-context.md` is not copied — it is produced the first time the snapshot script runs.

## 2. Placeholder rules

**Copy, don't retype.** Use a real file copy (`cp -r assets/template/. <target>/.claude/skills/api-creator/`
followed by `mv <target>/.claude/skills/api-creator/SKILL.md.tpl <target>/.claude/skills/api-creator/SKILL.md`),
then edit only the `{{…}}` slots and the Appendix A region **in place**. Never regenerate the machine
sections from memory — paraphrasing silently drops words and degrades the gating logic (seen in testing:
"the point is to reuse existing code with the least reading" collapsed to "point reuse existing code least
reading"). The portable methodology text must survive byte-for-byte. Copy with the shell (`cp`), **never
Read-then-Write** — the Read tool may lossily compress large files, so a Read→Write round-trip can silently
corrupt the machine text.

The template `SKILL.md` marks project-specific slots with `{{DOUBLE_BRACE}}` tokens and a delimited
`Appendix A` region. Filling rules:

### Coverage metric names come from the tool, not from this template

The `(metric)` columns in `assets/final-report-template.md` and the coverage line in
`assets/gate2-plan-template.md` render with the metrics the project's coverage tool (checklist §10)
actually prints — jest/vitest: statements, branches, functions, lines; `go tool cover -func`: statements
only (one column); pytest-cov: statements, branches, missing lines. Add or drop columns to match; never
ask for a metric the tool does not report.

### Measurements need an expiry, not a full stop

`{{SHARED_PRIMITIVES_INVENTORY}}` (and any "the largest X is N" sentence you write) is a **measurement
of the target as it is right now** — true when written, quietly wrong later, and the failure is silent
in the worst way: a stale "no pagination wrapper exists" reads as an instruction to write one. So never
write a measurement as a present-tense fact. Write it as a condition the skill re-derives, next to the
number, against something the snapshot regenerates:

> Shared primitives at generation time (2026-09-04): 6 files, 14 exported symbols — **re-derive from the
> snapshot's §8 on every run; if its file count differs from this number, this table is void.**

- **Top variables** (`{{PROJECT_NAME}}`, `{{FRAMEWORK}}`, `{{LANGUAGE}}`, `{{PKG_MANAGER}}`,
  `{{CONTEXT_SNAPSHOT_CMD}}`): direct substitution from the profile. **`{{FRAMEWORK}}` is framework +
  installed major** (checklist §1): `NestJS 12`, `Spring Boot 3`, `Django 5`; on a 0.x framework name +
  minor (`FastAPI 0.115`, `Axum 0.8`). The same value at every render site in both skills, so a reader never has to
  guess which major a rule was written against.
- **"Framework version + version-locked idioms"** (Appendix A's first subsection): substitute
  `{{FRAMEWORK}}` and append the manifest evidence (`package.json:42`) after it; the rule sentences are
  machine text and survive verbatim. **The installed major governs.** If the user asks for an idiom from
  another major, the generated skill says so in one line and stays on the installed one instead of
  complying. The version-sensitive idioms discovery checked (checklist §1's table) are not restated here:
  validation goes to `{{DTO_RULES}}`, the runner to `{{TEST_CONVENTION_RULES}}` and test-checker's
  `{{TEST_FRAMEWORK}}`, module format (`.js` specifiers, ESM) to `{{MODULE_RULES}}`, lint to
  `{{VERIFY_SEQUENCE}}` — each written as what the code does, never as what the major makes possible.
- **`{{TRIGGER_PHRASES}}`** in the description: use natural phrases a developer of *this* project/stack
  would say ("api 만들자", "add an endpoint", "새 리소스 API"), plus a negative trigger so it does not
  fire for unrelated API-client or api-docs work.
- **The ordered layer list** appears under three different slots, and they do not all run the same way:
  `{{LAYER_TDD_SEQUENCE}}` (§5.3, the gate2 template's §3, and Appendix A's "Layer overview") is the
  **innermost-first build order**; `{{LAYER_ORDER}}` (Appendix A's "Layer overview", the line directly
  above it) is the **request → persistence flow**, which is that order *reversed*; and
  `{{LAYER_MOCK_TABLE}}` (§5.4) is a table with one row per layer the project tests. Same layers
  everywhere, three different arrangements — filling any of them with another's order is the mistake to
  avoid, and Appendix A says so in the line between them ("The TDD build order is the reverse"). The
  bullet below covers the first slot's shapes. (§1.2's prose names layers generically —
  "entry / service / data-access" — reword it only if those generic words don't fit this project.) If
  the project has fewer/more layers than the template's five, add or remove rows; do not keep empty
  NestJS rows. With no house Repository layer (the service injects the ORM's repository directly), leave
  it out of both orders and add one sentence after `{{LAYER_ORDER}}` saying how the service reaches the
  database; `{{LAYER_REPOSITORY}}` then heads the ORM data-access subsection (entity plus injected
  repository), not a house layer.
- **Wiring is not a layer, and it still has to be in the sequence.** Where the framework needs a
  registration step for a new resource — a NestJS `*.module.ts` plus its `app.module.ts` entry, a
  FastAPI `include_router`, a Gin route registration — append it to `{{LAYER_TDD_SEQUENCE}}` as an
  explicitly-labelled step ("then wiring, which is not a layer and takes no test of its own"), and give
  it no row in `{{LAYER_MOCK_TABLE}}`. `{{MODULE_RULES}}` documents *how* to write it; the sequence is
  what stops it being forgotten, and on most stacks a missing registration is the one failure the
  compiler does not catch.
- **One path vocabulary, authored once.** `{{FOLDER_LAYOUT}}` is the only place a path template is
  written; it fixes the placeholder spelling (`src/<resources>/<resources>.service.ts` — plural or
  singular, whatever the reference feature actually uses). Every other site that shows a path — the TDD
  sequence at any render site, the mock table, the gate templates, test-checker — copies that spelling
  or names the layer without a path. A sequence that says `src/<resource>/` under a layout that says
  `src/<resources>/` is the one defect that changes what the developer types. The unit is the path
  shape, not the bare word: a project whose entity files are singular and feature folders plural
  (`order.entity.ts` beside `orders.service.ts`) records both spellings in `{{FOLDER_LAYOUT}}`, once, and
  that is not a defect. Before reporting, `grep -rhoE '<[a-z_-]+>[^ \`<>]*' <install> | sort -u` — the
  same suffix under both `<x>` and `<xs>` means one site is wrong; `evals/check.sh` fails on it.
- **`{{LAYER_TDD_SEQUENCE}}` has three render sites with two shapes**: §5.3 and the gate2 template's §3
  want a numbered block (`1. Error : spec → impl` …), the Appendix "Layer overview" wants a short inline
  comma-joined list (`Error, DTO, …, Handler`). Fill each site in its own shape — a blind find/replace
  breaks one. (`{{LAYER_MOCK_TABLE}}` is a separate slot with its own shape, a table; it is not one of
  these three.) **The `spec → impl` half is per-layer only where the project tests that layer**: on a
  service-only bar the sequence reads `1. Exception : impl` … `3. Service : spec → impl` … — every layer
  keeps its build step, only the tested ones carry a spec. Writing `spec → impl` on all of them
  re-imposes the every-layer bar that "Test strictness" below tells you to drop.
- **`{{SHARED_PRIMITIVES_INVENTORY}}`** (Appendix A "Shared primitives"): the reuse baseline the
  generated skill's §1.1 behaviour half and §5.4 ladder rung 2 read. Fill it from the **snapshot's §8**
  after the first run (never from memory): one row per primitive — path · role in one line · exported
  symbols with their `uses` count · **house or framework-provided**. The role is what makes reuse
  findable (names differ, roles repeat: "clamps page/limit and returns `{items,total}`"), and the
  house/framework split is what stops the audit from proposing to "consolidate" two framework pipes.
  Date it and add the expiry condition above. If §8 came out empty, say which folder this repo keeps its
  primitives in and add it to the script's §8 — an empty inventory makes the ladder's second rung blind,
  and the generated skill then re-implements the guard that already exists.
- **Appendix A slots, in file order** — each is filled from the discovery-checklist section its heading
  names, in this project's vocabulary: `{{LAYER_ORDER}}` (§3, the request-to-persistence order as a comma-joined list, no arrows),
  `{{FOLDER_LAYOUT}}` / `{{FILE_NAMING}}` / `{{TEST_FILE_NAMING}}` (§9, §10b),
  `{{SHARED_PRIMITIVES_INVENTORY}}` (§4 + snapshot §8, above), the five layer headings
  `{{LAYER_CONTROLLER}}` `{{LAYER_SERVICE}}` `{{LAYER_REPOSITORY}}` `{{LAYER_DTO}}` `{{LAYER_EXCEPTION}}`
  (§3 — the project's own layer names, so the headings read "Router" on FastAPI, "Handler" on Go) with
  their bodies `{{CONTROLLER_RULES}}` `{{SERVICE_RULES}}` `{{REPOSITORY_RULES}}` `{{DTO_RULES}}`
  `{{EXCEPTION_RULES}}` (§3, §6, §7), `{{MODULE_RULES}}` (§4 wiring), `{{AUTH_RULES}}` (§5),
  `{{PAGINATION_RULES}}` (§4/§8), `{{PERSISTENCE_RULES}}` (§8 — its first line says plainly whether
  the project has a database and an ORM, and which; §5.4's ladder rung 3 resolves its database half
  against that line, and on a project with neither the generated skill would otherwise preach
  transactions and constraints it cannot use), `{{API_DOCS_RULES}}` (§6 — delete the
  subsection when the type declaration is itself the doc, **and delete §5.4's whole "Doc/nullable rule"
  paragraph with it**: it is scoped to stacks with a separate annotation layer, its `(see Appendix A
  "API docs")` pointer would dangle, and a rule the stack cannot violate is noise the reader has to read
  before discarding), `{{ROUTE_RULES}}` (§11), `{{TEST_CONVENTION_RULES}}`
  (§10b), `{{FORBIDDEN_PATTERNS}}` (§12, verbatim from the project's docs), and `{{LAYER_MOCK_TABLE}}`
  in §5.4 (§10b's per-layer mock strategy, one row per layer the project tests). **"Mocks nothing" is a
  valid strategy**: a suite that constructs the real collaborator (an in-memory repository, a fake
  clock) is stating that those are cheap enough to use directly. Fill the table with what the code does
  and add one line above it saying so, so the section's "mock only its dependencies" lead-in reads as
  the rule it is rather than as a description of this project. Do not paraphrase the lead-in itself —
  it is machine text. **That line is api-creator's alone.** The project's mock posture — per-layer, or a
  flat "this project mocks nothing" — is stated here and nowhere else; `test-checker`'s
  `{{MOCK_CASTING_RULES}}` carries casting and mock-data *mechanics* only and does not repeat it (§7).
  Restating one fact in both files is the drift the pair's shared reference exists to prevent, and it is
  the half a later edit forgets.
- **Appendix A body** (between the `<!-- APPENDIX-A:START -->` / `:END -->` markers): rewrite **every**
  `###` subsection from the confirmed recipe — the template ships sixteen, in this order: Framework
  version + version-locked idioms (slot + verbatim rule, above), Layer overview
  (folder layout + file naming + test-file naming), Shared primitives, Controller/Handler, Service, Repository/Data,
  DTO/Schema, Exception/Error, Wiring/module registration, Auth, Pagination, Persistence, API docs,
  Route/URL conventions, Test convention (slot + one verbatim sentence: an exempted layer with logic of its
  own, such as a transforming DTO, still gets a test), Forbidden patterns. Walk the headings in the file rather than
  this list — if the two disagree, the file wins and this list is stale. Carry any house-rule
  bullets from the project's own convention docs verbatim. Delete subsections that do not apply (e.g. no
  Swagger section for a Go service without OpenAPI generation). Describe the project in its **own**
  vocabulary only — never name another framework even to contrast ("no NestJS-style module" →
  "no DI-container module registration"); a contrastive mention still trips the source-vocabulary check.
- **A sentence about the tests is quoted from a spec file, and it lives in "Test convention".** Two rules,
  one failure: an invented test fact, planted where the reader will meet it before the real one.
  - *Quoted, never recalled.* Before writing what the suite asserts on, mocks, or covers, open the
    representative feature's spec and copy the line you are generalising from —
    the way this one was copied out of the eval fixture's own spec,
    `orders.service.spec.ts:17: expect(() => service.get('nope')).toThrow(EntityNotFoundException)` — into the
    Discovery Profile's Assertion-idiom field (checklist §10b). No open file, no sentence. "Tests assert
    on the error `code`" written from stack habit rather than from the spec is the worst defect this
    generator ships: specific, confident, and wrong in the direction the developer will act on.
  - *One place.* "Test convention" is that place. An Exception, DTO, or Persistence subsection describes
    the **code** — what the class carries, how the error is shaped, what the client receives — and stops
    at the point where the sentence would say what a test does with it. A file that answers the same
    question twice is answered by whichever half the reader opened, and the halves were written hours
    apart. `evals/check.sh` greps the generated Appendix A for assertion talk outside "Test convention"
    and fails on a hit; the fix is to move the sentence there, or to delete it if no spec backs it.
- **`{{VERIFY_SEQUENCE}}`** (the *slot* has two render sites — `SKILL.md` §5.3 and the gate2 template —
  but the chain it names is written out in more places than that; see the no-lint paragraph below): fill with the
  profile's real verification chain (lint → type check → test+coverage → build), never invented commands.
  **A project with no lint tooling is normal, not a gap to fill.** The rule generalises: **any step the
  project does not have — lint, smoke, coverage — is dropped everywhere the chain is written out, not
  just where the slot renders.** Do not count the sites — find them: `grep -n 'lint\|smoke\|coverage'`
  across `SKILL.md` and the three gate/report templates, and judge each hit. A hit that lists verify
  steps (the slot, the Gate 2 Brief, the Gate 4 checklist and Brief, the report's row per step, the
  gate2 checklist) is rewritten to read back the same list as `{{VERIFY_SEQUENCE}}`. The only hits that
  stay as they are: the *gate restrictions* in §2.1/§2.2 ("no lint/test/build/migration/dev before
  approval"), which forbid running things rather than requiring them, and read correctly whether or not
  the project has a linter. The template's narrative sentences about a bad change that "passes every
  check in the verify chain" deliberately name no step, so they need no edit on any project. Do not
  invent an `eslint .` the project never runs — an invented command fails at Gate 3 and teaches the next
  reader to skip the chain.
- **`{{MIGRATION_POLICY}}`** (`SKILL.md` §5.3): the schema-change handoff, from checklist §8's migration
  rows. Three shapes:
  - *A migration skill sits in `<target>/.claude/skills/`* (including the one §2b installs) → delegate to
    it by name, and say the generated skill must not hand-write migrations itself. Only an in-repo sibling
    qualifies — never name a plugin skill here (see §2b for why).
  - *Project has migration tooling but no skill* → name the real generate command, and whether a running
    DB is a prerequisite (diff-against-DB generators need one; if it is unreachable, stop and tell the
    user rather than closing Gate 3).
  - *No migration tooling* → say so in one line ("this project has no migration tooling; schema changes
    are applied by X"). Then fix the two paragraphs that bracket the slot in §5.3, by rewriting rather
    than deleting: the paragraph **above** ("write the model/entity first … produce the migration after
    the code layers") loses its migration half but keeps the model-first half; the paragraph **below**
    ("Do not hand-write a migration when the project has a generator for it …") loses its first clause
    and **keeps the second**, because "Green here is not proof of schema correctness" is true whether or not a generator exists — it is the only thing standing between a
    mocked data layer and a model that disagrees with the real schema. Deleting it wholesale drops a
    warning this project still needs.
  Never invent a command or a tool the profile did not find. Shapes 2 and 3 also delete the paragraph
  directly under the slot that opens "Delegating to the migration skill": it explains shape 1, and there
  is no skill to invoke.
  **The policy lands in seven places and only one of them carries the token**, so neither the placeholder
  grep nor `evals/check.sh` can catch a missed one. Under shape 3, walk all seven:

  | # | where | what it says today |
  |---|---|---|
  | 1 | `SKILL.md` §5.3, the slot itself | `{{MIGRATION_POLICY}}` |
  | 2 | `SKILL.md` §5.3, the paragraph **above** it | "write the model/entity first … produce the migration after the code layers" |
  | 3 | `SKILL.md` §5.3, the paragraph **below** it | "Do not hand-write a migration when the project has a generator …" |
  | 4 | `SKILL.md` §4, the Gate 2 Brief | "on a schema change include the model/entity **file**, and state how the migration will be produced per §5.3" |
  | 5 | `gate2-plan-template.md`, the decisions table | "**Schema change** \| none / new table / new column → migration produced per SKILL.md §5.3" |
  | 6 | `gate2-plan-template.md`, the build-order note | "On a schema change: model/entity first …, migration last …" |
  | 7 | `final-report-template.md`, the Schema change row | "`no schema change` or the generated migration filename" |

  Rows 2 and 3 are rewritten as described above; rows 4–7 are reworded to name **who applies the schema
  change** instead of how a migration is produced (row 7 loses "the generated migration filename", which
  under shape 3 never exists). Find them with `grep -n migration` across `assets/template/SKILL.md.tpl` and
  both gate templates plus the final report — not with a grep for `{{`. That grep returns more hits than
  this table has rows: §2.1/§2.2's "no lint/test/build/migration/dev before approval" are **gate
  restrictions**, not policy sites, and they read correctly whether or not the project has tooling. Leave
  them alone, exactly as the lint bullet above says for the same two lines.
  **When the tests run against a real database** (checklist §10b: the service tests open a test DB
  instead of mocking the data layer), rows 2, 3 and 6 are wrong under every shape. A test that touches
  the new table fails until the migration is applied, so the migration moves to directly after the
  model/entity (rows 2 and 6), and row 3's "the integration verification below mocks the data layer"
  becomes what is true here: the DB-backed tests check the schema only for the columns they touch.
- **Generator comments**: each gate template opens with an `<!-- Generated by api-creator-bootstrap … -->`
  comment addressed to you, not the end user. After tailoring the template, delete that comment.
  Two more are the same kind of thing and are handled the same way. `template-test-checker`'s
  `<!-- Casting/type-safety and mock-data idioms ONLY … -->` under "Mock-data & casting mechanics" is
  scoping guidance for you, not for the end user: **delete it** once the section is filled, since it
  anchors nothing. And the
  `<!-- APPENDIX-A:START — project conventions (source of truth). Rewrite every subsection … -->`
  comment in both `SKILL.md` templates: instructions to the generator that the
  end user should never read. **Trim it to a bare `<!-- APPENDIX-A:START -->`** — do not delete the
  marker itself: it delimits the region that the self-verification walks, and that any later re-tune of
  Appendix A edits in place rather than regenerating around. (Gate B3's re-run gate and the
  "Re-run first" block at the top of this guide edit inside it in Refresh mode.) The
  `:END` marker stays as it is.
- **`{{TEST_DATA_IDIOM}}`** (test-checker rule 4): how the project's existing tests actually build test
  data, in a few words — "the `makeOrder()` factory in `test/factories`", or "inline object literals;
  this project has no factories". Read it off the representative feature's spec file. The template used
  to hardcode "the project's factory idiom", which ships a rule the repo cannot satisfy on the many
  projects that use plain literals.
- **Test strictness**: the template preaches per-layer TDD — that is the methodology's backbone, keep it.
  But the *coverage target* and *which layers must have a test file* are project policy, not methodology.
  Set them from the discovered test convention (checklist §10 + "Test convention"). Do not impose stricter
  TDD than the project practices, or the generated skill will contradict the very reference feature it
  points to (observed on both Go and NestJS targets).

  **The templates no longer carry a blanket every-file mandate** — they defer to Appendix A instead
  (§5.3: "Write a test for every layer that this project's convention tests … do not exceed the project's
  real bar"; the gate2 template's §2.0: "Match this project's test convention … if it tests only the
  service/business layer, that is the bar"). So there is nothing to soften; what there *is* to do is make
  Appendix A's "Test convention" say plainly which layers get a test file, because every one of those
  sentences resolves against it. A generated pair whose Appendix A is vague re-introduces the mandate by
  leaving each reader to guess the bar. Check the deferral survived rather than hunting for a mandate: on
  a service-only target, `grep -rn "every layer\|every new code file" <install>` should turn up only
  sentences that immediately qualify themselves with the project's own bar. The gate2 template's §2.1 already reads "the layers this project tests" and
  "one test per branch, one call-assertion for a passthrough" — keep that wording; a "minimum N
  scenarios per layer" quota is the over-testing pull §5.4 forbids.
- **`{{CONTEXT_SNAPSHOT_CMD}}` is already wrapped in backticks at both render sites**, so fill it with a
  bare command and nothing else — no backticks of your own, no "or" alternative inside the span, or the
  generated file ships a nested code span that renders as literal backticks. `evals/check.sh` fails on
  it. On a stack with no script runner (Maven, Gradle, a bare Go module, Cargo without a Makefile) the value is the direct
  `bash .claude/skills/api-creator/scripts/update-skill-context.sh`; document any alternative in a
  following sentence, outside the span.
- **§2b never overwrites an edited sibling**: if `<target>/.claude/skills/<name>-migration/SKILL.md`
  already exists, take `{{MIGRATION_POLICY}}` shape 1 and delegate to what is there, whoever wrote it.
  §2b's sync script decides whether the file may be replaced: only a copy whose sync marker proves
  nobody edited it since this skill wrote it. Anything else is a Finding, replaced only when the user
  says so.
- **`{{RECIPE_PROVENANCE}}`** (`api-creator`'s Appendix A opening blockquote): one sentence
  saying where these conventions came from, and it must be true. Name the project's convention doc by
  its real filename if one exists (`CONVENTIONS.md`, `CLAUDE.md`, `AGENTS.md` — whichever checklist §12
  found) or say the project has none; §0's "Source of truth" paragraph sends the reader here for that
  answer, and a generic "convention docs" on a project whose doc is `CONVENTIONS.md` — or has none —
  is the template text the reader was promised was gone. Read from real code: "It was generated from
  the project's actual code and `CONVENTIONS.md`." Mostly `assumed` because the project had no
  representative feature to learn from: say so and mark them provisional — "Most of it was **assumed** at
  bootstrap rather than read from an existing feature, so treat it as provisional and revisit it once the
  first real endpoint lands." A greenfield target that inherits the confident wording tells every future
  reader that guesses are observations.
- **Machine text that must survive verbatim, beyond the gates**: §1.1's behaviour half, Gate 1's
  edit-mode table, §5.4's ladder / no-unrequested-structure / `ponytail:` marker paragraphs, and §6.1's
  `skipped:` line. They carry no slots and take no tailoring; `evals/check.sh` greps for them in the
  install, and a paraphrase drops the rung that mattered. Because they reach every stack unchanged, they
  are written stack-neutral (an auth check, request parsing, the central error mapping, "a list's rows
  and total the way the existing list endpoints already get them"), never in one framework's words such
  as guards, pipes or `findAndCount`; `evals/check-template.sh` fails on a NestJS-only term in them.

Prefer **rewriting a section in the project's own vocabulary** over mechanically substituting words. A
section that still reads like NestJS in a FastAPI project is a failure even if no `{{}}` remains.

## 2b. Install the migration sibling (TypeORM / Alembic / SeaORM targets only)

Under shapes 1 and 2, `SKILL.md` §5.3 forbids the generated skill from hand-writing a migration (shape 3
has no migrations to forbid). That prohibition needs a
destination in the repo, or it degrades silently: with no local delegate, the skill runs the bare
generate command and skips the DDL review — and an auto-generated TypeORM/Alembic migration emits `DROP`
whenever an entity drifts from the DB. Losing that gate loses a column and its data. SeaORM diffs
nothing: `sea-orm-cli migrate generate` writes an empty file and the body is written by hand, so there
the delegate is the only place that body gets reviewed before it runs.

Naming the *plugin* skill does not fix it. `backend:nestjs-migration` resolves only while that plugin is
enabled; a teammate who clones the repo without it gets the command and not the gate, with no error.

**Precondition — the convention, not just the ORM.** These skills are hardcoded to the layout
`nestjs-bootstrap` / `fastapi-bootstrap` / `axum-bootstrap` produce, not to TypeORM/Alembic/SeaORM in general. Install one only
when its marker files are present in the target:

| Target | Required markers | Copy to |
|---|---|---|
| NestJS + TypeORM | `src/entities/data-source.ts` **and** a `generate-migration.ts` wrapper, both under the api root (`apps/api/` in a monorepo) | `<target>/.claude/skills/nestjs-migration/SKILL.md` |
| FastAPI + Alembic | `app/db/base.py` **and** `alembic.ini` **and** an `env.py` importing `base.py` | `<target>/.claude/skills/fastapi-migration/SKILL.md` |
| Axum + SeaORM | the api root's `Cargo.toml` depends on `sea-orm` **and** `migration/src/lib.rs` contains `MigratorTrait` **and** `src/router_groups.rs` exists, all under the api root | `<target>/.claude/skills/axum-migration/SKILL.md` |

Markers missing → this is a TypeORM/Alembic/SeaORM project that predates the convention. Do **not** install;
take shape 2 above (name the real generate command) instead. `nestjs-migration` does degrade on a missing
wrapper (`SKILL.md:62`), but a delegate whose steps do not match the repo is worse than a plain command.

**Locating the source file.** The copy source is a *sibling skill directory inside this plugin*, and
`<plugin>/skills/{nestjs,fastapi,axum}-migration/SKILL.md` is the only place it exists. Your cwd is the target
project, so a bare `../nestjs-migration/SKILL.md` will not resolve — resolve it against **this SKILL.md's
own absolute path**, which the runtime gave you when it loaded this skill (Claude Code's Skill tool and
Codex's skill-roots table both hand it to you):
`$(dirname <this skill dir>)/nestjs-migration/SKILL.md`. When this skill is itself installed in the
target's `.claude/skills/`, that path is the destination, not the plugin; the sync script refuses it.
If that path is not to hand or is the destination, locate it:

```bash
find ~/.claude/plugins ~/.codex/plugins -path '*/skills/nestjs-migration/SKILL.md' 2>/dev/null | tail -1
```

**Copy with the sync script, never by hand**:

```bash
bash <this skill dir>/scripts/sync-migration-sibling.sh <source SKILL.md> <target>/.claude/skills/<name>-migration/SKILL.md
```

It writes the source plus the one documented edit below, then appends one sync-marker line,
`<!-- api-creator-bootstrap sibling sha256: <hex> -->`, the sha256 of every line above it. The marker
is an HTML comment at the end of the body, so Claude Code and Codex load the skill as before. The
script refuses an empty source and a copy whose frontmatter `name:` does not match its directory: a
silent `cp` failure plants an empty delegate, which reads as installed and does nothing. It prints one
status line; put it in the Brief.

| Status | Meaning | What you do |
|---|---|---|
| `installed <sha>` | no copy existed | nothing more |
| `current` | copy untouched since it was written, plugin source unchanged | nothing |
| `updated <old> <new>` | copy untouched, plugin source changed (a fix shipped, e.g. a corrected safety gate): re-copied | say in the Brief that the sibling was refreshed from the plugin |
| `adopted <sha>` | an unmarked copy that equals the source (an install older than the marker): marker appended, content unchanged | nothing more |
| `updated released <sha>` | an unmarked copy that equals an earlier release listed in `scripts/released-sibling-sha256.txt` (untouched, older than the marker): re-copied from the current source | one Brief line, like `updated` |
| `differs` | the copy was edited after it was written, or is unmarked and different: left alone | Finding: "in-repo `<name>-migration` differs from the plugin's; re-copy it if nobody needs the local edits". Replace it only when the user says so |
| `differs plugin-changed` | as `differs`, and the plugin source also changed since the copy | the same Finding, plus: the plugin shipped a change the local edits now hide, so merge the two by hand |

`updated` is the one replacement this skill makes on a Refresh without asking. It is safe because the
sync marker proves the file is still exactly what this skill generated, and "deletes nothing it did not
generate" covers it.

**Markers present, source absent** (neither path nor `find` turns up the sibling, e.g. a runtime that
installed this skill alone): do not hand-write a substitute delegate. Take `{{MIGRATION_POLICY}}`
shape 2 (the real generate and apply commands), and put one line in the Brief's Findings naming the
missing sibling and the command that installs it later (re-run this skill once the plugin that ships
`<name>-migration` is enabled). The Brief must say the DDL gate is absent until then.

Single file each — no scripts, no assets, no plugin-internal paths. The script copies verbatim and
makes one edit, which is a fixed string substitution so a Refresh reproduces it byte for byte:

- **Retarget the domain-scaffolding clause.** `fastapi-migration`'s description routes that case to
  `fastapi-domain-module`, which is not installed (the generated `api-creator` covers it). Change it to
  `api-creator`. `axum-migration` gets the same edit if its description routes to `axum-domain-module`.
  `nestjs-migration` has no such clause — leave it alone.

Skip this section entirely on any other stack (Prisma, Drizzle, Django, raw SQL, no tooling) — those get
shape 2 or 3 above. Do **not** install `*-domain-module`: it collides head-on with the generated
`api-creator`'s triggers, and the gate-less scaffolder can win that race.

## 3. Tailoring the snapshot script

The shipped `update-skill-context.sh` is ecosystem-agnostic: it detects the manifest, prints the tree,
counts source files, lists apps/libs, finds model/entity-like files, and extracts run scripts. Adjust:

- The `OUTPUT` path so it writes to the generated skill's `assets/codebase-context.md`.
- **`SRC_ROOTS`, the source scope.** It defaults to `apps/api packages` when `apps/api` exists and to
  `.` otherwise. If the api lives elsewhere in a monorepo (`services/api`), set it to that path plus the
  shared packages; a `.` there counts the mobile and web apps into §3, §5 and §8 and every `uses`.
- Any project-specific enumerations worth precomputing (domain list, entity list) if the profile shows a
  clear directory convention — mirror the spirit of the original, but keep it fast and idempotent.
- **§8 shared folders.** The script scans `common/ shared/ core/ lib/ libs/ utils/ pkg/` plus
  `*.guard/*.pipe/*.interceptor/*.decorator/*.filter/*.middleware/*.exception/base*/pagination*` and the
  Python/Go/Rust equivalents (a Rust file directly under `src/`, such as `src/error.rs`, counts as shared). If the profile found this repo's primitives somewhere else (`src/infra/`,
  `internal/platform/`), add that folder to the `grep -E '/(common|…)/'` line — and sanity-check the
  first run: **if every `uses` reads 0, the symbol extraction is not matching this repo's export style**
  (a `module.exports`, a re-export barrel) and the reuse baseline is worthless; fix it before reporting.
- Wire the run trigger the project actually supports: add a package script (`"update:skill-context": "bash
  .claude/skills/api-creator/scripts/update-skill-context.sh"`), a Make target, or, if the project has no
  script runner, document the direct `bash …` invocation at the very top of the generated `SKILL.md`.
  Ecosystems with a fixed lifecycle instead of named scripts (Maven, Gradle, Cargo) have no script hook to add —
  for those, the documented direct `bash …` invocation is the *primary* path, not a fallback.

Run the script once after generating so `codebase-context.md` exists and the first real invocation is fast.

> Adding this run-trigger (a package script / Make target) is the **only** change the bootstrap makes
> outside `<target>/.claude/skills/api-creator/`. It is an intentional, minimal exception to
> "generated into the skill directory" — call it out in the Brief report so the user knows their
> manifest/Makefile was touched.

## 4. Self-verification checklist (do this before reporting)

- [ ] `<target>/.claude/skills/api-creator/SKILL.md` exists with valid YAML frontmatter (`name:
      api-creator`, a `description:` with triggers).
- [ ] **No `{{…}}` placeholder tokens remain** anywhere in the generated skill (`grep -R "{{" <dir>`
      returns nothing).
- [ ] **No generator comments remain** (`grep -R "Generated by api-creator-bootstrap" <dir>` returns
      nothing) — a leftover one means that gate template was copied but never tailored.
- [ ] Every layer named in the TDD sequence maps to a real folder/path in Appendix A's folder layout.
- [ ] **One path vocabulary**: `grep -rhoE '<[a-z_-]+>[^ \`<>]*' <install> | sort -u` lists no path
      shape under both a word and its plural (`<resource>.service.ts` and `<resources>.service.ts`) —
      every path outside `{{FOLDER_LAYOUT}}` copies its spelling. Singular entity files beside plural
      feature folders are one vocabulary, not two.
- [ ] Layer **names** are used consistently everywhere (no synonym drift). Ordering may legitimately
      differ by purpose — the architecture overview reads request→persistence (outermost first) while the
      TDD sequence reads innermost-first (build order). Each list must match its own stated direction;
      they need not share one order. Co-locate and label both so a reader never confuses them.
- [ ] Every manifest citation resolves: `grep -ohE '(package\.json|pyproject\.toml|go\.mod|Cargo\.toml|Makefile):[0-9]+' SKILL.md ../test-checker/SKILL.md | sort -u`,
      then `sed -n '<N>p' <file>` for each — the line must be the one the sentence describes. The snapshot
      wiring inserts a line into that file, so numbers taken during discovery are off by one below it
      (measured 2026-09-22: two of four pass-2 runs changed nothing but `:33` → `:34`).
- [ ] One spelling per path placeholder: `grep -oE '(/|^|[ \`(])<[a-z_-]+>[^ \`<>]*' SKILL.md | sort -u`
      shows no `<x>…` beside `<xs>…` with the same suffix outside verbatim quotes (the doc-vs-folder
      disagreement belongs in Findings and in the quoted rule, never in a path the skill itself writes).
- [ ] Verification commands are the project's real commands — spot-check one (pick one the project
      actually declares; on a target with no installed dependencies, `npm run <script>` resolving the
      script — or `make -n <target>` printing the recipe — is the check that is available, and say that is
      what you did rather than claiming a run). **Never install the target's dependencies to get a run**:
      a `.venv`/`node_modules` you created is a change outside the skill directory, and the rule above
      allows exactly one such change (the snapshot wiring).
      No lint tooling means no lint row anywhere, not an invented lint command.
- [ ] The snapshot command runs clean and writes `assets/codebase-context.md`, its **§8 lists at least one
      primitive with a non-zero `uses`** (or says why the repo has none), and its §9 lists the declared
      dependencies. Appendix A "Shared primitives" is filled from that §8 with the expiry condition — not
      the literal slot, not from memory.
- [ ] **The machine's lazy layer survived the copy**: `grep -c 'The ladder before anything new\|No unrequested
      structure\|ponytail:\|skipped: X, add when Y\|does this endpoint already exist' <dir>/SKILL.md` is
      at least five. A paraphrase here is a copy defect, not tailoring.
- [ ] **Appendix A names the major the manifest declares**: `{{FRAMEWORK}}` rendered as framework +
      major at every site, equal to the core package's range in the manifest; no other major is named
      anywhere in the pair. `evals/check.sh` grades it against `@nestjs/core`, or `axum` in `Cargo.toml`.
- [ ] The description's triggers fit the stack and include at least one negative trigger.
- [ ] No leftover *source-project vocabulary* in `SKILL.md`, Appendix A, or the gate templates (this
      repo's app names, `@acme/...`, NestJS/`pnpm`-only terms) unless the target genuinely uses them.
      NOTE: the shipped `update-skill-context.sh` intentionally keeps multi-stack **detection branches**
      (it sniffs for `pnpm`, `@nestjs/core`, `go.mod`, … to stay reusable). Those literals inside the
      script are expected — do not strip them, do not flag them as leakage. Only source vocabulary that
      bled into the skill's actual guidance counts.
- [ ] **Grep the WHOLE generated file, not just Appendix A**, for a short forbidden-term list appropriate
      to the target (on a non-NestJS target e.g. `controller|DTO|NestJS|Jest|pnpm|TypeORM|describe/it`).
      The portable machine prose can carry stack words too — if it does, that is a source-template defect;
      fix it upstream, not just in the copy (`evals/check-template.sh` greps the template for them).
- [ ] **Migration delegate resolves.** If `{{MIGRATION_POLICY}}` names a skill, that skill exists under
      `<target>/.claude/skills/`. A plugin-qualified name (`backend:…`) here is a defect — go back to §2b.
- [ ] **Cross-skill consistency**: `api-creator`'s Appendix A and `test-checker`'s Appendix A state the
      same substantive facts the same way — same test bar, same verify commands, same layer names. They
      come from one recipe; they must not contradict each other. Same facts, but each fact authored
      once: the mock posture is api-creator's (above), the casting mechanics are test-checker's.
- [ ] **No test claim outside "Test convention"**: in the generated `api-creator`, walk the Appendix A
      region and read every subsection but "Test convention" for talk about the suite —
      `awk '/^## Appendix A/{a=1} !a{next} /^### /{s=$0} s !~ /Test convention/ && tolower($0) ~ /assert/' SKILL.md`,
      then the same for `mock` and `covers`. Every hit is a claim about the suite
      made where the reader was promised code. Move it into "Test convention" if a spec file backs it;
      delete it if none does. Then read "Test convention" against that spec one last time: the two
      sentences must be the same sentence.

## 5. Brief report

Report: generated skill path; the layer order, auth model, and verify commands it was tuned to; which
fields were `assumed` (so the user reviews them); the manifest/Makefile line you added; and the one-line
command to regenerate the context snapshot. If the project has a convention doc, suggest the one-line
pointer to `.claude/skills/api-creator/SKILL.md` for the user to add to it — the bootstrap does not edit
that doc (§3's run-trigger is its only change outside the skill directory). Keep it short unless
something failed.

## 6. Optional hardening (not required)

The exploration hard-block and approval gates are enforced by prose, exactly as in the source
api-creator. A model can blow past "run the snapshot first" without noticing (seen in testing). If a
team wants hard enforcement, the upgrade path is a project-side `PreToolUse` hook that blocks broad
`find`/`grep`/`Read` until the snapshot has run — but do not add it by default: it is project-specific
harness config, not part of the portable skill.

## 7. Generating the test-checker sibling

`test-checker` is emitted from the **same** recipe as `api-creator`, so the two never drift.

1. **Copy** `assets/template-test-checker/SKILL.md.tpl` to `<target>/.claude/skills/test-checker/SKILL.md`
   (verbatim; edit slots in place — same "copy, don't retype" rule as §2).
2. **Fill** its slots from the confirmed recipe (checklist §10 + §10b): `{{TEST_FRAMEWORK}}`,
   `{{TEST_FILE_GLOB}}`, `{{TEST_HELPERS}}`, `{{VERIFY_TYPECHECK}}`, `{{VERIFY_TEST}}`,
   `{{COVERAGE_POLICY}}`, `{{TEST_HELPERS_RULES}}`, `{{MOCK_CASTING_RULES}}`, `{{VERIFY_COMMANDS_BLOCK}}`,
   `{{TEST_TRIGGER_PHRASES}}`, `{{TEST_DATA_IDIOM}}`, `{{PROJECT_NAME}}`, `{{LANGUAGE}}`, `{{FRAMEWORK}}`
   (framework + installed major, the same value api-creator renders)
   — and then `grep -n '{{' ` the file, because this list goes stale before the template does.
3. **`{{VERIFY_TYPECHECK}}` has a "none" case.** A project with no type-check command (the checklist
   lists `none` as a legal value) must not get "Type check first (none), then run the tests" — rewrite
   Step 4's sentence to start at the test command, and drop the after-each-fix type-check clause with it.
4. **Conditional slots** — delete the whole subsection if it does not apply:
   - `{{QUERY_TESTING_RULES}}`: only if the data layer uses an ORM with raw/QueryBuilder queries — write
     the project's mock-based query-shape strategy. No ORM / query-builder-free stack → delete it.
   - `{{E2E_RULES}}`: only if the project has an E2E harness; else delete the subsection.
5. **Do not** give test-checker its own snapshot script or gate templates. It reuses `api-creator`'s
   `scripts/update-skill-context.sh` output and, for the quality rules, **references** `api-creator`'s
   SKILL.md rather than copying it — that shared reference is what keeps the pair consistent. The
   reference names the **section only, never its contents**: an enumeration written into test-checker
   ("mock strategy, the business-logic test, transaction mocking") is a claim about a file the very next
   step tailors, and a tailored §5.4 that never had a transaction rule leaves the pointer lying with
   nothing to catch it. Leave the pointer's wording as the template ships it; if you renamed
   `api-creator`'s quality section heading, update the quoted section name in test-checker to match.
   `evals/check-template.sh` fails on a pointer that grows a parenthetical or quotes a heading
   `api-creator` does not have.
6. **Self-verify test-checker**: valid frontmatter (`name: test-checker`) with stack-appropriate triggers
   + a negative trigger (don't fire for new-API scaffolding — that's api-creator); no `{{…}}` left; the
   quality-rules cross-reference names a section that actually exists in the generated
   `api-creator/SKILL.md`; verify commands are the project's real ones (not `pnpm` on a Python repo).
7. test-checker's machine text (Step 1 "Scope"/"Respect the test bar", Step 2.1 rule 4) already **defers
   to Appendix A's "Coverage bar"** — so just fill `{{COVERAGE_POLICY}}` with the project's real bar; do
   not edit that machine text to add scoping.
8. Step 3's **Cut** principle, the `ponytail:` **ledger**, and the `Lean already. Ship.` line are machine
   text — they survive verbatim. The ledger grep names comment prefixes for TS/Python/Go; on a stack with
   another prefix (`--`, `;`), add it to that one grep rather than rewriting the paragraph.
