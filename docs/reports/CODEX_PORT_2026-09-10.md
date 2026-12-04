# Codex 포팅 — 33개 스킬 전수 작업 기록 (2026-09-10)

이 마켓플레이스를 Claude Code와 OpenAI Codex CLI 양쪽에서 쓰기 위한 작업. 전제부터 적으면,
**배포는 손댈 게 없었다.** Codex는 `.claude-plugin/marketplace.json`을 그대로 읽고 같은
`플러그인:스킬` 이름으로 노출한다. 고칠 것은 스킬이 **말하는 내용** 쪽이었다.

측정 환경: Codex CLI 0.153.4, Claude Code 2.1.266. 모든 Codex 실험은 별도 `CODEX_HOME`에서
돌렸고 사용자의 실제 `~/.codex` 설정과 자격증명은 건드리지 않았다.

## 1. 런타임 차이 (전부 실측)

| | Claude Code | Codex CLI |
|---|---|---|
| 프로젝트 스킬 | `.claude/skills/` | `.codex/skills/`, `.agents/skills/` (`.claude/`는 안 봄) |
| 메모리 파일 | `CLAUDE.md` | `AGENTS.md` |
| 플러그인 안의 스킬 | `<skill>/SKILL.md` 하나만 | 그 아래 **모든** `SKILL.md` |
| description | 안 자름 | 전체 스킬이 공유하는 예산에 맞춰 자름 |
| 모르는 frontmatter | 인식 | 조용히 무시, 파싱 에러 없음 |
| `Skill(x:y)` 호출 | 실제 도구 | 없음, SKILL.md 파일을 읽음 |
| `AskUserQuestion`, `TodoWrite`, `Agent` | 있음 | 없음 |
| `${CLAUDE_PLUGIN_ROOT}` | Bash 환경에는 **unset** | 없음 |
| `!bash` frontmatter 주입 | 로드 시 실행 | 리터럴 텍스트로 남음 |
| 훅, `commands/` | 지원 | 없음 |

## 2. description 예산은 고정값이 아니다

Codex가 직접 말해준다.

> Skill descriptions were shortened to fit the skills context budget. Codex can still see every
> skill, but some descriptions are shorter. Disable unused skills or plugins to leave more room.

**공유** 예산이라 스킬을 더 깔수록 스킬당 몫이 준다. 같은 날 두 번 측정했다.

| 설치 상태 | 스킬당 렌더 길이 |
|---|---|
| 이 마켓플레이스 1개 플러그인 + 기존 스킬들 | 186~190자 |
| 3개 플러그인 전부 + 기존 스킬들 | 136~141자 |

두 경우 모두 렌더된 문자열은 원본의 정확한 prefix였다. Claude Code는 자르지 않는다.
이 레포의 1284자짜리 `toolkit:project-setup` description이 통째로 전달된다.

그래서 이건 **길이 문제가 아니라 순서 문제**다. 지우지 않고 앞으로 옮긴다. 33개 전부
"무엇을 만드는가 + 가장 강한 트리거 + 배타조건"을 앞에 두도록 재배열했다.

작업 전에는 대부분의 스킬이 창 안에서 트리거도 배타조건도 못 만났다. 예를 들어
`api-creator-bootstrap`은 187자를 전부 "무엇을 만드는가"에 쓰고 문장 중간에서 잘렸다.

## 3. Codex 전용 결함 하나: `assets/` 템플릿이 유령 스킬로 등록됨

Codex는 스킬 디렉터리 아래 모든 `SKILL.md`를 등록한다. Claude Code는 `<skill>/SKILL.md`
하나만 본다(중첩 마커 스킬로 양쪽 다 확인). 그래서 Codex에서는 존재하지 않는 스킬 5개가
떠 있었다.

