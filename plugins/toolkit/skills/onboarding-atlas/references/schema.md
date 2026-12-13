# atlas.json schema

One JSON object. `assets/example.atlas.json` is a complete small example. Keys are fixed English; every
value the reader sees is written in the reader's language.

Shape at a glance: `meta` and `coverage` are objects. `takeaways`, `unknowns` and `extra` are arrays at
the top level. Every other section is an object: purpose, system, screens, roles, data, codemap and
runbook hold named fields, and process, flows, states, api, pitfalls, glossary and quiz hold their list
under `items`.

The page shows one section at a time; the side menu switches between them, grouped from the big picture
down: 큰 그림 (takeaways, purpose, system), 사람과 업무 (roles, screens, process, states), 데이터와 코드
(flows, data, api, codemap, runbook), 정리 (pitfalls, glossary, quiz, unknowns). Evidence paths and
payloads are folded behind a "근거 코드" toggle, so the surface is bullets and pictures.

Fields marked **required** fail the build when missing. Everything else is optional.

Contents: [shared fields](#shared-fields) · [meta, takeaways, coverage](#meta-takeaways-coverage) ·
[purpose](#purpose) · [system](#system) · [process](#process) · [flows](#flows) · [screens](#screens) · [roles](#roles) ·
[data](#data) · [states](#states) · [api](#api) · [pitfalls](#pitfalls) · [codemap](#codemap) · [runbook](#runbook) ·
[glossary, quiz, unknowns](#glossary-quiz-unknowns) · [extra](#extra) · [limits](#limits)

## Shared fields

| Field | Where | Meaning |
|---|---|---|
| `evidence` | takeaways, nodes, flow steps, process items, `roles.gate`, flowchart boxes (optional), screens, role actions, tables, transitions, api items, pitfalls, deploy stages; optional on columns | List of repo-relative paths: `path`, `path:12` or `path:12-30`. The build fails if the path or line does not exist. |
| `inferred` | the same items, plus columns, `purpose` itself, users, story panels, takeaways, relations, env vars, glossary terms | `true` when it is a guess. Dashed outline and a guess badge. Use `evidence` or `inferred` for required claims. Pitfalls always require evidence. Both together means a guess that points at the code it rests on, and it counts as a guess. Where a field has no `inferred` (roles, states, a screen's parent), say "추정" in its text. |
| `key` on an item | nodes, screens, tables, columns, files | `true` highlights it as must-know. About one item in five per list. |
| `key` on a section | section object | One sentence, shown under the title with a thin rule beside it. **Required** for purpose, system, flows, screens, roles, data, states, codemap, runbook. Optional on the others. |
| `points` | any section object, process items, `roles.gate` | 2 to 3 short bullets shown under the title, before the picture: what the reader sees in it, in plain words, about 15 to 30 Korean characters each (1 to 4 allowed). They add facts the `key` sentence does not, rather than restating it. The build warns when a section has none. |
| `lead`, `title` | any section object | Optional one sentence shown small under the picture, and a title override. Use `lead` for a legend the picture needs ("실선은 항상 쓰는 경로, 점선은 설정했을 때만"). Leave out click instructions, which the page prints itself, and anything about where things sit on the page. |
| `unit` | `screens`, `api` | The noun for the counter at the top of the page when the default ("화면", "API") is wrong, such as "명령". |
| `skip` | section object | `{"skip": "why this project has none"}` replaces a section that does not apply. |
| `**text**` and `` `text` `` | any prose field: descriptions, details, notes, examples, questions, choices | Highlighted phrase, and inline code. One or two highlights per paragraph. Write flags and identifiers in backticks so they do not break across lines. Neither mark counts toward length limits. Labels, titles of nodes and triggers are plain text. No other markup is rendered. |

The sections purpose, system, process, flows, screens, roles, data, states, api, pitfalls, codemap, runbook,
glossary and quiz must each be present, as content or as `skip`.

## meta, takeaways, coverage

```json
"meta": {"project": "", "oneLiner": "what it does for whom, under 90 chars", "lang": "ko",
         "repo": "", "commit": "", "generatedAt": "YYYY-MM-DD", "stack": ["", ""]},
"takeaways": [{"title": "", "body": "", "section": "states"}],
"coverage": {"found": {"tables": ["loans", "typeorm_migrations"], "endpoints": ["POST /loans"],
                       "screens": ["/loans"], "roles": ["EMPLOYEE"], "stateMachines": ["loans.status"],
                       "mechanisms": ["validation", "error-mapping"]},
             "how": "what you searched to collect each list",
             "omitted": [{"kind": "tables", "what": "typeorm_migrations", "why": "framework bookkeeping"}]}
```

`project` and `oneLiner` are **required**. `lang` is `ko` or `en` and sets the fixed interface text.
`repo` is the repo's name or remote, `commit` the short hash the survey read; both are shown small under
the title. `takeaways` holds 3 to 7 items (**required**); `section` is the id of the section, or `extra`
item, that explains it. The page shows each takeaway as a card with only its `title`; `body` opens in a
drawer. So the title states the fact on its own ("관리자 API는 지금 아무나 부를 수 있다").

Collect `coverage.found` from the repository **before writing the page**. Record each search in
`coverage.how`. The final build requires all six lists. Use `[]` for an empty category.

| List | Identity |
| --- | --- |
| `tables` | Table `name` |
| `endpoints` | `method` and full `path` joined by a space, including any global prefix |
| `screens` | Screen path or CLI invocation, falling back to `id` if pathless. Exclude grouping nodes. |
| `roles` | Role `id` |
| `stateMachines` | Field `entity`, falling back to the machine `id` |
| `mechanisms` | The chart or panel `id` |

For identical routes on different servers, set `server` on each API or screen row and prefix its
identity with that name and a space, for example `admin GET /users`. Each surveyed identity must occur
exactly once, either on the page or in `omitted` with the exact `what` and a reason. Adding an item
requires checking the survey too. A draft can still open legacy counts. The comparison cannot detect
an omission from both the survey and the page.

`audit` includes the source fingerprint and is written by `scripts/audit.py tally`, not by hand (references/audit.md): `by`, `rounds` (one
line per round: units, findings by grade and severity, blocking, rejected, passed) and `ledger` (each unit's
hash when it passed). The page shows the rounds at the end with `how`. `build.py --final` refuses to write
the page while a unit's current hash is not in the ledger; without `--final` it warns.

`mechanisms` (**required**, may be `[]`) is a list of ids, not a count: the cross-cutting mechanisms the
survey found, such as `validation`, `error-mapping`, `audit`, `transactions`, `caching`, `i18n`,
`file-storage`, `idempotency`, `rate-limit`, `feature-flags`, `tenant-scope`. Each id needs a `process`
item or an `extra` item with the same `id` that explains how it works: where a request enters it, the
order of its steps, what a pass and a failure return, how paths differ, and where its rules live. A
`process` item is the better home, since its boxes carry evidence. An `extra` item used this way needs
`evidence` too. Naming the mechanism in an API row, a table or a system node does not count. To skip
one, add an omitted entry with `kind: "mechanisms"` and its id as `what`.

## purpose

```json
{"key": "", "problem": "2 to 4 sentences: the situation before, and what the product changes",
 "users": [{"name": "", "goal": ""}],
 "story": [{"who": "a named person or system", "does": "", "result": ""}]}
```

`story` is 3 to 5 panels that follow one example from start to finish. If the business reason is not in
the repo, write the most likely one, set `"inferred": true` on `purpose`, and add the open question to
`unknowns`.

## system

```json
{"key": "", "lanes": ["사용자", "프론트", "백엔드", "데이터", "외부"],
 "nodes": [{"id": "api", "lane": "백엔드", "label": "API 서버", "tech": "NestJS", "desc": "", "key": true, "evidence": []}],
 "edges": [{"from": "web", "to": "api", "label": "REST"}]}
```

A node is something that runs or stores: an app, a worker, a database, a queue, an outside service, and
the person or scheduler that starts things. Background jobs are nodes. `id`, `lane` and `desc` are
**required**; `desc` appears in the drawer when the node is clicked, so it can run to a few sentences.
Nodes appear top to bottom in the order listed; the page routes lines around boxes, so order affects
tidiness, not correctness. An edge may carry `inferred: true` and is then drawn dashed. Each line takes
the colour of the node it leaves, so no edge field sets a colour.

`grid` is optional and places the lanes in two dimensions: a list of rows, each a list of lane names or
`null` for an empty cell, with every lane exactly once. Without it the lanes form one row left to right.
Use it when lines would skip over lanes, which is common when a back end is the hub: a background lane
that reads the database and is woken by an outside service sits under them, not in a row of its own.

```json
"grid": [["사람", "앱 서버", "저장소"], [null, "외부", "백그라운드"]]
```

## process

Business flowcharts: what happens to a piece of work, with the decisions that send it different ways.
This is the picture of the rules (who saves it, does it need approval, what when it fails); `flows` is
the picture of which component talks to which.

```json
{"key": "", "points": ["", ""], "items": [{"id": "", "title": "대출 신청", "example": "", "dir": "LR",
  "evidence": ["path:12"],
  "entry": {"kind": "http", "at": "POST /loans", "evidence": ["src/loan/loan.controller.ts:14"]},
  "via": ["gate"], "uses": ["transactions"],
  "exits": [{"result": "401", "where": "JWT 가드", "evidence": ["src/auth/jwt.guard.ts:20"]},
            {"result": "409", "where": "잠금 실패", "evidence": ["src/loan/loan.service.ts:22"]},
            {"result": "대출 중", "where": "저장 후 201", "evidence": ["src/loan/loan.service.ts:41"]}],
  "nodes": [{"id": "start", "kind": "start", "label": "대출 버튼", "actor": "직원"},
            {"id": "lock", "kind": "decision", "label": "잠금 잡힘?", "desc": "", "evidence": []},
            {"id": "save", "kind": "step", "label": "대출 기록 저장"},
            {"id": "done", "kind": "end", "tone": "ok", "label": "대출 중"},
            {"id": "busy", "kind": "end", "tone": "no", "label": "409"}],
  "edges": [{"from": "start", "to": "lock"}, {"from": "lock", "to": "save", "label": "예"},
            {"from": "lock", "to": "busy", "label": "아니오"}, {"from": "save", "to": "done"}]}]}
```

`title` and `evidence` (or `inferred`) on each item are **required**, and so are `id` and `label` on each
box. `kind` is `start`, `step` (default), `decision` or `end`; `tone: "ok"` or `"no"` colours an end green
or red. Label a decision as a question ending in "?" and label every edge out of it (예, 아니오, PM, ST).
`actor` shows small under the label. A box's `desc` and `evidence` appear in the drawer when it is
clicked. `dir` is `LR` (left to right, default) or `TD` (top down). Use `LR` for up to 6 steps along the
main path; past that the chart is wider than the page, so use `TD` (the build warns).

`entry`, `via` and `exits` are **required** on every item. They are the trace the chart is drawn from,
written down so the build can hold the picture to it:

- `entry`: where execution starts. `kind` is `http`, `job`, `queue`, `event`, `cli` or `internal` (a
  mechanism every request passes, such as a bootstrap pipe). `at` is the route with its method
  (`PATCH /cases/:id/narrative`) or the job's name and schedule. Its `evidence` points at the route
  decorator or registration, the consumer or the scheduler, not at the service. For `http` the build
  fails when the cited lines, give or take 3, do not carry that method.
- `via`: for `http`, **required**: the ids of the charts that draw what runs before the first box,
  `"gate"` for `roles.gate` and mechanism ids such as `"validation"`. `[]` says nothing runs first,
  such as a public route with no body. The page shows them above the chart with their refusals
  ("먼저: 요청 권한 검사 401, 403"), and a click opens them.
- `exits`: every result the traced path can end in, `{result, where, evidence}`: each status code, each
  final state. Include the layers before the first box and each `throw` or early return in the helpers
  the service calls. The build fails when a `result` appears in no end box of this chart or of a `via`
  chart, and warns when an end box matches no exit. Write `result` as the short text the end box
  contains, such as `"404"` or `"대기"`.

Related charts are shown together. The picker holds only charts without a `parent`, in two kinds:
business flows, and the mechanisms named in `coverage.found.mechanisms`. Up to 6 such charts it is a tab
row per kind; past 6 it is a side column that stays in view while the chart scrolls, with each kind
headed and split by `group`. Picking one
opens its family underneath: its own charts, the charts it passes first, and the charts it uses inside,
and a pick there swaps the chart in place, with a path back. Four fields build the family:

- `parent`: the id of the chart this one continues, such as the exception path split off a long chart
  or a follow-up request that only happens after it (`"approve-ex"` has `"parent": "approve"`). It leaves
  the top row and sits under its parent.
- `via`: the charts that run before the first box, as above.
- `uses`: the charts that run inside this flow, such as transactions, the audit trail or a cache the
  save goes through. List them when no single box is the place they happen.
- `see` on a box: the chart that details this box (`{"id": "trail", "label": "Case Trail 기록", "see":
  "case-trail"}`). The box gets a mark, and its drawer a link that opens that chart in place. Prefer
  `see` over `uses` when one box is where it happens.
- `group` on a top-level chart: the business area it belongs to, such as 인증, 케이스, 보고 전송 for
  flows or 요청 처리, 데이터 쓰기 for mechanisms. In the side column a kind lists its charts under these
  headings; in the tab row it replaces the kind's label. Past 6 top-level charts the build warns on each
  one without it. Use the same area names across `process` and `states`, 2 to 6 charts per group.

A mechanism chart shows the flows that link to it. The build fails on a link to a chart that does not
exist and warns when no flow links to a mechanism.

When a shortcut rejoins the main path (an admin skipping a check), the join box is placed after the
longest way in, so the shortcut arrow runs forward. A second point where access is checked (web
middleware besides the API guard) is its own `process` item.

Boxes are placed by distance from the start: a column per step in `LR`, a row per step in `TD`. Across
the flow, the build gives each box a lane: the lane of the box it comes from, through its first edge in.
Boxes that lead on claim lanes before end boxes, and a box's first edge out before its later ones, so
**write each box's main edge first among its edges**: that edge runs straight and the later ones branch
to the side, each branch keeping its own lane. The page draws the positions the build computed, and the
build fails a `TD` chart wider than 6 lanes.

Each line takes the colour of the box it leaves, and hovering a box leaves only its own lines lit, as
on the system map. Edges carry no colour field.

A decision's edges answer its question. A yes/no question has exactly two, and the build fails one with
a third. A third outcome is usually a failure another step raises, and it branches from the box for that
step, in the order the code runs: `ParseIntPipe` on a route parameter fails before any check inside the
handler, so it gets its own box ahead of them. When a step really has more outcomes, ask a question they
all answer ("조회 결과?": 있음, 없음, Valkey 오류). Two edges between the same pair of boxes are one line
on the page; write one edge whose label names both cases.

One chart traces one entry. Two routes that share a mechanism but run different steps, such as a save
that the global pipe validates and a preview that checks the body inside its handler, are two charts:
the mechanism's own chart for the shared part, and a child chart (`parent`) per route. Comparing them is
the job of `points` and the text, not of one chart with an invented start box.

Make one item per business flow that has a rule in it: an approval, a hand-off between roles, a
background job that changes data, a pipeline every request passes. Keep a chart under about 12 boxes;
split main and exception paths beyond that. The build warns past 14 and fails past 20.

## flows

```json
{"key": "", "items": [{"id": "", "title": "", "example": "who does what, with concrete values",
  "steps": [{"from": "EMPLOYEE", "to": "web", "label": "대출 버튼 클릭", "detail": "", "evidence": []},
            {"from": "web", "to": "api", "label": "대출 신청 (책 번호만)", "detail": "`POST /loans` ...", "payload": {"bookId": 42}, "evidence": []},
            {"from": "api", "to": "web", "label": "대출 정보와 반납일", "reply": true, "detail": "", "evidence": []}]}]}
```

`example` and each step's `detail` are **required**. `from` and `to` are participants: a system node id,
or a `roles` id. When the system map already has a node for the person, use that node. Use `roles` ids
when the flow passes work between roles (a staff member saves, a manager approves later): a role may
start a step without an earlier step reaching it, and it does not appear on the folded map. A step
inside one participant uses the same id for both. `reply: true` draws the step as a dashed return
arrow; put it on answers that carry something the next step uses, not on every write. `payload` is an
object or a string.

Every flow is drawn as a sequence diagram, all flows stacked on one screen, so the reader reads a flow
without clicking. A step's `detail`, payload and evidence open in a drawer when the arrow is clicked,
and an animated player on the system map is folded under each diagram. So the arrow label alone has to
carry the step: write what happens in plain words, with the surprising part said in the label itself and
no parentheses ("검색 조건 없이 전부 조회", "대기 상태로 저장"). The method and path go in `detail`;
the build warns on a label that starts with an HTTP method.

Pick up to 6 flows, one example per distinct mechanism. Consider login and token refresh, a write that
waits for another role, a background job, a webhook, a signed download. A plain list or detail read is
an api row, not a flow. The build warns past 6.

## screens

```json
{"key": "", "items": [{"id": "", "parent": "id of the screen it is reached from", "label": "", "path": "/books/[id]",
  "roles": ["LIBRARIAN"], "desc": "", "blocks": ["검색창", "책 카드 목록"], "evidence": []}]}
```

`desc` is **required**. Set `public: true` for a confirmed public screen. Otherwise list allowed roles. Missing access information is unknown. `blocks` are the parts of the screen from
top to bottom, usually 3 to 6; they become the layout preview.

A node that only groups others (a menu, the program name, a subcommand group) takes `"group": true`:
it needs only `id` and `label`, and is left out of the screen count. When the reader picks a role, the page hides every
screen that role cannot open and every group left with nothing under it, so set `roles` on each screen
rather than only on its group.

For a CLI, add `"title": "명령어 구조", "unit": "명령", "frame": "terminal"` to the section. Each command
is an item: `path` is the invocation (`ledger import PATHS... [--bank kb]`), and `blocks` are short
lines, one each for an argument, an option, what it prints, what it changes, as many as it has.

## roles

```json
{"key": "", "gate": {"title": "", "dir": "TD", "evidence": [], "nodes": [], "edges": []},
 "roles": [{"id": "ADMIN", "label": "관리자", "desc": ""}],
 "actions": [{"group": "예약", "label": "예약 취소", "allow": {"ADMIN": true, "GUEST": "체크인 24시간 전까지"}, "evidence": []}]}
```

`gate` is optional but expected: the flowchart one request passes through before it is handled, in the
same shape as a `process` item (`dir: "TD"` reads best). Logged in? May this user see this record? Is it
a write, and may this role write? Each "no" ends in the code the client gets (401, 403, 404). Those
questions are examples: draw **the checks this code actually runs, in the order it runs them**, and
nothing it does not. A repo with no login code has no "logged in?" box; a guard that lets a route
through when it has no role annotation gets that branch. Put `evidence` on the item. The page shows it above the matrix,
so the reader gets the rule as a picture first and the per-action detail second.

In `allow`, `true` grants access, `false` denies access, and a string states a condition. Missing values appear as unknown. The matrix shows a condition as △, with the text on hover and in the row's drawer. Conditions are where the real rules are, so look for them in guards and services. An action
may carry a `note`, shown with the evidence when the row is clicked. Record effective access. Document differences from intended policy in `pitfalls`.

## data

```json
{"key": "", "clusters": [{"id": "", "label": "", "desc": "",
  "tables": [{"name": "loans", "label": "대출 기록", "desc": "", "key": true, "evidence": [],
    "columns": [{"name": "book_id", "type": "bigint", "pk": false, "fk": "books.id", "desc": "", "inferred": false, "key": false}],
    "sample": {"id": 1, "book_id": 42}}]}],
 "relations": [{"from": "loans", "to": "books", "kind": "N:1", "label": "plain sentence"}]}
```

The diagram is a concept model: each table is a box with its plain name and table name, and lines show
relations with their `kind`. Columns are not drawn; a click opens every column with its meaning and a
sample row. So the relations carry the picture: make sure every real link between tables is in
`relations`.

With up to about 8 tables, use one cluster so every relation is visible at once. Beyond that, group by
topic, up to about 7 tables each: the reader sees the clusters, then one cluster's tables with relation
lines, then one table's columns. `relations` may cross clusters; the page draws one dashed box per other cluster, shows the lines to it when a box is hovered, and jumps there on click. Lines are coloured by the table they leave, and only a `kind` other than N:1 is written on the line, so give relations `from` the many side.

**Required**: a `desc` on every cluster, table and column, a plain-language `label` on every table, and
`kind` on every relation. Add a realistic `sample` row where you can; JSON `null` is shown as NULL.
Tables are placed left to right, then down, in the order listed, so list related tables next to each
other. The card shows the first few words of each column's `desc`; the full text is in the drawer. A
column may carry its own `evidence`. A relation with no foreign key in the schema but a join in
code is confirmed. A lookup by the id, such as `findOneBy({ reservation_id })`, counts as a join. Give it `evidence` pointing at the join and say "FK 없음" in its `label`. Only a
relation you deduced from names or copied values, with no code joining them, takes `"inferred": true`
and is drawn dashed.

## states

```json
{"key": "", "items": [{"id": "", "entity": "loans.status", "title": "", "initial": "REQUESTED",
  "states": [{"id": "REQUESTED", "label": "신청", "desc": "", "terminal": false}],
  "transitions": [{"from": "", "to": "", "trigger": "under 14 chars", "actor": "who or what", "note": "", "evidence": []}]}]}
```

One item per field whose value changes over time, whatever it is named. Past 6 machines the picker
becomes a side column; give each item a `group`, the business area it belongs to, with the same names
as in `process`, and the column lists the machines under those headings (the build warns on a missing
one). `initial`, each state's `desc`
and each transition's `trigger` are **required**. `trigger` is what happens, as a short noun phrase
("결제 승인", "15분 미결제"): the page shows it on the line and as a button reading "trigger → next
state". Keep it to about 7 Korean characters or 14 Latin ones; `note` holds the rest. States are placed
in columns by distance from `initial`, top to bottom in the order listed. When several machines exist,
write the section `key` about the main one.

Count as a machine a field that holds one of a fixed set of named values and that the code moves between
after the row is created. Counters, messages and timestamps that change alongside are columns. So is a
flag that is set once and never set back.

## api

```json
{"items": [{"method": "POST", "path": "/loans", "desc": "", "roles": ["LIBRARIAN"], "evidence": []}]}
```

All endpoints, including webhooks and admin routes, with the path as a client calls it (include a global
prefix). `desc` is **required**, one line. The page groups rows under the first path segment after the
prefix (`/api/v1/loans/:id` goes under `loans`); set `group` on an item to override it. For many nested routes, use stable resource names in `group`, such as `teams/members` for `/teams/:id/members`. Groups become tabs
with a count each; past 6 they become a side list, and groups sharing a first word (`tenants/users`,
`tenants/studies`) fold under that word. A reader uses the groups to see what exists, so name them by
what they cover, and when two servers share paths, set `server` on each row. The renderer adds it to the group. Evidence opens when
the path is clicked. Specify public access explicitly in `access`. Missing role and access information stays unknown. An endpoint guarded by something other than a role (a signature, an API
key) takes `"access": "HMAC 서명"`, shown in place of the roles. For a library, list the public functions, set `title`, and name the
first two columns with `"headers": ["종류", "함수"]`. A CLI's commands live in `screens`; skip `api`
unless something else is callable.

## pitfalls

```json
{"key": "", "items": [{"title": "", "what": "what the code does, and what one would expect instead",
  "impact": "what goes wrong for a user or a developer", "checked": "read", "key": false, "evidence": []}]}
```

`title`, `what` and evidence are **required**. `checked` is `reproduced` (you made it happen) or `read`
(you read it in the code). Both the check type and evidence are required. `inferred: true` is for one you are not
sure of. Keep `what` under 220 characters and `impact` under 160, list the most important first, and
mark the top two or three `key: true`. The page shows `title` and `impact`; `what` and the evidence open
when the card is clicked. So `impact` is one plain sentence about who gets hurt and how. If you looked and found none, skip the section and say what you
checked.

## codemap

```json
{"key": "", "tree": [{"path": "apps/api/src/loan", "role": "", "key": true}],
 "tasks": [{"want": "what the newcomer wants to change", "how": "", "open": ["path", "path"]}]}
```

`tree` covers the folders and files a newcomer will touch, about 8 to 20; every `path` must exist.
The page draws it as a tree: an entry inside another entry's folder hangs under it with only its own
name, and top-level entries that share a folder are grouped under that folder. List a folder before the
files in it you want to point out.
`tasks` are the first jobs a newcomer gets: add an endpoint, add a column, change a rule, add a screen.

## runbook

```json
{"key": "", "local": [{"cmd": "", "desc": "", "status": "unverified"}],
 "env": [{"name": "DATABASE_URL", "desc": "", "required": true}],
 "deploy": [{"stage": "", "desc": "", "evidence": []}]}
```

`status` is `ran` (the exact command succeeded and its outcome is in `note`), `failed` (you ran it and it did not; say why and the
workaround in `note`) or `unverified` (the default). A workaround command that is not in the README may
be listed too; say so in its `desc`. `note` folds under the step behind a 결과 toggle. Names only for
`env`, never values. `required` is `true`, or a short badge string for a condition or a doubt, such as
"메일 보낼 때만" or "읽는 코드 없음", at most 20 columns wide; the why goes in `desc`.

## glossary, quiz, unknowns

```json
"glossary": {"items": [{"term": "", "aka": "identifier or abbreviation", "meaning": "", "where": "table or file"}]},
"quiz": {"items": [{"q": "", "choices": ["", "", ""], "answer": 1, "why": "", "section": "flows"}]},
"unknowns": [{"q": "", "why": "what the code shows and does not show", "ask": "who would know"}]
```

Glossary: domain words, abbreviations in identifiers, internal names. The page links every term in the
rest of the atlas: the first mention of a `term` or `aka` in each prose block gets a dotted underline that
opens its meaning in a dialog, and inline code that is exactly a term or aka is linked the same way. Labels
in diagrams stay plain, so the terms in a box's label show as chips when its details open. So write a
term in prose with the same spelling as `term`, separate several names in `term` or `aka` with commas, and
leave out terms that are everyday words used in other senses on the page. Write 1 to 20 genuine quiz questions or skip the section with a reason. Each needs
`why`; `answer` is the index of the right choice. Questions and choices are about the domain and use no
code names: the build warns on backticks, snake_case, `a.b`, camelCase, ENUM_VALUES, HTTP 4xx and 5xx,
and URL paths, except a glossary term. `unknowns` is **required** and may be empty.

## extra

```json
"extra": [{"id": "pricing", "title": "", "lead": "", "key": "", "before": "glossary", "html": "<svg>...</svg>",
           "evidence": []}]
```

Your own HTML for something the fixed sections cannot hold. Use the page's CSS variables (`--ink`,
`--mute`, `--line`, `--soft`, `--panel`, `--accent`, `--key`, `--guess`) so it follows light and dark
themes. Classes you can reuse: `panel` (card), `sub` (small heading), `chip`, `b b-key` and `b b-guess`
(badges), `hint` (small muted note). Match the page: flat surfaces, 1px rules, the one accent color,
no shadows, gradients, emoji, icon tiles or big decorative numerals.

## Limits

The build warns past these. The answer is to split, never to drop.

| What | Limit | When over |
|---|---|---|
| nodes on the system map | 12, and 4 per lane | fold small parts into one node and list them in its `desc` |
| lanes | 6 (3 to 5 reads best) | merge neighbours |
| steps in one flow | 10 | split into two flows |
| flows | 6 | keep the ones with a distinct mechanism; move plain reads to `api` |
| boxes in one flowchart (`process` item, `gate`) | 14 (fails past 20) | split main path and exception path |
| lanes side by side in a `TD` flowchart | 6 (fails past it) | one chart per entry, or the exception path as a child chart |
| `points` per section | 4, each 70 columns wide (a Korean character counts 2) | keep the 2 or 3 that the picture needs |
| tables in one cluster | 7 | split the cluster |
| states in one machine | 9 | split main path and exception path |
| node label / edge label / trigger / step label | 26 / 14 / 14 / 34 columns wide at most (a Korean character counts 2) | shorten; detail goes in `desc`, `detail` or `note` |
| section `key` / `lead` | 140 / 160 chars at most | one sentence |
