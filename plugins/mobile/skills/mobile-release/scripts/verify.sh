#!/usr/bin/env bash
#
# Independent checks for what mobile-release leaves in a repo. Needs no Apple, Google or Firebase account:
# Android builds are signed with a throwaway key made here and deleted after, the iOS archive is unsigned, and
# fastlane lanes are run up to the point where they would need a credential. The layout and channels come
# from the Fastfile CONFIG (scripts/layout.sh), so render.sh must have run first.
#
# Usage: verify.sh <ROOT> [layout|baseline|android|ios|fastlane|ci|hygiene|all]...   (default: all)
#   baseline records, once and before any app edit, which build checks already pass and what the existing
#   configurations and tracked key files are. android, ios and hygiene then hold only those to account: a
#   check that failed before this skill ran is a SKIP, not a FAIL. `all` does not include baseline.
# Env:   JAVA_HOME (else java_home -v 21, or -v 17 for Gradle < 8.5), ANDROID_HOME (else local.properties
#        sdk.dir, then ~/Library/Android/sdk), DEVELOPER_DIR (set automatically when xcode-select points at the
#        CLT). ruby/bundle are taken from PATH; fastlane runtime checks SKIP below Ruby 3.2 or Bundler 2.4.
# Output: one PASS/FAIL/SKIP line per check. Exit 1 if any FAIL. Logs: <mobile dir>/.mobile-release/verify/.
# bash 3.2 compatible (macOS /bin/bash).

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:?usage: verify.sh <ROOT> [part]...}" && pwd)"; shift
PARTS="${*:-all}"
. "$HERE/layout.sh"
mr_layout || exit 1
LOG="$MOBILE/.mobile-release/verify"; BASE="$LOG/baseline.txt"
mkdir -p "$LOG"
fails=0
pass() { echo "PASS $1${2:+: $2}"; }
fail() { echo "FAIL $1${2:+: $2}"; fails=$((fails + 1)); }
skip() { echo "SKIP $1${2:+: $2}"; }
want() { [[ " $PARTS " == *" $1 "* ]] || { [[ " $PARTS " == *" all "* ]] && [ "$1" != baseline ]; }; }
run() { local name="$1"; shift; "$@" > "$LOG/$name.log" 2>&1; }   # exit code of the command, output in a log
cap() { printf '%s%s' "$(printf %s "${1:0:1}" | tr '[:lower:]' '[:upper:]')" "${1:1}"; }
before() { grep -E "^$1 " "$BASE" 2>/dev/null | head -1 | cut -d' ' -f2-; }   # before <key>: the baseline value
# The nightly Firebase channels: dev, plus staging when CONFIG has its lines (render.sh STAGING=yes).
NIGHTLY=dev; [ -n "$(cfg android_staging_variant)$(cfg ios_staging_config)" ] && NIGHTLY="dev staging"
LAST="${NIGHTLY##* }"   # the channel the single-variant checks build: staging when there is one, else dev
CHANNELS="$NIGHTLY prod"; NCH="$(echo $CHANNELS | wc -w | tr -d ' ')"

HAS_A=0; [ -n "$(cfg android_dir)" ] && HAS_A=1
HAS_I=0; [ -n "$(cfg ios_dir)" ] && HAS_I=1

