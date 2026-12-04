#!/usr/bin/env bash
#
# Routing eval for docling-parse: does each trigger-eval.json query invoke the skill, and do the
# near-misses (pdf/docx/pptx/xlsx edits, summaries, docling debugging) leave it alone?
#
# skill-creator's run_eval.py scores 0 in this workspace (see plugins/mobile/evals/route.sh), so each
# query runs `claude -p` in a throwaway repo holding the fixtures and the real skill. The user-level
# competitors (anthropic-skills pdf, docx, pptx, xlsx, gstack) load as they do for the user; this
# repo's marketplace plugins are switched off so a stale cached toolkit copy cannot compete.
# Verdict scans the whole stream: a positive passes if the skill is invoked at all, a negative if
# it never is. A run that times out with no Skill call is excluded as TIMEOUT, not scored.
#
# Usage:  bash evals/route.sh <work dir> [--only "0 3"] [--runs N]
# Env:    ROUTE_MODEL (opus), ROUTE_TURNS (6), ROUTE_TIMEOUT (300), ROUTE_JOBS (3)

set -euo pipefail
EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"
REPO="$(cd "$SKILL_DIR/../../../.." && pwd)"
WORK="${1:?usage: route.sh <work dir> [--only ids] [--runs N]}"; shift
ONLY=""; RUNS=1
while [ $# -gt 0 ]; do
  case "$1" in
    --only) ONLY="$2"; shift ;;
    --runs) RUNS="$2"; shift ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
  shift
done
mkdir -p "$WORK" && WORK="$(cd "$WORK" && pwd -P)"
case "$WORK/" in "$(cd "$REPO" && pwd -P)/"*) echo "refusing a work dir inside the repo" >&2; exit 2 ;; esac
EVAL="$EVAL_DIR/trigger-eval.json"
N="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["evals"]))' "$EVAL")"
[ -n "$ONLY" ] || ONLY="$(seq 0 $((N - 1)) | tr '\n' ' ')"

TPL="$WORK/tpl"
if [ ! -d "$TPL" ]; then
  bash "$EVAL_DIR/fixtures/build.sh" "$WORK/fx-src" >/dev/null
  mkdir -p "$TPL/fx" "$TPL/.claude/skills"
  cp "$WORK/fx-src"/{report.pdf,scan.png,meter.jpg,deck.pptx,memo.docx} "$TPL/fx/"
  rsync -a --exclude evals "$SKILL_DIR/" "$TPL/.claude/skills/docling-parse/"
  ( cd "$TPL" && git init -q && git add -A && git -c user.email=e@x -c user.name=eval commit -qm init )
fi
NO_STALE="$(python3 -c 'import json,sys; m=json.load(open(sys.argv[1])); print(json.dumps({"enabledPlugins": {p["name"]+"@"+m["name"]: False for p in m["plugins"]}}))' "$REPO/.claude-plugin/marketplace.json")"
mkdir -p "$WORK/raw" "$WORK/rows"

one() {   # one <row> <run>
  local i="$1" k="$2" q want box raw rc=0
  q="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["evals"][int(sys.argv[2])]["query"])' "$EVAL" "$i")"
  want="$(python3 -c 'import json,sys; print(str(json.load(open(sys.argv[1]))["evals"][int(sys.argv[2])]["should_trigger"]).lower())' "$EVAL" "$i")"
  box="$WORK/box-$i-$k"; raw="$WORK/raw/$i-$k.jsonl"
  rm -rf "$box"; cp -R "$TPL" "$box"
  ( cd "$box" && timeout --kill-after=10 "${ROUTE_TIMEOUT:-300}" claude -p "$q" --output-format stream-json --verbose \
      --max-turns "${ROUTE_TURNS:-6}" --model "${ROUTE_MODEL:-opus}" --settings "$NO_STALE" \
      --dangerously-skip-permissions < /dev/null > "$raw" 2>/dev/null ) || rc=$?
  python3 - "$raw" "$want" "$rc" "$i" "$k" "$q" > "$WORK/rows/$i-$k.tsv" <<'PY'
import json, sys
raw, want, rc, i, k, q = sys.argv[1:]
skills, seen = [], None
for line in open(raw, encoding="utf-8", errors="replace"):
    try: ev = json.loads(line)
    except ValueError: continue
    if ev.get("type") == "system" and ev.get("subtype") == "init":
        seen = any(str(s).split(":")[-1] == "docling-parse" for s in ev.get("skills", []))
    for c in (ev.get("message") or {}).get("content", []) if ev.get("type") == "assistant" else []:
        if c.get("type") == "tool_use" and c.get("name") == "Skill":
            skills.append(str((c.get("input") or {}).get("skill", "")))
hit = any(s.split(":")[-1] == "docling-parse" for s in skills)
if seen is False: verdict = "HARNESS"
elif not skills and rc in ("124", "137"): verdict = "TIMEOUT"
else: verdict = "PASS" if hit == (want == "true") else "FAIL"
print("\t".join([i, k, verdict, want, ",".join(skills) or "-", q]))
PY
  cut -f1-5 "$WORK/rows/$i-$k.tsv"
}

export -f one; export WORK TPL EVAL NO_STALE
for i in $ONLY; do for k in $(seq 1 "$RUNS"); do echo "$i $k"; done; done \
  | xargs -P "${ROUTE_JOBS:-3}" -n 2 bash -c 'one "$0" "$1"'
cat "$WORK"/rows/*.tsv | sort -n > "$WORK/summary.tsv"
python3 - "$WORK/summary.tsv" <<'PY'
import sys
rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[1]) if l.strip()]
scored = [r for r in rows if r[2] in ("PASS", "FAIL")]
pos = [r for r in scored if r[3] == "true"]; neg = [r for r in scored if r[3] == "false"]
ok = lambda rs: sum(r[2] == "PASS" for r in rs)
print(f"positives {ok(pos)}/{len(pos)}  negatives {ok(neg)}/{len(neg)}  excluded {len(rows) - len(scored)}")
for r in rows:
    if r[2] != "PASS": print("  ", r[2], f"#{r[0]}", "want=" + r[3], "got=" + r[4], r[5][:70])
PY
