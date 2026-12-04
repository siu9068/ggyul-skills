# 인수인계 — 2026-09-22 스킬 eval 잔여 3건

> **처리 완료 (2026-09-23).** A와 C는 닫혔고, B는 스크립트·픽스처가 닫혔으나 원래 재려던 recap
> 분기는 도달 불가로 판명돼 대체 채점을 넣었다. 결과와 근거는
> [api-creator-bootstrap/evals/results-2026-09-22.md](../../plugins/backend/skills/api-creator-bootstrap/evals/results-2026-09-22.md)
> 의 "4차" 절. 아래는 당시 지시 원문이며, 그중 §2 A의 위치 표와 §2 B의 픽스처 추천은 실제로는
> 불완전하거나 틀렸다 (4차 절 참고).

이 문서 하나만 읽고 이어받을 수 있게 썼다. 이전 세션의 대화 기록은 필요 없다.

## 0. 시작 상태

- 워크트리: `/Users/kwangbok/orca/workspaces/ggyul-skills/tunicate`
- 브랜치: `siu9068/nestjs12-migration-impact-nestjs`, HEAD `7f521e7`
- **전부 커밋 안 됨.** 수정 24개 + 신규 7개가 워킹트리에 있다. 커밋 여부는 사용자 결정이라 손대지 않았다.
  이어받는 세션도 사용자가 시키기 전에는 커밋하지 않는다.
- 신규 파일: `evals/fixtures/{fastapi,go,nestjs-typeorm}-sandbox.sh`, `evals/run-behavior.sh`,
  `evals/results-2026-09-22.md` (api-creator-bootstrap), `plugins/backend/skills/nestjs-bootstrap/evals/`,
  `plugins/toolkit/skills/project-setup/evals/run.sh`

## 1. 여기까지 한 일 (요약, 상세는 각 스킬의 `evals/results-2026-09-22.md`)

`nestjs-bootstrap`을 NestJS 12로 올리고(CJS 유지, vitest 4 + oxlint로 전환), 그 영향으로
`api-creator-bootstrap`(설치된 메이저 감지), `project-setup`(툴체인 선검사)을 고쳤다. 모든 스킬이
라우팅 eval과 동작 eval을 통과한 상태다.

| 스킬 | 라우팅 | 동작 |
|---|---|---|
| nestjs-bootstrap | 20/20 | 헤드리스 스캐폴드 + 독립 재검증 26/26 |
| api-creator-bootstrap | 14/14 | nestjs/fastapi/go/nestjs-typeorm 4개 픽스처 2패스 전부 PASS + Gate B2 대화형 PASS |
| project-setup | 16/16 | 해당 없음 (오케스트레이터) |

## 2. 잔여 3건

### A. 커버리지 지표명이 도구와 안 맞는다 (제일 값쌈, 먼저 할 것)

**증상.** 생성되는 `api-creator`의 기계 텍스트가 line/function 커버리지를 요구하는데, Go의
`go tool cover -func`는 statement만 주고 pytest-cov에는 function 지표가 없다. Go 런과 FastAPI 런의
실행자가 각각 이 문장을 손으로 고쳤다(= 매 생성마다 반복될 편집).

**위치 3곳** (`plugins/backend/skills/api-creator-bootstrap/` 기준):

| 파일 | 줄 | 현재 문구 |
|---|---|---|
| `assets/template/SKILL.md.tpl` | 366 | `- [ ] coverage numbers (line/function) are measured, not remembered?` |
| `assets/template/assets/final-report-template.md` | 33 | `- Uncovered lines/functions: [file:line]` |
| `assets/template/assets/gate2-plan-template.md` | 74 | `- Line / Function coverage per this project's standard; branch per …` |

**고칠 방향.** 지표명을 박지 말고 "이 프로젝트의 커버리지 도구가 실제로 출력하는 지표"로 바꾼다.
그리고 `references/generation-guide.md`의 placeholder 채우기 규칙에 "커버리지 지표명은 §10b에서
검출한 도구의 출력에 맞춰 렌더한다 (jest/vitest: statements·branches·functions·lines,
`go tool cover -func`: statements만, pytest-cov: statements·branches·missing lines)"를 한 줄 넣는다.
`{{COVERAGE_POLICY}}` 슬롯이 이미 있으니 새 슬롯을 만들 필요는 없을 가능성이 높다 — 먼저 확인할 것.

**검증.**
```bash
cd /Users/kwangbok/orca/workspaces/ggyul-skills/tunicate
bash plugins/backend/skills/api-creator-bootstrap/evals/check-template.sh   # machine: all pass 유지
bash plugins/backend/skills/api-creator-bootstrap/evals/run-behavior.sh go  # 2패스 무변경이어야 함
```
`run-behavior.sh go`는 docker(`golang:1.23`)를 쓴다. 한 번에 ~12분.

