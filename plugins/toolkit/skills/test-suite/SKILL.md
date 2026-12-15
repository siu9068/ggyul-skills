---
name: test-suite
description: >-
  Use when the user wants project-wide tests created for all or selected test types, including
  requests to plan, implement, run and report on a repository or application. "이 프로젝트 테스트 붙여줘",
  "프로젝트 전체 테스트 만들어줘", "이 레포 단위 테스트만 작성하고 돌려줘", "API, 접근성, 스모크 테스트만 계획부터 결과 보고서까지",
  "set up full test coverage for this repo". For a single file or function use test-generator,
  for one controller story use e2e-generator. Plan only, implementing a saved plan, and running
  existing tests belong to test-suite-plan, test-suite-write and test-suite-run respectively.
  "최대 안정 동시 요청 수를 측정하는 부하 테스트를 만들어서 보고해줘".
---

# test-suite

## Choose test types first

Route measurement plans without execution to test-suite-plan. For performance or capacity
apply [environment selection](../test-suite-plan/references/environments.md) first. Keep production
observation outside the executable workflow and pass resolved access requirements to workers.

Before the survey, follow [the shared selection rules](../test-suite-plan/references/scope.md).
When types are unspecified, present the complete 01 to 13 multi-select menu and wait.
Resolve the selection with `suite.py select`. Keep all artifacts under `docs/tests/`.
Honor explicit choices immediately. Reuse the stack discovery from planning and the generated
tables from reporting. Pass file paths and short summaries between workers instead of full logs. Pass the target, ordered `levels`, `<dir>/plan.json` and any
tool or environment constraints to every worker. Never broaden the selection on retry.
For explicit capacity requests pass the [approved profile](../test-suite-plan/references/capacity.md)
through all stages. Require separate scope approval for the load itself. Never automatically
repeat staging measurements or bounded load, including on a failed gate. Report the highest stable step and any open bound.

## Workflow

Use the Skill tool for each stage, or read its sibling `SKILL.md` and follow it when that tool
is unavailable. Run each gate from the project root with
`python3 <this skill>/../test-suite-plan/scripts/suite.py check --plan <dir>/plan.json --stage <stage>`.

| Worker | Output in `<dir>` | Gate | Success |
|---|---|---|---|
| `test-suite-plan` | plan.json, plan.md | plan | PLAN OK |
| `test-suite-write` | test paths, names and red proofs in plan.json | code | WRITE OK |
| `test-suite-run` | runs/, report.html, report.md | results | RUN OK |

1. Call `test-suite-plan`. Verify the returned levels and target match the request and the gate
   exits 0. On `PLAN FAIL`, show the remaining problems and stop.
2. Show the selected levels, stacks, counts by kind and level, applicable flows, proposed installs,
   exclusions, deferred types, execution limits and open questions. Wait for approval before writing tests or installing dependencies.
   If the user changes the plan, repeat planning and its gate. An explicit approval with a change
   covers that change. Otherwise show the revised plan for approval.
3. Call `test-suite-write` with approval. Retry `WRITE PARTIAL` once with the unresolved case ids.
   If the code gate still fails, report those gaps and stop. Do not send an incomplete plan to run.
4. Call `test-suite-run` for all tests in the selection, even on an update with no changed files.
   Retry `RUN FAIL` once excluding staging and load-stress. Stop on any blocked stage and give the reason.
5. Report the scope, deferred types and reasons, cases run and passed, product bugs with locations, untested items and reasons,
   commands and paths of plan.md, report.html and report.md. A passing results gate means the run was classified.
   Product bugs remain failing until fixed separately.

Keep product code intact. The write stage may append a language-native test module, such as
Rust's `#[cfg(test)]`. Perform destructive red proofs only in an isolated copy.
