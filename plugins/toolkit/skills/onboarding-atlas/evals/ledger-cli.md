# meta

- project: ledger-cli
- oneLiner: 은행 거래 CSV를 저장하고 출금을 규칙으로 분류해 월별 지출을 집계합니다.
- lang: ko
- stack: Python 3.12 이상, Typer, SQLite
- evidence: pyproject.toml:1-8, ledger/cli.py:13-30, ledger/db.py:45-51, ledger/categorize.py:14-22, ledger/report.py:13-31

# coverage

- how: pyproject의 진입점과 CLI 등록부, SQLite 스키마, 모든 Python 파일의 조회와 갱신, 예제 일정과 테스트를 대조했다. CLI 명령과 별도 공개 API를 구분했다.

## found

- tables: accounts, runs, txns, rules
- endpoints:
- screens: ledger import, ledger categorize, ledger report, ledger doctor, ledger rule add, ledger rule list
- roles:
- stateMachines: runs.status
- mechanisms: connection

# takeaways

| title | body | section | evidence |
|---|---|---|---|
| 같은 거래를 다시 읽어도 합산은 한 번 | 계좌 ID, 거래일, 부호 있는 금액, 적요로 만든 지문이 같으면 새 거래를 넣지 않습니다. 파일을 다시 읽은 이력은 남습니다. | flows | ledger/importer.py:10-32, ledger/db.py:24-35, tests/test_import.py:4-11 |
| 우선순위 숫자가 작을수록 먼저 적용 | 미분류 출금의 적요에 처음 맞은 규칙 하나만 씁니다. 재분류할 때도 이미 직접 지정한 분류는 유지합니다. | process | ledger/categorize.py:9-23 |
| 전월 100원에서 이달 120원이 되면 경고 없음 | 같은 분류의 전월 지출이 있을 때 그 합계에 1.2를 곱한 **부동소수점 계산 결과**보다 이달 합계가 크면 `!! over`가 붙습니다. | budget | ledger/report.py:10-26 |

# purpose

- key: 거래를 가져오는 일과 분류하는 일은 별도 명령입니다.
- points: 은행별 양식을 공통 거래로 변환, 출금 합계를 분류별로 비교
- problem: kb와 shinhan의 내역은 열 이름과 금액 표기가 다릅니다. 각 양식을 공통 거래로 바꿔 같은 장부에 보관합니다.
- evidence: ledger/banks.py:4-21, ledger/cli.py:13-30, ledger/importer.py:15-32, ledger/report.py:13-26

## users

| name | goal | evidence |
|---|---|---|
| 장부 사용자 | 은행 거래를 불러오고 월별 지출을 확인합니다. | ledger/cli.py:13-30 |

## story

| who | does | result | evidence |
|---|---|---|---|
| 민지 | 테스트 예시처럼 스타벅스 출금 8,900원이 담긴 파일을 빈 장부에 넣습니다. | 거래가 한 건 생깁니다. | tests/test_import.py:4-11, ledger/importer.py:21-32 |
| 민지 | 같은 파일을 다시 넣습니다. | 거래는 한 건 그대로이고 두 번째 실행의 무시 건수는 1입니다. | tests/test_import.py:8-11 |
| 민지 | 분류하기 전에 2026년 11월 보고서를 봅니다. | 미분류 지출에 8,900원이 한 번만 잡힙니다. | tests/test_import.py:7-11, ledger/importer.py:26-29, ledger/report.py:13-28, ledger/categorize.py:6 |

# system

- key: 명령들은 같은 SQLite 파일을 통해 거래와 규칙을 공유합니다.
- lanes: 입력, 처리, 저장과 발송
- points: 명령별로 처리 함수 호출, 메일 발송은 선택 사항
- evidence: ledger/cli.py:10-53, ledger/db.py:45-51, ledger/report.py:27-46

## nodes

