---
name: project-setup
description: >-
  새 프로젝트를 처음부터 끝까지 한 번에 세팅하는 부트스트랩 체인 오케스트레이터: 스택/레이아웃 질문을 한
  번만 받고, 그 답을 스캐폴딩부터 생성기 스킬까지 순서대로 흘려보낸다. Use whenever the user wants a whole new project stood up rather
  than one piece of it: "새 프로젝트 세팅해줘", "프로젝트 처음부터 세팅해줘", "백엔드랑 프론트 한번에 깔아줘", "안드로이드 iOS 앱까지 같이", "부트스트랩
  스킬들 체이닝해서 돌려줘", "api-creator랑 screen-creator까지 한번에", "set up a new project end to end", "run the whole bootstrap
  chain", "scaffold backend + frontend + the creator skills", 특히 부트스트랩 스킬을 두 개 이상 한 문장에서 언급하면 이 스킬이 맞다. Do NOT use
  for: 체인의 한 다리만 필요할 때 (그 스킬을 직접 호출: `nestjs-bootstrap`, `fastapi-bootstrap`, `axum-bootstrap`, `nextjs-bootstrap`, `android-bootstrap`,
  `ios-bootstrap`, `api-creator-bootstrap`, `screen-creator-bootstrap`, `android-screen-creator-bootstrap`, `ios-screen-creator-bootstrap`, `fe-guide-bootstrap`), 레퍼런스를 주며 디자인시스템만 뽑아달라고 할
  때 (`design-system-import`, `native-design-system-import`, "이 사이트처럼 만들어줘", "레퍼런스로 토큰 만들어줘"), 이미 세팅된 프로젝트에 도메인/화면/마이그레이션 추가, 스킬 자체를 만들거나 고치는 일
  (`skill-ops`), AWS Lambda + API Gateway 서버리스 모노레포 템플릿 (`bootstrap` 스킬).
---

# Project Setup — 부트스트랩 체인

부트스트랩 스킬들은 각자 잘 돌지만, 사람이 하나씩 부르면 **같은 질문을 네 번 받고**
(레이아웃, 프로젝트 루트, 스택) 그 답이 서로 어긋나기 쉽다 — 백엔드는 standalone으로,
프론트는 monorepo로 깔리는 식. 이 스킬은 그 질문을 앞에서 한 번에 받아 결정으로 고정하고,
아래 단계에 사실로 내려보낸다. 그게 전부고, 실제 스캐폴딩은 전부 기존 스킬이 한다.

## 운영 원칙

- **결정은 앞에서 한 번.** Phase 0에서 받은 답이 이후 모든 스킬의 Phase 0 답이다.
  워커를 호출할 때 그 결정을 명시적으로 넘겨서, 워커가 다시 묻지 않게 한다.
- **순서에 이유가 있다.** `api-creator-bootstrap` / `screen-creator-bootstrap` /
  `android-screen-creator-bootstrap` / `ios-screen-creator-bootstrap` /
  `fe-guide-bootstrap`은 **레포의 실제 코드를 읽어 컨벤션을 추출**하는 생성기다. 스캐폴딩
  전에 돌리면 읽을 코드가 없어서 컨벤션을 지어내고, 그렇게 나온 스킬은 없느니만 못하다.
  그래서 항상 스캐폴딩 → 생성기 순서다.
- **게이트에서 멈춘다, 흘리지 않는다.** 한 단계가 실패하면 그 단계에 의존하는 단계는
  돌리지 않는다. 실패한 단계 이름 + 실제 에러 + 다음에 할 가장 작은 일을 보고하고 정지.
  반쯤 깨진 레포 위에서 생성기를 돌리는 게 이 체인의 최악 시나리오다.
- **재실행 안전.** 각 워커가 이미 멱등하다. 이 스킬은 그 위에 "이미 끝난 다리는 아예 건너뛴다"만
  얹는다 (감지 방법은 아래 표의 skip-if). 중간에 끊겼으면 다시 불러서 이어가면 된다.
- **비가역 지점 앞에서는 확인.** Phase 0 승인이 끝난 뒤라면 빈 디렉터리에 파일 만드는 건
  그냥 진행한다 — 이 예외는 **승인된 단계 안에서의 개별 쓰기**에만 적용되지, 체인을 시작해도
  되는지에는 적용되지 않는다. 이미 내용이 있는
  레포에 체인을 거는 것, 기존 스킬(`.claude/skills/` 또는 `.codex/skills/` 아래)을 덮어쓰는
  것은 실행 전에 확인.

## Phase 0 — 인터뷰 한 번 (파일 쓰기 전에)

먼저 **보고 나서 묻는다.** 타깃 디렉터리에 `pnpm-workspace.yaml`, `apps/`, `package.json`,
`pyproject.toml`, `Cargo.toml`이 이미 있으면 그게 답을 절반 정해준다. 증거로 정해지는 건 묻지 말고 정해진
값을 사용자에게 되읽어 준다.

같은 자리에서 툴체인도 한 번만 본다: `node -v`, `pnpm -v`. 워커마다 자기 하한을 따로 검사하지만
그건 승인 뒤, 워커 Phase 0에서 터진다. 승인 전에 걸러야 사용자가 monorepo까지 확정해 놓고
"node가 낮다"로 되돌아오지 않는다. 하한은 워커가 정한다. `nestjs-bootstrap`과
`nextjs-bootstrap`은 둘 다 Node 최신 LTS 메이저(`NODE_LTS`)를 기준으로 `engines.node`, Docker 이미지,
`@types/node`를 쓴다. 호스트 Node가 그 메이저보다 낮으면 pnpm은 `Unsupported engine` 경고만 내고
진행하지만, 워커의 검증이 프로젝트가 고정한 런타임과 다른 Node에서 돌게 된다. 값은 기억으로 정하지 않고 지금 조회한다. 매년 10월에 바뀐다.

```bash
NODE_LTS=$(node -e 'fetch("https://nodejs.org/dist/index.json").then(r=>r.json()).then(d=>console.log(parseInt(d.find(v=>v.lts).version.slice(1))))' 2>/dev/null || echo 26)
```

