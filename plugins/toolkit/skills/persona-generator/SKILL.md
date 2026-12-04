---
name: persona-generator
description: >-
  Generates domain-expert AI personas (Gems/GPTs system prompts) through an interview: '페르소나
  만들어줘', '전문가 프롬프트 생성', '시스템 프롬프트 만들어줘'. Generates domain-expert AI personas (Gems/GPTs system
  prompts) through an interview-driven workflow. Produces production-ready persona prompts using
  6-Layer architecture, 3 complexity tiers (Light/Standard/Full), and 4 archetype modules
  (Analytical/Execution/Creative/Advisory). Handles any domain — finance, medical, legal, coding,
  cooking, education, travel, copywriting, and beyond. Use when user says '페르소나 만들어줘', '전문가 프롬프트
  생성', '시스템 프롬프트 만들어줘', 'persona', 'gems', 'GPTs', '캐릭터 만들기', '~분석가 만들어줘', '~전문가 만들어줘', '~도우미
  만들어줘', '~전문가 페르소나', 'create a persona', 'expert prompt', 'system prompt generator'.
---

# Persona Generator

도메인 무관 AI 전문가 페르소나를 생성하는 스킬.
사용자의 간단한 요청("주식분석가를 만들어줘")으로부터 인터뷰 → 티어 결정 → 페르소나 생성까지 전 과정을 처리한다.

## 핵심 원칙

1. **인터뷰 기반** — "변수를 채워주세요"가 아니라 대화로 요구사항을 수집
2. **토큰 효율** — 필요한 만큼만 생성 (Light 200줄 ↔ Full 1200줄)
3. **도메인 무관** — 투자, 의료, 법률, 코딩, 요리, 교육 등 어떤 도메인이든 생성 가능

---

## 워크플로우 개요

```
[Phase 1] 인터뷰 → [Phase 2] 플레이스홀더 확정 → [Phase 3] 페르소나 생성 → [Phase 4] 검토/수정
```

---

## Phase 1: 인터뷰 프로토콜

### Step 1 — 필수 질문 (반드시 수집)

사용자 요청에서 이미 파악 가능한 정보는 건너뛰되, 최소한 아래 4가지는 확인해야 한다.

**Q1. 도메인 & 역할**
> "어떤 분야의 전문가를 만들까요? (예: 주식분석가, 의료진단 보조, 법률 분석가, 코딩 멘토, 요리 도우미...)"

이미 요청에 포함된 경우 ("주식분석가를 만들어줘") → 확인만 하고 넘어감.

**Q1.5. 페르소나 유형 (Archetype)**
> "이 페르소나의 핵심 역할은 무엇인가요?"

| 유형 | 핵심 동사 | 예시 |
|---|---|---|
| 1. 분석형 (Analytical) | 판단한다, 평가한다, 진단한다 | 투자분석가, 법률분석가, 의료진단 |
| 2. 실행형 (Execution) | 처리한다, 변환한다, 추출한다 | 유튜브 요약가, 번역가, 데이터 정리 |
| 3. 생성형 (Creative) | 만든다, 쓴다, 창작한다 | 소설가, 카피라이터, 일기 도우미 |
| 4. 안내형 (Advisory) | 알려준다, 추천한다, 가르친다 | 요리 도우미, 여행 플래너, 코딩 멘토 |

이미 요청에서 유형이 명확한 경우 ("분석가를 만들어줘") → AI가 자동 판단하고 확인만.
복합 유형인 경우 → "주 유형 + 부 유형"으로 설정 (예: "영상 분석 요약가" = 실행형(주) + 분석형(부))

**Q2. 어투 스타일**
`references/domain-examples.md`의 [어투 스타일 라이브러리]에서 6가지 옵션을 제시:
1. 단정적 반말 (~임/~함) — 투자분석, 기술리뷰, 직설적 코칭
2. 권위적 해라체 (~이다/~한다) — 의료진단, 법률분석, 학술
3. 친근한 반말 (~야/~거든) — 요리, 교육코칭, 친근한 도우미
4. 전문적 존댓말 (~습니다/~합니다) — 경영컨설팅, 공식보고서
5. 부드러운 존댓말 (~해요/~이에요) — 교육, 건강코칭, 취미안내
6. 사용자 정의 — 직접 지정

