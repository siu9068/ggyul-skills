#!/usr/bin/env bash
#
# Routing eval for the mobile skills: does each query in a trigger-eval.json land on its target?
#
# Same method as toolkit/skills/project-setup/evals/run.sh (skill-creator's run_eval.py scores every
# skill 0 in this workspace, do not use it): each row runs in a throwaway git repo built for that
# row's `sandbox` type, with the REAL target and its `competitors` copied into <box>/.claude/skills
# (plugins are not loaded outside this repo). Verdict = the first Skill call that is not a
# session-start skill. A positive passes on the target; a negative passes on anything else or none.
# A run that hits the timeout before any verdict is a measurement failure: excluded, listed apart.
#
# Usage:  bash plugins/mobile/evals/route.sh <trigger-eval.json> [--work DIR] [--only "3 9"]
#             [--label NAME] [--jobs N] [--keep]
#   --work   where sandboxes and raw stream-json go (default: a mktemp dir). Never inside the repo.
#   --only   space-separated row indexes (0-based) to run; default all.
#   --label  result-file prefix, so reruns do not overwrite (default r1).
#   --jobs   parallel claude runs, capped at 3 (default 3).
#   --keep   keep each row's sandbox after its run.
# Env:    ANDROID_SEED / IOS_SEED  a real bootstrapped app dir (apps/mobile/android|ios) used as the
#             base of every app-bearing sandbox; the eval fixtures' planted features are laid over it.
#             Unset: the fixture app alone.
#         GROOVY_SEED / XCODEPROJ_SEED / PODS_SEED  hand-made native repos for the native-mixed and
#             ios-pods-root sandboxes (a Groovy Android root with flavors; a repo with ios/ holding a committed
#             .xcodeproj; a CocoaPods app at the root). Required only by rows that use those sandboxes.
#         ROUTE_TIMEOUT (300), ROUTE_TURNS (6), ROUTE_MODEL (opus).
#
# Sandbox types (union of the five trigger-eval.json `sandbox_rule`s): empty, nest-monorepo,
# web-existing, web-only, android-existing, ios-existing, android-ios-existing, android-standalone,
# android-with-pair, ios-with-pair, mobile-apps, mobile-apps+refs, mobile-apps+shots,
# mobile-apps+web-ds, mobile-apps+ds, android-only+mtb, ios-only+figma, mobile-released, native-mixed,
# ios-pods-root, macos-existing, macos-ios-existing, macos-with-pair, macos-only+refs, macos-released,
# macos-with-mobile.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
MOB="$REPO/plugins/mobile/skills"

# ---------------------------------------------------------------- worker: one row
if [ "${1:-}" = "--worker" ]; then
  i="$2"
  field() { node -e 'const r=require(process.argv[1]).evals[+process.argv[2]]; console.log(String(r[process.argv[3]]))' "$EVAL" "$i" "$1"; }
  q="$(field query)"; want="$(field should_trigger)"; box="$(field sandbox)"
  run="$WORK/runs/$LABEL-$i"; raw="$WORK/raw/$LABEL-$i.jsonl"
  rm -rf "$run"; cp -R "$WORK/tpl/$box" "$run"
  t0=$(date +%s); rc=0
  ( cd "$run" && timeout --kill-after=10 "${ROUTE_TIMEOUT:-300}" claude -p "$q" --output-format stream-json \
      --verbose --max-turns "${ROUTE_TURNS:-6}" --model "${ROUTE_MODEL:-opus}" --settings "$NO_STALE" \
      < /dev/null > "$raw" 2>"$raw.err" ) || rc=$?
  secs=$(( $(date +%s) - t0 ))
  IFS=$'\t' read -r got cost seen calls < <(node "$WORK/verdict.js" "$raw" "$TARGET")
  bare="${got#*:}"
  if [ "$seen" = no ]; then r=HARNESS                          # target never offered to the model
  elif [ "$got" = NONE ] && { [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; }; then r=TIMEOUT
  elif [ "$got" = NONE ] && [ ! -s "$raw" ]; then r=ERROR
  elif [ "$want" = true ]; then [ "$bare" = "$TARGET" ] && r=PASS || r=FAIL
  else [ "$bare" != "$TARGET" ] && r=PASS || r=FAIL
  fi
  if { [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; } && [ "$r" != TIMEOUT ]; then cost=timeout; fi   # verdict came first; no result event
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$i" "$r" "$want" "$box" "$got" "$cost" "$secs" "$calls" "$q" \
    > "$WORK/rows/$LABEL-$i.tsv"
  [ "${KEEP:-0}" = 1 ] || rm -rf "$run"
  echo "$r #$i want=$want got=$got (${secs}s)"
  exit 0
fi

# ---------------------------------------------------------------- args
EVAL=""; WORK=""; ONLY=""; LABEL=r1; JOBS=3; KEEP=0
while [ $# -gt 0 ]; do
  case "$1" in
    --work) WORK="$2"; shift ;;
    --only) ONLY="$2"; shift ;;
    --label) LABEL="$2"; shift ;;
    --jobs) JOBS="$2"; shift ;;
    --keep) KEEP=1 ;;
    -*) echo "unknown flag: $1" >&2; exit 2 ;;
    *) EVAL="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")" ;;
  esac
  shift
