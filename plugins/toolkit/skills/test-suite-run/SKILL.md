---
name: test-suite-run
description: >-
  Use when existing project tests need to be run, reported or triaged, with or without a
  plan, for all or selected levels. "테스트 전부 돌리고 보고서 작성해줘", "기존 단위 테스트만 돌려줘",
  "기존 API와 스모크 테스트만 다시 실행해줘", "실패한 테스트 원인 분류해줘", "run the whole test suite and report".
  Use test-suite for creating a suite from scratch and test-suite-write for implementing a plan.
  "기존 부하 테스트로 최대 안정 동시 요청 수를 확인해줘", "저장된 부하 결과만 다시 보고해줘".
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

# test-suite-run

Runs the tests and reports what happened. Every result in the report comes from a runner's output
file. Nothing is reported as passing because it was written, or as failing because it looked wrong.

For report-only requests use the identified saved results and step 6 only. Skip setup,
execution, ingest, gates and stamp. Keep original results intact. If the evidence lacks a
capacity profile or raw samples, state what is unknown without inferring a limit.

## Choose what to run

For performance or capacity reuse the [environment and access answers](../test-suite-plan/references/environments.md).
Ask only what is missing. Route production observation planning to test-suite-plan and keep
production out of all runner commands. Do not ask local-only users for remote access.

Follow [the selection rules](../test-suite-plan/references/scope.md) first. Inherit the caller's
target, levels and path. For a standalone request with no selection or identified plan, ask once
before any setup. Apply [the type criteria and limits](../test-suite-plan/references/types.md)
even without a plan. Skip deferred types. If a previously approved target or limit is no longer
valid, block that operation and report the gap. Inspect paths, filters and scripts for the chosen levels. If a command also
runs other tests, narrow it and verify collection first. If isolation is impossible or no selected
tests exist, return `RUN BLOCKED` with the reason.

## Before you run

1. Look at what the commands will touch. Read the test configuration and environment. The tests may
   only reach an instance you can show is disposable: an in-memory store, a container the tests
   start, a local database named for testing. Only explicitly approved performance or capacity
   runs may use dedicated disposable staging. Apply [capacity constraints](../test-suite-plan/references/capacity.md)
   before any capacity run, including standalone runs. Never repeat staging or bounded load during
   retries, triage or coverage. Anything else, including a localhost port you cannot
   account for, means stop and ask: `RUN BLOCKED: tests point at <host>`.
2. Read the test commands and any scripts they call for anything destructive outside the project
   (`rm -rf` on absolute paths, `sudo`, piping a download into a shell, `docker system prune`).
   Stop and ask if you find one.
3. After step 1 below, start only services the selected commands need. Unit tests use no live
   services. Wait for readiness and use only disposable data for migrations and seeding.
   Stop what you started even on failure, by PID or container name.
4. Keep result files, logs and traces in `<dir>/runs/`, and coverage files in `<dir>/coverage/`. If a secret appears in one, replace it before you
   finish.

## Workflow

### 1. Find what to run

With a matching plan, run
`python3 <this skill>/../test-suite-plan/scripts/suite.py check --plan <dir>/plan.json --stage code`.
If it fails, return `RUN BLOCKED` with the gate errors. Use `project.stacks[].commands` for
stack and level pairs with live cases. Replace previous `runs`, `measurements`, `coverage` and `unmapped` for
this selection. Keep previous case failures for comparison during ingest.

Without a matching plan, use `discover.py` from the scope guide. Verify the candidates.
Create `<dir>/run.json` with `version: 2`, `lang`, `project` including name and stacks with
ids, `levels`, `deferred` and empty `runs`. Run step 2 with this file. For a missing type give
the reason in `deferred`. Use the runner's JUnit XML or cargo output. Record [measurement rows](references/report.md)
before generating the standalone report. Run
`python3 <this skill>/../test-suite-plan/scripts/suite.py report --plan <dir>/run.json`
to count the raw results. Classify failures and add notes in report.md outside the markers.
State in report.md that inventory coverage was not checked.
Skip ingest, plan gates and stamp. Return `RUN OK (no plan)` only after classifying the results.

### 2. Run selected levels

Run reviewed commands sequentially from the project root. Reset `runs` once before a fresh
batch. Use the helper for each argv command. It checks the selected stack and type, runs without
a shell, saves console output, records the time, exit and log path, and replaces the same slot
on retry. It returns the runner exit code. For example:

```bash
python3 -B <this skill>/../test-suite-plan/scripts/capture.py --plan <dir>/plan.json --stack api --level unit -- python3 -m pytest tests/unit --junitxml=<dir>/runs/api-unit.xml
```