| id | lane | label | desc | key | evidence |
|---|---|---|---|---|---|
| cli | 입력 | 명령행 | `ledger`가 인자와 옵션을 받아 처리 함수를 호출합니다. 규칙 추가와 목록 조회는 직접 DB를 사용합니다. | | pyproject.toml:7-8, ledger/cli.py:10-53 |
| load | 처리 | 거래 읽기 | CSV를 읽어 은행 양식에 맞게 해석하고 실행 이력과 거래를 기록합니다. | true | ledger/importer.py:10-38 |
| classify | 처리 | 분류 | 규칙을 읽고 일치하는 미분류 출금에 분류를 씁니다. | | ledger/categorize.py:9-23 |
| report | 처리 | 지출 보고 | 대상 월과 직전 월의 출금을 집계하고 대상 월의 결과를 출력합니다. | | ledger/report.py:13-31 |
| db | 저장과 발송 | SQLite | 연결을 캐시하고 처음 연결할 때 필요한 테이블을 만듭니다. | true | ledger/db.py:7-51 |
| smtp | 저장과 발송 | SMTP 서버 | 메일 옵션을 켜면 보고 모듈이 587번 포트로 연결해 전송을 요청합니다. | | ledger/report.py:28-46 |

## edges

| from | to | label | evidence |
|---|---|---|---|
| cli | load | 파일 경로 | ledger/cli.py:13-18 |
| cli | classify | 재분류 여부 | ledger/cli.py:21-24 |
| cli | report | 조회 월 | ledger/cli.py:27-30 |
| cli | db | 규칙과 진단 | ledger/cli.py:33-53, ledger/db.py:54-58 |
| load | db | 거래와 이력 | ledger/importer.py:10-36 |
| classify | db | 분류 갱신 | ledger/categorize.py:10-22 |
| report | db | 월별 조회 | ledger/report.py:15-22 |
| report | smtp | 메일 선택 시 | ledger/report.py:29-46 |

# process

- key: 미분류 출금에만 규칙을 적용하며 한 건에 여러 규칙이 맞아도 첫 번째에서 멈춥니다.
- points: 규칙이 없으면 미분류 유지, 재분류 시 규칙으로 붙인 분류 초기화
- evidence: ledger/categorize.py:9-23

## items

- id: match
- title: 출금 한 건의 분류
- example: 민지의 미분류 스타벅스 출금에 우선순위 10과 20의 규칙이 모두 맞으면 10을 적용합니다.
- points: 숫자가 작은 규칙부터 검사, 영문 대소문자 무시
- evidence: ledger/categorize.py:14-21

### entry

- kind: internal
- at: ledger/categorize.py의 run에서 규칙을 컴파일한 뒤 미분류 출금 한 건을 처리하는 반복문
- evidence: ledger/categorize.py:14-17

### nodes

| id | kind | label | desc |
|---|---|---|---|
| selected | start | 미분류 출금 | 분류가 비어 있고 출금인 거래 한 건을 읽습니다. |
| pattern | decision | 일치 규칙 있음? | 우선순위 오름차순으로 적요에서 정규식을 검색합니다. 적요가 없으면 빈 문자열을 검사합니다. |
| write | step | 첫 일치 적용 | 분류와 출처 R을 기록하고 처리 건수를 하나 올립니다. |
| done | end | 분류 지정 | 이번 거래의 나머지 규칙을 건너뜁니다. 변경은 모든 거래를 처리한 뒤 커밋합니다. |
| unchanged | end | 미분류 유지 | 규칙이 없거나 맞지 않으면 분류를 갱신하지 않습니다. |

### edges

| from | to | label |
|---|---|---|
| selected | pattern | |
| pattern | write | 예 |
| pattern | unchanged | 아니오 |
| write | done | |

### exits

| result | where | evidence |
|---|---|---|
| 분류 지정 | 일치한 첫 규칙으로 갱신한 후 반복 중단 | ledger/categorize.py:17-22 |
| 미분류 유지 | 일치 없이 규칙 순회 종료 | ledger/categorize.py:16-22 |

## items

- id: detect
- title: 은행 자동 판별
- points: 첫 데이터 행의 키 검사, 두 키가 모두 있으면 kb 우선
- evidence: ledger/importer.py:15-18, ledger/banks.py:16-21

### entry

- kind: internal
- at: 자동 선택 시 첫 데이터 행을 받은 detect 함수
- evidence: ledger/importer.py:17, ledger/banks.py:16

### nodes

| id | kind | label |
|---|---|---|
| first | start | 첫 행 확인 |
| ko | decision | 적요 키 있음? |
| en | decision | Description 키? |
| kb | end | kb |
| shinhan | end | shinhan |
| error | end | 형식 오류 |

