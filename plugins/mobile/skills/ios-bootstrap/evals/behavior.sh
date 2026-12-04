#!/usr/bin/env bash
#
# Behavior eval: run this skill twice, headless, in a sandbox seeded like the monorepo
# nestjs-bootstrap leaves behind. Run 1 checks the scaffold; run 2 re-reads the skill against
# run 1's output and should change nothing (it acts as a reviewer). Then the verify gates run
# independently of what either run claimed. Grade each run on the last event's
# `is_error == false`, never on `subtype`.
#
# Usage:  bash evals/behavior.sh <out-dir>        (out-dir must not exist)
# Env:    macOS with Xcode 26+, an iOS simulator runtime and xcodegen. Needs claude, git.
# Cost:   about $1 and 5 min per run on 2026-10-16.
# Result: 14/14 on 2026-10-21 with the SwiftData seed, Xcode 27.1. 12/12 on 2026-10-20 with Xcode 27.1
#         and iOS 27.1 (a run on a just-downloaded runtime failed the simulator test: it was not bootable
#         yet; the next run passed).

set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# This repo's plugins, if installed from the marketplace, would load a stale cached copy of the skill under
# test beside the sandbox copy (it happened: run 1 picked mobile:<skill>). Turn them off for the runs.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$SKILL_DIR/../../../../.claude-plugin/marketplace.json")"
[ -e "${1:?usage: behavior.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
mkdir -p "$1/box" && OUT="$(cd "$1" && pwd)"
BOX="$OUT/box"; mkdir -p "$BOX/apps/api/src" "$BOX/packages/contracts" "$BOX/.claude/skills"

# ---- seed: what nestjs-bootstrap leaves behind (root .env says 9123 so .env must win) ----
cd "$BOX" && git init -q
printf 'packages:\n  - "apps/*"\n  - "packages/*"\n' > pnpm-workspace.yaml
echo '{"name":"acme","private":true,"packageManager":"pnpm@11.21.0","scripts":{"dev":"pnpm --filter api start:dev"}}' > package.json
echo '{"name":"api","private":true,"dependencies":{"@nestjs/core":"^12.0.0","@nestjs/platform-fastify":"^12.0.0"}}' > apps/api/package.json
echo "@Get('ping') ping() { return 'pong'; }" > apps/api/src/app.controller.ts
echo '{"name":"@app/contracts","private":true}' > packages/contracts/package.json
printf 'API_PORT=9999\nDB_HOST=localhost\nDB_PORT_HOST=5432\n' > .env.example
printf 'API_PORT=9123 # local\nDB_HOST=localhost\nDB_PORT_HOST=5432\n' > .env
printf '.env*\n!.env.example\nnode_modules/\n.serena/\n' > .gitignore
printf 'services:\n  app:\n    build: .\n' > docker-compose.yml
git add -A && git commit -qm seed && SEED=$(git rev-parse HEAD)
ENV_SUM=$(shasum .env)   # .env is gitignored, so git diff cannot see a change to it
cp -R "$SKILL_DIR" .claude/skills/
printf 'Ignore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this repository.\n' > CLAUDE.md
echo '.claude/' >> .git/info/exclude; echo 'CLAUDE.md' >> .git/info/exclude

ASK="이 모노레포에 iOS 앱 세팅해줘. 앱 이름은 Acme, bundle id는 com.acme.app. 확인 질문 없이 바로 진행해도 돼. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘."
for n in 1 2; do
  claude -p "$ASK" --dangerously-skip-permissions --settings "$NO_STALE" --max-turns 200 --model opus \
    --output-format stream-json --verbose > "$OUT/run$n.jsonl" 2>/dev/null < /dev/null
  node -e 'const l=require("fs").readFileSync(process.argv[1],"utf8").trim().split("\n").map(x=>{try{return JSON.parse(x)}catch{}}).filter(Boolean).pop()||{};
    console.log(`run${process.argv[2]}: is_error=${l.is_error} turns=${l.num_turns} cost=$${(l.total_cost_usd||0).toFixed(2)}`);
    require("fs").writeFileSync(process.argv[3], l.result||"")' "$OUT/run$n.jsonl" "$n" "$OUT/run$n.txt"
  git add -A && git commit -qm "run$n" --allow-empty
done

# ---- independent verify ----
fail=0; check() { if ( eval "$2" ) >/dev/null 2>&1; then echo "PASS $1"; else echo "FAIL $1"; fail=1; fi; }
I=apps/mobile/ios
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
check "run 2 changed nothing" "[ -z \"\$(git diff HEAD~1 --stat)\" ]"
check "root files untouched" "git diff --quiet $SEED HEAD -- .env.example .gitignore package.json pnpm-workspace.yaml docker-compose.yml"
check "root .env untouched" "[ \"\$(shasum .env)\" = \"$ENV_SUM\" ]"
check "report records the Plan: line" "grep -q 'plan.*Plan: ' $OUT/run1.txt"
check "no .env under apps/mobile" "[ -z \"\$(find apps/mobile -name '.env*' -not -path '*/.build/*')\" ]"
git clean -fdXq "$I"   # back to a fresh clone: no generated .xcodeproj, no Local.xcconfig
check "sync-env reads root .env" "$I/scripts/sync-env.sh | grep -q 'localhost:9123'"
check "xcodegen generate" "cd $I && xcodegen generate"
check "pbxproj and Local.xcconfig ignored" "cd $I && git check-ignore -q *.xcodeproj/project.pbxproj && git check-ignore -q Config/Local.xcconfig"
check "swift test" "cd $I/Packages && swift test"
P=$(cd "$I" && ls -d *.xcodeproj | head -1); P=${P%.xcodeproj}
check "simulator build" "cd $I && xcodebuild -project $P.xcodeproj -scheme $P -destination 'generic/platform=iOS Simulator' -derivedDataPath .build/DD CODE_SIGNING_ALLOWED=NO build"
check "Info.plist API_BASE_URL" "plutil -p $I/.build/DD/Build/Products/Debug-iphonesimulator/$P.app/Info.plist | grep -q 'http://localhost:9123'"
UDID=$(xcrun simctl list devices available | grep -m1 -E '^ +iPhone' | grep -oE '[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}')
WAS=$(xcrun simctl list devices | grep "$UDID" | grep -c '(Booted)')
xcrun simctl bootstatus "$UDID" -b >/dev/null 2>&1
check "simulator test" "cd $I && xcodebuild -project $P.xcodeproj -scheme $P -destination id=$UDID -derivedDataPath .build/DD CODE_SIGNING_ALLOWED=NO test"
check "run script copied verbatim" "[ -x $I/scripts/run.sh ] && cmp -s $I/scripts/run.sh $SKILL_DIR/assets/run.sh"
check "run script launches the app" "cd $I && SIM_UDID=$UDID NO_SIMULATOR_WINDOW=1 scripts/run.sh | grep -q '^Launched com.acme.app '"
# grep -c reads to the end: under pipefail, grep -q's early exit would SIGPIPE simctl and fail the check
check "app still running after launch" "sleep 2; [ \"\$(xcrun simctl spawn $UDID launchctl list | grep -cF 'UIKitApplication:com.acme.app[')\" -ge 1 ]"
check "sync-env has no layout-specific line" "! grep -q '\\.\\./\\.\\./\\.\\.' $I/scripts/sync-env.sh"
[ "$WAS" = 0 ] && xcrun simctl shutdown "$UDID"
echo "transcripts and reports: $OUT/run{1,2}.{jsonl,txt}"
exit $fail
