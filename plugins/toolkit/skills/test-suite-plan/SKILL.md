---
name: test-suite-plan
description: >-
  Surveys a project and writes its whole test plan to docs/test/plan.json: "테스트 계획 세워줘". Writes
  no test code.
  Writes the test plan for an existing project in any language: counts every endpoint, screen, CLI
  command, job, event, business rule, state machine, role and external call in the code, traces the user
  flows across them into scenarios, and assigns each one test cases at the right level with happy and
  failure paths. A bundled gate refuses a plan that leaves a counted item without a test. Use when the
  user wants to know what should be tested before any test is written: "이 프로젝트 테스트 계획 세워줘",
  "어떤 테스트가 필요한지 정리해줘", "테스트 시나리오 뽑아줘", "테스트 커버리지 갭 분석", "test plan for this repo",
  "what tests are we missing". It writes documents only. When the user also wants the tests written and
  run, that is the whole pipeline: use test-suite. Not for writing tests for one file or function
  (test-generator), one E2E story (e2e-generator), or pruning low-value tests (test-audit).
---

# test-suite-plan

Reads a project and writes the plan for testing all of it: `docs/test/plan.json` for the tools and
`docs/test/plan.md` for the person. The plan is the first stage of the test-suite pipeline.
test-suite-write turns it into code and test-suite-run runs it, and both read `plan.json`.

A test plan fails in one way that matters: something the product does is not in it, and nobody notices
because the plan looks long. So the work here is counting. You count what exists in the code first,
by search, and only then decide how to test it. `scripts/suite.py` compares the two and fails the
plan when they differ.

You write no test code and change no project file outside `docs/test/`.

## Workflow

### 1. Scope and stacks

Take the scope from the request: the whole repository unless the user named a path, app or package.
List each stack in scope: one per package that has its own manifest and its own test command. A
server and a CLI that share one `package.json` are one stack. For each one record the language, the
framework, and the test tools and commands it already has. Read the manifests and existing tests to
find them. Where a level has no tool yet, choose one from the table in
[references/survey.md](references/survey.md) and mark it `"install": true` so the user sees what the
write stage will add. Leave `commands` empty for a level that has no tests yet. The write stage
fills it in once the tests exist.

If `docs/test/plan.json` already exists, this is an update. Do not survey the project again from
nothing. Run `python3 <this skill>/scripts/suite.py changed` from the project root. It compares
every file with the stamp the last finished run left and prints the files that were added, changed
or deleted, with the items and cases each one touches. A code file touches every item whose `source`
is in it. A document touches only the items whose promised line is gone from it, so give a rule
from a document its line (`README.md:24`). Then:

- Run the counting commands recorded in `survey` again. They are cheap, and a count that moved
  shows an item the file list alone would not.
- Read each added and changed file. Add the items it brings, with new ids. For an item whose file
  changed, check that its cases still describe what the code and documents say, and add, retitle
  or remove cases to match. A case you retitle expects something new, so its test is no longer
  its proof: set `status: "planned"`, remove `red`, and keep `path` and `test_name` so the write
  stage rewrites that test where it is. Remove the items of a deleted file along with their cases.
- Leave everything else as it is: ids, cases, `path`, `test_name`, `result`, `failure`, `runs`.
  `changed` has already removed `red` from the cases it listed, so the write stage proves those
  tests again.
- `changed` sees files, not what calls what. A test of an unlisted item can still break because the
  code it reaches changed. The run stage finds those when it runs everything, and handles them as
  `stale` (test-suite-run, triage.md).

When `changed` exits 1 (no stamp, or no git repository), nothing says what moved: survey the whole
project, keeping the ids that still apply. Rewrite plan.md to match, and say in the chat what
changed, or that nothing did.

In a repository of several packages, also record how a flow that crosses packages is run: which
stack owns the scenario tests and what must be started for them.

### 2. Survey

Read [references/survey.md](references/survey.md). For each of the 13 kinds, search the code, count
the hits, and record the count and the search in `survey`. Then list every hit in `inventory` with the
file it lives in. A kind with nothing gets count 0 and a note of how you looked.

Kinds with a marker in the code (endpoint, screen, command, job, event, state, role, external, data,
config) are
counted with a command before you list them, so the two numbers are independent. Rules, modules and
flows have no marker. For those, `how` names every source you read to find them, and the count is
the length of the list you made. On a large project, hand each stack or top-level module to a
subagent with survey.md and merge the results.

The stated behaviour counts as much as the code. Read the README, specs and API documents, and list
every rule they promise, with the document as `source`, even when you cannot find it in the code.
A promised rule with no code behind it is the most valuable item in the plan.

### 3. Flows and scenarios

Read [references/scenarios.md](references/scenarios.md). Trace the journeys a real user or system
makes across the entry points and write each as a `flow` item and a scenario with named steps.
Scenarios are where the important bugs are found, because they cross the boundaries unit tests stop
at.

### 4. Cases

Read [references/schema.md](references/schema.md) and
[references/checklist.md](references/checklist.md). Give every item the cases its kind requires, at a
level that proves it, with an intent, and then the cases the checklist asks of what the item does:
a list endpoint is paged, an upload has a size limit, a job is retried.

Reuse existing tests. When the project has any, collect them with the runner's own listing
(`pytest --collect-only -q`, `vitest list`, `cargo test -- --list`) and read them. With no tests,
skip the listing, since some runners build and write files to do it. When a test already proves a case, add the case
with `status: "written"`, its `path` and `test_name`, so the write stage does not duplicate it. This
is the one time the plan stage sets those fields.

Exclude an item only with a reason a reviewer would accept, such as generated code or a vendored
file. "Too hard to test" is a skipped case with the reason, decided in the write stage.

### 5. Gate

Run from the project root, with the path of this skill's directory:

```bash
python3 <this skill>/scripts/suite.py check --stage plan
```

Fix every `FAIL` line by changing the plan, then run it again. Do not lower a count to make the gate
pass. If the count was wrong, search again and record the new search.

### 6. plan.md and summary

Write `docs/test/plan.md` in the user's language for a reader who will approve it: the stacks and
the tools to be installed, the count per kind, the scenarios with their steps, the number of cases
per level and why any level has none, the excluded items with reasons, what this suite does not
attempt (survey.md, "Out of scope"), and the open questions:
anything you could not determine from the code, also kept in `open_questions` in plan.json. Leave
test commands out of plan.md. They are decided in the write stage and listed in the report. Then
report in the chat, taking the item and case counts from the gate's output.

## Output

```
PLAN OK
docs/test/plan.json  items 47 (endpoint 21, screen 6, rule 5, state 2, role 3, flow 6, ...)
docs/test/plan.md    cases 118 (unit 31, integration 58, e2e 9, scenario 20), 14 already written
to install: vitest, @playwright/test
excluded 2, open questions 1
```

Write `to install: nothing` when no tool is added.

`PLAN FAIL` with the remaining gate lines when you could not make the gate pass, and why.

## Rules

- Every number in `survey` comes from a search you ran in this session.
- An item that exists in the code is in the inventory, even when you plan to exclude it.
- If the request or the code leaves something open, such as which app is in scope or whether a
  database is available in tests, ask, or choose a sensible default and say so in plan.md.
- Never write test code or install anything here.
- Keep helper scripts and scratch files out of the project. Use a temporary directory of your own.
