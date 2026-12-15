---
name: test-suite-plan
description: >-
  Use when the user wants a project test plan, coverage gap analysis or user scenarios without
  writing or running tests. "테스트 계획 세워줘", "API와 호환성 테스트 계획만", "E2E 시나리오 뽑아줘",
  "어떤 테스트가 빠졌는지 정리해줘", "write a test plan for this repo". For planning through
  implementation and reporting use test-suite. For implementing an existing plan use test-suite-write.
  "최대 동시 요청 수 측정 계획만 세워줘". "스테이징 성능과 운영 트래픽 측정 계획만 작성해줘".
---

# test-suite-plan

Write `<dir>/plan.json` for test-suite-write and test-suite-run, and `<dir>/plan.md` for approval.
Count observable behaviour before assigning cases, so the gate can detect omissions. Change only
the selected documents under `docs/tests/`.

## Workflow

### 1. Scope and stacks

For performance or capacity requests first apply [environment selection and questions](references/environments.md).
For production observation alone return the observation plan before the test survey.
For mixed requests scope the survey and gates to the runnable part.

Follow [references/scope.md](references/scope.md) before surveying. Inherit the caller's target,
levels and path. After selection run the scope guide's `discover.py` once. Reuse verified stack
metadata for writing and running. When called directly, resolve the same choices first. Read [the type criteria](references/types.md). Record version 2 and the selected
`levels` in plan.json. For unit only, for example, use `docs/tests/unit/plan.json` with
`"levels": ["unit"]`. Restrict tools, commands and installations to the selected levels with cases.

For explicit capacity requests apply [the capacity profile](references/capacity.md) before
choosing commands. Record the operation, isolated environment, bounds and stop criteria for
approval. A changed workload or budget needs a fresh review.

Resolve missing prerequisites before choosing tools. For a selected type with no live case,
record `deferred` with a reason, omit its commands and tools, and revisit it on each update.
If all types are blocked, write the reasons in plan.md and return `PLAN FAIL`.

List each stack in scope: one per package that has its own manifest and its own test command. A
server and a CLI that share one `package.json` are one stack. For each one record the language, the
framework, and the test tools and commands it already has. Verify the discovery hints against the relevant manifests, CI and existing tests. Where a selected level needs a tool, choose one from the table in
[references/survey.md](references/survey.md) and mark it `"install": true` so the user sees what the
write stage will add. Leave `commands` empty for a level that has no tests yet. The write stage
fills it in once the tests exist.

If the matching `<dir>/plan.json` exists, this is an update. Do not survey the project again from
nothing. Run `python3 <this skill>/scripts/suite.py changed --plan <dir>/plan.json` from the project root. It compares
every file with the stamp the last finished run left and prints the files that were added, changed
or deleted, with the items and cases each one touches. A code file touches every item whose `source`
is in it. A document touches only the items whose promised line is gone from it, so give a rule
from a document its line (`README.md:24`). Then:

- Run the counting commands recorded in `survey` again. They are cheap, and a count that moved
  shows an item the file list alone would not.
- Read each added and changed file in scope. Add the items it brings, with new ids. For an item whose file
  changed, check that its cases still describe what the code and documents say, and add, retitle
  or remove cases to match. A case you retitle expects something new, so its test is no longer
  its proof: set `status: "planned"`, remove `red`, and keep `path` and `test_name` so the write
  stage rewrites that test where it is. Remove the items of a deleted file along with their cases.
- Leave everything else as it is: ids, cases, `path`, `test_name`, `result`, `failure`, `runs`.
  `changed` has already removed `red` from the cases it listed, so the write stage proves those
  tests again.
- `changed` sees files, not what calls what. A test of an unlisted item can still break because the
  code it reaches changed. The run stage finds those when it runs the selected levels, and handles them as
  `stale` (test-suite-run, triage.md).

