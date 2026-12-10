# artifact-sync 세트 + backlog-creator evals

## 스크립트 자체 검사

```bash
python3 ../scripts/test_sync_state.py                       # sync_state.py, dc2md.py (14개)
python3 ../../artifact-sync-docs/scripts/test_docs_state.py  # docs_state.py
python3 ../../backlog-creator/scripts/test_check_backlog.py  # check_backlog.py (3개)
```

## 라우팅: `trigger-eval.json`, `route_eval.py`, `build_sandbox.sh`

`build_sandbox.sh <빈 디렉터리>`는 다음을 갖춘 샌드박스를 만든다.

- 이 세트 6개와 backlog-creator
- 경쟁 스킬 9개(artifact-build 3개, jira-with-feature-builder, feature-builder, spec-creator, spec-implementer, slide-creator, skill-ops)
- 연결된 캔버스 사본: 가짜 URL, 보드 3개

`route_eval.py`는 첫 의미 있는 Skill 호출로 채점한다. artifact-sync와 init은 정상 동작으로 곧이어 워커를 부르기 때문이다.

격리 조건은 `--strict-mcp-config`(MCP 서버 없음)와 `--disallowedTools Artifact ArtifactData ArtifactComments`다.
그래서 쿼리가 실제 캔버스에 게시하거나 Jira에 쓸 수 없다. 이 레포 플러그인의 옛 캐시 사본은 `--settings`로 끈다.

| 실행 | 결과 | 비고 |
|---|---|---|
| 2026-11-27 r1~r3 (claude-opus-5-5, 각 1런) | 32/32, 32/32, 32/32 | 시간 초과 0. 쿼리는 positive 23(스킬마다 description을 거의 그대로 옮긴 positive control 1개 포함)과 negative 9(make-pdf, artifact-build, artifact-build-ingest, jira-with-feature-builder, feature-builder, slide-creator, 무관 3) |
| 2026-12-10 r1 (opus, 1런) | 40/40 | 시간 초과 0. artifact-sync-docs 쿼리 8개 추가: positive 5(positive control 1개 포함), negative 3(onboarding-atlas, artifact-sync, 무관 1). 샌드박스에 artifact-sync-docs와 onboarding-atlas를 더했다 |

## 동작

### B1: 실제 캔버스(보드 45개, 페이지 6개) init. 원격은 읽기만 했다

| 결과 | 비고 |
|---|---|
| `INIT OK` | `PULL OK` 47개 파일 |
| status `--remote` | `IN_SYNC` |
| `lint` | 실제 보드 45개 모두 OK |
| md | 6개 |
| html | Entire project zip |
| pdf | 5/6 |
| 재init | 중복 없음 |
| 2회차 pull | `NOOP`, 무변경 |

pdf가 5/6이었던 이유는 마지막 `ds` 페이지의 일시 실패다. 고친 뒤 재실측은 `EXPORT OK html=OK pdf=6/6`, 2분 14초였다.

### B2: 테스트 전용 캔버스 T1~T9

| 시나리오 | 결과 |
|---|---|
| init | 통과 |
| 비대화형 push가 `ABORTED` | 통과 |
| push와 `NOOP` | 통과 |
| 원격 단독 변경 pull | 통과 |
| 같은 파일 다른 줄 병합 | 통과 |
| 충돌(비대화형 `CONFLICT`, 원격 채택) | 통과 |
| 원격 변경 중 push가 `BLOCKED` | 통과 |
| 오케스트레이터 편집 흐름 | 통과 |
| lint가 push를 막음 | 통과 |

모두 통과했지만 실행자가 결함 하나를 찾았다. list만 하고 publish하면 도구가
"You haven't viewed the latest version"으로 거부한다. 경로를 지정한 read도 '봤음'으로 치지 않는다.
경로 없는 `{action: "read", url}` 뒤에만 게시된다(직접 재현함). push 5단계와 layout.md "게시 전 읽기"에 반영했다.

### B2 r2: 새 세션 조건의 R1~R6

| 시나리오 | 결과 |
|---|---|
| status | 통과 |
| pull | 통과 |
| 새 세션 push 첫 시도 성공 | 통과 |
| 원격 변경 중 push 차단과 복구 | 통과 |
| 보드 삭제 `null` 게시 | 통과 |
| 멱등성 | 통과 |

### backlog-creator: B1의 실제 md

| 실행 | 결과 |
|---|---|
| 비대화형 | `BACKLOG DRAFT`, 무변경 |
| 승인 후 | 에픽 10, 스토리 32, `BACKLOG CHECK OK` |
| 보강 | 무변경, in-progress 스토리 바이트 동일 |

