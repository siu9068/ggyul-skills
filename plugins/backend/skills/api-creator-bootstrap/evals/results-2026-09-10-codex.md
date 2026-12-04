# Eval Run — 2026-09-10 (Codex 라우팅 하네스 + 크로스런타임 멱등 테스트)

두 가지를 새로 쟀다. Codex에서의 라우팅 전수 측정(`evals/run-codex.sh`가 이번에 생겼다)과, 같은
스킬을 Claude와 Codex에서 각각 두 번 돌려 산출물을 비교한 것. 앞선
[results-2026-09-10.md](results-2026-09-10.md)의 "닫지 않은 것" 중 두 항목을 닫는다.

## 1. `evals/run-codex.sh` — `run.sh`의 Codex 판

같은 `trigger-eval.json`, 같은 픽스처, 같은 경쟁 스킬 목록을 쓴다. 두 가지만 다르고 둘 다
런타임이 강제한 것이다. 경쟁 스킬은 `.codex/skills/`에 깔고, Codex에는 `Skill` 도구가 없으므로
판정은 "처음 연 스킬 파일"로 한다.

하네스 자체에 가드를 하나 넣었다. `assets/` 아래에 `SKILL.md`가 살아 있으면 점수를 내기 전에
에러로 죽는다. 그 파일이 다시 `SKILL.md`가 되는 순간 `{{PLACEHOLDER}}`짜리 `api-creator`가
경쟁 필드에 끼어들고, 거기로 가는 negative가 전부 무의미해지기 때문이다.

## 2. Codex 라우팅 — 13/14

| # | want | got | |
|---|---|---|---|
| 0, 1, 2, 4, 5, 6, 7 | true | `api-creator-bootstrap` | PASS |
| **3** | true | `skill-ops` | **FAIL** |
| 8 | false | `api-creator` | PASS |
| 9 | false | `test-checker` | PASS |
| 10 | false | `skill-ops` | PASS |
| 11 | false | `(none)` | PASS |
| 12, 13 | false | `fe-guide-bootstrap` | PASS |

### #3은 회귀가 아니다. 원래 불안정한 행이다

`이 프로젝트 컨벤션에 맞는 api 만드는 스킬이랑 테스트 점검 스킬 한 번에 만들어줘`

1회 관측으로 결론짓지 않는다는 규칙대로 7회씩 쟀다.

| description | #3 결과 |
|---|---|
| 재배열 **전** (836자, 창 안 영어만, 배타조건 없음) | **4/7** |
| 재배열 **후** (718자, 창 안 영어만, 배타조건 있음) | **4/7** |

동일하다. 전체 eval에서 나온 FAIL 1회와 변경 전의 PASS 1회는 둘 다 노이즈였다.

원인은 창 폭이다. Codex의 138자 창 안에서 이 스킬의 description은 **영어뿐**인데, 경쟁자
`skill-ops`의 창은 `"스킬 만들어줘", "스킬 고쳐줘", "스킬 세트 만들어줘"`로 시작하는 한국어로
꽉 차 있다. 한국어로 "스킬 만들어줘" 모양을 한 쿼리는 그쪽으로 끌린다. `screen-creator-bootstrap`
쪽에서 같은 실패가 3건 더 나왔고(21/24), 전부 같은 모양이다.

창 안에 한국어 판별어를 넣으면 닫히겠지만 그만큼 영어를 빼야 하는 맞교환이고, Claude 점수가
지금 만점이라 양쪽 런타임 4회 재측정이 따라온다. 측정만 해두고 손대지 않았다.

## 3. 크로스런타임 멱등 테스트

시드 커밋이 같은 샌드박스 두 개(`9cd4f0e`)에 스킬을 한 벌만 두고 `.codex/skills`를
`.claude/skills`로 심볼릭 링크해서, **양쪽 런타임이 같은 위치의 같은 파일을 읽게** 했다.
프롬프트도 동일하다. 각 샌드박스에서 같은 프롬프트로 두 번 돌렸다.

### 1회차: 두 런타임의 산출물이 같다

| | Claude Code | Codex |
|---|---|---|
| 생성 디렉터리 | `api-creator`, `test-checker` | 동일 |
| `check.sh` | **35 PASS / 0 FAIL, exit 0** | **35 PASS / 0 FAIL, exit 0** |
| `.codex/skills` 심볼릭 링크 | 생성됨 | 생성됨 |
| 매니페스트 밖 파일 | 없음 | `assets/discovery-profile.md` 1건 |

### 2회차: 어느 쪽도 멱등하지 않다

| | 변경된 파일 | 삭제된 파일 |
|---|---|---|
| Claude Code | `api-creator/SKILL.md` | **`nestjs-migration/SKILL.md`** |
| Codex | `api-creator/SKILL.md`, `assets/codebase-context.md`, `assets/discovery-profile.md`, `assets/gate2-plan-template.md`, `package.json` | 없음 |

2회차 후에도 양쪽 다 `check.sh` 35/35, exit 0이다. 페어 자체는 유효하다.

**Claude 2회차의 삭제가 진짜 결함이다.** 1회차는 `nestjs-migration`을 "전제 조건이 전부 없는
동작하지 않는 위임처"라고 **보고**했다. 2회차는 그 보고를 **실행**했다. 이 레포 방법론이
경고하는 드리프트 그대로다. 스킬에 명시 규칙을 넣었다. Finding은 다음 실행에서 같은 말로 다시
보고할 뿐 실행하지 않으며, 이 스킬은 자기가 생성하지 않은 것을 삭제하지 않는다.

Codex의 `discovery-profile.md`도 같이 닫았다. Discovery Profile은 Gate B2 메시지와 Brief에
보여주는 것이지 파일로 쓰는 것이 아니다.

## 4. 아직 안 닫힌 것

- 창 안의 한국어 대 영어 맞교환 (위 2절). Codex 실패의 지배적 원인이다.
- `screen-creator-bootstrap`의 Codex 실패 3건이 회귀인지 원래 구멍인지는 안 쟀다.
  `api-creator-bootstrap` #3이 회귀가 아니었으니 같을 가능성이 높지만 추정이다.
- 2회차 비멱등이 남긴 변경들이 개선인지 표류인지는 파일 해시로만 봤고 내용을 읽지 않았다.
- 나머지 31개 스킬은 여전히 라우팅 하네스가 없다.
