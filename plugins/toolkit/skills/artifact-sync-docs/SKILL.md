---
name: artifact-sync-docs
description: >-
  코드베이스를 읽어 프로젝트 문서 체계 32종을 Claude Design 캔버스에 문서마다 한 페이지씩 작성하고 게시한다. "이 레포 문서 세트 캔버스에 만들어줘".
  기획과 설계 문서(문서 맵, 서비스 기획서, 기능 정의서, 정책 정의서, 스토리보드, UI 디자인 시안, 아키텍처, 테이블 정의서와 ERD, API 명세서, 릴리스 태그,
  결함 이력, PR과 CI 기록, 환경 구성, 배포 절차, SOP)와 CSV 밸리데이션 문서(VP, URS, FRA, FRS, DS, 설계 검토, IQ, OQ, PQ, RTM, VSR, VC, 변경, 정기 검토)를
  ID 소유 규칙과 상호 링크로 묶는다. 웨이브 순서로 서브에이전트가 쓰고 별도 서브에이전트가 검토하며, 확인을 묻지 않고 끝까지 진행한다.
  문서 캔버스가 없으면 새로 만들고, 다시 부르면 없는 문서와 근거 코드가 바뀐 문서만 다시 쓴다. 레포와 기록으로 채울 수 없고 사람만 줄 수 있는 정보는 "제공받아야 하는 정보" 페이지에 모은다.
  트리거: "/artifact-sync-docs", "코드 기반으로 프로젝트 문서 전부 아티팩트에 정리해줘", "CSV 문서 세트 만들어줘", "밸리데이션 문서 URS부터 RTM까지 캔버스에 작성",
  "스토리보드랑 디자인 시안까지 문서 체계 한 번에 뽑아줘", "코드 바뀌었으니 문서 캔버스 갱신해줘", "V08 OQP만 다시 써줘".
  Do NOT use for: 캔버스 문구 한두 곳 고치기(artifact-sync), 캔버스 URL 연결만(artifact-sync-init), 신규 입사자용 온보딩 HTML(onboarding-atlas),
  에픽과 스토리 분해(backlog-creator), 디자인 링크로 앱 구현(artifact-build), Claude Docs나 Word 문서.
argument-hint: "[캔버스 URL 또는 id] [--only 키,키] [--all]"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Grep
  - Glob
  - Artifact
  - Skill
  - Task
  - Agent
  - SendMessage
  - TodoWrite
---

# Artifact Sync: Docs

프로젝트 코드베이스에서 실행한다. 문서 32개와 "제공받아야 하는 정보" 페이지 하나를 Design 캔버스의 페이지 33개로 만든다.
문서는 사람이 확인하려고 만든다. 칸을 채우는 것이 목적이 아니다. 내용을 빠뜨리지 않으면서 서술형 문장을 구조로 바꾸고 필요한 내용만 남기는 것이 이 스킬의 핵심이다.
기준은 references/docs.md의 "가독성 규칙"과 "다이어그램 규칙"이다. 작성과 검토 모두 이 기준으로 판단한다.
이 스킬을 부른 것이 문서 페이지의 작성과 게시에 대한 승인이다. 중간에 확인을 묻지 않는다.
멈추는 경우는 다른 사람의 원격 변경과 충돌할 때, 쓰기 권한이 없을 때뿐이다.

먼저 [../artifact-sync/references/layout.md](../artifact-sync/references/layout.md)를 읽는다. 경로, manifest, 원격 목록 저장, 게시 전 읽기 규칙이 거기 있다.
`BASE`는 이 스킬 디렉터리, `SS`는 `python3 <SCRIPTS>/sync_state.py --root <ROOT>`, `DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT>`다.
`DS`와 `SS`는 셸 변수에 넣지 말고 매번 전체 명령으로 쓴다. zsh는 변수 안의 공백을 나누지 않는다.
`PROJECT`는 `<ROOT>/<manifest의 dir>/project`다. 문서별 지시는 [references/docs.md](references/docs.md), 서브에이전트에 넘길 지시문은
[references/subagent-prompts.md](references/subagent-prompts.md)에 있다.

