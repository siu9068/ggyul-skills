---
name: marketer
description: >-
  한국어 SNS 마케팅 캠페인 오케스트레이터. 제품이나 기능 하나를 주제 각도 선정, 채널별 글(YouTube, 인스타, 스레드, X, 제품 소개), 홍보 영상 흐름, 게시 전 검수까지 한 번에 이어 만들고, 검수 PASS가 아닌 글은 내놓지 않는다. 롱폼 영상 하나를 쇼츠, 캐러셀, 스레드로 쪼개는 재가공도 맡는다. 한국 대형 마케팅, 비즈니스 채널 데이터(판매 문구를 첫 줄에 두면 반응 1/100, 대상 자신의 숫자, 계정 말투 고정)를 기준으로 사람을 모으는 글을 AI 티 없이 쓴다. 스텔스컷 같은 앱이 헤드리스로 부르면 묻지 않고 기본값과 assumptions로 끝까지 간다.
  Use for any multi-step or multi-channel marketing request: "이 제품 SNS 홍보 세트 만들어줘", "새 기능 나왔는데 유튜브 스레드 X 인스타에 올릴 거 한 번에", "이번 주 바이럴 콘텐츠 기획부터 글까지", "이 롱폼 하나로 쇼츠 스레드 캐러셀 뽑아줘", "자동 게시용 마케팅 글 만들어줘", "/marketer".
  For one piece only, call the worker directly: topic (marketer-angle), one post (marketer-copy), video beats (marketer-video-flow), checking a post (marketer-review). Not for rendering the video itself (video-studio) or posting to the platforms (the app or the user posts).
---

# marketer

판매 글이 실패하는 이유는 대개 주제와 순서다. 같은 채널 안에서 제목 요소 차이는 1~5%p였고 성과를 가른 것은 주제였다. 판매 문구를 앞세운 글은 1/100까지 떨어졌다. 그래서 이 세트는 각도, 글, 검수 순서로 진행하고 각 단계를 워커 스킬에 맡긴다. 이 스킬은 순서와 게이트만 쥔다.

공유 자료는 [references/](references/)에 있다. 워커들이 읽는다. 여기서 직접 읽을 것은 [references/contract.md](references/contract.md) 하나다(입출력 형식, 출력 폴더, 입력이 없을 때의 규칙).

## 워커 호출 방식

각 단계는 **Skill 도구로 워커 스킬을 호출**한다. 호출할 때 앞 단계에서 정한 값(brief, 출력 폴더, 고른 각도, 대상 채널)을 인자에 그대로 넘긴다. 워커가 다시 묻지 않게 하기 위해서다. Skill 도구가 없는 런타임에서는 그 워커의 `SKILL.md`(`../<워커 이름>/SKILL.md`)를 읽고 따른다.

## 실행 모드

- 대화형: 사람이 답할 수 있다. 각도 선택에서 한 번 묻는다.
- 비대화형: Agent SDK, `claude -p`, 스텔스컷 러너처럼 답할 사람이 없다. 아무것도 묻지 않고, 모르는 값은 `references/contract.md`의 기본값으로 채워 assumptions에 적는다. 각도는 1위를 자동 선택한다.

세트 공통 규칙은 "물어보고, 비대화형이면 기본값을 쓰고 assumptions에 적는다"이다. 위 두 줄은 그 규칙을 실행 모드별로 풀어 쓴 것이다.

## 모드 고르기

| 요청 | 모드 | 단계 |
|---|---|---|
| 제품이나 기능 하나를 여러 채널에 | 캠페인 | 1, 2, 3, 4, 5. `channels`에 youtube가 있거나 영상 흐름을 요청했으면 2 다음에 3v를 먼저 돌리고, 3에 flow.md의 제목과 첫 프레임 자막을 넘긴다 |
| 롱폼 대본이나 자막이 있고 쪼개 달라 | 재가공 | 1, 3v(재가공 모드), 3, 4, 5 |
| 이미 만든 영상(`videos/<slug>/`)의 caption.md와 채널 글 | 영상 동반 | 1, 3, 4, 5 |

대상 프로젝트에 `videos/` 폴더가 있다는 것만으로 3v를 돌리지 않는다. 캠페인 모드의 youtube 글은 flow.md가 설계한 새 영상용이다. 사용자가 기존 영상 폴더를 가리켰으면 영상 동반 모드다. 영상 동반 모드에서는 각도 단계가 없다. brief.md의 Purpose를 "대상이 겪는 문제 하나"로 바꿔 각도로 삼고, marketer-copy에 이 각도와 `angle: "purpose"`를 넘긴다. Purpose가 "기능 소개"처럼 판매 공지여도 각도 단계로 되돌리지 않는다. 영상이 이미 승인됐기 때문이다.

