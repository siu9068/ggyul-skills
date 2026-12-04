# AI Slop 카탈로그 — 글쓰기부터 디자인, 코드까지

AI가 만든 티가 나는 모든 패턴("AI slop")의 총정리. 글쓰기, UI/웹 디자인, 코드·개발 산출물, 이미지까지 영역별로 "무엇이 tell인지 / 왜 그런지 / 어떻게 고치는지"를 담는다.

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

같은 글쓰기 슬롭이 채널별로 이름을 얻었다. 공통 본질: **"좋은 작업물처럼 보이지만 과제를 실제로 진전시킬 알맹이가 없어, 일의 부담을 받는 사람에게 떠넘기는 콘텐츠"** (Stanford Social Media Lab × BetterUp, HBR 게재 정의).

| 채널 | 이름 | 대표 신호 |
|---|---|---|
| 슬라이드·보고서·이메일 | **Workslop** | 매끈한 슬라이드, 긴 보고서, 과하게 압축된 요약, 맥락 없는 코드. 미국 직장인 40%가 최근 한 달 내 수신, 건당 해소에 약 2시간 소요 |
| Slack·DM·이메일 답장 | **Message-slop** | 너무 장황한데 너무 빨리 도착하는 답장. 사적 메시지 특유의 온기 없는 완결성 |
| LinkedIn·소셜 장문 | **LinkedIn slop** | 후킹 한 줄 → 살짝 역설적인 문장 → 정돈된 인사이트 3개 → 교훈 + CTA. 모든 문단 길이가 균일. 2024년 Originality.ai 조사 기준 영문 장문 포스트의 약 54%가 AI 생성 추정 |
| 커뮤니티·블로그 | **Content slop** | 뻔한 오프너, 무출처 통계, 위키 수준 정의를 인사이트처럼 포장, 경험 없는 보편 조언 |

---

## Part 2. 디자인 / UI 슬롭

> 실측 통계 (Show HN 랜딩페이지 1,590개 자동 감사, 2025): **다크 테마 고정 34%** (단일 tell 1위), **그라디언트 배경 27%**, **아이콘 카드 그리드 22%**. 전체의 22%가 heavy slop(패턴 4개 이상), 32%가 mild(2~3개). AI slop 사이트의 전환율은 정상 대비 **91% 낮다**는 조사도 있다.

### 2.1 색상

| 패턴 | 설명 | 교정 |
|---|---|---|
| **보라-파랑 그라디언트** | `#6366f1 → #a855f7` "VibeCode Purple". 가장 유명한 AI 미학. Tailwind 창시자가 "5년 전 모든 버튼을 indigo-500으로 만든 것"을 공개 사과했을 정도(훈련 데이터 오염의 근원) | 앵커 색 하나만. 히어로에 그라디언트 배경 금지 |
| **기본값 다크모드** | 요청 없이도 검은 배경 + 회색 본문 + 네온 액센트로 시작 | 콘텐츠와 브랜드에 맞는 선택 |
| **다크 + 글로우 액센트** | 어두운 배경 위 색깔 box-shadow 후광, "cyberpunk-by-default" | 밝기로 엘리베이션 표현. 그림자는 어둡고 타이트하게 |
| **그라디언트 텍스트** | `background-clip: text` 무지개 헤드라인 | 단색 잉크. 강조는 굵기·색·밑줄로 |
| **크림/베이지 "따뜻한" 팔레트** | amber/stone 워시 — "고급스러움"의 AI 기본값 (2세대 슬롭) | 의도한 팔레트에서 도출 |
| **순수 #000 / #fff** | 무보정 순흑·순백 배경 | 앵커 색조로 틴트 |
| **프레임워크 기본 시맨틱 컬러** | 상태 표시가 전부 blue/amber/green/red의 -50 배경 + -600 텍스트 (Tailwind 기본값 그대로) | 브랜드 팔레트로 상태색 재정의 |
| **단일 색조 알림 박스** | 보더·텍스트·배경이 같은 색상의 투명도 차이로만 구성된 상태 뱃지/알림 | 명도 대비 확보, 구조 요소로 구분 |
| **아슬아슬한 명암비** | 다크 테마 본문이 WCAG AA(4.5:1) 미달 — 심미가 아니라 기능 결함 | 대비 검증 도구로 확인 |

### 2.2 타이포그래피

