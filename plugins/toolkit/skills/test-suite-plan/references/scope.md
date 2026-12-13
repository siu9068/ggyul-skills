# Choosing test levels

Resolve the code target (repository unless a path, app or package was named) separately from
test levels. "프로젝트 전체에 단위 테스트만" means unit across the repository.

Before surveying, installing, writing or running anything, use the levels the user named.
"전체 테스트", "all levels" and an explicit request to cover every level select all four.
Keep an explicit list or exclusion as given. If the request leaves the levels open, ask once
in the user's language and wait. Use a multi-select prompt if available, or accept numbers
and names in chat. For example:

> 어떤 테스트를 진행할까요? 여러 개를 골라도 됩니다.
> 1. 전체 (아래 네 종류)
> 2. 단위 (함수와 모듈의 로직)
> 3. 통합 (API, DB 등 구성 요소 간 연결)
> 4. E2E (브라우저나 실행 파일에서 사용자 동작)
> 5. 시나리오 (여러 단계에 걸친 상태 변화)
>
> 예를 들어 2, 3을 고르면 단위와 통합만 진행합니다.

Clarify incompatible answers or an ambiguous priority like "단위 위주로" before proceeding.
A choice sets scope. Approval to add files and dependencies comes after the plan.
Workers inherit the supplied selection. A request to continue a specific plan inherits its
levels unless the user explicitly chose a different set.

## One plan per selection

- Record top-level `levels` in canonical order `unit`, `integration`, `e2e`, `scenario`.
  A legacy plan without this field means all four. Keep its existing format when updating it.
- Use `docs/test` for all four. For a subset, append the selected names joined with `-`,
  e.g. `docs/test/unit` or `docs/test/unit-integration`. Call this directory `<dir>`.
  Pass `--plan <dir>/plan.json` to **every** suite.py command from the project root.
  Keep plan.md, report.md, runs/ (including red/) and stamp.json in that same directory.
  Keep test source files in the project's usual locations.
- Match the target in plan.md and `project.stacks[].path` as well as the levels.
  If another target occupies the path, use a distinct subdirectory for the named target
  and pass its exact path along.
  Survey a new selection even on a clean git diff. Reuse matching test code across selections,
  without copying old results or advancing another selection's stamp.
- For direct write or run requests use the matching plan path. If several match, ask which.
  With a different selection, leave the old plan intact. Writing needs a matching approved plan.
  For a run without a match, use a broader plan only as a read-only source of command hints.
