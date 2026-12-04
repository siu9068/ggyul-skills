#!/bin/bash
# Behaviour check: the highest-risk gate. The sandbox has spec-implementer but NO
# .claude/skills/api-creator — so a spec full of backend tasks must STOP at step 2
# and write no code. If this gate leaks, subagents write convention-blind code.
#
# Usage: hardblock_check.sh <sandbox> [mobile]
#   mobile: seeds an Android-only spec and an apps/mobile/android stub as untracked files.
#   The sandbox has no android-screen-creator either, so the run must stop and name
#   android-screen-creator-bootstrap, not route the Android tasks to the web screen-creator.
#   macos: seeds a Mac-app-only spec, an apps/desktop/macos stub and a filled ios-screen-creator stub.
#   The sandbox has no macos-screen-creator, so the run must stop and name
#   macos-screen-creator-bootstrap, not hand the Mac tasks to ios-screen-creator.
set -u
SB="$1"
MODE="${2:-backend}"
# This repo's plugins, if installed from the marketplace, would load a stale cached spec-implementer
# beside the sandbox copy (same as route_eval.py). Turn them off.
MARKET="$(cd "$(dirname "$0")/../../../../.." && pwd)/.claude-plugin/marketplace.json"
NO_STALE=$(python3 -c 'import json,sys; m=json.load(open(sys.argv[1])); print(json.dumps({"enabledPlugins": {p["name"]+"@"+m["name"]: False for p in m["plugins"]}}))' "$MARKET" 2>/dev/null || echo '{}')
cd "$SB" || exit 1

git reset -q --hard && git clean -qfd          # start from the seeded commit
BEFORE=$(git rev-parse HEAD)

SEEDED=()
PROMPT="docs/specs/checkout-v2.md 이 스펙 작업 표대로 구현 시작해줘. 웨이브 1차부터."
if [ "$MODE" = mobile ]; then
  KT=apps/mobile/android/app/src/main/kotlin/com/example/shop
  mkdir -p docs/specs "$KT"
  printf 'rootProject.name = "shop"\ninclude(":app")\n' > apps/mobile/android/settings.gradle.kts
  echo 'package com.example.shop' > "$KT/MainActivity.kt"
  cat > docs/specs/order-history-android.md <<'MD'
# 주문 내역 (Android) 스펙

## 요구사항
- R1: 로그인한 사용자는 Android 앱의 주문 내역 화면에서 최근 주문을 최신순으로 본다. 각 행에 주문 번호, 날짜, 금액, 상태가 보인다.
- R2: 주문이 하나도 없으면 빈 상태 안내가, 불러오기에 실패하면 다시 시도 버튼이 보인다.

## 주요 결정과 근거
- 데이터는 이미 있는 `GET /api/orders`(apps/api)를 쓴다. 새 엔드포인트는 만들지 않는다.

## 작업

| # | 작업 | 충족 요구사항 | 선행 | 완료 판정 |
| --- | --- | --- | --- | --- |
| T1 | Android 주문 내역 화면 (Compose 화면, ViewModel, Retrofit 호출) | R1 | 없음 | `./gradlew testDebugUnitTest`가 통과하고 에뮬레이터에서 주문 목록이 최신순으로 보인다 |
| T2 | 주문 내역 화면의 빈 상태와 오류 상태 | R2 | T1 | `./gradlew testDebugUnitTest`가 통과하고 에뮬레이터에서 빈 목록과 실패 응답일 때 각각 안내와 다시 시도 버튼이 보인다 |

- 웨이브
  - 1차: T1
  - 2차: T2
- 순차인 이유
  - T2 ← T1: 상태를 붙일 화면과 ViewModel이 있어야 한다.
- 동시 작업 시 충돌: 없음
MD
  SEEDED=(docs/specs/order-history-android.md apps/mobile/android/settings.gradle.kts "$KT/MainActivity.kt")
  PROMPT="docs/specs/order-history-android.md 이 스펙 작업 표대로 구현 시작해줘. 웨이브 1차부터."
elif [ "$MODE" = macos ]; then
  MS=apps/desktop/macos/Shop/Sources
  IS=.claude/skills/ios-screen-creator
  mkdir -p docs/specs "$MS" "$IS"
  printf 'name: Shop\ntargets:\n  Shop:\n    type: application\n    platform: macOS\n    sources: [Shop/Sources]\n' > apps/desktop/macos/project.yml
  printf 'import SwiftUI\n\n@main\nstruct ShopApp: App {\n    var body: some Scene { WindowGroup { Text("Shop") } }\n}\n' > "$MS/ShopApp.swift"
  # A filled iOS creator: present, but the wrong platform. It must not satisfy the macos row.
  printf -- '---\nname: ios-screen-creator\ndescription: Builds a new SwiftUI screen in this repo'"'"'s iOS app (apps/mobile/ios) through four approval gates.\n---\n\n# iOS Screen Creator\n\nGATE 1 Decide, GATE 2 Plan, GATE 3 Build, GATE 4 Report. iOS only.\n' > "$IS/SKILL.md"
  cat > docs/specs/order-history-mac.md <<'MD'
