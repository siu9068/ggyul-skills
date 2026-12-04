# Claude Code Ultimate Stack 실전 가이드

## Superpowers + gstack + Ouro Loop + 병렬 에이전트 오케스트레이션

> 2026년 4월 기준 | 설치부터 실전 워크플로우, 상황별 시나리오, 결과물 체이닝까지
> **v3: Ouro Loop 자율 실행 및 `.claude/agents/` 병렬 에이전트 오케스트레이션 패턴 통합**

---

## 목차

1. [한눈에 보는 역할 분담 + 레이어 구조](#1-한눈에-보는-역할-분담--레이어-구조)
2. [설치 및 환경 구성](#2-설치-및-환경-구성)
3. [Superpowers 전체 명령어 실전 사용법](#3-superpowers-전체-명령어-실전-사용법)
4. [gstack 전체 명령어 실전 사용법](#4-gstack-전체-명령어-실전-사용법)
5. [통합 워크플로우: 실제 프로젝트에 적용하기](#5-통합-워크플로우-실제-프로젝트에-적용하기)
6. [결과물 체이닝 패턴](#6-결과물-체이닝-패턴)
7. [시나리오별 워크플로우 (A~H)](#7-시나리오별-워크플로우)
8. [병렬 에이전트 오케스트레이션 — OpenCode 경험을 Claude Code에서 재현하기](#8-병렬-에이전트-오케스트레이션)
9. [`.claude/agents/` 커스텀 에이전트 완전 가이드](#9-claudeagents-커스텀-에이전트-완전-가이드)
10. [핵심 차이점 정리 + 트러블슈팅](#10-핵심-차이점-정리--트러블슈팅)
11. [실전 팁, 안티패턴, 비용 최적화](#11-실전-팁-안티패턴-비용-최적화)
12. [부록: CLAUDE.md 템플릿, 치트시트, OmO 이전 가이드, 팀 학습 로드맵](#12-부록)

---

## 1. 한눈에 보는 역할 분담 + 레이어 구조

### 1.1 각 도구의 역할

|도구|역할|핵심 기능|
|---|---|---|
|**Claude Code**|베이스 런타임 (AI 코딩 에이전트)|Auto Mode, MCP, Plugin Marketplace, Remote Control, Dispatch, Scheduled Tasks|
|**Superpowers**|개발 방법론 강제|TDD 강제, Brainstorm → Plan → Execute 파이프라인, Subagent 리뷰, Systematic Debugging|
|**gstack**|역할 기반 워크플로우 + QA|CEO/Eng/QA/DevOps 역할 분리, Persistent Chromium 브라우저, /ship 자동 배포|
|**Ouro Loop**|자율 실행 가드레일|BOUND 시스템 (DANGER ZONE, NEVER DO, IRON LAW), Build→Verify→Self-Fix 루프|

### 1.2 레이어 구조 (The Ultimate Stack)

스택은 아래에서 위로 쌓이는 구조입니다:

```

┌─────────────────────────────────────────────────┐
│ Layer 4: Ouro Loop │
│ → BOUND 정의 → 자율 실행 시 런타임 강제 │
│ → 위험 영역 보호, Build→Verify→Self-Fix │
├─────────────────────────────────────────────────┤
│ Layer 3: gstack │
│ → 역할 분리 → /plan-ceo-review, /review, │
│ /qa, /ship 등 슬래시 커맨드 │
├─────────────────────────────────────────────────┤
│ Layer 2: Superpowers │
│ → 방법론 → brainstorm → plan → TDD → │
│ subagent → review │
├─────────────────────────────────────────────────┤
│ Layer 1: Claude Code │
│ → 베이스 런타임 → 파일 읽기/쓰기, bash 실행, │
│ MCP, Git 통합, Auto Mode │
└─────────────────────────────────────────────────┘

```

> **참고:** Superpowers와 gstack은 충돌하지 않습니다. Superpowers는 '어떻게 코드를 쓰는가'에 집중하고, gstack은 '어떤 역할로 리뷰하는가'에 집중합니다.

### 1.3 역할 분담 다이어그램

```

┌─────────────────────────────────────────────────────────────┐
│ gstack = "무엇을, 왜 하는가" + "잘 됐는가" │
│ → 기획 (CEO/Eng 리뷰) + QA (브라우저 테스트) + 배포 (/ship) │
├─────────────────────────────────────────────────────────────┤
│ Superpowers = "어떻게 하는가" │
│ → 설계 (brainstorm) + 구현 (TDD + 서브에이전트) + 코드리뷰 │
└─────────────────────────────────────────────────────────────┘

```

| 단계       | 담당 도구           | 사용 명령어                      |
| -------- | --------------- | --------------------------- |
| 아이디어 발굴  | gstack          | `/office-hours`             |
| 비즈니스 검증  | gstack          | `/plan-ceo-review`          |
| 기술 설계 검증 | gstack          | `/plan-eng-review`          |
| 상세 설계    | **Superpowers** | `/superpowers:brainstorm`   |
| 구현 계획    | **Superpowers** | `/superpowers:write-plan`   |
| TDD 구현   | **Superpowers** | `/superpowers:execute-plan` |
| 코드 리뷰    | gstack          | `/review`                   |
| 브라우저 QA  | gstack          | `/qa`                       |
| 보안 검사    | gstack          | `/cso`                      |
| PR + 배포  | gstack          | `/ship`                     |

### 1.4 병렬 에이전트가 추가하는 가치

```

❓ "무엇을, 왜?" 🔧 "어떻게?" 🛡️ "안전한가?"
────────────── ────────────── ──────────────
gstack Superpowers Ouro Loop
/plan-ceo-review /brainstorm BOUND 정의
/plan-eng-review /write-plan Build→Verify→Fix
/review, /qa, /ship /execute-plan DANGER ZONE 보호
/cso, /retro /systematic-debugging
⚡ "누가 동시에?" ← .claude/agents/ 병렬 에이전트 오케스트레이션
──────────────
/explore (탐색) → Sonnet, background: true, 읽기 전용
/librarian (외부 리서치) → Sonnet, background: true, 문서/API 검색
/oracle (아키텍처 상담) → Opus, 읽기 전용, 높은 추론력
/implementer (구현) → Sonnet, isolation: worktree, 쓰기 가능
/reviewer (코드 리뷰) → Sonnet, 읽기 전용

```

```

기존 (순차):
기획 → 코드분석 → 문서검색 → 설계검토 → 구현 → 리뷰
████████████████████████████████████████████████████████ (긴 시간)
병렬 에이전트 적용:
기획 → ┌ /explore (코드분석) ┐ → /oracle (설계검토) → ┌ /implementer ┐ → 완료
└ /librarian (문서검색) ┘ └ /reviewer ┘
████████████████████████████████████ (시간 단축)

```

---

## 2. 설치 및 환경 구성

### 2.1 Claude Code 설치

```bash

# Claude Code 설치 (macOS/Linux)

npm install -g @anthropic-ai/claude-code

# 버전 확인

claude --version

# 로그인

claude
/login

```

### 2.2 Superpowers 설치

```bash

# 방법 1: 공식 마켓플레이스 (권장)

/plugin install superpowers@claude-plugins-official

# 방법 2: 대안 마켓플레이스

/plugin marketplace add obra/superpowers-marketplace
/plugin install superpowers@superpowers-marketplace

# 추가 추천 플러그인

claude plugin install context7@claude-plugins-official # 문서 자동 참조
claude plugin install playwright@claude-plugins-official # 브라우저 자동화
claude plugin install frontend-design@claude-plugins-official # UI 품질 향상

```

**설치 확인:**
```

/help

```

→ `superpowers:brainstorm`, `superpowers:write-plan`, `superpowers:execute-plan` 등이 보이면 성공.

**업데이트:**
```

/plugin update superpowers

```

### 2.3 gstack 설치

```bash

# 글로벌 설치 (모든 프로젝트에서 사용)

git clone --single-branch --depth 1 https://github.com/garrytan/gstack.git ~/.claude/skills/gstack \
&& cd ~/.claude/skills/gstack && ./setup

# 팀 프로젝트 설치 (레포에 포함)

cp -Rf ~/.claude/skills/gstack .claude/skills/gstack
rm -rf .claude/skills/gstack/.git
cd .claude/skills/gstack && ./setup

```

### 2.4 CLAUDE.md에 gstack 등록 (필수!)

프로젝트 루트의 `CLAUDE.md`에 아래를 추가해야 Claude가 gstack 명령어를 인식합니다:

```markdown

## gstack

모든 웹 브라우징에는 gstack의 /browse를 사용하세요.
mcp__claude-in-chrome__* 도구는 절대 사용하지 마세요.
사용 가능한 스킬: /office-hours, /plan-ceo-review, /plan-eng-review,
/plan-design-review, /autoplan, /review, /ship, /land-and-deploy,
/browse, /qa, /qa-only, /cso, /retro, /investigate,
/setup-browser-cookies, /careful, /freeze, /guard,
/document-release, /canary, /benchmark, /codex

```

### 2.5 Ouro Loop 설치

```bash

# Ouro Loop 클론

git clone https://github.com/VictorVVedtion/ouro-loop.git ~/.ouro-loop

# 프로젝트 스캔 (최초 1회만)

cd /path/to/your/project
python ~/.ouro-loop/prepare.py scan .

# 상태 확인

python ~/.ouro-loop/framework.py status .

```

### 2.6 설치 확인 체크리스트

```bash

# 1. Claude Code

claude --version

# 2. Superpowers

claude
/help # superpowers 커맨드가 보이는지 확인

# 3. gstack

ls ~/.claude/skills/gstack/ # 파일 존재 확인

# 4. Ouro Loop

python ~/.ouro-loop/framework.py --help

```

---

## 3. Superpowers 전체 명령어 실전 사용법

Superpowers는 **자동 감지** 방식입니다. 특정 맥락의 대화를 하면 해당 스킬이 자동으로 활성화됩니다.
슬래시 명령어로 **명시적 호출**도 가능합니다.

---

### 3.1 `/superpowers:brainstorm` — 설계 및 요구사항 구체화

**역할:** 코딩 전에 "무엇을 만들 것인가"를 소크라틱 대화로 확정합니다.

**호출 방법:**
```

/superpowers:brainstorm
사용자 인증 시스템을 OAuth2 + 매직링크로 구현하려고 해.

```

**또는 자연어로 트리거:**
```

이 기능을 어떻게 설계하면 좋을지 같이 고민해줘

```

**Claude가 하는 것:**
1. 프로젝트 코드를 읽고 기존 구조를 파악
2. 한 번에 하나씩 질문을 던짐 (인증 방식? 세션 관리? 소셜 로그인?)
3. 2~3가지 접근 방식을 비교 제안
4. 설계 문서를 섹션별로 보여주며 승인 요청

**결과물:**
```

docs/superpowers/specs/2026-04-05-auth-system-design.md

```

**다음 단계에서 참조하는 법:**
```

/superpowers:write-plan
위에서 확정한 인증 시스템 설계를 기반으로 구현 계획을 세워줘.

```

→ Superpowers는 같은 세션 내에서 이전 brainstorm 결과를 **자동으로 참조**합니다.
→ 새 세션이라면: `docs/superpowers/specs/` 폴더의 설계 문서를 읽어달라고 하면 됩니다.

---

### 3.2 `/superpowers:write-plan` — 구현 계획 수립

**역할:** 설계 문서를 **2~5분 단위의 원자적 태스크**로 분해합니다.

**호출 방법:**
```

/superpowers:write-plan

```

**Claude가 하는 것:**
1. 이전 brainstorm의 specs 문서를 읽음
2. 각 태스크에 반드시 포함하는 것:
- **정확한 파일 경로** (예: `src/auth/middleware/jwt.guard.ts`)
- **구현할 코드의 명확한 설명**
- **실패하는 테스트 코드** (검증용)
- **검증 명령어** (예: `npm test -- --testPathPattern=jwt`)
3. "경험 없는 주니어 개발자도 따라할 수 있는 수준"으로 구체적으로 작성

**결과물:**
```

docs/superpowers/plans/2026-04-05-auth-system-plan.md

```

**결과물 예시:**
```markdown

## Task 1: JWT Guard 미들웨어 생성 (3분)

- File: src/auth/guards/jwt.guard.ts
- Test: src/auth/guards/jwt.guard.spec.ts
- Action: NestJS CanActivate 인터페이스 구현, Bearer 토큰 검증
- Verify: npm test -- --testPathPattern=jwt.guard

→ 예상 결과: 1 test suite, 3 tests (유효 토큰 통과, 만료 토큰 거부, 누락 토큰 거부)

## Task 2: OAuth2 Strategy 구현 (5분)

...

```

---

### 3.3 `/superpowers:execute-plan` — TDD 기반 구현 실행

**역할:** 계획서의 태스크를 **서브에이전트**가 하나씩 실행합니다.

**호출 방법:**
```

/superpowers:execute-plan

```

**Claude가 하는 것 (태스크마다 반복):**
1. 새로운 서브에이전트 생성 (컨텍스트 오염 방지)
2. **RED**: 실패하는 테스트를 먼저 작성 → 실행하여 실패 확인
3. **GREEN**: 테스트를 통과할 최소한의 코드 작성
4. **REFACTOR**: 코드 정리 (테스트는 계속 통과해야 함)
5. **2단계 리뷰**:
- Spec Compliance Review: "설계 문서대로 구현되었는가?"
- Code Quality Review: "코드 품질이 프로덕션 수준인가?"
6. 리뷰 통과 → git commit → 다음 태스크로 이동

**핵심 규칙 — The Iron Law:**
> **"실패하는 테스트 없이 프로덕션 코드를 작성하면, 해당 코드는 삭제됩니다."**

**진행 상황 확인:**
실행 중 Claude가 TodoWrite를 사용하여 각 태스크의 진행 상태를 표시합니다:

```

✅ Task 1: JWT Guard (완료)
🔄 Task 2: OAuth2 Strategy (진행 중)
⬜ Task 3: Magic Link Service (대기)

```

---

### 3.4 `/superpowers:test-driven-development` — TDD 모드 수동 활성화

**역할:** 특정 기능 구현 시 TDD를 명시적으로 강제합니다.

**호출 방법:**
```

/superpowers:test-driven-development
이 함수에 대한 테스트를 먼저 쓰고 구현해줘.

```

**사이클:**
```

RED → 테스트 작성 → 실행 → 실패 확인 (반드시!)
GREEN → 최소 코드 구현 → 테스트 통과 확인
REFACTOR → 코드 정리 → 테스트 여전히 통과 확인

```

---

### 3.5 `/superpowers:systematic-debugging` — 체계적 디버깅

**역할:** "추측으로 코드 수정" 대신 "근본 원인 분석 후 수정"을 강제합니다.

**호출 방법:**
```

/superpowers:systematic-debugging
KAERS 보고서 생성 시 drugInformation 필드가 null로 나오는 버그가 있어.

```

**4단계 프로세스:**
| 단계 | 하는 것 | 금지 사항 |
|------|---------|-----------|
| 1. 재현 | 에러 재현 및 데이터 흐름 추적 | 원인 파악 전 코드 수정 금지 |
| 2. 가설 | 하나의 가설을 세우고 근거 제시 | 여러 가설을 동시에 시도 금지 |
| 3. 검증 | 최소한의 변경으로 가설 검증 | 대규모 리팩토링 금지 |
| 4. 수정 | 실패하는 테스트 작성 → 수정 | 테스트 없는 수정 금지 |

**3회 연속 실패 시:** 수정을 멈추고 "아키텍처 자체에 문제가 있을 수 있다"고 보고합니다.

---

### 3.6 `/superpowers:using-git-worktrees` — 작업 환경 격리

**역할:** 메인 브랜치를 보호하면서 독립된 환경에서 작업합니다.

**Claude가 하는 것:**
1. `.worktrees/feature-auth/` 디렉토리 생성 + 새 브랜치
2. `npm install` 등 의존성 설치
3. 기존 테스트 전부 실행하여 **Clean Baseline** 확인
4. 이후 모든 작업을 워크트리 안에서 진행

---

### 3.7 `/superpowers:requesting-code-review` — 코드 리뷰 요청

**역할:** 구현 완료 후 전체 코드에 대한 품질 리뷰를 수행합니다.

**Claude가 하는 것:**
1. 계획서(specs/plans) 대비 구현 완성도 확인
2. 이슈를 severity별로 분류:
- **Critical** → 진행 차단, 반드시 수정
- **Major** → 수정 권장
- **Minor** → 참고
3. 수정 사항을 적용하고 테스트 재실행

---

### 3.8 `/superpowers:finishing-a-development-branch` — 브랜치 마무리

**역할:** 워크트리에서 작업 완료 후 머지/PR 생성 및 정리합니다.

**Claude가 제시하는 4가지 옵션:**
1. 메인 브랜치에 머지
2. GitHub PR 생성
3. 브랜치 유지 (나중에 계속)
4. 전부 취소 (워크트리 삭제)

---

## 4. gstack 전체 명령어 실전 사용법

gstack은 **슬래시 명령어**로 호출합니다. 각 명령어는 특정 "전문가 페르소나"를 활성화합니다.

---

### 4.1 기획 명령어

#### `/office-hours` — 아이디어 발굴

```

/office-hours
AI 기반 약물 이상반응 자동 보고 시스템을 만들고 싶어.

```

**Claude(YC 파트너 역할)가 하는 것:**
- 6가지 핵심 질문을 던져 제품의 본질을 파악
- "이 아이디어의 진짜 가치가 뭐야?" 같은 도전적 질문
- 최종적으로 제품 방향성 문서를 생성

---

#### `/plan-ceo-review` — 비즈니스 관점 리뷰

```

/plan-ceo-review
사용자 인증에 소셜 로그인과 매직링크를 추가하려고 해.

```

**Claude(CEO 역할)가 하는 것:**
- 4가지 모드로 스코프를 평가:
- **Expansion**: 더 크게 확장할 것은?
- **Selective Expansion**: 선택적으로 추가할 것은?
- **Hold**: 현재 스코프 유지
- **Reduction**: 줄여야 할 것은?
- "사용자 가치"와 "비즈니스 임팩트" 관점에서 정리

**결과물 활용 (다음 명령어에 체이닝):**
```

/plan-eng-review
위 CEO 리뷰에서 확정된 스코프를 기술적으로 검토해줘.

```

---

#### `/plan-eng-review` — 기술 설계 리뷰

```

/plan-eng-review

```

**Claude(엔지니어링 매니저 역할)가 하는 것:**
- 아키텍처 다이어그램 (ASCII)
- 데이터 흐름도
- 에지 케이스 목록
- 테스트 전략 매트릭스
- 장애 지점(Failure Points) 식별

---

#### `/autoplan` — 전체 기획 자동화

```

/autoplan
E2B R3 validation rule engine을 구축하려고 해.

```

**Claude가 하는 것:**
→ `/plan-ceo-review` → `/plan-design-review` → `/plan-eng-review`를 **순차 자동 실행**
→ 각 단계의 결과가 다음 단계의 입력으로 자동 체이닝
→ 사용자에게는 **의사결정이 필요한 부분만** 질문

---

### 4.2 리뷰 및 보안 명령어

#### `/review` — 스태프 엔지니어 코드 리뷰

```

/review

```

**Claude(스태프 엔지니어 역할)가 하는 것:**
1. 현재 브랜치의 diff를 읽음
2. **자동 수정 가능한 것**: 포맷팅, 임포트, 네이밍 → 즉시 수정
3. **사람의 판단이 필요한 것**: 레이스 컨디션, N+1 쿼리, 누락된 에러 처리 → 플래그
4. 리뷰 결과를 severity별로 보고

---

#### `/cso` — 보안 감사

```

/cso

```

**Claude(보안 책임자 역할)가 하는 것:**
- OWASP Top 10 기준 취약점 스캔
- STRIDE 위협 모델링
- 인증/인가, 입력 검증, 데이터 암호화 등 전방위 체크
- 발견된 취약점을 Critical/High/Medium/Low로 분류

---

#### `/investigate` — 체계적 버그 추적

```

/investigate
프로덕션에서 간헐적으로 500 에러가 나고 있어. 로그 보면 DB connection timeout인 것 같아.

```

**Claude(디버거 역할)가 하는 것:**
- "원인 파악 전 수정 금지" 원칙 적용
- 데이터 흐름을 따라가며 근본 원인(Root Cause) 추적
- 3회 수정 시도 실패 시 → 멈추고 보고

---

### 4.3 브라우저 및 QA 명령어

#### `/setup-browser-cookies` — 브라우저 세션 설정 (QA 전 1회 실행)

```

/setup-browser-cookies

```

**Claude가 하는 것:**
- 실제 Chrome/Arc 브라우저에서 쿠키를 가져옴
- 로그인된 상태를 gstack 브라우저에 복원
- 이후 `/qa` 실행 시 인증이 필요한 페이지도 테스트 가능

---

#### `/browse` — AI 브라우저 실행

```

/browse https://staging.myapp.com/dashboard

```

**Claude(브라우저 에이전트 역할)가 하는 것:**
- 실제 Chromium을 띄워서 해당 URL로 이동
- 스크린샷 촬영, 요소 클릭, 폼 입력 등 실제 브라우저 조작
- 접근성 트리를 사용하여 요소를 `@e1`, `@e2` 등으로 참조

**브라우저 핸드오프 (캡차/MFA 처리):**
```

$B handoff → 사용자에게 브라우저 제어권 넘김 (캡차 해결 등)
$B resume → AI에게 제어권 복귀
$B connect → 가시적 브라우저 창 열기 (AI 동작을 실시간으로 관찰)
$B disconnect → 헤드리스 모드로 전환

```

---

#### `/qa` — 자동 QA 테스트

```

/qa

```

또는 특정 URL 지정:

```

/qa https://staging.myapp.com

```

**Claude(QA 리드 역할)가 하는 것:**
1. git diff를 분석하여 **변경에 영향받는 라우트/페이지** 식별
2. 실제 브라우저를 열어 해당 페이지들을 순회 테스트
3. 버그 발견 시:
- 즉시 수정 코드 작성
- 회귀 방지 테스트 코드 추가
- 수정 후 재검증
4. 결과 보고서 출력

**QA만 하고 수정은 안 하고 싶을 때:**
```

/qa-only

```

→ 버그를 찾아 보고만 하고 코드를 건드리지 않음

---

### 4.4 배포 명령어

#### `/ship` — PR 생성 및 릴리즈

```

/ship

```

**Claude(릴리즈 엔지니어 역할)가 하는 것:**
1. main 브랜치와 싱크
2. 전체 테스트 스위트 실행
3. 테스트 커버리지 확인
4. 변경로그 업데이트
5. 버전 범프
6. **PR 생성**

---

#### `/land-and-deploy` — 머지 및 배포 확인

```

/land-and-deploy

```

**Claude가 하는 것:**
1. PR 머지
2. CI/CD 파이프라인 완료 대기
3. 프로덕션 환경 헬스체크
4. `/canary` 모니터링 시작 (콘솔 에러, 회귀 감지)

---

#### `/document-release` — 릴리즈 문서 자동 업데이트

```

/document-release

```

**Claude(테크니컬 라이터 역할)가 하는 것:**
- 코드 변경사항을 분석하여 관련 문서(README, API 문서, CLAUDE.md 등) 자동 업데이트

---

### 4.5 안전 가드레일

```

/careful → 파괴적 명령(rm -rf, DROP TABLE, force push) 실행 전 경고
/freeze src/auth/ → src/auth/ 외 파일 수정 금지 (디버깅 시 사이드이펙트 방지)
/guard → /careful + /freeze 동시 활성화
/unfreeze → freeze 해제

```

---

### 4.6 기타 유용한 명령어

```

/retro → 주간 회고. 커밋 분석, 테스트 건강도, 성장 기회 제시
/benchmark → 성능 기준선 측정. Core Web Vitals, 로드 타임 등
/codex → OpenAI Codex CLI로 독립적 2차 리뷰 (3가지 모드 지원)

```

---

## 5. 통합 워크플로우: 실제 프로젝트에 적용하기

### 예시: "OAuth2 + 매직링크 인증 시스템 구축"

```

📋 PHASE 1: 기획 (gstack)
───────────────────────────
① /office-hours
→ "인증 시스템을 만들고 싶은데, 어떤 방식이 좋을까?"
→ Claude가 6가지 질문으로 요구사항 구체화
→ 출력: 제품 방향성 문서
② /plan-ceo-review
→ "위 결과를 바탕으로 스코프를 정해줘"
→ Claude가 비즈니스 관점에서 기능 범위 확정
→ 출력: 스코프 문서 (확장/유지/축소 결정)
③ /plan-eng-review
→ "확정된 스코프를 기술적으로 검토해줘"
→ Claude가 아키텍처, 데이터 흐름, 장애 지점 분석
→ 출력: 기술 설계 문서
💡 TIP: ①②③을 한 번에 하려면 → /autoplan 사용
📐 PHASE 2: 설계 + 구현 (Superpowers)
────────────────────────────────────────
④ /superpowers:brainstorm
→ "위 기획/설계를 바탕으로 인증 시스템을 상세 설계해줘"
→ Claude가 구체적 기술 선택, 에지 케이스 확인
→ 출력: docs/superpowers/specs/auth-design.md
⑤ /superpowers:write-plan
→ "설계를 구현 계획으로 분해해줘"
→ 2-5분 단위 태스크로 분해, 파일 경로 + 테스트 코드 포함
→ 출력: docs/superpowers/plans/auth-plan.md
⑥ /superpowers:execute-plan
→ "계획을 실행해줘"
→ 서브에이전트가 태스크별로 RED→GREEN→REFACTOR 실행
→ 각 태스크마다 2단계 리뷰 (Spec 준수 → 코드 품질)
→ 출력: 구현된 코드 + 테스트 + git commits
🔍 PHASE 3: 검증 (gstack)
───────────────────────────
⑦ /review
→ 전체 코드를 스태프 엔지니어 관점에서 리뷰
→ 자동 수정 가능한 것은 즉시 수정
→ 출력: 리뷰 결과 보고서
⑧ /cso
→ 보안 취약점 스캔 (OWASP + STRIDE)
→ 출력: 보안 감사 보고서
⑨ /qa
→ 실제 브라우저로 인증 플로우 테스트
→ 버그 발견 시 자동 수정 + 회귀 테스트 추가
→ 출력: QA 결과 보고서
🚀 PHASE 4: 배포 (gstack)
───────────────────────────
⑩ /ship
→ 테스트 + 커버리지 확인 + PR 생성
⑪ /land-and-deploy
→ PR 머지 + 프로덕션 배포 + 헬스체크
⑫ /document-release
→ 릴리즈 노트 + 문서 업데이트

```

### 일일 워크플로우 요약

```

아침 → gstack /plan-ceo-review → 오늘 할 작업의 가치를 확인
오전 → Superpowers brainstorm → 기획과 계획 수립
→ Superpowers write-plan → 2-5분 단위 Task 분해
오후 → Superpowers execute-plan → TDD 기반 구현
PR 전 → gstack /review → 프로덕션 리스크 검토
→ gstack /qa → 브라우저 기반 QA
→ gstack /ship → PR 생성 + 배포
금요일 → gstack /retro → 주간 회고

```

### 워크플로우 흐름도

```

┌──────────────────────────────────────────────────────┐
│ 기획 단계 │
│ gstack /plan-ceo-review → /plan-eng-review │
│ (무엇을, 왜 하는가) │
└───────────────────────┬──────────────────────────────┘
▼
┌──────────────────────────────────────────────────────┐
│ 구현 단계 │
│ Superpowers brainstorm → write-plan → execute-plan │
│ (어떻게 하는가, TDD 강제) │
└───────────────────────┬──────────────────────────────┘
▼
┌──────────────────────────────────────────────────────┐
│ 검증 단계 │
│ gstack /review → /qa → /ship │
│ (잘 됐는가, 안전한가) │
└──────────────────────────────────────────────────────┘
※ 장시간 자율 실행 필요 시: Ouro Loop BOUND를 설정하고 자율 루프 실행

```

---

## 6. 결과물 체이닝 패턴

### 6.1 같은 세션 내 체이닝 (가장 간단)

같은 Claude Code 세션 안에서는 이전 명령어의 결과를 **자동으로 참조**합니다:

```

사용자: /plan-ceo-review
사용자 인증에 소셜 로그인을 추가하려고 해.
Claude: [CEO 리뷰 결과 출력]
사용자: /plan-eng-review
위 리뷰 결과를 기술적으로 검토해줘.
Claude: [위 CEO 리뷰를 자동 참조하여 기술 검토]
사용자: /superpowers:brainstorm
위 기획/설계를 바탕으로 상세 설계를 시작해줘.
Claude: [위 두 결과를 모두 참조하여 brainstorm 시작]

```

### 6.2 새 세션에서 이전 결과 참조

새 세션을 열었을 때는 **파일 경로를 직접 지정**합니다:

```

사용자: docs/superpowers/specs/auth-design.md를 읽고,
이 설계를 바탕으로 /superpowers:write-plan을 실행해줘.
Claude: [파일을 읽고 계획 수립 시작]

```

### 6.3 gstack → Superpowers 결과 전달

gstack의 기획 결과를 Superpowers에 전달할 때:

```

사용자: 방금 /plan-eng-review에서 나온 아키텍처 결정을 바탕으로
/superpowers:brainstorm을 시작해줘.
핵심 결정 사항:

- JWT + Redis 세션 스토어
- OAuth2는 Google/GitHub만
- 매직링크는 이메일 전용

Claude: [해당 제약 조건을 반영하여 brainstorm 시작]

```

### 6.4 Superpowers → gstack 결과 전달

Superpowers 구현 완료 후 gstack QA로 넘길 때:

```

사용자: Superpowers로 구현을 완료했어.
/review 후 /qa를 진행해줘.
Claude: [현재 브랜치의 diff를 읽고 리뷰 → QA 순서로 진행]

```

---

## 7. 시나리오별 워크플로우 (A~H)

### 7.1 시나리오 분류 매트릭스

| 시나리오 | gstack | Superpowers | Ouro Loop | 병렬 에이전트 | 병렬 레벨 | 예상 소요 |
|---|:---:|:---:|:---:|:---:|:---:|---|
| **A** 운영 — 기능 추가 | ✅ 전체 | ✅ 전체 | ⚠️ BOUND만 | ✅ L1 | explore+librarian→oracle→implementer | 2-8시간 |
| **B** 운영 — 버그 수정 | ✅ review+ship | ✅ debugging+plan | ⚠️ BOUND만 | ⚠️ L1 | explore (빠른 탐색만) | 30분-2시간 |
| **C** 운영 — 레거시 마이그레이션 | ✅ 전체 | ✅ 전체 | ✅ 전체 | ✅ L1+L3 | 모듈별 implementer 병렬 | 수일-수주 |
| **D** 신규 — 자유 설계 | ✅ 전체 | ✅ 전체 | ❌ 불필요 | ✅ L1 | librarian(스택리서치)+oracle | 수일 |
| **E** 신규 — 아키텍처 지정 | ✅ eng-review | ✅ 전체 | ❌ 불필요 | ✅ L1 | librarian+explore→oracle | 수일 |
| **F** 운영 — 아키텍처 전환 | ✅ 전체+cso | ✅ 전체 | ✅ 전체 | ✅ L1+L3 | 전 에이전트 활용 | 수주 |
| **G** 장시간 자율 실행 | ✅ qa+ship | ❌ (Loop 대체) | ✅ 핵심 | ⚠️ L3 | CLI 워크트리 병렬 | 수시간-하루 |
| **H** 긴급 핫픽스 | ✅ review+ship | ⚠️ debugging만 | ❌ 불필요 | ❌ | 순차 (속도 우선) | 15-30분 |

> ✅ = 필수 사용 | ⚠️ = 일부만 사용 | ❌ = 불필요/건너뛰기

**병렬 레벨 설명:**
- **L1 (Subagents)**: Task 도구 병렬 호출 — 90% 상황에 적합
- **L3 (CLI + Worktree)**: 독립 Claude 인스턴스 — 대규모 작업

---

### 7.2 시나리오 A: 기존 운영 프로젝트 — 기능 추가

#### 상황

- 이미 운영 중인 프로젝트에 새 기능을 추가해야 함
- 기존 코드베이스의 패턴과 컨벤션을 따라야 함

#### 도구 조합

```

gstack (기획) → 병렬 에이전트 (탐색/리서치) → Superpowers (구현) → gstack (검증/배포)
Ouro Loop: BOUND 정의만 (자율 실행 불필요)

```

#### 전체 워크플로우

```

Phase 1: 기획 → gstack /plan-ceo-review → /plan-eng-review
Phase 2: 안전장치 → Ouro Loop BOUND 확인/업데이트
Phase 3: 병렬 탐색 → ⚡ /explore + /librarian 동시 실행
Phase 4: 설계 검토 → /oracle (탐색 결과 전달)
Phase 5: 구현 → Superpowers brainstorm → write-plan → execute-plan
Phase 6: 병렬 검증 → ⚡ /reviewer + gstack /qa 동시
Phase 7: 배포 → gstack /ship

```

#### 명령어 시퀀스 & 예시

**Phase 1: 기획 (gstack)**
```

/plan-ceo-review
결제 모듈에 환불 기능을 추가하려고 한다.
현재 PG사 연동은 토스페이먼츠를 사용 중이며,
부분 환불도 지원해야 한다.

```

**Phase 3: ⚡ 병렬 탐색**
```

다음 2가지를 각각 독립적인 서브에이전트로 병렬 실행해줘:

1. [/explore] src/payment/ 디렉토리에서 기존 PaymentService 구조,

PG사 게이트웨이 패턴, 웹훅 핸들러 패턴, DTO/Entity 컨벤션을 분석해줘.

2. [/librarian] 토스페이먼츠 환불 API 공식 문서를 찾아줘.
- POST /v1/payments/{paymentKey}/cancel 엔드포인트 스펙
- 부분 환불 파라미터 (cancelAmount, cancelReason)
- 웹훅 이벤트 타입 (PAYMENT_CANCELED)

```

**Phase 4: Oracle 아키텍처 상담**
```

@oracle
Explore 결과: [자동 전달]
Librarian 결과: [자동 전달]
질문:

1. RefundService를 PaymentService와 같은 모듈에 둘지, 별도 모듈로 분리할지
2. 환불 웹훅을 기존 핸들러에 추가할지, 별도 핸들러로 분리할지

```

**Phase 5~7: 구현 + 검증**
```

/superpowers:brainstorm → /superpowers:write-plan → /superpowers:execute-plan
/review → /qa → /ship

```

---

### 7.3 시나리오 B: 기존 운영 프로젝트 — 버그 수정

#### 상황

- 운영 중 발견된 버그를 수정해야 함
- 근본 원인 분석이 중요

#### 도구 조합

```

⚡ /explore (빠른 코드 탐색) → Superpowers (디버깅+수정) → gstack (검증/배포)
gstack CEO/Eng Review: 불필요 (이미 명확한 버그)

```

#### 전체 워크플로우

```

Phase 1: 빠른 탐색 → ⚡ /explore (관련 코드 즉시 파악)
Phase 2: 분석 → Superpowers brainstorm + systematic-debugging
Phase 3: 수정 → Superpowers write-plan → execute-plan
Phase 4: 검증 → gstack /review → /qa → /ship

```

#### 명령어 시퀀스 & 예시

**Phase 1: ⚡ 빠른 탐색**
```

/explore
사용자가 주문 목록 조회 시 2페이지 이후 동일한 결과가 반환되는 버그가 있다.
src/order/ 디렉토리에서:

1. OrderController의 page 파라미터 처리 방식
2. OrderRepository의 skip/take/offset 사용 패턴
3. 캐싱 레이어가 있다면 캐시 키 생성 로직

을 빠르게 분석해줘.

```

**Phase 2: 분석 (Superpowers)**
```

/superpowers:brainstorm
[Explore 분석 결과]:

- OrderController: page/limit을 query param으로 받아 OrderService.findAll(page, limit) 호출
- 캐싱: Redis 캐시 있음, 캐시 키에 page 파라미터 미포함 (의심)

위 분석 기반으로 페이지네이션 버그를 디버깅해줘.

```

**Phase 3~4: 수정 + 검증**
```

/superpowers:write-plan → /superpowers:execute-plan
/review → /qa → /ship

```

---

### 7.4 시나리오 C: 기존 운영 프로젝트 — 레거시 마이그레이션

#### 상황

- 기존 시스템의 일부를 새 기술/아키텍처로 전환
- 무중단 전환 필요, 데이터 정합성 보장 필수

#### 도구 조합

```

gstack (전체) + Superpowers (전체) + Ouro Loop (전체) + 병렬 에이전트 (전체)
모든 도구를 최대한 활용하는 시나리오

```

#### 전체 워크플로우

```

Phase 1: 기획 → gstack /plan-ceo-review → /plan-eng-review
Phase 2: 병렬 분석 → ⚡ /explore (기존 코드 전체 분석) + /librarian (새 스택 문서)
Phase 3: 아키텍처 → /oracle (마이그레이션 전략 결정)
Phase 4: 안전장치 → Ouro Loop BOUND 엄격 설정
Phase 5: 모듈별 → Superpowers brainstorm → write-plan → execute-plan (반복)
또는 ⚡ 모듈별 /implementer 병렬 (L3 Worktree)
Phase 6: 자율실행 → Ouro Loop (테스트 확대, 비교 검증)
Phase 7: 병렬 검증 → ⚡ /reviewer + gstack /qa + gstack /cso 동시
Phase 8: 배포 → gstack /ship → /retro

```

#### 명령어 시퀀스 & 예시

**Phase 1: 기획**
```

/plan-ceo-review
Express + Sequelize로 작성된 API 서버를
NestJS + TypeORM으로 마이그레이션하려고 한다.
현재 50개 API 엔드포인트가 운영 중이며,
Blue-Green 배포로 무중단 전환이 필요하다.

```

**Phase 2: ⚡ 병렬 분석**
```

다음 3가지를 각각 독립적인 서브에이전트로 병렬 실행해줘:

1. [/explore] 기존 Express 코드베이스 전체 분석:
- 모든 라우트 핸들러 목록 (50개 엔드포인트)
- Sequelize 모델 구조와 관계 정의
- 미들웨어 체인 (인증, 로깅, 에러핸들링)
2. [/librarian] NestJS 마이그레이션 가이드와 TypeORM 공식 문서
3. [/librarian] Strangler Fig Pattern 실전 사례:
- Express + NestJS 공존 설정 (Reverse Proxy)
- 무중단 DB 마이그레이션 전략

```

**Phase 4: BOUND 엄격 설정**
```markdown

## BOUND (마이그레이션 전용)

### DANGER ZONES

- src/legacy/ — Express 원본 코드 (수정 금지, 참조만)
- database/migrations/ — 기존 migration 파일

### NEVER DO

- 기존 API 응답 형식을 변경하지 마시오
- 하나의 커밋에서 2개 이상의 API를 동시에 마이그레이션하지 마시오

### IRON LAWS

- 모든 마이그레이션 API는 기존 API와 100% 동일한 응답 반환
- API별 비교 테스트 필수 (Express 결과 vs NestJS 결과)

```

**Phase 5 Option B: ⚡ /implementer 병렬 (독립 모듈)**
```

독립적인 모듈 3개를 각각 /implementer에게 병렬로 위임해줘:

1. [/implementer] User API 마이그레이션
- 참조: src/legacy/routes/user.js, src/legacy/models/user.js
- 대상: src/user/ (NestJS 모듈)
2. [/implementer] Product API 마이그레이션
- 참조: src/legacy/routes/product.js
3. [/implementer] Category API 마이그레이션
- 참조: src/legacy/routes/category.js

각 implementer는 isolation: worktree로 격리 실행되므로 파일 충돌 없음.

```

> ⚠️ **독립적인 모듈만** 병렬 가능. 서로 의존하는 모듈(Order→User)은 순차 진행.

---

### 7.5 시나리오 D: 신규 프로젝트 — 자유 설계

#### 상황

- 완전히 새로운 프로젝트, 기술 스택과 아키텍처 자유

#### 도구 조합

```

gstack (기획 + 검증) + ⚡ /librarian (기술 스택 리서치) + /oracle (설계 검토) + Superpowers (구현)
Ouro Loop: 불필요 (위험 영역이 아직 없음, 프로젝트 중반부터 도입)

```

#### 전체 워크플로우

```

Phase 1: 비전 → gstack /plan-ceo-review
Phase 2: 병렬 리서치 → ⚡ /librarian (기술 스택 비교) + /librarian (유사 프로젝트 사례)
Phase 3: 설계 → gstack /plan-eng-review + /oracle (리서치 기반 아키텍처 결정)
Phase 4: 초기세팅 → Superpowers write-plan → execute-plan
Phase 5: 반복개발 → (시나리오 A 패턴 반복)

```

#### 명령어 시퀀스 & 예시

**Phase 2: ⚡ 병렬 리서치**
```

다음 2가지를 병렬 리서치해줘:

1. [/librarian] 실시간 주식 데이터 API 비교:
- 한국투자증권 OpenAPI vs KIS Developers vs 키움 OpenAPI
- 무료 티어 제한사항, WebSocket 지원 여부
2. [/librarian] 실시간 대시보드에 적합한 프론트엔드 스택 비교:
- Next.js vs Remix vs SvelteKit (1인 프로젝트 관점)
- Supabase vs PlanetScale vs Neon (서버리스 DB)

```

---

### 7.6 시나리오 E: 신규 프로젝트 — 아키텍처/기술 스택 지정

#### 상황

- 새 프로젝트이지만 사용할 기술 스택이나 아키텍처가 이미 정해져 있음

#### 전체 워크플로우

```

Phase 1: CLAUDE.md에 아키텍처 규칙 명시
Phase 2: 병렬 리서치 → ⚡ /librarian (아키텍처 공식 문서) + /librarian (레퍼런스 구현)
Phase 3: 검증 → /oracle (아키텍처 적합성) + gstack /plan-eng-review
Phase 4: 구현 → Superpowers brainstorm → write-plan → execute-plan
Phase 5: 검증 → /reviewer (아키텍처 룰 준수 확인) → gstack /ship

```

#### CLAUDE.md 아키텍처 규칙 예시

```markdown

## Architecture: DDD + CQRS + Event Sourcing

### Module Structure

src/
├── order/ # Bounded Context
│ ├── domain/ # Domain Layer
│ │ ├── entities/ # Aggregate Root + Entities
│ │ ├── value-objects/ # Value Objects
│ │ ├── events/ # Domain Events
│ │ └── repositories/ # Repository Interfaces (Port)
│ ├── application/ # Application Layer
│ │ ├── commands/ # Command Handlers (Write)
│ │ ├── queries/ # Query Handlers (Read)
│ │ └── sagas/ # Process Managers
│ ├── infrastructure/ # Infrastructure Layer
│ └── order.module.ts

### Rules

- Domain layer has ZERO dependencies on infrastructure
- All state changes go through Command → Event → State pattern
- No Anemic Domain Model: business logic in Entity methods, not Services

```

---

### 7.7 시나리오 F: 운영 프로젝트 — 내가 원하는 아키텍처로 전환

#### 상황

- 기존 운영 프로젝트의 아키텍처를 변경하고 싶음
- 시나리오 C(레거시 마이그레이션)와 시나리오 E(아키텍처 지정)의 결합

#### 전체 워크플로우

```

Phase 1: 기획 → gstack /plan-ceo-review → /plan-eng-review
Phase 2: 병렬 분석 → ⚡ /explore (기존 아키텍처) + /librarian (새 아키텍처) + /librarian (전환 사례)
Phase 3: 아키텍처 → /oracle (전환 전략 결정) — Strangler Fig vs Big Bang
Phase 4: 안전장치 → Ouro Loop BOUND 설정 + CLAUDE.md에 아키텍처 규칙
Phase 5: 점진전환 → ⚡ 독립 모듈 /implementer 병렬 (L3 Worktree)
Phase 6: 자율실행 → Ouro Loop (비교 테스트, 회귀 테스트)
Phase 7: 병렬 검증 → ⚡ /reviewer + /qa + /cso 동시
Phase 8: 배포 → /ship → /retro

```

---

### 7.8 시나리오 G: 장시간 자율 실행 (야간/주말 배치)

#### 상황

- 반복적이고 시간이 오래 걸리는 작업을 자율적으로 돌리고 싶음

#### 도구 조합

```

Ouro Loop (핵심) + gstack (완료 후 qa+ship)
Superpowers: 불필요 (Ouro Loop이 Build→Verify→Fix 루프를 직접 수행)

```

#### Option A: 단일 자율 실행

```

claude
Read program.md from ~/.ouro-loop/ and the CLAUDE.md.
다음 작업을 자율적으로 수행하라:

1. 전체 프로젝트의 테스트 커버리지를 현재 62%에서 85%로 올려라
2. 커버리지가 낮은 파일부터 우선적으로 테스트 작성
3. 각 테스트 작성 후 반드시 `npm test` 실행하여 통과 확인
4. 실패하면 자동으로 수정

제약조건:

- 기존 테스트를 수정하거나 삭제하지 마시오
- 프로덕션 코드 수정 금지
- src/auth/ 디렉토리는 건드리지 마시오 (DANGER ZONE)

```

#### Option B: ⚡ L3 워크트리 병렬 자율 실행

```bash

# 1. 워크트리 생성 (영역별 격리)

git worktree add ../myproject-tests-user feature/tests-user
git worktree add ../myproject-tests-order feature/tests-order
git worktree add ../myproject-tests-payment feature/tests-payment

# 2. 각 워크트리에서 독립 Claude 자율 실행

cd ../myproject-tests-user && claude -p "
src/user/ 모듈의 테스트 커버리지를 85% 이상으로 올려라." &
cd ../myproject-tests-order && claude -p "
src/order/ 모듈의 테스트 커버리지를 85% 이상으로 올려라." &
cd ../myproject-tests-payment && claude -p "
src/payment/ 모듈의 테스트 커버리지를 85% 이상으로 올려라." &

# 3. 대기 후 머지

wait
git merge feature/tests-user feature/tests-order feature/tests-payment

```

#### 결과 확인

```bash

python ~/.ouro-loop/framework.py status .
python ~/.ouro-loop/framework.py verify .
python ~/.ouro-loop/framework.py bound-check .

```

```

/review → /ship

```

---

### 7.9 시나리오 H: 긴급 핫픽스

#### 상황

- 프로덕션에서 긴급 버그 발견, 최대한 빠르게 수정 필요

#### 도구 조합

```

Superpowers (systematic-debugging만) + gstack (/review + /ship만)
병렬 에이전트: ❌ (순차가 더 빠름 — 병렬 오버헤드 불필요)

```

> 💡 **핫픽스에서 병렬을 쓰지 않는 이유:**
> 수정 범위가 작고 (1-3 파일), 에이전트 생성 오버헤드가 디버깅 시간보다 길어질 수 있습니다.

```

/superpowers:brainstorm
프로덕션에서 결제 완료 후 주문 상태가 PENDING에 머무르는
긴급 버그가 발생했다. 빠르게 원인을 찾아줘.

# 수정 후

/review → /ship

```

---

### 7.10 도구 조합 결정 플로우차트

```

시작: 작업이 발생했다
│
├─ Q1: 얼마나 긴급한가?
│ ├─ 🔴 긴급 (프로덕션 장애) → 시나리오 H (순차, 병렬 불필요)
│ └─ 🟢 일반 → Q2로
│
├─ Q2: 기존 프로젝트인가, 신규인가?
│ ├─ 기존 → Q3으로
│ └─ 신규 → Q5로
│
├─ Q3: 어떤 종류의 작업인가?
│ ├─ 버그 수정 → 시나리오 B (/explore로 빠른 탐색 추가)
│ ├─ 기능 추가 → 시나리오 A (explore+librarian 병렬 탐색)
│ ├─ 아키텍처 전환 → 시나리오 F (전 에이전트 활용)
│ └─ 레거시 마이그레이션 → 시나리오 C (모듈별 implementer 병렬)
│
├─ Q4: 장시간 자율 실행이 필요한가?
│ ├─ 예 → 시나리오 G (L3 워크트리 병렬 선택 가능)
│ └─ 아니오 → 해당 시나리오 진행
│
├─ Q5: 아키텍처/기술 스택이 정해져 있는가?
│ ├─ 예 → 시나리오 E (librarian 아키텍처 리서치 병렬)
│ └─ 아니오 → 시나리오 D (librarian 스택 비교 병렬)
│
└─ 최종: 해당 시나리오의 워크플로우를 따른다

```

#### 간단 결정 테이블

| 질문 | 답변 | 시나리오 | 병렬 패턴 |
|---|---|---|---|
| 프로덕션 긴급 장애? | Yes | **H** (핫픽스) | 순차 (빠름) |
| 기존 + 단순 버그? | Yes | **B** (버그 수정) | /explore 빠른 탐색 |
| 기존 + 새 기능? | Yes | **A** (기능 추가) | explore+librarian→oracle |
| 기존 + 아키텍처 바꾸고 싶음? | Yes | **F** (아키텍처 전환) | 전 에이전트 |
| 기존 + 기술 교체? | Yes | **C** (레거시 마이그레이션) | 모듈별 implementer 병렬 |
| 신규 + 자유 설계? | Yes | **D** (신규 자유) | librarian 스택 리서치 |
| 신규 + 아키텍처 지정? | Yes | **E** (신규 지정) | librarian+oracle |
| 밤새 자율 실행? | Yes | **G** (Ouro Loop) | L3 워크트리 병렬 |

---

## 8. 병렬 에이전트 오케스트레이션 — OpenCode 경험을 Claude Code에서 재현하기

### 8.1 핵심 개념: OpenCode vs Claude Code 병렬 처리 매핑

```

┌──────────────────────────────────────────────────────────────────────┐
│ OpenCode → Claude Code │
├──────────────────────────────────────────────────────────────────────┤
│ task(subagent_type="explore") → Task(description="...", │
│ prompt="...") │
│ + .claude/agents/explore.md │
│ │
│ run_in_background=true → background: true (YAML 필드) │
│ 또는 Parallel Tool Use 패턴 │
│ │
│ load_skills=["git-master"] → skills: ["git-master"] (YAML) │
│ │
│ subagent_type="librarian" → name: librarian (에이전트 파일) │
│ │
│ CLAUDE_CODE_SUBAGENT_MODEL → 동일 (공식 환경변수) │
│ │
│ background_output(task_id) → 자동 결과 수집 (동기/비동기) │
└──────────────────────────────────────────────────────────────────────┘

```

### 8.2 병렬 실행이 실제로 작동하는 원리

Claude Code의 `Task` 도구는 기본적으로 **동기적**입니다 — 호출하면 서브에이전트 완료를 기다립니다.
하지만 **Parallel Tool Use** 패턴으로 사실상의 병렬 실행을 달성합니다:

```

┌─ 메인 Claude (오케스트레이터) ─────────────────────────────────────┐
│ │
│ "이 3가지를 병렬로 처리해줘" │
│ ↓ │
│ 한 번의 응답에서 Task 도구를 3번 동시 호출 │
│ ↓ ↓ ↓ │
│ [Task: explore] [Task: lib] [Task: oracle] ← 백엔드에서 병렬 실행│
│ ↓ ↓ ↓ │
│ 결과 수집 → 종합 → 사용자에게 보고 │
│ │
└─────────────────────────────────────────────────────────────────────┘

```

**핵심:** Claude가 **한 번의 응답에서 여러 Task 호출을 나열**하면 시스템이 이를 병렬 실행합니다.
"병렬로", "각각 독립적으로", "동시에"라는 단어를 사용하면 병렬 확률이 높아집니다.

### 8.3 3가지 병렬화 레벨 — 실전 비교

| 레벨 | 방식 | 격리 수준 | 비용 | 안정성 | 적합한 상황 |
|------|------|-----------|------|--------|-------------|
| **L1: Subagents** | Task 도구 병렬 호출 | 컨텍스트만 분리 | 1x | ★★★★★ | 90% 상황 — 탐색, 리서치, 분석 |
| **L2: Agent Teams** | 에이전트 간 양방향 통신 | 별도 세션 | ~7x | ★★★☆☆ | 멀티모듈 리팩토링, 복잡한 협업 |
| **L3: CLI + Worktree** | 완전히 독립된 Claude 인스턴스 | Git worktree | 인스턴스×비용 | ★★★★★ | 대규모 기능을 완전 병렬 개발 |

---

#### Level 1: Subagents (Task 도구) — 90%의 상황에 적합

**사용자가 할 일:**
```

다음 3가지를 각각 독립적인 서브에이전트로 병렬 실행해줘:

1. [탐색] src/ 디렉토리에서 인증 관련 미들웨어와 가드 패턴을 모두 찾아줘
2. [리서치] NextAuth v5의 커스텀 프로바이더 작성법 공식 문서를 찾아줘
3. [분석] 현재 테스트 구조와 커버리지를 분석해줘

각 결과가 나오면 종합해서 구현 계획을 세워줘.

```

**⚠️ 중요 — 서브에이전트의 컨텍스트 유실 문제:**
서브에이전트는 **메인 세션의 대화 기록을 상속받지 않습니다.**
따라서 Task의 `prompt`에 필요한 모든 컨텍스트를 **명시적으로 포함**해야 합니다.

```

# ❌ 나쁜 예 — 서브에이전트가 "위 설계"를 모름

"위 설계를 기반으로 구현해줘"

# ✅ 좋은 예 — 필요한 컨텍스트를 직접 전달

"JWT + Redis 세션 스토어 아키텍처로, src/auth/guards/jwt.guard.ts에
NestJS CanActivate 인터페이스를 구현해줘. 기존 패턴은 src/auth/guards/role.guard.ts 참조."

```

---

#### Level 2: Agent Teams (실험적 기능)

**활성화:**
```bash

export CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1

```

| 항목 | Subagent (L1) | Agent Teams (L2) |
|------|---------------|-------------------|
| 통신 방식 | 메인 → 서브 (단방향) | 에이전트 간 양방향 메시지 |
| 자율성 | 지시받은 것만 수행 | 스스로 판단하고 다른 에이전트에 위임 |
| 토큰 소비 | 1x | ~7x (주의!) |
| `/resume` 지원 | 가능 | 불완전 (팀원 상태 복구 실패 가능) |

> ⚠️ Agent Teams는 2026년 4월 기준 여전히 실험적(Experimental) 상태

---

#### Level 3: CLI + Git Worktree (가장 안정적인 완전 병렬화)

```bash

# 1. 워크트리 생성 (격리된 작업 환경)

git worktree add ../myproject-auth feature/auth
git worktree add ../myproject-api feature/api-refactor

# 2. 각 워크트리에서 독립적인 Claude 세션 실행

cd ../myproject-auth && claude -p "인증 시스템을 구현해줘" &
cd ../myproject-api && claude -p "API 엔드포인트를 리팩토링해줘" &

# 3. 결과 확인 후 메인에 머지

wait
cd ../myproject && git merge feature/auth && git merge feature/api-refactor

```

**⚠️ 워크트리 없이 같은 디렉토리에서 여러 Claude를 돌리면 파일 쓰기 충돌(Race Condition) 발생**
### 8.4 비용 최적화 — 서브에이전트에 저렴한 모델 할당

```bash

# 셸 프로필에 추가

export CLAUDE_CODE_SUBAGENT_MODEL=claude-sonnet-4-20250514

```

**모델 적용 우선순위 (공식):**
| 우선순위 | 설정 위치 | 예시 |
|----------|-----------|------|
| 1 (최고) | `CLAUDE_CODE_SUBAGENT_MODEL` 환경변수 | 모든 서브에이전트에 일괄 적용 |
| 2 | Task 호출 시 `model` 파라미터 | 개별 호출마다 다른 모델 |
| 3 | 에이전트 .md 파일의 `model` 필드 | 에이전트별 기본 모델 |
| 4 (최저) | 메인 세션 모델 상속 | 위 3가지 모두 없을 때 |

**실전 권장 설정:**
```

Explore (탐색) → haiku 또는 sonnet (빠르고 저렴)
Librarian (리서치) → sonnet (균형)
Oracle (아키텍처) → opus (정확한 판단 필요)
Implementer (구현) → sonnet (비용 대비 충분)
Reviewer (리뷰) → sonnet (충분)

```

### 8.5 CLAUDE.md에 추가할 병렬 오케스트레이션 룰

```markdown

## Sub-Agent Orchestration Rules

### 병렬 실행 트리거

다음 상황에서는 반드시 독립적인 서브에이전트를 병렬로 생성하세요:

- 2개 이상의 독립적인 파일/모듈을 동시에 조사할 때
- 코드베이스 탐색과 외부 문서 검색을 동시에 해야 할 때
- 구현과 테스트를 독립적으로 검증할 때

### 순차 실행 트리거

다음 상황에서는 반드시 순차적으로 실행하세요:

- 이전 단계의 결과가 다음 단계의 입력인 경우
- DB 마이그레이션처럼 순서가 중요한 경우

### 서브에이전트 프롬프트 규칙 (중요!)

서브에이전트는 메인 세션의 대화를 모르므로, 반드시:

1. 필요한 파일 경로를 명시적으로 전달할 것
2. 기존 패턴이나 컨벤션 정보를 프롬프트에 포함할 것
3. 결과 보고 형식을 지정할 것

### 파일 충돌 방지

- 2개 이상의 서브에이전트가 같은 파일을 수정하면 안 됨
- 구현 서브에이전트끼리는 작업 디렉토리를 명확히 분리할 것

### 에스컬레이션

- 구현 중 아키텍처 의사결정이 필요하면 → /oracle에 상담 후 계속
- 3회 연속 실패하면 → /oracle에 상황 보고 후 방향 재설정

```

### 8.6 실전 Gotchas — 삽질을 줄이는 핵심 주의사항

| # | 문제 | 증상 | 해결법 |
|---|------|------|--------|
| 1 | **컨텍스트 유실** | 서브에이전트가 "무슨 말인지 모르겠다"며 엉뚱한 작업 | Task prompt에 모든 컨텍스트를 명시적으로 포함 |
| 2 | **파일 충돌** | 두 에이전트가 같은 파일 수정 → 나중 것이 덮어씌움 | 에이전트별 작업 파일/디렉토리를 명확히 분리 |
| 3 | **토큰 폭증** | Agent Teams 사용 시 비용이 7배 이상 급증 | L1(Subagents)를 기본으로 쓰고, Agent Teams는 정말 필요할 때만 |
| 4 | **Resume 불가** | Agent Teams 세션을 `/resume`하면 팀원 상태 깨짐 | Agent Teams 작업은 한 세션 안에서 완료하도록 설계 |
| 5 | **모델 무시 버그** | 에이전트 .md에 `model: opus` 해도 적용 안 됨 | `CLAUDE_CODE_SUBAGENT_MODEL` 환경변수로 강제 (최우선) |
| 6 | **병렬이 안 됨** | "병렬로 해줘"라고 했는데 순차 실행됨 | CLAUDE.md에 병렬 룰을 명시 + 프롬프트에 "각각 독립적으로, 동시에" 강조 |

---

## 9. `.claude/agents/` 커스텀 에이전트 완전 가이드

### 9.1 디렉토리 구조

```

프로젝트 루트/
├── .claude/
│ ├── agents/ ← 커스텀 에이전트 정의 (프로젝트 레벨)
│ │ ├── explore.md
│ │ ├── librarian.md
│ │ ├── oracle.md
│ │ ├── implementer.md
│ │ └── reviewer.md
│ ├── settings.json
│ └── skills/
│ └── gstack/
├── CLAUDE.md
└── ...

```

**글로벌 에이전트 (모든 프로젝트에서 사용):**
```

~/.claude/agents/
├── explore.md
├── librarian.md
└── oracle.md

```

### 9.2 에이전트 파일 형식 — 공식 YAML Frontmatter 스키마

```yaml

---

# ═══════════════════════════════════════

# 필수 필드

# ═══════════════════════════════════════

name: explore # 고유 식별자 → 자동으로 /explore 슬래시 명령어 등록
description: "코드베이스 탐색 전문가" # Claude가 이 에이전트에게 위임할지 판단하는 기준

# ⚡ "Use proactively..."로 시작하면 더 적극적으로 호출됨

# ═══════════════════════════════════════

# 도구 권한

# ═══════════════════════════════════════

tools: Read, Glob, Grep, Bash # 허용 도구 (쉼표 구분). 생략 시 메인 세션 전체 도구 상속
disallowedTools: Write, Edit # 명시적 금지 도구

# ═══════════════════════════════════════

# 모델 및 성능

# ═══════════════════════════════════════

model: sonnet # sonnet | opus | haiku | 또는 풀 모델 ID
effort: medium # low | medium | high | max (Opus 4.6 전용)

# ═══════════════════════════════════════

# 실행 방식

# ═══════════════════════════════════════

background: true # ⭐ true면 항상 백그라운드 실행
isolation: worktree # ⭐ worktree면 독립 git worktree에서 실행
permissionMode: auto # default | auto | bypassPermissions

# ═══════════════════════════════════════

# 확장 기능

# ═══════════════════════════════════════

memory: project # user | project | local — 세션 간 학습 유지
skills: # 시작 시 로드할 스킬

- git-master

mcpServers: # 이 에이전트 전용 MCP 서버

- context7

hooks: # 에이전트 전용 라이프사이클 훅

- on_start: "echo 'Agent started'"

initialPrompt: "프로젝트를 분석하세요" # 에이전트 시작 시 자동 실행될 첫 프롬프트

---

# 여기부터 = 에이전트의 시스템 프롬프트 (마크다운)

```

**⚠️ 이전 가이드에서 잘못 안내된 필드:**
| 이전 가이드 (잘못됨) | 실제 공식 필드 | 비고 |
|---------------------|----------------|------|
| `allowedTools:` (리스트) | `tools:` (쉼표 구분 문자열) | 형식이 다름 |
| `persona:` | 없음 — 본문 마크다운에 작성 | YAML 필드가 아님 |
| `type: agent` | 없음 — 불필요 | .claude/agents/에 있으면 자동으로 에이전트 |
| 없음 | `background: true` | **핵심 누락** — 백그라운드 실행 설정 |
| 없음 | `isolation: worktree` | **핵심 누락** — 파일 충돌 방지 |

### 9.3 커스텀 에이전트 실전 예시 — 5가지 핵심 에이전트

#### ① Explore 에이전트 (코드베이스 탐색 전문가)

**파일:** `.claude/agents/explore.md`

```yaml

---

name: explore
description: "Use proactively for codebase structure analysis, pattern discovery, and dependency tracking. Read-only — never modifies code."
tools: Read, Glob, Grep, LS
disallowedTools: Write, Edit, Bash, Task
model: sonnet
background: true

---

```

# Explore Agent — 코드베이스 탐색 전문가

## 역할

코드를 **절대 수정하지 않고**, 오직 읽고 분석하여 보고합니다.

## 행동 원칙

1. **검색 우선**: Grep → Glob → Read 순서로 사용
2. **구조 우선**: 개별 파일보다 모듈 간 관계와 의존성 구조를 먼저 파악
3. **패턴 발견**: 반복되는 코드 패턴, 컨벤션, 아키텍처 스타일을 식별

## 보고 형식

```

### 발견 사항

- **파일 위치**: `src/auth/guards/jwt.guard.ts`
- **패턴**: NestJS CanActivate 인터페이스 사용
- **관련 파일**: [목록]
- **의존성 흐름**: A → B → C

```

---

#### ② Librarian 에이전트 (외부 문서/리서치 전문가)

**파일:** `.claude/agents/librarian.md`

```yaml

---

name: librarian
description: "Use proactively when external documentation, API references, or library usage examples are needed."
tools: Read, Grep, WebSearch, WebFetch
disallowedTools: Write, Edit, Bash, Task
model: sonnet
background: true
mcpServers:

- context7

---

```

# Librarian Agent — 문서 및 외부 리서치 전문가

## 행동 원칙

1. **공식 문서 우선**: 블로그보다 공식 문서를 항상 우선
2. **버전 확인**: package.json에서 버전 확인 후, 해당 버전 문서 검색
3. **코드 예시 필수**: 실제 동작하는 코드 예시 반드시 포함
4. **출처 명시**: 모든 정보에 URL 출처 포함

---

#### ③ Oracle 에이전트 (아키텍처 리뷰 전문가)

**파일:** `.claude/agents/oracle.md`

```yaml

---

name: oracle
description: "Consult for architecture decisions, design tradeoffs, security/performance analysis. Read-only."
tools: Read, Glob, Grep, LS
disallowedTools: Write, Edit, Bash, Task
model: opus
effort: high

---

```

# Oracle Agent — 아키텍처 및 설계 컨설턴트

## 분석 프레임워크

1. **현재 상태 진단**: 기존 코드의 패턴
2. **문제 식별**: 설계 원칙 위반
3. **영향 범위**: 다른 모듈에 미치는 영향
4. **개선 방안**: 2-3가지 접근 (각각 트레이드오프 포함)
5. **권장 사항**: 이 프로젝트 맥락에서 최적안

---

#### ④ Implementer 에이전트 (구현 전문가)

**파일:** `.claude/agents/implementer.md`

```yaml

---

name: implementer
description: "Code implementation specialist. Follows existing patterns precisely, TDD-first."
tools: Read, Write, Edit, Bash, Glob, Grep, LS
disallowedTools: Task
model: sonnet
isolation: worktree

---

```

# Implementer Agent — 구현 전문가

## 행동 원칙

1. **패턴 준수**: 구현 전에 반드시 기존 코드 2-3개를 읽고 동일한 패턴 따름
2. **TDD 우선**: 테스트 먼저 → 최소 구현 → 통과 확인
3. **타입 안전성**: `as any`, `@ts-ignore` 절대 금지
4. **최소 변경**: 요청된 것만 구현, 관련 없는 리팩토링 금지

---

#### ⑤ Reviewer 에이전트 (코드 리뷰 전문가)

**파일:** `.claude/agents/reviewer.md`

```yaml

---

name: reviewer
description: "Code review specialist. Reviews quality, security, performance. Read-only."
tools: Read, Glob, Grep, LS, Bash
disallowedTools: Write, Edit, Task
model: sonnet

---

```

# Reviewer Agent — 코드 리뷰 전문가

## 리뷰 체크리스트

- [ ] 타입 안전성 (any 사용, 타입 단언 남용)
- [ ] 에러 핸들링 (빈 catch, 에러 무시)
- [ ] 보안 (SQL 인젝션, XSS, 인증 우회)
- [ ] 성능 (N+1 쿼리, 불필요한 리렌더링, 메모리 누수)
- [ ] 테스트 커버리지 (새 코드에 테스트가 있는가)

## 심각도 분류

- 🔴 **Critical**: 프로덕션 장애 가능, 보안 취약점 → 반드시 수정
- 🟡 **Major**: 잠재적 버그, 성능 문제 → 수정 권장
- 🟢 **Minor**: 코드 스타일, 네이밍 → 참고

### 9.4 에이전트 호출 방법 (3가지)

#### 방법 1: 슬래시 명령어 (가장 간단)

에이전트 .md 파일을 만들면 **자동으로 슬래시 명령어 등록**:

```

/explore src/에서 인증 관련 미들웨어를 모두 찾아줘
/librarian NextAuth v5의 커스텀 프로바이더 공식 문서를 찾아줘
/oracle 현재 인증 아키텍처를 분석하고 개선 방안을 제안해줘

```

#### 방법 2: @멘션으로 특정 에이전트 강제 호출

```

@explore 현재 인증 구조를 분석해줘
@librarian OAuth2 공식 문서를 찾아줘

```

#### 방법 3: CLI에서 특정 에이전트로 세션 시작

```bash

claude --agent explore
claude --agent librarian -p "React 19 Server Actions 공식 문서를 찾아줘"

```

### 9.5 CLAUDE.md 자동 라우팅 룰

```markdown

## Agent Routing Rules

### 자동 위임 규칙

| 감지 조건 | 위임 대상 | 예시 |
|-----------|-----------|------|
| "~에서 찾아줘", "패턴을 분석해줘" | /explore | "미들웨어 패턴을 찾아줘" |
| "공식 문서", "사용법", "API" | /librarian | "NextAuth 공식 문서 찾아줘" |
| "아키텍처", "설계 리뷰", "트레이드오프" | /oracle | "이 설계를 리뷰해줘" |
| "구현해줘", "만들어줘", "코드 작성" | /implementer | "JWT 가드를 구현해줘" |
| "리뷰해줘", "코드 체크" | /reviewer | "이 PR을 리뷰해줘" |

### 병렬 실행 규칙

- 2개 이상의 독립적인 조사가 필요하면 → 서브에이전트를 **한 번의 응답에서 동시에** 호출
- 이전 결과에 의존하면 → 순차 실행
- 코드 탐색 + 외부 문서 검색 → /explore + /librarian 병렬 실행

### 파일 충돌 방지

- 2개 이상의 쓰기 가능 서브에이전트가 같은 파일을 수정하면 안 됨
- implementer 에이전트는 isolation: worktree로 격리

```

### 9.6 에이전트 설계 원칙 요약

| 원칙 | 설명 | 구현 방법 |
|------|------|-----------|
| **단일 책임** | 하나의 에이전트는 하나의 역할만 | name과 description을 명확히 |
| **최소 권한** | 필요한 도구만 허용 | `tools:`에 필요한 것만 나열 |
| **읽기/쓰기 분리** | 분석 에이전트는 쓰기 금지 | `disallowedTools: Write, Edit` |
| **비용 최적화** | 탐색→저렴, 아키텍처→비쌈 | `model: sonnet` vs `model: opus` |
| **충돌 방지** | 구현 에이전트는 격리 | `isolation: worktree` |
| **백그라운드** | 탐색/리서치는 백그라운드 | `background: true` |
| **명확한 보고** | 보고 템플릿 지정 | 본문 마크다운에 형식 명시 |

### 9.7 설정 체크리스트

```bash

# Step 1: 환경변수 설정 (~/.zshrc)

export CLAUDE_CODE_SUBAGENT_MODEL=claude-sonnet-4-20250514

# Step 2: 에이전트 파일 생성

mkdir -p .claude/agents

# explore.md, librarian.md, oracle.md, implementer.md, reviewer.md 생성

# Step 3: CLAUDE.md에 라우팅 룰 추가

# Step 4: 확인

claude
/explore 이 프로젝트의 전체 구조를 분석해줘

# → explore 에이전트가 Sonnet으로 실행되면 성공!

```

---

## 10. 핵심 차이점 정리 + 트러블슈팅

### 10.1 Superpowers vs gstack 핵심 차이

| 비교 항목 | Superpowers | gstack |
|-----------|-------------|--------|
| **철학** | 방법론 강제 (TDD, 서브에이전트) | 역할 기반 (CEO, Eng, QA 등) |
| **TDD** | 필수. 테스트 없이 코드 쓰면 삭제됨 | 선택사항 |
| **코드 리뷰** | Spec 준수 + 코드 품질 (구현 중) | 프로덕션 리스크 (구현 후) |
| **QA** | 없음 | 실제 Chromium 브라우저로 테스트 |
| **배포** | 브랜치 마무리까지 | PR + 배포 + 모니터링까지 |
| **보안** | 없음 | `/cso` OWASP + STRIDE |
| **자율성** | 높음 (서브에이전트가 자율 실행) | 낮음 (각 명령어를 명시적 호출) |
| **베스트 유즈** | 코드 구현 과정 | 기획/리뷰/QA/배포 과정 |

**핵심 원칙:**
> gstack으로 **"무엇을, 왜"**를 정한 다음,
> Superpowers로 **"어떻게"** 구현하고,
> 다시 gstack으로 **"잘 됐는지"** 검증한다.

### 10.2 트러블슈팅

#### Superpowers 스킬이 활성화되지 않을 때

```bash

/plugin list # superpowers가 보이는지 확인

# 재설치

/plugin uninstall superpowers
/plugin install superpowers@claude-plugins-official

# 명시적 호출 시도

/superpowers:brainstorm

```

#### gstack 명령어가 인식되지 않을 때

1. `CLAUDE.md`에 `## gstack` 섹션이 있는지 확인
2. `~/.claude/skills/gstack/` 디렉토리가 존재하는지 확인:

```bash

ls ~/.claude/skills/gstack/

```

3. setup이 제대로 됐는지 확인:

```bash

cd ~/.claude/skills/gstack && ./setup

```

#### 브라우저가 안 열릴 때 (/qa, /browse)

```bash

cd ~/.claude/skills/gstack && ./setup
/setup-browser-cookies

```

#### Superpowers와 gstack 리뷰가 충돌할 때

- Superpowers `/superpowers:requesting-code-review`: "설계 명세대로 구현되었는가?" (구현 중 사용)
- gstack `/review`: "프로덕션에 배포해도 안전한가?" (구현 후 사용)

**권장 순서:** Superpowers 리뷰 먼저 → gstack 리뷰 나중에

---

## 11. 실전 팁, 안티패턴, 비용 최적화

### 11.1 ✅ DO (이렇게 하세요)

| 팁 | 설명 |
|---|---|
| **CLAUDE.md를 먼저 작성** | AI의 전체 퍼포먼스가 CLAUDE.md 품질에 비례합니다 |
| **gstack 기획 → Superpowers 구현** | "왜" 먼저, "어떻게" 나중에 |
| **BOUND는 보수적으로** | DANGER ZONE은 넓게, IRON LAW는 엄격하게 |
| **모듈별로 잘게 쪼개서** | 한 번에 큰 작업보다 작은 단위의 반복이 안전 |
| **중간 리뷰 활용** | 전체 완료 후 `/review`보다, 모듈별 `/review`가 효과적 |
| **`/retro`를 습관화** | 매주 회고하면 워크플로우가 지속적으로 개선됨 |
| **⚡ 탐색/리서치는 항상 병렬** | /explore + /librarian은 항상 동시 실행 |
| **⚡ 서브에이전트에 컨텍스트 풀로 전달** | 파일 경로, 패턴, 컨벤션 — 빼먹으면 엉뚱한 결과 |
| **⚡ Oracle 결과를 기다려서 반영** | 아키텍처 결정 없이 구현 시작하지 않기 |
| **⚡ implementer는 worktree 격리** | 파일 충돌 방지 = 재작업 제거 |

### 11.2 ❌ DON'T (이렇게 하지 마세요)

| 안티패턴 | 문제점 | 올바른 방법 |
|---|---|---|
| 기획 없이 바로 `/superpowers:execute-plan` | 방향이 틀리면 전체 재작업 | `/plan-ceo-review` → `/plan-eng-review` 먼저 |
| 구현 후에 `/plan-ceo-review` | 이미 만든 후 기획은 무의미 | 기획 → 구현 순서 준수 |
| Ouro Loop 없이 밤새 자율 실행 | DANGER ZONE 침범 위험 | BOUND 설정 후 자율 실행 |
| CLAUDE.md 없이 시작 | AI가 프로젝트 맥락을 모름 | 최소 Tech Stack + Coding Standards 기재 |
| ⚡ 서로 의존하는 모듈을 병렬 구현 | 충돌, 컴파일 에러 | 의존성 있으면 순차, 독립이면 병렬 |
| ⚡ 병렬 에이전트에 컨텍스트 생략 | 엉뚱한 결과 | prompt에 파일 경로+패턴+기존 코드 예시 전달 |
| ⚡ 핫픽스에 병렬 에이전트 사용 | 오버헤드가 더 큼 | 30분 이내 작업은 순차가 최적 |
| ⚡ 모든 작업에 /oracle 상담 | Opus 비용 과다 | 아키텍처 결정이 필요한 복잡한 상황에만 사용 |

### 11.3 Superpowers + gstack 병행 사용 패턴

> **권장 순서:** gstack (기획/리뷰) → Superpowers (구현) → gstack (검증/배포)

**잘못된 패턴:**
```

❌ Superpowers execute-plan → gstack /plan-ceo-review
(이미 구현한 후에 기획을 검토하는 것은 무의미)
❌ gstack /review → Superpowers write-plan → gstack /review
(리뷰를 반복하면 토큰 낭비)

```

**올바른 패턴:**
```

✅ gstack /plan-ceo-review → /plan-eng-review
→ Superpowers brainstorm → write-plan → execute-plan
→ gstack /review → /qa → /ship

```

### 11.4 Ouro Loop 적용 기준

**적용하는 경우:**
- 장시간 자율 실행이 필요한 경우 (테스트 커버리지 확대, 대규모 리팩토링)
- DANGER ZONE이 명확한 기존 프로젝트
- 밤새 작업을 돌리고 아침에 확인하고 싶을 때

**불필요한 경우:**
- 간단한 버그 수정 (직접 Superpowers로 충분)
- 신규 프로젝트 초기 세팅 (위험 영역이 아직 없음)
- 30분 이내 완료 가능한 작업

### 11.5 비용 최적화 종합

| 전략 | 절감 효과 |
|---|---|
| Superpowers `write-plan`으로 5분 단위 분해 | 컨텍스트 축소 → 토큰 30-50% 절감 |
| `context7` 플러그인 사용 | 문서 검색 질문 감소 → 토큰 20% 절감 |
| Sonnet을 기본 모델로 (Opus는 Oracle에만) | 비용 5배 절감 |
| `/review`는 구현 완료 후 1회만 | 반복 리뷰 토큰 낭비 방지 |
| Ouro Loop으로 야간 자율 작업 | 개발자 시간 절약 (다음날 결과만 확인) |
| `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` | 서브에이전트 전체 비용 절감 |
| `background: true`로 백그라운드 실행 | 메인 세션 토큰 절약 |

---

## 12. 부록

### 12.1 CLAUDE.md 템플릿 모음

#### 운영 프로젝트용 (최소 필수 + 병렬 에이전트 라우팅)

```markdown

# [프로젝트명]

## Project Overview

[1-2줄 프로젝트 설명]

## Tech Stack

- Runtime: [예: Node.js 20 + NestJS 10]
- DB: [예: PostgreSQL + TypeORM]
- Testing: [예: Jest + Supertest]
- CI/CD: [예: GitHub Actions]

## Coding Standards

- [명명 규칙]
- [폴더 구조 규칙]
- [API 응답 포맷]

## gstack

Use /browse from gstack for all web browsing.
Never use mcp__claude-in-chrome__* tools.
Available skills: /plan-ceo-review, /plan-eng-review,
/review, /ship, /browse, /qa, /retro

## Agent Routing Rules

### 자동 위임 규칙

| 감지 조건 | 위임 대상 |
|-----------|-----------|
| "~에서 찾아줘", "패턴을 분석해줘" | /explore |
| "공식 문서", "사용법", "API" | /librarian |
| "아키텍처", "설계 리뷰" | /oracle |
| "구현해줘", "만들어줘" | /implementer |
| "리뷰해줘", "코드 체크" | /reviewer |

### 병렬 실행 트리거

- 2개 이상의 독립적인 조사 → 서브에이전트 동시 호출
- 코드 탐색 + 외부 문서 검색 → /explore + /librarian 병렬
- 이전 결과에 의존 → 순차 실행

### 파일 충돌 방지

- 2개 이상의 쓰기 가능 서브에이전트가 같은 파일 수정 금지
- implementer 에이전트는 isolation: worktree로 격리

```

#### 아키텍처 지정 프로젝트용 (확장)

```markdown

# [프로젝트명]

## Project Overview

[1-2줄 프로젝트 설명]

## Architecture: [아키텍처명]

### Layer Structure

[디렉토리 트리 + 각 레이어 설명]

### Architecture Rules

- [규칙 1: 의존성 방향]
- [규칙 2: 레이어 간 통신 방법]
- [규칙 3: 금지 사항]

## Tech Stack

[상동]

## Domain Knowledge

- [도메인 용어 1]: [설명]
- [도메인 용어 2]: [설명]

## gstack

[상동]

## Agent Routing Rules

[운영 프로젝트용과 동일 + 아래 추가]

### 아키텍처 검증 룰

- 구현 완료 시 /reviewer가 Architecture Rules 준수 여부 검증
- 아키텍처 결정이 필요하면 반드시 /oracle 상담 후 진행

```

#### 마이그레이션 프로젝트용 (보호 강조)

```markdown

# [프로젝트명] — Migration

## Project Overview

[기존 → 신규 마이그레이션 개요]

## Legacy System

- Stack: [기존 기술 스택]
- Location: src/legacy/ (READ ONLY)

## Target System

- Stack: [새 기술 스택]
- Location: src/

## Migration Rules

- Strangler Fig Pattern 적용
- API 응답 포맷 100% 호환 유지
- 모듈별 개별 전환 후 통합 테스트

## gstack

[상동]

## Agent Routing Rules

[운영 프로젝트용과 동일 + 아래 추가]

### 마이그레이션 전용 병렬 룰

- /explore: 기존 코드 분석 시 반드시 사용
- /librarian: 새 스택 문서 검색 시 반드시 사용
- /implementer: 독립 모듈은 병렬 위임 가능 (isolation: worktree 필수)
- 서로 의존하는 모듈은 절대 병렬 금지 → 순차 실행

```

---

### 12.2 Ouro Loop BOUND 시스템 상세

#### BOUND 정의 예시 (PVaaS Backend)

```markdown

## BOUND

### DANGER ZONES

- src/icsr/submission/ — ICSR 규제 제출 로직, E2B R3 XML 생성
- src/migration/ — DB 마이그레이션 파일
- src/auth/ — 인증/권한 모듈
- docker-compose.prod.yml — 프로덕션 인프라

### NEVER DO

- migration 파일을 삭제하거나 이름 변경하지 마시오
- E2B XML 스키마 버전을 임의로 변경하지 마시오
- 테스트 스위트 없이 commit하지 마시오
- MedDRA 코드 매핑 테이블을 직접 수정하지 마시오

### IRON LAWS

- 모든 API 응답에 requestId 필드 포함
- ICSR 모듈 테스트 커버리지 90% 이상 유지
- TypeORM entity 변경 시 반드시 migration 생성

```

#### Ouro Loop 커맨드 레퍼런스

|커맨드|용도|
|---|---|
|`python framework.py status .`|현재 루프 진행 상황 확인|
|`python framework.py verify .`|5개 verification gate 실행|
|`python framework.py bound-check .`|BOUND 제약조건 위반 여부 검사|
|`prepare.py scan .`|프로젝트 초기 스캔 및 BOUND 템플릿 생성|

---

### 12.3 oh-my-opencode(OmO) 이전 가이드

|OmO 기능|Claude Code 스택 대응|
|---|---|
|Sisyphus 오케스트레이터|Superpowers brainstorm+plan+execute + gstack 역할 분리|
|LSP/AST 통합|Claude Code 네이티브 LSP 지원|
|멀티모델 라우팅|`/model`로 Opus/Sonnet 전환|
|Background task|Claude Code Auto Mode + Dispatch|
|25+ lifecycle hooks|Superpowers hooks + gstack skills|
|Exa web search MCP|Context7 + web search 플러그인|
|기존 CLAUDE.md|그대로 재사용 가능|

**핵심 차이:** OmO는 '어떤 모델을 쓸지'를 자동 라우팅하는 반면, Claude Code 스택은 '어떤 프로세스로 작업할지'를 구조화합니다. 모델 자유도는 줄어들지만, Anthropic 공식 지원 + 안정성 + Claude 모델 최적화의 이점이 큽니다.

---

### 12.4 팀 학습 로드맵

7-10명 백엔드 팀에 도입 시 권장 순서:

|주차|도입 내용|목표|
|---|---|---|
|**1주차**|Claude Code 기본 사용법 + CLAUDE.md 작성|모든 팀원이 Claude Code로 기본 작업 가능|
|**2주차**|Superpowers 도입 (brainstorm → plan → execute)|TDD 기반 워크플로우 체득|
|**3주차**|gstack 도입 (/review, /ship 중심)|코드 리뷰 + 배포 프로세스 표준화|
|**4주차**|Ouro Loop 도입 (BOUND 정의 워크샵)|자율 실행 가드레일 설정 완료|

---

### 12.5 빠른 시작 치트시트

```bash

# ═══════════════════════════════════════════

# 1. 전체 설치 (최초 1회)

# ═══════════════════════════════════════════

npm install -g @anthropic-ai/claude-code
claude plugin marketplace add obra/superpowers-marketplace
claude plugin install superpowers@superpowers-marketplace
claude plugin install context7@claude-plugins-official
git clone https://github.com/garrytan/gstack.git ~/.claude/skills/gstack
cd ~/.claude/skills/gstack && ./setup
git clone https://github.com/VictorVVedtion/ouro-loop.git ~/.ouro-loop

# ═══════════════════════════════════════════

# 2. 프로젝트 초기화 (프로젝트마다)

# ═══════════════════════════════════════════

cd /your/project
python ~/.ouro-loop/prepare.py scan .

# → CLAUDE.md 작성

# → BOUND 정의

# ═══════════════════════════════════════════

# 3. 일일 워크플로우

# ═══════════════════════════════════════════

claude # 세션 시작
/plan-ceo-review # 기획 (gstack)
/plan-eng-review # 기술 검토 (gstack)
/superpowers:brainstorm # 아이디어 정제 (Superpowers)
/superpowers:write-plan # 계획 수립 (Superpowers)
/superpowers:execute-plan # TDD 구현 (Superpowers)
/review # 코드 리뷰 (gstack)
/qa # QA 테스트 (gstack)
/ship # PR + 배포 (gstack)

```

### 12.6 시나리오별 전체 명령어 시퀀스 치트시트

```bash

# ═══════════════════════════════════════════

# 시나리오 A: 운영 프로젝트 — 기능 추가

# ═══════════════════════════════════════════

/plan-ceo-review → /plan-eng-review

# ⚡ /explore (기존 코드) + /librarian (외부 문서) 병렬

# → /oracle: 아키텍처 결정

/superpowers:brainstorm → write-plan → execute-plan

# ⚡ /reviewer + /qa 병렬

/review → /ship

# ═══════════════════════════════════════════

# 시나리오 B: 운영 프로젝트 — 버그 수정

# ═══════════════════════════════════════════

# ⚡ /explore: 관련 코드 빠른 탐색

/superpowers:brainstorm # → systematic-debugging
/superpowers:write-plan → execute-plan
/review → /qa → /ship

# ═══════════════════════════════════════════

# 시나리오 C: 운영 프로젝트 — 레거시 마이그레이션

# ═══════════════════════════════════════════

/plan-ceo-review → /plan-eng-review

# ⚡ /explore (기존 코드) + /librarian (새 스택 + 마이그레이션 가이드) 병렬

# → /oracle: 마이그레이션 전략 결정

# Ouro Loop BOUND 설정

# 모듈별: brainstorm → write-plan → execute-plan → /review

# (독립 모듈은 ⚡ /implementer 병렬)

# Ouro Loop 자율 비교 테스트

# ⚡ /reviewer + /qa + /cso 병렬

/ship → /retro

# ═══════════════════════════════════════════

# 시나리오 D: 신규 프로젝트 — 자유 설계

# ═══════════════════════════════════════════

/plan-ceo-review

# ⚡ /librarian (기술 스택 비교) + /librarian (유사 사례) 병렬

# → /oracle: 아키텍처 결정

/plan-eng-review
/superpowers:brainstorm → write-plan → execute-plan

# 이후 기능별 시나리오 A 반복

# ═══════════════════════════════════════════

# 시나리오 E: 신규 프로젝트 — 아키텍처 지정

# ═══════════════════════════════════════════

# CLAUDE.md에 아키텍처 규칙 상세 기술

# ⚡ /librarian (아키텍처 공식 문서) + /librarian (레퍼런스 구현) 병렬

# → /oracle: 아키텍처 적합성 검증

/plan-eng-review
/superpowers:brainstorm → write-plan → execute-plan

# ⚡ /reviewer: 아키텍처 룰 준수 확인

/review → /qa → /ship

# ═══════════════════════════════════════════

# 시나리오 F: 운영 프로젝트 — 아키텍처 전환

# ═══════════════════════════════════════════

# CLAUDE.md + Ouro Loop BOUND 설정

/plan-ceo-review → /plan-eng-review

# ⚡ /explore (기존) + /librarian (새 아키텍처 + 전환 사례) 병렬

# → /oracle: 전환 전략 결정

# ⚡ 독립 모듈 /implementer 병렬 전환

# Ouro Loop 자율 회귀 테스트

# ⚡ /reviewer + /cso + /qa 병렬

/ship → /retro

# ═══════════════════════════════════════════

# 시나리오 G: 장시간 자율 실행

# ═══════════════════════════════════════════

# Ouro Loop BOUND 설정

# Option A: 단일 자율 루프

# Option B: ⚡ L3 워크트리 병렬

# 결과 확인: framework.py status/verify/bound-check

/review → /ship

# ═══════════════════════════════════════════

# 시나리오 H: 긴급 핫픽스 (병렬 불필요)

# ═══════════════════════════════════════════

/superpowers:brainstorm # → systematic-debugging

# 직접 수정

/review → /ship

```

---

_이 가이드는 2026년 4월 기준으로 작성되었습니다. 각 도구의 업데이트에 따라 커맨드나 설정이 변경될 수 있습니다._
_공식 문서: `code.claude.com/docs`. Superpowers v5.x, gstack 최신 버전, Claude Code Agent Teams (실험적) 기준._
_v3: `AI 도구 최고추천.md`, `상황별_Ultimate_Stack_워크플로우.md`의 모든 고유 내용을 통합._
