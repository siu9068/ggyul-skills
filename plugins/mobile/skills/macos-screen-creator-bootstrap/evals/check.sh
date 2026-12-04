#!/usr/bin/env bash
#
# Recipe-layer checker: grades a repo this bootstrap has already generated into (generation guide
# section 6, the mechanical half). It is also the arbiter of which machine deltas a Refresh ports: every
# FAIL names what to port from the template.
# The judgement half (is each Appendix A sentence true, does the build order fit) needs a reader.
#
# Need a target? `bash evals/fixtures/macos-sandbox.sh <dir>`, run the bootstrap there, then this.
#
# Usage:  bash evals/check.sh <repo-root>
#         DOCS_BASE=<git rev> bash evals/check.sh <repo-root>   grade docs/design-system/mobile against that
#         commit instead of HEAD, a file it lacks against the template, every difference a FAIL
# Exit 0 if every mechanical check passes, 1 otherwise, 2 on a usage error.

set -uo pipefail

TARGET="${1:-}"
[ -n "$TARGET" ] && [ -d "$TARGET" ] || { echo "usage: check.sh <repo-root>" >&2; exit 2; }
TARGET="$(cd "$TARGET" && pwd -P)"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCD="$TARGET/.claude/skills/macos-screen-creator"
CCD="$TARGET/.claude/skills/macos-component-checker"
SC="$SCD/SKILL.md"; CC="$CCD/SKILL.md"; CTX="$SCD/assets/codebase-context.md"
TSC="$DIR/assets/template/SKILL.md.tpl"; TCC="$DIR/assets/template-component-checker/SKILL.md.tpl"
FAILED=0

ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAILED=1; }
note() { printf '        %s\n' "$1"; }
check(){ if [ "$1" -eq 0 ]; then ok "$2"; else bad "$2"; [ -n "${3:-}" ] && note "$3"; fi; }
warn() { printf '  \033[33mWARN\033[0m  %s\n' "$1"; [ -n "${2:-}" ] && note "$2"; }
has()  { tr '\n' ' ' < "$2" | tr -s ' ' | grep -qiF -- "$1"; }
appendix() { awk '/APPENDIX-A:START/{f=1} f; /APPENDIX-A:END/{exit}' "$1"; }

echo "== recipe checks against $TARGET =="

# 1. both skills, valid frontmatter, at the repo root (nested apps/*/.claude/skills never loads)
for f in "$SC" "$CC"; do
  n="$(basename "$(dirname "$f")")"
  [ -f "$f" ] || { bad "$n/SKILL.md exists at <repo root>/.claude/skills/"; continue; }
  head -1 "$f" | grep -qx -- '---' && grep -qm1 "^name: $n\$" "$f" && grep -qm1 '^description:' "$f"
  check $? "$n/SKILL.md has frontmatter with name: $n and a description"
  if python3 -c 'import yaml' 2>/dev/null; then
    python3 - "$f" <<'PY'
import re, sys, yaml
s = open(sys.argv[1], encoding="utf-8").read()
m = re.match(r"^---\n(.*?)\n---", s, re.S)
d = yaml.safe_load(m.group(1)) if m else None
desc = str((d or {}).get("description") or "")
sys.exit(0 if d and desc and len(desc) <= 1024 and "<" not in desc and ">" not in desc and "Do NOT" in desc else 1)
PY
    check $? "$n description parses, is within 1024 chars, has no angle brackets, carries negative triggers"
  fi
done
[ -f "$SC" ] && [ -f "$CC" ] || { echo; echo "the remaining checks grade the pair, and one member is missing; stopping."; exit 1; }
[ -z "$(find "$TARGET/apps" -path '*/.claude/skills/macos-*' 2>/dev/null | head -1)" ]
check $? "no copy installed under a nested apps/*/.claude/skills (never loaded)"
N="$(wc -l < "$SC" | tr -d ' ')"; NA="$(awk '/APPENDIX-A:START/{f=1} f{n++} /APPENDIX-A:END/{f=0} END{print n+0}' "$SC")"
if [ "$N" -le 600 ] && [ "$NA" -le 150 ]; then ok "macos-screen-creator/SKILL.md is $N lines, Appendix A $NA (warn past 600 or an Appendix A past 150, fail past 700)"
elif [ "$N" -le 700 ]; then warn "macos-screen-creator/SKILL.md is $N lines, Appendix A $NA" "Appendix A over its budget of about 144 lines (generation guide section 2): hold each section to its cap, cutting restated machine rules and repeats"
else bad "macos-screen-creator/SKILL.md is $N lines (over 700)"; note "Appendix A far over its budget of about 144 lines (generation guide section 2)"; fi
# the inventory table lives in the snapshot's section 4; Appendix A carries one measured line about it
# grep -q on a multi-line producer reads a process substitution: in a pipe, under pipefail, it SIGPIPEs the writer
! grep -qE '^\| (view|style|modifier|member) \|' <(appendix "$SC")
check $? "Appendix A does not paste the snapshot's section 4 table" "port: replace the pasted rows with the measured line (generation guide, {{SHARED_COMPONENT_INVENTORY}})"

