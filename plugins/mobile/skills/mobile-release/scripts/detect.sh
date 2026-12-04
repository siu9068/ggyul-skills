#!/usr/bin/env bash
#
# Phase 0 facts: where the native apps are and what they already have. Read-only: no build, no write, no
# network. It finds the files; the model still reads the build files it names before deciding anything.
#
# Usage: detect.sh <ROOT>
# Output: "key: value" lines per app, then "stop:" lines (a layout this skill does not handle) and "note:"
#         lines (worth a look before the plan). Paths are relative to ROOT. Needs Xcode for the iOS part.
# bash 3.2 compatible (macOS /bin/bash).

set -uo pipefail
ROOT="$(cd "${1:?usage: detect.sh <ROOT>}" && pwd)"
cd "$ROOT"
case "$(xcode-select -p 2>/dev/null)" in *CommandLineTools*) export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}" ;; esac
found() {   # found <maxdepth> <find tests...>: paths relative to ROOT, generated and vendored trees pruned
  local depth="$1"; shift
  find . -maxdepth "$depth" \( -name node_modules -o -name build -o -name .gradle -o -name Pods -o -name vendor \
    -o -name DerivedData -o -name .git -o -name .build -o -name .mobile-release -o -name '*.xcodeproj' -o -name '*.xcworkspace' \) \
    -prune -o "$@" -print 2>/dev/null | sed 's|^\./||' | sort
}
URLISH='URL|HOST|ENDPOINT|SERVER|BACKEND|DOMAIN'
roots=""

# ---- cross-platform apps this skill does not build
for f in $(found 3 -name pubspec.yaml); do grep -q '^flutter:' "$f" && echo "stop: $f is a Flutter app (out of scope)"; done
for f in $(found 3 -name package.json); do grep -qE '"(react-native|expo|@capacitor/core|cordova-android)"' "$f" && echo "stop: $f is a React Native, Expo, Capacitor or Cordova app (out of scope)"; done

