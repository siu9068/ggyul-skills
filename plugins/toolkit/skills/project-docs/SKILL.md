---
name: project-docs
description: >-
  프로젝트 코드를 근거로 개발 문서 26종과 선택한 CSV 밸리데이션 문서 17종을 작성하고 관리한다.
  /project-docs 하나로 전체 또는 일부 작성, 중단한 작업 재개, 개발 중 변경 반영, 자동 갱신 설정, 릴리스별 버전 보관을 요청할 때 쓴다.
  PRD, IA, 화면 흐름, API, ERD, 시험 계획과 추적표를 연결한 로컬 HTML과 Markdown을 만든다.
  README 한 장 작성이나 원격 캔버스 게시는 별도 작업이다.
argument-hint: "[update | setup on|off | version [이름] --at 태그] [--scope dev|all] [--only 키,키] [--all] [--out 폴더]"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Grep
  - Glob
  - Skill
  - Agent
  - Task
  - SendMessage
  - TodoWrite
  - AskUserQuestion
---

# Project Docs

프로젝트 레포에서 실행한다. 내용의 정확성이 최우선이다. 구현 사실, 요구사항, 시험 기대값과 실제 결과를 구분한다.
근거 없는 단정, 원본과의 불일치, 미수행 시험의 판정이 하나라도 있으면 점수와 무관하게 검토 실패다. 상위 오류를 발견하면 그 문서와 이미 작성된 모든 사용처를 다시 검토한다.
내용을 빠뜨리지 않으면서 서술형 문장을 표와 다이어그램으로 바꾸고, 부제, 괄호 부연, 설명 문단 같은 군더더기를 남기지 않는다.
특정 도메인에 묶인 문서 구조를 만들지 않는다. 문서 종류와 칸은 어느 프로젝트에나 같고, 내용만 그 레포에서 온다.
기준은 [references/docs.md](references/docs.md)의 "가독성 규칙"과 "다이어그램 규칙"이다. 서브에이전트 지시문은 [references/subagent-prompts.md](references/subagent-prompts.md)에 있다.