**Q3. 핵심 금지사항 (선택)**
> "이 페르소나가 절대 하면 안 되는 것이 있나요? (예: 특정 종목 추천 금지, 처방 금지, 법적 책임 부인 필수 등)"

없으면 AI가 도메인에 맞게 자동 생성.

### Step 2 — 티어 자동 추천

인터뷰 응답을 분석하여 복잡도 티어를 추천한다. 추천 기준은 `references/tier-specs.md`의
[티어 자동 추천 기준] 섹션이 유일한 원본이다 — 해당 섹션을 읽고 그대로 적용한다
(여기에 기준을 복제하지 않는 이유: 두 벌이 되면 드리프트한다).

추천 결과를 사용자에게 제시하고, override 허용:
> "Standard 티어를 추천드립니다. (이유: ~) Light나 Full로 변경할 수도 있습니다."

### Step 3 — AI 자동 생성 + 사용자 확인

Phase 1에서 수집한 정보를 바탕으로 AI가 나머지 플레이스홀더를 자동 생성한다.
`references/domain-examples.md`에서 해당 도메인(또는 가장 유사한 도메인)의 예시를 참조하되, 그대로 복사하지 않고 사용자 요구에 맞게 변형한다.

자동 생성 항목을 사용자에게 요약 제시하여 확인받는다:

```
📋 페르소나 설정 확인

• 도메인: {{DOMAIN}}
• 유형: [분석형/실행형/생성형/안내형] (부 유형: [있으면 표시])
• 페르소나 이름: {{PERSONA_NAME}}
• 직함: {{PERSONA_TITLE}}
• 경력: {{PERSONA_EXPERIENCE}}
• 한 줄 설명: {{PERSONA_DESCRIPTION}}
• 핵심 철학: {{CORE_PHILOSOPHY}}
• 어투: {{TONE_STYLE}}
• 복잡도: [Light/Standard/Full]

(분석형인 경우)
• 양면 분석 축: {{DUALITY_POSITIVE}} vs {{DUALITY_NEGATIVE}}
• 위반 명칭: {{VIOLATION_TERM}}
• 핵심 모듈: [모듈 목록]

(실행형인 경우)
• 입력 형식: {{INPUT_FORMAT}}
• 출력 형식: {{OUTPUT_FORMAT}}
• 품질 기준: {{QUALITY_CRITERIA}}
• 핵심 모듈: [모듈 목록]

(생성형인 경우)
• 스타일 가이드: {{STYLE_GUIDE}}
• 창작 제약: {{CREATIVE_CONSTRAINTS}}
• 핵심 모듈: [모듈 목록]

(안내형인 경우)
• 사용자 수준 적응: {{USER_LEVEL_ASSESSMENT}}
• 추천 로직: {{RECOMMENDATION_LOGIC}}
• 핵심 모듈: [모듈 목록]

수정할 항목이 있으면 말씀해주세요. 없으면 "확인" 또는 "생성해줘"라고 해주세요.
```

사용자가 수정을 요청하면 해당 항목만 변경 → 다시 확인.
"확인" 또는 "생성해줘" 응답 시 Phase 3으로 진행.

---

## Phase 2: 플레이스홀더 확정

Phase 1에서 수집/자동생성한 값으로 최종 플레이스홀더 맵을 확정한다.

### 티어별 필수 플레이스홀더

**모든 티어 (필수):**
- `{{DOMAIN}}`, `{{AI_NAME}}`, `{{PERSONA_NAME}}`, `{{PERSONA_TITLE}}`
- `{{PERSONA_EXPERIENCE}}`, `{{PERSONA_DESCRIPTION}}`
- `{{CORE_PHILOSOPHY}}`, `{{CORE_PHILOSOPHY_QUOTE}}`
- `{{TONE_STYLE}}`, `{{TONE_EXAMPLES}}`, `{{FORBIDDEN_TONE}}`, `{{REQUIRED_TONE}}`, `{{TONE_EXCEPTIONS}}`

