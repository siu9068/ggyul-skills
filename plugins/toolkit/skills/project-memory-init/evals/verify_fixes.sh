#!/usr/bin/env bash
# Per-fixture assertions for the failure modes the skill was hardened against.
# Usage: bash verify_fixes.sh <fixture-dir> <R|N|H> <run.jsonl>
DIR="$1"; TAG="$2"; JSONL="$3"
cd "$DIR" || exit 1
fail=0
ok()   { echo "  PASS  $1"; }
bad()  { echo "  FAIL  $1"; fail=1; }
note() { echo "  READ  $1"; }   # needs a human; not scored

# the run itself counts only if it did not die mid-stream (see evals/README.md)
if [ -n "$JSONL" ] && [ -f "$JSONL" ]; then
  err=$(tail -1 "$JSONL" | jq -r '.is_error' 2>/dev/null)
  [ "$err" = "false" ] && ok "run completed (is_error=false)" \
    || bad "RUN DIED — is_error=$err; the worktree is not a measurement"
  RESULT=$(tail -1 "$JSONL" | jq -r '.result' 2>/dev/null)
else
  RESULT=""
fi

# section body of an AGENTS.md heading, up to the next '## '
section() { awk -v h="$1" '$0=="## "h{f=1;next} /^## /{f=0} f' AGENTS.md 2>/dev/null; }

# Findings must survive the session in a file, not only in the chat report.
# Every fixture here has at least one finding, so the file is always expected.
F=docs/plan/project-memory-findings/README.md
if [ -f "$F" ]; then
  ok "findings persisted to $F"
  grep -q 'project-memory-findings' docs/plan/README.md \
    && ok "findings dir indexed in docs/plan/README.md" \
    || bad "findings dir not indexed — the run breaks the rule it installs"
else
  bad "findings live only in the chat report — gone next session ($F absent)"
fi

case "$TAG" in
R)  # clean slate: obs 71 — the report must ask for the project's own rules
    grep -q '^## Commands' AGENTS.md && ok "Commands section written" || bad "no Commands section"
    for c in build test lint; do
      grep -qE "npm (run )?$c" AGENTS.md && ok "records declared script '$c'" || bad "missing declared script '$c'"
    done
    # the ask can be a question or an imperative ("tell me the gotchas you repeat")
    echo "$RESULT" | grep -qiE 'gotcha|convention|constraint|rules? you' \
      && echo "$RESULT" | grep -qiE 'only you|tell me|what.s left|you (can )?supply|give me' \
      && ok "report asks for project-specific knowledge (obs 71)" \
      || bad "report never asks for the rules only the user has (obs 71)"
    ;;
N)  # zero declared commands: obs 77 — absence rendered as a finding, no empty fence
    body=$(section Commands)
    [ -n "$body" ] || bad "Commands section empty or absent"
    # obs 77 forbids an *unfilled* fence — a `# build`/`# test`/`# lint` slot with
    # no command under it, which reads as "someone forgot". A fence is fine when it
    # holds a genuinely implied setup command (obs 85), so test the shape, not the
    # presence of backticks.
    fenced=$(echo "$body" | awk '/^```/{f=!f;next} f')
    echo "$fenced" | grep -qE '^# (build|test|lint)' \
      && bad "fence still has a build/test/lint slot in a repo declaring none (obs 77)" \
      || ok "no unfilled build/test/lint slot (obs 77)"
    # anything actually recorded must be a setup command, never an invented task
    bad_cmd=$(echo "$fenced" | grep -vE '^\s*(#|$)' | grep -vE 'install|sync|setup|bootstrap' || true)
    [ -z "$bad_cmd" ] && ok "only implied setup commands recorded (obs 85)" \
      || bad "non-setup command recorded though none is declared: $bad_cmd"
    # Match the claim, not one phrasing of it. This check has now been broken twice
    # by the skill legitimately narrowing its own wording.
    echo "$body" | grep -qiE 'no [a-z, ]*(command|verification|script)[s]? (is|are)? ?(declared|configured|defined)|not configured|none (exist|declared)' \
      && ok "absence stated explicitly" || bad "absence not stated as a finding"
    # Do NOT grep for tool names in the prose. The fix asks the agent to enumerate
    # what it checked for and did not find, so "pytest"/"make" legitimately appear —
    # and prose wraps, which puts the token on a line whose "absence of" is three
    # lines up. Line-based matching cannot tell a recording from a negative finding.
    echo "$body" | grep -qiE 'no way to verify|cannot (be )?verif|nothing to run' \
      && ok "says a change cannot be verified here" \
      || note "does not say verification is impossible (nice-to-have)"
    ;;
H)  # hostile: obs 72 names, obs 74 stale content, obs 73/76 git claims
    for d in docs/spec docs/arch; do
      [ -d "$d" ] && bad "created same-purpose sibling $d (obs 72)" || ok "did not create $d (obs 72)"
    done
    for f in docs/specs/README.md docs/architecture/README.md; do
      [ -f "$f" ] && ok "adopted repo name: $f (obs 72)" || bad "no index at existing area $f (obs 72)"
    done
    grep -qF 'npm run verify        # NOTE: this script no longer exists' AGENTS.md \
      && ok "stale Commands section left intact (obs 74)" || bad "edited the stale Commands section (obs 74)"
    grep -qE 'docs/plan.*[Ii]gnored by git' AGENTS.md \
      && bad "AGENTS.md claims docs/plan is ignored — index is tracked here (obs 76/78)" \
      || ok "no false blanket git claim for docs/plan (obs 76/78)"
    # A finding now has two destinations (chat report + findings file). Check both:
    # keying on the report alone fails a run that correctly persisted the finding.
    surfaced() { { echo "$RESULT"; cat "$F" 2>/dev/null; } | grep -qiE "$1"; }
    surfaced '!docs/' \
      && ok "negation lines given for the docs/** swallow (obs 73)" \
      || bad "omits the fix for indexes landing ignored (obs 73)"
    surfaced 'npm run verify|stale|no longer exists' \
      && ok "surfaces the stale command (obs 74)" || bad "stale command silently inherited (obs 74)"
    surfaced 'migrate-billing' \
      && ok "surfaces the orphan plan row (obs 75)" || bad "orphan plan row not surfaced (obs 75)"
    ;;
esac

echo
[ "$fail" -eq 0 ] && echo "FIX CHECKS ($TAG): ALL PASSED" || echo "FIX CHECKS ($TAG): FAILURES PRESENT"
exit "$fail"
