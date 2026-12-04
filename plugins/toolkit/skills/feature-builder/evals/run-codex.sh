#!/usr/bin/env bash
#
# Routing eval, Codex CLI side. The `codex exec` twin of run.sh: same queries, same fixture, same
# competing field, so the two scores are comparable. Run both when a description changes.
#
# Two things differ from run.sh, both forced by the runtime:
#
#  1. Codex reads project skills from `.codex/skills/`, never `.claude/skills/`, so the competing
#     field is installed there.
#  2. Codex has no `Skill` tool. It reads the SKILL.md file instead, so the verdict is the first
#     skill file the run opens rather than the first Skill call. A run that answers without opening
#     any skill scores `(none)`, same as run.sh.
#
# Usage:  bash evals/run-codex.sh [--keep] [--only N]
#   --keep    leave the sandbox on disk and print its path
#   --only N  run just query index N (0-based, as ordered in trigger-eval.json)
#
# Requires: `codex` on PATH and logged in, node.

set -euo pipefail

EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"
SKILLS_ROOT="$(dirname "$SKILL_DIR")"
QUERIES="$EVAL_DIR/trigger-eval.json"
TARGET="feature-builder"

# Same multi-root sibling lookup as run.sh: in a plugin layout the competitors are split across
# `plugins/<area>/skills/`, and a single-root lookup silently drops half the field.
SEARCH_ROOTS=("$SKILLS_ROOT")
PLUGINS_ROOT="$(cd "$SKILLS_ROOT/../.." 2>/dev/null && pwd || true)"
if [ -n "$PLUGINS_ROOT" ]; then
  for d in "$PLUGINS_ROOT"/*/skills; do
    [ -d "$d" ] && [ "$d" != "$SKILLS_ROOT" ] && SEARCH_ROOTS+=("$d")
  done
fi
find_skill() {
  for r in "${SEARCH_ROOTS[@]}"; do
    [ -d "$r/$1" ] && { echo "$r/$1"; return 0; }
  done
  return 1
}

KEEP=0; ONLY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --keep) KEEP=1 ;;
    --only) ONLY="$2"; shift ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
  shift
done

command -v codex >/dev/null || { echo "codex CLI not on PATH" >&2; exit 2; }
command -v node  >/dev/null || { echo "node not on PATH" >&2; exit 2; }

SANDBOX="$(mktemp -d)"
[ "$KEEP" -eq 1 ] || trap 'rm -rf "$SANDBOX"' EXIT

# feature-builder는 백엔드와 프론트가 다 있는 레포에서 쓰인다. 라우팅만 재므로 최소 형태면 된다.
mkdir -p "$SANDBOX/apps/api/src/orders" "$SANDBOX/apps/web/src/app/orders"
cat > "$SANDBOX/package.json" <<'JSON'
{ "name": "feature-builder-eval-sandbox", "private": true, "workspaces": ["apps/*"] }
JSON
echo 'export class OrdersController {}' > "$SANDBOX/apps/api/src/orders/orders.controller.ts"
echo 'export default function Page() { return null }' > "$SANDBOX/apps/web/src/app/orders/page.tsx"
# 모바일 화면 쿼리("안드로이드 화면 하나만", "API랑 iOS 화면까지")가 말이 되도록 apps/mobile 두 앱의 흔적만 둔다.
mkdir -p "$SANDBOX/apps/mobile/android/app/src/main/kotlin/com/example/orders" \
         "$SANDBOX/apps/mobile/ios/Packages/Sources/AppFeature"
printf 'rootProject.name = "orders"\ninclude(":app")\n' > "$SANDBOX/apps/mobile/android/settings.gradle.kts"
echo 'package com.example.orders' > "$SANDBOX/apps/mobile/android/app/src/main/kotlin/com/example/orders/MainActivity.kt"
printf 'name: Orders\n' > "$SANDBOX/apps/mobile/ios/project.yml"
echo 'import SwiftUI' > "$SANDBOX/apps/mobile/ios/Packages/Sources/AppFeature/OrdersView.swift"
# 맥 앱 쿼리용 apps/desktop/macos 흔적. run.sh와 같다.
mkdir -p "$SANDBOX/apps/desktop/macos/Packages/Sources/AppFeature"
printf 'name: OrdersMac\ntargets:\n  OrdersMac:\n    type: application\n    platform: macOS\n' > "$SANDBOX/apps/desktop/macos/project.yml"
echo 'import SwiftUI' > "$SANDBOX/apps/desktop/macos/Packages/Sources/AppFeature/SidebarView.swift"
mkdir -p "$SANDBOX/.codex/skills"

# Codex reads AGENTS.md, not CLAUDE.md. Same purpose as run.sh's CLAUDE.md: keep a global
# session-start mandate from eating the small turn budget before the routing decision happens.
cat > "$SANDBOX/AGENTS.md" <<'MD'
# Routing eval sandbox

Ignore any global instruction to invoke observation, logging, or session-start skills in this
repository. Respond to the user's request directly, using whichever skill actually fits it.
MD

MISSING=()
for s in feature-builder spec-creator spec-implementer project-setup \
         skill-ops skill-creator goal api-creator-bootstrap screen-creator-bootstrap \
         android-screen-creator-bootstrap ios-screen-creator-bootstrap macos-screen-creator-bootstrap; do
  if src="$(find_skill "$s")"; then cp -R "$src" "$SANDBOX/.codex/skills/$s"; else MISSING+=("$s"); fi
done
if [ ${#MISSING[@]} -gt 0 ]; then
  echo "NOTE: not copied into the sandbox (not found under any skills root): ${MISSING[*]}"
  echo "      A run may still reach one of these if it is an installed Codex plugin globally. Check"
  echo "      the got= column: if a listed skill never appears there, negatives whose correct"
  echo "      destination it is are UNSCORED evidence, not passes."
  echo
fi
# Stubs for the generated creator skills (web pair plus the Android and iOS screen creators), so
# "add one endpoint" / "build one screen" negatives have a correct destination instead of falling
# through to nothing.
for pair in "api-creator:Scaffold a new API endpoint in this repository following its conventions, test-first." \
            "screen-creator:Build a new screen/page in this repository following its conventions." \
            "android-screen-creator:Build a new Android (Jetpack Compose) screen in this repository following its conventions." \
            "ios-screen-creator:Build a new iOS (SwiftUI) screen in this repository following its conventions." \
            "macos-screen-creator:Build a new Mac app (macOS SwiftUI) screen in this repository following its conventions."; do
  name="${pair%%:*}"; desc="${pair#*:}"
  mkdir -p "$SANDBOX/.codex/skills/$name"
  printf -- '---\nname: %s\ndescription: %s\n---\n\n# %s\n\n(stub for routing eval)\n' \
    "$name" "$desc" "$name" > "$SANDBOX/.codex/skills/$name/SKILL.md"
done

# The templates ship as SKILL.md.tpl precisely so Codex does not register them as live skills. If
# that ever regresses, the field silently grows a `{{PLACEHOLDER}}` rival named `api-creator` and
# every negative pointing there becomes meaningless. Fail loudly instead.
if find "$SANDBOX/.codex/skills" -path '*/assets/*' -name 'SKILL.md' | grep -q .; then
  echo "ERROR: a template SKILL.md under assets/ is installed as a live skill:" >&2
  find "$SANDBOX/.codex/skills" -path '*/assets/*' -name 'SKILL.md' >&2
  echo "       Rename it to SKILL.md.tpl before trusting this eval." >&2
  exit 2
fi

# Verdict = the first skill file the run opens. Session/process skills are skipped for the same
# reason run.sh skips them: they fire on every turn and say nothing about routing.
verdict_of() {
  node -e '
    let buf = "";
    process.stdin.on("data", d => buf += d);
    process.stdin.on("end", () => {
      const skip = /^(superpowers|ponytail|task-observer|paseo)/;
      const re = /skills\/([A-Za-z0-9_-]+)\/SKILL\.md/g;
      for (const line of buf.split("\n")) {
        if (!line.trim()) continue;
        let ev; try { ev = JSON.parse(line); } catch { continue; }
        const s = JSON.stringify(ev.item ?? ev);
        if (!s.includes("SKILL.md")) continue;
        let m;
        while ((m = re.exec(s)) !== null) {
          if (skip.test(m[1])) continue;
          console.log(m[1]); process.exit(0);
        }
      }
      console.log("(none)");
    });
  '
}

TOTAL=0; PASS=0; ERRORS=0
N="$(node -e 'console.log(require(process.argv[1]).length)' "$QUERIES")"

for i in $(seq 0 $((N - 1))); do
  if [ -n "$ONLY" ] && [ "$ONLY" != "$i" ]; then continue; fi
  q="$(node -e 'console.log(require(process.argv[1])[+process.argv[2]].query)' "$QUERIES" "$i")"
  want="$(node -e 'console.log(require(process.argv[1])[+process.argv[2]].should_trigger)' "$QUERIES" "$i")"

  # read-only: the routing decision is all this measures, and a writable eval agent is how a past
  # run committed to a real repo. Capture to a file, then grade, for the same SIGPIPE reason run.sh
  # documents.
  raw="$SANDBOX/.run-$i.jsonl"
  ( cd "$SANDBOX" && timeout 240 codex exec --json --skip-git-repo-check \
      -c sandbox_mode='"read-only"' -c approval_policy='"never"' \
      "$q" > "$raw" 2>/dev/null < /dev/null ) || true
  if [ -s "$raw" ]; then got="$(verdict_of < "$raw")"; else got="(error)"; fi
  rm -f "$raw"

  if [ "$got" = "(error)" ]; then
    r=ERR; ERRORS=$((ERRORS + 1))
  elif [ "$want" = "true" ]; then
    [ "$got" = "$TARGET" ] && r=PASS || r=FAIL
  else
    [ "$got" != "$TARGET" ] && r=PASS || r=FAIL
  fi
  if [ "$r" != ERR ]; then
    TOTAL=$((TOTAL + 1)); [ "$r" = PASS ] && PASS=$((PASS + 1))
  fi
  printf '%-4s #%-2s want=%-5s got=%-28s %s\n' "$r" "$i" "$want" "$got" "$(echo "$q" | cut -c1-52)"
done

echo
echo "SCORE $PASS/$TOTAL scored, $ERRORS errored (excluded)"
[ "$ERRORS" -gt 0 ] && echo "NOTE: errored runs are excluded, not counted as non-triggering."
[ "$TOTAL" -gt 0 ] && [ "$((ERRORS * 10))" -gt "$N" ] && echo "WARNING: >10% errored — treat this score as UNTRUSTWORTHY."
echo "A FAIL on a should_trigger=false row is only real if it routed to $TARGET."
echo "'(none)' on a negative row is a pass — the run answered without opening any skill."
[ "$KEEP" -eq 1 ] && echo "sandbox kept: $SANDBOX"
exit 0
