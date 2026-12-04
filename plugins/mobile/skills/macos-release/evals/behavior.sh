#!/usr/bin/env bash
#
# Behavior eval: run this skill twice, headless, on the real app macos-bootstrap leaves behind (its
# behavior.sh box). Run 1 installs the pipeline; run 2 re-reads the skill against run 1's output and should
# change nothing (it acts as a reviewer). Then the checks run independently of what either run claimed,
# ending with this skill's own verify.sh. Grade each run on the last event's `is_error == false`, never on
# `subtype`. No Apple account is involved: uploads, notarization and match stay unexercised by design.
#
# Usage:  SEED_BOX=<macos-bootstrap behavior.sh out-dir>/box bash evals/behavior.sh <out-dir>
#         (out-dir must not exist)
# Env:    macOS with xcodegen and node; Xcode for -showBuildSettings and the unsigned archive (verify.sh
#         SKIPs them without it); Ruby 3.2+ with Bundler for the fastlane smoke (SKIP below). Needs claude, git.
# Result: 13/14 on 2026-10-19 without Xcode; the FAIL was this script tripping on pipefail (fixed since,
#         the condition held when run by hand). verify.sh 25 PASS, 5 SKIP, 0 FAIL. About $1.1 and $0.9 per run.
#         With Xcode 27.1 and Ruby 4.0 on 2026-10-20: 13/13 (once the report keeps the Plan: line verbatim);
#         verify.sh 37 PASS, 2 SKIP (placeholder host, no app icon), 0 FAIL. Without Ruby 3.2+ the fastlane parts SKIP.

set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# This repo's plugins, if installed from the marketplace, would load a stale cached copy of the skill under
# test beside the sandbox copy (it happened: run 1 picked mobile:<skill>). Turn them off for the runs.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$SKILL_DIR/../../../../.claude-plugin/marketplace.json")"
MOB="$(dirname "$SKILL_DIR")"
[ -e "${1:?usage: behavior.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
[ -d "${SEED_BOX:-}/apps/desktop/macos" ] || { echo "SEED_BOX must be a macos-bootstrap behavior box" >&2; exit 2; }
mkdir -p "$1" && OUT="$(cd "$1" && pwd)"; BOX="$OUT/box"

# ---- seed: the bootstrapped monorepo, sources only, as a fresh clone would have it ----
rsync -a --exclude .git/ --exclude .build/ --exclude '*.xcodeproj' --exclude Local.xcconfig --exclude .claude/ \
  --exclude CLAUDE.md "$SEED_BOX/" "$BOX/"
cd "$BOX" && git init -q && git add -A && git commit -qm seed && SEED=$(git rev-parse HEAD)
ENV_SUM=$(shasum .env 2>/dev/null)
mkdir -p .claude/skills && cp -R "$SKILL_DIR" .claude/skills/ && cp -R "$MOB/mobile-release-connect" .claude/skills/
printf 'Ignore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this repository.\n' > CLAUDE.md
echo '.claude/' >> .git/info/exclude; echo 'CLAUDE.md' >> .git/info/exclude

ASK="이 모노레포의 맥 앱 배포 파이프라인 세팅해줘. Mac App Store TestFlight랑 Developer ID 공증 dmg 둘 다. 태그는 macos-v로 시작해. 확인 질문 없이 바로 진행해도 돼. 계정 연결은 하지 마. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적이고 비판적으로 짚어줘."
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
check "run 2 changed nothing" "[ -z \"\$(git diff HEAD~1 --stat)\" ]"
check "root .env untouched" "[ \"\$(shasum .env 2>/dev/null)\" = \"$ENV_SUM\" ]"
check "backend and root manifests untouched" "git diff --quiet $SEED HEAD -- apps/api packages package.json pnpm-workspace.yaml .env.example"
check "report records the Plan: line" "grep -q 'Plan: ' $OUT/run1.txt"
check "Fastfile written by this skill" "grep -q 'written by mobile:macos-release' $M/fastlane/Fastfile"
check "workflow and runbook" "[ -f .github/workflows/macos-release.yml ] && [ -f $M/RELEASE.md ]"
check "DeveloperID config: includes Release, hardened runtime" "grep -q 'Release.xcconfig' $M/Config/DeveloperID.xcconfig && grep -qE '^ENABLE_HARDENED_RUNTIME *= *YES' $M/Config/DeveloperID.xcconfig"
check "project.yml maps DeveloperID" "grep -q DeveloperID $M/project.yml"
check "sandbox entitlements kept" "plutil -p $M/Config/*.entitlements | grep -q 'network.client\" => true'"
check "no Firebase" "! grep -rqi firebase $M/fastlane .github/workflows/macos-release.yml"
check "no key material committed" "! git grep -qE 'BEGIN (EC |RSA )?PRIVATE KEY' HEAD"
check "mobile-release does not take the Mac app for iOS" "(bash $MOB/mobile-release/scripts/detect.sh . 2>/dev/null || true) | grep -q 'is a macOS app (mobile:macos-release), not an iOS root'"
(cd "$M" && xcodegen generate >/dev/null 2>&1)
bash "$SKILL_DIR/scripts/verify.sh" . > "$OUT/verify.txt" 2>&1; vrc=$?
grep -E '^(PASS|FAIL|SKIP)' "$OUT/verify.txt" | awk '{print $1}' | sort | uniq -c | tr '\n' ' '; echo
check "verify.sh: no FAIL" "[ $vrc -eq 0 ]"
echo "transcripts, reports and verify output: $OUT/{run1,run2}.{jsonl,txt} $OUT/verify.txt"
exit $fail
