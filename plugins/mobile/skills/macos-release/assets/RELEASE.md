# 맥 앱 배포

`mobile:macos-release`가 만든 {{APP_NAME}} 배포 파이프라인의 운영 문서다. 맥 앱을 처음 배포하는 사람이 순서대로
따라 할 수 있게 썼다. 코드와 워크플로는 계정 없이도 빌드되도록 이미 깔려 있고, 실제 업로드와 공증은 아래 "한 번만
하는 설정"을 끝내야 돈다.

| 배포 경로 | 빌드 구성 | 결과물 | 받는 곳 | 언제 |
|---|---|---|---|---|
| Mac App Store | `Release`, `{{APP_ID}}` | 서명된 `.pkg` | TestFlight (macOS) | `{{TAG_PREFIX}}*` 태그, 또는 수동 |
| Developer ID | `DeveloperID`, `{{APP_ID}}` | 공증하고 staple한 `.dmg` | GitHub Release 첨부 파일 | `{{TAG_PREFIX}}*` 태그, 또는 수동 |
<!-- >>> nightly -->
| 빌드 확인 | `Debug` | 없음 (빌드와 테스트만) | 없음 | 매일 `{{CRON}}` ({{TIMEZONE}}) |
<!-- <<< nightly -->

`Debug`는 그대로다. 로컬에서 Xcode로 실행하는 빌드는 지금처럼 ad hoc 서명(`CODE_SIGN_IDENTITY = -`)으로 돈다.

## 처음 읽는다면: 맥 앱의 두 배포 경로

- **Mac App Store**: Apple 심사를 거쳐 App Store 앱으로 배포한다. 출시 전 확인은 TestFlight로 한다. App Sandbox가
  필수이고, 앱은 `.pkg` 설치 패키지로 올라간다. 업데이트는 App Store가 알아서 한다.
- **Developer ID**: 웹사이트나 GitHub에서 `.dmg`를 내려받아 설치하는 방식이다. 심사는 없지만 Apple의 공증
  (notarization, 악성 코드 자동 검사)을 통과해야 Gatekeeper가 "확인되지 않은 개발자" 경고 없이 연다. 공증에는
  Hardened Runtime이 켜진 빌드가 필요해서 `DeveloperID` 구성이 따로 있다.
- 두 경로는 같은 bundle id를 쓴다. 한 맥에 둘 다 깔면 같은 앱으로 보고 같은 샌드박스 데이터를 쓴다.
- 서명 인증서가 경로마다 다르다. App Store는 Apple Distribution과 Mac Installer Distribution, Developer ID는
  Developer ID Application 인증서다. 셋 다 fastlane match 저장소에 암호화해서 넣고 CI가 읽어 간다.

## 전체 흐름

| 단계 | 누가 | 무엇을 | 끝나면 |
|---|---|---|---|
| 0 | 사람 | Apple Developer Program 가입, Account Holder 확인 | 콘솔에 로그인할 수 있다 |
| 1 ~ 5 | 사람 (일부 Claude) | Apple 설정, match 저장소, 인증서, GitHub 시크릿 | 비밀 값은 GitHub에, 비밀 아닌 ID는 Fastfile `CONFIG`에 있다 |
| 6 | 사람 | 커밋하고 기본 브랜치에 push, 태그 하나 | TestFlight에 빌드가 오고 GitHub Release에 dmg가 붙는다 |
| 7 | 사람 | App Store 등록 정보와 심사 제출 (이 파이프라인 밖) | 일반 사용자가 App Store에서 받는다 |

Claude에게 "맥 앱 배포 계정 연결해줘"라고 하면 `mobile:macos-release`가 1 ~ 5단계 가운데 CLI와 API로 되는 부분을
같이 한다. 비밀 값은 키체인을 거쳐 화면에 보이지 않게 GitHub에 넣는다. 가입, 결제, 약관 동의, Developer ID 인증서
발급, GitHub 토큰 발급은 직접 해야 한다.

## 0. 준비물

