#!/usr/bin/env bash
#
# Recipe-layer grader: the mechanical half of the generation guide's self-verify, run against a repo
# this bootstrap already generated into. For the machine layer alone (no target), use
# evals/check-template.sh. Need a target? evals/fixtures/android-sandbox.sh <dir> builds one.
#
# Usage:  bash evals/check.sh <repo-root> [--design-system yes|no]
#           --design-system yes   docs/design-system/mobile/ must exist
#           --design-system no    it must not (the matrix's detected-theme, no-drift cell, no folder before the run)
# Exit:   0 if every check passes, 1 if any fails, 2 on a usage error.
#
# Judgement items (vocabulary fit, provenance honesty, build-order fit) need a reader; they are
# printed at the end as a checklist rather than pretended to be graded.

set -uo pipefail

TARGET="${1:-}"; shift || true
[ -n "$TARGET" ] && [ -d "$TARGET" ] || { echo "usage: check.sh <repo-root> [--design-system yes|no]" >&2; exit 2; }
TARGET="$(cd "$TARGET" && pwd -P)"
DS_EXPECT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --design-system) DS_EXPECT="${2:-}"; shift ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
  shift
done

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
skill_dir() {
  local cl="$TARGET/.claude/skills/$1" co="$TARGET/.codex/skills/$1"
  if [ -f "$cl/SKILL.md" ]; then
    printf '%s\n' "$cl"
  else
    printf '%s\n' "$co"
  fi
}
SCD="$(skill_dir android-screen-creator)"
CCD="$(skill_dir android-component-checker)"
SC="$SCD/SKILL.md"; CC="$CCD/SKILL.md"; CTX="$SCD/assets/codebase-context.md"
DS="$TARGET/docs/design-system/mobile"
TPL_DS="$HERE/../native-design-system-import/assets/template-design-system"
FAILED=0

ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAILED=1; }
warn() { printf '  \033[33mWARN\033[0m  %s\n' "$1"; }
note() { printf '        %s\n' "$1"; }
check(){ if [ "$1" -eq 0 ]; then ok "$2"; else bad "$2"; [ -n "${3:-}" ] && note "$3"; fi; }

echo "== recipe checks against $TARGET =="

# 1. both skills, valid frontmatter, at the repo root ------------------------------------------
for f in "$SC" "$CC"; do
  n="$(basename "$(dirname "$f")")"
  if [ -f "$TARGET/.claude/skills/$n/SKILL.md" ] && [ -f "$TARGET/.codex/skills/$n/SKILL.md" ]; then
    cmp -s "$TARGET/.claude/skills/$n/SKILL.md" "$TARGET/.codex/skills/$n/SKILL.md" ||
      bad "$n has conflicting installs, preserve both and report"
  fi
  if [ ! -s "$f" ]; then bad "$n/SKILL.md empty or missing at the repo root"; continue; fi
  grep -Eq '\{\{[A-Z][A-Z0-9_]*\}\}' "$f"
  [ $? -eq 1 ]; check $? "$n/SKILL.md has no unfilled slots"
  python3 - "$f" "$n" <<'PY'
import re, sys, yaml
t = open(sys.argv[1]).read()
m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
d = (yaml.safe_load(m.group(1)) or {}) if m else {}
desc = str(d.get("description", ""))
sys.exit(0 if d.get("name") == sys.argv[2] and desc and "<" not in desc and ">" not in desc and len(desc) <= 1024 else 1)
PY
  check $? "$n/SKILL.md frontmatter parses, name matches its folder, description under 1024 with no angle brackets"
done
[ -s "$SC" ] && [ -s "$CC" ] || { echo; echo "the pair is not installed; stopping."; exit 1; }
[ -z "$(find "$TARGET/apps" -path '*/.claude/skills/android-*' 2>/dev/null | head -1)" ]
check $? "no nested apps/*/.claude/skills copy (it would never load)"

