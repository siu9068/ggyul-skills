---
name: artifact-sync-push
description: >-
  레포 docs/artifacts에서 고친 Claude Design 캔버스 보드 HTML을 같은 캔버스 URL에 다시 게시한다. "로컬 수정 캔버스에 올려줘". 바뀐 파일만, 확인 후 게시.
  원격이 그 사이 바뀌었거나 권한이 없으면 게시하지 않고 멈춘다. 게시 전 형식 검사(support.js 줄, x-dc 블록, canvas.json의 보드 목록)를 돌리고,
  대상 URL과 파일 목록을 보여 이번 턴의 명시적 확인을 받은 뒤 게시한다. 게시 후 원격 파일 해시가 로컬과 같을 때만 동기화 기준을 갱신한다.
  트리거: "/artifact-sync-push", "로컬에서 고친 스토리보드 캔버스에 반영해줘", "docs/artifacts 수정한 거 아티팩트에 올려", "PRD 캔버스 업데이트해줘",
  "push 해줘 (캔버스)". 원격 변경을 받는 건 artifact-sync-pull, 상태만 보는 건 artifact-sync-status, 캔버스를 이어서 고치고 올리기까지의 전체 흐름은
  artifact-sync 경유. Do NOT use for: git push, 새 아티팩트 만들기, 공유 설정 바꾸기, Claude Docs 문서 게시.
argument-hint: "[id]"
allowed-tools:
  - Read
  - Bash
  - Artifact
  - AskUserQuestion
---

# Artifact Sync: Push

먼저 [../artifact-sync/references/layout.md](../artifact-sync/references/layout.md)를 읽는다. `SS`는 `python3 <SCRIPTS>/sync_state.py --root <ROOT>`다.

이 스킬만 원격을 바꾼다. 새 아티팩트를 만들지 않는다. 공유 설정, 제목, 아이콘, capabilities, contract를 보내지 않는다. `force`를 쓰지 않는다.

## 1. 대상과 로컬 변경

`SS check`가 `CHECK OK`가 아니면 `PUSH BLOCKED - manifest 없음 또는 손상`. `rm -rf TMP/base TMP/local`로 지난 사본을 지운다. 대상 id를 정한다(layout.md). manifest에 URL이 없으면 만들지 않고 멈춘다.
`SS status --id <id>`가 `LOCAL_CLEAN`이면 `PUSH NOOP <id> 올릴 변경 없음`으로 끝낸다. `UNKNOWN`이면 `PUSH BLOCKED`로 끝내고 pull을 권한다.
`LOCAL_MISSING`이면 `PUSH BLOCKED`로 끝내고 git 복구를 권한다. 그대로 올리면 원격 보드가 지워진다. `LOCAL_DIRTY`면 2로 간다.

## 2. 원격 확인

원격 목록을 `TMP/listing.txt`에 저장하고(layout.md) `SS status --id <id> --listing TMP/listing.txt`를 돌린다.

| 상태 | 할 일 |
|---|---|
| `LOCAL_CHANGED` | 3으로 |
| `REMOTE_CHANGED`, `CONFLICT` | `PUSH BLOCKED <id> 원격이 바뀌었다, /artifact-sync-pull 먼저`. 덮어쓰지 않는다 |
| `REMOTE_UNAVAILABLE` | `PUSH BLOCKED <id> <오류>` |
| `IN_SYNC` | `PUSH NOOP` |

쓰기 권한은 layout.md "원격 목록 저장"의 두 표기로만 판정한다. 목록 머리말에 `the user owns it`이 없으면 5의 경로 없는 read를
지금 당겨서 하고 머리말에서 `owned by you`를 본다. 확인을 받은 뒤에 권한 부족으로 멈추지 않기 위해서다.
둘 다 없으면 `PUSH BLOCKED <id> 쓰기 권한 미확인`. 권한을 알아보려고 시험 게시를 하지 않는다.

## 3. 형식 검사

`SS lint --id <id>`. `LINT FAIL`이면 문제 목록을 보이고 `PUSH BLOCKED <id> 형식 검사 실패`로 끝낸다.
이 검사는 Design 타입에서 조용히 실패하는 규칙만 본다. 보드 삭제는 파일 삭제와 함께 `canvas.json`의 `boards`, `order`에서도 빠져 있어야 통과한다.

## 4. 확인 (stop-and-wait)

다음을 보여주고 이번 턴의 명시적 답을 기다린다. 앞선 대화의 "올려도 돼"는 승인으로 치지 않는다. 파일 목록이 그때와 다를 수 있다.

