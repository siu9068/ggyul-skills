# Atlas Markdown 규격

UTF-8 Markdown 파일 하나에 아래 제목, 단일 행 목록, 표만 쓴다. 제목의 영문 필드명은 고정이다. 본문에서는 강조와 인라인 코드를 쓸 수 있다. `scripts/markdown_data.py`의 `FIELDS`와 `CHILDREN`이 허용 필드와 필수값을 결정한다.

- 최상위는 `# meta`와 같은 제목이다. 자식은 `##`, 손자는 `###`처럼 한 단계씩 내린다.
- 단일 값은 `- field: value`로 쓴다. 문자열 목록은 쉼표로 구분하고 값 안의 쉼표는 `\,`로 쓴다. 빈 목록은 콜론 뒤를 비운다. 불리언은 `true`, `false`다.
- 반복 항목은 제목 아래 Markdown 표로 쓴다. 양끝에 `|`를 두고 셀 안의 구분자는 `\|`로 쓴다. 하위 항목을 가진 레코드는 같은 제목을 반복한다. 예를 들어 한 흐름은 `# flows` 아래 `## items`와 그 아래 `### steps` 표다. 다음 흐름은 새 `## items`로 시작한다.
- 표에서 `omit` 열이 비어 있지 않은 행은 통째로 제거된다. 일부 정보만 틀렸으면 해당 필드만 고치거나 뺀다. 구조가 있는 항목을 제외할 때는 해당 제목과 본문을 삭제한다. 누락으로 연결이 끊기면 의존하는 설명과 도표도 고친다. 필수 표가 비면 상위 항목을 빼거나 섹션 전체를 건너뛴다.
- `evidence`는 저장소 상대 경로와 행 번호의 목록이다. 예를 들어 `ledger/db.py:8-14, ledger/importer.py:41`이다. 모든 섹션과 반복 항목에 필요하다. 예외는 조사 기록, `skip`, `allow`와 `sample`이다. 흐름도 내부 상자와 연결선, 개별 열, 상태 이름, 추가 표와 클래스의 내부 행은 상위 근거로 설명할 수 있으면 생략한다.
- 섹션 제목 아래에 `- skip: ...`만 쓰면 해당 메뉴를 생략한다. 확인한 부재나 근거 부족을 10자 이상으로 설명한다. 핵심 결론은 `key`, 보충 요점은 `points` 목록, 제목은 `title`, 짧은 설명은 `lead`다. 개별 항목의 `key`는 중요한 항목에만 쓰는 불리언이다.

## 작성 예시

```md
# meta

- project: ledger-cli
- oneLiner: 은행 CSV에서 월별 지출을 집계합니다.
- evidence: ledger/cli.py:13-30, ledger/report.py:13-28

# glossary

- evidence: ledger/importer.py:24-30

## items

| term | meaning | evidence | omit |
|---|---|---|---|
| 거래 지문 | 같은 거래가 다시 입력됐는지 비교합니다. | ledger/importer.py:24-30 | |
| 운영 일정 | | | 예제 외에 운영 등록 근거가 없음 |
```

완전한 예시는 [ledger-cli.md](../evals/ledger-cli.md)에 있다. 인용 위치와 값은 대상 코드에서 새로 확인한다.

## 필수 조사와 요약

- `# meta`에 `project`, `oneLiner`를 쓴다. 선택 사항은 `lang`의 ko 또는 en, `repo`, `commit`, `generatedAt`, `stack` 목록이다.
- `# coverage`에 조사 방법 `how`를 쓰고 `## found`에 여섯 목록을 빈 목록까지 모두 적는다. `tables`는 테이블명, `endpoints`는 메서드와 전체 경로, `screens`는 화면 경로나 CLI 호출문, `roles`는 역할 ID, `stateMachines`는 상태 필드명, `mechanisms`는 공통 처리 ID다. 서버가 여러 개면 경로 또는 메서드 앞에 서버 이름과 공백을 붙인다. 그룹 화면은 세지 않는다.
- 각 조사 항목은 본문이나 `## omitted` 표에 한 번만 있어야 한다. 제외 표의 열은 `kind`, `what`, `why`다. 확인한 식별자와 이유만 남긴다. 공통 처리는 같은 ID의 업무 흐름 또는 추가 섹션에 설명한다. 수집된 열과 환경변수는 본문에 넣거나 `omitted`에 각각 `columns`와 `table.column`, `env`와 변수명으로 남긴다. 이 두 종류는 found에 반복하지 않는다. 테이블 전체를 제외했다면 열은 따로 적지 않는다.
- `# takeaways`에는 `title`, `body`, 선택 사항인 `section`을 3~7행으로 쓴다. 연결 대상은 실제 표시되는 섹션이나 추가 섹션 ID다.

