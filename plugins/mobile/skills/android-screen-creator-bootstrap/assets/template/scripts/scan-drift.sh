#!/usr/bin/env bash
#
# Compose drift scan: raw design values and convention breaks in production Kotlin.
# android-screen-creator runs it at Gate 4 over the Gate 2 file list; android-component-checker
# runs it at Step 2 over the audit scope. It is a report, not a gate.
#
# Usage:  bash .claude/skills/android-screen-creator/scripts/scan-drift.sh [path...]
#         path = Kotlin files or folders (relative to the current directory, or absolute).
#         No path: every production .kt file under ANDROID_ROOT (see config.sh).
# Output: one finding per line, RULE<TAB>path:line<TAB>snippet, paths relative to the repo root,
#         then "# scanned N files" and "# total N".
# Exit:   0 after any scan, findings or not. 2 on a usage error (unknown flag, no given path exists).
#
# Always skipped: the theme folders (raw values belong there), build/, generated/, and the test
# source sets. Plain bash 3.2 + BSD/GNU find, grep, sed, awk.

set -uo pipefail

# ---- TAILOR (written once when this skill is generated) -------------------------
# The raw-dp rule, defined here and nowhere else (Appendix A and ui-defaults.md point at it):
#   - the hairlines in DP_HAIRLINE are always allowed;
#   - while the theme has no spacing tokens, any whole multiple of DP_GRID is allowed too (the 4dp grid:
#     4, 8, 12, 16, 24, 28, 48, 72...); everything else is raw-dp;
#   - once a theme folder defines a Spacing class (`AppTheme.spacing`, written by
#     native-design-system-import), only the hairlines stay allowed. That is detected on every run, so a
#     theme added after generation tightens the rule without editing this file.
DP_GRID=4
DP_HAIRLINE="0 1 2"
# Exemptions, one per line: <rule or *> <glob on the repo-relative path>. Each one needs a reason
# in the skill's Appendix A, or the next audit reports it again.
EXEMPT='
'
# ----------------------------------------------------------------------------------

usage() { sed -n '7,13p' "$0" | sed 's/^# \{0,1\}//'; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd -P)"
# SNAPSHOT_ROOT=<repo> scans another checkout (read-only), as update-skill-context.sh does.
[ -n "${SNAPSHOT_ROOT:-}" ] && PROJECT_ROOT="$(cd "$SNAPSHOT_ROOT" && pwd -P)"

TARGETS=""
for a in "$@"; do
  case "$a" in
    -h|--help) usage; exit 0 ;;
    -*) echo "scan-drift: unknown flag: $a" >&2; exit 2 ;;
  esac
  [ -e "$a" ] || { echo "scan-drift: no such path, skipped: $a" >&2; MISSING=1; continue; }
  if [ -d "$a" ]; then abs="$(cd "$a" && pwd -P)"; else abs="$(cd "$(dirname "$a")" && pwd -P)/$(basename "$a")"; fi
  case "$abs" in
    "$PROJECT_ROOT") rel="." ;;
    "$PROJECT_ROOT"/*) rel="${abs#"$PROJECT_ROOT"/}" ;;
    *) echo "scan-drift: outside the repo: $a" >&2; exit 2 ;;
  esac
  TARGETS="$TARGETS
$rel"
done
[ -n "$TARGETS" ] || [ -z "${MISSING:-}" ] || exit 2

cd "$PROJECT_ROOT" || exit 2
# shellcheck source=config.sh
. "$SCRIPT_DIR/config.sh"

skip_path() {
  case "$1" in
    *.kt) ;;
    *) return 0 ;;
  esac
  case "$1" in
    */build/*|*/generated/*|*/src/test*|*/src/androidTest*) return 0 ;;
  esac
  in_dirs "$1" "$THEME_DIRS"
}

if [ -z "$TARGETS" ]; then
  CANDIDATES="$(kt_main)"
else
  CANDIDATES="$(printf '%s\n' "$TARGETS" | while IFS= read -r t; do
    [ -n "$t" ] || continue
    if [ -d "$t" ]; then find "$t" -type f -name '*.kt' 2>/dev/null | strip_dot; else echo "$t"; fi
  done | sort -u)"
fi
FILES="$(printf '%s\n' "$CANDIDATES" | while IFS= read -r f; do
  [ -n "$f" ] || continue
  skip_path "$f" || echo "$f"
done)"

SPACING_TOKENS=0
for d in $THEME_DIRS; do
  grep -rqsE --include='*.kt' '(class|object)[[:space:]]+[A-Za-z]*Spacing([^A-Za-z0-9_]|$)|LocalSpacing' "$d" && SPACING_TOKENS=1
done

