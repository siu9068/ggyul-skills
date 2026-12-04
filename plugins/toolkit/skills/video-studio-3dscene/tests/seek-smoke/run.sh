#!/usr/bin/env bash
# Seek-determinism smoke test for video-studio-3dscene.
# Usage: run.sh <unpacked three@0.186.1 package dir> [work dir]
# Builds a throwaway HyperFrames project from index.html plus this skill's kits and rigs, then
# snapshots t=1.0 in two fresh pages that seek in different orders (0.5 then 1.0; 1.5 then 1.0)
# on the software renderer and compares the two PNGs byte for byte, then repeats it with the
# scene mounted as a sub-composition (mounted/). Prints SAME / MOVES / MOUNTED SAME, exit 0.
set -euo pipefail
THREE_PKG=${1:?usage: run.sh <three package dir> [work dir]}
HERE=$(cd "$(dirname "$0")" && pwd)
SKILL=$(cd "$HERE/../.." && pwd)
WORK=${2:-$(mktemp -d "${TMPDIR:-/tmp}/3dscene-smoke.XXXXXX")}
grep -q '"version": "0.186.1"' "$THREE_PKG/package.json" || { echo "need three 0.186.1 in $THREE_PKG" >&2; exit 2; }

PLUGIN_ROOT=$(ls -d ~/.claude/plugins/cache/hyperframes/hyperframes/*/ | sort -V | tail -1)
hf() { node "${PLUGIN_ROOT}skills/hyperframes/scripts/plugin-cli.mjs" "$@"; }

rm -rf "$WORK/proj"
hf init "$WORK/proj" --non-interactive --skip-skills --resolution landscape >/dev/null
P="$WORK/proj"
cp "$HERE/index.html" "$P/index.html"
mkdir -p "$P/assets/lib/three/build" "$P/assets/3d"
cp "$THREE_PKG/build/three.module.js" "$THREE_PKG/build/three.core.js" "$P/assets/lib/three/build/"
cp -R "$SKILL/templates/kits" "$SKILL/templates/rigs" "$P/assets/3d/"

C="$P/.seek-check"
hf snapshot "$P" --at 0.5,1 --no-end --keep --no-browser-gpu -o "$C/fwd" >/dev/null
hf snapshot "$P" --at 1.5,1 --no-end --keep --no-browser-gpu -o "$C/back" >/dev/null
A="$C/fwd/at-1s.png" B="$C/back/at-1s.png"
if cmp -s "$A" "$B"; then echo "SAME $(shasum -a 256 "$A" | cut -c1-16) $A"; else echo "DIFFERENT $A $B"; exit 1; fi
# Guard against a blank canvas passing as "deterministic": t=0.5 and t=1.0 must differ.
if cmp -s "$C/fwd/at-0.5s.png" "$A"; then echo "STATIC: t=0.5 equals t=1.0, the scene did not move" >&2; exit 1; fi
echo "MOVES t=0.5 differs from t=1.0"

# Same scene mounted as a sub-composition from root t=1: root t=2 must equal standalone t=1.
cp "$HERE/mounted/index.html" "$P/index.html"
mkdir -p "$P/compositions"
cp "$HERE/mounted/s01.html" "$P/compositions/s01.html"
hf snapshot "$P" --at 1.5,2 --no-end --keep --no-browser-gpu -o "$C/mfwd" >/dev/null
hf snapshot "$P" --at 2.5,2 --no-end --keep --no-browser-gpu -o "$C/mback" >/dev/null
M="$C/mfwd/at-2s.png"
cmp -s "$M" "$C/mback/at-2s.png" || { echo "MOUNTED DIFFERENT $M $C/mback/at-2s.png"; exit 1; }
cmp -s "$M" "$A" || { echo "MOUNTED OFFSET: root t=2 differs from standalone t=1"; exit 1; }
echo "MOUNTED SAME root t=2 equals standalone t=1"