```
backend:api-creator    <- api-creator-bootstrap/assets/template/SKILL.md   ({{FRAMEWORK}} 상태)
backend:test-checker   <- api-creator-bootstrap/assets/template-test-checker/SKILL.md
backend:fe-guide       <- fe-guide-bootstrap/assets/template/SKILL.md
frontend:screen-creator     <- screen-creator-bootstrap/assets/template/SKILL.md
frontend:component-checker  <- screen-creator-bootstrap/assets/template-component-checker/SKILL.md
```

프로젝트에 안 맞춰진 `api-creator`가 생성된 진짜 페어를 가리는 건, 부트스트랩 스킬이
막으려고 존재하는 바로 그 실패다. 5개 전부 `SKILL.md.tpl`로 이름을 바꾸고 복사 단계에
`mv`를 넣었다. 재설치 후 유령 0개 확인.

## 4. 도구 이름이 없다고 사람이 없는 건 아니다

여러 스킬이 "비대화형 = `AskUserQuestion`이 없음"으로 판정하고 있었다. Codex에는 그 도구가
영원히 없으므로, 사용자가 앞에 앉아 있는 Codex 세션이 스스로를 headless로 읽고 승인 게이트를
조용히 건너뛴 뒤 정상으로 보이는 리포트를 낸다. 판정 기준을 "답할 사람이 있느냐"로 바꾸고,
구조화된 질문 도구가 없는 런타임은 같은 번호 질문을 평문으로 하도록 했다.

Claude 경로는 전부 **가산적으로** 유지했다. 기존 도구를 이름 그대로 기본값에 두고 뒤에
폴백을 덧붙였다. 치환하면 Claude 쪽 게이트가 같이 약해진다.

## 5. 생성물이 양쪽에서 보이게

생성 스킬을 `<target>/.claude/skills/`에 까는 부트스트랩들은 이제 한 줄을 추가한다.

```bash
mkdir -p .codex && ln -sfn ../.claude/skills .codex/skills
```

`.codex/`가 이미 있거나 `codex`가 PATH에 있을 때만 실행한다. 멱등하고, Codex가 심볼릭
링크된 스킬 루트와 개별 스킬 디렉터리를 모두 따라가는 것을 확인했다. 사본이 아니라 링크라
재실행 때 갱신할 필요가 없다.

## 6. 검증

### 라우팅 (하네스가 있는 2개 스킬, 실제 `claude -p`)

| 스킬 | 작업 전 | 작업 후 |
|---|---|---|
| `api-creator-bootstrap` | 14/14, 0 errored | **14/14, 0 errored** |
| `screen-creator-bootstrap` | 3패스 69/72 (2026-09-09 기록) | **24/24, 0 errored** |

`api-creator-bootstrap`은 두 번 쟀다. 자기 description만 바뀐 상태에서 한 번, 경쟁 스킬
32개의 description이 전부 바뀐 상태에서 또 한 번. 두 번 다 14/14이고 negative 6건의
도착지까지 베이스라인과 동일했다. 라우팅은 상대적이라 이 두 번째 측정이 중요하다.

### Codex 라우팅 (`evals/run-codex.sh`, 전수)

| 스킬 | Claude | Codex |
|---|---|---|
| `api-creator-bootstrap` | 14/14 | **13/14** |
| `screen-creator-bootstrap` | 24/24 | **21/24** |

실패 4건은 전부 한국어 "스킬 ... 만들어줘" 모양이 `skill-ops`로 끌린 것이다. 138자 창에서
이 부트스트랩들의 description은 영어로 시작하는데 `skill-ops`의 창은 한국어 트리거로 꽉 차
있다. `api-creator-bootstrap`의 1건은 7회 재측정으로 재배열 전 4/7, 재배열 후 4/7이라
회귀가 아니라 원래 불안정한 행임이 확인됐다. 상세는 각 스킬의 `evals/results-2026-09-10-codex.md`.

### 동작

- `api-creator-bootstrap` 전체 실행 1회(샌드박스, 38턴, $5.35): `check.sh` **35/35**,
  `.tpl` 잔존 0, `.codex/skills` 심볼릭 링크 생성, Codex가 생성된 페어를 플레이스홀더가
  아닌 실제 맞춤 description으로 인식.
