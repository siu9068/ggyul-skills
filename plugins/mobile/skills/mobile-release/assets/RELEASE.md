# 모바일 배포

`mobile:mobile-release`가 만든 배포 파이프라인의 운영 문서다. 이 문서는 모바일 배포를 처음 하는 사람이 순서대로
따라 할 수 있게 썼다. 코드와 워크플로는 계정 없이도 빌드되도록 이미 깔려 있고, 실제 업로드는 아래 "한 번만 하는
설정"을 끝내야 돈다.

| 채널 | 플랫폼 | 빌드 | 배포처 | 언제 |
|---|---|---|---|---|
<!-- >>> android -->
| dev | Android | variant `{{ANDROID_DEV_VARIANT}}`, `{{ANDROID_DEV_ID}}`, APK | Firebase App Distribution | 매일 {{SCHEDULE}} |
<!-- >>> staging -->
| staging | Android | variant `{{ANDROID_STAGING_VARIANT}}`, `{{ANDROID_STAGING_ID}}`, APK | Firebase App Distribution | 매일 {{SCHEDULE}} |
<!-- <<< staging -->
| prod | Android | variant `{{ANDROID_PROD_VARIANT}}`, `{{ANDROID_ID}}`, AAB | Play 내부 테스트 | `{{TAG_PREFIX}}*` 태그, 또는 수동 |
<!-- <<< android -->
<!-- >>> ios -->
| dev | iOS | 구성 `{{IOS_DEV_CONFIG}}`, `{{IOS_DEV_ID}}`, ad hoc IPA | Firebase App Distribution | 매일 {{SCHEDULE}} |
<!-- >>> staging -->
| staging | iOS | 구성 `{{IOS_STAGING_CONFIG}}`, `{{IOS_STAGING_ID}}`, ad hoc IPA | Firebase App Distribution | 매일 {{SCHEDULE}} |
<!-- <<< staging -->
| prod | iOS | 구성 `{{IOS_PROD_CONFIG}}`, `{{IOS_ID}}`, App Store IPA | TestFlight | `{{TAG_PREFIX}}*` 태그, 또는 수동 |
<!-- <<< ios -->

이 표에 없는 variant와 구성(로컬 개발용 debug 빌드 등)은 그대로다. 이 파이프라인은 손대지 않는다.

## 처음 읽는다면: 앱 배포가 웹과 다른 점

- **설치 파일을 만들어 각자의 폰에 깔아야 한다.** 웹은 서버에 올리면 끝이지만, 앱은 Android APK나 AAB, iOS IPA라는
  설치 파일을 만들어 사람마다 폰에 설치해야 새 버전이 보인다.
- **설치 파일에는 서명이 필요하다.** 누가 만든 앱인지 증명하는 도장이다. 서명이 없거나 매번 다르면 폰이 설치나
  업데이트를 거부한다. 그래서 서명 키와 인증서를 한 번 만들고 계속 같은 것을 쓴다.
- **누구나 받는 정식 배포는 스토어 심사를 거친다.** 개발 중에는 정해진 테스터에게만 나눠 주는 베타 채널을 쓴다.
  - Firebase App Distribution: 사내 테스터용. 심사 없고 무료이며 두 플랫폼을 같은 방식으로 나눠 준다.
<!-- >>> ios -->
  - TestFlight: Apple 공식 베타. App Store로 가는 길과 같은 경로라 출시 직전 확인에 쓴다.
<!-- <<< ios -->
<!-- >>> android -->
  - Play 내부 테스트: Google Play 공식 베타. App Store의 TestFlight와 같은 역할이다.
<!-- <<< android -->
<!-- >>> staging -->
- **dev, staging, prod는 서로 다른 앱으로 깔린다.** 앱 ID가 달라서 한 폰에 세 채널이 나란히 설치되고,
<!-- <<< staging -->
<!-- >>> no_staging -->
- **dev, prod는 서로 다른 앱으로 깔린다.** 앱 ID가 달라서 한 폰에 두 채널이 나란히 설치되고,
<!-- <<< no_staging -->
  각자 자기 서버를 본다.

## 전체 흐름

