---
name: project-docs-update
description: >-
  기능 개발, 수정, 버그 픽스를 마친 뒤 project-docs로 만든 프로젝트 문서(docs/project-docs) 가운데 그 변경이 닿는 문서만 골라 갱신한다. "방금 고친 거 문서에도 반영해줘".
  작업 트리의 변경과 문서별 근거 경로를 맞춰 영향받는 문서를 찾고, 서브에이전트가 바뀐 부분만 고친 뒤 기계 검사와 별도 검토, 높이 측정, 로컬 html 빌드까지 한다.
  릴리스 노트와 결함 및 변경 이력은 change-history 기록이 있으면 그것을 근거로 갱신한다. 묻지 않고 끝까지 진행하고 커밋하지 않는다.
  트리거: "/project-docs-update", "기능 바꿨으니 프로젝트 문서 갱신해줘", "이번 버그 픽스 문서에 반영", "코드 변경분만 문서 업데이트",
  프로젝트 CLAUDE.md의 "프로젝트 문서 갱신 (project-docs)" 규칙에 따라 커밋 직전.
  문서가 아직 없거나 전체 재작성이면 project-docs 경유. Do NOT use for: 자동 갱신 규칙 켜고 끄기(project-docs-setup), 문서 버전 나누기(project-docs-version), 결함 이력 한 건 기록(change-history),
  Claude Design 캔버스 문서 갱신(artifact-sync-docs), README나 CHANGELOG 작성, 리팩터링이나 테스트만 바꾼 커밋.
argument-hint: "[--since <커밋>] [--only 키,키]"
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
`OUT`은 `<ROOT>/docs/*/docs-state.json`이 있는 폴더이고 기본값은 `<ROOT>/docs/project-docs`다.
`DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다. 셸 변수에 넣지 말고 매번 전체 명령으로 쓴다.

## 1. 대상

`OUT/docs-state.json`이 없으면 `UPDATE BLOCKED 문서 없음, /project-docs 먼저`로 끝낸다.
`--since`가 오면 그 커밋부터, 없으면 문서별 기준 커밋부터 작업 트리까지를 본다. 커밋하지 않은 변경과 새 파일도 포함된다. 커밋 전에 불리기 때문이다.

```bash
DS plan                       # 근거 경로가 바뀐 문서와 그 문서를 근거로 쓰는 문서
DS plan --since <커밋>         # 지정한 커밋 이후 변경만
DS plan --only 08,18           # 사용자가 문서를 지목했을 때
```

`PLAN 0`이면 `UPDATE NOOP 영향받는 문서 없음`으로 끝낸다. 리팩터링이나 테스트만 바꾼 작업은 근거 경로가 겹쳐도 내용이 바뀌지 않으므로,
2의 작성 서브에이전트가 `{"doc": "<키>", "unchanged": true}`를 돌려주면 그 문서는 기록만 새 커밋으로 올린다.
계획 표(문서, 이유, 바뀐 파일 몇 개)를 사용자에게 한 번 보여 주고 답을 기다리지 않고 진행한다.

## 2. 갱신

`pass1`의 웨이브를 번호 순서로 돈다. 같은 웨이브의 문서는 한 메시지에서 서브에이전트를 함께 띄운다.
지시문은 [../project-docs/references/subagent-prompts.md](../project-docs/references/subagent-prompts.md)의 "작성 서브에이전트"이고 실행 모드는 `갱신`이다.
[../project-docs/references/docs.md](../project-docs/references/docs.md)의 그 문서 절, 공통 규칙, ID 소유 규칙을 글자 그대로 넣는다. 바뀐 파일 목록과 기준 커밋도 넣는다.

문서마다 순서는 project-docs의 [SKILL.md](../project-docs/SKILL.md) 4절과 같다.

1. 직전 ID 목록을 남긴다. `grep -oh 'id="[^"]*"' <그 문서의 보드들> > TMP/ids-<키>.txt`
2. 돌아온 JSON으로 `DS record --doc <키> --status "검토 중" --commit <HEAD> --sources "<a,b>" --boards '<배열>'`. `unchanged`면 상태는 그대로 두고 `--commit`만 올린 뒤 이 문서를 끝낸다.
3. `DS check --doc <키> --prev TMP/ids-<키>.txt`. `CHECK FAIL`이면 FAIL 줄을 같은 작성 서브에이전트에게 SendMessage로 돌려보낸다.
4. 검토 서브에이전트를 따로 띄운다. 지시문은 "[갱신 검토]"이고 JSON의 `changed`에 적힌 보드만 넘긴다. `REVIEW FAIL`이면 지적을 작성자에게 돌려보낸다.
5. 고치는 기회는 3과 4를 합쳐 두 번이다. 통과하면 `DS record --doc <키> --status "자체 승인"`, 못 하면 `--status "검토 실패" --note "<남은 지적>"`.

이유가 "근거 문서 재작성: X, Y"뿐인 문서는 띄우기 전에 X, Y의 결과를 본다. 모두 `unchanged`였으면 서브에이전트를 띄우지 않고 `DS record --doc <키> --status "<지금 상태>" --commit <HEAD>`만 한다.
근거 문서가 실제로 바뀌지 않았는데 뒤 문서를 모두 다시 보면 변경 하나에 문서 전체를 다시 읽게 된다.

갱신은 기존 ID를 바꾸지 않는다. 코드에서 사라진 항목은 ID를 남기고 "삭제됨"으로 적는다. 다이어그램이 있는 보드는 다이어그램과 표를 함께 맞춘다.

## 3. 마무리

```bash
DS canvas
DS stamp
python3 <BASE>/scripts/measure_heights.py --root <ROOT> --out <OUT>
DS lint
python3 <BASE>/scripts/build_html.py --out <OUT>
python3 <BASE>/../artifact-sync/scripts/dc2md.py <OUT>
```

`LINT FAIL`이면 그 보드의 작성 서브에이전트에게 고치게 한다. `OVER`가 나온 보드는 둘로 나누게 한다.
`MEASURE SKIPPED`면 작성자가 보고한 높이를 두고 보고에 "높이 미측정"을 적는다. dc2md.py가 없으면 md 생성을 건너뛴다.
"기록 없음"이나 "미정"이 새로 생겼으면 subagent-prompts.md의 "제공받아야 하는 정보" 서브에이전트를 한 번 더 띄운다.

## 출력

```text
project-docs-update: docs/project-docs  기준 3f2a9c1..작업 트리
| 문서 | 이유 | 결과 |
|---|---|---|
| 08 API 명세서 | 근거 경로 변경 | 자체 승인, 보드 2개 갱신 |
| 25 릴리스 노트 | docs/history/changes.md 변경 | 자체 승인 |
열람: docs/project-docs/html/index.html
다음: 갱신된 문서를 이번 커밋에 함께 넣는다
UPDATE OK 문서 2개 갱신
```

종료 줄은 `UPDATE OK|NOOP|PARTIAL|BLOCKED <요약>` 하나다. 검토 실패가 남으면 `PARTIAL`이다. 커밋하지 않는다.
