# Project facts shared by update-skill-context.sh and scan-drift.sh. Sourced, never run.
# The caller sets PROJECT_ROOT and has already cd'ed into it.
#
# Lines marked TAILOR are written once when this skill is generated. Empty means "detect".
# Everything else is detection and should not need editing.

# TAILOR: Gradle root of the app this skill is for, relative to the repo root ("." standalone).
ANDROID_ROOT_DEFAULT=""
# TAILOR: shared design-system component folders (domain-unaware, the material3 wrappers), relative to
# ANDROID_ROOT, space-separated. Name the folders Appendix A names even before they exist.
DS_DIRS_DEFAULT=""
# TAILOR: domain-aware shared UI folders (a composable that knows a feature's model), same format.
SHARED_UI_DIRS_DEFAULT=""
# TAILOR: theme (token source) folders, relative to ANDROID_ROOT, space-separated.
THEME_DIRS_DEFAULT=""
# TAILOR: suffix of the stateful entry composable, the only one allowed to touch a ViewModel.
ENTRY_SUFFIX="Screen"
# TAILOR: material3 functions never counted as "wrapped", even if a design-system file imports them:
# platform-owned containers and text primitives every feature may call directly.
M3_NEVER_WRAPPED="MaterialTheme Text Icon Surface Scaffold HorizontalDivider VerticalDivider CircularProgressIndicator LinearProgressIndicator"

strip_dot() { sed 's|^\./||'; }

# ---- ANDROID_ROOT ------------------------------------------------------------
# A candidate is a directory with a Gradle settings file whose build applies the Android
# application plugin. Every candidate is recorded: picking one of several silently is how a
# skill gets tuned to the wrong app.
is_android_root() {
  { [ -f "$1/settings.gradle.kts" ] || [ -f "$1/settings.gradle" ]; } || return 1
  grep -qsE 'com\.android\.application|android\.application|androidApplication' \
    "$1/gradle/libs.versions.toml" "$1"/build.gradle* "$1"/*/build.gradle* 2>/dev/null
}
ANDROID_CANDIDATES=""
for d in . apps/mobile/android apps/android android apps/*/android apps/*; do
  [ -d "$d" ] || continue
  case " $ANDROID_CANDIDATES " in *" $d "*) continue ;; esac
  is_android_root "$d" && ANDROID_CANDIDATES="$ANDROID_CANDIDATES $d"
done
if [ -n "${ANDROID_ROOT:-}" ]; then :
elif [ -n "$ANDROID_ROOT_DEFAULT" ]; then ANDROID_ROOT="$ANDROID_ROOT_DEFAULT"
else
  # first candidate; not `set --`, which would clobber the caller's arguments
  ANDROID_ROOT="$(printf '%s\n' $ANDROID_CANDIDATES | sed -n 1p)"
  ANDROID_ROOT="${ANDROID_ROOT:-.}"
fi
AR="$ANDROID_ROOT"

# ---- source helpers -----------------------------------------------------------
# Production Kotlin only: no build output, no generated code, no test source sets.
kt_main() {
  find "$AR" -type f -name '*.kt' -not -path '*/build/*' -not -path '*/.gradle/*' \
    -not -path '*/generated/*' -not -path '*/src/test*' -not -path '*/src/androidTest*' \
    2>/dev/null | strip_dot | sort
}
kt_tests() {
  find "$AR" -type f -name '*.kt' -not -path '*/build/*' \( -path '*/src/test*' -o -path '*/src/androidTest*' \) \
    2>/dev/null | strip_dot | sort
}

# ---- design-system, shared UI and theme folders ---------------------------------
# The TAILOR folders plus whatever the usual names find, so a folder created after generation (the first
# promotion into ui/common/, a core/designsystem module) counts as shared without editing this file.
prefix_ar() { for d in $1; do printf '%s\n' "$AR/$d"; done | strip_dot; }
find_dirs() { find "$AR" -type d \( "$@" \) -not -path '*/build/*' 2>/dev/null | strip_dot; }
DS_DIRS="$( { prefix_ar "$DS_DIRS_DEFAULT"; find_dirs -path '*/ui/component' -o -path '*/ui/components' \
  -o -path '*/designsystem/component' -o -path '*/designsystem/components'; } | sort -u)"
# Everything shared: the snapshot's inventory (§4) and the preview rule cover both kinds; only DS_DIRS
# decides which material3 names count as wrapped.
SHARED_DIRS="$( { printf '%s\n' "$DS_DIRS"; prefix_ar "$SHARED_UI_DIRS_DEFAULT"; find_dirs -path '*/ui/common' \
  -o -path '*/core/ui'; } | grep . | sort -u)"
THEME_DIRS="$( { prefix_ar "$THEME_DIRS_DEFAULT"; find_dirs -path '*/ui/theme' -o -path '*/designsystem/theme'; } | sort -u)"
# The material3 functions the design-system wrappers call, space-separated: a feature importing one directly
# bypasses the wrapper (the idea behind Now in Android's DesignSystemDetector). One list for both scripts.
# shellcheck disable=SC2086
WRAPPED="$(for d in $DS_DIRS; do grep -rhoE 'import androidx\.compose\.material3\.[A-Z][A-Za-z0-9]*' "$d" 2>/dev/null; done \
  | sed 's/.*\.//' | sort -u | grep -vxE "$(echo $M3_NEVER_WRAPPED | tr ' ' '|')" \
  | grep -vE 'Defaults$|^Local|^Experimental|Colors$|Scheme$|^Typography$|^Shapes$' | tr '\n' ' ')"
# in_dirs <file> <newline-separated dirs>: is the file under one of them?
in_dirs() {
  local f="$1" d
  while IFS= read -r d; do
    [ -n "$d" ] || continue
    case "$f" in "$d"/*) return 0 ;; esac
  done <<EOF
$2
EOF
  return 1
}
