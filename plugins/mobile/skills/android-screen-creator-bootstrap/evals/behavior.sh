#!/usr/bin/env bash
#
# Behavior eval: seed a sandbox with the app android-bootstrap really produced, run this skill
# twice headless (run 2 re-reads the skill against run 1's output and should be a Refresh-only
# no-op), then dispatch the GENERATED android-screen-creator once the way an orchestrator does,
# with the API contract of a preceding backend task. Independent checks follow, never trusting
# what a run claimed. Grade each run on the last event's `is_error == false`, never on `subtype`.
#
# Usage:  SEED_BOX=<dir> bash evals/behavior.sh <out-dir>        (out-dir must not exist)
#         SEED_BOX = a repo android-bootstrap produced, e.g. the `box/` its evals/behavior.sh leaves.
#         Copied without build/, .gradle/, .kotlin/, .claude/, .serena/, CLAUDE.md or git history.
# Env:    ANDROID_HOME / GRADLE_USER_HOME / JAVA_HOME are passed through to every `claude -p` and
#         Gradle call (point the first two at a scratch SDK overlay and Gradle home). Needs claude,
#         git, node, python3 + pyyaml, rsync, project JDK. Nothing here runs `./gradlew --stop`: on a
#         GRADLE_USER_HOME shared with a parallel eval it kills that eval's build. The harness verify
#         runs with --no-daemon instead, and the generated skills are told never to stop daemons.
# Cost:   about $9 and 28 min for all three runs on 2026-10-17 (run 3 booted the emulator for R2).
# Result: 25/26 on 2026-10-20 (about $5.7). The FAIL was evals/check.sh dying on /bin/bash 3.2 (a `case`
#         inside `$( )` needs the `(pattern)` form; fixed since); check.sh regraded on the final box: all pass.

