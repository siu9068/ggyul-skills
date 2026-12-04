---
name: artifact-build
description: >-
  디자인 소스 링크 하나(Claude 아티팩트, Claude Design 캔버스, Claude Docs, Figma, Open Design)를 받아 앱을 처음부터 완성까지
  끌고 가는 오케스트레이터. claude.ai 채팅 링크(`claude.ai/chat/...?artifact=...`)나 아티팩트 링크를 붙여넣고 그대로 만들어 달라는 요청이면
  링크가 문서인지 캔버스인지 확인하는 일까지 이 스킬이 맡으니 docs 도구로 먼저 가지 말고 이 스킬을 켠다. 모든 페이지를 읽어 스펙을 만들고, 프로젝트가 아직 없으면 project-setup 질문지만 사용자에게 묻고 세팅한 뒤,
  나머지 결정은 자동승인 게이트가 내리며 api-creator, screen-creator, android-screen-creator, ios-screen-creator로 병렬 구현하고,
  아티팩트 기준 검증에서 FAIL이 0이 될 때까지 갭을 고치고 다시 검증하기를 반복한다. 트리거: "이 아티팩트 링크대로 앱 만들어줘",
  "claude.ai/artifact/... 이거 보고 완성까지 자동으로 개발해줘", "피그마 링크 줄게 백엔드랑 안드로이드 iOS까지 다 만들어", "디자인
  캔버스에 작업목록까지 있으니 끝까지 구현하고 검증해줘", "Open Design 시안대로 처음부터 끝까지". Do NOT use for: 링크 없이 스택만
  세팅 (`project-setup`), 이미 있는 스펙 문서 구현 (`spec-implementer`), 한 줄 요청 구체화 후 구현 (`feature-builder`), 아티팩트에서
  스펙만 뽑기 (`artifact-build-ingest`), 검증만 (`artifact-build-verify`), 레퍼런스로 토큰만 (`design-system-import`).
argument-hint: "<디자인 소스 URL> [ROOT]"
allowed-tools:
  - Read
  - Write
  - Edit
  - Grep
  - Glob
  - Bash
  - Agent
  - Skill
  - Artifact
  - AskUserQuestion
  - TodoWrite
---

# Artifact Build

링크 하나로 앱을 완성한다. 사용자에게 묻는 것은 project-setup의 Phase 0 질문지 하나뿐이다. 프로젝트가 이미 세팅돼 있으면
그것도 없다. 나머지 결정은 아티팩트를 근거로 자동승인 게이트가 내리고, 근거가 없는 결정은 권장값으로 가며 `assumed`로 남긴다.
사용자는 끝에 무엇이 가정이었는지를 보고 받는다.

이 스킬은 절차를 갖지 않는다. 단계마다 아래 표의 스킬을 **Skill 도구로 호출**하고 게이트만 본다. Skill 호출이 없는
런타임이거나, Skill 도구가 그 이름을 찾지 못하면 (같은 세션에서 방금 생성된 creator가 그렇다) 그 스킬의 `SKILL.md`를
그 자리에서 읽고 그대로 따른다. 모든 명령은 `ROOT`에서 돌리고, 모든 호출에 `ROOT`를 절대경로로 넘긴다.

## 흐름 (이 표를 TodoWrite로 올린다)

| # | 단계 | 호출 | 게이트 | 실패 시 |
|---|---|---|---|---|
| 1 | 수집 | `artifact-build-ingest` | 마지막 메시지가 `INGEST OK` | `BLOCKED`는 이유와 사용자가 할 일을 보고하고 정지. `FAIL`은 한 번 재호출, 또 실패하면 정지 |
| 2 | 세팅 | `project-setup` (건너뛸 수 있음) | 필요한 creator가 전부 레포 루트에 있음 | 없는 creator와 실패한 project-setup 단계를 보고하고 정지 |
| 3 | 구현 | `spec-implementer` 자동승인 모드 | spec-implementer 최종 보고가 나옴 | 2의 하드 블록 보고면 정지. 실패, 건너뜀, 계획과 달라진 태스크는 4가 FAIL로 잡으므로 그대로 진행 |
| 4 | 검증 | `artifact-build-verify` | 마지막 메시지가 `VERIFY r<N> PASS=` | `BLOCKED`, `FAIL`이면 정지 |
| 5 | 재귀 | (이 스킬) | 아래 종료 조건 | |

