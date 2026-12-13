---
name: onboarding-atlas
description: >-
  Turns a whole repository into ONE self-contained interactive HTML onboarding page for a newcomer,
  picture first and one topic per screen, big picture down: system map, permission flowchart, business
  flowcharts, state machines, data flows with sequence diagrams, a concept ERD with every column
  explained (cryptic names marked as guesses), API list, code map, run and deploy, glossary, quiz. Code
  evidence stays folded, and the build refuses to drop a table, endpoint, screen, role or state. Use whenever someone needs to
  understand an existing codebase as a whole: "입사해서 이 레포 처음 받았는데 전체 구조 파악하게 해줘", "프로젝트 온보딩 문서 HTML로",
  "이 프로젝트 시스템 구성, ERD, 시퀀스, 상태 다이어그램 한 장으로 정리", "신규 입사자용 프로젝트 소개 페이지", "explain this whole repo to
  a new hire as one HTML page". Not for teaching one concept or one piece of code (infographic-doc), one
  diagram file (excalidraw-diagram), slides (slide-creator), or agent memory files like CLAUDE.md
  (project-memory-init).
---

# onboarding-atlas

Reads a repository and writes one HTML file a newcomer can open and, in about half an hour, come away
knowing what the project is for, how it is put together, what will bite them, and where to look for
anything.

You do not write the HTML. You write the facts as `atlas.json`, and `scripts/build.py` puts them into
`assets/atlas.html`, a renderer that already draws the system map, business flowcharts with decision
boxes, the permission gate flowchart and matrix, sequence diagrams with a folded animated player, the
screen tree with a layout preview, the concept ERD, the walkable state machine, searchable lists and the
quiz. It shows one section at a time, chosen from a side menu that runs from the big picture down to the
code, and keeps every evidence path and payload folded behind a toggle. Any glossary term named in the
text opens its meaning in a dialog, so the reader never has to go to the glossary section. The section menu and the lists inside a section fold away, and every diagram opens
in a full view that scales it to fit the window. It lays boxes out with CSS and routes every line around the
boxes it does not connect, so you never place coordinates. Your effort goes into reading the code
correctly and explaining it plainly.

## What the reader needs

The reader is new, capable, and has zero context. They will be asked next week to fix something in this
codebase. Three things decide whether the page works for them, in this order.

1. **Easy to read, mostly as pictures.** A newcomer understands a project through its diagrams: how it
   is put together, who may do what, how a piece of work moves, how the data hangs together. Each
   section is 2 or 3 short `points` and a picture; sentences go in drawers and descriptions, code paths
   stay folded. Start wide and narrow down: the system first, then people and their work, then data and
   code. Plain words before identifiers: a table is "대출 기록" first and `loans` second. Every flow is
   told through one named person doing one concrete thing with real looking values. Internal jargon
   goes in the glossary and is explained where it first appears.
2. **Nothing dropped.** Low density comes from layering, never from leaving things out. The surface
   shows the essentials; drawers, tabs and the full lists hold everything else. Every table, endpoint,
   screen, role and state field the survey finds must appear, and every cross-cutting mechanism
   (validation, error mapping, audit and the like) gets a chart of how it works, not only its name in
   a list. When a view gets crowded, split it: more
   clusters, more state machines. Flows are the exception: a flow earns its place by showing a
   mechanism no other flow shows, and a plain read belongs in the API list.
3. **The important things stand out.** A newcomer cannot tell what matters. You can, after reading the
   code. Mark it: `takeaways` (the 3 to 7 things they must not miss), a `key` sentence on every section,
   `key: true` on the few nodes, tables and files that everything else hangs off, and `**bold**` inside
   prose for the phrase that carries the sentence. If everything is marked, nothing is: within any one
   list, keep `key: true` to about one item in five.

## Workflow

### 1. Scope

Do not interview. Defaults: the repo is the current directory, the page is written in the language the
user writes in, and the output is `docs/onboarding.html` when `docs/` already exists, otherwise
`onboarding.html` at the repo root. Ask one question only when the repo holds several unrelated products
and the request does not say which.

### 2. Survey the code

Read [references/survey.md](references/survey.md) first. It says where each kind of fact lives per stack,
how to count, what to try running, and how to brief subagents.

