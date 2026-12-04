#!/usr/bin/env bash
#
# Routing eval for the video-studio set: does each query fire the expected skill first?
#
# Method from plugins/mobile/evals/route.sh (skill-creator's run_eval.py scores 0 in this workspace):
# each row runs `claude -p` in a throwaway git repo with the REAL set and the in-repo competitors copied
# into <box>/.claude/skills, this marketplace's cached plugins disabled, and user-level skills
# (hyperframes plugin, remotion-*, manim-*, gstack) left on as real competitors.
# Verdict = first Skill call that is not a session-start skill. expect=<skill> passes when that skill
# fired; expect=OTHER passes when no skill of the set fired. Timeouts are excluded, not failures.
#
# Usage:  bash plugins/toolkit/skills/video-studio/evals/route.sh [--work DIR] [--only "3 9"] [--jobs N]
# Env:    ROUTE_TIMEOUT (300), ROUTE_TURNS (6), ROUTE_MODEL (opus)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../../.." && pwd)"
SKILLS="$REPO/plugins/toolkit/skills"
EVAL="$HERE/trigger-eval.json"

if [ "${1:-}" = "--worker" ]; then
  i="$2"
  field() { node -e 'const r=require(process.argv[1]).evals[+process.argv[2]]; console.log(String(r[process.argv[3]]))' "$EVAL" "$i" "$1"; }
  q="$(field query)"; want="$(field expect)"; box="$(field sandbox)"
  run="$WORK/runs/$i"; raw="$WORK/raw/$i.jsonl"
  rm -rf "$run"; cp -R "$WORK/tpl/$box" "$run"
  t0=$(date +%s); rc=0
  ( cd "$run" && timeout --kill-after=10 "${ROUTE_TIMEOUT:-300}" claude -p "$q" --output-format stream-json \
      --verbose --max-turns "${ROUTE_TURNS:-6}" --model "${ROUTE_MODEL:-opus}" --settings "$NO_STALE" \
      --disallowedTools ScheduleWakeup < /dev/null > "$raw" 2>"$raw.err" ) || rc=$?
  secs=$(( $(date +%s) - t0 ))
  IFS=$'\t' read -r got cost calls < <(node "$WORK/verdict.js" "$raw")
  bare="${got#*:}"
  inset=$(node -e 'const s=require(process.argv[1]).set; console.log(s.includes(process.argv[2]) ? 1 : 0)' "$EVAL" "$bare")
  if [ "$got" = NONE ] && { [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; }; then r=TIMEOUT
  elif [ "$want" = OTHER ]; then [ "$inset" = 0 ] && r=PASS || r=FAIL
  else [ "$bare" = "$want" ] && r=PASS || r=FAIL
  fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$i" "$r" "$want" "$got" "$cost" "$secs" "$q" > "$WORK/rows/$i.tsv"
  printf '%s\t%s\n' "$i" "$calls" > "$WORK/rows/$i.calls"
  rm -rf "$run"
  echo "$r #$i want=$want got=$got (${secs}s)"
  exit 0
fi

WORK=""; ONLY=""; JOBS=3
while [ $# -gt 0 ]; do
  case "$1" in
    --work) WORK="$2"; shift ;;
    --only) ONLY="$2"; shift ;;
    --jobs) JOBS="$2"; shift ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
  shift
done
for c in claude node ffmpeg timeout git; do command -v "$c" >/dev/null || { echo "$c not on PATH" >&2; exit 2; }; done
[ "$JOBS" -gt 3 ] && JOBS=3
[ -n "$WORK" ] || WORK="$(mktemp -d)"
mkdir -p "$WORK" && WORK="$(cd "$WORK" && pwd -P)"
case "$WORK/" in "$(cd "$REPO" && pwd -P)/"*) echo "refusing a work dir inside the repo" >&2; exit 2 ;; esac
rm -rf "$WORK/tpl" "$WORK/rows"; mkdir -p "$WORK/tpl" "$WORK/runs" "$WORK/raw" "$WORK/rows"
N="$(node -e 'console.log(require(process.argv[1]).evals.length)' "$EVAL")"
[ -n "$ONLY" ] || ONLY="$(seq 0 $((N - 1)) | tr '\n' ' ')"

NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$REPO/.claude-plugin/marketplace.json")"

cat > "$WORK/verdict.js" <<'JS'
const fs = require("fs");
const skip = /^(using-superpowers|ponytail|task-observer)$/;
const bare = s => s.replace(/^[^:]*:/, "");
let verdict = "NONE", cost = "-", calls = [];
for (const line of fs.readFileSync(process.argv[2], "utf8").split("\n")) {
  let ev; try { ev = JSON.parse(line); } catch { continue; }
  if (ev.type === "result" && ev.total_cost_usd != null) cost = ev.total_cost_usd.toFixed(4);
  if (ev.type !== "assistant") continue;
  for (const c of ev.message?.content ?? []) {
    if (c.type !== "tool_use" || c.name !== "Skill") continue;
    const s = String(c.input?.skill ?? "");
    calls.push(s);
    if (verdict === "NONE" && !skip.test(bare(s))) verdict = s;
  }
}
console.log([verdict, cost, calls.join(",") || "-"].join("\t"));
JS

# ---- sandbox templates
copy_skills() {
  mkdir -p "$1/.claude/skills"
  for s in $(node -e 'const e=require(process.argv[1]); console.log([...e.set, ...e.competitors].join(" "))' "$EVAL"); do
    cp -R "$SKILLS/$s" "$1/.claude/skills/$s"; rm -rf "$1/.claude/skills/$s/evals"
  done
}
E="$WORK/tpl/empty"; mkdir -p "$E"; copy_skills "$E"; git -C "$E" init -q
W="$WORK/tpl/web-app"; mkdir -p "$W/recordings" "$W/videos/launch/narration"; copy_skills "$W"
cat > "$W/package.json" <<'EOF'
{"name": "todo-lite", "private": true, "scripts": {"dev": "npx -y serve -l 5173 ."}}
EOF
cat > "$W/README.md" <<'EOF'
# todo-lite

A one-page todo app: add a task, see it in the list. `npm run dev` serves it on http://localhost:5173.
EOF
cat > "$W/index.html" <<'EOF'
<!doctype html><meta charset=utf-8><title>todo-lite</title>
<h1>할 일 목록</h1><input id=t placeholder="할 일 입력"> <button id=add>추가</button><ul id=list></ul>
<script>add.onclick=()=>{const li=document.createElement('li');li.textContent=t.value;list.append(li);t.value=''}</script>
EOF
ffmpeg -loglevel error -y -f lavfi -i testsrc2=s=1280x720:r=30:d=2 -pix_fmt yuv420p "$W/recordings/todo.mp4"
cat > "$W/videos/launch/script.md" <<'EOF'
| Visual | Narration |
|---|---|
| Logo reveal | 할 일을 잊지 마세요. |
| Adding a task | 입력하고 추가를 누르면 끝입니다. |
| End card | todo-lite, 지금 시작하세요. |
EOF
cat > "$W/videos/launch/narration/beats.json" <<'EOF'
{"beats": [{"id": "b01", "text": "할 일을 잊지 마세요."}, {"id": "b02", "text": "입력하고 추가를 누르면 끝입니다."}, {"id": "b03", "text": "todo-lite, 오늘부터 시작하세요."}]}
EOF
git -C "$W" init -q && git -C "$W" add -A && git -C "$W" -c user.email=e@e -c user.name=e commit -qm seed

export WORK EVAL NO_STALE
echo "work: $WORK"
printf '%s\n' $ONLY | xargs -P "$JOBS" -I{} bash "$0" --worker {}

echo; echo "idx	result	expect	got	cost	secs	query"
cat $(printf "$WORK/rows/%s.tsv " $ONLY) 2>/dev/null | sort -n
pass=$(cat "$WORK"/rows/*.tsv | awk -F'\t' '$2=="PASS"' | wc -l | tr -d ' ')
to=$(cat "$WORK"/rows/*.tsv | awk -F'\t' '$2=="TIMEOUT"' | wc -l | tr -d ' ')
tot=$(cat "$WORK"/rows/*.tsv | wc -l | tr -d ' ')
echo "PASS $pass / $((tot - to)) scored, $to timeout"