| 준비물 | 비용 | 누가, 무엇을 |
|---|---|---|
| Apple Developer Program | 연 99달러 | iOS 앱과 같은 멤버십이다. 이미 있으면 그대로 쓴다 |
| Account Holder | | 팀을 만든 사람. Developer ID Application 인증서는 이 사람만 만들 수 있다 (3단계) |
| Mac 한 대 | | 처음 인증서를 만들 때 명령을 돌린다. Xcode 26 이상, Ruby 3.2 이상, xcodegen |
| GitHub 저장소 | 기존 플랜 | Actions가 켜져 있어야 한다. private 저장소의 macOS 러너는 Linux의 약 10배 요금이다 |
| API 서버 | 별도 | 배포 빌드는 HTTPS로 접속되는 서버를 본다. 백엔드 배포는 이 파이프라인이 하지 않는다 |

## 한 번만 하는 설정

순서대로 한다. 비밀이 아닌 값(Team ID, 저장소 주소)은 Fastfile `CONFIG`에, 비밀 값(비밀번호, 키 파일)은 GitHub
시크릿에만 넣는다.

### 1. API 호스트

<!-- >>> api -->
`Config/Release.xcconfig`의 `API_BASE_URL`을 실제 주소로 바꾼다 (`https:/$()/api.example.com` 형태. xcconfig가
`//`를 주석으로 읽기 때문이다). `DeveloperID` 구성은 `Release.xcconfig`를 include하므로 한 곳만 고치면 된다.
`.invalid`나 `.test`, `example.com`, `localhost`로 남아 있으면 업로드 lane이 멈춘다.
<!-- <<< api -->
<!-- >>> no_api -->
앱에 API 주소 빌드 설정이 없다. 빌드는 코드에 적힌 서버를 보고, lane은 주소를 확인하지 않는다.
<!-- <<< no_api -->

### 2. Apple 계정

1. Developer 포털 > Certificates, Identifiers & Profiles > Identifiers에서 App ID `{{APP_ID}}`를 **macOS** 플랫폼으로
   등록한다. 같은 id가 iOS로만 등록되어 있으면 macOS 프로파일을 만들 수 없다.
2. App Store Connect > 앱 > 새로운 앱에서 플랫폼 **macOS**, bundle id `{{APP_ID}}`로 앱 레코드를 만든다. API로는 만들 수
   없다. 앱 이름은 App Store 전체에서 하나뿐이라 먼저 잡은 사람이 쓴다.
3. App Store Connect > Users and Access > Integrations > Team Keys에서 Admin 역할 키를 만든다. iOS 배포
   (`mobile-release`)용 키가 이미 있으면 같은 키를 쓴다. `.p8`은 한 번만 내려받을 수 있다.
   - 시크릿: `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8_BASE64` (`base64 -i AuthKey_XXXX.p8`)
   - 이 키는 TestFlight 업로드와 공증(notarytool) 둘 다에 쓴다.
4. Team ID(Membership 페이지의 10자리)를 Fastfile `CONFIG`의 `apple_team_id`에 넣는다.

### 3. match 저장소와 인증서

1. 인증서 금고로 쓸 빈 비공개 git 저장소를 만든다. iOS 앱이 이미 match를 쓰면 같은 저장소와 같은 `MATCH_PASSWORD`를
   쓴다. 두 워크플로가 같은 이름의 시크릿을 읽기 때문이다. 주소를 `CONFIG`의 `match_git_url`에 넣는다.
   - 시크릿: `MATCH_PASSWORD` (새로 정하는 비밀번호), `MATCH_GIT_BASIC_AUTHORIZATION` (`printf '<github user>:<token>' | base64`, 그 저장소를 읽을 수 있는 토큰)
2. **Developer ID Application 인증서 (Account Holder만)**: Apple은 이 인증서를 Account Holder에게만 발급한다. API 키로
   만들 수 있는지는 확인되지 않았고(갱신은 안 된다), 아래 경로는 확실히 된다. Account Holder가 자기 Mac의 Xcode > Settings > Accounts > Manage Certificates > `+` >
   Developer ID Application으로 만든다. 키체인 접근에서 그 인증서를 `.p12`로 내보내고(암호 지정), 개발자 포털
   Certificates에서 같은 인증서의 `.cer`를 내려받는다. 그다음 이 디렉터리에서 match 저장소에 넣는다:

   ```bash
   cd {{MACOS_DIR}}
   MATCH_PASSWORD=... bundle exec fastlane match import --type developer_id --platform macos \
     --app_identifier {{APP_ID}} --git_url <match 저장소 주소> --team_id <Team ID>
   ```

   `.cer`, `.p12`, 프로파일 경로를 차례로 묻는다. 프로파일은 비워 두면 다음 단계가 만든다. 넣은 뒤 `.p12`와 `.cer`는
   지우고, p12 암호는 비밀번호 관리자에 둔다. Developer ID 인증서는 팀당 개수 제한이 있고 5년마다 만료된다.