# 2. fully generated --------------------------------------------------------------------------
TPLS="$(find "$SCD" "$CCD" -name '*.tpl' 2>/dev/null)"
[ -z "$TPLS" ]; check $? "no .tpl left unrenamed" "$TPLS"
for s in update-skill-context.sh scan-drift.sh; do
  [ -x "$SCD/scripts/$s" ]; check $? "scripts/$s is executable"
done
[ -f "$SCD/scripts/config.sh" ]; check $? "scripts/config.sh is installed"
[ -z "$(find "$CCD" -name '*.sh')" ]; check $? "android-component-checker ships no script of its own"
for a in $(cd "$HERE/assets/template/assets" && ls); do
  [ -f "$SCD/assets/$a" ] && { cmp -s "$SCD/assets/$a" "$HERE/assets/template/assets/$a" \
    || { head -n "$(wc -l < "$HERE/assets/template/assets/$a")" "$SCD/assets/$a" | cmp -s - "$HERE/assets/template/assets/$a"; }; }
  check $? "assets/$a is the template's (project rows may only follow it)" "port: copy assets/template/assets/$a from the bootstrap"
done

# 2b. template drift: the machine text outside Appendix A and outside the filled slots is the current
# template's, and the scripts differ from it only in their TAILOR values. A FAIL names what to port.
for pair in "$SC|$HERE/assets/template/SKILL.md.tpl" "$CC|$HERE/assets/template-component-checker/SKILL.md.tpl"; do
  DRIFT="$(python3 - "${pair%%|*}" "${pair#*|}" <<'PY'
import re, sys
SLOT = re.compile(r"\{\{[A-Z0-9_]+\}\}")
def lines(p):  # non-blank lines before Appendix A, with their line numbers
    body = open(p, encoding="utf-8").read().split("<!-- APPENDIX-A:START", 1)[0]
    return [(n, l.rstrip()) for n, l in enumerate(body.splitlines(), 1) if l.strip()]
gen, tpl = lines(sys.argv[1]), lines(sys.argv[2])
def matcher(tl):  # returns how many generated lines template line tl covers at j (0 = no match)
    if not SLOT.search(tl):
        return lambda j: 1 if j < len(gen) and gen[j][1] == tl else 0
    rx = re.compile(".*".join(re.escape(x) for x in SLOT.split(tl)) + r"\Z", re.S)
    def m(j):  # the value of an inline slot may wrap onto a few lines
        for n in range(1, 7):
            if j + n <= len(gen) and rx.match("\n".join(l for _, l in gen[j:j + n])):
                return n
        return 0
    return m
out, i, j = [], 0, 0
extra = lambda a, b: [f"remove line {gen[x][0]}: {gen[x][1].strip()[:80]}" for x in range(a, b)]
while i < len(tpl):
    tn, tl = tpl[i]
    if SLOT.fullmatch(tl.strip()):  # a block slot: its fill runs up to the next template line
        if i + 1 == len(tpl):
            j = len(gen)
        else:
            m = matcher(tpl[i + 1][1])
            while j < len(gen) and not m(j):
                j += 1
        i += 1
        continue
    m = matcher(tl)
    if m(j):
        j += m(j); i += 1
        continue
    k = next((k for k in range(j + 1, min(len(gen), j + 40)) if m(k)), None)
    if k is None:
        out.append(f"port template line {tn}: {tl.strip()[:80]}"); i += 1
    else:
        out += extra(j, k); j = k
out += extra(j, len(gen))
print(f"{len(out)} differing lines" + ("; " + " | ".join(out[:6]) if out else ""))
sys.exit(1 if out else 0)
PY
)"; check $? "$(basename "$(dirname "${pair%%|*}")") body matches the current template outside the slots ($DRIFT)" \
    "port those lines from the template in place; a project-specific rule belongs in Appendix A, not in the machine"
done
SDRIFT="$(for s in config.sh update-skill-context.sh scan-drift.sh; do
  python3 - "$SCD/scripts/$s" "$HERE/assets/template/scripts/$s" <<'PY' || echo "$s"
