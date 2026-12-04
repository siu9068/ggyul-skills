# Eval Run — 2026-09-10 (Codex 라우팅 전수 측정)

`evals/run-codex.sh`가 생겼다. `run.sh`의 Codex 판이고 같은 `trigger-eval.json` 24건, 같은
인라인 Next.js 샌드박스, 같은 경쟁 스킬 목록을 쓴다. 다른 것은 둘뿐이고 둘 다 런타임이 강제한
것이다. 경쟁 스킬은 `.codex/skills/`에 깔고, Codex에는 `Skill` 도구가 없으니 판정은 "처음 연
스킬 파일"로 한다.

배경과 기법은 `backend/skills/api-creator-bootstrap/evals/results-2026-09-10-codex.md`에 있다.

## 결과 — 21/24, 0 errored

| # | want | got | |
|---|---|---|---|
| **3** | true | `skill-ops` | **FAIL** |
| **5** | true | `skill-ops` | **FAIL** |
| **7** | true | `skill-ops` | **FAIL** |
| 나머지 21건 | | | PASS |

Claude 쪽 같은 날 측정은 **24/24**다. 실패 3건은 Codex 전용이다.

## 세 건이 같은 실패다

```
#3  이 프로젝트 컨벤션에 맞는 화면 생성 스킬이랑 컴포넌트 공통화 점검 스킬 한 번에 만들어줘
#5  프론트 화면 찍어내는 스킬을 이 레포 디자인시스템이랑 컴포넌트 폴더 구조에 맞춰서 만들어줘
#7  api-creator-bootstrap 프론트 버전 만들어줘
```

셋 다 한국어이고 셋 다 "스킬 ... 만들어줘" 모양이며 셋 다 `skill-ops`로 갔다.

원인은 Codex의 창 폭이다. 스킬 전체가 공유하는 예산이라 이 마켓플레이스 3개 플러그인을 다 깔면
스킬당 약 138자만 모델에게 보인다. 그 창 안에서 이 스킬의 description은 영어로 시작하는데
(`Generates a Next.js repo's screen-creator + component-checker skill pair: "set up screen-creator
here", ...`), 경쟁자 `skill-ops`의 창은 `"스킬 만들어줘", "스킬 고쳐줘", "스킬 개선해줘",
"스킬 세트 만들어줘"`로 시작하는 한국어로 꽉 차 있다. 한국어로 스킬 생성을 요청하면 그쪽이 이긴다.

`api-creator-bootstrap`에서도 같은 모양의 실패가 1건 나왔다(13/14). 그쪽은 7회 재측정으로
**재배열 전 4/7, 재배열 후 4/7**로 동일해서 회귀가 아님이 확인됐다. 여기 3건은 같은 비교를
하지 않았으므로 회귀인지 원래 구멍인지 모른다.

## 손대지 않은 이유

닫으려면 창 안에 한국어 판별어를 넣어야 하고, 138자에서 그건 영어를 빼는 맞교환이다. Claude
점수가 24/24 만점이라 바꾸면 양쪽 런타임을 다시 재야 한다. 측정만 기록해 둔다.

`skill-ops` 쪽 창을 좁히는 방향도 있지만, 그 스킬은 의도적으로 스킬 작업의 단일 진입점이라
넓은 트리거가 설계다. 좁히면 그쪽 라우팅이 나빠진다.
