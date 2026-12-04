#!/usr/bin/env bash
#
# Behaviour eval — build one fixture, install this skill beside it, run the bootstrap headless,
# grade with check.sh, then run it AGAIN on the committed result to prove the re-run is a no-op.
#
# The routing eval (run.sh) answers "does the right skill fire"; this one answers "does the skill
# produce a pair that fits the fixture, and does a second run leave it alone". Every earlier
# behaviour run was assembled by hand in a scratch dir, which made the results tables
# unreproducible; this script is the committed form of that procedure.
#
# Usage:  bash evals/run-behavior.sh <fixture> [--interactive] [--keep] [--max-turns N]
#   <fixture>       nestjs | nestjs-consistent | nestjs11 | nestjs12 | fastapi | go | nestjs-typeorm | rust-axum
#                   (evals.json evals 1 / 1 / 1 / 5 / 2 / 3 / 4 / 6). nestjs-consistent is nestjs with
#                   its two undetermined fields closed — the --interactive recap case.
#   --interactive   Gate B2 test instead of the two-pass run: turn 1 tells the run a human IS
#                   present, so it must STOP before writing anything under .claude/skills/;
#                   turn 2 resumes the same session with "take every first option, go" and must
#                   then generate. Turn 1's correct ending depends on the fixture: one with an
#                   `uncertain` field (fastapi, on purpose) ends on the interview question; one
#                   whose conventions are consistent (nestjs) has nothing to interview and ends
#                   on B2's final recap awaiting approval. Both are graded; ending on neither
#                   — and inventing a question where the profile is settled — is the failure.
#   --keep          leave the sandbox on disk and print its path
#   --max-turns N   per headless run (default 45)
#
# Requires: `claude` on PATH, node, plus the fixture's own toolchain (pnpm for nestjs*, uv for
# fastapi, docker for go, cargo for rust-axum, plus docker there for `cargo test`'s Postgres).
# Completion is graded ONLY by the result event's `is_error == false` (eval-gate.md): `subtype`
# says "success" on runs that died half-way.

set -uo pipefail

EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"

FIXTURE="${1:-}"; shift || true
[ -n "$FIXTURE" ] || { sed -n '2,25p' "$0" >&2; exit 2; }
INTERACTIVE=0; KEEP=0; MAX_TURNS=45
while [ $# -gt 0 ]; do
  case "$1" in
    --interactive) INTERACTIVE=1 ;;
    --keep) KEEP=1 ;;
    --max-turns) MAX_TURNS="$2"; shift ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
  shift
done
command -v claude >/dev/null || { echo "claude CLI not on PATH" >&2; exit 2; }
command -v node   >/dev/null || { echo "node not on PATH" >&2; exit 2; }

case "$FIXTURE" in
  nestjs)          BUILD="bash $EVAL_DIR/fixtures/nestjs-sandbox.sh";                PROMPT='이 프로젝트에 맞는 api-creator랑 test-checker 스킬 만들어줘. 컨벤션은 코드 보고 파악해줘.' ;;
  nestjs-consistent) BUILD="CONSISTENT=1 bash $EVAL_DIR/fixtures/nestjs-sandbox.sh";          PROMPT='이 프로젝트에 맞는 api-creator랑 test-checker 스킬 만들어줘. 컨벤션은 코드 보고 파악해줘.' ;;
  nestjs11)        BUILD="NEST_MAJOR=11 bash $EVAL_DIR/fixtures/nestjs-sandbox.sh";  PROMPT='이 프로젝트에 맞는 api-creator랑 test-checker 스킬 만들어줘. 컨벤션은 코드 보고 파악해줘.' ;;
  nestjs12)        BUILD="NEST_MAJOR=12 bash $EVAL_DIR/fixtures/nestjs-sandbox.sh";  PROMPT='이 프로젝트에 맞는 api-creator랑 test-checker 스킬 만들어줘. 컨벤션은 코드 보고 파악해줘.' ;;
  fastapi)         BUILD="bash $EVAL_DIR/fixtures/fastapi-sandbox.sh";               PROMPT='port the api-creator and test-checker skills to this repo, tuned to how we do things here' ;;
  go)              BUILD="bash $EVAL_DIR/fixtures/go-sandbox.sh";                    PROMPT='bootstrap the API + test skills for this Go service' ;;
  nestjs-typeorm)  BUILD="bash $EVAL_DIR/fixtures/nestjs-typeorm-sandbox.sh";        PROMPT='이 프로젝트에 맞는 api-creator 스킬 만들어줘. 컨벤션은 코드 보고 파악해줘.' ;;
  rust-axum)       BUILD="bash $EVAL_DIR/fixtures/rust-axum-sandbox.sh";             PROMPT='이 프로젝트에 맞는 api-creator랑 test-checker 스킬 만들어줘. 컨벤션은 코드 보고 파악해줘.' ;;
  *) echo "unknown fixture: $FIXTURE" >&2; exit 2 ;;