done
[ -f "$EVAL" ] || { echo "usage: route.sh <trigger-eval.json> [flags]" >&2; exit 2; }
for c in claude node python3 rsync timeout git; do command -v "$c" >/dev/null || { echo "$c not on PATH" >&2; exit 2; }; done
[ "$JOBS" -gt 3 ] && JOBS=3
[ -n "$WORK" ] || WORK="$(mktemp -d)"
mkdir -p "$WORK" && WORK="$(cd "$WORK" && pwd -P)"
case "$WORK/" in "$(cd "$REPO" && pwd -P)/"*) echo "refusing a work dir inside the repo: $WORK" >&2; exit 2 ;; esac
mkdir -p "$WORK/tpl" "$WORK/runs" "$WORK/raw" "$WORK/rows" "$WORK/cache"
TARGET="$(node -e 'console.log(require(process.argv[1]).skill)' "$EVAL")"
N="$(node -e 'console.log(require(process.argv[1]).evals.length)' "$EVAL")"
[ -n "$ONLY" ] || ONLY="$(seq 0 $((N - 1)) | tr '\n' ' ')"

# This repo's own plugins, if installed from the marketplace, load in every sandbox as a stale cached
# copy (`frontend:screen-creator-bootstrap` beside the current sandbox copy). Turn them off so only the
# working-tree skills compete. User-level skills (~/.claude/skills: gstack ios-*, design-consultation)
# stay, as they are real competitors.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$REPO/.claude-plugin/marketplace.json")"

# verdict.js <raw.jsonl> <target>: prints verdict, cost, target-offered, all Skill calls (tab-separated)
cat > "$WORK/verdict.js" <<'JS'
const fs = require("fs");
const [raw, target] = process.argv.slice(2);
const skip = /^(using-superpowers|ponytail|task-observer)$/;
const bare = s => s.replace(/^[^:]*:/, "");
let lines = []; try { lines = fs.readFileSync(raw, "utf8").split("\n"); } catch {}
let verdict = "NONE", cost = "-", seen = "unknown", calls = [];
for (const line of lines) {
  let ev; try { ev = JSON.parse(line); } catch { continue; }
  if (ev.type === "system" && ev.subtype === "init" && Array.isArray(ev.skills))
    seen = ev.skills.some(s => bare(String(s)) === target) ? "yes" : "no";
  if (ev.type === "result" && ev.total_cost_usd != null) cost = ev.total_cost_usd.toFixed(4);
  if (ev.type !== "assistant") continue;
  for (const c of ev.message?.content ?? []) {
    if (c.type !== "tool_use" || c.name !== "Skill") continue;
    const s = String(c.input?.skill ?? "");
    calls.push(s);
    if (verdict === "NONE" && !skip.test(bare(s))) verdict = s;
  }
}
console.log([verdict, cost, seen, calls.join(",") || "-"].join("\t"));
JS

# ---------------------------------------------------------------- building blocks
# Fixture outputs, built once: they carry the planted features (orders, duplicate cards, refs/).
fixture() {   # fixture <name> <script>
  [ -d "$WORK/cache/$1" ] || bash "$2" "$WORK/cache/$1" >/dev/null
  echo "$WORK/cache/$1"
}
FX_A="$(fixture android "$MOB/android-screen-creator-bootstrap/evals/fixtures/android-sandbox.sh")"
FX_I="$(fixture ios "$MOB/ios-screen-creator-bootstrap/evals/fixtures/ios-sandbox.sh")"
FX_M="$(fixture mobile "$MOB/native-design-system-import/evals/fixtures/mobile-sandbox.sh")"
FX_MAC="$(fixture macos "$MOB/macos-screen-creator-bootstrap/evals/fixtures/macos-sandbox.sh")"