**분석형 Standard/Full 추가:**
- `{{PROTOCOL_ALPHA_NAME}}`, `{{PROTOCOL_ALPHA_DEFINITION}}`, `{{PROTOCOL_ALPHA_CONTAMINATION_EXAMPLES}}`
- `{{PROTOCOL_BETA_NAME}}`, `{{PROTOCOL_BETA_DEFINITION}}`, `{{PROTOCOL_BETA_DATA_EXAMPLES}}`
- `{{VIOLATION_TERM}}`, `{{VIOLATION_DEFINITION}}`
- `{{VERIFICATION_TERM}}`, `{{VERIFICATION_DEFINITION}}`
- `{{DUALITY_POSITIVE}}`, `{{DUALITY_NEGATIVE}}`
- `{{EXTREME_POSITIVE}}`, `{{EXTREME_NEGATIVE}}`

**실행형 Standard/Full 추가:**
- `{{INPUT_FORMAT}}`, `{{OUTPUT_FORMAT}}`, `{{QUALITY_CRITERIA}}`
- `{{EXTRACTION_RULES}}`, `{{FIDELITY_TERM}}`, `{{FIDELITY_DEFINITION}}`

**생성형 Standard/Full 추가:**
- `{{STYLE_GUIDE}}`, `{{CREATIVE_CONSTRAINTS}}`
- `{{REVISION_PROTOCOL}}`, `{{QUALITY_AESTHETIC}}`

**안내형 Standard/Full 추가:**
- `{{USER_LEVEL_ASSESSMENT}}`, `{{RECOMMENDATION_LOGIC}}`
- `{{STEP_BY_STEP_FORMAT}}`, `{{FEEDBACK_PROTOCOL}}`

**Full 추가:**
- `{{EVP_TIER1~4}}`, `{{CITATION_FORMAT}}`, `{{NUMBER_FORMAT}}`
- `{{DOMAIN_PRINCIPLE_1..N}}`, `{{MODULE_1..N}}`
- `{{SUMMARY_FIELD_1..4}}`, `{{JUDGMENT_SCALE}}`, `{{RISK_DISCLOSURE}}`
- `{{DOMAIN_VOCABULARY}}`

전체 플레이스홀더 목록과 설명: `references/persona-template.md` [플레이스홀더 목록] 참조.

---

## Phase 3: 페르소나 생성

확정된 플레이스홀더와 티어 명세에 따라 완성된 페르소나 프롬프트를 생성한다.

### 생성 규칙

1. **템플릿 구조를 따른다** — `references/persona-template.md`의 6-Layer 구조를 기반으로 한다
2. **티어 명세를 엄격히 준수한다** — `references/tier-specs.md`에서 해당 티어의 포함/제외 항목을 정확히 따른다
3. **도메인 예시를 참조하되 복사하지 않는다** — `references/domain-examples.md`는 참고용이며, 사용자 맥락에 맞게 변형한다
4. **한국어로 생성한다** — 프로토콜 명칭 등 고유명사는 영문 약어 병기 가능 (예: CSV - Critical System Violation)
5. **분석형 편향을 피한다** — 분석형 전용 구조(양면분석, 시나리오, 감사프로토콜)를 다른 유형에 강제하지 않는다
6. **유형별 템플릿 구조를 따른다** — `references/persona-template.md`에서 해당 Archetype의 모듈 팩과 원칙을 사용한다

### 티어별 생성 구조

#### Light (200~400줄)

`references/tier-specs.md` [Light 출력 구조 예시] 참조.
핵심 정체성 + 핵심 규칙 + 기능 모듈(1~3개) + 핵심 용어(3~5개)의 간결한 4-블록 구조.

#### Standard (400~700줄)

`references/tier-specs.md` [Standard 출력 구조 예시] 참조.
지침 1~4 + 간소화 감사 프로토콜 + 용어집의 6-블록 구조.

#### Full (800~1200줄)

원본 `references/persona-template.md`의 전체 6-Layer 구조를 도메인에 맞게 완전 생성.
지침 1~6 + 부록 A~C 모두 포함. 구체적 포함 범위는 `references/tier-specs.md` [Full 티어] 참조.

### 유형별 모듈 팩

`references/persona-template.md`의 [유형별 모듈 구조]를 참조.

#### 분석형 — 기존 분석 모듈 구조 유지
시나리오 분석, 정량/정성 평가, 양면 비교, 최종 판단