## 0. 입력

URL과 `ROOT`(기본값은 현재 디렉터리)를 받는다. URL이 없으면 묻는다. 이 질문은 질문지 밖이지만, 입력이 없으면 시작할 수 없다.

## 1. 수집

`artifact-build-ingest`를 URL과 `ROOT`로 부른다. `INGEST OK` 블록에서 매니페스트 경로와 스펙 경로를 가져온다.
플랫폼 근거, 앱 이름, `design_refs`는 블록이 아니라 **매니페스트 파일**에서 읽는다. 블록은 요약이다.

## 2. 세팅

필요한 creator는 스펙 작업 표의 `분류` 열이 정한다. spec-implementer가 그 열로 위임하므로 같은 출처를 봐야 둘이 어긋나지
않는다: backend는 `api-creator`, frontend는 `screen-creator`, 풀스택은 둘 다, android는 `android-screen-creator`,
ios는 `ios-screen-creator`, macos는 `macos-screen-creator`. `기타`는 creator가 필요 없다. creator마다 확인한다.

```bash
cd <ROOT>; grep -LE '\{\{[A-Z_]+\}\}' .claude/skills/<creator>/SKILL.md .codex/skills/<creator>/SKILL.md 2>/dev/null
```

경로가 하나라도 찍히면 있는 것이다. 생성기가 못 채운 슬롯(`{{PROJECT_NAME}}` 같은 대문자 자리표시자)이 남은 파일은
없는 것으로 친다. JSX의 `style={{...}}`는 슬롯이 아니라서 이 패턴에 걸리지 않는다.

**전부 있으면 project-setup을 건너뛰고 3으로 간다.** 이미 세팅된 프로젝트에 체인을 다시 거는 것은 시간만 쓰고,
생성기 단계가 사용자 손을 탄 creator를 덮어쓸 위험이 있다.

하나라도 없으면 `project-setup`을 부르며 이 문장을 넘긴다. 값은 전부 매니페스트에서 채운다.

> ROOT=`<ROOT 절대경로>`. Phase 0 되읽기 승인을 체인 전체 사전 승인으로 친다.
> 아티팩트 `<소스 URL>`에서 정해진 값: backend=`<value와 evidence>`, web=`<..>`, android=`<..>`, ios=`<..>`,
> 앱 이름=`<..>`. Phase 0 인터뷰는 평소대로 하고, 이 근거로 정해지는 값은 묻지 말고 증거로 되읽어라. value가 null인 것만 묻는다.
> `DESIGN_REFS`는 `<매니페스트 design_refs를 ROOT/docs/artifact/<slug>/ 기준으로 푼 절대경로들>`이고, 소스가 Claude
> 아티팩트면 그 URL도 넣는다. `FE_GUIDE`는 아니오.
> `ROOT`의 `docs/artifact/`, `docs/specs/`는 artifact-build가 쓴 입력이고 기존 앱이 아니다.

project-setup은 이미 있는 앱 단계를 자기 skip-if로 건너뛰므로, 일부만 세팅된 레포에도 그대로 부른다. Phase 0
질문은 그대로 사용자에게 보이고 답을 기다린다. 이 스킬에서 사용자가 답하는 유일한 자리다. Android SDK 라이선스처럼
사용자만 할 수 있는 일도 project-setup이 그 자리에서 함께 알린다.

project-setup이 끝나면 위 `grep`을 다시 돌린다. 여전히 없는 creator가 있으면 정지한다. creator 없이 구현하면
에이전트가 프로젝트 컨벤션을 모른 채 자기 식으로 코드를 짠다.

## 3. 구현

