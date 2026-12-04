#!/usr/bin/env bash
#
# What is already connected and what is left, read from evidence only: the Fastfile CONFIG, the API hosts,
# the app icon, GitHub secret and variable names, Keychain items, the upload keystore file. Never prints a
# secret value. Run it first (to plan) and last (to report).
#
# Usage: state.sh <ROOT>                record steps that leave no local trace (console steps):
#        state.sh <ROOT> --mark <step>  after confirming it, e.g. --mark play-sa-invited
# Output: one "DONE|TODO|OPT |INFO|????  <item>: <evidence or next step>" line per item, then a count. The
#   first line is "INFO  mobile dir: <dir>", the directory holding fastlane/, relative to ROOT ("." for the root).
#   OPT is only needed to run iOS lanes on this Mac (ios certs, sync_devices); INFO is a setting to know;
#   ???? could not be read here (gh not logged in, no repo remote). None of them counts as to do.
# Env: MR_REPO, MR_KEYCHAIN, MR_KEYS_DIR as in secret.sh / android-keystore.sh.

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:?usage: state.sh <ROOT>}" && pwd)"
. "$HERE/../../mobile-release/scripts/layout.sh"   # mr_layout, cfg: the scaffold is found by its Fastfile
mr_layout 2> /dev/null || { echo "TODO  mobile-release scaffold: $(mr_layout 2>&1)"; exit 2; }
M="$MOBILE"; R="$M/RELEASE.md"; W="$ROOT/.github/workflows"
PROGRESS="$M/.mobile-release/connect/progress"   # gitignored; one "<step> <date>" line per confirmed console step
STEPS_F="firebase-get-started firebase-groups"; STEPS_P="play-app play-first-rollout play-sa-invited"
STEPS_A="asc-app-record ios-certs testflight-group"
if [ "${2:-}" = --mark ]; then
  [[ " $STEPS_F $STEPS_P $STEPS_A " == *" ${3:-} "* ]] || { echo "unknown step: ${3:-} (one of: $STEPS_F $STEPS_P $STEPS_A)" >&2; exit 2; }
  mkdir -p "$(dirname "$PROGRESS")"; echo "$3 $(date +%Y-%m-%d)" >> "$PROGRESS"; echo "marked $3"; exit 0
fi
[ -f "$R" ] || { echo "TODO  mobile-release scaffold: no RELEASE.md in $REL; run mobile:mobile-release first"; exit 2; }
[ -n "$(cfg android_dir)" ] && A=1 || A=0   # a platform's CONFIG keys are absent when the repo lacks it
[ -n "$(cfg ios_dir)" ] && I=1 || I=0
todo=0; unknown=0
say() { printf '%-5s %s\n' "$1" "$2"; [ "$1" = TODO ] && todo=$((todo + 1)); [ "$1" = '????' ] && unknown=$((unknown + 1)); return 0; }
say INFO "mobile dir: $REL"
step() { grep -q "^$1 " "$PROGRESS" 2>/dev/null && say DONE "step $1: $(grep "^$1 " "$PROGRESS" | tail -1 | cut -d' ' -f2)" || say TODO "step $1: not confirmed yet (state.sh --mark $1 once it is)"; }

# --- Fastfile CONFIG ids
keys="firebase_project_number"
[ $A = 1 ] && keys="$keys android-dev"
[ -n "$(cfg android_staging_variant)" ] && keys="$keys android-staging"   # staging is optional in mobile-release
[ $I = 1 ] && keys="$keys apple_team_id match_git_url ios-dev"
[ -n "$(cfg ios_staging_config)" ] && keys="$keys ios-staging"
for k in $keys; do
  v="$(cfg "$k")"
  [ -n "$v" ] && [ "$v" != TODO ] && say DONE "CONFIG $k: $v" || say TODO "CONFIG $k: still TODO"
done

# --- API hosts and the app icon (local files)
ios_files() {   # find <ios dir> <find test...>, skipping dependencies and build output
  local d="$1"; shift
  find "$d" \( -name Pods -o -name build -o -name .build -o -name DerivedData -o -name .mobile-release -o -name vendor \
    -o -name node_modules \) -prune -o "$@" -print 2>/dev/null
}
# Every literal https host in the files that set the channels' hosts (xcconfig writes https:/$()/host, since //
# starts a comment there); http is the local debug build by design. Ports and paths stripped.
if [ -z "$(cfg android_api_field)$(cfg ios_api_key)" ]; then   # both are absent for a platform the repo lacks
  say INFO "API hosts: the app has no API host setting; not checked"
else
  files=""
  [ -n "$(cfg android_api_field)" ] && files="$(ls "$M/$(cfg android_dir)/$(cfg android_module)"/build.gradle{.kts,} 2>/dev/null)"
  [ -n "$(cfg ios_api_key)" ] && files="$files
