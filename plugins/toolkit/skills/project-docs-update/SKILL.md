---
name: project-docs-update
description: >-
  기능 개발, 수정, 버그 픽스를 마친 뒤 project-docs로 만든 프로젝트 문서(docs/project-docs) 가운데 그 변경이 닿는 문서만 골라 갱신한다. "방금 고친 거 문서에도 반영해줘".
  작업 트리의 변경과 문서별 근거 경로를 맞춰 영향받는 문서를 찾고, 서브에이전트가 바뀐 부분만 고친 뒤 기계 검사와 별도 검토, 높이 측정, 로컬 html 빌드까지 한다.
  릴리스 노트와 결함 및 변경 이력은 change-history 기록이 있으면 그것을 근거로 갱신한다. 묻지 않고 끝까지 진행하고 커밋하지 않는다.
  트리거: "/project-docs-update", "기능 바꿨으니 프로젝트 문서 갱신해줘", "이번 버그 픽스 문서에 반영", "코드 변경분만 문서 업데이트",
  CLAUDE.md 또는 AGENTS.md의 문서 갱신 규칙에 따른 개발 완료 시점.
  문서가 아직 없거나 전체 재작성이면 project-docs 경유. Do NOT use for: 자동 갱신 규칙 켜고 끄기(project-docs-setup), 문서 버전 나누기(project-docs-version), 결함 이력 한 건 기록(change-history),
  Claude Design 캔버스 문서 갱신(artifact-sync-docs), README나 CHANGELOG 작성.
argument-hint: "[--since <커밋>] [--only 키,키] [--out 폴더]"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Grep
  - Glob
  - Agent
  - Task
  - SendMessage
  - TodoWrite
---

# Project Docs: Update

