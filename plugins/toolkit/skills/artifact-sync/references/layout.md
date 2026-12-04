# artifact-sync 공용 규칙

세트의 모든 스킬이 이 파일을 기준으로 삼는다. 여기 적힌 경로, 상태 이름, 종료 줄을 바꾸면 세트 전체를 함께 고친다.

## 경로

코드 블록의 `ROOT`, `SCRIPTS`, `TMP`, `SS`는 자리표시자다. 명령을 쓰기 전에 실제 값으로 바꾼다.
스킬 디렉터리는 스킬을 불렀을 때 나오는 "Base directory for this skill" 줄에서 얻는다.

`ROOT`는 `git rev-parse --show-toplevel`의 결과다. git 레포가 아니면 현재 디렉터리다.
`SCRIPTS`는 이 세트의 `artifact-sync/scripts/` 절대경로다. 워커에서는 `<워커 디렉터리>/../artifact-sync/scripts/`다.
`TMP`는 시스템 프롬프트가 알려준 scratchpad 아래 `artifact-sync/<id>/`다. scratchpad가 없으면 `mktemp -d`로 만든다.
원격 확인용으로 받은 파일은 `TMP`에만 둔다. 예외는 Artifact `read`가 파일을 저장하는 기본 폴더(scratchpad의 `artifact-files/<uuid>/`)다.
그 폴더는 같은 캔버스를 읽을 때마다 다시 쓰여서 이전 파일이 섞여 있다. 그래서 거기서는 **이번 read 결과에 나열된 파일만** `TMP`로 복사한다.
pull과 push는 시작할 때 `rm -rf TMP/remote TMP/before TMP/base TMP/local`로 지난 실행의 사본을 지운다. `TMP/listing.txt`는 아래 재사용 규칙을 따른다.

```text
ROOT/
  .artifact/
    manifest.json                 연결 정보와 동기화 기준. git에 넣는다
    baseline/<id>/project/...     마지막 동기화 시점의 원격 사본. 3-way 병합의 base. git에 넣는다
  docs/artifacts/<id>/
    project/                      작업 원본. 원격 project/와 바이트가 같다. push 대상
      canvas.json                 캔버스 지도 (pages, boards, order, notes)
      <보드>.dc.html              보드 하나의 전체 소스
      ds/<folder>/tokens.json     설치된 디자인 시스템 토큰 (있을 때만)
    md/<page-id>.md               파생, 읽기 전용. dc2md.py가 매번 다시 쓴다
    INDEX.md                      파생. 캔버스 페이지, 보드 제목, 파일 경로의 지도
    html/                         열람용. Entire project (.zip)을 푼 것. 최신 1개만 둔다
    pdf/<page-id>.pdf             아카이브. 캔버스 페이지마다 하나, 최신 1개만 둔다
```

`project/`만 원본이다. `md/`, `INDEX.md`, `html/`, `pdf/`는 다시 만들 수 있다. 이 파일들을 고쳐도 원격에 반영되지 않는다.
`html/`의 `.dc.html`은 내보내기가 런타임 경로와 업로드 경로를 바꿔 쓴 사본이다. 원본과 바이트가 달라서 push에 쓰지 않는다.

## manifest

```json
{
  "version": 1,
  "artifacts": [
    {
      "id": "docs-qc",
      "url": "https://claude.ai/artifact/7fFq5hHEYihwBNkgt2JAsk",
      "title": "Docs QC 기획 산출물",
      "dir": "docs/artifacts/docs-qc",
      "baseline": {"synced_at": null, "files": {}}
    }
  ]
}
```

`baseline`은 `sync_state.py baseline`만 쓴다. 손으로 고치지 않는다. 인증정보는 어디에도 저장하지 않는다.
원격 `version`은 기준으로 쓰지 않는다. 캔버스 타입이 업데이트되면 내용이 그대로여도 바뀐다. 판정은 `project/` 파일별 sha256으로만 한다.

## 대상 id 고르기

인자로 id가 오면 그것을 쓴다. 없으면 manifest에 하나뿐일 때 그것을 쓴다. 여럿이면 요청에 나온 캔버스 제목이나 URL로 고르고,
그래도 정해지지 않으면 id 목록을 보여주고 묻는다. 비대화형 실행이면 묻지 않고 `BLOCKED`로 끝낸다.
`sync_state.py`가 같은 규칙으로 `ERROR: 대상이 여러 개다`를 낸다.

## 원격 목록 저장

원격 상태는 Artifact 도구 `{action: "list", url: <url>, scope: "files"}` 한 번으로 본다. 같은 턴에 다른 단계(status, init, push 2단계)가
이미 저장한 목록이 있고 그 뒤로 게시가 없었으면 그 목록을 다시 쓴다. 게시 뒤 확인에는 반드시 새 목록을 받는다. `TMP/listing.txt`에 두 가지를 쓴다.
첫 줄은 머리말의 `(version <id>)` 값으로 `version <id>`라고 쓴다. 그 아래에는 `- "project/` 로 시작하는 줄만 글자 그대로 옮긴다.
타입 파일(`artifact-type/`, `SKILL.md`, `index.html`) 줄은 옮기지 않는다. 스크립트가 읽지 않는다.
해시 앞부분 32자를 한 글자라도 바꾸면 그 파일이 변경으로 잡힌다. 잘못 옮긴 해시는 pull이 받은 파일의 실제 해시로 다시 검사하므로
원본을 망가뜨리지는 않지만, 헛된 변경 보고가 나간다.

