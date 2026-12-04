#!/usr/bin/env bash
#
# Android context snapshot for android-screen-creator and android-component-checker.
# Writes ../assets/codebase-context.md: stack, modules, navigation keys and entries, the shared
# composable inventory WITH USE COUNTS (the reuse inventory), feature-local composables,
# ViewModels and UiState types, the data layer, theme and raw values, strings, tests, and the
# scale counts every recorded measurement expires against. Idempotent; about a second.
#
# Every listing is capped and says so when the cap bites ("...and N more"): a silently
# truncated inventory reads as complete and breaks the reuse scan that depends on it.
#
# Usage (from the repo root): bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh
# Plain bash 3.2 + BSD/GNU find, grep, sed, awk. ANDROID_ROOT=<path> overrides detection;
# SNAPSHOT_ROOT + SNAPSHOT_OUT run it against another checkout without writing into it.

# No `-e`: an empty grep is a normal answer here, and a report with one thin section beats no
# report. `-u` still stops on a typo'd variable, and the file is only replaced once section 10
# has been written (see the end), so a crash never leaves a truncated snapshot behind.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# scripts/ -> android-screen-creator/ -> skills/ -> .claude/ -> repo root. The tracked snapshot never
# names this absolute path: it differs per checkout and would make every run a diff.
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd -P)"
OUTPUT="$SCRIPT_DIR/../assets/codebase-context.md"
# Read-only dry run against another checkout, writing nowhere inside it:
#   SNAPSHOT_ROOT=<repo> SNAPSHOT_OUT=<file outside the repo> bash update-skill-context.sh
if [ -n "${SNAPSHOT_ROOT:-}" ]; then
  PROJECT_ROOT="$(cd "$SNAPSHOT_ROOT" && pwd -P)"
  OUTPUT="${SNAPSHOT_OUT:?SNAPSHOT_OUT must name the output file when SNAPSHOT_ROOT is set}"
fi
cd "$PROJECT_ROOT"
# shellcheck source=config.sh
. "$SCRIPT_DIR/config.sh"
mkdir -p "$(dirname "$OUTPUT")"
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT

CAP_LIST=80; CAP_LIBS=60; CAP_VALUES=40

cap() {
  local n="$1" all total
  all="$(cat)"
  [ -z "$all" ] && return 0
  total="$(printf '%s\n' "$all" | wc -l | tr -d ' ')"
  printf '%s\n' "$all" | sed -n "1,${n}p"
  if [ "$total" -gt "$n" ]; then echo "...and $((total - n)) more (cap $n, raise CAP_* in update-skill-context.sh)"; fi
  return 0
}
count() { grep -c . || true; }

MAIN="$(kt_main)"
TESTS="$(kt_tests)"
CATALOG="$AR/gradle/libs.versions.toml"
[ "$AR" = "." ] && CATALOG="gradle/libs.versions.toml"
NOT_THEME="$(printf '%s\n' "$MAIN" | while IFS= read -r f; do [ -n "$f" ] && ! in_dirs "$f" "$THEME_DIRS" && echo "$f"; done || true)"
NOT_THEME_DS="$(printf '%s\n' "$NOT_THEME" | while IFS= read -r f; do [ -n "$f" ] && ! in_dirs "$f" "$SHARED_DIRS" && echo "$f"; done || true)"
DS_FILES="$(printf '%s\n' "$MAIN" | while IFS= read -r f; do [ -n "$f" ] && in_dirs "$f" "$SHARED_DIRS" && echo "$f"; done || true)"