| 패턴 | 설명 | 교정 |
|---|---|---|
| **Inter 만능주의** | Inter(또는 Roboto, Open Sans)를 디스플레이+본문 겸용. "LLM 시대의 Helvetica" | 개성 있는 디스플레이 + 정제된 본문 페어링 |
| **AI 단골 폰트 세트** | Space Grotesk, Instrument Serif, Geist, Manrope, Plus Jakarta Sans — 2세대 기본값들 | 덜 소모된 서체 탐색 |
| **이탤릭 세리프 강조 단어** | 산세리프 헤드라인에서 한 단어만 *이탤릭 세리프*로 — "디자인계의 em dash" | 헤딩은 roman. 강조는 굵기/색/밑줄 |
| **이탤릭 헤더 전반** | 헤딩 전체 이탤릭 디스플레이 | 위와 동일 |
| **평평한 위계** | 14~18px 사이에 모든 크기가 몰리고 위계는 회색 농도로만 구분 | 크기 대비 1.25배 이상, 단계 수 줄이기 |
| **거대 히어로 헤드라인** | 마케팅 문장 전체를 디스플레이 크기로 | 크기를 줄이거나 카피를 2~3단어로 |
| **ALL-CAPS 남용** | 섹션 라벨·본문의 대문자 고정 | 짧은 라벨에만 제한 |
| **뭉갠 letter-spacing** | 글자 형태가 무너질 정도의 타이트 트래킹 | 광학적 미세 조정만 |
| **UI에 디스플레이 세리프 오용** | Playfair, Lora를 UI 본문·버튼에 | 디스플레이는 디스플레이 자리에만 |
| **장식용 취소선/밑줄/형광펜** | 의미 없는 텍스트 데코 라인 | 제거 |

### 2.3 레이아웃·구조

| 패턴 | 설명 | 교정 |
|---|---|---|
| **센터 정렬 히어로 + 필 뱃지** | `min-height:100vh`, 전부 중앙 정렬, H1 위에 알약형 뱃지("✨ Now in Beta") 부유 | 뱃지 제거. 좌/우 편향 레이아웃. 히어로는 콘텐츠 높이만큼 |
| **3열 피처 카드 그리드** | 동일 크기 카드 3개 × (상단 아이콘 + 2줄 제목 + 3줄 본문). 모든 LLM이 방출하는 만능 템플릿 | 그리드 파괴: 열 폭·높이 변주, 아이콘 인라인화, 카드 자체 제거 |
| **왼쪽 세로선 강조 카드 (side-stripe)** | 카드 한쪽 모서리(주로 왼쪽)에 3~6px 색 보더. "글의 em dash만큼 확실한 디자인 tell" | 사면 헤어라인 보더, 무보더, 또는 제목 옆 작은 액센트 사각형. 비대칭 굵은 스트라이프 금지 |
| **아이콘 타일 피처 카드** | 색 배경 둥근 사각형 안 아이콘, 그 아래 제목 — "만능 AI 피처 카드 템플릿" | 아이콘을 제목과 나란히, 컨테이너 제거, 혹은 아이콘 생략 |
| **카드 속 카드** | 보더 컨테이너 안에 또 카드, 그 안에 마이크로 카드 | 컨테이닝 레이어 하나만. 여백·타이포·디바이더로 평탄화 |
| **과도한 border-radius** | 작은 카드에 24px+ 라운딩 — 모든 것이 물렁한 블롭化 | 카드 12~16px. 풀-필(pill)은 태그·버튼에만 |
| **헤어라인 보더 + 넓은 그림자 동시 사용** | 1px 보더와 퍼진 drop shadow가 한 요소에 — 엣지 정의와 소프트 엘리베이션 사이에서 결정 못 함 | 둘 중 하나만 선택 |
| **shadcn/ui 무보정 기본값** | AI 에이전트 복붙용으로 설계된 라이브러리라 무커스텀 산출물이 전부 같은 얼굴 | 컬러 토큰·radius·그림자 깊이 커스텀, 비기본 variant 선택 |
| **가짜 스탯 트리오** | "10k+ Users / 99.9% Uptime / 24/7 Support" — 방금 출시한 제품에 지어낸 숫자 배너 | 실제 수치만. 없으면 섹션 자체를 없앤다 |
| **넘버링 섹션 (01/02/03)** | 순서가 없는 섹션에 흐릿한 대형 서수 장식 | 진짜 순서가 있을 때만 |
| **섹션마다 eyebrow/kicker** | 모든 헤딩 위에 소형 대문자 트래킹 라벨("FEATURES", "01 · THE TOUR"). 특히 라벨-왼쪽/제목-오른쪽 2열 배치는 최상급 tell | 기본 OFF. 쓴다면 페이지당 1~2개, 세로 스택만 |
| **AI 내비게이션** | 로고 좌측 + 인라인 링크 4~5개 + CTA 버튼 우측 + 헤어라인 하단 보더 + 스티키. 장르 불문 동일 | 장르에 맞는 내비 형태 선택 (플로팅 필, 매스트헤드, 미니멀 등) |
| **AI 푸터** | Product/Company/Resources/Legal 4열 링크 + 소셜 아이콘 행 + 저작권 꼬리 | 사이트맵이 실재할 때만 열 구조. 아니면 한 줄/콜로폰형 |
| **템플릿 페이지 구조** | Hero → 피처 3개 → CTA → Footer의 무조건 반복 | 콘텐츠에서 구조 도출 |
| **균일 spacing** | 모든 gap/padding이 같은 토큰(gap-4, p-4) — 근접성이 의미를 잃음 | 관련 요소는 타이트하게, 섹션 간은 넉넉하게 |
| **상태 뱃지 스팸** | "New", "β Beta", "🔥 Popular" 알약 뱃지로 가짜 활기 연출 | 실제 상태 변화가 있는 항목에만 |