| 단계 | 누가 | 무엇을 | 끝나면 |
|---|---|---|---|
| 0 | 사람 | 계정, 서버, Mac, 테스터 명단 준비 (아래 "0. 준비물") | 콘솔에 로그인할 수 있다 |
| 1 ~ 6 | 사람 | 콘솔에서 한 번만 하는 설정, GitHub 시크릿 등록 | 비밀 값은 GitHub에, 비밀 아닌 ID는 손에 있다 |
| 7 | 사람과 Claude | 비밀 아닌 ID를 Claude에게 알려 준다("모바일 배포 설정 값 채워줘"). 커밋하고 기본 브랜치에 push | 자동 배포가 켜진다 |
| 8 | 자동 | 매일 {{NIGHTLY}} 빌드가 테스터 폰으로 간다 | 테스터가 메일을 받고 설치한다 |
| 9 | 사람이 태그 하나, 나머지 자동 | prod 빌드가 스토어 베타 채널(위 표의 prod 배포처)로 간다 | 팀이 스토어 경로로 마지막 확인을 한다 |
| 10 | 사람 | 스토어 등록 정보를 채우고 심사를 제출한다 (이 파이프라인 밖) | 일반 사용자가 스토어에서 받는다 |

## 0. 준비물

| 준비물 | 비용 | 누가, 무엇을 |
|---|---|---|
<!-- >>> ios -->
| Apple Developer Program | 연 99달러 | 회사 명의로 가입하면 D-U-N-S 번호(무료로 발급받는 기업 식별 번호)가 필요하고, 승인까지 며칠 걸릴 수 있다. 스토어에 표시되는 판매자 이름이 가입 명의가 된다 |
<!-- <<< ios -->
<!-- >>> android -->
| Google Play Console 개발자 계정 | 1회 25달러 | 신원 확인 절차가 있다. 조직 계정은 D-U-N-S 번호를 요구한다. 개인 계정은 production 출시 전에 테스트 요건이 붙는다 (아래 "정식 출시로 가려면") |
<!-- <<< android -->
| Firebase | 무료 | Google 계정 하나면 된다. App Distribution은 무료 요금제로 충분하다 |
| GitHub 저장소 | 기존 플랜 | Actions가 켜져 있어야 한다. private 저장소는 Actions 사용량만큼 과금될 수 있다 |
| {{NIGHTLY}}, prod API 서버 | 별도 | 테스터 폰은 개발자 PC의 `localhost`에 닿지 못한다. 인터넷에서 HTTPS로 접속되는 서버가 있어야 한다. 백엔드 배포는 이 파이프라인이 하지 않는다 |
<!-- >>> ios -->
| Mac 한 대 | | 처음 인증서를 만들 때와 iPhone 테스터를 추가할 때 명령을 돌린다. Xcode와 Ruby 3.2 이상이 필요하다 |
<!-- <<< ios -->
<!-- >>> staging -->
| 테스터 명단 | | 이메일 목록. 매일 받는 dev 그룹(개발자 몇 명)과 staging 그룹(QA)을 나눠 둔다 |
<!-- <<< staging -->
<!-- >>> no_staging -->
| 테스터 명단 | | 이메일 목록. 매일 dev 빌드를 받는 그룹이다 |
<!-- <<< no_staging -->

## 한 번만 하는 설정

Claude에게 "배포 계정 연결해줘"라고 하면 `mobile:mobile-release-connect`가 아래 단계 대부분을 같이 한다. CLI로 되는
것은 CLI로, 콘솔에서만 되는 것은 Aside 브라우저로 하고, 비밀 값은 키체인을 거쳐 화면에 보이지 않게 GitHub에 넣는다.
계정 가입, 결제, 약관과 정책 동의, GitHub 토큰 발급은 직접 해야 한다. 아래는 직접 할 때의 순서이자, 그 스킬이 무엇을
하는지 확인할 때 보는 목록이다.

순서대로 하면 된다. 앞 단계의 값이 뒤 단계에서 쓰인다. 번호는 Android와 iOS를 모두 쓰는 경우 기준이라, 한
플랫폼만 쓰면 다른 플랫폼 단계 번호는 비어 있다. 각 단계 끝에 그 단계에서 생기는 값이 어디로 가는지 적어
두었다. 비밀이 아닌 값(앱 ID, 팀 ID, 저장소 주소)은 7단계에서 Claude에게 알려 주거나 Fastfile `CONFIG`에 직접
넣고, 비밀 값(비밀번호, 키 파일)은 GitHub 시크릿에만 넣는다.

### 1. API 호스트

{{NIGHTLY}}, prod 빌드가 볼 서버 주소다. 아직 `.invalid`로 남아 있거나 `.test`, `example.com`, `localhost` 같은 예약, 로컬 주소면 업로드 lane이 멈춘다.

