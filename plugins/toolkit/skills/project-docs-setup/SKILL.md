---
name: project-docs-setup
description: >-
  project-docs로 만든 프로젝트 문서를 기능 개발, 수정, 버그 픽스 때마다 함께 갱신하도록 레포 CLAUDE.md에 규칙 절을 넣거나 뺀다. "문서 자동 갱신 켜줘".
  켜면 동작, API, 데이터 모델, 화면, 설정이 바뀐 작업의 커밋 전에 project-docs-update를 부르고 갱신된 문서를 같은 커밋에 넣는다는 규칙이 들어간다.
  끄면 그 절만 지운다. 쓰기 전에 넣을 문구를 보여 주고 확인을 받는다.
  트리거: "/project-docs-setup", "코드 바꿀 때마다 문서도 같이 업데이트되게 세팅해줘", "문서 자동 갱신 꺼줘", "기능 수정하면 프로젝트 문서 갱신하도록 규칙 넣어줘".
  문서를 만들거나 다시 쓰는 요청, 생성 범위(개발 문서만, CSV 포함)를 고르는 요청은 이 스킬이 아니라 project-docs다. 이 스킬은 문서를 한 장도 쓰지 않는다. Do NOT use for: 문서 내용 갱신 자체(project-docs-update), 문서 버전 나누기(project-docs-version), 결함 이력 기록(change-history),
  CLAUDE.md 코드베이스 요약 작성(init), 에이전트 기억 체계 설치(project-memory-init), git hook이나 CI 설정.
argument-hint: "[on|off]"
allowed-tools:
  - Read
  - Edit
  - Write
  - Bash
---

# Project Docs: Setup

레포의 `CLAUDE.md`에 문서 자동 갱신 규칙 절 하나를 넣거나 뺀다. 이 스킬이 쓰는 파일은 `CLAUDE.md`와 문서 상태 파일 두 개뿐이다.
규칙을 CLAUDE.md에 두는 이유는 에이전트가 세션마다 그 파일을 읽기 때문이다. 기능을 고치는 에이전트가 커밋 직전에 이 규칙을 보고 갱신을 부른다.

`ROOT`는 레포 루트의 절대경로다. `BASE`는 `../project-docs`(이 스킬 옆의 project-docs 디렉터리)의 절대경로다.
`OUT`은 문서 출력 폴더의 절대경로다. 기본값은 `<ROOT>/docs/project-docs`이고, `<ROOT>/docs/*/docs-state.json`이 하나 있으면 그 폴더다.
`DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다. 경로를 상대로 넘기면 스크립트가 다른 폴더를 찾는다.
대상 파일은 `<ROOT>/CLAUDE.md` 하나다.

## 1. 켜기와 끄기 정하기

인자가 `on`이나 `off`면 그대로 쓴다. 없으면 요청 문장으로 정한다. 정할 수 없으면 묻는다.

| 상황 | 할 일 |
|---|---|
| 켜기인데 `OUT/docs-state.json`이 없다 | `SETUP BLOCKED 문서 없음, /project-docs 먼저`. 갱신할 문서가 없는데 규칙만 넣으면 매 커밋마다 헛돈다 |
| 켜기인데 절이 이미 아래 문구와 같다 | `DS config --auto-update yes`만 하고 `SETUP NOOP 이미 켜져 있다` |
| 끄기인데 절이 없다 | 상태 파일이 있으면 `DS config --auto-update no`만 하고 `SETUP NOOP 이미 꺼져 있다` |
| 그 밖 | 2로 |

절은 `## 프로젝트 문서 갱신 (project-docs)` 줄부터 다음 `# ` 또는 `## ` 제목 줄 직전까지다. 코드 블록 안의 줄은 제목으로 보지 않는다.
절이 두 개 이상이면 첫 절을 남기고 나머지를 지우는 것까지 이번 변경에 넣는다.

## 2. 확인 (stop-and-wait)

켤 때 넣을 절은 아래 그대로다. `<OUT 상대경로>`는 ROOT 기준 상대 경로다.

```markdown
## 프로젝트 문서 갱신 (project-docs)

- 기능 추가, 수정, 버그 픽스로 동작, 화면, API, 데이터 모델, 설정, 배치 작업이 바뀌면 커밋 전에 project-docs-update 스킬로 <OUT 상대경로>의 문서를 갱신하고 같은 커밋에 넣는다.
- 리팩터링, 테스트만 추가, 주석과 포맷만 바꾼 작업은 갱신하지 않는다.
- change-history 스킬을 함께 쓰면 이력 기록을 먼저 하고 문서 갱신을 그다음에 한다.
- <OUT 상대경로>의 md/와 html/은 파생물이라 직접 고치지 않는다.
```

보여 줄 것과 질문은 경우마다 다르다.

| 경우 | 보여 줄 것 | 질문 |
|---|---|---|
| 새로 넣기 | 넣을 절 | "이 절을 CLAUDE.md 끝에 넣을까요?" |
| 바꾸기 | 지금 절과 새 절의 차이. 사람이 덧붙인 줄이 사라지면 그 줄 | "이 절을 새 문구로 바꿀까요?" |
| 지우기 | 지울 절 | "이 절을 CLAUDE.md에서 지울까요?" |

이번 턴의 답을 기다린다. project-docs가 불렀어도 같다. CLAUDE.md는 팀이 함께 쓰는 파일이라 사용자가 문구를 보고 정해야 한다.
거절하면 `DS config --auto-update no`를 하고 `SETUP ABORTED 사용자 거절`. 상태 파일을 no로 두지 않으면 project-docs가 부를 때마다 같은 확인이 다시 뜬다.
사용자에게 물을 수 없는 실행(서브에이전트, cron, headless)이면 쓰지 않고 `SETUP ABORTED 확인받을 수 없는 실행`으로 끝낸다.

## 3. 쓰기

1. 상태 파일을 먼저 바꾼다: 켜기는 `DS config --auto-update yes`, 끄기는 `no`. 실패하면 CLAUDE.md를 건드리지 않고 `SETUP BLOCKED <오류>`.
2. CLAUDE.md를 고친다. 켜기는 절이 있으면 바꾸고 없으면 파일 끝에 빈 줄 하나를 두고 더한다. 파일이 없으면 만든다. 끄기는 절을 지우고 앞뒤 빈 줄을 하나로 줄인다.
3. 다른 절은 한 글자도 바꾸지 않는다. 쓴 뒤 절 개수가 켜기면 1, 끄기면 0인지 확인한다. 아니면 상태 파일을 원래 값으로 되돌리고 `SETUP BLOCKED 절 개수 불일치`.

## 출력

```text
project-docs-setup: CLAUDE.md에 "프로젝트 문서 갱신 (project-docs)" 절 추가
상태: auto_update=yes  문서 폴더 docs/project-docs
SETUP OK on
```

종료 줄은 `SETUP OK on|off`, `SETUP NOOP <이유>`, `SETUP ABORTED <이유>`, `SETUP BLOCKED <이유>` 가운데 하나다. 커밋하지 않는다.
