# gstack 완결 가이드
> Claude Code (터미널) 기준 | PVaaS / Safety DB 맥락
> 출처: https://github.com/garrytan/gstack (2026.04 검증)

---

## 1. gstack이란

Claude Code에 설치하는 **슬래시 커맨드 기반 워크플로우 시스템**이야.
`/review`, `/qa`, `/ship` 같은 명령어를 치면 각 상황에 맞는 전문가 페르소나로
Claude가 작동하고, 각 스킬의 출력 파일을 다음 스킬이 자동으로 읽어가는
**파이프라인 구조**야.

```
Think → Plan → Build → Review → Test → Ship → Reflect
```

핵심은 순서야. `/office-hours`가 만든 design doc을 `/plan-eng-review`가 읽고,
`/plan-eng-review`가 만든 테스트 플랜을 `/qa`가 읽는 식으로 자동 연결된다.

---

## 2. 설치

**사전 요구사항:** Claude Code, Git, Bun v1.0+

### 머신에 설치 (최초 1회)

Claude Code 터미널에 아래를 그대로 붙여넣으면 Claude가 나머지를 다 함:

```
Install gstack: run git clone --single-branch --depth 1 \
  https://github.com/garrytan/gstack.git ~/.claude/skills/gstack \
  && cd ~/.claude/skills/gstack && ./setup
```

### 팀 프로젝트에 추가 (팀원들도 쓰게 하려면)

```
Add gstack to this project: run cp -Rf ~/.claude/skills/gstack \
  .claude/skills/gstack && rm -rf .claude/skills/gstack/.git \
  && cd .claude/skills/gstack && ./setup
```

git submodule이 아니라 실제 파일로 커밋되기 때문에 `git clone`만 해도 바로 작동함.

### 설치 후 CLAUDE.md에 추가

```markdown
## gstack
Use /browse from gstack for all web browsing. Never use mcp__claude-in-chrome__* tools.
Available skills: /office-hours, /plan-ceo-review, /plan-eng-review, /plan-design-review,
/design-consultation, /design-shotgun, /design-html, /review, /ship, /land-and-deploy,
/canary, /benchmark, /browse, /connect-chrome, /qa, /qa-only, /design-review,
/setup-browser-cookies, /setup-deploy, /retro, /investigate, /document-release,
/codex, /cso, /autoplan, /careful, /freeze, /guard, /unfreeze, /gstack-upgrade, /learn.
If gstack skills aren't working, run: cd .claude/skills/gstack && ./setup
```

### 스킬이 안 보일 때

```bash
cd ~/.claude/skills/gstack && ./setup
```

---

## 3. 사용 전 먼저 잡아야 할 것들

> **핵심 철학:** AI가 구조를 잡는 게 아니라, 네가 잡은 구조 안에서 AI가 움직이게 한다.
> 모든 gstack 스킬은 CLAUDE.md를 자동으로 읽어서 그 제약 안에서만 동작한다.

### 3-1. CLAUDE.md — 팀 헌법 (네가 직접 작성)

```markdown
## 아키텍처 원칙
- NestJS Module 경계는 도메인 단위로 분리
  (case, report, validation, master, integration)
- TypeORM Repository는 반드시 해당 도메인 Module 내부에서만 주입
- E2B 필드 검증 로직은 @pvaas/e2b-validator 패키지로 격리
- KAERS 연동은 ExternalIntegration Module에서만 처리
- ICH E2B R3 필드 네이밍 규칙 준수 (예: C.1.1, D.1, E.i)

## 금지 패턴
- Repository 직접 호출 (Service 레이어 우회 금지)
- TypeScript any 타입 사용
- 트랜잭션 없는 다중 테이블 write
- MedDRA 코드 하드코딩 (반드시 master 테이블 참조)

## 테스트 원칙
- 단위 테스트: Jest, 파일명 *.spec.ts
- E2B 검증 로직은 100% 커버리지 목표
- 통합 테스트 필수 대상: KAERS 전송, ICSR XML 파싱

## REPO_MODE: collaborative
# solo     → 혼자 작업. AI가 발견한 문제 즉시 자동 수정
# collaborative → 팀 협업. 내 브랜치 외 문제는 수정 전 먼저 물어봄
```

> REPO_MODE는 팀 프로젝트면 항상 `collaborative`로.
> 안 쓰면 AI가 다른 팀원 코드를 무단으로 수정할 수 있음.

### 3-2. ARCHITECTURE.md — 설계도 (네가 직접 정의)

```markdown
## 디렉토리 구조
src/
├── modules/
│   ├── case/          # ICSR Case 처리 핵심 도메인
│   ├── report/        # KAERS/E2B 보고서 생성
│   ├── validation/    # ICH E2B R3 필드 검증
│   ├── master/        # MedDRA, 코드표 관리
│   └── integration/   # 외부 시스템 연동 (KAERS, Argus)
├── shared/            # 공통 유틸, 타입, 상수
└── config/            # 환경 설정

## 레이어 규칙
Controller → Service → Repository 단방향만 허용
도메인 간 참조는 반드시 Service 레이어 통해서만
```

