#!/usr/bin/env bash
#
# Every stated contrast ratio must be recomputable — and must be right.
#
# Why this exists as a script rather than a sentence: the rule "measure, never estimate" was written
# into tokens.md, logged as an observation, and actioned. One day later the next author wrote
# "#6b7280 → ~4.2:1, fails AA" into a fixture header. It is 4.83:1 and it passes. The rule was present,
# recent, and in a file that author had read in the same session. Prose intercepts *reading*; someone
# writing a new claim is not reading. So the rule became this.
#
# The check enforces a second rule that makes the first one possible: **a ratio must carry its color
# pair on the same line.** A bare "4.5:1" cannot be verified by this script, by a reviewer, or by the
# person who wrote it six weeks later — so an unverifiable ratio is itself the defect, and is reported.
#
# Usage:  bash evals/check-contrast.sh [path ...]     (default: the design-system template + fixtures)
# Exit 0 if every ratio checks out, 1 otherwise.

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(dirname "$HERE")"
CONTRAST="$SKILL/assets/template-design-system/contrast.js"

command -v node >/dev/null || { echo "node not on PATH" >&2; exit 2; }
[ -f "$CONTRAST" ] || { echo "contrast.js not found at $CONTRAST" >&2; exit 2; }

# Self-check: an oklch pair grades like a hex pair, and each ratio on a line takes the pair nearest it.
if [ "${1:-}" = "--selftest" ]; then
  T="$(mktemp -d)"
  printf '%s\n' '`oklch(0.705 0.015 286.067)` on `#ffffff` = 2.62:1, and `#6b7280` on `#ffffff` = 4.83:1' \
                 '`#9ca3af` on `#ffffff` measures 2.54:1' '`oklch(1 0 0 / 15%)` on `oklch(0.21 0.006 285.885)` = 1.59:1' > "$T/good.md"
  printf '%s\n' '`oklch(0.552 0.016 285.938)` on `#ffffff` = 2.60:1' > "$T/bad.md"
  printf '%s\n' '`#123456` fails at 7.77:1' '`#6b7280` on `#ffffff` = 4.83:1' > "$T/borrow.md"
  printf '%s\n' '`#ff00aa` … class on the same cell; `#ff00aa` on `#ffffff` = 3.60:1' >> "$T/good.md"
  G="$(bash "$0" "$T/good.md" 2>&1)"; GRC=$?; bash "$0" "$T/bad.md" >/dev/null 2>&1; BRC=$?
  B="$(bash "$0" "$T/borrow.md" 2>&1)"; rm -rf "$T"
  [ "$GRC" -eq 0 ] && [ "$BRC" -ne 0 ] && printf '%s' "$G" | grep -q '5/5 verified' \
    && printf '%s' "$B" | grep -q 'borrow.md:1  states 7.77:1 and nothing' && ! printf '%s' "$B" | grep -q WRONG \
    && { echo "selftest: pass"; exit 0; }
  echo "selftest: FAIL"; printf '%s\n' "$G"; exit 1
fi

if [ $# -gt 0 ]; then TARGETS=("$@")
else TARGETS=("$SKILL/assets/template-design-system" "$SKILL/evals/fixtures" "$SKILL/references"); fi

FAILED=0; CHECKED=0; SKIPPED=0
DEFERRED="$(mktemp)"; VERIFIED="$(mktemp)"
trap 'rm -f "$DEFERRED" "$VERIFIED"' EXIT

# `2.54:1`, `4.83 : 1`, `~4.2:1` — the tilde is caught too, since "approximately" is the tell of an
# estimate and is exactly what this is here to stop.
RATIO_RE='~?[0-9]+(\.[0-9]+)?[[:space:]]*:[[:space:]]*1'

# One segment per ratio on a line: from the end of the previous ratio to the start of the next, so a
# line stating two pairs grades each ratio against its own pair, never the line's first one.
segments() {
  printf '%s\n' "$1" | awk -v re="$RATIO_RE" '{
    s = $0; n = 0; pos = 0
    while (match(s, re)) { n++; st[n] = pos + RSTART; en[n] = pos + RSTART + RLENGTH - 1; pos = en[n]; s = substr(s, RSTART + RLENGTH) }
    en[0] = 0; st[n + 1] = length($0) + 1
    for (k = 1; k <= n; k++) print substr($0, en[k - 1] + 1, st[k + 1] - en[k - 1] - 1)
  }'
}
# An oklch(...) value is a color exactly like a hex. It is swapped for a `#okN` placeholder while pairing,
# so the hex-shaped pairing below works unchanged, and swapped back before contrast.js measures it.
ok_sub() {
  local t="$1" v i=0
  while IFS= read -r v; do
    i=$((i + 1)); [ -n "$v" ] && t="${t/"$v"/#ok$i}"
  done <<< "$OKS"
  printf '%s' "$t"
}
ok_val() { case "$1" in '#ok'*) printf '%s\n' "$OKS" | sed -n "${1#\#ok}p" ;; *) printf '%s' "$1" ;; esac; }