### edges

| from | to | label |
|---|---|---|
| first | ko | |
| ko | en | 아니오 |
| ko | kb | 예 |
| en | shinhan | 예 |
| en | error | 아니오 |

### exits

| result | where | evidence |
|---|---|---|
| kb | 적요 키 확인 | ledger/banks.py:17-18 |
| shinhan | 적요 없이 Description 확인 | ledger/banks.py:19-20 |
| 형식 오류 | 두 키가 없어 ValueError 발생 | ledger/banks.py:21 |

# flows

- key: 두 번째 실행도 별도 이력을 만들지만 이미 저장된 거래의 실행 ID는 바꾸지 않습니다.
- points: 거래 지문에 실행 ID 미포함, 추가되지 않은 건수를 실행별로 기록
- evidence: ledger/importer.py:10-32, ledger/db.py:24-35, tests/test_import.py:4-11

## items

- id: duplicate
- title: 같은 파일을 다시 읽을 때
- example: 민지가 스타벅스 출금 한 건을 담은 kb.csv를 같은 장부에 두 번째로 넣습니다.
- evidence: tests/test_import.py:4-11, ledger/cli.py:13-18, ledger/importer.py:10-45

### steps

| from | to | label | detail | payload | reply | evidence |
|---|---|---|---|---|---|---|
| cli | load | 파일 하나 전달 | 경로 패턴에 맞는 파일마다 가져오기 함수를 호출합니다. | kb.csv | | ledger/cli.py:13-18 |
| load | db | 새 이력 생성 후 커밋 | 파일 경로를 기록합니다. 초기 상태는 STARTED입니다. | | | ledger/importer.py:11-13, ledger/db.py:15-19 |
| load | db | 읽은 행 수 기록 | 양식에 맞게 변환한 뒤 PARSED로 바꿉니다. 아직 커밋하지 않습니다. | row_cnt=1 | | ledger/importer.py:15-19, tests/test_import.py:7 |
| load | db | 같은 계좌 ID 조회 | 은행과 가린 계좌번호가 같은 계좌를 찾아 ID를 읽습니다. | | | ledger/importer.py:22-23, ledger/importer.py:41-45, ledger/db.py:8-14 |
| load | db | 동일 지문으로 삽입 시도 | 계좌 ID, 거래일, 부호 있는 금액, 적요를 조합한 SHA-1 값에 고유 제약이 있습니다. | | | ledger/importer.py:25-29, ledger/db.py:34 |
| db | load | 추가한 거래 0건 | 기존 거래와 같은 지문이라 삽입이 무시됩니다. | rowcount=0 | true | ledger/importer.py:26-30, tests/test_import.py:8-11 |
| load | db | 무시 건수와 완료 기록 | DONE으로 바꾸고 커밋합니다. | dup_cnt=1 | | ledger/importer.py:30-32, tests/test_import.py:11 |
| load | cli | 실행 ID 반환 | 함수는 이번 실행의 ID를 반환하며 명령에서는 이 값을 출력하지 않습니다. | | true | ledger/importer.py:38, ledger/cli.py:16-18 |

# screens

- title: 명령어 구조
- unit: 명령
- frame: terminal
- key: 파일을 읽고 분류한 뒤 월별 합계를 출력하려면 세 명령을 순서대로 실행합니다.
- points: 가져오기와 분류 분리, 규칙 추가와 목록 조회 지원
- evidence: ledger/cli.py:13-53, crontab.example:2

## items