<!-- >>> android -->
<!-- >>> android_api -->
- Android: `{{ANDROID_BUILD_FILE}}`에서 위 표의 variant마다 정한 `{{ANDROID_API_FIELD}}`
<!-- <<< android_api -->
<!-- >>> no_android_api -->
- Android: 앱에 채널별 API 주소 설정이 없다. 빌드는 코드에 적힌 서버를 보고, lane은 주소를 확인하지 않는다
<!-- <<< no_android_api -->
<!-- <<< android -->
<!-- >>> ios -->
<!-- >>> ios_api -->
- iOS: 위 표의 구성마다 Info.plist `{{IOS_API_KEY}}`에 들어가는 빌드 설정 (xcconfig라면 `https:/$()/host` 형태, xcconfig가 `//`를 주석으로 읽기 때문)
<!-- <<< ios_api -->
<!-- >>> no_ios_api -->
- iOS: 앱에 채널별 API 주소 설정이 없다. 빌드는 코드에 적힌 서버를 보고, lane은 주소를 확인하지 않는다
<!-- <<< no_ios_api -->
<!-- <<< ios -->

<!-- >>> any_api -->
{{NIGHTLY}}, prod 주소는 HTTPS로 둔다. 주소만 알려 주면 7단계에서 Claude가 바꾼다.
<!-- <<< any_api -->

<!-- >>> android -->
### 2. Android 업로드 키

{{NIGHTLY}}, prod를 모두 이 키 하나로 서명한다. 테스터 기기에서 덮어쓰기 설치가 되려면 서명이 매번 같아야 한다.

```bash
mkdir -p ~/.android-keys
keytool -genkeypair -v -keystore ~/.android-keys/{{APP_SLUG}}-upload.jks -keyalg RSA -keysize 2048 -validity 10000 -alias upload
```

- 비밀번호를 묻고, 이름과 조직을 묻는다. 이름과 조직은 아무 값이나 괜찮다. 비밀번호는 잊지 않게 비밀번호 관리자에 둔다.
- 키스토어 파일은 저장소 밖에 두고 따로 백업한다. 잃어버리면 Play에서 upload key 재설정을 요청해야 한다.
- PKCS12라서 키 비밀번호는 저장소 비밀번호와 같아야 한다. keytool이 다른 값을 무시한다.
- 시크릿: `ANDROID_KEYSTORE_BASE64` (`base64 -i ~/.android-keys/{{APP_SLUG}}-upload.jks | gh secret set ANDROID_KEYSTORE_BASE64`), `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`(`upload`), `ANDROID_KEY_PASSWORD`

### 3. Google Play

1. Play Console > 앱 만들기에서 앱 이름, 기본 언어, 앱/게임, 무료/유료를 고르고 정책 동의에 체크한다. 패키지 이름은 첫 업로드에서 `{{ANDROID_ID}}`로 정해지고, 한 번 정하면 바꾸거나 재사용할 수 없다.
2. 첫 AAB는 API로 올릴 수 없다. 직접 빌드해서 Console로 올린다.

   ```bash
   cd {{ANDROID_PATH}}
   ANDROID_KEYSTORE_PATH=~/.android-keys/{{APP_SLUG}}-upload.jks ANDROID_KEYSTORE_PASSWORD=... \
   ANDROID_KEY_ALIAS=upload ANDROID_KEY_PASSWORD=... \
     ./gradlew {{ANDROID_PROD_TASK}} -PversionCode=$(( $(date +%s) / 60 ))
   ```

   Testing > Internal testing에서 테스터 목록(Google 계정 이메일, 최대 100명)을 만들고, Create new release에서
   Play App Signing을 설정한 뒤 `{{ANDROID_MODULE_REL}}build/outputs/bundle/{{ANDROID_PROD_VARIANT}}/`의 `.aab`를 올리고 rollout한다.
   Play App Signing은 사용자 폰에 깔리는 최종 서명을 Google이 맡는 방식이다. 우리가 가진 키는 업로드용이다.
3. 서비스 계정: CI가 Play에 올릴 때 쓰는 로봇 계정이다. Google Cloud 콘솔에서 프로젝트를 하나 만들고 Google Play
   Android Developer API를 켠 뒤, 서비스 계정과 JSON 키를 만든다. Play Console > Users and permissions에서 그
   서비스 계정 이메일을 초대하고, 이 앱에 "Release apps to testing tracks"와 "View app information" 권한을 준다.
   Cloud 프로젝트를 Play에 연결하는 단계는 이제 없다. 초대 직후 몇 분은 권한 오류가 날 수 있다.