## 역할 분담

| 누가 | 하는 일 | 하지 않는 일 |
|---|---|---|
| 오케스트레이터 | 계획, 서브에이전트 실행, 상태 기록, `canvas.json`, 00의 작성 상태 칸, 게시, 보고 | 문서 본문 작성 |
| 작성 서브에이전트 | 자기 문서의 보드 파일 | 다른 문서 보드, `canvas.json`, 게시 |
| 검토 서브에이전트 | 한 문서의 판정 | 파일 수정 |

작성 서브에이전트가 게시하지 않는 이유는 같은 웨이브의 문서들이 `canvas.json` 하나를 함께 쓰기 때문이다. 병렬로 게시하면 서로 덮어쓴다.
보드 파일은 로컬 `PROJECT`에 쓰고, 다음 웨이브는 그 로컬 파일을 읽는다. 원격 게시는 맨 끝에 한 번 한다.

## 1. 대상 캔버스

| 상황 | 할 일 |
|---|---|
| `<ROOT>/.artifact/docs-state.json`이 있다 | 그 파일의 `id`가 문서 캔버스다. 인자로 다른 URL이나 id가 왔으면 `DOCS BLOCKED`로 끝내고 상태 파일의 id를 알린다 |
| 상태 파일이 없고 인자로 URL이나 id가 왔다 | manifest에 없으면 `artifact-sync-init`을 Skill 도구로 부른다. `INIT OK`가 아니면 `DOCS BLOCKED`. 그 id로 `DS init --id <id>` |
| 상태 파일도 인자도 없다 | 새 캔버스를 만든다 |

새 캔버스 만들기:

1. Artifact 도구 `{action: "list", scope: "types"}`에서 제목이 Design인 타입의 링크를 얻는다. 다른 사람이 만든 타입으로 표시된 줄은 쓰지 않는다.
2. `{action: "publish", type_url: <그 링크>, title: "<레포 이름> 프로젝트 문서"}` 한 번. 다른 인자는 넣지 않는다. 돌려받은 `url`이 캔버스 주소다.
3. id는 `<레포 이름>-docs`를 kebab-case로 만든다. `../artifact-sync-init/SKILL.md` 3절 그대로 manifest 항목과 CLAUDE.md 절을 더한다.
4. `DS init --id <id>`.

Artifact 도구가 없거나 생성이 거부되면 `DOCS BLOCKED`로 끝내고, Design 캔버스를 하나 만들어 URL을 인자로 달라고 알린다.
manifest의 `url`은 지어내지 않는다. 캔버스 주소가 없으면 문서 사이 링크를 쓸 수 없어서 작성도 시작하지 않는다.

연결된 캔버스에 사람이 만든 문서 페이지가 이미 있으면 다시 만들지 않는다. `canvas.json`의 `pages` 이름이 산출물 이름과 같은 페이지
(스토리보드, 기능 정의서, 서비스 기획서나 PRD, UI 디자인 시안 등)는 그 문서로 채택한다.

```bash
DS record --doc 04 --status 기존 --page story --commit <HEAD> --boards '[{"file":"story-01.dc.html","title":"...","h":900}]'
```

`--page`는 그 페이지의 실제 id다. `기존` 문서는 다시 쓰지 않고 자리도 옮기지 않는다. 다른 문서가 그 보드에서 ID를 읽어 간다.
사용자가 `--only`로 지목하면 같은 페이지에 새 보드를 더해 다시 쓴다. 사람이 만든 보드 파일은 지우지 않는다.

## 2. 원격 확인

새로 만든 캔버스는 건너뛴다. 그 밖에는 원격 목록을 `TMP/listing.txt`에 저장하고 `SS status --id <id> --listing TMP/listing.txt`.

| 상태 | 할 일 |
|---|---|
| `IN_SYNC`, `LOCAL_CHANGED` | 3으로 |
| `REMOTE_CHANGED`, `CONFLICT`, `UNKNOWN` | `artifact-sync-pull`을 Skill 도구로 부른다. `PULL OK`나 `NOOP`이면 3으로, 아니면 `DOCS BLOCKED` |
| `REMOTE_UNAVAILABLE` | 로컬 작성은 진행한다. 7을 건너뛰고 `DOCS PARTIAL` |
| `LOCAL_MISSING`, `ERROR` | `DOCS BLOCKED` |

