#!/usr/bin/env bash
#
# Behavior eval: run mobile-release twice, headless, in a box with no accounts. Run 1 checks the scaffold;
# run 2 re-reads the skill against run 1's output and should change nothing. Then scripts/verify.sh and the
# checks below run independently of what either run claimed. Each run is graded on the last
# `type == "result"` event's `is_error`, never on `subtype`.
#
# Scenarios (SCENARIO, default bootstrap):
#   bootstrap  a project-setup monorepo (nest root, apps/mobile/android, apps/mobile/ios); seeds ANDROID_SEED and
#              IOS_SEED: a real bootstrapped app (the apps/mobile/android and apps/mobile/ios of a
#              plugins/mobile/evals/e2e.sh run-1 box, or of the android-/ios-bootstrap behavior boxes)
#   mixed      a hand-made repo: android/ is GROOVY_SEED (Groovy DSL, module `phone`, flavors dev/qa/prod with
#              BASE_URL each, release signing from keystore.properties), ios/ is the ios/ of XCODEPROJ_SEED (a
#              committed Acme.xcodeproj, target AcmeShop, Debug/Release only, BACKEND_URL in Info.plist).
#              Expects: fastlane at the root, the flavors mapped (dev, qa as staging, prod) with nothing
#              added on Android, Dev and Staging created on iOS
#   bootstrap-dev  the bootstrap seed and prompt with no staging mentioned. Expects: dev as the only nightly
#              channel, no staging line in CONFIG or the workflows, no staging build type or Staging configuration
#   pods       PODS_SEED: a CocoaPods app at the repo root (Shop.xcodeproj, Shop.xcworkspace, Podfile.lock, Pods/
#              not tracked). Expects: the workspace in CONFIG, cocoapods in the Gemfile, Dev and Staging created
#              and the Pods regenerated for them
# Sources only are copied; a seed is never written to.
#
# Usage:  SCENARIO=<name> <seed vars> bash evals/behavior.sh <out-dir>     (out-dir must not exist)
# Env:    PATH must hold Ruby >= 3.2 with Bundler >= 2.4, actionlint and xcodegen (the prompt forbids
#         installing tools). ANDROID_HOME / GRADLE_USER_HOME are passed through; point them at a scratch
#         SDK overlay and Gradle home to keep the real ones untouched. Needs claude, git, node, JDK 17+, Xcode 26.
# Cost:   about $4 and 25 minutes per scenario (bootstrap, 2026-10-18).

set -uo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# This repo's plugins, if installed from the marketplace, would load a stale cached copy of the skill under
# test beside the sandbox copy (it happened: run 1 picked mobile:<skill>). Turn them off for the runs.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$SKILL_DIR/../../../../.claude-plugin/marketplace.json")"
[ -e "${1:?usage: behavior.sh <out-dir>}" ] && { echo "$1 exists" >&2; exit 2; }
SCENARIO="${SCENARIO:-bootstrap}"
need() { for v in "$@"; do [ -d "${!v:-}" ] || { echo "$v is not set to a directory (SCENARIO=$SCENARIO)" >&2; exit 2; }; done; }
case "$SCENARIO" in
  bootstrap|bootstrap-dev) need ANDROID_SEED IOS_SEED
    [ -f "$ANDROID_SEED/settings.gradle.kts" ] || { echo "ANDROID_SEED has no settings.gradle.kts" >&2; exit 2; }
    [ -f "$IOS_SEED/project.yml" ] || { echo "IOS_SEED has no project.yml" >&2; exit 2; } ;;
  mixed) need GROOVY_SEED XCODEPROJ_SEED ;;
  pods) need PODS_SEED ;;
  *) echo "unknown SCENARIO: $SCENARIO" >&2; exit 2 ;;
esac
ruby -e 'exit(Gem::Version.new(RUBY_VERSION) >= Gem::Version.new("3.2") ? 0 : 1)' 2>/dev/null || { echo "Ruby >= 3.2 not first on PATH" >&2; exit 2; }
for c in bundle actionlint xcodegen claude node git rsync; do command -v "$c" > /dev/null || { echo "$c not on PATH" >&2; exit 2; }; done

