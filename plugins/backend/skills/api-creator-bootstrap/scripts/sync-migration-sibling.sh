#!/usr/bin/env bash
#
# Install or refresh the in-repo migration sibling (generation-guide §2b).
#
# Usage:  bash sync-migration-sibling.sh <plugin>/skills/<name>-migration/SKILL.md <target>/.claude/skills/<name>-migration/SKILL.md
#
# The copy is the plugin source plus the one documented edit, followed by a last line recording the
# sha256 of everything above it. That hash is what lets a Refresh tell "nobody touched our copy"
# (safe to replace with a newer plugin source) from "the team edited it" (never overwritten).
# Prints exactly one status line; the caller reports it in the Brief:
#   installed <sha>        no copy existed
#   current                copy untouched, plugin source unchanged
#   updated <old> <new>    copy untouched, plugin source changed: re-copied
#   adopted <sha>          copy without a marker that equals the source: marker appended, content unchanged
#   updated released <new> copy without a marker that equals an earlier release (released-sibling-sha256.txt):
#                          untouched, so re-copied like a marked one
#   differs [plugin-changed]  copy hand-edited (or unmarked and different): left alone, caller writes a
#                          Finding; "plugin-changed" means the plugin source also moved since the copy
# Exit 1 on a missing/empty source or a copy whose frontmatter name does not match its directory.

set -euo pipefail
SRC="${1:?source SKILL.md}"; DST="${2:?destination SKILL.md}"
M='<!-- api-creator-bootstrap sibling sha256:'
[ -s "$SRC" ] || { echo "source missing or empty: $SRC" >&2; exit 1; }
# A repo-local install of this skill resolves `$(dirname <skill dir>)/<name>-migration` to the copy itself;
# writing would truncate the file it reads from.
[ ! "$SRC" -ef "$DST" ] || { echo "source is the destination (repo-local install): locate the plugin copy instead" >&2; exit 1; }
sha() { if command -v sha256sum >/dev/null; then sha256sum; else shasum -a 256; fi | cut -c1-64; }
# The one documented edit: the description's domain-scaffolding route goes to the generated api-creator.
edited() { sed -E 's/(fastapi|axum)-domain-module/api-creator/g' "$SRC"; }
write() { mkdir -p "$(dirname "$DST")"; { edited; echo "$M $NEW -->"; } > "$DST"
  grep -q "^name: $(basename "$(dirname "$DST")")$" "$DST" || { echo "name mismatch in $DST" >&2; exit 1; }; }

NEW="$(edited | sha)"
if [ ! -e "$DST" ]; then write; echo "installed $NEW"; exit 0; fi
REC="$(grep -F "$M" "$DST" | grep -oE '[0-9a-f]{64}' | tail -1 || true)"
CUR="$(grep -vF "$M" "$DST" | sha)"
if [ -z "$REC" ] && [ "$CUR" = "$NEW" ]; then echo "$M $NEW -->" >> "$DST"; echo "adopted $NEW"
elif [ -z "$REC" ] && grep -q "^$CUR " "$(dirname "$0")/released-sibling-sha256.txt" 2>/dev/null; then write; echo "updated released $NEW"
elif [ "$CUR" != "$REC" ]; then [ -n "$REC" ] && [ "$NEW" != "$REC" ] && echo "differs plugin-changed" || echo "differs"
elif [ "$NEW" != "$REC" ]; then write; echo "updated $REC $NEW"
else echo "current"; fi
