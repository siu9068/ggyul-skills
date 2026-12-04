#!/usr/bin/env bash
#
# macOS context snapshot for the macos-screen-creator skill (macos-component-checker reads it too).
# Writes ../assets/codebase-context.md: stack, targets, navigation (sidebar, scenes, commands), the
# DesignSystem inventory with use counts (the reuse baseline), feature-local views, models, clients,
# tokens, drift counts, tests, sandbox entitlements against the APIs that need them, and the Scale
# table every measured line in Appendix A expires against.
# Idempotent; writes nothing but its output file. macOS bash 3.2 + BSD tools, no other deps.
#
# Every listing is capped; when a cap bites the output says "...and N more". A silently truncated
# inventory reads as complete and quietly breaks the reuse scan that depends on it.
#
# Usage (from the repo root): bash .claude/skills/macos-screen-creator/scripts/update-skill-context.sh
# Before install (discovery): PROJECT_ROOT=<repo> SNAPSHOT_OUT=<temp file> bash <this file>
#   Without SNAPSHOT_OUT the output lands beside the script, so never run it uninstalled without one.

# -u only: a grep that matches nothing is the normal case in a section, never a reason to abort
# the whole snapshot. The steps that must not fail exit explicitly.
set -u
# byte order, not the machine's locale: sort and uniq must order the same on every clone
export LC_ALL=C

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# scripts/ -> macos-screen-creator/ -> skills/ -> .claude/ -> repo root
PROJECT_ROOT="$(cd "${PROJECT_ROOT:-$SCRIPT_DIR/../../../..}" && pwd -P)" || exit 1
OUTPUT="${SNAPSHOT_OUT:-$(cd "$SCRIPT_DIR/.." && pwd -P)/assets/codebase-context.md}"
export PROJECT_ROOT
cd "$PROJECT_ROOT" || exit 1
mkdir -p "$(dirname "$OUTPUT")" || exit 1

# ---- tailored at generation (edit these, nothing below) -------------------------------------
MACOS_ROOT_FIXED=""                     # e.g. apps/desktop/macos; empty = detect
# Folders of shared, domain-unaware UI, as `find -path` globs without a trailing slash, space-separated.
DS_DIRS='*/Sources/DesignSystem'
FOUNDATION_TARGETS='Core DesignSystem'  # not features: left out of the feature-local listing
# ---- end of tailoring -----------------------------------------------------------------------

CAP_ROWS=80; CAP_VIEWS=120; CAP_LIST=40

TMP="$(mktemp)"; LIST="$(mktemp)"; USES="$(mktemp)"; NP="$(mktemp)"
trap 'rm -f "$TMP" "$LIST" "$USES" "$NP"' EXIT

cap() {
  local n="$1" all total
  all="$(cat)"
  [ -z "$all" ] && return 0
  total="$(printf '%s\n' "$all" | wc -l | tr -d ' ')"
  printf '%s\n' "$all" | sed -n "1,${n}p"
  [ "$total" -gt "$n" ] && echo "...and $((total - n)) more (cap $n, raise CAP_* in update-skill-context.sh)"
  return 0
}