한 조각만 원하는 요청이면 해당 워커를 바로 호출하고 이 표를 쓰지 않는다.

## 단계와 게이트

| 단계 | 호출 | 게이트 (통과 조건) | 실패 시 |
|---|---|---|---|
| 1 brief | 직접 | 출력 폴더에 `brief.json`이 있고 `product`, `facts`(출처 포함), `channels`가 채워졌다 | 대화형은 묻는다. 비대화형은 contract.md "사실의 출처"의 파일에서 채우고 assumptions에 적는다. `facts`가 하나도 없으면 숫자와 제품 동작 주장이 없는 글로 진행하고 그 사실을 assumptions에 적는다 |
| 2 각도 | `marketer-angle` | `angles.json`이 있고 `picked`가 비어 있지 않다 | 후보가 전부 걸러졌으면 사유를 보고하고 멈춘다. 판매 공지 말고는 주제가 없다는 뜻이라 글을 써도 반응이 없다 |
| 3 글 | `marketer-copy` | `posts.json`이 계약 형식으로 파싱되고 brief의 채널마다 post가 있다. 영상 폴더면 `caption.md`가 있고 youtube post의 `body`와 같다 | 빠진 채널만 다시 호출한다. caption.md가 다르면 youtube body로 다시 쓰게 한다 |
| 3v 영상 흐름 | `marketer-video-flow` | `flow.md`가 있고 비트 표와 `## brief.md에 넣을 절`이 있다 | 다시 호출한다. 재가공 모드에서 자를 문장이 0개면 3을 건너뛰고 그 사실을 보고한다 |
| 4 검수 | `marketer-review` | `review.md`가 있고 전체 상태가 `PASS` | `FIX`: review.md의 고친 문장을 넘겨 3을 다시 호출하고 4를 다시 돈다. 다시 쓰기는 최대 2회(검수는 최대 3회)이고, 그래도 FIX면 남은 항목과 함께 보고한다. `BLOCK`: 원인이 하드 한도나 표기 누락처럼 글만 고치면 되는 것이면 FIX처럼 한 번 다시 쓴다. 사람이 줄 사실이 없어서라면 다시 쓰지 않고 멈춰서 사유를 보고한다. 입력 오류: posts.json을 3에서 다시 만든다 |
| 5 보고 | 직접 | 아래 보고 형식 | |

게이트는 파일의 존재와 형태, 워커가 낸 상태만 본다. 글자수나 문구 규칙은 워커 안에 있다.

검수는 글을 쓴 맥락과 떼어 놓는 편이 낫다. 자기가 쓴 글은 자기 눈에 안 걸리기 때문이다. Agent 도구가 있으면 4단계를 새 서브에이전트에 맡기고 출력 폴더 경로와 marketer-review `SKILL.md` 경로만 넘긴다. 없으면 같은 맥락에서 marketer-review를 호출한다.

## 게시

이 세트는 게시하지 않는다. 게시는 앱(스텔스컷은 Aside CLI)이나 사람이 한다. 앱이 자동 게시할 때는 `review.md`에서 상태가 PASS인 post만 올린다. 사용자가 이 대화에서 바로 올려 달라고 하면, 무엇을 어느 계정에 올리는지 보여 주고 이번 턴에 명시적으로 확인을 받은 뒤 사용 가능한 게시 도구를 쓴다. 앞선 승인으로 갈음하지 않는다.

## 보고

```markdown
marketer: 캠페인 완료 (전체 PASS)
폴더: marketing/2026-11-08-excel-merge/
각도: a1 나와 닮은 사람의 숫자 사연 "주간 보고서에 매주 5시간 쓰던 5년 차가 바꾼 한 가지"
글: youtube-1 PASS, threads-1 PASS, x-1 PASS, instagram-1 PASS
영상 흐름: flow.md (쇼츠 30초, 쇼츠 후보 1)
가정: 대상 숫자 '주 5시간'은 사용자 제공값 / 말투는 voice.md 없음, 기본값 해요체
사람이 할 일: 없음
```

첫 줄은 `marketer: <모드> 완료 (전체 PASS)` 꼴이다. 모드는 캠페인, 재가공, 영상 동반 중 하나다. 단계를 건너뛴 줄은 지우지 말고 `영상 흐름: 없음 (youtube 채널 없음)`처럼 사유를 쓴다. 멈췄을 때는 첫 줄을 `marketer: 중단 (BLOCK)`이나 `marketer: 중단 (각도 없음)`으로 쓰고 `사람이 할 일:`에 필요한 사실이나 표기를 적는다. 다시 쓰기 2회 뒤에도 FIX가 남았으면 `marketer: <모드> 완료 (FIX 남음)`으로 쓰고 남은 줄을 적는다.