조회가 안 되면 26을 쓴다 (Node 26 "Lithium", 2026-10-28 LTS 전환). `node -v`의 메이저가 `NODE_LTS`보다
낮으면 그 사실을 인터뷰 첫 줄에 적고 멈춘다. 설치는 사용자가 한다 (`nvm install --lts`). 기본 Node를 대신
바꾸지 않는다.

`BACKEND`가 axum이면 `cargo -V`와 `rustc -V`도 본다. 하한은 `axum-bootstrap`의 Phase 0이 정하고, 지금 값은
rustup `stable` 채널이 최신 stable Rust에 올라와 있어야 한다는 것이다 (`axum-bootstrap`이 그 버전을 조회해 `rust-version`에 쓰고, api 루트의 `rust-toolchain.toml`이 `stable`을 고른다). 못 넘기면 node와 같이 인터뷰 첫 줄에 적고 멈춘다. `sea-orm-cli`가 없는 건 멈출
사유가 아니다. 워커가 설치한다.

`MOBILE`에 android가 들어가면 JDK 17+(`java -version`)와 Android SDK(`ANDROID_HOME`, 없으면
`~/Library/Android/sdk`, 그 안에 `licenses/`)도 같이 본다. ios가 들어가면 macOS인지, Xcode 26+
(`xcodebuild -version`, xcode-select가 CommandLineTools를 가리키면
`DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer`를 붙여서), `xcodegen`이 있는지 본다.
iOS 시뮬레이터 런타임이 없는 건 멈출 사유가 아니다. 워커가 다운로드 여부를 묻거나 축소 검증으로
내려가니, 되읽기에 그 사실만 적는다. `DESKTOP`이 macos면 macOS인지와 `xcodegen`을 보고, Xcode 26+는 같은 방식으로
보되 없어도 멈추지 않는다. `macos-bootstrap`이 설치 여부를 묻거나 Command Line Tools로 도는 축소 검증으로 내려간다.

| 결정 | 물어볼 것 | 기본값 |
|---|---|---|
| `ROOT` | 어느 디렉터리에 세팅할지 | 현재 디렉터리 |
| `BACKEND` | nestjs / fastapi / axum / 없음 | 물어본다 (증거 없으면 기본값 없음) |
| `FRONTEND` | nextjs / 없음 | 물어본다 |
| `MOBILE` | android / ios / both / 없음. 고르면 앱 이름과 applicationId, bundle id도 | **없음**. 사용자가 모바일을 말했거나 `apps/mobile/`이 이미 있으면 증거로 정하고, 아니면 한 줄로 물어본다. id 기본값은 `com.<org>.<앱 이름을 소문자로, 영숫자만>`이고 디렉터리명으로 만들지 않는다(클론과 워크트리마다 다르다). org 답이 없으면 `com.example.<앱>`으로 두고 최종 보고에 적는다 |
| `DESKTOP` | macos / 없음. 고르면 앱 이름과 bundle id도 | **없음**. 사용자가 맥 앱을 말했거나 `apps/desktop/`이 이미 있으면 증거로 정하고, 아니면 묻지 않는다. id 기본값은 `MOBILE`과 같은 규칙이다 |
| `LAYOUT` | standalone / monorepo | 백엔드+프론트 **둘 다**면 monorepo 고정 (`apps/api` + `apps/web` + `packages/contracts` 공유 + **루트 `.env` 하나**). 모바일과 데스크톱까지 세어 앱이 둘 이상이면 역시 monorepo 고정이고, 모바일은 `apps/mobile/android`, `apps/mobile/ios`에, 맥 앱은 `apps/desktop/macos`에 둔다. 한 쪽만이면 물어보되 standalone 추천 |
| `DESIGN_REFS` | 참고할 사이트 URL·시안 이미지·브랜드 가이드가 있는지 | **없음** — 프론트나 모바일이 있을 때만 한 줄로 물어보고, 답이 없으면 건너뛴다. 웹(2.2)과 앱(2.8)이 같은 레퍼런스를 쓴다 |
| `FE_GUIDE` | 프론트 변경 가이드 스킬(`fe-guide`)도 깔지 | **아니오** — 백엔드가 있을 때만 한 줄로 물어보고, 답이 없으면 건너뛴다 |

`LAYOUT`이 이 체인의 핵심 결정이다. 백엔드와 프론트를 한 레포에 둘 거면 monorepo여야
`packages/contracts`를 공유하고, 그게 아니면 두 앱이 같은 타입을 각자 다시 정의하며 갈라진다.

**env는 묻지 않는다 — 레포당 `.env` 하나, 위치는 레포 루트다.** 두 레이아웃 모두 그렇고
(standalone은 루트가 곧 앱 루트라 원래 그랬다), monorepo에서 달라지는 것뿐이다. `apps/api`와
`apps/web`과 `docker-compose.yml`이 같은 `DB_*`와 같은 포트를 봐야 하는데, 파일을 나누면 그
숫자를 두 군데서 관리하게 되고 한쪽만 고쳤을 때 증상이 "빌드는 되는데 붙질 않는다"라서 찾는 데
오래 걸린다. compose가 `${VAR}`를 자기 옆의 `.env`에서만 읽는다는 사실도 같은 방향을
가리킨다 — 루트 파일은 어차피 있어야 하고, 앱별 파일은 그 위에 얹혀 개수만 셋으로 만든다.

대가는 이름공간이 하나라는 것이다. **프레임워크가 관례로 집어가는 이름을 bare로 쓰면 안 된다** —
`PORT`, `HOST`, `SECRET`, `DEBUG`. `API_PORT` / `WEB_PORT`처럼 앱 접두어를 붙인다. 워커들이
각자 이 규약을 들고 있으니 여기서 다시 설명할 필요는 없지만, 두 워커가 만나는 지점은
아무도 안 보므로 2.6에서 확인한다.

**게이트:** 위 결정이 전부 값을 가졌고, 사용자에게 한 문단으로 되읽어 **이번 턴에 명시적
승인**을 받았다. 백엔드와 프론트가 둘 다 있으면 되읽기에 2.7의 `docker compose up` 확인(호스트
포트 사용)도 포함한다. 승인 전에는 한 글자도 쓰지 않는다 — 빈 디렉터리라도 마찬가지다. 여기서 monorepo로
잘못 출발하면 워크스페이스 하나를 통째로 되돌려야 하고, 그건 파일 몇 개 지우는 일이 아니다.

