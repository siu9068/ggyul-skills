#!/usr/bin/env bash
#
# Renders this skill's assets/ into the repo. Never overwrites: an absent file is created, an identical one is
# skipped, a different one is left alone and reported (the rendered version goes to
# <MACOS_DIR>/.macos-release/render/ for a diff). <MACOS_DIR>/.gitignore only gets its missing lines.
#
# Usage: render.sh <ROOT> KEY=VALUE...   (assets use {{KEY}} placeholders and ">>> name" / "<<< name" blocks)
#   required: MACOS_DIR (the directory holding project.yml, which also gets fastlane/; relative to ROOT, "." for
#             the root), PROJECT (the generated .xcodeproj, relative to MACOS_DIR), SCHEME, TARGET, APP_ID,
#             APP_NAME, TAG_PREFIX, XCODE_APP
#   optional: API_KEY (the Info.plist key carrying the API host; empty: none), CRON and TIMEZONE (both or
#             neither; empty: no scheduled check), APPLE_TEAM_ID and MATCH_GIT_URL (default TODO)
# Prints one "<status> <path>" line per file; exits 1 on bad input.

set -euo pipefail
ASSETS="$(cd "$(dirname "${BASH_SOURCE[0]}")/../assets" && pwd)"
ROOT="${1:?usage: render.sh <ROOT> KEY=VALUE...}"; shift
ROOT="$(cd "$ROOT" && pwd)"

export R_APPLE_TEAM_ID=TODO R_MATCH_GIT_URL=TODO R_API_KEY="" R_CRON="" R_TIMEZONE=""
for kv in "$@"; do
  k="${kv%%=*}"; v="${kv#*=}"
  [[ "$k" =~ ^[A-Z_]+$ ]] || { echo "bad key: $k" >&2; exit 1; }
  # Values land in Ruby strings, YAML scalars and Markdown; refuse the characters that could break out.
  [[ "$v" != *[\"\`\$\\]* && "$v" != *$'\n'* ]] || { echo "refusing value for $k: quotes, backticks, \$ or backslashes" >&2; exit 1; }
  export "R_$k=$v"
done
need() { for k in "$@"; do [ -n "$(printenv "R_$k" || true)" ] || { echo "missing $k" >&2; exit 1; }; done; }
need MACOS_DIR PROJECT SCHEME TARGET APP_ID APP_NAME TAG_PREFIX XCODE_APP
[[ "$R_MACOS_DIR" != /* && "/$R_MACOS_DIR/" != */../* ]] || { echo "MACOS_DIR must be relative and stay inside: $R_MACOS_DIR" >&2; exit 1; }
[ -f "$ROOT/$R_MACOS_DIR/project.yml" ] || { echo "no project.yml in $R_MACOS_DIR (this skill handles XcodeGen Mac apps)" >&2; exit 1; }
{ [ -n "$R_CRON" ] && [ -n "$R_TIMEZONE" ]; } || { [ -z "$R_CRON" ] && [ -z "$R_TIMEZONE" ]; } || { echo "CRON and TIMEZONE go together" >&2; exit 1; }
if [ "$R_MACOS_DIR" = . ]; then export R_MACOS_PREFIX="" R_MACOS_DIR_LABEL="the repo root"
else export R_MACOS_PREFIX="$R_MACOS_DIR/" R_MACOS_DIR_LABEL="$R_MACOS_DIR"; fi
flag() { "$@" && echo 1 || echo 0; }
export KEEP_NIGHTLY=$(flag [ -n "$R_CRON" ]) KEEP_NO_NIGHTLY=$(flag [ -z "$R_CRON" ])
export KEEP_API=$(flag [ -n "$R_API_KEY" ]) KEEP_NO_API=$(flag [ -z "$R_API_KEY" ])

render() {   # render <asset>: blocks kept or dropped by KEEP_<NAME>, marker lines always dropped, placeholders filled
  perl -ne '
    if (/>>> (\w+)\b/) { push @skip, !$ENV{"KEEP_" . uc $1}; next }
    if (/<<< (\w+)\b/) { pop @skip; next }
    next if grep { $_ } @skip;
    s/\{\{([A-Z_]+)\}\}/exists $ENV{"R_$1"} ? $ENV{"R_$1"} : "{{$1}}"/ge;
    s/\bcd \. && //g;   # a mac dir that is the root needs no cd
    print;' "$ASSETS/$1"
}

join() { if [ "$1" = . ]; then echo "$2"; else echo "$1/$2"; fi; }
M="$R_MACOS_DIR"
OUT="$ROOT/$(join "$M" .macos-release/render)"
place() {   # place <asset> <dest relative to ROOT>
  local tmp; tmp="$(mktemp)"; render "$1" > "$tmp"
  if grep -qE '\{\{[A-Z_]+\}\}' "$tmp"; then echo "unfilled placeholder in $1: $(grep -oE '\{\{[A-Z_]+\}\}' "$tmp" | sort -u | tr '\n' ' ')" >&2; rm -f "$tmp"; exit 1; fi
  if [ ! -e "$ROOT/$2" ]; then mkdir -p "$(dirname "$ROOT/$2")"; mv "$tmp" "$ROOT/$2"; echo "created $2"
  elif cmp -s "$tmp" "$ROOT/$2"; then rm -f "$tmp"; echo "skipped $2"
  else mkdir -p "$OUT"; mv "$tmp" "$OUT/$(basename "$2").rendered"; echo "differs $2 (rendered copy: ${OUT#$ROOT/}/$(basename "$2").rendered)"
  fi
}

place Gemfile "$(join "$M" Gemfile)"
place ruby-version "$(join "$M" .ruby-version)"
place Fastfile "$(join "$M" fastlane/Fastfile)"
place RELEASE.md "$(join "$M" RELEASE.md)"
place macos-release.yml .github/workflows/macos-release.yml

ign="$ROOT/$(join "$M" .gitignore)"; added=0
touch "$ign"
while IFS= read -r line; do
  [ -n "$line" ] || continue
  grep -qxF -- "$line" "$ign" || { [ -s "$ign" ] && [ -n "$(tail -c1 "$ign")" ] && echo >> "$ign"; echo "$line" >> "$ign"; added=$((added + 1)); }
done < "$ASSETS/gitignore"
[ "$added" -eq 0 ] && echo "skipped $(join "$M" .gitignore)" || echo "updated $(join "$M" .gitignore) (+$added lines)"
