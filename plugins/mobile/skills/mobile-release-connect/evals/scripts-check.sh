#!/usr/bin/env bash
#
# Deterministic checks for this skill's scripts, with a fake gh and a throwaway keychain: no account, no
# network, and nothing touches the login Keychain or real GitHub secrets. Outputs are captured before they
# are grepped: under pipefail, `cmd | grep -q` kills cmd with SIGPIPE and reads as a failure.
#
# Usage: bash evals/scripts-check.sh <released-repo>
#   <released-repo>: a repo mobile-release has run on (fastlane/Fastfile and RELEASE.md in its mobile dir,
#   wherever that is, .github/workflows/mobile-*.yml), for example the box of mobile-release's
#   evals/behavior.sh. It is copied, never written to. Needs bash, perl, openssl, security (macOS), a JDK
#   keytool, Ruby >= 3.2 with the bundle installed in the source repo's mobile dir for the asc.rb check.

set -uo pipefail
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; S="$SKILL/scripts"
SRC="$(cd "${1:?usage: scripts-check.sh <released-repo>}" && pwd)"
. "$SKILL/../mobile-release/scripts/layout.sh"
W="$(mktemp -d)"; trap 'security delete-keychain "$W/test.keychain-db" 2>/dev/null; rm -rf "$W"' EXIT
mkdir -p "$W/bin" "$W/gh" "$W/keys" "$W/repo"
rsync -a --exclude build/ --exclude .gradle/ --exclude .build/ --exclude vendor/ --exclude .mobile-release/ "$SRC/" "$W/repo/"
R="$W/repo"; ROOT="$R"; mr_layout || exit 2   # F, MOBILE and REL of the copy
[ -d "$SRC/$REL/vendor" ] && ln -s "$SRC/$REL/vendor" "$MOBILE/vendor"
cat > "$W/bin/gh" <<'SH'
#!/usr/bin/env bash
D="$(dirname "$0")/../gh"; echo "${GH_REPO:+[$GH_REPO] }$*" >> "$D/../gh-calls"
# FAKE_NO_REMOTE=1: a checkout with no GitHub remote, where gh can only find the repo through GH_REPO.
[ "$1 $2" = "repo view" ] && [ "${3:-}" = --json ] && [ -n "${FAKE_NO_REMOTE:-}" ] && [ -z "${GH_REPO:-}" ] && { echo "no git remotes found" >&2; exit 1; }
[ "$1 $2" = "repo view" ] && [ "${3:-}" = --json ] && [ -n "${GH_REPO:-}" ] && { echo "$GH_REPO"; exit 0; }
case "$1 $2" in
  "secret set") cat > "$D/$3" ;;
  "secret list") ls "$D" ;;
  "variable list") ;;
  "auth status") exit 0 ;;
  "repo view") [ "${3:-}" = --json ] && echo acme/app || echo PRIVATE ;;
esac
SH
chmod +x "$W/bin/gh"
security create-keychain -p test "$W/test.keychain-db"
export PATH="$W/bin:$PATH" MR_REPO=acme/app MR_KEYCHAIN="$W/test.keychain-db" MR_KEYS_DIR="$W/keys"
export JAVA_HOME="${JAVA_HOME:-$(/usr/libexec/java_home -v 21 2>/dev/null || /usr/libexec/java_home)}"
fail=0; check() { if ( eval "$2" ) > /dev/null 2>&1; then echo "PASS $1"; else echo "FAIL $1"; fail=1; fi; }