첫 라운드의 대상 태스크를 정한다.

- project-setup을 건너뛰지 않았으면 (새로 세팅한 레포) 작업 표 전체.
- 건너뛰었으면 (이미 세팅된 레포) 먼저 4를 라운드 `0`으로 한 번 돌린다. 그 리포트에서 판정이 전부 PASS인 R만 채우는
  태스크는 이미 끝난 것이고, 나머지 태스크가 대상이다. 이미 있는 화면을 다시 만들지 않으려는 것이다. 대상이 없으면 완료다. r0 리포트의 갭 태스크는
  스펙에 붙이지 않는다. 작업 표가 이미 그 일을 담고 있다.

`spec-implementer`를 부르며 이 문장을 넘긴다.

> ROOT=`<ROOT 절대경로>`. 스펙 `docs/specs/<slug>.md`를 자동승인 모드로 구현해라. 소스 매니페스트는
> `docs/artifact/<slug>/manifest.json`이다. 대상 태스크: `<T 번호 목록>`.

## 4. 검증

`artifact-build-verify`를 `ROOT`, 매니페스트 경로, 라운드 번호 `N`으로 부른다 (기준 검증은 0, 구현 뒤 첫 검증은 1).
첫 줄의 `PASS=`, `FAIL=`, `UNVERIFIABLE=` 값을 라운드 기록으로 남긴다.

## 5. 재귀

종료 조건을 위에서부터 본다. `F(N)`은 라운드 `N`의 FAIL 수다.

1. `F(N) = 0`이면 완료.
2. 구현 뒤 검증이 다섯 번째(`N = 5`)면 정지.
3. `N >= 3`이고 `F(N) >= F(N-1) >= F(N-2)`면 정지. 두 라운드 내리 줄지 않았으면 같은 갭을 같은 방법으로 다시 시키는 셈이다.

계속할 때는 리포트의 `## 갭 태스크` 행을 스펙 `## 작업` 표 끝에 붙인다. `G` 번호를 스펙의 다음 `T` 번호로 바꾸고,
`선행`에 적힌 `G` 번호도 같이 바꾼다. `웨이브` 목록 끝에 차수를 더한다: 갭에 backend가 없으면
`- <k>차 (검증 r<N>): <전부>` 한 줄, 있으면 `- <k>차 (검증 r<N>): <backend 갭>`과
`- <k+1>차 (검증 r<N>): <나머지>` 두 줄. 붙인 뒤 ingest의 게이트를 다시 돌린다.

```bash
cd <ROOT>; python3 <이 스킬 디렉터리>/../artifact-build-ingest/scripts/coverage.py docs/artifact/<slug>/manifest.json docs/specs/<slug>.md
```

통과하면 붙인 T 번호들을 대상 태스크로, `N`을 하나 올려 3으로 간다.

## 최종 보고

```
artifact-build 완료 | 정지 — <소스 URL> → <ROOT>

| 라운드 | 대상 태스크 | PASS | FAIL | UNVERIFIABLE |
|---|---|---|---|---|
| r1 | 전체 (T1~T24) | 61 | 9 | 2 |
| r2 | T25~T29 | 70 | 0 | 2 |

- 세팅: project-setup 건너뜀 (creator 4개 이미 있음) | project-setup 결과 표 요약
- 스펙: docs/specs/<slug>.md / 마지막 검증: docs/artifact/<slug>/verify/r<N>/report.md
- assumed 결정: <docs/artifact/<slug>/decisions.md와 project-setup 보고의 assumed 항목, 한 줄씩>
- UNVERIFIABLE: <R 번호와 이유>
- 정지했다면: 남은 FAIL R과 가장 작은 다음 행동
```

보고 전에 이번 실행에서 띄운 오래 도는 프로세스가 남지 않았는지 루트 `.env`의 `API_PORT`, `WEB_PORT`에
`lsof -nP -iTCP:<포트> -sTCP:LISTEN`으로 확인한다. 이 스킬은 커밋하지 않는다.
