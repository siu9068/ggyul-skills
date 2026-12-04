---
name: goal
description: >-
  Turns vague intent into a verifiable goal spec in .claude/goals/, then runs it in an isolated
  subagent, working each falsifiable check and ticking it off only when its verify actually passes.
  BUILD mode triggers on "/goal" with no name, "goal 만들자", "목표 정하자", "goal 메타프롬프트 만들어줘", "이 작업 목표로
  정의해줘", "목표 잡자", "define a goal", "set up a goal" — whenever the user wants to scope fuzzy work into
  success criteria + checks BEFORE starting. EXECUTE mode triggers on "/goal" plus a goal name, "goal
  실행해줘", "목표 실행", "그 목표 이어서 해줘", "run/resume/continue the goal". Use this skill proactively whenever
  the user wants to plan, define, run, resume, or continue a named goal — even if they never say the
  word "goal" but clearly want to pin a fuzzy task into a checkable plan before doing the work. Prefer
  it over jumping straight to implementation when the user is still scoping what "done" means. Not for
  multi-phase feature roadmaps with quality gates spanning long TDD work — that's the feature-planner
  skill.
argument-hint: "[goal-name]"
---

# Goal

막연한 작업을 **검증 가능한 goal 메타프롬프트**로 만들고(**build**), 그 목표를 격리된 서브에이전트에서 실행한다(**execute**). 두 모드는 한 스킬에 있지만, 각 모드의 상세 지침은 모드별 reference 파일에만 있다 — 스킬이 트리거되면 이 라우터만 로드되고, 실제 모드 지침은 필요할 때 읽어 사용자의 컨텍스트를 가볍게 유지한다.

## 모드 라우팅 (먼저 이것부터)

사용자가 **새 목표를 정의**하려는지(build), **기존 목표를 실행**하려는지(execute)부터 판단한다.

| 신호 | 모드 | 다음 행동 |
|---|---|---|
| `/goal` (이름 없음), "goal 만들자", "목표 정하자", "goal 메타프롬프트 만들어줘", "이 작업 목표로 정의해줘" | **build** | `references/building.md`를 읽고 그대로 따른다 |
| `/goal <name>`, "goal 실행해줘", "목표 실행", "<name> 이어서 해줘", "resume goal" | **execute** | `references/executing.md`를 읽고 그대로 따른다 |
| `/goal`인데 의도가 모호하고 `.claude/goals/`에 저장된 목표가 있음 | — | 저장된 목표를 `status`와 함께 나열하고, 새로 만들지 / 어느 것을 실행할지 묻는다 |

판단이 애매하면 추측하지 말고 한 줄로 물어본다: **"새 목표를 정의할까요, 기존 목표를 실행할까요?"**

## 두 모드 공통 규칙

- 모든 목표는 `.claude/goals/<name>.md`에 저장된다 — 한 목표 = 한 파일. 디렉터리가 없으면 만든다. 이 파일 하나가 목표를 **재개 가능(resumable)** 하게 만든다. 이 경로는 런타임이 자동으로 읽어가는 곳이 아니라 이 스킬이 직접 여닫는 데이터 디렉터리다. 그래서 Codex처럼 `.claude/`를 안 보는 런타임에서도 그대로 동작하고, 경로를 바꾸면 이미 저장된 목표만 안 보이게 된다.
- 인터뷰·스펙·사용자와의 대화는 **항상 한국어**로. 단, 체크의 명령어·코드·경로·식별자는 영어 원문 그대로 둔다 (그래야 그대로 실행된다).
- **build 모드에서는 절대 실제 구현을 시작하지 않는다** — 스펙을 만드는 게 일이다. **execute 모드에서는 사용자 승인 전에 작업하지 않는다.**