동기화 기준이 없는 캔버스는 원격 목록이 실패해도 `UNKNOWN`으로 나온다. pull이 안 되면 `DOCS BLOCKED`다.
원격에 사람이 만든 보드가 있을 수 있는데 그것을 받지 않고 `canvas.json`을 새로 쓰면 게시할 때 덮어쓰기 때문이다.

## 3. 계획

```bash
DS plan            # 없는 문서, 근거 경로가 바뀐 문서, 그 문서를 근거로 쓰는 문서
DS plan --only V08,V09   # 사용자가 문서를 지목했을 때
DS plan --all      # 사용자가 전체 재작성을 말했을 때
```

출력의 `pass1`이 1차에 쓸 문서, `pass2`가 2차에 볼 문서, `why`가 문서별 이유다. `target_commit`과 `target_tag`가 기준 릴리스다.
태그가 없는 레포는 `target_tag`가 null이고 대상 커밋이 HEAD다. 이때 문서의 기준 릴리스 태그는 "기록 없음"이다.
`PLAN 0`이면 쓸 문서가 없다. `SS status`가 `LOCAL_DIRTY`나 `LOCAL_CHANGED`면 7로 가서 게시만 하고, 아니면 `DOCS OK <id> 바뀐 문서 없음`으로 끝낸다.
계획 표(문서, 이유)를 사용자에게 한 번 보여주고 답을 기다리지 않고 4로 간다. 웨이브를 TodoWrite에 올린다.

## 4. 1차 실행

`pass1`의 웨이브를 번호 순서로 돈다. 한 웨이브의 문서는 서브에이전트를 한 메시지에서 한꺼번에 띄워 병렬로 쓴다.
앞 웨이브의 문서가 모두 `자체 승인`, `검토 실패`, `작성 실패` 가운데 하나로 정리된 뒤에 다음 웨이브를 시작한다.
뒤 문서가 앞 문서의 ID를 읽어 오기 때문이다.

웨이브 하나의 순서:

1. 다시 쓰는 문서는 직전 ID 목록을 남긴다. `grep -oh 'id="[^"]*"' <그 문서의 보드 파일들> > TMP/ids-<키>.txt`
2. 문서마다 작성 서브에이전트를 띄운다. 지시문은 subagent-prompts.md "작성 서브에이전트"에 docs.md의 그 문서 절, 공통 규칙, ID 소유 규칙을 글자 그대로 넣은 것이다.
   요약하거나 바꾸지 않는다. docs.md의 절은 `## <키>`부터 다음 `## ` 직전까지다.
