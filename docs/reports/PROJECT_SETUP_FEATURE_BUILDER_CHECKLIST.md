# project-setup, feature-builder 점검표

2026-12-13 기준. [x]는 지적한 상황에 맞춰 지침, 생성 템플릿 또는 실행 코드를 수정하고 대조한 항목이다. 실제 실행한 검사는 아래에 따로 기록했다.

## SDK 선택

- 신규 프로젝트는 실행 시점의 [Node.js LTS](https://nodejs.org/en/about/previous-releases)와 [JDK LTS](https://www.oracle.com/java/technologies/java-se-support-roadmap.html)를 조회한다. Android 빌드는 [run.sh --resolve-jdk](../../plugins/mobile/skills/android-bootstrap/assets/run.sh)로 결정한다.
- LTS 채널이 없는 Python, Rust, [Android SDK](https://developer.android.com/tools/sdkmanager), [Xcode](https://developer.apple.com/support/xcode/)는 해당 스택과 호환되는 최신 안정판을 쓴다. 배포 대상의 최소 지원 버전은 별도로 관리한다.
- 기존 프로젝트의 버전 고정과 사용자 지정을 유지한다. 조회 실패나 호환성 문제는 해당 단계에 기록하고 임의의 버전으로 대체하지 않는다.

## [project-setup](../../plugins/toolkit/skills/project-setup/SKILL.md)

- [x] P01 JS 작업이 있을 때만 Node와 패키지 매니저를 확인한다.
- [x] P02 Android 빌드, 테마, 생성기가 같은 JDK 선택을 사용한다.
- [x] P03 이미 완성된 앱도 누락된 생성기와 검사기를 복구한다.
- [x] P04 설정 파일 하나로 앱 완성을 판단하지 않는다. 소스, 진입점, 빌드 결과를 확인한다.
- [x] P05 전체 스테이징을 제거하고 기존 인덱스를 보존한다.
- [x] P06 환경 파일 없는 Compose 검증은 임시 디렉터리에서 한다. 원본 .env를 옮기지 않는다.
- [x] P07 .codex/skills가 실디렉터리면 비어 있는 이름에만 링크를 만든다.
- [x] P08 세 백엔드 모두 DB_PORT_HOST와 호스트용 DB_PORT를 맞춘다.
- [x] P09 FastAPI가 처음 설정을 읽기 전에 루트 환경 파일을 준비한다.
- [x] P10 실행 중인 Compose 서비스와 볼륨을 보존하고 이번에 시작한 서비스만 정리한다.
- [x] P11 이미 받은 승인을 범위와 함께 전달해 같은 승인을 반복하지 않는다.
- [x] P12 이미 확인한 값은 다시 묻지 않고 선택 사항은 짧게 확인한다.
- [x] P13 macOS 단독 프로젝트에도 디자인 레퍼런스를 받는다.
- [x] P14 실제 테마와 새 레퍼런스 비교는 플랫폼별 작업자가 맡는다.
- [x] P15 앱 준비, 통합 검증, 디자인 적용, 생성기 설치 순서를 맞추고 실패한 단계의 의존 작업만 보류한다.
- [x] P16 결과와 미검증 사유 위주로 보고하고 요청이 있을 때만 배포를 안내한다.

## [feature-builder](../../plugins/toolkit/skills/feature-builder/SKILL.md)와 [공유 지침](../../plugins/toolkit/skills/feature-builder/references)

- [x] F01 특정 모델 고정을 제거했다.
- [x] F02 작은 단일 작업은 직접 처리한다.
- [x] F03 의존성, 공유 자원, 위임 비용에 따라 병렬 범위를 정한다.
- [x] F04 작업 개수 대신 합의가 필요한 범위를 보고 스펙 작성을 권한다.
- [x] F05 막히는 결정만 묻고 상세 계획은 요청한 경우에만 작성한다.
- [x] F06 권한, 인증, 삭제, 외부 계약과 공개 범위를 자동으로 추정하지 않는다.
- [x] F07 선행 작업이 실패하면 의존 작업만 차단하고 독립 작업을 계속한다.
- [x] F08 대문자 템플릿 슬롯과 정상 JSX 이중 중괄호를 구분한다.
- [x] F09 스펙 구현과 아티팩트 재개에서도 같은 생성기 판정 기준을 쓴다.
- [x] F10 .claude와 .codex에서 스킬별로 유효한 경로를 찾아 CREATOR_DIR로 전달한다.
- [x] F11 FastAPI 실행, 검증과 Alembic 절차를 포함한다.
- [x] F12 미적용 마이그레이션의 내용과 대상을 적용 전에 검토한다.
- [x] F13 일회성 검증 데이터가 영구 시드에 남지 않게 한다.
- [x] F14 필요한 서비스만 다루고 전체 Gradle 데몬 중지를 제거했다.
- [x] F15 여러 플랫폼이 같은 문서를 바꾸면 변경안을 받아 한 번만 병합한다.
- [x] F16 변경이 없는 입력의 검증 근거를 재사용한다.
- [x] F17 근거가 있는 관례 변경만 GATE 4에서 반영하고 가정을 규칙으로 남기지 않는다.
- [x] F18 빈 표를 생략하고 구현 결과와 검증, 남은 문제만 보고한다.

## [백엔드](../../plugins/backend/skills)

- [x] B01 NestJS 기본 설정에서 사용하지 않는 hbs 감시를 뺐다.
- [x] B02 NestJS 마이그레이션 이름을 명령 실행 전에 검사한다.
- [x] B03 NestJS에서 대상 DB와 스키마의 소속을 확인한 뒤 미적용 마이그레이션을 검사한다.
- [x] B04 FastAPI의 drop_all 전에 테스트 DB 여부를 검사한다.
- [x] B05 asgi-lifespan은 필요한 테스트가 생길 때 추가한다.
- [x] B06 FastAPI 도메인 추가 후 exportContracts를 실행하고 결과를 검증한다.
- [x] B07 원격 DB에 Alembic upgrade head를 자동 실행하지 않는다.
- [x] B08 axum의 비대화형 실행에서 Rust를 임의로 설치하지 않는다.
- [x] B09 axum 인터페이스만 만든 경우 구현 상태를 구분해 보고한다.
- [x] B10 axum 검토 DB는 실행마다 고유한 이름으로 만들고 직접 만든 DB만 정리한다.
- [x] B11 특정 쿠폰 테이블에 의존하는 검증 쿼리를 제거했다.
- [x] B12 세 백엔드의 생성 AGENTS.md에서 프로젝트의 api-creator를 우선한다.
- [x] B13 세 인프라 문서에서 원본 환경 파일을 보존하고 마이그레이션 적용 주체를 맞췄다.

## [api-creator-bootstrap](../../plugins/backend/skills/api-creator-bootstrap)

- [x] C01 JS 모노레포 안의 Python API도 앱 루트 기준으로 판정한다.
- [x] C02 API와 웹의 동명 스크립트는 각 스킬 경로에서 직접 호출한다.
- [x] C03 승인 전 추적 중인 스냅샷을 수정하지 않는다.
- [x] C04 입력이 같은 정상 스냅샷을 재사용한다.
- [x] C05 심벌마다 소스 전체를 다시 훑는 처리를 줄였다.
- [x] C06 정상적인 참조 수 0건을 허용한다.
- [x] C07 유사 코드 한 건으로 공통 추출을 강제하지 않는다.
- [x] C08 계층마다 반복하던 TODO와 리팩터링 절차를 줄였다.
- [x] C09 ponytail 기록표를 제거했다.
- [x] C10 줄 수로 테스트 범위를 자르지 않는다.
- [x] C11 모든 테스트에 파괴적인 변이 검증을 요구하지 않는다.
- [x] C12 test-checker의 수정 범위를 테스트로 제한한다.
- [x] C13 계획과 보고 템플릿의 마이그레이션, 검증 명령 중복을 줄였다.
- [x] C14 상위 지시를 무시하도록 하는 문구를 제거했다.

## [fe-guide-bootstrap](../../plugins/backend/skills/fe-guide-bootstrap)

- [x] G01 Git 이력 검사는 실제로 변경 이력을 읽는 시점에 한다.
- [x] G02 비대화형 실행에서 기존 가이드를 임의로 덮어쓰지 않는다.
- [x] G03 같은 분에 생성한 가이드 파일이 충돌하지 않게 한다.

## [웹](../../plugins/frontend/skills)

- [x] W01 Next.js 빈 뼈대에서는 로그인 경로 리다이렉트와 검증을 생략한다.
- [x] W02 로그인 실패 시 skipAuthRetry로 불필요한 토큰 갱신을 막는다.
- [x] W03 웹이 DB 서비스에 직접 의존하지 않도록 했다.
- [x] W04 디자인 시스템에서 미완성 TODO를 찾되 이미 채운 내용을 보존한다.
- [x] W05 확장 토큰까지 코드와 디자인 문서의 일관성을 확인한다.
- [x] W06 디자인 적용 실패 시 폰트, 레이아웃, 자산, CSS와 문서를 함께 복구한다.
- [x] W07 프로젝트에서 사용 가능한 브라우저 도구를 따른다.
- [x] W08 화면 생성기 스냅샷에 프로젝트 상대 경로를 쓴다.
- [x] W09 standalone에서 저장소 밖의 packages/ui를 탐색하지 않는다.
- [x] W10 처음 80개 표본과 전체 컴포넌트 수를 구분한다.
- [x] W11 vitest.config.mts와 모노레포 루트 .env.example을 인식한다.
- [x] W12 화면마다 스케치를 의무화하지 않는다.
- [x] W13 변경 범위에 맞는 레이아웃과 동작을 검증한다.
- [x] W14 승인 전 스냅샷 수정, 요청 없는 커밋과 상위 지시 무시를 제거했다.
- [x] W15 렌더 검사 기록과 보고에서 쿠키 등 인증 정보를 가린다.
- [x] W16 component-checker는 변경을 모아서 검증한다.
- [x] W17 impeccable의 최신성 검사에서 소스 내용을 셸 명령으로 평가하지 않는다.
- [x] W18 impeccable은 현재 실행 환경에서 검사 스크립트 위치를 확인한다.

## [Android, iOS, macOS](../../plugins/mobile/skills)

- [x] M01 Android 빈 뼈대에서 Room과 테스트 결과 XML을 요구하지 않는다.
- [x] M02 Android standalone에서는 프로젝트 루트 .env를 앱별 환경 파일로 오인하지 않는다.
- [x] M03 연결된 실기기를 쓸 때 에뮬레이터 실행 파일을 요구하지 않는다.
- [x] M04 Android 재개 시 전체 프로젝트에 spotlessApply를 실행하지 않는다.
- [x] M05 iOS와 macOS bootstrap은 호출자가 이미 받은 승인을 재사용한다.
- [x] M06 iOS 대상 판정에서 macOS 앱을 제외한다.
- [x] M07 기존 앱의 실제 테마 경로를 확인해 사용한다.
- [x] M08 테마 파일이 없는 검증은 실패로 처리한다.
- [x] M09 테마 적용 후 변경 범위 밖의 코드를 재포맷하지 않는다.
- [x] M10 세 플랫폼 모두 승인 전 SNAPSHOT_OUT으로 임시 파일에만 기록한다.
- [x] M11 입력이 바뀌지 않은 빌드와 스냅샷 검증 결과를 재사용한다.
- [x] M12 변경의 영향을 받는 화면과 상태를 렌더링한다.
- [x] M13 iOS와 macOS 생성기의 중복 검증 명령을 한 곳에서 관리한다.
- [x] M14 iOS와 macOS 검사기는 최종 삭제 후에도 검증한다.

## [연결된 toolkit 스킬](../../plugins/toolkit/skills)

- [x] T01 spec-implementer가 백엔드별 프로젝트 명령을 확인해 실행한다.
- [x] T02 이번 실행에서 시작한 프로세스의 PID만 추적하고 종료한다.
- [x] T03 자원 충돌에 맞춰 병렬 범위를 정하고 Gradle 전체 종료를 제거했다.
- [x] T04 계획과 구현 위임 템플릿 모두 macOS를 구분한다.
- [x] T05 상세 계획에 스펙 파일 없이 채팅의 요구사항과 결정을 쓸 수 있다.
- [x] T06 artifact-build 재개 시 앱이 완성돼 있으면 누락된 생성기만 복구한다.
- [x] T07 artifact-build-ingest와 artifact-build-verify의 명세와 검증 경로에 macOS를 포함한다.
- [x] T08 coverage.py에서 미등록 선행 작업, 판정 참조 오류, 중복 작업과 실행 순서 오류를 검출한다.
- [x] T09 요구사항과 플랫폼 쌍별로 누락된 판정과 FAIL을 찾는다.
- [x] T10 Jira 쓰기 권한을 구현 승인과 구분하고 병렬 실행 전에 포트, DB, 기기 등 공유 자원을 분리한다.
- [x] T11 resolve_add_only.py는 잘못된 마커와 공백뿐인 기존 줄도 거부한다. 모든 입력을 확인한 뒤 줄바꿈을 보존해 쓴다.

## 평가 기준

- [x] E01 API 템플릿 검사의 특정 과거 커밋 의존성을 제거했다.
- [x] E02 설치 검사가 실제 Alembic 생성물과 일치하는지 확인했다.
- [x] E03 스케치, ponytail 기록, 검증 문구 반복 횟수를 요구하던 검사를 수정했다.
- [x] E04 기존 앱 복구, 일부 실패, 플랫폼 혼합을 포함한 [회귀 시나리오 6건](../../plugins/toolkit/skills/project-setup/evals/chain-cases.json)을 추가했다.

## 실행 결과

| 검사 | 결과 |
|---|---|
| 생성기별 evals/check-template.sh | API 56, 웹 179, Android 274, iOS 218, macOS 283건 통과. 웹은 --skip-browser 사용 |
| 임시 프로젝트에서 설치 감지와 원본 보존 | 백엔드 9, 웹 7, 네이티브 18개 상황에서 예상한 판정과 검증 전후 파일 일치 확인 |
| Node.js 버전 선택 | NestJS와 Next.js에 같은 조회 명령을 사용한다. 더 높은 비LTS 버전이 있는 경우와 조회 결과가 비어 있는 경우를 모의 입력으로 확인 |
| Android evals/check-toolchain.sh | LTS 조회 성공과 실패, Gradle JVM과 .java-version 및 바이트코드 대상이 다른 경우, 에뮬레이터 없는 실기기 분기를 모의 입력으로 확인 |
| design-freshness.sh | 원본 일치, 원본 변경, 문서에 셸 명령이 있는 경우를 임시 디렉터리에서 확인 |
| 정적 검사 | 스킬 메타데이터 30개, 변경한 셸과 JSON 문법, 체크리스트 번호 111개와 로컬 링크, git diff --check 통과 |
| theme-check.js --selftest, test_coverage.py, resolve_add_only.py --self-test | 모두 통과 |
| check-shared-refs.sh | feature-builder와 spec-implementer의 공통 문서 두 쌍 일치 |
| 스킬 선택 | 설명을 비교한 모의 분류 30건 일치. CLI에서 project-setup, feature-builder, nextjs-bootstrap, spec-implementer 호출 4건 확인 |
| 회귀 시나리오 | 격리한 모델 응답 6건을 기대 결과와 대조했다. 앱 생성과 배포는 실행하지 않았다 |

전체 앱 빌드, 실제 기기와 시뮬레이터, 브라우저 렌더링 자체 검사, 실제 DB 마이그레이션, Jira 쓰기와 원격 배포는 검증 범위에서 제외했다.
