#!/usr/bin/env bash
#
# Phase 0 facts: where the Mac app is and what it already has. Read-only: no build, no write, no network.
# The model still reads the files it names before deciding anything.
#
# Usage: detect.sh <ROOT>
# Output: "key: value" lines, then "stop:" lines (a layout this skill does not handle) and "note:" lines.
#         Paths are relative to ROOT. bash 3.2 compatible (macOS /bin/bash).

set -uo pipefail
ROOT="$(cd "${1:?usage: detect.sh <ROOT>}" && pwd)"
cd "$ROOT"
found() {   # found <find tests...>: paths relative to ROOT, generated and vendored trees pruned
  find . -maxdepth 5 \( -name node_modules -o -name build -o -name .gradle -o -name Pods -o -name vendor -o -name DerivedData \
    -o -name .git -o -name .build -o -name .macos-release -o -name .mobile-release -o -name '*.xcodeproj' -o -name '*.xcworkspace' \) \
    -prune -o "$@" -print 2>/dev/null | sed 's|^\./||' | sort
}
n=0; dirs=""
for y in $(found -name project.yml); do
  grep -qE '^ +platform: macOS *$' "$y" || continue
  grep -qE '^ +type: application' "$y" || continue
  d="$(dirname "$y")"; n=$((n + 1)); dirs="$dirs $d"
  echo "macos root: $d (XcodeGen $y, name: $(sed -nE 's/^name: *([^ #]+).*/\1/p' "$y"))"
  grep -qE '^ +platform: .*iOS' "$y" && echo "stop: $y also has an iOS target; this skill handles Mac-only specs"
  echo "  application targets: $(grep -B3 -E '^ +type: application' "$y" | sed -nE 's/^  ([A-Za-z0-9_-]+):$/\1/p' | tr '\n' ' ')"
  echo "  bundle ids: $(sed -nE 's/^ +PRODUCT_BUNDLE_IDENTIFIER: *"?([^" ]+)"?.*/\1/p' "$y" | tr '\n' ' ')"
  cs="$(sed -n '/^configs:/,/^[a-z]/p' "$y" | sed -nE 's/^  ([A-Za-z0-9_ -]+):.*/\1/p' | tr '\n' ' ')"
  echo "  configs: ${cs:-Debug Release, the XcodeGen default with no configs: section}"
  echo "  configFiles: $(sed -nE 's/^ +(Debug|Release|DeveloperID): (Config\/[^ ]+\.xcconfig).*/\1=\2/p' "$y" | tr '\n' ' ')"
  echo "  entitlements: $(sed -nE 's/^ +CODE_SIGN_ENTITLEMENTS: *(.*)$/\1/p' "$y" | head -1)"
  for k in MARKETING_VERSION CURRENT_PROJECT_VERSION INFOPLIST_KEY_LSApplicationCategoryType INFOPLIST_KEY_ITSAppUsesNonExemptEncryption; do
    echo "  $k: $(sed -nE "s/^ +$k: *(.*)$/\1/p" "$y" | head -1)"
  done
  for x in "$d"/Config/*.xcconfig; do
    [ -f "$x" ] || continue
    echo "  ${x#./}: $(grep -E '^(CODE_SIGN_STYLE|CODE_SIGN_IDENTITY|PROVISIONING_PROFILE_SPECIFIER|ENABLE_HARDENED_RUNTIME|#include)' "$x" | tr '\n' ';')"
  done
  for pl in "$d"/Config/*.plist; do
    keys="$(plutil -p "$pl" 2>/dev/null | sed -nE 's/^ *"([^"]+)" => "\$\(([A-Za-z0-9_]+)\)".*/\1=$(\2)/p' | grep -E 'URL|HOST|ENDPOINT|SERVER' | tr '\n' ' ')"
    [ -n "$keys" ] && echo "  host-like Info.plist keys in ${pl#./}: $keys"
  done
  # An earlier run, or a fastlane setup this skill must not overwrite.
  if [ -f "$d/fastlane/Fastfile" ]; then
    if grep -q 'written by mobile:macos-release' "$d/fastlane/Fastfile"; then echo "earlier run: $d (fastlane/Fastfile from macos-release)"
    else echo "stop: $d/fastlane/Fastfile is a fastlane setup this skill did not write; its lanes and Gemfile would collide"; fi
  fi
done
[ $n -gt 1 ] && echo "note: $n Mac app specs ($dirs ); ask which one ships"

# Mac apps this skill does not handle: a hand-kept project (no project.yml beside it).
for p in $(find . -maxdepth 4 \( -name node_modules -o -name Pods -o -name .git -o -name build -o -name DerivedData \) -prune -o -name '*.xcodeproj' -type d -print 2>/dev/null | sed 's|^\./||'); do
  [ -f "$(dirname "$p")/project.yml" ] && continue
  grep -q 'SDKROOT = macosx' "$p/project.pbxproj" 2>/dev/null && echo "stop: $p is a hand-kept macOS project; this skill handles the XcodeGen layout macos-bootstrap makes"
done
w=.github/workflows/macos-release.yml
[ -f "$w" ] && ! grep -q 'mobile:macos-release' "$w" && echo "stop: $w exists and is not from macos-release"
for f in $(found -path '*/fastlane/Fastfile'); do
  grep -q 'written by mobile:mobile-release' "$f" && echo "note: $f is mobile-release's (iOS/Android); its match repo and App Store Connect key can be shared"
done
top="$(git rev-parse --show-toplevel 2>/dev/null)"
[ -n "$top" ] && [ "$(cd "$top" && pwd -P)" != "$(pwd -P)" ] && echo "note: $ROOT is not the git root ($top); the workflow must live in the git root's .github/"
[ $n -eq 0 ] && echo "stop: no XcodeGen spec with a macOS application target within 5 levels of $ROOT"
case "$(xcode-select -p 2>/dev/null)" in *CommandLineTools*) [ -d /Applications/Xcode.app ] || echo "note: no Xcode; verify.sh skips the build-setting and build checks" ;; esac
exit 0