### 2.4 장식·그래픽

| 패턴 | 설명 | 교정 |
|---|---|---|
| **이모지 아이콘** | ✨🚀⚡🔥🎯✅ 를 피처 카드/내비/스텝 아이콘으로 사용. OS마다 다르게 렌더되고 아이콘 스트로크 보이스를 깨는 AI 기본값 | 아이콘 라이브러리 하나 선택, 커스텀 SVG, 또는 아이콘 자체 생략 |
| **목적 없는 glassmorphism** | 반투명 프로스트 유리 패널을 장식으로 도배 (2022 트렌드의 LLM 화석) | 실제 레이어링 문제 해결에만 |
| **오로라 블롭 / 메시 그라디언트** | 보라-핑크-시안 유기체 블롭이 히어로 뒤에서 유영 | 단색 표면, 또는 미세한 2-stop 그라디언트 + 그레인 |
| **부유하는 오브** | 히어로 뒤 흐린 색 원·3D 구체 — "여기 뭔가 필요해서 뭔가 넣음"의 신호 | 삭제. 타이포그래피 앵커로 대체 |
| **아이콘 틴트 타일** | 모든 아이콘이 옅은 동색 배경 사각형 안에 (파랑 위 연파랑…) | 타일 제거 또는 의미 있는 색 대비 |
| **아이콘 라이브러리 혼용** | Material + Heroicons + Lucide + 이모지가 한 페이지에 | 프로젝트당 한 라이브러리 |
| **AI 일러스트 룩** | 관절 없는 매끈한 블롭 인체, 눈 크기가 다른 두들 사람, Midjourney 대칭 조명 구도 | 실사진, 커스텀 SVG/CSS, 또는 일러스트 생략 |
| **블롭 마스코트 로고** | 모델이 그린 조잡한 "눈 달린 블롭" SVG를 실제 브랜드 마크로 | 진짜 로고 작업 |
| **가짜 UI 크롬 재드로잉** | CSS로 그린 가짜 브라우저 바(신호등 점 3개), 가짜 폰 프레임, 가짜 터미널 창 | 실제 스크린샷 + `<figure>`. 크롬은 사용자 환경에 이미 있다 |
| **Lottie 지름길** | 체크마크·스피너·로딩 도트를 커뮤니티 Lottie로 | CSS/SVG로 직접. Lottie는 최후 수단 |
| **정지 상태 3D (Three.js)** | 조작 불가능한 회전 오브젝트에 WebGL 번들 | 조작할 수 없으면 사진/SVG로 |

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
| **이미지 호버 확대/회전** | 모든 이미지가 호버에 scale/rotate | 이미지는 가만히. 필요하면 더 미묘한 신호 |
| **layout 속성 애니메이션** | width/height/margin/padding 애니메이션 — 매 프레임 리플로우로 버벅임 | transform/opacity로 |
| **가역 액션에 확인 모달** | 한 줄 삭제에도 "정말 삭제하시겠습니까?" | 낙관적 실행 + Undo 토스트. 모달은 비가역·파괴적 액션에만 |
| **소리 켜진 자동재생 비디오** | `muted` 없는 히어로 비디오 (브라우저가 차단하지만 의도 자체가 tell) | `autoplay muted loop playsinline` 4종 세트 |

