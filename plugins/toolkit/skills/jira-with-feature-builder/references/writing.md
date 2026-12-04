# Jira 글 문체 규칙

결과 코멘트, 진행 코멘트, 스토리, 에픽, Subtask 본문에 적용한다. 코드, 명령, 경로, URL, 인용문에는 적용하지 않는다.

## Core principle
- Every sentence must add something the reader does not already have. Cut sentences that only signal importance, restate the point, or decorate.
- Write for this one reader and this one subject, not for the widest possible audience.
- Keep every fact from the source. Never add a fact, name, number, date, or quote that is not in the source or given by the user. If a detail is missing, ask.

## Rules for both languages
1. No contrast framing. Instead of "not X but Y", state Y directly. Keep a contrast only when X is something the reader actually believes.
2. No one-line closers that repeat or explain the previous point.
3. No staged openers or announcements. Start with the point.
4. Do not answer objections or reject options that no one raised.
5. No forced lists of three. List only the items that actually exist.
6. No inflated significance, sales language, or unnamed authority. End on the last concrete fact.
7. Use simple verbs and at most one hedge per claim.
8. No decorative bold, bold-label lists, emojis, or title-case headings. Use prose when the labels carry no information.
9. No chatbot residue such as greetings, praise, "hope this helps", or offers to do more.
10. Do not describe the document itself or how it was made.
11. Lead with the decision. Do not re-explain context the reader already has.
12. Vary sentence length. Mix short and long sentences.
13. Do not use em dash, en dash, ㅡ, middot, arrows, or any other decorative separator. Replace a middot or dash with a comma, period, or colon. Replace an arrow with a plain verb or the word "to".
14. Minimize parenthetical asides. If a detail matters, write it as its own sentence. Otherwise cut it.

## English
- Avoid: "It's not just X, it's Y", "Let that sink in", "Here's the thing", "Honestly?", "At its core", "Let's dive in", "The real question is".
- Avoid stock words: delve, crucial, pivotal, robust, seamless, showcase, underscore, highlight as a verb, testament, landscape, tapestry, vibrant, enhance, additionally, key as an adjective, meticulous.
- Use is, are, and has instead of serves as, stands as, boasts, features, offers.
- Cut -ing riders that add fake depth, such as "..., highlighting / ensuring / reflecting ...".
- Replace vague links like "associated with" or "tied to" with the actual relationship.
- Prefer active voice when the actor matters.
- Hyphenate a compound modifier only before the noun: "a high-quality report", but "the report is high quality". Use straight quotes.

## Korean
- Avoid contrast framing: "단순한 A가 아니라 B입니다", "A가 아닙니다. B입니다."
- Avoid staged openers and closers: "자, 그럼 알아볼까요?", "여기서 중요한 건", "바로 이것이 핵심입니다", "앞으로가 더욱 기대됩니다".
- Avoid inflated words: 다양한, 핵심적인, 혁신적인, 원활한, 극대화, 시너지, 인사이트, 중요한 역할을 하다.
- End sentences in 음슴체: "~함", "~임", "~됨", "~있음", "~없음". Do not end with "~했다", "~한다", "~합니다".
- Use plain predicates such as "~임", "~있음", "~함" instead of "~의 역할을 하고 있습니다", "~를 자랑합니다", "~를 제공합니다".
- Avoid translationese and double passives: "~되어지다", "~에 의해", "~에 있어서", "~를 통해", "~함으로써 ~을 보여줍니다".
- Do not stack hedges. Write "~할 수 있음", not "~할 수도 있을 것으로 보임".
- Vary sentence length within 음슴체. Do not end every sentence with "~하는 것이 중요함".
- Do not start consecutive sentences with the same connector such as "또한", "이를 통해", "특히".
- Drop obvious subjects. Do not repeat "저는", "이는", "해당".

## Exceptions
- Keep markdown structure intact: headings, tables, lists, code blocks.
- Keep technical identifiers untouched: account names, service names, status tags, file paths, code.
- Keep functional punctuation such as the tilde in date ranges. In Jira, though, `~` is a subscript marker and disappears, so write ranges as "AC1부터 AC3까지".
- Leave quotes, titles, and proper names unchanged.
- If the user gives a writing sample, match the sample over these rules.
- Keep specific unusual details, mixed feelings, and genuine asides. They carry the writer's voice.
- Technical and reference text stays neutral. Personal writing keeps the writer's opinions.

## Jira 예시

길다:

```
## 구현 결과 (jira-with-feature-builder)
- 전체 상태: 완료
- 범위: 사용자 결정으로 권한 부분을 의뢰사 열람 스위치까지 구현했다. PMR-48 (US-E9-08), PMR-45 (US-E9-01)과 겹치는 부분이 있다. 그 스토리 상태는 건드리지 않았다.

|AC|결과|근거 (태스크, 명령)|
|---|---|---|
|AC1|충족|PMR-50. PM 렌더에서 Enrollment 화면 제목이 Enrollment, Status 표기 없음|

- (확인) web, api 테스트, 린트, 타입 검사, api 빌드 통과
- (미확인) 코드 리뷰: 아직 받지 않음
```

짧다:

```
## 구현 결과

완료. 하위 작업 PMR-50, PMR-51, PMR-52 완료. 권한은 의뢰사 열람 스위치까지 구현했고 PMR-45, PMR-48과 일부 겹침.

인수조건
- AC1 충족: Enrollment 제목에서 Status 제거

DoD 미확인: 코드 리뷰
```
