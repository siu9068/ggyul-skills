#!/usr/bin/env bash
#
# Behavior eval for docling-parse: runs each evals.json prompt headless with the skill installed
# (with_skill) and without it (without_skill), then grades the run with grade.py.
#
# Headless `claude -p`, not an Agent subagent: step 3 of the skill fans out Sonnet subagents, which
# only a main session can do. Each run gets its own throwaway git repo with the fixtures under fx/.
# This repo's marketplace plugins are switched off so a stale cached toolkit copy cannot compete.
#
# Usage:  bash evals/behavior.sh <iteration dir> [--only "1 3"] [--configs "with_skill without_skill"]
# Layout: <iteration dir>/eval-<name>/<config>/run-1/{box/, raw.jsonl, timing.json, grading.json, outputs/}
# Env:    BEHAVIOR_MODEL (opus), BEHAVIOR_TIMEOUT (1800)

set -euo pipefail
EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"
REPO="$(cd "$SKILL_DIR/../../../.." && pwd)"
ITER="${1:?usage: behavior.sh <iteration dir> [--only ids] [--configs names]}"; shift
ONLY=""; CONFIGS="with_skill without_skill"
while [ $# -gt 0 ]; do
  case "$1" in
    --only) ONLY="$2"; shift ;;
    --configs) CONFIGS="$2"; shift ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
  shift
done
mkdir -p "$ITER" && ITER="$(cd "$ITER" && pwd -P)"
case "$ITER/" in "$(cd "$REPO" && pwd -P)/"*) echo "refusing an iteration dir inside the repo" >&2; exit 2 ;; esac

FX="$ITER/.fixtures"; [ -s "$FX/truth.json" ] || bash "$EVAL_DIR/fixtures/build.sh" "$FX" >/dev/null
NO_STALE="$(python3 -c 'import json,sys; m=json.load(open(sys.argv[1])); print(json.dumps({"enabledPlugins": {p["name"]+"@"+m["name"]: False for p in m["plugins"]}}))' "$REPO/.claude-plugin/marketplace.json")"
CRITIC=" 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적이고 비판적으로 지적해줘."

row() { python3 -c 'import json,sys; r=[e for e in json.load(open(sys.argv[1]))["evals"] if e["id"]==int(sys.argv[2])][0]; v=r.get(sys.argv[3], ""); print(json.dumps(v) if isinstance(v,(list,dict,bool)) else v)' "$EVAL_DIR/evals.json" "$1" "$2"; }
IDS="${ONLY:-$(python3 -c 'import json,sys; print(" ".join(str(e["id"]) for e in json.load(open(sys.argv[1]))["evals"]))' "$EVAL_DIR/evals.json")}"

one() {   # one <id> <config>
  local id="$1" cfg="$2" name prompt run box t0 envs=()
  name="$(row "$id" name)"; prompt="$(row "$id" prompt)"
  run="$ITER/eval-$name/$cfg/run-1"; box="$run/box"
  rm -rf "$run"; mkdir -p "$box/fx" "$run/outputs"
  # every sample (and the assets page.html links to), so a prompt can name any of them
  cp -R "$FX"/assets "$box/fx/" && find "$FX" -maxdepth 1 -type f ! -name truth.json -exec cp {} "$box/fx/" \;
  ( cd "$box" && git init -q && git add -A && git -c user.email=e@x -c user.name=eval commit -qm fixtures )
  printf '{"eval_id": %s, "eval_name": "%s", "prompt": %s}\n' "$id" "$name" \
    "$(python3 -c 'import json,sys; print(json.dumps(sys.argv[1], ensure_ascii=False))' "$prompt")" > "$run/../../eval_metadata.json"
  if [ "$cfg" = with_skill ]; then
    mkdir -p "$box/.claude/skills" && rsync -a --exclude evals "$SKILL_DIR/" "$box/.claude/skills/docling-parse/"
    prompt="$prompt$CRITIC"
  fi
  # fresh_install rows start from no docling at all: an empty venv path the skill must fill.
  [ "$(row "$id" fresh_install)" = true ] && envs+=(DOCLING_PARSE_VENV="$run/venv")
  t0=$(date +%s)
  ( cd "$box" && env ${envs[@]+"${envs[@]}"} timeout --kill-after=10 "${BEHAVIOR_TIMEOUT:-1800}" claude -p "$prompt" \
      --dangerously-skip-permissions --model "${BEHAVIOR_MODEL:-opus}" --max-turns 120 \
      --output-format stream-json --verbose --settings "$NO_STALE" < /dev/null > "$run/raw.jsonl" 2> "$run/stderr.log" ) || true
  python3 -c 'import json,sys; s=int(sys.argv[2]); json.dump({"total_duration_seconds": s, "duration_ms": s*1000}, open(sys.argv[1],"w"))' \
    "$run/timing.json" "$(( $(date +%s) - t0 ))"
  python3 "$EVAL_DIR/grade.py" "$run" "$FX/truth.json" "$(row "$id" files)" "$cfg" "$(row "$id" fresh_install)"
}

for id in $IDS; do for cfg in $CONFIGS; do one "$id" "$cfg" & done; done
wait
echo "done: $ITER"