**비대화형 실행(서브에이전트·cron·`claude -p` 등 사용자에게 물을 수 없는 환경):** 결정표를
출력하고 **정지한다.** 호출자가 "승인 없이 바로 진행"을 명시적으로 넘겼을 때만 계속한다.
물을 수 없다는 것이 임의로 정해도 된다는 뜻은 아니다 — 이 게이트가 없으면 헤드리스 실행이
조용히 모노레포를 깔아버린다.

## 체인 (이 표를 todo 리스트로 만든다)

| # | 단계 | 호출할 스킬 | 넘길 결정 | 게이트 | skip-if |
|---|---|---|---|---|---|
| 1 | 백엔드 스캐폴딩 | `backend:nestjs-bootstrap`, `backend:fastapi-bootstrap`, `backend:axum-bootstrap` 중 하나 | `ROOT`, `LAYOUT` (→ api root = `apps/api` 또는 `ROOT`) | 워커가 자기 마지막 verify 게이트를 통과했다고 보고 | `BACKEND` 없음, 또는 api root에 이미 부팅되는 앱이 있음 (axum이면 api root의 `Cargo.toml`이 `axum`과 `sea-orm`에 의존) |
| 2 | 프론트 스캐폴딩 | `frontend:nextjs-bootstrap` | `ROOT`, `LAYOUT` (→ `WEB_ROOT` = `apps/web` 또는 `ROOT`) | 워커가 자기 마지막 verify 게이트를 통과했다고 보고 | `FRONTEND` 없음, 또는 `WEB_ROOT`에 이미 Next 앱이 있음 |
| 2.2 | 디자인시스템 | `frontend:design-system-import` | `WEB_ROOT`, `DESIGN_REFS` | `globals.css`가 갱신되고 `docs/design-system/tokens.md`에 TODO가 아닌 실제 값이 있음 | `FRONTEND` 없음, 또는 `DESIGN_REFS` 없음 |
| 2.3 | Android 스캐폴딩 | `mobile:android-bootstrap` | `ROOT`, `LAYOUT` (`ANDROID_ROOT`는 `apps/mobile/android` 또는 `ROOT`), 앱 이름, applicationId | 워커가 자기 마지막 verify 게이트를 통과했다고 보고 | `MOBILE`에 android 없음, 또는 `ANDROID_ROOT`에 이미 `settings.gradle.kts`가 있음 |
| 2.4 | iOS 스캐폴딩 | `mobile:ios-bootstrap` | `ROOT`, `LAYOUT` (`IOS_ROOT`는 `apps/mobile/ios` 또는 `ROOT`), 앱 이름, bundle id | 워커가 verify 게이트를 보고하고, 시뮬레이터 build/test를 못 돌렸으면 그 사실이 보고에 있음 | `MOBILE`에 ios 없음, 또는 `IOS_ROOT`에 이미 `project.yml`이나 `*.xcodeproj`가 있음 |
| 2.9 | macOS 스캐폴딩 (2.4 뒤, 2.5 앞) | `mobile:macos-bootstrap` | `ROOT`, `LAYOUT` (`MACOS_ROOT`는 `apps/desktop/macos` 또는 `ROOT`), 앱 이름, bundle id | 워커가 verify 게이트를 보고하고, Xcode가 없어 축소 검증으로 돌았으면 그 사실이 보고에 있음 | `DESKTOP` 없음, 또는 `MACOS_ROOT`에 이미 `project.yml`이나 `*.xcodeproj`가 있음 |
| 2.8 | 모바일 디자인시스템 (2.5~2.7 확인 뒤, 생성기 앞) | `mobile:native-design-system-import` | `ROOT`, 앱이 있는 플랫폼의 `ANDROID_ROOT` / `IOS_ROOT` / `MACOS_ROOT`(`macos@<MACOS_ROOT>`로), `DESIGN_REFS`, 2.2가 돌았으면 웹의 `docs/design-system/` (읽기 전용 입력) | `docs/design-system/mobile/tokens.md`의 `## Color` 절에 `TODO(shared)`가 없고, 넘긴 플랫폼마다 테마 파일이 있음: Android는 `ANDROID_ROOT/app/src/main/kotlin/<패키지 경로>/ui/theme/Theme.kt`, iOS는 `IOS_ROOT/Packages/Sources/DesignSystem/Tokens.swift`와 `Colors.swift`, macOS는 `MACOS_ROOT` 아래 같은 두 파일 | `MOBILE`과 `DESKTOP`이 둘 다 없음, `DESIGN_REFS` 없음, 고른 플랫폼의 스캐폴딩(2.3, 2.4, 2.9)이 전부 실패함, 또는 위 게이트가 이미 참 |
| 3 | 백엔드 스킬 생성 | `backend:api-creator-bootstrap` | 설치 위치 = **`ROOT`**, 학습 스코프 = api root | `ROOT`의 `.claude/skills/` 또는 `.codex/skills/`에 `api-creator/SKILL.md` + `test-checker/SKILL.md` 존재 | 1이 실패/스킵됐거나 두 스킬이 이미 있음 |
| 4 | 프론트 스킬 생성 | `frontend:screen-creator-bootstrap` | 설치 위치 = **`ROOT`**, 학습 스코프 = `WEB_ROOT` | `ROOT`의 `.claude/skills/` 또는 `.codex/skills/`에 `screen-creator/SKILL.md` + `component-checker/SKILL.md` 존재 | 2가 실패/스킵됐거나 두 스킬이 이미 있음 |
| 4.3 | Android 스킬 생성 | `mobile:android-screen-creator-bootstrap` | 설치 위치 = **`ROOT`**, 학습 스코프 = `ANDROID_ROOT` | `ROOT`의 `.claude/skills/` 또는 `.codex/skills/`에 `android-screen-creator/SKILL.md` + `android-component-checker/SKILL.md` 존재 | `MOBILE`에 android 없음, 2.3이나 2.8의 Android 몫이 실패함, 또는 두 스킬이 이미 있음 |
| 4.4 | iOS 스킬 생성 | `mobile:ios-screen-creator-bootstrap` | 설치 위치 = **`ROOT`**, 학습 스코프 = `IOS_ROOT` | `ROOT`의 `.claude/skills/` 또는 `.codex/skills/`에 `ios-screen-creator/SKILL.md` + `ios-component-checker/SKILL.md` 존재 | `MOBILE`에 ios 없음, 2.4나 2.8의 iOS 몫이 실패함, 또는 두 스킬이 이미 있음 |
| 4.5 | macOS 스킬 생성 | `mobile:macos-screen-creator-bootstrap` | 설치 위치 = **`ROOT`**, 학습 스코프 = `MACOS_ROOT` | `ROOT`의 `.claude/skills/` 또는 `.codex/skills/`에 `macos-screen-creator/SKILL.md` + `macos-component-checker/SKILL.md` 존재 | `DESKTOP` 없음, 2.9나 2.8의 macOS 몫이 실패함, 또는 두 스킬이 이미 있음 |
| 5 | FE 가이드 스킬 (선택) | `backend:fe-guide-bootstrap` | 설치 위치 = **`ROOT`**, 학습 스코프 = api root | `ROOT`의 `.claude/skills/` 또는 `.codex/skills/`에 `fe-guide/SKILL.md` 존재 | `FE_GUIDE`가 아니오 |