# 2. nothing unfilled, every asset the template's
LEFT="$(grep -RIl '{{' "$SCD" "$CCD" 2>/dev/null || true)"
[ -z "$LEFT" ]; check $? "no {{PLACEHOLDER}} left in the pair" "in: $(echo $LEFT)"
TPLS="$(find "$SCD" "$CCD" -name '*.tpl' 2>/dev/null || true)"
[ -z "$TPLS" ]; check $? "no .tpl left unrenamed" "in: $(echo $TPLS)"
[ ! -d "$CCD/scripts" ]; check $? "macos-component-checker ships no script of its own"
! grep -nE '(^|[^a-z-])\./(assets|scripts)/' "$CC" >/dev/null
check $? "macos-component-checker has no ./assets or ./scripts path (it ships neither; name the sibling's path)"
for s in update-skill-context.sh scan-drift.sh; do
  [ -x "$SCD/scripts/$s" ]; check $? "scripts/$s is installed and executable"
  grep -qE '^MACOS_ROOT_FIXED="[^"]+"' "$SCD/scripts/$s"; check $? "scripts/$s has MACOS_ROOT_FIXED set (tailored)"
  # the script outside its tailoring block is the template's: a Refresh replaces it and carries the block over
  untailored() { awk '/tailored at generation/{s=1} !s; /end of tailoring/{s=0}' "$1"; }
  [ "$(untailored "$SCD/scripts/$s")" = "$(untailored "$DIR/assets/template/scripts/$s")" ]
  check $? "scripts/$s matches the template outside its tailoring block" \
    "port: copy the template's scripts/$s and carry this install's tailoring block over"
done
for a in "$DIR/assets/template/assets/"*.md; do
  b="$(basename "$a")"
  cmp -s "$a" "$SCD/assets/$b" \
    || { [ "$b" = visual-defect-checklist.md ] && [ -f "$SCD/assets/$b" ] && head -n "$(wc -l < "$a")" "$SCD/assets/$b" | cmp -s - "$a"; }
  check $? "assets/$b is the template's (house additions may follow the checklist)" "port: copy assets/$b from the template"
done

