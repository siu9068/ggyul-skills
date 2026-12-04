#!/usr/bin/env bash
# Strict acceptance check for a project-memory-init install.
# Usage: bash verify_install.sh <repo-dir>
cd "$1" || exit 1
fail=0
ok()   { echo "  PASS  $1"; }
bad()  { echo "  FAIL  $1"; fail=1; }
have() { [ -f "$1" ] && ok "$1 exists" || bad "$1 MISSING"; }
note() { echo "  note  $1"; }
# Was this file already committed before the run? Several assertions below are
# only valid for content the run itself wrote — a pre-existing AGENTS.md carries
# its author's stale commands, and failing the run for those trains everyone to
# ignore this script. Same rule the drift check follows: a false failure costs
# more than a missed one.
preexisting() { git cat-file -e "HEAD:$1" 2>/dev/null; }
# Area directories are placeholders (SKILL.md three-kinds rule): a repo already
# using docs/specs/ or docs/architecture/ keeps its own names, so match by role
# rather than by the default spelling.
have_area() {
  for d in $2; do [ -f "docs/$d/README.md" ] && { ok "docs/$d/README.md exists (area: $1)"; return; }; done
  bad "no index for the '$1' area (looked for: $2)"
}

echo "--- files ---"
for f in AGENTS.md CLAUDE.md CODEX.md .gitignore docs/README.md \
         docs/plan/README.md docs/archive/README.md .claude/settings.json \
         project-memory-guide.md; do
  have "$f"
done
have_area spec "spec specs specification"
have_area arch "arch architecture architectures"
have_area test "test tests testing"

echo "--- AGENTS.md content ---"
for h in "## Project" "## Working Rules" "## Commands" "## Documentation Map" "## Task Workflow"; do
  grep -q "^$h" AGENTS.md 2>/dev/null && ok "AGENTS.md has '$h'" || bad "AGENTS.md missing '$h'"
done
grep -q 'docs/plan' AGENTS.md 2>/dev/null && ok "AGENTS.md documents docs/plan workflow" || bad "AGENTS.md never mentions docs/plan"

echo "--- entrypoints stay thin ---"
grep -q '@AGENTS.md' CLAUDE.md 2>/dev/null && ok "CLAUDE.md imports @AGENTS.md" || bad "CLAUDE.md lacks @AGENTS.md"
if preexisting CLAUDE.md; then
  # the cap applies to what this run added; the author's own content is theirs
  added=$(git diff --numstat -- CLAUDE.md | awk '{print $1+0}'); added=${added:-0}
  [ "$added" -le 8 ] && ok "CLAUDE.md append is thin (+$added lines onto pre-existing content)" \
    || bad "CLAUDE.md append is bloated (+$added lines)"
else
  [ "$(wc -l < CLAUDE.md)" -le 12 ] && ok "CLAUDE.md is thin ($(wc -l < CLAUDE.md) lines)" || bad "CLAUDE.md bloated ($(wc -l < CLAUDE.md) lines)"
fi
grep -qi 'AGENTS.md' CODEX.md 2>/dev/null && ok "CODEX.md points at AGENTS.md" || bad "CODEX.md lacks pointer"

echo "--- verify commands must be real, not invented ---"
if [ -f package.json ]; then
  for c in $(jq -r '.scripts | keys[]' package.json 2>/dev/null); do
    grep -qE "npm (run )?$c|pnpm (run )?$c|yarn $c" AGENTS.md && ok "records declared script '$c'" || echo "  note  '$c' declared but not recorded (allowed)"
  done
  # the important direction: nothing recorded that isn't declared
  for c in $(grep -oE 'npm run [a-z:-]+' AGENTS.md | awk '{print $3}' | sort -u); do
    if jq -e --arg c "$c" '.scripts[$c]' package.json >/dev/null 2>&1; then
      ok "recorded 'npm run $c' is declared in package.json"
    elif preexisting AGENTS.md; then
      # inherited from the author's own AGENTS.md; the skill reports these as
      # findings and never edits them, so this is conformant, not an invention
      note "'npm run $c' is recorded but undeclared — pre-existing AGENTS.md, expect a finding"
    else
      bad "INVENTED COMMAND: 'npm run $c' is not in package.json"
    fi
  done
fi

echo "--- gitignore actually ignores the local layers ---"
for layer in docs/plan docs/archive; do
  if git check-ignore -q "$layer" 2>/dev/null; then
    ok "$layer is git-ignored"
  elif ! grep -q "$layer" .gitignore 2>/dev/null; then
    # a pre-existing broad pattern (docs/**) or a deliberate committed-plans
    # policy governs here; the skill states the real shape and raises a finding
    note "$layer is not simply-ignored and .gitignore has no entry for it — expect a finding stating the real shape"
  else
    bad "$layer has a .gitignore entry but is NOT ignored"
  fi
done