```text
대상: docs-qc  https://claude.ai/artifact/7fFq5hHEYihwBNkgt2JAsk
게시할 파일 (3):
  modified  project/story-09.dc.html   텍스트 변경
  modified  project/canvas.json        레이아웃
  deleted   project/story-23.dc.html   보드 삭제
이 3개 파일을 위 URL에 게시할까요?
```

성격은 md 비교로 붙인다. 로컬 파일을 건드리지 않도록 둘 다 `TMP`에서 만든다.

```bash
mkdir -p TMP/base TMP/local
cp -R <ROOT>/.artifact/baseline/<id>/project TMP/base/ && python3 <SCRIPTS>/dc2md.py TMP/base
cp -R <ROOT>/<dir>/project TMP/local/ && python3 <SCRIPTS>/dc2md.py TMP/local
git diff --no-index TMP/base/md TMP/local/md
```

바뀐 보드의 절에 차이가 있으면 `텍스트 변경`, 없으면 `화면 글자 변경 없음`이다. 삭제한 보드는 `보드 삭제`, `canvas.json`은 `레이아웃`이라고 쓴다.
비대화형 실행이면 묻지 않고 `PUSH ABORTED <id> 비대화형 실행에서는 게시하지 않는다`로 끝낸다. 거절하면 `PUSH ABORTED`.

## 5. 게시

먼저 경로 없는 `{action: "read", url}`을 한 번 부른다(layout.md "게시 전 읽기"). 이 read 없이 보내면 내용이 맞아도 도구가 거부한다.
2에서 권한 확인용으로 이미 읽었어도 4에서 사용자를 기다리는 사이 원격이 바뀔 수 있으므로 여기서 다시 읽는다.
머리말의 version이 `TMP/listing.txt` 첫 줄과 다르면 2로 돌아가 목록과 상태를 다시 본다. 상태가 여전히 `LOCAL_CHANGED`이고
게시할 파일 목록이 4에서 보인 것과 같으면 다시 묻지 않고 게시한다. 목록이 달라졌으면 4를 다시 한다.

Artifact 도구 한 번으로 바뀐 파일만 보낸다. `root`는 `project/`를 담은 폴더, 즉 `ROOT/<dir>`의 절대경로다.

```json
{"action": "publish", "url": "<url>", "root": "<ROOT>/<dir>",
 "file_path": "<ROOT>/<dir>/project/<바뀐 파일 하나>",
 "files": {"project/<나머지 바뀐 파일>": "project/<같은 경로>", "project/<삭제한 파일>": null}}
```

`file_path`에는 삭제가 아닌 바뀐 파일 하나를 쓰고, 나머지는 `files`에 넣는다. 바뀐 것이 삭제뿐이면 `project/canvas.json`을 `file_path`로 보낸다.
삭제가 있으면 `canvas.json`도 반드시 바뀌어 있다(3에서 확인).

**거부되면** 같은 내용을 다시 보내지 않는다. "haven't viewed the latest version"이나 충돌 거부는 위 read 뒤에 누군가 저장했다는 뜻이다.
`PUSH BLOCKED <id> 게시 중 원격 변경 감지, /artifact-sync-pull 먼저`로 끝낸다.
다른 거부는 도구 문장을 그대로 붙여 `PUSH BLOCKED`. 어느 경우든 기준을 갱신하지 않는다.

## 6. 게시 확인과 기준 갱신

원격 목록을 다시 받아 `TMP/listing-after.txt`에 저장하고:

```bash
SS baseline --id <id> --listing TMP/listing-after.txt --source <ROOT>/<dir>
SS status --id <id> --listing TMP/listing-after.txt
```

`BASELINE OK`이고 상태가 `IN_SYNC`면 성공이다. 같은 URL이 유지됐고 원격 소스가 로컬과 같다는 확인이다.
`BASELINE REFUSED`면 게시는 됐지만 원격 내용이 로컬과 다르다. 기준을 바꾸지 않고 `PUSH UNVERIFIED`로 다른 파일 목록을 보고한다.
렌더링은 확인하지 않는다. 눈으로 볼 것이 있으면 캔버스 링크를 준다.

## 출력

```text
artifact-sync-push: docs-qc  https://claude.ai/artifact/7fFq5hHEYihwBNkgt2JAsk
게시: story-09.dc.html, canvas.json (수정), story-23.dc.html (삭제)
확인: 원격 해시 일치, 기준 갱신 2026-11-27T03:10:00Z
아카이브(html, pdf)는 이 게시를 반영하지 않았다. 필요하면 /artifact-sync-export docs-qc
PUSH OK docs-qc 3개 파일 게시
```

종료 줄은 `PUSH OK|NOOP|ABORTED|BLOCKED|UNVERIFIED <id> <요약>` 하나다.