while IFS= read -r hit; do
  file="${hit%%:*}"; rest="${hit#*:}"; line="${rest%%:*}"; full="${rest#*:}"

  # contrast.js is the verifier this script calls. Scanning it would have the tool grade its own
  # doc-comment examples, which proves nothing about the documents that quote it.
  case "$file" in *contrast.js) continue ;; esac

  NEXT="$(sed -n "$((line + 1)),$((line + 2))p" "$file" 2>/dev/null || true)"
  OKS="$(printf '%s\n%s' "$full" "$NEXT" | grep -oiE 'oklch\([[:space:]]*\.?[0-9][^)]*\)' || true)"   # a real value, not `oklch(...)` in prose
  while IFS= read -r text; do
  text="$(ok_sub "$text")"
  ratio="$(printf '%s' "$text" | grep -oE "$RATIO_RE" | head -1 | tr -d ' ~')"
  ratio="${ratio%:1}"

  # 4.5:1, 3:1 and 7:1 are the WCAG thresholds themselves — a standard being quoted, not a claim
  # about a pair. Skipping them by VALUE rather than by the phrasing around them means the skip
  # cannot be defeated by rewording the sentence.
  case "$ratio" in 4.5|3|7) continue ;; esac
  # Two hex colors on the same line, in the order (foreground, background).
  # `sed -n Np` rather than `mapfile`: macOS ships bash 3.2, where mapfile does not exist. Under
  # `set -u` its absence left the array unbound, and the script reported "1/1 verified" and exited 0
  # while printing two errors — a checker failing open, which is the only way a checker can be worse
  # than no checker at all.
  # Prefer the explicit "<fg> on <bg>" phrasing, because a row routinely names a color three times —
  # once in its own cell, then again in the sentence that states the ratio:
  #   | `#9ca3af` | 4 files | do not promote | `#9ca3af` on `#ffffff` measures 2.54:1 |
  # Taking the first two hexes there yields `#9ca3af` on `#9ca3af` = 1.00:1, and the script reports a
  # WRONG ratio for a document that is entirely correct. A checker that fails valid input is worse
  # than one that misses invalid input: it teaches people to ignore it.
  # Look at this line AND the next one. Prose in these files wraps at 100 columns, and "`#9ca3af` text
  # at 2.54:1 on `#ffffff`" is long enough that the pair routinely straddles the break. Demanding the
  # ratio and both colors share one physical line would make the rule fight the file's own formatting,
  # and the author would "fix" it by reflowing sentences to please a grep. Two lines is the window.
  # Precedence matters: the line that STATES the ratio owns its pair. Widening to the next line first
  # made a row borrow the neighbouring row's colors — two adjacent option bullets, each with its own
  # measured pair, and the checker graded the first against the second's colors. Only reach for the
  # next line when this one genuinely cannot answer.
  # "…`#6b7280` (gray-500, the next step on the same ramp), measured 4.83:1 on `#ffffff`…" — a real
  # generated row puts a lot of prose between the two colors, so a tight distance bound silently fails
  # to find the explicit pair and falls back to first-two-hexes, which on a row that also cites the
  # OLD value grades the new color against the old one. Allow real sentence distance.
  # First choice: an ADJACENT "<color> on <color>" (only backticks and spaces around the `on`), the one
  # nearest before the ratio, else the first after it. Prose uses "on" freely ("class on the same cell"),
  # so the loose form below, with prose allowed between, is only the fallback when no adjacent pair exists.
  pair_from() {
    local t adj='#([0-9a-f]{3,6}|ok[0-9]+)[`[:space:]]+on[`[:space:]]+#([0-9a-f]{3,6}|ok[0-9]+)' p
    t="$(printf '%s' "$1" | tr '\n' ' ')"
    p="$(printf '%s\n' "$t" | awk -v r="$RATIO_RE" '{ print (match($0, r) ? substr($0, 1, RSTART - 1) : $0) }' | grep -oiE "$adj" | tail -1)"
    [ -n "$p" ] || p="$(printf '%s\n' "$t" | awk -v r="$RATIO_RE" '{ if (match($0, r)) print substr($0, RSTART) }' | grep -oiE "$adj" | head -1)"
    [ -n "$p" ] || p="$(printf '%s' "$t" \
      | grep -oiE '#([0-9a-f]{3,6}|ok[0-9]+)[^#]{0,120}\bon\b[^#]{0,40}#([0-9a-f]{3,6}|ok[0-9]+)' | head -1)"
    printf '%s' "$p"
  }
  hexes_from() { printf '%s' "$1" | tr '\n' ' ' | grep -oiE '#[0-9a-f]{6}\b|#[0-9a-f]{3}\b|#ok[0-9]+\b'; }

  AMBIGUOUS=0
  HEXES="$(hexes_from "$(pair_from "$text")")"
  if [ -z "$HEXES" ]; then
    ALL="$(hexes_from "$text")"
    N_ALL="$(printf '%s\n' "$ALL" | grep -c . || true)"
    # Exactly two colors and no explicit "X on Y" is still unambiguous — there is only one pair to
    # mean. THREE or more without the phrasing is not: a row that cites the value it replaced names
    # the old color, the new one, and the background, and any guess among them is a coin flip
    # reported as a verdict. Grading those produced a confident WRONG on a document whose numbers
    # were all correct — and a checker with a false-positive rate gets switched off, which costs
    # more than the misses it was built to prevent.
    if [ "$N_ALL" -ge 3 ]; then AMBIGUOUS=1; fi
    HEXES="$ALL"
  fi
  if [ "$AMBIGUOUS" -eq 0 ] && [ "$(printf '%s\n' "$HEXES" | grep -c .)" -lt 2 ]; then
    # This line alone is short of a pair. Prose here wraps at 100 columns and "`#9ca3af` text at
    # 2.54:1 on `#ffffff`" is longer than that, so the pair legitimately straddles the break.
    window="$text
