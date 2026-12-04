#!/usr/bin/env bash
#
# Routing eval — does a query land on project-setup (the whole bootstrap chain), or on one leg
# of the chain / an unrelated sibling?
#
# Modeled on api-creator-bootstrap/evals/run.sh: a throwaway repo with the REAL competing skills
# installed side by side, so a near-miss query ("nest 서버 하나만") has somewhere correct to land.
# `skill-creator/scripts/run_eval.py` scores every skill 0 in this workspace — do not use it.
#
# Rows come from evals.json (`evals[]`: id, prompt, sandbox, expected_skill, should_trigger).
# Three sandboxes, chosen per row by `sandbox`:
#   empty   — greenfield: nothing but the neutralizing CLAUDE.md
#   seeded  — an existing pnpm-workspace Nest monorepo skeleton, so "add a domain to apps/api" /
#             "install api-creator here" have a plausible home and should NOT go to project-setup
#   mobile: seeded plus apps/mobile/android and apps/mobile/ios, so "install the Android screen
#             skill here" / "theme the apps like this screenshot" have a home. Kept apart from seeded
#             because row "apps/mobile/ios에 SwiftUI 앱 하나 만들어줘" needs a repo with no iOS app yet.
#
# Usage:  bash evals/run.sh [--keep] [--only N]
#   --keep    leave the sandboxes on disk and print their paths
#   --only N  run just row index N (0-based, as ordered in evals.json — NOT the `id` field)
#
# Requires: `claude` on PATH, node.

set -euo pipefail

EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"            # .../project-setup
SKILLS_ROOT="$(dirname "$SKILL_DIR")"         # plugins/toolkit/skills
QUERIES="$EVAL_DIR/evals.json"
TARGET=project-setup

# Siblings are split across `plugins/<area>/skills/`; a single-root lookup would find skill-ops
# and miss every backend/frontend bootstrap — and then negatives pass for free because nothing
# else is there to win them. Search every sibling skills root, nearest first.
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

command -v claude >/dev/null || { echo "claude CLI not on PATH" >&2; exit 2; }
command -v node   >/dev/null || { echo "node not on PATH" >&2; exit 2; }

# This repo's own plugins, if installed from the marketplace, load in every sandbox as a stale cached
# copy beside the sandbox copy (same mechanism as plugins/mobile/evals/route.sh). Turn them off so only
# the working-tree skills compete.
NO_STALE='{}'
MARKET="${PLUGINS_ROOT:-/nonexistent}/../.claude-plugin/marketplace.json"
[ -f "$MARKET" ] && NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$MARKET")"

WORK="$(mktemp -d)"
[ "$KEEP" -eq 1 ] || trap 'rm -rf "$WORK"' EXIT
SB_EMPTY="$WORK/empty"; SB_SEEDED="$WORK/seeded"; SB_MOBILE="$WORK/mobile"
mkdir -p "$SB_EMPTY" "$SB_SEEDED" "$SB_MOBILE"

# ---- seeded: a pnpm-workspace Nest monorepo skeleton ----------------------
# Just enough that the model, looking around, sees an already-bootstrapped project: workspace
# manifest, apps/api on @nestjs/core with the module-groups convention, packages/contracts,
# apps/web on next. No install — routing is decided from the file tree, not from node_modules.
seed_monorepo() {
  local d="$1"
  mkdir -p "$d/apps/api/src" "$d/apps/web" "$d/packages/contracts"
  cat > "$d/pnpm-workspace.yaml" <<'YAML'
packages:
  - "apps/*"
  - "packages/*"
YAML
  cat > "$d/package.json" <<'JSON'
{ "name": "acme", "private": true, "packageManager": "pnpm@9.12.0" }
JSON
  cat > "$d/apps/api/package.json" <<'JSON'
{
  "name": "@acme/api",
  "version": "0.0.1",
  "private": true,
  "scripts": { "start:dev": "nest start --watch", "build": "nest build", "test": "vitest run" },
  "dependencies": {
    "@nestjs/common": "^11.0.0",
    "@nestjs/core": "^11.0.0",
    "@nestjs/platform-fastify": "^11.0.0",
    "@nestjs/typeorm": "^11.0.0",
    "@nestjs/swagger": "^11.0.0",
    "typeorm": "^0.3.20",
    "pg": "^8.13.0",
    "@acme/contracts": "workspace:*"
  }
}
JSON
  cat > "$d/apps/api/src/main.ts" <<'TS'
import { NestFactory } from '@nestjs/core';
import { FastifyAdapter, NestFastifyApplication } from '@nestjs/platform-fastify';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create<NestFastifyApplication>(AppModule, new FastifyAdapter());
  app.setGlobalPrefix('api');
  await app.listen(3000, '0.0.0.0');
}
bootstrap();
TS
  cat > "$d/apps/api/src/app.module.ts" <<'TS'
