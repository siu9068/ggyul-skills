---
name: artifact-sync
description: >-
  레포에 내려받은 Claude Design 캔버스(PRD, 유저 플로우, 기능정의서, 스토리보드, 디자인 시안)를 새 세션에서 이어서 고치고 원격과 동기화한다. "PRD 캔버스 이어서 고치자".
  캔버스를 열어 둔 claude.ai 세션에 대화가 쌓여 컨텍스트가 오염되는 문제를 피하려고, 작업할 때마다 새 세션에서 로컬 docs/artifacts 사본을 고치고
  같은 URL에 다시 게시한다. 원격 상태 확인, 필요하면 먼저 받기, 로컬 보드 HTML 수정, 확인 후 게시, 아카이브 갱신까지 체이닝한다.
  "동기화해줘"처럼 방향이 없는 요청은 상태를 보고 받기나 올리기로 보낸다.
  트리거: "/artifact-sync", "스토리보드 캔버스 SCR-03 화면 문구 바꾸고 반영까지 해줘", "기능정의서 캔버스 이어서 작업하자", "아티팩트랑 로컬 동기화해줘",
  "캔버스 고친 거 올리고 PDF도 다시 뽑아줘". 처음 연결은 artifact-sync-init, 한 단계만 원하면 artifact-sync-status, artifact-sync-pull,
  artifact-sync-push, artifact-sync-export를 직접. Do NOT use for: 아티팩트로 앱 구현(artifact-build), 새 캔버스 디자인 만들기, Claude Docs 문서,
  에픽과 스토리 분해(backlog-creator).
argument-hint: "[id] <요청>"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Artifact
  - Skill
  - AskUserQuestion
  - TodoWrite
---

# Artifact Sync

이 스킬은 순서와 게이트만 갖는다. 각 단계는 워커 스킬을 **Skill 도구로 호출**한다. Skill 호출이 없는 런타임이거나 도구가 그 이름을 찾지 못하면
그 워커의 `SKILL.md`(`../<워커>/SKILL.md`)를 그 자리에서 읽고 따른다. 경로, 상태, 종료 줄은
[references/layout.md](references/layout.md)에 있다. 게이트는 워커 종료 줄의 앞 두 단어만 본다.

## 의도 고르기

| 요청 | 흐름 |
|---|---|
| 캔버스 내용을 바꾸라는 요청 ("문구 바꿔", "보드 추가", "이어서 작업") | 편집 |
| 방향 없는 동기화 ("동기화해줘", "맞춰줘") | 동기화 |
| 한 단계만 ("상태만", "PDF만", "받기만") | 그 워커를 바로 부르고 결과를 전한다 |

manifest가 없으면(`sync_state.py check`가 `CHECK UNINITIALIZED`) 흐름을 시작하지 않는다. URL이 요청에 있으면 `artifact-sync-init`을 부르고,
없으면 URL을 묻는다.

## 편집 흐름 (TodoWrite로 올린다)

| # | 단계 | 호출 | 게이트 | 실패 시 |
|---|---|---|---|---|
| 1 | 원격 확인 | `artifact-sync-status` (`<id> --remote`) | `SYNC` 줄이 나옴. 세 번째 단어가 상태 | `REMOTE_UNAVAILABLE`이면 로컬 편집은 계속하고 6에서 멈춘다고 알린다. `LOCAL_MISSING`, `ERROR`면 이유를 전하고 정지 |
| 2 | 받기 | `artifact-sync-pull` (`<id>`) | 1이 `REMOTE_CHANGED`, `CONFLICT`, `UNKNOWN`일 때만. `PULL OK` 또는 `NOOP` | `CONFLICT`, `BLOCKED`면 정지. 원격 변경을 모르는 채 고치면 push가 막힌다 |
| 3 | 찾기 | 직접 | 고칠 보드 파일이 정해짐 | 후보가 여럿이면 보여주고 고른다 |
| 4 | 고치기 | 직접 | 요청한 변경이 파일에 들어감 | |
| 5 | 검사 | `sync_state.py --root <ROOT> lint --id <id>` | `LINT OK` | 문제를 고치고 다시. 두 번 실패하면 정지 |
| 6 | 게시 | `artifact-sync-push` (`<id>`) | `PUSH OK` | `NOOP`이면 바뀐 것이 없다는 뜻이라 7을 건너뛰고 끝. `ABORTED`는 사용자가 멈춘 것. 로컬 수정은 남아 있다고 알리고 끝. `BLOCKED`, `UNVERIFIED`는 이유를 전하고 정지 |
| 7 | 아카이브 | `artifact-sync-export` (`<id>`) | `EXPORT` 줄이 나옴 | `PARTIAL`, `SKIPPED`도 정지하지 않는다. 그 줄을 보고에 넣는다 |

3과 4는 [references/editing.md](references/editing.md)를 따른다. INDEX.md와 md로 보드를 찾고, 고칠 보드 HTML만 연다.
4가 끝나면 바뀐 내용을 사용자에게 짧게 보여준다. 게시 확인은 6의 워커가 이번 턴에 따로 받는다. 오케스트레이터가 대신 승인하지 않는다.
사용자가 "올리지는 말고 고치기만"이라고 했으면 5에서 끝낸다.

## 동기화 흐름

1. `artifact-sync-status` (`<id> --remote`).
2. 상태로 나눈다. `REMOTE_CHANGED`, `UNKNOWN`이면 pull. `LOCAL_CHANGED`면 push 다음 export. `CONFLICT`면 pull로 병합한 뒤 push 다음 export.
   `IN_SYNC`면 끝. `REMOTE_UNAVAILABLE`, `LOCAL_MISSING`이면 이유를 전하고 끝.
3. 각 호출의 게이트와 실패 처리는 편집 흐름 표의 같은 워커 행을 따른다.

## 대상 id

여러 캔버스가 연결돼 있으면 요청의 캔버스 이름, 페이지 이름(PRD, 스토리보드 등), URL로 고른다. 정해지지 않으면 id 목록을 보여주고 묻는다.
정한 id를 모든 워커 호출에 넘긴다.

## 최종 보고

```text
artifact-sync: docs-qc  https://claude.ai/artifact/7fFq5hHEYihwBNkgt2JAsk
| 단계 | 결과 |
|---|---|
| 원격 확인 | SYNC docs-qc IN_SYNC local=0 remote=0 |
| 고치기 | story-09.dc.html: 진입 조건 문구 수정 |
| 게시 | PUSH OK docs-qc 1개 파일 게시 |
| 아카이브 | EXPORT OK docs-qc html=OK pdf=6/6 |
다음: 커밋은 프로젝트 규칙대로. 다른 작업은 /clear 후 새 세션에서.
```

멈췄다면 마지막 행에 멈춘 단계, 워커 종료 줄, 사용자가 할 가장 작은 다음 행동을 적는다. 이 스킬은 커밋하지 않는다.