이미 만든 문서를 코드 변경에 맞춘다. 바뀌지 않은 문서와 보드는 건드리지 않는다.
문서 규칙, 지시문, 검사기는 project-docs의 것을 그대로 쓴다. `BASE`는 `../project-docs`(이 스킬 옆의 project-docs 디렉터리)다.
`OUT`은 명시한 폴더 또는 `<ROOT>/docs/*/docs-state.json`이 있는 폴더이고 기본값은 `<ROOT>/docs/project-docs`다.
`DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다. 셸 변수에 넣지 말고 매번 전체 명령으로 쓴다.

## 1. 대상

`OUT/docs-state.json`이 없으면 `UPDATE BLOCKED 문서 없음, /project-docs 먼저`로 끝낸다.
`--since`가 오면 그 커밋부터, 없으면 문서별 기준 커밋부터 작업 트리까지를 본다. 커밋하지 않은 변경과 새 파일도 포함된다. 기본 실행에서는 이미 문서에 반영한 동일한 변경을 제외한다. `--since`는 지정한 커밋을 기준으로 다시 점검한다.

```bash
DS plan --existing            # 근거 경로가 바뀐 문서와 그 문서를 근거로 쓰는 문서
DS plan --existing --since <커밋>         # 지정한 커밋 이후 변경만
DS plan --only 08,18           # 사용자가 문서를 지목했을 때
```

`pass1`, `pass2`가 비어 있고 `needs`가 false이며 검토와 빌드도 완료된 경우에만 `UPDATE NOOP 영향받는 문서 없음`으로 끝낸다. 출력이 없거나 낡았으면 3절을 실행한다. 시험 절차가 달라졌으면 테스트만 바꾼 작업도 반영한다. `unchanged`는 작성자의 의견이다. 기준 커밋을 올리기 전에 검토자가 변경의 영향을 확인한다.
계획 표(문서, 이유, 바뀐 파일 몇 개)를 사용자에게 한 번 보여 주고 답을 기다리지 않고 진행한다.

## 2. 갱신

작성 전에 [개발 문서 누락 검사](../project-docs/references/run.md)에 따라 대상 문서의 코드 조사 목록을 만든다. 최종 `DS verify`에 `--inventory`로 전달한다. 누락이 있으면 해당 문서와 사용처를 다시 검토한다.

`pass1`의 웨이브를 번호 순서로 돈다. 같은 웨이브의 문서는 한 메시지에서 서브에이전트를 함께 띄운다.
`pass1`에 든 문서는 하나도 빼지 않는다. 일부만 갱신하면 같은 변경이 어떤 문서에는 있고 어떤 문서에는 없어서, 갱신하지 않은 쪽보다 더 헷갈린다. 바뀐 내용이 없는 문서는 작성 서브에이전트가 `unchanged`로 돌려준다.
지시문은 [../project-docs/references/subagent-prompts.md](../project-docs/references/subagent-prompts.md)의 "작성 서브에이전트"이고 실행 모드는 `갱신`이다.
[../project-docs/references/docs.md](../project-docs/references/docs.md)의 그 문서 절, 공통 규칙, ID 소유 규칙을 글자 그대로 넣는다. 바뀐 파일 목록과 기준 커밋도 넣는다.

문서마다 [작성 실행 절차](../project-docs/references/run.md)의 1차를 갱신 모드로 실행한다.

1. 직전 ID 목록을 남긴다. `grep -oh 'id="[^"]*"' <그 문서의 보드들> > TMP/ids-<키>.txt`
2. 09의 기준 커밋은 `plan`의 `target_commit`이고 나머지는 `head`다. 돌아온 JSON으로 `DS record --doc <키> --status "검토 중" --commit <기준 커밋> --sources '<sources JSON 배열>' --boards '<배열>'`. `unchanged`는 `--boards` 없이 3, 4를 수행한다. 검토자가 영향 없음을 확인하면 2차에 `--commit`과 `--reviewed --evidence`를 함께 기록한다. 마지막 작성 기준과 문서 버전은 유지한다.
3. `DS check --doc <키> --prev TMP/ids-<키>.txt`. `CHECK FAIL`이면 FAIL 줄을 같은 작성 서브에이전트에게 SendMessage로 돌려보낸다.
4. 검토 서브에이전트를 따로 띄운다. 지시문은 "[갱신 검토]"이고 문서 전체와 `changed` 또는 `unchanged`, 바뀐 원본과 상위 지적을 함께 넘긴다. `REVIEW FAIL`이면 지적을 작성자에게 돌려보낸다.
5. 고치는 기회는 3과 4를 합쳐 두 번이다. 통과하면 `DS record --doc <키> --status "자체 승인"`, 못 하면 `--status "검토 실패" --note "<남은 지적>"`.

상위 오류가 있으면 그 사용처의 승인을 보류한다. 상위 오류를 고친 뒤 `DS plan --existing`에서 간접 사용처까지 다시 확인한다. 본문이 같아도 검토 대기 중인 문서는 건너뛰지 않는다.

갱신은 기존 ID를 바꾸지 않는다. 코드에서 사라진 항목은 ID를 남기고 "삭제됨"으로 적는다. 다이어그램이 있는 보드는 다이어그램과 표를 함께 맞춘다.

## 3. 마무리

09를 다시 쓴 경우 모든 문서의 기록이 끝나면 문서별 기준 버전 표를 다시 대조한다. 각 문서의 `written` 커밋을 기준으로 삼고, 이 값이 없는 이전 상태 파일에서는 `commit`을 쓴다. 달라진 행을 고치고 09를 다시 검사한다.

[작성 실행 절차](../project-docs/references/run.md)의 2차 검토와 정보 페이지 단계를 실행한다. 최초 계획의 2차 대상과 `DS plan --existing`에 남은 문서를 모두 검토한다. `unchanged`도 독립 검토 근거를 남긴다. 문서 맵의 작성 상태와 기준은 stamp가 채운다.
이어서 [project-docs 4절](../project-docs/SKILL.md)의 `DS verify`, 레이아웃 검사와 빌드를 포함한 마무리 절차를 따른다. 실패하거나 미완료 단계가 남으면 `UPDATE PARTIAL`로 보고한다.

## 출력

```text
project-docs-update: docs/project-docs  기준 3f2a9c1..작업 트리
| 문서 | 이유 | 결과 |
|---|---|---|
| 08 API 명세서 | 근거 경로 변경 | 자체 승인, 보드 2개 갱신 |
| 25 릴리스 노트 | docs/history/changes.md 변경 | 자체 승인 |
열람: docs/project-docs/html/index.html
UPDATE OK 문서 2개 갱신
```

종료 줄은 `UPDATE OK|NOOP|PARTIAL|BLOCKED <요약>` 하나다. 검토 실패가 남으면 `PARTIAL`이다. 커밋하지 않는다.
