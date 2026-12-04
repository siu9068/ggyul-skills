---
name: skill-ops
description: >-
  스킬 작업 단일 진입점. "스킬 만들어줘", "스킬 고쳐줘", "스킬 개선해줘", "스킬 세트 만들어줘", "create a skill", "fix this skill",
  "build a skill set". Single entry point for ALL skill operations — creating new skill(s) OR
  editing existing ones. Triages the request FIRST, then routes — an edit/improve request is
  delegated to anthropic-skills:skill-creator, a new single skill is delegated to anthropic-skills:skill-creator, and a new
  orchestrator + worker set is built here in one batch run (orchestrator-workers pattern). 스킬 관련
  모든 작업의 단일 진입점 — 신규 생성이든 기존 수정이든 여기서 시작. 요청을 먼저 라우팅한다 — 수정·개선이면 anthropic-skills:skill-creator에 위임, 신규 1개면
  anthropic-skills:skill-creator에 위임, 신규 세트면 여기서 오케스트레이터+워커를 원샷 배치로 생성. Triggers — "스킬 만들어줘", "이거 스킬로 만들어줘", "스킬
  고쳐줘", "스킬 개선해줘", "스킬 수정해줘", "스킬 세트 만들어줘", "오케스트레이터랑 워커로 쪼개서 스킬 만들어", "여러 스킬을 한 번에 만들어", "X 하는
  파이프라인을 스킬 세트로", "create a skill", "turn this into a skill", "improve/fix this skill", "build a
  skill set".
---

# 스킬 작업 단일 진입점 (라우터 + 세트 원샷 생성)

스킬 관련 요청은 전부 여기로 들어온다. 0단계에서 **의도를 라우팅**한다 — 기존 스킬
수정이거나 신규 1개면 `anthropic-skills:skill-creator`로 전환하고, 신규 세트면 오케스트레이터
1개 + 워커 N개를 한 세션에서 전부 생성한다. 이 문서에서 skill-creator는 항상
`anthropic-skills:skill-creator`를 가리킨다.
skill-creator는 구조상 한 번에 스킬 1개만 만들므로, 이 스킬을 실행하는 세션이 상위
오케스트레이터가 되어 스킬을 하나씩 순차 생성한다.

전체 흐름 — 각 단계는 게이트 통과 후에만 다음으로:

0. 라우팅 (수정 / 신규1개 / 신규세트) → 게이트: 수정·신규1개는 skill-creator로 **전환**(**eval 게이트 포함**) / 신규 세트만 1단계로
1. 분해 설계 (파일 생성 금지) → 게이트: **사용자 승인 (stop-and-wait)**
2. 워커 생성 → 게이트: 워커별 SKILL.md 존재 + `validate_skill.py` 통과 + description 점검
3. 오케스트레이터 생성 → 게이트: 참조하는 워커 이름이 전부 실제 존재 (`validate_skill.py --prefix`)
4. 자체 점검
5. eval 게이트 (생성/수정한 스킬 전부) → 게이트: 라우팅 eval 통과 (실패 → 수정 → 재-eval) → 요약 보고

1~4단계의 절차는 [references/set-build.md](references/set-build.md), 5단계는
[references/eval-gate.md](references/eval-gate.md)에 있다. 해당 분기에 들어갈 때 읽는다.
승인(1단계 게이트) 이후에는 막히지 않는 한 멈추지 말고 끝까지 진행한다.
애매하면 사용자에게 묻되, 생성 단계를 임의로 중단하지 않는다.

## 0단계 — 라우팅 (스킬 작업의 단일 진입점)

스킬 관련 요청은 전부 여기로 들어온다. 파일을 만들기 전에 **의도부터 분류한다** — 이건
사용자가 아니라 이 스킬이 한다. (rung 0: 이미 있는 스킬로 되는 일이면 새로 만들지 않는다.)

1. **기존 스킬 수정·개선** → skill-creator로 전환한다 (아래 "전환" 참조). 전환 첫 문장에
   수정 대상 경로 + 목표 + **"수정 후 eval 게이트(5단계 기준)까지 통과시켜라"** 를 적는다.
   순수 구조 최적화·SKILL.md 슬리밍·description 트리거 튜닝도 동일하게 전환한다.
2. **신규 — 1개** → skill-creator로 전환한다. 세트 프로세스(1~4단계)를 억지로 태우지 않되,
   **"생성 후 eval 게이트(5단계 기준)까지 돌려라"** 는 지시는 전환 첫 문장에 함께 적는다.
3. **신규 — 세트** → [references/set-build.md](references/set-build.md)를 읽고 1단계로 진행한다.