3. Mac에서 한 번 실행한다. App Store 배포 인증서와 Mac Installer Distribution 인증서, App Store 프로파일과
   Developer ID 프로파일이 match 저장소에 들어간다. 저장소에 쓰므로 쓰기 권한이 있는 git 자격이 필요하다.

   ```bash
   cd {{MACOS_DIR}}
   MATCH_PASSWORD=... ASC_KEY_ID=... ASC_ISSUER_ID=... ASC_KEY_P8_BASE64=... bundle exec fastlane mac certs
   ```

4. Xcode에서 `Release`나 `DeveloperID`를 아카이브하려면 그 Mac에 프로파일이 있어야 한다. 한 번
   `bundle exec fastlane match appstore --readonly --platform macos --app_identifier {{APP_ID}} --git_url <주소> --team_id <Team ID>`
   (Developer ID는 `appstore` 대신 `developer_id`)를 돌린다. `Debug` 실행은 그대로다.

### 4. App Store 업로드 조건

1. 앱 아이콘: `AppIcon.appiconset`의 macOS 칸에 PNG를 넣고 `Contents.json`의 `filename`에 적는다. 512x512@2x(1024px)는
   꼭 있어야 한다. 없으면 `testflight` lane이 빌드 전에 멈춘다.
2. 앱 카테고리: `project.yml`의 `INFOPLIST_KEY_LSApplicationCategoryType`을 앱에 맞게 바꾼다. 없으면 업로드가 거절된다.
3. 수출 규정: `ITSAppUsesNonExemptEncryption = NO`가 들어가 있다. 표준 HTTPS 말고 다른 암호화를 쓰게 되면 바꾼다.
4. UserDefaults(`@AppStorage` 포함)처럼 이유를 밝혀야 하는 API를 쓰면 `PrivacyInfo.xcprivacy`가 필요하다.
5. TestFlight > Internal Testing에 그룹을 만들고 자동 배포를 켠다. 내부 테스터는 App Store Connect 팀원이어야 한다.

### 5. GitHub 시크릿

```bash
gh secret set NAME            # 값을 붙여넣기
base64 -i file | gh secret set NAME
gh secret list                # 빠진 것이 없는지 확인
```

`base64` 값은 줄바꿈 없이 넣는다. 넣을 목록은 아래 "시크릿" 표다.

### 6. 켜기

1. 바뀐 파일(`CONFIG`, xcconfig, 아이콘)을 커밋해서 기본 브랜치에 push한다.
2. 태그를 민다: `git tag {{TAG_PREFIX}}0.1.0 && git push origin {{TAG_PREFIX}}0.1.0`. `testflight`와 `developer-id` 두 job이
   돈다. 끝나면 TestFlight에 빌드가 보이고(처리에 몇 분 더 걸린다), GitHub > Releases의 그 태그에 `.dmg`가 붙는다.
3. 설정이 끝나기 전에 태그를 밀면 lane이 `still TODO`나 `Missing environment variables`로 일부러 실패한다.

## 사용자 설치

- **TestFlight**: Mac App Store에서 TestFlight 앱을 설치하고 초대를 수락한 뒤 TestFlight 앱에서 설치한다.
- **dmg**: GitHub Release에서 `.dmg`를 내려받아 열고, 앱을 Applications 폴더로 끌어 놓는다. 공증과 staple이 되어
  있어서 경고 없이 열린다. 업데이트는 새 dmg를 같은 방식으로 덮어 깐다 (자동 업데이트는 아래 "다음 단계").

## 평소 운영

- **출시 후보**: `project.yml`의 `MARKETING_VERSION`을 올리고 `{{TAG_PREFIX}}<버전>` 태그를 민다. 빌드 번호는 lane이
  정한다 (UTC epoch 분). App Store에 한 번 출시한 버전 번호는 다시 쓸 수 없다.