쓰기 권한은 두 표기로만 판정한다. list 머리말의 `the user owns it`, 또는 경로 없는 `read` 머리말의 `owned by you`다.
read 본문의 "published by a writer of the artifact"는 권한과 무관하게 늘 붙는 문장이라 근거가 아니다. 둘 다 없으면 `UNKNOWN`이다.
시험 게시로 권한을 확인하지 않는다.

## 게시 전 읽기

list는 '최신 버전을 봤다'로 치지 않는다. 경로를 지정한 read(`path`, `paths`)도 마찬가지다. 그 상태로 publish하면 도구가
"You haven't viewed the latest version of this artifact"로 거부한다. 게시 직전에 **경로 없는** `{action: "read", url}`을 한 번 부른다.
이 호출은 타입 안내문(약 12KB)을 함께 돌려준다. 안내문은 파일 형식 참고용이다. 순서, 삭제 방식(`null`), 확인 절차는 이 세트의 스킬을 따른다.

version은 변경 판정에는 쓰지 않고, 다시 확인하라는 신호로만 쓴다. 비교하는 값은 `version ` 또는 `(version ` 뒤의 id 문자열
(`1795714943-9e49` 모양)이다. publish 결과의 `Version 11` 같은 숫자는 쓰지 않는다. read 머리말의 id가 `TMP/listing.txt` 첫 줄과 다르면
목록을 다시 받아 상태부터 다시 본다. 이 read가 이미 최신 버전을 봤으므로, 그 사이 게시가 없었다면 read를 반복하지 않는다.
이 read 뒤에도 같은 거부가 나면 누군가 그 사이 저장한 것이다.

list 호출이 실패하면(로그인, 권한, 없는 URL) 오류 문장을 그대로 `--remote-error "<문장>"`으로 넘긴다.
사용자가 도구 승인을 거부하면 다시 시도하지 않는다.

## 링크 정규화

`claude.ai/chat/<id>?artifact=<uuid>` 같은 채팅 링크는 아티팩트 주소가 아니다. `read`에 넣으면 도구가 거절하면서 진짜 주소
(`https://claude.ai/artifact/...`)를 알려준다. 그 주소를 manifest와 이후 모든 호출에 쓴다.
`list` 결과의 타입이 `Design`이 아니면 이 세트가 다루지 않는다. `BLOCKED: Design 캔버스가 아니다 (<타입>)`로 끝낸다.

## 상태

`sync_state.py status`가 판정한다. 스킬이 직접 판정하지 않는다.

| 상태 | 조건 | 다음 조치 |
|---|---|---|
| `UNINITIALIZED` | manifest 없음 | `artifact-sync-init` |
| `LOCAL_MISSING` | 기준은 있는데 `project/canvas.json` 없음 | git으로 `project/`를 복구. pull은 지운 파일을 로컬 변경으로 보고 되살리지 않는다 |
| `ERROR` | manifest 손상 | 손으로 고친다. init을 다시 돌리지 않는다 |
| `UNKNOWN` | 동기화 기준 없음 | pull |
| `LOCAL_CLEAN` | 로컬 변경 없음, 원격 미확인 | 필요하면 `--remote` |
| `LOCAL_DIRTY` | 로컬 변경 있음, 원격 미확인 | push 전에 `--remote` |
| `IN_SYNC` | 양쪽 모두 기준과 같음 | 없음 |
| `LOCAL_CHANGED` | 로컬만 바뀜 | push |
| `REMOTE_CHANGED` | 원격만 바뀜 | pull |
| `CONFLICT` | 양쪽 모두 바뀜 | pull에서 비교와 병합 |
| `REMOTE_UNAVAILABLE` | list 실패 | URL, 로그인, 권한 확인 |

`CONFLICT`는 양쪽에 변경이 있다는 뜻이다. 파일이 서로 다르면 pull이 자동으로 합친다. 같은 파일이 양쪽에서 바뀐 경우만 사람이 본다.

## 경로 표기

`sync_state.py status`는 파일 경로를 `project/`를 뗀 채(`story-09.dc.html(modified)`) 찍는다. Artifact 도구, `--accept-merge`,
`--take-remote`, publish의 `files`에는 `project/story-09.dc.html`처럼 `project/`를 붙여 쓴다.

## 종료 줄

모든 워커는 마지막 줄을 아래 형식 하나로 끝낸다. 오케스트레이터는 이 줄의 앞 두 단어를 본다. `SYNC` 줄만은 세 번째 단어가 상태다.
manifest가 없거나 손상돼 id가 없을 때 `SYNC` 줄의 id 자리는 `-`다.

```text
INIT   OK|PARTIAL|BLOCKED <id> <한 줄 요약>
SYNC   <id> <상태> local=<n> remote=<n|NOT_CHECKED>
PULL   OK|NOOP|CONFLICT|BLOCKED <id> <한 줄 요약>
PUSH   OK|NOOP|ABORTED|BLOCKED|UNVERIFIED <id> <한 줄 요약>
EXPORT OK|PARTIAL|SKIPPED <id> html=<OK|SKIPPED> pdf=<n>/<m> <이유>
```

## 입력이 없거나 모호할 때

물어본다. 비대화형 실행(서브에이전트, cron, headless)이면 묻지 않고 해당 종료 줄의 `BLOCKED`(export는 `SKIPPED`)로 끝내며 이유를 적는다.