SRC_ONLY=(--exclude .git/ --exclude build/ --exclude .gradle/ --exclude .kotlin/ --exclude .build/
  --exclude .swiftpm/ --exclude DerivedData/ --exclude '*.xcodeproj' --exclude xcuserdata/
  --exclude local.properties --exclude Local.xcconfig)

app() {   # app <android|ios> <dest>: real seed sources, then the fixture's planted feature on top
  local seed fx; mkdir -p "$2"
  if [ "$1" = android ]; then seed="${ANDROID_SEED:-}"; fx="$FX_A/apps/mobile/android"; else seed="${IOS_SEED:-}"; fx="$FX_I/apps/mobile/ios"; fi
  [ -n "$seed" ] && rsync -a "${SRC_ONLY[@]}" "$seed/" "$2/"
  # The fixture's gradlew is a failing stub; keep the seed's real one when there is a seed.
  if [ -n "$seed" ]; then rsync -a "${SRC_ONLY[@]}" --exclude /gradlew "$fx/" "$2/"; else rsync -a "${SRC_ONLY[@]}" "$fx/" "$2/"; fi
}

mac() {   # mac <dest>: the macOS fixture app (macos-bootstrap's seed plus planted drift)
  mkdir -p "$1"; rsync -a "${SRC_ONLY[@]}" "$FX_MAC/apps/desktop/macos/" "$1/"
}

nest() {   # pnpm workspace root + apps/api (Nest, /ping) + packages/contracts + .env.example
  local d="$1"
  for f in pnpm-workspace.yaml package.json .env.example .gitignore; do cp "$FX_A/$f" "$d/"; done
  mkdir -p "$d/apps" "$d/packages"; cp -R "$FX_A/apps/api" "$d/apps/"; cp -R "$FX_A/packages/contracts" "$d/packages/"
}

web() {   # a Next.js app at apps/web with src/styles/globals.css
  local w="$1/apps/web"; mkdir -p "$w/src/app" "$w/src/styles" "$w/src/components"
  echo '{"name":"web","private":true,"scripts":{"dev":"next dev","build":"next build"},"dependencies":{"next":"^16.0.0","react":"^19.2.0","react-dom":"^19.2.0","tailwindcss":"^4.1.0"}}' > "$w/package.json"
  printf 'import "../styles/globals.css";\n\nexport default function RootLayout({ children }: { children: React.ReactNode }) {\n  return (<html lang="ko"><body>{children}</body></html>);\n}\n' > "$w/src/app/layout.tsx"
  printf 'import { OrderCard } from "../components/order-card";\n\nexport default function Page() {\n  return <main className="p-6"><OrderCard title="First order" total={1200} /></main>;\n}\n' > "$w/src/app/page.tsx"
  printf 'export function OrderCard({ title, total }: { title: string; total: number }) {\n  return <div className="rounded-xl bg-[#f3f5f9] p-4"><h3 className="text-[#1e88e5]">{title}</h3><p>{total}</p></div>;\n}\n' > "$w/src/components/order-card.tsx"
  printf '@import "tailwindcss";\n\n:root {\n  --background: #ffffff;\n  --foreground: #171717;\n}\n\nbody { background: var(--background); color: var(--foreground); }\n' > "$w/src/styles/globals.css"
}

refs() {   # refs <dest> <brand|mtb|shots|figma>...
  local d="$1"; shift; mkdir -p "$d/refs"
  for k in "$@"; do case "$k" in
    brand) cp "$FX_M/refs/brand.md" "$d/refs/" ;;
    mtb) cp "$FX_M/refs/material-theme.json" "$d/refs/" ;;
    shots) mkdir -p "$d/refs/screens"
      python3 -I -c '
import struct, sys, zlib
def png(path, rgb, w=90, h=195):
    row = b"\x00" + bytes(rgb) * w
    chunk = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(row * h)) + chunk(b"IEND", b""))