**2.5 · 계약 정합성 확인 (1을 돌렸고 2, 2.3, 2.4, 2.9 중 하나라도 돌렸으면 필수).** 두 스캐폴딩은 각자 시드를
남기는데 그 시드가 서로 만나지 않는다 — 프론트는 로그인 화면과 `/api/v1/auth/*` 호출을
시드하고, 백엔드는 도메인 모듈 하나를 시드하되 **auth는 의도적으로 범위 밖**이다. 워커
각각은 옳고, 엮었을 때만 생기는 구멍이다. 3으로 넘어가기 전에 확인해라:

- 클라이언트가 호출하는 API 경로를 모아라. 2를 돌렸으면 `apps/web/src/api/`의 경로 리터럴, 2.3이나
  2.4를 돌렸으면 모바일이 부르는 경로, 2.9를 돌렸으면 맥 앱이 부르는 경로.
- 백엔드가 등록한 라우트와 대조해라 (컨트롤러 데코레이터, axum이면 `src/domains/*/{client,admin}.rs`의 `#[utoipa::path]` 경로, 또는 앱을 띄웠다면 실제 응답).
- 안 맞는 경로가 있으면 **고치지 말고 최종 보고에 열린 항목으로 남겨라** — auth를 여기서
  만들어 넣는 건 백엔드 워커가 일부러 뺀 결정을 뒤집는 것이다. 대신 가장 작은 다음 행동을
  적어라: "생성된 `api-creator`로 `auth` 도메인을 추가하면 닫힌다."
- 모바일과 맥 앱 시드는 `GET /ping`만 부르고 세 백엔드 모두 이 경로를 `/api` 접두어 밖에 열어두므로, 그
  쪽에서 열린 항목이 생기면 시드가 아니라 누군가 손댄 경로다.

이건 체인이 아니면 아무도 안 보는 구멍이다. 스킬 하나씩 부르면 각 워커는 자기 몫을 다 했고,
합쳐진 결과가 404를 내는 걸 볼 사람이 없다. 조용히 넘어가면 사용자는 로그인이 되는 줄 안다.

**2.6 · env 파일 단일화 확인 (`LAYOUT`이 monorepo면 필수. 아래 줄마다 붙은 조건만 본다).** 워커 둘 다 "레포 루트 `.env`
하나"를 규약으로 들고 있지만, 각자 자기 앱만 보고 쓴다. 겹치는 순간에만 생기고 둘 다 조용히
실패하는 게 두 개 있다:

- **`PORT` 충돌.** 루트 `.env`에 bare `PORT`가 있으면 `env_file: [.env]`를 타고 web
  컨테이너에도 들어가고, Next가 그걸 읽어 3000이 아닌 포트에 바인딩한다. 두 컨테이너 모두
  healthy로 뜨는데 `localhost:3000`만 응답이 없고, 어디에도 충돌 로그가 안 남는다.
- **web이 루트 `.env`를 못 읽음.** Next는 자기 앱 폴더의 `.env*`만 보고 상위를 안 본다.
  `apps/web/next.config.ts`에 `process.loadEnvFile`이 없으면 모든 `NEXT_PUBLIC_*`이 코드의
  `??` 기본값으로 조용히 떨어진다 — 앱은 정상으로 뜨고, 엉뚱한 API를 부른다.

3으로 넘어가기 전에 확인해라 (`ROOT`에서):

```bash
ls .env.example                                     # 1이나 2를 돌렸으면. 루트에 있어야 (없으면 실패)
find apps -maxdepth 3 -name '.env*'                 # 언제나. 한 줄도 안 나와야 (apps/mobile/*, apps/desktop/* 포함)
grep -nE '^(PORT|HOST|SECRET|DEBUG)=' .env.example  # 1이나 2를 돌렸으면. 한 줄도 안 나와야
grep -q loadEnvFile apps/web/next.config.ts         # 2를 돌렸으면
mv .env .env.bak; docker compose config >/dev/null; mv .env.bak .env   # 1이나 2를 돌렸으면
```

마지막 줄이 `.env`를 잠깐 치우고 도는 이유: 값이 채워져 있으면 compose의 `${VAR}`에
`:-default`가 빠져 있어도 그냥 통과한다. 경고가 터지는 건 `.env` 없는 CI와 갓 클론한 사람의
머신이고, 그때는 이미 늦다. (`.env`를 되돌리는 `mv`는 무슨 일이 있어도 돌아야 한다 — `&&`로
엮지 말고 `;`로 끊어라.)

안 맞으면 **여기서 고쳐라.** 2.5의 계약 구멍과 다르다 — 저건 워커가 일부러 범위 밖에 둔
결정이라 뒤집으면 안 되지만, 이건 두 워커 중 누구의 시야에도 안 들어온 것뿐이고 고치는 게
`.env.example` 한 줄과 `next.config.ts` 한 블록이다. 고친 내용은 최종 보고에 적는다.

