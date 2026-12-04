#!/usr/bin/env bash
#
# Moves secret values between files, the macOS login Keychain and GitHub secrets without ever printing
# them, so they never reach a terminal, a log or an agent transcript. Every value this skill generates or
# downloads goes through here.
#
#   secret.sh gen  NAME [ALIAS...] [--local]
#                                           random password; kept in Keychain as NAME and each ALIAS (reused
#                                           if NAME is already there), set as GitHub secret NAME and each ALIAS
#                                           (not with --local: then `push` later, once the value is in use)
#   secret.sh push NAME [ALIAS...]          set GitHub secret NAME and each ALIAS from the Keychain value
#   secret.sh ask  NAME                     for the USER's own terminal: reads a value they type (hidden),
#                                           keeps it in Keychain and sets the GitHub secret
#   secret.sh file PATH NAME [--keychain] [--delete]
#                                           base64 of the file (one line) as GitHub secret NAME; --keychain
#                                           also keeps it in Keychain as NAME; --delete removes the file after
#   secret.sh plain NAME VALUE [--keychain] a value that is not secret but is stored as one (key ids)
#   secret.sh env NAME... -- CMD [ARG...]   runs CMD with each NAME exported from Keychain
#   secret.sh has NAME...                   prints "<NAME> keychain=yes|no github=yes|no", no values
#
# The GitHub repo the secrets go to: GH_REPO (owner/name; gh reads it too) when set, else the one this
# checkout's remote names (`gh repo view`). With no remote, set GH_REPO; with neither, gh steps stop and say so.
# Keychain items: service "mobile-release/<repo>/<NAME>", account "<repo>", where <repo> is that repo, or
# $MR_REPO. Env: MR_KEYCHAIN (a keychain file instead of the login keychain, for tests).

set -euo pipefail
cmd="${1:?usage: secret.sh gen|file|plain|env|has ...}"; shift
TARGET="${GH_REPO:-$(gh repo view --json nameWithOwner --jq .nameWithOwner 2> /dev/null || true)}"
REPO="${MR_REPO:-$TARGET}"
NO_REPO="no GitHub repo to use: this checkout has no GitHub remote gh can read. Add the origin remote, or run with GH_REPO=<owner>/<name>"
[ -n "$REPO" ] || { echo "$NO_REPO" >&2; exit 2; }
KC=(); [ -n "${MR_KEYCHAIN:-}" ] && KC=("$MR_KEYCHAIN")
valid() { [[ "$1" =~ ^[A-Z][A-Z0-9_]*$ ]] || { echo "bad secret name: $1" >&2; exit 2; }; }
svc() { echo "mobile-release/$REPO/$1"; }
kc_get() { security find-generic-password -a "$REPO" -s "$(svc "$1")" -w ${KC[@]+"${KC[@]}"} 2>/dev/null; }
kc_put() {   # kc_put NAME, value on stdin
  # ponytail: `security` takes the value only as an argument (or from a tty), so it is briefly visible to
  # this user's own `ps`; it never reaches a terminal, log or transcript. A Keychain API binding would avoid it.
  local v; v="$(cat)"
  security add-generic-password -U -a "$REPO" -s "$(svc "$1")" -l "$(svc "$1")" -w "$v" ${KC[@]+"${KC[@]}"} > /dev/null
}
gh_put() {   # value on stdin, so it is never an argument
  [ -n "$TARGET" ] || { echo "$NO_REPO" >&2; exit 2; }
  gh secret set "$1" > /dev/null
}
gh_has() { [ -n "$TARGET" ] || return 1; local names; names="$(gh secret list --json name --jq '.[].name' 2>/dev/null)" || return 1; grep -qx "$1" <<< "$names"; }

case "$cmd" in
  gen)
    name="${1:?NAME}"; valid "$name"; shift
    local_only=0; aliases=(); for a in "$@"; do [ "$a" = --local ] && local_only=1 || aliases+=("$a"); done
    set -- ${aliases[@]+"${aliases[@]}"}
    if ! kc_get "$name" > /dev/null; then
      pw="$(openssl rand -hex 16)"; printf '%s' "$pw" | kc_put "$name"; pw=""
      echo "generated $name (kept in Keychain: $(svc "$name"))"
    else echo "reused $name from Keychain ($(svc "$name"))"; fi
    for target in "$@"; do valid "$target"; done
    for target in "$@"; do kc_get "$name" | kc_put "$target"; done   # aliases readable by `env` too
    [ $local_only = 1 ] && { echo "not sent to GitHub yet (--local)"; exit 0; }
    for target in "$name" "$@"; do kc_get "$name" | gh_put "$target"; echo "github secret $target set"; done
    ;;
  push)
    name="${1:?NAME}"; valid "$name"; shift
    kc_get "$name" > /dev/null || { echo "$name is not in Keychain ($(svc "$name"))" >&2; exit 3; }
    for target in "$name" "$@"; do valid "$target"; kc_get "$name" | gh_put "$target"; echo "github secret $target set"; done
    ;;
  ask)
    name="${1:?NAME}"; valid "$name"
    # An agent's shell can see /dev/tty but not open it; opening is the real test.
    { : < /dev/tty; } 2> /dev/null || { echo "ask needs a terminal: run it yourself in Terminal, not through an agent" >&2; exit 2; }
    read -rs -p "$name (hidden): " v < /dev/tty; echo
    [ -n "$v" ] || { echo "empty value, nothing stored" >&2; exit 2; }
    printf '%s' "$v" | kc_put "$name"; printf '%s' "$v" | gh_put "$name"; v=""
    echo "kept $name in Keychain and set the GitHub secret"
    ;;
  file)
    path="${1:?PATH}"; name="${2:?NAME}"; valid "$name"; shift 2
    [ -s "$path" ] || { echo "no such file or empty: $path" >&2; exit 2; }
    base64 < "$path" | tr -d '\n' | gh_put "$name"; echo "github secret $name set from $(basename "$path")"
    for opt in "$@"; do case "$opt" in
      --keychain) base64 < "$path" | tr -d '\n' | kc_put "$name"; echo "kept $name in Keychain ($(svc "$name"))" ;;
      --delete) rm -f "$path"; echo "deleted $path" ;;
      *) echo "unknown option: $opt" >&2; exit 2 ;;
    esac; done
    ;;
  plain)
    name="${1:?NAME}"; value="${2:?VALUE}"; valid "$name"
    printf '%s' "$value" | gh_put "$name"; echo "github secret $name set"
    [ "${3:-}" = --keychain ] && { printf '%s' "$value" | kc_put "$name"; echo "kept $name in Keychain"; }
    ;;
  env)
    names=(); while [ $# -gt 0 ] && [ "$1" != -- ]; do valid "$1"; names+=("$1"); shift; done
    [ "${1:-}" = -- ] || { echo "usage: secret.sh env NAME... -- CMD" >&2; exit 2; }; shift
    for n in "${names[@]}"; do
      v="$(kc_get "$n")" || { echo "$n is not in Keychain ($(svc "$n"))" >&2; exit 3; }
      export "$n=$v"
    done
    exec "$@"
    ;;
  has)
    for n in "$@"; do valid "$n"
      k=no; kc_get "$n" > /dev/null && k=yes
      g=no; gh_has "$n" && g=yes
      echo "$n keychain=$k github=$g"
    done
    ;;
  *) echo "unknown command: $cmd" >&2; exit 2 ;;
esac