Record the current revision and collect the identities of tables, endpoints, screens, roles, state
fields and shared mechanisms directly from the code. Keep the lists in `coverage.found` and the searches
in `coverage.how` before drafting. Include the server when routes overlap. When two role systems reuse
a name, qualify each role id with its scope. The build compares the lists with the page. An independent
reader checks the survey itself.

A repo under about 50 source files: read every file, inline. Beyond roughly 150: survey facets in
parallel with subagents (data model, API and flows, screens and navigation, auth and roles,
cross-cutting mechanisms, infra and run).

### 3. Write atlas.json

Read [references/schema.md](references/schema.md) and skim `assets/example.atlas.json` for the shape.
Write the file in a scratch directory, not in the repo. For a large atlas, generating the JSON from a
short script is fine.

Two kinds of claim exist, and the reader must be able to tell them apart:

- **Confirmed**: the code, or a comment in it, says so. Give `evidence: ["path/from/repo/root.ts:42"]`.
  A comment or doc that describes behaviour, such as "this is updated only when X is called", confirms
  nothing until the code agrees: find the callers and check. Comments on entities and in design docs
  go stale. When the code contradicts one, the code goes on the page and the stale text is a pitfall.
- **Guessed**: you worked out a meaning or an intent that nothing states. Set `inferred: true`, and add
  `evidence` too when the guess rests on specific code. The page draws it with a dashed outline and a
  "추정" badge.

A column named `st_cd` or `sent_yn` still needs a meaning. What the code does
is confirmed: `row_cnt = len(parsed)` confirms that the column holds the number of parsed rows, and a
comment naming the values confirms them. What a name stands for, or why something exists, is a guess
unless something says so: state the most likely meaning and mark it. When part of a description is
confirmed and part guessed, mark it inferred and say in the sentence which part is which. The same goes
for why the product exists when the README is thin.

A file confirms what it says, not that it is in use. `crontab.example` or `.env.example` shows the
intended setup; whether production matches is an `unknowns` item. Mark such facts `inferred: true`
wherever they appear, write "예시 파일 기준" once and keep that wording wherever the fact reappears, so one section does not present as fact what another calls a
guess. What is not acceptable is a
guess presented as fact: a newcomer who repeats it in a meeting pays for it. When even a guess is not
possible, put the question in `unknowns` with who would know.

`pitfalls` holds what a senior would warn a newcomer about on day one: a guard that does not cover what
it looks like it covers, a rule enforced in only one of two code paths, a failure nobody is told about, a
comment or help text that the code contradicts, a documented command that does not run. You find these
by reading the code against what it claims, and by trying the run instructions. They are claims about
code, so each needs evidence, and each says how you know: `checked: "reproduced"` when you made it
happen, `"read"` when you read it in the code. Reading is enough for a pitfall to be a fact; keep
`inferred` for the ones where you are unsure the code really behaves that way. Put the two or three
that matter most first with `key: true`, and keep each to a few sentences. Things that are merely absent
or undecided belong in `unknowns`.

For a rule people act on, keep the exact predicate with its source in your survey notes. Reuse it
wherever the rule appears. Test a boundary at equality and on either side. Distinguish a deadline
from the later event that changes state. For a counter, name what increments it even if its identifier suggests a narrower cause. For a
claim about privacy, follow the value through other fields and outputs. Keep short labels true on
their own. If a condition will not fit, name the decision and put the rule in the drawer.

Stop at the last observable effect. A thrown exception alone cannot confirm a specific HTTP response
when handlers are missing. A failed call may leave the external outcome unknown. Never invent recovery
steps, manual writes or retries. Where the procedure is missing, name the open question in `unknowns`.
Describe a shared rule fully once. Elsewhere keep the relevant condition or link to its explanation.

Mark a command as run only when that exact command ran. Record the outcome in `note`.
Keep untried steps separate. A substitute test has its own row. Carry the same permissions, status,
timing and uncertainty into every summary, diagram and example. Leave unverified access unknown.

Never copy a secret value. Environment variables are listed by name and purpose only.

### 4. Build and look

```bash
python3 <this skill>/scripts/build.py <scratch>/atlas.json --repo . --out <scratch>/preview.html --shots <scratch>/shots
```