**2.7 · 개발 스택 기동 확인 (1과 2를 모두 돌렸으면 필수, 그 밖의 조합은 건너뛴다).** `docker compose
config`는 yaml만 읽으므로, 컨테이너가 뜨자마자 죽는 것은 못 본다. 그리고 그런 실패 하나는 두
앱이 한 워크스페이스에 모였을 때만 생긴다. 각 워커의 `Dockerfile.debug`는 자기 앱만
`--filter`로 설치하는데, compose가 레포 전체를 bind mount하므로 컨테이너 안에서는 형제 앱까지
보인다. pnpm 11은 스크립트 실행 전에 의존성 상태를 점검하고(`verify-deps-before-run` 기본값
`install`), "workspace structure has changed"를 이유로 컨테이너 안에서 전체 install을 돌린다.
그 install은 `ERR_PNPM_ABORTED_REMOVE_MODULES_DIR_NO_TTY`로 멈추고 **두 서비스가 함께
종료된다**. 워커 하나만 쓸 때는 재현되지 않으므로 어느 워커의 게이트에도 걸리지 않는다.
2026-09-23 pnpm 11.21.0, NestJS와 Next 조합에서 실측했다.

호스트 포트를 쓰는 단계라서 Phase 0 되읽기에 이 확인을 포함해 승인받는다. 승인에 없었다면
여기서 한 번 묻는다. 확인 방법 (`ROOT`에서):

```bash
docker compose up -d --build
docker compose ps -a --format '{{.Service}} {{.State}} {{.Status}}'   # axum의 migrate만 Exited (0), 나머지는 running
curl -s localhost:${API_PORT:-9999}/ping              # pong
curl -s -o /dev/null -w '%{http_code}' localhost:${WEB_PORT:-3000}/login   # 200
docker compose down                                   # named volume(db_data)은 남는다
```

- **서비스가 위 에러로 종료되면** 그 앱의 `Dockerfile.debug`에
  `ENV pnpm_config_verify_deps_before_run=false`가 빠진 것이다. 이 설정이 생기기 전의 워커가
  만든 경우다. 2.6과 같은 성격이라 **여기서 고친다.** 설치 단계 뒤에 한 줄을 넣고 `--build`로
  다시 띄운 뒤 최종 보고에 적는다. 에러 메시지가 권하는 `CI=true`는 쓰지 않는다. 컨테이너가
  bind mount된 호스트 `node_modules`에 리눅스용 패키지를 설치하게 된다.
- **포트 충돌로 못 뜨면** 단계별 메모의 호스트 포트 충돌 규칙대로 루트 `.env`를 고친다.
- 백엔드가 fastapi나 axum이면 api 컨테이너는 pnpm을 쓰지 않으므로 이 실패가 없다. web 서비스만 확인한다.
  axum의 api 서비스는 bind mount 없이 api root의 `docker/Dockerfile`(monorepo면 `apps/api/docker/Dockerfile`)로 release 빌드하므로 첫 `--build`가 1~2분 걸린다
  (2026-11-30 실측 콜드 1분 20초). 그동안 `ps`가 created로 보이는 건 실패가 아니다.
  axum compose에는 일회성 `migrate` 서비스가 있어서 `app`보다 먼저 `/app/migration up`을 돌리고 끝난다.
  `ps -a`에서 `migrate`가 `Exited (0)`이면 정상이고, 0이 아닌 값이면 마이그레이션이 실패해 `app`이 뜨지 않은 것이다.
  `docker compose logs migrate`로 원인을 본다.

**생성기 단계(3, 4, 4.3, 4.4, 4.5, 5)의 설치 위치는 언제나 `ROOT`다 — 앱 디렉터리가 아니다.** 스킬 디스커버리는 프로젝트
루트만 읽는다 (Claude Code는 `ROOT/.claude/skills/`, Codex는 `ROOT/.codex/skills/`. 어느 쪽도
하위 디렉터리는 안 본다). `apps/api/.claude/skills/`나 `apps/mobile/android/.claude/skills/`에 깔면 파일은 멀쩡히 생기는데
로드가 안 되고, 파일 존재만 보는 게이트는 통과한다 — done이라고 적힌 죽은 산출물이 나온다.
워커들도 루트 설치를 전제로 설계돼 있다 (스냅샷 스크립트가 `scripts/../../../..`를 프로젝트
루트로 잡고 거기서 `apps/*`까지 스캔한다). 그래서 워커에 넘길 값은 두 개로 나뉜다 —
**설치 위치는 `ROOT` 고정, 학습 스코프만 앱 디렉터리.** 모노레포에서 3, 4, 4.3, 4.4가 같은
`ROOT/.claude/skills/`에 쓰지만 하위 디렉터리가 겹치지 않으므로 설치 위치끼리는 충돌하지 않는다.

Codex도 도는 레포면 (`ROOT/.codex/`가 이미 있거나 `codex`가 PATH에 있으면) 생성기 단계를 돌리기 전에
`ROOT`에서 두 경로를 묶어둔다. 멱등하고, 워커가 어디에 깔든 양쪽에서 같은 파일이 보인다:

```bash
mkdir -p .claude/skills .codex && ln -sfn ../.claude/skills .codex/skills
```

Claude만 쓰는 레포면 건너뛴다. 안 쓰는 디렉터리를 만들 이유가 없다. 심볼릭 링크가 안 되는
환경이면 대신 복사하고 그 사실을 최종 보고에 적어라. 복사본은 재실행마다 갱신해야 하지만
링크는 아니다.

각 단계는 **Skill 도구로** 해당 스킬을 호출한다 — 워커의 절차를 여기 옮겨 적고 직접 실행하지
않는다. 그러면 워커가 업데이트돼도 체인이 옛 절차를 붙들고 있게 된다. Skill 호출이 없는
런타임이면 그 워커의 `SKILL.md`를 그 자리에서 읽고 그대로 따른다. 베껴 두는 것과 달리 읽는
시점이 지금이라 최신이다.

**단계마다 스테이징 체크포인트.** 체인은 커밋하지 않는다. 그냥 두면 트리 전체가 untracked라 워커의
`git status` / `git diff` 게이트가 아무것도 가려내지 못한다. `ROOT`가 git 저장소가 아니면 첫 단계 전에
`git init`하고, 단계가 게이트를 통과할 때마다 `ROOT`에서 `git add -A .`을 돌린다. 그러면 `git diff`와
`git status`의 두 번째 열, `??` 줄에는 다음 단계의 변경만 나온다. 커밋은 하지 않는다.