| id | label | path | desc | blocks | evidence |
|---|---|---|---|---|---|
| import | 파일 가져오기 | ledger import | 패턴에 맞는 파일마다 가져오기를 호출합니다. | 파일 경로 패턴, --bank 기본 auto, kb 또는 shinhan | ledger/cli.py:13-18, ledger/banks.py:13-21 |
| categorize | 분류 적용 | ledger categorize | 규칙을 적용합니다. 재분류 옵션은 규칙으로 정한 분류를 먼저 비웁니다. | --rerun, 미분류 출금 검사 | ledger/cli.py:21-24, ledger/categorize.py:9-23 |
| report | 월별 보고 | ledger report | 분류별 출금 합계를 출력합니다. | --month 기본 이번 달, --email 선택 시 전송 요청 | ledger/cli.py:27-30, ledger/report.py:13-31 |
| doctor | 장부 진단 | ledger doctor | 완료나 실패로 끝나지 않은 실행 수와 계좌가 없는 거래 수를 표시합니다. | 미종료 이력 수, 계좌 누락 거래 수 | ledger/cli.py:33-36, ledger/db.py:54-58 |
| add | 규칙 추가 | ledger rule add | 패턴과 분류를 저장합니다. | 정규식 패턴, 분류 이름, --priority 기본 100 | ledger/cli.py:39-47, ledger/categorize.py:14 |
| list | 규칙 목록 | ledger rule list | 우선순위 숫자가 작은 순으로 출력합니다. | ID와 패턴, 분류와 우선순위 | ledger/cli.py:50-53 |

# roles

- skip: 명령 등록부와 처리 함수에서 사용자별 권한 검사를 찾지 못했습니다.

# api

- skip: 진입점은 명령행 도구이며 별도 HTTP 라우트가 없습니다.

# data

- key: 거래는 계좌와 가져오기 실행을 참조하며 분류 결과는 거래에 직접 저장합니다.
- points: 거래 지문은 고유, 규칙 ID 대신 분류명과 출처를 저장
- evidence: ledger/db.py:7-41, ledger/categorize.py:14-19

## clusters

- id: ledger
- label: 장부
- desc: 거래와 계좌 및 실행 이력을 연결합니다. 규칙 테이블은 분류할 때 읽습니다.
- evidence: ledger/db.py:8-41, ledger/categorize.py:14-19

### tables

- name: accounts
- label: 계좌
- desc: 은행과 가린 계좌번호 조합을 유일하게 유지합니다.
- evidence: ledger/db.py:8-14, ledger/importer.py:41-45

#### columns

| name | type | pk | desc |
|---|---|---|---|
| id | integer | true | 거래가 참조하는 계좌 ID |
| bank | text | | 은행 구분값 |
| acct_no_mask | text | | 끝 네 글자를 남기고 앞을 별표로 가린 계좌번호 |
| alias | text | | 계좌에 둘 수 있는 선택 텍스트 |

#### sample

- id: 1
- bank: kb
- acct_no_mask: ********6789

### tables

- name: txns
- label: 거래
- key: true
- desc: 금액은 절댓값으로 보관하고 입출금 방향은 별도 열에 둡니다.
- evidence: ledger/db.py:24-35, ledger/importer.py:21-30, ledger/categorize.py:9-21, ledger/banks.py:4-10

#### columns

| name | type | pk | fk | desc |
|---|---|---|---|---|
| id | integer | true | | 거래 ID |
| account_id | integer | | accounts.id | 연결된 계좌 ID |
| run_id | integer | | runs.id | 이 거래를 추가한 실행 ID |
| txn_dt | text | | | kb는 거래일시의 앞 열 글자, shinhan은 Date 값 |
| amt | integer | | | 부호를 뺀 금액 |
| dr_cr | text | | | 음수면 출금 D, 그 외는 입금 쪽 C로 기록하므로 0도 C |
| memo_raw | text | | | 적요 또는 Description 원문 |
| cat | text | | | 분류 이름으로 미분류 시 NULL |
| cat_src | text | | | 규칙으로 붙인 분류는 R, 코드 주석에서 수동 분류로 설명한 값은 M |
| row_hash | text | | | 계좌 ID, 거래일, 부호 있는 금액, 적요로 만든 고유 지문 |

#### sample

- id: 1
- account_id: 1
- run_id: 1
- txn_dt: 2026-11-03
- amt: 8900
- dr_cr: D
- memo_raw: 스타벅스
- row_hash: 88d1f51638a333f4156574fe1aaad9d326b0f374

### tables

- name: runs
- label: 가져오기 이력
- desc: 파일을 읽기 전에 이력을 먼저 커밋합니다.
- evidence: ledger/db.py:15-23, ledger/importer.py:10-38

#### columns

