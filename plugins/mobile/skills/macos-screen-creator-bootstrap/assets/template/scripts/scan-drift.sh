#!/usr/bin/env bash
#
# Drift scan for macos-screen-creator (Gate 4) and macos-component-checker (Step 2).
# A report, not a gate: prints one finding per line, ends with "# total N", exits 0.
#
#   RULE<TAB>path:line<TAB>snippet
#
# Usage:  bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh [path...]
#         no path = the whole macOS root. Paths are files or directories, relative to the repo root.
# Exit:   0 always after a scan (findings are the output, not a failure); 2 on a usage error.
#
# Rules fire on raw values everywhere and on token-backed values only where the token exists:
# a numeric .padding(16) is drift once `enum Spacing` exists, and before that only an off-grid
# value (not a multiple of 4) is. Named system colors (.red, .blue) are the platform palette until
# DesignSystem defines Color tokens. This keeps the scan honest on a repo with no design system yet.
# Mac rules on top of the shared ones: a refresh with no Command-R (`.refreshable` alone, and a Mac has no
# pull to refresh), an icon-only button with no `.help` tooltip, a window whose root is a NavigationStack.

set -uo pipefail
export LC_ALL=C   # byte order on every machine, so the same tree scans to the same report

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${PROJECT_ROOT:-$SCRIPT_DIR/../../../..}" && pwd -P)" || exit 2
cd "$PROJECT_ROOT" || exit 2

# ---- tailored at generation (edit these, nothing below) -------------------------------------
MACOS_ROOT_FIXED=""                     # e.g. apps/desktop/macos; empty = detect
# Folders of shared UI and tokens, exempt from the literal rules: `find -path` globs, no trailing slash,
# space-separated. Keep identical to DS_DIRS in update-skill-context.sh.
DS_DIRS='*/Sources/DesignSystem'
FOUNDATION_TARGETS='Core DesignSystem'  # targets any feature may import
# targets allowed to import features: the one whose RootView composes the sidebar (AppFeature in the
# macos-bootstrap shape), and none other
ROOT_TARGETS='AppFeature'
# One exemption per line: <rule or *><TAB><path glob>. A raw literal that is correct here.
EXEMPT="$(cat <<'EOF'
EOF
)"
# ---- end of tailoring -----------------------------------------------------------------------

usage() { echo "usage: scan-drift.sh [path...]" >&2; exit 2; }
case "${1:-}" in -h|--help) usage ;; esac

# Only what a fresh clone has is scanned: no hidden paths (.build, .swiftpm, .serena), nothing
# .gitignore ignores. Keep these helpers and detect_macos_root in step with update-skill-context.sh.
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
[ -n "$MAC" ] || { echo "scan-drift: no macOS app root found (set MACOS_ROOT)" >&2; exit 2; }

[ $# -eq 0 ] && set -- "$MAC"
for p in "$@"; do [ -e "$p" ] || { echo "scan-drift: no such path: $p" >&2; exit 2; }; done

swift_files() {
  find "$@" -type f -name '*.swift' \
    -not -path '*/.build/*' -not -path '*/DerivedData/*' -not -path '*.xcodeproj/*' \
    -not -path '*/Tests/*' -not -path '*Tests/*' -not -path '*/.swiftpm/*' -not -name 'Package.swift' \
    2>/dev/null | keep | sort
}

# What exists decides which token rules fire (measured over the whole macOS root, not the scope).
ALL="$(swift_files "$MAC")"
has() { [ -n "$ALL" ] && printf '%s\n' "$ALL" | tr '\n' '\0' | xargs -0 grep -lE "$1" 2>/dev/null | grep -q .; }
HAS_SPACING=0; has 'enum[[:space:]]+Spacing([^A-Za-z0-9_]|$)' && HAS_SPACING=1
HAS_RADIUS=0;  has 'enum[[:space:]]+Radius([^A-Za-z0-9_]|$)' && HAS_RADIUS=1
HAS_COLORS=0;  has 'static[[:space:]]+(let|var)[[:space:]]+ds[A-Z]' && has 'extension[[:space:]]+(Color|ShapeStyle)' && HAS_COLORS=1
HAS_CATALOG=0
[ -n "$(find "$MAC" \( -name '*.xcstrings' -o -name 'Localizable.strings' \) 2>/dev/null | keep | head -1)" ] && HAS_CATALOG=1

# Module names, for the cross-feature import rule: derived from the folders, not parsed from manifests.
# Keep in step with update-skill-context.sh: a file's module is the folder under Sources/ in a Swift
# package, or the folder that holds Sources/ (Tuist, XcodeGen layouts).
PKGROOTS="$(find "$MAC" -name Package.swift -not -path '*/checkouts/*' 2>/dev/null | keep | sort | sed 's|/Package.swift$||; s|^\./||' | tr '\n' '|')"
TARGETS="$(find "$MAC" -type d -name Sources -not -path '*/checkouts/*' 2>/dev/null | keep \
  | while IFS= read -r s; do
      b="${s%/Sources}"
      if [ -f "$b/Package.swift" ]; then find "$s" -mindepth 1 -maxdepth 1 -type d | sed 's|.*/||'; else echo "${b##*/}"; fi
    done | grep -vE 'Tests$' | sort -u | tr '\n' ' ')"