import re, sys
def norm(p):
    try:
        t = open(p, encoding="utf-8").read()
    except OSError:
        return None
    t = re.sub(r"(?m)^(ANDROID_ROOT_DEFAULT|DS_DIRS_DEFAULT|SHARED_UI_DIRS_DEFAULT|THEME_DIRS_DEFAULT|ENTRY_SUFFIX"
               r"|DP_GRID|DP_HAIRLINE|M3_NEVER_WRAPPED)=.*$", r"\1=", t)
    return re.sub(r"(?ms)^EXEMPT='.*?'$", "EXEMPT=", t)
sys.exit(0 if norm(sys.argv[1]) == norm(sys.argv[2]) else 1)
PY
done)"
[ -z "$SDRIFT" ]; check $? "scripts match the template outside their TAILOR values" \
  "replace from the template, then re-apply the TAILOR lines: $(echo $SDRIFT)"

# 3. the tailored config resolves ---------------------------------------------------------------
AR_DEF="$(sed -n 's/^ANDROID_ROOT_DEFAULT="\(.*\)"$/\1/p' "$SCD/scripts/config.sh")"
[ -n "$AR_DEF" ] && { [ -f "$TARGET/$AR_DEF/settings.gradle.kts" ] || [ -f "$TARGET/$AR_DEF/settings.gradle" ]; }
check $? "config.sh ANDROID_ROOT_DEFAULT is set and is a Gradle root ('$AR_DEF')"
SUFFIX="$(sed -n 's/^ENTRY_SUFFIX="\(.*\)"$/\1/p' "$SCD/scripts/config.sh")"
grep -qF "<Feature>$SUFFIX" "$SC"
check $? "config.sh ENTRY_SUFFIX ('$SUFFIX') is the entry suffix the skill names"
for line in $(sed -nE 's/^(DS_DIRS_DEFAULT|SHARED_UI_DIRS_DEFAULT|THEME_DIRS_DEFAULT)="(.*)"$/\2/p' "$SCD/scripts/config.sh"); do
  [ -d "$TARGET/$AR_DEF/$line" ] || note "config.sh names $AR_DEF/$line, which does not exist yet (fine only if Appendix A says so)"
done

# 4. the snapshot: exact command, runs, non-zero counts ---------------------------------------------
grep -m1 'Immediate action' "$SC" | grep -qF 'run `bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh` from the repo root'
check $? "the Immediate action line is the one snapshot command, in one code span"
FRESH=$(mktemp) || exit 1
trap 'rm -f "$FRESH"' EXIT
( cd "$TARGET" && SNAPSHOT_ROOT="$PWD" SNAPSHOT_OUT="$FRESH" bash "$SCD/scripts/update-skill-context.sh" ) >/dev/null 2>&1
check $? "the snapshot runs clean from the repo root"
cmp -s "$FRESH" "$CTX"
check $? "installed snapshot equals a fresh run"
[ -s "$CTX" ] && grep -q '^## 10\. Scale' "$CTX"; check $? "the snapshot wrote assets/codebase-context.md through section 10"
! grep -qF "$TARGET" "$CTX" 2>/dev/null; check $? "the tracked snapshot names no absolute path (it would differ per checkout)"
row() { awk -F'|' -v k="$1" 'index($2, k) { gsub(/ /, "", $3); print $3 }' "$CTX" 2>/dev/null | head -1; }
[ "$(row 'kotlin source files')" -gt 0 ] 2>/dev/null && [ "$(row 'public composables')" -gt 0 ] 2>/dev/null
check $? "snapshot counts are non-zero (kotlin files $(row 'kotlin source files'), composables $(row 'public composables'))"
if grep -q '<!-- inventory: empty -->' "$CTX" 2>/dev/null; then
  ok "shared composable inventory is empty and says so"
  grep -qiE 'no shared composables|does not exist yet|none yet' "$SC"
  check $? "Appendix A explains the empty inventory"
