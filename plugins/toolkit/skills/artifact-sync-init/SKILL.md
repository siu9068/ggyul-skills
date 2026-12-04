---
name: artifact-sync-init
description: >-
  Claude Design 캔버스 URL을 레포에 처음 연결한다: manifest 등록, CLAUDE.md 규칙 추가, 첫 pull로 HTML, md, PDF 받기. "이 캔버스 레포에 연결해줘".
  claude.ai에서 PRD, 유저 플로우, 기능정의서, 스토리보드, 디자인 시안을 캔버스로 만든 뒤 그 결과를 레포 docs/artifacts 아래로 내려받아
  새 세션에서도 이어서 작업할 수 있게 만든다. 이미 연결된 URL이면 다시 만들지 않는다. 새 아티팩트를 만들지 않는다.
  트리거: "/artifact-sync-init https://claude.ai/artifact/...", "이 디자인 캔버스 레포 docs로 내려받고 동기화 세팅해줘", "아티팩트 링크 연결해서
  로컬 문서로 관리하자", "기획 산출물 캔버스 레포에 붙여줘". 이미 연결된 캔버스의 변경 받기는 artifact-sync-pull, 이어서 고치기는 artifact-sync.
  Do NOT use for: 아티팩트 링크로 앱을 끝까지 만드는 일(artifact-build), 스펙 추출(artifact-build-ingest), AGENTS.md 프로젝트 기억 세팅(project-memory-init).
argument-hint: "<artifact URL> [id] [--no-export]"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Artifact
  - Skill
  - AskUserQuestion
---

# Artifact Sync: Init

먼저 [../artifact-sync/references/layout.md](../artifact-sync/references/layout.md)를 읽는다. `SS`는 `python3 <SCRIPTS>/sync_state.py --root <ROOT>`다.

연결과 내려받기를 분리해서 보고한다. 원격에 닿지 못해도 로컬 설정은 남고, 그 사실을 `INIT PARTIAL`로 알린다.

## 1. 입력과 중복 확인

`$ARGUMENTS`에서 URL과 id를 읽는다. URL이 없으면 묻는다(layout.md "입력이 없거나 모호할 때").
채팅 링크면 정규화한다(layout.md). `SS check`가 연결된 항목을 `ID <id> <url> <dir>` 줄로 보여준다.

- 같은 URL이 이미 있으면 새 항목을 만들지 않는다. 사용자가 다른 id를 줬어도 기존 id를 쓰고 그렇다고 알린다.
  3의 CLAUDE.md 절 확인만 다시 하고(빠졌으면 복구), 4(첫 pull)를 할지 묻는다. 비대화형이면 `INIT BLOCKED <id> 이미 연결됨`.
- `ERROR`(manifest 손상)면 고치지 않고 `INIT BLOCKED`로 오류를 보고한다.

## 2. 원격 확인

`{action: "list", url, scope: "files"}`. 실패하면 manifest를 만들지 않고 `INIT BLOCKED - <오류>`로 끝낸다. 연결되지 않은 URL을 등록하지 않는다.
타입이 `Design`이 아니면 `INIT BLOCKED - Design 캔버스가 아니다 (<타입>)`.
`project/canvas.json`이 목록에 없으면 빈 캔버스다. `INIT BLOCKED - 캔버스에 보드가 없다`.
캔버스 제목과 구성은 목록에 없다. `{action: "read", url, path: "project/canvas.json"}`으로 받아 `title`, `pages` 수, `boards` 수를 얻는다.
id가 주어지지 않았으면 제목에서 영문 kebab-case로 만든다. 제목에 영문이 없으면 URL id 앞 8자를 소문자로 쓴다.
`[a-z0-9-]`만, 64자 이하. 이렇게 만든 id가 기존 id와 겹치면 `-2`를 붙인다. 사용자가 준 id가 겹치면 붙이지 않고 다른 id를 묻는다.

id가 정해진 뒤 list 결과를 layout.md 형식대로 `TMP/listing.txt`에 저장한다(`TMP` 경로에 id가 들어가기 때문이다).
4의 pull이 같은 세션에서 이 파일을 다시 쓴다.

## 3. 로컬 설정