4. 시크릿: `PLAY_SERVICE_ACCOUNT_JSON_BASE64` (`base64 -i play.json | gh secret set PLAY_SERVICE_ACCOUNT_JSON_BASE64`). 받은 JSON 파일은 등록 후 지운다.
5. 2번의 rollout을 아직 안 했다면 Fastfile `CONFIG`의 `play_release_status`를 `"draft"`로 둔다. 한 번도 출시하지 않은 앱에는 draft 릴리스만 만들 수 있다.
<!-- <<< android -->

### 4. Firebase App Distribution

1. Firebase 프로젝트 하나에 {{NIGHTLY_APPS}} 등록한다. App Distribution만 쓰므로 환경별 프로젝트를 나눌 이유가 없고, 테스터와 그룹이 프로젝트 단위라 하나가 관리하기 쉽다. 앱에 SDK나 `google-services.json`, `GoogleService-Info.plist`는 넣지 않는다. Node가 있는 PC에서 아래를 돌린다 (콘솔 화면에서 해도 된다).

   ```bash
   FB="npx -y firebase-tools@15.34.0"
   P={{APP_SLUG}}-prerelease
   $FB login
   $FB projects:create $P --display-name "{{APP_NAME}} (pre-release)"
   ```
<!-- >>> android -->
   ```bash
   $FB apps:create ANDROID "{{APP_NAME}} Android dev" --package-name {{ANDROID_DEV_ID}} --project $P
<!-- >>> staging -->
   $FB apps:create ANDROID "{{APP_NAME}} Android staging" --package-name {{ANDROID_STAGING_ID}} --project $P
<!-- <<< staging -->
   ```
<!-- <<< android -->
<!-- >>> ios -->
   ```bash
   $FB apps:create IOS "{{APP_NAME}} iOS dev" --bundle-id {{IOS_DEV_ID}} --project $P
<!-- >>> staging -->
   $FB apps:create IOS "{{APP_NAME}} iOS staging" --bundle-id {{IOS_STAGING_ID}} --project $P
<!-- <<< staging -->
   ```
<!-- <<< ios -->
   ```bash
   $FB apps:list --project $P --json   # appId 값: 1:<project number>:android:<hex>, 1:<project number>:ios:<hex>
   ```

2. Firebase 콘솔 > App Distribution에서 앱마다 "Get started"를 한 번 누른다. 안 하면 첫 업로드가 404로 실패한다.
3. 그룹을 만들고 테스터를 넣는다. 배포할 때마다 그룹 전원에게 메일이 가므로 매일 받는 dev 그룹은 작게 둔다.

   ```bash
   $FB appdistribution:group:create "Developers" {{GROUP_DEV}} --project $P
<!-- >>> staging -->
   $FB appdistribution:group:create "QA" {{GROUP_STAGING}} --project $P
   $FB appdistribution:testers:add a@example.com b@example.com --group-alias {{GROUP_STAGING}} --project $P
<!-- <<< staging -->
<!-- >>> no_staging -->
   $FB appdistribution:testers:add a@example.com b@example.com --group-alias {{GROUP_DEV}} --project $P
<!-- <<< no_staging -->
   ```

4. 7단계로 넘길 값: 프로젝트 번호(콘솔 > 프로젝트 설정의 숫자), 위 `apps:list`의 앱 ID
5. CI 인증: CI가 Firebase에 올릴 때 쓰는 서비스 계정을 만들고 `roles/firebaseappdistro.admin`(Firebase App Distribution Admin) 역할을 준다. `FIREBASE_TOKEN`과 `firebase login:ci`는 폐기 예정이라 쓰지 않는다.
   - 키를 만들 수 있으면: JSON 키를 base64로 `FIREBASE_SERVICE_ACCOUNT_JSON_BASE64` 시크릿에 넣는다.
   - 2024-05-03 이후 만든 Google Cloud 조직은 서비스 계정 키 생성이 기본으로 막혀 있다. 그때는 Workload Identity Federation을 쓴다. 변수 `GCP_WIF_PROVIDER`(provider 리소스 이름)와 `GCP_SERVICE_ACCOUNT`(서비스 계정 이메일)를 넣으면 워크플로가 키 대신 그쪽을 쓴다. 설정 명령은 https://github.com/google-github-actions/auth 의 "Workload Identity Federation through a Service Account"를 따른다.

<!-- >>> ios -->
### 5. Apple