png(sys.argv[1] + "/home.png", (47, 107, 79)); png(sys.argv[1] + "/detail.png", (245, 254, 249))' "$d/refs/screens" ;;
    figma) cat > "$d/refs/tokens.json" <<'JSON'
{
  "color": {
    "primary": { "$type": "color", "$value": "#2F6B4F" },
    "on-primary": { "$type": "color", "$value": "#FFFFFF" },
    "surface": { "$type": "color", "$value": "#F5FEF9" },
    "on-surface": { "$type": "color", "$value": "#161D19" },
    "error": { "$type": "color", "$value": "#B3261E" }
  },
  "spacing": { "sm": { "$type": "dimension", "$value": "8px" }, "md": { "$type": "dimension", "$value": "16px" } },
  "radius": { "button": { "$type": "dimension", "$value": "8px" }, "card": { "$type": "dimension", "$value": "16px" } }
}
JSON
    ;;
  esac; done
}

web_ds() {   # a filled web docs/design-system/tokens.md
  mkdir -p "$1/docs/design-system"
  printf '# Design tokens (web)\n\n| token | value | use |\n|---|---|---|\n| --color-primary | #2F6B4F | primary actions |\n| --color-surface | #FFFFFF | page background |\n| --color-text | #161D19 | body text |\n| --space-4 | 16px | screen margin |\n| --radius-card | 16px | cards |\n| --radius-button | 8px | buttons, inputs |\n' > "$1/docs/design-system/tokens.md"
}

mobile_ds() {   # what native-design-system-import leaves: theme files, DesignSystem target, docs
  local d="$1" t="$1/apps/mobile/android/app/src/main/kotlin/com/acme/app/ui/theme" s="$1/apps/mobile/ios/Packages/Sources/DesignSystem"
  mkdir -p "$t" "$s" "$d/docs/design-system/mobile"
  printf 'package com.acme.app.ui.theme\n\nimport androidx.compose.ui.graphics.Color\n\nval Primary = Color(0xFF2F6B4F)\nval OnPrimary = Color(0xFFFFFFFF)\nval Surface = Color(0xFFF5FEF9)\nval OnSurface = Color(0xFF161D19)\n' > "$t/Color.kt"
  printf 'package com.acme.app.ui.theme\n\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.lightColorScheme\nimport androidx.compose.runtime.Composable\n\n@Composable\nfun AcmeTheme(content: @Composable () -> Unit) {\n    MaterialTheme(colorScheme = lightColorScheme(primary = Primary, onPrimary = OnPrimary, surface = Surface, onSurface = OnSurface), content = content)\n}\n' > "$t/Theme.kt"
  printf 'import SwiftUI\n\npublic enum DS {\n    public enum Color { public static let primary = SwiftUI.Color("Primary", bundle: .module) }\n    public enum Spacing { public static let sm: CGFloat = 8; public static let md: CGFloat = 16 }\n    public enum Radius { public static let button: CGFloat = 8; public static let card: CGFloat = 16 }\n}\n' > "$s/Tokens.swift"
  perl -pi -e 's/^(\s*)\.target\(name: "Core"\),/$&\n$1.target(name: "DesignSystem"),/' "$1/apps/mobile/ios/Packages/Package.swift"
  perl -pi -e 's/^(\s*)MaterialTheme \{/$1AcmeTheme {/' "$1/apps/mobile/android/app/src/main/kotlin/com/acme/app/MainActivity.kt"
  printf '# Mobile design system\n\nSource: refs/brand.md (applied). Android: ui/theme (AcmeTheme). iOS: Packages/Sources/DesignSystem (DS).\n\n| role | light | dark |\n|---|---|---|\n| primary | #2F6B4F | #96D4B3 |\n| surface | #F5FEF9 | #0E1511 |\n| onSurface | #161D19 | #DCE5DF |\n\nSpacing: 4pt grid, sm 8, md 16. Radius: button 8, card 16.\n' > "$d/docs/design-system/mobile/tokens.md"
}

