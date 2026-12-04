# Claude Code templates

The files in here exist only where slash commands do. `AGENTS.md` and the `docs/`
indexes are the portable contract and live in [TEMPLATES.md](TEMPLATES.md); these
three are the Claude Code layer SKILL.md Step 4 installs on top of it.

Split out of `TEMPLATES.md` along that same boundary, so a step reads only what it
needs: Step 3 never loads command templates, and a re-run over a conformant repo
loads neither file. The preamble rules in `TEMPLATES.md` — placeholders, verified
claims, and **the language rule** — apply here identically.


**Both command templates carry a mechanical self-check on the Impact block, and
it is not decoration.** Measured on a cold agent doing a real task in a
scaffolded repo: it produced an excellent Impact block — all five names, right
order, honest content, before and after merged into one block with per-item
`before=`/`after=` prefixes, arguably better than two separate blocks — and put
one sentence of narrative between the heading and the first bullet. The extractor
stops at the first blank line, so it read nothing. A good idea broke the machine
contract while following every word of the intent.

That is why the fix is a command the agent runs, not a firmer sentence. Prose
about formatting gets reshaped by agents acting in good faith; a one-liner whose
output either is `Tests/Specs/Docs/Commands/Neighbors` or is not cannot be
reinterpreted.

Contents:

