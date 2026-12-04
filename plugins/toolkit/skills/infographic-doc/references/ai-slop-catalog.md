> **How this file is used by the infographic-doc (adapter note).**
> This file is the skill's authority for **writing slop (Part 1)** and **code slop (Part 3)**, plus a short
> **design delta (Part 2)** covering the tells the contrast gallery doesn't show. The primary design-slop
> reference is `infographic-patterns.md` **Part B** (contrast pairs), and shell readability is **Part D** —
> read those for design, read this for prose and code. The **Generator** reads it to AVOID slop in the title,
> headings, prose, and inline code; the **Evaluator** reads it to DETECT slop (probe 2).
>
> **Cluster principle (how to judge, not a checklist):** one tell = suspicion, a cluster of 2+ in the same
> view/channel = confirmed → anti-slop hard-gate FAIL. A single isolated tell is a deduction/flag, not an
> automatic FAIL, UNLESS it is egregious (purple/indigo gradient hero, emoji headings/bullets, fabricated
> stats, "단순한 X가 아니라 Y", 사회자 멘트 like "지금부터 살펴보겠습니다").
>
> **Scope caveat (critical — do not fight the skill's identity):** the WRITING-slop checks in Part 1
> (em dash 남발, 가운뎃점 나열, 화살표 → 남발) apply to **body prose only** — titles, headings, sentences,
> captions, glosses. They do **NOT** apply to the internal notation of a visualization: arrows inside a
> flowchart/sequence diagram, `A → B` on a diagram edge, or `·`-separated axis labels are legitimate
> infographic vocabulary, NOT prose slop. Judge prose as prose; judge diagrams as diagrams.

---

# AI Slop 카탈로그 — 글쓰기 · 코드 (+ 디자인 델타)

**슬롭이 생기는 근본 원인**: LLM은 다음에 올 것을 통계적으로 추측한다. 결과물은 훈련 데이터의 "통계적 평균" — 가장 넓은 경우에 적용되는 가장 무난한 선택 — 으로 수렴한다. 그래서 특정 단어(delve), 특정 색(인디고 그라디언트), 특정 레이아웃(3열 피처 카드)이 반복된다. 게다가 슬롭은 자기강화된다: AI가 만든 결과물이 다시 훈련 데이터에 들어가면서 다음 세대 모델은 그 패턴을 더 "정상"으로 학습한다.

**판별 주의**: 개별 신호는 확률적 지표일 뿐 증거가 아니다. em dash 하나, 이모지 하나로 단정할 수 없다. 하지만 "하나 보이면 의심, 같은 화면에 둘 보이면 확정"이 실무 감각이다.

---

## Part 1. 글쓰기 슬롭

### 1.1 장식용 기호·문장부호

| 패턴 | 설명 | 교정 |
|---|---|---|
| **em dash(—) 남발** | "ChatGPT dash"라 불릴 정도로 가장 유명한 tell. 세미콜론·콜론·쉼표의 엄격한 규칙을 회피하는 통계적 지름길 | 쉼표, 마침표, 괄호로 대체. 본문에 2개 이상이면 정리 |
| **가운뎃점(·) 나열** | "기획·디자인·개발"처럼 명사를 ·로 압축 나열. 한국어 AI 글에서 특히 잦음 | 쉼표로 풀거나 문장으로 서술 |
| **화살표(→) 남발** | "A → B → 결과" 식 축약. 설명 대신 도식으로 도피 | 완전한 문장으로 서술 ("A를 하면 B가 되고, 결과적으로…") |
| **불릿 기호 장식** (✅ ❌ ⭐ 💡 🔥 👉) | 불릿 포인트를 이모지로 대체. 체크마크·로켓이 있으면 AI 글일 확률이 매우 높음 | 일반 불릿(-) 또는 번호. 이모지 전면 제거 |
| **커리 따옴표(" ")** | ChatGPT가 직선 따옴표(" ") 대신 자동 삽입 | 문서 컨벤션에 맞게 통일 |
| **말줄임표(…) / '...'** | 극적인 여운 연출용 남발 | 문장을 끝맺는다 |
| **볼드 남발** | 강조가 필요 없는 구절까지 기계적으로 **볼드** 처리. 한 문단에 여러 개 | 강조는 문단당 0~1개. 대부분 제거해도 의미 동일 |
| **문단 중간 색상/하이라이트 키워드** | 본문 한가운데 색 입힌 단어, 형광펜 밑줄 | 평문으로. 강조는 문장 구조로 |

### 1.2 상투 어휘 (AI vocabulary)

**영어 고빈도 단어** — 2023년 이후 출현 빈도가 폭증한 단어들. 헬싱키대 연구에서 delve, foster는 ChatGPT 출시 후 10배 이상 증가:

> delve, tapestry, testament, pivotal, crucial, intricate, landscape(추상명사), showcase, underscore, highlight(동사), foster, garner, vibrant, enduring, interplay, elevate, leverage, seamless, robust, comprehensive, boasts, realm, embark, journey(비유), navigate(비유), unlock, harness, illuminate, bolster, meticulous

**모델 세대별 변천** (Wikipedia Signs of AI writing 기준):

| 시기 | 대표 어휘 |
|---|---|
| 2023~2024 중반 (GPT-4) | delve, tapestry, testament, intricate, pivotal |
| 2024 중반~2025 중반 (GPT-4o) | align with, fostering, showcasing, vibrant |
| 2025 중반~ (GPT-5) | emphasizing, enhance, highlighting, showcasing |

**한국어 상투 표현**:

> "물론입니다", "확실히", "좋은 질문입니다", "다음 사항에 유의하세요", "~을 살펴보겠습니다", "명확히 말씀드리겠습니다", "핵심을 찔렀어", "중요한 건 이거예요", "~라고 할 수 있습니다", "매우/굉장히/정말로", "따라서/그러므로"(과다), "혁명적인 OOO", "마법 같은 OOO"

### 1.3 문장 구조 패턴

| 패턴 | 예시 | 교정 |
|---|---|---|
| **"단순한 X가 아니라 Y" (not just X, but Y)** | "이것은 단순한 도구가 아니라 패러다임의 전환입니다" | 대비 구조를 버리고 Y만 직접 서술 |
| **꼬리 부정(tailing negation)** | "선택지는 항목에서 나온다. 추측은 없다." | 완전한 절로 다시 쓰기 |
| **3개 나열 강박 (rule of three)** | "혁신, 영감, 인사이트를 제공합니다" | 실제 개수만큼만. 2개면 2개 |
| **가짜 범위 (false range)** | "빅뱅의 특이점부터 암흑물질의 춤까지" | 실제 항목을 나열 |
| **-ing 껍데기 분석** | "~하며, 이는 ~을 강조하며(highlighting), ~을 반영합니다(reflecting)" | 주장+근거의 독립 문장으로 분리 |
| **be동사 회피 (copula avoidance)** | "serves as", "stands as", "represents" / "~로 기능합니다", "~를 자랑합니다" | "이다/있다"로 단순화 |
| **동의어 순환 (elegant variation)** | 주인공 → 중심 인물 → 그 영웅 → 해당 캐릭터 | 같은 대상은 같은 단어로 |
| **하이픈 복합어 남발** (영문) | data-driven, high-quality, cross-functional, end-to-end 를 한 치의 누락 없이 일관 하이픈 처리 — 사람은 이렇게 균일하지 않다 | 흔한 조합은 하이픈 없이. 기술 용어만 유지 |
| **경구체 카피 (aphoristic cadence)** | "Not a feature. A platform." 짧은 반박 문장으로 섹션 마무리 | 한 번은 허용, 반복되면 tell |
| **수동태·주어 생략** | "설정 파일 불필요. 결과는 자동 보존됨." | 능동태, 주어 명시 |
| **균일한 문장 리듬** | 모든 문장이 비슷한 길이·구조 (낮은 perplexity/burstiness) | 길이와 구조에 변화. 짧은 문장도 섞기 |

### 1.4 내용 패턴

| 패턴 | 신호 | 교정 |
|---|---|---|
| **의미 부풀리기** | "pivotal moment", "broader movement", "지대한 영향", "~의 초석" — 사소한 사실에 역사적 의미 부여 | 사실만 서술 |
| **홍보 톤** | "nestled", "breathtaking", "vibrant", "풍부한 문화유산", "아름다운 자연" | 중립 서술. 형용사 근거 요구 |
| **모호한 인용 (weasel words)** | "전문가들은 말한다", "업계 보고서에 따르면", "많은 이들이" | 구체적 출처(누가, 언제, 어디서) |
| **저명성 강박** | 언론 노출·팔로워 수 나열 | 실제 내용 있는 인용 하나로 |
| **"과제와 전망" 공식 섹션** | "Despite these challenges... continues to thrive" | 구체적 사건·날짜·조치로 대체 |
| **낙관적 마무리** | "미래는 밝다", "기대되는 행보" | 구체적인 다음 계획 또는 그냥 끝내기 |
| **과잉 헤징** | "~일 수도 있다고 볼 여지가 있을 수 있다" | 한 번만 한정 |
| **필러 문구** | "in order to", "~라는 점에 주목할 필요가 있다", "현시점에서" | 삭제하거나 압축 |
| **권위 연출 문구** | "The real question is", "at its core", "본질적으로", "진짜 중요한 것은" | 그냥 요점을 말한다 |
| **사회자 멘트 (signposting)** | "Let's dive in", "지금부터 알아보겠습니다", "본격적으로 살펴보죠" | 예고 없이 바로 내용 시작 |
| **지식 컷오프 잔재** | "as of my last update", "구체적 정보가 제한적이지만" | 사실 확인 후 단정 서술 |
| **근거 없이 뜨는 추상어** | "중요하다", "시사한다"가 사례 없이 반복 | "그래서 구체적으로 뭔데?"에 답하기 |

### 1.5 서식 패턴

| 패턴 | 설명 | 교정 |
|---|---|---|
| **인라인 헤더 리스트** | `- **사용자 경험:** 사용자 경험이 개선되어…` — 볼드 라벨+콜론+라벨 반복 서술 | 흐르는 문장으로 통합 |
| **이모지 헤딩** | `## 🚀 시작하기`, `### 💡 핵심 인사이트` | 이모지 제거 |
| **Title Case 헤딩** | "Strategic Negotiations And Global Partnerships" | 문장식 대문자(영문) / 자연스러운 한국어 |
| **파편화된 헤더** | 헤딩 직후 헤딩을 되풀이하는 한 줄 문단("속도는 중요하다.") | 워밍업 문장 삭제, 본론 바로 |
| **과도한 구조화** | 3문단이면 될 글에 헤딩 5개, 표 2개, 불릿 20개 | 산문 우선. 표는 열거 가능한 사실에만 |
| **모든 답변이 리스트** | 서술형 질문에도 번호 리스트로 응답 | 질문 유형에 맞는 형식 |

### 1.6 챗봇 대화 잔재

- "I hope this helps!", "Let me know if...", "물론입니다!", "도움이 되셨길 바랍니다" — 대화용 문구가 콘텐츠에 그대로 남은 것
- 아첨 톤: "Great question!", "You're absolutely right!", "핵심을 찌르셨네요"
- 면책 습관: "AI로서 저는...", "일반적으로 권장되는 바에 따르면"
- 문법적 완벽함: 오탈자·비문이 전혀 없는 긴 글은 그 자체로 의심 신호 (사람 글은 사소한 흠이 있다)
- 집요한 균형: 모든 주장에 "하지만 반대 의견도 있다"를 기계적으로 붙여 아무 입장도 없는 글

### 1.7 한국어 특화 패턴

| 패턴 | 설명 |
|---|---|
| **번역투** | "~에도 불구하고", "~을 제공합니다", "~하는 것을 가능하게 합니다", "심층적으로 들여다보면"(delve 번역) |
| **"단순한 A를 넘어(서) B"** | 나무위키에 밈 문서("와... 너 정말, **핵심을 찔렀어.**")가 생길 정도로 유명한 국내 대표 tell |
| **존댓말/반말 혼용** | "응.", "봤어." 같은 반말이 존댓말 문단에 섞임 |
| **~죠/~거든요 남발** | 친근함 연출용 구어체 어미의 기계적 반복 |
| **부사 과다** | "매우", "정말", "굉장히", "-이/-히" 부사 중첩 |
| **기계적 사물 존대** | "제품이 출시되셨습니다" 류 과잉 존대 |
| **AI식 대비 문장** | AI: "뛰어난 편의성을 제공함에도 불구하고 다소 무거운 무게를 가지고 있습니다" ↔ 사람: "써보니 편한데 생각보다 좀 무겁더라" |

### 1.8 채널별 슬롭 (workslop 계열)

같은 글쓰기 슬롭이 채널별로 이름을 얻었다. 공통 본질: **"좋은 작업물처럼 보이지만 과제를 실제로 진전시킬 알맹이가 없어, 일의 부담을 받는 사람에게 떠넘기는 콘텐츠"** (Stanford Social Media Lab × BetterUp, HBR 게재 정의). 학습 문서에서 가장 자주 나타나는 형태는 **content slop** — 뻔한 오프너, 무출처 통계, 위키 수준 정의를 인사이트처럼 포장, 경험 없는 보편 조언. 슬라이드·메시지·소셜 장문에도 각각 workslop / message-slop / LinkedIn slop이라는 이름이 붙었고 신호는 같다: 너무 매끈하고, 너무 균일하고, 알맹이가 없다.

---

## Part 2. 디자인 슬롭 — 델타 (Part B가 다루지 않는 tell)

> 디자인 슬롭의 1차 기준은 `infographic-patterns.md` **Part B**(대조 쌍: 히어로 / 불릿 / 3열 카드 / 팔레트 /
> 장식 / 타이포그래피 / 프로세스)이고, 셸 가독성은 **Part D**다. 여기에는 Part B의 7개 쌍에 없는 tell만
> **이름과 신호**로 적는다 — 교정 방법은 Part B의 non-slop 쪽이 이미 가르친다.
>
> 실측 근거 (Show HN 랜딩페이지 1,590개 자동 감사, 2025): 다크 테마 고정 34%(단일 tell 1위), 그라디언트 배경
> 27%, 아이콘 카드 그리드 22%. 전체의 22%가 heavy slop(패턴 4개 이상).

| 영역 | tell (Part B 밖) |
|---|---|
| 색 | 그라디언트 텍스트(`background-clip:text` 무지개 헤드라인) · 순수 #000/#fff 무보정 · 프레임워크 기본 시맨틱 컬러(상태색이 전부 Tailwind blue/amber/green/red -50 배경 + -600 텍스트) · 단일 색조 알림 박스(보더·텍스트·배경이 같은 색 투명도 차이뿐) |
| 타이포 | Inter 만능주의("LLM 시대의 Helvetica") · 이탤릭 세리프 강조 단어(산세리프 헤드라인에 한 단어만 *이탤릭 세리프* — "디자인계의 em dash") · 거대 히어로 헤드라인 · ALL-CAPS 남용 · 뭉갠 letter-spacing · 장식용 취소선/형광펜 |
| 레이아웃 | 센터 정렬 히어로 + H1 위 필 뱃지("✨ Now in Beta") · **왼쪽 세로선 강조 카드(side-stripe)** — 글의 em dash만큼 확실한 tell · 아이콘 타일 피처 카드(색 배경 둥근 사각형 안 아이콘) · 카드 속 카드 · 과도한 border-radius(작은 카드에 24px+) · 헤어라인 보더 + 넓은 그림자 동시 사용 · **가짜 스탯 트리오**("10k+ Users / 99.9% Uptime") · **넘버링 섹션(01/02/03)** 순서 없는 섹션에 · **섹션마다 eyebrow/kicker 라벨**("FEATURES", 특히 라벨-좌/제목-우 2열 배치) · 균일 spacing(모든 gap이 같은 토큰이라 근접성이 의미를 잃음) · **상태 뱃지 스팸**("New", "🔥 Popular") |
| 장식 | 이모지 아이콘(✨🚀⚡ 을 스텝/피처 아이콘으로) · 아이콘 틴트 타일(모든 아이콘이 옅은 동색 사각형 안) · 아이콘 라이브러리 혼용 · AI 일러스트 룩(관절 없는 블롭 인체, Midjourney 대칭 조명) · CSS로 그린 가짜 브라우저 바/폰 프레임/터미널 창 |

### 2.5 모션

| 패턴 | 설명 | 교정 |
|---|---|---|
| **transition-all** | 모든 속성이 애니메이션 (포커스 링까지) | 속성 명시 |
| **만능 hover:scale-105** | 모든 카드가 호버에 확대+그림자+색+이동 동시 발동 | 요소당 신호 하나 |
| **바운스/엘라스틱 이징** | 버튼·모달·툴팁의 통통 튀는 오버슈트 | ease-out 계열. 오버슈트는 물리적 상호작용(드래그 릴리즈)에만 |
| **전 섹션 스크롤 페이드인** | 모든 섹션이 뷰포트 진입 시 fade-up — 페이지가 영원히 안 가라앉음 | 첫 로드에 한 번만 오케스트레이션 |
| **호버 그라디언트 애니메이션** | 배경 그라디언트가 색공간을 이동 | 제거 또는 즉시 단색 전환 |
| **커서 팔로워 도트** | 포인터를 따라다니는 지연 점 | 제거 |
| **일시정지 없는 자동 캐러셀** | WCAG 2.2.2 위반 | 수동 전환 또는 pause-on-hover/focus |
| **축하 토스트** | 눈에 보이는 저장에 "저장 완료! 🎉" | 침묵. 토스트는 실패·비가시 효과에만 |
| **이미지 호버 확대/회전** | 모든 이미지가 호버에 scale/rotate | 이미지는 가만히 |
| **layout 속성 애니메이션** | width/height/margin/padding 애니메이션 — 매 프레임 리플로우로 버벅임 | transform/opacity로 |
| **가역 액션에 확인 모달** | 한 줄 삭제에도 "정말 삭제하시겠습니까?" | 낙관적 실행 + Undo. 모달은 비가역 액션에만 |

### 2.6 UI 카피

- **지어낸 지표**: "10× faster", "trusted by 50,000+ teams", "+47% conversion" — 사용자가 준 적 없는 숫자를 stat 슬롯 채우려 날조. 날조된 숫자 하나가 페이지 전체의 신뢰를 무너뜨림
- **마케팅 버즈워드**: streamline, empower, supercharge, world-class, enterprise-grade / "혁신적인", "차세대", "올인원"
- **플레이스홀더 이름**: Jane Doe, John Smith / 스타트업 클리셰 네이밍: Acme, Nexus, Pulse, Seamless
- **중복 UX 라이팅**: 라벨 + 서브라벨 + 헬퍼 + 힌트가 같은 말 반복

### 2.7 진화형 슬롭 (2세대, 2025~2026)

1세대 슬롭(보라 그라디언트)을 피하라고 학습한 모델들이 수렴한 새 기본값들. "슬롭을 피한 모양" 자체가 새 슬롭이 됨:

- **Tasteful Terminal**: 모노스페이스 폰트 + near-black + 웜 액센트 하나 + ASCII 아트. "세련된 개발자 감성"의 새 템플릿
- **Editorial Dashboard**: 운영 화면에 세리프 "Good evening" 인사말, 잡지풍 스탯 숫자 — 매거진 코스프레
- **Instrument Serif / Space Grotesk / Geist 반사작용**: "Inter는 슬롭이니까"의 대체재로 수렴
- **크림/베이지 + 세리프**: "따뜻하고 고급스러운" 요청의 자동 응답
- 교훈: 특정 스타일이 아니라 **무근거 수렴**이 슬롭이다. 어떤 선택이든 "이 브리프여서 이 선택"이라는 근거가 없으면 슬롭

---

## Part 3. 코드 슬롭

### 3.1 코드

| 패턴 | 설명 |
|---|---|
| **과잉 주석** | 코드가 이미 말하는 것을 되풀이하는 튜토리얼식 주석 ("// i를 1 증가시킨다"). 실측: AI 파일은 사람 파일보다 주석 비율이 유의하게 높음 |
| **방어적 보일러플레이트** | 신뢰된 입력에도 try/catch, null 체크, 검증 코드 도배. 에러를 조용히 삼키는 catch |
| **성급한 추상화** | 10줄이면 될 문제에 추상화 레이어. 한 번만 쓰이는 헬퍼 함수 |
| **중복 코드** | 같은 문제를 파일마다 다시 구현 (GitClear: AI 도입 후 중복 블록 4~8배 증가, 리팩토링 60% 감소) |
| **빈 함수·가짜 구현** | 시그니처와 docstring만 있고 본체는 TODO/pass |
| **로그 남발** | console.log/print 디버깅 잔재 |
| **as-any 캐스트, dead code** | 타입 시스템 우회, 도달 불가 코드 |
| **일관성 없는 스타일** | 파일의 기존 컨벤션과 다른 네이밍·주석 밀도 (갑자기 다른 사람이 쓴 듯한 구간) |

### 3.2 커밋·PR·문서

| 패턴 | 설명 |
|---|---|
| **이모지 커밋/PR** | "✨ feat: Add amazing new feature 🚀" |
| **장황한 PR 설명** | 변경 3줄에 요약·배경·테스트 계획 30줄. 자기 요약 강박 |
| **README 슬롭** | `## 🚀 Features` 이모지 섹션 헤더 + 뱃지 벽. 사람이 쓴 README의 이모지 밀도는 0에 수렴 |
| **문서 인플레이션** | 사소한 유틸에 아키텍처 문서 |
| **테스트 생략 또는 무의미 테스트** | 요청 없으면 테스트 생략, 혹은 항상 통과하는 테스트 |

핵심 진단: **슬롭 코드는 틀린 게 아니라 과잉 작성된 것**. 컴파일 되고, 린트 통과하고, 그럴듯해 보이지만 — 너무 따뜻하고, 너무 균형 잡혀 있고, 스스로를 요약하려는 강박이 있다. 걷어내면 더 짧고 더 좋아진다.

이 스킬에서 특히 중요한 이유: 문서가 **가르치는** 코드는 학습자가 모델로 삼는다. 슬롭 코드를 가르치면 슬롭 습관을 가르치는 것이다.

---

## Part 4. 빠른 감사 체크리스트

### 글 (10초 스캔)
- [ ] em dash(—), 가운뎃점(·), 화살표(→) 밀도 — 산문에서만
- [ ] 이모지 불릿/헤딩 (✅🚀💡)
- [ ] 볼드 남발, **라벨:** 설명 리스트
- [ ] "단순한 X가 아니라 Y" / "not just"
- [ ] 3개 나열 강박
- [ ] delve급 상투 어휘, 번역투
- [ ] "전문가들은", "~들에 따르면" 무출처 인용
- [ ] 사회자 멘트("살펴보겠습니다")와 낙관적 마무리
- [ ] 모든 문장이 같은 리듬, 문법적 완벽
- [ ] 챗봇 잔재 ("도움이 되셨길!")

### 디자인 (10초 스캔 — 자세히는 Part B / 셸은 Part D)
- [ ] 보라/인디고 그라디언트 (버튼·히어로·텍스트)
- [ ] 이유 없는 다크모드 + 네온 글로우
- [ ] Inter/Space Grotesk/Instrument Serif 반사작용
- [ ] 센터 히어로 + H1 위 필 뱃지
- [ ] 3열 아이콘-탑 피처 카드
- [ ] 왼쪽 세로 스트라이프 카드
- [ ] 이모지 아이콘, 상태 뱃지 스팸 (New/🔥)
- [ ] 카드 속 카드, 균일 spacing
- [ ] glassmorphism/오로라 블롭/부유 오브
- [ ] 지어낸 스탯 ("10k+ users")

### 코드 (10초 스캔)
- [ ] 자명한 코드에 주석
- [ ] 과잉 try/catch, 삼켜진 예외
- [ ] 한 번 쓰는 헬퍼, 중복 구현
- [ ] 파일 내 스타일 급변 구간

---

## 원칙 요약

1. **슬롭 = 통계적 평균으로의 수렴.** 특정 색·단어·레이아웃이 나쁜 게 아니라, "왜 이 선택인가"에 답이 없는 게 나쁘다.
2. **개별 신호는 확률, 다발은 확정.** 하나 보이면 의심, 같은 화면에 둘이면 확인.
3. **tell은 이동한다.** delve(2023) → showcasing(2025), 보라 그라디언트(1세대) → tasteful terminal(2세대). 목록 암기보다 "무근거 기본값 감지" 감각이 오래간다.
4. **제거가 절반, 근거가 절반.** 장식을 걷어내는 것만으로 부족하고, 남는 모든 선택에 브리프 기반 이유가 있어야 한다.