# ---- secret.sh
out1="$( { bash "$S/secret.sh" gen MATCH_PASSWORD; bash "$S/secret.sh" gen MATCH_PASSWORD; } 2>&1 )"
pw="$(security find-generic-password -a acme/app -s mobile-release/acme/app/MATCH_PASSWORD -w "$W/test.keychain-db")"
check "secret gen: 32 chars, kept in Keychain, sent to gh once per call" "[ \${#pw} -eq 32 ] && [ \"\$(cat $W/gh/MATCH_PASSWORD)\" = \"$pw\" ] && [ \$(grep -c '^secret set MATCH_PASSWORD' $W/gh-calls) -eq 2 ]"
check "secret gen: second call reuses the Keychain value" "grep -q 'reused MATCH_PASSWORD' <<< \"$out1\""
check "secret gen: value never printed" "! grep -q \"$pw\" <<< \"$out1\""
printf 'p8-content' > "$W/AuthKey_X.p8"
out2="$(bash "$S/secret.sh" file "$W/AuthKey_X.p8" ASC_KEY_P8_BASE64 --keychain --delete 2>&1)"
check "secret file: base64 round-trips, file deleted, content not printed" "[ \"\$(base64 -d < $W/gh/ASC_KEY_P8_BASE64)\" = p8-content ] && [ ! -e $W/AuthKey_X.p8 ] && ! grep -q p8-content <<< \"$out2\""
check "secret env: exports from Keychain" "bash $S/secret.sh env ASC_KEY_P8_BASE64 -- bash -c '[ \"\$(base64 -d <<< \"\$ASC_KEY_P8_BASE64\")\" = p8-content ]'"
check "secret env: missing item fails with 3" "bash $S/secret.sh env NOT_THERE -- true; [ \$? -eq 3 ]"
check "secret: rejects a bad name" "! bash $S/secret.sh gen 'bad name'"

check "secret gen --local: Keychain only, nothing sent" "bash $S/secret.sh gen LOCAL_ONLY --local && [ ! -e $W/gh/LOCAL_ONLY ] && bash $S/secret.sh env LOCAL_ONLY -- true"
check "secret push: sends the Keychain value" "bash $S/secret.sh push LOCAL_ONLY && [ -s $W/gh/LOCAL_ONLY ]"
check "secret ask: refuses without a terminal" "! bash $S/secret.sh ask SOME_NAME < /dev/null > /dev/null 2>&1 || [ -r /dev/tty ]"

# ---- secret.sh: the target repo with no remote
nr="$(env -u MR_REPO FAKE_NO_REMOTE=1 bash "$S/secret.sh" push LOCAL_ONLY 2>&1)"; nrc=$?
check "secret: no remote and no GH_REPO stops with exit 2, says how, sends nothing" "[ $nrc -eq 2 ] && grep -q 'GH_REPO=<owner>/<name>' <<< \"\$nr\" && [ \$(grep -c 'secret set LOCAL_ONLY' $W/gh-calls) -eq 1 ]"
env -u MR_REPO FAKE_NO_REMOTE=1 GH_REPO=acme/other bash "$S/secret.sh" gen OTHER_ONE > /dev/null 2>&1; orc=$?
check "secret: GH_REPO names the target and the Keychain items when there is no remote" "[ $orc -eq 0 ] && grep -q '^\[acme/other\] secret set OTHER_ONE' $W/gh-calls && security find-generic-password -a acme/other -s mobile-release/acme/other/OTHER_ONE $W/test.keychain-db > /dev/null"

# ---- android-keystore.sh: no keytool line in RELEASE.md means mobile-release did not run for Android
cp "$MOBILE/RELEASE.md" "$W/RELEASE.md.orig"; grep -v 'android-keys/' "$W/RELEASE.md.orig" > "$MOBILE/RELEASE.md"
nk="$(bash "$S/android-keystore.sh" "$R" 2>&1)"; nkc=$?; cp "$W/RELEASE.md.orig" "$MOBILE/RELEASE.md"
check "keystore: no keystore name in RELEASE.md stops with exit 2 and says so" "[ $nkc -eq 2 ] && grep -q 'no keystore name in' <<< \"\$nk\""

# ---- android-keystore.sh: a failing keytool leaves no secret behind
mkdir -p "$W/badjdk/bin"; printf '#!/bin/sh\nexit 1\n' > "$W/badjdk/bin/keytool"; chmod +x "$W/badjdk/bin/keytool"
JAVA_HOME="$W/badjdk" bash "$S/android-keystore.sh" "$R" "Acme" > /dev/null 2>&1; badrc=$?
check "keystore: keytool failure exits 4 and sets no GitHub secret" "[ $badrc -eq 4 ] && [ ! -e $W/gh/ANDROID_KEYSTORE_PASSWORD ] && [ -z \"\$(ls $W/keys)\" ]"