1. `ROOT/.artifact/manifest.json`을 만들거나 기존 배열에 항목을 더한다. `dir`는 `docs/artifacts/<id>`, `baseline`은 `{"synced_at": null, "files": {}}`.
   다른 항목은 건드리지 않는다. 쓴 뒤 `SS check`가 `CHECK OK`여야 한다.
2. `ROOT/<dir>/project/`에 이미 파일이 있으면 지우지 않는다. 첫 pull이 원격과 비교해 같으면 그대로 두고, 다르면 충돌로 보여준다.
3. `ROOT/CLAUDE.md`에 아래 절이 없으면 끝에 더한다. 있는지는 제목 줄 `## Claude Design 캔버스 문서 관리 (artifact-sync)`로 판단한다.
   절 안의 `<id>`는 그대로 둔다. 캔버스가 여러 개여도 절은 하나다. 파일이 없으면 이 절만 담아 만든다. 기존 내용은 고치지 않는다.
   `AGENTS.md`만 있고 `CLAUDE.md`가 없는 레포면 `AGENTS.md`에 더한다.

```markdown
## Claude Design 캔버스 문서 관리 (artifact-sync)

- 캔버스 문서는 docs/artifacts/<id>/에 있다. 지도는 INDEX.md, 내용 확인은 md/<page>.md를 먼저 읽고 필요한 보드 HTML만 연다.
- 원본은 docs/artifacts/<id>/project/의 .dc.html과 canvas.json이다. md/, INDEX.md, html/, pdf/는 파생물이라 고치지 않는다.
- URL과 로컬 경로의 매핑은 .artifact/manifest.json에 있다. .artifact/baseline/은 손대지 않는다.
- 평소 작업과 세션 시작 때 원격 조회, 게시, 자동 동기화를 하지 않는다. 원격은 사용자가 artifact-sync 스킬(/artifact-sync, /artifact-sync-*)을 부를 때만 다룬다.
- 캔버스 내용을 고치고 반영하라는 요청은 /artifact-sync로 처리한다.
- 충돌이나 검증 실패가 있으면 덮어쓰거나 정상 상태라고 말하지 않는다.
```

## 4. 첫 pull

`artifact-sync-pull`을 **Skill 도구로** 부른다. 인자는 id이고, init에 `--no-export`가 왔으면 함께 넘긴다.
pull은 1단계에서 2에서 저장한 `TMP/listing.txt`를 그대로 쓴다. Skill 호출이 없는 런타임이면 `../artifact-sync-pull/SKILL.md`를 읽고 따른다.
첫 pull은 보드 파일 전부를 받으므로 컨텍스트를 많이 쓴다. 끝나면 `/clear` 하고 새 세션에서 이어가라고 보고에 적는다.

## 5. 확인

`SS status --id <id>`가 `LOCAL_CLEAN`이면 연결 완료다. `.gitignore`가 `docs/artifacts`나 `.artifact`를 무시하고 있으면 알린다.
manifest와 기준은 git에 들어가야 다른 기기에서도 상태를 이어받는다. 비공개 캔버스 URL이 레포에 들어간다는 점도 한 줄로 알린다.
커밋은 하지 않는다. 프로젝트의 기존 규칙을 따르라고 안내한다.

## 출력

```text
artifact-sync-init: docs-qc  https://claude.ai/artifact/7fFq5hHEYihwBNkgt2JAsk  (Design, 보드 45개, 페이지 6개)
로컬: .artifact/manifest.json 등록, CLAUDE.md 규칙 추가, docs/artifacts/docs-qc/
PULL OK docs-qc 45개 반영
EXPORT OK docs-qc html=OK pdf=6/6
상태: SYNC docs-qc LOCAL_CLEAN local=0 remote=NOT_CHECKED
다음: /clear 후 새 세션에서 "artifact-sync로 PRD 캔버스 이어서 고치자"
INIT OK docs-qc 보드 45개 연결
```

종료 줄은 `INIT OK|PARTIAL|BLOCKED <id> <요약>` 하나다. pull이 `BLOCKED`나 `CONFLICT`로 끝났으면 `INIT PARTIAL`이다.
`EXPORT`가 `PARTIAL`이나 `SKIPPED`인 것은 연결 실패가 아니라서 `INIT OK`로 두고, 다음 줄에 `/artifact-sync-export <id> --pages <빠진 페이지>`를 적는다.