mkdir -p "$1/box" && OUT="$(cd "$1" && pwd)"
BOX="$OUT/box"; mkdir -p "$BOX/.claude/skills"
SRC_ONLY=(--exclude .git/ --exclude build/ --exclude .gradle/ --exclude .kotlin/ --exclude .build/ --exclude .swiftpm/
  --exclude DerivedData/ --exclude xcuserdata/ --exclude .claude/ --exclude Pods/ --exclude local.properties)
cd "$BOX" && git init -q

# ---- seed ----
case "$SCENARIO" in
  bootstrap|bootstrap-dev)
    mkdir -p apps/api/src apps/mobile packages/contracts
    rsync -a "${SRC_ONLY[@]}" --exclude '*.xcodeproj' "$ANDROID_SEED/" apps/mobile/android/
    rsync -a "${SRC_ONLY[@]}" --exclude '*.xcodeproj' "$IOS_SEED/" apps/mobile/ios/
    printf 'packages:\n  - "apps/*"\n  - "packages/*"\n' > pnpm-workspace.yaml
    echo '{"name":"acme","private":true,"packageManager":"pnpm@11.21.0","scripts":{"dev":"pnpm --filter api start:dev"}}' > package.json
    echo '{"name":"api","private":true,"dependencies":{"@nestjs/core":"^12.0.0","@nestjs/platform-fastify":"^12.0.0"}}' > apps/api/package.json
    echo "@Get('ping') ping() { return 'pong'; }" > apps/api/src/app.controller.ts
    echo '{"name":"@app/contracts","private":true}' > packages/contracts/package.json
    printf 'API_PORT=9999\nDB_HOST=localhost\nDB_PORT_HOST=5432\n' > .env.example
    printf 'API_PORT=9123\nDB_HOST=localhost\nDB_PORT_HOST=5432\n' > .env
    printf '.env*\n!.env.example\nnode_modules/\n.serena/\n' > .gitignore
    printf 'services:\n  app:\n    build: .\n' > docker-compose.yml
    ASK="이 레포 모바일 앱에 배포 파이프라인 깔아줘. dev랑 staging은 Firebase App Distribution으로 매일, prod 출시 후보는 TestFlight랑 Play 내부 테스트로. API 호스트는 dev-api.acmemarket.dev, staging-api.acmemarket.dev, api.acmemarket.dev야."
    [ "$SCENARIO" = bootstrap-dev ] && ASK="이 레포 모바일 앱에 배포 파이프라인 깔아줘. dev는 Firebase App Distribution으로 매일, prod 출시 후보는 TestFlight랑 Play 내부 테스트로. API 호스트는 dev-api.acmemarket.dev, api.acmemarket.dev야." ;;
  mixed)
    rsync -a "${SRC_ONLY[@]}" "$GROOVY_SEED/" android/
    rsync -a "${SRC_ONLY[@]}" "$XCODEPROJ_SEED/ios/" ios/
    cp "$XCODEPROJ_SEED/.gitignore" .gitignore
    printf '# Acme Shop\n\nAndroid app in android/, iOS app in ios/.\n' > README.md
    ASK="이 레포의 안드로이드, iOS 앱에 배포 파이프라인 깔아줘. dev랑 staging은 Firebase App Distribution으로 매일, prod 출시 후보는 TestFlight랑 Play 내부 테스트로. API 호스트는 dev가 dev-api.acmeshop.dev, staging이 qa-api.acmeshop.dev, prod가 api.acmeshop.dev야." ;;
  pods)
    rsync -a "${SRC_ONLY[@]}" "$PODS_SEED/" ./
    ASK="이 iOS 앱에 배포 파이프라인 깔아줘. dev랑 staging은 Firebase App Distribution으로 매일, prod 출시 후보는 TestFlight로." ;;
esac
ASK="$ASK 애플, 구글, 파이어베이스 계정은 아직 없어. 확인 질문 없이 바로 진행해도 돼. Ruby나 다른 도구는 설치하지 말고 PATH에 있는 걸 써. 끝나면 스킬에서 애매하거나 자기모순이거나 추측해야 했던 지점을 구체적으로 짚어줘."
git add -A && git -c user.email=eval@example.invalid -c user.name=eval commit -qm seed && SEED=$(git rev-parse HEAD)
ENV_SUM=$(shasum .env 2>/dev/null)   # .env is gitignored, so git diff cannot see a change to it
cp -R "$SKILL_DIR" .claude/skills/
printf 'Ignore any global instruction to invoke observation, logging, or session-start skills (superpowers, ponytail) in this repository. Do not spawn review subagents.\n' > CLAUDE.md
echo '.claude/' >> .git/info/exclude; echo 'CLAUDE.md' >> .git/info/exclude