# ---- android-keystore.sh
out3="$(bash "$S/android-keystore.sh" "$R" "아크미 마켓" 2>&1)"
jks="$(ls "$W"/keys/*-upload.jks 2>/dev/null | head -1)"
kpw="$(security find-generic-password -a acme/app -s mobile-release/acme/app/ANDROID_KEYSTORE_PASSWORD -w "$W/test.keychain-db" 2>/dev/null)"
check "keystore: created, opens with the Keychain password, alias upload" "[ -s \"$jks\" ] && \"$JAVA_HOME/bin/keytool\" -list -keystore \"$jks\" -storepass \"$kpw\" | grep -q '^upload,'"
check "keystore: four ANDROID_* secrets, key password = store password" "for n in ANDROID_KEYSTORE_BASE64 ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_PASSWORD ANDROID_KEY_ALIAS; do [ -s $W/gh/\$n ] || exit 1; done; cmp -s $W/gh/ANDROID_KEYSTORE_PASSWORD $W/gh/ANDROID_KEY_PASSWORD"
check "keystore: password never printed" "! grep -q \"$kpw\" <<< \"$out3\""
check "keystore: both password names readable from Keychain (play.md P3 build)" "bash $S/secret.sh env ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_PASSWORD -- bash -c '[ -n \"\$ANDROID_KEY_PASSWORD\" ] && [ \"\$ANDROID_KEY_PASSWORD\" = \"\$ANDROID_KEYSTORE_PASSWORD\" ]'"
out4="$(bash "$S/android-keystore.sh" "$R" 2>&1)"
check "keystore: rerun reuses" "grep -q '^reused' <<< \"$out4\""

# ---- fill-config.sh
cp "$F" "$W/Fastfile.orig"
out5="$(bash "$S/fill-config.sh" "$R" apple_team_id=ABCDE12345 match_git_url=https://github.com/acme/acme-certs.git firebase_project_number=123456789012 android-dev=1:123456789012:android:aa11 android-staging=1:123456789012:android:bb22 ios-dev=1:123456789012:ios:cc33 ios-staging=1:123456789012:ios:dd44 2>&1)"
check "fill-config: fills every id" "grep -q 'remaining TODO in CONFIG: 0' <<< \"$out5\""
check "fill-config: Fastfile still parses" "ruby -c $F"
check "fill-config: only CONFIG lines changed" "[ \$(diff $W/Fastfile.orig $F | grep -c '^>') -eq 7 ]"
check "fill-config: rejects a bad team id, file untouched" "cp $F $W/f2; ! bash $S/fill-config.sh $R apple_team_id=abc; cmp -s $F $W/f2"
check "fill-config: rejects an app id from another project" "! bash $S/fill-config.sh $R ios-dev=1:999:ios:aa"
check "fill-config: rejects an Android id in an iOS slot" "! bash $S/fill-config.sh $R ios-dev=1:123456789012:android:aa"

# ---- state.sh
st="$(bash "$S/state.sh" "$R" 2>&1)"
check "state: names the mobile dir first" "[ \"\$(head -1 <<< \"\$st\")\" = 'INFO  mobile dir: $REL' ]"
check "state: CONFIG ids DONE after fill" "! grep -q '^TODO  CONFIG' <<< \"$st\""
check "state: keystore and its secrets DONE" "grep -q '^DONE  Android upload keystore' <<< \"$st\" && grep -q '^DONE  GitHub secret ANDROID_KEYSTORE_BASE64' <<< \"$st\""
check "state: Play key still TODO" "grep -q '^TODO  GitHub secret PLAY_SERVICE_ACCOUNT_JSON_BASE64' <<< \"$st\""
check "state: prints no secret value" "! grep -q \"$pw\" <<< \"$st\" && ! grep -q \"$kpw\" <<< \"$st\""
check "state: console steps TODO until marked" "grep -q '^TODO  step play-sa-invited' <<< \"$st\""
bash "$S/state.sh" "$R" --mark play-sa-invited > /dev/null; st3="$(bash "$S/state.sh" "$R" 2>&1)"
check "state: --mark records a step" "grep -q '^DONE  step play-sa-invited' <<< \"$st3\""
check "state: --mark rejects an unknown step" "! bash $S/state.sh $R --mark made-up-step"
perl -pi -e 's{"https://staging-api\.[^/"]+/}{"https://localhost:8443/}' "$MOBILE/$(cfg android_dir)/$(cfg android_module)"/build.gradle{.kts,} 2>/dev/null
st2="$(bash "$S/state.sh" "$R" 2>&1)"
check "state: a local host with a port is caught" "grep -qE '^TODO  API hosts: placeholder or reserved:.* localhost( |$)' <<< \"$st2\""
check "state: the http debug block is not mistaken for a release host" "! grep -q '10.0.2.2' <<< \"$st2\""

