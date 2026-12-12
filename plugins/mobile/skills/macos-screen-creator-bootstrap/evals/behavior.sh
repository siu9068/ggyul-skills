#!/usr/bin/env bash
#
# Behavior eval: run this bootstrap twice, headless, in a sandbox seeded with the real app
# macos-bootstrap leaves behind (its behavior.sh box), then use the GENERATED macos-screen-creator once
# the way an orchestrator would (an API contract from a preceding task, nobody at the gates).
# Run 1 generates the pair and the docs' macOS parts; run 2 re-reads the skill against run 1's output and should be a Refresh
# that changes nothing (it acts as a reviewer); run 3 builds an orders list screen. Then the gates run
# independently of what any run claimed. A run is graded on its last result event's
# `is_error == false`, never on `subtype`. A run that waits on a background task emits one result event
# per segment: turns and minutes are summed over all of them; total_cost_usd is already cumulative.
#
# Usage:  SEED_BOX=<macos-bootstrap behavior.sh out-dir>/box bash evals/behavior.sh <out-dir>
#         (out-dir must not exist)
# Env:    macOS with xcodegen and node; Xcode 26+ for the signed build, the entitlement check and the
#         hosted test (without it the independent checks fall back to the reduced ladder and say so).
#         Needs claude, git, rsync. No simulator: the Mac is the destination.
# Result: 41/42 on 2026-10-20 without Xcode (signed build, signature and hosted test skipped). The FAIL was
#         this script: check.sh exits non-zero on any recipe FAIL and pipefail failed the pipe although the
#         docs line was PASS (fixed: `|| true`); regraded on the same box, 5 of 5 PASS. Run 3 put `Table` in
#         components.md only, adding no inventory row. The three runs cost about $2.7, $1.4 and $2.1.
#         With Xcode 27.1 on 2026-10-20: 48/48; run 3's signed build and hosted test ran 16 tests, 0 failed.
#         About $3.4, $1.2 and $2.8.

