---
name: marketer-video-flow
description: >-
  마케팅과 홍보 영상의 흐름(비트 시트)을 설계한다. 제목과 썸네일 문장을 먼저 정하고, 0~3초 결과 훅, 첫 1분 안에 제목의 약속 지키기, Hook-Retain-Reward 구조, 쇼츠로 자를 문장, 롱폼 하나를 쇼츠 2개, 캐러셀 1개, 스레드 5개로 나눌 문장 5개를 뽑는다. video-studio brief.md에 바로 붙일 절까지 낸다.
  Use when a marketing video needs its order and promise decided before anything is made: "홍보 영상 구성 짜줘", "이 기능 쇼츠 흐름 설계해줘", "첫 3초 훅이랑 장면 순서 잡아줘", "롱폼 대본에서 쇼츠로 자를 문장 뽑아줘", "마케팅 영상 비트 시트", "plan the beats for a promo video".
  Not for actually making, recording or rendering the video (video-studio), writing the post text that goes with it (marketer-copy), choosing the topic (marketer-angle), or a full campaign across channels (전체 파이프라인 요청이면 marketer 경유).
---

# marketer-video-flow

영상은 제목과 썸네일에서 한 약속을 얼마나 빨리 지키는지로 버틴다. MrBeast는 제목과 썸네일을 먼저 정하고 첫 1분 안에 그 약속을 지킨다. Hormozi는 0~3초에 결과를 보여 주고 Hook-Retain-Reward로 이어 간다(2차 요약으로만 확인된 내용). 이 스킬은 그 순서를 비트 시트로 고정한다. 장면을 실제로 만드는 일은 video-studio가 한다.

공유 자료는 `../marketer/references/`에 있다(이하 `R`). 읽을 것: `R/report.md` 6절, `R/platforms/youtube.md`, `R/hooks.md`. 리포트에는 썸네일 문구, 도입부 자막, 장면 구성 데이터가 없다. 그래서 이 스킬이 정하는 초 단위와 장면 수는 [추정]이고 출력에도 그렇게 적는다.

## 입력

- brief(`R/contract.md`)와 각도(`angles.json`의 `picked`가 있으면).
- 형식: 쇼츠(9:16, 15~60초) 또는 롱폼(16:9). 모르면 물어보고, 비대화형이면 기본값을 쓰고 assumptions에 적는다. 기본값은 스텔스컷 brief.md에 화면비와 길이가 있으면 그것, 없으면 쇼츠 30초다.
- 재가공 모드: 롱폼 대본이나 자막 파일이 들어오면 새 흐름을 짜지 않고 자를 문장을 뽑는다(아래 절).

## 절차

1. **약속 한 줄.** 시청자가 이 영상을 끝까지 보면 얻는 결과를 한 문장으로 쓴다. 제품 사실로 증명할 수 있어야 한다.
2. **제목과 썸네일 문장.** 약속을 제목으로 쓴다(`R/platforms/youtube.md`의 길이와 앞 15자 규칙). 롱폼의 썸네일 문장은 제목을 반복하지 않고 결과 화면이나 숫자 하나로 쓴다. 쇼츠는 첫 프레임 자막이 썸네일이고, 그 자막을 쇼츠 제목과 같은 문장으로 둔다. 어느 쪽이든 소리 없이 봐도 읽혀야 한다.
3. **비트.** 아래 표의 순서로 채운다. 각 비트에 화면에 보이는 것(실제 앱 화면, 결과, 사람)과 자막이나 내레이션 한 줄을 적는다.
   - Hook (0~3초): 결과를 먼저 보여 준다. 로고, 인사, 제품명으로 시작하지 않는다.
   - Promise (3~10초): 제목의 약속을 말로 다시 한다. 대상의 숫자나 상황을 여기에 둔다.
   - Retain: 단계마다 한 비트. 각 비트 끝에 다음 비트를 볼 이유(남은 단계 수, 아직 안 보여 준 결과)를 둔다.
   - Reward: 약속한 결과를 처음과 같은 화면으로 확인시킨다. 롱폼이면 첫 1분 안에 첫 Reward가 한 번 나와야 한다.
   - CTA: 하나. 판매 문구는 여기에만 둔다.
4. **쇼츠 후보 표시.** 독립 콘텐츠로 자를 수 있는 한 문장에 표시를 단다. 처방형 한 줄("하루 이 3가지만 하세요")이 쇼츠에서 가장 잘 버텼다. 자를 문장이 하나도 없으면 쇼츠를 만들지 말라고 적는다.
5. **점검.** 약속이 Hook과 Reward에서 같은 내용인지, 판매 문구가 CTA 전에 나오지 않는지, 티저로만 끝나지 않는지(티저와 예고편은 하위였다).

## 재가공 모드 (롱폼에서 자르기)

롱폼 하나에서 가장 센 문장 5개를 뽑는다. 리포트의 실행안은 쇼츠 2개, 캐러셀 1개, 스레드 5개다 [추정]. 문장마다 원본 타임코드나 줄 번호, 쓸 채널, 그 문장만 봐도 이해되는지를 적는다. 이해되지 않는 문장은 버린다. 채널별 글은 marketer-copy가 이 표를 받아 쓴다.

## 출력

출력 폴더 규칙은 `R/contract.md`를 따른다. `flow.md` 한 파일이다.

```markdown
# 영상 흐름: <제목>

형식: 쇼츠 9:16, 30초 [추정: 초 단위는 리포트 데이터 없음]
약속: 엑셀 30개를 버튼 한 번에 합친 결과를 30초 안에 본다
제목: 월요일 아침 엑셀 30개, 버튼 한 번에 합치는 법
썸네일 문장(첫 프레임 자막): 30개를 1개로

| 비트 | 초 | 화면 | 자막/내레이션 | 쇼츠 후보 |
|---|---|---|---|---|
| Hook | 0~3 | 합쳐진 결과 시트 | "엑셀 30개, 이게 버튼 한 번이에요" | |
| Promise | 3~8 | 파일 30개 폴더 | "월요일마다 2시간 걸리던 거예요" | |
| Retain 1 | 8~16 | 폴더 선택 | "폴더만 고르면 돼요" | ✓ |
| Reward | 16~26 | 결과 시트 다시 | "틀린 칸은 빨간색으로 남아요" | |
| CTA | 26~30 | 앱 화면 | "링크는 설명에 있어요" | |

## 점검
- 약속 일치: Hook과 Reward가 같은 결과 시트
- 판매 문구 위치: CTA에만

## brief.md에 넣을 절
## Purpose
엑셀 30개를 버튼 한 번에 합친 결과를 30초 안에 본다. 장면 순서와 첫 3초는 같은 폴더의 flow.md 비트 표를 따른다.
## Audience
월요일 아침 주간 보고서를 만드는 5년 차 직장인
## Length (seconds)
30
## Formats
9:16
## Call to action
링크는 설명에 있어요
## Deliverables
hook variants: 쇼츠 후보 문장 1개

가정: 길이 30초는 기본값
```

`## brief.md에 넣을 절`의 절 이름은 video-studio `references/handoff.md`의 brief.md 머리말(Purpose, Audience, Length (seconds), Formats, Tone, Call to action, Deliverables 등)과 같게 쓴다. video-studio brief에는 비트를 담는 절이 없어서 비트 표는 flow.md에 두고 Purpose에서 가리킨다. 스텔스컷은 `## Call to action` 절의 첫 줄을 CTA로 쓴다. brief.md를 직접 고치지는 않는다. 고칠지는 호출한 쪽이 정한다.