if [ $HAS_A = 1 ]; then
  A="$MOBILE/$(cfg android_dir)"; AM="$(cfg android_module)"; MD="$A/$AM"
  GP=":$(echo "$AM" | tr / :)"; [ "$AM" = . ] && GP=""
  variant() { cfg "android_$1_variant"; }
  aid() { [ "$1" = prod ] && cfg android_id || cfg "android_$1_id"; }
  FIELD="$(cfg android_api_field)"
  gw="$(sed -nE 's/^distributionUrl=.*gradle-([0-9]+)\.([0-9]+).*/\1 \2/p' "$A/gradle/wrapper/gradle-wrapper.properties" 2>/dev/null)"
  if [ -n "$gw" ] && [ "${gw% *}" -lt 8 -o \( "${gw% *}" = 8 -a "${gw#* }" -lt 5 \) ]; then jv=17; else jv=21; fi
  : "${JAVA_HOME:=$(/usr/libexec/java_home -v $jv 2>/dev/null || /usr/libexec/java_home -v 17+ 2>/dev/null || true)}"
  export JAVA_HOME
  if [ -z "${ANDROID_HOME:-}" ]; then
    sdk=$(sed -n 's/^sdk\.dir=//p' "$A/local.properties" 2>/dev/null | tail -1)
    ANDROID_HOME="${sdk:-$HOME/Library/Android/sdk}"
  fi
  export ANDROID_HOME
  BT="$(ls -d "$ANDROID_HOME"/build-tools/* 2>/dev/null | sort -V | tail -1)"
  KS_DIR="$MOBILE/.mobile-release/throwaway-key"
  KS_ENV=(ANDROID_KEYSTORE_PATH="$KS_DIR/throwaway.jks" ANDROID_KEYSTORE_PASSWORD=throwaway ANDROID_KEY_ALIAS=upload ANDROID_KEY_PASSWORD=throwaway)
  make_key() {
    rm -rf "$KS_DIR"; mkdir -p "$KS_DIR"
    "$JAVA_HOME/bin/keytool" -genkeypair -keystore "$KS_DIR/throwaway.jks" -storepass throwaway -keypass throwaway \
      -alias upload -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=mobile-release-throwaway" -noprompt > /dev/null 2>&1
  }
  # The APK of a variant, from the output-metadata.json AGP writes beside it (no file naming assumed).
  apk_of() {
    local m
    for m in $(find "$MD/build/outputs/apk" -name output-metadata.json 2>/dev/null); do
      grep -qE "\"variantName\": \"$1\"" "$m" || continue
      echo "$(dirname "$m")/$(sed -nE 's/.*"outputFile": "([^"]+)".*/\1/p' "$m" | head -1)"; return
    done
  }
  # The generated BuildConfig.java of a variant: build/generated/source/buildConfig/<flavor>/<type>/<package>/.
  buildconfig_of() {
    local f rel acc seg want
    want="$(echo "$1" | tr '[:upper:]' '[:lower:]')"
    for f in $(find "$MD/build/generated/source/buildConfig" -name BuildConfig.java 2>/dev/null); do
      rel="${f#$MD/build/generated/source/buildConfig/}"; acc=""
      for seg in $(echo "$rel" | tr / ' '); do
        acc="$acc$(echo "$seg" | tr '[:upper:]' '[:lower:]')"; [ "$acc" = "$want" ] && { echo "$f"; return; }
      done
    done
  }
  # The checks the project already had, if Gradle knows them: tasks run everywhere they exist, as before.
  contract_tasks() {
    local all; all="$(cd "$A" && ./gradlew -q tasks --all 2>/dev/null | sed -nE 's/^([A-Za-z0-9_:-]+:)?([A-Za-z0-9]+) .*/\2/p; s/^([A-Za-z0-9_:-]+:)?([A-Za-z0-9]+)$/\2/p' | sort -u)"
    for t in assembleDebug testDebugUnitTest lintDebug spotlessCheck ktlintCheck detekt; do grep -qx "$t" <<< "$all" && printf '%s ' "$t"; done
    # With product flavors testDebugUnitTest and lintDebug do not exist (Gradle calls them ambiguous); the
    # aggregates test and lint stand in.
    grep -qx testDebugUnitTest <<< "$all" || { grep -qx test <<< "$all" && printf 'test '; }
    grep -qx lintDebug <<< "$all" || { grep -qx lint <<< "$all" && printf 'lint '; }
  }
fi

if [ $HAS_I = 1 ]; then
  case "$(xcode-select -p 2>/dev/null)" in *CommandLineTools*) export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}" ;; esac
  I="$MOBILE/$(cfg ios_dir)"; PROJ="$MOBILE/$(cfg ios_project)"; WS="$(cfg ios_workspace)"; SCHEME="$(cfg ios_scheme)"; TARGET="$(cfg ios_target)"
  if [ -n "$WS" ]; then CONTAINER=(-workspace "$MOBILE/$WS"); else CONTAINER=(-project "$PROJ"); fi
  config() { cfg "ios_$1_config"; }
  iid() { [ "$1" = prod ] && cfg ios_id || cfg "ios_$1_id"; }
  KEY="$(cfg ios_api_key)"
  DD="$MOBILE/.mobile-release/derived-data"
  setting() {   # setting <config> <key>
    xcodebuild -project "$PROJ" -target "$TARGET" -configuration "$1" -showBuildSettings 2>/dev/null \
      | sed -nE "s/^ +$2 = (.*)$/\1/p" | head -1
  }
  configs() { xcodebuild -list -project "$PROJ" 2>/dev/null | sed -n '/Build Configurations:/,/^$/p' | sed '1d;/^$/d;s/^ *//'; }
  prepare_ios() {   # the generated project and the Pods, as the lanes make them
    if [ "$(cfg ios_xcodegen)" = yes ]; then
      (cd "$I" && run ios-xcodegen xcodegen generate) && pass "ios xcodegen generate" || { fail "ios xcodegen generate" "see $LOG/ios-xcodegen.log"; return 1; }
    fi
    if [ "$(cfg ios_cocoapods)" = yes ]; then
      if ! (cd "$MOBILE" && bundle exec pod --version > /dev/null 2>&1); then skip "ios pod install" "no CocoaPods in the bundle (bundle install in $REL first)"; return 1; fi
      (cd "$I" && BUNDLE_GEMFILE="$MOBILE/Gemfile" run ios-pods bundle exec pod install) && pass "ios pod install" || { fail "ios pod install" "see $LOG/ios-pods.log"; return 1; }
    fi
  }
