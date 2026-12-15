---
name: project-docs-update
description: >-
  기능 개발, 수정, 버그 픽스를 마친 뒤 project-docs로 만든 프로젝트 문서(docs/project-docs) 가운데 그 변경이 닿는 문서만 골라 갱신한다. "방금 고친 거 문서에도 반영해줘".
  작업 트리의 변경과 문서별 근거 경로를 맞춰 영향받는 문서를 찾고, 서브에이전트가 바뀐 부분만 고친 뒤 기계 검사와 별도 검토, 높이 측정, 로컬 html 빌드까지 한다.
  릴리스 노트와 결함 및 변경 이력은 change-history 기록이 있으면 그것을 근거로 갱신한다. 묻지 않고 끝까지 진행하고 커밋하지 않는다.
  트리거: "/project-docs-update", "기능 바꿨으니 프로젝트 문서 갱신해줘", "이번 버그 픽스 문서에 반영", "코드 변경분만 문서 업데이트",
  CLAUDE.md 또는 AGENTS.md의 문서 갱신 규칙에 따른 개발 완료 시점.
  문서가 아직 없거나 전체 재작성이면 project-docs 경유. Do NOT use for: 자동 갱신 규칙 켜고 끄기(project-docs-setup), 문서 버전 나누기(project-docs-version), 결함 이력 한 건 기록(change-history),
  기존 Claude Design 캔버스 수정(artifact-sync), README나 CHANGELOG 작성.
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

이미 만든 문서를 코드 변경에 맞춘다. 문서 데이터는 Markdown에서만 고친다.
문서 규칙, 지시문, 검사기는 project-docs의 것을 그대로 쓴다. `BASE`는 `../project-docs`(이 스킬 옆의 project-docs 디렉터리)다.
`OUT`은 [공통 경로 규칙](../project-docs/references/output.md)에 따라 정한다.
`DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다. 셸 변수에 넣지 말고 매번 전체 명령으로 쓴다.

## 1. 대상

`OUT/docs-state.json`이 없으면 `UPDATE BLOCKED 문서 없음, /project-docs 먼저`로 끝낸다.
`--since`가 오면 그 커밋부터, 없으면 문서별 기준 커밋부터 작업 트리까지를 본다. 커밋하지 않은 변경과 새 파일도 포함된다. 기본 실행에서는 이미 문서에 반영한 동일한 변경을 제외한다. `--since`는 지정한 커밋을 기준으로 다시 점검한다.

```bash
DS plan --existing            # 직접 변경 문서와 미분류 변경 확인
DS plan --existing --since <커밋>         # 지정한 커밋 이후 변경만
DS plan --only 08,18           # 사용자가 문서를 지목했을 때
```

[Markdown 작성과 검토](../project-docs/references/markdown.md)의 PD와 DS 명령을 사용한다. 이전 보드 원본 세트는 기존 폴더를 유지하고 별도 출력에서 Markdown으로 전환한다.
[변경 분류](../project-docs/references/markdown.md#변경-분류)에 따라 `DS plan`의 screen, pass1, pass2, needs와 `PD status`를 확인한다. 분류, 검토, 발행, 보류가 모두 없을 때만 UPDATE NOOP로 마친다. 변경 이력은 10과 25에서 해당 결함과 사용자 영향을 먼저 대조한다. 상위 승인 후에도 입력 변경이 남은 사용처만 다시 검토한다.

## 2. 갱신

1. `DS begin` 후 영향받는 개발 문서의 독립 조사 목록을 다시 수집한다. 변경 파일, 미커밋 변경과 삭제, 이전 기준 커밋 및 적용 버전을 작성자에게 전달한다. 바뀐 부분만 Markdown에서 고치고 기존 ID를 유지한다. 없어진 항목은 삭제됨으로 둔다.
2. 문서별 작성자와 독립 검토자를 구분한다. 변경이 없어 보이는 경우도 근거 변경을 대조한다. 검토 양식, 수정 한도와 보류 처리는 Markdown 절차를 따른다. 재발행 전 `PD status`에서 모든 간접 사용처와 needs까지 확인한다.
3. CSV는 `PD packet`으로 확인한 승인된 상위 Markdown과 승인 요구, 수행 증적만으로 갱신한다. 코드, Git과 변경 파일을 CSV 담당자에게 전달하지 않는다. 재시험하거나 기대값을 변경, 삭제할 때는 이전 수행 행을 과거 수행 기록으로 옮기고 현재 판정과 분리한다.
4. 레이아웃 변경이나 파생물 누락만 있으면 기존 승인을 사용한다. `ego-browser skill`을 읽고 전체 세트는 `PD build --complete`, 부분 세트는 `PD build`로 발행한다. screen이 있으면 분류한 digest를 `--screened`에 전달한다. 파생물에 직접 쓰거나 `dc2md.py`를 실행하지 않는다.

문서별 변경과 검사 결과, HTML 경로, 미확인 항목을 보고한다. 마지막 줄은 `UPDATE OK|NOOP|PARTIAL|BLOCKED <요약>`이다. 승인 대기나 검사 실패가 남으면 PARTIAL이다. 커밋하지 않는다.
