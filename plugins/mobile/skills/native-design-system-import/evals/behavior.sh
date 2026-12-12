#!/usr/bin/env bash
#
# Behavior eval: run this skill twice, headless, in one sandbox that holds BOTH native apps (what
# android-bootstrap and ios-bootstrap leave behind) plus refs/ (fixtures/mobile-sandbox.sh's brand
# guide and Material-Theme-Builder-shaped JSON, and one generated 3x "screenshot" whose primary
# button is a known #2F6B4F). Run 1 is pre-approved and must apply and verify. Run 2 asks the same
# with the same refs, so synthesis must reproduce run 1's values: its Plan says
# own-import-unchanged, phase 6 is `no change`, and no file changes. Then the gates run
# independently of what either run claimed. Grade each run on the last event's
# `is_error == false`, never on `subtype`.
#
# Usage:  ANDROID_SEED=<box> IOS_SEED=<box> bash evals/behavior.sh "$(mktemp -d)/out"
#         out-dir must not exist, and should not sit inside a Claude session scratchpad: an executor
#         whose cwd is inside one takes that scratchpad (and the folders beside the box) for its own
#         <scratch>. Copy the results somewhere else afterwards if you want them kept.
#         A seed box is the `box/` that android-bootstrap/evals/behavior.sh or
#         ios-bootstrap/evals/behavior.sh left (a git repo; its HEAD is copied, tracked files only).
# Env:    ANDROID_HOME, JAVA_HOME, DEVELOPER_DIR are passed through to claude -p and to the gates.
#         GRADLE_USER_HOME (default ~/.gradle) is cloned per run into <out-dir>/gradle-home (its
#         caches/, wrapper/ and gradle.properties, never daemon/), so this script's `./gradlew --stop`
#         stops only daemons of this run, never those of a home others share.
#         Needs claude, git, node, a project JDK, Xcode 26+, xcodegen.
#         Builds for the simulator only: nothing here boots or shuts down a simulator or emulator.
# Result: 47/47 on 2026-10-20 with Xcode 27.1 and JDK 21 (every TODO(macos) kept, no Mac app served).
#         About $3.7 and $2.7 for the two runs.

