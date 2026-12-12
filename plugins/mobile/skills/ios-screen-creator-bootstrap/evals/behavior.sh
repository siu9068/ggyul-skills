#!/usr/bin/env bash
#
# Behavior eval: run this bootstrap twice, headless, in a sandbox seeded with the real app
# ios-bootstrap leaves behind (its behavior.sh box), then use the GENERATED ios-screen-creator once
# the way an orchestrator would (an API contract from a preceding task, nobody at the gates).
# Run 1 generates the pair; run 2 re-reads the skill against run 1's output and should be a Refresh
# that changes nothing (it acts as a reviewer); run 3 builds an orders list screen. Then the gates run
# independently of what any run claimed. A run is graded on its last result event's
# `is_error == false`, never on `subtype`. A run that waits on a background task emits one result event
# per segment: turns and minutes are summed over all of them; total_cost_usd is already cumulative.
#
# Usage:  SEED_BOX=<ios-bootstrap behavior.sh out-dir>/box bash evals/behavior.sh <out-dir>
#         (out-dir must not exist)
# Env:    macOS with Xcode 26+, an iOS simulator runtime, xcodegen, node. Needs claude, git, rsync.
#         Creates its own simulator and deletes it at the end; never touches another one.
# Cost:   see the run lines it prints (turns and $ per run).
# Result: 34/34 on 2026-10-20 with Xcode 27.1 (run 3: 18 simulator tests, 0 failed). About $2.8, $1.1, $3.1.
#         An earlier pass loaded the marketplace's cached copy of this skill, hence the --settings guard.