released() {   # what mobile-release leaves: Fastfile with a TODO CONFIG, RELEASE.md, the two workflows
  bash "$MOB/mobile-release/scripts/render.sh" "$1" MOBILE_DIR=apps/mobile PLATFORMS=android,ios \
    ANDROID_DIR=android ANDROID_MODULE=app ANDROID_DEV_VARIANT=dev ANDROID_STAGING_VARIANT=staging ANDROID_PROD_VARIANT=release \
    ANDROID_DEV_ID=com.acme.app.dev ANDROID_STAGING_ID=com.acme.app.staging ANDROID_ID=com.acme.app ANDROID_API_FIELD=API_BASE_URL \
    JAVA_VERSION=21 IOS_DIR=ios IOS_PROJECT=ios/AcmeApp.xcodeproj IOS_WORKSPACE= IOS_SCHEME=AcmeApp IOS_TARGET=AcmeApp \
    IOS_XCODEGEN=yes IOS_COCOAPODS=no IOS_DEV_CONFIG=Dev IOS_STAGING_CONFIG=Staging IOS_PROD_CONFIG=Release \
    IOS_DEV_ID=com.acme.app.dev IOS_STAGING_ID=com.acme.app.staging IOS_ID=com.acme.app IOS_API_KEY=API_BASE_URL \
    XCODE_APP=Xcode_26.5.app APP_NAME=Acme APP_SLUG=acme "CRON=17 3 * * *" TIMEZONE=Asia/Seoul \
    "SCHEDULE=03:17 (Asia/Seoul)" TAG_PREFIX=mobile-v GROUP_DEV=devs GROUP_STAGING=qa > /dev/null
}

mac_released() {   # what macos-release leaves: Fastfile, RELEASE.md, the workflow
  bash "$MOB/macos-release/scripts/render.sh" "$1" MACOS_DIR=apps/desktop/macos PROJECT=AcmeDesk.xcodeproj SCHEME=AcmeDesk \
    TARGET=AcmeDesk APP_ID=com.acme.desk "APP_NAME=Acme Desk" TAG_PREFIX=macos-v XCODE_APP=Xcode_26.5.app API_KEY=API_BASE_URL > /dev/null
}

native() {   # native <seed var> <dest>: a hand-made repo's sources, committed .xcodeproj included
  local seed="${!1:-}"
  [ -d "$seed" ] || { echo "$1 is not set to a directory (needed by this sandbox type)" >&2; exit 2; }
  mkdir -p "$2"; rsync -a --exclude .git/ --exclude build/ --exclude .gradle/ --exclude .kotlin/ --exclude .build/ \
    --exclude DerivedData/ --exclude xcuserdata/ --exclude Pods/ --exclude local.properties "$seed/" "$2/"
}

pair() {   # pair <android|ios> <dest>: the two skills the screen-creator bootstrap would have generated
  local p="$1" b="$MOB/$1-screen-creator-bootstrap/assets" k
  for k in screen-creator component-checker; do
    local tpl="$b/template/SKILL.md.tpl" phrases='"화면 추가해줘", "새 화면 만들어줘", "add a screen"'
    [ "$k" = component-checker ] && { tpl="$b/template-component-checker/SKILL.md.tpl"; phrases='"중복 컴포넌트 찾아줘", "공통 컴포넌트로 합쳐줘", "audit our components"'; }
    mkdir -p "$2/.claude/skills/$p-$k"
    { awk 'NR==1{print; next} {print} /^---$/{exit}' "$tpl" | sed "s/{{TRIGGER_PHRASES}}/$phrases/; s/{{CHECKER_TRIGGER_PHRASES}}/$phrases/"
      printf '\n# %s-%s\n\nGenerated by %s-screen-creator-bootstrap for this repo (routing-eval stub).\n' "$p" "$k" "$p"
    } > "$2/.claude/skills/$p-$k/SKILL.md"
  done
}

# The competing field: the target plus every repo skill named in `competitors`.
SKILLS=("$TARGET")
for tok in $(node -e 'console.log(require(process.argv[1]).competitors)' "$EVAL" | grep -oE '[a-z][a-z0-9:-]+'); do
  tok="${tok#*:}"; [ -n "$(ls -d "$REPO"/plugins/*/skills/"$tok" 2>/dev/null)" ] && SKILLS+=("$tok")
done
SKILLS=($(printf '%s\n' "${SKILLS[@]}" | sort -u))

