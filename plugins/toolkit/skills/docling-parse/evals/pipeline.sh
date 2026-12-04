#!/usr/bin/env bash
#
# Accuracy eval: runs SKILL.md steps 2 to 4 on every sample and checks the result with verify.py.
# The Sonnet agents of step 3 run as `claude -p --model sonnet` on the same prompt files the skill
# hands its subagents, so this measures the scripts, the prompts and Sonnet together. Orchestration
# by a main session is behavior.sh's job.
#
# Usage:  bash evals/pipeline.sh <work dir> [sample ...]      (default: every sample in truth.json)
# Env:    PIPE_JOBS (3) samples in parallel

set -euo pipefail
EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"
REPO="$(cd "$SKILL_DIR/../../../.." && pwd)"
WORK="${1:?usage: pipeline.sh <work dir> [sample ...]}"; shift
mkdir -p "$WORK" && WORK="$(cd "$WORK" && pwd -P)"
case "$WORK/" in "$(cd "$REPO" && pwd -P)/"*) echo "refusing a work dir inside the repo" >&2; exit 2 ;; esac
FX="$WORK/fx"; [ -s "$FX/truth.json" ] || bash "$EVAL_DIR/fixtures/build.sh" "$FX" >/dev/null
SAMPLES="${*:-$(python3 -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))))' "$FX/truth.json")}"
PY="$(bash "$SKILL_DIR/scripts/ensure_docling.sh")"
NO_STALE="$(python3 -c 'import json,sys; m=json.load(open(sys.argv[1])); print(json.dumps({"enabledPlugins": {p["name"]+"@"+m["name"]: False for p in m["plugins"]}}))' "$REPO/.claude-plugin/marketplace.json")"

sonnet() {   # sonnet <prompt file>: one step-3 agent
  ( cd "$(dirname "$1")" && claude -p "$1 파일을 Read로 열어 그 지시를 그대로 수행해라." --model sonnet \
      --dangerously-skip-permissions --settings "$NO_STALE" --max-turns 40 --output-format json \
      < /dev/null > "$1.log" 2>&1 ) || echo "agent failed: $1" >&2
}

one() {   # one <sample>
  local f="$1" out="$WORK/out/${1//./_}" log rc
  log="$WORK/out/${1//./_}.log"; rm -rf "$out"
  { "$PY" -I "$SKILL_DIR/scripts/parse.py" extract "$FX/$f" --out "$out" 2>/dev/null
    for p in $("$PY" -I "$SKILL_DIR/scripts/parse.py" prompts "$out" | grep '\.md$'); do sonnet "$p" & done; wait
    rc=0; "$PY" -I "$SKILL_DIR/scripts/parse.py" merge "$out" || rc=$?
    for round in 1 2; do   # SKILL.md step 4: at most two recheck rounds
      [ "$rc" = 3 ] || break
      for p in $("$PY" -I "$SKILL_DIR/scripts/parse.py" prompts "$out" --recheck | grep '\.md$'); do sonnet "$p" & done; wait
      rc=0; "$PY" -I "$SKILL_DIR/scripts/parse.py" merge "$out" || rc=$?
    done
  } > "$log" 2>&1
  python3 "$EVAL_DIR/verify.py" "$out/$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["stem"])' "$out/pictures.json").md" \
    "$FX/truth.json" "$f" > "$out.verify" || true
  cat "$out.verify"
}

export -f one sonnet; export WORK FX PY SKILL_DIR EVAL_DIR NO_STALE
mkdir -p "$WORK/out"
printf '%s\n' $SAMPLES | xargs -P "${PIPE_JOBS:-3}" -I{} bash -c 'one "$@"' _ {}
echo "---"
grep -h -E "^[a-z_]+\.[a-z]+: " "$WORK"/out/*.verify | sort
