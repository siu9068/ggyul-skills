---
name: test-suite-run
description: >-
  Runs the project's tests and writes docs/test/report.md with results and failure causes: "테스트
  돌리고 결과 보고서 써줘".
  Executes all test levels of a project (unit, integration, E2E, scenario), reads the results from the
  runners' own output into docs/test/plan.json, classifies each failure as a product bug, a test bug,
  an environment problem or a flaky test, fixes the test bugs, and writes a result report with the
  product bugs found, the coverage of the plan and what was not tested. Use when tests exist and the
  user wants them run and reported: "테스트 전부 돌리고 보고서 작성해줘", "테스트 결과 산출물 만들어줘", "실패한 테스트 원인
  분류해줘", "run the whole test suite and write a report". It runs code and may start containers. For the
  whole job from plan to report use test-suite, which calls this skill. Not for writing new tests
  (test-suite-write, test-generator) or CI setup.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

# test-suite-run

Runs the tests and reports what happened. Every result in the report comes from a runner's output
file. Nothing is reported as passing because it was written, or as failing because it looked wrong.

## Before you run

1. Look at what the commands will touch. Read the test configuration and environment. The tests may
   only reach an instance you can show is disposable: an in-memory store, a container the tests
   start, a local database named for testing. Anything else, including a localhost port you cannot
   account for, means stop and ask: `RUN BLOCKED: tests point at <host>`.
2. Read the test commands and any scripts they call for anything destructive outside the project
   (`rm -rf` on absolute paths, `sudo`, piping a download into a shell, `docker system prune`).
   Stop and ask if you find one.
3. Starting services the tests need, such as a database container or the app's dev server, is part
   of the run. Start them, wait until each answers, apply migrations and seed data the tests expect,
   and stop the ones you started when you finish, also when the run fails. Stop a process by its PID
   or a container by its name, never by whatever holds a port.
4. Result files and logs are kept in the project. If a secret appears in one, replace it before you
   finish.

## Workflow

### 1. Find what to run

With `docs/test/plan.json`: take the commands from `project.stacks[].commands` and check
`python3 <this skill>/../test-suite-plan/scripts/suite.py check --stage code`. If that fails, the
plan has cases with no code. Run what exists and report, but the final gate will fail on those cases
and the status is `RUN FAIL` until test-suite-write finishes them.

Without a plan: find the commands in the manifests and CI workflow, run them with result files
turned on, triage the failures, and write `docs/test/report.md` by hand from the runner output:
totals, each failure with its class and the runner's message, how to run it again. `suite.py` needs
a plan, so skip steps 3 and 6 and their gates. Say at the top that no plan exists, so what the
product does and what the tests cover was not compared, and offer test-suite for that. The status
is `RUN OK (no plan)`.

### 2. Run every level

Run each recorded command as written, from lowest level to highest. Each one writes its result
file to `docs/test/runs/<stack>-<level>.xml` or `.txt`. If a command lacks a result file or stops at
the first failure, fix the command in `plan.json` first. Save the console output beside the result
file as `<stack>-<level>.log`, unless the result file is itself the console output, as with
`cargo test`. Keep one row per command in `runs`, replaced on each rerun, so the report shows the
runs that produced the results:

```json
{"at": "2026-12-10T14:02+09:00", "level": "integration", "stack": "api", "command": "pytest tests/integration --junitxml=docs/test/runs/api-integration.xml", "exit": 1, "log": "docs/test/runs/api-integration.xml", "console": "docs/test/runs/api-integration.log"}
```

`log` is the result file `ingest` reads, and the results gate reads it again to check every case.
A command you mistyped is not a run: leave it out. A level that cannot start (no Docker, no browser, no simulator) is recorded with its exit code and
its console output as `log`. Its cases have no result, so set them by hand: `result: "fail"` with
`failure: {"class": "env", "note": "what is missing"}`. The gate accepts this only for a stack and
level whose run exited non-zero. The report counts these apart from real failures. A single test
that ran and failed because of its environment is different: fix the environment or the test's
setup and run it again, so its result comes from the runner.