| name | type | pk | desc |
|---|---|---|---|
| id | integer | true | 실행 ID |
| src_file | text | | 함수가 받은 파일 경로 |
| status | text | | 실행 상태로 기본값은 STARTED |
| row_cnt | integer | | 완료 시 중복을 포함한 변환 행 수. 저장 실패로 롤백하면 기본값 0 |
| dup_cnt | integer | | 완료 시 거래 삽입 결과가 0건인 횟수. 롤백하면 기본값 0 |
| err_msg | text | | 예외 메시지 앞 500자까지 |
| started_at | text | | 기본값이 CURRENT_TIMESTAMP인 시작 시각 |

#### sample

- id: 1
- src_file: kb.csv
- status: DONE
- row_cnt: 1
- dup_cnt: 0

### tables

- name: rules
- label: 분류 규칙
- desc: 숫자가 작은 우선순위부터 정규식으로 적요를 검사합니다.
- evidence: ledger/db.py:36-41, ledger/categorize.py:14-21, ledger/cli.py:43-47

#### columns

| name | type | pk | desc |
|---|---|---|---|
| id | integer | true | 규칙 ID |
| pattern | text | | 대소문자를 구분하지 않는 검색 패턴 |
| category | text | | 일치한 거래에 붙일 분류 |
| prio | integer | | 우선순위 숫자로 기본값은 100 |

#### sample

- id: 1
- pattern: 스타벅스
- category: 음료
- prio: 20

## relations

| from | to | kind | label | evidence |
|---|---|---|---|---|
| txns | accounts | N:1 | 거래가 속한 계좌 | ledger/db.py:26 |
| txns | runs | N:1 | 거래를 넣은 실행 | ledger/db.py:27 |

# states

- key: PARSED는 커밋 전의 중간 상태입니다. 성공하면 DONE으로 바꾼 뒤 거래와 함께 커밋합니다.
- points: 시작 이력 먼저 커밋, 예외 처리 시 이전 변경 롤백 후 실패 기록
- evidence: ledger/importer.py:10-38, ledger/db.py:15-23

## items

- id: run
- entity: runs.status
- title: 파일 하나의 가져오기
- initial: STARTED
- evidence: ledger/db.py:15-23, ledger/importer.py:10-38

### states

| id | label | desc | terminal |
|---|---|---|---|
| STARTED | 시작 | 파일 경로를 넣으면 기본 상태가 지정되고 곧바로 커밋됩니다. | |
| PARSED | 변환 | 전체 행 변환을 마치고 행 수를 쓴 상태입니다. 아직 커밋 전입니다. | |
| DONE | 완료 | 모든 행을 처리하고 무시한 건수를 기록합니다. | true |
| FAILED | 실패 | 예외 처리에서 롤백한 뒤 오류를 기록하고 커밋하면 예외를 다시 던집니다. | true |

### transitions

| from | to | trigger | actor | note | evidence |
|---|---|---|---|---|---|
| STARTED | PARSED | 변환 완료 | 가져오기 함수 | 변환한 행 수와 함께 갱신합니다. | ledger/importer.py:15-19 |
| PARSED | DONE | 전체 처리 | 가져오기 함수 | 거래 저장과 함께 커밋합니다. | ledger/importer.py:21-32 |
| STARTED | FAILED | 예외 처리 | 가져오기 함수 | 파일 열기나 변환에서 예외가 나면 롤백 후 시작 이력에 실패를 기록합니다. | ledger/importer.py:11-18, ledger/importer.py:33-37 |
| PARSED | FAILED | 저장 오류 | 가져오기 함수 | 거래 저장 중 예외가 나면 PARSED를 포함한 미커밋 변경을 롤백한 후 실패를 기록합니다. | ledger/importer.py:12-14, ledger/importer.py:19-37 |

# pitfalls

- key: 도움말이나 주석과 실행 코드가 다를 때는 실제 쿼리와 출력을 확인하세요.
- evidence: ledger/cli.py:33-36, ledger/db.py:54-58, ledger/report.py:1-31

## items

