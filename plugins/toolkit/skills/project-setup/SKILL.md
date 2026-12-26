---
name: project-setup
description: >-
  새 프로젝트 전체를 세팅하거나 여러 bootstrap과 생성기 설치를 함께 요청할 때 사용한다.
  "새 프로젝트 세팅해줘", "백엔드랑 프론트 한번에 깔아줘", "안드로이드 iOS 맥 앱까지 같이",
  "부트스트랩 스킬들 체이닝해서 돌려줘", "api-creator랑 screen-creator까지 한번에",
  "set up a new project end to end", "run the whole bootstrap chain", "scaffold backend + frontend + the creator skills".
  중단된 복합 세팅 재개와, 이미 세팅한 저장소에 빠진 플랫폼을 이어서 붙이는 재실행도 포함한다.
  "iOS까지만 세팅해놨는데 안드로이드도 이어서 세팅해줘", "add Android to the project we already set up".
  앱 뼈대 하나나 생성기 하나만 요청하면 해당 bootstrap을 쓴다.
  레퍼런스로 디자인시스템만 추출할 때는 design-system-import 또는 native-design-system-import,
  스킬 자체의 수정은 skill-ops, AWS Lambda 서버리스 템플릿은 bootstrap으로 보낸다.
  기존 앱에 기능, 화면, 도메인, 마이그레이션만 추가하는 요청에는 쓰지 않는다.
---

# Project Setup

## Phase 0. 범위와 승인

`ROOT`의 매니페스트, 워크스페이스, 앱, 생성 스킬과 기존 작업 트리부터 확인한다.
이미 정해진 값은 재질문하지 않는다. 실행 전 `git status --porcelain -uall`과 기존 변경을 기록하고
이후 단계별 변경을 대조한다. 새 저장소에 Git이 필요하면 승인 범위에 `git init`을 포함한다.
기존 인덱스를 유지하고 스테이징, 커밋은 요청이 있을 때만 한다.

| 결정 | 물어볼 것 | 기본값 |
|---|---|---|
| `ROOT` | 어느 디렉터리에 세팅할지 | 현재 디렉터리 |
| `BACKEND` | nestjs / fastapi / axum / 없음 | 물어본다 (증거 없으면 기본값 없음) |
| `FRONTEND` | nextjs / 없음 | 물어본다 |
| `MOBILE` | android / ios / both / 없음. 고르면 앱 이름과 applicationId, bundle id도 | **없음**. 사용자가 모바일을 말했으면 그대로 정하고, 아니면 한 줄로 물어본다. id 기본값은 `com.<org>.<앱 이름을 소문자로, 영숫자만>`이고 디렉터리명으로 만들지 않는다(클론과 워크트리마다 다르다). org 답이 없으면 `com.example.<앱>`으로 두고 최종 보고에 적는다 |
| `DESKTOP` | macos / 없음. 고르면 앱 이름과 bundle id도 | **없음**. 사용자가 맥 앱을 말했으면 그대로 정하고, 새 저장소에서는 말하지 않았으면 묻지 않는다. id 기본값은 `MOBILE`과 같은 규칙이다 |
| `LAYOUT` | standalone / monorepo | 백엔드+프론트 **둘 다**면 monorepo 고정 (`apps/api` + `apps/web` + `packages/contracts` 공유 + **루트 `.env` 하나**). 모바일과 데스크톱까지 세어 앱이 둘 이상이면 역시 monorepo 고정이고, 모바일은 `apps/mobile/android`, `apps/mobile/ios`에, 맥 앱은 `apps/desktop/macos`에 둔다. 한 쪽만이면 물어보되 standalone 추천 |
| `DESIGN_REFS` | 참고할 사이트 URL·시안 이미지·브랜드 가이드가 있는지 | **없음** — 웹, 모바일, macOS 중 하나라도 있을 때만 한 줄로 물어보고, 답이 없으면 건너뛴다. 웹과 앱이 같은 레퍼런스를 쓴다 |
| `FE_GUIDE` | 프론트 변경 가이드 스킬(`fe-guide`)도 깔지 | **아니오** — 백엔드가 있을 때만 한 줄로 물어보고, 답이 없으면 건너뛴다 |

