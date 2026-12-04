#!/usr/bin/env bash
#
# Independent checks for what macos-release leaves in a repo. Needs no Apple account: the configurations are
# read from the files and, with Xcode, from -showBuildSettings; the Release archive is unsigned; fastlane lanes
# run up to the point where they would need a credential. The layout comes from the Fastfile CONFIG, so
# render.sh must have run first.
#
# Usage: verify.sh <ROOT> [layout|project|build|fastlane|ci|hygiene|all]...   (default: all)
# Env:   DEVELOPER_DIR (set automatically when xcode-select points at the CLT and Xcode.app exists).
#        ruby/bundle from PATH; the fastlane runtime checks SKIP below Ruby 3.2 or Bundler 2.4.
# Output: one PASS/FAIL/SKIP line per check. Exit 1 if any FAIL. Logs: <mac dir>/.macos-release/verify/.
# bash 3.2 compatible (macOS /bin/bash).

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${1:?usage: verify.sh <ROOT> [part]...}" && pwd)"; shift
PARTS="${*:-all}"
hits="$(find "$ROOT" -maxdepth 6 \( -name node_modules -o -name Pods -o -name vendor -o -name .git -o -name build -o -name .build \
  -o -name .macos-release -o -name DerivedData \) -prune -o -path '*/fastlane/Fastfile' -print0 2>/dev/null \
  | xargs -0 grep -l 'written by mobile:macos-release' 2>/dev/null)"
[ "$(printf '%s\n' "$hits" | grep -c .)" = 1 ] || { echo "need exactly one fastlane/Fastfile from macos-release under $ROOT (found: ${hits:-none})" >&2; exit 1; }
F="$hits"; MAC="$(cd "$(dirname "$F")/.." && pwd)"; REL="${MAC#"$ROOT"}"; REL="${REL#/}"; REL="${REL:-.}"
cfg() { sed -nE "s/^ *$1: \"([^\"]*)\".*/\\1/p" "$F" | head -1; }
LOG="$MAC/.macos-release/verify"; mkdir -p "$LOG"
fails=0
pass() { echo "PASS $1${2:+: $2}"; }
fail() { echo "FAIL $1${2:+: $2}"; fails=$((fails + 1)); }
skip() { echo "SKIP $1${2:+: $2}"; }
want() { [[ " $PARTS " == *" $1 "* || " $PARTS " == *" all "* ]]; }
run() { local name="$1"; shift; "$@" > "$LOG/$name.log" 2>&1; }
PROJ="$MAC/$(cfg project)"; SCHEME="$(cfg scheme)"; TARGET="$(cfg target)"; ID="$(cfg app_id)"; KEY="$(cfg api_key)"
AS="$(cfg appstore_config)"; DI="$(cfg developer_id_config)"
case "$(xcode-select -p 2>/dev/null)" in *CommandLineTools*) [ -d /Applications/Xcode.app ] && export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}" ;; esac
XCODE=0; xcodebuild -version > /dev/null 2>&1 && XCODE=1
setting() { xcodebuild -project "$PROJ" -target "$TARGET" -configuration "$1" -showBuildSettings 2>/dev/null | sed -nE "s/^ +$2 = (.*)$/\1/p" | head -1; }
xc() { sed -nE "s/^$2 = (.*)$/\1/p" "$MAC/Config/$1.xcconfig" 2>/dev/null | tail -1; }   # last assignment wins, as in xcconfig

