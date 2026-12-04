#!/usr/bin/env bash
# Impact 블록이 첫 빈 줄 기반 추출기로도 5항 전부 읽히는지 검증한다.
# Usage: bash verify_impact_format.sh [installed-plan-index] [real-plan-sample]
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
TEMPLATES="$SKILL_DIR/references/TEMPLATES.md"
PLAN_INDEX="${1:-}"
REAL_PLAN="${2:-}"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

fail=0
ok() { echo "  PASS  $1"; }
bad() { echo "  FAIL  $1"; fail=1; }

# 사용자 추출 실패를 재현한다: 헤딩을 찾은 뒤 첫 빈 줄에서 멈춘다.
extract_impact() {
  awk '
    /^## Impact($| )/ { found=1; print "## Impact"; next }
    found && $0 == "" { exit }
    found { print }
  ' "$1"
}

assert_five_items() {
  local file="$1"
  local label="$2"
  local extracted="$TMP_DIR/extracted-$label.txt"
  extract_impact "$file" > "$extracted"

  local actual
  actual="$(sed -n '2,$p' "$extracted" | sed -E 's/^- ([^:]+):.*/\1/' | paste -sd '/' -)"
  if [ "$actual" = "Tests/Specs/Docs/Commands/Neighbors" ]; then
    ok "$label: 첫 빈 줄 전 5항 추출"
  else
    bad "$label: 기대 Tests/Specs/Docs/Commands/Neighbors, 실제 ${actual:-<empty>}"
  fi
}

# 템플릿에 복사 가능한 고정 shape가 있어야 설치 후 계획 규약이 재현된다.
awk '
  $0 == "    ## Impact" { found=1 }
  found && $0 == "" { exit }
  found { sub(/^    /, ""); print }
' "$TEMPLATES" > "$TMP_DIR/template-plan.md"
assert_five_items "$TMP_DIR/template-plan.md" "template"

if [ -n "$PLAN_INDEX" ]; then
  awk '
    $0 == "    ## Impact" { found=1 }
    found && $0 == "" { exit }
    found { sub(/^    /, ""); print }
  ' "$PLAN_INDEX" > "$TMP_DIR/installed-plan-shape.md"
  assert_five_items "$TMP_DIR/installed-plan-shape.md" "installed-index"
fi

cat > "$TMP_DIR/api-change.md" <<'EOF'
# API change sample

## Impact
- Tests: controller/service sibling specs and E2E story
- Specs: docs/spec API contract
- Docs: domain index and Swagger notes
- Commands: affected gate, then full gate
- Neighbors: controller importers and repository coupling

## Verification
Run the scoped test.
EOF

cat > "$TMP_DIR/docs-only.md" <<'EOF'
# Docs-only sample

## Impact
- Tests: none; no executable behavior changed
- Specs: none; product contract unchanged
- Docs: nearest README index
- Commands: markdown format check only
- Neighbors: inbound links to the renamed document

## Verification
Check links.
EOF

assert_five_items "$TMP_DIR/api-change.md" "sample-api-change"
assert_five_items "$TMP_DIR/docs-only.md" "sample-docs-only"

if [ -n "$REAL_PLAN" ]; then
  assert_five_items "$REAL_PLAN" "real-plan"
fi

echo
if [ "$fail" -eq 0 ]; then
  echo "IMPACT FORMAT: ALL PASSED"
else
  echo "IMPACT FORMAT: FAILURES PRESENT"
fi
exit "$fail"