### B. Gate B2 대화형 eval이 `uncertain` 있는 픽스처 하나로만 돌았다

**현재.** `run-behavior.sh fastapi --interactive`만 측정됐다. FastAPI 픽스처는 `users` 피처에
의도된 불일치 2건(inline `HTTPException` vs 공유 예외, bare list vs `paginate()`)이 있어 질문이 생긴다.

**미측정.** `uncertain`이 하나도 없는 레포에서 대화형으로 돌렸을 때, 질문을 지어내지 않고
**확인만 받고 멈추는지**. 스킬은 "질문 없는 필드를 인터뷰하지 마라(over-asking 금지)"고 하는데
그 반대 방향이 한 번도 측정되지 않았다.

**하는 법.** `nestjs`(Nest 10) 픽스처가 후보다 — 컨벤션이 한 피처로 일관돼 `uncertain`이 거의 없다.
```bash
bash plugins/backend/skills/api-creator-bootstrap/evals/run-behavior.sh nestjs --interactive --keep
```
현재 `--interactive` 채점은 "번호 매긴 질문으로 끝났는가"를 PASS 조건으로 본다. `uncertain`이 없는
픽스처에서는 그 항목이 **틀린 기대**다. `run-behavior.sh`의 interactive 블록에 분기를 넣어야 한다:
질문이 없으면 "최종 확인(recap)을 제시하고 승인을 기다렸는가"로 채점. 판정 기준을 먼저 정하고
스크립트를 고친 뒤 돌릴 것. 턴 1이 파일을 안 쓰는지는 두 경우 모두 동일하게 검사한다.

### C. Codex 라우팅이 2026-09-10 값

**현재.** `evals/run-codex.sh`(api-creator-bootstrap, screen-creator-bootstrap 둘 다 존재)는
2026-09-10에 마지막으로 돌았고 그때 13/14, #3이 불안정했다. 그 뒤 description은 안 바뀌었지만
**이번 세션에서 본문·레퍼런스가 크게 바뀌었다.** Codex는 description 예산이 Claude와 달라
(스킬당 ~138자) 리드 문장만 보이므로, description 미변경이면 회귀 위험은 낮다.

**하는 법.**
```bash
command -v codex   # 있어야 함. 없으면 이 건은 못 돈다고 보고하고 끝낼 것
bash plugins/backend/skills/api-creator-bootstrap/evals/run-codex.sh
```
결과는 `evals/results-2026-09-22.md`에 절을 덧붙여 기록한다(새 파일 만들지 말 것).

## 3. 이어받는 세션이 알아야 할 함정

- **사용량 한도.** 첫 시도에서 동작 eval 5개를 병렬로 돌렸다가 전부 `You've hit your session limit`으로
  죽었다. `run-behavior.sh`가 이제 그걸 감지해 `exit 3` + `ERR`로 빠진다(성적표로 집계하지 않음).
  **직렬로 돌릴 것.** 한 런이 10~15분이다.
- **플러그인 사본이 이긴다.** 이 머신에는 `backend:api-creator-bootstrap` 등이 플러그인으로 깔려 있고
  그건 커밋 HEAD(구버전)다. 헤드리스 런에서 같은 이름의 로컬 스킬을 두면 `Skill` 도구는 플러그인을
  고른다. `run-behavior.sh`가 샌드박스 `CLAUDE.md`로 막아두었으니 그 파일을 지우지 말 것.
- **`run.sh`(라우팅)는 플러그인 접두어를 벗기고 비교한다.** `got=backend:api-creator-bootstrap`은 PASS다.
- **2패스 무변경이 진짜 게이트다.** pass 1이 통과해도 pass 2가 문장 하나를 고치면 FAIL이다. 이번 세션에서
  그 원인 3개(설치본에 `evals/` 없음, 의존성 설치, 매니페스트 인용 줄번호 밀림)를 닫았다. 새로 생기면
  `references/generation-guide.md`의 "Re-run first" 블록과 §4 체크리스트를 먼저 볼 것.
- 스킬 편집 후에는 항상:
  ```bash
  python3 /Users/kwangbok/.claude/plugins/cache/ggyul-skills/toolkit/9ee2259ca292/skills/skill-ops/scripts/validate_skill.py <SKILL.md>
  ```
  description을 건드리면 `CONTRIBUTING.md`의 불변식(`assert old_description in new_description`)을 지킬 것.

## 4. 권장 순서

A(텍스트 수정 + go 런) → B(판정 기준 정하고 스크립트 수정 + nestjs 런) → C(codex 있으면).
A와 B는 각각 런 하나씩이라 직렬로 ~30분. 끝나면 `evals/results-2026-09-22.md`에 4차 절을 덧붙인다.