else
  sed -n '/^## 4\./,/^## 5\./p' "$CTX" | awk -F'|' '/^\| `/ { gsub(/ /, "", $4); if ($4 + 0 > 0) found = 1 } END { exit !found }'
  check $? "at least one shared composable has a non-zero use count (name extraction works here)"
fi

# 5. the drift scan honours its contract --------------------------------------------------------------
DR="$(cd "$TARGET" && bash "$SCD/scripts/scan-drift.sh" 2>&1)"; DRC=$?
[ "$DRC" -eq 0 ] && printf '%s\n' "$DR" | tail -1 | grep -qE '^# total [0-9]+$'
check $? "scan-drift exits 0 and ends with '# total N'"
printf '%s\n' "$DR" | { grep -v '^# ' || true; } | awk -F'\t' 'NF && (NF != 3 || $2 !~ /:[0-9]+$/) { b = 1 } END { exit b }'
check $? "every finding is RULE<TAB>path:line<TAB>snippet"
( cd "$TARGET" && bash "$SCD/scripts/scan-drift.sh" no/such/path ) >/dev/null 2>&1; [ $? -eq 2 ]
check $? "scan-drift exits 2 on a usage error"

# 6. descriptions route correctly -------------------------------------------------------------------------
desc() { awk '/^description:/{f=1} f&&/^---$/{exit} f' "$1" | tr '\n' ' '; }
desc "$SC" | grep -q 'Do NOT' && desc "$SC" | grep -q 'android-component-checker'
check $? "creator description has a Do NOT clause naming android-component-checker"
desc "$CC" | grep -q 'Do NOT' && desc "$CC" | grep -q 'android-screen-creator'
check $? "checker description has a Do NOT clause naming android-screen-creator"

# 7. nothing from the bootstrap leaked -------------------------------------------------------------------
LEAK="$(grep -nE 'Gate B[123]|\bB[123]\b|Discovery Profile|discovery-checklist|android-baseline|house-verified|best-practice fill|generation-guide|design-harvest|screen-creator-bootstrap' "$SC" "$CC" 2>/dev/null)"
[ -z "$LEAK" ]; check $? "no bootstrap vocabulary or bootstrap-file pointer in either skill" "$(echo "$LEAK" | head -3)"

# 8. Appendix A: provenance, findings, cross-references ------------------------------------------------------
PROV="$(grep -A1 'detailed source of truth for how screens are built' "$SC" | tail -1)"
printf '%s' "$PROV" | grep -qiE 'generated from the project|assumed'
check $? "Appendix A carries a provenance sentence" "got: $PROV"
grep -q '^### Findings' "$SC"; check $? "Appendix A ends with a Findings section"
grep -q '^### 5.4 Quality rules' "$SC" && grep -qF '.claude/skills/android-screen-creator/SKILL.md' "$CC" && grep -qF '(§5.4)' "$CC"
check $? "the checker's pointer to the creator's Quality rules (§5.4) resolves"
PTR_BAD="$(for h in 'Component structure & commonization' 'Design system & tokens' 'Test convention' 'Forbidden patterns / house rules'; do
  grep -qF "\"$h\"" "$CC" && grep -qxF "### $h" "$SC" || echo "$h"; done)"
[ -z "$PTR_BAD" ] && ! grep -qE '^\| *command *\| *declared *\| *observed' "$CC"
check $? "the checker points at the creator's Appendix A sections instead of copying them (no second verify table)" \
  "port the template checker's Appendix A (pointers, no copied facts); unresolved: $(echo $PTR_BAD)"
SEEN="$(cd "$TARGET" && bash -c '. "$1"; printf "%s\n" "$SHARED_DIRS"' _ "$SCD/scripts/config.sh" 2>/dev/null)"
UNSEEN="$(awk '/^### Component structure/{f=1; next} f && /^### /{exit} f' "$SC" | grep -iE 'shared|domain-aware|design-system' \
  | grep -oE '`[A-Za-z0-9_./-]+/`' | tr -d '`' | sed 's|/$||' | sort -u | while read -r p; do
    # folders under these names are detected by config.sh once they exist
    case "/$p" in (*/ui/theme|*/designsystem/theme|*/ui/component|*/ui/components|*/ui/common|*/designsystem/component|*/designsystem/components|*/core/ui) continue ;; esac
    printf '%s\n' "$SEEN" | grep -qxF "$p" || echo "$p"
  done)"
