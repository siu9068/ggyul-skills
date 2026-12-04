# Auto mode: run on the recommendations

The user asked for the video without the usual questions: "추천대로 해줘", "알아서 끝까지", "질문 없이",
"auto mode", "자동 모드로". Every question this flow normally asks gets its recommended answer, with one
confirmation at the start and stops only for money. Write `Run: auto` in `brief.md`, so a resumed video
keeps the mode; a later message from the user ("여기선 물어봐") ends it.

## What runs without asking

| Normal stop | Auto answer |
|---|---|
| Brief headings (stage 1) | The default you would have proposed for each, read from the project or the request |
| Narration on or off | On when `DEEPINFRA_API_KEY` and `DEEPINFRA_TTS_VOICE` are both set, else off. Say which in the start confirmation |
| Concept pick | Call the concept worker with picker `worker`; it picks and you show the pick in the start confirmation |
| Script interview | Hand `technical-video-script` the full brief and tell it to take its own defaults for anything still open |
| Global installs (setup) | Approved. Pass `install approved (auto)` to every setup call |
| Downloads: music, sound effects, stock, three.js, a reference film given as a link | Approved. Pass the download approval to every worker, as stage 5 does |
| App code: the debug-only `-recordTimeScale` argument for a slow take | Approved. Pass `app edit approved (auto)` to record; it still lists the files it changed in its report |
| Storyboard approval (stage 5) | Shown as information, then continue. A shotcraft `REVISE` is fixed by re-running shotcraft once; issues left after that are listed in the report |
| Judge `restructure` | Rebuild without asking, at most once per scene; a second `restructure` on the same scene becomes a gap in the report |
| Judge `ask` | Take the judge's own recommended fix |
| Preview go (stage 10) | Skip the wait; give the Studio URL in the report for later hand edits |
| Any other ambiguous input | The sensible default, stated in the report, never a question |

## What still stops

Paid calls stop at their own moment with the real number, as they do now: the narration gate in
`video-studio-narrate` (the text and its character count) and the judge call plan in `video-studio-judge` (number of
headless calls). The user said these stay manual. A decline there continues the run without that item:
narration off, or the judge's gates only (measured from the file, no model calls) with snapshots.

A real blocker also stops: a gate that fails twice, a missing credential the video needs, a licence that
does not allow use. Report it the way `STOPPED at <stage>` says.

## The start confirmation

After stage 1 has read the project and the concept worker has picked, send one message and wait for one
yes. It holds everything the run will decide on its own:

```
자동 모드로 진행합니다. 아래 내용으로 끝까지 갑니다. 진행할까요?
brief: <subject>, <length>초, <formats>, <languages>, <tone>, CTA "<cta>"
내레이션: on (클론 목소리) | off (<이유>)        음악: YouTube 무료 곡 우선
콘셉트: <name>, <한 줄 이유>
녹화: <flows> | 없음        추가 산출물: <deliverables> | 없음
설치: core와 스토리보드가 고른 엔진 그룹 (setup이 목록을 보고)
다운로드: 음악, 효과음, 스톡을 장면에 필요한 만큼 (라이선스 규칙은 그대로)
앱 코드: 움직이는 화면의 슬로 테이크에 debug 전용 인자 추가 | 없음 (<이유>)
나중에 묻는 것: 내레이션 비용, judge 호출 수 (해당하는 것만)
```

Write it in the user's language; the lines above are the Korean form.

A yes there counts as the user's yes for every row of "What runs without asking" for this video. A
change ("영어판도", "내레이션 빼고") updates the brief and the message once; then go.

## Report

Add one line to the report: `auto: <what was decided without asking, one item each>`, so the user can see
every default that shaped the video.