### 이미 세팅된 저장소에서 다시 실행할 때

이 절은 위 표와 4절보다 우선한다. 위 표의 값은 이번에 추가할 대상이다. 이미 있는 앱은 답이 아니라 현재 상태로 적는다.
iOS만 있다고 `MOBILE=ios`로 확정하면 Android를 추가할 기회가 사라진다.

1. API, 웹, Android, iOS, macOS마다 있음, 중단됨, 없음과 실제 앱 루트를 먼저 보여준다.
   모노레포 경로뿐 아니라 저장소 루트에 놓인 단독 앱도 찾는다.
2. 요청에 추가할 플랫폼이 있으면 그대로 쓴다. 없으면 없음인 것 중 무엇을 추가할지 한 번에 묻는다.
   이때는 macOS도 선택지에 넣는다. 복구만 요청했거나 추가할 것이 없으면 묻지 않고 중단된 앱과 빠진 생성기만 복구한다.
3. 앱 이름과 org는 기존 앱의 표시 이름, bundle id, applicationId에서 가져와 기본값으로 제시한다.
   새 id는 위 표의 규칙을 따른다. org의 하이픈은 Android applicationId에 쓸 수 없으므로 뺀다.
4. 기존 앱이 저장소 루트에 있으면 옮기지 않고 새 앱만 1절의 모노레포 경로에 둔다. 기존 앱의 루트는 `ROOT`로,
   새 앱은 `LAYOUT=monorepo`와 새 경로로 워커에 넘긴다. 옮기면 기존 CI, 서명, 생성기 경로가 깨진다.
   API와 웹이 짝이 되는 추가만 예외다. 둘은 `packages/contracts`를 공유하므로 루트의 앱을 `apps/api`나
   `apps/web`으로 옮겨야 한다. 옮길 파일과 고칠 경로를 제시해 따로 승인받고, 승인이 없으면 그 추가만 보류한다.
   API는 워커의 `references/layout.md`에 전환 절차가 있으면 그것을 따른다.

새 플랫폼도 1절부터 5절까지 모두 거친다. 기존 앱은 2절의 계약 대조에만 쓰고 다시 스캐폴딩하지 않는다.
플랫폼을 지정한 요청이면 나머지 기존 앱의 중단이나 빠진 생성기는 복구하지 않고 보고에만 적는다.
요청한 플랫폼이 이미 완성돼 있으면 빠진 파일과 생성기만 채우고 워커의 검증만 다시 돌린다.

### 도구와 버전

선택한 워커의 Phase 0과 의존성 문서를 읽고 필요한 도구만 확인한다.
신규 프로젝트는 실행 시점의 공식 최신 LTS를 사용한다. LTS 채널이 없으면 최신 안정판을 쓴다.
명시적 요청과 기존 프로젝트의 고정 버전을 존중하고, 서로 충돌하면 변경 전에 확인한다.
선택한 버전과 출처를 한 번 기록해 워커에 전달한다. 같은 SDK를 쓰는 단계는 빌드, CI, 컨테이너에도 같은 버전을 쓴다.
공식 조회가 실패하거나 지원 범위를 벗어나면 해당 단계만 보류하고 확인된 대안을 제시한다. 임의 버전으로 진행하지 않는다.

- NestJS, Next.js는 Node와 패키지 매니저를 확인한다. 신규 Node는 `https://nodejs.org/dist/index.json`에서
  `lts` 값이 있는 최신 릴리스의 메이저를 `NODE_LTS`로 쓴다. 그 밖의 스택은 실제 JS 작업이 있을 때만 확인한다.
- FastAPI는 uv와 Python, axum은 Rust stable과 Cargo를 확인한다. axum 모노레포의 계약 생성에는 pnpm도 필요하다.
- Android는 `android-bootstrap`의 `bash assets/run.sh --resolve-jdk <ANDROID_ROOT>` 결과와 SDK, 라이선스를 확인한다.
  빌드와 테마, 화면 생성기에 같은 JDK를 전달한다.