### 2.6 UI 카피

- **지어낸 지표**: "10× faster", "trusted by 50,000+ teams", "+47% conversion" — 사용자가 준 적 없는 숫자를 stat 슬롯 채우려 날조. 날조된 숫자 하나가 페이지 전체의 신뢰를 무너뜨림
- **마케팅 버즈워드**: streamline, empower, supercharge, world-class, enterprise-grade / "혁신적인", "차세대", "올인원"
- **플레이스홀더 이름**: Jane Doe, John Smith / 스타트업 클리셰 네이밍: Acme, Nexus, Pulse, Seamless
- **중복 UX 라이팅**: 라벨 + 서브라벨 + 헬퍼 + 힌트가 같은 말 반복
- **"theater" 프레이밍**: 경쟁 대안을 "~은 연극일 뿐"이라 일축하는 생성 카피 틱

### 2.7 진화형 슬롭 (2세대, 2025~2026)

1세대 슬롭(보라 그라디언트)을 피하라고 학습한 모델들이 수렴한 새 기본값들. "슬롭을 피한 모양" 자체가 새 슬롭이 됨:

- **Tasteful Terminal**: 모노스페이스 폰트 + near-black + 웜 액센트 하나 + ASCII 아트. "세련된 개발자 감성"의 새 템플릿
- **Editorial Dashboard**: 운영 대시보드에 세리프 "Good evening" 인사말, 잡지풍 스탯 숫자 — 매거진 코스프레
- **Instrument Serif 반사작용**: "Inter는 슬롭이니까"의 대체재로 수렴
- **크림/베이지 + 세리프**: "따뜻하고 고급스러운" 요청의 자동 응답
- 교훈: 특정 스타일이 아니라 **무근거 수렴**이 슬롭이다. 어떤 선택이든 "이 브리프여서 이 선택"이라는 근거가 없으면 슬롭

---

## Part 3. 코드·개발 산출물 슬롭

### 3.1 코드

| 패턴 | 설명 |
|---|---|
| **과잉 주석** | 코드가 이미 말하는 것을 되풀이하는 튜토리얼식 주석 ("// i를 1 증가시킨다"). 실측: AI 파일은 사람 파일보다 주석 비율이 유의하게 높음 |
| **방어적 보일러플레이트** | 신뢰된 입력에도 try/catch, null 체크, 검증 코드 도배. 에러를 조용히 삼키는 catch |
| **성급한 추상화** | 10줄이면 될 문제에 추상화 레이어. 한 번만 쓰이는 헬퍼 함수 |
| **중복 코드** | 같은 문제를 파일마다 다시 구현 (GitClear: AI 도입 후 중복 블록 4~8배 증가, 리팩토링 60% 감소, 코드 churn 9배) |
| **빈 함수·가짜 구현** | 시그니처와 docstring만 있고 본체는 TODO/pass |
| **로그 남발** | console.log/print 디버깅 잔재 |
| **as-any 캐스트, dead code** | 타입 시스템 우회, 도달 불가 코드 |
| **일관성 없는 스타일** | 파일의 기존 컨벤션과 다른 네이밍·주석 밀도 (갑자기 다른 사람이 쓴 듯한 구간) |

### 3.2 커밋·PR·문서

| 패턴 | 설명 |
|---|---|
| **이모지 커밋/PR** | "✨ feat: Add amazing new feature 🚀" |
| **장황한 PR 설명** | 변경 3줄에 요약·배경·테스트 계획 30줄. 자기 요약 강박 |
| **README 슬롭** | `## 🚀 Features`, `## ✨ Overview` 이모지 섹션 헤더 + 뱃지 벽 + 비교표. 실증 연구상 사람이 쓴 README의 이모지 밀도는 0에 수렴 — 이모지 도배는 그 자체로 이탈 신호 |
| **문서 인플레이션** | 사소한 유틸에 아키텍처 문서. LICENSE/CODE_OF_CONDUCT만 고치는 슬롭 PR |
| **테스트 생략 또는 무의미 테스트** | 요청 없으면 테스트 생략, 혹은 항상 통과하는 테스트 |