### 3-3. .gitignore에 추가

```
.gstack/qa-reports/
.gstack/design-reports/
.context/retros/
```

### 3-4. proactive 모드 설정 (첫 실행 시 묻는다)

켜두는 걸 권장. 버그 증상 설명하면 자동으로 `/investigate` 제안하고,
"이거 동작해?" 하면 자동으로 `/qa` 제안함.

```bash
~/.claude/skills/gstack/bin/gstack-config set proactive true
~/.claude/skills/gstack/bin/gstack-config set proactive false
```

귀찮을 때는 `"stop suggesting"` 이라고 말하면 그 세션 동안 조용해짐.

---

## 4. 전체 스킬 맵 (23개)

| 단계 | 스킬 | 역할 | 결과물 위치 |
|------|------|------|-------------|
| Think | `/office-hours` | 요구사항 재정의. 시작점. | `~/.gstack/projects/{slug}/design-doc.md` |
| Plan | `/plan-ceo-review` | 제품 방향성·스코프 결정. 선택. | `~/.gstack/projects/{slug}/visions/` |
| Plan | `/plan-eng-review` | 아키텍처 설계. **유일한 필수 게이트.** | `~/.gstack/projects/{slug}/plan.md` |
| Plan | `/plan-design-review` | 디자인 80항목 감사. 리포트만. | (터미널 출력) |
| Plan | `/autoplan` | CEO+Design+Eng 리뷰 한 번에 자동 실행. | 위 3개 통합 |
| Design | `/design-consultation` | 디자인 시스템 처음부터 구축. | `프로젝트루트/DESIGN.md` |
| Design | `/design-shotgun` | 다양한 디자인 변형 생성 후 비교. | `/tmp/` 미리보기 |
| Design | `/design-html` | 승인된 목업 → 프로덕션 HTML. | 소스 파일 직접 수정 |
| Build | `/freeze {경로}` | 특정 디렉토리만 편집 허용. | (상태만 관리) |
| Build | `"be careful"` | 파괴적 명령 전 경고. slash 커맨드 아님. | (상태만 관리) |
| Build | `/guard` | careful + freeze 동시 활성화. | (상태만 관리) |
| Build | `/unfreeze` | freeze 해제. | (상태만 관리) |
| Review | `/review` | 코드 리뷰. diff 크기별 자동 강도 조절. | 내부 로그 → `/ship` Dashboard |
| Review | `/investigate` | 버그 원인 규명. 해당 모듈 자동 freeze. | (터미널 출력) |
| Review | `/cso` | 보안 감사. OWASP + STRIDE. | (터미널 출력) |
| Review | `/design-review` | 디자인 감사 + 코드 수정까지. | `.gstack/design-reports/` |
| Review | `/codex` | OpenAI Codex 독립 2차 리뷰. | (터미널 출력) |
| Test | `/qa` | 실 브라우저 테스트 + 버그 자동 수정. | `.gstack/qa-reports/` |
| Test | `/qa-only` | 실 브라우저 테스트 + 리포트만. | `.gstack/qa-reports/` |
| Test | `/browse` | Playwright 기반 브라우저 자동화. | `/tmp/` 스크린샷 |
| Test | `/setup-browser-cookies` | 실 브라우저 쿠키 임포트 (인증 페이지용). | (메모리) |
| Test | `/benchmark` | 페이지 성능 측정. Core Web Vitals. | (터미널 출력) |
| Ship | `/ship` | 테스트 실행 + PR 생성. Review Dashboard 체크. | PR |
| Ship | `/land-and-deploy` | PR 머지 + 배포 + 프로덕션 상태 검증. | (배포) |
| Ship | `/canary` | 배포 후 모니터링 루프. | (터미널 출력) |
| Reflect | `/retro` | 주간 회고. 팀 단위 커밋·LOC·테스트 분석. | `.context/retros/{YYYY-WW}.json` |
| Reflect | `/document-release` | 코드 변경에 맞게 문서 자동 업데이트. | 기존 md 파일 수정 |
| Util | `/learn` | gstack 세션 간 학습 관리. | (내부) |
| Util | `/gstack-upgrade` | gstack 업그레이드. | (설치 파일) |

---

## 5. 결과물 파이프라인

각 스킬이 만드는 파일과 그걸 다음에 읽는 스킬의 연결 구조.