fi

# ------------------------------------------------------------------ layout
if want layout; then
  if [ $HAS_A = 1 ]; then
    [ -x "$A/gradlew" ] && { [ -f "$A/settings.gradle" ] || [ -f "$A/settings.gradle.kts" ]; } \
      && pass "layout android root" "$(cfg android_dir)" || fail "layout android root" "no gradlew and settings.gradle[.kts] in $A"
    bf="$(ls "$MD/build.gradle.kts" "$MD/build.gradle" 2>/dev/null | head -1)"
    [ -n "$bf" ] && grep -qiE 'com\.android\.application|android[.-]?application' "$bf" \
      && pass "layout android module" "${bf#$MOBILE/}" || fail "layout android module" "no application build file in $MD"
    ids="$(for c in $CHANNELS; do aid $c; done | tr '\n' ' ')"
    [ "$(echo $ids | tr ' ' '\n' | sort -u | grep -c .)" = "$NCH" ] && pass "layout android ids" "$ids" \
      || fail "layout android ids" "$CHANNELS need $NCH distinct application ids (got: $ids)"
    for c in $CHANNELS; do [ -n "$(variant $c)" ] || fail "layout android $c variant" "empty in CONFIG"; done
  fi
  if [ $HAS_I = 1 ]; then
    if [ "$(cfg ios_xcodegen)" = yes ]; then
      [ -f "$I/project.yml" ] && pass "layout ios project.yml" "${I#$MOBILE/}/project.yml" || fail "layout ios project.yml" "missing in $I"
    else
      [ -f "$PROJ/project.pbxproj" ] && pass "layout ios project" "$(cfg ios_project)" || fail "layout ios project" "no $PROJ/project.pbxproj"
      [ -f "$PROJ/xcshareddata/xcschemes/$SCHEME.xcscheme" ] || ls "$MOBILE/$WS/xcshareddata/xcschemes/$SCHEME.xcscheme" > /dev/null 2>&1 \
        && pass "layout ios shared scheme" "$SCHEME" || fail "layout ios shared scheme" "$SCHEME is not shared (xcshareddata/xcschemes), so CI cannot see it"
      xcodebuild -list -project "$PROJ" 2>/dev/null | sed -n '/Targets:/,/^$/p' | grep -qx "        $TARGET" \
        && pass "layout ios target" "$TARGET" || fail "layout ios target" "$TARGET not in $(cfg ios_project)"
    fi
    if [ -n "$WS" ]; then [ -d "$MOBILE/$WS" ] && pass "layout ios container" "$WS" || fail "layout ios container" "no $MOBILE/$WS"; fi
    ids="$(for c in $CHANNELS; do iid $c; done | tr '\n' ' ')"
    [ "$(echo $ids | tr ' ' '\n' | sort -u | grep -c .)" = "$NCH" ] && pass "layout ios ids" "$ids" \
      || fail "layout ios ids" "$CHANNELS need $NCH distinct bundle ids (got: $ids)"
  fi
fi

# ------------------------------------------------------------------ baseline
if want baseline; then
  if [ -s "$BASE" ]; then
    pass "baseline" "kept from $(sed -n 's/^taken //p' "$BASE"); delete $BASE only to re-take it on an unedited tree"
  else
    tmp="$BASE.tmp"; echo "taken $(date +%Y-%m-%d)" > "$tmp"
    if [ $HAS_A = 1 ]; then
      tasks="$(contract_tasks)"; echo "android-tasks $tasks" >> "$tmp"
      (cd "$A" && run baseline-android ./gradlew $tasks --continue --console=plain)
      for t in $tasks; do grep -qE "Task :([^ ]*:)?$t FAILED" "$LOG/baseline-android.log" && r=fail || r=pass
        grep -q 'FAILURE: Build failed' "$LOG/baseline-android.log" && ! grep -q '> Task ' "$LOG/baseline-android.log" && r=fail
        echo "android-$t $r" >> "$tmp"; done
      echo "PASS baseline android: $(grep '^android-[a-zA-Z]* ' "$tmp" | grep -v android-tasks | sed 's/^android-//' | tr '\n' ' ')"
    fi
    if [ $HAS_I = 1 ]; then
      prepare_ios
      if [ -d "$PROJ" ]; then
        for c in $(configs); do
          echo "ios-config-$c id=$(setting "$c" PRODUCT_BUNDLE_IDENTIFIER) style=$(setting "$c" CODE_SIGN_STYLE) spec=$(setting "$c" PROVISIONING_PROFILE_SPECIFIER)" >> "$tmp"
        done
        if configs | grep -qx Debug; then
          run baseline-ios xcodebuild "${CONTAINER[@]}" -scheme "$SCHEME" -configuration Debug -destination "generic/platform=iOS Simulator" \
            -derivedDataPath "$DD" build-for-testing CODE_SIGNING_ALLOWED=NO && r=pass || r=fail
          echo "ios-debug-build $r" >> "$tmp"
        fi
        echo "PASS baseline ios: $(grep -c '^ios-config-' "$tmp") configurations recorded, debug build $(sed -n "s/^ios-debug-build //p" "$tmp")"
      fi
    fi
    if git -C "$ROOT" rev-parse --git-dir > /dev/null 2>&1; then
      git -C "$ROOT" ls-files | grep -E '\.(jks|keystore|p8|p12|mobileprovision|ipa)$' | sed 's/^/tracked-key /' >> "$tmp"
    fi
    mv "$tmp" "$BASE"
  fi