- `check-template.sh`: api-creator-bootstrap 51 PASS, screen-creator-bootstrap 115 PASS, 둘 다 exit 0.
- 33개 SKILL.md 전부 `yaml.safe_load` 통과, `name`과 디렉터리명 일치.
- 인용 트리거/식별자 유실 4건은 모두 같은 표현을 쪼개거나 압축한 것이고 토큰은 전부 남았다.

## 7. 이 작업이 찾았지만 닫지 않은 것

- **`CLAUDE_PLUGIN_ROOT`는 Claude Code의 Bash 환경에 unset이다.** 런타임 판정에 쓰면 안 된다.
  `project-memory-init`의 훅 설치 게이트가 처음에 이걸로 판정하게 작성됐다가, Claude에서
  Step 4 전체를 건너뛰는 회귀가 될 뻔했다. `CLAUDECODE=1`로 교체했다. 경로 해석용으로
  `${CLAUDE_PLUGIN_ROOT:-}`를 첫 후보로 쓰고 폴백을 두는 것은 문제없고, 그렇게 쓰는 곳은
  전부 폴백을 갖고 있다.
- **136자 창에서는 배타조건까지 다 들어가지 않는다.** 32개 중 18개가 트리거와 배타조건을
  모두 싣고, 나머지는 정체성과 트리거까지만 싣는다. 그중 이 레포에 실제 근접 경쟁자가 있는
  것은 `goal`, `spec-review`, `skill-ops` 3개다. 더 조이려면 트리거를 빼야 하는 맞교환이고,
  이 3개에는 라우팅 하네스가 없어 측정 없이 바꾸는 셈이라 손대지 않았다.
- ~~**Codex 라우팅 하네스가 없다.**~~ 같은 날 만들어서 전수로 쟀다. `evals/run-codex.sh`가
  두 부트스트랩에 붙었고 결과는 `api-creator-bootstrap` 13/14, `screen-creator-bootstrap`
  21/24다. 실패 4건은 전부 한국어 "스킬 만들어줘" 모양이 `skill-ops`로 끌린 것이고, 138자
  창에서 한국어와 영어가 자리를 다투는 문제다. `api-creator-bootstrap`의 1건은 7회 재측정으로
  재배열 전후 모두 4/7이라 회귀가 아님을 확인했다. 상세는 각 스킬의
  `evals/results-2026-09-10-codex.md`.
- **크로스런타임 멱등 테스트도 같은 날 했다.** 동일 시드 샌드박스에서 두 런타임이 같은 파일을
  읽게 하고 각각 두 번 돌렸다. 1회차 산출물은 양쪽 다 `check.sh` 35/35로 동등했다. 2회차는
  어느 쪽도 멱등하지 않았고, Claude 2회차가 1회차의 Finding을 실행에 옮겨
  `.claude/skills/nestjs-migration/`을 삭제했다. 그 드리프트와 Codex가 남긴 매니페스트 밖
  파일은 스킬에 명시 규칙을 넣어 닫았다.
- **1024자 상한.** CONTRIBUTING이 적어둔 값이지만 이 버전 Claude Code에서 잘리는 것은 확인되지
  않았고, 작업 전에 이미 11개가 초과였다. 재배열로 3개가 더 넘어 지금 14개다.
- **Tier 3 실행 모델은 미측정.** `goal`, `spec-implementer`, `feature-builder`의 팬아웃
  폴백은 "병렬이 기본, 팬아웃이 없는 런타임에서만 순차"로 썼지만, Claude에서 순차 경로를
  고르지 않는다는 것을 실제로 재보지는 않았다.
- **실제 프로젝트에서는 아무것도 돌리지 않았다.**

---

# 후속 (같은 날) — description을 원문의 상위집합으로 되돌림

## 왜

