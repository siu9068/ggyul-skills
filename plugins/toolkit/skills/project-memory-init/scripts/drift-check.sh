#!/usr/bin/env bash
# Project-memory drift check. Installed by project-memory-init at
# .claude/hooks/drift-check.sh and run by the SessionStart hook.
#
# Detects staleness between the code and the memory scaffold. NEVER edits
# anything — it emits findings as hook context and lets a human decide.
# Always exits 0: a hook that fails must not break the session.
#
# Scope is deliberately narrow. Only mechanical comparisons belong here —
# manifest scripts vs recorded commands, index rows vs directories, git claims
# vs probes. Anything needing judgment is the skill's job, not this script's.
set -u
cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
[ -f AGENTS.md ] || exit 0          # no scaffold installed; nothing to check

d=()          # actual drift: code and the scaffold disagree
w=()          # warnings: a check could not run, so absence of drift is unproven
emit() { d+=("$1"); }
warn() { w+=("$1"); }

# --- 1. manifest scripts vs the commands AGENTS.md records (both directions) ---
# package.json only. Other ecosystems are skipped on purpose: each manifest
# format added here is more surface to keep correct, and a wrong drift warning
# costs more than a missing one.
if [ -f package.json ]; then
  if command -v jq >/dev/null 2>&1; then
    cmds=$(sed -n '/^## Commands/,/^## /p' AGENTS.md)
    total=$(jq -r '.scripts | length' package.json 2>/dev/null || echo 0)
    # Unrecorded scripts are counted first and enumerated only below a cap.
    # Past the cap the check goes SILENT: recording an entry-point subset of a
    # large manifest is what the bootstrap's own guidance prescribes, so
    # "78 scripts unrecorded" is conformant state, not drift — and a warning
    # that fires every session about conformant state teaches everyone to
    # ignore warnings. Only a missing ## Commands section is flagged then.
    if [ -z "$cmds" ] && [ "$total" -gt 0 ]; then
      emit "package.json declares $total scripts but AGENTS.md has no ## Commands section"
    else
      unrec=0; unrec_names=""
      while read -r s; do
        if [ -n "$s" ] && ! grep -qE "(npm|pnpm|yarn) (run )?${s}\b" <<<"$cmds"; then
          unrec=$((unrec+1)); unrec_names="$unrec_names $s"
        fi
      done < <(jq -r '.scripts // {} | keys[]' package.json 2>/dev/null)
      if [ "$unrec" -gt 0 ] && [ "$unrec" -le 15 ]; then
        for s in $unrec_names; do
          emit "script '$s' is declared in package.json but not recorded in AGENTS.md"
        done
      fi
    fi
    while read -r s; do
      [ -n "$s" ] && ! jq -e --arg s "$s" '.scripts[$s]' package.json >/dev/null 2>&1 \
        && emit "AGENTS.md records '$s' but package.json no longer defines it"
    done < <(grep -oE '(npm|pnpm|yarn) run [a-zA-Z0-9:._-]+' <<<"$cmds" | awk '{print $3}' | sort -u)
  else
    warn "jq is not installed, so the manifest-vs-AGENTS.md command check was SKIPPED — install jq to enable it (index and git checks still ran)"
  fi
fi

