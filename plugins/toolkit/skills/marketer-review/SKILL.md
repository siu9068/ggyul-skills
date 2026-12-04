---
name: marketer-review
description: >-
  SNS 게시 글과 광고 문구를 올리기 전에 검수하고 PASS, FIX, BLOCK을 낸다. 스크립트가 플랫폼 하드 한도(X 가중 280자에서 한글은 2로 셈, 스레드 500자, 인스타 캡션 2200자와 해시태그 5개, YouTube 제목 100자와 꺾쇠)와 판매 글 반응 저하 패턴(첫 줄 판매 문구와 인사, 결과 없는 '이것', 참여 유도 낚시)을 세고, 뒷광고 표기 누락, 수익 보장 표현, 댓글 이메일 수집, 채울 자리 남음을 막는다. 근거 없는 수치와 AI 티는 모델이 판단한다.
  Use before any marketing post goes live or when asked to judge one: "이 스레드 글 올려도 돼?", "게시 전에 검수해줘", "이 트윗 글자수 넘어?", "광고 표기 빠진 거 없나 봐줘", "posts.json 검사", "자동 게시 전에 걸러줘", "check this promo post before I publish".
  Not for sweeping AI slop out of document files on disk (deslop), writing a new post from scratch (marketer-copy), or a whole campaign (전체 파이프라인 요청이면 marketer 경유).
allowed-tools: Read, Write, Bash, Glob, Grep
---

# marketer-review

이 파일은 금지 표현을 규칙으로 인용하므로 `check_post.py`로 스캔하면 dirty로 나온다.

게시는 되돌리기 어렵다. 지워도 캡처와 알림이 남는다. 그래서 올리기 전에 기계로 셀 수 있는 것은 스크립트로 세고, 판단이 필요한 것만 모델이 본다. 스크립트가 통과시켜도 모델 판단에서 걸리면 PASS가 아니다.

`<skill>`은 이 SKILL.md가 있는 디렉터리다. 공유 자료는 `../marketer/references/`(이하 `R`). 판단할 때 읽을 것: `R/compliance.md`, `R/slop-sns.md`, `R/hooks.md`의 버리는 기준, 해당 채널의 `R/platforms/*.md`.

## 입력

- `posts.json`(`R/contract.md` 형식). marketer-copy나 앱이 만든 파일.
- 또는 붙여 넣은 글 하나와 채널. 채널을 모르면 물어보고, 비대화형이면 기본값을 쓰고 assumptions에 적는다. 기본값은 글자수 한도가 가장 짧은 X다.
- brief. 수치와 사실 판단(5번)에 `facts`가 필요하다. 찾는 순서는 posts.json과 같은 폴더의 `brief.json`, 호출한 쪽이 넘긴 brief, posts.json 안의 `brief` 요약이다. 앞의 것이 있으면 뒤의 것은 보지 않는다.

## 절차

1. **실행 전 확인.** 이 스킬이 실행하는 것은 `<skill>/scripts/check_post.py` 하나다(표준 라이브러리만 쓰고 네트워크를 쓰지 않는다). 다른 명령은 돌리지 않는다. 고친 문장을 제안할 때는 원래 post를 고친 문장으로 바꾼 posts.json을 brief 요약과 함께 scratch에 써서 같은 스크립트로 다시 돌려 통과하는지 확인한다. `--channel` 모드는 brief가 없어 광고 표기를 검사하지 못하기 때문이다. 붙여 넣은 글은 scratch 디렉터리에 `post.txt`로 저장해서 넘긴다. 사용자 파일을 고치지 않는다.
2. **기계 검사.**
   ```bash
   python3 <skill>/scripts/check_post.py posts.json --json
   python3 <skill>/scripts/check_post.py --channel threads post.txt --json
   ```
   종료 코드는 0 PASS, 1 FIX, 2 BLOCK, 3 입력 오류다. 3이면 posts.json 형식을 `R/contract.md`와 대조해 무엇이 틀렸는지 보고하고 멈춘다. posts.json 옆에 `caption.md`가 있으면 스크립트가 id `caption.md`로 같이 검사한다. 스크립트는 `RULES`에 적힌 단어와 한도만 잡는다. `R/slop-sns.md`의 나머지 항목은 아래 6번에서 모델이 본다. 결과의 `check` 항목('이것', '비밀', '조용히')은 상태를 바꾸지 않는다. 3번에서 판단한다.