fi

# ------------------------------------------------------------------ android
if want android && [ $HAS_A = 1 ]; then
  cd "$A"
  tasks="$(before android-tasks)"; [ -n "$tasks" ] || tasks="$(contract_tasks)"
  run android-contract ./gradlew $tasks --continue --console=plain
  for t in $tasks; do
    if grep -qE "Task :([^ ]*:)?$t FAILED" "$LOG/android-contract.log" || ! grep -q '> Task \|BUILD SUCCESSFUL' "$LOG/android-contract.log"; then
      [ "$(before "android-$t")" = fail ] && skip "android contract $t" "failing before mobile-release ran too" || fail "android contract $t" "see $LOG/android-contract.log"
    else pass "android contract $t"; fi
  done
  make_key
  rm -rf "$MD/build/outputs/apk" "$MD/build/outputs/bundle"
  sv="$(variant $LAST)"; pv="$(variant prod)"; tasks=""; built=""
  for c in $NIGHTLY; do tasks="$tasks $GP:assemble$(cap "$(variant $c)")"; built="$built$(variant $c), "; done
  label="android $(echo $CHANNELS | tr ' ' /) build"
  if run android-release env "${KS_ENV[@]}" ./gradlew $tasks "$GP:bundle$(cap "$pv")" -PversionCode=4242; then
    pass "$label" "$built$pv signed with a throwaway key, versionCode 4242"
  else fail "$label" "see $LOG/android-release.log"; fi
  for c in $NIGHTLY; do
    apk="$(apk_of "$(variant $c)")"; want_id="$(aid $c)"
    if [ -z "$apk" ] || [ ! -f "$apk" ]; then fail "android $c apk" "no APK for variant $(variant $c)"; continue; fi
    badge="$("$BT/aapt2" dump badging "$apk" 2>/dev/null | head -1)"
    signer="$("$BT/apksigner" verify --print-certs "$apk" 2>/dev/null | head -1)"
    if [[ "$badge" == *"name='$want_id'"* && "$badge" == *"versionCode='4242'"* && "$signer" == *mobile-release-throwaway* ]]; then
      pass "android $c apk" "$want_id, versionCode 4242, signed"
    else fail "android $c apk" "want $want_id | badging: $badge | signer: $signer"; fi
  done
  aab="$(ls "$MD/build/outputs/bundle/$pv"/*.aab 2>/dev/null | head -1)"
  if [ -n "$aab" ] && "$JAVA_HOME/bin/keytool" -printcert -jarfile "$aab" 2>/dev/null | grep -q mobile-release-throwaway; then
    pass "android prod aab" "${aab#$MD/}, signed with the upload key slot"
  else fail "android prod aab" "missing or unsigned under build/outputs/bundle/$pv"; fi
  if [ -z "$FIELD" ]; then skip "android API host" "the app has no API host build setting (CONFIG android_api_field is empty); nothing to check"
  else
    for c in $CHANNELS; do
      bc="$(buildconfig_of "$(variant $c)")"; url="$(grep -hoE "$FIELD = \"[^\"]*\"" "$bc" 2>/dev/null | head -1 | sed -E 's/.*"(.*)"/\1/')"
      case "$url" in https://*) pass "android $c $FIELD" "$url" ;; *) fail "android $c $FIELD" "${url:-not found} (every channel must be https)" ;; esac
    done
  fi
  rm -rf "$MD/build/outputs/apk"
  if run android-unsigned env -u ANDROID_KEYSTORE_PATH -u ANDROID_KEYSTORE_PASSWORD -u ANDROID_KEY_ALIAS -u ANDROID_KEY_PASSWORD \
       ./gradlew "$GP:assemble$(cap "$sv")" && [[ "$(apk_of "$sv")" == *-unsigned.apk ]]; then
    pass "android no secret in the build" "without the ANDROID_* variables $sv still builds, unsigned"
  else fail "android no secret in the build" "see $LOG/android-unsigned.log"; fi
  rm -rf "$KS_DIR"
