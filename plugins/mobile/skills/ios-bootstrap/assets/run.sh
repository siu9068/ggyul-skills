#!/usr/bin/env bash
# Builds the Debug app for the iOS Simulator, boots a simulator if none is running, installs and launches it.
# Usage: scripts/run.sh ["device name"]     e.g. scripts/run.sh "iPhone 17 Pro"
#   SIM_UDID=<udid>          use this exact simulator
#   NO_SIMULATOR_WINDOW=1    do not open Simulator.app (the app still runs in the booted device)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .build

# xcodebuild and simctl refuse to run against the Command Line Tools.
dev_dir="${DEVELOPER_DIR:-$(xcode-select -p 2>/dev/null || true)}"
case "$dev_dir" in
  */CommandLineTools | "") dev_dir=/Applications/Xcode.app/Contents/Developer ;;
esac
if [ ! -d "$dev_dir" ]; then echo "Xcode not found at $dev_dir; set DEVELOPER_DIR" >&2; exit 1; fi
export DEVELOPER_DIR="$dev_dir"

name=$(sed -n 's/^name:[[:space:]]*//p' project.yml | head -1)
# Refresh the port only while Local.xcconfig holds sync-env's own localhost line: a hand-set device URL stays.
if grep -q '^API_BASE_URL' Config/Local.xcconfig 2>/dev/null &&
  ! grep -qE '^API_BASE_URL = http:/\$\(\)/localhost:[0-9]+$' Config/Local.xcconfig; then
  echo "Keeping the hand-set API_BASE_URL in Config/Local.xcconfig (scripts/sync-env.sh would replace it)."
else
  ./scripts/sync-env.sh >/dev/null
fi
if [ ! -f "$name.xcodeproj/project.pbxproj" ] || [ project.yml -nt "$name.xcodeproj/project.pbxproj" ]; then
  xcodegen generate --quiet
fi

# The same pick as the bootstrap's testing.md: pick <available|booted> [device name] returns, from
# that `simctl list devices` listing, the first device simctl lists (the named one, else any
# iPhone) on the newest runtime at or above the deployment target. First-listed, so the same
# Xcode always picks the same model. The name comes from this script's own first argument.
min_ios=$(sed -n 's/^[[:space:]]*iOS:[[:space:]]*"\{0,1\}\([0-9.]*\)"\{0,1\}[[:space:]]*$/\1/p' project.yml | head -1)
pick() {
  xcrun simctl list devices "$1" | awk -v want="$2" -v min="${min_ios:-0}" '
    function cmp(a, b,   x, y, i) {
      split(a, x, "."); split(b, y, ".")
      for (i = 1; i <= 3; i++) if (x[i] + 0 != y[i] + 0) return x[i] + 0 < y[i] + 0 ? -1 : 1
      return 0
    }
    /^-- iOS [0-9.]+ --/ { v = cmp($3, min) >= 0 ? $3 : ""; next }
    /^-- / { v = ""; next }
    v != "" && (want == "" ? $0 ~ /iPhone/ : index($0, "    " want " (") == 1) &&
      match($0, /\([0-9A-F-]+\)/) && (best == "" || cmp(v, best) > 0) {
      best = v; udid = substr($0, RSTART + 1, RLENGTH - 2)
    }
    END { print udid }'
}
udid="${SIM_UDID:-}"
if [ -z "$udid" ] && [ -n "${1:-}" ]; then udid=$(pick available "$1"); fi
if [ -z "$udid" ] && [ -z "${1:-}" ]; then udid=$(pick booted ""); fi
if [ -z "$udid" ] && [ -z "${1:-}" ]; then udid=$(pick available ""); fi
if [ -z "$udid" ]; then
  echo "No matching simulator. List them with: xcrun simctl list devices available" >&2
  exit 1
fi

xcrun simctl bootstatus "$udid" -b > .build/run-boot.log 2>&1 || { tail -5 .build/run-boot.log >&2; exit 1; }
if [ "${NO_SIMULATOR_WINDOW:-}" != 1 ]; then   # set by scripted checks; headless sessions just get no window
  open -a Simulator --args -CurrentDeviceUDID "$udid" 2>/dev/null || true
fi

echo "Building $name for $udid (log: .build/run-build.log)"
if ! xcodebuild -project "$name.xcodeproj" -scheme "$name" -configuration Debug -destination "id=$udid" \
  -derivedDataPath .build/DerivedData CODE_SIGNING_ALLOWED=NO build > .build/run-build.log 2>&1; then
  tail -30 .build/run-build.log >&2
  exit 1
fi

app=".build/DerivedData/Build/Products/Debug-iphonesimulator/$name.app"
bundle_id=$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$app/Info.plist")
url=$(/usr/libexec/PlistBuddy -c 'Print API_BASE_URL' "$app/Info.plist")
if ! curl -fsS -m 2 "$url/ping" >/dev/null 2>&1; then
  echo "Warning: nothing answers $url/ping; the app will show Unreachable until the backend runs."
fi

xcrun simctl install "$udid" "$app"
xcrun simctl launch "$udid" "$bundle_id" >/dev/null
echo "Launched $bundle_id on $udid (API $url)"
