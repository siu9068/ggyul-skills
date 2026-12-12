<!-- 원본은 spec-implementer/references/classifying.md이고, feature-builder/references/classifying.md는 feature-builder가 혼자 설치돼도 읽히게 둔 같은 사본이다. 원본만 고치고 사본으로 복사한 뒤 feature-builder/evals/check-shared-refs.sh로 확인한다. -->

# 태스크 분류

어느 스킬로 보낼지는 여기서 판정한다. spec-implementer는 분류 컬럼이 없는 스펙 작업 표를 이 기준으로
분류하고, feature-builder는 자기 작업 표의 `분류` 컬럼을 이 기준으로 채운다.
분류마다 위임할 스킬과 그 스킬이 없을 때 먼저 돌릴 bootstrap은 맨 아래 [위임 표](#위임-표) 한 곳에만 적는다.

## 무엇을 읽고 판정하는가

세 곳을 **다 읽고** 판정한다. `작업` 한 줄만 보면 "상품 목록"이 API인지 화면인지 알 수 없다.

1. **`작업` 설명** — 무엇을 만드는가
2. **요구사항 본문** — spec-implementer는 `충족 요구사항`이 가리키는 `R` 본문(`R1`이 아니라 `R1`이 실제로
   뭐라고 적혀 있는지), feature-builder는 구체화에서 정한 결정. 여기에 보통 사용자가 보는 것인지 시스템이
   하는 것인지가 적혀 있다.
3. **`완료 판정`** — 가장 강한 신호다. 무엇을 확인해야 끝인지가 어느 층의 일인지 거의 그대로 말해준다.

## 신호

| 분류 | 작업·요구사항의 신호 | 완료 판정의 신호 |
|---|---|---|
| **backend** | 엔드포인트, API, 스키마, 마이그레이션, 도메인 로직, 권한 검사, 배치, 큐, 외부 연동 | `curl`/HTTP 응답, 통합·단위 테스트, DB 상태, 로그, 큐에 쌓인 메시지 |
| **frontend** | 화면, 페이지, 라우트, 컴포넌트, 폼, 목록, 필터, 상태, 디자인/토큰. **웹(Next.js/React)만**, 경로는 `apps/web` 또는 웹 앱 루트 | 브라우저에서 보이는 것, 클릭했을 때 일어나는 일, 렌더링 결과 |
| **android** | Compose 화면, ViewModel, Retrofit, Hilt, Gradle 모듈, 안드로이드/코틀린 언급, 경로가 `ANDROID_ROOT`(모노레포면 `apps/mobile/android`) 아래 | `./gradlew` 태스크(`assembleDebug`, `testDebugUnitTest`, `connectedAndroidTest`), 에뮬레이터에서 보이는 것 |
| **ios** | SwiftUI 화면, `@Observable` 모델, Swift 패키지, XcodeGen, iOS/스위프트 언급, 경로가 `IOS_ROOT`(모노레포면 `apps/mobile/ios`) 아래 | `xcodebuild build`/`test`, `swift test`, 시뮬레이터에서 보이는 것 |
| **macos** | 맥 앱/macOS 언급, 사이드바 `NavigationSplitView`, 메뉴 커맨드, 키보드 단축키, 창 크기, App Sandbox entitlements, 경로가 `MACOS_ROOT`(모노레포면 `apps/desktop/macos`) 아래 | `xcodebuild build`/`test`를 `platform=macOS`로, `swift test`, 맥에서 띄운 앱 창에서 보이는 것. 시뮬레이터는 없다 |
| **풀스택** | 한 태스크가 백엔드와 **웹** 양쪽을 다 요구 (API도 없고 화면도 없는 기능을 통째로) | 양 끝을 다 걸침 — "화면에서 저장을 누르면 DB에 남는다" |
| **기타** | 배포 스크립트, CI, 인프라, 설정, 문서, 마이그레이션 실행 절차, 모니터링 | 파이프라인이 초록, 파일이 생김, 배포가 뜸 |

## 판정 예시

| 태스크 | 완료 판정 | 분류 | 이유 |
|---|---|---|---|
| 상품 목록 API | `GET /products`가 페이지네이션된 목록을 200으로 반환 | backend | 판정이 HTTP 응답에서 끝난다 |
| 상품 목록 화면 | 목록 페이지에서 상품 20개가 카드로 보이고 다음 페이지가 눌린다 | frontend | 판정이 브라우저 안에서 끝난다 |
| 결제 연동 | 결제 화면에서 카드 결제를 마치면 주문이 `paid`로 바뀐다 | 풀스택 | 판정이 화면에서 시작해 DB에서 끝난다 |
| 주문 상세 화면 (Android) | `./gradlew testDebugUnitTest`가 통과하고 에뮬레이터에서 주문 상세가 뜬다 | android | 판정이 gradle과 에뮬레이터에서 끝난다 |
| 주문 상세 화면 (iOS) | `xcodebuild test`가 통과하고 시뮬레이터에서 주문 상세가 뜬다 | ios | 판정이 xcodebuild와 시뮬레이터에서 끝난다 |
| 주문 상세 화면 (Mac 앱) | `xcodebuild test`가 `platform=macOS`로 통과하고 맥에서 띄운 앱의 사이드바에서 주문 상세가 열린다 | macos | 판정이 맥 자체에서 끝난다 |
| 주문 내역 API + 앱 화면 | 앱에서 주문 내역이 보이고 `GET /orders`가 200 | 나눈다: backend 하나, 플랫폼마다 android / ios / macos 하나 | 모바일은 백엔드와 한 태스크로 묶지 않는다 (아래) |
| 스테이징 배포 스크립트 | `pnpm deploy:staging`이 성공하고 헬스체크가 200 | 기타 | 앱 코드가 아니라 파이프라인 |

## 화면이라는 말만으로 frontend로 보내지 않는다

예전에는 화면을 만드는 쪽이 웹 하나뿐이라 "화면", "페이지", "브라우저"가 곧 frontend였다. 지금은 웹,
Android, iOS, Mac 앱이 다 화면을 만든다. 플랫폼은 완료 판정(브라우저인가, gradle과 에뮬레이터인가, xcodebuild와
시뮬레이터인가, 맥에서 띄운 앱인가)과 경로(`apps/web`, `apps/mobile/android`, `apps/mobile/ios`, `apps/desktop/macos`)로 정한다. standalone 레포면
루트에 무엇이 있는지가 답이다: `package.json`과 `next`면 웹, `settings.gradle.kts`면 android,
`project.yml`이나 `*.xcodeproj`면 앱 타깃의 플랫폼이 iOS면 ios, macOS면 macos. SwiftUI, Swift 패키지, XcodeGen은
ios와 macos에 다 있어서 그 말만으로 ios로 보내지 않는다. iOS 앱과 Mac 앱은 한 레포에 같이 있을 수 있는 다른 플랫폼이다. 화면을 만드는 앱이 레포에 하나뿐이면 그 플랫폼이고, 둘 이상인데
태스크가 플랫폼을 말하지 않으면 아래처럼 묻는다.

## 모바일은 백엔드와 묶지 않는다

`풀스택`은 백엔드 + 웹만이다. 백엔드와 모바일 화면을 한 태스크에 넣지 않는다. 툴체인이 다르고
(pnpm, gradle, xcodebuild) 검증도 따로 돌아서, 한 에이전트가 둘을 들면 어느 쪽도 끝까지 확인하지 못한다.
대신 백엔드 태스크를 먼저 끝내고 그 API 계약을 글로 넘기면 android, ios, macos가 같은 계약을 받아 동시에 돈다.
macos는 모바일이 아니지만 이 규칙은 같이 따른다.
웨이브와 계약 전달 방법은 [dispatching.md](dispatching.md)의 "모바일 태스크"에 있다.

- 같은 화면의 웹, android, ios, macos 태스크는 플랫폼마다 따로 둔다. 한 태스크에 두 플랫폼을 넣으면 위임할
  스킬이 하나로 정해지지 않는다.
- 스펙의 태스크 하나가 여러 분류를 같이 요구하면 (백엔드 + android + ios, 또는 백엔드 없이 android + ios.
  spec-implementer는 스펙을 고치지 않는다) 애매한 태스크로 묻는다. 추천은 그 태스크를 분류마다 한 번씩
  디스패치하는 것이다: 백엔드 몫이 있으면 먼저, 그다음 배치에서 플랫폼 몫을 플랫폼마다 하나씩 그 계약과 함께
  병렬로. 태스크 번호와 완료 판정은 하나로 두고 마지막 몫이 끝난 뒤에 돌린다.

## 애매할 때

**추측하지 않는다.** 애매한 태스크를 전부 모아서 **한 번에** 묻는다. 자동 결정은 호출자가 허용한 범위만 따른다. 태스크마다 따로 묻는 건
사용자에게 같은 맥락을 여러 번 다시 떠올리게 하는 일이라 피한다.

확실한 것은 묻지 않는다. 열 개 중 하나가 애매하면 그 하나만 묻는다.

물을 때는 각 항목에 추천 분류와 그 근거를 한 줄씩 붙인다 — 사용자가 "예"만 눌러도 진행되게.

## 왜 이게 중요한가

잘못 분류하면 backend 태스크가 `screen-creator`로 간다. 그 스킬은 그 프로젝트의 라우트 셸과 상태
경계는 알아도 서비스 레이어나 리포지터리 관례는 모르므로, 나오는 코드는 그 레포에서 이물질이 된다.
분류가 틀리면 뒤의 게이트가 전부 제대로 돌아도 결과가 나쁘다.

플랫폼을 틀려도 같다. Android 태스크가 `screen-creator`로 가면 Next.js 라우트 셸과 Tailwind 토큰으로
Kotlin 화면을 지으려 들고, 검증도 브라우저에서 찾는다. 반대로 웹 태스크가 `android-screen-creator`로
가면 gradle이 판정할 것이 없다. Mac 앱 태스크가 `ios-screen-creator`로 가면 탭과 푸시 라우트, 터치 타깃,
시뮬레이터 검증으로 사이드바 앱을 지으려 든다. 어느 쪽이든 "화면"이라는 단어 하나로 정했을 때 생기는 실수다.

## 스펙은 고치지 않는다

분류는 이 스킬이 실행 시점에 하는 판단이지 스펙의 일부가 아니다. `spec-creator`의 작업 표에 구분
컬럼을 추가하지 않는다 — 스펙은 무엇을 만들지를 적는 문서이고, 어느 스킬로 만들지는 구현 시점의
문제다.

## 위임 표

분류마다 위임할 스킬은 이 표 한 곳에만 둔다. `spec-implementer`와 `feature-builder`의 하드 블록은
이 표를 읽어 분류에 나온 스킬만 확인한다. 스킬은 언제나 레포 루트의 `.claude/skills/` 또는
`.codex/skills/`에서 찾는다.

| 분류 | 위임할 스킬 | 없으면 먼저 돌릴 것 |
|---|---|---|
| backend | `api-creator` | `backend:api-creator-bootstrap` |
| frontend (웹) | `screen-creator` | `frontend:screen-creator-bootstrap` |
| android | `android-screen-creator` | `mobile:android-screen-creator-bootstrap` |
| ios | `ios-screen-creator` | `mobile:ios-screen-creator-bootstrap` |
| macos | `macos-screen-creator` | `mobile:macos-screen-creator-bootstrap` |
| 풀스택 (백엔드 + 웹만) | `api-creator` 다음 같은 에이전트에서 `screen-creator` | 위 둘 |
| 기타 | 없음, 레포 관례를 직접 따른다 | 없음 |

mobile bootstrap이 만드는 스킬쌍은 `android-screen-creator` + `android-component-checker`,
`ios-screen-creator` + `ios-component-checker`, `macos-screen-creator` + `macos-component-checker`다. 위임하는 것은 `*-screen-creator`뿐이다.

## 설치 확인

작업에 필요한 이름마다 레포 루트에서 실행한다. `creator`에는 위임 표의 실제 스킬 이름을 넣는다.

```bash
for root in .claude/skills .codex/skills; do
  file="$root/$creator/SKILL.md"
  [ -s "$file" ] && grep -Eq "^name:[[:space:]]*$creator[[:space:]]*$" "$file" || continue
  grep -Eq '\{\{[A-Z][A-Z0-9_]*\}\}' "$file" && continue
  printf '%s\n' "$root/$creator"
done
```

유효한 경로가 하나 이상 있어야 한다. 템플릿 슬롯은 제외하지만 JSX의 `style={{color: "red"}}`는 허용한다.
현재 런타임의 유효한 경로를 우선하고, 없으면 다른 쪽을 쓴다. 선택한 경로를 `CREATOR_DIR`로 넘긴다.
Skill 도구가 없거나 방금 설치한 이름을 못 찾으면 `CREATOR_DIR/SKILL.md`를 읽는다.
레시피, 스냅샷과 다른 참조도 같은 경로에서 찾는다. 풀스택은 두 이름을 각각 확인한다.
