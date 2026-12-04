#!/usr/bin/env bash
#
# Render regression for the video-studio set: is the video a skill change produces better than the one before it,
# judged on rendered frames? Plan text cannot answer this: a change that won every storyboard grader once rendered worse.
#
# 1. Make the comparison video with each version of the skill, in a scratch project, from the same request:
#      claude -p "$(cat plugins/toolkit/skills/video-studio/evals/render-prompt.md)"      (a full run: tens of minutes)
#    Keep the mp4 of the version before your change as <old.mp4>.
# 2. Compare:
#      bash plugins/toolkit/skills/video-studio/evals/render.sh <videos/slug of the new run> <new.mp4> <old.mp4> [--yes]
#    It measures both files with look.py, prints the gates side by side, builds contact sheets of both under
#    <videos/slug>/review/film/ and plans one judge call that says better | same | worse. --yes makes the call.
#    Then open the two sets of sheets yourself: the judge's word is a second opinion, not the verdict.
#
# Any two mp4s work, so the same command compares a re-render of one video with its earlier delivery.
set -euo pipefail

[ $# -ge 3 ] || { sed -n '2,16p' "$0"; exit 2; }
V="$(cd "$1" && pwd)"; NEW="$2"; OLD="$3"; shift 3
J="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../video-studio-judge/scripts" && pwd)"

python3 "$J/look.py" "$OLD" --out "$V/review/baseline" > "$V/review/baseline.log" 2>&1 || true
python3 "$J/look.py" "$NEW" --out "$V/review" --storyboard "$V/storyboard.json" > "$V/review/look.log" 2>&1 || true
python3 - "$V/review/baseline/gates.json" "$V/review/gates.json" <<'PY'
import json, sys
old, new = (json.load(open(p)) for p in sys.argv[1:3])
print("%-4s %-26s %-6s %-6s %s" % ("gate", "", "old", "new", "new detail"))
og = {g["id"]: g for g in old["gates"]}
for g in new["gates"]:
    print("%-4s %-26s %-6s %-6s %s" % (g["id"], g["name"], og.get(g["id"], {}).get("status", "-"), g["status"], g["detail"][:110]))
for k, label in (("motion_mean_content_diff", "motion"), ("end_hold", "end hold s")):
    print("%-31s %-6s %-6s" % (label, old.get(k), new.get(k)))
lo, ln = old.get("loudness") or {}, new.get("loudness") or {}
print("%-31s %-6s %-6s" % ("LUFS", lo.get("integrated_lufs"), ln.get("integrated_lufs")))
PY
python3 "$J/judge.py" "$V" --video "$NEW" --film-only --baseline "$OLD" --max-rounds 99 "$@"
echo "sheets: $V/review/film/"