- iOS와 macOS는 Xcode, SDK, xcodegen, iOS 시뮬레이터 유무를 확인한다. 워커가 지원하는 축소 검증은
  실행하고 검증하지 못한 항목을 남긴다.

### 실행 전 확인

선택한 앱, 레이아웃, 재사용할 코드, 새로 쓸 범위와 기존 파일 교체, 설치나 다운로드 명령, 호스트 포트를
사용하는 기동 검증을 한 번에 제시한다. 사용자만 수락할 라이선스는 별도로 알린다.
이미 명시적으로 승인한 범위는 원문과 함께 워커에 전달한다. 승인한 결정과 명령은 다시 묻지 않는다.
새로 필요한 전역 변경, 기존 파일 덮어쓰기, 비용이나 외부 영향이 생기는 작업은 별도 승인 대상이다.

승인 전에는 파일을 쓰지 않는다. 비대화형 실행도 명시한 승인 범위가 없으면 결정표만 반환한다.
사용자가 기본값 진행을 맡겼으면 되돌리기 쉬운 값만 `assumed`로 기록한다.
`artifact-build`가 "Phase 0 되읽기 승인을 체인 전체 사전 승인으로 친다"를 전달하면 그 문구와
기존 `docs/artifact/`, `docs/specs/` 보존 범위를 되읽기에 포함한다. 사용자가 승인한 내용만 사전 승인으로 넘긴다.

## 1. 앱 준비

각 단계에서 Skill 도구로 워커를 호출한다. 사용할 수 없거나 이름을 못 찾으면 해당 `SKILL.md`를 읽고 따른다.
`ROOT`, `LAYOUT`, 앱 루트, 앱 이름과 ID, 버전, 승인 범위와 직전 검증 결과를 함께 넘긴다.
standalone의 앱 루트는 `ROOT`다. 기존 앱은 실제 위치를 앱 루트로 쓴다. 선택한 앱만 아래 순서로 진행한다.

| 대상 | 모노레포 앱 루트 | 워커 |
|---|---|---|
| API | `apps/api` | `backend:nestjs-bootstrap`, `backend:fastapi-bootstrap`, `backend:axum-bootstrap` 중 선택 |
| 웹 | `apps/web` | `frontend:nextjs-bootstrap` |
| Android | `apps/mobile/android` | `mobile:android-bootstrap` |
| iOS | `apps/mobile/ios` | `mobile:ios-bootstrap` |
| macOS | `apps/desktop/macos` | `mobile:macos-bootstrap` |

- 매니페스트나 프로젝트 설정 하나로 완료를 판정하지 않는다. 대상 플랫폼, 실제 진입점과 소스, 빌드 설정,
  워커의 최종 검증 결과를 확인한다. 정상 앱은 보존하고 스캐폴딩만 생략한다.
- 중단된 앱은 워커의 재개 절차로 누락분만 채우고 재검증한다. 기존 코드와 충돌하면 그 부분만 보류한다.
  사용자가 요청한 빈 뼈대는 워커의 축소 기준으로 판단한다.
- 앱이 실패하면 그 앱에 의존하는 단계만 차단한다. 독립 앱은 계속 진행한다. 공통 루트 결정이나
  공유 파일이 깨졌으면 그 파일에 의존하는 작업도 보류한다.

### 환경과 포트

API나 웹이 있으면 레포 루트 `.env` 하나를 공유한다. 기존 파일은 보존하고 누락된 키만 병합한다.
처음 사용하는 워커가 설정 로드, DB 접속, 테스트 전에 `.env.example`을 바탕으로 준비한다.
FastAPI도 이 순서를 지킨다. 웹은 `WEB_PORT`와 `NEXT_PUBLIC_*`를 추가하고 API의 `DB_*`를 보존한다.
네이티브 앱은 별도 env를 만들지 않고 루트 `API_PORT`를 읽는다.

