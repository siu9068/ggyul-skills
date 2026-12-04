#!/usr/bin/env bash
#
# Renders this skill's assets/ into the repo. Never overwrites: an absent file is created, an identical one is
# skipped, a different one is left alone and reported (the rendered version goes to
# <MOBILE_DIR>/.mobile-release/render/ for a diff). <MOBILE_DIR>/.gitignore only gets its missing lines.
#
# Usage: render.sh <ROOT> KEY=VALUE...   (assets use {{KEY}} placeholders and ">>> name" / "<<< name" blocks)
#   always:  MOBILE_DIR (the directory that gets fastlane/, relative to ROOT; "." for the root), PLATFORMS
#            (android, ios or android,ios), APP_NAME, APP_SLUG, CRON, TIMEZONE, SCHEDULE, TAG_PREFIX, GROUP_DEV
#   STAGING: yes or no (default no). yes adds the staging channel and needs GROUP_STAGING and the *_STAGING_* keys
#   android: ANDROID_DIR, ANDROID_MODULE, ANDROID_DEV_VARIANT, ANDROID_PROD_VARIANT, ANDROID_DEV_ID, ANDROID_ID,
#            JAVA_VERSION; ANDROID_STAGING_VARIANT, ANDROID_STAGING_ID with STAGING=yes; ANDROID_API_FIELD may be empty
#   ios:     IOS_DIR, IOS_PROJECT, IOS_SCHEME, IOS_TARGET, IOS_XCODEGEN and IOS_COCOAPODS (yes or no),
#            IOS_DEV_CONFIG, IOS_PROD_CONFIG, IOS_DEV_ID, IOS_ID, XCODE_APP; IOS_STAGING_CONFIG, IOS_STAGING_ID with STAGING=yes;
#            IOS_WORKSPACE and IOS_API_KEY may be empty, COCOAPODS_VERSION (the COCOAPODS: version in Podfile.lock) when IOS_COCOAPODS=yes
#   Paths other than MOBILE_DIR are relative to MOBILE_DIR.
#   optional (default TODO): APPLE_TEAM_ID, MATCH_GIT_URL, FIREBASE_PROJECT_NUMBER, FIREBASE_ANDROID_DEV,
#            FIREBASE_ANDROID_STAGING, FIREBASE_IOS_DEV, FIREBASE_IOS_STAGING
# Prints one "<status> <path>" line per file; exits 1 on bad input.

set -euo pipefail
ASSETS="$(cd "$(dirname "${BASH_SOURCE[0]}")/../assets" && pwd)"
ROOT="${1:?usage: render.sh <ROOT> KEY=VALUE...}"; shift
ROOT="$(cd "$ROOT" && pwd)"

for k in APPLE_TEAM_ID MATCH_GIT_URL FIREBASE_PROJECT_NUMBER FIREBASE_ANDROID_DEV FIREBASE_ANDROID_STAGING \
         FIREBASE_IOS_DEV FIREBASE_IOS_STAGING; do export "R_$k=TODO"; done
