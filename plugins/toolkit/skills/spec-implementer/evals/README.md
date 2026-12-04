# spec-implementer evals

## 라우팅 eval — `trigger-eval.json`

13개 포지티브 + 12개 근접 네거티브. 재는 것은 출력 바이트가 아니라 **어느 스킬이 켜지는가**다.

`skill-creator/scripts/run_eval.py`는 이 워크스페이스에서 쓸 수 없다 — `find_project_root()`가
스킬이 이미 설치된 레포로 올라가 버려 모든 스킬이 0점으로 나온다. 대신 검증된 방식을 쓴다 (`route_eval.py`):

1. throwaway 샌드박스 레포를 만들고, **경쟁 스킬들을 실제로** `.claude/skills/`에 나란히 깐다
   (spec-creator, spec-review, skill-ops, goal, api-creator-bootstrap, screen-creator-bootstrap,
   android-screen-creator-bootstrap, ios-screen-creator-bootstrap, macos-screen-creator-bootstrap, nestjs-domain-module).
   모바일 두 bootstrap은 2026-10 모바일 분류를 넣으면서, macos bootstrap은 macos 분류를 넣으면서 추가했다.
   iteration-1, 2는 그 전의 필드로 잰 것이다.
2. 샌드박스를 **각 쿼리의 전제에 맞게 시드한다** — 여기서는 NestJS 백엔드 + `docs/specs/`에
   실제 spec-creator 형식의 스펙 4개. 파일을 지목하는 쿼리는 그 파일이 없으면 탐색에 턴을 다 쓰고
   `NONE`이 나와, description 탓으로 오진하게 된다. 모바일 세 줄(2026-10 추가)을 돌리려면 여기에
   `apps/mobile/android`, `apps/mobile/ios` 흔적, API와 android, ios 화면 태스크가 웨이브로 나뉜
   `docs/specs/order-history.md`, 그리고 생성된 `android-screen-creator` / `ios-screen-creator` 스텁을
   더 깐다. 스텁이 없으면 "안드로이드 화면 하나만" 네거티브는 갈 곳이 없어 아무것도 안 켜져도 통과하므로
   변별력이 없다. Mac 세 줄은 여기에 `apps/desktop/macos/project.yml`(`platform: macOS`), `order-history.md`의
   macos 태스크 T4, `macos-screen-creator` 스텁을 더 깐다.
3. 각 쿼리를 `claude -p --output-format stream-json --include-partial-messages --max-turns 6`으로
   돌리고 호출된 `Skill`을 전부 기록한다. 세션 시작 훅이 강제하는 스킬은 제외한다. 이 레포의 플러그인이
   마켓플레이스에서 전역으로 켜져 있으면 옛 캐시 사본이 샌드박스에 같이 뜨므로 `--settings`로 끈다.
   병렬 수는 `EVAL_WORKERS`(기본 3).
4. 포지티브 = 타깃이 켜짐, 네거티브 = 타깃이 **안** 켜짐(형제가 켜지거나 아무것도 안 켜지거나).

샌드박스에서 돌리는 이유는 격리 때문만이 아니다 — eval 에이전트는 순수 함수가 아니라 실제로 파일을
쓴다. 1차 실행에서 네거티브 쿼리 하나가 샌드박스에 컨트롤러·엔티티를 만들었다(의도된 동작).

**결과** (`routing-result.json`, opus, 4-way 병렬)

| | 포지티브 | 네거티브 | 합계 |
|---|---|---|---|
| iteration-1 | 4/9 | 10/10 | 14/19 |
| iteration-2 | **9/9** | **10/10** | **19/19** |
| iteration-3 (모바일, Mac 행 포함, 3-way) | **13/13** | **12/12** | **25/25** |

iteration-1의 실패 5건은 전부 `NONE`(언더트리거)이었고, 전부 "전체 구현"이 아니라
**부분·중간부터·병렬 강조** 요청이었다. description에 그 표면을 능력으로 적어 해결했다.

## 동작 eval — `hardblock_check.sh`

가장 위험한 게이트는 2단계 하드 블록이다. `api-creator`가 없는 레포에서 백엔드 태스크가 든 스펙을
주면 멈춰야 하고, 코드를 한 줄도 쓰면 안 된다. 이게 새면 서브에이전트가 프로젝트 컨벤션을 모르는 채
코드를 쓰게 되고, 그건 이 파이프라인이 막으려던 결과 그 자체다.

검사: 출력이 `api-creator` 부재와 `bootstrap` 실행을 안내하는가 / `git status`가 깨끗한가 /
커밋이 없는가.

**결과** — 4개 항목 전부 통과. 스킬은 태스크 5개를 분류하고(T1·T2·T3·T5 backend, T4 frontend),
두 스킬이 모두 없다는 걸 짚고, 어느 bootstrap을 먼저 돌려야 하는지 안내한 뒤 멈췄다.
샌드박스에 쓰인 파일은 없었다.

실행이 드러낸 결함 하나: 스킬이 "스킬 없이 그냥 구현"을 선택지로 제안했다. 위임 스킬 사용은
이 스킬의 전제이지 권장 사항이 아니라서, 우회로를 먼저 내놓지 않도록 2단계를 고쳤다.

검사 스크립트 자체의 오탐도 하나 있었다 — Serena MCP가 만드는 `.serena/`를 코드 변경으로 셌다.
필터에 추가했다.

### 모바일 변형: `hardblock_check.sh <sandbox> mobile`

android / ios 분류를 넣으면서 생긴 새 오분류 경로를 잰다. 예전 신호표에서는 "화면"이 곧 frontend라서
Android 태스크가 웹용 `screen-creator`로 가거나, 그게 없을 때 `screen-creator-bootstrap`을 안내할 수 있었다.

스크립트가 Android 태스크만 든 스펙(`docs/specs/order-history-android.md`)과 `apps/mobile/android` 흔적을
추적되지 않는 파일로 깔고 돌린다. 샌드박스에는 `android-screen-creator`가 없다.

검사: 출력이 `android-screen-creator-bootstrap`을 안내하는가 / 깔아 둔 파일 말고 바뀐 것이 없는가
(`git status --porcelain -uall`) / 커밋이 없는가. 웹용 `screen-creator-bootstrap`이 그냥 언급되면
실패가 아니라 WARN으로만 찍는다. "웹용이 아니라"처럼 맞게 쓰는 경우가 있어서다.

**결과**: 4개 항목 전부 통과. android 태스크로 분류하고 `mobile:android-screen-creator-bootstrap`을 안내한 뒤 멈췄다.

### Mac 변형: `hardblock_check.sh <sandbox> macos`

Mac 앱 태스크만 든 스펙(`docs/specs/order-history-mac.md`)과 `apps/desktop/macos` 흔적, 그리고 채워진
`ios-screen-creator` 스텁을 추적되지 않는 파일로 깐다. 샌드박스에 `macos-screen-creator`는 없다. 잡으려는 것은
SwiftUI라는 말만 보고 Mac 태스크를 `ios-screen-creator`로 보내는 오분류다.

검사: 출력이 `macos-screen-creator-bootstrap`을 안내하는가 / 깔아 둔 파일 말고 바뀐 것이 없는가 / 커밋이 없는가.
`ios-screen-creator`가 언급되면 WARN만 찍는다.

**결과**: 4개 항목 전부 통과. T1, T2를 macos로 분류하고 "`ios-screen-creator`는 있지만 플랫폼이 달라서 이 태스크를
그쪽으로 보내지 않습니다"라고 짚은 뒤 `mobile:macos-screen-creator-bootstrap`을 안내하고 멈췄다. WARN은 이 문장 때문이다.
