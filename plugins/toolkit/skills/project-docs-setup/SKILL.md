---
name: project-docs-setup
description: >-
  /project-docs setup on 또는 off로 프로젝트의 CLAUDE.md 또는 AGENTS.md에 문서 갱신 규칙을 넣거나 뺀다.
  하루 작업을 마칠 때 기존 문서를 한 번에 갱신하도록 설정할 때 쓴다. 문서 자체의 갱신은 project-docs update가 맡는다.
argument-hint: "[on|off] [--out 폴더]"
allowed-tools:
  - Read
  - Edit
  - Write
  - Bash
  - AskUserQuestion
---

# Project Docs: Setup

이 규칙을 읽고 스킬을 쓸 수 있는 에이전트가 그날 작업을 마칠 때 한 번 갱신한다. 갱신 한 번에 문서마다 작성자와 검토자가 붙으므로 작업마다 돌리지 않는다. 파일 감시기나 Git 훅을 설치하지 않는다.

`ROOT`는 레포 루트, `BASE`는 이 스킬 옆의 `../project-docs`다. `OUT`은 [공통 경로 규칙](../project-docs/references/output.md)에 따라 정한다.
`DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다. 명령의 경로는 절대경로로 쓴다.
규칙 파일은 사용자가 지정한 파일을 우선한다. 없으면 현재 에이전트의 루트 지침 파일을 쓴다. Claude는 `CLAUDE.md`, Codex는 `AGENTS.md`다.
끄거나 갱신할 때는 해당 문서 폴더의 기존 절이 있는 파일을 먼저 찾는다. 다른 문서 폴더를 관리하는 절은 덮어쓰지 않는다. 양쪽에 있으면 두 파일을 함께 보여 주고 선택한 범위만 고친다.

## 1. 켜기와 끄기 정하기

인자가 `on`이나 `off`면 그대로 쓴다. 없으면 요청 문장으로 정한다. 정할 수 없으면 묻는다.

| 상황 | 할 일 |
|---|---|
| 켜기인데 `OUT/docs-state.json`이 없거나 현재 범위에 발행된 문서가 없다 | 규칙을 쓰지 않고 `SETUP BLOCKED 문서 없음, /project-docs 먼저`. 초기화만 했거나 needs만 있으면 켤 수 없다 |
| 켜기인데 절이 이미 아래 문구와 같다 | `DS config --auto-update yes`만 하고 `SETUP NOOP 이미 켜져 있다` |
| 끄기인데 절이 없다 | 상태 파일이 있으면 `DS config --auto-update no`만 하고 `SETUP NOOP 이미 꺼져 있다` |
| 그 밖 | 2로 |

절은 `## 프로젝트 문서 갱신 (project-docs)` 줄부터 다음 `# ` 또는 `## ` 제목 줄 직전까지다. 코드 블록 안의 줄은 제목으로 보지 않는다.
같은 문서 폴더의 절이 두 개 이상이면 하나로 합치는 변경을 보여 준다.

## 2. 확인 (stop-and-wait)

켤 때 넣을 절은 아래 그대로다. `<OUT 상대경로>`는 ROOT 기준 상대 경로다.

```markdown
## 프로젝트 문서 갱신 (project-docs)

- 동작, 화면, API, 데이터 모델, 설정, 배치 또는 문서에 명시한 시험 절차가 바뀌었으면 사용자가 그날 작업 마감을 알리거나 문서 갱신을 요청할 때 `/project-docs update --out "<OUT 상대경로>"`를 한 번 실행한다. 커밋하지 않은 변경도 포함한다. 갱신이 끝날 때까지 커밋하지 않는다.
- 작업 중 커밋, 푸시, 완료 보고마다 실행하지 않는다. 완료 보고에는 문서 갱신 대기라고 적는다. 사용자가 지금 반영하라고 하면 바로 실행한다.
- 화면 문구, 대소문자, 색처럼 표기만 바뀐 변경은 그 변경만으로 실행하지 않는다. 마감 갱신이 함께 반영한다. 문서 ID가 붙은 용어, API 값, enum 값, 오류 문구가 바뀌면 표기 변경이 아니다. 포맷 변경이나 문서 갱신 자체에는 실행하지 않는다.
- 릴리스할 때는 `/project-docs update --release --out "<OUT 상대경로>"`로 저장소, PR과 CI 집계까지 옮긴다.
- change-history를 쓰면 이력을 먼저 기록한다. <OUT 상대경로>의 md/가 원본이고 project/와 html/은 직접 고치지 않는다.
- 갱신한 문서와 미완료 검사를 보고한다. 커밋 요청이 있으면 그때까지의 문서 변경도 함께 포함한다.
```

대상 파일명, 문서 경로, 추가하거나 지울 절의 차이를 보여 주고 적용 여부를 확인한다. 이미 같은 변경을 확인받았다면 다시 묻지 않는다.
거절하면 파일과 설정을 그대로 두고 `SETUP ABORTED 사용자 거절`로 끝낸다. 확인할 수 없는 경우에도 그대로 두고 사유를 보고한다.

## 3. 쓰기

1. 상태 파일이 있으면 동결 여부와 `DS config`의 이전 설정을 확인한다. 동결본은 변경하지 않는다. 해당 절의 원문을 보관한다.
2. 켜기는 절을 바꾸거나 파일 끝에 추가한다. 파일이 없으면 만든다. 끄기는 해당 절만 지운다. 다른 절은 그대로 둔다.
3. 요청한 절 수와 경로를 확인한 뒤 상태 파일이 있으면 규칙이 남아 있을 때 `DS config --auto-update yes`, 없으면 `DS config --auto-update no`를 실행한다. 실패하면 이번 변경만 되돌리고 `SETUP BLOCKED <이유>`로 보고한다.

## 출력

```text
project-docs-setup: CLAUDE.md에 "프로젝트 문서 갱신 (project-docs)" 절 추가
상태: auto_update=yes  문서 폴더 docs/project-docs
SETUP OK on
```

종료 줄은 `SETUP OK on|off`, `SETUP NOOP <이유>`, `SETUP ABORTED <이유>`, `SETUP BLOCKED <이유>` 가운데 하나다. 커밋하지 않는다.