```
/office-hours
  └─[writes]─► ~/.gstack/projects/{slug}/design-doc.md
                       ├─[reads]─► /plan-ceo-review  (자동 컨텍스트 로드)
                       └─[reads]─► /plan-eng-review  (자동 컨텍스트 로드)

/plan-ceo-review
  └─[writes]─► ~/.gstack/projects/{slug}/visions/
                       └─[reads]─► /plan-eng-review  (비전 참조)

/plan-eng-review
  └─[writes]─► ~/.gstack/projects/{slug}/plan.md
                       ├─[reads]─► /qa      (테스트 플랜 자동 활용)
                       └─[reads]─► /ship    (Review Readiness Dashboard)

/design-consultation
  ├─[writes]─► 프로젝트루트/DESIGN.md
  │                    └─[reads]─► /design-review  (감사 기준)
  └─[writes]─► 프로젝트루트/CLAUDE.md  (디자인 규칙 자동 추가)

/review
  └─[logs]─►  gstack-review-log (내부)
  └─[writes]─► ~/.gstack/greptile-history.md  (false positive 누적)
                       ├─[reads]─► /ship    (Dashboard)
                       └─[reads]─► 다음 /review (FP 자동 스킵)

/qa  /qa-only
  ├─[writes]─► .gstack/qa-reports/{timestamp}-{branch}.md
  │                    ├─[reads]─► /retro   (QA 헬스 트렌드)
  │                    └─[reads]─► 다음 /qa --regression
  └─[writes]─► test/regression/{bug-id}.spec.ts  (버그 수정 시 자동 생성)

/retro
  └─[writes]─► .context/retros/{YYYY-WW}.json
                       └─[reads]─► 다음 /retro  (트렌드 delta)

/document-release  (/ship 실행 시 자동 호출)
  └─[modifies]─► README.md, ARCHITECTURE.md, CLAUDE.md,
                 TODOS.md, CHANGELOG.md, CONTRIBUTING.md
```

**plan.md의 GSTACK REVIEW REPORT 섹션:**
`/plan-eng-review`가 이 섹션을 쓰고, `/ship`이 읽어서 PR 생성 가능 여부를 판단함.

```markdown
## GSTACK REVIEW REPORT
| Review     | Status | Timestamp        |
|------------|--------|------------------|
| Eng Review | CLEAR  | 2026-04-01 14:30 |
```

Eng Review CLEAR 없으면 `/ship`이 경고를 띄움.
(스킵: `gstack-config set skip_eng_review true`)

**`~/.gstack/` vs 프로젝트루트 구분:**
`~/.gstack/`는 git 미포함 개인 데이터. 팀원 공유 시 `docs/designs/`로 수동 승격해야 함.

```bash
cp ~/.gstack/projects/safety-db/visions/e2b-xml-vision.md \
   docs/designs/e2b-xml-generator.md
git add docs/designs/ && git commit -m "docs: add product vision"
```

---

## 6. 인간 개입 시점 완전 정리

> **gstack의 기본 원리:** AI가 할 수 있는 건 AI가 다 한다.
> 단, 아래 시점에서는 반드시 사람이 판단하고 결정해야 한다.

---

### 6-1. gstack이 개입을 요청하는 4가지 방식

**① AskUserQuestion — 스킬 실행 중 멈추고 선택지 제시**
```
gstack이 멈추고:
  A) 자동 수정 진행
  B) 이 이슈는 무시
  C) 더 자세히 조사
  RECOMMENDATION: A를 권장합니다. 이유: ...
```

**② [ASK] 태그 — `/review`에서 자동 수정 못 하는 항목을 따로 모아 물어봄**
```
[AUTO-FIXED] N+1 쿼리 수정 (CaseService.findAll)
[AUTO-FIXED] 누락된 null 체크 추가 (ReportService)
[ASK] race condition 가능성 — ConcurrentXmlGeneration
      → A) 지금 수정  B) 다음 PR로 미룸  C) 무시
```

**③ 경고 후 대기 — `/careful` 활성 상태에서 파괴적 명령 직전 멈춤**
```
⚠️  CAREFUL MODE: 아래 명령을 실행하려 합니다.
    DROP TABLE case_xml_history;
    계속할까요? [Y/N]
```

**④ 자동 중단 — `/investigate`에서 3회 연속 가설 실패 시 멈춤**
```
가설 3개 모두 반증됨. 추가 정보 필요.
현재까지 조사 내용 리포트를 드릴게요.
다음 단계를 알려주세요.
```

---

### 6-2. 스킬별 인간 개입 시점

#### `/office-hours`

AI가 하는 것: 페인포인트 분석, 구현 방향 3가지 제시, design doc 작성

| 개입 시점 | 이유 |
|---|---|
| 구현 방향 A/B/C 선택 | AI는 권장안을 주지만 최종 결정은 사람이 해야 함 |
| 스코프 경계 확정 | PV팀/기획팀과 실제 협의가 필요한 내용이 있음 |
| design doc 최종 승인 | 저장하면 이후 /plan-eng-review가 이걸 기반으로 설계함 |

---

#### `/plan-eng-review` ← 가장 중요한 개입 시점

AI가 하는 것: 다이어그램 생성, 실패 케이스 분석, 테스트 매트릭스 작성

| 개입 시점 | 이유 |
|---|---|
| 아키텍처 분기점 결정 | 이 선택이 구현 전체를 결정. ARCHITECTURE.md 원칙과 충돌하면 원칙 우선 |
| 비동기 처리 방식 결정 | AI는 실제 PVaaS 인프라 현황(큐 서버 존재 여부 등)을 모름 |
| 테스트 매트릭스 검토 | ICH E2B R3 규정상 필수 케이스 누락됐는지 도메인 지식으로 검토 |
| plan.md 최종 승인 | 이게 /qa 테스트 플랜의 원본. 잘못 승인하면 /qa도 잘못된 케이스를 테스트함 |

