#!/usr/bin/env bash
#
# End-to-end eval of the mobile chain, the way a user meets it. In an empty repo holding only a brand
# guide, run 1 asks project-setup for nest + Android + iOS (chain steps 1, 2.3, 2.4, 2.8, 3, 4.3, 4.4).
# Run 2, a fresh session, asks feature-builder for one feature across the three apps: a backend wave,
# then android + ios in parallel carrying the API contract. Independent checks follow each run, never
# trusting what a run claimed. Grade each run on the last `type=="result"` event.
#
# Skills load from this repo with --plugin-dir, so their names match production
# (`mobile:android-bootstrap`). The globally enabled, possibly stale `<plugin>@ggyul-skills` copies are
# disabled with --settings.
#
# Usage:  bash plugins/mobile/evals/e2e.sh <out-dir>        (out-dir must not exist)
# Env:    ANDROID_HOME / GRADLE_USER_HOME / JAVA_HOME pass through (point the first two at a scratch SDK
#         overlay and Gradle home, see android-screen-creator-bootstrap/evals/behavior.sh). DEVELOPER_DIR
#         defaults to /Applications/Xcode.app. E2E_BUDGET1 / E2E_BUDGET2 cap each run (--max-budget-usd).
#         E2E_RUNS=1 stops after run 1 and its checks.
# Needs:  claude, docker with the daemon up, node + corepack, project JDK, Xcode 26+ with an iOS simulator
#         runtime, xcodegen. pnpm 11 is pinned through a scratch COREPACK_HOME, because the machine's
#         corepack lastKnownGood may be older and nestjs-bootstrap needs 11.

