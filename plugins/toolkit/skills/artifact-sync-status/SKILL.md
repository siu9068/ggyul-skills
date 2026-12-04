---
name: artifact-sync-status
description: >-
  Claude Design 캔버스와 레포 docs/artifacts 사본의 동기화 상태를 읽기 전용으로 진단한다. "아티팩트 동기화 상태 봐줘". 고치거나 받거나 올리지 않는다.
  .artifact/manifest.json에 연결된 캔버스마다 로컬 project/ 변경과, --remote일 때 원격 파일 목록의 sha256을 비교해
  IN_SYNC, LOCAL_CHANGED, REMOTE_CHANGED, CONFLICT 같은 상태와 다음 조치를 알려준다. 문서, manifest, 기준, 원격 페이지를 바꾸지 않는다.
  트리거: "/artifact-sync-status", "아티팩트 동기화 상태 확인해줘", "캔버스랑 로컬 docs 어긋났는지 봐줘", "PRD 캔버스 원격에서 누가 고쳤는지 확인해줘",
  "push 해도 되는 상태야?". 원격 변경을 받아 반영하는 건 artifact-sync-pull, 올리는 건 artifact-sync-push, 캔버스를 이어서 고치는 전체 흐름은
  artifact-sync 경유. Do NOT use for: Jira나 git 상태 확인, artifact-build 계열(앱 구현 검증), Claude Docs 문서.
argument-hint: "[id] [--remote]"
allowed-tools:
  - Read
  - Bash
  - Artifact
---

# Artifact Sync: Status

먼저 [../artifact-sync/references/layout.md](../artifact-sync/references/layout.md)를 읽는다. 경로, 상태 이름, 종료 줄이 거기 있다.
`SS`는 `python3 <SCRIPTS>/sync_state.py --root <ROOT>`다.

이 스킬은 아무것도 바꾸지 않는다. 원격 확인에 필요한 목록 파일만 `TMP`에 쓴다. 상태는 스크립트가 판정한다.
스킬이 해시를 비교하거나 상태를 추측하지 않는다.

## 입력

`$ARGUMENTS`에서 id와 `--remote`를 읽는다. 자연어로 "원격도", "누가 고쳤는지", "push 해도 돼?"처럼 원격 상태가 필요한 질문이면
`--remote`로 친다.

## 절차

1. `SS check`. `CHECK UNINITIALIZED`나 `ERROR`면 `SS status`의 출력을 그대로 보이고 끝낸다.
   손상된 manifest는 `SYNC - ERROR`로 끝나고, 손으로 고치라고 안내한다.
2. `--remote`가 아니면 `SS status [--id <id>]`를 돌리고 출력을 그대로 보인다. 끝.
3. `--remote`면 대상 id를 하나 정한다(layout.md "대상 id 고르기"). 원격 목록을 `TMP/listing.txt`로 저장한다(layout.md "원격 목록 저장").
   저장할 때 머리말에 `the user owns it`이 있으면 쓰기 권한 `OK`, 없으면 `UNKNOWN`이다(layout.md).
   list가 실패했으면 `SS status --id <id> --remote-error "<오류 문장>"`, 성공했으면 `SS status --id <id> --listing TMP/listing.txt`.
4. 스크립트 출력에 두 줄을 더해 보고한다.

```text
Write permission: OK | UNKNOWN
Rendering: NOT_CHECKED
```

렌더링은 확인하지 않는다. 목록을 읽었다고 페이지가 제대로 보인다는 뜻은 아니다. 눈으로 확인할 일이 있으면 `html/`을 로컬 서버로 열거나
캔버스 링크를 열라고 안내한다.

## 출력

스크립트 출력 블록을 그대로 두고, 위 두 줄과 다음 조치를 덧붙인다. 마지막 줄은 스크립트의 `SYNC ...` 줄이다.

```text
Artifact: docs-qc  https://claude.ai/artifact/7fFq5hHEYihwBNkgt2JAsk
Last sync: 2026-11-27T02:30:00Z
Local changes: story-09.dc.html(modified)
Remote changes: none
Sync status: LOCAL_CHANGED
Recommended action: /artifact-sync-push
Write permission: OK
Rendering: NOT_CHECKED
SYNC docs-qc LOCAL_CHANGED local=1 remote=0
```
