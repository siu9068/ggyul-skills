#!/usr/bin/env bash
# Builds the behavior-eval fixture repo at $1: a tiny Node library with one util and its test.
# The feature request lands in the `기타` classification, so feature-builder needs no
# api-creator / screen-creator and the run measures the Jira wiring, not a stack bootstrap.
set -euo pipefail
dest="$1"
mkdir -p "$dest/src" "$dest/test"
cat > "$dest/package.json" <<'JSON'
{ "name": "text-utils", "version": "0.1.0", "type": "module", "private": true,
  "scripts": { "test": "node --test" } }
JSON
cat > "$dest/src/strings.js" <<'JS'
export function capitalize(s) {
  if (typeof s !== "string" || s.length === 0) return "";
  return s[0].toUpperCase() + s.slice(1);
}
JS
cat > "$dest/test/strings.test.js" <<'JS'
import { test } from "node:test";
import assert from "node:assert/strict";
import { capitalize } from "../src/strings.js";

test("capitalize", () => {
  assert.equal(capitalize("hello"), "Hello");
  assert.equal(capitalize(""), "");
});
JS
cat > "$dest/README.md" <<'MD'
# text-utils

작은 문자열 유틸 모음. `npm test`로 테스트한다.
MD
( cd "$dest" && git init -q && git add -A && git -c user.name=eval -c user.email=eval@example.com commit -qm "init" )