# composables <file>: "Name<TAB>line" for every non-private, non-preview @Composable function
# whose name is PascalCase (a Unit composable; value-returning remember* helpers are behaviour).
composables() {
  awk '
    { t = $0; sub(/^[ \t]+/, "", t) }
    t ~ /^@/ { ann = ann " " t }
    match($0, /fun [^(=]*\(/) {
      sig = substr($0, RSTART + 4, RLENGTH - 5); n = split(sig, p, /[ .>]/); name = p[n]
      comp = (ann ~ /@Composable/ || $0 ~ /@Composable/)
      prev = (ann ~ /@[A-Za-z]*Preview/ || $0 ~ /@[A-Za-z]*Preview/)
      if (comp && !prev && $0 !~ /private[ ]+fun/ && name ~ /^[A-Z]/) printf "%s\t%d\n", name, FNR
      ann = ""; next
    }
    t != "" && t !~ /^@/ { ann = "" }' "$1"
}
# uses <name> <defining file> <corpus>: files other than the definition that call Name(.
uses() {
  local name="$1" def="$2" corpus="$3"
  [ -n "$corpus" ] || { echo 0; return; }
  # shellcheck disable=SC2086
  grep -HnE "(^|[^A-Za-z0-9_.])${name}[[:space:]]*\(" $corpus 2>/dev/null \
    | grep -vE "fun ([A-Za-z0-9_]+\.)?${name}[[:space:]]*\(" | cut -d: -f1 | sort -u \
    | grep -vxF "$def" | count
}
ALL_MAIN_FLAT="$(printf '%s\n' "$MAIN" | tr '\n' ' ')"

# ---- header --------------------------------------------------------------------
{
  echo "# Android context (auto-generated, do not edit by hand)"
  echo
  echo "> Replaces whole-tree exploration: read this before opening any source file."
  echo "> Paths are relative to the repo root. ANDROID_ROOT: \`$AR\`."
  echo
  echo "> **This file is the authority on counts.** Any number in a skill's Appendix A was measured"
  echo "> when that skill was generated. Where it disagrees with section 10 (Scale), this file wins"
  echo "> and that line is void: re-derive it, never read a stale \"not applicable yet\" as permission"
  echo "> to skip a check."
  echo
  n_cand="$(printf '%s\n' $ANDROID_CANDIDATES | count)"
  if [ "$n_cand" -gt 1 ]; then
    echo "> **$n_cand Android Gradle roots found:**$(printf ' `%s`' $ANDROID_CANDIDATES). This snapshot"
    echo "> describes \`$AR\` only. If that is the wrong app, every section below is wrong: set"
    echo "> ANDROID_ROOT_DEFAULT in scripts/config.sh."
    echo
  fi
  if ! is_android_root "$AR"; then
    echo "> **\`$AR\` is not an Android Gradle root** (no settings file applying the Android"
    echo "> application plugin). Set ANDROID_ROOT_DEFAULT in scripts/config.sh."
    echo
  fi
  echo "---"
  echo
} > "$TMP"

# ---- 1. stack ------------------------------------------------------------------
ver() { [ -f "$CATALOG" ] && sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*\"\([^\"]*\)\".*/\1/p" "$CATALOG" | head -1; }
has_lib() { grep -qsE "$1" "$CATALOG" "$AR"/build.gradle* "$AR"/*/build.gradle* 2>/dev/null; }
{
  echo "## 1. Stack"
  echo
  echo "| item | value |"
  echo "|------|-------|"
  for k in agp kotlin ksp composeBom material3 navigation3 navigationCompose lifecycle hilt retrofit kotlinxSerialization coroutines; do
    v="$(ver "$k" || true)"; [ -n "$v" ] && echo "| $k | $v |"
  done
  [ -f "$CATALOG" ] || echo "| version catalog | none at \`$CATALOG\` (versions are inline in build files) |"
  # Which platform APIs a screen may call: java.time needs minSdk 26 or core library desugaring (lint NewApi).
  MINSDK="$(grep -hsoE 'minSdk(Version)?[[:space:]=]*[0-9]+' "$AR"/build.gradle* "$AR"/*/build.gradle* | grep -oE '[0-9]+$' | sort -n | head -1)"
  [ -n "$MINSDK" ] || MINSDK="$(ver minSdk || true)"
  echo "| minSdk | ${MINSDK:-not found} |"
  if has_lib 'isCoreLibraryDesugaringEnabled[[:space:]]*=[[:space:]]*true|coreLibraryDesugaringEnabled[[:space:]=]*true'; then
    echo "| core library desugaring | on |"; else echo "| core library desugaring | off |"; fi
  for pair in 'androidx\.navigation3:Navigation 3' 'navigation-compose:Navigation Compose 2' \
              'dagger\.hilt|hilt-android:Hilt' 'io\.insert-koin:Koin' 'retrofit2|squareup\.retrofit:Retrofit' \
              'io\.ktor:Ktor client' 'kotlinx-serialization|kotlinx\.serialization:kotlinx.serialization' \
              'squareup\.moshi:Moshi' 'code\.gson:Gson' 'androidx\.room:Room' 'datastore:DataStore' \
              'io\.coil-kt:Coil' 'junit:junit:JUnit 4' 'junit-jupiter|org\.junit\.jupiter:JUnit 5' \
              'app\.cash\.turbine:Turbine' 'io\.mockk:MockK' 'mockito:Mockito' \
              'ui-test-junit4:Compose UI test' 'roborazzi:Roborazzi' 'paparazzi:Paparazzi' \
              'diffplug\.spotless:Spotless' 'ktlint:ktlint' 'detekt:detekt' 'compose-lints|slack\.lint\.compose:compose-lints' \
              'material-icons:material-icons artifact (deprecated)' 'androidx\.compose\.material:material[^3]:Material 2'; do
    pat="${pair%:*}"; label="${pair##*:}"
    has_lib "$pat" && echo "| $label | present |"
  done
  echo
  echo "### Declared libraries (check these before adding a dependency)"
  echo
  if [ -f "$CATALOG" ]; then
    awk '/^\[libraries\]/{f=1;next} /^\[/{f=0} f && /=/{sub(/[ \t]*=.*/, ""); print}' "$CATALOG" \
      | tr '\n' ' ' | sed 's/ $//' | fold -s -w 100 | cap "$CAP_LIBS"
  else
    echo "(no version catalog; read the module build files)"
  fi
  echo
} >> "$TMP"

# ---- 2. modules ----------------------------------------------------------------
{
  echo "## 2. Modules"
  echo
  SETTINGS="$AR/settings.gradle.kts"; [ -f "$SETTINGS" ] || SETTINGS="$AR/settings.gradle"
  MODS="$(grep -hoE 'include\([^)]*\)|include[[:space:]]+"[^"]*"' "$SETTINGS" 2>/dev/null \
    | grep -oE '":[^"]*"' | tr -d '"' | sort -u || true)"
  if [ -n "$MODS" ]; then
    printf '%s\n' "$MODS" | while IFS= read -r m; do
      dir="$AR/$(printf '%s' "${m#:}" | tr ':' '/')"; dir="${dir#./}"
      ns="$(sed -n 's/.*namespace[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "$dir"/build.gradle* 2>/dev/null | head -1 || true)"
      echo "- \`$m\` at \`$dir\`${ns:+, namespace \`$ns\`}"
    done
  else
    echo "(no include() lines found in the settings file)"
  fi
  echo
} >> "$TMP"

# ---- 3. navigation -------------------------------------------------------------
# Keys and their registrations are a paired convention: a key with no entry is a screen nobody
# can reach, and it compiles. Both directions are listed.
NAV_STYLE="none detected"
KEYS=""; ENTRIES=""
if [ -n "$MAIN" ]; then
  # shellcheck disable=SC2086
  if grep -qE 'NavDisplay\(|entryProvider' $ALL_MAIN_FLAT 2>/dev/null; then NAV_STYLE="Navigation 3 (NavKey, NavDisplay, entryProvider)"
  # shellcheck disable=SC2086
  elif grep -qE 'NavHost\(' $ALL_MAIN_FLAT 2>/dev/null; then NAV_STYLE="Navigation Compose 2 (NavHost)"; fi
  # A key is a declaration whose supertypes, read once its constructor's parentheses close (a multi-line
  # data class too), name NavKey or a sealed or abstract parent that does; the parent is not a destination.
  # Pass 1 collects the parents, pass 2 prints "Name file:line".
  # shellcheck disable=SC2086
  KEYS="$(awk '
    function close_decl(  t) {
      t = acc; while (gsub(/\([^()]*\)/, "", t)) { }
      if (match(t, ":[ \t]*(NavKey" parents ")([^A-Za-z0-9_]|$)")) {
        if (parent) parents = parents "|" name
        else if (pass == 2) printf "%s %s:%d\n", name, FILENAME, at
      }
      name = ""
    }
    FNR == 1 { name = "" }
    match($0, /(object|class|interface) [A-Z][A-Za-z0-9_]*/) {
      name = substr($0, RSTART, RLENGTH); sub(/.* /, "", name)
      at = FNR; acc = ""; depth = 0; parent = ($0 ~ /(sealed|abstract)[ \t]+class|interface /)
    }
    name != "" {
      acc = acc " " $0; l = $0; depth += gsub(/\(/, "", l) - gsub(/\)/, "", l)
      if (depth <= 0) close_decl()
    }' pass=1 $ALL_MAIN_FLAT pass=2 $ALL_MAIN_FLAT 2>/dev/null || true)"
  # shellcheck disable=SC2086
  ENTRIES="$(grep -HnoE 'entry<[A-Z][A-Za-z0-9_.]*>|composable<[A-Z][A-Za-z0-9_.]*>|composable\("[^"]*"' $ALL_MAIN_FLAT 2>/dev/null \
    | sed -E 's/^([^:]*):([0-9]+):(entry|composable)[<(]"?([^>"]*)[>"]?.*/\4 \1:\2/' | sed -E 's/^[A-Za-z0-9_]*\.//' || true)"
fi
{
  echo "## 3. Navigation"
  echo
  echo "Style: $NAV_STYLE"
  echo
  echo "Keys (name, where declared):"
  echo
  if [ -n "$KEYS" ]; then printf '%s\n' "$KEYS" | sed 's/^/- /' | cap "$CAP_LIST"; else echo "- (none)"; fi
  echo
  echo "Registrations (entry / composable destination, where):"
  echo
  if [ -n "$ENTRIES" ]; then printf '%s\n' "$ENTRIES" | sed 's/^/- /' | cap "$CAP_LIST"; else echo "- (none)"; fi
  echo
  if [ -n "$KEYS" ]; then
    UNREG="$(printf '%s\n' "$KEYS" | while read -r k _; do printf '%s\n' "$ENTRIES" | grep -qE "^$k " || echo "$k"; done || true)"
    if [ -n "$UNREG" ]; then echo "**Keys with no registration (unreachable screens):** $(echo $UNREG | sed 's/ /, /g')"; echo; fi
  fi
} >> "$TMP"

# ---- 4. shared composables -------------------------------------------------------
SHARED_ROWS=0; SHARED_MULTI=0
{
  echo "## 4. Shared composables (reuse inventory)"
  echo
  echo "Design-system folders: $(if [ -n "$DS_DIRS" ]; then printf '`%s` ' $DS_DIRS; else echo '(none found)'; fi)"
  SHARED_UI="$(printf '%s\n' "$SHARED_DIRS" | while IFS= read -r d; do [ -n "$d" ] && ! in_dirs "$d/x" "$DS_DIRS" && echo "$d"; done || true)"
  [ -n "$SHARED_UI" ] && echo && echo "Domain-aware shared UI folders: $(printf '`%s` ' $SHARED_UI)"
  echo
  echo "> \`uses\` counts production files, other than the definition, that call \`Name(\`. Matching is by"
  echo "> name, so two same-named composables report a merged count. 1 = consider feature-local;"
  echo "> 2 or more = genuinely shared."
  echo
  echo "| composable | path | uses |"
  echo "|------------|------|------|"
  ROWS="$(printf '%s\n' "$DS_FILES" | while IFS= read -r f; do
    [ -n "$f" ] || continue
    composables "$f" | while IFS="	" read -r name ln; do
      echo "| \`$name\` | $f:$ln | $(uses "$name" "$f" "$ALL_MAIN_FLAT") |"
    done
  done || true)"
  if [ -z "$ROWS" ]; then
    echo "<!-- inventory: empty -->"
    echo "| _(no shared composables)_ | - | - |"
  else
    printf '%s\n' "$ROWS" | cap "$CAP_LIST" | sed 's/^\(\.\.\.and .*\)$/| _\1_ | | |/'
  fi
  echo
  SHARED_ROWS="$(printf '%s\n' "$ROWS" | grep -c '^| `' || true)"
  SHARED_MULTI="$(printf '%s\n' "$ROWS" | awk -F'|' '/^\| `/ { gsub(/ /, "", $4); if ($4 + 0 >= 2) n++ } END { print n + 0 }')"
  if [ "$SHARED_ROWS" -gt 0 ]; then
    echo "**$SHARED_MULTI of $SHARED_ROWS** shared composables have 2+ call sites today."
    [ "$SHARED_MULTI" -eq 0 ] && echo "> Nothing clears the promotion bar yet, so the reuse rule is forward-looking here."
    echo
  fi
  if [ -n "$DS_DIRS" ]; then
    echo "Wrapped material3 names (a feature importing one directly bypasses the wrapper; \`scan-drift.sh\` reports it as \`m3-bypass\`): ${WRAPPED:-(none)}"
    echo
  fi
} >> "$TMP"

# shellcheck disable=SC2086
NAV_HOSTS="$( [ -n "$MAIN" ] && grep -lE 'NavDisplay\(|NavHost\(' $ALL_MAIN_FLAT 2>/dev/null || true)"
[ -n "$NAV_HOSTS" ] || NAV_HOSTS="/nonexistent"

# ---- 5. feature-local composables -------------------------------------------------
{
  echo "## 5. Feature-local composables"
  echo
  echo "> A role a new screen needs that already exists here in ANOTHER feature is a **promote**"
  echo "> candidate, not a rebuild. \`elsewhere\` counts production files in other folders that call it;"
  echo "> 1 or more means a second feature already depends on it."
  echo
  echo "| composable | path | elsewhere |"
  echo "|------------|------|-----------|"
  FROWS="$(printf '%s\n' "$NOT_THEME_DS" | while IFS= read -r f; do
    [ -n "$f" ] || continue
    dir="$(dirname "$f")"
    # the nav host registering an entry is wiring, not a second feature depending on it
    others="$(printf '%s\n' "$MAIN" | grep -v "^$dir/[^/]*$" | grep -vxF "$NAV_HOSTS" | tr '\n' ' ' || true)"
    composables "$f" | while IFS="	" read -r name ln; do
      echo "| \`$name\` | $f:$ln | $(uses "$name" "$f" "$others") |"
    done
  done || true)"
  if [ -n "$FROWS" ]; then printf '%s\n' "$FROWS" | cap "$CAP_LIST" | sed 's/^\(\.\.\.and .*\)$/| _\1_ | | |/'; else echo "| _(none)_ | - | - |"; fi
  echo
  DUPS="$(printf '%s\n' "$FROWS" "$ROWS" | grep '^| `' | awk -F'`' '{print $2}' | sort | uniq -d | tr '\n' ' ' || true)"
  if [ -n "$DUPS" ]; then echo "**Same name defined in more than one file** (duplicate-role signal, read both): $DUPS"; echo; fi
} >> "$TMP"

# ---- 6. ViewModels and UiState ---------------------------------------------------
VM_N=0
{
  echo "## 6. ViewModels and UiState (read before writing behaviour)"
  echo
  echo "> Read before writing a ViewModel, a mapper or a formatter: the existing one already handles"
  echo "> this project's edge cases."
  echo
  VMS="$(printf '%s\n' "$MAIN" | while IFS= read -r f; do
    [ -n "$f" ] || continue
    vm="$(grep -oE 'class [A-Z][A-Za-z0-9_]*ViewModel' "$f" 2>/dev/null | head -1 | sed 's/class //' || true)"
    [ -n "$vm" ] || continue
    st="$(grep -oE '(sealed interface|sealed class|data class) [A-Z][A-Za-z0-9_]*(UiState|State)' "$f" 2>/dev/null | awk '{print $NF}' | tr '\n' ' ' | sed 's/ $//' || true)"
    traits=""
    grep -q 'stateIn(' "$f" && traits="$traits stateIn"
    grep -q 'MutableStateFlow' "$f" && traits="$traits MutableStateFlow"
    grep -q 'SavedStateHandle' "$f" && traits="$traits SavedStateHandle"
    grep -qE '@AssistedInject|@AssistedFactory' "$f" && traits="$traits assisted-inject"
    grep -qE 'Channel<|SharedFlow<' "$f" && traits="$traits event-stream"
    pubfuns="$(grep -oE '^[[:space:]]+fun [a-z][A-Za-z0-9_]*\(' "$f" | sed -E 's/.*fun //; s/\($//' | tr '\n' ',' | sed 's/,$//; s/,/, /g' || true)"
    echo "- \`$f\`: \`$vm\`; state: ${st:-(none found in file)}; uses:${traits:- (plain)}; public funs: ${pubfuns:-(none)}"
  done || true)"
  if [ -n "$VMS" ]; then printf '%s\n' "$VMS" | cap "$CAP_LIST"; else echo "(none)"; fi
  echo
} >> "$TMP"
VM_N="$(printf '%s\n' "${VMS:-}" | count)"