```
예시 분기점:
AI: "E2B 필드 매핑 로직 위치:
     A) validation 모듈 (검증과 매핑 함께)
     B) report 모듈 (생성 책임에 매핑 포함)
     RECOMMENDATION: A"
→ ARCHITECTURE.md 원칙과 대조해서 네가 결정
```

---

#### `/freeze` / `/unfreeze`

AI가 하는 것: 없음. 상태만 관리.

| 개입 시점 | 이유 |
|---|---|
| freeze 경로 직접 지정 | AI가 자동으로 잡아주지 않음. 경로 없으면 동작 안 함 |
| unfreeze 타이밍 판단 | AI가 "작업 완료됐으니 해제할까요?" 먼저 묻지 않음 |

---

#### `"be careful"` 활성화 후

AI가 하는 것: 명령 직전 멈추고 경고 표시

| 개입 시점 | 이유 |
|---|---|
| 매 파괴적 명령마다 Y/N | rm -rf, DROP TABLE, git reset --hard, force-push 등 하나씩 |

> 프로덕션 작업 중엔 "다음에도 물어보지 마" 옵션을 선택하지 말 것.

---

#### `/investigate`

AI가 하는 것: 가설 수립, 증거 수집, 원인 확정 시도, 해당 모듈 자동 freeze

| 개입 시점 | 이유 |
|---|---|
| 조사 범위 초기 힌트 제공 | AI가 코드 전체를 뒤지는 건 비효율적. 의심 영역을 먼저 좁혀줘야 함 |
| 원인 확정 승인 | KAERS 프로토콜, PV 데이터 특성은 AI가 완전히 알지 못할 수 있음 |
| 3회 자동 중단 후 방향 재설정 | "이 방향 더 파봐" 또는 "다른 접근으로" 를 네가 결정 |
| 픽스 방식 결정 | 여러 수정 방식 중 PVaaS 아키텍처 원칙에 맞는 걸 선택 |

---

#### `/review`

AI가 하는 것: AUTO-FIXED 항목 자동 수정, ASK 항목 목록화

| 개입 시점 | 이유 |
|---|---|
| [ASK] 항목마다 A/B/C 결정 | race condition, 보안 이슈, 설계 변경은 도메인 판단이 필요 |
| Greptile FP 확정 | 잘못 확정하면 이 패턴이 ~/.gstack/greptile-history.md에 학습되어 다음에도 스킵됨 |

```
전형적인 ASK 패턴:
[ASK] ConcurrentXmlGeneration race condition
      A) 지금 수정 (advisory lock 추가)
      B) 다음 PR (현재 스프린트 영향 없음)
      C) 무시 (발생 확률 낮음)
→ 실제 Case 동시 생성 가능성을 알고 있는 건 너뿐
```

> CLAUDE.md에 "race condition은 무조건 지금 수정" 같은 팀 원칙을 추가해두면
> 비슷한 케이스는 AI가 자동으로 처리해서 ASK가 줄어듦.

---

#### `/cso`

AI가 하는 것: OWASP/STRIDE 기반 자동 감사, 신뢰도 8/10 이상 이슈 리포트

| 개입 시점 | 이유 |
|---|---|
| 규제 맥락 보완 | MFDS, FDA 21 CFR Part 11, ICH E6 같은 PV 특화 규제는 AI가 완벽히 모름 |
| 위험 수용 여부 결정 | "이 취약점은 지금 수정 불가" 결정은 사람이 해야 함 |
| 수정 우선순위 결정 | 이번 PR에서 어디까지 수정할지 비즈니스 상황 감안해서 결정 |

---

#### `/qa`

AI가 하는 것: 브라우저 자동 탐색, 버그 발견, 코드 수정, 회귀 테스트 작성

| 개입 시점 | 이유 |
|---|---|
| 인증 처리 (CAPTCHA / MFA / OTP) | AI가 막히면 자동으로 "$B handoff" 요청. 네가 직접 처리 후 "done" |
| 버그 수정 방식 승인 | ICSR 데이터 처리 로직 수정은 반드시 네가 검토 |
| 헬스 스코어 기준 판단 | Critical 이슈가 남아있으면 배포 불가. Medium은 비즈니스 상황 감안해서 결정 |
| 회귀 테스트 추가 승인 | E2B 필드 검증처럼 규제 요건 있는 테스트는 케이스가 정확한지 검토 |

---

#### `/ship`

AI가 하는 것: 테스트 실행, 커버리지 감사, PR 본문 작성, PR 오픈