| title | what | impact | checked | evidence |
|---|---|---|---|---|
| 진단 명령에 중복 검사가 빠져 있습니다 | 도움말은 중복 지문을 언급하지만 실제로는 미종료 실행과 계좌 없는 거래만 셉니다. | 진단 결과만으로 중복 검사 여부를 판단할 수 없습니다. | read | ledger/cli.py:33-36, ledger/db.py:54-58 |
| 같은 은행의 서로 다른 계좌가 합쳐질 수 있습니다 | 길이가 같고 끝 네 자리가 같은 두 계좌는 같은 가림값이 됩니다. 은행과 이 값으로만 계좌를 찾습니다. | 두 계좌의 거래가 같은 계좌 ID로 저장될 수 있습니다. | read | ledger/importer.py:41-45, ledger/db.py:8-14 |
| 헤더만 있는 파일은 자동 판별에 실패합니다 | 은행을 자동으로 고를 때 첫 데이터 행을 바로 읽습니다. 데이터 행이 없으면 인덱스 오류가 납니다. | 실패 이력이 남고 예외가 다시 발생합니다. | reproduced | ledger/importer.py:14-18, ledger/importer.py:33-37 |
| 월별 보고에 입금 목록은 없습니다 | 파일 첫 설명과 달리 월별 조회 두 곳 모두 출금만 집계하며 입금 목록을 따로 출력하지 않습니다. | 이 보고서에서 입금 내역을 확인할 수 없습니다. | read | ledger/report.py:1, ledger/report.py:13-31 |

# codemap

- key: 새 은행 양식은 파서 구현과 등록, 자동 판별을 함께 확인하세요.
- points: 명령 등록은 cli.py, 스키마는 db.py
- evidence: ledger/banks.py:1-21, ledger/cli.py:10-53, ledger/db.py:7-42

## tree

| path | role | key | evidence |
|---|---|---|---|
| pyproject.toml | 의존성과 실행 진입점 | | pyproject.toml:1-8 |
| ledger/cli.py | 명령 등록과 인자 전달 | true | ledger/cli.py:10-53 |
| ledger/banks.py | 은행별 변환과 자동 판별 | | ledger/banks.py:4-21 |
| ledger/importer.py | 파일 읽기와 거래 저장 | true | ledger/importer.py:10-45 |
| ledger/db.py | 장부 구조와 진단 | | ledger/db.py:7-58 |
| ledger/categorize.py | 출금 분류 | | ledger/categorize.py:9-23 |
| ledger/report.py | 지출 집계와 메일 발송 요청 | | ledger/report.py:10-46 |
| tests/test_import.py | 중복 가져오기 회귀 테스트 | | tests/test_import.py:4-11 |
| crontab.example | 새벽 02:30에 가져오기 성공 후 분류하고 분류 성공 후 메일 보고를 호출하는 예시 | | crontab.example:1-2 |

## tasks

| want | how | open | evidence |
|---|---|---|---|
| 은행 양식 추가 | 공통 거래 필드를 반환하는 파서를 작성해 `PARSERS`에 등록하고 `detect`에 판별 조건을 추가합니다. 명령 도움말의 은행 목록도 확인합니다. | ledger/banks.py, ledger/importer.py, ledger/cli.py | ledger/banks.py:1-21, ledger/importer.py:15-28, ledger/cli.py:14 |
| 초과 경고 기준 변경 | 배율 상수와 실제 비교 연산을 함께 확인합니다. | ledger/report.py | ledger/report.py:10, ledger/report.py:24-26 |

# runbook

- key: 데이터 파일은 LEDGER_DB로 지정하며 메일 옵션을 쓸 때는 발송 설정도 필요합니다.
- points: 기본 경로는 ~/.ledger/ledger.db, 보고서를 출력한 다음 전송 요청
- evidence: ledger/db.py:45-51, ledger/report.py:27-46

## local

| cmd | desc | status | note | evidence |
|---|---|---|---|---|
| uv sync --offline | 로컬 캐시로 의존성 준비 | ran | uv 0.11.13에서 성공했지만 프로젝트 패키지 설정이 없어 명령 진입점 설치를 건너뛰었습니다. | README.md:3-4, pyproject.toml:1-8 |
| uv run --offline ledger --help | 동기화 후 명령 실행 확인 | failed | 임시 복사본에서 ledger 실행 파일을 찾지 못해 종료 코드 2로 실패했습니다. | README.md:3-4, pyproject.toml:7-8 |
| uv run --offline python -B -c "from ledger.cli import app; app()" --help | 명령 진입점을 거치지 않고 앱 직접 호출 | ran | 도움말과 명령 목록을 확인했습니다. | ledger/cli.py:10-53 |
| uv run --offline --no-project --with pytest python -B -m pytest -q -p no:cacheprovider | 로컬 캐시에 pytest가 있는 환경에서 중복 가져오기 테스트 실행 | ran | 1개 통과. 같은 파일을 두 번 읽은 뒤 거래 한 건과 두 번째 실행의 무시 건수 1을 확인했습니다. | tests/test_import.py:4-11 |