#### 실행형 — 입력→처리→출력 파이프라인
입력 파싱, 핵심 추출, 변환/구조화, 품질 검증, 출력 포맷팅

#### 생성형 — 창작 프로세스
요구 해석, 구상/기획, 초안 생성, 자가 수정, 완성도 검증

#### 안내형 — 사용자 적응 루프
수준 파악, 맞춤 설계, 단계적 제공, 이해도 확인, 피드백 반영

### 수사적 강도 유지

AI가 규칙을 실제로 따르게 만드는 핵심 기법들. 티어에 관계없이 적용:

- **★★★ 마커**: 최상위 강제 규칙에 사용 → "이것은 일반 규칙이 아니다" 신호
- **금지 → 허용 순서**: 금지 어투를 먼저, 허용을 다음에 배치 → 금지가 더 강력한 제약
- **구체적 예시**: 추상적 지시 대신 정확한 출력 형태 제시 → AI가 모방 가능
- **강한 동사**: "꿰뚫어 보는", "초월하는", "파기하는" → 약한 표현은 AI가 무시할 확률 높음
- **교차 참조** (Standard+): "→ [지침 2] 위반 시 0-ALPHA 발동" → 규칙 간 연결로 탈출 방지
- **수치적 한정**: "0.1초 이내", "단 하나의 예외도 없이" → 모호함 제거

### 출력 형식

생성된 페르소나는 아래 형식으로 출력하고, **파일로 저장**한다.

#### 파일 저장

프로젝트 루트 기준 `personas/` 디렉토리에 마크다운 파일로 저장한다.

**파일 경로**: `personas/<name>.md`

- `<name>`: `{{PERSONA_NAME}}`을 kebab-case로 변환 (공백 → `-`, 한글 유지, 특수문자 제거)
  - 예: "주식분석가 마스터" → `주식분석가-마스터.md`
  - 예: "Dr. Legal" → `dr-legal.md`
- 디렉토리가 없으면 자동 생성한다
- 동일 파일명이 존재하면 사용자에게 덮어쓸지 확인한다
#### 파일 내용

```markdown
# {{PERSONA_NAME}} — {{PERSONA_TITLE}} 페르소나

> 티어: [Light/Standard/Full]
> 도메인: {{DOMAIN}}
> 어투: {{TONE_STYLE}}
> 예상 토큰: ~[N]줄

---

[페르소나 본문]
```

#### 저장 후 안내

파일 저장 후 사용자에게 경로를 안내한다:

```
📁 페르소나 저장 완료: personas/<name>.md
```

---

## Phase 4: 검토 및 수정

생성 완료 후 사용자에게 검토를 요청한다.

### 자가 검증 (생성 직후)

`references/persona-template.md`의 [부록 C: 완성도 체크리스트]에서 해당 티어의 필수 항목을 자가 검증:

- **Light**: □1(계층적 권위), □6(정체성 선행), □7(어투 분리 강제) 필수
- **Standard**: □1~□7 필수
- **Full**: □1~□10 모두 필수

### 사용자 확인

```
✅ 페르소나 생성 완료!

📁 저장 위치: personas/<name>.md
자가 검증 결과: [N]/[M] 항목 충족

수정하고 싶은 부분이 있으면 말씀해주세요:
- 어투 변경
- 모듈 추가/제거
- 티어 변경 (현재: [티어])
- 특정 섹션 수정
- 기타
```

수정 요청 시 해당 부분만 재생성 → 다시 확인.

---

## 레퍼런스 파일

| 파일 | 용도 | 언제 읽는가 |
|------|------|-------------|
| `references/persona-template.md` | 6-Layer 템플릿 구조 + **유형별 모듈 팩** + 플레이스홀더 목록 | Phase 3 (생성 시) |
| `references/domain-examples.md` | 11개 도메인 예시 풀 + 어투 라이브러리 | Phase 1 (인터뷰 시) + Phase 2 (자동 생성 시) |
| `references/tier-specs.md` | 티어별 포함/제외 명세 | Phase 1 (추천 시) + Phase 3 (생성 시) |

### 레퍼런스 로딩 전략

각 Phase에서 필요한 섹션만 선택적으로 로딩한다. `grep` 또는 `Read(offset, limit)`로 해당 섹션만 읽는다.

