# 단계 간 입출력 계약

이 파일은 금지 표현을 규칙으로 인용하므로 `check_post.py`로 스캔하면 dirty로 나온다.

marketer 세트의 모든 스킬이 이 형식으로 주고받는다. 앱(스텔스컷 등)이 헤드리스로 부를 때도 같은 파일을 읽고 쓴다.

## 입력이 없거나 모호할 때 (세트 공통)

물어보고, 비대화형이면 기본값을 쓰고 assumptions에 적는다. 비대화형은 Agent SDK나 `claude -p`처럼 답할 사람이 없는 실행이다. 이때는 멈추지 않는다. 기본값으로 진행하고 결과의 `assumptions`에 무엇을 가정했는지 한 줄씩 남긴다.

사실(수치, 고객 수, 기간, 제품 동작)은 기본값으로 채우지 않는다. 대화형이면 `[수치 필요]`를 남겨 사용자가 채우게 한다. 비대화형이면 그 숫자 없이도 말이 되는 문장으로 쓴다. 비대화형에서 `[수치 필요]`를 남기면 검수가 BLOCK을 내서 게시가 멈추기 때문이다.

기본값 목록: 말투는 친근한 해요체, `goal`은 `awareness`, 인스타 `kind`는 `carousel`, 쇼츠 길이는 30초, 각도는 1위 자동 선택. 링크 URL이 brief에 없으면 CTA는 의견을 묻는 질문으로 쓴다.

## 사실의 출처

쓸 수 있는 출처는 대상 프로젝트의 README, `docs/`, 영상 폴더의 `brief.md`와 `script.md`, 사용자가 준 내용이다. 데모 장면에만 나오는 숫자(예: script.md의 "엑셀 30개")는 영상 속 장면 묘사로만 쓴다("영상에서는 엑셀 30개를 한 번에 합쳐요"는 되고 "최대 30개까지"는 안 된다). 장면 묘사는 화자의 경험이 아니라서 "사용자 제공" 출처가 필요 없다. 제품 한도나 성과로 쓰려면 README나 사용자 제공 출처가 있어야 한다.

## 출력 폴더

- 사용자가 경로를 주면 그 경로.
- 영상 폴더(`videos/<slug>/`, 안에 `brief.md`가 있는 폴더)를 대상으로 하면 그 폴더.
- 그 밖에는 대상 프로젝트 루트의 `marketing/<YYYY-MM-DD>-<slug>/`. slug는 기능 이름을 영어로 옮겨 소문자와 하이픈으로 쓴다(예: 엑셀 병합은 `excel-merge`). 기능이 여럿이면 제품 이름의 로마자 표기를 쓴다.

## brief (입력)

1단계에서 항상 출력 폴더에 `brief.json`으로 저장한다. 다음 단계와 검수가 모두 이 파일을 읽는다. posts.json 안의 `brief`는 검사기용 요약(`product`, `is_ad`, `affiliate`)이고, 둘이 다르면 `brief.json`이 맞다. 모르는 필드는 비운다. `voice_profile` 경로는 대상 프로젝트 루트 기준이고, 비어 있으면 `marketing/voice.md`다.

```json
{
  "product": "제품이나 기능 이름",
  "one_liner": "무엇을 해 주는지 한 문장",
  "facts": [
    {"text": "엑셀 30개를 버튼 한 번에 합친다", "source": "README.md"},
    {"text": "베타 사용자 120명", "source": "사용자 제공"}
  ],
  "audience": "누구의 어떤 순간 (예: 매주 월요일 보고서 만드는 5년 차 직장인)",
  "audience_numbers": ["월급 300만 원", "주 5시간"],
  "channels": ["youtube", "instagram", "threads", "x", "product"],
  "goal": "lead | save | sell | awareness",
  "is_ad": false,
  "affiliate": false,
  "free_resource": "범용 자료가 있으면 이름 (예: 정부지원금 총정리 PDF)",
  "timely_hook": "시의성 있는 이슈나 제도 변화 (없으면 빈 값)",
  "voice_profile": "marketing/voice.md",
  "avoid_recent": ["최근 다룬 주제나 훅 (같은 날 같은 주제 겹치기 방지)"],
  "assumptions": []
}
```

`facts`의 각 항목은 출처가 있어야 글에 쓸 수 있다. 출처 없는 숫자와 제품 동작 주장은 글에 넣지 않는다. 계정 주인의 경험("월요일마다 2시간 붙여 넣었어요")도 사실이다. 1인칭 경험은 `facts`에 출처 "사용자 제공"으로 있을 때만 쓴다.