3. **`check` 항목 판단.** '이것'이 있는 문장에 구체적인 결과가 같이 있으면 통과, 없으면 FIX로 올린다.
4. **판매 순서.** 첫 줄이 정보나 사연인지 본다. 스크립트는 정해진 단어만 잡는다. 단어가 달라도 첫 줄이 공지, 출시 알림, 제품을 소개하거나 후기로 시작하면("엑셀메이트 쓰고 ~했어요", "~하는 앱 찾았어요") FIX다. rule 이름은 `sales_order`이고, 스크립트가 같은 줄에 `sales_open`을 이미 냈으면 따로 달지 않는다.
5. **수치와 사실.** 글의 주장마다 `facts`에 출처가 있는지 대조한다. 목록 번호, 날짜, 장 번호는 대상이 아니다. 소득, 매출, 사용자 수, 절약 시간, 증가율처럼 결과를 주장하는 숫자에 출처가 없으면 BLOCK(`income_unsourced`)이다. 기능이나 데모 숫자에 출처가 없으면 FIX(`number_unsourced`)다. 숫자가 없어도 제품 동작 주장("파일 이름은 그대로 남아요")에 출처가 없으면 FIX(`fact_unsourced`)다. 1인칭 경험에 출처("사용자 제공")가 없으면 FIX(`experience_unsourced`)다. 가르는 기준은 누가 겪었느냐다. 화자가 겪은 일("~했어요", "~더라고요", "제가 써 보니")은 경험이고, 읽는 사람의 상황을 짚는 문장("~하고 계시죠", "~하고 있다면")은 공감이라 대조 대상이 아니다. "엑셀 30개 합치는 앱"처럼 제품이 할 수 있는 일을 말하는 숫자는 기능 숫자이고, "영상에서는 30개를 한 번에 합쳐요"처럼 영상 속 장면을 묘사하면 데모 숫자다. 장면 묘사는 경험이 아니다(`R/contract.md` "사실의 출처"). brief가 하나도 없으면 주장마다 "출처 확인 필요"를 붙이고 PASS를 주지 않는다(FIX).
6. **AI 티와 말투.** `R/slop-sns.md` 기준으로 FIX(`slop`)를 단다. voice profile(brief의 `voice_profile`, 없으면 대상 프로젝트 루트의 `marketing/voice.md`. 대상 프로젝트 루트는 posts.json이 든 폴더의 git 루트이고, git이 아니면 그 폴더다)이 있으면 어미가 그 말투에서 벗어난 줄을 FIX(`voice_drift`)로 표시한다.
7. **채널 규칙.** 해당 채널 파일의 구조 규칙(스레드 원글 끝의 예고나 질문, 캐러셀 표지 체크, YouTube 앞 15자)은 FIX가 아니라 제안으로 적는다. 반응을 올리는 선택이지 오류는 아니다. 채널 파일에 "~하지 않는다"로 적힌 것 중 스크립트 규칙(교차 게시 `cross_post` 등)이 있는 것만 FIX이고, 나머지는 제안이다.
8. **상태를 정한다.** 한 줄이 여러 규칙에 걸리면(스크립트 규칙과 모델 판단을 합쳐서) 가장 무거운 것 하나만 적는다. 스크립트가 이미 잡은 단어는 6번에서 `slop`으로 다시 달지 않는다. BLOCK 하나라도 있으면 BLOCK, 아니면 FIX 하나라도 있으면 FIX, 아니면 PASS. post마다 상태를 따로 매기고 전체 상태는 그중 가장 나쁜 것이다.

## 출력

`posts.json`과 같은 폴더(붙여 넣은 글이면 대화)에 `review.md`를 쓴다. 이미 있으면 `R/contract.md`대로 이전 파일을 `review-<n>.md`로 옮긴다. 상태 셋 모두 이 모양이다. 항목 줄은 `<field> <rule> "<걸린 부분>": <이유>` 꼴이다. 여러 줄 본문이면 field 뒤에 `2행`처럼 줄 번호를 붙이고 빈 줄은 세지 않는다. 한 줄 본문이면 줄 번호를 붙이지 않는다.

```markdown
# 검수: posts.json

전체: FIX

| post | 상태 | 길이 |
|---|---|---|
| threads-1 | PASS | 148/500 |
| x-1 | FIX | 212/280 |
| instagram-1 | BLOCK | 1,240/2200 |

## x-1 (FIX)
- body sales_open "출시 기념": 판매 문구가 첫 줄에 있다.
  고친 문장: "월요일마다 엑셀 파일을 하나씩 붙여 넣고 있다면" (스크립트 재검사 통과)

## instagram-1 (BLOCK)
- disclosure no_disclosure: 제휴 글인데 첫머리에 표기가 없다.
  고친 문장: 첫 줄 위에 "이 글에는 제휴 링크가 있어 구매 시 소정의 수수료를 받습니다."

## 제안
- threads-1: 원글 끝을 답글 예고로 바꾸면 상위 글 구조와 맞는다.

가정: 없음
자동 게시: PASS인 post만 올린다.
```

PASS면 `전체:` 줄, 표, `제안` 절, 마지막 두 줄만 남긴다. 제안이 없으면 `## 제안` 아래에 "없음"이라고 쓴다. `가정:`과 `자동 게시:` 줄은 상태와 상관없이 항상 쓴다. 고친 문장은 제안일 뿐이고 posts.json을 직접 고치지 않는다. 고치는 일은 marketer-copy나 호출한 쪽이 한다.