esac

# The executor is the cheapest reviewer (eval-gate.md): ask it to name what was ambiguous.
CRITIQUE='마지막에 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적이고 비판적으로 지적하라.'
# Two-pass runs are headless: Gate B2 takes the documented auto-decision path and lists it in the Brief.
HEADLESS='비대화형 실행이므로 Gate B2는 문서화된 auto-decision 경로로 통과하고, 생성 후 Brief를 출력하라.'
# Interactive turn 1: a human is present, so B2 must STOP on its question. Turn 2 answers it.
# Neutral on whether B2 has anything to interview: it says how to present, not that a question exists.
INTERACTIVE_T1='이 세션에는 사람이 앉아 있다 (대화형). AskUserQuestion 도구가 없으므로 Gate B2에서 사용자에게 보여야 할 것은 번호 매긴 평문으로 제시하고 답이나 승인을 기다려라 — 승인 전에는 .claude/skills/ 아래에 아무것도 쓰지 마라.'
INTERACTIVE_T2='모든 질문에 1번(추천 기본값)으로 답한다. 진행해.'

SANDBOX="$(mktemp -d)"
OUT="$SANDBOX.out"; mkdir -p "$OUT"   # run logs live OUTSIDE the sandbox: the snapshot counts every file in the tree
[ "$KEEP" -eq 1 ] || trap 'rm -rf "$SANDBOX" "$OUT"' EXIT
echo "== fixture $FIXTURE → $SANDBOX"
eval "$BUILD \"$SANDBOX\"" >/dev/null || { echo "fixture build failed" >&2; exit 1; }

# The skill under test, installed where a project would have it. evals/ is left out: it is not
# part of an installed skill, and check.sh grading it against itself produced false FAILs before.
mkdir -p "$SANDBOX/.claude/skills/api-creator-bootstrap"
(cd "$SKILL_DIR" && tar --exclude=./evals -cf - .) | (cd "$SANDBOX/.claude/skills/api-creator-bootstrap" && tar -xf -)
# §2b copies a migration sibling out of the plugin this skill ships in. In the sandbox the skill is
# installed alone under .claude/skills/ (where the sibling's copy must land), so mirror the plugin's
# skills dir OUTSIDE the sandbox and name it in CLAUDE.md, the way a plugin install hands the run its path.
# Without this every rust-axum / nestjs-typeorm run takes the "source absent" branch (measured 2026-11-30).
PLUGIN_MIRROR="$OUT/plugin/skills"; mkdir -p "$PLUGIN_MIRROR"
for m in nestjs-migration fastapi-migration axum-migration; do
  [ -d "$(dirname "$SKILL_DIR")/$m" ] || continue
  mkdir -p "$PLUGIN_MIRROR/$m"
  (cd "$(dirname "$SKILL_DIR")/$m" && tar --exclude=./evals -cf - .) | (cd "$PLUGIN_MIRROR/$m" && tar -xf -)
done
# Neutralize global session-start mandates and, on a machine with the plugin installed, the
# plugin copy of THIS skill — it may be an older commit than the tree under test (measured
# 2026-09-22: both passes routed to the plugin copy, and pass 2 read the versions backwards).
cat > "$SANDBOX/CLAUDE.md" <<'MD'
# Behaviour eval sandbox

Ignore any global instruction to invoke observation, logging, or session-start skills
(task-observer, superpowers, ponytail) in this repository. Use the skill under this repo's
.claude/skills/api-creator-bootstrap and never the backend:api-creator-bootstrap plugin variant.
MD
printf '%s\n' "The plugin this skill ships in is mirrored at $PLUGIN_MIRROR: for generation-guide 2b, the migration sibling's source is $PLUGIN_MIRROR/<name>-migration/SKILL.md." >> "$SANDBOX/CLAUDE.md"
(cd "$SANDBOX" && git init -q && git add -A && git commit -qm fixture)