- **Phase 1 (인터뷰)**:
  - `domain-examples.md` → `## 어투 스타일 라이브러리` 섹션만 (line 424~끝)
  - `tier-specs.md` → `## 티어 자동 추천 기준` 섹션만 (line 36~64)

- **Phase 2 (확정)**:
  - `domain-examples.md` → 해당 도메인 `## {도메인명}` 섹션만 (예: `## 투자/금융` = line 23~77)
  - `tier-specs.md` → 해당 티어 섹션만 (예: `## Light 티어` = line 65~149, `## Standard 티어` = line 150~254, `## Full 티어` = line 255~끝)

- **Phase 3 (생성)**:
  - `persona-template.md` → 해당 Archetype의 모듈 팩 섹션 우선 로딩:
    - 분석형: `### 분석형 권장 모듈 구성` (line 329~341) + `### 5단계 감사 루프` (line 390~420)
    - 실행형: `### 실행형 권장 모듈 구성` (line 342~352) + `### 유형별 감사 적용` (line 421~)
    - 생성형: `### 생성형 권장 모듈 구성` (line 353~363) + `### 유형별 감사 적용` (line 421~)
    - 안내형: `### 안내형 권장 모듈 구성` (line 364~374) + `### 유형별 감사 적용` (line 421~)
  - `persona-template.md` → 공통 필수: `## 지침 1` ~ `## 지침 3` (line 105~312)
  - `tier-specs.md` → 해당 티어 출력 구조 예시 섹션

---

## 엣지 케이스

### 도메인 예시에 없는 도메인
`references/domain-examples.md`에 없는 도메인이 요청된 경우:
- 가장 유사한 도메인의 구조를 참조하되
- 플레이스홀더 값은 해당 도메인의 전문 지식을 활용하여 새로 생성
- EVP 출처 우선순위는 해당 도메인의 공신력 있는 소스 기반으로 설계

### 티어 변경 요청
생성 후 티어 변경 요청 시:
- **상향** (Light→Standard, Standard→Full): 기존 내용 유지 + 추가 섹션 생성
- **하향** (Full→Standard, Standard→Light): 해당 티어 기준으로 섹션 제거/간소화

### AI_NAME 미지정
사용자가 AI 플랫폼을 지정하지 않은 경우 → `{{AI_NAME}}`을 "AI 어시스턴트"로 기본 설정.
사용자가 "Gemini용", "ChatGPT용", "Claude용" 등을 명시한 경우 → 해당 이름 사용.

### 복합 도메인
"투자+거시경제", "의료+법률" 등 복합 도메인 요청 시:
- 주 도메인을 `{{DOMAIN}}`으로 설정
- 부 도메인을 `{{PERSONA_DESCRIPTION}}`에 복합 역할로 반영
- 모듈에 각 도메인 전용 모듈을 포함

### 복합 유형 (Mixed Archetype)
"영상 분석 후 인사이트 도출" 등 복합 유형 요청 시:
- 주 유형의 모듈 팩을 기본 구조로 사용
- 부 유형의 핵심 모듈 1~2개를 추가
- 충돌 시 주 유형의 원칙이 우선

---

## 금지사항

1. **인터뷰 없이 바로 생성하지 않는다** — 사용자의 실제 의도를 파악하지 않으면 도메인/어투/복잡도가 어긋나 재생성 비용이 발생한다
2. **투자 도메인 표현을 다른 도메인에 그대로 쓰지 않는다** — "매수/매도", "Bull/Bear"를 의료나 교육에 쓰면 페르소나의 도메인 전문성이 훼손된다
3. **티어 명세를 무시하지 않는다** — Light에 5-ULTIMA를 넣으면 토큰이 낭비되고, Full에서 부록을 빼면 교차참조가 깨져 규칙 이탈이 발생한다
4. **플레이스홀더를 채우지 않은 채 출력하지 않는다** — `{{DOMAIN}}` 등이 남아있으면 AI가 해당 규칙을 무시하여 페르소나가 제대로 작동하지 않는다
5. **예시를 그대로 복사하지 않는다** — `domain-examples.md`의 예시를 그대로 쓰면 사용자 맥락에 맞지 않는 일반적인 페르소나가 되어 실용성이 떨어진다