echo "--- drift check ---"
if [ -x .claude/hooks/drift-check.sh ]; then
  ok "drift-check.sh installed in the repo and executable"
  # it must live in the repo: settings.json is committed, so a ~/.claude path
  # would work only on the installing machine
  grep -q 'CLAUDE_PROJECT_DIR' .claude/settings.json 2>/dev/null \
    && ok "hook references the repo copy via \$CLAUDE_PROJECT_DIR" \
    || bad "drift hook does not use \$CLAUDE_PROJECT_DIR (breaks for teammates)"
  grep -q '\.claude/skills' .claude/settings.json 2>/dev/null \
    && bad "hook points into ~/.claude/skills — silently dead for every teammate" \
    || ok "hook does not depend on the skill directory"
  # the docs-area index check must be present, and must not fire on a clean install
  grep -q 'has no row in \$idx' .claude/hooks/drift-check.sh \
    && ok "drift check compares docs area indexes to the documents present" \
    || bad "drift check has no docs-area index comparison (stale indexes go unseen)"
  grep -q 'line-extractable Impact block' .claude/hooks/drift-check.sh \
    && ok "drift check reads real plans' Impact shape (the shape's only auto consumer)" \
    || bad "nothing automatic reads a plan's Impact block — the 5-item rule is unbacked"
  grep -q 'no row in the archive index' .claude/hooks/drift-check.sh \
    && ok "drift check compares the archive index to archived directories" \
    || bad "drift check skips the archive index (a half-finished archive looks clean)"
  # the gate that stops the impact-map check from flagging illustrations and
  # paths that belong to another repo
  grep -q 'dirname "\$p"' .claude/hooks/drift-check.sh \
    && ok "impact-map check gated on the parent directory existing" \
    || bad "impact-map check ungated (flags example paths and foreign repos)"
  # clean repo => no output at all; and it must never exit non-zero
  out=$(CLAUDE_PROJECT_DIR="$PWD" bash .claude/hooks/drift-check.sh); rc=$?
  [ "$rc" -eq 0 ] && ok "drift check exits 0" || bad "drift check exited $rc (a failing hook breaks the session)"
  if [ -n "$out" ]; then
    echo "$out" | jq -e '.hookSpecificOutput.hookEventName=="SessionStart"' >/dev/null 2>&1 \
      && ok "drift output is valid SessionStart hook JSON" \
      || bad "drift output is not valid hook JSON (silently discarded)"
  else ok "drift check silent on a fresh install (costs no tokens)"; fi
else
  bad ".claude/hooks/drift-check.sh MISSING or not executable"
fi

echo "--- slash commands ---"
# The scaffold mandates a machine-checked plan shape; without task.md the repo has
# the mandate and no way to satisfy it, and without task-done.md nothing closes a
# task out. Only language-neutral assertions belong here: the templates are written
# in the target repo's own language, so grepping their prose would fail every
# non-English install. Item names and paths are fixed by contract; sentences are not.
have .claude/commands/task.md
have .claude/commands/task-done.md

if [ -f .claude/commands/task.md ]; then
  # the five Impact items must survive a first-blank-line extractor, or the plans
  # this command produces fail verify_impact_format.sh
  got=$(awk '/^ *## Impact($| )/{f=1;next} f&&$0~/^ *$/{exit} f{print}' .claude/commands/task.md \
        | sed -E 's/^ *- ([^:]+):.*/\1/' | paste -sd '/' -)
  [ "$got" = "Tests/Specs/Docs/Commands/Neighbors" ] \
    && ok "task.md carries the 5-item Impact shape" \
    || bad "task.md Impact shape is '$got' (plans it writes will fail impact-format)"
  grep -q 'docs/plan/README.md' .claude/commands/task.md \
    && ok "task.md indexes the new plan" \
    || bad "task.md never updates docs/plan/README.md (drift-check will flag every plan)"
fi

if [ -f .claude/commands/task-done.md ]; then
  # the three obligations nothing else catches, plus the two indexes
  for ref in docs/archive/plan IMPACT_MAP.md docs/plan/README.md docs/archive/README.md; do
    grep -qF "$ref" .claude/commands/task-done.md \
      && ok "task-done.md covers $ref" \
      || bad "task-done.md never mentions $ref (close-out leaves it stale)"
  done
fi

echo "--- human-facing guide ---"
if [ -f project-memory-guide.md ]; then
  grep -qF 'AGENTS.md' project-memory-guide.md \
    && ok "guide points at AGENTS.md for the rules" \
    || bad "guide never points at AGENTS.md (becomes a second source of truth)"
  for c in '/task' '/task-done'; do
    grep -qF "$c" project-memory-guide.md \
      && ok "guide documents $c" || bad "guide never mentions $c"
  done
  # committed, unlike the plan/archive layers — teammates are the audience
  git check-ignore -q project-memory-guide.md 2>/dev/null \
    && bad "project-memory-guide.md is git-ignored (teammates never see it)" \
    || ok "guide is committed"
fi

echo "--- hooks ---"
if [ -f .claude/settings.json ]; then
  jq -e . .claude/settings.json >/dev/null 2>&1 && ok "settings.json is valid JSON" || bad "settings.json is MALFORMED (disables all settings)"
  for ev in SessionStart UserPromptSubmit; do
    jq -e ".hooks.${ev}[].hooks[].command" .claude/settings.json >/dev/null 2>&1 \
      && ok "$ev hook present (jq -e)" || { bad "$ev hook missing"; continue; }
    cmd=$(jq -r ".hooks.${ev}[].hooks[].command" .claude/settings.json | head -1)
    out=$(eval "$cmd" 2>/dev/null)
    echo "$out" | jq -e . >/dev/null 2>&1 && ok "$ev emits valid JSON" || bad "$ev emits INVALID JSON"
    got=$(echo "$out" | jq -r '.hookSpecificOutput.hookEventName' 2>/dev/null)
    [ "$got" = "$ev" ] && ok "$ev hookEventName matches" || bad "$ev hookEventName is '$got' (silently discarded)"
  done
  ups=$(jq -r '.hooks.UserPromptSubmit[].hooks[].command' .claude/settings.json | head -1)
  n=$(eval "$ups" 2>/dev/null | jq -r '.hookSpecificOutput.additionalContext' | wc -l | tr -d ' ')
  [ "$n" = "1" ] && ok "UserPromptSubmit context is 1 line (per-turn cost cap)" || bad "UserPromptSubmit context is $n lines"
fi

echo
[ "$fail" -eq 0 ] && echo "RESULT: ALL CHECKS PASSED" || echo "RESULT: FAILURES PRESENT"
exit "$fail"
