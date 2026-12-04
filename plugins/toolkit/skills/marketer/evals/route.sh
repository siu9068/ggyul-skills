#!/usr/bin/env bash
#
# Routing eval for the marketer set: does each query fire the expected skill first?
#
# Method from plugins/mobile/evals/route.sh (skill-creator's run_eval.py scores 0 in this workspace):
# each row runs `claude -p` in a throwaway git repo with the REAL set and the in-repo competitors copied
# into <box>/.claude/skills, this marketplace's cached plugins disabled, and user-level skills
# (humanizer and others) left on as real competitors.
# Verdict = first Skill call that is not a session-start skill. expect=<skill> passes when that skill
# fired; expect=OTHER passes when no skill of the set fired. Timeouts are excluded, not failures.
#
# Usage:  bash plugins/toolkit/skills/marketer/evals/route.sh [--work DIR] [--only "3 9"] [--jobs N]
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
for c in claude node timeout git; do command -v "$c" >/dev/null || { echo "$c not on PATH" >&2; exit 2; }; done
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
P="$WORK/tpl/product-app"; mkdir -p "$P/videos/excel-merge" "$P/marketing" "$P/docs"; copy_skills "$P"
cat > "$P/README.md" <<'EOF2'
# 엑셀메이트

여러 엑셀 파일을 버튼 한 번에 한 시트로 합치는 맥 앱. 폴더를 고르면 같은 머리줄끼리 합치고, 머리줄이 다른 칸은 빨간색으로 표시한다.
EOF2
cat > "$P/docs/guide.md" <<'EOF2'
# 사용 가이드

본 가이드는 엑셀메이트의 혁신적인 기능들을 원활하게 활용하는 방법에 대해 알아보겠습니다.
EOF2
cat > "$P/videos/excel-merge/brief.md" <<'EOF2'
## Mode
promo
## Purpose
엑셀 30개를 버튼 한 번에 합치는 기능 소개
## Audience
월요일마다 주간 보고서를 만드는 직장인
## Length (seconds)
30
## Formats
9:16
## Call to action
링크는 설명에 있어요
EOF2
cat > "$P/videos/excel-merge/script.md" <<'EOF2'
| Visual | Narration |
|---|---|
| 파일 30개 폴더 | 월요일마다 엑셀 30개를 붙여 넣고 계셨죠. |
| 폴더 선택 | 이제 폴더만 고르면 됩니다. |
| 합쳐진 시트 | 머리줄이 다른 칸은 빨간색으로 남아요. |
| 설정 화면 | 저장 위치와 시트 이름도 바꿀 수 있어요. |
| 끝 화면 | 엑셀메이트, 링크는 설명에 있어요. |
EOF2
cat > "$P/marketing/posts.json" <<'EOF2'
{"brief": {"product": "엑셀메이트", "is_ad": false, "affiliate": true},
 "posts": [{"id": "x-1", "channel": "x", "kind": "post", "body": "출시 기념 할인! 엑셀메이트로 엑셀 30개를 버튼 한 번에 합치세요. 지금 바로 다운로드 https://example.com/r?id=1", "replies": [], "hashtags": ["#엑셀", "#업무자동화"]}]}
EOF2
git -C "$P" init -q && git -C "$P" add -A && git -C "$P" -c user.email=e@e -c user.name=e commit -qm seed

export WORK EVAL NO_STALE
echo "work: $WORK"
printf '%s\n' $ONLY | xargs -P "$JOBS" -I{} bash "$0" --worker {}

echo; echo "idx	result	expect	got	cost	secs	query"
cat $(printf "$WORK/rows/%s.tsv " $ONLY) 2>/dev/null | sort -n
pass=$(cat "$WORK"/rows/*.tsv | awk -F'\t' '$2=="PASS"' | wc -l | tr -d ' ')
to=$(cat "$WORK"/rows/*.tsv | awk -F'\t' '$2=="TIMEOUT"' | wc -l | tr -d ' ')
tot=$(cat "$WORK"/rows/*.tsv | wc -l | tr -d ' ')
echo "PASS $pass / $((tot - to)) scored, $to timeout"
