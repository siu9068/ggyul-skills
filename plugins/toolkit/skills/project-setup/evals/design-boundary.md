# 2.2 디자인시스템 단계 추가 시 경계 검증

`design-system-import`를 체인 2.2단계로 넣으면서 description에 그 이름이 들어갔다.
그러면 `project-setup`이 `design-system-import`의 쿼리를 가로챌 위험이 생긴다 — 이걸 잰 것.

전제가 정반대라 **샌드박스를 둘로 나눠** 돌렸다. 디자인 전용 쿼리는 이미 선 Next 앱
(`globals.css` + `@theme inline`, `components.json`, `src/atomics/ui/`)이 있어야 말이 되고,
체인 쿼리는 빈 디렉터리여야 말이 된다. 한 샌드박스로 합치면 한쪽 전제가 다른 쪽을 뒤집는다.

**결과 10/10** (`design-boundary-result.json`)

| 샌드박스 | 쿼리 | 결과 |
|---|---|---|
| 기존 Next 앱 | 디자인 전용 5개 | 5/5 `design-system-import` |
| 빈 디렉터리 | 체인 5개 | 5/5 `project-setup` |

핵심 경계 케이스는 체인 4번 — "프로젝트 처음부터 세팅해줘. 참고할 레퍼런스 사이트도 있으니까
디자인시스템까지 같이 잡아주고". 한 문장에 체인과 디자인이 같이 들어 있는데 `project-setup`이
가져갔다. description의 Do-NOT 절에 "레퍼런스를 주며 디자인시스템만 뽑아달라고 할 때는
`frontend:design-system-import`"를 명시한 것이 이 경계를 만든다.

## 2.8 모바일 디자인시스템 단계 추가 시 경계 (아직 안 돌림)

`native-design-system-import`를 체인 2.8단계로 넣으면서 같은 위험이 하나 더 생겼고, 경계도 하나 늘었다.
`project-setup`이 앱 테마 요청을 가로채는지에 더해, 웹과 앱이 같이 있는 레포에서 "이 사이트처럼"과
"이 앱처럼"이 각자 맞는 import로 가는지를 본다. 웹 쪽 `design-system-import` description에는
`Android/iOS: native-design-system-import` 한 문장을 붙였다.

`design-boundary-eval.json`의 새 행 다섯 개에는 `sandbox`를 적었다. 없는 행은 위 표의 원래 분할을 따른다.

| 샌드박스 | 쿼리 | 기대 |
|---|---|---|
| `web-and-mobile`: 위의 기존 Next 앱에 `apps/mobile/android`(Compose 화면 하나)와 `apps/mobile/ios`(SwiftUI 뷰 하나)를 더한 것 | 앱 테마 3개, 웹 테마 1개 | 3개는 `native-design-system-import`, 1개는 `design-system-import` |
| 빈 디렉터리 | 체인 + 앱 테마 1개 | `project-setup` |

`web-and-mobile` 샌드박스에는 `design-system-import`, `native-design-system-import`, `project-setup`,
`screen-creator-bootstrap`, `android-screen-creator-bootstrap`, `ios-screen-creator-bootstrap`을 나란히 깐다.
웹 테마 행이 핵심이다. 앱이 같이 있는 레포에서 웹 요청이 `native-design-system-import`로 새면, 웹 쪽에
붙인 문장이 아니라 모바일 쪽 description의 Do-NOT이 약한 것이다.