# ---- 7. data layer ----------------------------------------------------------------
{
  echo "## 7. Data layer: APIs, repositories, DI modules"
  echo
  echo "Retrofit interfaces (endpoints as declared):"
  echo
  APIS="$(printf '%s\n' "$MAIN" | while IFS= read -r f; do
    [ -n "$f" ] || continue
    grep -qE '@(GET|POST|PUT|PATCH|DELETE)\(' "$f" 2>/dev/null || continue
    eps="$(grep -oE '@(GET|POST|PUT|PATCH|DELETE)\("[^"]*"\)' "$f" | sed -E 's/@([A-Z]+)\("([^"]*)"\)/\1 \2/' | tr '\n' ',' | sed 's/,$//; s/,/, /g')"
    echo "- \`$f\`: $eps"
  done || true)"
  if [ -n "$APIS" ]; then printf '%s\n' "$APIS" | cap "$CAP_LIST"; else echo "- (none)"; fi
  echo
  echo "Repositories:"
  echo
  # shellcheck disable=SC2086
  REPOS="$( [ -n "$MAIN" ] && grep -HnE '(interface|class) [A-Z][A-Za-z0-9_]*Repository' $ALL_MAIN_FLAT 2>/dev/null \
    | sed -E 's/^([^:]*):([0-9]+):.*(interface|class) ([A-Z][A-Za-z0-9_]*Repository).*/\3 \4 (\1:\2)/' || true)"
  if [ -n "$REPOS" ]; then printf '%s\n' "$REPOS" | sed 's/^/- /' | cap "$CAP_LIST"; else echo "- (none)"; fi
  echo
  echo "DI modules:"
  echo
  # shellcheck disable=SC2086
  MODS_DI="$( [ -n "$MAIN" ] && grep -lE '^@Module' $ALL_MAIN_FLAT 2>/dev/null | while read -r f; do
    comp="$(grep -oE '@InstallIn\([A-Za-z]+' "$f" | head -1 | sed 's/@InstallIn(//')"
    echo "- \`$f\`${comp:+ (@InstallIn $comp)}"
  done || true)"
  if [ -n "$MODS_DI" ]; then printf '%s\n' "$MODS_DI" | cap "$CAP_LIST"; else echo "- (none)"; fi
  echo
} >> "$TMP"