**전환이란:** 사용자에게 한 줄로 알린 뒤("수정으로 판단 → skill-creator로 진행 (eval 포함)"
또는 "단일 스킬로 판단 → ..."), Skill 도구로 `anthropic-skills:skill-creator`를 이 대화에
로드하고, 그 시점부터 skill-creator의 절차만 따른다. "전환 첫 문장"은 로드 직후 대화에
쓰는 문장이다(도구 인자가 아님). 수정 대상 경로를 모르면 전환 전에 찾고, 못 찾으면 묻는다.
skill-ops의 1~4단계는 적용하지 않고, 5단계 eval 게이트와 최종 보고는 skill-creator의
테스트 루프와 그 결과로 갈음한다. 서브에이전트에 맡기지 않는다 — skill-creator는 사용자가
인터뷰에 답하고 뷰어에서 결과를 검토하는 대화형 루프라, 사용자와 같은 대화에서 돌아야
결과가 좋다. 같은 이유로 비대화형 실행(서브에이전트/cron/headless)에서는 전환하지 않고
라우팅 결과와 전환 첫 문장만 출력하고 정지한다. Skill 도구가 없거나 anthropic-skills가
없는 런타임이면 `superpowers:writing-skills`의 절차로 대체한다.

신규인데 1개/세트가 갈리는 기준 (다음 중 하나라도 해당하면 세트): 단계마다 트리거 맥락이
다르다 / 단계가 독립적으로도 호출된다 / 부작용·권한 경계가 단계별로 갈린다 / 한 SKILL.md에
담으면 description·body가 서로 다른 일을 뒤섞는다. 앞의 세 기준은 1단계의 워커 분리 조건
(a) 독립 트리거 / (c) 트리거 맥락 상이 / (d) 부작용·권한 경계와 같은 축이다 — 세트로 판정한
이유가 곧 그 조각을 워커로 뽑는 근거가 된다. 애매해서 못 가르겠으면 1개짜리·세트짜리
두 분해안을 제시하고 사용자가 고르게 한다 (조용히 한쪽으로 정하지 않는다).

## 1~4단계 — 세트 생성 (승인 게이트 포함)

절차와 skill-creator 지시문 원문은 [references/set-build.md](references/set-build.md).
요약: 1단계는 설계만 제시하고 **이번 턴의 명시적 승인** 전에는 파일을 만들지 않는다
(비대화형 실행이면 설계만 출력하고 정지).
2단계는 워커마다 초안 SKILL.md만 쓰고 eval은 미룬다. 3단계는 오케스트레이터를 마지막에
만든다. 4단계는 [references/checklist.md](references/checklist.md)로 세트 전체를 점검한다.

## 5단계 — eval 게이트 (생성/수정한 스킬 전부, 마지막)

기준과 도구는 [references/eval-gate.md](references/eval-gate.md). 요약: 모든 스킬은
description 라우팅 eval(의도대로 켜지고 형제와 오발동 없음)을 통과해야 "완료"다.
고위험(부작용·코드 실행) 스킬은 동작 eval까지. 실패 → 해당 스킬만 수정 → 재-eval.
비대화형 실행에서는 자동 수정하지 않고 `FAIL`로 보고하고 정지한다.
최종 보고에 스킬별 eval 결과(PASS/FAIL)를 넣는다.

## 기계 검사 도구

판단이 필요 없는 검사는 산문 지시 대신 스크립트로 돌린다 (`pip install pyyaml` 필요).
라우팅 경로와 무관하게, 생성·수정한 모든 SKILL.md에 돌린다.
경로는 이 스킬 디렉터리 기준이다. 다른 cwd에서는 절대경로로 부른다.

```bash
python3 scripts/validate_skill.py <SKILL.md>...                                  # frontmatter 제약
python3 scripts/validate_skill.py <오케스트레이터>/SKILL.md --prefix <세트명> --skills-dir <dir>  # + 워커 존재
```

검사 항목은 anthropic-skills:skill-creator의 `scripts/quick_validate.py`와 맞춰 둔 것이다:
YAML 파싱, name의 kebab-case·64자, description의 angle bracket·1024자 상한, 그리고 본문의
`<세트명>-*` 워커가 전부 존재하는지. description 안의 `": "` 자체는 검사하지 않는다 —
평문 스칼라에 들어간 경우는 YAML 파싱이 이미 터지고, `>-` 블록 스칼라 안에서는 합법이다.
Claude Code 본체는 잘못된 YAML도 관대하게 로드하므로 available_skills에 뜬다는 것은
frontmatter가 유효하다는 증거가 아니다.
