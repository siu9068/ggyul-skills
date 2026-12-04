#!/usr/bin/env bash
# {{SLUG}} 앱을 지금 바로 Firebase App Distribution 에 올린다 (nightly 를 기다리지 않음).
# 비밀값은 키체인 mobile-release/{{GH_REPO}}/* 에서 읽고, 서비스 계정 키는 실행하는 동안만 임시 파일로 둔다.
#
{{USAGE}}
#   끝에 --dry 를 붙이면 업로드 없이 빌드와 서명만 확인한다.
#   {{REPO_ENV}}=<경로> 로 다른 체크아웃(워크트리)을 빌드한다. 기본은 아래 REPO.
# written by mobile:mobile-release-connect (scripts/local-fad.sh); 다시 돌리면 덮어쓴다.
set -euo pipefail

REPO="${{{REPO_ENV}}:-{{ROOT}}}"
ACCOUNT="{{GH_REPO}}"
kc() { security find-generic-password -a "$ACCOUNT" -s "mobile-release/$ACCOUNT/$1" -w; }

cmd=${1:-}; shift || true
chan=dev; extra=()
for a in "$@"; do case "$a" in --dry) extra+=(upload:false) ;; *) chan="$a" ;; esac; done
case "$cmd" in {{COMMANDS}}) ;; *) sed -n '2,/^# written by/p' "$0" | sed '$d' >&2; exit 2 ;; esac
# sync-devices 는 Apple 에 기기를 등록하고 프로파일을 다시 만든다. 미리 보기가 없으니 --dry 면 멈춘다.
if [ "$cmd" = sync-devices ] && [ ${#extra[@]} -gt 0 ]; then echo "sync-devices 에는 --dry 가 없다" >&2; exit 2; fi
case "$cmd:$chan" in {{CHANNELS}}sync-devices:*) ;; *) echo "채널을 모른다: $chan" >&2; exit 2 ;; esac

# --dry 는 업로드하지 않으니 Firebase 키 없이도 돈다 (WIF 구성처럼 이 맥에 키가 없을 때).
if [ ${#extra[@]} -eq 0 ]; then
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  kc FIREBASE_SERVICE_ACCOUNT_JSON_BASE64 | base64 -d > "$tmp/firebase-sa.json"
  chmod 600 "$tmp/firebase-sa.json"
  export GOOGLE_APPLICATION_CREDENTIALS="$tmp/firebase-sa.json"
fi

if command -v rbenv > /dev/null; then eval "$(rbenv init - bash)"; fi
export LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8 FASTLANE_SKIP_UPDATE_CHECK=1 FASTLANE_HIDE_CHANGELOG=1 FASTLANE_OPT_OUT_USAGE=1
cd "$REPO/{{MOBILE_REL}}"

ios_env() {
  export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
  MATCH_PASSWORD=$(kc MATCH_PASSWORD); export MATCH_PASSWORD
  # 없으면 git 자격 증명(ssh, credential helper)으로 match 저장소를 읽는다.
  if auth=$(kc MATCH_GIT_BASIC_AUTHORIZATION 2> /dev/null); then export MATCH_GIT_BASIC_AUTHORIZATION="$auth"; fi
}

case "$cmd" in
  android)
    export JAVA_HOME="${JAVA_HOME:-$(/usr/libexec/java_home -v 21)}"
    export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
    export ANDROID_KEYSTORE_PATH="{{KEYSTORE}}"
    ANDROID_KEYSTORE_PASSWORD=$(kc ANDROID_KEYSTORE_PASSWORD); export ANDROID_KEYSTORE_PASSWORD
    ANDROID_KEY_PASSWORD=$(kc ANDROID_KEY_PASSWORD); export ANDROID_KEY_PASSWORD
    ANDROID_KEY_ALIAS=$(kc ANDROID_KEY_ALIAS 2> /dev/null || echo upload); export ANDROID_KEY_ALIAS
    bundle exec fastlane android firebase "env:$chan" ${extra[@]+"${extra[@]}"}
    ;;
  ios)
    ios_env
    bundle exec fastlane ios firebase "envs:$chan" ${extra[@]+"${extra[@]}"}
    ;;
  sync-devices)
    ios_env
    ASC_KEY_ID=$(kc ASC_KEY_ID); export ASC_KEY_ID
    ASC_ISSUER_ID=$(kc ASC_ISSUER_ID); export ASC_ISSUER_ID
    ASC_KEY_P8_BASE64=$(kc ASC_KEY_P8_BASE64); export ASC_KEY_P8_BASE64
    bundle exec fastlane ios sync_devices
    ;;
esac