[ -z "$UNSEEN" ]; check $? "every shared folder Appendix A names is one the scripts treat as shared" \
  "add it to DS_DIRS_DEFAULT or SHARED_UI_DIRS_DEFAULT in scripts/config.sh: $(echo $UNSEEN)"
NL="$(wc -l < "$SC" | tr -d ' ')"; NA="$(awk '/APPENDIX-A:START/{f=1} f{n++} /APPENDIX-A:END/{f=0} END{print n+0}' "$SC")"
SIZE="android-screen-creator/SKILL.md size budget ($NL lines, Appendix A $NA; warn above 600 or an Appendix A above 150, fail above 700)"
SUBS="$(awk '/APPENDIX-A:START/{f=1} /APPENDIX-A:END/{f=0} f&&/^### /{s=substr($0,5); next} f&&NF&&s!=""{n[s]++} END{for(k in n) print n[k] " " k}' "$SC" | sort -rn | head -3 | paste -sd ';' -)"
TIGHTEN="tighten Appendix A toward about 130 lines with the per-subsection budgets in generation-guide section 3 (longest, non-blank lines: $SUBS); restate no machine rule, keep each B2 decision as one line"
if [ "$NL" -le 600 ] && [ "$NA" -le 150 ]; then ok "$SIZE"; elif [ "$NL" -le 700 ]; then warn "$SIZE"; note "$TIGHTEN"; else bad "$SIZE"; note "$TIGHTEN"; fi
COLL="$(awk '/^## Step 3/{f=1} f&&/^```/{c++; if(c==2) exit} f' "$CC" | grep -oE '`[A-Z][A-Za-z0-9]*(\.kt)?[`:]' | tr -d '`:' | sed 's/\.kt$//' | sort -u \
  | while read -r n; do grep -rqw --include='*.kt' "$n" "$TARGET/$AR_DEF" 2>/dev/null && echo "$n"; done)"
[ -z "$COLL" ]; check $? "the checker's Step 3 example names nothing that exists in this repo" "collides: $(echo $COLL)"

# 9. citations resolve -------------------------------------------------------------------------------------
CITE="$(python3 - "$TARGET" "$SC" "$CC" <<'PY'
import os, re, sys
target, files = sys.argv[1], sys.argv[2:]
pat = re.compile(r'(?<![A-Za-z0-9_./-])([A-Za-z0-9_][A-Za-z0-9_./-]*\.(?:kt|kts|toml|xml|md|properties)):(\d+)')
bad = []
def cited(before):
    """The last literal a sentence names before its citation, as a regex: a prose dp value (24dp, written 24.dp
    in code), or the longest identifier of a span that reads as code (punctuation, no <Feature> placeholder).
    None when it ends on a bare word, which says too little to check."""
    seg = re.split(r'\.(?:kt|kts|toml|xml|md|properties):\d+`?', before[-400:])[-1]
    hits = [h for h in re.finditer(r'`([^`\n]+)`|\b(\d+)dp\b', re.split(r'\.\s|\n\s*\n|\n\s*- ', seg)[-1])
            if not re.search(r'\.(?:kt|kts|toml|xml|md|properties)$', h.group(1) or '')]  # a file name is no literal
    if not hits:
        return None
    span, dp = hits[-1].groups()
    if dp:
        return r'(?<![0-9.])' + dp + r'\.dp\b'
    if '<' in span or not re.search(r'[(.={:]', span):
        return None
    ids = sorted(re.findall(r'[A-Za-z_][A-Za-z0-9_]{3,}', span), key=len)
    return r'\b' + ids[-1] + r'\b' if ids else re.escape(span)