# ------------------------------------------------------------------ layout
if want layout; then
  [ -f "$MAC/project.yml" ] && grep -qE '^ +platform: macOS' "$MAC/project.yml" && pass "layout project.yml" "$REL/project.yml, macOS" \
    || fail "layout project.yml" "no Mac XcodeGen spec in $MAC"
  grep -qE "^  $TARGET:\$" "$MAC/project.yml" && pass "layout target" "$TARGET" || fail "layout target" "$TARGET not a target in project.yml"
  grep -qE "^  $SCHEME:\$" "$MAC/project.yml" && pass "layout scheme" "$SCHEME (XcodeGen writes it shared)" || fail "layout scheme" "$SCHEME not under schemes: in project.yml"
  [[ "$ID" =~ ^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$ ]] && grep -qE "PRODUCT_BUNDLE_IDENTIFIER: *\"?$ID\"?\$" "$MAC/project.yml" \
    && pass "layout bundle id" "$ID" || fail "layout bundle id" "$ID is not the app target's PRODUCT_BUNDLE_IDENTIFIER"
  [ "$AS/$DI" = Release/DeveloperID ] && pass "layout configurations" "$AS, $DI" || fail "layout configurations" "CONFIG names $AS and $DI; the project edit uses Release and DeveloperID"
fi

# ------------------------------------------------------------------ project
if want project; then
  y="$MAC/project.yml"
  sed -n '/^configs:/,/^[a-z]/p' "$y" | grep -qE '^  DeveloperID: release' && sed -n '/^configs:/,/^[a-z]/p' "$y" | grep -qE '^  Debug: debug' \
    && pass "project configs" "Debug debug, Release, DeveloperID release" || fail "project configs" "project.yml needs configs: Debug: debug, Release: release, DeveloperID: release"
  grep -qE '^ +DeveloperID: Config/DeveloperID\.xcconfig' "$y" && pass "project DeveloperID configFile" || fail "project DeveloperID configFile" "app target configFiles lacks DeveloperID: Config/DeveloperID.xcconfig"
  for k in MARKETING_VERSION CURRENT_PROJECT_VERSION INFOPLIST_KEY_LSApplicationCategoryType; do
    grep -qE "^ +$k: " "$y" && pass "project $k" "$(sed -nE "s/^ +$k: *(.*)$/\1/p" "$y" | head -1)" || fail "project $k" "missing from the app target settings"
  done
  grep -qE '^ +INFOPLIST_KEY_ITSAppUsesNonExemptEncryption: *(NO|"NO"|false)' "$y" && pass "project encryption key" "NO" || fail "project encryption key" "INFOPLIST_KEY_ITSAppUsesNonExemptEncryption: NO missing"
  ent="$MAC/$(sed -nE 's/^ +CODE_SIGN_ENTITLEMENTS: *(.*)$/\1/p' "$y" | head -1)"
  ents="$(plutil -p "$ent" 2>/dev/null)"   # plutil -extract would split the dotted key names
  if grep -qF '"com.apple.security.app-sandbox" => true' <<< "$ents" && grep -qF '"com.apple.security.network.client" => true' <<< "$ents"; then
    pass "project entitlements" "${ent#$MAC/}: app-sandbox, network.client"
  else fail "project entitlements" "${ent#$MAC/} lacks app-sandbox or network.client (the Mac App Store requires the sandbox)"; fi
  # File-level signing, read as xcconfig does (later lines and the includer win).
  grep -qE '^#include "Release\.xcconfig"' "$MAC/Config/DeveloperID.xcconfig" 2>/dev/null && di_inc=1 || di_inc=0
  [ "$(xc Release CODE_SIGN_STYLE)|$(xc Release CODE_SIGN_IDENTITY)|$(xc Release PROVISIONING_PROFILE_SPECIFIER)" = 'Manual|Apple Distribution|match AppStore $(PRODUCT_BUNDLE_IDENTIFIER) macos' ] \
    && pass "project Release.xcconfig signing" "Manual, Apple Distribution, match AppStore" || fail "project Release.xcconfig signing" "want Manual / Apple Distribution / match AppStore \$(PRODUCT_BUNDLE_IDENTIFIER) macos"
  [ $di_inc = 1 ] && [ "$(xc DeveloperID CODE_SIGN_IDENTITY)|$(xc DeveloperID PROVISIONING_PROFILE_SPECIFIER)|$(xc DeveloperID ENABLE_HARDENED_RUNTIME)" = 'Developer ID Application|match Direct $(PRODUCT_BUNDLE_IDENTIFIER) macos|YES' ] \
    && pass "project DeveloperID.xcconfig" "includes Release, Developer ID Application, match Direct, hardened runtime" \
    || fail "project DeveloperID.xcconfig" "want #include \"Release.xcconfig\", Developer ID Application, match Direct \$(PRODUCT_BUNDLE_IDENTIFIER) macos, ENABLE_HARDENED_RUNTIME = YES"
  [ "$(xc Debug CODE_SIGN_IDENTITY)" = - ] && ! grep -qE '^PROVISIONING_PROFILE_SPECIFIER' "$MAC/Config/Debug.xcconfig" \
    && pass "project Debug unchanged" "ad hoc (-), no profile" || fail "project Debug unchanged" "Config/Debug.xcconfig signing changed"
  if [ $XCODE = 0 ]; then skip "project build settings" "no Xcode; the files above were checked, -showBuildSettings was not"
  elif (cd "$MAC" && run xcodegen xcodegen generate); then
    pass "project xcodegen generate"
    for c in "$AS" "$DI"; do
      # Target settings outrank the xcconfig, so this is what the archive really uses.
      id="$(setting "$c" PRODUCT_BUNDLE_IDENTIFIER)"; st="$(setting "$c" CODE_SIGN_STYLE)"; si="$(setting "$c" CODE_SIGN_IDENTITY)"
      sp="$(setting "$c" PROVISIONING_PROFILE_SPECIFIER)"; hr="$(setting "$c" ENABLE_HARDENED_RUNTIME)"; en="$(setting "$c" CODE_SIGN_ENTITLEMENTS)"
      op="$(setting "$c" SWIFT_OPTIMIZATION_LEVEL)"
      if [ "$c" = "$AS" ]; then wi="Apple Distribution"; ws="match AppStore $ID macos"; wh="any"; else wi="Developer ID Application"; ws="match Direct $ID macos"; wh=YES; fi
      got="$id, $st, $si, $sp, hardened runtime ${hr:-NO}, entitlements ${en:-none}, $op"
      if [ "$id" = "$ID" ] && [ "$st" = Manual ] && [ "$si" = "$wi" ] && [ "$sp" = "$ws" ] && [ -n "$en" ] && [ "$op" != -Onone ] \
         && { [ "$wh" = any ] || [ "$hr" = YES ]; }; then pass "project $c build settings" "$got"
      else fail "project $c build settings" "$got (want $ID, Manual, $wi, $ws, entitlements set, optimized, hardened runtime $wh)"; fi
    done
    [ "$(setting Debug CODE_SIGN_IDENTITY)" = - ] && pass "project Debug build settings" "CODE_SIGN_IDENTITY - (ad hoc)" || fail "project Debug build settings" "CODE_SIGN_IDENTITY=$(setting Debug CODE_SIGN_IDENTITY)"
  else fail "project xcodegen generate" "see $LOG/xcodegen.log"; fi