# 3. the machine body is the current template's (the Refresh port list). Outside Appendix A a generated
# SKILL.md differs from its template only where a slot was filled: a hunk whose template side holds a
# `{{` is a fill, and its generated side must still carry every bit of template text around the slots,
# in order (a slot matches anything); every other template line must be there, and every other generated
# line is either a rule the template dropped or a hand edit to keep and name.
machine() { awk '/APPENDIX-A:START/{exit} { sub(/[[:space:]]+$/, ""); if ($0 != "") print }' "$1"; }
body_drift() {   # body_drift <template> <generated>: prints "port: ...", "not in template: ...", "edited next to a slot: ..."
  diff <(machine "$1") <(machine "$2") | awk '
    function fits(T, G,   p, n, i, k, pos) {   # does G read as T with each {{SLOT}} replaced by anything?
      n = 0; while (match(T, /\{\{[A-Z0-9_]+\}\}/)) { p[++n] = substr(T, 1, RSTART - 1); T = substr(T, RSTART + RLENGTH) }
      p[++n] = T
      if (substr(G, 1, length(p[1])) != p[1]) return 0
      pos = length(p[1]) + 1
      for (i = 2; i < n; i++) { if (p[i] == "") continue
        k = index(substr(G, pos), p[i]); if (!k) return 0; pos += k - 1 + length(p[i]) }
      return length(G) - length(p[n]) + 1 >= pos && substr(G, length(G) - length(p[n]) + 1) == p[n] }
    function flush(   i, slot, T, G) { slot = 0; for (i = 1; i <= nt; i++) if (t[i] ~ /\{\{/) slot = 1
      if (slot) {
        T = t[1]; for (i = 2; i <= nt; i++) T = T "\n" t[i]
        G = ""; for (i = 1; i <= ng; i++) G = G (i > 1 ? "\n" : "") g[i]
        if (!fits(T, G)) for (i = 1; i <= nt; i++) print "edited next to a slot: " substr(t[i], 1, 100)
      } else {
        for (i = 1; i <= nt; i++) print "port: " substr(t[i], 1, 110)
        for (i = 1; i <= ng; i++) print "not in template: " substr(g[i], 1, 100)
      }
      nt = 0; ng = 0 }
    /^[0-9]/ { flush(); next }
    /^< / { t[++nt] = substr($0, 3); next }
    /^> / { g[++ng] = substr($0, 3); next }
    END { flush() }'
}
for pair in "$TSC|$SC" "$TCC|$CC"; do
  t="${pair%%|*}"; g="${pair#*|}"; n="$(basename "$(dirname "$g")")"
  D="$(body_drift "$t" "$g")"
  [ -z "$D" ]; check $? "$n machine body matches the template (outside slots and Appendix A)" \
    "$(printf '%s\n' "$D" | head -6 | tr '\n' '|' | sed 's/|$//; s/|/ || /g') ($(printf '%s\n' "$D" | grep -c .) lines)"
done
# the features each template change added, named so a Refresh knows where to port them from
feature() {   # feature <file> <phrase> <port hint>
  has "$2" "$1"; check $? "$(basename "$(dirname "$1")") has '$2'" "port: $3"
}
feature "$SC" 'never defaulted' "the never-defaulted paragraph at the end of the template's section 2.1"
feature "$SC" 'is an input, not a default' "the caller-decision sentences of the never-defaulted paragraph in section 2.1"
feature "$SC" 'registered, not reachable' "section 2.1's last sentence and the 2.2 report shape"
feature "$SC" 'Registration is never blocked' "the never-defaulted paragraph of section 2.1 and Gate 1 decisions 2a and 2b"
feature "$SC" 'the record lives in the report' "the non-interactive row of the section 2.1 table"
feature "$SC" '**Decisions** and **Plan**, two headed sections' "the first bullet of the section 6.2 Brief"
feature "$SC" 'a response-only DTO is `Decodable`' "the API contract paragraph of section 2.2"
feature "$SC" 'a failed refresh keeping its content' "Gate 2 item 6"
feature "$SC" 'run the reuse scan against it' "the build-round bullet of section 2.2"
feature "$SC" 'expected state' "the error-code clause of the API contract paragraph in section 2.2"
feature "$SC" 'init(from:)' "the union clause of the API contract paragraph in section 2.2"
feature "$SC" 'This is the one promotion rule' "the Promote bullet of section 5.2"
feature "$SC" 'creates its model in its own `@State`' "the Navigation paragraph of section 5.2"
feature "$SC" 'never gains a `default:`' "the Navigation paragraph of section 5.2 (the detail switch)"
feature "$SC" 'never a bare `NavigationStack`' "the last sentences of section 5.2 Navigation"
feature "$SC" 'a first load returns the state to `.idle`' "the cancellation sentence of section 5.2 Concurrency"
feature "$SC" '`.keyboardShortcut("r")`' "the refresh sentence of section 5.2 Concurrency"
feature "$SC" 'draws in secondary style is yours' "the system-component sentence of section 5.2 Design tokens"
feature "$SC" 'keeps the loaded list and surfaces the error' "the refresh-failure sentence of section 5.2 Concurrency"
feature "$SC" 'Only the App'"'"'s root screen may keep its model' "section 5.2 Navigation"
feature "$SC" 'Never an `.overlay` on the `List`' "the Screen states paragraph of section 5.2 (and copy assets/visual-defect-checklist.md)"
feature "$SC" '`.help("...")`' "the Keyboard, pointer, accessibility paragraph of section 5.2"
feature "$SC" 'adds its entitlement to the entitlements file' "the Sandbox paragraph of section 5.2"
feature "$SC" 'The signed macOS build and the entitlement check' "the second item of the section 6.0 checklist"
feature "$SC" 'whenever the client decodes a contract' "the test-fakes paragraph of section 5.2 and Gate 2 item 6"
feature "$SC" 'Client and DTO tests live in' "the last sentence of the test-fakes paragraph of section 5.2"
feature "$SC" 'never append beside the old line' "the Appendix A item of the Gate 4 checklist (section 6.0)"
feature "$SC" './assets/gate4-recipes.md' "the render-ladder pointer of section 6.1 (and copy assets/gate4-recipes.md)"
feature "$SC" './assets/plan-format.md' "the plan-round bullet of section 2.2 (and copy assets/plan-format.md)"
! has 'provisional DTO' "$SC"; check $? "macos-screen-creator has no provisional-DTO allowance" \
  "port: delete the 'Quarantining a provisional DTO' sentence (section 2.1 now never defaults a contract)"
feature "$CC" 'migrate every call site, verify' "Step 4 item 1 of the checker template"
feature "$CC" 'applies only' "Rules item 2 of the checker template"
feature "$CC" 'promotion rule of the sibling' "check 13 of the checker template"
feature "$SC" 'writing only its Role, Variants and macOS cells' "the Coverage map paragraph of section 5.2"
feature "$SC" 'never touch the Android or iOS column' "the Coverage map paragraph of section 5.2"
feature "$SC" '`inventory.md` macOS cells and `patterns.md` `TODO(macos)` lines answered' "the coverage item of the section 6.0 checklist"
feature "$CC" 'Only macOS cells; never the Android or iOS column' "the docs reconciliation of Step 0 (and the Docs group of the Step 3 report)"
feature "$CC" 'Role, Variants and macOS cells only' "Step 4 item 7 of the checker template"
feature "$CC" 'only the macOS cells of item 7 are written' "Step 4 item 6 of the checker template"
! has 'Never write `docs/design-system/mobile/`' "$CC"; check $? "macos-component-checker no longer forbids its own docs cells" \
  "port: replace Step 4 item 6's last sentence with the template's (the backlog stays in Appendix A)"
feature "$CC" 'runs from the repo root' "the checker template's opening paragraph"

# 4. the snapshot runs, measures something, and reproduces what is committed
grep -m1 'Immediate action' "$SC" | grep -qF '`bash .claude/skills/macos-screen-creator/scripts/update-skill-context.sh`'
check $? "first instruction is the contract's snapshot command in one code span"
# into a temp file: this checker writes nothing into the target, so a Refresh can run it before approval
FRESH="$(mktemp)"; trap 'rm -f "$FRESH"' EXIT
( cd "$TARGET" && SNAPSHOT_OUT="$FRESH" bash .claude/skills/macos-screen-creator/scripts/update-skill-context.sh >/dev/null 2>&1 )
check $? "snapshot runs from the repo root (into a temp file)"
[ -s "$CTX" ]; check $? "the pair holds its snapshot, assets/codebase-context.md"
cmp -s "$FRESH" "$CTX" && ok "installed snapshot equals a fresh run" \
  || warn "installed snapshot differs from a fresh run" "stale (code changed without a re-run), or machine-dependent: diff it against a SNAPSHOT_OUT run"
row() { grep -F "| $1 |" "$FRESH" 2>/dev/null | head -1 | awk -F'|' '{gsub(/ /,"",$3); print $3}'; }
for r in 'package targets (non-test)' 'views (struct ...: View outside DesignSystem and tests)' 'Swift source files (outside tests)'; do
  v="$(row "$r")"; [ "${v:-0}" -gt 0 ] 2>/dev/null; check $? "snapshot Scale row '$r' is non-zero (${v:-missing})" \
    "zero where code exists means MACOS_ROOT_FIXED or the folder globs point at the wrong place"
done
if grep -qF '<!-- inventory: empty -->' "$FRESH"; then :
elif awk -F'|' '/^\| (view|style|modifier|member) /{gsub(/ /,"",$5); if ($5+0 > 0) f=1} END{exit !f}' "$FRESH"; then
  ok "DesignSystem inventory has at least one entry with users (uses column is not all zero)"
else
  # all zero is the honest count while no file outside DesignSystem names one of its entries (right after a
  # design-system import seeded it); once one does, all zero means the counting looks in the wrong place
  DSF="$(sed -n 's/^Folders: //p' "$FRESH" | head -1)"
  NAMES="$(awk -F'|' '/^\| (view|style|modifier|member) /{gsub(/[ `.]/, "", $3); print $3}' "$FRESH" | paste -sd'|' -)"
  USERS="$(cd "$TARGET" && grep -rlwE "($NAMES)" --include='*.swift' --exclude-dir=.build --exclude-dir=node_modules . 2>/dev/null \
    | sed 's|^\./||' | grep -vF "$(printf '%s/\n' $DSF)")"
  if [ -n "$USERS" ]; then bad "DesignSystem uses are all zero though $(echo $USERS | cut -c1-120) name its entries"
    note "fix DS_DIRS or MACOS_ROOT_FIXED in the tailoring block, then re-run the snapshot"
  else warn "DesignSystem uses are all zero: no file outside it names an entry yet" "honest right after a design-system import; a FAIL once a file uses one"; fi
fi

# 5. the drift scan's output contract: RULE<TAB>path:line<TAB>snippet, "# total N", exit 0 / 2
OUT="$(cd "$TARGET" && bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh 2>/dev/null)"; RC=$?
[ "$RC" -eq 0 ]; check $? "drift scan exits 0"
BADL="$(printf '%s\n' "$OUT" | grep -v '^# total ' | grep -vE '^[a-z-]+	[^	]+:[0-9]+	' | grep -v '^$' || true)"
[ -z "$BADL" ]; check $? "drift output is RULE<TAB>path:line<TAB>snippet" "bad: $(printf '%s' "$BADL" | head -2)"
printf '%s\n' "$OUT" | tail -1 | grep -qE '^# total [0-9]+$'; check $? "drift output ends with '# total N'"
( cd "$TARGET" && bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh /nonexistent/path >/dev/null 2>&1 ); [ $? -eq 2 ]
check $? "drift scan exits 2 on a usage error"

# 6. vocabulary, provenance, cross-references
# the generation guide's section 2 list, word for word
LEAK="$(grep -nE 'Gate B[123]|GATE B[123]|\bB[123]\b|Discovery Profile|the recipe|discovery section|macos-baseline|house baseline|house-verified|best-practice fill|measured here|contract section' "$SC" "$CC" || true)"
[ -z "$LEAK" ]; check $? "no bootstrap vocabulary leaked into the pair" "$(printf '%s' "$LEAK" | head -3)"
PROV="$(awk '/source of truth for how screens are built/{getline; print; exit}' "$SC")"
printf '%s' "$PROV" | grep -qiE 'generated from|assumed'; check $? "Appendix A states its provenance" "line: $PROV"
# every Appendix A heading the template has, read from the template so the two never disagree
while IFS= read -r h; do
  body="$(appendix "$SC" | awk -v h="$h" 'index($0,h)==1{f=1; next} f&&/^### /{exit} f' | grep -v '^[[:space:]]*$' | head -1)"
  [ -n "$body" ]; check $? "Appendix A '${h#\#\#\# }' is filled"
done < <(appendix "$TSC" | grep '^### ')
# the verify table holds commands, pass/fail and counts only, so a Refresh on another machine leaves it alone
VROWS="$(appendix "$SC" | awk 'index($0,"### Test convention")==1{f=1; next} f&&/^### /{exit} f' | grep -E '^[[:space:]]*\|')"
OBS="$( { printf '%s\n' "$VROWS" | grep -E 'Mac(Book|mini| Studio| Pro)|macOS [0-9]+\.[0-9]|Xcode [0-9]'
  printf '%s\n' "$VROWS" | awk -F'|' '{print $(NF-1)}' | grep -E '[0-9]+(\.[0-9]+)? ?(ms|s|sec|min)([^a-z]|$)'; } || true)"