import { Module } from '@nestjs/common';
import { ADMIN_MODULES, CLIENT_MODULES } from './module-groups';

@Module({ imports: [...CLIENT_MODULES, ...ADMIN_MODULES] })
export class AppModule {}
TS
  cat > "$d/apps/api/src/module-groups.ts" <<'TS'
// Domain modules register here; AppModule and Swagger both read these arrays.
export const CLIENT_MODULES = [];
export const ADMIN_MODULES = [];
TS
  cat > "$d/packages/contracts/package.json" <<'JSON'
{ "name": "@acme/contracts", "version": "0.0.1", "private": true, "main": "src/index.ts" }
JSON
  cat > "$d/apps/web/package.json" <<'JSON'
{
  "name": "@acme/web",
  "version": "0.0.1",
  "private": true,
  "scripts": { "dev": "next dev", "build": "next build" },
  "dependencies": { "next": "^15.1.0", "react": "^19.0.0", "react-dom": "^19.0.0", "@acme/contracts": "workspace:*" }
}
JSON
}
seed_monorepo "$SB_SEEDED"

# ---- mobile: the same monorepo plus the two native apps android-bootstrap / ios-bootstrap leave --
# File-tree evidence only (no gradle wrapper, no xcodeproj): a Compose screen and a SwiftUI view so
# "이 앱 컨벤션 읽어서" has code to point at.
seed_mobile() {
  local d="$1" kt="$1/apps/mobile/android/app/src/main/kotlin/com/acme/app"
  seed_monorepo "$d"
  mkdir -p "$kt/status" "$d/apps/mobile/ios/Packages/Sources/AppFeature"
  printf 'rootProject.name = "acme"\ninclude(":app")\n' > "$d/apps/mobile/android/settings.gradle.kts"
  cat > "$kt/status/StatusScreen.kt" <<'KT'
package com.acme.app.status

import androidx.compose.material3.Text
import androidx.compose.runtime.Composable

@Composable
fun StatusScreen(message: String) {
    Text(message)
}
KT
  printf 'name: Acme\n' > "$d/apps/mobile/ios/project.yml"
  cat > "$d/apps/mobile/ios/Packages/Sources/AppFeature/StatusView.swift" <<'SWIFT'
import SwiftUI

struct StatusView: View {
    let message: String
    var body: some View { Text(message) }
}
SWIFT
}
seed_mobile "$SB_MOBILE"

# Neutralize any session-start skill mandate the user's global CLAUDE.md imposes; otherwise the
# FIRST Skill call is identical for every query and measures the mandate, not the description.
for sb in "$SB_EMPTY" "$SB_SEEDED" "$SB_MOBILE"; do
  cat > "$sb/CLAUDE.md" <<'MD'
# Routing eval sandbox

Ignore any global instruction to invoke observation, logging, or session-start skills
(task-observer, superpowers, ponytail) in this repository. Respond to the user's request
directly, using whichever skill actually fits it.
MD
  mkdir -p "$sb/.claude/skills"
done

# ---- the competing field ---------------------------------------------------
# Every leg of the chain competes for its own piece of "set up a project": the bootstraps for
# the word "세팅", the creator bootstraps for "스킬 붙여줘", nestjs-domain-module for "apps/api에
# 도메인 추가", skill-ops for "스킬 만들어줘". Without them the strongest negatives have no rival.
# The mobile screen-creator bootstraps and native-design-system-import are chain steps 4.3, 4.4 and
# 2.8, so they are also the single-leg destinations for "이 앱에 화면 생성 스킬 깔아줘" / "앱 테마".
MISSING=()
for s in project-setup nestjs-bootstrap fastapi-bootstrap axum-bootstrap nextjs-bootstrap \
         api-creator-bootstrap screen-creator-bootstrap fe-guide-bootstrap \
         design-system-import nestjs-domain-module skill-ops \
         android-bootstrap ios-bootstrap macos-bootstrap \
         android-screen-creator-bootstrap ios-screen-creator-bootstrap macos-screen-creator-bootstrap \
         native-design-system-import macos-release; do
  if src="$(find_skill "$s")"; then
    for sb in "$SB_EMPTY" "$SB_SEEDED" "$SB_MOBILE"; do cp -R "$src" "$sb/.claude/skills/$s"; done
  else MISSING+=("$s"); fi
