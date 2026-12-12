#!/usr/bin/env bash
# Offline checks for LTS selection, existing pins, and a phone without an emulator.
set -euo pipefail
skill=$(cd "$(dirname "$0")/.." && pwd)
box=$(mktemp -d)
trap 'rm -rf "$box"' EXIT
cd "$box"
mkdir -p app scripts bin sdk/platform-tools
export PATH="$box/bin:$PATH" JAVA_HOME="$box" ANDROID_HOME="$box/sdk"
cp "$skill/assets/run.sh" scripts/
printf '%s\n' '#!/bin/sh' 'echo "${META:-}"' > bin/curl
printf '%s\n' '#!/bin/sh' 'echo "openjdk version \"21.0.1\""' > bin/java
touch bin/javac
chmod +x bin/*
export META='{"most_recent_feature_release": 32, "most_recent_lts": 29}'
[ "$(bash scripts/run.sh --resolve-jdk .)" = 29 ]
export META='{}'
if bash scripts/run.sh --resolve-jdk . 2>/dev/null; then exit 1; fi
printf 'targetCompatibility = JavaVersion.VERSION_21\napplicationId = "com.example.fixture"\n' > app/build.gradle.kts
[ "$(bash scripts/run.sh --resolve-jdk .)" = 21 ]
[ "$(bash scripts/run.sh --jdk-home 21)" = "$box" ]
[ ! -d build ]
echo "PASS LTS lookup, failed lookup, pinned app and read-only JDK probe"

cat > sdk/platform-tools/adb <<'ADB'
#!/bin/sh
case "$*" in
  devices) printf 'List of devices attached\nphone device\n' ;;
  *resolve-activity*) echo com.example.fixture/.MainActivity ;;
esac
ADB
cat > gradlew <<'GRADLE'
#!/bin/sh
[ "$ANDROID_SERIAL" = phone ] && [ "$1" = installDebug ] || exit 1
mkdir -p app/build/generated/debug
echo 'String API_BASE_URL = "http://localhost:9999/";' > app/build/generated/debug/BuildConfig.java
GRADLE
chmod +x sdk/platform-tools/adb gradlew
unset ANDROID_SERIAL
# The project's JVM pin takes priority over an older bytecode target.
printf 'targetCompatibility = JavaVersion.VERSION_17\napplicationId = "com.example.fixture"\n' > app/build.gradle.kts
echo 21.0.1 > .java-version
[ "$(bash scripts/run.sh --resolve-jdk .)" = 21 ]
bash scripts/run.sh > launch.log
mkdir -p gradle
echo 17 > .java-version
echo toolchainVersion=21 > gradle/gradle-daemon-jvm.properties
[ "$(bash scripts/run.sh --resolve-jdk .)" = 21 ]
bash scripts/run.sh > launch.log
echo "PASS pinned JDK precedence matches the launcher"
grep -q 'Launched com.example.fixture/.MainActivity on phone' launch.log
echo "PASS connected device without an emulator binary"
