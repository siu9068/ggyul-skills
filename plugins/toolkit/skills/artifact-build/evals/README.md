# artifact-build 세트 evals

## 라우팅 — `trigger-eval.json`, `route_eval.py`, `build_sandbox.sh`

`build_sandbox.sh <빈 디렉터리>`가 경쟁 스킬을 실제로 나란히 깐 샌드박스를 만든다: 이 세트 셋, spec-implementer, spec-creator,
spec-review, feature-builder, project-setup, skill-ops, goal, design-system-import, native-design-system-import,
nextjs-bootstrap, nestjs-bootstrap, 그리고 채워진 creator 스텁 넷. 쿼리가 가리키는 `docs/specs/party-app.md`,
`docs/artifact/party-app/manifest.json`도 깐다.

`route_eval.py <샌드박스> trigger-eval.json <out.json>`은 쿼리마다 `claude -p`를 돌리고 **첫 의미 있는 Skill 호출**로
채점한다. artifact-build는 정상 동작으로 곧이어 ingest를 부르므로, 스트림 전체에서 찾으면 ingest의 네거티브가 거짓 FAIL이 된다.
`expect`가 이 세트(+ spec-implementer)면 그 스킬이 첫 호출이어야 PASS, 밖이면 첫 호출이 세트 밖이어야 PASS다.
이 레포 플러그인의 옛 캐시 사본은 `--settings`로 끈다.

| 실행 | 결과 | 비고 |
|---|---|---|
| 2026-11-07 r1 (opus, 1런) | 20/21 | `claude.ai/chat/...?artifact=` 채팅 링크 쿼리를 `anthropic-skills:docs`가 가져감 (경쟁 스킬에 뺏김) |
| 2026-11-07 r2 (opus, 1런) | 21/21 | artifact-build description에 채팅 링크와 아티팩트 링크를 명시적으로 주장 |
| 2026-11-07 r3 (opus) | 13/13 | 채팅 링크 쿼리 7/7, docs 네거티브 두 개 각 3/3. 요약, 디자인 수정 요청을 artifact-build가 가져가지 않음 |

## 동작 — ingest를 실제 Design 캔버스에

2026-11-07, 224개 콘텐츠 파일 캔버스. 추출은 28페이지로 제한했다. `INGEST OK`, coverage OK, 추출 sonnet 6개 병렬
약 114만 토큰, 단일 병합 43.7만 토큰 23분. 실행자가 지적해 고친 것:

- 변경 로그(`V3_01_AppLog`)가 가장 최신 규범인데 `superseded`로 버려져 삭제된 게임이 스펙에 남았다. kind `decision`을 추가했다.
- 화면 글자가 `renderVals()`와 `data-props`에 있는데 "`<x-dc>` 안만 본다" 규칙이 그것을 뺐다.
- canvas `page`는 `pages[].id`이고, 섹션 제목은 띠 보드이며, 스티키 노트에 요구사항이 있다.
- coverage.py가 `### 기능 요구사항` 같은 하위 제목 아래 R을 못 찾았고, 출처 id, 제외 목록, 웨이브 포함과 순서를 안 봤다.
- 단일 병합은 223페이지 규모를 못 견딘다. 절 작성 병렬과 조립 하나로 나눴다. 묶음 상한은 250KB에서 120KB로 낮췄다.
- Android 완료 판정이 iOS 행에 복사됐다 ("OS 뒤로 가기").

고친 뒤의 ingest 전체 재실행은 하지 않았다 (비용). coverage.py 새 검사는 그 실행의 스펙에 돌려 OK였다.

## 아직 돌리지 않은 것

- artifact-build 전체 루프와 artifact-build-verify의 실제 실행. 빌드되는 앱과 기기가 필요하다.
- spec-implementer 자동승인 모드의 실제 실행. 대신 orchestrator와 함께 sonnet 리뷰어로 두 시나리오 dry-run을 했고 15개 지적을 반영했다.
