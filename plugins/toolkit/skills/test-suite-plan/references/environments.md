# Performance measurement by environment

Use this guide for latency, throughput and capacity (types 10 and 11). Planning and
report-only requests send no traffic and require no login. Preserve the selected environments.
Default to local when none was named. Never substitute a local result for another environment.

## Resolve access once

First use the request, existing plan, project documentation, test configuration, fixtures,
seed scripts and names of configured credentials. Keep secret values out of model context,
commands, plans, screenshots and logs. For authenticated work use an existing authorized
session or a secret supplied through the project's credential mechanism. Never ask anyone
to paste a password, token, cookie, private key or MFA code.

- Local. Resolve the local command, disposable services, free port, base URL and seeded
  test identity from the project. Use synthetic fixtures. Skip the remote questionnaire.
  Verify isolation even for localhost. If blocked, ask only about the unresolved prerequisite
  or missing workload, acceptance criterion or approval. Do not infer approval for load.
- Staging. Identify the project-owned staging URL, version, isolated dependencies,
  test tenant, seed/reset method and differences from production. For authenticated journeys
  identify a dedicated test account by alias, minimum role and secure access method.
  Public routes need no account. State the agreed workload, data size, baseline, p95 and
  error budgets, window, request/rate/time limits, monitoring, stop criteria and cleanup.
  Use [capacity.md](capacity.md) for sustained concurrency. Shared staging is ineligible for
  active measurements. Keep live staging calls out of proofs, retries and coverage runs.
- Production. Plan read-only observation of existing traffic from an approved dashboard
  or sanitized export. Identify the service or domain, route filters, version and replica
  count, time zone, representative normal and peak windows, bucket size, sampling and SLOs.
  Request only read access to telemetry when necessary. No application login, probes,
  traffic generation or production test commands. Do not create a production capacity profile.

Ask once in the user's language for only the missing details that affect the requested plan
or run. Reuse answers across workers. Access details do not authorize execution. For a
plan-only request leave execution-only access pending. If staging and production are
both requested, ask the relevant questions together and keep the answers distinct. If questions are unavailable, record
unresolved items and continue with the independent parts. Adapt these questions individually.

- 스테이징 기본 주소와 측정할 API 또는 사용자 흐름은 무엇인가요? DB와 외부 연동도 테스트 전용인가요?
- 로그인이 필요하면 테스트 계정 별칭, 권한, 테넌트와 사용할 로그인 방식이나 비밀 관리 항목 이름을 알려주세요. 비밀번호와 토큰은 보내지 마세요.
- 운영 지표는 어느 서비스나 도메인의 어떤 대시보드 또는 익명화된 자료에서 확인할까요? 평시와 피크 시간대, 시간대 기준, 읽기 권한을 확인할 방법도 알려주세요.
- 응답 지연과 오류율 기준은 무엇인가요? 스테이징에서 허용한 실행 시간대, 동시 요청 수, 초당 요청 수, 총 요청 수, 최대 실행 시간과 중단 조건은 어떻게 되나요?

## Separate plans and evidence

Write the observation plan in `docs/tests/performance/production/plan.md` for a standalone
production request. Include scope, metric sources, access prerequisites, comparison windows,
decision criteria and unknowns. Return that plan directly. Do not create runner artifacts
or apply test gates to observation alone. For mixed work keep an observation section separate
from executable cases and gate only the requested runnable environments. Keep staging and
local artifacts in separate named target directories when both are selected.

For each comparable time window record request count, observed in-flight concurrency if
available, RPS, mean, p95, observed maximum, error and timeout rates, resource saturation
and recovery if observed. Note missing metrics. Compare the busiest compliant window with
the first observed budget breach using matching workload and deployment conditions. Keep
production observations separate from staging measurements. Never convert RPS to simultaneous
users, average percentiles, or present a traffic peak as a tested capacity limit.
