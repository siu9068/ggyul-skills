---
name: test-suite-write
description: >-
  Use when a saved test-suite plan exists and the user wants its cases implemented in the
  project's test framework. "plan.json대로 테스트 코드 작성해줘", "승인된 API와 회귀 테스트 계획의 planned 케이스 구현해줘",
  "implement the approved test plan". Use test-suite for a project without a plan, test-suite-run
  for existing tests, test-generator for a single file and e2e-generator for one controller story.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent
---

# test-suite-write

Turns `<dir>/plan.json` into test code. Each case in the plan becomes one test, in the stack the
case names, at the level it names, and the case gets the `path` and `test_name` of that test.

The plan decides what is tested. You decide how, and the measure is simple: if someone breaks the
behaviour in the case's title, this test fails, and if nobody breaks it, the test passes every time.

## Before you start

1. Follow [the scope rules](../test-suite-plan/references/scope.md). Use the supplied plan
   and levels. If the requested selection differs, return `WRITE BLOCKED` and name the plan
   needed. `<dir>/plan.json` must exist and pass
   `python3 <this skill>/../test-suite-plan/scripts/suite.py check --plan <dir>/plan.json --stage plan`. If it is missing or
   fails, stop and say so: `WRITE BLOCKED: no valid plan`. Run test-suite-plan first.
2. This skill adds test files, may install dev dependencies, and edits test configuration and the
   dev dependency section of the manifest. Show the user
   what will be installed and where tests will go, and wait for approval. If the user already approved
   this exact plan, proceed without asking again, including on direct invocation.
3. Apply [the selected type criteria and limits](../test-suite-plan/references/types.md)
   to every command. Skip deferred types. If prerequisites change, return to planning for
   the affected types before running them. Keep proof logs and measurements in `<dir>/runs/`.
4. For every staging measurement and all [capacity cases](../test-suite-plan/references/capacity.md),
   keep the live command opt-in. Use only offline fixtures for all write-stage checks,
   including trials and proofs. Verify limits, termination, recovery and sample recording.
5. Check where the selected tests would connect. Read the test configuration and environment files. Tests
   create and delete data, so they may only reach an instance you can show is disposable: an
   in-memory store, a container the tests start, or a local database named for testing. A URL that
   points elsewhere, or a localhost port you cannot account for (it may be a tunnel to a shared
   database), means stop and ask.

## Workflow

### 1. Learn the house style

Read three or four existing tests per stack, the test configuration, and the fixtures or factories.
New tests go where the old ones are, are named the same way and use the same helpers. With no
existing tests, follow the stack reference.

Read only the matching reference per verified stack, and [references/levels.md](references/levels.md):

- Python: [references/python.md](references/python.md)
- Node and TypeScript: [references/node.md](references/node.md)
- Rust: [references/rust.md](references/rust.md)
- Anything else: [references/other.md](references/other.md)

### 2. Set up what is missing

Install only approved tools for the selected cases marked `"install": true` in `project.stacks` as dev dependencies, with the
project's package manager, and record them in the manifest's dev section so the next person gets
them too. Install no tool the plan did not list. The project's own dependencies are not tools:
when it has no environment yet, create one and install them. If another tool is needed, update the plan and get approval before installing it.

Use the smallest configuration that runs the selected tests. Verify each command's collected
tests against the target and level using paths, markers or runner filters. A shared command like
`npm test` may collect other levels. If isolation is impossible, return `WRITE BLOCKED` before
running it. Use only selected cases for trial runs and proof controls. Record one command per active level in
`project.stacks[].commands`, written in full so the run stage can execute it from the project root
as is: it changes into the stack's directory when needed, runs only that level in scope, does not
stop at the first failure, and writes the runner's machine readable result to
`<dir>/runs/<stack>-<level>.xml` (`.txt` for `cargo test`). Create `<dir>/runs` now. The
stack reference gives the flags. A level may have a list of commands when one cannot cover it, each
with its own result file (`<stack>-<level>-2.xml`). Write shared fixtures once: the app under test, a clean database per test, a logged in
client per role, data factories.

### 3. Write the cases

On an update, write only the cases that are `planned`, and in step 4 prove only the cases that have
no `red`. The code gate names both. A `planned` case that already has a `path` and `test_name` was
retitled: rewrite that test in place for the new title. Tests that are written and proven stay as
they are.

Write shared fixtures first, then the selected levels, high risk cases first. For each case:

1. Read the code the case covers. The assertion comes from what the code is supposed to do: the
   case title, the plan, the spec, a validation schema, an error mapping. When the code and the
   stated behaviour disagree, write the test for the stated behaviour and let it fail. That is a
   found bug, and the run stage reports it.
2. Write the test. One behaviour per test, named after the case title. Every test name is unique
   in the project and written out as a literal in the file, because the gate looks for the name in
   the file and results are matched to cases by name. A name built in a loop or a template is not
   found. Where the language limits names to
   identifiers, prefix the case id: `tc045_duplicate_loan_is_refused`.