When `changed` exits 1 (no stamp, or no git repository), nothing says what moved: repeat the scoped
survey, keeping the ids that still apply. Rewrite plan.md to match, and say in the chat what
changed, or that nothing did.

For each cross-package flow in scope, record the owning stack and the services it needs.

### 2. Survey

Use [references/schema.md](references/schema.md) to choose kinds whose allowed levels intersect
the active selection. Read [references/survey.md](references/survey.md) and count each of those kinds,
including a zero and the search for an absent kind. List each hit in `inventory` with its source.
A full survey covers all 13 kinds. Unit alone covers module, rule, state, external and config.
For a rule that only another level can observe, record the concrete limitation in `exclude`.

Count each in-scope kind with a code marker before listing its items. Use local searches and scripts for counts. Rules, modules and
flows have no marker. For those, `how` names every source you read to find them, and the count is
the length of the list you made. On a large project, hand each stack or top-level module to a
subagent with the target, levels, applicable kinds and survey.md. Merge the results.

The stated behaviour counts as much as the code. Read the README, specs and API documents, and list
every rule they promise, with the document as `source`, even when you cannot find it in the code.
A promised rule with no code behind it is the most valuable item in the plan.

### 3. Flows and scenarios

When E2E or acceptance is active, trace journeys using
[references/scenarios.md](references/scenarios.md). Write each as a `flow` with a named scenario.
Use only selected levels to exercise those steps. Otherwise omit flow from the survey and
inventory and set `scenarios: []`.

### 4. Cases

Read [references/checklist.md](references/checklist.md). Give every item the cases its kind requires, at a
selected level that proves it, with an intent, and then the cases the checklist asks of what the item does:
a list endpoint is paged, an upload has a size limit, a job is retried.

Reuse existing tests. Inspect test files and runner configuration first. Use a listing only
when it is limited to the selection and cannot write project files or start services.
When a test already proves a case, add the case
with `status: "written"`, its `path` and `test_name`, so the write stage does not duplicate it. This
is the one time the plan stage sets those fields.

Exclude an item only with a reason a reviewer would accept, such as generated code or a vendored
file. "Too hard to test" is a skipped case with the reason, decided in the write stage.

### 5. Gate

Run from the project root, with the path of this skill's directory:

```bash
python3 <this skill>/scripts/suite.py check --plan <dir>/plan.json --stage plan
```

Fix every `FAIL` line by changing the plan, then run it again. Do not lower a count to make the gate
pass. If the count was wrong, search again and record the new search.

### 6. plan.md and summary

Write `<dir>/plan.md` in the user's language. Name the target, levels, stacks, proposed installs
and test locations. Show counts by kind and level, applicable scenarios with steps, omitted kinds
and exclusions with reasons. List deferred types, their reasons, acceptance criteria and execution limits. Include the limits from
survey.md and unresolved questions from `open_questions`. Commands belong in the run report.
Use the gate's counts in the chat summary.

## Output

```
PLAN OK
docs/tests/unit-integration-e2e-acceptance/plan.json  levels unit, integration, e2e, acceptance
                     items 47 (endpoint 21, screen 6, rule 5, state 2, role 3, flow 6, ...)
docs/tests/unit-integration-e2e-acceptance/plan.md    cases 118 (unit 31, integration 58, e2e 9, acceptance 20), 14 already written
to install: vitest, @playwright/test
excluded 2, open questions 1
```

Write `to install: nothing` when no tool is added.

`PLAN FAIL` with the remaining gate lines when you could not make the gate pass, and why.

## Rules

- Every number in `survey` comes from a search you ran in this session.
- Every item of an in-scope kind goes in the inventory, even when you plan to exclude it.
- If the request or the code leaves something open, such as which app is in scope or whether a
  database is available in tests, ask, or choose a sensible default and say so in plan.md.
- Never write test code or install anything here.
- Keep helper scripts and scratch files out of the project. Use a temporary directory of your own.