$(ls "$M/$(cfg ios_dir)/project.yml" "$M/$(cfg ios_project)/project.pbxproj" 2>/dev/null)
$(ios_files "$M/$(cfg ios_dir)" -name '*.xcconfig')"
  hosts="$(echo "$files" | grep . | tr '\n' '\0' | xargs -0 grep -hoE 'https:/(\$\(\))?/[A-Za-z0-9.-]+' 2>/dev/null | sed -E 's#^https:/(\$\(\))?/##')"
  bad="$(for h in $hosts; do [[ "$h" =~ (^localhost$|^10\.0\.2\.2$|\.(invalid|test|example|localhost)$|(^|\.)example\.(com|net|org)$) ]] && echo "$h"; done | sort -u | tr '\n' ' ')"
  [ -z "$bad" ] && say DONE "API hosts: $(echo $hosts | tr ' ' '\n' | sort -u | tr '\n' ' ')" || say TODO "API hosts: placeholder or reserved: $bad"
fi
if [ $I = 1 ]; then
  # The app's AppIcon set, wherever its asset catalog sits; present means an image entry with a file.
  icons="$(ios_files "$M/$(cfg ios_dir)" -path '*.appiconset/Contents.json' | tr '\n' '\0' | xargs -0 grep -l '"filename"' 2>/dev/null)"
  [ -n "$icons" ] && say DONE "iOS app icon: present" || say TODO "iOS app icon: no 1024x1024 PNG yet (TestFlight blocker)"
fi

# --- console steps that leave no local trace (recorded with --mark after confirming them)
for s in $STEPS_F; do step "$s"; done
[ $A = 1 ] && for s in $STEPS_P; do step "$s"; done
[ $I = 1 ] && for s in $STEPS_A; do step "$s"; done
[ $A = 1 ] && say INFO "CONFIG play_release_status: $(sed -nE 's/^ *play_release_status: "([^"]*)".*/\1/p' "$F") (completed once the first internal release was rolled out by hand; draft if it was only saved)"

# --- upload keystore (Android)
if [ $A = 1 ]; then
  slug="$(grep -oE 'android-keys/[A-Za-z0-9_-]+-upload\.jks' "$R" | head -1 | sed -E 's/android-keys\/(.*)-upload\.jks/\1/')"
  jks="${MR_KEYS_DIR:-$HOME/.android-keys}/$slug-upload.jks"
  [ -s "$jks" ] && say DONE "Android upload keystore: $jks" || say TODO "Android upload keystore: $jks not found"
fi

# --- GitHub secrets and variables (names only)
if command -v gh > /dev/null && gh auth status > /dev/null 2>&1 && gh repo view > /dev/null 2>&1; then
  have="$(gh secret list --json name --jq '.[].name' 2>/dev/null)"
  vars="$(gh variable list --json name --jq '.[].name' 2>/dev/null)"
  wif=no; grep -qx GCP_WIF_PROVIDER <<< "$vars" && wif=yes
  for n in $(grep -hoE 'secrets\.[A-Z0-9_]+' "$W"/mobile-*.yml 2>/dev/null | sed 's/.*\.//' | sort -u); do
    if grep -qx "$n" <<< "$have"; then say DONE "GitHub secret $n"
    elif [ "$n" = FIREBASE_SERVICE_ACCOUNT_JSON_BASE64 ] && [ $wif = yes ]; then say DONE "GitHub secret $n: not needed, WIF variables set"
    else say TODO "GitHub secret $n: missing"; fi
  done
  if [ $I = 1 ]; then
    url="$(cfg match_git_url)"
    if [ -n "$url" ] && [ "$url" != TODO ]; then
      vis="$(gh repo view "$url" --json visibility --jq .visibility 2>/dev/null)"
      case "$vis" in
        PRIVATE) say DONE "match repo: $url is private" ;;
        PUBLIC|INTERNAL) say TODO "match repo: $url is $vis; it must be private (it holds the signing assets)" ;;
        "") say TODO "match repo: $url not found, or this gh login cannot see it" ;;
        *) say '????' "match repo: $url gave an unexpected answer" ;;
      esac
    fi
  fi
else
  say '????' "GitHub secrets: gh is not logged in, or no GitHub repo (no origin remote: run with GH_REPO=<owner>/<name>)"
fi

# --- Keychain items (names only; the repo name keys them, from MR_REPO or gh)
if [ -n "${MR_REPO:-}" ] || gh repo view > /dev/null 2>&1; then
  keychain="$(bash "$HERE/secret.sh" has $( [ $A = 1 ] && echo ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_PASSWORD ) $( [ $I = 1 ] && echo MATCH_PASSWORD ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64 ) 2>/dev/null)"
  while read -r n k _; do
    [ -n "$n" ] || continue
    if [ "$k" = keychain=yes ]; then say DONE "Keychain $n"
    elif [[ "$n" == ANDROID_* ]]; then say TODO "Keychain $n: missing; the first AAB build and keystore reuse read it"
    elif ! grep -qx "$n" <<< "${have:-}"; then say TODO "Keychain $n: missing; track A's scripts on this Mac read it"
    else say 'OPT ' "Keychain $n: not stored here (the GitHub secret exists); needed only for iOS lanes run on this Mac"; fi
  done <<< "$keychain"
else
  say '????' "Keychain items: no repo name (log in gh, add the origin remote or set GH_REPO=<owner>/<name>)"
fi

echo "state: $todo to do, $unknown unknown"