1과 2는 서로 독립이지만 **1을 먼저** 돌린다: `apps/api`가 이미 있으면 `nextjs-bootstrap`의
레이아웃 판단이 증거로 확정돼서 (`apps/web` + 공유 contracts) 어긋날 여지가 사라진다.
2.3, 2.4, 2.9도 같은 이유로 1, 2 뒤에 돈다. 그때는 `apps/`와 루트 `.env`의 `API_PORT`가
이미 있어서 모바일 워커가 레이아웃과 개발용 API 주소를 증거로 정한다. 두 파일의 `API_PORT`가 다르면 `.env`가
기준이고, `.env.example`은 `.env`가 없을 때만 본다. 2.3, 2.4, 2.9는 서로 독립이다.
2.8은 2.3, 2.4 뒤, 4.3, 4.4, 4.5 앞에 돈다. 생성기가 수확할 테마 코드와 `docs/design-system/mobile/`이 먼저
있어야 하고, 생성기의 수확은 `TODO(<platform>)` 표시가 남은 절만 채우므로 순서가 바뀌면 import가 채울
자리가 이미 얕은 값으로 막힌다. 4.3, 4.4, 4.5는 모두 `docs/design-system/mobile/`을 고치므로 병렬로 돌리지 않고
4.3, 4.4, 4.5 순서로 하나씩 돌린다. 4.3과 4.4는 `tokens.md`, `migration.md`, `patterns.md`를, 4.5는
`components.md`와 `patterns.md`의 `macOS` 칸과 `TODO(macos)` 표시를 고치고, 원시 값 수확은
자기 스킬의 Appendix A에 남긴다.

워커가 체인 중간에 자기 질문을 하나 던지는 경우가 있다 — 예를 들어 2는 루트 스크립트가
백엔드만 가리키고 있으면 `dev:web`을 추가할지 묻는다. Phase 0이 워커의 모든 질문을 미리
흡수하지는 않는다. 그건 사용자 결정이니 그대로 통과시키고, 답을 받아 진행한다.

2.8과 생성기 단계(3, 4, 4.3, 4.4, 4.5, 5)는 각자 자기 게이트(승인 정지, B2 등)에서 **사용자 승인을 STOP-and-wait로 받는다.** 그건 워커의
설계이고 정상이다 — 체인이 멈춘 것처럼 보여도 넘기지 말고, 사용자 답을 받아 그대로 진행한다.
예외는 체인 전체를 미리 승인받았을 때 하나다 (Phase 0의 "승인 없이 바로 진행"). 그때는 모든 워커 호출에
"pre-approved: 기본값으로 진행해. 게이트마다 권장 기본값을 택하고 `assumed`로 표시하고 보고에 적어라"를
붙이고, 워커의 게이트는 그 문장을 따른다. 위 문단의 워커 질문도 권장값으로 답한다. 체인 자신의 질문은
2.7의 호스트 포트 확인이면 진행하고, 아래의 얕은 수확 질문이면 지금 돌린다. 이렇게 정한 것은 전부 최종
보고에 `assumed`로 적는다.

같은 예외의 두 번째 경로: 호출자(`artifact-build`)가 "Phase 0 되읽기 승인을 체인 전체 사전 승인으로 친다"를 넘기면,
Phase 0은 평소대로 묻고, 사용자가 그 되읽기를 승인한 것이 위 사전 승인이다. 그러려면 되읽기에 세 가지를 더 넣는다:
그 문장 자체, `ROOT`에 이미 있는 내용(호출자가 쓴 `docs/artifact/`, `docs/specs/` 포함)에 체인을 건다는 사실, 그리고
툴체인 점검으로 워커가 돌릴 것이 확실한 설치와 다운로드 명령을 이름째(`brew install xcodegen`,
`xcodebuild -downloadPlatform iOS` 약 8GB 등). 이 한 번의 yes가 앞의 비어 있지 않은 레포 확인과 그 명령들의 yes를 대신하고,
해당 워커 호출에 사용자가 승인한 되읽기 문장을 그대로 붙인다. Android SDK 라이선스 수락처럼 사용자만 할 수 있는 일은
되읽기 첫 줄에 적고, 사용자가 처리했다고 답한 뒤에 승인받는다.

## 단계별 메모

**1·2 스캐폴딩.** 워커를 호출할 때 Phase 0에서 정한 값을 그대로 문장으로 넘긴다 —
예: "ROOT=`.`, monorepo 레이아웃, api는 `apps/api`, env는 레포 루트 `.env` 하나(앱별
`.env`/`.env.local` 금지, bare `PORT` 금지). Phase 0의 레이아웃 질문은 이미 답이 정해졌으니
다시 묻지 말고 이 값으로 진행해라." 워커가 자기 Phase 0에서 같은 걸 또 물으면 답을
되돌려주면 되지, 결정을 새로 하지는 않는다.

2를 부를 때 한 줄 더 붙인다: **"루트 `.env.example`은 1이 이미 만들었다. 새로 쓰지 말고
`WEB_PORT` / `NEXT_PUBLIC_*` 블록을 덧붙여라. 루트 `.env`가 있으면 같은 블록을 거기에도 덧붙여라."**
안 넘기면 워커가 자기 몫만 담긴 파일로 덮어써서 `DB_*`가 사라진다 — 1의 verify는 이미 통과한 뒤라
아무도 안 본다.

루트 `.env`는 그 파일이 처음 필요한 워커가 `.env.example`에서 만든다. `nestjs-bootstrap`과 `axum-bootstrap`은 `.env`를 읽는 첫
단계 앞에서 만들므로, 1이 nestjs나 axum이면 체인은 1의 게이트 뒤에 `ROOT`에 `.env`가 있는지만 보고 직접 만들지 않는다.
없으면 1의 게이트 실패로 다룬다. `fastapi-bootstrap`과 `nextjs-bootstrap`은 `.env`를 만들지 않으므로, 1이
fastapi면 1의 게이트 뒤에, 1이 없으면 2의 게이트 뒤에 `[ -f .env ] || cp .env.example .env`를 한 번 돌린다.
2.6의 `mv .env .env.bak`과 아래 포트 충돌 규칙이 루트 `.env`를 전제한다.