`BASE`는 이 스킬 디렉터리, `OUT`은 출력 폴더(기본 `<ROOT>/docs/project-docs`), `DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다.
`DS`는 셸 변수에 넣지 말고 매번 전체 명령으로 쓴다. zsh는 변수 안의 공백을 나누지 않는다.

## 요청 구분

`/project-docs`와 자연어 요청 모두 아래 기준으로 처리한다. 하위 절차는 링크한 SKILL.md를 읽어 직접 수행하거나 같은 이름의 스킬을 호출한다. 명시한 `--out`을 레포 루트 기준의 절대경로로 바꾸어 모든 절차에 그대로 전달한다.

| 요청 | 실행 |
|---|---|
| 처음 작성, 전체 재작성, 미완료 세트 이어 쓰기 | 아래 1~4절. 처음부터 다시 쓰라고 한 경우만 `--all` |
| 특정 문서만 작성 | `--only 02,08`처럼 지정한 키를 작성하고 기존 사용처는 재검토. V 문서를 요청하면 범위는 `all` |
| `update`, 코드 변경 반영, 기존 세트의 일상 갱신 | [변경 갱신](../project-docs-update/SKILL.md). 최초 작성이면 아래 1절부터 |
| `setup on`, `setup off`, 개발할 때마다 문서도 함께 관리 | [자동 갱신 설정](../project-docs-setup/SKILL.md). 최초 작성과 설정을 함께 요청했다면 작성 후 설정 |
| `version v2 --at v1.1.0`, 릴리스 단위로 보관 | [버전 관리](../project-docs-version/SKILL.md) |
| 검사만 요청 | [전체 검증 절차](references/run.md#전체-검증)를 따른다. 원본은 재작성하지 않는다 |

명시한 경로가 없으면 기본 폴더를 우선한다. 기본 폴더가 없고 `docs/*/docs-state.json`이 하나면 그 폴더를 쓴다. 후보가 여러 개면 대상부터 확인한다.
`project/`의 보드가 원본이다. `html/index.html`에서 읽고 `md/`는 검색에 쓴다. 원격에 게시하거나 커밋하지 않는다.

## 역할 분담

| 누가 | 하는 일 | 하지 않는 일 |
|---|---|---|
| 오케스트레이터 | 선택 받기, 계획, 서브에이전트 실행, 상태 기록, `canvas.json`, 00의 작성 상태 칸, 마무리, 보고 | 문서 본문 작성 |
| 작성 서브에이전트 | 자기 문서의 보드 파일 | 다른 문서 보드, `canvas.json` |
| 검토 서브에이전트 | 한 문서의 판정 | 파일 수정 |

## 1. 선택

`OUT/docs-state.json`이 있으면 거기 적힌 범위와 자동 갱신 값을 쓰고 묻지 않는다. 인자로 `--scope`가 오면 그 값으로 바꾼다. 기존 개발 문서에 CSV를 추가하면 `DS config --scope all`을 먼저 실행한다.
처음에는 사용자가 이미 정한 값을 적용하고 필요한 선택만 한 번에 묻는다. CSV 포함 요청이나 V 키 지정은 `all`이다. `--only`로 지정한 문서만 만들 때는 범위를 묻지 않는다.

| 질문 | 선택지 |
|---|---|
| 생성 범위 | 개발 문서만 (00~25와 제공받아야 하는 정보) / CSV 포함 전체 (V01~V15 더함) |
| 자동 갱신 | 기능 추가, 수정, 버그 픽스 때마다 문서도 갱신하도록 세팅 / 세팅하지 않음 |
| 문서 버전 | 버전 없이 하나의 세트로 계속 / v1부터 버전 관리 |

비대화형 실행에서 지정하지 않은 값은 개발 문서만, 자동 갱신 없음, 버전 없음으로 둔다. 기존 상태에서 범위만 바꾸려면 `DS config --scope dev|all`을 쓴다.

신규 세트는 규칙 설치가 끝날 때까지 자동 갱신을 끈 상태로 시작한다. 기존 세트에는 `init`을 다시 실행하지 않는다.

```bash
DS init --scope dev|all --auto-update no [--version v1]
```

## 2. 계획

```bash
DS plan              # 없는 문서, 근거 경로가 바뀐 문서, 그 문서를 근거로 쓰는 문서
DS plan --only 15,18 # 사용자가 문서를 지목했을 때
DS plan --all        # 전체 재작성
```

출력의 `pass1`이 1차, `pass2`가 2차, `why`가 문서별 이유, `target_commit`과 `target_tag`가 기준 릴리스다.
태그가 없으면 `target_tag`가 null이고 문서의 기준 릴리스 태그는 "기록 없음"이다.
중단 후에는 같은 범위로 다시 계획한다. `pass1`이 비어도 `pass2`와 `needs`를 확인한다. 남은 작성 단계가 없으면 4절의 최종 검사를 거쳐 빠진 파생물만 다시 만든다.

## 3. 작성

[작성 실행 절차](references/run.md)의 개발 문서 누락 검사 목록을 코드에서 먼저 수집한다. 의존 순서대로 작성하고 같은 단계 안에서는 병렬로 처리한다. 작성자와 검토자를 분리한다.
`pass1`의 대상을 임의로 줄이지 않는다. 독립 검토자가 원본과 대조한 보드별 근거를 받아 `--reviewed --evidence`로 기록한다. 이전 검토 근거가 없는 문서는 본문을 유지하고 먼저 검토한다. `자체 승인`은 내부 검토 상태다. 승인 서명과 실제 시험 결과를 만들어 내지 않는다.

## 4. 마무리

범위 전체를 만들면 `--complete`와 전체 조사 목록을 함께 쓴다. 02, 04, 07, 08, 23을 작성하거나 갱신하면 `--inventory`로 독립 조사 목록을 대조한다. 해당 문서가 없을 때만 생략한다.
명령마다 종료 코드와 오류를 확인하고 실패하면 원본을 고친 뒤 재검사한다. 검증 실패 상태에서 기존 HTML을 교체하지 않는다.
높이 측정은 `ego-browser skill` 안내를 따르고, 일부 보드만 달라졌으면 `--files a.dc.html,b.dc.html`로 대상을 좁힌다. 최초 생성과 전체 검증은 전부 측정한다.

```bash
DS canvas --title "<레포 이름> 프로젝트 문서"
DS stamp
DS verify [--complete] [--inventory <TMP>/inventory.json]
python3 <BASE>/scripts/measure_heights.py --root <ROOT> --out <OUT>
DS lint
python3 <BASE>/scripts/build_html.py --out <OUT>
python3 <BASE>/../artifact-sync/scripts/dc2md.py <OUT>
```

| 결과 | 할 일 |
|---|---|
| `FAIL 정확성` | 원본과 다시 대조한다. 상위 문서부터 고치고 `DS plan --existing`에 남은 사용처를 재검토한다 |
| `VERIFY FAIL` | 문서 맵, 등록 경로, 시험 양식, 추적표, 변경 집계 오류를 해당 문서에서 해결한다 |
| `REVIEW 미연결` | 소유 문서와 대조하고 남은 항목과 이유를 보고한다 |
| `LAYOUT FAIL` | 표 넘침, SVG 잘림, 글자 가림, 노드 겹침, 직각 연결선의 교차와 관통을 고쳐 다시 측정한다 |
| `LINT FAIL` | 해당 보드를 고치고 다시 검사한다 |
| `OVER <보드>` | 작성 서브에이전트에게 그 보드를 둘로 나누게 한다 |
| `MEASURE SKIPPED` | 작성자가 보고한 높이를 두고 보고에 "높이 미측정" |
| `BUILD OK` 아님 | 오류를 보고에 넣는다. 보드 파일은 그대로 유효하다 |
| `dc2md.py` 없음, 변환 실패, `missing`이 0보다 큼 | Markdown 미완료로 보고한다 |

## 5. 자동 갱신 세팅

이번 요청에서 자동 갱신을 선택했다면 [설정 절차](../project-docs-setup/SKILL.md)를 `on --out <OUT>`으로 실행한다.
설치 후에는 해당 프로젝트의 지침을 읽는 에이전트가 개발 작업을 마칠 때 `/project-docs update`를 실행한다. 설정이 중단돼도 작성한 문서는 유지한다.

## 6. 보고

점수 평가를 요청한 경우 [정확성 판정과 평가](references/run.md#정확성-판정과-평가)를 적용한다. 정확성 검증이 끝나지 않았으면 종합 점수를 보류한다.

HTML 경로, 변경 건수, 코드와 대조한 문서 및 미확인 범위, 사람이 결정할 항목, 실제 검증 결과를 요약한다. 상세 현황을 요청하면 `DS report`를 함께 제공한다.
개발 문서와 밸리데이션 문서를 구분하고 시험 실행 여부와 추적 누락을 표시한다. 연결되지 않은 참조나 수행하지 못한 검사를 숨기지 않는다.

마지막 줄은 `DOCS OK|PARTIAL|BLOCKED <요약>`이다. 작성 또는 검토 실패, 대기 단계, 필수 검사 실패, 미측정, 빌드 실패 또는 Markdown 미완료가 남으면 `PARTIAL`이다. 시작하지 못하면 `BLOCKED`다.