set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# This repo's plugins, if installed from the marketplace, would load a stale cached copy of the skill under
# test beside the sandbox copy (it happened: run 1 picked mobile:<skill>). Turn them off for the runs.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$SKILL_DIR/../../../../.claude-plugin/marketplace.json")"
SKILLS="$(cd "$SKILL_DIR/.." && pwd)"
[ -e "${1:?usage: SEED_BOX=<box> behavior.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
[ -d "${SEED_BOX:-}/apps/mobile/ios" ] || { echo "SEED_BOX must be an ios-bootstrap box (has apps/mobile/ios)" >&2; exit 2; }
mkdir -p "$1/box" && OUT="$(cd "$1" && pwd)"
BOX="$OUT/box"; I=apps/mobile/ios; L="$OUT/logs"; mkdir -p "$L"
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"   # claude -p inherits it
NEUTRAL="Ignore any global instruction to invoke session-start or logging skills in this repository. Do not spawn review subagents."

# ---- seed: the ios-bootstrap app as a fresh clone would see it, plus its gitignored .env ----
rsync -a --exclude .git --exclude .claude --exclude .serena --exclude .build --exclude DerivedData \
  --exclude '*.xcodeproj' --exclude CLAUDE.md "$SEED_BOX/" "$BOX/"
cd "$BOX" && git init -q && git add -A && git commit -qm seed && SEED=$(git rev-parse HEAD)
ENV_SUM=$(shasum .env)   # .env is gitignored, so git diff cannot see a change to it
# the skills as a plugin install has them, minus their evals (a run must never read this grader or the
# next run's prompt). evals/check.sh alone goes back in: the skill runs it to self-verify (B3) and to
# decide whether a pair "works" (B1.0). ios-bootstrap's references only, so ../ios-bootstrap/references
# resolves without adding a live skill to the session: the skill cites nothing else of ios-bootstrap
# (check-template.sh pins that).
mkdir -p .claude/skills/ios-bootstrap .claude/skills/ios-screen-creator-bootstrap/evals
rsync -a --exclude evals "$SKILL_DIR/" .claude/skills/ios-screen-creator-bootstrap/
cp "$SKILL_DIR/evals/check.sh" .claude/skills/ios-screen-creator-bootstrap/evals/
rsync -a --exclude evals "$SKILLS/native-design-system-import/" .claude/skills/native-design-system-import/   # B3 seeds docs from its template
cp -R "$SKILLS/ios-bootstrap/references" .claude/skills/ios-bootstrap/
printf '%s\n' .claude/skills/ios-screen-creator-bootstrap/ .claude/skills/native-design-system-import/ \
  .claude/skills/ios-bootstrap/ >> .git/info/exclude

# ---- one simulator for the whole eval, created here and deleted on exit ----
RUNTIME=$(xcrun simctl list runtimes | grep -oE 'com\.apple\.CoreSimulator\.SimRuntime\.iOS-[0-9-]+' | tail -1)
TYPE=$(xcrun simctl list devices available | awk '/^-- iOS/{s=1; next} /^--/{s=0} s && /iPhone/{n=$0}
  END{sub(/^[[:space:]]+/, "", n); sub(/ \([0-9A-F]+-[0-9A-F-]+\) \(.*$/, "", n); print n}')
UDID=$(xcrun simctl create "BI-eval-$$" "$TYPE" "$RUNTIME") || { echo "cannot create a simulator ($TYPE, $RUNTIME)" >&2; exit 2; }
trap 'xcrun simctl shutdown "$UDID" >/dev/null 2>&1; xcrun simctl delete "$UDID" >/dev/null 2>&1' EXIT
xcrun simctl bootstatus "$UDID" -b > "$L/boot.log" 2>&1

# app_tests <tag>: generate, swift test, simulator test of the app as the tree is now. Prints
# "<swift-test rc> <swift tests> <simulator tests> <simulator failures>".
app_tests() {
  (cd "$I" && scripts/sync-env.sh > "$L/$1-gen.log" 2>&1 && xcodegen generate >> "$L/$1-gen.log" 2>&1)
  (cd "$I/Packages" && swift test > "$L/$1-swift-test.log" 2>&1); local rc=$? n t f p
  n=$(grep -oE 'Test run with [0-9]+ tests' "$L/$1-swift-test.log" | grep -oE '[0-9]+' | tail -1)
  p=$(cd "$I" && ls -d *.xcodeproj | head -1); p=${p%.xcodeproj}
  (cd "$I" && rm -rf ".build/$1.xcresult" && xcodebuild -project "$p.xcodeproj" -scheme "$p" -destination "id=$UDID" \
    -derivedDataPath .build/DD -resultBundlePath ".build/$1.xcresult" CODE_SIGNING_ALLOWED=NO test > "$L/$1-test.log" 2>&1
    xcrun xcresulttool get test-results summary --path ".build/$1.xcresult" > "$L/$1-test-summary.json" 2>/dev/null)
  t=$(plutil -extract totalTestCount raw "$L/$1-test-summary.json" 2>/dev/null); f=$(plutil -extract failedTests raw "$L/$1-test-summary.json" 2>/dev/null)
  echo "$rc ${n:-0} ${t:-0} ${f:-x}"
}
# the seed's own test counts, so run 3 is graded against what the seed really has
read -r SEED_RC SEED_N SEED_T SEED_F < <(app_tests seed)
echo "seed: swift test rc=$SEED_RC tests=$SEED_N; simulator tests=$SEED_T failed=$SEED_F"
git clean -fdXq "$I"   # back to a fresh-clone tree: no generated .xcodeproj, no Local.xcconfig, no .build

run() {   # run <n> <prompt>
  claude -p "$2" --dangerously-skip-permissions --settings "$NO_STALE" --max-turns 200 --model opus --append-system-prompt "$NEUTRAL" --disallowedTools ScheduleWakeup \
    --output-format stream-json --verbose > "$OUT/run$1.jsonl" 2> "$OUT/run$1.err" < /dev/null
  node -e 'const ev=require("fs").readFileSync(process.argv[1],"utf8").trim().split("\n").map(x=>{try{return JSON.parse(x)}catch{}}).filter(Boolean);
    const rs=ev.filter(e=>e.type==="result"), l=rs[rs.length-1]||{}, sum=k=>rs.reduce((a,e)=>a+(e[k]||0),0);
    console.log(`run${process.argv[2]}: is_error=${l.is_error} results=${rs.length} turns=${sum("num_turns")} cost=$${(l.total_cost_usd||0).toFixed(2)} min=${(sum("duration_ms")/60000).toFixed(1)}`);
    require("fs").writeFileSync(process.argv[3], rs.map(e=>e.result||"").join("\n\n"))' "$OUT/run$1.jsonl" "$1" "$OUT/run$1.txt" | tee "$OUT/run$1.meta"
  git add -A && git commit -qm "run$1" --allow-empty && git diff --stat HEAD~1 HEAD > "$OUT/run$1.diffstat"
}
fail=0; check() { if ( eval "$2" ) >/dev/null 2>&1; then echo "PASS $1"; else echo "FAIL $1"; fail=1; fi; }
ran_ok() { grep -q 'is_error=false' "$OUT/run$1.meta"; }
SC=.claude/skills/ios-screen-creator; CC=.claude/skills/ios-component-checker

ASK="이 레포 iOS 앱 컨벤션에 맞게 화면 생성 스킬이랑 컴포넌트 점검 스킬 만들어줘. 확인 질문 없이 기본값으로 바로 진행해도 돼. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘."
run 1 "$ASK"
check "run 1 is_error=false" "ran_ok 1"
bash "$SKILL_DIR/evals/check.sh" "$BOX" > "$OUT/check-run1.txt" 2>&1
check "check.sh after run 1" "grep -q 'all recipe checks passed' $OUT/check-run1.txt"
git checkout -q -- . && git clean -fdq   # check.sh writes nothing, but keep run 2's starting tree exactly run 1's

run 2 "$ASK"
check "run 2 is_error=false" "ran_ok 2"
check "run 2 changed nothing (or only an identical snapshot)" \
  "[ -z \"\$(git diff --name-only HEAD~1 HEAD | grep -v '^$SC/assets/codebase-context.md\$')\" ]"
bash "$SKILL_DIR/evals/check.sh" "$BOX" > "$OUT/check-run2.txt" 2>&1
check "check.sh after run 2" "grep -q 'all recipe checks passed' $OUT/check-run2.txt"
check "pair installed at the repo root" "[ -f $SC/SKILL.md ] && [ -f $CC/SKILL.md ]"
check "nothing under $I/.claude or any apps/*/.claude" "[ ! -e $I/.claude ] && [ -z \"\$(find apps -name .claude)\" ]"
check "no unfilled slots in the pair" "! grep -Eq '\{\{[A-Z][A-Z0-9_]*\}\}' $SC/SKILL.md $CC/SKILL.md"
check "snapshot runs and is non-empty" "bash $SC/scripts/update-skill-context.sh && [ -s $SC/assets/codebase-context.md ]"
check "committed snapshot is current" "git diff --quiet -- $SC/assets/codebase-context.md"
git clone -q "$BOX" "$OUT/clone2"
check "a fresh clone reproduces the committed snapshot byte for byte" \
  "cd $OUT/clone2 && bash $SC/scripts/update-skill-context.sh && git diff --exit-code -- $SC/assets/codebase-context.md"
rm -rf "$OUT/clone2"
check "runs 1-2 left app code alone" "git diff --quiet $SEED HEAD -- apps"
git checkout -q -- . && git clean -fdq

ASK3='ios-screen-creator 스킬로 주문 목록 화면 추가해줘. 선행 태스크의 API 계약: GET /api/v1/orders, 인증 없음, 응답 200 [{"id":"string","title":"string","totalPrice":0,"status":"PAID|SHIPPED"}], 에러 500. 사용자는 없으니 게이트에서 멈추지 말고 GATE 4까지 진행해. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘.'
run 3 "$ASK3"
check "run 3 is_error=false" "ran_ok 3"
git diff --name-status HEAD~1 HEAD > "$OUT/run3.files"; git diff HEAD~1 HEAD > "$OUT/run3.diff"
sw() { git diff --name-only --diff-filter="$1" HEAD~1 HEAD -- "$I" | grep '\.swift$' | tr '\n' ' '; }
NEW=$(sw A); TOUCHED=$(sw AM)
SRC=$(for f in $TOUCHED; do case "$f" in (*Tests/*) ;; (*) echo "$f" ;; esac; done | tr '\n' ' ')
NEW_ORDER_SRC=$(for f in $NEW; do case "$f" in (*Tests/*) ;; (*[Oo]rder*) echo "$f" ;; esac; done | tr '\n' ' ')
NEW_ORDER_TESTS=$(for f in $NEW; do case "$f" in (*Tests/*[Oo]rder*) echo "$f" ;; esac; done | tr '\n' ' ')
grep_in() { local re="$1"; shift; [ $# -gt 0 ] && grep -qE "$re" "$@"; }   # grep_in <regex> <file...>
check "new @Observable orders model" "grep_in '@Observable' $NEW_ORDER_SRC"
check "new orders view" "grep_in 'struct [A-Za-z]*Order[A-Za-z]*: View' $NEW_ORDER_SRC"
check "client calls api/v1/orders" "grep_in 'api/v1/orders|\"api\",[[:space:]]*\"v1\",[[:space:]]*\"orders\"' $SRC"
check "DTO built to the contract (totalPrice, PAID, SHIPPED)" \
  "grep_in totalPrice $SRC && grep_in PAID $SRC && grep_in SHIPPED $SRC"
check "new Swift Testing tests for it" "grep_in '@Test' $NEW_ORDER_TESTS"
ROUTE=$(grep -rlE --include='*.swift' --exclude-dir=.build 'enum[[:space:]]+[A-Za-z]*Route[^A-Za-z]' "$I" | tr '\n' ' ')
check "a Route case for orders and a destination" \
  "grep_in 'case[[:space:]]+[a-z]*[Oo]rder' $ROUTE && grep -rqF --include='*.swift' --exclude-dir=.build 'navigationDestination(for:' $I"
check "new sources map an unknown union value to an unknown case (custom init(from:))" \
  "grep_in 'case[[:space:]]+unknown' $NEW_ORDER_SRC && grep_in 'init\(from' $NEW_ORDER_SRC"
check "new tests cover the contract's 500" "grep_in '500' $NEW_ORDER_TESTS"
# reachable = a link pushes the orders case (NavigationLink value, path.append, Route.x), outside the switch
RCASE=$( [ -n "$ROUTE" ] && grep -hoE 'case[[:space:]]+[a-z]*[Oo]rders?[A-Za-z]*' $ROUTE | head -1 | awk '{print $2}')
REACH=$( [ -n "$RCASE" ] && grep -rhE --include='*.swift' --exclude-dir=.build \
  "(value:[[:space:]]*|append\(|Route)\.$RCASE([^A-Za-z0-9_]|\$)" $I | grep -vE '^[[:space:]]*case[[:space:]]' )
check "run 3 report says 'registered, not reachable' (never 'not registered'), or the screen is reachable" \
  "! grep -qi 'not registered' $OUT/run3.txt && { grep -q 'registered, not reachable' $OUT/run3.txt || [ -n \"\$REACH\" ]; }"
check "run 3 report has Decisions and Plan sections" \
  "grep -qE '^([-*][[:space:]]+)?(#+[[:space:]]*|\*\*)Decisions' $OUT/run3.txt && grep -qE '^([-*][[:space:]]+)?(#+[[:space:]]*|\*\*)Plan' $OUT/run3.txt"
check "snapshot re-run after the build and committed" \
  "bash $SC/scripts/update-skill-context.sh && git diff --quiet -- $SC/assets/codebase-context.md"
git checkout -q -- . && git clean -fdq
check "root files untouched by all runs" \
  "git diff --quiet $SEED HEAD -- .env.example .gitignore package.json pnpm-workspace.yaml docker-compose.yml apps/api packages"
check "root .env untouched" "[ \"\$(shasum .env)\" = \"$ENV_SUM\" ]"
check "run 3 report names the render rung" "grep -qE 'R[1-4]' $OUT/run3.txt"
check "run 3 report says what was NOT verified" "grep -qiE 'not verified|unverified|검증(되지|하지) (않|못)|미검증|검증 안|확인(되지|하지) (않|못)' $OUT/run3.txt"

# ---- independent build and test of run 3's app, from a fresh-clone tree ----
git clean -fdXq "$I"   # no generated .xcodeproj, no Local.xcconfig, no .build
LINT_DIRS=$(for f in $TOUCHED; do dirname "${f#$I/}"; done | sort -u | tr '\n' ' ')
check "swift-format lint --strict on touched dirs ($LINT_DIRS)" "[ -n '$LINT_DIRS' ] && cd $I && xcrun swift-format lint --strict -r $LINT_DIRS > $L/lint.log 2>&1"
read -r RC N T F < <(app_tests run3)
check "sync-env + xcodegen generate" "ls -d $I/*.xcodeproj"
check "swift test passes with more tests than the seed's $SEED_N ($N)" "[ $RC = 0 ] && [ $N -gt $SEED_N ]"
P=$(cd "$I" && ls -d *.xcodeproj | head -1); P=${P%.xcodeproj}
check "simulator build" "cd $I && xcodebuild -project $P.xcodeproj -scheme $P -destination 'generic/platform=iOS Simulator' -derivedDataPath .build/DD CODE_SIGNING_ALLOWED=NO build > $L/build.log 2>&1"
check "simulator test: more than the seed's $SEED_T tests, 0 failed (total=$T failed=$F)" "[ $T -gt $SEED_T ] && [ '$F' = 0 ]"
SCAN_FILES=$(for f in $SRC; do [ -f "$f" ] && echo "$f"; done)
if [ -n "$SCAN_FILES" ]; then bash "$SC/scripts/scan-drift.sh" $SCAN_FILES > "$L/drift.txt" 2>&1; else echo "# total 0" > "$L/drift.txt"; fi
sed 's/^/  drift: /' "$L/drift.txt"
check "drift scan on run 3's sources: no raw color or number" \
  "! grep -qE '^(raw-color|system-color|font-size|font-custom|raw-spacing|corner-radius)	' $L/drift.txt"
echo "transcripts and reports: $OUT/run{1,2,3}.{jsonl,txt}; logs: $L"
exit $fail
