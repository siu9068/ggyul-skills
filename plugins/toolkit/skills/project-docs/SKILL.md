---
name: project-docs
description: >-
  코드베이스를 읽어 프로젝트 문서 체계를 레포 docs/project-docs 아래에 Claude Design 보드 형식으로 만든다. "이 레포 프로젝트 문서 전부 만들어줘".
  개발 문서 26종(문서 맵, PRD, 서비스 기획서, 기능 정의서, 정책 정의서, IA 정보구조도, 유저 플로우, 스토리보드, UI 디자인 시안, 아키텍처,
  시스템 플로우와 시퀀스, 상태 전이도, 테이블 정의서와 ERD, API 명세서, 외부 인터페이스, 비기능 요구사항, 배치 작업, 데이터 이관, 저장소와 릴리스 태그,
  결함 이력, PR과 CI, 개발 테스트, 릴리스 노트, 환경 구성, 배포 절차, SOP)과 선택하면 CSV 밸리데이션 문서 17종까지 쓴다.
  시작할 때 범위(개발 문서만, CSV 포함 전체)와 기능 변경마다 문서를 함께 갱신하는 세팅 여부를 고른다. 다이어그램 위주로 가독성 있게, 서브에이전트가 쓰고 따로 검토한다.
  트리거: "/project-docs", "코드 기반으로 PRD부터 API 명세, ERD, 시퀀스 다이어그램까지 문서 세트 만들어줘", "개발 문서 일괄 생성",
  "CSV 밸리데이션 문서까지 docs 폴더에 만들어줘", "프로젝트 문서 전체 다시 써줘".
  Do NOT use for: 변경분만 문서 반영(project-docs-update), 자동 갱신 켜고 끄기(project-docs-setup), 릴리스 시점에서 문서 버전 나누기(project-docs-version), Claude Design 캔버스에 문서 게시(artifact-sync-docs),
  신규 입사자용 온보딩 HTML 한 장(onboarding-atlas), 결함 이력 한 건 기록(change-history), 에픽과 스토리 분해(backlog-creator), README 작성.
argument-hint: "[--scope dev|all] [--only 키,키] [--all] [--out 폴더]"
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

프로젝트 레포에서 실행한다. 문서는 사람이 확인하려고 만든다. 칸을 채우는 것이 목적이 아니다.
내용을 빠뜨리지 않으면서 서술형 문장을 표와 다이어그램으로 바꾸고, 부제, 괄호 부연, 설명 문단 같은 군더더기를 남기지 않는다.
특정 도메인에 묶인 문서 구조를 만들지 않는다. 문서 종류와 칸은 어느 프로젝트에나 같고, 내용만 그 레포에서 온다.
기준은 [references/docs.md](references/docs.md)의 "가독성 규칙"과 "다이어그램 규칙"이다. 서브에이전트 지시문은 [references/subagent-prompts.md](references/subagent-prompts.md)에 있다.