`is_ad`는 다른 브랜드에서 돈이나 물건을 받고 쓰는 글일 때 참이다. 자기 계정이 자기 제품을 홍보하는 글은 `is_ad`가 아니다. `affiliate`는 수수료를 받는 링크가 있을 때 참이다.

## angles (marketer-angle 출력)

`angles.md`에 사람용 표, 같은 내용을 `angles.json`에 둔다.

```json
{
  "candidates": [
    {
      "id": "a1",
      "angle_type": "나와 닮은 사람의 숫자 사연",
      "title_draft": "월급 300만 원 직장인이 보고서 시간을 주 5시간 줄인 순서",
      "audience_number": "월급 300만 원",
      "timeliness": "없음 | 근거 한 줄",
      "facts_used": ["베타 사용자 120명"],
      "risk": "주력 주제와 어긋남 여부, 과장 위험"
    }
  ],
  "picked": "a1",
  "skipped": [{"angle_type": "터진 이슈에 즉시 반응", "reason": "timely_hook 없음"}],
  "assumptions": []
}
```

## posts (marketer-copy 출력)

`posts.json`이 기계용 원본이고 `posts.md`는 사람이 읽는 같은 내용이다. 둘이 다르면 `posts.json`이 맞다.

```json
{
  "brief": {"product": "...", "is_ad": false, "affiliate": false},
  "angle": "a1",
  "posts": [
    {
      "id": "threads-1",
      "channel": "threads",
      "kind": "post",
      "title": null,
      "cover": null,
      "slides": [{"title": "장 제목", "body": "장 본문"}],
      "body": "원글 본문",
      "replies": ["답글 1", "답글 2"],
      "hashtags": [],
      "cta": "의견 | 저장 | 리드 | 없음 중 실제 문구",
      "disclosure": null,
      "assumptions": []
    }
  ]
}
```

- `channel`: `youtube`, `instagram`, `threads`, `x`, `product` 중 하나.
- `kind`: youtube는 `video`(title과 body가 설명) 또는 `shorts`, instagram은 `carousel`(cover와 slides가 있음) 또는 `caption`, threads와 x는 `post`, product는 `intro`.
- `cta`: 실제로 게시될 CTA 문장. 영상 동반 모드의 youtube post는 brief.md `## Call to action`의 첫 줄을 그대로 넣는다. 앱이 그 줄을 설명에 붙이므로 검수가 그 문장을 봐야 한다.
- `assumptions`: 한 항목에 한 가정. md 파일과 보고에서는 `가정:` 한 줄에 ` / `로 이어 쓴다.
- `angle`: `angles.json`의 id. 영상 동반 모드처럼 각도 단계가 없으면 `"purpose"`.
- `slides`: 인스타 캐러셀일 때만 채운다. 그 밖에는 빈 배열.
- `disclosure`: 광고나 제휴일 때 본문 첫머리에 넣은 표기 문장. 본문에도 실제로 있어야 한다.
- 영상 폴더가 대상이면 `caption.md`도 쓴다. 내용은 youtube post의 `body`와 같은 평문이고, 해시태그는 마지막 줄에 한 번만 둔다. 제목, 머리말, 채널별 절, CTA를 넣지 않는다. 스텔스컷은 이 파일 전체를 `{caption}`으로 쓰고, 여기서 `#태그`를 뽑아 `{hashtags}`로 쓰고, CTA는 brief.md의 `## Call to action`에서 따로 채운다. `check_post.py`는 posts.json 옆의 caption.md를 YouTube 설명으로 같이 검사한다.
- 스텔스컷은 caption.md 끝의 해시태그 줄을 `{caption}`에서 빼고 `{hashtags}`로만 낸다. 해시태그를 본문 중간에 두면 `{caption}`에 남아서 설명에 두 번 나온다. 그래서 마지막 줄에만 둔다.

## flow (marketer-video-flow 출력)

`flow.md` 한 파일. 형식은 marketer-video-flow 스킬 본문에 있다. 끝에 `## brief.md에 넣을 절` 블록을 두어 video-studio brief에 그대로 붙일 수 있게 한다.

## review (marketer-review 출력)

`review.md`와 `check_post.py --json` 결과. 다시 검수하면 이전 `review.md`를 `review-<n>.md`(n은 1부터)로 옮긴 뒤 새로 쓴다. 상태는 셋 중 하나다.

- `PASS`: 올려도 된다. 판단 항목에서도 고칠 것을 못 찾았다.
- `FIX`: 반응을 떨어뜨리거나 AI 티가 나는 줄이 있다. 줄마다 고칠 이유와 고친 문장이 있다.
- `BLOCK`: 하드 한도 초과, 광고 표기 누락, 법규 위험, 채울 자리 남음. 고치기 전에는 게시하지 않는다.

앱이 자동 게시할 때는 `PASS`인 post만 올린다.
