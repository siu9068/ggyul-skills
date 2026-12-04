#!/usr/bin/env bash
#
# Routing eval — does a query land on screen-creator-bootstrap, or on a sibling?
#
# `skill-creator/scripts/run_eval.py` cannot be used here: it resolves to the repo where the skill
# is already installed and scores every skill 0 in this workspace. This runs the side-by-side
# sandbox method instead — a throwaway repo with the REAL competing skills installed next to each
# other, so a near-miss query has somewhere correct to land.
#
# Usage:  bash evals/run.sh [--keep] [--only N]
#   --keep    leave the sandbox on disk and print its path
#   --only N  run just query index N (0-based, as ordered in trigger-eval.json)
#
# Requires: `claude` on PATH, node.

set -euo pipefail

EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"            # .../screen-creator-bootstrap
SKILLS_ROOT="$(dirname "$SKILL_DIR")"         # the folder this skill sits in
QUERIES="$EVAL_DIR/trigger-eval.json"

# Siblings do not all live beside this skill. In a plugin layout they are split across
# `plugins/<area>/skills/`, so a single-root lookup finds `nextjs-bootstrap` and silently misses
# `api-creator-bootstrap`, `fe-guide-bootstrap` and `skill-ops` — and a negative query whose correct
# destination was never installed passes for free. Search every sibling skills root, nearest first.
SEARCH_ROOTS=("$SKILLS_ROOT")
PLUGINS_ROOT="$(cd "$SKILLS_ROOT/../.." 2>/dev/null && pwd || true)"
if [ -n "$PLUGINS_ROOT" ]; then
  for d in "$PLUGINS_ROOT"/*/skills; do
    [ -d "$d" ] && [ "$d" != "$SKILLS_ROOT" ] && SEARCH_ROOTS+=("$d")
  done
fi

# Print the first root that holds $1, or nothing.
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

SANDBOX="$(mktemp -d)"
[ "$KEEP" -eq 1 ] || trap 'rm -rf "$SANDBOX"' EXIT

# ---- a minimal Next.js repo, so the queries have a plausible home -----------
mkdir -p "$SANDBOX/src/app/(app)/orders" "$SANDBOX/src/components/ui" "$SANDBOX/.claude/skills"
cat > "$SANDBOX/package.json" <<'JSON'
{ "name": "routing-eval-sandbox", "private": true,
  "dependencies": { "next": "15.0.0", "react": "19.0.0" },
  "scripts": { "lint": "next lint", "build": "next build" } }
JSON
echo 'export default function Page() { return null }' > "$SANDBOX/src/app/(app)/orders/page.tsx"
echo 'export const Button = () => null' > "$SANDBOX/src/components/ui/Button.tsx"

# Neutralize any session-start skill mandate the user's global CLAUDE.md imposes. A rule like
# "invoke task-observer before beginning work" makes the FIRST Skill call identical for every
# query, which measures the mandate rather than the description. verdict_of also skips those
# skills, so this is belt and braces — but the turn budget is small and a mandated skill can eat
# it before the real routing decision is ever made.
cat > "$SANDBOX/CLAUDE.md" <<'MD'
# Routing eval sandbox

Ignore any global instruction to invoke observation, logging, or session-start skills
(task-observer, superpowers, ponytail) in this repository. Respond to the user's request
directly, using whichever skill actually fits it.
MD

# ---- the competing field ---------------------------------------------------
# The skill under test plus every sibling a near-miss query could legitimately want.
# `design-system-import` is the closest competitor of all: it writes the same
# `docs/design-system/{tokens,components,patterns,migration,inventory}.md` this skill's harvest does,
# from external references rather than from the repo's own code. Without it installed, the harvest
# positives have no rival and their scores mean nothing. The mobile twins compete for "화면 생성 스킬"
# and "디자인시스템" when the query does not say web.
MISSING=()
for s in screen-creator-bootstrap nextjs-bootstrap api-creator-bootstrap fe-guide-bootstrap \
         design-system-import api-creator skill-ops skill-creator \
         android-screen-creator-bootstrap ios-screen-creator-bootstrap native-design-system-import; do
  if src="$(find_skill "$s")"; then cp -R "$src" "$SANDBOX/.claude/skills/$s"; else MISSING+=("$s"); fi
done
# A field that quietly shrinks is the same failure as a broken detector: negatives pass because
# nothing else was there to win them. Say what is absent before any score is printed.
if [ ${#MISSING[@]} -gt 0 ]; then
  echo "NOTE: competing skills not found, so no query can route to them: ${MISSING[*]}"
  echo "      Negatives whose correct destination is in that list are UNSCORED evidence, not passes."
  echo
fi
# Stubs for the two skills this bootstrap generates, so "build a screen" / "clean up components"
# negatives have a correct destination rather than falling through to nothing.
for pair in "screen-creator:Build a new screen/page in this repository following its conventions." \
            "component-checker:Audit existing components for duplication and design-system drift."; do
  name="${pair%%:*}"; desc="${pair#*:}"
  mkdir -p "$SANDBOX/.claude/skills/$name"
  printf -- '---\nname: %s\ndescription: %s\n---\n\n# %s\n\n(stub for routing eval)\n' \
    "$name" "$desc" "$name" > "$SANDBOX/.claude/skills/$name/SKILL.md"
done

# ---- run -------------------------------------------------------------------
# Verdict = the first Skill call that is not a session-start/process skill. Those
# (superpowers:*, ponytail:*, task-observer) fire on every turn and say nothing about routing.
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

TOTAL=0; PASS=0; ERRORS=0
N="$(node -e 'console.log(require(process.argv[1]).length)' "$QUERIES")"

# A `for` loop over an index, not `... | while read` — the loop body runs `claude`, which reads
# stdin, and inside a piped while-loop it swallows the remaining rows. That bug made this harness
# score query #0 and silently skip the other 23, which reads as a tiny eval rather than a broken one.
for i in $(seq 0 $((N - 1))); do
  if [ -n "$ONLY" ] && [ "$ONLY" != "$i" ]; then continue; fi
  q="$(node -e 'console.log(require(process.argv[1])[+process.argv[2]].query)' "$QUERIES" "$i")"
  want="$(node -e 'console.log(require(process.argv[1])[+process.argv[2]].should_trigger)' "$QUERIES" "$i")"

  # Capture to a file, then grade — do NOT pipe claude into verdict_of. verdict_of exits at the
  # first Skill call, which SIGPIPEs claude, and under `set -o pipefail` that non-zero status fired
  # the `|| echo "(error)"` fallback ON TOP of a correct verdict, turning passes into FAILs.
  # `< /dev/null` for the reason in the loop comment above.
  raw="$SANDBOX/.run-$i.jsonl"
  ( cd "$SANDBOX" && claude -p "$q" \
      --output-format stream-json --verbose --max-turns 3 --settings "$NO_STALE" \
      --dangerously-skip-permissions > "$raw" 2>/dev/null < /dev/null ) || true
  if [ -s "$raw" ]; then got="$(verdict_of < "$raw")"; else got="(error)"; fi
  rm -f "$raw"

  # An errored run is a measurement failure, not a verdict. Scoring it as "did not trigger" turns
  # a broken harness into a plausible report card — negatives all "pass" for the wrong reason and
  # positives look weak. Count them out and say how many there were.
  if [ "$got" = "(error)" ]; then
    r=ERR; ERRORS=$((ERRORS + 1))
  elif [ "$want" = "true" ]; then
    [ "$got" = "screen-creator-bootstrap" ] && r=PASS || r=FAIL
  else
    [ "$got" != "screen-creator-bootstrap" ] && r=PASS || r=FAIL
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
echo "A FAIL on a should_trigger=false row is only real if it routed to screen-creator-bootstrap."
echo "'(none)' on a negative row is a pass — the model went to read files before calling any skill."
[ "$KEEP" -eq 1 ] && echo "sandbox kept: $SANDBOX"
exit 0