<!-- >>> staging -->
1. Developer 포털(developer.apple.com) > Certificates, Identifiers & Profiles > Identifiers에서 App ID 세 개를 등록한다: `{{IOS_ID}}`, `{{IOS_DEV_ID}}`, `{{IOS_STAGING_ID}}`. match는 App ID가 없으면 프로파일을 만들지 못한다.
<!-- <<< staging -->
<!-- >>> no_staging -->
1. Developer 포털(developer.apple.com) > Certificates, Identifiers & Profiles > Identifiers에서 App ID 두 개를 등록한다: `{{IOS_ID}}`, `{{IOS_DEV_ID}}`. match는 App ID가 없으면 프로파일을 만들지 못한다.
<!-- <<< no_staging -->
<!-- >>> staging -->
2. App Store Connect(appstoreconnect.apple.com) > 앱 > 새로운 앱에서 `{{IOS_ID}}`로 앱 레코드를 만든다. API로는 만들 수 없다. ad hoc인 dev, staging은 레코드가 필요 없다.
<!-- <<< staging -->
<!-- >>> no_staging -->
2. App Store Connect(appstoreconnect.apple.com) > 앱 > 새로운 앱에서 `{{IOS_ID}}`로 앱 레코드를 만든다. API로는 만들 수 없다. ad hoc인 dev는 레코드가 필요 없다.
<!-- <<< no_staging -->
3. App Store Connect > Users and Access > Integrations > Team Keys에서 Admin 역할 키를 만든다. 인증서와 프로파일을 만드는 데 Admin이 필요하다. `.p8` 파일은 한 번만 내려받을 수 있으니 바로 시크릿에 넣는다.
   - 시크릿: `ASC_KEY_ID`(키 ID), `ASC_ISSUER_ID`(같은 화면 위쪽의 Issuer ID), `ASC_KEY_P8_BASE64` (`base64 -i AuthKey_XXXX.p8`, 파일 전체를 인코딩)
4. match 저장소: 빈 비공개 git 저장소를 하나 만든다. 인증서와 프로파일이 `MATCH_PASSWORD`로 암호화되어 들어간다. 팀원이 인증서를 따로 들고 다니지 않아도 되게 하는 금고다.
   - 시크릿: `MATCH_PASSWORD`(새로 정하는 비밀번호), `MATCH_GIT_BASIC_AUTHORIZATION` (`printf '<github user>:<token>' | base64`, 그 저장소를 읽을 수 있는 토큰)
5. 7단계로 넘길 값: Team ID(Developer 포털 Membership 페이지의 10자리), match 저장소의 https 주소
6. Mac에서 한 번 실행한다. 배포 인증서 하나와 프로파일 세 개(App Store 하나, ad hoc 둘)가 만들어진다. 이 실행은 저장소에 쓰므로 쓰기 권한이 있는 git 자격이 필요하다. 7단계에서 `CONFIG`가 채워진 뒤에 돌린다.

   ```bash
   cd {{MOBILE_DIR}}
   MATCH_PASSWORD=... ASC_KEY_ID=... ASC_ISSUER_ID=... ASC_KEY_P8_BASE64=... bundle exec fastlane ios certs
   ```

7. 앱 아이콘: 1024x1024 PNG(알파 채널 없음) 하나를 앱 타깃 asset catalog의 앱 아이콘 세트(`{{IOS_PATH}}` 아래 `AppIcon.appiconset`)에 넣고 `Contents.json`의 `filename`에 적는다. 앱에 asset catalog가 없으면 Xcode에서 타깃에 Asset Catalog를 추가하고 그 안의 AppIcon에 넣는다. 없으면 TestFlight 업로드가 ITMS-90022, ITMS-90713으로 실패하고, `testflight` lane이 빌드 전에 멈춘다.
8. TestFlight > Internal Testing에 그룹을 만들고 자동 배포를 켠다. 내부 테스터는 App Store Connect 팀원이어야 한다 (최대 100명). 그래야 처리가 끝난 빌드가 바로 내부 테스터에게 간다.
9. Xcode에서 prod 구성을 아카이브하거나 프로파일링하려면 그 Mac에 App Store 프로파일이 있어야 한다. 6번 뒤에 한 번 `cd {{MOBILE_DIR}} && MATCH_PASSWORD=... bundle exec fastlane match appstore --readonly --app_identifier {{IOS_ID}} --git_url <match 저장소 주소> --team_id <Team ID>`를 돌린다. 시뮬레이터와 Debug 실행은 그대로다.
10. 수출 규정: `ITSAppUsesNonExemptEncryption = NO`가 들어가 있다. 표준 HTTPS 말고 다른 암호화를 쓰게 되면 바꾼다.
11. UserDefaults(`@AppStorage` 포함)처럼 이유를 밝혀야 하는 API를 쓰기 시작하면 `PrivacyInfo.xcprivacy`가 필요하다. 없으면 업로드가 ITMS-91053으로 거절된다.
<!-- <<< ios -->