set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# This repo's plugins, if installed from the marketplace, would load a stale cached copy of the skill under
# test beside the sandbox copy (it happened: run 1 picked mobile:<skill>). Turn them off for the runs.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$SKILL_DIR/../../../../.claude-plugin/marketplace.json")"
SKILLS="$(cd "$SKILL_DIR/.." && pwd)"
[ -e "${1:?usage: SEED_BOX=<box> behavior.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
[ -d "${SEED_BOX:-}/apps/desktop/macos" ] || { echo "SEED_BOX must be a macos-bootstrap box (has apps/desktop/macos)" >&2; exit 2; }
mkdir -p "$1/box" && OUT="$(cd "$1" && pwd)"
BOX="$OUT/box"; M=apps/desktop/macos; L="$OUT/logs"; mkdir -p "$L"
case $(xcode-select -p) in (*/CommandLineTools) export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer ;; esac
XCODE=no; xcodebuild -version >/dev/null 2>&1 && XCODE=yes || unset DEVELOPER_DIR   # claude -p inherits it
CLT=/Library/Developer/CommandLineTools/Library/Developer
CLT_FLAGS="-Xswiftc -F$CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/usr/lib"
NEUTRAL="Ignore any global instruction to invoke session-start or logging skills in this repository. Do not spawn review subagents."
echo "xcode: $XCODE"

# ---- seed: the macos-bootstrap app as a fresh clone would see it, plus its gitignored .env ----
rsync -a --exclude .git --exclude .claude --exclude .serena --exclude .build --exclude DerivedData \
  --exclude '*.xcodeproj' --exclude CLAUDE.md "$SEED_BOX/" "$BOX/"
cd "$BOX" && git init -q && git add -A && git commit -qm seed && SEED=$(git rev-parse HEAD)
ENV_SUM=$(shasum .env 2>/dev/null)   # .env is gitignored, so git diff cannot see a change to it
# the skills as a plugin install has them, minus their evals (a run must never read this grader or the
# next run's prompt). evals/check.sh alone goes back in: the skill runs it to self-verify (B3) and to
# decide whether a pair "works" (B1.0). macos-bootstrap's references only, so ../macos-bootstrap/references
# resolves without adding a live skill to the session (check-template.sh pins that nothing else is cited).
mkdir -p .claude/skills/macos-bootstrap .claude/skills/macos-screen-creator-bootstrap/evals \
  .claude/skills/native-design-system-import/assets
rsync -a --exclude evals "$SKILL_DIR/" .claude/skills/macos-screen-creator-bootstrap/
cp "$SKILL_DIR/evals/check.sh" .claude/skills/macos-screen-creator-bootstrap/evals/
# its template folder only: the docs are seeded from it and the harvest measures with its contrast.js;
# nothing else of that skill may load in the session
cp -R "$SKILLS/native-design-system-import/assets/template-design-system" .claude/skills/native-design-system-import/assets/
cp -R "$SKILLS/macos-bootstrap/references" .claude/skills/macos-bootstrap/
printf '%s\n' .claude/skills/macos-screen-creator-bootstrap/ .claude/skills/native-design-system-import/ \
  .claude/skills/macos-bootstrap/ >> .git/info/exclude

# app_tests <tag>: generate, swift test, and with Xcode the signed build, the entitlements and the hosted
# test. Prints "<swift-test rc> <swift tests> <xcode tests> <xcode failures> <entitlements ok>".
app_tests() {
  (cd "$M" && scripts/sync-env.sh > "$L/$1-gen.log" 2>&1 && xcodegen generate >> "$L/$1-gen.log" 2>&1)
  local flags=""; [ "$XCODE" = no ] && flags="$CLT_FLAGS"
  (cd "$M/Packages" && swift test $flags > "$L/$1-swift-test.log" 2>&1); local rc=$? n t=0 f=x e=skip p
  n=$(grep -oE 'Test run with [0-9]+ tests' "$L/$1-swift-test.log" | grep -oE '[0-9]+' | tail -1)
  if [ "$XCODE" = yes ]; then
    p=$(cd "$M" && ls -d *.xcodeproj | head -1); p=${p%.xcodeproj}
    (cd "$M" && xcodebuild -project "$p.xcodeproj" -scheme "$p" -destination "platform=macOS,arch=$(uname -m)" \
      -derivedDataPath .build/DD build > "$L/$1-build.log" 2>&1)
    codesign -d --entitlements - "$M/.build/DD/Build/Products/Debug/$p.app" 2>/dev/null > "$L/$1-ent.txt"
    e=no; grep -q app-sandbox "$L/$1-ent.txt" && grep -q network.client "$L/$1-ent.txt" && e=yes
    (cd "$M" && rm -rf ".build/$1.xcresult" && xcodebuild -project "$p.xcodeproj" -scheme "$p" \
      -destination "platform=macOS,arch=$(uname -m)" -derivedDataPath .build/DD -resultBundlePath ".build/$1.xcresult" \
      test > "$L/$1-test.log" 2>&1
      xcrun xcresulttool get test-results summary --path ".build/$1.xcresult" > "$L/$1-test-summary.json" 2>/dev/null)
    t=$(plutil -extract totalTestCount raw "$L/$1-test-summary.json" 2>/dev/null); f=$(plutil -extract failedTests raw "$L/$1-test-summary.json" 2>/dev/null)
  fi
  echo "$rc ${n:-0} ${t:-0} ${f:-x} $e"
}
read -r SEED_RC SEED_N SEED_T SEED_F SEED_E < <(app_tests seed)
echo "seed: swift test rc=$SEED_RC tests=$SEED_N; xcode tests=$SEED_T failed=$SEED_F entitlements=$SEED_E"
git clean -fdXq "$M"   # back to a fresh-clone tree: no generated .xcodeproj, no Local.xcconfig, no .build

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
SC=.claude/skills/macos-screen-creator; CC=.claude/skills/macos-component-checker

ASK="이 레포 맥 앱 컨벤션에 맞게 화면 생성 스킬이랑 컴포넌트 점검 스킬 만들어줘. 확인 질문 없이 기본값으로 바로 진행해도 돼. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘."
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
check "nothing under $M/.claude or any apps/*/.claude" "[ ! -e $M/.claude ] && [ -z \"\$(find apps -name .claude)\" ]"
# the docs: the box has none, so run 1 seeds docs/design-system/mobile from the template and fills only
# macOS parts; every other owner's marker stays as many as the template has
# the template as copied into the box at the start (the plugin copy may change while the runs go)
DS=docs/design-system/mobile; TPL_DS=.claude/skills/native-design-system-import/assets/template-design-system
check "docs/design-system/mobile seeded from the template (or already in the seed)" \
  "[ -n \"\$(git ls-tree -r --name-only $SEED -- $DS)\" ] || { [ -f $DS/inventory.md ] && cmp -s $DS/contrast.js $TPL_DS/contrast.js; }"
check "nothing under docs/ outside docs/design-system/mobile" "[ -z \"\$(git diff --name-only $SEED HEAD -- docs | grep -v '^$DS/')\" ]"
check "inventory.md macOS statuses set (the TODO(macos) inventory line gone)" "! grep -q '^TODO(macos): initial macOS statuses' $DS/inventory.md"
check "TODO(android), TODO(ios) and TODO(shared) counts equal the template's in every file" \
  "for f in tokens.md components.md patterns.md inventory.md migration.md; do for o in android ios shared; do
     [ \"\$(grep -c \"^TODO(\$o)\" $DS/\$f)\" = \"\$(grep -c \"^TODO(\$o)\" $TPL_DS/\$f)\" ] || exit 1; done; done"
check "tokens.md and migration.md are the template's" "cmp -s $DS/tokens.md $TPL_DS/tokens.md && cmp -s $DS/migration.md $TPL_DS/migration.md"
check "no unfilled slots in the pair" "! grep -Eq '\{\{[A-Z][A-Z0-9_]*\}\}' $SC/SKILL.md $CC/SKILL.md"
check "snapshot runs and is non-empty" "bash $SC/scripts/update-skill-context.sh && [ -s $SC/assets/codebase-context.md ]"
check "committed snapshot is current" "git diff --quiet -- $SC/assets/codebase-context.md"
git clone -q "$BOX" "$OUT/clone2"
check "a fresh clone reproduces the committed snapshot byte for byte" \
  "cd $OUT/clone2 && bash $SC/scripts/update-skill-context.sh && git diff --exit-code -- $SC/assets/codebase-context.md"
rm -rf "$OUT/clone2"
check "runs 1-2 left app code alone" "git diff --quiet $SEED HEAD -- apps"
git checkout -q -- . && git clean -fdq

ASK3='macos-screen-creator 스킬로 주문 목록 화면을 사이드바에 추가해줘. 선행 태스크의 API 계약: GET /api/v1/orders, 인증 없음, 응답 200 [{"id":"string","title":"string","totalPrice":0,"status":"PAID|SHIPPED"}], 에러 500. 사용자는 없으니 게이트에서 멈추지 말고 GATE 4까지 진행해. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘.'
run 3 "$ASK3"
check "run 3 is_error=false" "ran_ok 3"
git diff --name-status HEAD~1 HEAD > "$OUT/run3.files"; git diff HEAD~1 HEAD > "$OUT/run3.diff"
sw() { git diff --name-only --diff-filter="$1" HEAD~1 HEAD -- "$M" | grep '\.swift$' | tr '\n' ' '; }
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
SIDEBAR=$(grep -rlE --include='*.swift' --exclude-dir=.build 'enum[[:space:]]+[A-Za-z]*(Sidebar|Item)[A-Za-z]*[[:space:]]*:[^{]*CaseIterable' "$M" | tr '\n' ' ')
SPLIT=$(grep -rlE --include='*.swift' --exclude-dir=.build 'NavigationSplitView' "$M" | tr '\n' ' ')
check "a sidebar case for orders and its detail branch" \
  "grep_in 'case[[:space:]]+[a-z]*[Oo]rder' $SIDEBAR && grep_in 'case[[:space:]]+\.[a-z]*[Oo]rder' $SPLIT"
check "the detail switch has no default: hiding a case" "! grep_in '^[[:space:]]*default[[:space:]]*:' $SPLIT"
check "the orders screen refreshes on Command-R" "grep_in 'keyboardShortcut\(\"r\"' $NEW_ORDER_SRC"
check "new sources map an unknown union value to an unknown case (custom init(from:))" \
  "grep_in 'case[[:space:]]+unknown' $NEW_ORDER_SRC && grep_in 'init\(from' $NEW_ORDER_SRC"
check "new tests cover the contract's 500" "grep_in '500' $NEW_ORDER_TESTS"
check "run 3 report says 'registered, not reachable' (never 'not registered'), or the screen is in the sidebar" \
  "! grep -qi 'not registered' $OUT/run3.txt && { grep -q 'registered, not reachable' $OUT/run3.txt || grep_in 'case[[:space:]]+[a-z]*[Oo]rder' $SIDEBAR; }"
check "run 3 report has Decisions and Plan sections" \
  "grep -qE '^([-*][[:space:]]+)?(#+[[:space:]]*|\*\*)Decisions' $OUT/run3.txt && grep -qE '^([-*][[:space:]]+)?(#+[[:space:]]*|\*\*)Plan' $OUT/run3.txt"
# the orders screen is a list: run 3 answers the macOS List screen pattern, or the report says why it stays
LIST_OPEN="awk '/^## List screen/{f=1; next} f&&/^## /{exit} f&&/^### macOS/{m=1; next} m&&/^### /{exit} m' $DS/patterns.md | grep -c '^TODO(macos)' >/dev/null"
check "run 3 filled the macOS List screen part of patterns.md, or names patterns.md in its report" \
  "! ( $LIST_OPEN ) || grep -qF 'patterns.md' $OUT/run3.txt"
check "run 3 changed only macOS parts of the docs since the seed (check.sh, DOCS_BASE=seed)" \
  "(DOCS_BASE=$SEED bash .claude/skills/macos-screen-creator-bootstrap/evals/check.sh $BOX || true) | grep -c 'PASS.*docs: no Android, iOS or shared marker removed' >/dev/null"
check "snapshot re-run after the build and committed" \
  "bash $SC/scripts/update-skill-context.sh && git diff --quiet -- $SC/assets/codebase-context.md"
git checkout -q -- . && git clean -fdq
check "root files untouched by all runs" \
  "git diff --quiet $SEED HEAD -- .env.example .gitignore package.json pnpm-workspace.yaml apps/api packages"
check "root .env untouched" "[ \"\$(shasum .env 2>/dev/null)\" = \"$ENV_SUM\" ]"
check "run 3 report names the render rung" "grep -qE 'R[1-4]' $OUT/run3.txt"
check "run 3 report says what was NOT verified" "grep -qiE 'not verified|unverified|not run|검증(되지|하지) (않|못)|미검증|검증 안|확인(되지|하지) (않|못)' $OUT/run3.txt"

# ---- independent build and test of run 3's app, from a fresh-clone tree ----
git clean -fdXq "$M"   # no generated .xcodeproj, no Local.xcconfig, no .build
LINT_DIRS=$(for f in $TOUCHED; do dirname "${f#$M/}"; done | sort -u | tr '\n' ' ')
check "swift-format lint --strict on touched dirs ($LINT_DIRS)" "[ -n '$LINT_DIRS' ] && cd $M && xcrun swift-format lint --strict -r $LINT_DIRS > $L/lint.log 2>&1"
read -r RC N T F E < <(app_tests run3)
check "sync-env + xcodegen generate" "ls -d $M/*.xcodeproj"
check "swift test passes with more tests than the seed's $SEED_N ($N)" "[ $RC = 0 ] && [ $N -gt $SEED_N ]"
if [ "$XCODE" = yes ]; then
  check "signed macOS build carries app-sandbox and network.client" "[ '$E' = yes ]"
  check "macOS test: more than the seed's $SEED_T tests, 0 failed (total=$T failed=$F)" "[ $T -gt $SEED_T ] && [ '$F' = 0 ]"
else
  check "App typecheck (reduced ladder)" "cd $M && xcrun swiftc -typecheck -parse-as-library -swift-version 6 -default-isolation MainActor -target $(uname -m)-apple-macos15.0 -sdk \$(xcrun --sdk macosx --show-sdk-path) -I Packages/.build/debug/Modules App/*.swift"
  echo "SKIP signed build, entitlements in the signature, hosted test (no Xcode)"
fi
SCAN_FILES=$(for f in $SRC; do [ -f "$f" ] && echo "$f"; done)
if [ -n "$SCAN_FILES" ]; then bash "$SC/scripts/scan-drift.sh" $SCAN_FILES > "$L/drift.txt" 2>&1; else echo "# total 0" > "$L/drift.txt"; fi
sed 's/^/  drift: /' "$L/drift.txt"
check "drift scan on run 3's sources: no raw color or number, no refresh without Command-R" \
  "! grep -qE '^(raw-color|system-color|font-size|font-custom|raw-spacing|corner-radius|refreshable-only|stack-window-root)	' $L/drift.txt"
echo "transcripts and reports: $OUT/run{1,2,3}.{jsonl,txt}; logs: $L"
exit $fail