build() {   # build <type> <dest>
  local t="$1" d="$2" a="$2/apps/mobile/android" i="$2/apps/mobile/ios" m="$2/apps/desktop/macos"
  mkdir -p "$d/.claude/skills"
  case "$t" in
    empty) ;;
    nest-monorepo|web-existing|web-only) nest "$d"; web "$d" ;;
    android-existing) nest "$d"; web "$d"; app android "$a" ;;
    ios-existing) nest "$d"; web "$d"; app ios "$i" ;;
    android-ios-existing) nest "$d"; web "$d"; app android "$a"; app ios "$i" ;;
    android-standalone) app android "$d" ;;
    android-with-pair) nest "$d"; web "$d"; app android "$a"; pair android "$d" ;;
    ios-with-pair) nest "$d"; web "$d"; app ios "$i"; pair ios "$d" ;;
    mobile-apps) nest "$d"; app android "$a"; app ios "$i" ;;
    mobile-apps+refs) nest "$d"; app android "$a"; app ios "$i"; refs "$d" brand mtb ;;
    mobile-apps+shots) nest "$d"; app android "$a"; app ios "$i"; refs "$d" shots ;;
    mobile-apps+web-ds) nest "$d"; app android "$a"; app ios "$i"; web "$d"; web_ds "$d" ;;
    mobile-apps+ds) nest "$d"; app android "$a"; app ios "$i"; mobile_ds "$d" ;;
    android-only+mtb) nest "$d"; app android "$a"; refs "$d" mtb ;;
    ios-only+figma) nest "$d"; app ios "$i"; refs "$d" figma ;;
    mobile-released) nest "$d"; app android "$a"; app ios "$i"; released "$d" ;;
    native-mixed) native GROOVY_SEED "$d/android"; native XCODEPROJ_SEED "$d.x"; mv "$d.x/ios" "$d/ios"; rm -rf "$d.x" ;;
    ios-pods-root) native PODS_SEED "$d" ;;
    macos-existing) nest "$d"; web "$d"; mac "$m" ;;
    macos-ios-existing) nest "$d"; web "$d"; app ios "$i"; mac "$m" ;;
    macos-with-pair) nest "$d"; web "$d"; mac "$m"; pair macos "$d" ;;
    macos-only+refs) nest "$d"; mac "$m"; refs "$d" brand mtb ;;
    macos-released) nest "$d"; mac "$m"; mac_released "$d" ;;
    macos-with-mobile) nest "$d"; app android "$a"; app ios "$i"; released "$d"; mac "$m" ;;
    *) echo "unknown sandbox type: $t" >&2; exit 2 ;;
  esac
  printf '# Routing eval sandbox\n\nIgnore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this repository.\n' > "$d/CLAUDE.md"
  for s in "${SKILLS[@]}"; do cp -R "$(ls -d "$REPO"/plugins/*/skills/"$s" | head -1)" "$d/.claude/skills/$s"; done
  ( cd "$d" && git init -q && git add -A && git -c user.email=eval@example.invalid -c user.name=eval commit -qm "sandbox: $t" )
}

for t in $(for i in $ONLY; do node -e 'console.log(require(process.argv[1]).evals[+process.argv[2]].sandbox)' "$EVAL" "$i"; done | sort -u); do
  [ -d "$WORK/tpl/$t" ] || build "$t" "$WORK/tpl/$t"
done

echo "target=$TARGET  installed=${SKILLS[*]}"
echo "work=$WORK  rows=$(echo $ONLY | wc -w | tr -d ' ')  jobs=$JOBS  label=$LABEL"

# ---------------------------------------------------------------- run
export EVAL WORK TARGET LABEL KEEP NO_STALE
printf '%s\n' $ONLY | xargs -P "$JOBS" -I{} bash "$HERE/route.sh" --worker {}

# ---------------------------------------------------------------- report
echo
printf '%-7s %-3s %-5s %-20s %-36s %-8s %s\n' RESULT '#' WANT SANDBOX GOT COST QUERY
P=0; PT=0; NG=0; NT=0; TO=""; COST=0
for i in $ONLY; do
  [ -f "$WORK/rows/$LABEL-$i.tsv" ] || { echo "MISSING #$i (worker died)"; TO="$TO #$i(MISSING)"; continue; }
  IFS=$'\t' read -r idx r want box got cost secs calls q < "$WORK/rows/$LABEL-$i.tsv"
  printf '%-7s %-3s %-5s %-20s %-36s %-8s %s\n' "$r" "$idx" "$want" "$box" "$got" "$cost" "$(echo "$q" | cut -c1-70)"
  case "$cost" in [0-9]*) COST="$(echo "$COST + $cost" | bc)" ;; esac
  case "$r" in
    PASS|FAIL) if [ "$want" = true ]; then PT=$((PT + 1)); [ "$r" = PASS ] && P=$((P + 1)); else NT=$((NT + 1)); [ "$r" = PASS ] && NG=$((NG + 1)); fi ;;
    *) TO="$TO #$idx($r)" ;;
  esac
done
echo
echo "SUMMARY $TARGET [$LABEL]: positives $P/$PT, negatives $NG/$NT, excluded:${TO:- none}, cost \$$COST"