3. 돌아온 JSON을 기록한다. `commit`은 `plan`의 `head`이고, 09만 `target_commit`이다.

   ```bash
   DS record --doc <키> --status "검토 중" --commit <sha> --sources "<a,b>" --boards '<boards 배열>'
   ```

   ```json 울타리가 있으면 벗기고 파싱한다. `error`가 왔거나 JSON이 아니면 한 번 다시 띄운다. 또 실패하면 `DS record --doc <키> --status "작성 실패" --note "<이유>"`로 적고 넘어간다.
4. 기계 검사를 돌린다. 직전 ID 목록이 없으면 `--prev`를 뺀다.

   ```bash
   DS check --doc <키> --prev TMP/ids-<키>.txt
   ```

   `CHECK FAIL`이면 출력의 `FAIL` 줄을 그대로 작성 서브에이전트에게 돌려보낸다. SendMessage로 같은 에이전트를 잇는다.
   고친 뒤 3의 기록을 갱신하고 다시 검사한다. `CHECK PASS`가 나오면 5로 간다.
5. 검토 서브에이전트를 띄운다. 작성한 서브에이전트에게 검토를 시키지 않는다. 검토자는 기계 검사가 못 보는 내용 기준 다섯 가지만 본다.
   `REVIEW FAIL`이면 지적 줄을 작성 서브에이전트에게 돌려보내 고치게 하고, 고친 뒤 3의 기록 갱신과 4의 검사를 다시 한다.
   재검토는 같은 검토 서브에이전트에게 SendMessage로 "다시 봐라. 직전 지적이 고쳐졌는지만 본다"를 보낸다. 새 검토자를 띄우지 않는다.
   검토자가 바뀌면 매번 다른 곳을 지적해서 끝나지 않기 때문이다. 이어 붙일 수 없을 때만 새 검토자를 띄우고 직전 지적을 함께 넘긴다.
   `권고`는 판정에 넣지 않고 작성자에게 넘기지도 않는다.

   고치는 기회는 4와 5를 합쳐 두 번이다. 오케스트레이터가 FAIL 줄이나 지적을 돌려보낸 횟수만 센다. 작성자가 스스로 check를 돌려 고친 것은 세지 않는다. 두 번 고쳐도 `CHECK PASS`와 `REVIEW PASS`가 함께 나오지 않으면
   `--status "검토 실패" --note "<남은 지적 요약>"`으로 적고 넘어간다.
6. `REVIEW PASS`면 `DS record --doc <키> --status "자체 승인"`. `--boards`를 다시 주지 않으면 보드 목록은 그대로다.
7. 웨이브가 끝나면 `DS canvas --title "<manifest의 title>"`, `DS stamp`, `python3 <BASE>/scripts/measure_heights.py --root <ROOT> --project <PROJECT>`, `SS lint --id <id>`. `LINT FAIL`이면 그 보드의 작성 서브에이전트에게 고치게 한다.
   Design 캔버스는 보드 높이를 자동으로 맞추지 않는다. 높이를 재지 않으면 보드가 잘리거나 여백이 남는다. `OVER`가 나온 보드는 작성 서브에이전트에게 둘로 나누게 한다.
   `MEASURE SKIPPED`면 작성자가 보고한 h를 그대로 두고 최종 보고에 "높이 미측정"을 적는다.

`자체 승인`은 이 실행의 내부 검토가 끝났다는 표시다. 문서 안의 서명, 승인자, 승인 일자, 사용 승인 결론 칸은 누구도 채우지 않는다.
작성 서브에이전트의 `ambiguous` 항목은 모아 두었다가 최종 보고에 붙인다.

## 5. 2차 실행

`pass2`의 웨이브를 같은 순서와 같은 병렬 방식으로 한 번 더 돈다. 지시문의 `실행`을 `2차`로 넣는다.
1차에서 "소유 문서 미작성"으로 남은 참조가 여기서 채워진다. 역링크는 만들지 않는다. 기존 ID는 바꾸지 않는다.
`기존`과 `작성 실패` 문서는 건너뛴다. 작성 서브에이전트는 새로 띄운다. 웨이브 하나의 순서는 4의 1단계부터 같다.
2차에서는 상태를 `검토 중`으로 내리지 않는다. `DS record --doc <키> --status "<지금 상태>" --boards '<배열>'`로 보드 목록만 갱신하고 검토한다.
도중에 끊겨도 다음 실행이 그 문서를 통째로 다시 쓰지 않게 하기 위해서다.
`검토 실패` 문서는 남은 지적을 2차 지시문의 "검토 지적"에 넣는다. 2차 검토를 통과하면 `자체 승인`으로 바꾼다.
2차에서도 4의 기계 검사를 먼저 돌린다. 1차에 그 문서를 본 검토 서브에이전트가 남아 있으면 SendMessage로 "2차 실행이다. 다시 봐라"를 보내 잇는다.
2차 도중에 끊기면 그 문서는 1차의 `자체 승인`으로 남는다. 2차는 링크만 더하므로 1차 내용의 검토 결과는 그대로 유효하다.

## 6. 제공받아야 하는 정보

subagent-prompts.md의 "제공받아야 하는 정보" 서브에이전트를 한 번 띄운다. 돌아온 JSON으로 `DS record --doc needs --status "자체 승인" --boards '<배열>'`.
그 뒤 `DS canvas`, `DS stamp`, `measure_heights.py`, `SS lint --id <id>`를 다시 돌린다. `STAMP OK cells=0`이면 00에 작성 상태 칸이 없다는 뜻이다. 00을 다시 쓰게 한다.

## 7. 게시

`PROJECT` 아래 파일이 512개를 넘으면 게시하지 않는다. `DOCS PARTIAL`로 끝내고 보드가 많은 문서를 보고한다.

**새로 만든 캔버스의 첫 게시.** 동기화 기준이 아직 없어서 `SS status`를 쓰지 못한다. 경로 없는 `{action: "read", url}`을 한 번 부르고 전부 보낸다.

```json
{"action": "publish", "url": "<url>", "root": "<ROOT>/<dir>", "file_path": "<PROJECT>/canvas.json",
 "files": {"project/Main.dc.html": "project/Main.dc.html", "project/d09-01.dc.html": "project/d09-01.dc.html"}}