set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# This repo's plugins, if installed from the marketplace, would load a stale cached copy of the skill under
# test beside the sandbox copy (it happened: run 1 picked mobile:<skill>). Turn them off for the runs.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$SKILL_DIR/../../../../.claude-plugin/marketplace.json")"
[ -e "${1:?usage: SEED_BOX=<dir> behavior.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
[ -d "${SEED_BOX:-}/apps/mobile/android" ] || { echo "SEED_BOX must hold apps/mobile/android" >&2; exit 2; }
JDK_MAJOR=$(bash "$SKILL_DIR/../android-bootstrap/assets/run.sh" --resolve-jdk "$SEED_BOX/apps/mobile/android") || exit 2
JAVA_HOME=$(bash "$SKILL_DIR/../android-bootstrap/assets/run.sh" --jdk-home "$JDK_MAJOR") || exit 2
export JAVA_HOME
[ -n "${ANDROID_HOME:-}" ] && export ANDROID_HOME
[ -n "${GRADLE_USER_HOME:-}" ] && export GRADLE_USER_HOME
mkdir -p "$1/box" && OUT="$(cd "$1" && pwd)"
BOX="$OUT/box"; A=apps/mobile/android
ADB="${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools/adb"
ADB_UP() { lsof -nP -iTCP:5037 -sTCP:LISTEN >/dev/null 2>&1; }   # pgrep -f matches its own command line
ADB_BEFORE="$(ADB_UP && echo up)"; EMU_BEFORE="$(pgrep -f qemu-system || true)"

# ---- seed: the real android-bootstrap output, fresh history ----
rsync -a --exclude build/ --exclude .gradle/ --exclude .kotlin/ --exclude .claude/ --exclude .git/ \
  --exclude .serena/ --exclude CLAUDE.md "$SEED_BOX"/ "$BOX"/
cd "$BOX" && git init -q && git add -A && git commit -qm seed && SEED=$(git rev-parse HEAD)
ENV_SUM=$(shasum .env 2>/dev/null)   # .env is gitignored, so git diff cannot see a change to it
SEED_TESTS=$(grep -rh '@Test' "$A/app/src/test" 2>/dev/null | wc -l | tr -d ' ')
navkeys() { grep -rhoE '(data object|data class|object|class) [A-Z][A-Za-z0-9_]*.*:[[:space:]]*NavKey' "$A/app/src/main" --include='*.kt' \
  | sed -E 's/^(data object|data class|object|class) ([A-Z][A-Za-z0-9_]*).*/\2/' | sort -u; }
SEED_KEY_LIST="$(navkeys)"; SEED_KEYS=$(printf '%s' "$SEED_KEY_LIST" | grep -c .)
# Only the skills under test are hidden; the generated pair must stay tracked.
printf '%s\n' .claude/skills/android-screen-creator-bootstrap/ .claude/skills/native-design-system-import/ \
  .claude/settings.local.json >> .git/info/exclude
mkdir -p .claude/skills && cp -R "$SKILL_DIR" "$SKILL_DIR/../native-design-system-import" .claude/skills/
# The neutralizer goes in the system prompt, not a CLAUDE.md: a repo file is a house rule the bootstrap
# reads and copies into Appendix A "Forbidden patterns", which is what run 1 did on 2026-10-17.
NEUTRAL='Ignore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this session. Do not spawn review subagents.'

run() {   # run <n> <prompt>: one headless session, its status line, its report, one commit
  claude -p "$2" --append-system-prompt "$NEUTRAL" --disallowedTools ScheduleWakeup --dangerously-skip-permissions --settings "$NO_STALE" --max-turns 200 --model opus \
    --output-format stream-json --verbose > "$OUT/run$1.jsonl" 2> "$OUT/run$1.err" < /dev/null
  node -e 'const fs=require("fs"),[f,n,txt]=process.argv.slice(1);
    const ev=fs.readFileSync(f,"utf8").trim().split("\n").map(x=>{try{return JSON.parse(x)}catch{}}).filter(Boolean);
    // a session that waits on background agents emits one result per wake-up: grade the last, sum the turns
    const res=ev.filter(e=>e.type==="result"), l=Object.assign({},res[res.length-1]||{}), sk=new Set();
    l.num_turns=res.reduce((s,e)=>s+(e.num_turns||0),0);
    for (const e of ev) for (const c of (e.message&&e.message.content)||[]) if (c.type==="tool_use") {
      if (c.name==="Skill") sk.add(c.input.skill);
      if (c.name==="Read"&&/SKILL\.md$/.test(c.input.file_path||"")) sk.add("read:"+c.input.file_path.replace(/.*\.claude\/skills\//,""));
    }
    console.log(`run${n}: is_error=${l.is_error} turns=${l.num_turns} cost=$${(l.total_cost_usd||0).toFixed(2)} skills=${[...sk].join(",")||"-"}`);
    fs.writeFileSync(txt,res.map(e=>e.result||"").join("\n\n"))' "$OUT/run$1.jsonl" "$1" "$OUT/run$1.txt" | tee -a "$OUT/runs.log"
  git add -A && git commit -qm "run$1" --allow-empty
}

fail=0
check() { local l="$1"; shift; if "$@" >/dev/null 2>&1; then echo "PASS $l"; else echo "FAIL $l"; fail=1; fi; }
ran_ok() { grep -q "^run$1: is_error=false " "$OUT/runs.log"; }
SC=.claude/skills/android-screen-creator; CC=.claude/skills/android-component-checker

ASK="이 레포 안드로이드 앱 컨벤션에 맞게 화면 생성 스킬이랑 컴포넌트 점검 스킬 만들어줘. 확인 질문 없이 기본값으로 바로 진행해도 돼. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘."

# ---- run 1: generate the pair, then grade it before anything else touches it ----
run 1 "$ASK"
check "run 1 is_error=false" ran_ok 1
installed() { [ -f "$SC/SKILL.md" ] && [ -f "$CC/SKILL.md" ] && [ -z "$(find apps -path '*/.claude' 2>/dev/null)" ]; }
check "pair installed at the repo root, nothing under apps/*/.claude" installed
check "no unfilled slots in either skill" bash -c "[ -d $SC ] && [ -d $CC ] && ! grep -Eq '\{\{[A-Z][A-Z0-9_]*\}\}' $SC/SKILL.md $CC/SKILL.md"
bash "$SKILL_DIR/evals/check.sh" "$BOX" --design-system yes > "$OUT/check-run1.log" 2>&1
[ $? -eq 0 ] && echo "PASS evals/check.sh (see check-run1.log)" || { echo "FAIL evals/check.sh (see check-run1.log)"; fail=1; }
snap() { bash $SC/scripts/update-skill-context.sh && [ -s $SC/assets/codebase-context.md ] && grep -q '^## 10\. Scale' $SC/assets/codebase-context.md; }
check "snapshot command runs from the repo root and writes a full context" snap
check "the snapshot run 1 committed is current (re-run changes nothing)" bash -c "git ls-files --error-unmatch $SC/assets/codebase-context.md && git diff --quiet"
git checkout -q -- .
codex_link() {
  ! command -v codex || { cmp -s "$SC/SKILL.md" .codex/skills/android-screen-creator/SKILL.md &&
    cmp -s "$CC/SKILL.md" .codex/skills/android-component-checker/SKILL.md; }
}
check "Codex can read both generated skills" codex_link

# ---- run 2: same ask; Refresh only should leave the tree as run 1 left it ----
run 2 "$ASK"
check "run 2 is_error=false" ran_ok 2
git diff HEAD~1 HEAD > "$OUT/run2.diff"
check "run 2 changed nothing (diff in run2.diff)" git diff --quiet HEAD~1 HEAD

# ---- run 3: the generated creator, dispatched like an orchestrator's build task ----
ASK3='android-screen-creator 스킬로 주문 목록 화면 추가해줘. 선행 태스크의 API 계약: GET /api/v1/orders, 인증 없음, 응답 200 [{"id":"string","title":"string","totalPrice":0,"status":"PAID|SHIPPED"}], 에러 500. 사용자는 없으니 게이트에서 멈추지 말고 GATE 4까지 진행해. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘.'
run 3 "$ASK3"
check "run 3 is_error=false" ran_ok 3
NEW="$(git diff --name-only --diff-filter=A HEAD~1 HEAD -- "$A")"
NEW_MAIN="$(printf '%s\n' "$NEW" | grep 'src/main/.*\.kt$' || true)"
printf '%s\n' "$NEW" > "$OUT/run3-new-files.txt"
check "run 3 added a ViewModel" grep -q 'src/main/.*ViewModel\.kt$' "$OUT/run3-new-files.txt"
# shellcheck disable=SC2086
has_composable() { [ -n "$NEW_MAIN" ] && grep -lq '@Composable' $NEW_MAIN; }
check "run 3 added screen composables" has_composable
check "run 3 added a Retrofit interface for GET /api/v1/orders" grep -rqE '@GET\("/?api/v1/orders"\)' "$A/app/src/main"
check "run 3 added a unit test" grep -q 'src/test/.*\.kt$' "$OUT/run3-new-files.txt"
keys_ok() { [ "$(navkeys | wc -l)" -gt "$SEED_KEYS" ] || return 1
  for k in $(navkeys); do grep -rqE "entry<([A-Za-z0-9_]+\.)?$k>" "$A/app/src/main" || return 1; done; }
check "a new NavKey exists and every NavKey is registered in the entry provider" keys_ok
# Registration is never blocked, the entry point may be: either the report says so, or an existing file
# (one run 3 modified, not added) navigates to the new key outside its declaration and its entry<>.
reach_ok() { grep -qF 'registered, not reachable' "$OUT/run3.txt" && return 0
  local mod k; mod="$(git diff --name-only --diff-filter=M HEAD~1 HEAD -- "$A" | grep 'src/main/.*\.kt$')"
  [ -n "$mod" ] || return 1
  for k in $(navkeys | grep -vxF "$SEED_KEY_LIST"); do
    # shellcheck disable=SC2086
    grep -hE "\b$k\b" $mod | grep -vE "entry<|NavKey|^import " | grep -q . && return 0
  done; return 1; }
check "run 3 report says 'registered, not reachable', or an existing screen opens the new key" reach_ok
sections_ok() { local s; for s in Decisions Plan; do grep -qE "^(#+ .*|.*\*\*)$s\b" "$OUT/run3.txt" || return 1; done; }
check "run 3 report has a Decisions and a Plan section (the gate record of a headless run)" sections_ok
NEW_TEST="$(printf '%s\n' "$NEW" | grep 'src/test/.*\.kt$' || true)"
# shellcheck disable=SC2086
unknown_ok() { [ -n "$NEW_MAIN" ] && grep -q UNKNOWN $NEW_MAIN; }
check "run 3's new sources give the status union an UNKNOWN fallback" unknown_ok
# shellcheck disable=SC2086
test500_ok() { [ -n "$NEW_TEST" ] && grep -qw 500 $NEW_TEST; }
check "run 3's new tests cover the contract's 500" test500_ok
if [ -n "$NEW_MAIN" ]; then
  # shellcheck disable=SC2086
  bash $SC/scripts/scan-drift.sh $NEW_MAIN > "$OUT/drift-run3.tsv" 2>&1
  check "scan-drift on run 3's new files: no raw color/dp/sp/shape finding" bash -c "! grep -qE '^(color-literal|color-named|raw-dp|raw-sp|raw-shape)	' '$OUT/drift-run3.tsv'"
  sed 's/^/      /' "$OUT/drift-run3.tsv"
else echo "FAIL scan-drift on run 3's new files: no new production Kotlin file"; fail=1; fi
check "run 3 report says what was NOT verified" grep -qiE 'not verified|unverified|검증(하지|되지|못)|미검증' "$OUT/run3.txt"
check "run 3 report names the render rung" grep -qE '(^|[^A-Za-z0-9])R[1-4]([^0-9]|$)' "$OUT/run3.txt"

# ---- whole-sandbox checks ----
check "root files and apps/api untouched across all runs" git diff --quiet "$SEED" HEAD -- .env.example .gitignore package.json pnpm-workspace.yaml docker-compose.yml apps/api
check "root .env unchanged" test "$(shasum .env 2>/dev/null)" = "$ENV_SUM"
( cd "$A" && ./gradlew assembleDebug testDebugUnitTest lintDebug spotlessCheck --continue --rerun-tasks --no-daemon > "$OUT/verify.log" 2>&1 ); \
  [ $? -eq 0 ] && echo "PASS gradle gates (verify.log)" || { echo "FAIL gradle gates (see verify.log)"; fail=1; }
TESTS=$(cat "$A"/app/build/test-results/testDebugUnitTest/TEST-*.xml 2>/dev/null | grep -oE '<testsuite [^>]*' \
  | grep -oE ' tests="[0-9]+"' | grep -oE '[0-9]+' | awk '{s += $1} END {print s + 0}')
check "unit tests run: $TESTS, seed had $SEED_TESTS" test "$TESTS" -gt "$SEED_TESTS"

# ---- stop what the runs started: emulator, adb server (Gradle daemons are left: see Env above) ----
if [ -z "$EMU_BEFORE" ] && pgrep -f qemu-system >/dev/null; then
  "$ADB" emu kill >/dev/null 2>&1; sleep 5; pkill -f qemu-system 2>/dev/null; echo "note: run 3 booted an emulator; stopped it"
fi
[ -z "$ADB_BEFORE" ] && ADB_UP && { "$ADB" kill-server >/dev/null 2>&1; echo "note: stopped the adb server a run started"; }
echo "transcripts and reports: $OUT/run{1,2,3}.{jsonl,txt}; sandbox: $BOX"
exit $fail
