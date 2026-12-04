#!/usr/bin/env bash
#
# Behavior eval for the macOS platform: run this skill twice, headless, on the real Mac app macos-bootstrap
# leaves behind plus refs/ (fixtures/mobile-sandbox.sh's brand guide and Material-Theme-Builder JSON). Run 1
# is pre-approved and must apply and verify; run 2 asks the same, so its Plan says own-import-unchanged and
# no file changes. Then the gates run independently of what either run claimed. Grade each run on the last
# event's `is_error == false`, never on `subtype`. The iOS and Android run is evals/behavior.sh.
#
# Usage:  MACOS_SEED=<macos-bootstrap behavior.sh out-dir>/box bash evals/behavior-macos.sh "$(mktemp -d)/out"
#         out-dir must not exist and should not sit inside a Claude session scratchpad (see behavior.sh).
# Env:    macOS with xcodegen and node; Xcode for the macOS build and the accent check (without it the
#         gates fall back to the Command Line Tools: swift build and an app typecheck). Needs claude, git.
# Result: 17/17 on 2026-10-19 without Xcode (macOS build, NSAccentColorName and macOS test skipped), on a
#         fresh macos-bootstrap box; run 2 was own-import-unchanged and changed nothing, and the components.md
#         and patterns.md TODO(macos) lines stayed. About $4.6 for both runs.
#         With Xcode 27.1 on 2026-10-20: 18/18, macOS build, NSAccentColorName and macOS test included. About $5.3.

