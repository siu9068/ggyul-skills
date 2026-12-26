<div align="center">

# ggyul-skills

**반복되는 개발 작업을 Claude Code에 맡기는 스킬 마켓플레이스**

새 프로젝트 세팅부터 API, 화면, 테스트, 문서, 배포, 영상, 마케팅까지

[![Claude Code Plugin](https://img.shields.io/badge/Claude_Code-plugin_marketplace-D97757?style=flat-square)](https://docs.anthropic.com/en/docs/claude-code) [![Plugins](https://img.shields.io/badge/plugins-4-2ea44f?style=flat-square)](#플러그인) [![Skills](https://img.shields.io/badge/skills-88-0969da?style=flat-square)](#플러그인) [![Codex CLI](https://img.shields.io/badge/Codex_CLI-compatible-555?style=flat-square)](#codex-cli) [![License](https://img.shields.io/badge/license-PolyForm_Noncommercial-8250df?style=flat-square)](#라이선스)

[빠른 시작](#빠른-시작) · [플러그인](#플러그인) · [대표 흐름](#대표-흐름) · [레포 구조](#레포-구조) · [기여](#기여) · [라이선스](#라이선스)

</div>

---

## 빠른 시작

```bash
# 1. 마켓플레이스 등록 (최초 1회)
claude plugin marketplace add siu9068/ggyul-skills

# 2. 필요한 플러그인만 설치
claude plugin install toolkit@ggyul-skills --scope project

# 3. 레포가 바뀌면 반영
claude plugin update toolkit
```

설치 뒤에는 평소처럼 요청하면 됩니다. 맞는 스킬이 알아서 켜집니다.

```text
> 새 프로젝트 세팅해줘
> 쿠폰 발급 기능 붙여줘
> 프로젝트 온보딩 문서 HTML로 만들어줘
```

- 스킬은 `backend:nestjs-bootstrap`처럼 `플러그인:스킬` 이름으로 보입니다.
- 서로 호출하는 스킬은 같은 플러그인에 있어 함께 설치됩니다.
- `--scope project`는 그 프로젝트의 `.claude/settings.json`에만 기록합니다. 프로젝트마다 조합을 다르게 쓸 수 있습니다.

### Codex CLI

```bash
codex plugin marketplace add siu9068/ggyul-skills
codex plugin add backend@ggyul-skills
```

- 같은 `marketplace.json`을 읽고 같은 이름으로 스킬이 보입니다.
- 스킬을 생성하는 부트스트랩 스킬은 `codex`가 PATH에 있으면 `.codex/skills`를 `.claude/skills`로 링크해 한 벌로 양쪽을 맞춥니다.

## 플러그인

| 플러그인 | 이런 일을 합니다 | 스킬 |
|---|---|:---:|
| [`backend`](#backend) | NestJS, FastAPI, Rust axum 백엔드 스캐폴딩과 API 생성 | 11 |
| [`frontend`](#frontend) | Next.js 스캐폴딩, 화면 생성, 디자인시스템, 모션 | 9 |
| [`mobile`](#mobile) | Android, iOS, macOS 앱 스캐폴딩, 화면 생성, 스토어 배포 | 10 |
| [`toolkit`](#toolkit) | 스택 무관: 기획, 구현, 테스트, 문서, 영상, 마케팅 | 58 |

## 대표 흐름

질문 한 번으로 프로젝트를 세우고, 그 레포에 맞춘 생성 스킬로 기능을 붙입니다.

```mermaid
flowchart LR
    A["project-setup<br/>질문 한 번"] --> B["bootstrap<br/>nestjs, fastapi, axum,<br/>nextjs, android, ios, macos"]
    B --> C["creator-bootstrap<br/>레포 맞춤 생성 스킬"]
    C --> D["api-creator<br/>screen-creator"]
    E["feature-builder<br/>spec-implementer"] -->|백엔드| D
    E -->|화면| D
```

- `api-creator`, `screen-creator`는 이 레포가 아니라 각 프로젝트 안에 생성되는 스킬입니다. 그 레포의 계층, 인증, 테스트 방식을 따릅니다.
- `feature-builder`는 한 줄 요청을, `spec-implementer`는 스펙 문서의 작업 표를 받아 웨이브 단위로 병렬 구현합니다.

## backend

NestJS, FastAPI, axum마다 `bootstrap`, `domain-module`, `migration` 세 스킬이 한 세트입니다. 서로 직접 호출하므로 함께 씁니다.

<details>
<summary><b>스킬 목록</b> (11)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `nestjs-bootstrap` | NestJS, Fastify, TypeORM 백엔드 새로 만들기 | `nestjs 프로젝트 세팅해줘` |
| `nestjs-domain-module` | Admin, Client 도메인 모듈 추가 | `새 도메인 추가` |
| `nestjs-migration` | TypeORM 마이그레이션 생성과 파괴적 DDL 검토 | `마이그레이션 만들어` |
| `fastapi-bootstrap` | FastAPI, SQLAlchemy async, Alembic 백엔드 새로 만들기 | `fastapi 프로젝트 세팅해줘` |
| `fastapi-domain-module` | `app/domains/`에 도메인 패키지 추가 | `user 도메인 추가해줘` |
| `fastapi-migration` | Alembic 리비전 생성과 데이터 손실 검토 | `마이그레이션 만들어줘` |
| `axum-bootstrap` | axum, SeaORM, PostgreSQL 백엔드 새로 만들기 | `러스트 백엔드 새로 세팅해줘` |
| `axum-domain-module` | `src/domains/`에 도메인 추가, 라우터 등록 | `axum 프로젝트에 coupon 도메인 추가해줘` |
| `axum-migration` | SeaORM 마이그레이션 작성과 파괴적 DDL 검토 | `마이그레이션 롤백해줘` |
| `api-creator-bootstrap` | 레포 맞춤 `api-creator`, `test-checker` 스킬 생성 | `api-creator 세팅해줘` |
| `fe-guide-bootstrap` | 백엔드 diff로 FE 가이드를 뽑는 `fe-guide` 스킬 생성 | `프론트 가이드 뽑는 스킬 만들어줘` |

</details>

## frontend

Next.js 프로젝트를 만들고, 화면 생성 스킬과 디자인시스템, 모션을 붙입니다.

<details>
<summary><b>스킬 목록</b> (9)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `nextjs-bootstrap` | Next.js, Tailwind, shadcn 프론트 새로 만들기 | `프론트 초기 세팅해줘` |
| `screen-creator-bootstrap` | 레포 맞춤 `screen-creator`, `component-checker` 생성 | `화면 생성 스킬 이 레포에 맞게 만들어줘` |
| `design-system-import` | 레퍼런스를 측정해 shadcn 토큰과 문서로 변환 | `이 사이트처럼 만들어줘` |
| `impeccable` | UI 디자인 critique, audit, polish 등 | `/impeccable audit` |
| `motion-apply` | 모션 요청의 범위를 보고 아래 스킬로 연결 | `애니메이션 입혀줘` |
| `motion-tokens` | 모션 토큰과 reduced-motion 정책 설치 | `모션 토큰 세팅해줘` |
| `motion-screen` | 화면 하나에 맞는 모션을 골라 적용 | `이 화면에 애니메이션 입혀줘` |
| `motion-sweep` | 레포 전체 모션을 토큰과 공용 코드로 정리 | `앱 전반 모션 통일해줘` |
| `motion-audit` | 모션 문제 진단만, 코드는 고치지 않음 | `모션 감사해줘` |

</details>

- `impeccable`은 [pbakaus/impeccable](https://github.com/pbakaus/impeccable)을 들여온 것입니다(Apache-2.0).
- 엔진은 `engine/impeccable/install.sh`로 빌드하고, 보조 에이전트 4개는 `plugins/frontend/agents/`에 있습니다.

## mobile

Android(Kotlin, Compose), iOS(Swift, SwiftUI), macOS(SwiftUI) 네이티브 앱을 만들고 배포까지 붙입니다.

<details>
<summary><b>스킬 목록</b> (10)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `android-bootstrap` | Kotlin, Compose 앱 새로 만들기 | `안드로이드 앱 세팅해줘` |
| `ios-bootstrap` | Swift, SwiftUI, XcodeGen iOS 앱 새로 만들기 | `iOS 앱 세팅해줘` |
| `macos-bootstrap` | SwiftUI 맥 앱 새로 만들기 | `맥 앱 세팅해줘` |
| `android-screen-creator-bootstrap` | 레포 맞춤 `android-screen-creator` 생성 | `안드로이드 화면 생성 스킬 이 레포에 맞게 만들어줘` |
| `ios-screen-creator-bootstrap` | 레포 맞춤 `ios-screen-creator` 생성 | `iOS 화면 생성 스킬 이 레포에 맞게 만들어줘` |
| `macos-screen-creator-bootstrap` | 레포 맞춤 `macos-screen-creator` 생성 | `맥 앱 화면 생성 스킬 이 레포에 맞게 만들어줘` |
| `native-design-system-import` | 레퍼런스를 Compose 테마와 SwiftUI 토큰으로 변환 | `이 앱 스크린샷처럼 안드로이드 iOS 테마 맞춰줘` |
| `mobile-release` | Firebase, TestFlight, Play 내부 테스트 배포 구성 | `모바일 배포 세팅해줘` |
| `macos-release` | Mac App Store, Developer ID 공증 배포 구성 | `맥 앱 배포 세팅해줘` |
| `mobile-release-connect` | 배포 계정과 시크릿 연결을 대신 진행 | `배포 계정 연결해줘` |

</details>

- 앱 위치는 standalone 또는 모노레포의 `apps/mobile/android`, `apps/mobile/ios`, `apps/desktop/macos`입니다.
- `mobile-release`는 기존 Gradle, Xcode 앱에도 깔립니다. 레이아웃은 스스로 찾습니다.
- 배포 스킬은 계정 없이 먼저 깔고, 계정은 나중에 `mobile-release-connect`로 연결합니다.
- `mobile-release-connect`는 약관, 결제, 되돌릴 수 없는 결정 앞에서 멈춥니다.

## toolkit

스택과 상관없이 쓰는 스킬입니다. 용도별로 접어 두었습니다.

<details>
<summary><b>기획과 구현</b> (9)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `project-setup` | 질문 한 번으로 부트스트랩 체인 전체 실행 | `새 프로젝트 세팅해줘` |
| `feature-builder` | 한 줄 요청을 구체화해 바로 구현 | `쿠폰 발급 기능 붙여줘` |
| `spec-creator` | 인터뷰로 스펙 문서와 작업 표 작성 | `/toolkit:spec-creator` |
| `spec-review` | 기획서, PRD를 백엔드 관점으로 리뷰 | `기획 리뷰해줘` |
| `spec-implementer` | 스펙 작업 표를 웨이브 단위로 병렬 구현 | `T4부터 이어서 개발해줘` |
| `backlog-creator` | 기획 문서를 에픽, 유저스토리 파일로 분리 | `기획 문서로 에픽 스토리 나눠줘` |
| `jira-with-feature-builder` | Jira 스토리대로 구현하고 티켓 갱신 | `PROJ-123 스토리대로 개발해줘` |
| `jira-with-feature-builder-parallel` | Jira 스토리 여러 개를 worktree로 병렬 구현 | `에픽 PROJ-40 스토리 전부 병렬로 구현해줘` |
| `goal` | 모호한 작업을 검증 가능한 목표로 정의하고 실행 | `/goal` |

- `spec-creator`는 자동으로 켜지지 않습니다. 직접 호출합니다.
- `feature-builder`와 `spec-implementer`는 백엔드를 `api-creator`에, 화면을 각 플랫폼의 `screen-creator`에 맡깁니다.
- `project-setup`에서 `MOBILE`, `DESKTOP`을 고르면 앱 스캐폴딩과 화면 생성 스킬까지 같은 체인에서 깔립니다.
- 이미 세팅한 저장소에서 `project-setup`을 다시 실행하면 기존 앱은 두고 빠진 플랫폼만 추가합니다.

</details>

<details>
<summary><b>디자인 링크로 앱 만들기</b> (14)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `artifact-build` | 디자인 링크 하나로 앱을 완성까지 | `이 아티팩트 링크대로 앱 끝까지 만들어줘` |
| `artifact-build-ingest` | 디자인 소스의 모든 페이지를 스펙으로 추출 | `이 아티팩트 스펙으로 뽑아줘` |
| `artifact-build-verify` | 구현이 디자인을 충족하는지 요구사항별 판정 | `아티팩트대로 다 됐는지 검증해줘` |
| `artifact-sync` | 내려받은 캔버스를 새 세션에서 고치고 재게시 | `PRD 캔버스 이어서 고치자` |
| `artifact-sync-init` | 캔버스 URL을 레포에 연결 | `이 캔버스 레포에 연결해줘` |
| `artifact-sync-status` | 로컬 사본과 캔버스의 동기화 상태 진단 | `아티팩트 동기화 상태 봐줘` |
| `artifact-sync-pull` | 캔버스에서 바뀐 보드만 받기 | `캔버스 변경 내려받아줘` |
| `artifact-sync-push` | 로컬에서 고친 보드만 게시 | `로컬 수정 캔버스에 올려줘` |
| `artifact-sync-export` | 캔버스를 HTML zip, 페이지별 PDF로 받기 | `캔버스 PDF 다시 뽑아줘` |
| `change-history` | 결함 수정과 동작 변경을 레포의 docs/history/changes.md에 한 건씩 기록 | `방금 고친 거 결함 이력에 남겨줘` |
| `project-docs` | 개발 문서 26종과 CSV 밸리데이션 문서 17종을 전체 또는 일부 작성. `/project-docs update`로 변경 반영, `setup on`으로 자동 갱신, `version`으로 릴리스 보관 | `이 레포 프로젝트 문서 전부 만들어줘` |
| `project-docs-update` | 기능 개발, 수정, 버그 픽스 뒤 영향받는 프로젝트 문서만 갱신 | `방금 고친 거 문서에도 반영해줘` |
| `project-docs-setup` | 개발 완료 시 문서를 갱신하는 규칙을 CLAUDE.md 또는 AGENTS.md에 켜고 끔 | `문서 자동 갱신 켜줘` |
| `project-docs-version` | 릴리스 시점에 문서 세트를 v1으로 동결하고 v2부터 이어 기록 | `v1.1.0 기준으로 문서 버전 끊어줘` |

- 디자인 소스: Claude 아티팩트, Claude Design 캔버스, Claude Docs, Figma, Open Design
- `artifact-sync-*`는 Claude Design 캔버스 전용입니다.

</details>

<details>
<summary><b>테스트와 점검</b> (8)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `test-suite` | 13종 중 선택한 테스트를 계획, 작성, 실행하고 결과 보고서 작성 | `이 프로젝트에 단위와 통합 테스트만 붙여줘` |
| `test-suite-plan` | 선택한 레벨에서 검증할 기능과 흐름을 조사해 계획 작성 | `E2E 테스트 계획만 세워줘` |
| `test-suite-write` | 승인한 계획에 따라 프로젝트의 테스트 도구로 코드 작성 | `docs/tests/unit/plan.json대로 테스트 작성해줘` |
| `test-suite-run` | 기존 테스트 중 선택한 범위를 실행하고 실패 원인을 분류해 보고서 작성 | `기존 통합 테스트만 돌리고 보고서 써줘` |
| `test-generator` | 유닛, 통합 테스트와 목데이터 생성 | `테스트 작성해줘` |
| `e2e-generator` | 컨트롤러를 분석해 E2E 스토리 테스트 생성 | `E2E 테스트 만들어줘` |
| `convention-audit` | 컨벤션 파일 기준 위반 검사, 승인 후 수정 | `컨벤션 검사해줘` |
| `project-memory-init` | AGENTS.md, docs 구조, IMPACT_MAP, 훅 설치 | `프로젝트 기억 세팅해줘` |

`test-suite`는 종류를 지정하지 않으면 계획 전에 [13종 선택 메뉴](plugins/toolkit/skills/test-suite-plan/references/scope.md)를 보여줍니다.
번호, 종류 이름, 그룹을 함께 고를 수 있습니다. 예를 들어 `01, 02, 12`는 단위, API, 스모크 테스트를 실행합니다.

| 그룹 | 테스트 종류 |
|---|---|
| A | 01 단위 |
| B. 기능 | 02 API, 03 통합, 04 종단 간, 05 회귀, 06 인수 |
| C. 비기능 | 07 보안, 08 접근성, 09 호환성, 10 성능, 11 부하와 스트레스 |
| D. 배포와 운영 | 12 스모크, 13 롤백과 복구 |

프로젝트의 언어, 프레임워크, 기존 테스트 도구를 패키지별로 확인해 실행 방식을 정합니다.
결과는 브라우저에서 바로 여는 `report.html`과 `report.md`로 생성합니다.
전체 계획서, 실행 로그, 커버리지와 보고서는 `docs/tests/`에 모읍니다. 일부만 선택하면 `docs/tests/unit-api-smoke/`처럼 조합별로 나눕니다.
테스트 코드는 프로젝트의 기존 위치에 둡니다. 실행 조건이 갖춰지지 않은 종류는 보류 사유를 기록합니다.

</details>

<details>
<summary><b>문서와 시각화</b> (7)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `onboarding-atlas` | 레포 전체를 온보딩용 HTML 한 장으로 | `프로젝트 온보딩 문서 HTML로` |
| `infographic-doc` | 개념, 코드를 인포그래픽 HTML 문서로 | `HTML 학습 문서 만들어줘` |
| `excalidraw-diagram` | Excalidraw 다이어그램 파일 생성 | `다이어그램 그려줘` |
| `slide-creator` | 고정 디자인 위에 16:9 HTML 슬라이드 생성 | `발표 자료 만들어줘` |
| `docling-parse` | 문서를 표, 그림 속 숫자까지 Markdown으로 | `PDF를 마크다운으로` |
| `deslop` | 디스크에 있는 문서에서 AI 티 제거 | `AI 티 제거해줘` |
| `deslop-style` | 새로 쓰는 글을 AI 티 없이 작성 | `사람이 쓴 것처럼 써줘` |

</details>

<details>
<summary><b>영상</b> (12)</summary>

`video-studio`가 전체를 맡고, 단계마다 아래 워커를 부릅니다. 워커는 단독으로도 씁니다.

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `video-studio` | 프로젝트나 주제 영상을 끝까지 제작 | `프로젝트 소개 영상 만들어줘` |
| `video-studio-setup` | 영상 툴체인 설치와 업데이트 | `영상 툴 세팅해줘` |
| `video-studio-concept` | 리서치, 콘셉트 3안, 각도와 룩 결정 | `블랙홀 설명 영상 컨셉 3개 뽑아줘` |
| `video-studio-shotcraft` | 장면별 샷, 에너지 흐름, 단조로움 검사 | `스토리보드 장면마다 샷 붙여줘` |
| `video-studio-record` | 실행 중인 앱 사용 장면 녹화 | `회원가입 플로우 녹화본 떠줘` |
| `video-studio-narrate` | 내 목소리로 비트별 내레이션 합성 | `나레이션 만들어줘` |
| `video-studio-motion` | 표현 기법을 HyperFrames 장면으로 구현 | `잉크 번지는 제목` |
| `video-studio-blender` | Blender로 기기 목업, 3D 타이틀 렌더 | `노트북 목업 샷 렌더해줘` |
| `video-studio-3dscene` | three.js 주제 설명 3D 장면 | `태양계 궤도를 3D로 보여줘` |
| `video-studio-isometric` | 개념을 움직이는 아이소메트릭 기계로 | `캐시 키가 어떻게 동작하는지 기계로 보여줘` |
| `video-studio-stock` | 무료 스톡 영상, 사진 검색과 배치 | `아폴로 착륙 자료화면 필요해` |
| `video-studio-judge` | 렌더 결과 자동 검수, 장면별 점수 | `렌더 결과 자동으로 검수해줘` |

- 내레이션은 DeepInfra TTS를 씁니다. 키는 환경 변수로 넣습니다.

</details>

<details>
<summary><b>마케팅</b> (5)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `marketer` | SNS 캠페인 전체: 각도, 글, 영상 흐름, 검수 | `SNS 홍보 세트 만들어줘` |
| `marketer-angle` | 홍보 주제 각도 후보 선정 | `이번 주 SNS에 뭐 올리지` |
| `marketer-copy` | 채널별 홍보 글 작성 | `스레드에 올릴 글 써줘` |
| `marketer-video-flow` | 홍보 영상 비트 시트 설계 | `홍보 영상 구성 짜줘` |
| `marketer-review` | 게시 전 검수, PASS, FIX, BLOCK 판정 | `이 글 올려도 돼?` |

- 게시는 하지 않습니다. 검수 PASS가 아닌 글은 내놓지 않습니다.

</details>

<details>
<summary><b>그 밖</b> (3)</summary>

| 스킬 | 하는 일 | 예시 요청 |
|---|---|---|
| `skill-ops` | 스킬 생성, 수정의 단일 진입점 | `스킬 만들어줘` |
| `persona-generator` | 인터뷰로 전문가 페르소나 프롬프트 생성 | `페르소나 만들어줘` |
| `auto-commit-push` | 작업 브랜치, 한글 커밋 메시지, 푸시와 PR | `커밋해줘` |

- `skill-ops`는 스킬 하나를 만들거나 고치는 일을 이 레포 밖의 `anthropic-skills:skill-creator`에 넘깁니다. 오케스트레이터와 워커 세트는 직접 만듭니다.

</details>

## 레포 구조

```
ggyul-skills/
├── .claude-plugin/marketplace.json   # 플러그인 4개를 등록하는 유일한 매니페스트
├── plugins/
│   ├── backend/skills/
│   ├── frontend/skills/, agents/
│   ├── mobile/skills/
│   └── toolkit/skills/
│       └── <skill-name>/
│           ├── SKILL.md              # 필수
│           ├── references/           # 필요할 때
│           ├── scripts/              # 필요할 때
│           └── assets/               # 필요할 때
├── engine/impeccable/                # impeccable 엔진 소스
├── .githooks/, .github/workflows/    # 스킬 검사
├── README.md
└── CONTRIBUTING.md
```

- 플러그인별 `plugin.json`은 두지 않습니다. 메타데이터는 `marketplace.json`에 있고 `claude plugin validate .`로 검증합니다.
- 커밋 메시지와 문서는 한국어로 씁니다. 스킬 본문은 영어와 한국어가 섞여 있습니다.

## 기여

이슈와 PR을 환영합니다. 스킬 추가 방법과 커밋 훅은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다.

## 라이선스

[PolyForm Noncommercial 1.0.0](LICENSE). 개인, 학습, 연구, 비영리 용도로는 자유롭게 쓰고 고칠 수 있고, 상업적 용도는 허용하지 않습니다.

외부 프로젝트에서 가져온 impeccable, video-studio 일부 자료는 원래 라이선스를 따릅니다. 목록은 [NOTICE.md](NOTICE.md)에 있습니다.
