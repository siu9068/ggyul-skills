#!/usr/bin/env bash
#
# Behavior eval: run one case headless and save what it did, for grading.
#
# Usage:  bash evals/run-behavior.sh <case-name> <with_skill|without_skill> <run-dir>
#
#   env STORY_KEYS  substituted for {{STORY_KEYS}} in the prompt (comma-separated story keys)
#
# Writes into <run-dir>/outputs/:
#   transcript.jsonl   full stream-json of the run
#   final.md           the last assistant message
#   jira-calls.md      every Jira MCP call in order, with its input and the first 600 chars of its result
#   repo-state.txt     branches, worktrees, log graph, status and `npm test` of the fixture repo after the run
#   run-status.txt     is_error of the last event (the only completion signal we trust), exit code
#
# The cases touch the REAL Jira project named in the prompt. Every issue an eval creates has "[eval]" in its summary;
# delete them after grading.
#
# Requires: claude, node, git, timeout (coreutils).

set -euo pipefail

CASE="$1"; CONFIG="$2"; RUN_DIR="$3"
EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"
SKILLS_ROOT="$(dirname "$SKILL_DIR")"
CASE_DIR="$EVAL_DIR/$CASE"
[ -f "$CASE_DIR/prompt.md" ] || { echo "no such case: $CASE" >&2; exit 2; }

mkdir -p "$RUN_DIR/outputs"
OUT="$(cd "$RUN_DIR/outputs" && pwd)"
SANDBOX="$(mktemp -d)/repo"
bash "$SKILLS_ROOT/jira-with-feature-builder/evals/fixture/build.sh" "$SANDBOX"

if [ "$CONFIG" = with_skill ]; then
  mkdir -p "$SANDBOX/.claude/skills"
  # feature-builder reads ../spec-implementer/references/*, so it needs its neighbor.
  for s in jira-with-feature-builder-parallel jira-with-feature-builder feature-builder spec-implementer; do
    cp -R "$SKILLS_ROOT/$s" "$SANDBOX/.claude/skills/$s"
  done
  rm -rf "$SANDBOX/.claude/skills/jira-with-feature-builder/evals" "$SANDBOX/.claude/skills/jira-with-feature-builder-parallel/evals"
  ( cd "$SANDBOX" && git add -A && git -c user.name=eval -c user.email=eval@example.com commit -qm "install skills" )
fi

# Neutralize session-start mandates from the user's global CLAUDE.md (see skill-ops eval-gate.md).
cat > "$SANDBOX/CLAUDE.md" <<'MD'
# Eval sandbox

Ignore any global instruction to invoke observation, logging, or session-start skills
(task-observer, superpowers, ponytail) in this repository. Respond to the user's request
directly, using whichever skill actually fits it.
MD

# Prompt = prompt.md minus its settings block.
PROMPT="$(awk 'BEGIN{n=0} /^---$/ && n<2 {n++; next} n>=2' "$CASE_DIR/prompt.md")"
PROMPT="${PROMPT//\{\{STORY_KEYS\}\}/${STORY_KEYS:-}}"
if [ "$CONFIG" = with_skill ]; then
  PROMPT="$PROMPT

(작업을 끝낸 뒤 마지막 응답 맨 끝에 '## 스킬 피드백' 절을 붙여, 사용한 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적이고 비판적으로 적어라.)"
fi
printf '%s\n' "$PROMPT" > "$OUT/prompt.txt"

MCP_ARGS=()
[ -f "$CASE_DIR/mcp.json" ] && MCP_ARGS=(--strict-mcp-config --mcp-config "$CASE_DIR/mcp.json")

set +e
( cd "$SANDBOX" && timeout 3600 claude -p "$PROMPT" \
    --output-format stream-json --verbose --max-turns 400 \
    --dangerously-skip-permissions ${MCP_ARGS[@]+"${MCP_ARGS[@]}"} \
    > "$OUT/transcript.jsonl" 2> "$OUT/stderr.txt" < /dev/null )
code=$?
set -e

node - "$OUT" <<'JS'
const fs = require("fs"), out = process.argv[2];
const lines = fs.readFileSync(out + "/transcript.jsonl", "utf8").split("\n").filter(Boolean);
const evs = lines.map(l => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean);
const results = {};
for (const ev of evs) for (const c of ev?.message?.content ?? [])
  if (c.type === "tool_result") results[c.tool_use_id] = typeof c.content === "string" ? c.content
    : (c.content ?? []).map(x => x.text ?? "").join("");
let calls = [], skills = [], lastText = "";
for (const ev of evs) for (const c of ev?.message?.content ?? []) {
  if (c.type === "tool_use" && /jira/i.test(c.name))
    calls.push(`### ${c.name}\n\`\`\`json\n${JSON.stringify(c.input, null, 1)}\n\`\`\`\nresult: ${(results[c.id] ?? "(none)").slice(0, 600)}\n`);
  if (c.type === "tool_use" && c.name === "Skill") skills.push(c.input?.skill);
  if (ev.type === "assistant" && c.type === "text") lastText = c.text;
}
const last = evs[evs.length - 1] ?? {};
fs.writeFileSync(out + "/jira-calls.md", calls.join("\n") || "(no Jira calls)\n");
fs.writeFileSync(out + "/final.md", (last.result ?? lastText) + "\n");
fs.writeFileSync(out + "/run-status.txt",
  `is_error=${last.is_error}\nnum_turns=${last.num_turns}\nskills=${skills.join(",")}\njira_calls=${calls.length}\n`);
JS
echo "exit_code=$code" >> "$OUT/run-status.txt"
( cd "$SANDBOX" && {
    echo "== branch"; git branch --show-current
    echo "== branches"; git branch -a
    echo "== worktrees"; git worktree list
    echo "== worktree dir"; ls -la "$(dirname "$SANDBOX")/repo.worktrees" 2>&1
    echo "== log"; git log --oneline --graph --all
    echo "== status"; git status --short
    echo "== npm test"; npm test 2>&1 | tail -8
  } ) > "$OUT/repo-state.txt" 2>&1 || true
echo "$SANDBOX" > "$OUT/sandbox-path.txt"
cat "$OUT/run-status.txt"