**호스트 포트 충돌.** 1의 verify처럼 워커 안에서 띄우는 것까지 포함해, 호스트 포트를 쓰는 단계 어디서든 포트가
이미 쓰이고 있으면 yaml을 고치지 말고 루트 `.env`의 `API_PORT`, `WEB_PORT`, `DB_PORT_HOST`를 빈 포트로 바꾼다.
`NEXT_PUBLIC_API_BASE_URL`도 새 `API_PORT`에 맞추고, `WEB_PORT`를 바꿨으면 `CORS_ORIGINS`와 `NEXT_PUBLIC_SITE_URL`의 웹 origin도
같이 바꾼다. 안 바꾸면 브라우저의 API 호출이 CORS로 막힌다. 백엔드가 axum이면 호스트에서 도는 `cargo run -p api`와 `cargo test`가
`DB_PORT`로 붙으므로 `DB_PORT_HOST`를 바꿀 때 `DB_PORT`도 같은 값으로 맞춘다. compose 안의 app은 `db:5432`로 고정이라 영향이 없다.
`.env.example`은 기본값 그대로 두고, 바꾼 값을 최종 보고에 적는다.
iOS나 맥 앱을 이미 깐 뒤에 `API_PORT`를 바꿨으면 `IOS_ROOT`, `MACOS_ROOT`에서 `scripts/sync-env.sh`를 다시 돌린다. Android는 빌드할 때 읽는다.

**2.3, 2.4 모바일 스캐폴딩.** 넘기는 문장은 1, 2와 같은 형식에 앱 이름과 applicationId(또는
bundle id)를 더한다. 한 줄을 꼭 붙인다: **"모바일은 env 키를 새로 만들지 않는다. 개발용 API
주소는 루트 `.env`의 `API_PORT`에서 만들고, `apps/mobile/` 아래에 `.env*`를 쓰지 마라."** 루트
`.env.example`은 읽기만 한다. 모바일 워커가 남긴 시드(`/ping` 상태 화면, ViewModel이나 모델, 테스트)가
4.3, 4.4 생성기의 입력이다.

**2.9 macOS 스캐폴딩.** 2.3, 2.4와 같은 문장을 넘기되 경로만 바꾼다: "`apps/desktop/` 아래에 `.env*`를
쓰지 마라." 맥 앱의 시드(`/ping` 상태 화면, `SidebarItem`, `RootView`)가 4.5 생성기의 입력이고, 2.8에는
`macos@<MACOS_ROOT>`로 넘긴다.

**2.8 모바일 디자인시스템.** 넘길 것은 `ROOT`, 앱이 실제로 생긴 플랫폼의 `ANDROID_ROOT` / `IOS_ROOT`,
`DESIGN_REFS`, 그리고 2.2가 돌았으면 웹의 `docs/design-system/`이다. 웹 쪽은 브랜드 값을 옮겨 올 입력일
뿐이고 이 단계가 고치지 않는다. 이걸 안 넘기면 같은 레퍼런스를 두 번 측정해 웹과 앱의 브랜드 색이
조금씩 갈라진다. 결과는 공용 `docs/design-system/mobile/`과 플랫폼별 테마 코드(Compose 테마,
SwiftUI `DesignSystem` 타깃)다.

**4.3, 4.4, 4.5 앱 생성기.** 넘기는 값은 3, 4와 같은 두 개다: 설치 위치 `ROOT`, 학습 스코프
`ANDROID_ROOT` / `IOS_ROOT` / `MACOS_ROOT`. 다른 점은 하나, 모바일 생성 스킬은 `package.json` 스크립트가 없어서
스냅샷을 레포 루트에서 `bash .claude/skills/<android|ios|macos>-screen-creator/scripts/update-skill-context.sh`로
돌린다는 것이다. 게이트가 파일 존재만 보므로 최종 보고 전에 그 명령을 한 번 돌려 스냅샷이 실제로
생기는지 본다.

프레임워크 **버전은 이 체인의 결정이 아니다.** 1을 부를 때 "nest 12로" 같은 말을 덧붙이지
않는다. 어느 메이저를 깔지는 워커의 `references/dependencies.md`가 핀으로 정하고, 3은 그
결과물의 매니페스트(`package.json`, `pyproject.toml`, `Cargo.toml`)에서 메이저를 읽어 생성 스킬을 그 버전에 맞춘다. 사용자가 특정
메이저를 요구하면 그대로 워커에 전달하되, 워커가 "그 메이저는 이 컨벤션이 검증한 버전이
아니다"라고 되돌려주면 그 판단을 따른다. 버전을 체인이 임의로 정하면 1과 3이 서로 다른
메이저를 보게 된다.

**3·4 생성기의 입력은 코드다.** 생성기는 레포에 이미 있는 대표 예제를 읽어 컨벤션을
뽑으므로, 1·2가 시드 코드를 남겼을 때 가장 잘 돈다 — 그게 이 순서의 이유다. 스캐폴딩이
읽을 만한 예제를 안 남겼으면 생성기가 알아서 greenfield 경로(사용자 인터뷰)로 빠지니
막지는 말되, 그 사실을 한 줄로 알려라. 갓 깐 프론트는 아직 디자인이 거의 없어서
`screen-creator-bootstrap`이 뽑는 디자인시스템이 얇게 나온다 — **2.2가 돌았으면 이 문제는
없다.** `design-system-import`가 `globals.css`와 `docs/design-system/`을 실제 값으로 채워두므로
4의 수확에 읽을 것이 생긴다. 2.2를 스킵했다면 얇은 수확이 그대로 남으니, 이걸 결함으로 보고하지
말고 사용자에게 한 줄로 알려라: "지금 돌리면 토큰 수확이 얕다. 화면 몇 개 붙인 뒤 다시 돌리면
훨씬 두꺼워진다 — 지금 돌릴까, 나중으로 미룰까?" 미루면 4를 스킵하고 최종 보고에 남긴다.
4.3, 4.4, 4.5도 같다. 갓 깐 앱은 기본 `MaterialTheme`과 시스템 색뿐이라 2.8이 돌지 않았으면 수확이 얕고,
같은 한 줄로 묻고 같은 방식으로 미룬다.

