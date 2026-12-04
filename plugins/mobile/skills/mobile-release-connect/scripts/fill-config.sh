#!/usr/bin/env bash
#
# Fills the non-secret ids in the Fastfile CONFIG that mobile-release rendered, after checking each value's
# shape, and prints what changed. Never touches anything else in the file.
#
# Usage: fill-config.sh <ROOT> key=value...
#   apple_team_id=ABCDE12345            10 uppercase letters or digits
#   match_git_url=https://github.com/o/r.git
#   firebase_project_number=123456789012
#   android-dev=1:123456789012:android:0a1b...   android-staging=...   ios-dev=1:...:ios:...   ios-staging=...
#   group-dev=devs  group-staging=qa    Firebase group aliases
#   play_release_status=draft|completed
# Exit 1 on a bad value or a CONFIG line that is not there exactly once; nothing is written then.

set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:?usage: fill-config.sh <ROOT> key=value...}" && pwd)"; shift
. "$HERE/../../mobile-release/scripts/layout.sh"
mr_layout || exit 1   # sets F: the Fastfile mobile-release wrote, wherever its mobile dir is
tmp="$(mktemp)"; cp "$F" "$tmp"; trap 'rm -f "$tmp"' EXIT
project=""
for kv in "$@"; do [ "${kv%%=*}" = firebase_project_number ] && project="${kv#*=}"; done
[ -n "$project" ] || project="$(sed -nE 's/^ *firebase_project_number: "([0-9]+)".*/\1/p' "$F")"

edit() {   # edit <regex for the text before the opening quote, one capture group> <value> <label>
  local n; n="$(grep -cE "$1\"" "$tmp" || true)"
  [ "$n" = 1 ] || { echo "$3: expected one CONFIG line, found $n" >&2; exit 1; }
  local old; old="$(RX="$1" perl -ne 'print $2 if /$ENV{RX}"([^"]*)"/' "$tmp")"
  RX="$1" VAL="$2" perl -pi -e 's/$ENV{RX}"[^"]*"/$1"$ENV{VAL}"/ if /$ENV{RX}/' "$tmp"
  [ "$old" = "$2" ] && echo "unchanged $3: $2" || echo "set $3: was $old, now $2"
}
shape() { [[ "$2" =~ $3 ]] || { echo "bad $1: $2 (expected $4)" >&2; exit 1; }; }

for kv in "$@"; do
  k="${kv%%=*}"; v="${kv#*=}"
  case "$k" in
    apple_team_id) shape "$k" "$v" '^[A-Z0-9]{10}$' "10 uppercase letters or digits"; edit '^( *apple_team_id: )' "$v" "$k" ;;
    match_git_url) shape "$k" "$v" '^https://[^ "]+$' "an https git URL"; edit '^( *match_git_url: )' "$v" "$k" ;;
    firebase_project_number) shape "$k" "$v" '^[0-9]{6,15}$' "digits"; edit '^( *firebase_project_number: )' "$v" "$k" ;;
    android-dev|android-staging|ios-dev|ios-staging)
      plat="${k%%-*}"; shape "$k" "$v" "^1:[0-9]+:$plat:[0-9a-f]+\$" "1:<project number>:$plat:<hex>"
      [ -z "$project" ] || [ "$(cut -d: -f2 <<< "$v")" = "$project" ] || { echo "bad $k: $v is not in project $project" >&2; exit 1; }
      edit "^( *\"$k\" => )" "$v" "firebase_app_ids.$k" ;;
    group-dev|group-staging)
      shape "$k" "$v" '^[a-z0-9][a-z0-9-]*$' "a lowercase group alias"
      edit "^( *firebase_groups: \\{.*\"${k#group-}\" => )" "$v" "firebase_groups.${k#group-}" ;;
    play_release_status) shape "$k" "$v" '^(draft|completed)$' "draft or completed"; edit '^( *play_release_status: )' "$v" "$k" ;;
    *) echo "unknown key: $k" >&2; exit 1 ;;
  esac
done
cp "$tmp" "$F"
echo "remaining TODO in CONFIG: $(sed -n '/^CONFIG = {/,/^}/p' "$F" | grep -c '"TODO"' || true)"