# --- 2. plan index rows vs directories that exist ---
# Readability is checked first, and a grep *error* (exit > 1) is distinguished
# from a genuine no-match (exit 1). Without that, a broken or unreadable index
# reads as "every directory is unindexed" and the hook reports drift that does
# not exist — a false warning costs more than a missed one, because it sends an
# agent to fix something that is already correct.
if [ -r docs/plan/README.md ]; then
  while read -r t; do
    [ -n "$t" ] && [ ! -d "docs/plan/$t" ] \
      && emit "docs/plan/README.md lists '$t' but docs/plan/$t/ does not exist"
  done < <(grep -oE '^\| *[a-z0-9][a-z0-9-]+ *\|' docs/plan/README.md 2>/dev/null | tr -d '| ')
  for dir in docs/plan/*/; do
    [ -d "$dir" ] || continue
    t=$(basename "$dir")
    grep -q -- "$t" docs/plan/README.md 2>/dev/null
    [ $? -eq 1 ] && emit "docs/plan/$t/ exists but has no row in the index"
  done
fi

# --- 2b. impact map file references vs files that exist ---
# Backtick tokens that look like repo-relative file paths: contain '/', end in
# a file extension, no wildcard/URL characters. Deliberately false-negative-
# leaning — an API path (`/tenants/:id`) or glob must never read as a missing
# file, for the same false-warning reason as above.
#
# A token is only checked when its PARENT DIRECTORY exists here. Without that
# gate the check cannot tell a claim about this repo from an illustration or a
# path belonging to somewhere else, and it flags both: writing one coupling row
# that referenced another repo's `scripts/drift-check.sh`, `references/TEMPLATES.md`
# and `evals/verify_impact_format.sh` produced five findings, and the sentence
# added to warn about that produced a sixth off its own `dir/file.ext` example.
# With the gate, `docs/spec/GONE.md` is still caught — docs/spec/ exists, so the
# row is a claim about this repo and the file is genuinely missing. What is given
# up is a row naming a file in a directory that is itself gone; that shape is
# reachable from check 2c and the git probes, and the trade goes the direction
# this script always goes — a false warning costs more than a missed one.
if [ -r docs/arch/IMPACT_MAP.md ]; then
  while read -r p; do
    [ -n "$p" ] || continue
    [ -d "$(dirname "$p")" ] || continue
    [ ! -e "$p" ] \
      && emit "docs/arch/IMPACT_MAP.md references '$p' which does not exist (stale row?)"
  done < <(grep -oE '`[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)+\.[A-Za-z0-9]+`' docs/arch/IMPACT_MAP.md 2>/dev/null | tr -d '\`' | sort -u)
fi

# --- 2d. archive index rows vs archived task directories ---
# The mirror of check 2, and it exists because the failure is asymmetric: an
# unfinished archive leaves the plan index clean (the row was removed) while the
# archive index never gained its row, so check 2 sees nothing wrong. Rows here are
# markdown links, not bare slugs, so the slug is read out of the plan/<slug>/ path
# rather than the first table cell.
if [ -r docs/archive/README.md ]; then
  while read -r t; do
    [ -n "$t" ] && [ ! -d "docs/archive/plan/$t" ] \
      && emit "docs/archive/README.md lists '$t' but docs/archive/plan/$t/ does not exist"
  done < <(grep -oE 'plan/[a-z0-9][a-z0-9-]*/' docs/archive/README.md 2>/dev/null | sed 's|^plan/||; s|/$||' | sort -u)
  for dir in docs/archive/plan/*/; do
    [ -d "$dir" ] || continue
    t=$(basename "$dir")
    grep -q -- "$t" docs/archive/README.md 2>/dev/null
    [ $? -eq 1 ] && emit "docs/archive/plan/$t/ exists but has no row in the archive index"
  done
fi

# --- 2c. docs area indexes vs the documents that exist ---
# Forward direction only: a document exists but its area index never names it.
# The reverse (index names a file that is absent) is NOT checked, and that is
# measured, not cautious: the shipped docs/arch/README.md explains promotion with
# `CODE_CONVENTIONS.md` and `conventions/README.md` as prose examples, so a
# reverse check fires on a clean install of this very scaffold. Index rows are
# prose; only filenames on disk are facts.
# Capped like the manifest check, for the same reason: AGENTS.md asks indexes to
# list the *important* files, so a curated subset of a large area is conformant
# state, and a warning that fires every session about conformant state teaches
# everyone to ignore warnings. Top-level *.md only — promoted subdirectories
# (docs/<area>/<domain>/) are left alone rather than guessed at.
for a in spec arch test; do
  idx="docs/$a/README.md"
  [ -r "$idx" ] || continue
  unlisted=0; unlisted_names=""
  for f in "docs/$a"/*.md; do
    [ -e "$f" ] || continue
    b=$(basename "$f")
    [ "$b" = "README.md" ] && continue
    grep -qF "$b" "$idx" || { unlisted=$((unlisted+1)); unlisted_names="$unlisted_names $b"; }
  done
  if [ "$unlisted" -gt 0 ] && [ "$unlisted" -le 15 ]; then
    for b in $unlisted_names; do
      emit "docs/$a/$b exists but has no row in $idx"
    done
  fi
done

# --- 2e. plan Impact blocks must stay line-extractable ---
# The five-item shape exists so "nothing found" and "never looked" are told apart
# mechanically. Until this check, nothing automatic ever read a real plan's block
# — only the eval read the *template*. An unbacked promise: an agent could drop an
# item, or put a sentence between the heading and the first bullet, and the shape
# rule would notice nothing. Measured: a cold agent doing a real task produced
# excellent content in exactly that broken layout, and every check passed.
# Narrative after the five bullets is fine and stays readable; the first blank line
# is the terminator, so only narrative placed above them breaks extraction.
# project-memory-findings is a findings table, not a plan — it has no Impact block
# by design and is the one exemption.
bad_impact=0; bad_impact_names=""
for f in docs/plan/*/README.md docs/archive/plan/*/README.md; do
  [ -r "$f" ] || continue
  case "$f" in */project-memory-findings/README.md) continue ;; esac
  got=$(awk '/^## Impact/{i=1;next} i&&$0==""{exit} i{print}' "$f" 2>/dev/null \
        | sed -E 's/^- ([^:]+):.*/\1/' | paste -sd '/' -)
  if [ "$got" != "Tests/Specs/Docs/Commands/Neighbors" ]; then
    bad_impact=$((bad_impact+1)); bad_impact_names="$bad_impact_names $f"
  fi
done
if [ "$bad_impact" -gt 0 ] && [ "$bad_impact" -le 15 ]; then
  for f in $bad_impact_names; do
    emit "$f has no line-extractable Impact block (expected the 5 items directly under the heading, no blank line before or between)"
  done
fi

# --- 3. git claims vs reality ---
if git rev-parse --git-dir >/dev/null 2>&1; then
  grep -qE 'docs/plan.*[Ii]gnored by git' AGENTS.md 2>/dev/null \
    && [ -n "$(git ls-files docs/plan 2>/dev/null)" ] \
    && emit "AGENTS.md says docs/plan is git-ignored, but git tracks files there"
  for a in spec arch test; do
    [ -f "docs/$a/README.md" ] && git check-ignore -q "docs/$a/README.md" 2>/dev/null \
      && emit "docs/$a/README.md is meant to be committed but is git-ignored"
  done
fi

# clean and nothing skipped: emit nothing at all, cost no tokens
[ ${#d[@]} -eq 0 ] && [ ${#w[@]} -eq 0 ] && exit 0

# Never claim divergence on the strength of a check that did not run.
msg=""
if [ ${#d[@]} -gt 0 ]; then
  msg="project-memory drift (${#d[@]}) — code and AGENTS.md have diverged: "
  for i in "${d[@]}"; do msg+="$i; "; done
  msg="${msg}Fix what is wrong, or re-run the project-memory bootstrap for a full report. "
fi
if [ ${#w[@]} -gt 0 ]; then
  msg="${msg}project-memory drift check incomplete: "
  for i in "${w[@]}"; do msg+="$i; "; done
fi
# JSON-escape: backslash first, then double quote, then strip newlines/tabs.
esc=$(printf '%s' "$msg" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr -d '\n\t')
printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$esc"
exit 0
