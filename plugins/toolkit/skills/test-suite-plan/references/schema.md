# plan.json

One file for all three stages. The plan stage writes everything down to `cases` with
`status: "planned"`, except for tests that already exist, which it registers as `written` with
their `path` and `test_name`. The write stage fills `path`, `test_name` and
`project.stacks[].commands`. The run stage fills `result`, `failure`, `runs`, `unmapped` and
`coverage`. Except for a level that could not start, `suite.py ingest` writes `result` from the runner's files, and
the results gate reads those files again and refuses a plan that disagrees with them.

```json
{
  "version": 2,
  "lang": "ko",
  "levels": ["unit", "api", "integration", "e2e", "acceptance", "recovery"],
  "deferred": {"recovery": "격리된 복구 대상이 없음"},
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
the selection. Each selected type needs a live case or a reason in `deferred`. Deferred types
keep their place in `levels` but have no commands, tools or runs. At least one live case is
required across the selection. List a `survey` entry for each applicable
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
| `level` | One selected id from [scope.md](scope.md). Apply [the type criteria](types.md) |
| `intent` | `happy`, `failure` (rejected input, refused transition, error from a dependency), `edge` (boundary values, empty, maximum, concurrency), `permission` (a role refused) |
| `title` | The behaviour and the expected outcome in one sentence, in the user's language |
| `covers` | Inventory ids this case proves. List only what the assertions check |
| `scenario` | The scenario id, for `e2e` and `acceptance` cases that run one |
| `status` | `planned`, `written`, `skipped` (with `skip_reason`) |
| `path`, `test_name` | The file and the test's name in it, as the runner reports it. Names are matched whole, one test answers for one case, and a name used in two places is refused, so give every test in the project its own name |
| `red` | `{"log": "<dir>/runs/red/api-EP-012.xml", "break": "what was broken in the product"}`, set by the write stage. `log` is a runner result file from a run with the product broken, in which this case's test failed and at least one other test passed |
| `characterization` | `true` on a case that records what the code does now because nothing states what it should do. The report lists these apart. An item covered only by such cases must be named by id in `open_questions` |
| `turned`, `fix` | `ingest` sets `turned` to the old failure message when a case that failed now passes. The run stage answers with `fix: {"what", "source"}` |
| `result` | `pass`, `fail`, `skip`, set by `suite.py ingest` |
| `failure` | `{"class": "product_bug" | "test_bug" | "stale" | "env" | "flaky", "note": "expected and actual", "message": "from the runner"}`. `ingest` writes `message`. The run stage writes `class` and `note` in triage. A later pass removes the whole field. `env` is the one result set by hand, for a level that could not start |

## Measurements

For an explicit capacity study use [capacity.md](capacity.md) for the top-level `capacity`
map and the raw JSON. Each executed performance, load-stress or `measured: true` case needs
evidence in `measurements`. See [report fields](../../test-suite-run/references/report.md).
Skip cases that never started. Keep `capacity` with the plan and refresh measurements per run.

## A run

Use one row and a separate output file per command. Replace the rows on each rerun.
For plans with `levels`, only results from the same stack and level count toward a case.

```json
{"at": "2026-12-10T14:02+09:00", "stack": "api", "level": "integration", "command": "pytest ...", "exit": 1,
 "log": "<dir>/runs/api-integration.xml", "console": "<dir>/runs/api-integration.log"}
```

`log` is the runner's result file, JUnit XML or `cargo test` output, which the gate parses. `console`
is the console output. Mark a console-only startup failure with `startup_failure: true` for automatic ingest. The console field is optional when the result file already is the console output.
`commands.<level>` in a stack is one command or a list of them.

## What the gate requires

For functional coverage use the table below. "Real" means integration, e2e or acceptance.
An API case can also cover endpoint, role, rule, state and config. Preserve `scenario` only
when reading legacy plans.

| Kind | Levels that count | Intents required |
|---|---|---|
| endpoint, command | Real | happy and one other, unless `no_failure` |
| screen, job, event | Real | any |
| module | unit | any |
| rule | unit or Real | one other than happy, unless `no_failure` |
| state | unit or Real | happy and one other, unless `no_failure` |
| role | Real | permission |
| flow | e2e, acceptance | happy and one other unless `no_failure`, and it appears in a scenario |
| external | unit or Real | failure, unless `no_failure` |
| config | unit or Real | any |
| data | Real | any. Only the real engine proves a constraint |

For focused checks, survey the union of applicable kinds below and the selected functional
rows above. Count only properties relevant to the selection. For items covered solely by
focused checks, use the intent that proves the selected property. Role and high risk permission
requirements still apply.

| Focused type | Applicable kinds |
|---|---|
| regression | all except flow |
| security | endpoint, screen, command, rule, role, data, config |
| accessibility | screen, rule |
| compatibility | endpoint, screen, command, module, rule, config |
| performance | endpoint, screen, command, job, module, rule, config |
| load-stress | endpoint, command, job, event, rule, config |
| smoke | endpoint, screen, command, job, rule, config |
| recovery | command, job, rule, state, data, config |

A high risk endpoint, screen or command also needs a permission case when the project has roles,
unless `public`.

The gate also requires: every survey count equals the number of inventory items of that kind, every
`source` is a file in the project, an item with no live case carries `exclude`, and every exemption has a reason in words.
When E2E or acceptance is active, two or more connected entry points require a flow.
Each scenario needs a completed and an interrupted path. Link entry points to flows or explain
why they stand alone. At the code stage it also requires a recorded command for every
level that has cases, that every test body holds an assertion that can fail, and that every live
case has a red proof. At the results stage it also requires that plan.md, report.md and report.html exist for version 2.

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
the behaviour, and keep e2e for what only the running system shows. Explain any deferred type in plan.md.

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