for kv in "$@"; do
  k="${kv%%=*}"; v="${kv#*=}"
  [[ "$k" =~ ^[A-Z_]+$ ]] || { echo "bad key: $k" >&2; exit 1; }
  # Values land in Ruby strings, YAML scalars and Markdown; refuse the characters that could break out.
  [[ "$v" != *[\"\`\$\\]* && "$v" != *$'\n'* ]] || { echo "refusing value for $k: quotes, backticks, \$ or backslashes" >&2; exit 1; }
  export "R_$k=$v"
done
need() { for k in "$@"; do [ -n "$(printenv "R_$k" || true)" ] || { echo "missing $k" >&2; exit 1; }; done; }
need MOBILE_DIR PLATFORMS APP_NAME APP_SLUG CRON TIMEZONE SCHEDULE TAG_PREFIX GROUP_DEV
export R_STAGING="${R_STAGING:-no}"
[[ "$R_STAGING" =~ ^(yes|no)$ ]] || { echo "STAGING must be yes or no" >&2; exit 1; }
staging() { [ "$R_STAGING" = yes ]; }
staging && need GROUP_STAGING
has() { [[ ",$R_PLATFORMS," == *",$1,"* ]]; }
has android || has ios || { echo "PLATFORMS must name android and/or ios" >&2; exit 1; }
relpath() { [[ "$2" != /* && "/$2/" != */../* ]] || { echo "$1 must be relative and stay inside: $2" >&2; exit 1; }; }
relpath MOBILE_DIR "$R_MOBILE_DIR"
[ -d "$ROOT/$R_MOBILE_DIR" ] || { echo "MOBILE_DIR $R_MOBILE_DIR is not a directory under $ROOT" >&2; exit 1; }
join() { if [ "$1" = . ]; then echo "$2"; elif [ "$2" = . ]; then echo "$1"; else echo "$1/$2"; fi; }
if has android; then
  need ANDROID_DIR ANDROID_MODULE ANDROID_DEV_VARIANT ANDROID_PROD_VARIANT ANDROID_DEV_ID ANDROID_ID JAVA_VERSION
  staging && need ANDROID_STAGING_VARIANT ANDROID_STAGING_ID
  relpath ANDROID_DIR "$R_ANDROID_DIR"; export R_ANDROID_API_FIELD="${R_ANDROID_API_FIELD:-}"
  export R_ANDROID_PATH="$(join "$R_MOBILE_DIR" "$R_ANDROID_DIR")"
  # For RELEASE.md: the module's build file, its directory as a prefix, and the Gradle task of the first AAB.
  mp="$(join "$R_ANDROID_PATH" "$R_ANDROID_MODULE")"
  [ -f "$ROOT/$mp/build.gradle.kts" ] && export R_ANDROID_BUILD_FILE="$mp/build.gradle.kts" || export R_ANDROID_BUILD_FILE="$mp/build.gradle"
  [ "$R_ANDROID_MODULE" = . ] && export R_ANDROID_MODULE_REL="" || export R_ANDROID_MODULE_REL="$R_ANDROID_MODULE/"
  gp=":$(echo "$R_ANDROID_MODULE" | tr / :)"; [ "$R_ANDROID_MODULE" = . ] && gp=""
  v="$R_ANDROID_PROD_VARIANT"; export R_ANDROID_PROD_TASK="$gp:bundle$(echo "${v:0:1}" | tr '[:lower:]' '[:upper:]')${v:1}"
fi
if has ios; then
  need IOS_DIR IOS_PROJECT IOS_SCHEME IOS_TARGET IOS_XCODEGEN IOS_COCOAPODS IOS_DEV_CONFIG IOS_PROD_CONFIG IOS_DEV_ID \
       IOS_ID XCODE_APP
  staging && need IOS_STAGING_CONFIG IOS_STAGING_ID
  relpath IOS_DIR "$R_IOS_DIR"; export R_IOS_WORKSPACE="${R_IOS_WORKSPACE:-}" R_IOS_API_KEY="${R_IOS_API_KEY:-}"
  for k in IOS_XCODEGEN IOS_COCOAPODS; do [[ "$(printenv "R_$k")" =~ ^(yes|no)$ ]] || { echo "$k must be yes or no" >&2; exit 1; }; done
  [ "$R_IOS_COCOAPODS" = no ] || need COCOAPODS_VERSION
  export R_IOS_PATH="$(join "$R_MOBILE_DIR" "$R_IOS_DIR")"
fi
if [ "$R_MOBILE_DIR" = . ]; then export R_MOBILE_PREFIX="" R_MOBILE_DIR_LABEL="the repo root"
else export R_MOBILE_PREFIX="$R_MOBILE_DIR/" R_MOBILE_DIR_LABEL="$R_MOBILE_DIR"; fi
export KEEP_ANDROID=$(has android && echo 1 || echo 0) KEEP_IOS=$(has ios && echo 1 || echo 0)
flag() { "$@" && echo 1 || echo 0; }
export KEEP_XCODEGEN=$(flag [ "${R_IOS_XCODEGEN:-no}" = yes ]) KEEP_NO_XCODEGEN=$(flag [ "${R_IOS_XCODEGEN:-no}" = no ])
export KEEP_PODS=$(flag [ "${R_IOS_COCOAPODS:-no}" = yes ])
export KEEP_STAGING=$(flag staging) KEEP_NO_STAGING=$(flag [ "$R_STAGING" = no ])
# RELEASE.md prose. With staging it reads exactly as before STAGING existed, so a resumed earlier run renders the same.
if staging; then export R_NIGHTLY="dev, staging" R_NIGHTLY_AND="dev와 staging" R_NIGHTLY_APPS="dev, staging 앱을 모두" R_NIGHTLY_LAST=staging
else export R_NIGHTLY=dev R_NIGHTLY_AND=dev R_NIGHTLY_APPS="dev 앱을" R_NIGHTLY_LAST=dev; fi
export KEEP_ANDROID_API=$(flag [ -n "${R_ANDROID_API_FIELD:-}" ]) KEEP_NO_ANDROID_API=$(flag [ -z "${R_ANDROID_API_FIELD:-}" ])
export KEEP_IOS_API=$(flag [ -n "${R_IOS_API_KEY:-}" ]) KEEP_NO_IOS_API=$(flag [ -z "${R_IOS_API_KEY:-}" ])
export KEEP_ANY_API=$(flag [ -n "${R_ANDROID_API_FIELD:-}${R_IOS_API_KEY:-}" ])

render() {   # render <asset>: blocks kept or dropped by KEEP_<NAME>, marker lines always dropped, placeholders filled
  perl -ne '
    if (/>>> (\w+)\b/) { push @skip, !$ENV{"KEEP_" . uc $1}; next }
    if (/<<< (\w+)\b/) { pop @skip; next }
    next if grep { $_ } @skip;
    s/\{\{([A-Z_]+)\}\}/exists $ENV{"R_$1"} ? $ENV{"R_$1"} : "{{$1}}"/ge;
    s/\bcd \. && //g; next if /^\s*cd \.\s*$/;   # a mobile dir or app dir that is the root needs no cd
    print;' "$ASSETS/$1"
}

OUT="$ROOT/$(join "$R_MOBILE_DIR" .mobile-release/render)"
place() {   # place <asset> <dest relative to ROOT>
  local tmp; tmp="$(mktemp)"; render "$1" > "$tmp"
  if grep -qE '\{\{[A-Z_]+\}\}' "$tmp"; then echo "unfilled placeholder in $1: $(grep -oE '\{\{[A-Z_]+\}\}' "$tmp" | sort -u | tr '\n' ' ')" >&2; rm -f "$tmp"; exit 1; fi
  if [ ! -e "$ROOT/$2" ]; then mkdir -p "$(dirname "$ROOT/$2")"; mv "$tmp" "$ROOT/$2"; echo "created $2"
  elif cmp -s "$tmp" "$ROOT/$2"; then rm -f "$tmp"; echo "skipped $2"
  else mkdir -p "$OUT"; mv "$tmp" "$OUT/$(basename "$2").rendered"; echo "differs $2 (rendered copy: ${OUT#$ROOT/}/$(basename "$2").rendered)"
  fi
}

M="$R_MOBILE_DIR"
place Gemfile "$(join "$M" Gemfile)"
place ruby-version "$(join "$M" .ruby-version)"
place Pluginfile "$(join "$M" fastlane/Pluginfile)"
place Fastfile "$(join "$M" fastlane/Fastfile)"
place RELEASE.md "$(join "$M" RELEASE.md)"
place mobile-nightly.yml .github/workflows/mobile-nightly.yml
place mobile-release.yml .github/workflows/mobile-release.yml

ign="$ROOT/$(join "$M" .gitignore)"; added=0
touch "$ign"
while IFS= read -r line; do
  [ -n "$line" ] || continue
  grep -qxF -- "$line" "$ign" || { [ -s "$ign" ] && [ -n "$(tail -c1 "$ign")" ] && echo >> "$ign"; echo "$line" >> "$ign"; added=$((added + 1)); }
done < "$ASSETS/gitignore"
[ "$added" -eq 0 ] && echo "skipped $(join "$M" .gitignore)" || echo "updated $(join "$M" .gitignore) (+$added lines)"