# A fresh clone must reproduce this file byte for byte, so every listing and read drops what a clone
# lacks: hidden paths (.build, .swiftpm, .serena) and whatever .gitignore ignores (a generated
# .xcodeproj, Config/Local.xcconfig). git never reports a tracked file as ignored.
# Keep these helpers and detect_macos_root in step with scan-drift.sh.
IN_GIT=0; git rev-parse --is-inside-work-tree >/dev/null 2>&1 && IN_GIT=1
notignored() {   # path list on stdin, minus git-ignored paths
  local all ign
  all="$(grep -v '^$')"
  [ -n "$all" ] || return 0
  if [ "$IN_GIT" = 1 ]; then
    ign="$(printf '%s\n' "$all" | tr '\n' '\0' | git check-ignore -z --stdin 2>/dev/null | tr '\0' '\n')"
    [ -n "$ign" ] && all="$(printf '%s\n' "$all" | grep -vxF -f <(printf '%s\n' "$ign"))"
  fi
  [ -n "$all" ] && printf '%s\n' "$all"
  return 0
}
keep() { grep -vE '(^|/)\.[^/]' | notignored; }   # no hidden component, not ignored
present() { [ -e "$1" ] && [ -n "$(printf '%s\n' "$1" | notignored)" ]; }
# app project specs: a project.yml only with a top-level `targets:` and a macOS app target, an
# .xcodeproj only when its project.pbxproj is not ignored (a generated one is absent from a clone) and
# builds for macosx. An iOS app (apps/mobile/ios, a project.yml saying `platform: iOS`) is never one.
is_mac_spec() {
  case "$1" in
    */apps/mobile/*|apps/mobile/*) return 1 ;;
    *project.yml) grep -q '^targets:' "$1" 2>/dev/null && grep -qE '^[[:space:]]+platform:[[:space:]]*"?macOS' "$1" 2>/dev/null ;;
    *project.pbxproj) grep -q 'SDKROOT = macosx' "$1" 2>/dev/null ;;
    *) grep -qE '\.macOS|destinations:[^,]*\.mac' "$1" 2>/dev/null ;;
  esac
}
app_specs() {
  while IFS= read -r p; do
    case "$p" in *.xcodeproj) p="$p/project.pbxproj" ;; esac
    is_mac_spec "$p" && echo "$p"
  done | keep | sed 's|/project\.pbxproj$||'
}
# one Tuist workspace holds many Project.swift files, so only workspaces and project specs count as apps
find_specs() {
  find . -maxdepth 4 \( -name project.yml -o -name Workspace.swift -o -name '*.xcodeproj' \) \
    -not -path '*/node_modules/*' -not -path '*/Tuist/*' 2>/dev/null | sort | app_specs
}
# apps/desktop/macos first (what macos-bootstrap makes in a monorepo), then a macOS app at the root,
# then the first macOS spec found. Never apps/mobile/ios: that is the iOS app, and a pair generated
# against it is wrong in every field at once.
detect_macos_root() {
  if [ -n "${MACOS_ROOT:-}" ] && [ -d "$MACOS_ROOT" ]; then echo "$MACOS_ROOT"; return; fi
  if [ -n "$MACOS_ROOT_FIXED" ] && [ -d "$MACOS_ROOT_FIXED" ]; then echo "$MACOS_ROOT_FIXED"; return; fi
  [ -d apps/desktop/macos ] && { echo apps/desktop/macos; return; }
  [ -n "$(ls -d project.yml ./*.xcodeproj Project.swift 2>/dev/null | app_specs)" ] && { echo .; return; }
  find_specs | head -1 | sed 's|/[^/]*$||'
}
MAC="$(detect_macos_root)"
[ -n "$MAC" ] || { echo "no macOS app root found: set MACOS_ROOT=<dir> or MACOS_ROOT_FIXED in this script" >&2; exit 1; }
CANDIDATES="$(find_specs | sed 's|/[^/]*$||; s|^\./||' | sort -u)"
N_CAND="$(printf '%s' "$CANDIDATES" | grep -c . || true)"

# all Swift sources outside build output; tests split out
find "$MAC" -type f -name '*.swift' -not -path '*/.build/*' -not -path '*/DerivedData/*' \
  -not -path '*.xcodeproj/*' -not -path '*/.swiftpm/*' -not -name 'Package.swift' -not -name 'Project.swift' \
  2>/dev/null | keep | sort > "$LIST"
SRC_LIST="$(grep -vE '/Tests/|Tests/' "$LIST" || true)"
TEST_LIST="$(grep -E '/Tests/|Tests/' "$LIST" || true)"
src_files() { printf '%s\n' "$SRC_LIST" | grep -v '^$' || true; }
in_src() { src_files | tr '\n' '\0' | xargs -0 grep -lE "$1" 2>/dev/null || true; }
in_tests() { printf '%s\n' "$TEST_LIST" | grep -v '^$' | tr '\n' '\0' | xargs -0 grep -lE "$1" 2>/dev/null || true; }
# source lines outside `#Preview` / `PreviewProvider` blocks and with comments blanked, as path<TAB>line:
# a NavigationStack or a Route inside a preview, or named in a doc comment, is not this app's navigation.
# Same brace tracking as scan-drift.sh.
src_files | tr '\n' '\0' | xargs -0 awk '
  function decomment(s,   o, i, n, ch, nx, q) {   # string-aware: a "//" inside a literal stays
    o = ""; n = length(s); q = 0
    for (i = 1; i <= n; i++) { ch = substr(s, i, 1); nx = substr(s, i + 1, 1)
      if (blk) { if (ch == "*" && nx == "/") { blk = 0; i++ }; continue }
      if (q) { o = o ch; if (ch == "\\") { o = o nx; i++ } else if (ch == "\"") q = 0; continue }
      if (ch == "/" && nx == "/") break
      if (ch == "/" && nx == "*") { blk = 1; i++; continue }
      if (ch == "\"") q = 1
      o = o ch }
    return o }
  FNR == 1 { inp = 0; d = 0; blk = 0 }
  blk || index($0, "/") { $0 = decomment($0) }
  !inp && /#Preview|:[[:space:]]*PreviewProvider/ { inp = 1; d = 0 }
  inp { t = $0; o = gsub(/\{/, "{", t); c = gsub(/\}/, "}", t); d += o - c; if (d <= 0 && (o + c) > 0) inp = 0; next }
  { print FILENAME "\t" $0 }' > "$NP" 2>/dev/null
# files with a non-preview line matching the regex (passed through ENVIRON: awk -v would eat backslashes)
in_np() { RE="$1" awk '{ i = index($0, "\t"); f = substr($0, 1, i - 1); if (!(f in s) && substr($0, i + 1) ~ ENVIRON["RE"]) { s[f] = 1; print f } }' "$NP"; }
cat_list() { printf '%s\n' "$1" | grep -v '^$' | while IFS= read -r x; do cat "$x"; done; }
# noglob: the DS_DIRS patterns are for find, and must not expand against the current directory
set -f; DS_FOUND="$(for g in $DS_DIRS; do find "$MAC" -type d -path "$g" 2>/dev/null; done | keep | sed 's|^\./||' | sort -u)"; set +f
PKGROOTS="$(find "$MAC" -name Package.swift -not -path '*/checkouts/*' 2>/dev/null | keep | sort | sed 's|/Package.swift$||; s|^\./||' | tr '\n' '|')"
# awk helpers shared by the per-file listings. Keep in step with scan-drift.sh: a file's module is the
# folder under Sources/ in a Swift package, or the folder that holds Sources/ (Tuist, XcodeGen).
META_AWK='
function isds(p,   k, d, i) { sub(/^\.\//, "", p); k = split(DSF, d, "\n"); for (i = 1; i <= k; i++) if (d[i] != "" && index(p "/", d[i] "/") == 1) return 1; return 0 }
function target(p,   i, base, rest) { sub(/^\.\//, "", p); i = index(p, "/Sources/"); if (i == 0) return "app"
  base = substr(p, 1, i - 1); rest = substr(p, i + 9)
  if (index("|" PKG, "|" base "|") > 0) { sub(/\/.*/, "", rest); return rest }
  sub(/.*\//, "", base); return base }'

MANIFESTS="$(find "$MAC" \( -name Package.swift -o -name Project.swift \) -not -path '*/checkouts/*' 2>/dev/null | keep | sort)"
if [ -f "$MAC/project.yml" ]; then GEN="XcodeGen (project.yml)"
elif [ -f "$MAC/Project.swift" ] || [ -n "$(find "$MAC" -maxdepth 3 -name Project.swift 2>/dev/null | keep | head -1)" ]; then GEN="Tuist (Project.swift)"
else GEN="plain .xcodeproj"; fi
# a generated project file is read from its spec, never from disk: it may be stale, or absent in a clone
PBX=""
[ "$GEN" = "plain .xcodeproj" ] && PBX="$(find "$MAC" -maxdepth 3 -name project.pbxproj 2>/dev/null | keep | sort | head -5)"
XCCONF="$(find "$MAC/Config" -maxdepth 1 -name '*.xcconfig' 2>/dev/null | keep | sort)"

# Manifest parser (Package.swift / Project.swift). Prints name<TAB>kind<TAB>deps<TAB>settings per
# target. Bracket-depth aware: a `.target(name: "Core")` inside a dependencies list is a dependency,
# not a declaration, and a settings array shared through a `let` is resolved.
PARSE_AWK='
function nostr(s) { gsub(/"([^"\\]|\\.)*"/, "\"\"", s); sub(/\/\/.*$/, "", s); return s }
function cnt(s, re,   t) { t = s; return gsub(re, "", t) }
function flush() { if (name != "") print name "\t" kind "\t" (deps == "" ? "-" : deps) "\t" (set == "" ? "-" : set); name = ""; kind = ""; deps = ""; set = "" }
function takedeps(s,   d) {
  gsub(/(package|path|condition|moduleAliases):[[:space:]]*("[^"]*"|\.[A-Za-z]+(\([^)]*\))?)/, "", s)
  while (match(s, /"[A-Za-z0-9_.-]+"/)) { d = substr(s, RSTART + 1, RLENGTH - 2); s = substr(s, RSTART + RLENGTH)
    if (index("," deps ",", "," d ",") == 0 && index(", " deps ", ", ", " d ", ") == 0) deps = deps (deps == "" ? "" : ", ") d } }
NR == FNR {
  if (!inlet && match($0, /^[[:space:]]*(public[[:space:]]+)?(let|var)[[:space:]]+[A-Za-z_][A-Za-z0-9_]*/)) {
    id = substr($0, RSTART, RLENGTH); sub(/.*(let|var)[[:space:]]+/, "", id); inlet = 1; bal = 0; hit = 0 }
  if (inlet) { c = nostr($0); bal += cnt(c, "[[(]") - cnt(c, "[])]"); if ($0 ~ /defaultIsolation\(MainActor/) hit = 1
    if (bal <= 0) { if (hit) iso[id] = 1; inlet = 0 } }
  next
}
{
  raw = $0; sub(/^[[:space:]]+/, "", raw); code = nostr($0); start = depth
  depth += cnt(code, "[[(]") - cnt(code, "[])]")
  if (raw ~ /^\/\//) next
  if (td == 0 && start == 1 && raw ~ /^targets:[[:space:]]*\[/) { td = 2; next }
  if (td <= 0) next
  if (start < td) { flush(); td = -1; next }
  if (start == td && raw ~ /^(Target)?\.(target|testTarget|executableTarget|macro|plugin|binaryTarget)\(/) {
    flush(); kind = raw; sub(/^(Target)?\./, "", kind); sub(/\(.*/, "", kind); indeps = 0 }
  if (kind == "") next
  if (name == "" && match($0, /name:[[:space:]]*"[A-Za-z0-9_]+"/)) { name = substr($0, RSTART, RLENGTH); sub(/^name:[[:space:]]*"/, "", name); sub(/"$/, "", name) }
  line = $0
  if (!indeps && match(line, /dependencies:[[:space:]]*\[/)) { indeps = 1; dbal = 0; line = substr(line, RSTART + RLENGTH - 1) }
  if (indeps) { piece = line; c = nostr(piece); n = length(piece); b = 0; cut = n
    for (i = 1; i <= n; i++) { ch = substr(piece, i, 1); if (ch == "[") b++; else if (ch == "]") { b--; if (dbal + b <= 0) { cut = i; break } } }
    takedeps(substr(piece, 1, cut)); dbal += b; if (dbal <= 0) indeps = 0 }
  if ($0 ~ /defaultIsolation\(MainActor/ && set !~ /MainActor/) set = set (set == "" ? "" : ", ") "defaultIsolation(MainActor)"
  if (match($0, /swiftSettings:[[:space:]]*[A-Za-z_][A-Za-z0-9_]*/)) { id = substr($0, RSTART, RLENGTH); sub(/swiftSettings:[[:space:]]*/, "", id)
    if (iso[id] && set !~ /MainActor/) set = set (set == "" ? "" : ", ") "defaultIsolation(MainActor) via " id }
  if ($0 ~ /resources:/ && set !~ /resources/) set = set (set == "" ? "" : ", ") "resources"
}
END { flush() }'
# one-line manifests (common in Tuist) are first split so `targets: [` and each declaration start a line
parse_manifest() {
  local n; n="$(mktemp)"
  awk '{ gsub(/targets:[[:space:]]*\[/, "\n&\n"); gsub(/(Target)?\.(target|testTarget|executableTarget|macro|plugin|binaryTarget)\(/, "\n&"); print }' "$1" > "$n"
  awk -v td=0 "$PARSE_AWK" "$n" "$n"; rm -f "$n"
}
PARSED="$(printf '%s\n' "$MANIFESTS" | grep -v '^$' | while IFS= read -r m; do parse_manifest "$m" | sed "s|^|$m	|"; done)"

{
  echo "# macOS context (auto-generated, do not edit by hand)"
  echo
  echo "> Replaces L0 exploration for macos-screen-creator and macos-component-checker."
  echo "> macOS root: \`$MAC\` (paths below are relative to the repo root)."
  echo
  echo "> **This file is the authority on counts.** A number in a skill's Appendix A was measured when"
  echo "> that skill was generated. Where it disagrees with the Scale table (section 11), this file wins"
  echo "> and that line is void: re-derive, never read a stale \"not applicable yet\" as permission to skip."
  echo
  if [ "${N_CAND:-0}" -gt 1 ]; then
    echo "> **$N_CAND macOS project roots found:** $(printf '%s' "$CANDIDATES" | tr '\n' ' '). This snapshot"
    echo "> describes \`$MAC\` only; confirm it is the app you meant, or re-run with \`MACOS_ROOT=<dir>\`."
    echo
  fi
  echo "---"
  echo
} > "$TMP"

# ---- 1. stack ---------------------------------------------------------------------------------
{
  echo "## 1. Stack"
  echo
  # the row depends on the spec and .gitignore patterns only, never on whether a generated project exists
  XCP=""
  case "$GEN" in
    XcodeGen*) PN="$(awk '/^name:/ { sub(/^name:[[:space:]]*/, ""); gsub(/["'"'"' ]/, ""); print; exit }' "$MAC/project.yml")"
               XCP="${PN:-App}.xcodeproj"; XROW="${PN:+$XCP, }generated from project.yml (\`xcodegen generate\`)" ;;
    Tuist*)    XCP="App.xcodeproj"; XROW="generated from Project.swift (\`tuist generate\`)" ;;
    *)         XCP="$(printf '%s\n' "$PBX" | head -1 | sed 's|/project\.pbxproj$||')"; XCP="${XCP#"$MAC"/}"; XROW="${XCP:-none}" ;;
  esac
  TRACK="n/a"
  if [ -n "$XCP" ] && [ "$IN_GIT" = 1 ]; then
    if git check-ignore -q "$MAC/$XCP/project.pbxproj" 2>/dev/null; then TRACK="gitignored"; else TRACK="not gitignored"; fi
  fi
  TOOLS="$(printf '%s\n' "$MANIFESTS" | grep 'Package.swift$' | while IFS= read -r m; do sed -n 's|^// swift-tools-version:[[:space:]]*||p' "$m" | head -1; done | sort -u | tr '\n' ' ')"
  DEPLOY="$( { sed -n '/deploymentTarget:/,/^[^[:space:]]/p' "$MAC/project.yml" 2>/dev/null | grep -E '^[[:space:]]+macOS:' | head -1 | sed 's/.*macOS:[[:space:]]*//; s/"//g'; \
              printf '%s\n' "$PBX" | grep -v '^$' | while IFS= read -r x; do grep -hoE 'MACOSX_DEPLOYMENT_TARGET = [0-9.]+' "$x"; done | head -1 | grep -oE '[0-9.]+$'; } | head -1)"
  PLAT="$(printf '%s\n' "$MANIFESTS" | grep -v '^$' | while IFS= read -r m; do grep -oE '\.(iOS|macOS|watchOS|tvOS|visionOS)\(\.v[0-9_]+\)' "$m"; done | sort -u | tr '\n' ' ')"
  setting() { { cat "$MAC/project.yml" "$MAC/Project.swift" 2>/dev/null; cat_list "$PBX"; cat_list "$XCCONF"; } \
              | grep -oE "$1[[:space:]]*[:=][[:space:]]*\"?[A-Za-z0-9.]+" | head -1 | sed -E 's/.*[:=][[:space:]]*"?//'; }
  ISO_TARGETS="$(printf '%s\n' "$PARSED" | awk -F'\t' '$5 ~ /MainActor/ {print $2}' | sort -u | tr '\n' ' ')"
  LINT="none found"
  present "$MAC/.swiftlint.yml" && LINT="SwiftLint (.swiftlint.yml)"
  present "$MAC/.swift-format" && LINT="swift-format (.swift-format)"
  CATALOG="$(find "$MAC" \( -name '*.xcstrings' -o -name 'Localizable.strings' \) 2>/dev/null | keep | sort | sed 's|^\./||' | tr '\n' ' ')"
  REMOTE="$( { printf '%s\n' "$MANIFESTS" | grep -v '^$' | while IFS= read -r m; do grep -oE '\.(package|remote)\(url:[[:space:]]*"[^"]+"' "$m" | sed -E 's/.*"([^"]+)"/\1/'; done; \
              grep -E '^[[:space:]]+url:' "$MAC/project.yml" 2>/dev/null | sed 's/.*url:[[:space:]]*//'; \
              printf '%s\n' "$PBX" | grep -v '^$' | while IFS= read -r x; do grep -oE 'repositoryURL = "[^"]+"' "$x" | sed -E 's/.*"([^"]+)"/\1/'; done; \
              find "$MAC" -name Package.resolved 2>/dev/null | keep | while IFS= read -r r; do grep -oE '"(location|repositoryURL)"[[:space:]]*:[[:space:]]*"[^"]+"' "$r" | sed -E 's/.*"([^"]+)"$/\1/'; done; \
            } | sed 's/\.git$//' | sort -u | tr '\n' ' ')"
  echo "| item | value |"
  echo "|------|-------|"
  echo "| project generator | $GEN |"
  echo "| xcodeproj | $XROW ($TRACK) |"
  echo "| swift-tools-version | ${TOOLS:-no Package.swift} |"
  echo "| deployment target | ${DEPLOY:-unknown} |"
  echo "| package platforms | ${PLAT:-none} (macOS alone means Mac-only API needs no guard; an extra platform entry means Mac-only API goes behind \`#if os(macOS)\`) |"
  APPPLAT="$(grep -E '^[[:space:]]+platform:' "$MAC/project.yml" 2>/dev/null | sed 's/.*platform:[[:space:]]*//; s/"//g' | sort -u | tr '\n' ' ')"
  echo "| project.yml target platforms | ${APPPLAT:-n/a} |"
  echo "| SWIFT_VERSION | $(setting SWIFT_VERSION) |"
  echo "| SWIFT_DEFAULT_ACTOR_ISOLATION (app) | $(setting SWIFT_DEFAULT_ACTOR_ISOLATION) |"
  echo "| SWIFT_APPROACHABLE_CONCURRENCY | $(setting SWIFT_APPROACHABLE_CONCURRENCY) |"
  echo "| targets with default isolation MainActor | ${ISO_TARGETS:-none} |"
  echo "| lint | $LINT |"
  echo "| string catalog | ${CATALOG:-none} |"
  echo "| remote packages | ${REMOTE:-none} |"
  echo "| @Observable / ObservableObject | $(in_src '@Observable' | grep -c . || true) files / $(in_src 'ObservableObject' | grep -c . || true) files |"
  echo "| TCA / swift-dependencies imports | $(in_src '^[^/]*import (ComposableArchitecture|Dependencies)' | grep -c . || true) files |"
  echo
} >> "$TMP"