| 개입 시점 | 이유 |
|---|---|
| Review Readiness Dashboard 확인 | Eng Review CLEAR 여부 + CEO Review 진행 여부 판단 |
| Eng Review 누락 시 진행 여부 결정 | 버그픽스면 스킵 가능. 신규 기능이면 반드시 /plan-eng-review 먼저 |
| 테스트 커버리지 갭 처리 | E2B 검증 관련 파일은 커버리지 누락 절대 안 됨 |
| PR 본문 검토 및 최종 확정 | 마이그레이션 순서처럼 DBA가 읽어야 할 내용은 네가 직접 확인 |

---

#### `/land-and-deploy`

AI가 하는 것: PR 머지, CI 대기, 배포 실행, 헬스체크

| 개입 시점 | 이유 |
|---|---|
| 머지 전 최종 확인 | PR 승인자 수, 다른 팀원 작업 충돌, 배포 시간대 적절한지 |
| CI 실패 시 원인 판단 | 인프라 일시 장애(재시도 가능)인지 실제 코드 문제인지 로그 보고 판단 |
| **롤백 결정** | KAERS 전송 중인 건이 있으면 롤백 타이밍이 중요. 절대 AI에게 맡기면 안 됨 |

---

#### `/retro`

AI가 하는 것: 커밋·LOC·테스트 비율 분석, 기여자별 분석, delta 계산

| 개입 시점 | 이유 |
|---|---|
| 팀원 피드백 실제 전달 | AI가 Slack 메시지 보내거나 하지 않음 |
| 개선 목표 선택 | AI가 제안한 3가지 중 스프린트 우선순위와 연결하는 건 네가 해야 함 |
| 이상치 판단 | hotspot 파일이 정상 개발인지 리팩토링 신호인지 팀 상황 알고 판단 |

---

### 6-3. 인간 개입 강도 지도

```
스킬                개입 빈도    중요도        비고
─────────────────────────────────────────────────────────────────────
/office-hours       높음         중간          방향 선택마다 개입
/plan-eng-review    높음         ★★★★★        아키텍처 결정 = 구현 전체 결정
/freeze             1회          낮음          경로만 지정하면 끝
"be careful"        매 명령      높음          파괴적 명령 하나씩 Y/N
/investigate        중간         높음          원인 확정 판단이 핵심
/review             중간         높음          [ASK] 항목마다 도메인 판단
/cso                낮음         ★★★★★        규제 맥락 보완은 AI가 대신 못 함
/qa                 낮음         중간          인증 처리 시에만
/ship               낮음         높음          Dashboard + PR 본문 최종 확인
/land-and-deploy    낮음         ★★★★★        롤백 결정은 절대 AI에게 맡기면 안 됨
/retro              없음         낮음          결과 읽고 팀 액션만
```

---

### 6-4. 절대 AI에게 맡기면 안 되는 것 5가지

```
1. 롤백 결정
   KAERS 전송 중인 건, 처리 중인 Case 등 영향 범위를 아는 건 너뿐.

2. 규제 요건 적합성 최종 확인
   AI는 MFDS, ICH E2B R3 최신 해석을 완벽히 반영 못할 수 있음.
   규제 관련 코드 변경은 PV 전문가 검토 병행 필수.

3. 보안 이슈 risk acceptance
   "이 취약점은 수용하겠다"는 결정은 사람이 해야 함.

4. 팀원 브랜치 외부 코드 수정 승인
   collaborative 모드에서 AI가 물어보면 담당자 확인 후 결정.

5. 프로덕션 DB 직접 조작
   마이그레이션 스크립트 실행, 데이터 수정은 DBA와 협의 + 백업 확인 후 진행.
```

---

## 7. 시나리오별 실전 사용법

---

### SCENARIO 1 — 신규 기능 개발

**예시:** "ICSR Case에서 E2B R3 XML 자동 생성 기능"

```
/office-hours → /plan-eng-review → /freeze → 구현 → /review → /ship
```

#### STEP 1. `/office-hours` — 기능 재정의

**[인간 개입]** 구현 방향 선택, design doc 승인

```
/office-hours

나한테 들어온 요청은 "E2B XML 자동 생성 버튼 추가"인데,
실제로 PV팀이 고통받는 게 뭔지 먼저 파악하고 싶어.

배경:
- Safety DB에 저장된 ICSR Case 기반으로 ICH E2B R3 포맷 XML 생성해야 함
- 현재는 Argus Safety에서 수동으로 뽑고 있음
- KAERS 전송 시 포맷 오류로 반려되는 케이스가 많음

진짜 페인포인트 찾아주고, 내가 생각 못한 범위 있으면 짚어줘.
```

→ AI가 방향 A/B/C 제시하면 **네가 선택 → design doc 승인**
→ `~/.gstack/projects/safety-db/design-doc.md` 저장됨

---

#### STEP 2. `/plan-eng-review` — 설계 확정 (필수 게이트)

**[인간 개입]** 각 아키텍처 분기점 결정, 테스트 매트릭스 규제 케이스 검토, plan.md 승인