위 작업은 33개 중 32개의 description을 **다시 썼다**. 에이전트에게 준 규칙은 "정보를 삭제하지
말라"였는데, 그건 의미를 지키는 규칙이지 텍스트를 지키는 규칙이 아니다. 원문과의 유사도를 재보니
`infographic-doc` 0.14, `spec-implementer` 0.16, `auto-commit-push`와 `spec-review` 0.20까지
내려갔다. 원문이 그대로 남은 스킬은 `spec-creator` 하나였고, 그건 손대지 말라고 지시한 스킬이다.

그리고 그 32개 중 Claude에서 측정한 것은 2개뿐이었다. Claude에서 이미 잘 동작하던 스킬들이
기준이라면, 30개는 측정 없이 기준선을 건드린 것이다.

## 무엇으로 바꿨나

Claude는 description을 자르지 않는다. 그러니 새 description을 원문의 **상위집합**으로 만들면
Claude가 읽던 텍스트는 한 글자도 안 바뀐다.

```
description = [리드 138자 이내] + " " + [원문 그대로]
```

리드는 Codex의 창에 들어갈 몫이고, 그 뒤는 원문이다. 희망이 아니라 스크립트로 검증되는
불변식이다: `assert old_description in new_description`.

## 검증

- **불변식 33/33 통과.** 모든 스킬의 현재 description이 원문을 그대로 포함한다.
- **본문은 HEAD와 바이트 동일**, `description` 외의 frontmatter 키도 전부 동일. 바뀐 것은
  description 블록뿐이다.
- 리드 32개 전부 138자 이내, 인용부호와 백틱 균형 맞음.

### 라우팅

| | 원래 기준선 | 재배열판 | 상위집합판 |
|---|---|---|---|
| `api-creator-bootstrap` (Claude) | 14/14 | 14/14 | **14/14** |
| `screen-creator-bootstrap` (Claude) | 69/72 (3패스, 약 23/24) | 24/24 | **약 23/24** |
| `api-creator-bootstrap` (Codex) | 미측정 | 13/14 | 13/14 |
| `screen-creator-bootstrap` (Codex) | 미측정 | 21/24 | 19/24 |

`screen-creator-bootstrap`의 Claude 1패스는 21/24로 나왔고 실패 3건이 전부 `(none)`이었다.
1회 관측으로 결론짓지 않는 규칙대로 7회씩 다시 쟀다.

| 행 | 상위집합판 7회 | 판정 |
|---|---|---|
| `#4` project-tailored screen-creator | **7/7** | 노이즈였다 |
| `#10` set up the screen builder skills here | **6/7** | 노이즈였다 |
| `#7` api-creator-bootstrap 프론트 버전 만들어줘 | **2/7** | 기존 천장 |

`#7`은 2026-09-09에 이미 3/7로 측정되고 턴 예산을 8로 올려도 2/5로 같아서 "약 40% 트리거율의
진짜 언더트리거, 더 손대면 추측"이라고 결론난 행이다. 2/7은 같은 대역이고 새 회귀가 아니다.

Codex는 21/24에서 19/24로 내려갔다. 실패는 전부 이미 알려진 `skill-ops` 충돌이다. Claude가
기준이라는 전제에서는 받아들일 교환이다.

## 이 과정에서 내가 만든 버그 두 개

기록해 둔다. 같은 실수를 반복하지 않기 위해서다.

1. **인용부호 균형 검사에 아포스트로피를 넣었다.** `repo's` 같은 소유격이 전부 홀수로 잡혀서
   정상 리드가 거부되고 `"Generates a backend."` 20자짜리로 잘렸다. 균형 검사는 `"`와 백틱만
   본다.
2. **description이 마지막 키인 파일에서 프론트매터 닫는 `---` 앞 개행을 잃었다.** 줄 리스트를
   자르고 이어붙이면서 마지막 빈 줄이 사라졌다. 프론트매터는 여는 구분자, 본문, 닫는 구분자를
   따로 잡아서 닫는 구분자를 명시적으로 다시 붙여야 한다.

둘 다 되돌리고 다시 했으며, 지금은 파일마다 되읽어서 `description` 일치, 본문 바이트 동일,
구분자 보존을 개별로 단언한다.