## 수동 보강

일부 선언만 수집됐으면 오타와 등록 여부부터 확인한다. 빠진 API, 화면, CLI, 테이블, 열은 해당 행의 `manual`에 수집 누락 사유를 쓴다. `evidence`에는 등록 위치와 이름을 결정한 코드를 함께 인용한다. 예를 들어 `@app.command(name=DOCTOR)`와 `DOCTOR = "doctor"`를 모두 인용한다. 인용문에 경로 구성 요소와 HTTP 메서드, CLI의 마지막 명령어 또는 테이블과 열 이름이 있어야 한다. 열은 테이블의 사유와 근거를 상속할 수 있다.

## 고정 섹션

아래 14개는 모두 필요하다. 해당 사항이 없으면 `skip`으로 대체한다. 표에서 별표가 붙은 섹션은 `key`가 필요하다. 각 행에 공통으로 필요한 `evidence`는 생략해 표기했다.

| 제목 | 하위 항목과 필드 |
|---|---|
| purpose* | `problem`, 선택적으로 `users` 표에 name, goal과 `story` 표에 who, does, result |
| system* | `lanes` 목록, `nodes` 표에 id, lane, label, desc, 선택적으로 tech, key. `edges` 표에 from, to, label |
| process* | `items`별 id, title. 진입점과 종료점, 분기는 아래 규칙을 따른다 |
| flows* | `items`별 id, title, example. `steps` 표에 from, to, label, detail과 선택적으로 reply, payload 텍스트. 참여자는 시스템 노드나 역할 ID다 |
| screens* | `items` 표에 id, label, path, desc, blocks 목록. 필요하면 parent, server, roles 목록, public, key, group. CLI면 섹션에 frame 값 terminal과 unit 값 명령을 사용한다 |
| roles* | `roles` 표에 id, label, desc. 각 `actions`의 label과 그 아래 `allow`에 역할 ID별 true, false 또는 조건 문장을 쓴다. 미확인 역할은 비운다. `gate`는 진입 권한 흐름도다 |
| data* | `clusters`별 id, label, desc. 하위 `tables`별 name, label, desc. `columns` 표에 name, desc와 선택적으로 type, pk, fk, key. fk는 table.column, sample은 열 이름별 값이다. 섹션 아래 `relations` 표에 from, to, kind, label을 쓰고 kind는 1:N, N:1, 1:1, N:M 중 하나다. 실제 FK나 조인만 연결한다. 자동 수집된 열은 타입과 PK, FK를 그대로 옮긴다 |
| states* | `items`별 id, entity, title, initial. `states` 표에 id, label, desc, terminal. `transitions` 표에 from, to, trigger, actor, note. 모든 쓰기 경로와 커밋 여부를 대조한다. 상태 ID가 코드 enum 전체와 정확히 같으면 items에 `enum` 이름을 쓴다. NULL이나 계산 상태를 표현할 때는 `enum` 필드를 생략하고 조건을 명시한다. 종료 상태에서는 다른 상태로 이동할 수 없다 |
| api | `items` 표에 method, path, desc, 필요한 경우 server, group, roles 목록 또는 access. 공개 여부는 근거가 있을 때만 적는다. 라이브러리는 공개 함수와 메서드를 나열한다. 예를 들어 METHOD Book.borrow를 endpoints에 기록하고 headers에 종류, 메서드를 쓴다 |
| pitfalls | `items` 표에 title, what, impact, checked. 직접 재현은 reproduced, 코드 확인은 read |
| codemap* | `tree` 표에 path, role. `tasks` 표에 want, how, open 경로 목록 |
| runbook* | `local` 표에 cmd, desc, status, note. 실제 ran 또는 failed 결과만 적는다. `env` 표에 name, desc, required만 쓰고 값은 빼며 `deploy` 표에는 stage, desc를 쓴다 |
| glossary | `items` 표에 term, meaning, 선택적으로 aka, where |
| quiz | `items` 표에 q, choices 목록, 0부터 시작하는 정답 번호 answer, why, 선택적으로 section. 조건에 따라 정답이 하나인지 확인한다 |

