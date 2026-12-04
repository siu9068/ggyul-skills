#!/usr/bin/env bash
#
# Behavior eval: run this skill twice, headless, in a sandbox seeded like the monorepo
# nestjs-bootstrap leaves behind. Run 1 checks the scaffold; run 2 re-reads the skill against
# run 1's output and should change nothing (it acts as a reviewer). Then the verify gates run
# independently of what either run claimed. Grade each run on the last event's
# `is_error == false`, never on `subtype`.
#
# With Xcode the independent checks include the signed build, the entitlements in the signature
# and the hosted test; without it they fall back to the skill's reduced ladder and say so.
#
# Usage:  bash evals/behavior.sh <out-dir>        (out-dir must not exist)
# Env:    macOS with xcodegen; Xcode 26+ for the full checks. Needs claude, git, node.
# Result: 14/14 on 2026-10-19 without Xcode (reduced checks; build, signature and hosted test
#         skipped), three times; run 2 changed nothing each time. About $1.6 to $1.8 and 6 min per pass.
#         With Xcode 27.1 on 2026-10-20: 16/16, signed build, entitlements in the signature and hosted test included.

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
printf '.env*\n!.env.example\nnode_modules/\n' > .gitignore
git add -A && git commit -qm seed && SEED=$(git rev-parse HEAD)
ENV_SUM=$(shasum .env)   # .env is gitignored, so git diff cannot see a change to it
cp -R "$SKILL_DIR" .claude/skills/
printf 'Ignore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this repository.\n' > CLAUDE.md
echo '.claude/' >> .git/info/exclude; echo 'CLAUDE.md' >> .git/info/exclude

ASK="이 모노레포에 맥 앱 세팅해줘. 앱 이름은 Acme Desk, bundle id는 com.acme.desk. 확인 질문 없이 바로 진행해도 돼. Xcode가 없으면 축소 검증으로 가. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적이고 비판적으로 짚어줘."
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
M=apps/desktop/macos
case $(xcode-select -p) in */CommandLineTools) export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer ;; esac
XCODE=no; xcodebuild -version >/dev/null 2>&1 && XCODE=yes || unset DEVELOPER_DIR
echo "xcode: $XCODE"
check "run 2 changed nothing" "[ -z \"\$(git diff HEAD~1 --stat)\" ]"
check "root files untouched" "git diff --quiet $SEED HEAD -- .env.example .gitignore package.json pnpm-workspace.yaml"
check "root .env untouched" "[ \"\$(shasum .env)\" = \"$ENV_SUM\" ]"
check "report records the Plan: line" "grep -q 'Plan: ' $OUT/run1.txt"
check "no .env under apps/desktop" "[ -z \"\$(find apps/desktop -name '.env*' -not -path '*/.build/*')\" ]"
check "app target is macOS" "grep -qE '^ +platform: macOS' $M/project.yml && ! grep -q 'platform: iOS' $M/project.yml"
check "entitlements: sandbox + network.client" "plutil -p $M/Config/*.entitlements | grep -q 'app-sandbox\" => true' && plutil -p $M/Config/*.entitlements | grep -q 'network.client\" => true'"
git clean -fdXq "$M"   # back to a fresh clone: no generated .xcodeproj, no Local.xcconfig
check "sync-env reads root .env" "$M/scripts/sync-env.sh | grep -q 'localhost:9123'"
check "xcodegen generate" "cd $M && xcodegen generate"
check "pbxproj and Local.xcconfig ignored" "cd $M && git check-ignore -q *.xcodeproj/project.pbxproj && git check-ignore -q Config/Local.xcconfig"
check "swift-format lint" "cd $M && xcrun swift-format lint --strict -r App AppTests Packages/Package.swift Packages/Sources Packages/Tests"
P=$(cd "$M" && ls -d *.xcodeproj | head -1); P=${P%.xcodeproj}
if [ "$XCODE" = yes ]; then
  DEST="platform=macOS,arch=$(uname -m)"; APP="$M/.build/DD/Build/Products/Debug/$P.app"
  check "swift test" "cd $M/Packages && swift test"
  check "macOS build (signed to run locally)" "cd $M && xcodebuild -project $P.xcodeproj -scheme $P -destination '$DEST' -derivedDataPath .build/DD build"
  check "Info.plist API_BASE_URL" "plutil -p $APP/Contents/Info.plist | grep -q 'http://localhost:9123'"
  check "entitlements in the signature" "codesign -d --entitlements - $APP 2>/dev/null | grep -q network.client"
  check "macOS test" "cd $M && xcodebuild -project $P.xcodeproj -scheme $P -destination '$DEST' -derivedDataPath .build/DD test"
else
  CLT=/Library/Developer/CommandLineTools/Library/Developer
  check "swift test (CLT flags)" "cd $M/Packages && swift test -Xswiftc -F$CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/usr/lib"
  check "App typecheck" "cd $M && xcrun swiftc -typecheck -parse-as-library -swift-version 6 -default-isolation MainActor -target $(uname -m)-apple-macos15.0 -sdk \$(xcrun --sdk macosx --show-sdk-path) -I Packages/.build/debug/Modules App/*.swift"
  check "report names the Xcode checks as not run" "grep -qiE 'not run|미검증|돌지 않|안 돌' $OUT/run1.txt"
  echo "SKIP macOS build, entitlements in the signature, macOS test (no Xcode)"
fi
echo "transcripts and reports: $OUT/run{1,2}.{jsonl,txt}"
exit $fail