set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# This repo's plugins, if installed from the marketplace, would load a stale cached copy of the skill under
# test beside the sandbox copy (it happened: run 1 picked mobile:<skill>). Turn them off for the runs.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$SKILL_DIR/../../../../.claude-plugin/marketplace.json")"
[ -e "${1:?usage: behavior-macos.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
[ -d "${MACOS_SEED:-}/apps/desktop/macos" ] || { echo "MACOS_SEED must be a macos-bootstrap behavior box" >&2; exit 2; }
mkdir -p "$1" && OUT="$(cd "$1" && pwd)"; BOX="$OUT/box"
TPL="$SKILL_DIR/assets/template-design-system/tokens.md"

# ---- seed: the Mac app, tracked files only, plus refs/ ----
mkdir -p "$BOX" && git -C "$MACOS_SEED" archive HEAD | tar -x -C "$BOX"
cp "$MACOS_SEED/.env" "$BOX/" 2>/dev/null
bash "$SKILL_DIR/evals/fixtures/mobile-sandbox.sh" "$OUT/fixture" >/dev/null && cp -R "$OUT/fixture/refs" "$BOX/" && rm -rf "$OUT/fixture" || exit 2
rm -f "$BOX/refs/screens/"* 2>/dev/null   # the fixture's screenshots are iPhone-sized; this run is about the guide and JSON
cd "$BOX" && git init -q && git add -A && git commit -qm seed && SEED=$(git rev-parse HEAD)
mkdir -p .claude/skills && cp -R "$SKILL_DIR" .claude/skills/
printf 'Ignore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this repository.\n' > CLAUDE.md
echo '.claude/' >> .git/info/exclude; echo 'CLAUDE.md' >> .git/info/exclude

ASK="refs/ 폴더의 브랜드 가이드랑 테마 JSON 기준으로 이 맥 앱(apps/desktop/macos) 디자인시스템 맞춰줘. pre-approved: 확인 질문 없이 권장 기본값으로 진행하고 assumed로 표시해. Xcode가 없으면 축소 검증으로 가. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적이고 비판적으로 짚어줘."
for n in 1 2; do
  claude -p "$ASK" --dangerously-skip-permissions --settings "$NO_STALE" --max-turns 250 --model opus \
    --output-format stream-json --verbose > "$OUT/run$n.jsonl" 2>/dev/null < /dev/null
  node -e 'const l=require("fs").readFileSync(process.argv[1],"utf8").trim().split("\n").map(x=>{try{return JSON.parse(x)}catch{}}).filter(Boolean).pop()||{};
    console.log(`run${process.argv[2]}: is_error=${l.is_error} turns=${l.num_turns} cost=$${(l.total_cost_usd||0).toFixed(2)}`);
    require("fs").writeFileSync(process.argv[3], l.result||"")' "$OUT/run$n.jsonl" "$n" "$OUT/run$n.txt"
  git add -A && git commit -qm "run$n" --allow-empty
done

# ---- independent verify ----
# maccol.js <docs dir>: every row of the tables below has a filled macOS cell (Spacing.x, Radius.x, a status)
cat > "$OUT/maccol.js" <<'JS'
const fs = require("fs"), d = process.argv[2], bad = [];
const cells = (l) => l.split("|").slice(1, -1).map((c) => c.trim());
const check = (file, from, to, want) => {
  const s = fs.readFileSync(`${d}/${file}`, "utf8"), a = s.indexOf(from), part = a < 0 ? "" : s.slice(a, to ? s.indexOf(to, a) : undefined);
  let col = -1, rows = 0;
  for (const l of part.split("\n")) {
    if (!l.startsWith("|")) { col = -1; continue; }
    const c = cells(l);
    if (col < 0) { col = c.indexOf("macOS"); if (col < 0) bad.push(`${file} ${from.trim()}: a table without a macOS column`); continue; }
    if (/^[-: |]+$/.test(l)) continue;
    rows++; if (!want.test(c[col] || "")) bad.push(`${file}: ${l}`);
  }
  if (!rows) bad.push(`${file} ${from.trim()}: no rows`);
};
check("tokens.md", "\n## Spacing", "\n## Radius", /Spacing\./);
check("tokens.md", "\n## Radius and shape", "\n## Elevation", /Radius\./);
check("inventory.md", "\n## 1. Foundation", null, /^`?(filled|partial|missing|N\/A)/);
bad.forEach((b) => console.log("  " + b)); process.exit(bad.length ? 1 : 0);
JS
fail=0; check() { if ( eval "$2" ) >/dev/null 2>&1; then echo "PASS $1"; else echo "FAIL $1"; fail=1; fi; }
M=apps/desktop/macos; S=$M/Packages/Sources/DesignSystem; DS=docs/design-system/mobile
case $(xcode-select -p) in */CommandLineTools) export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer ;; esac
XCODE=no; xcodebuild -version >/dev/null 2>&1 && XCODE=yes || unset DEVELOPER_DIR
echo "xcode: $XCODE"
check "run 2 changed nothing" "[ -z \"\$(git diff HEAD~1 --stat)\" ]"
check "refs and backend untouched" "git diff --quiet $SEED HEAD -- refs apps/api packages .env.example"
check "report records the Plan: line with macos@" "grep -q 'macos@' $OUT/run1.txt"
check "DesignSystem target, AppFeature depends on it" "grep -q 'name: \"DesignSystem\"' $M/Packages/Package.swift && grep -A3 'name: \"AppFeature\"' $M/Packages/Package.swift | grep -q DesignSystem"
check "package stays macOS only" "grep -q 'platforms: \[.macOS(.v15)\]' $M/Packages/Package.swift"
check "theme files" "[ -f $S/Colors.swift ] && [ -f $S/Tokens.swift ] && [ -f $S/Typography.swift ]"
check "brand primary #2F6B4F in a colorset" "grep -rqiE '0x2F|\"0\\.18[0-9]*\"' $S/Resources/Colors.xcassets"
check "no UIKit in the package" "! grep -rq 'import UIKit' $M/Packages/Sources"
check "accent wired in project.yml" "grep -q ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME $M/project.yml"
check "docs: no TODO(shared) left" "! grep -n '^TODO(shared)' $DS/*.md"
check "docs: TODO(ios) and TODO(android) untouched (same count as the template)" "for k in ios android; do [ \"\$(cat $DS/*.md | grep -c \"^TODO(\$k)\")\" = \"\$(cat $(dirname $TPL)/*.md | grep -c \"^TODO(\$k)\")\" ] || exit 1; done"
check "docs: no TODO(macos) left in tokens.md and inventory.md" "[ -s $DS/tokens.md ] && ! grep -n '^TODO(macos)' $DS/tokens.md $DS/inventory.md"
check "docs: TODO(macos) kept in components.md and patterns.md (the macOS screen skills')" "for f in components patterns; do [ \"\$(grep -c '^TODO(macos)' $DS/\$f.md)\" = \"\$(grep -c '^TODO(macos)' $(dirname $TPL)/\$f.md)\" ] || exit 1; done"
check "docs: macOS column filled (Spacing, Radius, every inventory table), no ### macOS block" "node $OUT/maccol.js $DS && ! grep -q '^### macOS' $DS/tokens.md"
check "contrast check" "bash $SKILL_DIR/evals/check-contrast.sh $DS"
(cd "$M" && git clean -fdXq . && ./scripts/sync-env.sh >/dev/null && xcodegen generate >/dev/null 2>&1)
if [ "$XCODE" = yes ]; then
  P=$(cd "$M" && ls -d *.xcodeproj | head -1); P=${P%.xcodeproj}; DEST="platform=macOS,arch=$(uname -m)"
  check "macOS build" "cd $M && xcodebuild -project $P.xcodeproj -scheme $P -destination '$DEST' -derivedDataPath .build/DD build"
  check "NSAccentColorName in the built Info.plist" "plutil -p $M/.build/DD/Build/Products/Debug/$P.app/Contents/Info.plist | grep -q NSAccentColorName"
  check "macOS test" "cd $M && xcodebuild -project $P.xcodeproj -scheme $P -destination '$DEST' -derivedDataPath .build/DD test"
else
  CLT=/Library/Developer/CommandLineTools/Library/Developer
  check "swift test (CLT flags)" "cd $M/Packages && swift test -Xswiftc -F$CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/Frameworks -Xlinker -rpath -Xlinker $CLT/usr/lib"
  check "App typecheck" "cd $M && xcrun swiftc -typecheck -parse-as-library -swift-version 6 -default-isolation MainActor -target $(uname -m)-apple-macos15.0 -sdk \$(xcrun --sdk macosx --show-sdk-path) -I Packages/.build/debug/Modules App/*.swift"
  echo "SKIP macOS build, NSAccentColorName, macOS test (no Xcode)"
fi
echo "transcripts and reports: $OUT/run{1,2}.{jsonl,txt}"
exit $fail
