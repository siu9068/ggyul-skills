---
name: artifact-build-verify
description: >-
  디자인 소스(Claude 아티팩트, Claude Design 캔버스, Figma, Open Design)에서 뽑은 스펙의 요구사항 R마다, 지금 레포의 구현이 그
  아티팩트를 충족하는지 판정한다. 플랫폼마다 빌드, 테스트, 앱 실행 스크린샷을 증거로 모으고, R 묶음마다 독립 판정 서브에이전트를
  병렬로 띄워 출처 페이지와 구현을 대조해 PASS, FAIL, UNVERIFIABLE과 근거, FAIL마다 갭 태스크를 리포트로 남긴다. 코드는 고치지
  않는다. 트리거: "아티팩트대로 다 구현됐는지 검증해줘", "피그마 시안이랑 지금 앱 화면 다 맞는지 확인해줘", "docs/specs/party-app.md
  요구사항 충족 여부 아티팩트 기준으로 판정해줘", "디자인 캔버스 페이지별로 구현 누락 찾아줘". 링크부터 구현, 재검증 반복까지 전체
  요청이면 `artifact-build` 경유. Do NOT use for: 스펙 문서 자체의 검토나 감사 (`spec-review`), 갭을 고치는 구현
  (`spec-implementer`), 디자인 품질 비평 (`design-review`), 컴포넌트 중복 감사 (`component-checker`), 아티팩트에서 스펙을 뽑는 일
  (`artifact-build-ingest`).
argument-hint: "<docs/artifact/<slug>/manifest.json> [라운드 번호]"
allowed-tools:
  - Read
  - Write
  - Grep
  - Glob
  - Bash
  - Agent
  - Skill
---

# Artifact Build: Verify

구현이 아티팩트를 충족하는지 R 단위로 판정한다. 입력은 `artifact-build-ingest`가 만든 매니페스트와 스펙이고, 출력은
라운드 리포트 하나다. 이 스킬은 코드, 스펙, 매니페스트를 고치지 않는다. 쓰는 파일은
`docs/artifact/<slug>/verify/r<N>/` 아래뿐이다. 판정과 수정을 한 손에 두면 판정이 수정하기 쉬운 쪽으로 기운다.

라운드 번호 `N`은 인자로 받는다. 없으면 `verify/` 아래 가장 큰 번호에 1을 더한다.

## 1. 대상 정하기

스펙의 `## 요구사항`에서 `[폐기]`가 아닌 R을 모두 모으고, 작업 표의 `분류`로 R마다 확인할 플랫폼을 정한다.
`풀스택`은 backend와 frontend 둘이다. 플랫폼마다 앱 루트가 실제로 있는지 본다 (모노레포면 `apps/api`, `apps/web`,
`apps/mobile/android`, `apps/mobile/ios`, standalone이면 `ROOT`). 앱이 없는 플랫폼의 R은 증거 수집 없이 FAIL이다.
근거는 "앱 루트 없음"이다.

## 2. 증거 수집 (플랫폼마다 병렬)

먼저 공용 인프라를 이 스킬이 직접 띄운다. backend가 대상이면 레포 루트에서 DB를 올리고(`docker compose up -d db`)
대기 중인 마이그레이션을 적용한 뒤 API 서버를 백그라운드로 띄우고 리스닝 PID를 적어 둔다. 명령은 `api-creator`가
적어 둔 것을 쓰고, 포트는 루트 `.env`의 `API_PORT`가 `.env.example`보다 앞선다. web, android, ios 화면이 이 API를
부르므로 플랫폼 에이전트보다 먼저 떠 있어야 하고, 에이전트는 이 서버를 멈추지 않는다. backend 에이전트도 서버를 새로
띄우지 않고 이 서버에 curl을 건다. 띄우기가 실패하면 그 출력이 backend의 빌드 증거이고, backend R은 FAIL이다.


플랫폼마다 **Agent 툴로 서브에이전트 하나**를 한 메시지에 전부 띄운다 (`model: "sonnet"`,
`subagent_type: "general-purpose"`). 프롬프트는 [references/templates.md](references/templates.md)의 증거 템플릿이다.
Agent 툴이 없는 런타임이면 같은 템플릿을 이 스레드에서 차례로 돌리고 그 사실을 리포트에 적는다.
에이전트는 그 플랫폼의 빌드와 테스트를 돌리고, 앱을 띄워 R이 가리키는 화면마다 스크린샷과 UI 덤프를 남긴다.