```

**그 밖의 게시.** `../artifact-sync-push/SKILL.md`의 1, 2, 3, 5단계를 그대로 따른다. 4단계의 확인은 건너뛴다.
원격이 바뀌었으면 그 문서가 시키는 대로 덮어쓰지 않고 멈춘다. `force`를 쓰지 않는다.

**게시 확인.** 두 경우 모두 원격 목록을 다시 받아 `TMP/listing-after.txt`에 저장하고:

```bash
SS baseline --id <id> --listing TMP/listing-after.txt --source <ROOT>/<dir>
SS status --id <id> --listing TMP/listing-after.txt
python3 <SCRIPTS>/dc2md.py <ROOT>/<dir>
```

`BASELINE OK`와 `IN_SYNC`면 게시가 확인된 것이다. `BASELINE REFUSED`거나 게시가 거부되면 기준을 바꾸지 않고 `DOCS PARTIAL`로 끝낸다.
로컬 보드와 상태 파일은 남아 있으므로 다시 부르면 게시부터 이어간다. git 커밋은 하지 않는다.

## 8. 보고

`DS report`의 표를 그대로 싣는다. 문서별 작성 상태, "확인 필요" 수, 남은 "소유 문서 미작성" 수, 검토 실패와 작성 실패 사유가 들어 있다.

```text
artifact-sync-docs: acme-docs  https://claude.ai/artifact/7fFq5hHEYihwBNkgt2JAsk
기준: v1.4.0 (3f2a9c1)   이번에 쓴 문서 32개, 2차 32개
<DS report 표>
게시: 보드 118개, 원격 해시 일치
제공받아야 하는 정보: 41건 (needs JSON의 rows)  https://claude.ai/artifact/7fFq5hHEYihwBNkgt2JAsk#page-needs
지시가 애매했던 곳: <작성 서브에이전트의 ambiguous 모음. 없으면 이 줄을 뺀다>
다음: 커밋은 프로젝트 규칙대로. PDF가 필요하면 /artifact-sync-export acme-docs
DOCS OK acme-docs 자체 승인 30, 검토 실패 2
```

종료 줄은 `DOCS OK|PARTIAL|BLOCKED <id> <요약>` 하나다. 게시까지 확인됐으면 `OK`다. 검토 실패나 작성 실패가 있어도 게시됐으면 `OK`이고 요약에 수를 적는다.
로컬에만 있고 게시가 안 됐으면 `PARTIAL`, 시작하지 못했으면 `BLOCKED`다.

## 다시 부를 때

상태 파일이 문서마다 기준 커밋과 근거 경로를 갖고 있다. `DS plan`이 그 경로의 `git diff`로 바뀐 문서를 찾고, 그 문서를 근거로 쓰는 문서를 함께 넣는다.
`검토 실패`, `작성 실패`, 보드 파일이 사라진 문서도 다시 쓴다. 근거가 그대로인 문서는 건드리지 않는다.
릴리스 태그가 새로 붙으면 09와 그 값을 가져다 쓰는 10, 11, V06, V14가 다시 쓰인다. 나머지 문서의 기준 태그는 09의 "문서별 기준 버전" 표에 차이로 표시된다.
태그가 없는 레포는 커밋할 때마다 09가 바뀐 것으로 잡힌다.
