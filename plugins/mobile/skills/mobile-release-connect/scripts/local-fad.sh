#!/usr/bin/env bash
#
# Writes <slug>-fad into ~/.local/bin: a command that builds and uploads to Firebase App Distribution from this
# Mac right away, instead of waiting for the nightly. It reads every secret from the Keychain items secret.sh
# keeps (mobile-release/<repo>/*) at run time, so the file itself holds no secret. Re-running rewrites it.
#
# Usage: local-fad.sh <ROOT> [--force]
#   --force   replace a file of that name this script did not write; the old one is kept as <name>.bak.<time>
#   a WARN when ROOT is a linked git worktree (its path is baked in) or the directory is not on PATH.
# Env: MR_BIN_DIR (default ~/.local/bin), plus secret.sh's MR_REPO / MR_KEYCHAIN and MR_KEYS_DIR.

set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:?usage: local-fad.sh <ROOT> [--force]}" && pwd)"
force="${2:-}"
. "$HERE/../../mobile-release/scripts/layout.sh"
mr_layout || exit 2
# The origin URL is the fallback: gh logged in as another account cannot see a private repo, but the name is local.
repo="${MR_REPO:-${GH_REPO:-$(cd "$ROOT" && gh repo view --json nameWithOwner --jq .nameWithOwner 2> /dev/null || true)}}"
[ -n "$repo" ] || repo="$(git -C "$ROOT" remote get-url origin 2> /dev/null | sed -nE 's#^(https://|git@|ssh://git@)github\.com[:/]([^/]+/[^/]+)$#\2#p' | sed 's/\.git$//')"
[ -n "$repo" ] || { echo "no GitHub repo: the Keychain items are named after it. Add the origin remote, or run with GH_REPO=<owner>/<name>" >&2; exit 2; }
[ -n "$(cfg android_dir)" ] && A=1 || A=0
[ -n "$(cfg ios_dir)" ] && I=1 || I=0
grep -q 'CHANNELS = %w\[dev staging\]' "$F" && chans="dev|staging" || chans="dev"
slug="$(grep -oE 'android-keys/[A-Za-z0-9_-]+-upload\.jks' "$MOBILE/RELEASE.md" 2> /dev/null | head -1 | sed -E 's/android-keys\/(.*)-upload\.jks/\1/' || true)"
slug="${slug:-${repo##*/}}"
keys='$HOME/.android-keys'; [ -n "${MR_KEYS_DIR:-}" ] && keys="$MR_KEYS_DIR"   # $HOME stays literal: expanded when the command runs
bin="${MR_BIN_DIR:-$HOME/.local/bin}"; out="$bin/$slug-fad"

usage=""; cmds=""; pats=""; need="FIREBASE_SERVICE_ACCOUNT_JSON_BASE64"   # the uploads; ASC_* only for sync-devices
if [ $A = 1 ]; then
  usage+="#   $slug-fad android $chans        APK 빌드 후 업로드"$'\n'; cmds+="android|"
  need+=" ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_PASSWORD"; for c in ${chans//|/ }; do pats+="android:$c|"; done
fi
if [ $I = 1 ]; then
  ios_chans="$chans"; [ "$chans" = dev ] || ios_chans="$chans|dev,staging"   # Android builds one channel per run
  usage+="#   $slug-fad ios $ios_chans   ad hoc IPA 빌드 후 업로드"$'\n'
  usage+="#   $slug-fad sync-devices               Firebase 에 등록된 iPhone UDID 를 Apple 과 ad hoc 프로파일에 반영"$'\n'
  for c in ${ios_chans//|/ }; do pats+="ios:$c|"; done
  cmds+="ios|sync-devices|"; need+=" MATCH_PASSWORD ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64"
fi
{ MR_REPO="$repo" bash "$HERE/secret.sh" has $need 2> /dev/null || true; } | while read -r n k _; do
  case "$n" in ASC_*) use="sync-devices" ;; ANDROID_*) use="android" ;; MATCH_*) use="ios and sync-devices" ;; *) use="every upload (not --dry)" ;; esac
  [ "$k" = keychain=yes ] || echo "TODO  Keychain $n: missing on this Mac; $slug-fad $use reads it"
done

verb=wrote; bak="$out.bak.$(date +%Y%m%d%H%M%S)"
if [ -e "$out" ]; then
  if grep -q 'written by mobile:mobile-release-connect' "$out"; then verb=updated
  elif [ "$force" = --force ]; then cp -p "$out" "$bak"; verb=replaced
  else echo "$out exists and was not written by this script; re-run with --force to replace it (the old file is kept as $out.bak.<time>)" >&2; exit 3; fi
fi

repo_env="$(tr '[:lower:]' '[:upper:]' <<< "$slug" | tr -c 'A-Z0-9\n' '_')_REPO"; [[ "$repo_env" =~ ^[0-9] ]] && repo_env="_$repo_env"
mkdir -p "$bin"
FAD_SLUG="$slug" FAD_GH_REPO="$repo" FAD_ROOT="$ROOT" FAD_MOBILE_REL="$REL" FAD_KEYSTORE="$keys/$slug-upload.jks" \
FAD_REPO_ENV="$repo_env" FAD_USAGE="${usage%$'\n'}" FAD_COMMANDS="${cmds%|}" FAD_CHANNELS="$pats" \
  perl -pe 's/\{\{(\w+)\}\}/$ENV{"FAD_$1"}/ge' "$HERE/../assets/fad.sh" > "$out.tmp"
chmod 700 "$out.tmp"; mv "$out.tmp" "$out"
if [ $verb = replaced ]; then echo "replaced $out (old file: $bak)"; else echo "$verb $out"; fi
[ "$(git -C "$ROOT" rev-parse --git-dir 2> /dev/null)" = "$(git -C "$ROOT" rev-parse --git-common-dir 2> /dev/null)" ] \
  || echo "WARN  $ROOT is a linked worktree; $slug-fad breaks when it is removed. Re-run on the main checkout"
case ":$PATH:" in *":$bin:"*) ;; *) echo "WARN  $bin is not on PATH: add it to the shell profile, or run $out by its path" ;; esac