```
/plan-eng-review

E2B R3 XML 자동 생성 기능 설계 검토해줘.
현재 스택: NestJS + TypeORM + PostgreSQL
관련 도메인: case 모듈 → validation 모듈 → report 모듈

검토 포인트:
1. E2B 필드 매핑 로직 위치 (validation 모듈 vs report 모듈)
2. 필드 검증 실패 시 XML 생성 중단 vs 경고만
3. 동기 생성 vs 비동기 큐 (Case 건수 많을 때)
4. KAERS 전송 재시도 로직 위치
5. 실패 이력 추적 테이블 필요 여부

아키텍처 다이어그램(ASCII), 상태 전이도, 실패 케이스 매트릭스 포함.
CLAUDE.md + ARCHITECTURE.md 원칙 반드시 지켜.
```

→ AI 실행 중 분기점마다 **네가 A/B/C 선택**
→ 테스트 매트릭스 나오면 **ICH E2B R3 필수 케이스 누락 없는지 검토 후 승인**
→ `~/.gstack/projects/safety-db/plan.md` 저장됨 (이후 `/qa`가 자동 활용)

---

#### STEP 3. `/freeze` 후 구현

**[인간 개입]** 경로 직접 지정, 구현 중 막히는 분기점 판단

```
/freeze src/modules/report
```

```
ARCHITECTURE.md랑 plan.md 설계 따라서 E2BXmlGeneratorService 만들어줘.

- src/modules/report/ 안에만 생성
- CaseRepository 직접 주입 금지, CaseService 통해서
- E2B 필드 매핑은 @pvaas/e2b-validator 패키지 타입 사용
- 실패 케이스는 전부 ReportErrorCode enum으로 분류
- 각 public 메서드에 단위 테스트 같이 작성
```

---

#### STEP 4. `/review` — 프로덕션 버그 사전 발굴

**[인간 개입]** [ASK] 항목마다 도메인 판단, Greptile FP 신중하게 확정

diff 크기에 따라 자동 강도: `<50줄` → 1-pass / `50~199줄` → Claude+Codex / `200줄+` → 4-pass

```
/review

E2B XML 생성 기능 구현 완료. 아래 관점으로 리뷰해줘:

1. N+1 쿼리 — Case 로딩 시 연관 엔티티 Eager/Lazy 확인
2. 트랜잭션 — XML 생성 실패 시 이력 테이블 롤백 되는지
3. 신뢰 경계 — 외부 KAERS 응답값 그대로 믿는 부분 없는지
4. MedDRA 코드 하드코딩 — 혹시라도 남아있으면 찾아줘
5. ReportErrorCode enum — 모든 switch문에서 핸들링 되는지

자동 수정 가능한 건 바로 고치고, 판단 필요한 건 옵션 보여줘.
```

---

#### STEP 5. `/ship` — PR 생성

**[인간 개입]** Review Readiness Dashboard 확인, PR 본문 최종 검토

```
/ship

E2B R3 XML 자동 생성 기능 PR 올릴게.
/review 결과 반영 완료야.

PR 본문에:
- 커버리지 현황 (기존 → 이번 추가)
- 영향받는 기능 목록
- 테스트 실행 명령어
```

→ Dashboard에서 **Eng Review CLEAR 확인**
→ PR 본문 나오면 **내용 맞는지 검토 후 최종 확정**

---

### SCENARIO 2 — 버그 수정 / 디버깅

**예시:** "KAERS 전송 후 일부 케이스에서 acknowledgment 미수신"

```
"be careful" → /investigate → 수정 → /qa-only → /unfreeze
```

#### STEP 1. `"be careful"` — 안전장치 켜기

**[인간 개입]** 이후 파괴적 명령마다 Y/N (slash 커맨드 아님, 자연어로)

```
be careful

KAERS 전송 버그 디버깅할 건데
DB 스키마나 프로덕션 데이터 건드리는 명령어는
반드시 나한테 먼저 확인받고 실행해.
```

---

#### STEP 2. `/investigate` — 원인 규명

**[인간 개입]** 범위 힌트 제공, 원인 확정 승인, 3회 중단 시 방향 재설정

```
/investigate

현상: KAERS acknowledgment 미수신
- 전체 전송의 약 15%에서 발생
- SAE, unexpected Case에서 더 자주 발생
- 에러 로그 없음, 타임아웃도 아님
- 재전송 시 성공하는 케이스 있음

조사 순서:
1. KAERS 전송 응답 처리 로직 (integration 모듈)
2. acknowledgment 대기 타임아웃 설정값
3. 비동기 큐 처리 중 race condition 가능성
4. SAE/unexpected Case에만 있는 E2B 필드 차이

픽스 바로 하지 말고 원인 확정 먼저.
가설 3개 이상 세우고 각각 증거 찾아줘.
```

→ AI가 원인 결론 내릴 때 **KAERS 프로토콜 지식으로 타당한지 검증**
→ 3회 자동 중단 시 **"이 방향 더 파봐" 또는 "다른 접근으로" 결정**

---

#### STEP 3. 수정 후 `/qa-only` — 회귀 케이스 확인

**[인간 개입]** 규제 관점 필수 케이스 누락 검토

