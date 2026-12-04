---
name: marketer-copy
description: >-
  SNS 홍보 글과 제품 소개 문구를 사람이 쓴 한국어로 쓴다. YouTube 제목과 설명, 인스타 캐러셀 표지와 캡션, 스레드 원글과 답글 체인, X 게시물, 제품 소개글, 스텔스컷 영상 폴더의 caption.md와 posts.json을 만든다. 한국 대형 채널 데이터로 확인된 규칙을 적용한다: 판매 문구를 첫 줄에 두지 않기, 대상 자신의 숫자로 첫 줄 쓰기, 계정 말투 하나로 고정, 플랫폼별 길이와 구조, 지어낸 수치 금지.
  Use whenever marketing or viral text for a product goes on a channel: "이 기능 스레드에 올릴 글 써줘", "유튜브 제목이랑 설명 뽑아줘", "인스타 캐러셀 표지 문구", "X에 올릴 홍보 트윗", "제품 소개 문구 사람 냄새 나게", "이 영상 caption.md 써줘", "write a launch post for Threads".
  Not for choosing what topic to post (marketer-angle), reviewing an already written post (marketer-review), video beat design (marketer-video-flow), a full multi-channel campaign (전체 파이프라인 요청이면 marketer 경유), README or report prose (deslop-style), or humanizing a pasted English snippet (humanizer).
---

# marketer-copy

이 파일은 금지 표현을 규칙으로 인용하므로 `check_post.py`로 스캔하면 dirty로 나온다.

판매 글의 반응을 떨어뜨리는 것은 대개 문장 실력이 아니라 순서다. 판매 문구를 앞세운 글은 같은 계정 정보성 글의 1/100까지 떨어졌다. 이 스킬은 정보나 사연을 앞에 두고 제품을 해결책으로 뒤에 두는 순서로 쓴다.

공유 자료는 `../marketer/references/`에 있다(이하 `R`). 쓰기 전에 읽을 것:

- 항상: `R/voice.md`, `R/hooks.md`, `R/slop-sns.md`, `R/contract.md`의 posts 절.
- 채널마다 해당 파일 하나: `R/platforms/youtube.md`, `instagram.md`, `threads.md`, `x.md`. 제품 소개글은 [references/product-intro.md](references/product-intro.md).
- 광고, 제휴, 수익 숫자가 있으면 `R/compliance.md`.
- 예문이 필요하면 `R/report.md`. 예문은 구조를 보는 용도다. 문장을 옮기지 않는다.

## 입력

- brief(`R/contract.md`). 각도가 정해져 있으면 `angles.json`의 `picked`도 받는다.
- 오케스트레이터가 영상 동반 모드로 `angle: "purpose"`를 넘기면 그 각도로 바로 쓴다. 각도 단계로 되돌리지 않는다.
- 각도가 없으면 brief만으로 쓰되, 주제가 판매 공지 자체라면 쓰기 전에 marketer-angle로 각도를 먼저 정하라고 알린다. 비대화형이면 brief의 `one_liner`를 "대상이 겪는 문제 하나"로 바꿔 각도로 삼고 assumptions에 적는다.
- 입력이 없거나 모호하면 물어보고, 비대화형이면 기본값을 쓰고 assumptions에 적는다.

## 쓰는 순서

1. **voice profile을 읽는다.** 대상 프로젝트의 `marketing/voice.md`. 없을 때의 처리는 `R/voice.md`를 따른다. 어미 계열을 정하고 끝까지 바꾸지 않는다.
2. **쓸 수 있는 사실을 표로 만든다.** brief의 `facts`에서 출처가 있는 것만. 글에 들어갈 숫자는 전부 이 표에서 나와야 한다. 숫자가 꼭 필요한데 없으면 대화형은 `[수치 필요]`를 남기고, 비대화형은 숫자 없이 말이 되는 문장으로 바꾼다. 제품 동작도 같다. 표에 없는 동작("파일 이름은 그대로 남아요")은 쓰지 않는다. 1인칭 경험은 표에 "사용자 제공"으로 있을 때만 쓴다. 누가 "저"인지는 voice profile의 1인칭 줄을 따른다. 리포트 9절의 "월매출 800만 원" 같은 예시 숫자를 가져오지 않는다.
3. **첫 줄을 고른다.** `R/hooks.md`의 순서대로 후보 2~3개를 쓰고 버리는 기준으로 지운 뒤 하나를 남긴다. 채널마다 첫 줄은 따로 쓴다. 같은 문장을 복사하면 교차 게시처럼 보인다.
4. **채널 파일의 구조대로 본문을 쓴다.** 스레드는 원글과 답글 체인, 인스타는 표지와 장과 캡션, YouTube는 제목과 설명, X는 짧은 원글과 필요하면 타래.
5. **CTA는 목표 하나에 하나.** goal이 lead면 범용 자료와 키워드 DM, save면 저장 문구, awareness면 의견을 묻는 질문, sell이면 제품 링크를 마지막 줄에만 둔다. brief에 링크 URL이 없으면 goal과 상관없이 의견을 묻는 질문으로 쓴다. 혜택은 할인보다 범용 자료로 준다.
6. **광고, 제휴 표기.** `is_ad`나 `affiliate`가 참이면 `R/compliance.md`대로 첫머리에 표기하고 `disclosure`에 그 문장을 넣는다.
7. **스스로 한 번 걸러 본다.** `R/slop-sns.md`의 항목과 대조하고, 아무 제품에나 붙여도 말이 되는 문장을 지운다. 기계 검사는 marketer-review가 하므로 여기서 스크립트를 돌릴 필요는 없다. 단독 호출이면 끝나고 marketer-review로 검수하라고 알린다.

## 출력

출력 폴더 규칙은 `R/contract.md`를 따른다.

- `posts.json`: 계약 형식 그대로. 채널마다 post 하나 이상.
- `posts.md`: 사람이 읽는 같은 내용. 채널마다 `## <채널>` 절, 그 안에 실제로 올릴 텍스트를 코드 블록 없이 그대로 둔다. 끝에 `가정:` 줄.
- 영상 폴더가 대상이면 `caption.md`: youtube post의 `body`와 같은 평문, 해시태그는 마지막 줄에 한 번. 제목, 절 머리, CTA를 넣지 않는다(`R/contract.md`).

대화에서 한 채널 글만 부탁받았으면 파일 없이 대화에 바로 내도 된다. 앱이나 오케스트레이터가 불렀으면 항상 파일로 쓴다.

예: 스레드 원글 하나. 해요체 계정이고 voice profile의 1인칭은 제작자다. brief 사실은 "폴더를 고르면 엑셀 파일을 한 시트로 합친다"(README.md)와 "월요일마다 엑셀 30개를 붙여 넣는 데 2시간 걸렸다"(사용자 제공)다.

```
매주 월요일 엑셀 30개를
복사해서 붙이는 데 2시간 썼어요.

합치는 게 일이 아니라
틀린 칸 찾는 게 일이더라고요.

그래서 버튼 한 번에 합치는 걸
만들었는데, 순서는 답글에 적어둘게요.
```

두 번째 사실이 없으면 첫 두 줄의 1인칭 경험을 쓸 수 없다. 그때는 대상의 상황으로 시작한다("월요일마다 엑셀 파일을 하나씩 붙여 넣고 있다면").