$(ok_sub "$NEXT")"
    W="$(hexes_from "$(pair_from "$window")")"
    if [ -z "$W" ]; then
      W="$(hexes_from "$window")"
      [ "$(printf '%s\n' "$W" | grep -c . || true)" -ge 3 ] && AMBIGUOUS=1
    fi
    # The next line may only COMPLETE this line's pair, never replace it: a pair that leaves out the
    # color this line names belongs to the next row, so the ratio stays incomplete (deferred below).
    if [ -n "$HEXES" ] && ! printf '%s\n' "$W" | sed -n 1,2p | grep -qxF -f <(printf '%s\n' "$HEXES"); then
      W="$HEXES"; AMBIGUOUS=0
    fi
    HEXES="$W"
  fi

  if [ "$AMBIGUOUS" -eq 1 ]; then
    CHECKED=$((CHECKED + 1)); SKIPPED=$((SKIPPED + 1))
    echo "AMBIGUOUS     ${file#$SKILL/}:$line  ${ratio}:1 names 3+ colors with no \"X on Y\" — not graded"
    echo "              → write \`<fg>\` on \`<bg>\` if you want this one checked"
    continue
  fi
  col1="$(ok_val "$(printf '%s\n' "$HEXES" | sed -n 1p)")"
  col2="$(ok_val "$(printf '%s\n' "$HEXES" | sed -n 2p)")"

  CHECKED=$((CHECKED + 1))
  # Identical colors always measure 1.00:1, so this is never a real claim — it means the pair was
  # parsed wrong. Say that, rather than reporting a confident 1.00:1 mismatch.
  if [ -n "$col1" ] && [ "$col1" = "$col2" ]; then
    echo "UNVERIFIABLE  ${file#$SKILL/}:$line  could not tell which two colors ${ratio}:1 refers to"
    echo "              → write it as \`$col1\` on \`<background>\` so the pair is unambiguous"
    FAILED=$((FAILED + 1)); continue
  fi
  if [ -z "$col1" ] || [ -z "$col2" ]; then
    # Defer. A document states each ratio authoritatively once, in a table with its pair, and then
    # refers back to the number in prose ("…failed AA at 2.54:1, so promoting it would have…").
    # Demanding a hex pair in every sentence that mentions a ratio would make these files unreadable,
    # and authors would obey by deleting the prose rather than by adding colors. What actually matters
    # is that the number is verified SOMEWHERE in the file — a narrative reference to a checked value
    # is fine; a number that appears nowhere with a pair is the fabricated case this exists to catch.
    printf '%s\t%s\t%s\n' "$file" "$line" "$ratio" >> "$DEFERRED"
    continue
  fi

  actual="$(node "$CONTRAST" "$col1" "$col2" 2>/dev/null | grep -oE '^[0-9]+\.[0-9]+' || true)"
  if [ -z "$actual" ]; then
    echo "UNVERIFIABLE  ${file#$SKILL/}:$line  contrast.js could not read $col1 / $col2"
    FAILED=$((FAILED + 1)); continue
  fi

  # Compare at the precision the document states, so "2.5:1" is not failed by an actual 2.54:1.
  if node -e '
      const [want, got] = [process.argv[1], process.argv[2]].map(Number);
      const dp = (process.argv[1].split(".")[1] || "").length;
      process.exit(Math.abs(Number(got.toFixed(dp)) - want) < 1e-9 ? 0 : 1);
    ' "$ratio" "$actual"; then
    printf 'OK            %s:%s  %s on %s = %s:1\n' "${file#$SKILL/}" "$line" "$col1" "$col2" "$actual"
    printf '%s\t%s\n' "$file" "$ratio" >> "$VERIFIED"
  else
    echo "WRONG         ${file#$SKILL/}:$line  states ${ratio}:1, actual ${actual}:1 for $col1 on $col2"
    FAILED=$((FAILED + 1))
  fi
  done < <(segments "$full")