```
/qa-only

KAERS acknowledgment 수신 버그 수정 완료.
integration 모듈 위주로 회귀 테스트 케이스 리포트만 해줘.
(코드 수정은 하지 마)

- SAE Case 전송 + acknowledgment 수신
- unexpected Case 전송
- 재전송 중복 방지 로직
- namespace 포함된 응답 XML 파싱
```

---

#### STEP 4. `/unfreeze`

```
/unfreeze
```

---

### SCENARIO 3 — 리뷰 / 배포

**예시:** "MedDRA 버전 업그레이드 PR 머지 + 배포"

```
/cso → /review → /ship → /land-and-deploy → /canary → /document-release
```

#### STEP 1. `/cso` — 보안 감사

**[인간 개입]** 규제 맥락 보완, risk acceptance 결정

```
/cso

MedDRA 마스터 테이블 업그레이드 PR 보안 감사해줘.

시스템 특성:
- 개인정보 포함 (환자 ID, 의심 약물명)
- 규제 기관 제출 데이터 (MFDS, FDA)
- E2B 전송 시 암호화 필수

중점:
1. MedDRA 코드 변경 이력 감사 로그
2. 구버전 → 신버전 마이그레이션 중 데이터 유실 없는지
3. API 응답에 내부 코드 노출 없는지
4. 마이그레이션 롤백 시나리오
```

→ 결과 나오면 **PV 규제 관점 추가 검토 + 수용 가능 리스크 결정**

---

#### STEP 2~3. `/review` → `/ship`

**[인간 개입]** ASK 항목 결정, Dashboard 확인, PR 본문 검토

```
/review

MedDRA v27.0 → v27.1 업그레이드 PR 최종 리뷰.
1. 마이그레이션 스크립트 트랜잭션 처리
2. 구버전 코드 참조하는 기존 Case 데이터 처리 방식
3. validation 캐시 무효화 타이밍
4. 마이그레이션 전후 데이터 정합성 검증 쿼리

자동 수정 가능한 건 고치고, 판단 필요한 건 옵션 줘.
```

```
/ship

MedDRA v27.1 업그레이드 PR 올릴게.
PR 본문에: MedDRA 버전 명시, 마이그레이션 순서(DBA용), 롤백 방법, 영향 기능
```

---

#### STEP 4~5. `/land-and-deploy` → `/canary`

**[인간 개입]** 머지 최종 확인, CI 실패 원인 판단, **롤백 결정 (반드시 사람이)**

```
/land-and-deploy

PR 승인 났어. 머지하고 배포 확인해줘.
배포 후: 마이그레이션 스크립트 실행 성공 로그, validation 통과, 구버전 경고 노출 확인
```

→ /canary 실행 중 이상 감지 → **즉시 네가 롤백 여부 결정**

---

### SCENARIO 4 — 설계 / 아키텍처

**예시:** "E2B 검증 로직 프론트+백엔드 공유 패키지"

```
/office-hours → /plan-eng-review → /freeze → 구현 → /review → /ship → /retro
```

핵심 개입: `/plan-eng-review`에서 TypeORM이 core에 들어가지 않도록 의존성 방향을 직접 검증.

```
/plan-eng-review

@pvaas/e2b-validator 공유 패키지 아키텍처 설계해줘.
- Nx 모노레포, TypeORM은 backend에만
- 순수 TS core + 어댑터 분리 구조
- ICH E2B R3 필드 C.1.x, D.x, E.i.x 그룹
- 기존 backend 코드 점진적 마이그레이션 전략
CLAUDE.md 원칙 (TypeORM은 backend만) 반드시 지켜.
```

→ 구조도 제안하면 **TypeORM 의존성 방향 직접 검증 후 승인**

---

## 8. 결과물 직접 확인하는 법

```bash
# design doc (/office-hours 결과)
cat ~/.gstack/projects/safety-db/design-doc.md

# 테스트 플랜 (/plan-eng-review 결과)
cat ~/.gstack/projects/safety-db/plan.md | grep -A 20 "## Test Plan"

# Review Readiness 상태
cat ~/.gstack/projects/safety-db/plan.md | grep -A 10 "GSTACK REVIEW REPORT"

# 최근 QA 리포트
ls -lt .gstack/qa-reports/ | head -5

# Greptile false positive 이력
cat ~/.gstack/greptile-history.md

# 이번 주 retro 트렌드
cat .context/retros/2026-W14.json | jq '.test_ratio'

# 전역 설정
cat ~/.gstack/config.yaml
```

---

## 9. 프롬프팅 원칙

### 원칙 1: 컨텍스트를 먼저 줘라

```
# ❌ 나쁜 예
/review

# ✅ 좋은 예
/review

E2B XML 생성 기능 구현 완료.
KAERS 전송 전 마지막 단계라서 데이터 유실이 제일 중요해.
N+1 쿼리랑 트랜잭션 경계 집중적으로 봐줘.
```

### 원칙 2: AI 자율 행동 범위를 명시해라