### 3. Read the results in

```bash
python3 <this skill>/../test-suite-plan/scripts/suite.py ingest docs/test/runs/<files>
```

It matches results to cases by the whole test name and reports the live cases that still have no
result, any name that belongs to tests in two places, and how many tests ran that no case maps to.
It keeps the `class` and `note` of a case that still fails, and removes `failure` from a case that
now passes. Failing tests that no case maps to, such as old tests the plan did not register, go
into the report's own table: triage them too and say in the report what they are.
For each of those, find out why: the name in the plan is wrong (fix `test_name`), or the test was
not collected (fix the test or the command and run again).

### 4. Triage every failure

Read [references/triage.md](references/triage.md). Open every failing test and the code it covers,
decide the class yourself, and write `failure.class` and `failure.note`. A test the write stage
called a likely product bug is still triaged here. Then act:

- `test_bug`, and `stale` on an update: fix the test and rerun it. A fixed test is a new test:
  repeat its red proof (test-suite-write, step 4) under a new log name and replace `red` on the
  case.

`ingest` marks every case that failed and then passes with `turned`, and the gate refuses it until
the case carries `"fix": {"what": "what you changed in the test", "source": "what states the new
expectation"}`. `source` is a spec line, a schema, a constant or a stated rule, with its file. The
product's current output is not a source. The report lists every such case, so a failure that
went away is never silent. The same holds when the product was fixed between two runs: `what` says
so and `source` names the change.
- `flaky`: find the cause (order, time, shared state, race) and fix it. Rerun that test three times.
  When the cause is a race in the product, it is a `product_bug`: say how often it failed and under
  what order or timing.
- `env`: fix the environment when you can. Otherwise it stays, with what is needed to run it.
- `product_bug`: leave the test failing and the product untouched. Write `failure.note` with the
  expected and actual behaviour, and give the bug an entry in the report.

After fixes, rerun the affected level and ingest again. Repeat until every remaining failure is a
`product_bug` or `env`. Then read the `failure.note` of the failures that remain from an earlier
run and the report's bug entries against the product as it is now: a value in them may be old.

### 5. Coverage

When the stack has a coverage tool, installed already or by the write stage, or built into the
runner, collect coverage in the same runs when the runner can combine them, or else run the whole
suite under it once with test files left out of the measurement, and record `coverage.<stack> = {"line": 83.4, "tool":
"pytest-cov"}`. This run is not a row in `runs`. Do not install a tool the plan did not list.
Without one, write `line coverage: not measured` and the reason.

### 6. Report and gate

Read [references/report.md](references/report.md). After the last ingest, generate the tables,
write the sections around them, then check:

```bash
python3 <this skill>/../test-suite-plan/scripts/suite.py report
python3 <this skill>/../test-suite-plan/scripts/suite.py check --stage results
python3 <this skill>/../test-suite-plan/scripts/suite.py stamp
```

Run `stamp` only after the gate exits 0. It records the content of every file, so the next run can
tell what changed since this one. Commit `docs/test/stamp.json` with the rest of `docs/test`.

## Output

```
RUN OK
cases 118: pass 113, fail 5 (product_bug 4, env 1), skipped 3
product bugs: 4, listed in docs/test/report.md
line coverage: api 84%, web 61%
```

`RUN OK` means the run is complete and classified, even when product bugs were found. `RUN FAIL`
with the remaining gate lines when it is not. `RUN BLOCKED` with the reason when you did not run.

## Rules

- A result is what the runner wrote. Never set `result` by hand when a result file exists.
- Never change product code. A product bug is a finding.
- Never delete, skip or loosen a test to make the run green. A test that is wrong is fixed to test
  the same behaviour correctly.
- Quote the runner's own message for each product bug in the report. Do not paraphrase a stack
  trace.
- Keep helper scripts and scratch files out of the project.
- If something is open, such as whether Docker may be started, ask, or choose a sensible default and
  say so in the report.
