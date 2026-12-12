#!/usr/bin/env bash
# Builds the debug app, installs it on a running device or a booted emulator, and launches it.
# Usage: scripts/run.sh [avd-name]
#   AVD=<name>             emulator to boot when no device is connected (default: the first AVD)
#   ANDROID_SERIAL=<id>    target this connected device instead of picking one
set -euo pipefail
# Look up the current LTS only during an explicit new-project preflight.
project_jdk() {
  local root=$1 lookup=$2 daemon app pin
  daemon="$root/gradle/gradle-daemon-jvm.properties"
  app="$root/app/build.gradle.kts"
  if [ -f "$daemon" ]; then
    pin=$(sed -nE 's/^toolchainVersion[[:space:]]*=[[:space:]]*([0-9]+).*/\1/p' "$daemon")
  elif [ -f "$root/.java-version" ]; then
    pin=$(sed -nE '1s/^([0-9]+)(\..*)?$/\1/p' "$root/.java-version")
  elif [ -f "$app" ]; then
    pin=$(sed -nE 's/^[[:space:]]*targetCompatibility[[:space:]]*=[[:space:]]*JavaVersion.VERSION_([0-9]+).*/\1/p' "$app")
  elif [ "$lookup" = true ]; then
    pin=$(curl -fsSL --max-time 15 https://api.adoptium.net/v3/info/available_releases |
      sed -nE 's/.*"most_recent_lts"[[:space:]]*:[[:space:]]*([0-9]+).*/\1/p')
  else
    return 1
  fi
  case "$pin" in ""|*[!0-9]*) return 1 ;; esac
  echo "$pin"
}
if [ "${1:-}" = --resolve-jdk ]; then
  project_jdk "${2:-.}" true || { echo "Check the project toolchain or Adoptium LTS metadata." >&2; exit 1; }
  exit
fi
cd "$(dirname "$0")/.."
# Preflight and the installed launcher use the same JDK search.
find_jdk() {
  local h
  for h in "${JAVA_HOME:-}" "$(/usr/libexec/java_home -v "$1" 2>/dev/null)" \
    "$(brew --prefix "openjdk@$1" 2>/dev/null)/libexec/openjdk.jdk/Contents/Home" \
    "$(java -XshowSettings:properties -version 2>&1 | sed -n 's/^ *java\.home = //p')"; do
    [ -n "$h" ] && [ -x "$h/bin/javac" ] || continue
    case "$("$h/bin/java" -version 2>&1)" in *"version \"$1\""* | *"version \"$1."*) echo "$h"; return 0 ;; esac
  done
  return 1
}
if [ "${1:-}" = --jdk-home ]; then
  find_jdk "${2:?expected JDK major}"
  exit
fi
if ! major=$(project_jdk . false) || ! JAVA_HOME=$(find_jdk "$major"); then
  echo "Check the project's JDK pin and installation." >&2
  exit 1
fi
export JAVA_HOME
mkdir -p build

sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
if [ -z "$sdk" ] && [ -f local.properties ]; then sdk=$(sed -n 's/^sdk\.dir=//p' local.properties); fi
if [ -z "$sdk" ]; then sdk="$HOME/Library/Android/sdk"; fi
adb="$sdk/platform-tools/adb"
emulator="$sdk/emulator/emulator"
if [ ! -x "$adb" ]; then echo "adb not found under $sdk; set ANDROID_HOME" >&2; exit 1; fi
"$adb" start-server >/dev/null 2>&1

serial="${ANDROID_SERIAL:-$("$adb" devices | awk 'NR > 1 && $2 == "device" && !s { s = $1 } END { print s }')}"
if [ -z "$serial" ]; then
  [ -x "$emulator" ] || { echo "No connected device and no emulator under $sdk" >&2; exit 1; }
  avd="${1:-${AVD:-$("$emulator" -list-avds 2>/dev/null | sed -n 1p)}}"
  if [ -z "$avd" ]; then
    echo "No AVD found. Create one in Android Studio (Device Manager) or with avdmanager." >&2
    exit 1
  fi
  port=5554
  while "$adb" devices | grep "^emulator-$port" >/dev/null; do port=$((port + 2)); done
  serial="emulator-$port"
  echo "Booting $avd as $serial (log: build/emulator.log)"
  nohup "$emulator" -avd "$avd" -port "$port" > build/emulator.log 2>&1 &
  emu_pid=$!
  booted=""
  for _ in $(seq 150); do
    if [ "$("$adb" -s "$serial" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then booted=1; break; fi
    if ! kill -0 "$emu_pid" 2>/dev/null; then echo "Emulator exited:" >&2; tail -20 build/emulator.log >&2; exit 1; fi
    sleep 2
  done
  if [ -z "$booted" ]; then echo "Emulator did not finish booting in 5 minutes (build/emulator.log)" >&2; exit 1; fi
fi
case "$serial" in
  emulator-*) ;;
  *) echo "Note: $serial is a physical device; the debug build calls 10.0.2.2, which only an emulator reaches." \
       "Run 'adb reverse tcp:<API_PORT> tcp:<API_PORT>' and rebuild with -PapiBaseUrl=http://localhost:<API_PORT>/." ;;
esac

echo "Building and installing on $serial (log: build/run-install.log)"
if ! ANDROID_SERIAL="$serial" ./gradlew installDebug > build/run-install.log 2>&1; then
  tail -30 build/run-install.log >&2
  exit 1
fi

url=$(find app/build/generated -name BuildConfig.java -path '*debug*' -exec sed -n 's/.*API_BASE_URL = "\(.*\)";/\1/p' {} + | head -1)
if ! curl -fsS -m 2 "${url/10.0.2.2/localhost}ping" >/dev/null 2>&1; then
  echo "Warning: nothing answers ${url/10.0.2.2/localhost}ping on this machine; the app will show Offline until the backend runs."
fi

app_id=$(sed -n 's/^[[:space:]]*applicationId = "\(.*\)"/\1/p' app/build.gradle.kts | head -1)
activity=$("$adb" -s "$serial" shell cmd package resolve-activity --brief -c android.intent.category.LAUNCHER "$app_id" | tr -d '\r' | tail -1)
"$adb" -s "$serial" shell am start -n "$activity" >/dev/null
echo "Launched $activity on $serial (API $url)"