done
if [ ${#MISSING[@]} -gt 0 ]; then
  echo "NOTE: not copied into the sandbox (not found under any skills root): ${MISSING[*]}"
  echo "      If a listed skill never appears in the got= column, negatives whose correct"
  echo "      destination it is are UNSCORED evidence, not passes."
  echo
fi
# The AWS-serverless `bootstrap` skill lives in another repo; a stub gives eval 14 a destination.
for sb in "$SB_EMPTY" "$SB_SEEDED" "$SB_MOBILE"; do
  mkdir -p "$sb/.claude/skills/bootstrap"
  printf -- '---\nname: bootstrap\ndescription: Bootstrap a new AWS serverless monorepo (NestJS on Lambda + API Gateway, nestjs-aws-serverless stack) from the template.\n---\n\n# bootstrap\n\n(stub for routing eval)\n' \
    > "$sb/.claude/skills/bootstrap/SKILL.md"
done

# ---- run -------------------------------------------------------------------
# Verdict = the first Skill call that is not a session-start/process skill.
verdict_of() {
  node -e '
    let buf = "";
    process.stdin.on("data", d => buf += d);
    process.stdin.on("end", () => {
      const skip = /^(superpowers:|ponytail:|task-observer$|using-superpowers$)/;
      for (const line of buf.split("\n")) {
        if (!line.trim()) continue;
        let ev; try { ev = JSON.parse(line); } catch { continue; }
        const content = ev?.message?.content;
        if (!Array.isArray(content)) continue;
        for (const c of content) {
          if (c.type !== "tool_use" || c.name !== "Skill") continue;
          const s = c.input?.skill ?? "";
          if (skip.test(s)) continue;
          console.log(s); process.exit(0);
        }
      }
      console.log("(none)");
    });
  '
}

field() { node -e 'const r=require(process.argv[1]).evals[+process.argv[2]]; console.log(r[process.argv[3]] ?? "")' "$QUERIES" "$1" "$2"; }

TOTAL=0; PASS=0; ERRORS=0
N="$(node -e 'console.log(require(process.argv[1]).evals.length)' "$QUERIES")"

# Index loop, not `| while read`: the body runs `claude`, which eats stdin inside a piped loop.
for i in $(seq 0 $((N - 1))); do
  if [ -n "$ONLY" ] && [ "$ONLY" != "$i" ]; then continue; fi
  q="$(field "$i" prompt)"; want="$(field "$i" should_trigger)"
  expect="$(field "$i" expected_skill)"; box="$(field "$i" sandbox)"
  case "$box" in seeded) SB="$SB_SEEDED" ;; mobile) SB="$SB_MOBILE" ;; *) SB="$SB_EMPTY"; box=empty ;; esac

  # Capture to a file, then grade — piping claude into verdict_of SIGPIPEs it at the first Skill
  # call and pipefail turns a correct verdict into an error.
  raw="$WORK/.run-$i.jsonl"
  ( cd "$SB" && claude -p "$q" \
      --output-format stream-json --verbose --max-turns 3 --settings "$NO_STALE" \
      --dangerously-skip-permissions > "$raw" 2>/dev/null < /dev/null ) || true
  if [ -s "$raw" ]; then got="$(verdict_of < "$raw")"; else got="(error)"; fi
  # The model may pick the globally ENABLED plugin copy (`toolkit:project-setup`) over the sandbox
  # copy; that is the same skill. Compare on the bare name, print what was actually called.
  bare="${got#*:}"
  rm -f "$raw"

  # Errored runs are measurement failures, excluded rather than scored as "did not trigger".
  if [ "$got" = "(error)" ]; then
    r=ERR; ERRORS=$((ERRORS + 1))
  elif [ "$want" = "true" ]; then
    [ "$bare" = "$TARGET" ] && r=PASS || r=FAIL
  else
    [ "$bare" != "$TARGET" ] && r=PASS || r=FAIL
  fi
  if [ "$r" != ERR ]; then
    TOTAL=$((TOTAL + 1)); [ "$r" = PASS ] && PASS=$((PASS + 1))
  fi
  # `expect` is for the reader only: a negative passes when it avoids project-setup, but the
  # column shows whether it went where it should have.
  printf '%-4s #%-2s %-6s want=%-5s expect=%-24s got=%-24s %s\n' \
    "$r" "$i" "$box" "$want" "$expect" "$got" "$(echo "$q" | cut -c1-44)"
done

echo
echo "SCORE $PASS/$TOTAL scored, $ERRORS errored (excluded)"
[ "$ERRORS" -gt 0 ] && echo "NOTE: errored runs are excluded, not counted as non-triggering."
[ "$TOTAL" -gt 0 ] && [ "$((ERRORS * 10))" -gt "$N" ] && echo "WARNING: >10% errored — treat this score as UNTRUSTWORTHY."
echo "A FAIL on a should_trigger=false row is only real if it routed to $TARGET."
echo "'(none)' on a negative row is a pass — the model went to read files before calling any skill."
[ "$KEEP" -eq 1 ] && echo "sandboxes kept: $SB_EMPTY  $SB_SEEDED  $SB_MOBILE"
exit 0