- `ERROR` lines block the build. Fix the atlas and rerun. An error about coverage means something the
  survey counted is missing from the page: add it. Use `coverage.omitted` only for things that truly do
  not belong (generated tables, a framework's migration table), with the reason.
- `WARN` lines are about readability and thin sections. Fix each one or have a reason you could say out
  loud.
- Open the PNGs in `--shots` with Read: the top of the page, then one per section and one per tab, each
  at full height. You are checking what the script cannot: a diagram with so many lines it cannot be
  followed, a label sitting on a crossing, a section that reads as a wall of text. After a fix, append
  `--sections process states` with the changed section ids to recapture only those sections. The build prints what the screenshots do not cover.
- A crowded diagram is fixed in the data: see "Keeping diagrams readable" below. Two rebuilds for
  layout is normal, six means the diagram has too much on it.
- If the output says the render check was skipped because Chrome is missing, say so in the report.

### 5. Independent audit and cold read

Follow [references/audit.md](references/audit.md). Audit every slice against the code. In parallel,
give a fresh reader only the preview HTML. Ask them who uses the product, how the main flow and its
failure work, who can act, what runs automatically, how the main state changes, and where to change
one behaviour. Ask for conflicting answers across sections, especially at a boundary or in the quiz.
This checks comprehension. Screenshots check layout.

Collect both sets of feedback before editing. Check the reader's objections against code. Fix errors
together, then recheck changed or failed units only. One cold read is enough. If the source changes,
refresh the survey. Without independent readers, reread the summaries yourself and report an unaudited
draft. Never record self-review as independent.

### 6. Report

Build with `--final` in scratch. Only after success, copy the HTML to the step 1 destination. Keep
an existing page intact on failure. If independent review is unavailable, identify the draft as unaudited.
Report the path, counts, inferred items among items marked with evidence or inference, audit results,
fixes, pitfalls, unknowns and anything unverified. Keep scratch files outside the repo. Do not commit.

## Writing the content

- Section `lead` and `key` are one sentence each. `key` is what a reader who skims only the highlighted
  bars should still walk away with.
- No parentheses in labels, titles, names or points, and almost none in descriptions. An aside in
  parentheses is a second sentence squeezed into the first: write it as its own short sentence, put it
  in the drawer text, or cut it. Write a role as 게스트, not 게스트 (GUEST); the page shows the id beside
  it. For a unit or a code value, keep the one form the reader needs ("15분", not "15분 (900초)"), or
  put the code in backticks after the plain word ("공개 `A` 숙소"). Do not glue the aside on with a
  filler word such as 곧 or 즉. The build counts them everywhere text is shown and warns.
- The page shows headlines and opens the rest on click: takeaway titles, pitfall titles with their
  impact, one-line API rows, the matrix's ✓ △ ✕. Write each headline so it stands alone; the body,
  conditions and evidence are one click away and lose nothing.
- `points` are what the reader should see in the picture, in under 30 Korean characters each, as fragments
  rather than sentences ("브라우저는 API만 호출", "승인 단계는 Enrollment 수치뿐"). Two or three per section.
  They add to the `key` sentence; do not repeat it.
- `process` charts the business rules: one chart per flow that has a decision or a hand-off in it (who
  saves it, does it wait for approval, what a background job decides). Write boxes as short actions and
  decisions as questions, and label every branch. The reader should be able to answer "what happens if"
  from the picture alone. Each cross-cutting mechanism gets one too, with the same `id` as in
  `coverage.found.mechanisms`: for validation, the layers in order and what a failure becomes. When
  routes go through the mechanism differently, such as a save refused with 422 against a preview that
  answers 200 with the violations, trace each route as its own child chart (`parent`) and say the
  difference in `points`. Never join two entries under an invented start box: the reader takes one path
  for the other, and a failure of one lands on the other's path.
- A failure branches from the box for the step that raises it, and boxes follow the order the code runs.
  A pipe on a route parameter runs before the handler, so its 422 comes before any check written inside
  the handler. A decision's edges answer its question; a yes/no box with a third edge is a failure from
  another step drawn in the wrong place, and the build fails it. Checks the framework runs side by side
  (Nest resolves each route parameter's pipes with `Promise.all`) have no order between them: draw them
  as one box. Draw distinct application outcomes. Keep shared error handling in one place. Include
  a dependency failure when it changes a decision or leaves a different state. A defensive branch that only fires when something
  impossible happened, such as re-reading in the same transaction a row the step just wrote, is one
  sentence in the box's `desc`, the same way in every chart.
- Trace every chart from where execution starts, never from the service method you read first. For an
  HTTP request that is the route: everything registered globally or on the route runs before the
  handler (middleware, guards, pipes and body validation), and the error handlers decide the status a
  failure gets. Write the trace down as `entry` (the route, job or consumer), `via` (the charts that
  already draw the shared layers, such as `gate` and `validation`) and `exits` (every result the path
  can end in, including each `throw` and early return in the helpers the service calls, such as a 404
  for a missing row). The build fails when an exit is not drawn here or in a `via` chart. A chart that
  shows only 200, 403 and 409 for a save that also answers 401, 404 and 422 tells the reader something
  false.
- Connect the charts that belong together, so the reader moves through one flow instead of a flat row
  of tabs. A split or a follow-up request names its `parent`. A box whose work another chart explains
  points at it with `see`, such as the save's "Case Trail 기록" box at the case trail chart. A mechanism
  that runs inside a flow without one box of its own goes in the flow's `uses`. Most charts stand
  alone; link only what the code connects.
- Past 6 top-level charts, or 6 state machines, the page lists them in a side column that stays in
  view. Give each a `group` naming its business area (인증, 케이스, 보고 전송), with the same names in
  `process` and `states`, so a reader finds a chart by its topic instead of reading the whole column.
- Say what the code does on the path you traced, and no more. When several endpoints share a chart, say
  which boxes run only for some of them. Write "항상" or "만" only after reading every branch. A number
  read from configuration is a default: "기본 5회, `MAX_LOGIN_ATTEMPTS`로 바뀐다". A second request the
  client sends later, such as choosing an organisation after login, is its own entry, not a box at the
  end of the first chart. Copy code values verbatim (`APPROVAL_APPROVED`, not "APPROVED"), and check
  every example payload against the DTO or schema it would be bound to. A label that stands for a group
  of routes names every action in it: "조회와 수정" over a controller that also creates and deletes is
  wrong. A timing read from code keeps its qualifiers: "60초 + 0~10초 jitter", not "60초 주기".
  A running example's values never go inside code: "`transmit(batch.id)`, 예시의 배치 678", not
  "`transmit(678)`". A Swagger `summary` or an entity's JSDoc is a comment like any other: an API row
  or a table description copied from one ("미래 계약 활성화", "연구당 1건") says what the author meant,
  so check it against the service and the schema before writing it as fact. What a system outside
  the repo does (a Lambda, a partner's server) is `inferred` unless code in the repo shows it.
- Cite the line that does the thing: the `throw`, the assignment, the call. A function header or a
  range that holds only part of the claim sends the reader to the wrong place, and an auditor counts it
  as unsupported.
- The mistakes a full audit finds most, and what prevents each:
  - **Look-alike errors.** Before writing any status code or error result, list the kinds of error the
    project raises and the handler that turns each into a response, by what is imported, not by name: a
    framework's "bad request" and the project's own can be different types answered differently. Write
    that table once in the survey and read every status from it.
  - **Settings that override.** Read how the permission check reads its settings before writing who may
    do what. When a setting on one action replaces the setting on its group, an action marked "admins only"
    inside a group marked "members" is admins only. Different requirements on one action usually all have
    to pass.
  - **Layers from a neighbour.** Put a chart in `via` or `uses` only when that layer runs on that very
    route, job or command, or globally. Never add one because the one next to it has it.
  - **Environment limits.** Behaviour that exists only on one stage or flag says so wherever it appears.
  - **Edits by script.** A script that rewrites many units at once (merging edges, adding a `via`,
    replacing a word) makes claims nobody read. Change claims by reading the code for each; the ledger
    sends every edited unit back to the audit anyway.
- `roles.gate` is the permission check as a flowchart, in the order the code runs it, ending in the
  status code a refused request gets. Read the guards, middleware and service checks to get the order.
- A flow is a sequence diagram the reader takes in without clicking, so the arrow labels tell the
  story: plain verbs, the surprising part said in the label itself ("대기 상태로 저장"), the HTTP
  method and path in `detail`. Mark answers with `reply: true`. Let people be participants (a `roles` id) when a
  hand-off between roles is the point. Pick up to 6 distinct examples. One is enough for a single mechanism.
  Consider writes, login, background jobs and webhooks. Trace the participants, order and data
  for that case. Keep other outcomes in `process`. Put an example payload on the steps where data changes shape.
- State machines come from any field whose value changes over time, whether or not it is an enum or has
  status in its name, plus the code that changes it. Record who triggers each transition: a role, a
  webhook, a scheduled job. A yes or no flag that is only ever set once is a column description, not a
  state machine. Find every writer of the field in every app before drawing (survey.md says how). An
  enum value that no code assigns is not a state: name it as unused in the desc of the nearest state.
- Quiz questions check that the reader understood the domain, not the code. Ask what happens to the
  business, who may do what, what a person sees, in the words a planner or an operator would use: no
  table, column, class, enum value, HTTP status, URL or flag in the question or the choices. "ST가 등록
  지표 숫자를 고쳤다. 바로 일어나는 일은?" with "PM이 승인할 때까지 숫자는 그대로다" is right; the same choice as
  "ChangeRequest가 PENDING으로 생긴다" is not. Glossary terms are fine, since the page explains them. Test the
  `takeaways`, the `key` sentences, the flows, roles, states and pitfalls, with wrong choices that a
  half-informed reader would actually pick. Give all assumptions needed for exactly one correct choice.
  Try changing an unstated input. If that changes the answer, state it or replace the question. The
  explanation must preserve the same conditions. Refer to choices by their meaning, since display order
  varies. Stop once the distinct decisions are covered, at most 20.
- Reuse one running example across flows, samples and the story, with the same ids and values. A reader
  who meets reservation r-1001 cancelled in one tab and paid out in another stops trusting the page.
- Something the fixed sections cannot hold, such as a pricing formula or a timeline of scheduled jobs,
  goes in `extra` as your own HTML or inline SVG.

### Projects without a web UI or roles

Use `skip` for sections that do not apply. Size the quiz, glossary and code tasks to what a reader needs.

- `screens` is the surface a person touches. For a CLI it is the command tree: set `title`, `unit` (the
  word for the counter at the top, such as "명령") and `frame: "terminal"`, give each command its
  invocation as `path` and its arguments, options and effect as `blocks`. Mark a node that only groups
  others with `group: true`. List each invocation in `coverage.found.screens`.
- `api` is what other programs call: HTTP routes, a library's public functions. A CLI with no such
  surface skips it; do not list the same commands twice.
- `roles` with no login or permission checks is `{"skip": "..."}`. The page then drops its role filters
  and columns. What runs without a person (cron, schedulers) is not a role: show it as a system node
  and a flow.
- `system` nodes are things that run or store. For a single-process tool, the modules a request passes
  through are fair nodes, and so are the people or schedulers that start it.

### Keeping diagrams readable

Lines never pass behind a box, so a busy map shows up as many parallel lines instead. To keep it calm:

- At most 4 nodes in a lane and 12 on the map. Fold small parts into one node and describe them in its
  `desc`; put anything a newcomer rarely touches there.
- Place lanes so every edge goes to a neighbouring lane, beside or below. An edge that skips a lane is
  routed around it, and several of them bunch into one corridor. A single row works for a pipeline;
  for a hub such as one back end with stores, outside services and background workers around it, set
  `system.grid` so lanes sit on two rows (see schema.md). The build warns when three or more edges skip
  a lane in a single row.
- Position follows list order: nodes top to bottom within a lane, tables left to right then down, states
  top to bottom within a column. When two lines cross, listing connected items at the same height is
  the fix. If that takes more than a try or two, the diagram is too full.
- Label an edge only when the label says something the two box names do not. The drawer lists every
  connection with its label anyway.
- Triggers and edge labels are short: about 7 Korean characters or 14 Latin ones fit between two boxes.
  Put the rest in `note` or `detail`.
- The data model has no such pressure to split: under about 8 tables, one cluster showing every
  relation is better than several clusters of two.

## What this skill does not do

It does not start servers or take screenshots of the running product; screens are shown as layout
previews read from the code. It does run cheap commands in a temporary copy to check the run
instructions and to reproduce a pitfall (see survey.md). It does not edit the repo beyond writing the
one HTML file.