**호스트 포트 충돌.** 이미 같은 프로젝트의 올바른 서비스가 사용 중이면 재사용한다. 다른 서비스가 점유하면 yaml을 고치지 말고 루트 `.env`의 `API_PORT`, `WEB_PORT`, `DB_PORT_HOST`를 빈 포트로 바꾼다.
`NEXT_PUBLIC_API_BASE_URL`도 새 `API_PORT`에 맞추고, `WEB_PORT`를 바꿨으면 `CORS_ORIGINS`와 `NEXT_PUBLIC_SITE_URL`의 웹 origin도
같이 바꾼다. 안 바꾸면 브라우저의 API 호출이 CORS로 막힌다. 세 백엔드 모두 호스트 프로세스가
`DB_PORT`로 붙으므로 `DB_PORT_HOST`를 바꿀 때 `DB_PORT`도 같은 값으로 맞춘다. compose 안의 app은 `db:5432`로 고정이라 영향이 없다.
`.env.example`은 기본값 그대로 두고, 바꾼 값을 최종 보고에 적는다.
iOS나 맥 앱을 이미 깐 뒤에 `API_PORT`를 바꿨으면 `IOS_ROOT`, `MACOS_ROOT`에서 `scripts/sync-env.sh`를 다시 돌린다. Android는 빌드할 때 읽는다.

## 2. 통합 검증

새로 만든 앱과 재사용한 앱을 함께 확인한다. 생성기만 복구할 때는 이미 확인된 통합 검증을 반복하지 않는다.

1. API와 클라이언트가 있으면 웹의 `src/api/`와 앱 클라이언트의 메서드, 경로, 필드와 백엔드 라우트,
   DTO 또는 OpenAPI 계약을 대조한다. 모노레포의 `packages/contracts`도 최신인지 확인한다.
   기본 앱의 `GET /ping`과 웹 로그인 시드의 `/api/v1/auth/*`를 구분한다.
   의도적으로 제외된 auth 등은 미구현으로 보고하고 `api-creator`의 후속 작업으로 남긴다.
2. 모노레포에서 앱별 `.env*`, 루트 `.env.example`과 `.env`의 bare `PORT`, `HOST`, `SECRET`, `DEBUG`,
   웹의 루트 env 로드를 확인한다. 값은 출력하지 않는다. 신규 설정 오류만 범위 안에서 고친다.
3. Compose가 있으면 실제 설정과 환경 파일이 없는 경우를 둘 다 검증한다. 후자는 빈 임시 디렉터리에
   `docker-compose.yml`만 복사한 뒤 그 안에서 `env -i PATH="$PATH" HOME="$HOME" docker compose config >/dev/null`을 실행한다.
   종료 코드와 미정의 변수 경고를 모두 본다. 외부 include가 필요하면 해당 설정 파일만 같은 구조로 복사한다.
   원본 환경 파일은 이동하지 않는다.
4. API와 웹이 있고 기동 승인을 받았으면 기존 컨테이너 상태와 포트를 기록한다. 이미 실행 중인 서비스는
   재생성하지 않는다. 검증에 필요한 서비스만 기동하고 준비될 때까지 기다린다. 기존 서비스와 충돌하거나
   기존 DB에 미검토 마이그레이션을 적용할 위험이 있으면 격리된 개발 환경에서만 진행한다.
   루트 설정의 실제 포트로 `/ping` 응답과 웹 시드 경로의 HTTP 상태를 확인한다. 로그인 시드가 있을 때만
   `/login`을 요구한다. axum `migrate`는 종료 코드 0, 상시 서비스는 실행 중이어야 한다.
   pnpm의 설치 재시도로 서비스가 종료되면 워커의 `Dockerfile.debug` 설정을 확인한다.
   성공과 실패 모두 이번에 시작한 서비스만 이름을 지정해 중지한다. 기존 서비스와 볼륨은 유지한다.

## 3. 디자인 시스템

