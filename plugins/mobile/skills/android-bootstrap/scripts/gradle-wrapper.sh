#!/usr/bin/env bash
# Generate a checksum-verified Gradle wrapper in ANDROID_ROOT without a preinstalled `gradle`.
# Usage: gradle-wrapper.sh <android-root> [gradle-version]
# Idempotent: if the wrapper already exists it writes nothing, but it still fetches the published
# checksums (so it needs network) and exits 1 if the existing jar, or the distribution checksum the
# wrapper pins, does not match them. The last line says exactly what was verified.
set -euo pipefail
root=$1
ver=${2:-9.8.2}
base=https://services.gradle.org/distributions

sha256() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

jar_sha=$(curl -fsSL "$base/gradle-$ver-wrapper.jar.sha256")
dist_sha=$(curl -fsSL "$base/gradle-$ver-bin.zip.sha256")
props="$root/gradle/wrapper/gradle-wrapper.properties"

# A resumed run still proves what it reports on: the jar, and the checksum the wrapper will enforce.
if [ -x "$root/gradlew" ] && [ -f "$props" ]; then
  [ "$(sha256 "$root/gradle/wrapper/gradle-wrapper.jar")" = "$jar_sha" ] \
    || { echo "existing gradle-wrapper.jar does not match the published $ver checksum" >&2; exit 1; }
  grep -qx "distributionSha256Sum=$dist_sha" "$props" \
    || { echo "$props does not pin the published $ver distribution checksum" >&2; exit 1; }
  echo "wrapper already present in $root (jar checksum and pinned distribution checksum verified), skipped"
  exit 0
fi

# Reuse a distribution an earlier wrapper already unpacked, otherwise download and verify one.
gradle_bin=$(ls -d "${GRADLE_USER_HOME:-$HOME/.gradle}"/wrapper/dists/gradle-"$ver"-bin/*/gradle-"$ver"/bin/gradle 2>/dev/null | head -1 || true)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [ -z "$gradle_bin" ]; then
  curl -fsSL -o "$tmp/gradle.zip" "$base/gradle-$ver-bin.zip"
  [ "$(sha256 "$tmp/gradle.zip")" = "$dist_sha" ] || { echo "distribution checksum mismatch" >&2; exit 1; }
  unzip -q "$tmp/gradle.zip" -d "$tmp"
  gradle_bin="$tmp/gradle-$ver/bin/gradle"
  dist_note="distribution downloaded and checksum verified"
else
  # The wrapper deleted its zip after unpacking, so this copy cannot be re-hashed.
  dist_note="distribution reused from ${gradle_bin%/bin/gradle}, not re-hashed"
fi

# Gradle 9 refuses to run the wrapper task in a directory with no settings file.
mkdir -p "$root"
[ -e "$root/settings.gradle.kts" ] || touch "$root/settings.gradle.kts"
(cd "$root" && "$gradle_bin" wrapper --gradle-version "$ver" --distribution-type bin \
  --gradle-distribution-sha256-sum "$dist_sha" --no-daemon -q)

[ "$(sha256 "$root/gradle/wrapper/gradle-wrapper.jar")" = "$jar_sha" ] || { echo "wrapper jar checksum mismatch" >&2; exit 1; }
grep -qx "distributionSha256Sum=$dist_sha" "$props" || { echo "wrapper did not pin the distribution checksum" >&2; exit 1; }
echo "gradle $ver wrapper written to $root ($dist_note; jar checksum verified; published distribution checksum pinned)"