플랫폼당 하나인 이유: 에뮬레이터, 시뮬레이터, dev 서버, 포트는 공유 자원이다. 같은 기기를 두 에이전트가 동시에
몰면 서로의 화면을 찍는다. 판정은 기기가 필요 없으니 3에서 넓게 편다.

검증 명령은 지어내지 않는다. 레포 루트 `.claude/skills/` (없으면 `.codex/skills/`)의 해당 creator 스킬
(`api-creator`, `screen-creator`, `android-screen-creator`, `ios-screen-creator`)이 적어 둔 검증 명령을 읽어 쓴다.

## 3. 판정 (R 묶음마다 병렬)

R을 플랫폼과 화면(출처 페이지)으로 묶는다. 묶음 하나는 R 10개 안쪽이다. 묶음마다 서브에이전트 하나를 한 메시지에
전부 띄운다 (`model: "sonnet"`). 프롬프트는 [references/templates.md](references/templates.md)의 판정 템플릿이다.

판정 에이전트에게는 R 원문, 출처 페이지 파일, 코드 루트, 2의 증거만 준다. 구현 에이전트의 보고나 "완료했다"는 말은
주지 않는다. 판정자가 구현자의 주장을 보면 그 주장을 확인하는 쪽으로 읽는다.

판정 기준:

- **PASS**: 증거(명령 출력, 스크린샷, `file:line`)가 R의 모든 조건을 보여준다. 원문 글자는 글자 그대로 일치해야 한다.
- **FAIL**: 조건 하나라도 증거로 반박되거나, 있어야 할 증거가 없다. 빌드나 테스트가 실패한 플랫폼의 화면 R은 FAIL이다.
- **UNVERIFIABLE**: 이 환경에서 확인할 수단 자체가 없다 (실기기 전용 기능, 햅틱, 결제 실계정, 시뮬레이터 런타임 없음).
  확인을 안 해 본 것은 UNVERIFIABLE이 아니라 FAIL이다.

## 4. 리포트

판정 결과를 모아 `docs/artifact/<slug>/verify/r<N>/report.md`를 쓴다. 형식은
[references/templates.md](references/templates.md)의 리포트 형식이다. FAIL마다 `## 갭 태스크` 표에 행 하나를 만든다.
같은 화면의 FAIL 여러 개는 한 행으로 묶어도 된다. 갭 태스크 행은 스펙 작업 표와 같은 열이라, 호출자가 번호만 바꿔
스펙에 붙일 수 있다.

## 5. 게이트

```bash
python3 <이 스킬 디렉터리>/../artifact-build-ingest/scripts/coverage.py verify docs/specs/<slug>.md docs/artifact/<slug>/verify/r<N>/report.md
```

활성 R마다 판정 행이 있는지, FAIL마다 갭 태스크가 있는지 본다. 빠진 R은 그 R만 판정 에이전트를 다시 띄워 채운다.
재시도는 한 번이다. 그래도 빠지면 `VERIFY FAIL`로 끝낸다.

## 6. 정리

이 스킬이 띄운 프로세스(dev 서버, API 서버, 에뮬레이터, 시뮬레이터)를 전부 멈춘다. DB는 `docker compose stop`으로 볼륨을 남긴다. 실행 전부터 떠 있던 것은 건드리지 않는다.

## 출력

마지막 메시지는 이 형식이다.

```
VERIFY r<N> PASS=<a> FAIL=<b> UNVERIFIABLE=<c>
- report: docs/artifact/<slug>/verify/r<N>/report.md
- build: backend=<ok|fail|-> web=<..> android=<..> ios=<..>
- gap tasks: <개수>
```

FAIL이 0이면 첫 줄 끝에 `ALL PASS`를 붙인다. 매니페스트나 스펙이 없으면 `VERIFY BLOCKED: <없는 파일>`로, 5의 게이트를
재시도 뒤에도 못 넘기면 `VERIFY FAIL: <coverage.py 출력>`으로 끝낸다.
