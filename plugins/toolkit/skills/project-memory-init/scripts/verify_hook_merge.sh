#!/usr/bin/env bash
# Self-check for the settings.json merge procedure in references/HOOKS.md.
#
# The merge is the most breakable part of this skill and it runs against a file
# where a malformed result silently disables every setting in it. If you edit the
# jq pipeline in HOOKS.md, mirror the edit here and run this. Requires jq.
#
#   bash scripts/verify_hook_merge.sh

set -uo pipefail
WORK=$(mktemp -d) || exit 1
trap 'rm -rf "$WORK"' EXIT
cd "$WORK" || exit 1
fail=0
check() { if [ "$2" = "$3" ]; then echo "  PASS  $1"; else echo "  FAIL  $1 (got '$2', want '$3')"; fail=1; fi; }

# --- the procedure under test: keep in sync with references/HOOKS.md ---------
merge() {
  mkdir -p .claude
  [ -s .claude/settings.json ] || echo '{}' > .claude/settings.json
  cat > .claude/settings.hooks.tmp.json <<'JSON'
{
  "SessionStart": [
    { "hooks": [ { "type": "command", "command": "echo '{\"hookSpecificOutput\":{\"hookEventName\":\"SessionStart\",\"additionalContext\":\"Project memory: AGENTS.md is the canonical rules file. Workflow is plan-first — write docs/plan/<task-slug>/README.md before mutating source, run the Change Impact checklist (AGENTS.md) before calling a change done, mark steps [DONE:n], archive to docs/archive/plan/<task-slug>/ when finished.\"}}'" } ] }
  ],
  "UserPromptSubmit": [
    { "hooks": [ { "type": "command", "command": "echo '{\"hookSpecificOutput\":{\"hookEventName\":\"UserPromptSubmit\",\"additionalContext\":\"plan-first: write docs/plan/<task-slug>/README.md before editing source\"}}'" } ] }
  ]
}
JSON
  jq --slurpfile new .claude/settings.hooks.tmp.json '
    reduce ($new[0] | to_entries[]) as $e (.;
      if (.hooks[$e.key]? // [] | any(.hooks[]?.command? // "" | contains("plan-first")))
      then .
      else .hooks[$e.key] = ((.hooks[$e.key]? // []) + $e.value)
      end)
  ' .claude/settings.json > .claude/settings.merged.tmp.json \
    && mv .claude/settings.merged.tmp.json .claude/settings.json \
    && rm -f .claude/settings.hooks.tmp.json
}
# ---------------------------------------------------------------------------

echo "case 1: fresh repo, no settings.json"
merge
jq -e '.hooks.SessionStart[].hooks[].command' .claude/settings.json >/dev/null \
  && jq -e '.hooks.UserPromptSubmit[].hooks[].command' .claude/settings.json >/dev/null \
  && echo "  PASS  jq -e validation" || { echo "  FAIL  jq -e validation"; fail=1; }
check "SessionStart has 1 entry"     "$(jq '.hooks.SessionStart|length' .claude/settings.json)" 1
check "UserPromptSubmit has 1 entry" "$(jq '.hooks.UserPromptSubmit|length' .claude/settings.json)" 1

# A hook whose emitted JSON is invalid, or whose hookEventName does not match the
# event that fired, is discarded silently — no error anywhere. Assert both.
for ev in SessionStart UserPromptSubmit; do
  cmd=$(jq -r ".hooks.${ev}[0].hooks[0].command" .claude/settings.json)
  got=$(eval "$cmd" | jq -r '.hookSpecificOutput.hookEventName' 2>/dev/null)
  check "$ev emits valid JSON with matching hookEventName" "$got" "$ev"
done

# UserPromptSubmit pays tokens every turn, so its context stays one line.
upsc=$(jq -r '.hooks.UserPromptSubmit[0].hooks[0].command' .claude/settings.json)
check "UserPromptSubmit context is 1 line" \
  "$(eval "$upsc" | jq -r '.hookSpecificOutput.additionalContext' | wc -l | tr -d ' ')" 1

echo "case 2: re-run must be a no-op"
merge
check "SessionStart still 1 entry"     "$(jq '.hooks.SessionStart|length' .claude/settings.json)" 1
check "UserPromptSubmit still 1 entry" "$(jq '.hooks.UserPromptSubmit|length' .claude/settings.json)" 1

echo "case 3: pre-existing unrelated settings and a foreign hook survive"
rm -rf .claude && mkdir -p .claude
cat > .claude/settings.json <<'EOF'
{
  "permissions": { "allow": ["Bash(npm run test)"] },
  "env": { "FOO": "bar" },
  "hooks": { "SessionStart": [ { "hooks": [ { "type": "command", "command": "echo unrelated-preexisting-hook" } ] } ] }
}
EOF
merge
check "permissions preserved" "$(jq -c '.permissions.allow' .claude/settings.json)" '["Bash(npm run test)"]'
check "env preserved"         "$(jq -c '.env' .claude/settings.json)" '{"FOO":"bar"}'
check "foreign hook intact"   "$(jq -r '.hooks.SessionStart[0].hooks[0].command' .claude/settings.json)" 'echo unrelated-preexisting-hook'
check "ours appended, not replacing" "$(jq '.hooks.SessionStart|length' .claude/settings.json)" 2
check "no leftover tmp files" "$(ls .claude/ | grep -c 'tmp.json' || true)" 0

echo
[ "$fail" -eq 0 ] && echo "all checks passed" || echo "FAILURES — fix HOOKS.md before shipping"
exit "$fail"