done < <(grep -rInE "$RATIO_RE" "${TARGETS[@]}" 2>/dev/null || true)

# Resolve the deferred prose references now that every table row has been graded.
while IFS="$(printf '\t')" read -r dfile dline dratio; do
  [ -n "${dfile:-}" ] || continue
  CHECKED=$((CHECKED + 1))
  if grep -qF "$(printf '%s\t%s' "$dfile" "$dratio")" "$VERIFIED" 2>/dev/null; then
    SKIPPED=$((SKIPPED + 1))
    echo "REFERENCE     ${dfile#$SKILL/}:$dline  ${dratio}:1 cited in prose; verified elsewhere in this file"
  else
    echo "UNVERIFIABLE  ${dfile#$SKILL/}:$dline  states ${dratio}:1 and nothing in this file verifies it"
    echo "              → state it once as \`<fg>\` on \`<bg>\`, or drop the number"
    FAILED=$((FAILED + 1))
  fi
done < "$DEFERRED"

echo
if [ "$CHECKED" -eq 0 ]; then
  echo "no contrast ratios stated — nothing to verify"; exit 0
fi
echo "contrast ratios: $((CHECKED - FAILED - SKIPPED))/$((CHECKED - SKIPPED)) verified$([ "$SKIPPED" -gt 0 ] && echo ", $SKIPPED ambiguous (not graded)")"
[ "$FAILED" -eq 0 ] || { echo "A stated ratio that nobody computed reads as verified and gets quoted."; exit 1; }
exit 0
