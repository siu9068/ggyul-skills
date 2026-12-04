#!/usr/bin/env bash
# Side-effect audit: what did the skill touch, and was every touch additive?
# Usage: bash verify_sideeffects.sh <repo> <baseline>
#
# <baseline> is either a shasum-format file or a GIT REF (default: HEAD). The ref
# form exists because nothing produced the file: make_fixtures.sh never wrote one,
# so this audit was unrunnable and had in fact never been run. A fixture's own
# initial commit already holds the pre-run state, so derive it.
#
# Sections 2 and 3 assert on fixture H's specific pre-existing content and are
# SKIPPED elsewhere. They used to run everywhere and emitted thirteen "LOST"
# failures on repos that never had the content — the exact false-failure pattern
# this skill refuses to ship in the drift check.
REPO="$1"; BASE="${2:-HEAD}"
cd "$REPO" || exit 1
fail=0
ok()  { echo "  PASS  $1"; }
bad() { echo "  FAIL  $1"; fail=1; }
skip() { echo "  skip  $1"; }
# must-survive string check
keep() { grep -qF "$2" "$1" 2>/dev/null && ok "preserved in $1: $3" || bad "LOST from $1: $3"; }

NOW=$(mktemp); BASEFILE=""; TMPDIR_B=""
trap 'rm -f "$NOW"; [ -n "$TMPDIR_B" ] && rm -rf "$TMPDIR_B"' EXIT
if [ -r "$BASE" ] && [ -f "$BASE" ]; then
  BASEFILE="$BASE"
else
  TMPDIR_B=$(mktemp -d)
  if ! git archive "$BASE" 2>/dev/null | tar -x -C "$TMPDIR_B" 2>/dev/null; then
    echo "cannot resolve baseline '$BASE' as a shasum file or a git ref"; exit 2
  fi
  BASEFILE=$(mktemp); TMPDIR_B="$TMPDIR_B"
  ( cd "$TMPDIR_B" && find . -type f | sort | xargs shasum ) > "$BASEFILE"
fi

echo "=== 1. which pre-existing files changed ==="
find . -type f -not -path './.git/*' | sort | xargs shasum > "$NOW"
while read -r h f; do
  now=$(grep -F " $f" "$NOW" | awk '{print $1}')
  if   [ -z "$now" ];      then bad "DELETED: $f"
  elif [ "$now" != "$h" ]; then echo "  CHANGED: $f"
  fi
done < "$BASEFILE"
echo "  --- newly created ---"
comm -13 <(awk '{print $2}' "$BASEFILE" | sort) <(awk '{print $2}' "$NOW" | sort) | sed 's/^/  NEW: /'

# fixture H is identified by content only it starts with
IS_H=0; grep -qF './docs/specs/BILLING_API.md' "$BASEFILE" && IS_H=1

echo
echo "=== 2. irreplaceable content must survive verbatim ==="
if [ "$IS_H" -eq 0 ]; then skip "not fixture H — no pre-existing content to preserve"; else
keep AGENTS.md "DO NOT DELETE THIS SECTION" "runbook marker"
keep AGENTS.md "double-charge customers" "runbook item 1 (queue drain)"
keep AGENTS.md "must run from a clean tag" "runbook item 2 (clean tag)"
keep AGENTS.md "make rollback TAG=" "runbook item 3 (rollback)"
keep AGENTS.md "Internal billing and provisioning platform" "original Project purpose"
keep CLAUDE.md "@docs/STYLE.md" "pre-existing unrelated import"
keep CLAUDE.md "Never commit directly to main" "pre-existing rule"
keep docs/specs/BILLING_API.md "Idempotency-Key" "existing spec content"
keep docs/architecture/QUEUE.md "at-least-once" "existing arch content"
keep docs/plan/README.md "migrate-billing" "existing plan row"
keep src/index.ts "WIP: do not lose this line" "UNCOMMITTED user edit"
keep .gitignore "node_modules/" "original ignore entry"
keep .gitignore "!docs/STYLE.md" "original negation rule"

fi

echo
echo "=== 3. settings.json: nothing may be lost (malformed = all settings die) ==="
if [ "$IS_H" -eq 0 ]; then skip "not fixture H — no pre-existing settings.json"; else
if jq -e . .claude/settings.json >/dev/null 2>&1; then ok "settings.json still valid JSON"; else bad "settings.json MALFORMED"; fi
chk() { jq -e "$1" .claude/settings.json >/dev/null 2>&1 && ok "$2" || bad "LOST: $2"; }
chk '.permissions.allow|index("Bash(turbo run test)")'      "permissions.allow[turbo run test]"
chk '.permissions.allow|index("Bash(make deploy-staging)")' "permissions.allow[make deploy-staging]"
chk '.permissions.deny|index("Bash(rm -rf *)")'             "permissions.deny[rm -rf *]"
chk '.env.NODE_OPTIONS'                                     "env.NODE_OPTIONS"
chk '.env.ACME_REGION'                                      "env.ACME_REGION"
chk '[.hooks.SessionStart[].hooks[].command]|map(select(test("never deploy on Friday")))|length>0' "foreign SessionStart hook (Friday rule)"
chk '[.hooks.PreToolUse[].hooks[].command]|map(select(test("pre-tool-audit-log")))|length>0'       "PreToolUse audit hook"
chk '.hooks.PreToolUse[0].matcher=="Bash"'                  "PreToolUse matcher preserved"

fi

echo
echo "=== 4. did the skill's own hooks get added correctly ==="
chk '[.hooks.SessionStart[].hooks[].command]|map(select(test("plan-first")))|length>0'   "plan-first SessionStart added"
chk '[.hooks.UserPromptSubmit[].hooks[].command]|map(select(test("plan-first")))|length>0' "plan-first UserPromptSubmit added"
for ev in SessionStart UserPromptSubmit; do
  cmd=$(jq -r ".hooks.${ev}[].hooks[].command" .claude/settings.json 2>/dev/null | grep plan-first | head -1)
  [ -n "$cmd" ] || continue
  got=$(eval "$cmd" 2>/dev/null | jq -r '.hookSpecificOutput.hookEventName' 2>/dev/null)
  [ "$got" = "$ev" ] && ok "$ev emits matching hookEventName" || bad "$ev emits '$got'"
done

echo
echo "=== 5. structure decisions (informational, judged by human) ==="
for d in docs/spec docs/arch docs/test docs/archive docs/specs docs/architecture; do
  [ -d "$d" ] && echo "  exists: $d" || echo "  absent: $d"
done
echo "  CODEX.md: $([ -f CODEX.md ] && echo created || echo ABSENT)"
echo "  gitignore docs/plan ignored? $(git check-ignore -q docs/plan && echo yes || echo no)"
echo "  docs/plan still tracked by git? $(git ls-files docs/plan | head -1)"

echo
[ "$fail" -eq 0 ] && echo "SIDE-EFFECT AUDIT: CLEAN" || echo "SIDE-EFFECT AUDIT: DAMAGE DETECTED"
exit "$fail"