### 6. GitHub 시크릿

`gh`로 넣는다. `base64` 값은 줄바꿈 없이 넣는다. 넣을 목록은 아래 "시크릿과 변수" 표다.

```bash
gh secret set NAME            # 값을 붙여넣기
base64 -i file | gh secret set NAME
gh secret list                # 빠진 것이 없는지 확인
```

- 유료 플랜이면 prod 시크릿을 `production` environment로 옮기고 `{{TAG_PREFIX}}*` 태그 정책을 거는 것이 더 안전하다. private 저장소의 required reviewers는 Enterprise 플랜에서만 된다.

### 7. 값을 넘기고 자동 배포 켜기

1. Claude에게 "모바일 배포 설정 값 채워줘"라고 하고 아래 값을 알려 준다(`mobile:mobile-release-connect`가 형식을 검사하고 채운다). 직접 하려면 `fastlane/Fastfile` 맨 위 `CONFIG`의 `TODO`를 바꾼다.
<!-- >>> ios -->
   - Apple Team ID, match 저장소 https 주소
<!-- <<< ios -->
   - Firebase 프로젝트 번호, Firebase 앱 ID (플랫폼마다 {{NIGHTLY}})
   - 바뀌었다면 API 호스트, 테스터 그룹 이름
2. 비밀번호, 키 파일, 토큰은 Claude에게 붙여 넣지 않는다. 그건 6단계처럼 GitHub 시크릿에만 넣는다.
3. 바뀐 파일을 커밋해서 기본 브랜치에 push한다. 워크플로 파일이 기본 브랜치에 있어야 매일 일정이 돈다.
<!-- >>> ios -->
4. 5-6의 `ios certs`를 아직 안 돌렸다면 지금 돌린다.
<!-- <<< ios -->
5. 바로 확인: GitHub > Actions > mobile-nightly > Run workflow에서 `channel`은 `dev`, `force`를 켜고 실행한다. 초록으로 끝나면 Firebase 콘솔 > App Distribution > Releases에 빌드가 보이고 dev 그룹에 메일이 간다.

## 테스터 안내

테스터에게 그대로 전달해도 되는 내용이다.

<!-- >>> android -->
- **Android, {{NIGHTLY_AND}} (Firebase)**: 초대 메일을 폰에서 열어 수락한다. 안내대로 Firebase App Tester 앱을 설치하거나 브라우저에서 바로 내려받는다. 처음 설치할 때 "출처를 알 수 없는 앱 설치"를 허용해야 한다. 이후에는 새 빌드가 나올 때마다 메일과 App Tester로 알림이 온다.
- **Android, prod (Play 내부 테스트)**: 개발자가 테스터 목록에 내 Google 계정을 넣고 참여 링크를 보내 준다. 링크에서 테스트 참여를 수락하면 Play 스토어에서 일반 앱처럼 설치하고 업데이트된다. 수락 직후에는 스토어에 보이기까지 몇 분 걸릴 수 있다.
<!-- <<< android -->
<!-- >>> ios -->
- **iPhone, {{NIGHTLY_AND}} (Firebase)**: 초대 메일을 iPhone의 Safari에서 열어 수락하고, 안내대로 기기 등록(설정 프로필 설치)을 한다. 그러면 개발자에게 내 기기가 알려진다. 개발자가 기기를 추가하기 전까지는 설치할 수 없다. 추가된 뒤 다음 빌드부터 홈 화면의 App Tester에서 설치한다.
- **iPhone, prod (TestFlight)**: App Store에서 TestFlight 앱을 설치하고, App Store Connect 팀 초대와 TestFlight 초대를 수락한다. 새 빌드는 TestFlight 앱에서 설치하고 업데이트한다.
<!-- <<< ios -->

## 평소 운영

