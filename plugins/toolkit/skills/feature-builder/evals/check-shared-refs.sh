#!/bin/bash
# feature-builder/references/의 classifying.md, dispatching.md는 spec-implementer/references/ 원본의 사본이다.
# 둘이 한 글자라도 다르면 실패한다. 원본을 고쳐 커밋하면 .githooks/pre-commit이 사본을 맞추고, CI가 이 스크립트를 돌린다.
set -u
FB="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$FB/../spec-implementer/references"
[ -d "$SRC" ] || { echo "원본 없음: $SRC (feature-builder 혼자 설치된 곳에서는 비교할 것이 없다)"; exit 2; }
fail=0
for f in classifying.md dispatching.md; do
  cmp -s "$SRC/$f" "$FB/references/$f" || { echo "어긋남: $f  고치려면  cp '$SRC/$f' '$FB/references/$f'"; fail=1; }
done
[ "$fail" -eq 0 ] && echo "ok: 사본 두 개가 원본과 같다"
exit "$fail"
