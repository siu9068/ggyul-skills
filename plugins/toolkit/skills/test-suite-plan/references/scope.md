# Choose test types before the survey

The target defaults to the repository. "프로젝트 전체에 단위 테스트만" selects unit across the repo.
Honor an explicit selection or an identified plan without asking again. If types are unspecified,
show the entire menu once in the user's language and wait. Use checkboxes when available.
If the UI only supports a single choice, accept free text with multiple numbers, names or groups.

> 어떤 테스트를 진행할까요? 여러 개를 고르세요. 예를 들어 `01, 02, 08, 12`, `B, D` 또는 `전체`로 답할 수 있습니다.
>
> A
>
> - 01 단위 테스트 (unit)
>
> B. 기능
>
> - 02 API 테스트 (api)
> - 03 통합 테스트 (integration)
> - 04 종단 간 테스트 (e2e)
> - 05 회귀 테스트 (regression)
> - 06 인수 테스트 (acceptance)
>
> C. 비기능
>
> - 07 보안 점검 (security)
> - 08 접근성 점검 (accessibility)
> - 09 호환성 테스트 (compatibility)
> - 10 성능 테스트 (performance)
> - 11 부하와 스트레스 테스트 (load-stress)
>
> D. 배포와 운영
>
> - 12 스모크 테스트 (smoke)
> - 13 롤백과 복구 점검 (recovery)

Use [environment selection](environments.md) for performance and capacity. An explicit latency or
performance measurement selects 10. Keep production observation outside the test selection.
An explicit request for maximum stable concurrency, capacity or 최대 동시 요청 수 selects 11
with [capacity measurement](capacity.md). Choosing 11, C or all alone keeps the bounded local
check. Preserve separate named subdirectories when the target or workload changes.

Map names to the ids in parentheses. Expand explicit exclusions before passing the remaining ids.
Clarify conflicts, unknown choices and vague priorities. For "시나리오" alone, ask whether they want
the running product (04), acceptance criteria (06), or both. A scenario describes steps within them.
From the project root, run the plan skill's helper with the resolved ids, numbers, groups or `all`:

```bash
python3 <test-suite-plan>/scripts/suite.py select 12,02 01 api
# {"levels": ["unit", "api", "smoke"], "dir": "docs/tests/unit-api-smoke"}
```

## Identify the project once

After selection, the planner or a standalone runner starts with this read-only command. Pass the
target directory relative to the project root and the chosen ids. Reuse its output across workers.

```bash
python3 -B <test-suite-plan>/scripts/discover.py --target . --levels unit api smoke
```

It reads manifest and path hints for JS/TS, Python, Rust, Go, JVM/Android and Swift packages.
It returns language, framework, runners, npm script names, selected script candidates and
up to ten matching file paths per type per package. These are leads, not exhaustive counts.
Check CI, package scripts, fixtures and runner filters for the selected packages. For missing,
ambiguous or unsupported stacks inspect their build files and tests directly. Do not execute
unreviewed commands. Avoid printing entire manifests, generated reports or passing logs.

Use the project's actual domain and delivery surface. For instance, test FastAPI contracts through
its router and dependency overrides, a Next.js page with the project's browser runner, a CLI
through its process and exit codes, and a mobile flow on its supported simulator. Choose the
runner per package. Do not impose browser tests on a CLI, or a database on an in-memory library.
Where a selected type has no applicable target, record why and keep the other selections.

## One plan per selection

- Use `version: 2` and the returned `levels` in menu order. Pass the target, levels and directory
  to each stage. Selection alone does not approve installations, writes or risky operations.
- Use `docs/tests/` for all 13. For a subset use the returned subdirectory. Call it `<dir>`.
  Pass `--plan <dir>/plan.json` to every plan-dependent suite.py command. Keep plan.md,
  report.html, report.md, stamp.json, runs/ (including red/, console logs and raw measurements), coverage/
  and any screenshots or traces there. Redirect runner defaults, including during proofs and retries.
  Keep test source, fixtures and runner configuration in the project's normal locations.
- Match the target in plan.md and `project.stacks[].path` too. If occupied by a different target,
  use a distinct named subdirectory inside the selection. Never overwrite another selection.
  Survey a new selection even on a clean diff. Reuse tests without copying results or stamps.
- Keep legacy `docs/test/` read-only. Old plans without levels mean unit, integration, e2e and
  scenario. Do not reinterpret them as all 13. For a new run resolve the desired types, reuse
  verified hints and create fresh artifacts under `docs/tests/`. Replan before writing from an
  old plan. Never run changed, ingest, stamp or report against the old path.
- Direct write needs a matching approved plan. For a direct run without a match, use broader
  plans only as command hints. Ask which plan if several match.