```
# 자동 수정 허용
자동 수정 가능한 건 바로 고치고, 판단 필요한 건 옵션 보여줘.

# 리포트만 원할 때
코드 수정은 하지 마, 리포트만 해줘.

# 특정 모듈만 허용
integration 모듈만 수정 가능, 다른 모듈은 읽기만.
```

### 원칙 3: 순서를 지켜라

```
# ❌ 자주 하는 실수
구현 → /ship               (리뷰 없이 배포)
구현 → /review             (/plan-eng-review 없이 구현)

# ✅ 올바른 순서
/office-hours → /plan-eng-review → 구현 → /review → /ship
```

### 원칙 4: proactive 모드 자동 라우팅

| 이 말을 하면 | 자동 연결 스킬 |
|---|---|
| "아이디어인데", "이거 만들 가치 있어?" | `/office-hours` |
| "스코프 다시", "더 크게" | `/plan-ceo-review` |
| "아키텍처 잡아줘", "설계 검토해줘" | `/plan-eng-review` |
| "왜 이게 안 돼", "500 에러 남" | `/investigate` |
| "이거 동작해?", "테스트해줘" | `/qa` |
| "리뷰해줘", "diff 봐줘" | `/review` |
| "PR 올려", "배포해" | `/ship` |
| "문서 업데이트해줘" | `/document-release` |
| "이번 주 회고" | `/retro` |
| "디자인 봐줘" | `/design-review` |

---

## 10. 한눈에 보는 흐름 (인간 개입 포함)

```
신규 기능 개발
  /office-hours           → [인간] 방향 선택, doc 승인
    → /plan-eng-review    → [인간] 아키텍처 결정, 테스트 매트릭스 승인  ← 필수 게이트
      → /freeze           → [인간] 경로 직접 지정
        → 구현             → [인간] 막히는 분기점 판단
          → /review       → [인간] [ASK] 항목마다 도메인 판단
            → /ship       → [인간] Dashboard 확인, PR 본문 검토

버그 디버깅
  "be careful"            → [인간] 이후 파괴적 명령마다 Y/N
    → /investigate        → [인간] 범위 힌트, 원인 승인, 중단 시 재설정
      → 수정              → [인간] 픽스 방식 결정
        → /qa-only        → [인간] 규제 케이스 누락 검토
          → /unfreeze     → [인간] 완료 타이밍 판단

리뷰 / 배포
  /cso                    → [인간] 규제 맥락 보완, risk acceptance
    → /review             → [인간] [ASK] 항목 결정, FP 신중하게 확정
      → /ship             → [인간] Dashboard + PR 본문 최종 확인
        → /land-and-deploy → [인간] 머지 확인, CI 실패 판단
          → /canary       → [인간] ★롤백 결정 (절대 AI에게 맡기면 안 됨)

설계 / 아키텍처
  /office-hours           → [인간] 방향 검증, doc 승인
    → /plan-eng-review    → [인간] 패키지 구조 + 의존성 방향 결정
      → /freeze
        → 구현
          → /review       → [인간] 아키텍처 준수 최종 확인
            → /ship
              → /retro    → [인간] 팀 피드백, 개선 목표 결정
```

---

## 11. 자주 묻는 것들

**Q. `/plan-ceo-review`는 언제 써?**
버그픽스·인프라 작업엔 안 써도 됨. 사용자 경험에 영향 주는 신규 기능이나 스코프 결정 필요할 때만. `/plan-eng-review`만 필수 게이트.

**Q. `/investigate` vs `/review` 차이?**
`/investigate`는 이미 발생한 버그 원인 규명. 자동 freeze 포함. `/review`는 아직 발생 안 한 잠재적 버그 사전 발굴.

**Q. `/qa` vs `/qa-only` 차이?**
`/qa`는 버그 발견 시 코드도 수정. `/qa-only`는 리포트만. QA팀에 넘길 때 `/qa-only`.

**Q. `/careful`이 안 켜지는데?**
slash 커맨드 아님. `"be careful"` 이라고 자연어로 말하면 됨.

**Q. [ASK] 항목이 너무 많이 나와서 번거롭다.**
CLAUDE.md에 팀 원칙을 더 구체적으로 써두면 줄어듦.
"race condition은 무조건 지금 수정" 같은 원칙을 추가하면 비슷한 케이스는 자동 처리됨.

**Q. 스킬이 안 보이거나 작동 안 할 때?**
```bash
cd ~/.claude/skills/gstack && ./setup
# 그래도 안 되면 CLAUDE.md에 gstack 섹션 있는지 확인
```

**Q. `/review`가 너무 약한 것 같은데?**
diff 크기에 따라 자동 조절. 대규모 변경(200줄+)은 4-pass.
Codex CLI 설치 시 강도 올라감: `npm install -g @openai/codex`

**Q. plan.md Eng Review가 오래됐는데 /ship이 안 될 때?**
```bash
~/.claude/skills/gstack/bin/gstack-config set skip_eng_review true
# 또는 /plan-eng-review 다시 실행해서 CLEAR 갱신
```