scan_file() {
  local f="$1" isds=0 isshared=0 isvm=0 nav=0
  in_dirs "$f" "$DS_DIRS" && isds=1
  in_dirs "$f" "$SHARED_DIRS" && isshared=1
  case "$f" in *ViewModel.kt) isvm=1 ;; esac
  grep -qE 'NavDisplay\(|NavHost\(' "$f" 2>/dev/null && nav=1
  awk -v path="$f" -v isds="$isds" -v isshared="$isshared" -v isvm="$isvm" -v nav="$nav" -v esuf="$ENTRY_SUFFIX" \
      -v grid="$DP_GRID" -v hair=" $DP_HAIRLINE " -v tok="$SPACING_TOKENS" -v wrapped=" $WRAPPED " '
    function dp_ok(v) {
      if (index(hair, " " v " ") > 0) return 1
      return !tok && v ~ /^[0-9]+$/ && v % grid == 0
    }
    function emit(rule, ln, snip) {
      gsub(/\t/, " ", snip); sub(/^[ ]+/, "", snip)
      if (length(snip) > 120) snip = substr(snip, 1, 117) "..."
      printf "%s\t%s:%d\t%s\n", rule, path, ln, snip
    }
    {
      line = $0; code = line
      t = code; sub(/^[ \t]+/, "", t)
      if (t ~ /^(\*|\/\*|\/\/)/) next          # comment and KDoc lines
      sub(/[ \t]\/\/.*$/, "", code)             # trailing comment (a "//" inside a string is rare here)
      if (t ~ /^@/) ann = ann " " t
      if (match(code, /fun [^(=]*\(/)) {
        sig = substr(code, RSTART + 4, RLENGTH - 5); n = split(sig, p, /[ .>]/); cur = p[n]
        comp = (ann ~ /@Composable/ || code ~ /@Composable/)
        prev = (ann ~ /@[A-Za-z]*Preview/ || code ~ /@[A-Za-z]*Preview/)
        inprev = prev || (cur ~ /Preview$/)
        if (comp && !prev && code !~ /private[ ]+fun/ && cur ~ /^[A-Z]/) { pub[cur] = FNR; pubtxt[cur] = line }
        ann = ""
      } else if (t != "" && t !~ /^@/) ann = ""
      if (inprev) prevtxt = prevtxt " " code

      if (code ~ /Color\(0x[0-9A-Fa-f]+/) emit("color-literal", FNR, line)
      if (code ~ /Color\.(Red|Blue|Green|Black|White|Gray|Grey|Yellow|Cyan|Magenta|DarkGray|LightGray)([^A-Za-z0-9_]|$)/) emit("color-named", FNR, line)
      if (code ~ /RoundedCornerShape\([^)]*[0-9.]+\.dp/) emit("raw-shape", FNR, line)
      if (code ~ /(fontSize|lineHeight|letterSpacing)[ ]*=[ ]*[0-9.]+\.sp/) emit("raw-sp", FNR, line)
      s = code; gsub(/RoundedCornerShape\([^)]*\)/, "", s)
      while (match(s, /[0-9]+(\.[0-9]+)?\.dp/)) {
        v = substr(s, RSTART, RLENGTH - 3); pre = (RSTART > 1) ? substr(s, RSTART - 1, 1) : " "
        s = substr(s, RSTART + RLENGTH)
        if (pre ~ /[A-Za-z0-9_.]/) continue
        if (!dp_ok(v)) { emit("raw-dp", FNR, line); break }
      }
      if (code ~ /contentDescription[ ]*=[ ]*""/) emit("empty-content-description", FNR, line)
      if (!inprev && code ~ /(^|[^A-Za-z0-9_])Text\((text[ ]*=[ ]*)?"[^"$]/) emit("text-literal", FNR, line)
      if (code ~ /Icons\.(Default|Filled|Outlined|Rounded|Sharp|TwoTone|AutoMirrored)\./) emit("icons-artifact", FNR, line)
      if (code ~ /^import androidx\.compose\.material\./ && code !~ /material\.icons/) emit("m2-import", FNR, line)
      if (!isds && match(code, /^import androidx\.compose\.material3\.[A-Z][A-Za-z0-9]*[ ]*$/)) {
        nm = code; sub(/^import androidx\.compose\.material3\./, "", nm); sub(/[ ]*$/, "", nm)
        if (index(wrapped, " " nm " ") > 0) emit("m3-bypass", FNR, line)
      }
      if (!nav && code ~ /(^|[^A-Za-z0-9_.])(hiltViewModel|viewModel)(<[^>]*>)?\(/ && cur !~ (esuf "$")) emit("vm-outside-entry", FNR, line)
      if (code ~ /\.collectAsState\(/) emit("collect-no-lifecycle", FNR, line)
      if (isvm && code ~ /(Channel|SharedFlow|MutableSharedFlow)</) emit("ui-event-stream", FNR, line)
    }
    END {
      if (isshared) for (nm in pub) if (index(prevtxt, nm "(") == 0) emit("ds-no-preview", pub[nm], pubtxt[nm])
    }' "$f"
}

filter_exempt() {
  if [ -z "$(printf '%s' "$EXEMPT" | tr -d '[:space:]')" ]; then cat; return; fi
  local l rule rest p skip er eg
  while IFS= read -r l; do
    rule="${l%%	*}"; rest="${l#*	}"; p="${rest%%:*}"; skip=0
    while read -r er eg; do
      [ -n "$er" ] || continue
      { [ "$er" = "*" ] || [ "$er" = "$rule" ]; } || continue
      # shellcheck disable=SC2254
      case "$p" in $eg) skip=1 ;; esac
    done <<EOF
$EXEMPT
EOF
    [ "$skip" = 1 ] || printf '%s\n' "$l"
  done
}

OUT="$(printf '%s\n' "$FILES" | while IFS= read -r f; do
  [ -n "$f" ] && [ -f "$f" ] && scan_file "$f"
done | filter_exempt)"
[ -n "$OUT" ] && printf '%s\n' "$OUT"
echo "# scanned $(printf '%s\n' "$FILES" | grep -c . || true) files"
echo "# total $(printf '%s\n' "$OUT" | grep -c . || true)"
exit 0