## 처음 읽는 사람이 따라갈 흐름

`purpose.problem`은 누가 어떤 문제를 겪고 이 프로젝트로 무엇을 할 수 있는지 짧게 쓴다. 참여자가 확인되면 `users`에 역할별 목표를 한 문장씩 적는다. 프로젝트와 각 참여자를 잇는 관계도로 표시된다. 대표 사례를 추적할 수 있으면 `story`에 한 건의 시작부터 결과까지 시간순으로 쓴다. 각 단계는 `who`에 주체, `does`에 행동 하나, `result`에 달라진 상태나 사용자가 확인한 결과를 적는다. 한 사람이 반복하는 작업도 같은 방식으로 쓴다. 예외 분기는 `process`에 둔다.

`flows`는 가능하면 `story`에서 다룬 사례로 시작한다. `steps` 한 행이 시퀀스와 표에서 같은 번호를 쓴다. `label`은 동작을 짧게 쓰고 `detail`에는 무엇을 읽거나 바꾸고 어떤 결과를 돌려주는지 적는다. 화면 경로, API 메서드와 경로, 명령은 해당 단계에서 확인한 것만 인라인 코드로 넣는다. 예를 들어 ‘추가한 거래 0건’의 설명은 ‘기존 거래와 지문이 같아 새 행을 넣지 않습니다’로 쓴다. `evidence`의 첫 파일명이 표에 보이므로 동작을 결정하는 코드를 먼저 인용한다.

## 업무 흐름과 추가 섹션

`process.items`마다 실행을 시작하는 `entry`에 kind, at과 근거를 쓴다. kind는 http, cli, job, queue, event, internal 중 하나다. cli는 at에 screens의 명령을 그대로 쓴다. http는 at에 API 표의 메서드와 경로를 쓴다. GET, POST, PUT, DELETE, PATCH, HEAD, OPTIONS를 지원하며 `@All`은 ALL로 쓴다. 앞서 실행하는 차트 ID를 items의 `via` 목록에 적는다. 권한 검사는 gate를 쓰고 선행 차트가 없으면 빈 목록을 쓴다.

각 `exits` 행에 result, where, 근거를 적는다. result 문구는 현재 차트의 종료점이나 `via`로 연결한 선행 차트의 거절 종료점에 넣는다. 후자는 선행 차트의 `nodes` 표에 `tone` 열을 추가하고 해당 행에 `kind=end`, `tone=no`를 쓴다.

`nodes` 표에는 id, label과 kind의 start, step, decision, end를 쓴다. 선택적으로 actor, desc, see를 쓴다. `edges` 표에는 from, to, label을 쓴다. 판단 문구는 질문으로 쓰고 모든 분기에는 답을 붙인다. 실패는 오류가 발생한 지점에서 갈라진다. 차트당 상자는 최대 20개다. 자동 세로 배치에서 가로 6칸을 넘으면 예외 흐름을 별도 차트로 나눈다. `roles.gate`도 같은 상자와 연결선을 쓴다. 이어지는 차트는 parent, 내부 공통 처리는 uses 목록, 상자별 세부 차트는 see로 연결한다.

선택 사항인 `# extra`를 유형별로 반복한다. id, title, evidence를 쓰고 다음 중 하나를 붙인다.

- 비교표는 `headers` 목록과 `## rows` 표의 `cells` 목록을 쓴다. 각 행의 값 개수는 헤더 개수와 같다.
- 클래스 다이어그램은 `## classes` 표의 name, fields 목록, methods 목록을 쓴다. `## relations` 표에 from, to, label을 쓰고 실제 클래스 이름을 연결한다.

`# unknowns`는 필요한 경우에만 q, why, ask와 근거로 확인할 질문을 적는다. 답을 추측하지 않는다.

클래스 관계를 작성하는 예시다. 함수 인자 안에 쉼표가 있으면 이스케이프한다.

```md
# extra

- id: classmap
- title: 클래스 관계
- evidence: library.py:1-17

## classes

| name | fields | methods |
|---|---|---|
| Library | book: Book | checkout() |
| Book | available: bool | borrow() |

## relations

| from | to | label |
|---|---|---|
| Library | Book | book 참조 |
```
