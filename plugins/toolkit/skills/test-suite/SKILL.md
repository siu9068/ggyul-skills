---
name: test-suite
description: >-
  Plans, writes and runs a whole project's tests (unit, integration, E2E, scenario) and reports:
  "프로젝트 전체 테스트 만들어줘".
  Tests an entire existing project in Python, Node/TypeScript, Rust or any other
  stack. It counts everything the product does (endpoints, screens, commands, jobs, rules, states,
  roles, flows), plans tests that leave none of it out, writes them in the project's own framework,
  runs every level, and writes a result report with the product bugs found. Use
  whenever the user wants a project covered by tests end to end: "이 프로젝트 테스트 전부 만들어줘", "테스트 코드가
  하나도 없는데 전체적으로 붙여줘", "E2E, 단위, 통합, 시나리오 테스트 계획 세우고 작성해서 돌려줘", "테스트 계획부터 결과 보고서까지",
  "set up full test coverage for this repo and run it". Use it even when the user names only some
  levels but means the whole project. Not for tests of one file, function or module (test-generator),
  one E2E story for a controller (e2e-generator), a plan with no code (test-suite-plan), running tests
  that already exist (test-suite-run), or pruning tests (test-audit).
---

# test-suite

Covers a whole project with tests in three stages. Each stage is its own skill, and one file,
`docs/test/plan.json`, carries the work between them.

| Stage | Skill | Produces | Gate, run from the project root |
|---|---|---|---|
| 1. Plan | `test-suite-plan` | `docs/test/plan.json`, `docs/test/plan.md` | `suite.py check --stage plan` exits 0 |
| 2. Write | `test-suite-write` | test code, `path`, `test_name` and a red proof on every case | `suite.py check --stage code` exits 0 |
| 3. Run | `test-suite-run` | `docs/test/runs/`, `docs/test/report.md` | `suite.py check --stage results` exits 0 |

`suite.py` is `<this skill>/../test-suite-plan/scripts/suite.py`. Call each stage with the Skill
tool. In a runtime without it, read that skill's `SKILL.md` (a sibling directory of this one) and
follow it. The stages hold the procedure. This file only orders them and checks what comes back.

## Flow

1. **Scope.** The whole repository unless the user named a part. Pass the scope and anything the
   user said about tools, databases or levels to stage 1. If `docs/test/plan.json` exists, this is
   an update: say so to each stage. Stages 1 and 2 then work only on what `suite.py changed`
   lists, which is what was added, changed or removed since the last finished run, plus whatever
   the gates still find missing. Stage 3 runs every test again, because a change in one file can
   break the tests of another, and brings those tests up to date itself. No stage is skipped: when nothing changed, each gate passes at once.

2. **Plan.** Call `test-suite-plan`. Continue on `PLAN OK` with the gate at exit 0. On `PLAN FAIL`,
   report its lines and stop.

3. **Approval.** Show the user the summary from `plan.md`: the stacks, the count per kind, the
   scenarios, cases per level, what will be installed, what is excluded, the open questions. Then
   stop and wait for a yes in this turn. The next stage adds files and dependencies to their
   project. A yes that comes with a change ("approved, but use the built in runner") is a yes: apply
   the change through stage 1, rerun its gate, and go on. A change without a yes goes through stage
   1 and back to this step.

4. **Write.** Call `test-suite-write`, passing that the plan was approved. Continue on `WRITE OK`
   with the gate at exit 0. On `WRITE PARTIAL`, call it again, naming the case ids in the gate's
   `FAIL` lines. If the same
   cases remain after a second pass, report them and continue to stage 3 with what exists. On
   `WRITE BLOCKED`, report the reason and stop.

5. **Run.** Call `test-suite-run`. `RUN OK` with the gate at exit 0 finishes the job, whether or not
   product bugs were found. On `RUN FAIL`, call it once more for the lines that remain, then report
   them. On `RUN BLOCKED`, report the reason and stop.

6. **Report.** Tell the user, from `docs/test/report.md`: cases run and passed, the product bugs
   with their locations, what was not tested and why, the command for each level, and the paths of
   `plan.md` and `report.md`. Product code was not changed, so the failing tests for product bugs
   stay failing until someone fixes the bugs. Say that plainly.

## Rules

- No stage is skipped and none is done from memory. A stage counts as done when its gate exits 0.
- Do not write tests or run them yourself in place of a stage.
- Product code is never changed by any stage. Two exceptions: a test module appended to the end of
  a source file in a language that keeps unit tests there, such as Rust, and the write stage's red
  proof, which breaks one file to see the tests fail and puts it back at once. If the user asks for
  the bugs to be fixed, that is a new task after the report.
- If something is open, ask, or choose a sensible default and say so.