감사에서 지어낸 정책은 없었다. 대신 예외 상태 4건이 누락됐다. 이를 막으려고 AC 7개 상한보다 원문 예외 상태를 앞세우는 규칙을 넣었다.
보강 모드의 근거 변경 판정은 `--sources` 해시 블록으로 바꿨다. INDEX 상태 불일치는 검사에 추가했다.

### artifact-sync-docs: `../../artifact-sync-docs/evals/build_fixture.sh` 픽스처, `--only 00,09,04`

화면 2개, API 4개짜리 앱과 가짜 URL로 연결된 빈 캔버스다. Artifact 도구 없이 돌려서 게시는 하지 않았다.

| 항목 | 결과 |
|---|---|
| 작성 7회, 검토 11회 | 00, 09, 04, needs 모두 `자체 승인`. 04는 1차 `검토 실패` 뒤 2차에서 통과 |
| 보드 | 11개, `LINT OK`, `STAMP OK cells=32` |
| 04 스토리보드 | 화면마다 보드 하나, 머리 줄, 와이어프레임과 번호 원, 화면 설명, 기능 상세 카드 |
| 종료 줄 | `DOCS PARTIAL` (원격 없음) |
| 2패스 `plan` | 00, 09는 다시 잡히지 않음. 04는 근거 문서 01, 02, 03이 새로 쓰일 차례라 함께 잡힘 |

실행자가 결함 28건을 지적했다. 고친 것: 2차 목록에 한 번도 쓰지 않은 문서가 들어가던 것, 빈 캔버스에서 형식의 본이 없던 것(`board-skeleton.dc.html`),
00의 둘째 보드 이름, 없는 페이지로 가는 링크 규칙, 00 관계 표의 출처, 재검토가 매번 새 지적을 내던 것, 캔버스 페이지와 보고 표의 순서,
`기존` 문서를 다시 쓸 때 사람 보드를 지우던 것, `references/agents.md`가 macOS에서 프로젝트 지침으로 읽히던 것.
기준이 없는 캔버스에서 원격을 못 읽으면 `DOCS BLOCKED`인 것은 의도한 동작이라 SKILL.md에 이유를 적었다.

### artifact-sync-docs r2: 기계 검사와 ID 형식 표를 넣은 뒤, 새 픽스처, `--only 00,09,04`

| 항목 | 결과 |
|---|---|
| 1차, 2차 `DS check` | 00, 09, 04 모두 첫 번에 PASS |
| 1차, 2차 검토 | 모두 첫 번에 PASS. r1에서는 04가 1차에 세 번 연속 FAIL이었다 |
| ID | `SCR-001`, `SCR-002`, `LN-00` 등 표 형식과 일치 |

고친 검사를 r2 산출물에 다시 돌려 문서 번호 링크 오탐 하나를 고쳤고, 04의 `fn-*` 보조 앵커 4개를 실제 위반으로 잡았다.

### artifact-sync-docs r3: 고치기와 재검토 루프

r2의 04에 역할별 표시 차이를 지우는 결함을 넣고 4~6단계를 돌렸다.

| 단계 | 결과 |
|---|---|
| check 1회차 | `fn-*` 앵커 4건 FAIL. 작성자가 고침 |
| check 2회차 | PASS |
| 검토 1회차 | FAIL. 넣은 결함 세 곳을 모두 지시 줄을 인용해 지적 |
| 고친 뒤 check 3회차 | PASS |
| 같은 검토자 재검토 | PASS. 직전 지적 밖의 새 지적 없음 |
| 최종 | `자체 승인`, 고친 횟수 2 |

## 아직 돌리지 않은 것
- artifact-sync-docs: 실제 캔버스 생성과 게시(1절 새 캔버스, 7절), 32개 문서 전체 실행, 05 UI 디자인 시안, 보드 렌더링 확인, 고친 지시문으로 재실행

- 쓰기 권한이 없는(공유받은) 캔버스에서의 push
- 업로드 이미지(`/_blob`)를 새로 넣는 편집
- backlog-creator의 고친 규칙으로 실제 md 전체 재생성. 비용 때문이다. 고친 검사기는 r1 산출물에 돌려 INDEX 상태 불일치를 잡았다.
- 테스트 캔버스 https://claude.ai/artifact/63mTZH5PHgjf1ZtH636x3X 는 남아 있다. 필요 없으면 지운다.