drift = []
skip = {'.git', '.claude', '.codex', 'build', '.gradle', '.kotlin', 'node_modules'}
every = []
for d, ds, ns in os.walk(target):
    ds[:] = [x for x in ds if x not in skip]
    every += [os.path.relpath(os.path.join(d, n), target) for n in ns]
for f in files:
    text = open(f, encoding='utf-8').read()
    for m in pat.finditer(text):
        path, line = m.groups()
        full = os.path.join(target, path)
        if not os.path.isfile(full):
            # a short citation such as status/StatusScreen.kt:24 names the one file ending in that path
            hits = [p for p in every if p == path or p.endswith('/' + path)]
            if len(hits) > 1:
                bad.append(f"{path}:{line} (matches {len(hits)} files, cite a longer suffix)"); continue
            if not hits:
                if '/' in path:
                    bad.append(path + ":" + line + " (no such file)")
                continue  # a bare name with no file is illustrative, as in the example report of the checker
            full = os.path.join(target, hits[0])
        lines = open(full, encoding='utf-8', errors='replace').read().splitlines()
        n = int(line)
        if n > len(lines):
            bad.append(path + ":" + line + " (past the end)"); continue
        # drift: the cited line lacks the literal its sentence names last, and a code line within 5 holds it
        # (the file was edited after the citation was written)
        tok = cited(text[:m.start()])
        has = lambda i: 0 < i <= len(lines) and re.search(tok, lines[i - 1])
        code = lambda i: has(i) and not lines[i - 1].lstrip().startswith(('//', '*', '/*', '<!--', '#'))
        if tok and not has(n):
            near = next((i for d in range(1, 6) for i in (n - d, n + d) if code(i)), None)
            if near:
                drift.append(f"{path}:{line} (line {near} holds what the sentence names)")
print("; ".join(sorted(set(bad))))
print("; ".join(sorted(set(drift))))
sys.exit(1 if bad else 0)
PY
)"; check $? "every file:line the pair cites exists" "$(printf '%s\n' "$CITE" | sed -n 1p)"
DRIFTED="$(printf '%s\n' "$CITE" | sed -n 2p)"; CS="every cited line still holds what its sentence names (a moved line is a stale citation)"
if [ -z "$DRIFTED" ]; then ok "$CS"; else warn "$CS"; note "$DRIFTED"; fi
LAYOUT_MISSING="$(awk '/^### Folder layout/{f=1} f&&/^```/{c++; if(c==2) exit; next} f&&c==1' "$SC" \
  | grep -oE '[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)+/?' | while read -r p; do
      case "$p" in (*'<'*|*'*'*) continue ;; esac
      [ -d "$TARGET/${p%%/*}" ] || continue
      [ -e "$TARGET/$p" ] || grep -qF "$p" <(grep -iE 'not exist|yet' "$SC") || echo "$p"
    done)"
[ -z "$LAYOUT_MISSING" ]; check $? "every concrete path in Appendix A's folder layout exists (or is declared not-yet-created)" "$LAYOUT_MISSING"

# 10. docs/design-system/mobile: Android parts filled or still marked, consistently ---------------------------
if [ "$DS_EXPECT" = no ]; then
  [ ! -d "$DS" ]; check $? "docs/design-system/mobile/ was not created (expected: no)"
elif [ ! -d "$DS" ]; then
  [ "$DS_EXPECT" != yes ]; check $? "docs/design-system/mobile/ exists$([ "$DS_EXPECT" = yes ] && echo ' (expected: yes)')"
  [ "$DS_EXPECT" = yes ] || note "no docs folder: fine only for the detected-theme, no-drift cell; Appendix A must point at the theme"