3. Run what you just wrote, a file or a small batch at a time. If a test fails because the test is
   wrong, fix the test. If it fails because the product is wrong, leave it failing and list it in
   your output. The run stage classifies it.
4. Set `status: "written"`, `path` and `test_name` (the name as the runner prints it).

On a large plan, give each stack or module to a subagent with this skill, the stack reference and
its list of case ids, after you have written the shared fixtures. Subagents do not edit `plan.json`.
They return `{case id, path, test_name}` rows and the ids they left failing, and you merge them.

When a case cannot be written without changing product code, such as a clock that cannot be
replaced or a private function with no seam, set `status: "skipped"` with a `skip_reason` that names
the change needed. If a type loses its last live case, return to planning to defer it and recalculate the
active inventory and commands. If that leaves an item with no live case, the gate will ask for `exclude` on the
item. Write the reason there too.

### 4. Prove every test can fail

A test that passes whatever the product does looks the same in a green run as a good one. So every
test is seen failing once, with the product broken, before it counts. This covers every live case:
the ones you wrote, the existing tests the plan registered, and characterization cases.

Work one break at a time in an isolated temporary copy outside the project. Include current
uncommitted code, new tests and their configuration. Verify the runner loads this copy and uses
disposable services. Keep the original working tree intact.

1. In the copy, make the smallest change that removes the behaviour in the title, such as flipping
   a condition or dropping a guard. Keep startup working.
2. Run the affected tests with at least one independent test in the same selection that should
   stay green. If no control exists, add a meaningful boundary case within scope or report
   `WRITE PARTIAL`. Check the failing assertion against the intended break. Save the runner output
   under `<dir>/runs/red/<stack>-<item id>-<n>.xml` (`.txt` for cargo).
3. Bring only the proof log back to the project. Discard the break before the next proof and
   clean up the temporary copy even on failure.
4. On each case whose test failed in that file, set
   `"red": {"log": "<dir>/runs/red/api-EP-012.xml", "break": "loans.service.ts:58 중복 대출 검사를 뺐다"}`.

A test that stayed green under the break does not test the behaviour: rewrite it and repeat. One
break serves every case it turns red. A case on another branch of the item needs a break of its own.
A test that already fails because of a product bug needs no break: record a run in which it fails
and others pass, as `<stack>-bug-<n>.xml`, and say in `break` that the product is already broken
there.

A red log is never overwritten while a case still points at it: a new break gets the next `<n>`.
When you finish, remove only unused proof logs created in this pass.

### 5. Gate

```bash
python3 <this skill>/../test-suite-plan/scripts/suite.py check --plan <dir>/plan.json --stage code
```

Fix every `FAIL` line. Check staging and capacity commands offline only. Within the approved
limits, run each other recorded command once to see that it works as written and
collects the tests you wrote. Skip that when this pass wrote no test and changed no command. The
classified run and the report belong to test-suite-run.

## Output

```
WRITE OK
cases written 104, already existed 14, skipped 3
files: 22 new under apps/api/test, 6 new under apps/web/e2e
installed: vitest, @playwright/test
failing, likely product bugs: TC-045, TC-081
```

Write `installed: nothing` when nothing was added.

`WRITE PARTIAL` with the gate lines that remain when you stopped early, and `WRITE BLOCKED` with the
reason when you did not start.

## Rules

- Never change product code, including to make it testable. Record what would be needed. In a language
  whose unit tests live in the source file, such as Rust, you may append a test module to the end of a product file and touch nothing above it. Run step 4 only in the temporary copy.
- Every test holds an assertion in its own body, or calls a helper whose name starts with `assert`
  or `expect`. The gate refuses a body with no assertion, or with only ones that cannot fail
  (`assert True`, `expect(1).toBe(1)`), and a test with no red proof.
- Never weaken an assertion, delete a test, or mark one expected to fail to get a green run.
- No test depends on another test's leftovers, on the clock, on random values without a seed, on
  the network, or on the order of an unordered result.
- Mock at the edge of the process. The code under test and the layers between it and the edge run
  for real. A fake of an external system answers with the shapes the real one documents.
- Assert what a caller can observe: the response, the stored data, the message sent. Do not assert
  private calls, log text or exact error wording unless the wording is itself a published contract.
- A test that needs a secret reads it from an environment variable and is skipped with a clear
  message when it is absent. Name the variable in your output. Never write a value into the project.
- Keep login state files and other test artifacts out of version control.
- No secrets in test code. Use values that are obviously fake. Fixture credentials the product
  itself ships for development are fine.
- Keep helper scripts and scratch files out of the project. Add the caches and environments your
  tools create (`.venv`, `__pycache__`, `.pytest_cache`, `node_modules`, `target`) to `.gitignore`
  when they are not there, and name every other new file, such as a lock file, in your output.
- If something is open, such as which database to use in tests, ask, or choose a sensible default
  and say so in the output.