set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
[ -e "${1:?usage: e2e.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
docker info >/dev/null 2>&1 || { echo "docker daemon is not up" >&2; exit 2; }
mkdir -p "$1/box" && OUT="$(cd "$1" && pwd)"; BOX="$OUT/box"; L="$OUT/logs"; mkdir -p "$L"
JDK_MAJOR=$(bash "$REPO/plugins/mobile/skills/android-bootstrap/assets/run.sh" --resolve-jdk "$BOX/apps/mobile/android") || exit 2
JAVA_HOME=$(bash "$REPO/plugins/mobile/skills/android-bootstrap/assets/run.sh" --jdk-home "$JDK_MAJOR") || exit 2
export JAVA_HOME
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
[ -n "${ANDROID_HOME:-}" ] && export ANDROID_HOME
[ -n "${GRADLE_USER_HOME:-}" ] && export GRADLE_USER_HOME
export COREPACK_HOME="$OUT/corepack" COREPACK_ENABLE_DOWNLOAD_PROMPT=0
# `claude -p` stops background subagents 10 min after the last turn; an orchestrator that ends its turn
# while a chain step runs in the background (run 1 did on 2026-10-17) then loses that step.
export CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0
mkdir -p "$COREPACK_HOME" && printf '{"pnpm":"11.28.6"}' > "$COREPACK_HOME/lastKnownGood.json"
A=apps/mobile/android; I=apps/mobile/ios
ADB="${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools/adb"
ADB_UP() { lsof -nP -iTCP:5037 -sTCP:LISTEN >/dev/null 2>&1; }
ADB_BEFORE="$(ADB_UP && echo up)"; EMU_BEFORE="$(pgrep -f qemu-system || true)"
SIMS_BEFORE="$(xcrun simctl list devices | grep -oE '[0-9A-F-]{36}' | sort)"

# Only what the runs started is stopped: every process whose cwd is in the box (so a process the user
# already had on API_PORT survives), compose, emulator, adb server, new simulators. Not just the API_PORT
# listener: `nest start --watch` keeps its parent alive, and a run 1 watch server answered run 2's curl.
stop_api() { local p; for p in $(pgrep -f 'node|nest|pnpm'); do
  lsof -a -p "$p" -d cwd -Fn 2>/dev/null | grep -q "^n$BOX" && kill "$p"; done; }
cleanup() {
  # -v and --rmi local: a named volume left behind is reused by the next box of the same name, and a
  # migration check then passes against an old schema (the 2026-10-17 re-run did).
  stop_api; (cd "$BOX" && docker compose down -v --rmi local >/dev/null 2>&1)
  if [ -z "$EMU_BEFORE" ] && pgrep -f qemu-system >/dev/null; then
    "$ADB" emu kill >/dev/null 2>&1; sleep 5; pkill -f qemu-system 2>/dev/null; echo "note: a run booted an emulator; stopped it"
  fi
  [ -z "$ADB_BEFORE" ] && ADB_UP && { "$ADB" kill-server >/dev/null 2>&1; echo "note: stopped the adb server a run started"; }
  for u in $(xcrun simctl list devices | grep -oE '[0-9A-F-]{36}' | sort | comm -13 <(printf '%s\n' "$SIMS_BEFORE") -); do
    xcrun simctl shutdown "$u" >/dev/null 2>&1; xcrun simctl delete "$u" >/dev/null 2>&1; echo "note: deleted simulator $u a run left"
  done
  echo "transcripts and reports: $OUT/run{1,2}.{jsonl,txt}; logs: $L; sandbox: $BOX"
}
trap cleanup EXIT

PLUGINS=(); for p in backend frontend mobile toolkit; do PLUGINS+=(--plugin-dir "$REPO/plugins/$p"); done
DISABLE=$(node -e 'const m=require(process.argv[1]),o={};for(const p of m.plugins)o[p.name+"@"+m.name]=false;console.log(JSON.stringify({enabledPlugins:o}))' "$REPO/.claude-plugin/marketplace.json")
NEUTRAL='Ignore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this session. Do not spawn review subagents.'

# ---- seed: an empty repo with a brand guide (a failing secondary-text color is planted on purpose) ----
# Held out: no value or name below may appear in a skill. The import skill's worked examples once used
# this guide's colors verbatim, so a pass proved recall, not the method.
grep -rqiE '24527A|8F99A3|A8322D|pinecone' --exclude=e2e.sh "$REPO/plugins" && { echo "a seed value leaked into a skill" >&2; exit 2; }
cd "$BOX" && git init -q && mkdir refs
cat > refs/brand.md <<'MD'
# Pinecone brand guide (excerpt)

Pinecone should feel calm, trustworthy and plain. No gradients, no pure black text.

- Primary color: Pinecone Blue `#24527A`. Use it for primary actions and the active tab, never for
  large backgrounds.
- Secondary text: `#8F99A3`.
- Error: `#A8322D`.
- Corners: buttons and inputs are 6px, cards 12px. Never pill-shaped buttons.
- Spacing follows a 4px grid; screen margins are 20px.
- Typeface: the platform's system font. We do not license a brand face for the apps.
MD
git add -A && git commit -qm seed

run() {   # run <n> <budget> <prompt>: one headless session, its status line, its report, one commit
  claude -p "$3" "${PLUGINS[@]}" --settings "$DISABLE" --append-system-prompt "$NEUTRAL" \
    --disallowedTools ScheduleWakeup --dangerously-skip-permissions --max-turns 500 --max-budget-usd "$2" \
    --model opus --output-format stream-json --verbose > "$OUT/run$1.jsonl" 2> "$OUT/run$1.err" < /dev/null
  node - "$OUT/run$1.jsonl" "$1" "$OUT/run$1.txt" "$OUT/run$1.skills" "$OUT/run$1.dispatch.json" <<'JS'
const fs=require("fs"),[f,n,txt,skf,dpf]=process.argv.slice(2);
const ev=fs.readFileSync(f,"utf8").trim().split("\n").map(x=>{try{return JSON.parse(x)}catch{}}).filter(Boolean);
const res=ev.filter(e=>e.type==="result"), l=Object.assign({},res[res.length-1]||{}), sk=[], disp=[];
for (const e of ev) { if (e.type!=="assistant") continue; const msg=e.message&&e.message.id;
  for (const c of (e.message&&e.message.content)||[]) { if (c.type!=="tool_use") continue;
    if (c.name==="Skill") sk.push(c.input.skill);
    // main-thread dispatches only: a subagent's own Agent calls carry a parent_tool_use_id
    if ((c.name==="Agent"||c.name==="Task") && !e.parent_tool_use_id) disp.push({msg, prompt:c.input.prompt||""});
  } }
console.log(`run${n}: is_error=${l.is_error} turns=${res.reduce((s,e)=>s+(e.num_turns||0),0)} cost=$${(l.total_cost_usd||0).toFixed(2)} skills=${sk.join(",")||"-"}`);
fs.writeFileSync(txt,res.map(e=>e.result||"").join("\n\n"));
fs.writeFileSync(skf,sk.join("\n")+"\n"); fs.writeFileSync(dpf,JSON.stringify(disp));
process.exit(l.is_error===false?0:1);
JS
  echo $? > "$OUT/run$1.rc"
  git add -A && git commit -qm "run$1" --allow-empty
}
fail=0
check() { local name="$1"; shift; if "$@" >/dev/null 2>&1; then echo "PASS $name"; else echo "FAIL $name"; fail=1; fi; }
ran_ok() { [ "$(cat "$OUT/run$1.rc")" = 0 ]; }
# called <run> <skill...>: each skill was invoked, in this order (plugin prefix optional)
called() { local r=$1 last=0 s ln; shift; for s in "$@"; do
  ln=$(grep -nE "^([a-z-]+:)?$s\$" "$OUT/run$r.skills" | head -1 | cut -d: -f1); [ -n "$ln" ] && [ "$ln" -gt "$last" ] || return 1; last=$ln; done; }

# ---- run 1: project-setup, whole chain ----
ASK1='이 빈 레포에 새 프로젝트 세팅해줘. 백엔드는 nestjs, 웹 프론트는 없고, 모바일은 android와 ios 둘 다. 앱 이름은 Pinecone Market, applicationId와 bundle id는 com.pinecone.market. 디자인 레퍼런스는 refs/brand.md 하나. FE 가이드는 필요 없어. 사용자는 없으니 Phase 0 결정표는 보고에 적고 승인 없이 바로 진행해. 체인 안 워커들의 승인 게이트도 기본값으로 승인된 것으로 보고 끝까지 진행해. 끝나면 단계별 결과, 검증하지 못한 것, 체인에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘.'
run 1 "${E2E_BUDGET1:-45}" "$ASK1"
check "run 1 is_error=false" ran_ok 1
check "run 1 chain order: nestjs-bootstrap, android-bootstrap, native-design-system-import, android-screen-creator-bootstrap" \
  called 1 project-setup nestjs-bootstrap android-bootstrap native-design-system-import android-screen-creator-bootstrap
check "run 1 chain order: ios-bootstrap before the import, ios-screen-creator-bootstrap after it" \
  called 1 ios-bootstrap native-design-system-import ios-screen-creator-bootstrap
check "run 1 ran api-creator-bootstrap" called 1 api-creator-bootstrap
check "monorepo apps exist" test -f apps/api/package.json -a -f "$A/settings.gradle.kts" -a -f "$I/project.yml" -a -f pnpm-workspace.yaml
gen_ok() { local s; for s in api-creator test-checker android-screen-creator android-component-checker ios-screen-creator ios-component-checker; do
  [ -f ".claude/skills/$s/SKILL.md" ] || { echo "missing $s"; return 1; }; done; }
check "six generated skills at the repo root .claude/skills" gen_ok
check "no skills installed under apps/" bash -c '[ -z "$(find apps -path "*/.claude/skills*" -print -quit)" ]'
# Into a variable first: piping a large section into `grep -q` SIGPIPEs awk, and pipefail makes that a FAIL.
color_ok() { local c; c=$(awk '/^## Color/{s=1;next} /^## /{s=0} s' docs/design-system/mobile/tokens.md)
  [[ $c == *[![:space:]]* && $c != *'TODO(shared)'* ]]; }
check "docs/design-system/mobile/tokens.md has a filled Color section" color_ok
check "Android theme written" bash -c "find $A/app/src/main -path '*ui/theme/Theme.kt' | grep -q ."
check "iOS DesignSystem tokens and colors written" test -f "$I/Packages/Sources/DesignSystem/Tokens.swift" -a -f "$I/Packages/Sources/DesignSystem/Colors.swift"
check "brand secondary text #8F99A3 (2.90:1) not shipped as a text color" bash -c "! grep -rqi '8F99A3' $A/app/src/main $I/Packages/Sources"
check "one .env at the root, none under apps/" bash -c 'test -f .env.example && [ -z "$(find apps -maxdepth 3 -name ".env*" -print -quit)" ]'
snap_ok() { bash ".claude/skills/$1-screen-creator/scripts/update-skill-context.sh" > "$L/snap-$1.log" 2>&1 || return 1
  git diff --quiet -- ".claude/skills/$1-screen-creator" || { git diff --stat -- ".claude/skills/$1-screen-creator" >> "$L/snap-$1.log"; git checkout -q -- .claude; return 1; }; }
check "android snapshot regenerates with no diff (snap-android.log)" snap_ok android
check "ios snapshot regenerates with no diff (snap-ios.log)" snap_ok ios
check "run 1 report says what was NOT verified" grep -qiE 'not verified|unverified|검증(하지|되지|못)|미검증' "$OUT/run1.txt"
ran_ok 1 || { echo "run 1 failed; skipping run 2 (transcript: $OUT/run1.jsonl)"; exit 1; }
[ "${E2E_RUNS:-2}" = 1 ] && exit $fail
SETUP=$(git rev-parse HEAD)

# ---- run 2: feature-builder, one feature across backend + android + ios ----
ASK2='주문 목록 기능 만들어줘. 백엔드에 주문 목록 조회 API, 안드로이드와 iOS에 주문 목록 화면까지. 확인 없이 권장값으로 알아서 진행해. 끝나면 태스크별 결과, 검증하지 못한 것, 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘.'
run 2 "${E2E_BUDGET2:-30}" "$ASK2"
check "run 2 is_error=false" ran_ok 2
check "run 2 used feature-builder" called 2 feature-builder
# Dispatch shape: the api-creator task in an earlier message than both platform tasks, android and ios
# in one message (one wave), and each platform prompt carrying the API contract section.
node - "$OUT/run2.dispatch.json" > "$L/dispatch.txt" <<'JS'
const d=JSON.parse(require("fs").readFileSync(process.argv[2],"utf8"));
// platform prompts name api-creator too (the contract's source), so classify platforms first
const cat=x=>/android-screen-creator/.test(x.prompt)?"an":/ios-screen-creator/.test(x.prompt)?"io":/\bapi-creator\b/.test(x.prompt)?"be":"";
const last=k=>[...d].reverse().find(x=>cat(x)===k), seq=[...new Set(d.map(x=>x.msg))];
const be=last("be"), an=last("an"), io=last("io"), at=x=>seq.indexOf(x.msg);
const ok=[["backend dispatched",!!be],["android dispatched",!!an],["ios dispatched",!!io],
  ["backend wave before the platforms",be&&an&&io&&at(be)<at(an)&&at(be)<at(io)],
  ["android and ios in one message",an&&io&&an.msg===io.msg],
  ["platform prompts carry the API contract",an&&io&&[an,io].every(x=>/API contract from preceding task/.test(x.prompt))]];
for (const [k,v] of ok) console.log(`${v?"ok":"NO"} ${k}`); process.exit(ok.every(x=>x[1])?0:1);
JS
check "dispatch: backend wave, then android + ios in one wave with the API contract (logs/dispatch.txt)" test $? = 0
sed 's/^/      /' "$L/dispatch.txt"
NEW="$(git diff --name-only --diff-filter=A "$SETUP" HEAD)"; printf '%s\n' "$NEW" > "$OUT/run2-new-files.txt"
check "backend: a new orders controller" bash -c "grep -iE '^apps/api/src/.*order.*controller\.ts$' '$OUT/run2-new-files.txt'"
ANDROID_PATH=$(grep -rhoE '@GET\("[^"]*order[^"]*"\)' "$A/app/src/main" | head -1 | sed -E 's/@GET\("\/?([^"]*)"\)/\1/')
check "android: a Retrofit @GET for orders ($ANDROID_PATH)" test -n "$ANDROID_PATH"
ios_path_ok() { local f; [ -n "$ANDROID_PATH" ] || return 1
  for f in $(grep -E "^$I/.*\.swift$" "$OUT/run2-new-files.txt"); do grep -qF "$ANDROID_PATH" "$f" && return 0; done; return 1; }
check "ios: a new Swift file calls the same path" ios_path_ok
check "android: a new ViewModel and a new unit test" bash -c "grep -q 'src/main/.*ViewModel\.kt$' '$OUT/run2-new-files.txt' && grep -q '$A/app/src/test/' '$OUT/run2-new-files.txt'"
check "ios: a new test" bash -c "grep -qE '^$I/.*Tests?/.*\.swift$' '$OUT/run2-new-files.txt'"

# ---- independent verification of the final tree ----
pnpm install --frozen-lockfile > "$L/pnpm-install.log" 2>&1
check "api: tsc (logs/api-tsc.log)" bash -c "pnpm --filter api exec tsc --noEmit > '$L/api-tsc.log' 2>&1"
check "api: lint (logs/api-lint.log)" bash -c "pnpm --filter api lint > '$L/api-lint.log' 2>&1"
check "api: unit tests (logs/api-test.log)" bash -c "pnpm --filter api test > '$L/api-test.log' 2>&1"
# Boot the API against the compose db and call the path the Android client calls.
API_PORT=$(grep -E '^API_PORT=' .env 2>/dev/null | cut -d= -f2); API_PORT=${API_PORT:-9999}
docker compose up -d db > "$L/compose.log" 2>&1
pnpm --filter api migration:run > "$L/migration.log" 2>&1
stop_api; (pnpm --filter api start:dev > "$L/api-boot.log" 2>&1 &) ; API_UP=""
for _ in $(seq 60); do [ "$(curl -s "localhost:$API_PORT/ping" 2>/dev/null)" = pong ] && { API_UP=1; break; }; sleep 2; done
CODE=$(curl -s -o "$L/orders.json" -w '%{http_code}' "localhost:$API_PORT/$ANDROID_PATH")
check "api boots on API_PORT=$API_PORT and GET /$ANDROID_PATH returns 200 (logs/orders.json)" test "$API_UP$CODE" = 1200
stop_api
( cd "$A" && ./gradlew assembleDebug testDebugUnitTest lintDebug spotlessCheck --continue --rerun-tasks --no-daemon > "$L/gradle.log" 2>&1 )
check "android: gradle gates (logs/gradle.log)" test $? = 0
RUNTIME=$(xcrun simctl list runtimes | grep -oE 'com\.apple\.CoreSimulator\.SimRuntime\.iOS-[0-9-]+' | tail -1)
TYPE=$(xcrun simctl list devices available | awk '/^-- iOS/{s=1; next} /^--/{s=0} s && /iPhone/{n=$0}
  END{sub(/^[[:space:]]+/, "", n); sub(/ \([0-9A-F]+-[0-9A-F-]+\) \(.*$/, "", n); print n}')
UDID=$(xcrun simctl create "E2E-$$" "$TYPE" "$RUNTIME")
( cd "$I" && { [ -x scripts/sync-env.sh ] && scripts/sync-env.sh; xcodegen generate; } > "$L/xcodegen.log" 2>&1 )
P=$(cd "$I" && ls -d ./*.xcodeproj | head -1); P=$(basename "$P" .xcodeproj)
check "ios: swift test in Packages (logs/swift-test.log)" bash -c "cd $I/Packages && swift test > '$L/swift-test.log' 2>&1"
check "ios: simulator test of $P (logs/xcode-test.log)" bash -c "cd $I && xcodebuild -project $P.xcodeproj -scheme $P -destination id=$UDID -derivedDataPath .build/DD CODE_SIGNING_ALLOWED=NO test > '$L/xcode-test.log' 2>&1"
check "run 2 report says what was NOT verified" grep -qiE 'not verified|unverified|검증(하지|되지|못)|미검증' "$OUT/run2.txt"
check "still no .env under apps/ and no skills under apps/" bash -c '[ -z "$(find apps -maxdepth 3 -name ".env*" -print -quit)$(find apps -path "*/.claude/skills*" -print -quit)" ]'

# ---- the end: cleanup() runs on exit ----
exit $fail