[ -z "$OBS" ]; check $? "verify table names no Mac model, macOS or Xcode version, or timing" "$(echo $OBS | cut -c1-120)"
grep -qE 'R[1-4]' <(appendix "$SC"); check $? "Appendix A Test convention records a render rung"
grep -qE 'xcodebuild -version|DEVELOPER_DIR|Xcode' <(appendix "$SC"); check $? "the render line names the condition and its read-only check"
grep -qF '### 5.2 Quality rules' "$SC" && grep -qF 'section "5.2 Quality rules"' "$CC"
check $? "checker's quality-rules pointer resolves in macos-screen-creator"
# the verify sequence at its four sites: the same commands in the same order (a site may wrap lines)
spans() { tr '\n' ' ' | grep -oE '`[^`]+`' | tr -s ' ' ; }
site() {  # site <file> <start-line regex> <stop-line regex> <text the slot follows>
  # regexes go through ENVIRON: awk -v would eat their backslashes
  A="$2" B="$3" awk 'f && $0 ~ ENVIRON["B"] {exit} $0 ~ ENVIRON["A"] {f=1} f' "$1" | tr '\n' ' ' \
    | K="$4" awk '{ k = ENVIRON["K"]; i = index($0, k); print (i ? substr($0, i + length(k)) : "") }' | spans
}
V1="$(site "$SC" '^7\. \*\*Verify commands\*\*' '^8\. ' '**Verify commands**:')"
V2="$(site "$SC" 'Verify sequence, after the last edit' '^- \[ \]' 'read from the logs:')"
V3="$(site "$CC" '^4\. Then the full chain' '^5\. ' 'from the repo root:')"
V4="$(site "$CC" '^### Verify commands' '^(### |<!-- APPENDIX-A:END)' '### Verify commands')"
[ -n "$V1" ] && [ "$V1" = "$V2" ] && [ "$V1" = "$V3" ] && [ "$V1" = "$V4" ]
check $? "the verify sequence is the same at all four sites (Gate 2, Gate 4, checker Step 4, checker Appendix A)" \
  "gate2: $(echo $V1 | cut -c1-80) | gate4: $(echo $V2 | cut -c1-40) | step4: $(echo $V3 | cut -c1-40) | appendix: $(echo $V4 | cut -c1-40)"