핵심 진단: **슬롭 코드는 틀린 게 아니라 과잉 작성된 것**. 컴파일 되고, 린트 통과하고, 그럴듯해 보이지만 — 너무 따뜻하고, 너무 균형 잡혀 있고, 스스로를 요약하려는 강박이 있다. 걷어내면 더 짧고 더 좋아진다.

---

## Part 4. 이미지·영상 슬롭 (요약)

- **노란 색조 ("piss filter")**: 2025년부터 널리 알려진 tell. DALL-E·Midjourney·ChatGPT 이미지의 특유의 황갈색 워시. 제거 전용 도구(UnYellowGPT 등)가 나올 정도
- **왁스 피부**: 모공·주름·잡티 없는 완벽 피부, 과도한 글로시
- **대칭 기본 조명**: Midjourney 특유의 중앙 대칭 구도 + 시네마틱 백라이트
- **과포화·과대비**: 전 영역이 HDR처럼 쨍한 상태
- **손가락·텍스트 아티팩트**: 구세대 신호 (신모델에서 급감 — 세대마다 tell이 달라짐)
- **군중·배경 뭉개짐**: 주변부 인물 얼굴 융해, 반복 패턴
- **영상**: 균일하게 부드러운 슬로모션 톤, 물리 법칙 위반(액체·천·손 상호작용), 프레임 간 디테일 워블, 어색한 립싱크
- 판별 난이도는 세대마다 급상승 중 — 색조·질감 같은 단일 신호보다 맥락(출처, 메타데이터) 검증 병행

---

## Part 5. 빠른 감사 체크리스트

### 글 (10초 스캔)
- [ ] em dash(—), 가운뎃점(·), 화살표(→) 밀도
- [ ] 이모지 불릿/헤딩 (✅🚀💡)
- [ ] 볼드 남발, **라벨:** 설명 리스트
- [ ] "단순한 X가 아니라 Y" / "not just"
- [ ] 3개 나열 강박
- [ ] delve급 상투 어휘, 번역투
- [ ] "전문가들은", "~들에 따르면" 무출처 인용
- [ ] 사회자 멘트("살펴보겠습니다")와 낙관적 마무리
- [ ] 모든 문장이 같은 리듬, 문법적 완벽
- [ ] 챗봇 잔재 ("도움이 되셨길!")

### 디자인 (10초 스캔)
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
- [ ] 이모지 커밋/README 헤더
- [ ] 파일 내 스타일 급변 구간

---

## 원칙 요약

1. **슬롭 = 통계적 평균으로의 수렴.** 특정 색·단어·레이아웃이 나쁜 게 아니라, "왜 이 선택인가"에 답이 없는 게 나쁘다.
2. **개별 신호는 확률, 다발은 확정.** 하나 보이면 의심, 같은 화면에 둘이면 확인.
3. **tell은 이동한다.** delve(2023) → showcasing(2025), 보라 그라디언트(1세대) → tasteful terminal(2세대). 목록 암기보다 "무근거 기본값 감지" 감각이 오래간다.
4. **제거가 절반, 근거가 절반.** 장식을 걷어내는 것만으로 부족하고, 남는 모든 선택에 브리프 기반 이유가 있어야 한다.

---

## 참고 소스