`BASE`는 이 스킬 디렉터리, `OUT`은 출력 폴더(기본 `<ROOT>/docs/project-docs`), `DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다.
`DS`는 셸 변수에 넣지 말고 매번 전체 명령으로 쓴다. zsh는 변수 안의 공백을 나누지 않는다.

출력 폴더 구성:

| 경로 | 내용 |
|---|---|
| `OUT/project/` | 보드 파일 `*.dc.html`과 `canvas.json`. Claude Design 캔버스 형식 그대로라 나중에 캔버스에 올릴 수 있다 |
| `OUT/html/` | 로컬 열람용 페이지. `index.html`부터 연다 |
| `OUT/md/` | 내용 확인용 파생물 |
| `OUT/docs-state.json` | 범위, 자동 갱신 여부, 문서별 기준 커밋과 근거 경로와 보드 목록 |

이 스킬은 원격에 아무것도 올리지 않고 커밋하지 않는다.

## 역할 분담

| 누가 | 하는 일 | 하지 않는 일 |
|---|---|---|
| 오케스트레이터 | 선택 받기, 계획, 서브에이전트 실행, 상태 기록, `canvas.json`, 00의 작성 상태 칸, 마무리, 보고 | 문서 본문 작성 |
| 작성 서브에이전트 | 자기 문서의 보드 파일 | 다른 문서 보드, `canvas.json` |
| 검토 서브에이전트 | 한 문서의 판정 | 파일 수정 |

## 1. 선택

`OUT/docs-state.json`이 있으면 거기 적힌 범위와 자동 갱신 값을 쓰고 묻지 않는다. 인자로 `--scope`가 오면 그 값으로 바꾼다.
상태 파일이 없으면 AskUserQuestion으로 세 가지를 한 번에 묻는다.

| 질문 | 선택지 |
|---|---|
| 생성 범위 | 개발 문서만 (00~25와 제공받아야 하는 정보) / CSV 포함 전체 (V01~V15 더함) |
| 자동 갱신 | 기능 추가, 수정, 버그 픽스 때마다 문서도 갱신하도록 세팅 / 세팅하지 않음 |
| 문서 버전 | 버전 없이 하나의 세트로 계속 / v1부터 버전 관리 |

비대화형 실행이면 묻지 않고 개발 문서만, 자동 갱신 없음, 버전 없음으로 진행한다.

```bash
DS init --scope dev|all --auto-update yes|no [--version v1]
```

## 2. 계획

```bash
DS plan              # 없는 문서, 근거 경로가 바뀐 문서, 그 문서를 근거로 쓰는 문서
DS plan --only 15,18 # 사용자가 문서를 지목했을 때
DS plan --all        # 전체 재작성
```

출력의 `pass1`이 1차, `pass2`가 2차, `why`가 문서별 이유, `target_commit`과 `target_tag`가 기준 릴리스다.
태그가 없으면 `target_tag`가 null이고 문서의 기준 릴리스 태그는 "기록 없음"이다.
`PLAN 0`이면 4의 마무리만 돌리고 `DOCS OK 바뀐 문서 없음`으로 끝낸다. 계획 표를 한 번 보여 주고 답을 기다리지 않는다. 웨이브를 TodoWrite에 올린다.

## 3. 작성

1차와 2차, 제공받아야 하는 정보 페이지의 절차는 [references/run.md](references/run.md)를 따른다. 요약하면:

- `pass1`의 웨이브를 번호 순서로 돈다. 같은 웨이브의 문서는 한 메시지에서 작성 서브에이전트를 함께 띄운다. 뒤 웨이브가 앞 문서의 ID를 읽어 오므로 웨이브 사이는 기다린다.
- 문서마다 작성, `DS record`, `DS check`, 별도 검토 서브에이전트 순서다. 고치는 기회는 검사와 검토를 합쳐 두 번이다.
- 통과하면 `자체 승인`, 못 하면 `검토 실패`나 `작성 실패`로 적고 넘어간다.
- 웨이브가 끝날 때마다 4의 `canvas`, `stamp`, 높이 측정, `lint`를 돌린다.
- `pass2`로 한 번 더 돌아 소유 문서가 늦게 써진 참조(data-unowned 표시)와 링크를 채운다.
- 마지막에 "제공받아야 하는 정보" 서브에이전트가 레포로 채울 수 있는 빈칸을 채우고, 사람만 줄 수 있는 정보를 제공 직무와 함께 모은다.

`자체 승인`은 이 실행의 내부 검토가 끝났다는 표시다. 문서 안의 서명, 승인자, 승인 일자 칸은 누구도 채우지 않는다.

## 4. 마무리

```bash
DS canvas --title "<레포 이름> 프로젝트 문서"
DS stamp
python3 <BASE>/scripts/measure_heights.py --root <ROOT> --out <OUT>
DS lint
python3 <BASE>/scripts/build_html.py --out <OUT>
python3 <BASE>/../artifact-sync/scripts/dc2md.py <OUT>
```

| 결과 | 할 일 |
|---|---|
| `LINT FAIL` | 그 보드의 작성 서브에이전트에게 고치게 하고 다시 |
| `OVER <보드>` | 작성 서브에이전트에게 그 보드를 둘로 나누게 한다 |
| `MEASURE SKIPPED` | 작성자가 보고한 높이를 두고 보고에 "높이 미측정" |
| `BUILD OK` 아님 | 오류를 보고에 넣는다. 보드 파일은 그대로 유효하다 |
| dc2md.py 없음 | md 생성을 건너뛴다 |

## 5. 자동 갱신 세팅

상태 파일의 auto_update가 yes이고 CLAUDE.md에 "프로젝트 문서 갱신 (project-docs)" 절이 없으면 `project-docs-setup`을 Skill 도구로 `on` 인자와 함께 부른다.
Skill 호출이 없는 런타임이면 [../project-docs-setup/SKILL.md](../project-docs-setup/SKILL.md)를 읽고 따른다.
이 단계는 팀이 함께 쓰는 CLAUDE.md를 바꾸므로 setup이 받는 확인을 대신하지 않는다. `SETUP ABORTED`여도 문서 작성 결과는 그대로 둔다.
이후 변경 반영은 `project-docs-update`가 맡는다.

## 6. 보고

`DS report`의 표를 그대로 싣는다.

```text
project-docs: docs/project-docs  범위 dev  자동 갱신 on
기준: v1.4.0 (3f2a9c1)   이번에 쓴 문서 26개, 2차 26개
<DS report 표>
열람: docs/project-docs/html/index.html
제공받아야 하는 정보: 18건  docs/project-docs/html/needs.html
지시가 애매했던 곳: <작성 서브에이전트의 ambiguous 모음. 없으면 이 줄을 뺀다>
다음: 커밋은 프로젝트 규칙대로. 이후 코드 변경은 /project-docs-update
DOCS OK 자체 승인 25, 검토 실패 1
```

종료 줄은 `DOCS OK|PARTIAL|BLOCKED <요약>` 하나다. 보드와 html이 만들어졌으면 `OK`이고 검토 실패 수를 요약에 적는다.
작성 실패가 있거나 마무리 명령이 실패했으면 `PARTIAL`, 시작하지 못했으면 `BLOCKED`다.

## 버전

버전 없이 쓰면 `OUT` 하나가 계속 갱신된다. 릴리스 같은 시점에서 세트를 끊고 싶으면 `project-docs-version`이 체크포인트를 둔다.
체크포인트 뒤에는 `OUT`이 새 버전이고, 이전 버전은 `OUT/versions/<버전>/`에 동결돼 다시 고치지 않는다.
버전을 쓰는 세트는 모든 문서 머리에 문서 버전 행이 있고, 09, 10, 11, 25는 그 버전 시작 이후 기록만 담는다.

## 다시 부를 때

상태 파일이 문서마다 기준 커밋과 근거 경로를 갖고 있다. `DS plan`이 바뀐 문서와 그 문서를 근거로 쓰는 문서를 찾는다.
근거가 그대로인 문서는 건드리지 않는다. 커밋마다 작은 갱신은 `project-docs-update`가 더 가볍다.