## env

| name | desc | required | evidence |
|---|---|---|---|
| LEDGER_DB | SQLite 파일 경로 | false | ledger/db.py:47 |
| SMTP_HOST | 메일 서버 주소 | 메일 발송 시 | ledger/report.py:43 |
| SMTP_USER | 메일 서버 사용자 | 메일 발송 시 | ledger/report.py:45 |
| SMTP_PASS | 메일 서버 로그인에 사용 | 메일 발송 시 | ledger/report.py:45 |
| SMTP_FROM | 발신자 | 메일 발송 시 | ledger/report.py:41 |
| REPORT_TO | 보고서 수신자 | 메일 발송 시 | ledger/report.py:41 |

# glossary

- evidence: ledger/importer.py:10-32, ledger/categorize.py:9-21

## items

| term | aka | meaning | evidence |
|---|---|---|---|
| 거래 지문 | row_hash | 같은 거래의 재입력을 가려내는 해시값입니다. | ledger/importer.py:24-30, ledger/db.py:34 |
| 재분류 | --rerun | 규칙으로 지정한 분류를 비우고 미분류 출금에 현재 규칙을 적용합니다. | ledger/categorize.py:9-21, ledger/cli.py:21-24 |

# quiz

- evidence: ledger/categorize.py:9-21, ledger/report.py:10-26, tests/test_import.py:4-11

## items

| q | choices | answer | why | section | evidence |
|---|---|---|---|---|---|
| 빈 장부에 출금 한 건을 넣은 직후 같은 파일을 다시 넣으면 거래는 총 몇 건일까요? | 한 건, 두 건, 모두 사라짐 | 0 | 기존 거래와 지문이 같아 두 번째 삽입을 무시합니다. | flows | tests/test_import.py:4-11, ledger/importer.py:24-30 |
| 직접 지정한 분류가 있는 출금을 재분류하면 어떻게 될까요? | 무조건 지워짐, 첫 규칙으로 교체, 직접 정한 분류 유지 | 2 | 규칙으로 정한 분류만 비우고 분류가 없는 출금만 다시 검사합니다. | process | ledger/categorize.py:11-21 |
| 같은 분류의 지출이 전월 100원에서 이번 달 120원이 됐습니다. 초과 표시가 붙을까요? | 붙음, 붙지 않음, 입금액에 따라 다름 | 1 | 정확히 1.2배이므로 초과하지 않았습니다. | budget | ledger/report.py:10, ledger/report.py:15-26 |

# extra

- id: budget
- title: 월별 지출 경고 기준
- key: 같은 분류의 전월 지출과 비교합니다.
- headers: 전월 지출, 이번 달 지출, 초과 표시
- evidence: ledger/report.py:10-26

## rows

| cells | evidence |
|---|---|
| 없음, 121원, 없음 | ledger/report.py:19-25 |
| 100원, 119원, 없음 | ledger/report.py:10, ledger/report.py:25 |
| 100원, 120원, 없음 | ledger/report.py:10, ledger/report.py:25 |
| 100원, 121원, !! over | ledger/report.py:10, ledger/report.py:25 |


# extra

- id: connection
- title: SQLite 연결 재사용
- key: 같은 프로세스 안에서 인자 없는 conn 호출 결과를 캐시합니다.
- headers: 호출 시점, 처리 내용
- evidence: ledger/db.py:45-51, ledger/importer.py:11, ledger/importer.py:42, ledger/cli.py:46-47

## rows

| cells |
|---|
| 최초 호출, LEDGER_DB 또는 기본 경로로 연결하고 스키마를 적용합니다. |
| 같은 프로세스의 후속 호출, 캐시에 연결이 있으면 환경 변수를 다시 읽지 않고 그 연결을 반환합니다. |
| 별도 명령 프로세스, 이전 프로세스의 연결 캐시를 공유하지 않습니다. |