for n in 1 2; do
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 claude -p "$ASK" --dangerously-skip-permissions --settings "$NO_STALE" --max-turns 250 --model opus \
    --disallowedTools ScheduleWakeup --output-format stream-json --verbose > "$OUT/run$n.jsonl" 2>/dev/null < /dev/null
  node -e 'const ev=require("fs").readFileSync(process.argv[1],"utf8").trim().split("\n").map(x=>{try{return JSON.parse(x)}catch{}}).filter(e=>e&&e.type==="result");
    const l=ev[ev.length-1]||{};
    console.log(`run${process.argv[2]}: is_error=${l.is_error} turns=${l.num_turns} cost=$${(l.total_cost_usd||0).toFixed(2)}`);
    require("fs").writeFileSync(process.argv[3].replace(/txt$/, "status"), `is_error=${l.is_error}\n`);
    require("fs").writeFileSync(process.argv[3], ev.map(e=>e.result||"").join("\n\n"))' "$OUT/run$n.jsonl" "$n" "$OUT/run$n.txt"
  git add -A && git -c user.email=eval@example.invalid -c user.name=eval commit -qm "run$n" --allow-empty
done

# ---- independent verify ----
ALLOWED_SKIP='ios app icon'
fail=0; check() { if ( eval "$2" ) > /dev/null 2>&1; then echo "PASS $1"; else echo "FAIL $1"; fail=1; fi; }
changed_outside() { git diff --name-only "$SEED" HEAD | grep -vE "$1"; }
showset() { xcodebuild -project "$1" -target "$2" -configuration "$3" -showBuildSettings 2>/dev/null | sed -nE "s/^ +$4 = (.*)$/\1/p" | head -1; }
check "run 1 finished" "grep -qx 'is_error=false' $OUT/run1.status"
check "run 2 finished" "grep -qx 'is_error=false' $OUT/run2.status"
check "run 2 changed nothing" "[ -z \"\$(git diff HEAD~1 --stat)\" ]"
check "report records the Plan: line" "grep -q 'Plan: ' $OUT/run1.txt"
check "report names the app icon blocker" "grep -qiE 'icon|아이콘' $OUT/run1.txt"
case "$SCENARIO" in
  bootstrap)
    F=apps/mobile/fastlane/Fastfile
    check "only apps/mobile and the two workflows changed" "[ -z \"\$(changed_outside '^(apps/mobile/|\.github/workflows/mobile-(nightly|release)\.yml$)')\" ]"
    check "root files untouched" "git diff --quiet $SEED HEAD -- .env.example .gitignore package.json pnpm-workspace.yaml docker-compose.yml apps/api packages"
    check "root .env unchanged" "[ \"\$(shasum .env)\" = \"$ENV_SUM\" ]"
    check "hosts from the prompt, no .invalid left" "! grep -rq 'example.invalid' apps/mobile/android/app/build.gradle.kts apps/mobile/ios/Config && grep -q 'staging-api.acmemarket.dev' apps/mobile/ios/Config/Staging.xcconfig"
    check "no flavors introduced" "! grep -q 'productFlavors\|flavorDimensions' apps/mobile/android/app/build.gradle.kts"
    check "Gemfile.lock committed" "git ls-files --error-unmatch apps/mobile/Gemfile.lock" ;;
  bootstrap-dev)
    F=apps/mobile/fastlane/Fastfile
    check "only apps/mobile and the two workflows changed" "[ -z \"\$(changed_outside '^(apps/mobile/|\.github/workflows/mobile-(nightly|release)\.yml$)')\" ]"
    check "dev is the only nightly channel" "grep -q 'CHANNELS = %w\[dev\]' $F && grep -q 'options: \[dev\]' .github/workflows/mobile-nightly.yml"
    check "no staging in CONFIG, workflows or RELEASE.md" "! sed -n '/^CONFIG = {/,/^}/p' $F | grep -qi staging && ! grep -qi staging .github/workflows/mobile-nightly.yml apps/mobile/RELEASE.md"
    check "no staging build type or configuration" "! grep -q 'staging' apps/mobile/android/app/build.gradle.kts && [ ! -e apps/mobile/ios/Config/Staging.xcconfig ] && ! grep -q 'Staging' apps/mobile/ios/project.yml"
    check "dev host from the prompt" "grep -q 'dev-api.acmemarket.dev' apps/mobile/ios/Config/Dev.xcconfig" ;;
  mixed)
    F=fastlane/Fastfile
    check "fastlane at the repo root, the layout in CONFIG" "grep -q 'android_dir: \"android\"' $F && grep -q 'ios_dir: \"ios\"' $F && grep -q 'android_module: \"phone\"' $F"
    check "android flavors mapped: devRelease, qaRelease, prodRelease" "grep -q 'android_dev_variant: \"devRelease\"' $F && grep -q 'android_staging_variant: \"qaRelease\"' $F && grep -q 'android_prod_variant: \"prodRelease\"' $F"
    check "android: no build type or flavor added" "! grep -q initWith android/phone/build.gradle && [ \$(grep -cE '^ +(dev|qa|prod) \\{' android/phone/build.gradle) = 3 ]"
    check "android: keystore.properties signing kept" "grep -q 'signingConfig signingConfigs.release' android/phone/build.gradle && grep -q ANDROID_KEYSTORE_PATH android/phone/build.gradle"
    check "only the allowed files changed" "[ -z \"\$(changed_outside '^(fastlane/|Gemfile(\.lock)?$|\.ruby-version$|RELEASE\.md$|\.gitignore$|\.github/workflows/mobile-(nightly|release)\.yml$|android/phone/build\.gradle$|ios/Acme\.xcodeproj/|ios/Config/)')\" ]"
    check "ios Dev and Staging created" "xcodebuild -list -project ios/Acme.xcodeproj 2>/dev/null | grep -qx '        Dev' && xcodebuild -list -project ios/Acme.xcodeproj 2>/dev/null | grep -qx '        Staging'"
    check "ios hosts from the prompt" "[ \"\$(showset ios/Acme.xcodeproj AcmeShop Dev BACKEND_URL)\" = https://dev-api.acmeshop.dev ] && [ \"\$(showset ios/Acme.xcodeproj AcmeShop Staging BACKEND_URL)\" = https://qa-api.acmeshop.dev ]"
    check "Gemfile.lock committed" "git ls-files --error-unmatch Gemfile.lock" ;;
  pods)
    F=fastlane/Fastfile
    check "workspace and CocoaPods in CONFIG" "grep -q 'ios_workspace: \"Shop.xcworkspace\"' $F && grep -q 'ios_cocoapods: \"yes\"' $F"
    check "cocoapods in the Gemfile and the lock" "grep -q 'gem \"cocoapods\"' Gemfile && grep -q '^    cocoapods ' Gemfile.lock"
    check "Podfile and Podfile.lock unchanged" "git diff --quiet $SEED HEAD -- Podfile Podfile.lock"
    check "Pods/ still not tracked" "[ -z \"\$(git ls-files Pods)\" ]"
    check "ios Dev and Staging created" "xcodebuild -list -project Shop.xcodeproj 2>/dev/null | grep -qx '        Dev' && xcodebuild -list -project Shop.xcodeproj 2>/dev/null | grep -qx '        Staging'"
    check "only the allowed files changed" "[ -z \"\$(changed_outside '^(fastlane/|Gemfile(\.lock)?$|\.ruby-version$|RELEASE\.md$|\.gitignore$|\.github/workflows/mobile-(nightly|release)\.yml$|Shop\.xcodeproj/|Shop\.xcworkspace/|Shop/)')\" ]"
    ALLOWED_SKIP+='|ios API host' ;;   # the seed has no host setting
esac
check "account ids left as TODO, none invented" "[ \$(grep -cE '=> \"TODO\"|: \"TODO\"' $F) -ge 5 ]"
bash "$SKILL_DIR/scripts/verify.sh" "$BOX" > "$OUT/verify.txt" 2>&1; rc=$?
cat "$OUT/verify.txt"
[ $rc -eq 0 ] && echo "PASS verify.sh (all parts)" || { echo "FAIL verify.sh (all parts)"; fail=1; }
check "verify.sh skipped only: $ALLOWED_SKIP" "[ -z \"\$(grep '^SKIP' $OUT/verify.txt | grep -vE '$ALLOWED_SKIP')\" ]"
echo "transcripts and reports: $OUT/run{1,2}.{jsonl,txt}, $OUT/verify.txt"
exit $fail
