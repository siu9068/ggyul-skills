---
name: auto-commit-push
description: >-
  Commit, push, and PR from a working branch off a chosen base, with structured Korean commit
  messages: '커밋해줘', '커밋하고 푸시해', '푸시해줘', '올려줘'. Branch-based commit expert. Selects a base branch,
  creates a working branch, and automatically generates structured commit messages in Korean. Use
  when user says 'commit', 'auto commit', 'push', 'ship it', 'PR올려', '커밋해줘', '커밋하고 푸시해', '변경사항
  올려', '푸시해줘', '배포해줘', '올려줘'.
allowed-tools: Bash(git:*), Bash(gh:*), Read, Grep, Glob, AskUserQuestion, TodoWrite
---

# Auto Commit & Push

Creates a branch and automatically generates structured commit messages in Korean. Executes step-by-step according to the operation scope (commit/push/pr).

Variables: `ORIG_BRANCH` (current branch), `BASE_BRANCH` (branching base), `HAS_STAGED`, `OPERATION_SCOPE`, `PR_CREATED=false`, `PR_URL=""`

## Step 0: Confirm Base Branch & Operation Scope

**⚠️ MANDATORY: You MUST ask both questions via the host's question tool (`question()` in OpenCode, AskUserQuestion in Claude Code; a plain-text numbered question if neither exists, as on Codex CLI). A missing question tool is not a missing human: ask anyway. NEVER guess. NEVER skip. STOP if you proceed without asking.**

**Q1 — Base Branch:** Run `git branch -a --sort=-committerdate | sed '/HEAD ->/d' | head -20`, present as options (allow custom). Strip `remotes/origin/` prefix → `BASE_BRANCH`.

**Q2 — Operation Scope:** Present 3 options as a question:
1. `commit` — Commit only (Up to Step 4)
2. `push` — Commit + Push (Up to Step 5)
3. `pr` — Commit + Push + PR (Up to Step 6)

Do NOT auto-set from trigger keyword. Wait for explicit selection.

**Save current branch & check Detached HEAD:**
```bash
ORIG_BRANCH=$(git branch --show-current)
[ -z "$ORIG_BRANCH" ] && { echo "⚠️ Detached HEAD. Please checkout a branch and try again."; false; }
```

**Sync Base Branch (MUST before branch creation):**
```bash
git fetch origin <base-branch>
LOCAL=$(git rev-parse <base-branch> 2>/dev/null)
REMOTE=$(git rev-parse origin/<base-branch> 2>/dev/null)
```

| Status | Action |
|--------|--------|
| Equal | Proceed |
| Behind (ff) | Stash → `git checkout <base>` → `git pull origin <base>` → `git checkout $ORIG_BRANCH` → restore stash |
| Ahead | Notify user, proceed |
| Diverged | STOP — request manual merge/rebase |
| No local | `git branch --track <base> origin/<base>` |
| No remote | Confirm with user, proceed local |

⚠️ "Behind" 상태에서는 반드시 `git pull`로 working tree까지 최신화해야 함. `update-ref`만으로는 working tree가 갱신되지 않아 이후 branch 생성 시 오래된 base에서 분기됨.

## Step 1: Gather Context

```bash
git status --porcelain && git diff --cached && git remote -v
```

`HAS_STAGED=$([ -n "$(git diff --cached --name-only)" ] && echo true || echo false)`
- `true` → only staged files are targets (check `--name-status` for renames)
- `false` → all changes + untracked

No changes → STOP. Do NOT run `git log` for conventions (already defined below).

## Step 2: Commit Message Format

```
<type>(<scope>): <Korean title, ≤50 chars, noun-ending>
<optional body: Korean bullets if 3+ files>
<AGENT_TRAILER>
```

`AGENT_TRAILER` = the invoking agent's own standard attribution (e.g. Claude Code: `Co-Authored-By: Claude <noreply@anthropic.com>`; OpenCode/Sisyphus: `Ultraworked with [Sisyphus](https://github.com/code-yeongyu/oh-my-opencode)`). Never sign as an agent that didn't do the work.

**Type:** `feat` | `fix` | `refactor` | `docs` | `style` | `test` | `chore` | `perf`
**Scope:** Core module/directory name. Omit if unclear → `<type>: <Korean title>`
**Title:** Korean, ≤50 chars, no period, noun-ending (~추가/~수정/~삭제/~개선)
**Body:** Korean bullets for major changes (3+ files). Omit if self-explanatory.
**Trailer:** Always include `AGENT_TRAILER` (never omit).

**Examples:**
```
feat(auth): JWT 토큰 기반 인증 미들웨어 추가
```
```
refactor(api): 에러 핸들링 구조 개선

- 커스텀 에러 클래스 ErrorResponse 도입
- try-catch를 공통 미들웨어로 통합
- 에러 응답 포맷 { code, message } 통일
```

**Forbidden:** Emojis | Polite/honorific language | English titles | Missing type | Over 50 chars | Paragraph-style body

## Step 3: Create Branch

### 3.1 Branch Name

Analyze changes → determine prefix (`feat/`, `fix/`, `hotfix/`, `refactor/`, `docs/`, `test/`, `chore/`) → propose name → **user approval required**.

Rules — **ENGLISH ONLY**, `[a-z0-9/-]`, max 50 chars. Validate:
```bash
if echo "<branch-name>" | LC_ALL=C grep -q '[^ -~]'; then echo "⚠️ Non-ASCII. English only."; false; fi
if echo "<branch-name>" | grep -qEv '^[a-z0-9/-]{1,50}$'; then echo "⚠️ Invalid chars."; false; fi
```
STOP if matches protected: main, master, prod, dev, stag, stage.
Check duplicates: `git show-ref --verify`. If exists → propose `-YYYYMMDD` suffix (user approval required).