Point the runner's XML output at `<dir>/runs/<stack>-<level>.xml`. For extra commands use
`--slot 2` and suffix `-2.xml`. Cargo text goes directly into the captured console log.
For shell pipelines or runners with multiple outputs, use the verified command and record
[the run row](../test-suite-plan/references/schema.md) yourself. Keep all outputs inside
`<dir>/runs/`. Never ingest stale files. Redact secrets before ingestion.

A command you mistyped is not a run: leave it out. A level that cannot start (no Docker, no browser, no simulator) is recorded with its exit code and
its console output as `log` and `startup_failure: true`. Its cases have no result, so set them by hand: `result: "fail"` with
`failure: {"class": "env", "note": "what is missing"}`. The gate accepts this only for a stack and
level whose run exited non-zero. The report counts these apart from real failures. A single test
that ran and failed because of its environment is different: fix the environment or the test's
setup and run it again, so its result comes from the runner.

### 3. Read the results in

```bash
python3 <this skill>/../test-suite-plan/scripts/suite.py ingest --plan <dir>/plan.json
```

With no file arguments the helper reads all current run logs except startup failures. If no command started, skip ingest and report the environment failures.
For new plans, ingest matches by stack, level and whole test name. It reports cases with no
result, any name that belongs to tests in two places, and how many tests ran that no case maps to.
It keeps the `class` and `note` of a case that still fails, and removes `failure` from a case that
now passes. Failing tests that no case maps to, such as old tests the plan did not register, go
into the report's own table: triage them too and say in the report what they are.
For each case missing a result, find out why: the name in the plan is wrong (fix `test_name`), or the test was
not collected. Fix the test or command. For staging or load-stress, preserve the evidence, stop and
request fresh approval before another run. Never reset the batch or change slots to retry.

### 4. Triage every failure

Read [references/triage.md](references/triage.md). Open every failing test and the code it covers,
decide the class yourself, and write `failure.class` and `failure.note`. A test the write stage
called a likely product bug is still triaged here. All rerun and proof instructions below
exclude staging and live load-stress commands. Diagnose those with offline fixtures only.

- `test_bug`, and `stale` on an update: fix the test and rerun it. A fixed test is a new test:
  repeat its red proof (test-suite-write, step 4) under a new log name and replace `red` on the
  case.
- `flaky`: find the cause (order, time, shared state, race) and fix it. Rerun that test three times.
  When the cause is a race in the product, it is a `product_bug`: say how often it failed and under
  what order or timing.
- `env`: fix the environment when you can. Otherwise it stays, with what is needed to run it.
- `product_bug`: leave the test failing and the product untouched. Write `failure.note` with the
  expected and actual behaviour, and give the bug an entry in the report.

`ingest` marks every case that failed and then passes with `turned`, and the gate refuses it until
the case carries `"fix": {"what": "what you changed in the test", "source": "what states the new
expectation"}`. `source` is a spec line, a schema, a constant or a stated rule, with its file. The
product's current output is not a source. The report lists every such case, so a failure that
went away is never silent. The same holds when the product was fixed between two runs: `what` says
so and `source` names the change.

After fixes, rerun eligible tests in the affected level and ingest all current result files again. Repeat until every remaining failure is a
`product_bug` or `env`. Then read the `failure.note` of the failures that remain from an earlier
run and the report's bug entries against the product as it is now: a value in them may be old.

### 5. Coverage

When the stack has a coverage tool, installed already or by the write stage, or built into the
runner, collect coverage in the same runs when the runner can combine them, or else repeat only
the selected tests excluding staging and load-stress under it once with test files left out of the measurement, and record `coverage.<stack> = {"line": 83.4, "tool":
"pytest-cov"}`. This run is not a row in `runs`. Do not install a tool the plan did not list.
If coverage exceeds approved limits, requires a broader run or no tool is available, write `line coverage: not measured` and the reason.

### 6. Report and gate

Read [references/report.md](references/report.md). For report-only use `suite.py report --plan`
with the saved input file, then stop. If archived logs are missing, preserve the reports
and summarize the available figures and gaps in the reply. For a new run record the
measurement rows after the last ingest, generate the tables, then write the analysis and rerun notes only in report.md outside the markers.
Keep the generated HTML and CSS intact. Use the commands below for planned runs:

```bash
python3 <this skill>/../test-suite-plan/scripts/suite.py report --plan <dir>/plan.json
python3 <this skill>/../test-suite-plan/scripts/suite.py check --plan <dir>/plan.json --stage results
python3 <this skill>/../test-suite-plan/scripts/suite.py stamp --plan <dir>/plan.json
```

Run `stamp` only after a successful results gate for a planned suite that went through
planning and writing. A standalone rerun must leave the last survey baseline intact.
Outside git, skip the stamp and note that the next plan requires a fresh survey.

## Output

```
RUN OK
levels: unit, integration, e2e, acceptance
cases 118: pass 113, fail 5 (product_bug 4, env 1), skipped 3
product bugs: 4, listed in <dir>/report.html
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