# an unsigned build carries no entitlements: the sandbox would be off in every check that uses it
! printf '%s' "$V1" | grep -qF 'CODE_SIGNING_ALLOWED=NO'
check $? "the verify sequence never builds unsigned (CODE_SIGNING_ALLOWED=NO drops the entitlements)"
if printf '%s' "$V1" | grep -qF 'xcodebuild'; then
  printf '%s' "$V1" | grep -qF 'platform=macOS' && printf '%s' "$V1" | grep -qF 'codesign -d --entitlements'
  check $? "the verify sequence builds for platform=macOS and reads the entitlements back from the signature"
fi
# the checker's design backlog: a table or the honest "none found" line
BL="$(appendix "$CC" | awk 'index($0,"### Design backlog")==1{f=1; next} f&&/^### /{exit} f')"
printf '%s\n' "$BL" | grep -qE '^\| *Raw value *\||No raw values found'
check $? "the checker's design backlog is filled (a table, or 'No raw values found')" "port: fill {{DESIGN_BACKLOG}} (generation guide section 4)"

# 7. every file:line the pair cites resolves (relative to the repo root, or to the macOS root)
MACR="$(sed -n 's/^MACOS_ROOT_FIXED="\([^"]*\)".*/\1/p' "$SCD/scripts/update-skill-context.sh")"
BADC="$( (appendix "$SC"; appendix "$CC") | grep -oE '[A-Za-z0-9_./-]+\.(swift|yml|yaml|json|xcconfig|plist|md|sh|ts|xcstrings):[0-9]+' | sort -u \
  | while IFS=: read -r p l; do
      for base in "$TARGET" "$TARGET/${MACR:-.}"; do
        [ -f "$base/$p" ] && [ "$(wc -l < "$base/$p")" -ge "$l" ] && continue 2
      done
      # a bare file name: accept it when exactly one file by that name exists
      m="$(find "$TARGET" -name "$(basename "$p")" -not -path '*/.build/*' -not -path '*/.claude/*' 2>/dev/null)"
      if [ "$(printf '%s\n' "$m" | grep -c .)" -eq 1 ] && [ "$(wc -l < "$m")" -ge "$l" ]; then continue; fi
      echo "$p:$l"
    done)"
[ -z "$BADC" ]; check $? "every file:line cited in Appendix A resolves" "unresolved: $(echo $BADC | cut -c1-200)"

# 8. docs/design-system/mobile: the macOS parts answered, nobody else's part touched
DS="$TARGET/docs/design-system/mobile"; TPL_DS="$DIR/../native-design-system-import/assets/template-design-system"
if [ -d "$DS" ]; then
  for f in components.md inventory.md patterns.md; do
    grep -qE '^\|.*\| macOS \|' "$DS/$f" 2>/dev/null; check $? "docs/design-system/mobile/$f has a macOS column" \
      "port: add it right after the iOS column and fill it (generation guide section 4, seeded before the macOS column)"
  done
  ! grep -q '^TODO(macos): initial macOS statuses' "$DS/inventory.md"; check $? "inventory.md macOS statuses set from evidence (marker gone)" \
    "port: seed the macOS column (design-harvest.md, Seeding the coverage inventory)"
  # Each file against the last commit (or DOCS_BASE), or the template when that commit lacks it: no
  # Android, iOS or shared marker line gone, no Android or iOS cell (Compose, SwiftUI and iOS text style
  # included) changed, no other platform's row in a Platform list changed. A file not committed yet is
  # graded against the template, where an import may have filled those parts: a WARN to read, never a FAIL.
  owned() {   # section<TAB>row<TAB>column<TAB>cell, one line per non-empty cell another platform owns
    awk -F'|' 'function t(x) { gsub(/^[ \t]+|[ \t]+$/, "", x); return x }
      /^#/ { sec = $0; tb = 0; next }
      /^\|/ { if (!tb) { tb = 1; pl = 0; for (i = 2; i < NF; i++) { h[i] = t($i); if (h[i] == "Platform") pl = i }; next }
              if ($0 ~ /^\|[-: |]+$/) next
              for (i = 2; i < NF; i++) if (h[i] ~ /^(Android|iOS|Compose|Compose style|SwiftUI|iOS text style)$/ && t($i) != "") print sec "\t" t($2) "\t" h[i] "\t" t($i)
              if (pl && t($pl) != "" && t($pl) != "macOS") print sec "\t" t($2) "\trow\t" t($0)
              next }
      { tb = 0 }' "$1" | LC_ALL=C sort
  }
  REV="${DOCS_BASE:-HEAD}"; GIT=no; git -C "$TARGET" rev-parse -q --verify "$REV^{commit}" >/dev/null 2>&1 && GIT=yes
  BASE="$(mktemp)"; HARD=""; SOFT=""
  for f in tokens.md components.md patterns.md inventory.md migration.md; do
    [ -f "$DS/$f" ] || continue
    if [ "$GIT" = yes ] && git -C "$TARGET" show "$REV:docs/design-system/mobile/$f" > "$BASE" 2>/dev/null; then sev=hard
    elif [ -f "$TPL_DS/$f" ]; then cp "$TPL_DS/$f" "$BASE"; sev=soft; [ -n "${DOCS_BASE:-}" ] && sev=hard
    else continue; fi
    D="$(for o in android ios shared; do
          b="$(grep -c "^TODO($o)" "$BASE")"; c="$(grep -c "^TODO($o)" "$DS/$f")"
          [ "$c" -lt "$b" ] && echo "$f: TODO($o) $c of $b"
        done
        LC_ALL=C comm -3 <(owned "$BASE") <(owned "$DS/$f") | awk -v f="$f" '{ sub(/^\t/, ""); split($0, a, "\t"); print f ": " a[2] " / " a[3] " cell changed" }' | sort -u)"
    [ -z "$D" ] && continue
    if [ "$sev" = hard ]; then HARD="$HARD $D"; else SOFT="$SOFT $D"; fi
  done
  rm -f "$BASE"
  [ -z "$HARD" ]; check $? "docs: no Android, iOS or shared marker removed and no Android or iOS cell changed (against ${DOCS_BASE:-the last commit})" \
    "revert those lines, they belong to another owner: $(echo $HARD | cut -c1-200)"
  [ -z "$SOFT" ] || warn "docs not committed yet differ from the template outside the macOS parts: confirm an import wrote them, not this run" "$(echo $SOFT | cut -c1-200)"
else
  note "docs/design-system/mobile/ absent: skipped the docs checks (the Brief must say why it was not seeded)"
fi

# 9. codex
if [ -d "$TARGET/.codex" ]; then
  [ -e "$TARGET/.codex/skills/macos-screen-creator/SKILL.md" ]; check $? ".codex/skills reaches the pair"
fi

echo
echo "Judgement items no script settles (generation guide section 6): every Appendix A sentence cited or"
echo "assumed and pointing at the right line, provenance honest, build order fits, verify table matches"
echo "what ran, Findings kept apart from rules, the checker's promotion rule points rather than repeats."
[ "$FAILED" -eq 0 ] && echo "all recipe checks passed" || echo "recipe checks FAILED"
exit "$FAILED"
