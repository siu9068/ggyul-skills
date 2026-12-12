#!/usr/bin/env bash
# Print "stale" only for outdated derived files. Never evaluate text from DESIGN.md.
set -uo pipefail
export LC_ALL=C
fingerprint() {
  local file
  for file in "$@"; do
    case "$file" in
      'docs/design-system/*.md') cat docs/design-system/*.md || return 1 ;;
      /*|../*|*/../*|*/..|-*) return 1 ;;
      *.md|*.css|*.scss|*.ts|*.tsx|*.js|*.json) [ -f "$file" ] && cat "./$file" || return 1 ;;
      *) return 1 ;;
    esac
  done | shasum -a 256 | cut -c1-16
}

if [ "${1:-}" = --hash ]; then
  shift
  fingerprint "$@"
  exit $?
fi

marker=$(grep -m1 '^<!-- Derived from docs/design-system/' DESIGN.md 2>/dev/null) || exit 0
sources=$(printf '%s\n' "$marker" | sed -n 's/.*sources: \(.*\) sha: .*/\1/p')
want=$(printf '%s\n' "$marker" | sed -n 's/.* sha: \([0-9a-f]*\).*/\1/p')
read -r -a files <<< "$sources"
if [ -z "$sources" ] || [ -z "$want" ] || ! actual=$(fingerprint "${files[@]}" 2>/dev/null) || [ "$actual" != "$want" ]; then
  echo stale
fi