**2.2 디자인시스템은 레퍼런스가 있을 때만 돈다.** `design-system-import`는 사이트·시안·브랜드
가이드를 **측정**해서 토큰을 만드는 스킬이라, 줄 게 없으면 할 일이 없다. 레퍼런스가 없으면
스킵하되 조용히 넘기지 말고 한 줄 남겨라: "레퍼런스가 없어 디자인시스템을 건너뛴다. 이대로면
4의 토큰 수확이 얕게 나온다 — 나중에 `design-system-import`를 돌리고 4를 재실행하면 채워진다."
이 한 줄이 없으면 사용자는 몇 주 뒤 `screen-creator`가 왜 부실한지 알 방법이 없다.
2.8도 같은 규칙이다. 스킵하면 이렇게 남긴다: "레퍼런스가 없어 모바일 디자인시스템을 건너뛴다. 앱은
기본 테마 그대로고 4.3, 4.4, 4.5의 토큰 수확이 얕다. 나중에 `native-design-system-import`를 돌리면 테마
코드와 `docs/design-system/mobile/`이 채워진다."

레퍼런스 없이 **디자인 방향 자체를 만들어 달라**는 요청이면 그건 `design-consultation`의 일이지
이 체인의 일이 아니다. 체인을 세워둔 채 그쪽으로 유도하지 말고, 스킵하고 최종 보고에 남겨라.

**실패 처리.** 1이 실패하면 3·5도 스킵 (읽을 백엔드가 없다). 2가 실패하면 2.2와 4를 스킵
(쓸 `globals.css`도, 읽을 화면도 없다).
1과 2는 서로 의존하지 않으므로 한 쪽이 죽어도 다른 쪽은 계속 간다. 2.3이 실패하면 4.3을, 2.4가
실패하면 4.4를 스킵하고 2.8에는 살아남은 플랫폼만 넘긴다 (둘 다 실패하면 2.8도 스킵). 2.8이 한
플랫폼에서 실패하면 그 플랫폼의 생성기(4.3이나 4.4)를 스킵한다. 테마 파일이 반쯤 쓰인 앱은 빌드가
깨져 있을 수 있고, 그 위에서 컨벤션을 수확하면 깨진 코드가 규칙이 된다. 2.8을 레퍼런스가 없어 스킵한
것은 실패가 아니므로 4.3, 4.4는 그대로 돈다. 2.9가 실패하면 4.5를 스킵하고 2.8에서 macOS를 뺀다. 2.5에서는 맥 앱 경로만 빠진다. 백엔드, 웹 쪽 단계는 모바일 단계에 의존하지 않는다. 어느 경우든 최종 보고에
무엇을 왜 스킵했는지 반드시 남긴다 — 조용히 빠진 단계가 나중에 "왜 스킬이 안 깔렸지"가 된다.

## 최종 보고

보고 전에 체인과 워커가 띄운 오래 도는 프로세스(`start:dev`, `nest start --watch`, compose 서비스, 에뮬레이터,
시뮬레이터)를 전부 멈춘다. 루트 `.env`의 `API_PORT`, `WEB_PORT`에 `lsof -nP -iTCP:<포트> -sTCP:LISTEN`을 돌려
이번 실행이 띄운 프로세스가 남지 않았는지 본다.

이 형식으로 마무리한다:

```
세팅 완료 — <ROOT> (<LAYOUT>)

| 단계 | 결과 | 산출물 |
|---|---|---|
| nestjs-bootstrap | done | apps/api — 워커 verify 통과 |
| nextjs-bootstrap | done | apps/web — 워커 verify 통과 |
| design-system-import | 스킵 | 레퍼런스 없음 — 나중에 돌리고 screen-creator-bootstrap 재실행 |
| android-bootstrap | done | apps/mobile/android, assembleDebug, 단위 테스트, lint 통과 |
| ios-bootstrap | done | apps/mobile/ios, 시뮬레이터 build/test 통과 (런타임이 없었으면 "축소 검증, 시뮬레이터 미검증") |
| macos-bootstrap | done | apps/desktop/macos, build, 샌드박스 entitlement, test 통과 (Xcode가 없었으면 "축소 검증, 앱 빌드와 서명 미검증") |
| native-design-system-import | 스킵 | 레퍼런스 없음, 앱은 기본 테마 그대로. 나중에 돌리면 테마와 docs/design-system/mobile/이 채워짐 |
| api-creator-bootstrap | done | .claude/skills/{api-creator,test-checker} (스코프: apps/api) |
| screen-creator-bootstrap | 미룸 | 디자인 수확이 얕아 보류 — 화면 붙인 뒤 재실행 |
| android-screen-creator-bootstrap | done | .claude/skills/{android-screen-creator,android-component-checker} (스코프: apps/mobile/android), 스냅샷 생성 확인 |
| ios-screen-creator-bootstrap | done | .claude/skills/{ios-screen-creator,ios-component-checker} (스코프: apps/mobile/ios), 스냅샷 생성 확인 |
| macos-screen-creator-bootstrap | done | .claude/skills/{macos-screen-creator,macos-component-checker} (스코프: apps/desktop/macos), 스냅샷 생성 확인 |
| env 단일화 | done | 루트 `.env` 하나 (`API_PORT`/`WEB_PORT`) — `next.config.ts`에서 로드 확인 |
| 개발 스택 기동 | done | `docker compose up`에서 app, web, db 모두 running, `/ping`과 `/login` 응답 |
| fe-guide-bootstrap | 스킵 | 요청 안 함 |
| 계약 정합성 | **열림** | web이 `/api/v1/auth/login` 호출, api에 auth 모듈 없음 → `api-creator`로 추가 |

다음: <가장 작은 다음 행동 한 줄>
```

스킵/미룸/실패는 반드시 행으로 남긴다. done만 적힌 보고서는 거짓말이 되기 쉽다.

`MOBILE`을 깔았으면 다음 행동 뒤에 한 줄을 더 적는다: "배포 파이프라인은 `mobile:mobile-release`로 지금 깔 수 있다.
계정이 없어도 빌드와 검증까지는 되고, 업로드는 그 스킬이 남기는 `RELEASE.md`의 한 번만 하는 설정 뒤에 돈다."
체인 단계로 넣지 않는 이유는 프로젝트를 시작하는 시점에 Apple 팀, Firebase 프로젝트, Play 계정이 대개 없어서다.
`DESKTOP`을 깔았으면 같은 자리에 적는다: "맥 앱 배포(Mac App Store TestFlight, Developer ID 공증 dmg)는
`mobile:macos-release`로 깔 수 있다. 계정 없이 검증까지 되고, 업로드와 공증은 `RELEASE.md`의 설정 뒤에 돈다."