### 3.2 Create Branch & Apply Changes

**Case A: `ORIG_BRANCH == BASE_BRANCH`** — no stash needed:
```bash
git checkout -b <branch-name>
# Changes (staged/unstaged/untracked) preserved automatically
```

**Case B: `ORIG_BRANCH ≠ BASE_BRANCH`** — stash, switch, reapply:
```bash
git stash push -u -m "auto-commit-push: temp stash"
STASH_REF="stash@{0}"
git checkout -b <branch-name> <base-branch>

# Apply stash
INDEX_RESTORED=false; CONFLICT_DETECTED=false
if [ "$HAS_STAGED" = true ]; then
  git stash apply --index "$STASH_REF" && INDEX_RESTORED=true || {
    echo "⚠️ --index failed, retrying without --index"
    git stash apply "$STASH_REF" || CONFLICT_DETECTED=true
  }
else
  git stash apply "$STASH_REF" || CONFLICT_DETECTED=true
fi
[ "$CONFLICT_DETECTED" = false ] && git stash drop "$STASH_REF"
```
If conflict → hunk-level resolution (see below). Set `INDEX_RESTORED=false` after resolution.

### Conflict Resolution (hunk-level, Case B only)

Execute ONLY if `CONFLICT_DETECTED=true`.

1. **List conflicts:** `git diff --name-only --diff-filter=U`
2. **Inform user:** Show count, explain OURS (base-branch) vs THEIRS (stashed changes). Ask proceed or stop.
3. **If STOP:** `git checkout --conflict=merge . && git reset HEAD .` → switch to `$ORIG_BRANCH` → `git branch -D <branch-name>` → stash preserved.
4. **Per-hunk resolution:** Parse conflict markers, display each hunk, user selects OURS/THEIRS/BOTH.
5. **Binary files:** Select by file (`git checkout --ours/--theirs -- "$FILE"`).
6. **Finalize:** `git add $CONFLICTED_FILES` → verify no remaining conflicts → `git stash drop "$STASH_REF"`.

## Step 4: Stage & Commit

**Staging:**
- `HAS_STAGED=true` + `INDEX_RESTORED=true` → skip
- `HAS_STAGED=true` + `INDEX_RESTORED=false` → `git add -A -- <staged-files>` (include OLD/NEW paths for renames)
- `HAS_STAGED=false` → `git add .`

**Secret check (post-stage):**
```bash
git diff --cached --name-only | grep -iE '\.env|credentials|secret|\.pem|\.key' | while IFS= read -r f; do
  git restore --staged -- "$f" 2>/dev/null || git reset HEAD -- "$f"; echo "⚠️ Removed: $f"
done || true
```
Empty after secrets removed → delete branch, return to `$ORIG_BRANCH`, STOP.

**Atomic commit splitting:** Separate by modules/concerns. Include tests with implementation.

**Execute:**
```bash
git commit -m "<type>[(<scope>)]: <Korean title>" \
  -m "- bullet (optional)" \
  -m "<AGENT_TRAILER>"
```
Each `-m` = separate paragraph. Do NOT use `\n` inside `-m`.

## Step 5: Push

Skip if `OPERATION_SCOPE=commit`.
```bash
git push -u origin <branch-name>
```
Protected branch force push forbidden. Diverged → propose `--force-with-lease` (user confirm). Rejected → STOP, guide rebase/merge (no auto pull-rebase).

## Step 6: Create PR

Skip if `OPERATION_SCOPE≠pr`. Check existing: `gh pr list --head <branch> --json url --jq '.[0].url // empty'`. If exists → skip.

```bash
TITLE=$(git log --reverse --format=%s --max-count=1 "$BASE_BRANCH"..HEAD)
gh pr create --base <base> --title "$TITLE" --body "$(cat <<'EOF'
## Summary
<1-3 bullets>
## Changes
<commit list>
---
<AGENT_TRAILER>
EOF
)"
```
gh missing/unauth → guide install, provide manual URL: `https://github.com/<owner>/<repo>/compare/<branch>?expand=1`

**Return to original branch:** `git checkout "$ORIG_BRANCH"`

## Step 7: Report

```
RESULT
======
Original Branch: <orig-branch> (Return complete)
Base Branch:     <base-branch>
Branch:          <branch-name>
Scope:           <operation-scope>
Commits:         <N>
  - <hash> <message>
Push: ✅/❌
PR:   $PR_URL or N/A
```

## Rules & Error Recovery

1. **⚠️ Base Branch Confirmation MUST** — ask via the host's question tool. STOP if guessed.
2. **⚠️ Operation Scope Confirmation MUST** — ask via the host's question tool. STOP if auto-set by trigger.
3. **⚠️ English Branch Name MUST** — `[a-z0-9/-]` only. STOP on non-ASCII. Suggest English alternative.
4. Branch creation via `git checkout -b`. Different base → stash & reapply.
5. Protected branches (main/master/prod/dev/stag/stage): no direct commit/force push.
6. Korean commit messages: `type(scope): 한글 제목` — noun-ending.
7. `.env` / secret files: never stage.
8. Push/PR per `OPERATION_SCOPE`.
9. Always return to `ORIG_BRANCH` after operations.
10. Provide manual URL if gh CLI fails.

**Error Recovery:**
- No changes → STOP | Detached HEAD → STOP, guide checkout
- Stash conflict → hunk-level resolution. User stop → delete branch, return, preserve stash
- Base behind → stash, `git checkout <base>`, `git pull`, return to orig, restore stash
- Base diverged → STOP | Base ahead → notify, proceed | No local → `git branch --track` | No remote → confirm with user
- No origin remote → guide `git remote -v` | gh not installed → guide install | gh unauth → `gh auth login --web`