- [.claude/commands/task.md](#claudecommandstaskmd) — opens a task
- [.claude/commands/task-done.md](#claudecommandstask-donemd) — closes one
- [project-memory-guide.md](#project-memory-guidemd) — the human-facing half

---

---

## `.claude/commands/task.md`

The scaffold requires a plan file in one fixed, line-extractable shape before
source may change. This command is the thing that produces it — without it the
workflow is installed but has no entry point, and every agent reconstructs the
shape from prose. Claude Code only; see SKILL.md Step 4.

Name it `task.md`, not `plan.md`. `plan` collides with plan mode, the `Plan`
subagent, and the `plan-*` review skills; `task` is the word `AGENTS.md` already
uses (`docs/plan/<task-slug>/`, "one kebab-case directory per task").


```markdown
---
description: Start a task — scaffold docs/plan/<slug>/README.md per AGENTS.md and index it
argument-hint: <task-slug> [one-line purpose]
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
---

Create the plan file for a new task. Arguments: `$ARGUMENTS`

If the first token is kebab-case, use it as the slug. Otherwise derive one from
the arguments and confirm it before writing.

## What this does

1. If `docs/plan/<slug>/` already exists, **do not overwrite it.** Read it,
   report how far the steps got, and stop.
2. Otherwise write `docs/plan/<slug>/README.md` from the template below. Fill in
   the Scope, Target files, Risks, Verification, and Steps you can get from the
   conversation; leave the rest as `TODO`. Do not invent content to fill a field.
3. Fill the five Impact items by **actually running the before-scan**: grep the
   referencing sites of each target file, check for a sibling test by this repo's
   convention, read the matching area row in `docs/arch/IMPACT_MAP.md`, and pick
   the narrowest verify command from `AGENTS.md ## Commands`. Checked and found
   nothing → `nothing found — <what you checked and how>`. Could not check →
   `not checked — <why>`. Never leave an item blank.
4. Add a row to the `## Active` table in `docs/plan/README.md`:
   `| [<slug>/](<slug>/README.md) | active | <one-line purpose> |`. Remove the
   `_(none yet)_` placeholder row if it is still there.
5. Report the path written and any coupling the Impact scan newly revealed. Do
   not touch source yet — the plan gets approved first.

## Template

The `## Impact` block is a fixed shape read by line-extracting tools. The five
items start on the line directly after the heading and stay consecutive, with no
blank line before or between them. Do not rename or reorder them.

Narrative about the impact is welcome — **after** the five bullets, never between
the heading and the first one. Then verify the block mechanically before you
report; this must print `Tests/Specs/Docs/Commands/Neighbors` and nothing else:

    awk '/^## Impact/{f=1;next} f&&$0==""{exit} f{print}' docs/plan/<slug>/README.md \
      | sed -E 's/^- ([^:]+):.*/\1/' | paste -sd '/' -

Anything else means the block is broken for every tool that reads it. Fix the
file; do not adjust the expectation.

    # <title>

    ## Scope
    - In: <what this change does>
    - Out: <what it explicitly does not do>

    ## Target files
    - `<path>` — <why this file changes>

    ## Risks
    - <what could break, what is uncertain>

    ## Impact
    - Tests: <result, or nothing found — what you checked>
    - Specs: <result, or nothing found — what you checked>
    - Docs: <result, or nothing found — what you checked>
    - Commands: <the narrowest verify command covering this change>
    - Neighbors: <direct importers + couplings from IMPACT_MAP.md>

    ## Verification
    - <how this gets checked against the docs/test/ standards>

    ## Steps
    1. <executable step>
    2. <executable step>

## Rules

- This command only writes the plan. Executing the steps is separate — do not
  continue into source edits without approval.
- Mark each finished step by prefixing its line with `[DONE:n]`.
- When the task completes, move `docs/plan/<slug>/` to
  `docs/archive/plan/<slug>/` and update both `docs/plan/README.md` and
  `docs/archive/README.md` in the same change. Skipping an index is what the
  next session's `drift-check.sh` reports.
- Refill the five Impact items just before finishing: the before pass records
  what to watch, the after pass records the evidence that it was watched.
```

The template nests the plan shape as an indented block rather than a nested
fence, because a fenced block inside a fenced block terminates the outer fence
at the first inner ``` — the file that gets written then stops mid-template.

---

## `.claude/commands/task-done.md`

`/task` opens a task; this closes it. It exists because the closing half of the
workflow is four mechanical obligations that all land at the same moment, spread
across four documents: refill `## Impact` as the after pass (`AGENTS.md` Task
Workflow step 3), add any newly discovered coupling to `docs/arch/IMPACT_MAP.md`
(`AGENTS.md`, "add that row in the same change"), move the task directory to
`docs/archive/plan/`, and update both the plan and archive indexes. Four rules in
four files, at the point in a task where attention is lowest.

Skipping the index half is caught by `drift-check.sh` — but only in the *next*
session, after the mistake is committed. The other three are caught by nothing.


```markdown
---
description: Close a task — Impact after pass, verify, archive, update both indexes
argument-hint: <task-slug>
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
---

Close out a task. Arguments: `$ARGUMENTS`

Resolve the slug from the argument, or from the single directory under
`docs/plan/` if there is exactly one and no argument was given. If several are
active and no slug was given, list them and stop.

## Preconditions — stop, do not improvise

- No `docs/plan/<slug>/README.md`: stop. There is nothing to close, and writing
  a plan retroactively records intent that never guided the work.
- Steps without `[DONE:n]`: list them and ask before continuing. A step that was
  genuinely skipped gets recorded as skipped in the plan, not silently dropped.
- Verification never run: run it now (see below). Archiving unverified work files
  it as finished, which is the one claim the archive exists to make.

## What this does

1. **Run the verification** the plan names, or the narrowest command in
   `AGENTS.md ## Commands` that covers the changed files. Paste the real output.
   If it fails, stop and report — a failing task does not get archived.
2. **Refill the five Impact items as an after pass.** Keep the before block and
   add `## Impact (after)` beneath it: the before pass records what to watch, the
   after pass records the evidence it was watched. Same fixed shape, same five
   names, same order. Each item states what was actually done or observed, not
   what was planned. An item that turned out not to apply says so and why.
   Narrative goes after the five bullets — a sentence between the heading and the
   first bullet makes the whole block unreadable to every tool that reads it.
   **Verify mechanically before reporting**; this must print
   `Tests/Specs/Docs/Commands/Neighbors`:

       awk '/^## Impact/{f=1;next} f&&$0==""{exit} f{print}' docs/plan/<slug>/README.md \
         | sed -E 's/^- ([^:]+):.*/\1/' | paste -sd '/' -
3. **Add any coupling the work revealed** to `docs/arch/IMPACT_MAP.md` — a row
   with what happened as its evidence. Only couplings actually observed: this
   edit broke that thing, or that file imports this symbol. Never a suspected
   one; the map's value is that every row was paid for.
4. **Record a convention if this task established one** — the first test in a
   repo sets the test convention, and `AGENTS.md` plus `IMPACT_MAP.md` both have
   a place that currently says none was observed. Update both or neither.
5. **Move** `docs/plan/<slug>/` to `docs/archive/plan/<slug>/`.
6. **Update both indexes in the same change**: remove the row from
   `docs/plan/README.md`, add one to `docs/archive/README.md` with a one-line
   outcome — what shipped, or why the work stopped. Restore the `_(none yet)_`
   placeholder if the plan table is now empty.
7. **Run `.claude/hooks/drift-check.sh`** and report its output. Clean means the
   indexes agree with the directories. This is the check that would have caught a
   half-finished archive next session; running it now closes the loop instead.

## Rules

- Nothing here edits source. If closing out reveals more work, say so and leave
  the plan active — a task is not finished because someone typed this command.
- Never fabricate an Impact item to fill the shape. `not checked — <why>` is a
  legitimate value and a useful one; an invented "verified" is neither.
- If the plan is not ready to close, say which precondition failed and stop. A
  command that always succeeds tells you nothing about the work.
```

---

## `project-memory-guide.md`

Root level, committed. The one human-facing file in the scaffold.

**It must not restate the rules.** `AGENTS.md` is the canonical rules file, and a
second document describing the same workflow is precisely the drift this skill
exists to prevent. This guide answers a different question — *what do I type* —
for a different reader: a person, not an agent. Every rule stays a pointer.

Keep it short. A guide nobody finishes is worse than no guide, because it looks
like the question was already answered.


```markdown
# Project memory — 사용 가이드

이 저장소는 에이전트가 읽는 규칙과 작업 기록을 파일로 들고 있다. 규칙 본문은
`AGENTS.md` 에 있다. 이 문서는 **무엇을 입력하는가** 만 다룬다.

## 작업 한 바퀴

| 언제 | 입력 | 일어나는 일 |
| --- | --- | --- |
| 작업 시작할 때 | `/task <slug> <한 줄 목적>` | `docs/plan/<slug>/README.md` 생성, 영향 범위 before 스캔, 진행 인덱스에 등록 |
| 작업 끝났을 때 | `/task-done <slug>` | 검증 실행, 영향 범위 after 기록, 새 커플링을 `IMPACT_MAP.md` 에 추가, `docs/archive/plan/` 로 이동, 인덱스 2개 갱신 |

`<slug>` 은 kebab-case 한 덩어리다. 브랜치 이름 짓듯이: `attachment-size-limit`.

`/task` 는 플랜만 만들고 멈춘다. 코드를 고치는 것은 그다음이고, 플랜을 한 번 보고
넘어가는 것이 이 흐름의 요점이다. 계획이 틀렸으면 파일을 고치면 된다.

## 입력하지 않아도 되는 것

- 세션을 시작할 때마다 규칙 요약이 자동으로 주입된다.
- 프롬프트를 넣을 때마다 한 줄 리마인더가 붙는다.
- 세션 시작 시 `.claude/hooks/drift-check.sh` 가 돈다. 문서와 실제가 어긋난
  경우에만 말하고, 깨끗하면 아무것도 출력하지 않는다. 고치지는 않는다 — 무엇이
  어긋났는지 알려주고 판단은 사람에게 남긴다.

## 어디에 무엇이 있나

    AGENTS.md      규칙 본문. 에이전트가 읽는다. 규칙을 바꾸려면 여기를 고친다
    docs/spec/     제품 동작, API 계약
    docs/arch/     구조 결정, 컨벤션. IMPACT_MAP.md 는 "이 코드를 건드렸다 →
                   무엇을 더 확인해야 하나" 라우팅 표
    docs/test/     테스트 전략, 수동 검증 기록
    docs/plan/     진행 중인 작업. git 에 올라가지 않는다 (로컬 작업 상태)
    docs/archive/  끝난 작업. git 에 올라가지 않는다

`docs/` 의 각 `README.md` 는 그 폴더의 목차다. 문서를 추가했는데 목차에 안 넣으면
다음 세션에 drift check 가 짚어준다.

## `/task` 와 헷갈리는 것들

`/plan` 이 아니라 `/task` 다. `plan` 이라는 이름은 이미 세 가지가 쓰고 있고, 전부
다른 것이다.

| 이것 | 하는 일 | 파일을 남기나 |
| --- | --- | --- |
| plan mode (`shift+tab`) | 세션 안에서 계획을 세워 승인받는 절차 | 아니오 |
| `Plan` 서브에이전트 | 구현 전략을 텍스트로 돌려준다 | 아니오 |
| `/plan-ceo-review` 류 | 이미 있는 계획을 비판하는 리뷰 스킬 | 아니오 |
| `/task` | 위 규약대로 플랜 **파일** 을 만든다 | 예 |

plan mode 와 `/task` 는 경쟁하지 않는다. 설계를 승인받고, 승인된 것을 파일로 남기고,
그다음 코드를 고치는 순서다.

## Claude Code 아닌 에이전트

슬래시 커맨드와 훅은 Claude Code 기능이다. Codex 등에는 없다. 그쪽에는 `AGENTS.md`
가 계약 전부이고, 같은 규약을 손으로 따르면 된다 — 그래서 규칙이 `AGENTS.md` 에만
있고 커맨드 파일에는 없다.
```

The command table is the whole point of the file, so it comes before the
directory map, not after. A reader who stops at the first table has what they
came for.