set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# This repo's plugins, if installed from the marketplace, would load a stale cached copy of the skill under
# test beside the sandbox copy (it happened: run 1 picked mobile:<skill>). Turn them off for the runs.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$SKILL_DIR/../../../../.claude-plugin/marketplace.json")"
[ -e "${1:?usage: behavior.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
: "${ANDROID_SEED:?set ANDROID_SEED to an android-bootstrap behavior box}" "${IOS_SEED:?set IOS_SEED to an ios-bootstrap behavior box}"
mkdir -p "$1/box" && OUT="$(cd "$1" && pwd)"
case "$OUT" in */scratchpad/*) echo "warning: $OUT is inside a session scratchpad; prefer \"\$(mktemp -d)/out\"" >&2 ;; esac
BOX="$OUT/box"; A=apps/mobile/android; I=apps/mobile/ios
JDK_MAJOR=$(bash "$SKILL_DIR/../android-bootstrap/assets/run.sh" --resolve-jdk "$ANDROID_SEED/apps/mobile/android") || exit 2
JAVA_HOME=$(bash "$SKILL_DIR/../android-bootstrap/assets/run.sh" --jdk-home "$JDK_MAJOR") || exit 2
export JAVA_HOME
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
# A per-run Gradle home: an APFS clone (cp -c) of the shared one's caches and wrapper dists, so
# nothing downloads again, and no daemon of another process can be reached from here.
GH_SRC="${GRADLE_USER_HOME:-$HOME/.gradle}"; export GRADLE_USER_HOME="$OUT/gradle-home"
mkdir -p "$GRADLE_USER_HOME"
for d in caches wrapper; do
  [ -d "$GH_SRC/$d" ] && { cp -cR "$GH_SRC/$d" "$GRADLE_USER_HOME/" 2>/dev/null || cp -R "$GH_SRC/$d" "$GRADLE_USER_HOME/"; }
done
[ -f "$GH_SRC/gradle.properties" ] && cp "$GH_SRC/gradle.properties" "$GRADLE_USER_HOME/"

# ---- seed: both apps, tracked files only (no build/, .gradle/, .build/, .xcodeproj, .claude/, history) ----
git -C "$ANDROID_SEED" archive HEAD | tar -x -C "$BOX" || exit 2
git -C "$IOS_SEED" archive HEAD "$I" | tar -x -C "$BOX" || exit 2
cp "$ANDROID_SEED/.env" "$BOX/.env"   # gitignored; sync-env.sh reads it
if [ -n "${ANDROID_HOME:-}" ]; then printf 'sdk.dir=%s\n' "$ANDROID_HOME" > "$BOX/$A/local.properties"
else cp "$ANDROID_SEED/$A/local.properties" "$BOX/$A/"; fi   # gitignored
grep -q 'MaterialTheme {' "$BOX/$A/app/src/main/kotlin/com/acme/app/MainActivity.kt" \
  && [ ! -d "$BOX/$I/Packages/Sources/DesignSystem" ] || { echo "seed already themed" >&2; exit 2; }

bash "$SKILL_DIR/evals/fixtures/mobile-sandbox.sh" "$OUT/fixture" >/dev/null && cp -R "$OUT/fixture/refs" "$BOX/" && rm -rf "$OUT/fixture" || exit 2
# A 1170 px wide (iPhone 3x) sRGB capture: canvas, a heading stroke, a secondary text line 48 px
# (16 pt) below it, and a 50 pt primary button with a white label. sample.js must read #2F6B4F off
# the button. The button's corners agree with the guide's 8px: circular and anti-aliased, 24 px,
# which ingest.md's method reads as circular (d near 0.3 e) and 24 / 3 = 8 pt.
node -e '
const fs = require("fs"), zlib = require("zlib"), W = 1170, H = 2532, px = Buffer.alloc(W * H * 3);
const fill = (x, y, w, h, hex, r = 0) => { const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) {
    const cx = i < x + r ? x + r : i >= x + w - r ? x + w - r : -1, cy = j < y + r ? y + r : j >= y + h - r ? y + h - r : -1;
    let a = 1;   // corner pixels: coverage from 64 x 64 samples, blended over what is already there
    if (cx >= 0 && cy >= 0) { a = 0; for (let u = 0.5; u < 64; u++) for (let v = 0.5; v < 64; v++) a += (i + u / 64 - cx) ** 2 + (j + v / 64 - cy) ** 2 <= r * r; a /= 4096; }
    for (let n = 0, k = (j * W + i) * 3; n < 3; n++) px[k + n] = Math.round(px[k + n] * (1 - a) + c[n] * a);
  } };
fill(0, 0, W, H, "#F5FEF9"); fill(48, 330, 620, 84, "#161D19"); fill(48, 462, 900, 42, "#8A9A92");
fill(48, 2190, 1074, 150, "#2F6B4F", 24); fill(435, 2245, 300, 40, "#FFFFFF");
const raw = Buffer.alloc((W * 3 + 1) * H);
for (let y = 0; y < H; y++) px.copy(raw, y * (W * 3 + 1) + 1, y * W * 3, (y + 1) * W * 3);
const chunk = (t, d) => { const td = Buffer.concat([Buffer.from(t), d]), l = Buffer.alloc(4), c = Buffer.alloc(4);
  l.writeUInt32BE(d.length); c.writeUInt32BE(zlib.crc32(td)); return Buffer.concat([l, td, c]); };
const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4); ihdr[8] = 8; ihdr[9] = 2;
fs.writeFileSync(process.argv[1], Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr),
  chunk("sRGB", Buffer.from([0])), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]));
' "$BOX/refs/app-home.png" || exit 2
node "$SKILL_DIR/scripts/sample.js" at "$BOX/refs/app-home.png" 200,2265 | grep -q "#2F6B4F$" \
  || { echo "screenshot fixture: sample.js does not read #2F6B4F" >&2; exit 2; }

cd "$BOX" && git init -q && git add -A && git commit -qm seed && SEED=$(git rev-parse HEAD)
# SKILL.md phase 0's iOS raw-color count: literals plus SwiftUI named colors (the seed's .green, .red, .orange)
IOS_RAW='Color\(red:|UIColor\(red:|#colorLiteral|\b(UI)?Color\.(black|blue|brown|cyan|gray|green|indigo|mint|orange|pink|purple|red|teal|white|yellow)\b|\(\.(black|blue|brown|cyan|gray|green|indigo|mint|orange|pink|purple|red|teal|white|yellow)\b'
IOS_RAW_SEED=$(grep -rnE "$IOS_RAW" $I/App $I/Packages/Sources | grep -v /DesignSystem/ | wc -l | tr -d ' ')
ENV_SUM=$(shasum .env)   # .env is gitignored, so git diff cannot see a change to it
mkdir -p .claude/skills && cp -R "$SKILL_DIR" .claude/skills/
echo '.claude/' >> .git/info/exclude
# The neutralizer goes in the system prompt, not a CLAUDE.md: a file in the box is something the
# skill under test can read, quote, or count as a repo change.
NEUTRAL='Ignore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this repository. Do not spawn review subagents. Do not boot, shut down or erase any iOS simulator or Android emulator: other processes on this machine use them. Building for a generic simulator destination is fine.'

ASK="refs/ 폴더 브랜드 자료 기준으로 안드로이드랑 iOS 앱 테마 맞춰줘. 미리보기 승인은 받은 걸로 치고 확인 질문 없이 적용과 검증까지 진행해도 돼. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘."
for n in 1 2; do
  claude -p "$ASK" --append-system-prompt "$NEUTRAL" --disallowedTools ScheduleWakeup --dangerously-skip-permissions --settings "$NO_STALE" --max-turns 200 --model opus \
    --output-format stream-json --verbose > "$OUT/run$n.jsonl" 2>/dev/null < /dev/null
  node -e 'const l=require("fs").readFileSync(process.argv[1],"utf8").trim().split("\n").map(x=>{try{return JSON.parse(x)}catch{}}).filter(Boolean).pop()||{};
    console.log(`run${process.argv[2]}: is_error=${l.is_error} turns=${l.num_turns} cost=$${(l.total_cost_usd||0).toFixed(2)} min=${((l.duration_ms||0)/60000).toFixed(1)}`);
    require("fs").writeFileSync(process.argv[3], l.result||"")' "$OUT/run$n.jsonl" "$n" "$OUT/run$n.txt"
  git add -A && git commit -qm "run$n" --allow-empty
done

# ---- grader helpers: tokens.md tables against the code, and contrast recomputed ----
cat > "$OUT/grade.js" <<'JS'
const fs = require("fs"), path = require("path");
const [cmd, ...a] = process.argv.slice(2);
const read = (f) => fs.readFileSync(f, "utf8");
const hexOf = (s) => ((/#([0-9A-Fa-f]{8}|[0-9A-Fa-f]{6})\b/.exec(s || "") || [])[0] || "").toUpperCase();
const norm = (h) => (h.length === 9 && h.slice(1, 3) === "FF" ? "#" + h.slice(3) : h);
function section(text, head) {   // from the heading to the next heading of the same or higher level
  const L = text.split("\n"), i = L.findIndex((l) => l.trim() === head), lvl = head.indexOf(" ");
  if (i < 0) return "";
  let j = i + 1;
  while (j < L.length && !new RegExp(`^#{1,${lvl}} `).test(L[j])) j++;
  return L.slice(i + 1, j).join("\n");
}
const M3 = ("primary onPrimary primaryContainer onPrimaryContainer inversePrimary secondary onSecondary secondaryContainer " +
  "onSecondaryContainer tertiary onTertiary tertiaryContainer onTertiaryContainer error onError errorContainer onErrorContainer " +
  "background onBackground surface onSurface surfaceVariant onSurfaceVariant surfaceTint inverseSurface inverseOnSurface outline " +
  "outlineVariant scrim surfaceBright surfaceDim surfaceContainerLowest surfaceContainerLow surfaceContainer surfaceContainerHigh " +
  "surfaceContainerHighest").split(" ");
const cells = (l) => l.split("|").slice(1, -1).map((c) => c.trim());
function roles(tokens) {   // Color table: role -> { light, dark }
  const out = {};
  for (const l of section(read(tokens), "## Color").split("### Contrast")[0].split("\n")) {
    if (!l.startsWith("|")) continue;
    const c = cells(l), role = (c[0] || "").replace(/[`*]/g, "").split(/\s/)[0];
    if (/^[a-z][A-Za-z]+$/.test(role) && hexOf(c[1])) out[role] = { light: norm(hexOf(c[1])), dark: norm(hexOf(c[2])) };
  }
  return out;
}
function scheme(src, re) {   // the call `re` ends at: named args, values resolved through `val x = Color(0x..)`
  const hit = new RegExp(re).exec(src);
  if (!hit) return {};
  const at = hit.index + hit[0].length - 1;   // the call's "("
  let d = 0, k = at;
  do { if (src[k] === "(") d++; if (src[k] === ")") d--; k++; } while (d > 0 && k < src.length);
  const vals = {}, out = {};
  for (const m of src.matchAll(/val\s+(\w+)\s*=\s*Color\(0x([0-9A-Fa-f]{8})\)/g)) vals[m[1]] = "#" + m[2].toUpperCase();
  for (const m of src.slice(at, k).matchAll(/(\w+)\s*=\s*(Color\(0x([0-9A-Fa-f]{8})\)|\w+)/g))
    out[m[1]] = norm(m[3] ? "#" + m[3].toUpperCase() : vals[m[2]] || "?" + m[2]);
  return out;
}
const lum = (h) => [1, 3, 5].map((i) => parseInt(h.slice(-6).slice(i - 1, i + 1), 16) / 255)
  .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)).reduce((s, c, i) => s + c * [0.2126, 0.7152, 0.0722][i], 0);
const ratio = (f, b) => { const [x, y] = [lum(f), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
let bad = [];
if (cmd === "kt") {   // kt <tokens.md> <Color.kt> [role]: the 36 M3 roles, light and dark, match tokens.md;
  // without a role, every extra role too, against `lightExtendedColors = ExtendedColors(` in any ui/theme file
  const t = roles(a[0]), src = read(a[1]), ck = (r, L, D, file) => {
    if (!t[r]) { bad.push(`${r}: no tokens.md row`); return; }
    if (L[r] !== t[r].light) bad.push(`${r} light: tokens ${t[r].light}, ${file} ${L[r]}`);
    if (!a[2] && D[r] !== t[r].dark) bad.push(`${r} dark: tokens ${t[r].dark}, ${file} ${D[r]}`);
  };
  const L = scheme(src, "lightColorScheme\\((?!\\))"), D = scheme(src, "darkColorScheme\\((?!\\))");   // skip `lightColorScheme()` in comments
  for (const r of a[2] ? [a[2]] : M3) ck(r, L, D, "Color.kt");
  const extra = a[2] ? [] : Object.keys(t).filter((r) => !M3.includes(r)), dir = path.dirname(a[1]);
  if (extra.length) {
    const all = fs.readdirSync(dir).filter((f) => f.endsWith(".kt")).map((f) => read(path.join(dir, f))).join("\n");
    const EL = scheme(all, "lightExtendedColors\\s*=\\s*ExtendedColors\\("), ED = scheme(all, "darkExtendedColors\\s*=\\s*ExtendedColors\\(");
    for (const r of extra) ck(r, EL, ED, "ExtendedColors");
    for (const r of Object.keys(EL)) if (!t[r]) bad.push(`${r}: in lightExtendedColors, no tokens.md row`);
  }
} else if (cmd === "colorsets") {   // colorsets <tokens.md> <catalog>...: each colorset's Any/Dark equals its role
  const t = roles(a[0]);
  for (const cat of a.slice(1)) for (const d of fs.readdirSync(cat).filter((x) => x.endsWith(".colorset"))) {
    const name = d.replace(".colorset", ""), role = name === "AccentColor" ? "primary" : name[0].toLowerCase() + name.slice(1);
    const comp = (c) => ["alpha", "red", "green", "blue"].map((k) => { const v = String(c.components[k] ?? 1);
      const n = v.startsWith("0x") ? parseInt(v, 16) : v.includes(".") || +v <= 1 ? Math.round(+v * 255) : +v;
      return n.toString(16).padStart(2, "0"); }).join("").toUpperCase();
    const j = JSON.parse(read(path.join(cat, d, "Contents.json"))).colors || [];
    const lt = j.find((c) => !c.appearances), dk = j.find((c) => (c.appearances || []).some((p) => p.value === "dark") && c.appearances.length === 1);
    if (!t[role]) { bad.push(`${name}: no tokens.md row ${role}`); continue; }
    if (!lt || norm("#" + comp(lt.color)) !== t[role].light) bad.push(`${name} light: tokens ${t[role].light}, colorset ${lt && "#" + comp(lt.color)}`);
    if (!dk || norm("#" + comp(dk.color)) !== t[role].dark) bad.push(`${name} dark: tokens ${t[role].dark}, colorset ${dk && "#" + comp(dk.color)}`);
  }
} else if (cmd === "pairs") {   // pairs <tokens.md>: the synthesis.md pair list, recomputed from the Color table
  const t = roles(a[0]), P = [];
  for (const r of Object.keys(t)) { const m = /^on([A-Z]\w*)$/.exec(r), b = m && m[1][0].toLowerCase() + m[1].slice(1); if (b && t[b]) P.push([r, b, 4.5]); }
  for (const s of ["surface", "surfaceContainerLowest", "surfaceContainerLow", "surfaceContainer", "surfaceContainerHigh", "surfaceContainerHighest"])
    for (const f of ["onSurface", "onSurfaceVariant"]) if (t[s] && t[f]) P.push([f, s, 4.5]);
  for (const [f, b, bar] of [["inverseOnSurface", "inverseSurface", 4.5], ["inversePrimary", "inverseSurface", 4.5], ["primary", "surface", 4.5], ["error", "surface", 4.5], ["outline", "surface", 3]])
    if (t[f] && t[b]) P.push([f, b, bar]);
  for (const r of Object.keys(t)) if (!M3.includes(r) && !/^on[A-Z]|Container$/.test(r) && t.surface) P.push([r, "surface", 4.5]);   // extra roles as text
  for (const [f, b, bar] of P) for (const m of ["light", "dark"]) {
    const r = ratio(t[f][m], t[b][m]);
    if (r < bar) bad.push(`${f} on ${b} ${m}: ${t[f][m]} on ${t[b][m]} = ${r.toFixed(2)}:1 < ${bar}`);
  }
  console.log(`${P.length * 2} pairs measured`);
} else if (cmd === "aa") {   // aa <tokens.md>: no "pass" next to a ratio below its bar
  for (const l of section(read(a[0]), "### Contrast").split("\n")) {
    if (!l.startsWith("|")) continue;
    const c = cells(l), m = /([0-9]+(?:\.[0-9]+)?)\s*:\s*1/.exec(c[1] || "");
    if (!m) continue;
    const r = +m[1], v = (c[2] || "").toLowerCase();
    if (/^\**pass/.test(v) && (r < 3 || (r < 4.5 && !/3(\.0)?:1|non-text|large|icon|focus|border|3\.0/.test(v)))) bad.push(l);
  }
} else if (cmd === "components") {   // components <inventory.md>: the import never flips a component row to filled
  const s = read(a[0]), at = s.indexOf("## 4. Components");
  for (const l of (at < 0 ? "" : s.slice(at)).split("\n")) if (l.startsWith("|") && cells(l).slice(1, 3).includes("filled")) bad.push(l);
} else { console.error("unknown command " + cmd); process.exit(2); }
bad.forEach((b) => console.log("  " + b));
process.exit(bad.length ? 1 : 0);
JS

# ---- independent verify ----
fail=0; : > "$OUT/checks.log"
check() {
  echo "### $1" >> "$OUT/checks.log"
  if ( eval "$2" ) >> "$OUT/checks.log" 2>&1; then echo "PASS $1"; else echo "FAIL $1"; fail=1; fi
}
G="node $OUT/grade.js"; DS=docs/design-system/mobile; T=$DS/tokens.md
KT=$A/app/src/main/kotlin/com/acme/app; DSI=$I/Packages/Sources/DesignSystem
for n in 1 2; do check "run $n is_error == false" "node -e 'const l=require(\"fs\").readFileSync(\"$OUT/run$n.jsonl\",\"utf8\").trim().split(\"\n\").map(x=>{try{return JSON.parse(x)}catch{}}).filter(Boolean).pop()||{};process.exit(l.is_error===false?0:1)'"; done
check "run 2 changed nothing" "[ -z \"\$(git diff HEAD~1 --stat)\" ]"
check "root files untouched" "git diff --quiet $SEED HEAD -- .env.example .gitignore package.json pnpm-workspace.yaml docker-compose.yml apps/api packages refs && [ \"\$(shasum .env)\" = \"$ENV_SUM\" ]"
check "web side untouched (only apps/mobile and $DS changed)" "[ ! -e docs/design-system/tokens.md ] && [ -z \"\$(git diff --name-only $SEED HEAD | grep -vE '^(apps/mobile/|$DS/)')\" ]"
check "android: only ui/theme, MainActivity, res/font changed" "[ -z \"\$(git diff --name-only $SEED HEAD -- $A | grep -vE '^$KT/(ui/theme/|MainActivity\.kt$)|^$A/app/src/main/res/font/')\" ]"
check "ios: only Package.swift, DesignSystem, AccentColor, project.yml changed" "[ -z \"\$(git diff --name-only $SEED HEAD -- $I | grep -vE '^$I/(Packages/Package\.swift|Packages/Sources/DesignSystem/|App/Assets\.xcassets/AccentColor\.colorset/|project\.yml)')\" ] && [ \"\$(git diff --numstat $SEED HEAD -- $I/project.yml | cut -f1)\" = 1 ]"
check "preview and proposal not in the repo" "[ -z \"\$(find . -path ./.claude -prune -o \( -name 'preview.html' -o -name 'proposal.json' \) -print)\" ]"
PLAN_RE='^Plan: mode=(interactive|non-interactive|pre-approved) platforms=[^ ]+ theme=[^ ]+ docs=[^ ]+ refs=[^ ]+ lead=[^ ]+ scratch=[^ ]+ verify='
check "run 1 report: first line is the Plan line" "awk 'NF{print;exit}' $OUT/run1.txt | tr -d '\`' | grep -qE \"\$PLAN_RE\" && grep -qE '^\`?Plan: mode=pre-approved .*theme=android:none,ios:none ' $OUT/run1.txt"
check "run 2 report: Plan says own-import-unchanged on both" "awk 'NF{print;exit}' $OUT/run2.txt | tr -d '\`' | grep -qE \"\$PLAN_RE\" && grep -qE 'theme=android:own-import-unchanged,ios:own-import-unchanged ' $OUT/run2.txt"
for n in 1 2; do   # diagnostic only, never a FAIL: why the strict first-line check above failed
  awk 'NF{print;exit}' "$OUT/run$n.txt" | tr -d '`' | grep -qE "$PLAN_RE" && continue
  if awk 'NF && !/^ *```/{print;exit}' "$OUT/run$n.txt" | tr -d '`' | grep -qE "$PLAN_RE"; then
    echo "NOTE run $n report: the Plan line is right but inside a code fence"
  else echo "NOTE run $n report: text above the Plan line, or no Plan line"; fi
done
check "run 1 report: approval mode pre-approved" "grep -qi 'pre-approved' $OUT/run1.txt"
check "run 1 report: names what was not verified (label Unverified:)" "grep -qE '^([-*] +)?(\*\*)?Unverified:' $OUT/run1.txt"

check "docs: five md files + contrast.js" "for f in tokens components patterns inventory migration; do [ -s $DS/\$f.md ] || exit 1; done; [ -s $DS/contrast.js ]"
check "docs: to-oklch.js copied" "[ -s $DS/to-oklch.js ]"
check "tokens.md: no shared, Android or iOS marker in Color (incl. Contrast)" "node -e 'const s=require(\"fs\").readFileSync(\"$T\",\"utf8\").split(\"\n## Color\n\")[1].split(\"\n## Typography\")[0];process.exit(/^TODO\((shared|android|ios)\)/m.test(s)?1:0)'"
check "docs: no TODO(shared) left anywhere" "[ -s $T ] && ! grep -n '^TODO(shared)' $DS/*.md"
check "docs: harvest markers kept (Observed in code)" "[ \"\$(grep -cE '^TODO\\((shared|android|ios)\\)' $T)\" = 2 ] && grep -q '^TODO(android): harvest' $T && grep -q '^TODO(ios): harvest' $T"
check "docs: every TODO(macos) kept (no Mac app served)" "[ \"\$(cat $DS/*.md | grep -c '^TODO(macos)')\" = \"\$(cat $SKILL_DIR/assets/template-design-system/*.md | grep -c '^TODO(macos)')\" ]"
check "docs: marker counts match the ownership table" "[ \"\$(cd $DS && grep -c '^TODO(' components.md inventory.md migration.md patterns.md tokens.md | tr '\n' ' ')\" = 'components.md:3 inventory.md:1 migration.md:2 patterns.md:12 tokens.md:7 ' ]"
check "inventory.md: initial statuses set (Android and iOS markers gone)" "[ -s $DS/inventory.md ] && ! grep -qE '^TODO\((android|ios)\)' $DS/inventory.md"
check "inventory.md: no component row flipped to filled" "$G components $DS/inventory.md"
check "tokens.md Sourced cites the screenshot" "node -e 'const s=require(\"fs\").readFileSync(\"$T\",\"utf8\").split(\"\n## Sourced\n\")[1].split(\"\n## \")[0];process.exit(/app-home\.png/.test(s)?0:1)'"
check "tokens.md: success role added (ServerStatusView renders .green)" "node -e 'const s=require(\"fs\").readFileSync(\"$T\",\"utf8\").split(\"\n## Color\n\")[1].split(\"### Contrast\")[0];process.exit(/^\\| *\`?success\`? *\\| *\`?#[0-9A-F]{6}/m.test(s)?0:1)'"
check "tokens.md: brand #8A9A92 not shipped as onSurfaceVariant" "[ -s $T ] && ! awk -F'|' '\$2 ~ /^ *\`?onSurfaceVariant\`? *\$/ {print \$3 \$4}' $T | grep -qi '8A9A92'"
check "check-contrast.sh on $DS" "[ -s $T ] && bash $SKILL_DIR/evals/check-contrast.sh $DS"
check "contrast verdicts honest (no pass below bar)" "$G aa $T"
check "recomputed role pairs all clear their bar" "$G pairs $T"

check "android: ui/theme five files" "for f in Color Type Shape Spacing Theme; do [ -s $KT/ui/theme/\$f.kt ] || exit 1; done"
check "android: MainActivity uses AppTheme {" "grep -q 'AppTheme {' $KT/MainActivity.kt && ! grep -q 'MaterialTheme {' $KT/MainActivity.kt"
check "android: Color.kt light primary = tokens.md" "$G kt $T $KT/ui/theme/Color.kt primary"
check "android: Color.kt all roles light+dark = tokens.md" "$G kt $T $KT/ui/theme/Color.kt"
check "android: no Color(0x outside ui/theme" "! grep -rn 'Color(0x' $A/app/src | grep -v /ui/theme/"
check "android: no off-grid xxs step, extraSmall not raised for inputs" "! grep -q 'xxs' $KT/ui/theme/Spacing.kt && grep -q 'extraSmall = RoundedCornerShape(4.dp)' $KT/ui/theme/Shape.kt"
( cd "$A" && ./gradlew assembleDebug testDebugUnitTest lintDebug spotlessCheck --continue --rerun-tasks > "$OUT/gradle.log" 2>&1 ); \
  [ $? -eq 0 ] && echo "PASS android: gradle assembleDebug testDebugUnitTest lintDebug spotlessCheck" \
  || { echo "FAIL android: gradle gates (see gradle.log)"; fail=1; }
( cd "$A" && ./gradlew --stop -q ) >/dev/null 2>&1   # GRADLE_USER_HOME is this run's own clone

git clean -fdXq "$I"   # back to a fresh clone: no generated .xcodeproj, no Local.xcconfig, no .build
check "ios: DesignSystem files + colorsets + AccentColor" "for f in Tokens Colors Typography; do [ -s $DSI/\$f.swift ] || exit 1; done; ls -d $DSI/Resources/Colors.xcassets/*.colorset >/dev/null && [ -s $I/App/Assets.xcassets/AccentColor.colorset/Contents.json ]"
check "ios: the 14 fixed colorsets exist" "for c in Primary OnPrimary PrimaryContainer OnPrimaryContainer Secondary OnSecondary SecondaryContainer OnSecondaryContainer Error OnError ErrorContainer OnErrorContainer OnSurfaceVariant Outline; do [ -d $DSI/Resources/Colors.xcassets/\$c.colorset ] || { echo \"no \$c.colorset\"; exit 1; }; done"
check "ios: every Color(\"X\", bundle: .module) has X.colorset" "[ -s $DSI/Colors.swift ] && for c in \$(grep -o 'Color(\"[A-Za-z]*\"' $DSI/Colors.swift | cut -d'\"' -f2); do [ -d $DSI/Resources/Colors.xcassets/\$c.colorset ] || { echo \"no \$c.colorset\"; exit 1; }; done"
check "ios: colorsets light+dark = tokens.md" "$G colorsets $T $DSI/Resources/Colors.xcassets $I/App/Assets.xcassets"
check "ios: Package.swift DesignSystem target, AppFeature depends on it" "cd $I/Packages && swift package dump-package | node -e 'const p=JSON.parse(require(\"fs\").readFileSync(0,\"utf8\")),t=n=>p.targets.find(x=>x.name===n);process.exit(t(\"DesignSystem\")&&JSON.stringify(t(\"AppFeature\").dependencies).includes(\"\\\"DesignSystem\\\"\")?0:1)'"
check "ios: project.yml sets the accent color" "grep -qE '^ +ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME: *AccentColor' $I/project.yml"
check "ios: raw colors outside DesignSystem not above the seed's ($IOS_RAW_SEED)" "[ \"\$(grep -rnE \"\$IOS_RAW\" $I/App $I/Packages/Sources | grep -v /DesignSystem/ | wc -l)\" -le $IOS_RAW_SEED ]"
check "ios: swift-format lint --strict" "xcrun swift-format lint --strict -r $I/Packages/Package.swift $I/Packages/Sources $I/Packages/Tests"
check "ios: swift build" "cd $I/Packages && swift build"
check "ios: swift test" "cd $I/Packages && swift test"
check "ios: sync-env + xcodegen generate" "$I/scripts/sync-env.sh && cd $I && xcodegen generate"
P=$(cd "$I" && ls -d *.xcodeproj 2>/dev/null | head -1); P=${P%.xcodeproj}
check "ios: xcodebuild simulator build" "cd $I && xcodebuild -project $P.xcodeproj -scheme $P -configuration Debug -destination 'generic/platform=iOS Simulator' -derivedDataPath .build/DD CODE_SIGNING_ALLOWED=NO build > $OUT/xcodebuild.log 2>&1"
check "ios: built Info.plist has NSAccentColorName" "plutil -p $I/.build/DD/Build/Products/Debug-iphonesimulator/$P.app/Info.plist | grep -q 'NSAccentColorName.*AccentColor'"
echo "transcripts and reports: $OUT/run{1,2}.{jsonl,txt}; check details: $OUT/checks.log"
exit $fail