fi

# ------------------------------------------------------------------ build
if want build; then
  if [ $XCODE = 0 ]; then skip "build Release archive (unsigned)" "no Xcode"
  else
    arch="$LOG/Release.xcarchive"; rm -rf "$arch"
    if (cd "$MAC" && xcodegen generate > /dev/null 2>&1) && run build-archive xcodebuild -project "$PROJ" -scheme "$SCHEME" -configuration "$AS" \
         -destination generic/platform=macOS -derivedDataPath "$MAC/.macos-release/derived-data" archive -archivePath "$arch" \
         CODE_SIGNING_ALLOWED=NO CURRENT_PROJECT_VERSION=4242; then
      plist="$(ls "$arch"/Products/Applications/*.app/Contents/Info.plist 2>/dev/null | head -1)"
      get() { plutil -extract "$1" raw -o - "$plist" 2>/dev/null; }
      url=""; [ -n "$KEY" ] && url="$(get "$KEY")"
      if [ "$(get CFBundleIdentifier)" = "$ID" ] && [ "$(get CFBundleVersion)" = 4242 ] && [ -n "$(get CFBundleShortVersionString)" ] \
         && [ "$(get ITSAppUsesNonExemptEncryption)" = false ] && [ -n "$(get LSApplicationCategoryType)" ] && { [ -z "$KEY" ] || [[ "$url" == https://* ]]; }; then
        pass "build Release archive (unsigned)" "$(get CFBundleIdentifier) $(get CFBundleShortVersionString) ($(get CFBundleVersion)), $(get LSApplicationCategoryType)${KEY:+, $KEY=$url}"
      else fail "build Release archive (unsigned)" "id=$(get CFBundleIdentifier) build=$(get CFBundleVersion) version=$(get CFBundleShortVersionString) encryption=$(get ITSAppUsesNonExemptEncryption) category=$(get LSApplicationCategoryType)${KEY:+ $KEY=$url}"; fi
      case "$url" in *.invalid*|*localhost*|*example.*|*.test*) skip "build API host" "$url is a placeholder: the upload lanes refuse it until RELEASE.md step 1" ;; esac
    else fail "build Release archive (unsigned)" "see $LOG/build-archive.log"; fi
    rm -rf "$arch"
  fi
  if find "$MAC" \( -name build -o -name .build -o -name DerivedData -o -name vendor \) -prune -o -path '*.appiconset/Contents.json' -print 2>/dev/null \
       | tr '\n' '\0' | xargs -0 grep -l '"filename"' 2>/dev/null | grep -q .; then pass "build app icon" "present"
  else skip "build app icon" "none yet: the Mac App Store needs one (the testflight lane stops before building)"; fi
  src="$(find "$MAC" \( -name build -o -name .build -o -name DerivedData -o -name vendor -o -name '*.xcodeproj' \) -prune -o -name '*.swift' -print 2>/dev/null)"
  uses="$(echo "$src" | tr '\n' '\0' | xargs -0 grep -lE 'UserDefaults|@AppStorage|contentModificationDate|creationDate|systemUptime|mach_absolute_time|volumeAvailableCapacity|activeInputModes' 2>/dev/null | head -3 | sed "s|^$MAC/||" | tr '\n' ' ')"
  if [ -z "$uses" ]; then pass "build required-reason APIs" "none found by grep"
  elif find "$MAC" -name PrivacyInfo.xcprivacy 2>/dev/null | grep -q .; then pass "build required-reason APIs" "used, PrivacyInfo.xcprivacy present"
  else skip "build required-reason APIs" "used in ${uses}with no PrivacyInfo.xcprivacy: App Store Connect rejects the upload (ITMS-91053)"; fi
fi

# ------------------------------------------------------------------ fastlane
if want fastlane; then
  cd "$MAC"
  for f in Gemfile fastlane/Fastfile .ruby-version; do [ -f "$f" ] || fail "fastlane files" "missing $REL/$f"; done
  if ruby -c fastlane/Fastfile > "$LOG/ruby-c.log" 2>&1; then pass "fastlane Fastfile syntax"; else fail "fastlane Fastfile syntax" "$(tail -1 "$LOG/ruby-c.log")"; fi
  rv="$(ruby -e 'print RUBY_VERSION' 2>/dev/null)"; bv="$(bundle -v 2>/dev/null | grep -oE '[0-9]+\.[0-9]+' | head -1)"
  if ruby -e 'exit(Gem::Version.new(RUBY_VERSION) >= Gem::Version.new("3.2") ? 0 : 1)' 2>/dev/null \
     && [ -n "$bv" ] && ruby -e "exit(Gem::Version.new('$bv') >= Gem::Version.new('2.4') ? 0 : 1)"; then
    [ -f Gemfile.lock ] && grep -q 'arm64-darwin' Gemfile.lock && pass "fastlane Gemfile.lock" "platform arm64-darwin" \
      || fail "fastlane Gemfile.lock" "missing, or PLATFORMS lacks arm64-darwin (bundle lock --add-platform arm64-darwin)"
    FL_ENV=(LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 FASTLANE_SKIP_UPDATE_CHECK=1 FASTLANE_OPT_OUT_USAGE=1 FASTLANE_HIDE_GITHUB_ISSUES=1 FASTLANE_HIDE_CHANGELOG=1)
    if run fl-lanes env "${FL_ENV[@]}" bundle exec fastlane lanes --json; then
      got="$(ruby -rjson -e 'j = JSON.parse(STDIN.read[/\{.*\}/m]); puts j.flat_map { |p, ls| ls.keys.map { |l| "#{p}.#{l}" } }.sort.join(" ")' < "$LOG/fl-lanes.log" 2>/dev/null)"
      miss=""; for l in mac.testflight mac.developer_id mac.certs; do [[ " $got " == *" $l "* ]] || miss="$miss $l"; done
      [ -z "$miss" ] && pass "fastlane lanes" "$got" || fail "fastlane lanes" "missing:$miss (got: $got)"
    else fail "fastlane lanes" "see $LOG/fl-lanes.log"; fi
    # mobile-release's option checker: every action call's keys against this fastlane's real option list.
    OPTS="$HERE/../../mobile-release/scripts/fastfile-options.rb"
    if [ ! -f "$OPTS" ]; then skip "fastlane action options" "mobile-release is not installed beside this skill (its fastfile-options.rb does the check)"
    elif run fl-options env "${FL_ENV[@]}" bundle exec ruby "$OPTS" fastlane/Fastfile; then
      pass "fastlane action options" "$(grep -c '^ok ' "$LOG/fl-options.log") actions, every option key known to this fastlane"
    elif grep -q 'Unable to locate Xcode' "$LOG/fl-options.log"; then skip "fastlane action options" "match's option list needs Xcode installed"
    else fail "fastlane action options" "$(grep -E '^unknown' "$LOG/fl-options.log" | tr '\n' ' ')see $LOG/fl-options.log"; fi
    home="$(mktemp -d)"
    smoke() {   # smoke <name> <expected text> <lane args...>: with no credentials a lane must stop at its own check
      local name="$1" expect="$2"; shift 2
      env -i HOME="$home" USER="${USER:-verify}" PATH="$PATH" ${DEVELOPER_DIR:+DEVELOPER_DIR="$DEVELOPER_DIR"} CI=true "${FL_ENV[@]}" bundle exec fastlane "$@" > "$LOG/smoke-$name.log" 2>&1
      local rc=$? hit; hit="$(sed $'s/\x1b\\[[0-9;]*m//g' "$LOG/smoke-$name.log" | grep -E "^\[!\] .*($expect)" | head -1)"
      if [ $rc -ne 0 ] && [ -n "$hit" ]; then pass "fastlane smoke $name" "stops at: ${hit#\[!\] }"
      else fail "fastlane smoke $name" "rc=$rc, expected /$expect/, see $LOG/smoke-$name.log"; fi
    }
    smoke testflight "still TODO|Missing environment variables" mac testflight
    smoke developer_id "still TODO|Missing environment variables" mac developer_id
    smoke certs "Missing environment variables" mac certs
    rm -rf "$home"
  else
    skip "fastlane runtime" "Ruby ${rv:-none} / Bundler ${bv:-none}; needs Ruby >= 3.2 and Bundler >= 2.4 for Gemfile.lock, lanes and smoke"
  fi
fi

# ------------------------------------------------------------------ ci
if want ci; then
  cd "$ROOT"
  W=.github/workflows/macos-release.yml; R="$MAC/RELEASE.md"
  for f in "$W" "$R"; do [ -f "$f" ] || fail "ci files" "missing ${f#$ROOT/}"; done
  if command -v actionlint > /dev/null; then
    actionlint "$W" > "$LOG/actionlint.log" 2>&1 && pass "ci actionlint" "$(actionlint -version | head -1)" || fail "ci actionlint" "$(head -3 "$LOG/actionlint.log" | tr '\n' ' ')"
  elif ruby -ryaml -e 'YAML.safe_load(File.read(ARGV[0]))' "$W" 2> "$LOG/yaml.log"; then
    skip "ci actionlint" "not installed; YAML parses (brew install actionlint for the real check)"
  else fail "ci yaml" "$(head -2 "$LOG/yaml.log")"; fi
  names="$(grep -oE '(secrets|vars)\.[A-Z0-9_]+' "$W" 2>/dev/null | sed 's/.*\.//' | sort -u)"
  undocumented=""; for n in $names; do grep -q "\`$n\`" "$R" 2>/dev/null || undocumented="$undocumented $n"; done
  [ -z "$undocumented" ] && pass "ci every secret documented" "$(echo $names | wc -w | tr -d ' ') names in RELEASE.md" || fail "ci every secret documented" "not in RELEASE.md:$undocumented"
  grep -qE 'tags: \["[^"]+\*"\]' "$W" && pass "ci release trigger" "$(grep -oE 'tags: \[[^]]*\]' "$W")" || fail "ci release trigger" "no tag pattern"
  wd="$(sed -nE 's/^ +working-directory: (.*)$/\1/p' "$W" | sort -u | tr '\n' ' ')"
  [ "$wd" = "$REL " ] && pass "ci working directory" "$REL" || fail "ci working directory" "workflow uses $wd, the Fastfile is in $REL"
  xa="$(grep -oE 'Xcode_[0-9.]+\.app' "$W" | head -1)"
  readme="$(curl -fsSL --max-time 20 https://raw.githubusercontent.com/actions/runner-images/main/images/macos/macos-26-arm64-Readme.md 2>/dev/null)"
  if [ -z "$readme" ]; then skip "ci macos-26 image has $xa" "could not fetch the runner image README (offline?)"
  elif grep -q "/Applications/$xa" <<< "$readme"; then pass "ci macos-26 image has $xa" "listed in actions/runner-images"
  else fail "ci macos-26 image has $xa" "not listed; the image has: $(grep -oE 'Xcode_[0-9]+\.[0-9]+(\.[0-9]+)?\.app' <<< "$readme" | sort -uV | tr '\n' ' ')"; fi
  left="$(grep -lE '\{\{[A-Z_]+\}\}|>>> [a-z_]+|<<< [a-z_]+' "$W" "$R" "$F" "$MAC/Gemfile" 2>/dev/null)"
  [ -z "$left" ] && pass "ci templates fully rendered" || fail "ci templates fully rendered" "placeholders or block markers left in: $left"
fi

# ------------------------------------------------------------------ hygiene
if want hygiene; then
  cd "$ROOT"
  envs="$(ls -a "$MAC/fastlane" 2>/dev/null | grep -E '^\.env')"
  [ -z "$envs" ] && pass "hygiene no .env in fastlane/" || fail "hygiene no .env in fastlane/" "$envs"
  if git rev-parse --git-dir > /dev/null 2>&1; then
    keys="$(git ls-files | grep -E '\.(p8|p12|cer|provisionprofile|pkg|dmg)$')"
    pem="$(git ls-files -z "$REL" .github | xargs -0 grep -lE 'BEGIN (EC |RSA )?PRIVATE KEY' 2>/dev/null)"
    [ -z "$keys$pem" ] && pass "hygiene no key material tracked" || fail "hygiene no key material tracked" "$keys $pem"
    p="${REL#.}"; p="${p:+$p/}"; p="${p#/}"; notign=""
    for x in "$p.macos-release/x" "${p}x.pkg" "${p}x.dmg" "${p}fastlane/report.xml" "${p}vendor/bundle/x" "${p}AuthKey_X.p8" "${p}x.p12" "${p}x.provisionprofile"; do
      git check-ignore -q "$x" || notign="$notign $x"
    done
    [ -z "$notign" ] && pass "hygiene build output and keys ignored" || fail "hygiene build output and keys ignored" "not ignored:$notign"
  else skip "hygiene git checks" "not a git repository"; fi
fi

echo "verify: $fails failing check(s); logs in ${LOG#$ROOT/}/"
[ $fails -eq 0 ]