# ---- Android: Gradle roots and their application modules
for s in $(found 4 \( -name settings.gradle -o -name settings.gradle.kts \)); do
  d="$(dirname "$s")"; roots="$roots $d"
  gw="$(sed -nE 's/^distributionUrl=.*gradle-([0-9.]+)-(bin|all)\.zip.*/\1/p' "$d/gradle/wrapper/gradle-wrapper.properties" 2>/dev/null)"
  echo "android root: $d ($(basename "$s"), Gradle ${gw:-unknown})"
  [ -x "$d/gradlew" ] || echo "note: $d has no executable gradlew; the lanes and CI run ./gradlew"
  n=0
  for b in $(cd "$d" && found 3 \( -name build.gradle -o -name build.gradle.kts \)); do
    grep -iE 'com\.android\.application|android[.-]?application' "$d/$b" | grep -qvE 'apply +false' || continue
    m="$(dirname "$b")"; n=$((n + 1)); bf="$d/$b"
    case "$b" in *.kts) dsl=kotlin ;; *) dsl=groovy ;; esac
    echo "  app module: $m ($b, $dsl)"
    echo "    applicationId: $(sed -nE "s/.*applicationId[ =(]+[\"']([^\"']+)[\"'].*/\1/p" "$bf" | head -1)"
    echo "    productFlavors: $(grep -qE 'productFlavors' "$bf" && echo yes || echo no)"
    echo "    signingConfigs: $(grep -qE 'signingConfigs' "$bf" && echo yes || echo no)"
    echo "    versionCode: $(grep -E '^[[:space:]]*versionCode' "$bf" | head -1 | sed -E 's/^[[:space:]]+//')"
    fields="$(grep -oE "buildConfigField[ (]+[\"']String[\"'], *[\"'][A-Z0-9_]+[\"']" "$bf" | sed -E "s/.*[\"']([A-Z0-9_]+)[\"']$/\1/" | grep -E "$URLISH" | sort -u | tr '\n' ' ')"
    echo "    host-like buildConfigFields: ${fields:-none}"
    sx="$d/$m/src/main/res/values/strings.xml"
    echo "    app_name: $(sed -nE 's/.*<string name="app_name"[^>]*>([^<]*)<.*/\1/p' "$sx" 2>/dev/null | head -1)"
  done
  [ $n -eq 0 ] && echo "note: $d has no application module (com.android.application); a library-only build is not an app"
  [ $n -gt 1 ] && echo "note: $d has $n application modules; ask which one ships"
done

# ---- iOS: XcodeGen specs and hand-kept Xcode projects
mac_spec() { grep -qE '^ +platform: macOS *$' "$1" && ! grep -qE '^ +platform: .*iOS' "$1"; }   # mobile:macos-release's, not iOS
for y in $(found 4 -name project.yml); do
  grep -q '^targets:' "$y" || continue
  if mac_spec "$y"; then echo "note: $y is a macOS app (mobile:macos-release), not an iOS root"; continue; fi
  d="$(dirname "$y")"; roots="$roots $d"
  echo "ios root: $d (XcodeGen $y, name: $(sed -nE 's/^name: *([^ #]+).*/\1/p' "$y"))"
  echo "  application targets: $(grep -B3 -E '^ +type: application' "$y" | sed -nE 's/^  ([A-Za-z0-9_-]+):$/\1/p' | tr '\n' ' ')"
  cs="$(sed -n '/^configs:/,/^[a-z]/p' "$y" | sed -nE 's/^  ([A-Za-z0-9_ -]+):.*/\1/p' | tr '\n' ' ')"
  echo "  configs: ${cs:-Debug Release, the XcodeGen default with no configs: section}"
  [ -f "$d/Podfile" ] && echo "  Podfile: $d/Podfile"
  # The project is generated (gitignored), so -showBuildSettings is not available yet: read the plists.
  for pl in $(find "$d" \( -name build -o -name .build -o -name DerivedData -o -name Pods -o -name '*.xcodeproj' \) -prune -o -name '*.plist' -print 2>/dev/null); do
    keys="$(plutil -p "$pl" 2>/dev/null | sed -nE 's/^ *"([^"]+)" => "\$\(([A-Za-z0-9_]+)\)".*/\1=$(\2)/p' | grep -E "$URLISH" | tr '\n' ' ')"
    [ -n "$keys" ] && echo "  host-like Info.plist keys in ${pl#./}: $keys"
  done
done
for p in $(find . -maxdepth 4 \( -name node_modules -o -name Pods -o -name build -o -name .git -o -name DerivedData \) -prune -o -name '*.xcodeproj' -type d -print 2>/dev/null | sed 's|^\./||' | sort); do
  d="$(dirname "$p")"
  if [ -f "$d/project.yml" ]; then mac_spec "$d/project.yml" || echo "  generated: $p (from $d/project.yml; not tracked as the source)"; continue; fi
  roots="$roots $d"
  echo "ios root: $d (Xcode project $p)"
  ws="$(ls -d "$d"/*.xcworkspace 2>/dev/null | head -1 | sed 's|^\./||')"
  [ -n "$ws" ] && echo "  workspace: $ws"
  pf="$d/Podfile"; [ -f "$pf" ] && echo "  Podfile: ${pf#./} ($(git ls-files "$d/Pods" 2>/dev/null | grep -q . && echo 'Pods/ tracked' || echo 'Pods/ not tracked'))"
  # Application targets from the project file itself: no xcodebuild call needed for this part.
  targets() {   # targets <productType regex>: native targets of that type, from the project file itself
    awk -v want="$1" '/Begin PBXNativeTarget section/{s=1} /End PBXNativeTarget section/{s=0}
      s && /^\t\t[0-9A-F]+ \/\* .* \*\/ = \{/{n=""} s && /^\t\t\tname = /{n=$0; sub(/^\t\t\tname = /,"",n); sub(/;$/,"",n); gsub(/"/,"",n)}
      s && /productType = / && $0 ~ want {print n}' "$p/project.pbxproj" | tr '\n' ' '
  }
  apps="$(targets '"com.apple.product-type.application"')"
  echo "  application targets: ${apps:-none}"
  exts="$(targets 'extension"')"
  [ -n "$exts" ] && echo "  app extensions: $exts" && echo "note: $p has app extensions ($exts); each needs its own provisioning profile, which this skill does not set up"
  list="$(xcodebuild -list -project "$p" 2>/dev/null)"
  echo "  configurations: $(sed -n '/Build Configurations:/,/^$/p' <<< "$list" | sed '1d;/^$/d;s/^ *//' | tr '\n' ' ')"
  echo "  shared schemes: $(ls "$p/xcshareddata/xcschemes" 2>/dev/null | sed 's/\.xcscheme$//' | tr '\n' ' ')"
  for t in $apps; do
    for c in $(sed -n '/Build Configurations:/,/^$/p' <<< "$list" | sed '1d;/^$/d;s/^ *//'); do
      bs="$(xcodebuild -project "$p" -target "$t" -configuration "$c" -showBuildSettings 2>/dev/null)"
      get() { sed -nE "s/^ +$1 = (.*)$/\1/p" <<< "$bs" | head -1; }
      echo "  $t $c: id=$(get PRODUCT_BUNDLE_IDENTIFIER) signing=$(get CODE_SIGN_STYLE) profile=$(get PROVISIONING_PROFILE_SPECIFIER) plist=$(get INFOPLIST_FILE) optimization=$(get SWIFT_OPTIMIZATION_LEVEL)"
      pl="$(get INFOPLIST_FILE)"
      if [ -n "$pl" ] && [ -f "$d/$pl" ]; then
        keys="$(plutil -p "$d/$pl" 2>/dev/null | sed -nE 's/^ *"([^"]+)" => "\$\(([A-Za-z0-9_]+)\)".*/\1=$(\2)/p' | grep -E "$URLISH" | tr '\n' ' ')"
        [ -n "$keys" ] && echo "    host-like Info.plist keys: $keys"
      fi
    done
  done
done

# ---- an earlier run, and setups this skill must not overwrite
mac_fl=""
for f in $(find . -maxdepth 5 \( -name node_modules -o -name Pods -o -name vendor -o -name .git \) -prune -o -path '*/fastlane/Fastfile' -print 2>/dev/null | sed 's|^\./||'); do
  if grep -q 'written by mobile:mobile-release' "$f"; then echo "earlier run: $(dirname "$(dirname "$f")") (fastlane/Fastfile from mobile-release)"
  elif grep -q 'written by mobile:macos-release' "$f"; then mac_fl="$mac_fl $(dirname "$(dirname "$f")")"; echo "note: $f is macos-release's (Mac app); left alone"
  else echo "stop: $f is an existing fastlane setup this skill did not write; its lanes and Gemfile would collide"; fi
done
for w in .github/workflows/mobile-nightly.yml .github/workflows/mobile-release.yml; do
  [ -f "$w" ] && ! grep -q 'mobile:mobile-release' "$w" && echo "stop: $w exists and is not from mobile-release"
done
top="$(git rev-parse --show-toplevel 2>/dev/null)"
[ -n "$top" ] && [ "$(cd "$top" && pwd -P)" != "$(pwd -P)" ] && echo "note: $ROOT is not the git root ($top); workflows must live in the git root's .github/"

# ---- where fastlane goes: the nearest directory holding every app root
set -- $roots
if [ $# -gt 0 ]; then
  common="$1"; shift
  for r in "$@"; do
    while [ "$common" != . ] && [ "$r" != "$common" ] && [[ "$r/" != "$common/"* ]]; do common="$(dirname "$common")"; done
  done
  echo "mobile dir (suggested): $common"
  for m in $mac_fl; do [ "$m" = "$common" ] && echo "stop: $m already holds macos-release's fastlane/; the mobile dir must be another directory"; done
else
  echo "stop: no Android app (settings.gradle[.kts] with an application module) or iOS app (Xcode project or XcodeGen spec) within 4 levels of $ROOT"
fi