# ---- 2. targets -------------------------------------------------------------------------------
{
  echo "## 2. Targets"
  echo
  [ -z "$MANIFESTS" ] && { echo "_no Package.swift or Project.swift under the macOS root_"; echo; }
  printf '%s\n' "$MANIFESTS" | grep -v '^$' | while IFS= read -r m; do
    echo "\`${m#./}\`"
    echo
    echo "| target | kind | dependencies | settings |"
    echo "|--------|------|--------------|----------|"
    printf '%s\n' "$PARSED" | awk -F'\t' -v M="$m" '$1 == M { print "| " $2 " | " $3 " | " $4 " | " $5 " |" }'
    echo
  done
  if [ -f "$MAC/project.yml" ]; then
    echo "project.yml targets:"
    echo
    awk '/^targets:/{t=1; next} /^[^[:space:]#]/{t=0} t && /^  [A-Za-z0-9_-]+:/{n=$1; sub(/:$/,"",n); print "- `" n "`"}' "$MAC/project.yml"
    echo
    # test targets any scheme runs: schemes.<s>.test.targets and targets.<t>.scheme.testTargets
    SCHEME_TESTS="$(awk '
      function ind(s) { match(s, /^ */); return RLENGTH }
      /^[[:space:]]*(#|$)/ { next }
      { i = ind($0); l = $0; sub(/^ +/, "", l); while (sp > 0 && si[sp] >= i) sp--
        if (l ~ /^- /) { p = ""; for (k = 1; k <= sp; k++) p = p "/" sk[k]
          if (p ~ /^\/schemes\/[^\/]+\/test\/targets$/ || p ~ /^\/targets\/[^\/]+\/scheme\/testTargets$/) {
            v = l; sub(/^- +/, "", v); sub(/^(name|package|target):[[:space:]]*/, "", v); sub(/[[:space:]]+#.*/, "", v); gsub(/"/, "", v); print v }
          next }
        if (match(l, /^[^:]+:/)) { sp++; sk[sp] = substr(l, 1, RLENGTH - 1); si[sp] = i } }' "$MAC/project.yml")"
    echo "Test targets run by a scheme:"
    echo
    printf '%s\n' "${SCHEME_TESTS:-(none)}" | sed 's/^/- /'
    echo
    # paired convention, measured: every package test target should be run by a scheme
    printf '%s\n' "$PARSED" | awk -F'\t' '$3 == "testTarget" {print $1 "\t" $2}' | while IFS='	' read -r m t; do
      printf '%s\n' "$SCHEME_TESTS" | grep -qE "(/|^)$t\$" || echo "> **Not in any scheme test list:** \`$t\` (in \`${m#./}\`, absent from project.yml). xcodebuild test never runs it."
    done
    echo
  fi
  if [ -n "$PBX" ] && [ ! -f "$MAC/project.yml" ]; then
    printf '%s\n' "$PBX" | while IFS= read -r x; do
      echo "Native targets in \`${x#./}\`:"; echo
      awk '/isa = PBXNativeTarget/{f=1} f && /name = /{n=$0; sub(/.*name = /,"",n); sub(/;.*/,"",n); print "- `" n "`"; f=0}' "$x" | sort -u
      grep -q 'PBXFileSystemSynchronizedRootGroup' "$x" && echo "- buildable folders: yes (a new file needs no project edit)"
      echo
    done
  fi
} >> "$TMP"
PKG_TARGETS_N="$(printf '%s\n' "$PARSED" | awk -F'\t' '$3 != "testTarget" && $2 != "" {print $2}' | sort -u | grep -c . || true)"

# ---- 3. navigation ----------------------------------------------------------------------------
# A Mac window is a sidebar NavigationSplitView: a top-level screen is a case of the sidebar enum plus
# a branch of the detail switch. Drill-down inside a detail may use a NavigationStack with a Route enum.
ROUTES_N=0; SIDEBARS_N=0
# enum_cases <file> <enum regex>: "- `Name` (file): case, case", top-level cases only, from the
# preview- and comment-filtered lines
enum_cases() {
  RF="$1" ER="$2" awk -v F="${1#./}" '
    index($0, ENVIRON["RF"] "\t") != 1 { next }
    { $0 = substr($0, length(ENVIRON["RF"]) + 2) }
    $0 ~ ENVIRON["ER"] && !inr {
      n = $0; sub(/.*enum[[:space:]]+/, "", n); sub(/[[:space:]]*:.*/, "", n); inr = 1; d = 0; cs = "" }
    inr { pre = d; o = gsub(/\{/, "{"); c = gsub(/\}/, "}"); d += o - c
      if (pre == 1 && $0 ~ /^[[:space:]]*case[[:space:]]/) { x = $0; sub(/^[[:space:]]*case[[:space:]]+/, "", x); sub(/[[:space:]]+$/, "", x); cs = cs (cs == "" ? "" : ", ") x }
      if (d <= 0 && (o + c) > 0) { print "- `" n "` (" F "): " cs; inr = 0 } }' "$NP"
}
SIDEBAR_RE='enum[[:space:]]+[A-Za-z0-9_]*(Sidebar|Item|Section|Tab|Panel)[A-Za-z0-9_]*[[:space:]]*:[^{]*CaseIterable'
ROUTE_RE='enum[[:space:]]+[A-Za-z0-9_]*(Route|Destination|Screen)[[:space:]]*:[^{]*Hashable'
{
  echo "## 3. Navigation"
  echo
  SIDEBAR_FILES="$(in_np "$SIDEBAR_RE")"
  SIDEBARS_N="$(printf '%s' "$SIDEBAR_FILES" | grep -c . || true)"
  SIDEBAR_ROWS="$(printf '%s\n' "$SIDEBAR_FILES" | grep -v '^$' | while IFS= read -r f; do enum_cases "$f" "$SIDEBAR_RE"; done)"
  if [ -n "$SIDEBAR_ROWS" ]; then
    echo "Sidebar enums (one case per top-level screen):"
    echo
    printf '%s\n' "$SIDEBAR_ROWS"
  else
    echo "_no sidebar enum (enum ...Item / ...Sidebar / ...Section: CaseIterable) found_"
  fi
  echo
  # the detail closure of each NavigationSplitView: its case labels, and whether it ends in default:
  DETAIL="$(awk -F'\t' '
      { f = $1; l = substr($0, length(f) + 2) }
      f != pf { ind = 0; pf = f }
      # braces count from `detail:` on: the `} detail: {` line also closes the sidebar closure
      !ind && l ~ /detail:[[:space:]]*\{/ { ind = 1; d = 0; cs = ""; df = 0; l = substr(l, index(l, "detail:")) }
      ind { o = gsub(/\{/, "{", l); c = gsub(/\}/, "}", l); d += o - c
        if (l ~ /^[[:space:]]*case[[:space:]]+\./) { x = l; sub(/^[[:space:]]*case[[:space:]]+/, "", x); sub(/:.*/, "", x); gsub(/[.[:space:]]/, "", x); cs = cs (cs == "" ? "" : ",") x }
        if (l ~ /^[[:space:]]*default[[:space:]]*:/) df = 1
        if (d <= 0) { sub(/^\.\//, "", f); print f "\t" cs "\t" df; ind = 0 } }' "$NP")"
  if [ -n "$DETAIL" ]; then
    echo "Split-view detail switches (the branch a new sidebar case needs):"
    echo
    printf '%s\n' "$DETAIL" | awk -F'\t' '{ gsub(/,/, ", ", $2); print "- `" $1 "`: " ($2 == "" ? "(no case labels)" : $2) ($3 == 1 ? " (ends in `default:`, so a missing branch compiles)" : "") }'
    echo
    # paired convention, measured: every sidebar case has a detail branch
    LABELS=",$(printf '%s\n' "$DETAIL" | cut -f2 | tr '\n' ',')"
    printf '%s\n' "$SIDEBAR_ROWS" | grep -v '^$' | while IFS= read -r r; do
      n="$(printf '%s' "$r" | sed -E 's/^- `([^`]+)`.*/\1/')"; cases="$(printf '%s' "$r" | sed -E 's/^[^:]*\): //')"
      printf '%s\n' "$cases" | tr ',' '\n' | sed -E 's/^[[:space:]]+//; s/[(:= ].*//' | grep -v '^$' | while IFS= read -r c; do
        case "$LABELS" in *",$c,"*) ;; *) echo "> **Sidebar case with no detail branch:** \`$n.$c\` (a \`default:\` in the detail switch lets this compile)." ;; esac
      done
    done
    echo
  fi
  ROUTE_FILES="$(in_np "$ROUTE_RE")"
  ROUTES_N="$(printf '%s' "$ROUTE_FILES" | grep -c . || true)"
  if [ -n "$ROUTE_FILES" ]; then
    echo "Route enums (drill-down inside a detail column):"
    echo
    printf '%s\n' "$ROUTE_FILES" | while IFS= read -r f; do enum_cases "$f" "$ROUTE_RE"; done
  else
    echo "_no Route enum (enum ...Route: Hashable) found_"
  fi
  echo
  echo "| construct | files |"
  echo "|-----------|-------|"
  for pair in 'NavigationSplitView|NavigationSplitView[[:space:]]*[({]' 'NavigationStack(path:|NavigationStack\(path:' \
              'NavigationStack (bare)|NavigationStack[[:space:]]*\{' 'navigationDestination(for:|navigationDestination\(for:' \
              'NavigationLink|NavigationLink[[:space:]]*[({]' '.inspector(|\.inspector\(' '.sheet(|\.sheet\(' \
              'WindowGroup|WindowGroup[[:space:]]*[({]' 'Window (single)|(^|[^A-Za-z])Window[[:space:]]*\(' \
              'Settings scene|(^|[^A-Za-z.])Settings[[:space:]]*\{' 'MenuBarExtra|MenuBarExtra[[:space:]]*[({]' \
              '.commands|\.commands[[:space:]]*\{' 'keyboardShortcut|\.keyboardShortcut\(' 'openWindow|openWindow' \
              'onOpenURL (deep links)|onOpenURL' 'TabView|TabView[[:space:]]*[({]' 'NavigationView (legacy)|NavigationView[[:space:]]*\{'; do
    label="${pair%%|*}"; re="${pair#*|}"
    echo "| $label | $(in_np "$re" | sed 's|^\./||' | awk '{ n++; if (n <= 8) l = l (l == "" ? "" : " ") $0 } END { print l (n > 8 ? " and " n - 8 " more" : "") }') |"
  done
  echo
  IDS="$(awk -F'\t' '{ l = substr($0, length($1) + 2); while (match(l, /(WindowGroup|Window)[[:space:]]*\([^)]*id:[[:space:]]*"[^"]+"/)) { m = substr(l, RSTART, RLENGTH); l = substr(l, RSTART + RLENGTH); sub(/.*id:[[:space:]]*"/, "", m); sub(/"$/, "", m); print m } }' "$NP" | sort -u | tr '\n' ' ' | sed 's/ $//')"
  echo "Window ids (\`openWindow(id:)\` targets): ${IDS:-none}"
  echo
  # a window whose first content is a NavigationStack: the iPhone shape on a wide window
  STACKROOT="$(awk -F'\t' '
      { f = $1; l = substr($0, length(f) + 2) }
      f != pf { w = 0; pf = f }
      w && l !~ /^[[:space:]]*$/ { if (l ~ /^[[:space:]]*NavigationStack/) { sub(/^\.\//, "", f); print "`" f "`" }; w = 0 }
      l ~ /(WindowGroup|Window)[[:space:]]*(\([^)]*\))?[[:space:]]*\{[[:space:]]*$/ { w = 1 }' "$NP")"
  if [ -n "$STACKROOT" ]; then
    printf '%s\n' "$STACKROOT" | sed 's/^/> **Window whose root is a NavigationStack:** /; s/$/ (a pushed stack leaves most of a Mac window empty; a sidebar split view is the window shape)./'
    echo
  fi
} >> "$TMP"

# ---- 4. DesignSystem inventory (the reuse baseline) -------------------------------------------
DS_ROWS=0
{
  echo "## 4. Shared UI: DesignSystem components, styles, modifiers, tokens (reuse baseline)"
  echo
  echo "> \`uses\` = Swift files outside the defining file that name it; a style also counts the files"
  echo "> using a \`ds\` member that returns it (\`.buttonStyle(.dsPrimary)\`). Matching is by name, so"
  echo "> two same-named symbols merge. 0 or 1 users: should it live in a feature? Promoting a feature"
  echo "> view follows the rule in macos-screen-creator section 5.2."
  echo
  # rows: kind|name|file|line|aliases (ds members declared in the same file that mention the type)
  ROWS="$(printf '%s\n' "$DS_FOUND" | grep -v '^$' | while IFS= read -r d; do
      find "$d" -type f -name '*.swift' | keep | sort | while IFS= read -r f; do
        grep -nE 'struct[[:space:]]+[A-Za-z0-9_]+(<[^>]*>)?[[:space:]]*:[^{]*(View|Style|ViewModifier)([[:space:]]+where|[[:space:]]*(,|\{|$))' "$f" 2>/dev/null \
          | while IFS=: read -r ln rest; do
              n="$(echo "$rest" | sed -E 's/.*struct[[:space:]]+([A-Za-z0-9_]+).*/\1/')"
              k="view"; echo "$rest" | grep -qE ':[^{]*Style' && k="style"; echo "$rest" | grep -qE ':[^{]*ViewModifier' && k="modifier"
              al="$(grep -oE "(static|func)[^{=]*[[:space:]](ds[A-Z][A-Za-z0-9_]*)[^{=]*$n" "$f" | grep -oE 'ds[A-Z][A-Za-z0-9_]*' | sort -u | tr '\n' ',')"
              echo "$k|$n|${f#./}|$ln|$al"
            done
        grep -nE '(static[[:space:]]+(let|var|func)|func)[[:space:]]+ds[A-Z][A-Za-z0-9_]*' "$f" 2>/dev/null \
          | while IFS=: read -r ln rest; do
              n="$(echo "$rest" | sed -E 's/.*(let|var|func)[[:space:]]+(ds[A-Z][A-Za-z0-9_]*).*/\2/')"
              echo "member|$n|${f#./}|$ln|"
            done
      done
    done)"
  # one row per name and file: a token declared in both branches of an `#if` is one entry (the first line)
  ROWS="$(printf '%s\n' "$ROWS" | awk -F'|' 'NF && !seen[$1 FS $2 FS $3]++')"
  DS_ROWS="$(printf '%s' "$ROWS" | grep -c . || true)"
  if [ "$DS_ROWS" -gt 0 ]; then
    # one pass over every source file for every name, instead of one grep per row
    NAMES="$(printf '%s\n' "$ROWS" | awk -F'|' '{print $2; n = split($5, a, ","); for (i = 1; i <= n; i++) if (a[i] != "") print a[i]}' | sort -u | tr '\n' '|' | sed 's/|$//')"
    src_files | tr '\n' '\0' | xargs -0 grep -oHwE "($NAMES)" 2>/dev/null | sed 's|^\./||' | sort -u > "$USES"
    # a file that declares a name is not a user of it (two same-named ds members must not count each other)
    TABLE="$(printf '%s\n' "$ROWS" | awk -F'|' -v U="$USES" '
      BEGIN { while ((getline l < U) > 0) { i = index(l, ":"); f = substr(l, 1, i - 1); s = substr(l, i + 1); files[s] = files[s] f "\n" } }
      { r[NR] = $0; isdef[$2, $3] = 1 }
      END { for (x = 1; x <= NR; x++) { split(r[x], a, "|"); n = a[2]; def = a[3]; c = 0; delete seen
          k = split(n "," a[5], names, ",")
          for (j = 1; j <= k; j++) { if (names[j] == "") continue; m = split(files[names[j]], fl, "\n")
            for (q = 1; q <= m; q++) if (fl[q] != "" && fl[q] != def && !((names[j], fl[q]) in isdef) && !(fl[q] in seen)) { seen[fl[q]] = 1; c++ } }
          print "| " a[1] " | `" (a[1] == "member" ? "." : "") n "` | " def ":" a[4] " | " c " |" } }')"
  fi
  [ -n "$DS_FOUND" ] && { echo "Folders: $(printf '%s' "$DS_FOUND" | sed 's|^\./||' | tr '\n' ' ')"; echo; }
  echo "| kind | name | defined at | uses |"
  echo "|------|------|------------|------|"
  if [ "$DS_ROWS" -eq 0 ]; then
    echo "<!-- inventory: empty -->"
    echo "| _(no shared UI: no folder matches \`$DS_DIRS\`, or it defines nothing)_ | - | - | - |"
  else
    printf '%s\n' "$TABLE" | cap "$CAP_ROWS"
    SH="$(printf '%s\n' "$TABLE" | awk -F'|' '{gsub(/ /,"",$5); if ($5+0 >= 2) n++} END{print n+0}')"
    echo
    echo "**$SH of $DS_ROWS** shared entries have 2+ users today."
  fi
  echo
} >> "$TMP"

# ---- 5. feature-local views -------------------------------------------------------------------
VIEWS_N=0
{
  echo "## 5. Feature-local views"
  echo
  echo "> A role the new screen needs that already exists in ANOTHER feature is a **promote** candidate,"
  echo "> never a rebuild. Features cannot import each other, so a copy is how duplication starts."
  echo
  VROWS="$(src_files | tr '\n' '\0' | xargs -0 grep -nE 'struct[[:space:]]+[A-Za-z0-9_]+(<[^>]*>)?[[:space:]]*:[^{]*View([[:space:]]+where|[[:space:]]*(,|\{|$))' 2>/dev/null \
    | awk -v DSF="$DS_FOUND" -v PKG="$PKGROOTS" -v FOUND="$FOUNDATION_TARGETS" "$META_AWK"'
      { i = index($0, ":"); f = substr($0, 1, i - 1); r = substr($0, i + 1); j = index(r, ":"); ln = substr(r, 1, j - 1); r = substr(r, j + 1)
        if (isds(f)) next; t = target(f); if (index(" " FOUND " ", " " t " ") > 0) next
        n = r; sub(/.*struct[[:space:]]+/, "", n); sub(/[^A-Za-z0-9_].*/, "", n); sub(/^\.\//, "", f)
        print t "|" n "|" f ":" ln }')"
  VIEWS_N="$(printf '%s' "$VROWS" | grep -c . || true)"
  echo "| target | view | defined at |"
  echo "|--------|------|------------|"
  printf '%s\n' "$VROWS" | grep -v '^$' | awk -F'|' '{print "| " $1 " | `" $2 "` | " $3 " |"}' | cap "$CAP_VIEWS"
  echo
  DUPS="$(printf '%s\n' "$VROWS" | grep -v '^$' | awk -F'|' '{print $2 "|" $1}' | sort -u | awk -F'|' '{c[$1]++; t[$1]=t[$1] (t[$1]==""?"":", ") $2} END{for (n in c) if (c[n]>1) print "- `" n "` in " t[n]}' | sort)"
  echo "Same view name in 2+ targets (a duplicate role until a read proves otherwise):"
  echo
  printf '%s\n' "${DUPS:-(none)}"
  echo
} >> "$TMP"

# ---- 6. models --------------------------------------------------------------------------------
MODELS_N=0
{
  echo "## 6. Models and state"
  echo
  MROWS="$(in_src '@Observable' | while IFS= read -r f; do
      awk -v F="${f#./}" '
        /@Observable/ { o = 1 }
        o && /class[[:space:]]+[A-Za-z0-9_]+/ { n = $0; sub(/.*class[[:space:]]+/, "", n); sub(/[^A-Za-z0-9_].*/, "", n); cur = n; o = 0; print "M|" cur "|" F ":" NR; next }
        cur != "" && /enum[[:space:]]+(State|ViewState|LoadState|Phase)[^A-Za-z0-9_]/ { s = 1; d = 0; cs = ""; sn = $0; sub(/.*enum[[:space:]]+/, "", sn); sub(/[^A-Za-z0-9_].*/, "", sn) }
        s { pre = d; oo = gsub(/\{/, "{"); cc = gsub(/\}/, "}"); d += oo - cc
            if (pre == 1 && $0 ~ /^[[:space:]]*case[[:space:]]/) { x = $0; sub(/^[[:space:]]*case[[:space:]]+/, "", x); cs = cs (cs == "" ? "" : ", ") x }
            if (d <= 0 && (oo + cc) > 0) { print "S|" cur "|" sn ": " cs; s = 0 } }' "$f"
    done)"
  MODELS_N="$(printf '%s\n' "$MROWS" | grep -c '^M|' || true)"
  if [ "$MODELS_N" -gt 0 ]; then
    printf '%s\n' "$MROWS" | awk -F'|' '$1=="M"{print "- `" $2 "` (" $3 ")"} $1=="S"{print "  - state `" $3 "`"}' | cap "$CAP_LIST"
  else
    echo "_no @Observable model found_"
  fi
  LEG="$(in_src 'ObservableObject' | sed 's|^\./||' | tr '\n' ' ')"
  [ -n "$LEG" ] && { echo; echo "Legacy ObservableObject (do not copy): $LEG"; }
  echo
} >> "$TMP"

# ---- 7. clients -------------------------------------------------------------------------------
{
  echo "## 7. Clients and services (the behaviour half of the reuse scan)"
  echo
  PROTOS="$(src_files | tr '\n' '\0' | xargs -0 grep -nE 'protocol[[:space:]]+[A-Za-z0-9_]*(Client|Service|Repository|API|Provider)[[:space:]]*(:|\{)' 2>/dev/null || true)"
  if [ -n "$PROTOS" ]; then
    printf '%s\n' "$PROTOS" | while IFS=: read -r f ln rest; do
      n="$(echo "$rest" | sed -E 's/.*protocol[[:space:]]+([A-Za-z0-9_]+).*/\1/')"
      fns="$(awk '/protocol[[:space:]]+'"$n"'([^A-Za-z0-9_]|$)/{p=1} p && /func[[:space:]]/{x=$0; sub(/^[[:space:]]*/,"",x); printf "%s%s", (c++?"; ":""), x} p && /^}/{exit}' "$f")"
      conf="(struct|class|actor)[[:space:]]+[A-Za-z0-9_]+[[:space:]]*:[^{]*$n([^A-Za-z0-9_]|\$)"
      all="$(src_files | tr '\n' '\0' | xargs -0 grep -hoE "$conf" 2>/dev/null | sed -E 's/^(struct|class|actor)[[:space:]]+([A-Za-z0-9_]+).*/\2/' | sort -u)"
      # Preview*/Mock*/Fake* conformers in sources are fakes for previews, not implementations
      impl="$(printf '%s\n' "$all" | grep -vE '^(Preview|Mock|Fake)' | grep -v '^$' | tr '\n' ' ' | sed 's/ $//')"
      fakes="$( { printf '%s\n' "$TEST_LIST" | grep -v '^$' | tr '\n' '\0' | xargs -0 grep -hoE "$conf" 2>/dev/null | sed -E 's/^(struct|class|actor)[[:space:]]+([A-Za-z0-9_]+).*/\2/'
                  printf '%s\n' "$all" | grep -E '^(Preview|Mock|Fake)'; } | grep -v '^$' | sort -u | tr '\n' ' ' | sed 's/ $//')"
      echo "- \`$n\` (${f#./}:$ln)${fns:+: $fns}"
      echo "  - implementations: ${impl:-none}; test and preview fakes: ${fakes:-none}"
    done | cap "$CAP_LIST"
  else
    echo "_no protocol named ...Client / ...Service / ...Repository found_"
  fi
  echo
  echo "Codable types: $(in_src '(struct|enum)[[:space:]]+[A-Za-z0-9_]+[[:space:]]*:[^{]*(Codable|Decodable)' | sed 's|^\./||' | tr '\n' ' ')"
  echo
} >> "$TMP"

# ---- 8. tokens and drift ----------------------------------------------------------------------
DRIFT_N="not run"
{
  echo "## 8. Theme, tokens, drift"
  echo
  TOK="$(src_files | tr '\n' '\0' | xargs -0 grep -lE 'enum[[:space:]]+(Spacing|Radius)([^A-Za-z0-9_]|$)|extension[[:space:]]+(Color|Font|ShapeStyle)' 2>/dev/null || true)"
  if [ -n "$TOK" ]; then
    echo "Token sources:"
    echo
    printf '%s\n' "$TOK" | while IFS= read -r f; do
      echo "- \`${f#./}\`: $(grep -hoE 'static[[:space:]]+(let|var)[[:space:]]+[A-Za-z0-9_]+[^=]*=[[:space:]]*[^/]*' "$f" | sed -E 's/static[[:space:]]+(let|var)[[:space:]]+//; s/[[:space:]}]+$//' | head -30 | tr '\n' ';' | sed 's/;$//; s/;/; /g')"
    done
  else
    echo "_no Swift token source (enum Spacing / enum Radius / extension Color or Font) found_"
  fi
  echo
  SETS="$(find "$MAC" -name '*.colorset' 2>/dev/null | keep | sed -E 's|.*/||; s|\.colorset$||' | sort -u | tr '\n' ' ')"
  NODARK="$(find "$MAC" -path '*.colorset/Contents.json' 2>/dev/null | keep | sort | while IFS= read -r c; do grep -q '"dark"' "$c" || basename "$(dirname "$c")" .colorset; done | tr '\n' ' ')"
  echo "Asset catalog colors: ${SETS:-none}${NODARK:+ (no dark appearance: $NODARK)}"
  echo
  # XcodeGen does not set the accent build setting, so an AccentColor colorset alone is not wired
  ACC="$(find "$MAC" -type d -name 'AccentColor.colorset' 2>/dev/null | keep | sort | head -1 | sed 's|^\./||')"
  ACCSET="no"
  { cat "$MAC/project.yml" "$MAC/Project.swift" 2>/dev/null; cat_list "$XCCONF"; cat_list "$PBX"; } \
    | grep -q 'ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME' && ACCSET="yes"
  echo "Accent color: colorset ${ACC:-absent}; ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME set: $ACCSET"
  echo
  echo "Raw colors applied in code (files using each; the harvest bar is 2+ files):"
  echo
  echo '```'
  src_files | tr '\n' '\0' | xargs -0 grep -oHE '(UI)?Color\((red|hue|white|displayP3|\.sRGB|hex)[^)]*\)|#colorLiteral\([^)]*\)' 2>/dev/null \
    | awk -v DSF="$DS_FOUND" -v PKG="$PKGROOTS" "$META_AWK"'
      { i = index($0, ":"); f = substr($0, 1, i - 1); v = substr($0, i + 1); if (isds(f)) next; gsub(/[[:space:]]+/, " ", v); print f "\t" v }' \
    | sort -u | cut -f2 \
 | sort | uniq -c | sort -rn | cap "$CAP_LIST"
  echo '```'
  echo
  if [ -f "$SCRIPT_DIR/scan-drift.sh" ]; then
    D="$(MACOS_ROOT="$MAC" bash "$SCRIPT_DIR/scan-drift.sh" 2>/dev/null)"
    DRIFT_N="$(printf '%s\n' "$D" | sed -n 's/^# total //p')"
    echo "Drift scan (\`scan-drift.sh\`), by rule:"
    echo
    echo '```'
    printf '%s\n' "$D" | grep -v '^#' | cut -f1 | grep -v '^$' | sort | uniq -c | sort -rn
    echo '```'
    echo
    echo "By file (top 15):"
    echo
    echo '```'
    printf '%s\n' "$D" | grep -v '^#' | cut -f2 | sed 's/:[0-9]*$//' | grep -v '^$' | sort | uniq -c | sort -rn | cap 15
    echo '```'
  fi
  echo
} >> "$TMP"

# ---- 9. tests ---------------------------------------------------------------------------------
{
  echo "## 9. Tests"
  echo
  TL="$(printf '%s\n' "$TEST_LIST" | grep -v '^$')"
  if [ -n "$TL" ]; then
    SNAP="absent"
    { printf '%s\n' "$MANIFESTS" | grep -v '^$' | while IFS= read -r m; do cat "$m"; done; cat "$MAC/project.yml" 2>/dev/null; printf '%s\n' "$PBX" | grep -v '^$' | while IFS= read -r x; do cat "$x"; done; } \
      | grep -qE 'swift-snapshot-testing|SnapshotTesting' && SNAP="present"
    echo "Swift Testing files: $(in_tests '^import Testing' | grep -c . || true); XCTest files: $(in_tests '^import XCTest' | grep -c . || true); snapshot testing: $SNAP"
    echo
    echo '```'
    printf '%s\n' "$TL" | sed 's|^\./||' | cap "$CAP_LIST"
    echo '```'
  else
    echo "_no test files found_"
  fi
  echo
} >> "$TMP"

# ---- 10. sandbox, entitlements, verify entry points ------------------------------------------
# A sandboxed app has no file, camera or network access until its entitlement is granted, and only a
# signed build carries the entitlements. `swift test` runs unsandboxed, so this is the one place a
# missing entitlement shows before the app fails at runtime.
{
  echo "## 10. App Sandbox, entitlements, verify entry points"
  echo
  ENTS="$(find "$MAC" -name '*.entitlements' -not -path '*/.build/*' 2>/dev/null | keep | sort)"
  GRANTED="$(printf '%s\n' "$ENTS" | grep -v '^$' | while IFS= read -r e; do
      awk '/<key>/ { k = $0; sub(/.*<key>/, "", k); sub(/<\/key>.*/, "", k); next } k != "" && /<true\/>/ { print k } { k = "" }' "$e"; done | sort -u)"
  CSE="$( { cat "$MAC/project.yml" 2>/dev/null; cat_list "$XCCONF"; cat_list "$PBX"; } | grep -oE 'CODE_SIGN_ENTITLEMENTS[[:space:]]*[:=][[:space:]]*"?[^";[:space:]]+' | head -1 | sed -E 's/.*[:=][[:space:]]*"?//')"
  echo "| item | value |"
  echo "|------|-------|"
  ENTL="$(printf '%s\n' "$ENTS" | grep -v '^$' | sed 's|^\./||' | tr '\n' ' ' | sed 's/ $//')"
  echo "| entitlements files | ${ENTL:-none} |"
  echo "| CODE_SIGN_ENTITLEMENTS | ${CSE:-not set (no entitlement reaches the signature)} |"
  echo "| granted (true) | $(printf '%s\n' "$GRANTED" | grep -v '^$' | sed 's/^com\.apple\.security\.//' | tr '\n' ' ' | sed 's/ $//') |"
  echo
  # API in code -> the entitlement it needs. A row prints only when the API is used.
  echo "| API in code | files | needs | granted |"
  echo "|-------------|-------|-------|---------|"
  MISSING=""
  # one line per API: label@regex@entitlements that satisfy it (any one, space-separated)
  while IFS='@' read -r label re need; do
    fl="$(in_np "$re" | sed 's|^\./||')"
    [ -n "$fl" ] || continue
    g=no; for e in $need; do printf '%s\n' "$GRANTED" | grep -qxF "com.apple.security.$e" && g=yes; done
    nf="$(printf '%s\n' "$fl" | grep -c .)"
    echo "| $label | $(printf '%s\n' "$fl" | head -3 | tr '\n' ' ' | sed 's/ $//')$( [ "$nf" -gt 3 ] && echo " and $((nf - 3)) more") | $(echo $need | sed 's/ / or /g') | $g |"
    [ "$g" = no ] && MISSING="$MISSING$label in \`$(printf '%s\n' "$fl" | head -1)\` needs \`com.apple.security.${need%% *}\`;"
  done <<'MAP'
URLSession@URLSession@network.client
NWListener (server)@NWListener@network.server
save panel, fileExporter@NSSavePanel|fileExporter\(|fileMover\(@files.user-selected.read-write
open panel, fileImporter@NSOpenPanel|fileImporter\(@files.user-selected.read-only files.user-selected.read-write
camera@AVCaptureDevice|AVCaptureSession@device.camera
microphone@AVAudioRecorder@device.audio-input
location@CLLocationManager@personal-information.location
contacts@CNContactStore@personal-information.addressbook
calendars@EKEventStore@personal-information.calendars
printing@NSPrintOperation@print
MAP
  echo
  [ -n "$MISSING" ] && { printf '%s\n' "$MISSING" | tr ';' '\n' | grep -v '^$' | sed 's/^/> **Entitlement missing:** /; s/$/ (add it to the entitlements file in the same change)./'; echo; }
  # an unsigned build carries no entitlements: the sandbox is off in every check that uses it
  UNSIGNED="$(find "$MAC" .github -maxdepth 4 -type f \( -name '*.sh' -o -name Makefile -o -name '*.yml' -o -name '*.yaml' -o -name 'mise.toml' \) 2>/dev/null \
    | keep | sort -u | while IFS= read -r f; do grep -n 'CODE_SIGNING_ALLOWED=NO' "$f" /dev/null 2>/dev/null | cut -d: -f1,2; done | sed 's|^\./||')"
  [ -n "$UNSIGNED" ] && { printf '%s\n' "$UNSIGNED" | sed 's/^/> **Unsigned build (no entitlements, sandbox off):** /'; echo; }
  echo "Verify entry points (declared; Appendix A holds what was observed running them):"
  echo
  SCHEMES="$(awk '/^schemes:/{s=1; next} s && /^[^[:space:]]/{s=0} s && /^  [A-Za-z0-9_-]+:/{n=$1; sub(/:$/,"",n); print n}' "$MAC/project.yml" 2>/dev/null | tr '\n' ' ')"
  echo "- schemes: ${SCHEMES:-see the project (xcodebuild -list)}"
  for f in .swift-format .swiftlint.yml Makefile mise.toml .tool-versions; do present "$MAC/$f" && echo "- \`${MAC#./}/$f\`"; done
  find "$MAC/scripts" -maxdepth 1 -type f 2>/dev/null | keep | sort | sed 's|^\./||; s/^/- `/; s/$/`/'
  echo
} >> "$TMP"

# ---- 11. scale --------------------------------------------------------------------------------
{
  echo "## 11. Scale"
  echo
  BIG="$(src_files | tr '\n' '\0' | xargs -0 wc -l 2>/dev/null | grep -v ' total$' | awk '{n = $1; sub(/^[[:space:]]*[0-9]+[[:space:]]+/, ""); sub(/^\.\//, ""); print n " " $0}' | sort -rn)"
  TOP="$(printf '%s\n' "$BIG" | head -1 | cut -d' ' -f1)"
  TIES="$(printf '%s\n' "$BIG" | awk -v t="$TOP" '$1 == t { sub(/^[0-9]+ /, ""); n++; if (n <= 5) l = l (l == "" ? "" : " ") $0 } END { print l (n > 5 ? " and " n - 5 " more at the same size" : "") }')"
  echo "| metric | value |"
  echo "|--------|-------|"
  echo "| package targets (non-test) | $PKG_TARGETS_N |"
  echo "| views (struct ...: View outside DesignSystem and tests) | $VIEWS_N |"
  echo "| shared UI entries (section 4 rows) | $DS_ROWS |"
  echo "| @Observable models | $MODELS_N |"
  echo "| sidebar enums | $SIDEBARS_N |"
  echo "| Route enums | $ROUTES_N |"
  echo "| Swift source files (outside tests) | $(src_files | grep -c . || true) |"
  echo "| largest Swift source file | ${TOP:-0} lines: ${TIES:-none} |"
  echo "| drift findings (scan-drift total) | ${DRIFT_N:-0} |"
  echo
  echo "_An Appendix A expiry line quotes one of these rows by its exact label and value. If the row now"
  echo "reads differently, that line is stale: re-derive it from this file._"
  echo
} >> "$TMP"

mv "$TMP" "$OUTPUT" || exit 1
echo "context written: $OUTPUT ($(wc -l < "$OUTPUT" | tr -d ' ') lines)"