# ---- asc.rb (no network: a fake key must fail at token creation, before any request)
check "asc.rb: syntax" "ruby -c $S/asc.rb"
if [ -e "$MOBILE/vendor" ]; then
  out6="$(cd "$MOBILE" && ASC_KEY_ID=X ASC_ISSUER_ID=Y ASC_KEY_P8_BASE64=Zm9v bundle exec ruby "$S/asc.rb" app com.x 2>&1)"
  check "asc.rb: fake key stops locally" "grep -qE 'invalid curve name|ECError' <<< \"$out6\""
else echo "SKIP asc.rb fake key (no vendor bundle in the source repo's mobile dir, $REL)"; fi

# ---- local-fad.sh and the command it writes (fake security reads the test keychain, fake bundle records)
mkdir -p "$W/fadbin" "$W/fadfake" "$W/elsewhere/$REL"
printf '{"type":"service_account"}' > "$W/fad.json"
bash "$S/secret.sh" file "$W/fad.json" FIREBASE_SERVICE_ACCOUNT_JSON_BASE64 --keychain --delete > /dev/null 2>&1
printf '#!/bin/sh\nexec /usr/bin/security "$@" "%s"\n' "$MR_KEYCHAIN" > "$W/fadfake/security"
cat > "$W/fadfake/bundle" <<'SH'
#!/usr/bin/env bash
echo "$PWD|$*|$ANDROID_KEYSTORE_PASSWORD|${MATCH_PASSWORD:-}|$(cat "${GOOGLE_APPLICATION_CREDENTIALS:-/dev/null}")|${GOOGLE_APPLICATION_CREDENTIALS:-}" >> "$(dirname "$0")/../bundle-calls"
SH
printf "#!/bin/sh\n" > "$W/fadfake/rbenv"   # rbenv init would put the real bundle first on PATH
chmod +x "$W/fadfake/security" "$W/fadfake/bundle" "$W/fadfake/rbenv"
lf="$(MR_BIN_DIR="$W/fadbin" bash "$S/local-fad.sh" "$R" 2>&1)"; lfc=$?
fad="$(ls "$W"/fadbin/*-fad 2>/dev/null | head -1)"; slug="$(basename "$fad" -fad)"
check "local-fad: writes <slug>-fad, owner-only, valid bash, every placeholder filled" "[ $lfc -eq 0 ] && [ -x \"$fad\" ] && [ \"\$(stat -f %Lp \"$fad\")\" = 700 ] && bash -n \"$fad\" && ! grep -q '{{' \"$fad\""
check "local-fad: the file holds no secret value" "! grep -qF \"$pw\" \"$fad\" && ! grep -qF \"$kpw\" \"$fad\""
check "local-fad: names a missing Keychain item, never a value" "grep -q '^TODO  Keychain ASC_KEY_ID' <<< \"\$lf\" && ! grep -q '^TODO  Keychain FIREBASE_SERVICE_ACCOUNT_JSON_BASE64' <<< \"\$lf\" && ! grep -qF \"$pw\" <<< \"\$lf\""
check "local-fad: unknown command prints usage and exits 2" "\"$fad\" nope 2> $W/usage; [ \$? -eq 2 ] && grep -q \"$slug-fad android\" $W/usage && grep -q -- '--dry' $W/usage"
PATH="$W/fadfake:$PATH" "$fad" android dev > /dev/null 2>&1; arc=$?
IFS='|' read -r apwd aargs akpw _ ajson acred < "$W/bundle-calls"
check "local-fad: android dev runs the firebase lane in the mobile dir" "[ $arc -eq 0 ] && [ \"$apwd\" = \"$MOBILE\" ] && [ \"$aargs\" = 'exec fastlane android firebase env:dev' ]"
check "local-fad: android gets the keystore password and the Firebase key, key file removed after" "[ \"$akpw\" = \"$kpw\" ] && [ '$ajson' = '{\"type\":\"service_account\"}' ] && [ ! -e \"$acred\" ]"
PATH="$W/fadfake:$PATH" "$fad" ios dev,staging > /dev/null 2>&1
check "local-fad: ios passes envs and MATCH_PASSWORD" "tail -1 $W/bundle-calls | grep -qF '|exec fastlane ios firebase envs:dev,staging||$pw|'"
n0=$(wc -l < "$W/bundle-calls")
PATH="$W/fadfake:$PATH" "$fad" android --dry > /dev/null 2>&1
check "local-fad: --dry with no channel means dev, upload:false, no Firebase key read" "tail -1 $W/bundle-calls | grep -qF '|exec fastlane android firebase env:dev upload:false|' && tail -1 $W/bundle-calls | grep -q '||\$'"
PATH="$W/fadfake:$PATH" "$fad" android stagnig > /dev/null 2>&1; ucr=$?
check "local-fad: an unknown channel exits 2 before any lane" "[ $ucr -eq 2 ] && [ \$(wc -l < $W/bundle-calls) -eq $(( n0 + 1 )) ]"
PATH="$W/fadfake:$PATH" "$fad" sync-devices --dry > /dev/null 2>&1; src=$?; n1=$(wc -l < "$W/bundle-calls")
check "local-fad: sync-devices --dry stops with exit 2 before any lane" "[ $src -eq 2 ] && [ \$(( $n1 - $n0 )) -eq 1 ]"
env "$(tr '[:lower:]-' '[:upper:]_' <<< "$slug")_REPO=$W/elsewhere" PATH="$W/fadfake:$PATH" "$fad" android dev --dry > /dev/null 2>&1
check "local-fad: <SLUG>_REPO builds another checkout" "tail -1 $W/bundle-calls | grep -qF \"\$(cd $W/elsewhere/$REL && pwd)|\""
echo 'echo mine' > "$fad"; MR_BIN_DIR="$W/fadbin" bash "$S/local-fad.sh" "$R" > /dev/null 2>&1; frc=$?
check "local-fad: refuses a file it did not write (exit 3), --force replaces it and keeps a dated .bak" "[ $frc -eq 3 ] && grep -q 'echo mine' \"$fad\" && MR_BIN_DIR=$W/fadbin bash $S/local-fad.sh $R --force && grep -q 'written by mobile:mobile-release-connect' \"$fad\" && grep -q 'echo mine' \"$fad\".bak.*"
cp "$fad" "$W/fad.keep"; echo 'echo mine' > "$fad"; lf3="$(MR_BIN_DIR="$W/fadbin" bash "$S/local-fad.sh" "$R" 2>&1)"; cp "$W/fad.keep" "$fad"
check "local-fad: Keychain TODO lines print even on exit 3" "grep -q '^TODO  Keychain ASC_KEY_ID' <<< \"\$lf3\" && grep -q 'not written by this script' <<< \"\$lf3\""
grep -v 'android-keys/' "$W/RELEASE.md.orig" > "$MOBILE/RELEASE.md"
MR_REPO=acme/9my.app MR_BIN_DIR="$W/dotbin" bash "$S/local-fad.sh" "$R" > /dev/null 2>&1; cp "$W/RELEASE.md.orig" "$MOBILE/RELEASE.md"
git -C "$R" remote set-url origin https://github.com/acme/fromorigin.git 2> /dev/null || git -C "$R" remote add origin https://github.com/acme/fromorigin.git
(cd "$W" && env -u MR_REPO FAKE_NO_REMOTE=1 MR_BIN_DIR="$W/obin" bash "$S/local-fad.sh" "$R" > /dev/null 2>&1)
check "local-fad: names the Keychain account from ROOT's origin when gh cannot see the repo" "grep -q '^ACCOUNT=\"acme/fromorigin\"' $W/obin/*-fad"
check "local-fad: a repo name with a dot or a leading digit still gives a valid <SLUG>_REPO" "bash -n $W/dotbin/9my.app-fad && grep -q '\${_9MY_APP_REPO:-' $W/dotbin/9my.app-fad"

exit $fail