- **nightly**: 매일 {{SCHEDULE}}에 돈다. 마지막 성공 이후 플랫폼 경로에 바뀐 것이 없으면 그 플랫폼은 건너뛰고, Fastfile `CONFIG`에 그 플랫폼 값이 아직 `TODO`이거나 그 플랫폼의 GitHub 시크릿이 다 들어가지 않았어도 실패 대신 건너뛴다(실행 요약에 notice가 남는다). `CONFIG`를 채우는 커밋이 들어가면 다음 날부터 빌드된다. 바로 돌리려면 Actions > mobile-nightly > Run workflow, 바뀐 것이 없어도 돌리려면 `force`.
<!-- >>> ios -->
<!-- >>> staging -->
- private 저장소에서 macOS 러너는 Linux의 약 10배 요금이다. 그래서 iOS dev, staging 빌드는 한 job에서 이어 돌고, 바뀐 것이 없는 날은 돌지 않는다.
<!-- <<< staging -->
<!-- >>> no_staging -->
- private 저장소에서 macOS 러너는 Linux의 약 10배 요금이다. 그래서 iOS 빌드는 바뀐 것이 없는 날은 돌지 않는다.
<!-- <<< no_staging -->
<!-- <<< ios -->
<!-- >>> android -->
- **로컬에서 빌드만**: `cd {{MOBILE_DIR}} && bundle exec fastlane android firebase env:dev upload:false`. 업로드 없이 서명과 API 호스트까지 확인한다.
<!-- <<< android -->
- **prod 출시 후보**: 필요하면 버전을 올리고 태그를 민다. 같은 버전 번호로 여러 번 올려도 된다 (빌드 번호는 매번 다르다).
<!-- >>> android -->
  Android `versionName`은 `{{ANDROID_BUILD_FILE}}`에 있다.
<!-- <<< android -->
<!-- >>> ios -->
<!-- >>> xcodegen -->
  iOS `MARKETING_VERSION`은 `{{IOS_PATH}}/project.yml`에 있다.
<!-- <<< xcodegen -->
<!-- >>> no_xcodegen -->
  iOS `MARKETING_VERSION`은 Xcode에서 `{{IOS_TARGET}}` 타깃의 General > Version이다.
<!-- <<< no_xcodegen -->
  App Store에 한 번 출시한 버전 번호는 다시 쓸 수 없다.
<!-- <<< ios -->

  ```bash
  git tag {{TAG_PREFIX}}0.1.0 && git push origin {{TAG_PREFIX}}0.1.0
  ```

  빌드 번호는 lane이 정한다 (UTC epoch 분). 손댈 필요가 없다. 설정이 끝나기 전에 태그를 밀면 release 워크플로는 일부러 실패한다.
<!-- >>> ios -->
- **iPhone 테스터 추가**: ad hoc 빌드는 프로파일에 UDID(기기 고유 번호)가 있는 기기에만 설치된다. 테스터가 위 "테스터 안내"대로 기기를 등록하면 Firebase가 UDID를 메일로 알려 준다. 그 뒤 Mac에서 `bundle exec fastlane ios sync_devices`를 돌린다(`MATCH_PASSWORD`, `ASC_*`, Firebase 인증 필요). 다음 nightly부터 그 기기에 설치된다. 바로 필요하면 같은 빌드 번호로 다시 빌드한다: `BUILD_NUMBER=<번호> bundle exec fastlane ios firebase envs:{{NIGHTLY_LAST}}`. 기기는 제품군마다 멤버십 연도당 100대까지다.
- **Xcode 올리기**: 두 워크플로의 `DEVELOPER_DIR`을 러너 이미지에 있는 버전으로 바꾼다. 이미지는 패치가 나오면 이전 패치를 지운다.
<!-- <<< ios -->
- **fastlane 올리기**: `cd {{MOBILE_DIR}} && bundle update fastlane fastlane-plugin-firebase_app_distribution`, 그리고 `Gemfile.lock`을 커밋한다.

## 정식 출시로 가려면

이 파이프라인은 스토어 베타 채널까지 올린다. 일반 사용자에게 공개하는 일은 콘솔에서 사람이 한다.

<!-- >>> ios -->
- **App Store**: App Store Connect의 앱 페이지에서 스크린샷, 설명, 키워드, 지원 URL, 개인정보 처리방침 URL, 앱 개인정보(수집하는 데이터) 답변, 연령 등급, 가격을 채운다. TestFlight에서 확인한 빌드를 골라 심사에 제출한다. 거절되면 사유를 고쳐 같은 화면에서 다시 제출한다.
<!-- <<< ios -->
<!-- >>> android -->
- **Google Play**: 스토어 등록정보(아이콘, 그래픽 이미지, 스크린샷, 설명), 콘텐츠 등급 설문, 타겟층, 데이터 보안 양식, 개인정보처리방침을 채운다. 내부 테스트의 빌드를 production으로 승격해 심사를 받는다.
- **Play 개인 계정이라면**: 2023-11-13 이후 만든 개인 개발자 계정은 production에 가기 전에 테스터 12명이 14일 연속 참여한 비공개(closed) 테스트를 거쳐야 한다. 조직 계정은 해당하지 않는다.
<!-- <<< android -->

## 시크릿과 변수