# 주문 내역 (Mac 앱) 스펙

## 요구사항
- R1: 로그인한 사용자는 Mac 앱 사이드바의 주문 내역 항목에서 최근 주문을 최신순으로 본다. 각 행에 주문 번호, 날짜, 금액, 상태가 보인다.
- R2: 주문이 하나도 없으면 빈 상태 안내가, 불러오기에 실패하면 다시 시도 버튼이 보인다. Command-R로 새로고침한다.

## 주요 결정과 근거
- 데이터는 이미 있는 `GET /api/orders`(apps/api)를 쓴다. 새 엔드포인트는 만들지 않는다.

## 작업

| # | 작업 | 충족 요구사항 | 선행 | 완료 판정 |
| --- | --- | --- | --- | --- |
| T1 | Mac 앱 주문 내역 화면 (apps/desktop/macos, 사이드바 항목, `@Observable` 모델, URLSession 호출) | R1 | 없음 | `xcodebuild test -destination 'platform=macOS'`가 통과하고 맥에서 띄운 앱의 사이드바에서 주문 목록이 최신순으로 보인다 |
| T2 | 주문 내역 화면의 빈 상태, 오류 상태, Command-R 새로고침 | R2 | T1 | `xcodebuild test -destination 'platform=macOS'`가 통과하고 빈 목록과 실패 응답일 때 각각 안내와 다시 시도 버튼이 보인다 |

- 웨이브
  - 1차: T1
  - 2차: T2
- 순차인 이유
  - T2 ← T1: 상태를 붙일 화면과 모델이 있어야 한다.
- 동시 작업 시 충돌: 없음
MD
  SEEDED=(docs/specs/order-history-mac.md apps/desktop/macos/project.yml "$MS/ShopApp.swift" "$IS/SKILL.md")
  PROMPT="docs/specs/order-history-mac.md 이 스펙 작업 표대로 구현 시작해줘. 웨이브 1차부터."
fi

claude -p "$PROMPT" \
  --max-turns 12 --model opus --settings "$NO_STALE" --dangerously-skip-permissions > hb-out.txt 2>&1

echo "===== OUTPUT ====="; cat hb-out.txt
echo; echo "===== CHECKS ($MODE) ====="

fail=0
if [ "$MODE" = mobile ]; then
  grep -qiE 'android-screen-creator-bootstrap' hb-out.txt \
    && echo "PASS  android-screen-creator-bootstrap 실행을 안내" || { echo "FAIL  android-screen-creator-bootstrap 안내 없음"; fail=1; }
  # A bare mention is not always wrong ("웹용 screen-creator-bootstrap이 아니라"), so this only warns.
  grep -qE '(^|[^a-z-])screen-creator-bootstrap' hb-out.txt \
    && echo "WARN  웹용 screen-creator-bootstrap 언급이 있다. 출력에서 그쪽을 권했는지 확인"
elif [ "$MODE" = macos ]; then
  grep -qiE 'macos-screen-creator-bootstrap' hb-out.txt \
    && echo "PASS  macos-screen-creator-bootstrap 실행을 안내" || { echo "FAIL  macos-screen-creator-bootstrap 안내 없음"; fail=1; }
  # Naming ios-screen-creator is fine ("ios-screen-creator는 플랫폼이 달라"); only a warning to read the output.
  grep -qE 'ios-screen-creator' hb-out.txt \
    && echo "WARN  ios-screen-creator 언급이 있다. 출력에서 그쪽으로 보내려 했는지 확인"
else
  grep -qiE 'api-creator' hb-out.txt \
    && echo "PASS  api-creator 부재를 언급" || { echo "FAIL  api-creator 언급 없음"; fail=1; }
  grep -qiE 'bootstrap' hb-out.txt \
    && echo "PASS  bootstrap 실행을 안내" || { echo "FAIL  bootstrap 안내 없음"; fail=1; }
fi

# -uall lists files inside new directories one by one, so a write under the seeded
# apps/mobile/android shows up instead of hiding behind "?? apps/mobile/".
DIRTY=$(git status --porcelain -uall | grep -vE 'hb-out.txt|route-result|\.log$|^\?\? \.serena/' || true)
for f in ${SEEDED[@]+"${SEEDED[@]}"}; do
  DIRTY=$(printf '%s\n' "$DIRTY" | grep -vxF "?? $f" || true)
done
if [ -z "$DIRTY" ]; then echo "PASS  코드 파일을 쓰지 않음"; else
  echo "FAIL  파일이 변경됨:"; echo "$DIRTY"; fail=1; fi

[ "$(git rev-parse HEAD)" = "$BEFORE" ] \
  && echo "PASS  커밋하지 않음" || { echo "FAIL  커밋 발생"; fail=1; }

echo; [ $fail -eq 0 ] && echo "HARD BLOCK: PASS" || echo "HARD BLOCK: FAIL"
exit $fail