- **한쪽만**: Actions > macos-release > Run workflow에서 `testflight`나 `developer-id`를 고른다. 수동 실행은 dmg를
  공증까지만 하고 Release에는 붙이지 않는다.
<!-- >>> nightly -->
- **빌드 확인**: 매일 `{{CRON}}` ({{TIMEZONE}})에 계정 없이 `Debug` 빌드와 테스트만 돈다. 바로 돌리려면 Run workflow에서 `check`.
<!-- <<< nightly -->
<!-- >>> no_nightly -->
- **빌드 확인**: Run workflow에서 `check`를 고르면 계정 없이 `Debug` 빌드와 테스트만 돈다. 매일 돌리려면 워크플로의
  `on:`에 `schedule:`을 넣는다 (macOS 러너 요금을 생각해서 기본은 꺼 두었다).
<!-- <<< no_nightly -->
- **로컬에서 빌드만**: `cd {{MACOS_DIR}} && bundle exec fastlane mac developer_id upload:false`. 서명과 dmg까지 만들고 공증은 건너뛴다. `MATCH_PASSWORD`가 필요하다.
- **Xcode 올리기**: 워크플로의 `DEVELOPER_DIR`을 러너 이미지에 있는 버전으로 바꾼다.
- **fastlane 올리기**: `cd {{MACOS_DIR}} && bundle update fastlane`, 그리고 `Gemfile.lock`을 커밋한다.

## 다음 단계 (이 파이프라인 밖)

- **App Store 출시**: App Store Connect에서 스크린샷, 설명, 개인정보 답변, 가격을 채우고 TestFlight에서 확인한 빌드를 심사에 제출한다.
- **자동 업데이트 (Sparkle)**: Developer ID 앱은 App Store가 업데이트해 주지 않는다. 사용자가 새 버전을 받게 하려면
  Sparkle 프레임워크와 appcast(업데이트 목록 파일)를 붙인다. 이 파이프라인은 dmg까지만 만든다.

## 시크릿

| 이름 | 종류 | 무엇 | 쓰는 job |
|---|---|---|---|
| `MATCH_PASSWORD` | secret | match 저장소 암호화 비밀번호 | testflight, developer-id |
| `MATCH_GIT_BASIC_AUTHORIZATION` | secret | match 저장소 읽기 토큰, `user:token`의 base64 | testflight, developer-id |
| `ASC_KEY_ID` | secret | App Store Connect API 키 ID | testflight, developer-id |
| `ASC_ISSUER_ID` | secret | App Store Connect issuer ID | testflight, developer-id |
| `ASC_KEY_P8_BASE64` | secret | `.p8` 파일 전체, base64 | testflight, developer-id |

로컬에서 lane을 돌릴 때는 같은 이름을 환경변수로 넘긴다. `fastlane/` 안에는 `.env` 파일을 만들지 않는다.

## 자주 보는 오류

| 메시지 | 원인과 처리 |
|---|---|
| `Fastfile CONFIG ... is still TODO` | 2-4, 3-1의 값을 `CONFIG`에 넣는다 |
| `Missing environment variables: ...` | 그 시크릿이 없거나 job에 안 넘어갔다 (`gh secret list`) |
| `... a placeholder, reserved or local host` | 1번 API 호스트를 채운다 |
| `no app icon` | 4-1 |
| match가 Developer ID 인증서를 만들려다 실패 | 3-2의 import를 아직 안 했다. Account Holder가 만든 인증서를 넣는다 |
| `is not signed with the hardened runtime` | `Config/DeveloperID.xcconfig`의 `ENABLE_HARDENED_RUNTIME = YES`가 빠졌다 |
| 공증 `Invalid` | lane이 notarytool 로그를 출력한다. 서명 안 된 내장 바이너리나 Hardened Runtime 누락이 흔한 원인이다 |
| `Cannot determine the Apple ID from Bundle ID` | 2-2의 macOS 앱 레코드가 없다 |
| `ITMS-90189: Redundant Binary Upload` | 같은 빌드 번호를 다시 올렸다. `BUILD_NUMBER`를 지우고 다시 돌린다 |