fi

# ------------------------------------------------------------------ ios
if want ios && [ $HAS_I = 1 ]; then
  cd "$I"
  if prepare_ios; then
    mapped=" $(for c in $CHANNELS; do config $c; done | tr '\n' ' ')"
    for c in $CHANNELS; do
      cn="$(config $c)"; want_id="$(iid $c)"
      if ! configs | grep -qx "$cn"; then fail "ios $c configuration" "$cn is not a configuration of $(cfg ios_project)"; continue; fi
      id="$(setting "$cn" PRODUCT_BUNDLE_IDENTIFIER)"; style="$(setting "$cn" CODE_SIGN_STYLE)"; spec="$(setting "$cn" PROVISIONING_PROFILE_SPECIFIER)"
      [ $c = prod ] && want_spec="match AppStore $want_id" || want_spec="match AdHoc $want_id"
      # The host, when the Info.plist key reads a build setting of the same name (the usual case).
      host=""; [ -n "$KEY" ] && host="$(setting "$cn" "$KEY")"
      if [ "$id" = "$want_id" ] && [ "$style" = Manual ] && [ "$spec" = "$want_spec" ] && { [ -z "$host" ] || [[ "$host" == https://* ]]; }; then
        pass "ios $c configuration" "$cn: $id, $spec${host:+, $KEY=$host}"
      else fail "ios $c configuration" "$cn: id=$id (want $want_id) style=$style spec=$spec (want $want_spec)${host:+ $KEY=$host (want https)}"; fi
    done
    for c in $(configs); do
      [[ "$mapped" == *" $c "* ]] && continue
      now="id=$(setting "$c" PRODUCT_BUNDLE_IDENTIFIER) style=$(setting "$c" CODE_SIGN_STYLE) spec=$(setting "$c" PROVISIONING_PROFILE_SPECIFIER)"
      was="$(before "ios-config-$c")"
      if [ -n "$was" ]; then [ "$now" = "$was" ] && pass "ios $c unchanged" "$now" || fail "ios $c unchanged" "was $was, now $now"
      elif [[ "$now" == *"spec=match "* ]]; then fail "ios $c unchanged" "$now: a configuration no channel uses got match signing"
      else pass "ios $c unchanged" "$now (no baseline; not match-signed)"; fi
    done
    arch="$LOG/$(cap $LAST).xcarchive"; rm -rf "$arch"
    if run ios-archive xcodebuild "${CONTAINER[@]}" -scheme "$SCHEME" -configuration "$(config $LAST)" \
         -destination generic/platform=iOS -derivedDataPath "$DD" archive -archivePath "$arch" \
         CODE_SIGNING_ALLOWED=NO CURRENT_PROJECT_VERSION=4242; then
      plist="$(ls "$arch"/Products/Applications/*.app/Info.plist 2>/dev/null | head -1)"
      get() { plutil -extract "$1" raw -o - "$plist" 2>/dev/null; }
      url=""; [ -n "$KEY" ] && url="$(get "$KEY")"
      if [ "$(get CFBundleIdentifier)" = "$(iid $LAST)" ] && [ "$(get CFBundleVersion)" = 4242 ] \
         && [ -n "$(get CFBundleShortVersionString)" ] && [ "$(get ITSAppUsesNonExemptEncryption)" = false ] \
         && { [ -z "$KEY" ] || [[ "$url" == https://* ]]; }; then
        pass "ios $LAST archive (unsigned)" "$(get CFBundleIdentifier) $(get CFBundleShortVersionString) ($(get CFBundleVersion))${KEY:+, $KEY=$url}"
      else
        fail "ios $LAST archive (unsigned)" "id=$(get CFBundleIdentifier) build=$(get CFBundleVersion) version=$(get CFBundleShortVersionString) encryption=$(get ITSAppUsesNonExemptEncryption)${KEY:+ $KEY=$url}"
      fi
    else fail "ios $LAST archive (unsigned)" "see $LOG/ios-archive.log"; fi
    [ -z "$KEY" ] && skip "ios API host" "the app has no API host Info.plist key (CONFIG ios_api_key is empty); nothing to check"
    if configs | grep -qx Debug; then
      if run ios-debug xcodebuild "${CONTAINER[@]}" -scheme "$SCHEME" -configuration Debug -destination "generic/platform=iOS Simulator" \
           -derivedDataPath "$DD" build-for-testing CODE_SIGNING_ALLOWED=NO; then pass "ios debug contract" "build-for-testing Debug, iOS Simulator"
      elif [ "$(before ios-debug-build)" = fail ]; then skip "ios debug contract" "failing before mobile-release ran too"
      else fail "ios debug contract" "see $LOG/ios-debug.log"; fi
    fi
    rm -rf "$arch"
  fi
  # App Store Connect rejects an upload that uses a required-reason API without declaring it (ITMS-91053).
  src="$(find "$I" \( -name Pods -o -name build -o -name .build -o -name DerivedData -o -name '*.xcodeproj' \) -prune -o \( -name '*.swift' -o -name '*.m' \) -print 2>/dev/null)"
  uses="$(echo "$src" | tr '\n' '\0' | xargs -0 grep -lE 'UserDefaults|@AppStorage|contentModificationDate|creationDate|systemUptime|mach_absolute_time|volumeAvailableCapacity|activeInputModes' 2>/dev/null | head -3 | sed "s|^$I/||" | tr '\n' ' ')"
  if [ -z "$uses" ]; then pass "ios required-reason APIs" "none found by grep, so no PrivacyInfo.xcprivacy is needed yet"
  elif find "$I" -name Pods -prune -o -name PrivacyInfo.xcprivacy -print 2>/dev/null | grep -q .; then pass "ios required-reason APIs" "used, PrivacyInfo.xcprivacy present"
  else skip "ios required-reason APIs" "used in ${uses}with no PrivacyInfo.xcprivacy: TestFlight upload is rejected (ITMS-91053)"; fi
  if find "$I" \( -name Pods -o -name build -o -name .build -o -name DerivedData \) -prune -o -path '*.appiconset/Contents.json' -print 2>/dev/null \
       | tr '\n' '\0' | xargs -0 grep -l '"filename"' 2>/dev/null | grep -q .; then
    pass "ios app icon" "present"
  else skip "ios app icon" "none yet: TestFlight upload needs a 1024x1024 PNG (the testflight lane stops before building)"; fi
fi

# ------------------------------------------------------------------ fastlane
if want fastlane; then
  cd "$MOBILE"
  for f in Gemfile fastlane/Fastfile fastlane/Pluginfile .ruby-version; do [ -f "$f" ] || fail "fastlane files" "missing $REL/$f"; done
  if ruby -c fastlane/Fastfile > "$LOG/ruby-c.log" 2>&1; then pass "fastlane Fastfile syntax"; else fail "fastlane Fastfile syntax" "$(tail -1 "$LOG/ruby-c.log")"; fi
  rv="$(ruby -e 'print RUBY_VERSION' 2>/dev/null)"; bv="$(bundle -v 2>/dev/null | grep -oE '[0-9]+\.[0-9]+' | head -1)"
  if ruby -e 'exit(Gem::Version.new(RUBY_VERSION) >= Gem::Version.new("3.2") ? 0 : 1)' 2>/dev/null \
     && [ -n "$bv" ] && ruby -e "exit(Gem::Version.new('$bv') >= Gem::Version.new('2.4') ? 0 : 1)"; then
    if [ -f Gemfile.lock ] && grep -q 'arm64-darwin' Gemfile.lock && grep -q 'x86_64-linux' Gemfile.lock; then
      pass "fastlane Gemfile.lock" "platforms arm64-darwin and x86_64-linux"
    else fail "fastlane Gemfile.lock" "missing, or PLATFORMS lacks arm64-darwin / x86_64-linux (bundle lock --add-platform ...)"; fi
    FL_ENV=(LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 FASTLANE_SKIP_UPDATE_CHECK=1 FASTLANE_OPT_OUT_USAGE=1 FASTLANE_HIDE_GITHUB_ISSUES=1 FASTLANE_HIDE_CHANGELOG=1)
    want_lanes=""; [ $HAS_A = 1 ] && want_lanes="android.firebase android.play"; [ $HAS_I = 1 ] && want_lanes="$want_lanes ios.firebase ios.testflight ios.certs ios.sync_devices"
    if run fl-lanes env "${FL_ENV[@]}" bundle exec fastlane lanes --json; then
      got="$(ruby -rjson -e 'j = JSON.parse(STDIN.read[/\{.*\}/m]); puts j.flat_map { |p, ls| ls.keys.map { |l| "#{p}.#{l}" } }.sort.join(" ")' < "$LOG/fl-lanes.log" 2>/dev/null)"
      miss=""; for l in $want_lanes; do [[ " $got " == *" $l "* ]] || miss="$miss $l"; done
      [ -z "$miss" ] && pass "fastlane lanes" "$got" || fail "fastlane lanes" "missing:$miss (got: $got)"
    else fail "fastlane lanes" "see $LOG/fl-lanes.log"; fi
    if run fl-options env "${FL_ENV[@]}" bundle exec ruby "$HERE/fastfile-options.rb" fastlane/Fastfile; then
      pass "fastlane action options" "$(grep -c '^ok ' "$LOG/fl-options.log") actions, every option key known to this fastlane"
    else fail "fastlane action options" "$(grep -E '^unknown' "$LOG/fl-options.log" | tr '\n' ' ')see $LOG/fl-options.log"; fi
    # Expected-failure smoke: with no credentials every upload lane must stop at its own check, by name.
    home="$(mktemp -d)"
    smoke() {   # smoke <name> <expected text> <lane args...>
      local name="$1" expect="$2"; shift 2
      env -i HOME="$home" USER="${USER:-verify}" PATH="$PATH" ${DEVELOPER_DIR:+DEVELOPER_DIR="$DEVELOPER_DIR"} CI=true "${FL_ENV[@]}" bundle exec fastlane "$@" > "$LOG/smoke-$name.log" 2>&1
      local rc=$?
      # Match fastlane's final "[!] <message>" line, not the source excerpt it prints above it.
      local hit; hit="$(sed $'s/\x1b\\[[0-9;]*m//g' "$LOG/smoke-$name.log" | grep -E "^\[!\] .*($expect)" | head -1)"
      if [ $rc -ne 0 ] && [ -n "$hit" ]; then pass "fastlane smoke $name" "stops at: ${hit#\[!\] }"
      else fail "fastlane smoke $name" "rc=$rc, expected /$expect/, see $LOG/smoke-$name.log"; fi
    }
    smoke bad-channel "Channel must be one of" "$( [ $HAS_A = 1 ] && echo android || echo ios )" firebase env:prod
    if [ $HAS_A = 1 ]; then
      smoke android-firebase "still TODO|Missing environment variables" android firebase env:dev
      smoke android-play "Missing environment variables" android play
      make_key
      if run fl-android-build env "${KS_ENV[@]}" "${FL_ENV[@]}" JAVA_HOME="$JAVA_HOME" ANDROID_HOME="$ANDROID_HOME" \
           bundle exec fastlane android firebase env:$LAST upload:false \
         && grep -q "Android $LAST: " "$LOG/fl-android-build.log"; then
        pass "fastlane android firebase upload:false" "built, found the signed APK, $(grep -oE "Android $LAST: [^ ]+( = [^ ]+)?" "$LOG/fl-android-build.log" | head -1)"
      else fail "fastlane android firebase upload:false" "see $LOG/fl-android-build.log"; fi
      if run fl-android-play env "${KS_ENV[@]}" "${FL_ENV[@]}" JAVA_HOME="$JAVA_HOME" ANDROID_HOME="$ANDROID_HOME" \
           bundle exec fastlane android play upload:false \
         && grep -q 'Android prod: ' "$LOG/fl-android-play.log"; then
        pass "fastlane android play upload:false" "built, jarsigner verified the AAB, $(grep -oE 'Android prod: [^ ]+( = [^ ]+)?' "$LOG/fl-android-play.log" | head -1)"
      else fail "fastlane android play upload:false" "see $LOG/fl-android-play.log"; fi
      rm -rf "$KS_DIR"
    fi
    if [ $HAS_I = 1 ]; then
      smoke ios-firebase "still TODO|Missing environment variables" ios firebase
      smoke ios-testflight "still TODO|Missing environment variables" ios testflight
    fi
    rm -rf "$home"
  else
    skip "fastlane runtime" "Ruby ${rv:-none} / Bundler ${bv:-none}; needs Ruby >= 3.2 and Bundler >= 2.4 for Gemfile.lock, lanes and smoke"
  fi
fi

# ------------------------------------------------------------------ ci
if want ci; then
  cd "$ROOT"
  W=".github/workflows"; R="$(cd "$MOBILE" && pwd)/RELEASE.md"
  for f in "$W/mobile-nightly.yml" "$W/mobile-release.yml" "$R"; do [ -f "$f" ] || fail "ci files" "missing ${f#$ROOT/}"; done
  if command -v actionlint > /dev/null; then
    if actionlint "$W/mobile-nightly.yml" "$W/mobile-release.yml" > "$LOG/actionlint.log" 2>&1; then pass "ci actionlint" "$(actionlint -version | head -1)"
    else fail "ci actionlint" "$(head -3 "$LOG/actionlint.log" | tr '\n' ' ')"; fi
  else
    if ruby -ryaml -e 'ARGV.each { |f| YAML.safe_load(File.read(f)) }' "$W/mobile-nightly.yml" "$W/mobile-release.yml" 2>"$LOG/yaml.log"; then
      skip "ci actionlint" "not installed; YAML parses (brew install actionlint for the real check)"
    else fail "ci yaml" "$(head -2 "$LOG/yaml.log")"; fi
  fi
  names="$(grep -hoE '(secrets|vars)\.[A-Z0-9_]+' "$W/mobile-nightly.yml" "$W/mobile-release.yml" 2>/dev/null | sed 's/.*\.//' | sort -u)"
  undocumented=""; for n in $names; do grep -q "\`$n\`" "$R" 2>/dev/null || undocumented="$undocumented $n"; done
  [ -z "$undocumented" ] && pass "ci every secret documented" "$(echo $names | wc -w | tr -d ' ') names in RELEASE.md" \
    || fail "ci every secret documented" "not in RELEASE.md:$undocumented"
  grep -qE '^ *- cron: "' "$W/mobile-nightly.yml" && grep -qE '^ *timezone: "' "$W/mobile-nightly.yml" \
    && pass "ci nightly schedule" "$(grep -E 'cron:|timezone:' "$W/mobile-nightly.yml" | tr -s ' ' | tr '\n' ' ')" || fail "ci nightly schedule" "cron or timezone missing"
  grep -qE 'tags: \["[^"]+\*"\]' "$W/mobile-release.yml" && pass "ci release trigger" "$(grep -oE 'tags: \[[^]]*\]' "$W/mobile-release.yml")" || fail "ci release trigger" "no tag pattern"
  wd="$(sed -nE 's/^ +working-directory: (.*)$/\1/p' "$W/mobile-nightly.yml" "$W/mobile-release.yml" | sort -u | tr '\n' ' ')"
  [ "$wd" = "$REL " ] && pass "ci working directory" "$REL" || fail "ci working directory" "workflows use $wd, the Fastfile is in $REL"
  if [ $HAS_I = 1 ]; then
    xa="$(grep -oE 'Xcode_[0-9.]+\.app' "$W/mobile-nightly.yml" | head -1)"
    readme="$(curl -fsSL --max-time 20 https://raw.githubusercontent.com/actions/runner-images/main/images/macos/macos-26-arm64-Readme.md 2>/dev/null)"
    if [ -z "$readme" ]; then skip "ci macos-26 image has $xa" "could not fetch the runner image README (offline?)"
    elif grep -q "/Applications/$xa" <<< "$readme"; then pass "ci macos-26 image has $xa" "listed in actions/runner-images"
    else fail "ci macos-26 image has $xa" "not listed; the image has: $(grep -oE 'Xcode_[0-9]+\.[0-9]+(\.[0-9]+)?\.app' <<< "$readme" | sort -uV | tr '\n' ' ')"; fi
  fi
  left="$(grep -lE '\{\{[A-Z_]+\}\}|>>> [a-z]+|<<< [a-z]+' "$W"/mobile-*.yml "$R" "$F" "$MOBILE/Gemfile" 2>/dev/null)"
  [ -z "$left" ] && pass "ci templates fully rendered" || fail "ci templates fully rendered" "placeholders or block markers left in: $left"
fi

# ------------------------------------------------------------------ hygiene
if want hygiene; then
  cd "$ROOT"
  # fastlane loads .env and .env.default from fastlane/, or else from its parent, and --env files with
  # overload, which would overwrite CI secrets of the same name.
  envs="$(ls -a "$MOBILE/fastlane" 2>/dev/null | grep -E '^\.env')"
  [ -z "$envs" ] && pass "hygiene no .env in fastlane/" || fail "hygiene no .env in fastlane/" "$envs"
  pe="$(ls -a "$MOBILE" 2>/dev/null | grep -E '^\.env' | tr '\n' ' ')"
  [ -z "$pe" ] || skip "hygiene .env beside fastlane/" "$pe in $REL: fastlane loads .env and .env.default from there, without overriding variables already set"
  if git rev-parse --git-dir > /dev/null 2>&1; then
    keys="$(git ls-files | grep -E '\.(jks|keystore|p8|p12|mobileprovision|ipa)$')"
    new=""; for k in $keys; do grep -qx "tracked-key $k" "$BASE" 2>/dev/null || new="$new $k"; done
    pem="$(git ls-files -z "$REL" .github | xargs -0 grep -lE 'BEGIN (EC |RSA )?PRIVATE KEY' 2>/dev/null)"
    [ -z "$new$pem" ] && pass "hygiene no key material tracked" "${keys:+$(echo $keys | wc -w | tr -d ' ') tracked before this skill ran, left alone}" \
      || fail "hygiene no key material tracked" "$new $pem"
    p="${REL#.}"; p="${p:+$p/}"; p="${p#/}"
    notign=""
    for x in "$p.mobile-release/x" "${p}x.ipa" "${p}fastlane/report.xml" "${p}vendor/bundle/x" "${p}upload.jks" "${p}AuthKey_X.p8" "${p}x.mobileprovision"; do
      git check-ignore -q "$x" || notign="$notign $x"
    done
    [ -z "$notign" ] && pass "hygiene build output and keys ignored" || fail "hygiene build output and keys ignored" "not ignored:$notign"
  else skip "hygiene git checks" "not a git repository"; fi
fi

echo "verify: $fails failing check(s); logs in ${LOG#$ROOT/}/"
[ $fails -eq 0 ]