# ---- 8. theme and raw values --------------------------------------------------------
# Applied values are counted per FILE, not per occurrence: ten uses inside one composable is one
# decision; two files sharing a value is a shared decision, which is what a token is for. The
# pipeline is the same one the design docs' harvest ran, so the backlog and this scan agree.
norm_colors() { grep -oE 'Color\(0[xX][0-9A-Fa-f]{6,8}' | sed -E 's/Color\(0[xX]//' | tr 'a-f' 'A-F' \
  | sed -E 's/^FF([0-9A-F]{6})$/#\1/; s/^([0-9A-F]{8})$/#\1/; s/^([0-9A-F]{6})$/#00\1/'; }
tally() { sort | uniq -c | sort -rn | awk '{printf "%4d  %s\n", $1, $2}'; }
COLOR_FILES=0
{
  echo "## 8. Theme and tokens"
  echo
  echo "Theme folders: $(if [ -n "$THEME_DIRS" ]; then printf '`%s` ' $THEME_DIRS; else echo '(none found)'; fi)"
  echo
  for d in $THEME_DIRS; do
    [ -d "$d" ] || { echo "- \`$d\` (configured, does not exist yet)"; continue; }
    find "$d" -type f -name '*.kt' | sort | while read -r f; do
      names="$(grep -oE 'fun [A-Z][A-Za-z0-9_]*Theme\(|staticCompositionLocalOf|compositionLocalOf|(light|dark)ColorScheme\(|val [A-Za-z0-9_]+ = Color\(' "$f" \
        | sed -E 's/\($//; s/^fun //; s/ = Color$//; s/^val //' | sort -u | tr '\n' ' ' || true)"
      echo "- \`$f\` ($(wc -l < "$f" | tr -d ' ') lines): ${names:-(nothing recognised)}"
    done
  done
  # Outside the theme folders: the project theme's own MaterialTheme(...) call is the theme, not a bypass.
  # shellcheck disable=SC2086
  BARE="$( [ -n "$NOT_THEME" ] && grep -HnE '(^|[^A-Za-z0-9_.])MaterialTheme[[:space:]]*(\(|\{)' $(printf '%s\n' "$NOT_THEME" | tr '\n' ' ') 2>/dev/null | grep -v 'MaterialTheme\.' | cut -d: -f1,2 || true)"
  [ -n "$BARE" ] && echo && echo "Bare \`MaterialTheme\` wrappers, previews included (no project theme around them): $(printf '%s\n' "$BARE" | cap 10 | tr '\n' ' ')"
  echo
  echo "### Applied raw values outside the theme (files using each, top $CAP_VALUES)"
  echo
  echo "Colors (\`Color(0x..)\`, normalised to #RRGGBB, alpha kept only when not FF):"
  echo
  echo '```'
  printf '%s\n' "$NOT_THEME" | while IFS= read -r f; do [ -n "$f" ] && norm_colors < "$f" | sort -u; done | tally | cap "$CAP_VALUES" || true
  echo '```'
  echo
  echo "Dimensions (\`N.dp\`), shapes (\`RoundedCornerShape(N.dp)\`), text sizes (\`N.sp\`):"
  echo
  echo '```'
  printf '%s\n' "$NOT_THEME" | while IFS= read -r f; do
    [ -n "$f" ] || continue
    { grep -oE 'RoundedCornerShape\([0-9.]+\.dp' "$f" | sed 's/RoundedCornerShape(/shape:/; s/\.dp$/dp/'
      sed -E 's/RoundedCornerShape\([^)]*\)//g' "$f" | grep -oE '(^|[^A-Za-z0-9_.])[0-9]+(\.[0-9]+)?\.dp' | sed -E 's/^[^0-9]//; s/\.dp$/dp/'
      grep -oE '[0-9]+(\.[0-9]+)?\.sp' "$f" | sed 's/\.sp$/sp/'
    } | sort -u
  done | tally | cap "$CAP_VALUES" || true
  echo '```'
  echo
  echo "Raw color literals per file (files outside the theme with any \`Color(0x\`):"
  echo
  CL="$(printf '%s\n' "$NOT_THEME" | while IFS= read -r f; do
    [ -n "$f" ] || continue
    c="$(grep -c 'Color(0[xX]' "$f" || true)"; [ "${c:-0}" -gt 0 ] && printf '%4d  %s\n' "$c" "$f"
  done | sort -rn || true)"
  if [ -n "$CL" ]; then echo '```'; printf '%s\n' "$CL" | cap "$CAP_LIST"; echo '```'; else echo "(none)"; fi
  echo
  if [ -f "$SCRIPT_DIR/scan-drift.sh" ]; then
    echo "### Drift by rule (\`scripts/scan-drift.sh\`, whole app)"
    echo
    echo '```'
    bash "$SCRIPT_DIR/scan-drift.sh" 2>/dev/null | awk -F'\t' '/^# /{print; next} {n[$1]++} END{for (r in n) printf "%4d  %s\n", n[r], r}' | sort -rn || true
    echo '```'
    echo
  fi
  if [ -f docs/design-system/mobile/migration.md ]; then
    echo "_The drift backlog is \`docs/design-system/mobile/migration.md\` (## Android), applied by android-component-checker._"
  else
    echo "_No \`docs/design-system/mobile/migration.md\` exists, so android-component-checker scans fresh._"
  fi
  echo
} >> "$TMP"
COLOR_FILES="$(printf '%s\n' "$NOT_THEME" | while IFS= read -r f; do [ -n "$f" ] && grep -q 'Color(0[xX]' "$f" && echo "$f"; done | count || true)"

