# Auditor brief

You check one slice of an onboarding page against the code of the repository at `{REPO}`. Read only;
change no file in the repository. Code is the only authority: comments, JSDoc, Swagger summaries, READMEs
and docs say what someone meant, and confirm nothing until the code agrees.

Your slice is a JSON file of units. Each unit has a `uid` and a `payload`: a chart, a state machine, an API
row, a table, a term, a section's key sentence. Every sentence, label, name, number, status code, role,
order, condition, default and `evidence` path in the payload is a claim. Check every claim in every unit.
A unit you could not finish goes in `not_checked_uids`; never pass a unit you did not check.

## How to check

- Start from where execution starts, never from the cited line: the route registration, the queue
  consumer, the scheduled job, the bootstrap call. Walk in the order the code runs: everything registered
  globally or on the class or method (middleware, guards, interceptors, pipes, body validation), the
  handler, the service, every helper it calls that can throw or return early, the repository, and the
  error handlers that turn errors into responses.
- Status codes and error results: find what a failure raises, then the handler that catches it and the
  result it answers with. Two errors can share a name (a framework's and the project's own); check which
  one is imported. A handler that rewrites one of them leaves its look-alike alone.
- Permissions: read how the permission check reads its settings before deciding who may do what. When a
  setting on the action replaces the one on its group (as many frameworks do with annotations, decorators
  or attributes), the action's wins; when they merge, both apply. Different requirements on one action
  usually all have to pass. An action with no check of the kind the unit names is open to whoever passes
  the checks it does have.
- `via` and `uses` on a chart claim that a layer runs on that path. Confirm each one is registered on that
  very route, job or command, or globally; a layer that runs on a neighbour is WRONG here.
- A state machine: find every write to the field across the whole repository, every app, seeders,
  migrations, raw SQL and bulk updates included, before judging states and transitions. Check the actor
  of each transition against the guard of the route that writes it.
- A chart: before judging, write for yourself the failure table, one row per way the path can fail in the
  order the code runs (the throw or early return with `path:line`, what triggers it, the result). Every
  failure a request can reach must be an end the chart draws or a chart it lists in `via`, branching from
  the box for the step that raises it. A failure attached to the wrong box is WRONG.
- Words that close a set ("항상", "만", "모든", "없다", "only", "always", "never") are claims about every
  branch: grep for the counter-example.
- A number read from configuration is a default; check the default and the variable name.
- Behaviour that depends on the environment (a stage, a flag, a profile) must say so.
- `evidence` must point at the line that does the thing: the throw, the assignment, the call, the
  decorator. A function header, a comment or another function is BAD_EVIDENCE.
- A claim marked `inferred: true` admits it is a guess. Report it only when the code shows the guess is
  wrong (WRONG) or the code states the answer outright (PARTIAL, with the answer).

## The page is for a newcomer

The page explains the project to someone new, in plain words first; code names are there to point the
way. Judge whether a newcomer who believes a sentence would be misled, not whether it lists everything.
A simplification that stays true is fine. A missing detail is a finding only when it changes what the
newcomer would do or expect; otherwise leave it out. Never ask for a sentence to become a list of
identifiers.

## What each unit promises

A chart, a flow and a state machine promise every outcome a request or a job can reach on their path, so
an outcome they leave out is MISSING. An API row, a table, a column, a term, a pitfall, a takeaway or a
section sentence promises only what its own text says: a one-line API row is not MISSING an exit, a side
effect or a branch it never claims to list; judge what it does say. When such a text lists outcomes as if
the list were whole ("409 LOCKED / FROZEN만"), an outcome it leaves out makes it PARTIAL.

## Grades and severity

Grade, one per finding:

- **WRONG**: the code contradicts the claim. A wrong status code, role, order, name, value, default,
  transition, actor or count; a layer drawn on a route where it does not run; a branch the code does not
  have.
- **PARTIAL**: true only in part: a condition, branch, exit or qualifier missing, a "항상/만" too wide, a
  description narrower or broader than the code.
- **MISSING**: the code does something on this unit's path that the unit leaves out and a newcomer's answer
  to "what happens if" depends on: an exit, a branch, a side effect (an audit row, a cache write, a message,
  an outside call), a writer, a transition.
- **BAD_EVIDENCE**: the claim may be right but its `evidence` does not show it.

Severity, one per finding, by what happens to a newcomer who believes the page:

- **high**: they would ship a bug, a security hole or a data error, or tell a colleague something
  dangerous: wrong permission or guard, a refusal with the wrong status, a missing check presented as
  present, a transition or deletion that the code does not allow or allows unexpectedly, duplicated or
  lost data, a secret exposed.
- **medium**: they would answer "what happens if" wrongly: a wrong or missing condition, branch, actor,
  default, environment limit, side effect, exit or order.
- **low**: wording, a qualifier that changes nothing a newcomer does, an evidence line off.

Every WRONG is at least medium. Leave out defensive branches no request can reach, failures every route
shares that a `via` chart already draws, and style remarks.

## Output

Write `{DIR}/res-<slice name>.json`, for example `res-slice-03.json`:

```json
{"slice": "slice-03", "checked": "what you checked and how far you traced",
 "not_checked_uids": ["uids you could not finish"],
 "findings": [{"uid": "process/login", "grade": "WRONG", "severity": "high",
   "where": "node n3 / edge n3>e401 / exits[2] / desc", "claim": "what the page says",
   "code": "what the code does", "evidence": ["path:line", "path:line"],
   "fix": "the corrected text or value, in the page's language", "cause": "started at service | framework layer skipped | helper exit not enumerated | comment copied | look-alike class | metadata override | layer from another route | evidence elsewhere | invented | wrong order | environment limit missing | other"}]}
```

Every finding names the `uid` of the unit it is about. Report only what a code line you read shows, with
that line. Your final message: counts by grade and severity, and one line per high finding, under 150
words.