**글쓰기**
- [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) — WikiProject AI Cleanup의 표준 문서 (본 문서 Part 1의 뼈대)
- [The Augmented Educator: Ten Telltale Signs of AI-Generated Text](https://www.theaugmentededucator.com/p/the-ten-telltale-signs-of-ai-generated)
- [PCWorld: 6 red flags that message was written by ChatGPT](https://www.pcworld.com/article/3101116/busted-6-red-flags-that-message-was-written-by-chatgpt.html)
- [How-To Geek: No, an Em Dash Can't Help You Detect AI Text](https://www.howtogeek.com/no-an-em-dash-cant-help-you-detect-ai-text/) (반론 관점)
- [나무위키: 와... 너 정말, **핵심을 찔렀어.**](https://namu.wiki/w/%EC%99%80...%20%EB%84%88%20%EC%A0%95%EB%A7%90,%20**%ED%95%B5%EC%8B%AC%EC%9D%84%20%EC%B0%94%EB%A0%80%EC%96%B4.**) — 한국어 챗GPT 말투 밈 정리
- [한이룸: ChatGPT의 가장 흔한 100가지 표현](https://www.rebrandb.com/special/ai-vs-%EC%9D%B8%EA%B0%84%EC%9D%98-%EA%B8%80%EC%93%B0%EA%B8%B0-chatgpt%EC%9D%98-%EA%B0%80%EC%9E%A5-%ED%9D%94%ED%95%9C-100%EA%B0%80%EC%A7%80-%ED%91%9C%ED%98%84)
- [폭스씨지: 챗GPT 블로그 글쓰기, AI 티 안 나게 쓰는 법](https://foxcg.com/chatgpt-blog-writing)
- [stop-slop](https://github.com/hardikpandya/stop-slop) — 산문 AI tell 제거 스킬
- [HBR/BetterUp·Stanford: Workslop 연구 보도](https://www.axios.com/2025/09/24/ai-workslop-workplace-efficiency-study) · [BetterUp Labs: Workslop](https://www.betterup.com/workslop)
- [Hengarth: LinkedIn's AI-Slop Problem](https://www.hengarth.com/post/linkedin-s-ai-slop-problem) · [Storytelling Edge: Message-Slop](https://storytellingedge.substack.com/p/the-hidden-dangers-of-message-slop)
- [SlopDetector: 5-Type Slop Taxonomy](https://slopdetector.org/slop-taxonomy) · [Indicator Media: A tentative taxonomy of AI slop](https://indicator.media/p/a-tentative-taxonomy-of-ai-slop)
- [Charlie Guo: The Field Guide to AI Slop](https://www.ignorance.ai/p/the-field-guide-to-ai-slop)

**디자인**
- [Developers Digest: AI Design Slop — 16 Patterns That Out Your App as Vibe-Coded](https://www.developersdigest.tech/blog/ai-design-slop-and-how-to-spot-it) — Show HN 1,590페이지 실측 감사
- [Impeccable: Slop catalog](https://impeccable.style/slop/) — 46개 패턴 + 자동 감지 CLI
- [kill-ai-slop](https://github.com/yetone/kill-ai-slop) ([killaislop.com](https://killaislop.com)) — 34개 tell 필드 가이드 + before/after 데모
- [DEV: Why Every AI-Built Website Looks the Same (Blame Tailwind's Indigo-500)](https://dev.to/alanwest/why-every-ai-built-website-looks-the-same-blame-tailwinds-indigo-500-3h2p)
- [prg.sh: Why Your AI Keeps Building the Same Purple Gradient Website](https://prg.sh/ramblings/Why-Your-AI-Keeps-Building-the-Same-Purple-Gradient-Website)
- [925 Studios: AI Slop Fonts and Gradients](https://www.925studios.co/blog/ai-slop-design-tells) · [AI Slop Web Design Guide](https://www.925studios.co/blog/ai-slop-web-design-guide)
- [SmoothUI: AI Design Slop](https://smoothui.dev/blog/ai-design-slop)
- [The Fountain Institute: 7 Signs a UI Has Been Vibe Coded](https://www.thefountaininstitute.com/blog/signs-vibe-coded-ui)
- [Monet: Escape AI Slop Landing Page Design](https://www.monet.design/blog/posts/escape-ai-slop-landing-page-design)

**코드**
- [Aviator: How to Avoid AI Code Slop](https://www.aviator.co/blog/how-to-avoid-ai-code-slop/)
- [Larridin: What Is AI Slop? Detect & Prevent Low-Quality AI Code](https://larridin.com/developer-productivity-hub/what-is-ai-slop-detect-prevent-low-quality-ai-code) — GitClear/CodeRabbit 통계
- [Medium: LLMs Have Revived These 5 Anti-Patterns](https://medium.com/according-to-context/llms-have-revived-these-5-anti-patterns-in-software-engineering-e685159fc4d8)
- [slop-scan](https://github.com/modem-dev/slop-scan) · [AI-SLOP-Detector](https://github.com/flamehaven01/ai-slop-detector) · [anti-slop action](https://github.com/peakoss/anti-slop)
- [arXiv: A Large-Scale Measurement of AI-Generated Code](https://arxiv.org/pdf/2603.27130) — 주석 비율 실측

**이미지**
- Yellow tint("piss filter") 현상 및 UnYellowGPT 등 제거 도구 관련 2025년 보도 다수