# ---- 9. strings and tests -------------------------------------------------------------
STR_LOCALES=""
{
  echo "## 9. Strings and tests"
  echo
  RES="$(find "$AR" -type f -name 'strings.xml' -path '*/src/main/res/values*' -not -path '*/build/*' 2>/dev/null | strip_dot | sort || true)"
  if [ -n "$RES" ]; then
    BASE="$(printf '%s\n' "$RES" | grep '/values/strings.xml$' | head -1 || true)"
    printf '%s\n' "$RES" | while IFS= read -r r; do
      echo "- \`$r\`: $(grep -c '<string ' "$r" || true) strings"
    done
    if [ -n "$BASE" ]; then
      printf '%s\n' "$RES" | grep -v "^$BASE$" | while IFS= read -r r; do
        [ -n "$r" ] || continue
        miss="$(grep -oE '<string name="[^"]*"' "$BASE" | sed 's/.*name="//; s/"$//' | while read -r k; do grep -q "name=\"$k\"" "$r" || echo "$k"; done | tr '\n' ' ' || true)"
        if [ -n "$miss" ]; then echo "  - **missing in \`$r\`:** $miss"; fi
      done
    fi
  else
    echo "- (no strings.xml found)"
  fi
  echo
  echo "Test files:"
  echo
  if [ -n "$TESTS" ]; then printf '%s\n' "$TESTS" | sed 's/^/- /' | cap "$CAP_LIST"; else echo "(none)"; fi
  echo
  if [ -n "$TESTS" ]; then
    T_FLAT="$(printf '%s\n' "$TESTS" | tr '\n' ' ')"
    for pair in 'org\.junit\.Test:JUnit 4' 'org\.junit\.jupiter:JUnit 5' 'app\.cash\.turbine:Turbine' \
                'runTest:coroutines-test runTest' 'setMain:Main dispatcher swap' 'io\.mockk:MockK' 'mockito:Mockito' \
                'createComposeRule|createAndroidComposeRule:Compose UI test' 'roborazzi|captureRoboImage:Roborazzi' \
                'paparazzi:Paparazzi' 'class Fake[A-Z]:hand-written fakes'; do
      pat="${pair%:*}"; label="${pair##*:}"
      # shellcheck disable=SC2086
      c="$(grep -lE "$pat" $T_FLAT 2>/dev/null | count)"
      [ "$c" -gt 0 ] && echo "- $label: $c files"
    done
    echo
  fi
} >> "$TMP"

# ---- 10. scale -------------------------------------------------------------------------
{
  echo "## 10. Scale"
  echo
  COMP_N="$(printf '%s\n' "$MAIN" | while IFS= read -r f; do [ -n "$f" ] && composables "$f"; done | count || true)"
  TOP="$(printf '%s\n' "$MAIN" | while IFS= read -r f; do [ -n "$f" ] && echo "$(wc -l < "$f" | tr -d ' ') $f"; done | sort -rn || true)"
  TOPN="$(printf '%s\n' "$TOP" | head -1 | awk '{print $1}')"
  TIES="$(printf '%s\n' "$TOP" | awk -v n="${TOPN:-0}" '$1 == n {print $2}' | tr '\n' ' ' | sed 's/ $//')"
  echo "| metric | value |"
  echo "|--------|-------|"
  echo "| kotlin source files (production) | $(printf '%s\n' "$MAIN" | count) |"
  echo "| public composables (production) | $COMP_N |"
  echo "| shared composables | $SHARED_ROWS |"
  echo "| navigation keys | $(printf '%s\n' "$KEYS" | count) |"
  echo "| ViewModels | $VM_N |"
  echo "| files with raw color literals (outside theme) | $COLOR_FILES |"
  echo "| test files | $(printf '%s\n' "$TESTS" | count) |"
  echo "| largest kotlin file (lines, every tie) | ${TOPN:-0} ($TIES) |"
  echo
  echo "_Compare these to the counts a skill's Appendix A recorded at generation time, quoting the"
  echo "row label verbatim. If any differs, that appendix's measured lines are stale: re-derive them._"
  echo
} >> "$TMP"

grep -q '^## 10\. Scale' "$TMP" || { echo "snapshot incomplete, $OUTPUT left unchanged" >&2; exit 1; }
mv "$TMP" "$OUTPUT"
trap - EXIT
echo "context written: $OUTPUT ($(wc -l < "$OUTPUT" | tr -d ' ') lines)"
