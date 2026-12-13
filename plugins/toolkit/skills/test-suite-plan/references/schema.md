# plan.json

One file for all three stages. The plan stage writes everything down to `cases` with
`status: "planned"`, except for tests that already exist, which it registers as `written` with
their `path` and `test_name`. The write stage fills `path`, `test_name` and
`project.stacks[].commands`. The run stage fills `result`, `failure`, `runs`, `unmapped` and
`coverage`. Except for a level that could not start, `suite.py ingest` writes `result` from the runner's files, and
the results gate reads those files again and refuses a plan that disagrees with them.

```json
{
  "version": 1,
  "lang": "ko",
  "levels": ["unit", "integration", "e2e", "scenario"],
  "project": {"name": "library", "stacks": []},
  "survey": {"endpoint": {"count": 21, "how": "..."}},
  "inventory": [],
  "scenarios": [],
  "cases": [],
  "open_questions": [],
  "runs": [],
  "coverage": {}
}
```

`lang` is the language of plan.md and report.md, `ko` or `en`.
`levels` is a nonempty array of distinct test levels. See [scope.md](scope.md) for the order,
legacy plans and output paths. Each case, run, command and level-specific tool must belong to
the selection. A plan needs at least one live case. List a `survey` entry for each applicable
kind in the gate table, even if its count is zero. Omit kinds no selected level can prove.

Stacks and items are described in survey.md, scenarios in scenarios.md.

## A case

```json
{"id": "TC-045", "level": "integration", "intent": "failure", "stack": "api",
 "title": "이미 빌린 책을 다시 빌리면 409를 돌려준다",
 "covers": ["EP-012", "RU-03"], "scenario": null,
 "status": "planned", "path": null, "test_name": null}
```

| Field | Values |
|---|---|
| `level` | `unit`: one module, nothing real outside it. `integration`: one entry point called once with its real wiring, in process where the wiring allows it. `scenario`: several entry points in sequence sharing state, the steps of one flow, whichever way it is driven. `e2e`: what only the built or started artifact shows, such as pages in a browser, process start and configuration, exit codes, the installed binary |
| `intent` | `happy`, `failure` (rejected input, refused transition, error from a dependency), `edge` (boundary values, empty, maximum, concurrency), `permission` (a role refused) |
| `title` | The behaviour and the expected outcome in one sentence, in the user's language |
| `covers` | Inventory ids this case proves. List only what the assertions check |
| `scenario` | The scenario id, for `e2e` and `scenario` cases that run one |
| `status` | `planned`, `written`, `skipped` (with `skip_reason`) |
| `path`, `test_name` | The file and the test's name in it, as the runner reports it. Names are matched whole, one test answers for one case, and a name used in two places is refused, so give every test in the project its own name |
| `red` | `{"log": "<dir>/runs/red/api-EP-012.xml", "break": "what was broken in the product"}`, set by the write stage. `log` is a runner result file from a run with the product broken, in which this case's test failed and at least one other test passed |
| `characterization` | `true` on a case that records what the code does now because nothing states what it should do. The report lists these apart. An item covered only by such cases must be named by id in `open_questions` |
| `turned`, `fix` | `ingest` sets `turned` to the old failure message when a case that failed now passes. The run stage answers with `fix: {"what", "source"}` |
| `result` | `pass`, `fail`, `skip`, set by `suite.py ingest` |
| `failure` | `{"class": "product_bug" | "test_bug" | "stale" | "env" | "flaky", "note": "expected and actual", "message": "from the runner"}`. `ingest` writes `message`. The run stage writes `class` and `note` in triage. A later pass removes the whole field. `env` is the one result set by hand, for a level that could not start |

## A run

Use one row and a separate output file per command. Replace the rows on each rerun.
For plans with `levels`, only results from the same stack and level count toward a case.

```json
{"at": "2026-12-10T14:02+09:00", "stack": "api", "level": "integration", "command": "pytest ...", "exit": 1,
 "log": "<dir>/runs/api-integration.xml", "console": "<dir>/runs/api-integration.log"}
```

`log` is the runner's result file, JUnit XML or `cargo test` output, which the gate parses. `console`
is the console output and is optional when the result file already is the console output.
`commands.<level>` in a stack is one command or a list of them.

## What the gate requires

| Kind | Levels that count | Intents required |
|---|---|---|
| endpoint, command | integration, e2e, scenario | happy and one other, unless `no_failure` |
| screen, job, event | integration, e2e, scenario | any |
| module | unit | any |
| rule | any | one that is not happy, unless `no_failure`. Use the lowest selected level that can see the rule |
| state | any | happy and one other, unless `no_failure` |
| role | integration, e2e, scenario | permission |
| flow | e2e, scenario | happy and one other unless `no_failure`, and it appears in a scenario |
| external | any | failure, unless `no_failure` |
| config | any | any |
| data | integration, e2e, scenario | any. Only the real engine proves a constraint |

A high risk endpoint, screen or command also needs a permission case when the project has roles,
unless `public`.

The gate also requires: every survey count equals the number of inventory items of that kind, every
`source` is a file in the project, an item with no live case carries `exclude`, and every exemption has a reason in words.
When E2E or scenario is selected, two or more connected entry points require a flow.
Each scenario needs a completed and an interrupted path. Link entry points to flows or explain
why they stand alone. At the code stage it also requires a recorded command for every
level that has cases, that every test body holds an assertion that can fail, and that every live
case has a red proof. At the results stage it also requires that plan.md and report.md exist.

The gate cannot tell whether the list of rules, modules and flows is complete, because only reading
finds them. That part rests on you: read every document and every source file in scope before you
settle those lists.

The gate is the floor. It cannot judge whether the cases are the right ones, so these are yours to
hold: a rule with a limit gets the value on each side of it, a state gets each allowed transition
and one refused, an external system gets a case where it fails, a high risk item gets each
validation rule, each boundary and each role, and every row of checklist.md that applies is
covered.

## How many cases

Enough that a change which breaks the behaviour fails a test. Skip cases that only restate the
framework, such as a getter returning what was set. Put most cases at the lowest selected level that can prove
the behaviour, and keep e2e for what only the running system shows. A level with nothing only it can
show may have no cases. Say why in plan.md.

When E2E is selected and the stack has a runnable artifact, test its real startup at least once: the server started and one request made, the
binary run once, the page opened. For a CLI, calling the command function in process is
`integration` when that reaches all of its wiring. When part of the wiring, such as reading files
or the environment, exists only in the process entry, one run of the binary is the `integration`
case of that command, and `e2e` is kept for what concerns the artifact itself.

One case asserts one behaviour. The two sides of a limit are two cases, so a failure on one does not
hide the other.

The expected outcome in a title needs a source: the README, a spec, a schema, a constant, an error
mapping. Where nothing states what should happen, do not invent an expectation. Write the case for
what the code does now, say so in the title ("현재 동작: ..."), set `"characterization": true`, and
add the question to `open_questions`. Such a case guards against accidental change. It does not show
the behaviour is right, and the report says so.