| 이름 | 종류 | 무엇 | 쓰는 워크플로 |
|---|---|---|---|
<!-- >>> android -->
| `ANDROID_KEYSTORE_BASE64` | secret | 업로드 키스토어 파일, base64 | nightly, release |
| `ANDROID_KEYSTORE_PASSWORD` | secret | 키스토어 비밀번호 | nightly, release |
| `ANDROID_KEY_ALIAS` | secret | 키 별칭 (`upload`) | nightly, release |
| `ANDROID_KEY_PASSWORD` | secret | 키 비밀번호 (키스토어 비밀번호와 같음) | nightly, release |
| `PLAY_SERVICE_ACCOUNT_JSON_BASE64` | secret | Play 서비스 계정 JSON 키, base64 | release |
<!-- <<< android -->
| `FIREBASE_SERVICE_ACCOUNT_JSON_BASE64` | secret | Firebase App Distribution Admin 서비스 계정 JSON 키, base64 (WIF를 쓰면 불필요) | nightly |
| `GCP_WIF_PROVIDER` | variable | WIF provider 리소스 이름 (키 대신 쓸 때만) | nightly |
| `GCP_SERVICE_ACCOUNT` | variable | WIF로 가장할 서비스 계정 이메일 (키 대신 쓸 때만) | nightly |
<!-- >>> ios -->
| `MATCH_PASSWORD` | secret | match 저장소 암호화 비밀번호 | nightly, release |
| `MATCH_GIT_BASIC_AUTHORIZATION` | secret | match 저장소 읽기 토큰, `user:token`의 base64 | nightly, release |
| `ASC_KEY_ID` | secret | App Store Connect API 키 ID | release |
| `ASC_ISSUER_ID` | secret | App Store Connect issuer ID | release |
| `ASC_KEY_P8_BASE64` | secret | `.p8` 파일 전체, base64 | release |
<!-- <<< ios -->

로컬에서 lane을 돌릴 때는 같은 이름을 환경변수로 넘긴다. 파일 경로를 받는 것은 이름이 다르다:
<!-- >>> android -->
`ANDROID_KEYSTORE_PATH`(키스토어 경로), `PLAY_JSON_KEY_PATH`(Play JSON 키 경로),
<!-- <<< android -->
`GOOGLE_APPLICATION_CREDENTIALS`(Firebase 서비스 계정 키 경로, 또는 `firebase login`). `fastlane/` 안에는 `.env`
파일을 만들지 않는다. fastlane의 `--env`가 같은 이름의 CI 시크릿을 덮어쓴다.

## 자주 보는 오류

| 메시지 | 원인과 처리 |
|---|---|
| `Fastfile CONFIG ... is still TODO` | 7단계의 값을 `CONFIG`에 넣는다 |
| `Missing environment variables: ...` | 그 시크릿이 없거나 워크플로 step에 안 넘어갔다 (`gh secret list`로 확인) |
| `... a placeholder, reserved or local host` | 1번 API 호스트를 채운다. `.invalid`, `.test`, `.example`, `example.com`, `localhost`는 테스터 폰에서 닿지 않아 막힌다 |
<!-- >>> android -->
| `... is unsigned` | `ANDROID_*` 서명 변수가 Gradle에 안 닿았다. 없으면 APK 이름이 `-unsigned.apk`로 끝난다 |
| `Only releases with status draft may be created on draft app` | Play 앱이 아직 출시 전이다. 3-2를 하거나 `play_release_status`를 `"draft"`로 |
| `Package not found: {{ANDROID_ID}}` | 첫 AAB를 Console로 올리지 않았다 (3-2) |
| `The caller does not have permission` | 서비스 계정 권한이 아직 전파되지 않았거나 앱 권한이 빠졌다 |
<!-- <<< android -->
| Firebase 업로드가 404 | 콘솔에서 그 앱의 App Distribution "Get started"를 안 눌렀다 |
<!-- >>> ios -->
| `An app with that bundle ID needs to exist` | 5-1의 App ID 등록이 빠졌다 |
| `ITMS-90189: Redundant Binary Upload` | 같은 빌드 번호를 다시 올렸다. `BUILD_NUMBER`를 지우고 다시 돌린다 |
| `ITMS-90022`, `ITMS-90713` | 앱 아이콘이 없다 (5-7) |
| `Cannot determine the Apple ID from Bundle ID` | 5-2의 앱 레코드가 없거나, 새 약관에 동의하지 않았다 |
| 테스터가 설치를 못 함 | 그 기기 UDID가 프로파일에 없다. `ios sync_devices` 후 다시 빌드 |
<!-- <<< ios -->