# noglob: the DS_DIRS patterns are for find, and must not expand against the current directory
set -f; DSFOUND="$(for g in $DS_DIRS; do find "$MAC" -type d -path "$g" 2>/dev/null; done | keep | sed 's|^\./||' | sort -u | tr '\n' '|')"; set +f

FILES="$(swift_files "$@")"
[ -n "$FILES" ] || { echo "# total 0"; exit 0; }

# one awk over all files (per-file state resets at each file's first line), not one process per file
OUT="$(printf '%s\n' "$FILES" | tr '\n' '\0' | xargs -0 awk -v PKGROOTS="$PKGROOTS" -v DSFOUND="$DSFOUND" \
      -v TARGETS="$TARGETS" -v FOUND="$FOUNDATION_TARGETS" -v ROOTS="$ROOT_TARGETS" \
      -v SP="$HAS_SPACING" -v RA="$HAS_RADIUS" -v CO="$HAS_COLORS" -v CAT="$HAS_CATALOG" '
    function emit(rule, n, s) { gsub(/\t/, " ", s); sub(/^[[:space:]]+/, "", s)
      if (length(s) > 120) s = substr(s, 1, 117) "..."; print rule "\t" F ":" n "\t" s }
    # a numeric literal off the token scale: any nonzero value once the token enum exists,
    # otherwise only values off the 4pt grid (0, 1, 2 are hairlines and never reported)
    function offscale(v, tok) { v = v + 0; if (v <= 2) return 0; if (tok) return 1
      return (v % 4) != 0 }
    function meta(f,   p, i, base, rest, k, d) {
      p = f; sub(/^\.\//, "", p); DS = 0; OWN = ""; ROOT = 0
      k = split(DSFOUND, d, "|"); for (i = 1; i <= k; i++) if (d[i] != "" && index(p "/", d[i] "/") == 1) DS = 1
      i = index(p, "/Sources/")
      if (i > 0) { base = substr(p, 1, i - 1); rest = substr(p, i + 9)
        if (index("|" PKGROOTS, "|" base "|") > 0) { sub(/\/.*/, "", rest); OWN = rest } else { sub(/.*\//, "", base); OWN = base } }
      if (OWN != "" && index(" " ROOTS " ", " " OWN " ") > 0) ROOT = 1 }
    BEGIN { split(TARGETS, tg, " "); for (i in tg) istarget[tg[i]] = 1
            split(FOUND, fd, " "); for (i in fd) isfound[fd[i]] = 1 }
    FNR == 1 { if (NL) check(); NL = 0; F = FILENAME; meta(F) }
    { L[++NL] = $0 }
    END { if (NL) check() }
    function check(   n, j, line, depth, inprev, haspreview, firstview, o, c, s, m, v, k, parts, inbutton, labelled, helped, icononly, mod, hasr, wroot) {
      depth = 0; inprev = 0; haspreview = 0; firstview = 0; hasr = 0; wroot = 0
      for (n = 1; n <= NL; n++) {
        if (L[n] ~ /keyboardShortcut\("r"/) hasr = 1
        if (L[n] ~ /#Preview|PreviewProvider/) haspreview = 1
        if (!firstview && L[n] ~ /struct[[:space:]]+[A-Za-z0-9_]+(<[^>]*>)?[[:space:]]*:[[:space:]]*([A-Za-z0-9_.]+,[[:space:]]*)*View([[:space:]]+where|[[:space:]]*(,|\{|$))/) firstview = n
      }
      for (n = 1; n <= NL; n++) {
        line = L[n]
        if (line ~ /^[[:space:]]*\/\//) continue
        # preview blocks: literal rules do not apply inside them
        if (!inprev && line ~ /#Preview|:[[:space:]]*PreviewProvider/) { inprev = 1; depth = 0 }
        if (inprev) { o = gsub(/\{/, "{", line); c = gsub(/\}/, "}", line); depth += o - c
          if (depth <= 0 && (o + c) > 0) inprev = 0; continue }

        if (!DS) {
          if (line ~ /(UI|NS)?Color\((red|hue|white|displayP3|\.sRGB|hex)|UIColor\(hex|#colorLiteral|Color\(0x/) emit("raw-color", n, line)
          if (CO && line ~ /\.(foregroundStyle|foregroundColor|background|tint|fill|stroke|border|listRowBackground)\(([^)]*[^A-Za-z0-9_])?(Color)?\.(red|orange|yellow|green|mint|teal|cyan|blue|indigo|purple|pink|brown|gray|black|white)([^A-Za-z0-9_]|$)/) emit("system-color", n, line)
          # secondaryLabelColor composites to #808080 on #FFFFFF = 3.95:1 (macOS 26.6): fails AA for body text
          if (CO && line ~ /(foregroundStyle|foregroundColor)\((Color)?\.secondary\)|Color\(nsColor:[[:space:]]*\.secondaryLabelColor\)|NSColor\.secondaryLabelColor/) emit("secondary-text", n, line)
          if (line ~ /\.system\(size:|systemFont\(ofSize:/) emit("font-size", n, line)
          if (line ~ /Font\.custom\(|\.custom\("/) emit("font-custom", n, line)
          s = line
          while (match(s, /\.padding\(([.a-zA-Z_\[\], ]*,[[:space:]]*)?[0-9]+(\.[0-9]+)?\)|spacing:[[:space:]]*[0-9]+(\.[0-9]+)?/)) {
            m = substr(s, RSTART, RLENGTH); s = substr(s, RSTART + RLENGTH)
            v = m; gsub(/[^0-9.]/, " ", v); k = split(v, parts, " ")
            if (offscale(parts[k], SP)) { emit("raw-spacing", n, line); break } }
          s = line
          if (match(s, /cornerRadius:[[:space:]]*[0-9]+(\.[0-9]+)?|\.cornerRadius\([0-9]+(\.[0-9]+)?/)) {
            m = substr(s, RSTART, RLENGTH); gsub(/[^0-9.]/, "", m)
            if (offscale(m, RA)) emit("corner-radius", n, line) }
          if (CAT && F ~ /\/Sources\// && line ~ /Text\("/ && line !~ /bundle:/) emit("text-literal", n, line)
        }
        if (line ~ /NavigationView([^A-Za-z0-9_]|$)/) emit("navigation-view", n, line)
        if (line ~ /\.foregroundColor\(/) emit("foreground-color", n, line)
        if (line ~ /ObservableObject|@Published|@StateObject|@ObservedObject|@EnvironmentObject/) emit("legacy-observable", n, line)
        if (line ~ /AnyView\(/) emit("anyview", n, line)
        if (line ~ /\.onTapGesture/) emit("tap-gesture", n, line)
        if (line ~ /\.toolbarBackground\(|\.presentationBackground\(|titlebarAppearsTransparent|\.backgroundColor[[:space:]]*=[[:space:]]*NSColor/) emit("bar-background", n, line)
        # a Mac has no pull to refresh: a .refreshable with no Command-R in the file leaves no way to retry
        if (!hasr && line ~ /\.refreshable[[:space:]]*\{/) emit("refreshable-only", n, line)
        # the first content line of a window scene is a NavigationStack: the iPhone shape on a wide window
        if (wroot && line !~ /^[[:space:]]*$/) { if (line ~ /^[[:space:]]*NavigationStack/) emit("stack-window-root", n, line); wroot = 0 }
        if (line ~ /(WindowGroup|Window)[[:space:]]*(\([^)]*\))?[[:space:]]*\{[[:space:]]*$/) wroot = 1
        if (line ~ /struct[[:space:]]+[A-Za-z0-9_]*Button(<[^>]*>)?[[:space:]]*:[[:space:]]*View/) emit("button-wrapper", n, line)
        if (line ~ /\.onAppear[[:space:]]*\{/) {
          if (line ~ /\.onAppear[[:space:]]*\{[[:space:]]*Task/) emit("onappear-task", n, line)
          else { for (j = n + 1; j <= NL && L[j] ~ /^[[:space:]]*$/; j++) ; if (L[j] ~ /^[[:space:]]*Task[[:space:]]*\{/) emit("onappear-task", n, line) } }
        if (line ~ /Image\(systemName:/) {
          inbutton = 0; labelled = 0
          for (j = n - 3; j <= n + 3; j++) { if (j < 1 || j > NL) continue
            if (L[j] ~ /Button[[:space:]]*(\(|\{)|label:/) inbutton = 1
            if (L[j] ~ /accessibilityLabel|Label\(|Text\(/) labelled = 1 }
          if (inbutton && !labelled) emit("icon-button-unlabeled", n, line)
          # a Mac user hovers for the name: an icon-only button carries a .help tooltip
          helped = 0; for (j = n - 6; j <= n + 6; j++) if (j >= 1 && j <= NL && L[j] ~ /\.help\(/) helped = 1
          if (inbutton && !helped && L[n] !~ /Label\(/) emit("icon-button-no-help", n, line) }
        # Button("Name", systemImage:) and Label(..., systemImage:) also draw icon-only in a toolbar or with .iconOnly
        if (line ~ /systemImage:/ && line ~ /(Button|Label)[[:space:]]*\(/ && line !~ /Image\(systemName:/) {
          inbutton = (line ~ /Button[[:space:]]*\(/); icononly = 0; helped = 0
          for (j = n - 3; j <= n + 3; j++) if (j >= 1 && j <= NL) { if (L[j] ~ /Button[[:space:]]*(\(|\{)|label:/) inbutton = 1; if (L[j] ~ /\.labelStyle\(\.iconOnly\)/) icononly = 1 }
          for (j = n - 8; j < n; j++) if (j >= 1 && L[j] ~ /\.toolbar[[:space:]]*\{|ToolbarItem/) icononly = 1
          for (j = n - 6; j <= n + 6; j++) if (j >= 1 && j <= NL && L[j] ~ /\.help\(/) helped = 1
          if (inbutton && icononly && !helped) emit("icon-button-no-help", n, line) }
        if (OWN != "" && !ROOT && match(line, /^[[:space:]]*(@[A-Za-z_]+[[:space:]]+)*((public|package|internal|fileprivate|private)[[:space:]]+)?import[[:space:]]+[A-Za-z0-9_]+/)) {
          mod = substr(line, RSTART, RLENGTH); sub(/.*import[[:space:]]+/, "", mod)
          if (istarget[mod] && !isfound[mod] && mod != OWN) emit("cross-feature-import", n, line) }
      }
      if (firstview && !haspreview) emit("no-preview", firstview, L[firstview])
    }')"

# exemptions: <rule or *><TAB><glob>
if [ -n "$EXEMPT" ] && [ -n "$OUT" ]; then
  OUT="$(printf '%s\n' "$OUT" | while IFS= read -r row; do
    rule="${row%%	*}"; rest="${row#*	}"; path="${rest%%:*}"; skip=0
    while IFS='	' read -r er eg; do
      [ -n "$er" ] || continue
      if [ "$er" = "*" ] || [ "$er" = "$rule" ]; then
        # shellcheck disable=SC2254
        case "$path" in ($eg) skip=1 ;; esac
      fi
    done <<< "$EXEMPT"
    [ "$skip" = 1 ] || printf '%s\n' "$row"
  done)"
fi

[ -n "$OUT" ] && printf '%s\n' "$OUT"
echo "# total $(printf '%s' "$OUT" | grep -c . || true)"
exit 0