else
  for f in tokens.md components.md patterns.md inventory.md migration.md contrast.js; do
    [ -f "$DS/$f" ]; check $? "docs/design-system/mobile/$f exists"
  done
  # a part = text from a heading to the next heading of the same or higher level
  part() { awk -v h="$2" 'index($0, h) == 1 { f = 1; next } f && /^#+ / { exit } f' "$1"; }
  datarows() { grep -E '^\|' | grep -vE '^\|[-| ]*\|$' | awk -F'|' 'NR > 1 && $2 ~ /[^ ]/' | wc -l | tr -d ' '; }
  for spec in "tokens.md|### Android" "migration.md|## Android"; do
    f="${spec%%|*}"; h="${spec#*|}"; P="$(part "$DS/$f" "$h")"
    marked=0; printf '%s\n' "$P" | grep -q '^TODO(android)' && marked=1
    rows="$(printf '%s\n' "$P" | datarows)"
    if [ "$marked" = 1 ]; then [ "$rows" -eq 0 ]; else [ "$rows" -gt 0 ] || printf '%s\n' "$P" | grep -qiE 'none|nothing|no raw'; fi
    check $? "$f '$h': either still TODO(android) and empty, or filled with rows (marker $marked, rows $rows)"
  done
  INV_MARK=0; grep -q '^TODO(android)' "$DS/inventory.md" && INV_MARK=1
  INV_SET="$(awk -F'|' '/^\| / && $3 ~ /filled|partial|N\/A/ { n++ } END { print n + 0 }' "$DS/inventory.md")"
  [ "$INV_MARK" = 0 ] || [ "$INV_SET" -eq 0 ]
  check $? "inventory.md: Android statuses set and marker gone, or marker kept and every Android cell untouched (marker $INV_MARK, set $INV_SET)"
  if [ ! -d "$TARGET/apps/mobile/ios" ] && [ ! -f "$TARGET/project.yml" ] && [ -d "$TPL_DS" ]; then
    T_IOS="$(cat "$TPL_DS"/*.md | grep -c '^TODO(ios)')"; G_IOS="$(cat "$DS"/*.md | grep -c '^TODO(ios)')"
    [ "$T_IOS" = "$G_IOS" ]; check $? "no iOS app here, so every TODO(ios) marker is intact ($G_IOS of $T_IOS)"
  fi
  RATIOS="$(python3 - "$DS" <<'PY'
import pathlib, re, sys
def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
bad, n = [], 0
for p in pathlib.Path(sys.argv[1]).glob("*.md"):
    for i, line in enumerate(p.read_text().splitlines(), 1):
        for m in re.finditer(r"(\d+\.\d\d):1", line):
            hexes = re.findall(r"#([0-9A-Fa-f]{6})\b", line[:m.start()])
            if len(hexes) < 2:
                continue
            a, b = lum(hexes[-2]), lum(hexes[-1]); n += 1
            r = (max(a, b) + 0.05) / (min(a, b) + 0.05)
            if abs(r - float(m.group(1))) > 0.011:
                bad.append(f"{p.name}:{i} states {m.group(1)}:1, measures {r:.2f}:1")
print(f"{n} checked" + ("; " + "; ".join(bad) if bad else "")); sys.exit(1 if bad else 0)
PY
)"; check $? "every contrast ratio stated with its color pair recomputes ($RATIOS)"
fi

echo
echo "== needs a reader =="
cat <<'EOF'
  [ ] B2 asked the open fields (interactive run) or listed every auto-decision (headless run).
  [ ] Appendix A reads in this repo's vocabulary; the build order matches how it composes a screen.
  [ ] Every Appendix A sentence is cited or tagged `assumed`; the provenance line is honest.
  [ ] Verify commands are the observed ones; a failing one is named as a pre-existing blocker.
  [ ] The render line carries its condition, the read-only probe that voids it, and the rung once cleared.
  [ ] The checker's promotion section points at the creator's rule instead of repeating it.
  [ ] Only Android parts of docs/design-system/mobile/ changed: in each changed table row only the Android
      cell changed, and the shared Variants and Notes cells only gained `Android:` text.
  [ ] The Brief named every file written outside .claude/skills/.
EOF
echo
[ "$FAILED" -eq 0 ] && echo "recipe: all pass" || echo "recipe: FAILURES above"
exit "$FAILED"
