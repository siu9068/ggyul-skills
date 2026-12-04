#!/usr/bin/env bash
#
# Creates the Android upload keystore with a generated password and puts it in GitHub secrets, without the
# password ever being shown: the password lives in the login Keychain (secret.sh), the keystore file in
# ~/.android-keys/, outside the repo. Re-running reuses both.
#
# Usage: android-keystore.sh <ROOT> [<owner name for the certificate>]
#   The file name comes from the keytool line mobile-release wrote into RELEASE.md, beside fastlane/.
# Env: MR_KEYS_DIR (default ~/.android-keys), plus secret.sh's MR_REPO / MR_KEYCHAIN. Needs a JDK keytool.

set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:?usage: android-keystore.sh <ROOT> [owner]}" && pwd)"
owner="${2:-$(basename "$ROOT")}"   # the certificate's CN: the team or app name; it is not shown to users
[[ "$owner" =~ ^[^,=+\"\\\<\>\#\;]+$ ]] || { echo "owner name must not contain , = + \" \\ < > # ;" >&2; exit 2; }
. "$HERE/../../mobile-release/scripts/layout.sh"
mr_layout || exit 2   # MOBILE: the directory holding fastlane/ and RELEASE.md
slug="$(grep -oE 'android-keys/[A-Za-z0-9_-]+-upload\.jks' "$MOBILE/RELEASE.md" | head -1 | sed -E 's/android-keys\/(.*)-upload\.jks/\1/' || true)"   # no match: the message below, not a silent pipefail exit
[ -n "$slug" ] || { echo "no keystore name in $REL/RELEASE.md: run mobile:mobile-release first" >&2; exit 2; }
dir="${MR_KEYS_DIR:-$HOME/.android-keys}"; jks="$dir/$slug-upload.jks"
S="$HERE/secret.sh"
KT="${JAVA_HOME:+$JAVA_HOME/bin/}keytool"
LOG="$MOBILE/.mobile-release/connect/keytool.log"; mkdir -p "$(dirname "$LOG")"

if [ -s "$jks" ]; then
  # Reuse only if the Keychain password opens it; a keystore with a lost password cannot sign anything.
  bash "$S" env ANDROID_KEYSTORE_PASSWORD -- "$KT" -list -keystore "$jks" -storepass:env ANDROID_KEYSTORE_PASSWORD > /dev/null 2>&1 \
    || { echo "$jks exists but the Keychain password does not open it; stop and ask the user which password it has" >&2; exit 3; }
  echo "reused $jks"
else
  # Keychain first, GitHub only once the keystore exists: a failed keytool must not leave password secrets behind.
  bash "$S" gen ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_PASSWORD --local   # PKCS12: key password = store password
  mkdir -p "$dir"; chmod 700 "$dir"
  if ! bash "$S" env ANDROID_KEYSTORE_PASSWORD -- "$KT" -genkeypair -keystore "$jks" -alias upload -keyalg RSA \
       -keysize 2048 -validity 10000 -storepass:env ANDROID_KEYSTORE_PASSWORD -keypass:env ANDROID_KEYSTORE_PASSWORD \
       -dname "CN=$owner" -noprompt > "$LOG" 2>&1; then
    rm -f "$jks"; echo "keytool failed, nothing sent to GitHub: $(tail -1 "$LOG")" >&2; exit 4
  fi
  chmod 600 "$jks"
  echo "created $jks (RSA 2048, valid 10000 days, alias upload)"
fi
bash "$S" push ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_PASSWORD
bash "$S" file "$jks" ANDROID_KEYSTORE_BASE64
bash "$S" plain ANDROID_KEY_ALIAS upload
echo "back up $jks and the Keychain item for ANDROID_KEYSTORE_PASSWORD: losing either means a Play upload key reset"