`DESIGN_REFS`가 있으면 준비된 플랫폼에만 적용한다. 변경 여부와 기존 테마 경로는 각 워커가 판단한다.
새 레퍼런스가 있으면 테마 파일이 이미 있어도 비교한다.

- 웹은 `frontend:design-system-import`에 `WEB_ROOT`와 레퍼런스를 전달한다. 실제 토큰과 CSS 반영을 확인한다.
- 앱은 `mobile:native-design-system-import`에 `ROOT`, `android@<ANDROID_ROOT>`, `ios@<IOS_ROOT>`,
  `macos@<MACOS_ROOT>` 중 해당 대상만 전달한다. 웹에서 수집한 `docs/design-system/`이 있으면 읽기 전용으로
  재사용한다. 공용 토큰과 각 앱의 실제 테마, 연결 상태를 워커 검증으로 확인한다.
- 플랫폼을 나중에 추가했고 새 레퍼런스가 없으면 기존 `docs/design-system/`의 토큰을 레퍼런스로 넘겨
  새 플랫폼에만 적용한다. 기존 앱의 테마는 바꾸지 않는다.
- 레퍼런스도 기존 토큰도 없으면 기본 테마로 생성하고 근거가 부족한 항목만 `assumed`로 남긴다.
  적용에 실패한 플랫폼은 원상 복구와 빌드 확인 전까지 생성기를 보류한다.

## 4. 생성기 설치와 복구

설치 위치는 `ROOT`, 학습 범위는 각 앱 루트다. 앱을 새로 만들었는지와 무관하게 준비된 앱마다 확인한다.

| 대상 | 워커 | 필요한 산출물 |
|---|---|---|
| API | `backend:api-creator-bootstrap` | `api-creator`, `test-checker`, 워커가 판정한 ORM의 migration 스킬 |
| 웹 | `frontend:screen-creator-bootstrap` | `screen-creator`, `component-checker` |
| Android | `mobile:android-screen-creator-bootstrap` | `android-screen-creator`, `android-component-checker` |
| iOS | `mobile:ios-screen-creator-bootstrap` | `ios-screen-creator`, `ios-component-checker` |
| macOS | `mobile:macos-screen-creator-bootstrap` | `macos-screen-creator`, `macos-component-checker` |
| `FE_GUIDE` 요청과 API가 있을 때 | `backend:fe-guide-bootstrap` | `fe-guide` |

루트 `.claude/skills/`와 `.codex/skills/`에서 각 이름의 `SKILL.md`를 확인한다.
파일이 비었거나 이름이 다르거나 `\{\{[A-Z][A-Z0-9_]*\}\}`에 맞는 대문자 슬롯이 남으면 미완성이다.
정상 파일은 유지하고 누락되거나 미완성인 항목만 워커로 복구한다. 사용자가 수정한 파일은 교체 승인 없이 덮어쓰지 않는다.
두 설치 위치의 내용이 다르면 자동으로 한쪽을 덮지 않는다.

Codex도 쓰면 워커가 만든 링크를 먼저 확인한다. `.codex/skills`가 없을 때만 디렉터리 링크를 만들고,
실디렉터리라면 비어 있는 이름에만 개별 스킬 링크를 만든다. 기존 링크와 파일은 보존한다.
링크를 지원하지 않으면 없는 항목만 복사하고 경로를 보고한다.
공용 디자인 문서를 쓰는 생성기는 순서대로 실행한다. 워커가 방금 확인한 스냅샷은 입력이 바뀌었거나
결과를 확인할 수 없을 때만 다시 생성한다. 실제 설치 위치에서 참조 파일이 열리는지 확인한다.

## 5. 정리와 보고

이번 실행이 띄운 서버, 앱, 에뮬레이터와 시뮬레이터만 종료한다. 포트로 찾은 PID를 임의로 종료하지 않는다.
선택한 단계의 결과와 경로, 검증 근거, 실패하거나 생략한 이유, 가정과 남은 작업만 짧게 보고한다.
배포는 요청 범위에 있을 때만 `mobile:mobile-release` 또는 `mobile:macos-release`로 안내한다.