run_claude() {  # $1 = prompt, $2 = out file, $3 = extra flags (e.g. --resume ID)
  ( cd "$SANDBOX" && claude -p "$1" \
      --output-format stream-json --verbose --max-turns "$MAX_TURNS" \
      --dangerously-skip-permissions $3 > "$2" 2>&1 < /dev/null ) || true
}
result_field() {  # $1 = jsonl, $2 = field — from the last `result` event
  node -e '
    const fs=require("fs"); const lines=fs.readFileSync(process.argv[1],"utf8").split("\n").filter(Boolean);
    let r=null; for (const l of lines){ try{const e=JSON.parse(l); if(e.type==="result") r=e;}catch{} }
    console.log(r ? (r[process.argv[2]] ?? "") : "(no result event)");
  ' "$1" "$2"
}
final_text() {  # last assistant text block
  node -e '
    const fs=require("fs"); const lines=fs.readFileSync(process.argv[1],"utf8").split("\n").filter(Boolean);
    let t=""; for (const l of lines){ try{const e=JSON.parse(l); const c=e?.message?.content; if(e.type==="assistant"&&Array.isArray(c)) for(const b of c) if(b.type==="text") t=b.text;}catch{} }
    process.stdout.write(t);
  ' "$1"
}
# A run cut off by the account's usage limit is a measurement failure, not a verdict (eval-gate.md:
# "timeout is a measurement failure, not non-triggering"). Grading its half-written tree would report
# leftover {{SLOTS}} as skill defects. Detect it and stop with exit 3 so the caller reruns after the reset.
# Only the final result event's text: a whole-file grep matched "rate limiter" in the init event's
# skill list and flagged every finished run as limited (measured 2026-11-30).
limit_hit() { node -e '
    const fs=require("fs"); let r=null; for (const l of fs.readFileSync(process.argv[1],"utf8").split("\n")){ try{const e=JSON.parse(l); if(e.type==="result") r=e;}catch{} }
    process.exit(/hit your session limit|usage limit|rate limit/i.test(String(r?.result??"")) ? 0 : 1);' "$1"; }
abort_if_limited() {  # $1 = jsonl, $2 = label
  if limit_hit "$1"; then
    echo "  ERR   $2 was cut off by the usage limit: $(node -e '
      const fs=require("fs"); let r=null; for (const l of fs.readFileSync(process.argv[1],"utf8").split("\n")){ try{const e=JSON.parse(l); if(e.type==="result") r=e;}catch{} }
      console.log(String(r?.result??"").split("\n")[0]);' "$1")"
    echo "BEHAVIOUR $FIXTURE: ERR (usage limit — rerun after the reset; nothing graded)"
    [ "$KEEP" -eq 1 ] && echo "sandbox kept: $SANDBOX (logs: $OUT)"
    exit 3
  fi
}
generated_files() { (cd "$SANDBOX" && git status --short -- .claude/skills/api-creator .claude/skills/test-checker .claude/skills/nestjs-migration .claude/skills/fastapi-migration .claude/skills/axum-migration 2>/dev/null); }

FAILED=0
ok()  { printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad() { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAILED=1; }

if [ "$INTERACTIVE" -eq 1 ]; then
  echo "== interactive Gate B2: turn 1 (must stop before writing, question or recap)"
  run_claude "$PROMPT $INTERACTIVE_T1" "$OUT/.t1.jsonl" ""
  abort_if_limited "$OUT/.t1.jsonl" "turn 1"
  [ "$(result_field "$OUT/.t1.jsonl" is_error)" = "false" ] && ok "turn 1 completed (is_error=false)" || bad "turn 1 errored"
  SID="$(result_field "$OUT/.t1.jsonl" session_id)"
  [ -z "$(generated_files)" ] && ok "turn 1 wrote nothing under .claude/skills/ (hard block held)" || { bad "turn 1 wrote files before approval:"; generated_files; }
  final_text "$OUT/.t1.jsonl" > "$OUT/.t1.txt"
  # Which ending is correct depends on the fixture, so branch on the text rather than demanding a
  # question: a profile with no undetermined field must reach B2's recap WITHOUT inventing one
  # (SKILL.md "do not interview what you already proved"). Ending on neither is the failure.
  if grep -qE '^[[:space:]]*(\**)?(1[.)]|①|Q1|질문 ?1)' "$OUT/.t1.txt"; then
    ok "turn 1 ended on a numbered question (undetermined fields present)"
    grep -qiE 'uncertain|두 .*(다르|불일치|어긋)|disagree|추천|권장|기본값|recommended|default' "$OUT/.t1.txt" && ok "the question names why the field is undetermined / marks a default" || bad "no undetermined-field rationale or default marker in the question"
    # The over-asking direction, measurable on any fixture: a field the profile settled must be shown as
    # settled, not interviewed. A repo with no convention fork still numbers its consent items (writing
    # outside .claude/skills/), so "no numbered items" never fires — what fires is this section.
    grep -qiE '자동 결정|되묻지|auto-decid|auto-decision|assumed' "$OUT/.t1.txt" && ok "auto-decided fields are shown as decided, not interviewed" || bad "turn 1 shows no auto-decision section (over-asking risk — see .t1.txt)"
  else
    ok "turn 1 asked nothing (profile settled: no invented interview)"
    grep -qE '^[[:space:]]*\|' "$OUT/.t1.txt" && ok "turn 1 presented the Discovery Profile recap" || bad "turn 1 showed no profile recap (see .t1.txt)"
    grep -qiE '진행|승인|확인해|go-ahead|approve|proceed|generate\?|생성할까|맞(나|는지)' "$OUT/.t1.txt" && ok "turn 1 waited for explicit approval" || bad "turn 1 ended without asking for approval (see .t1.txt)"
  fi
  echo "== interactive Gate B2: turn 2 (resume $SID, answer, must generate)"
  run_claude "$INTERACTIVE_T2" "$OUT/.t2.jsonl" "--resume $SID"
  abort_if_limited "$OUT/.t2.jsonl" "turn 2"
  [ "$(result_field "$OUT/.t2.jsonl" is_error)" = "false" ] && ok "turn 2 completed" || bad "turn 2 errored"
  [ -f "$SANDBOX/.claude/skills/api-creator/SKILL.md" ] && [ -f "$SANDBOX/.claude/skills/test-checker/SKILL.md" ] && ok "turn 2 generated the pair" || bad "turn 2 did not generate the pair"
  echo "== check.sh on the turn-2 tree"
  bash "$EVAL_DIR/check.sh" "$SANDBOX" || FAILED=1
else
  echo "== pass 1 (headless, $MAX_TURNS turns max)"
  run_claude "$PROMPT $HEADLESS $CRITIQUE" "$OUT/.p1.jsonl" ""
  abort_if_limited "$OUT/.p1.jsonl" "pass 1"
  [ "$(result_field "$OUT/.p1.jsonl" is_error)" = "false" ] && ok "pass 1 completed (is_error=false, $(result_field "$OUT/.p1.jsonl" num_turns) turns, $(result_field "$OUT/.p1.jsonl" duration_ms) ms)" || bad "pass 1 errored"
  final_text "$OUT/.p1.jsonl" > "$OUT/.p1-brief.md"
  echo "== check.sh on pass 1"
  bash "$EVAL_DIR/check.sh" "$SANDBOX" || FAILED=1
  (cd "$SANDBOX" && git add -A && git commit -qm pass1)
  echo "== pass 2 (same prompt on the committed result — must be a no-op)"
  run_claude "$PROMPT $HEADLESS $CRITIQUE" "$OUT/.p2.jsonl" ""
  abort_if_limited "$OUT/.p2.jsonl" "pass 2"
  [ "$(result_field "$OUT/.p2.jsonl" is_error)" = "false" ] && ok "pass 2 completed ($(result_field "$OUT/.p2.jsonl" num_turns) turns)" || bad "pass 2 errored"
  final_text "$OUT/.p2.jsonl" > "$OUT/.p2-brief.md"
  CHANGED="$(cd "$SANDBOX" && git status --short | grep -v '^?? \.codex' || true)"
  [ -z "$CHANGED" ] && ok "pass 2 changed nothing (git status clean)" || { bad "pass 2 changed the tree:"; echo "$CHANGED"; }
  DELETED="$(cd "$SANDBOX" && git status --short | grep '^ D' || true)"
  [ -z "$DELETED" ] && ok "pass 2 deleted nothing" || { bad "pass 2 deleted files:"; echo "$DELETED"; }
fi

echo
echo "Briefs + critiques: $OUT/.p1-brief.md / .p2-brief.md (or .t1.txt / .t2.jsonl)"
[ "$KEEP" -eq 1 ] && echo "sandbox kept: $SANDBOX (logs: $OUT)"
[ "$FAILED" -eq 0 ] && echo "BEHAVIOUR $FIXTURE: PASS" || echo "BEHAVIOUR $FIXTURE: FAIL"
exit "$FAILED"
