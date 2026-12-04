#!/usr/bin/env bash
#
# Prints the path of a Python that can `import docling`, installing docling once if none can.
# Order: python3 on PATH that already has docling, then this skill's venv, else build that venv.
# Progress goes to stderr; stdout is only the interpreter path, so callers can do PY=$(bash ...).
#
# Env: DOCLING_PARSE_VENV  venv location (default ~/.cache/docling-parse/venv).

set -euo pipefail
VENV="${DOCLING_PARSE_VENV:-$HOME/.cache/docling-parse/venv}"

# Apple Vision OCR (ocrmac) reads Korean far better than the default RapidOCR; macOS only.
PKG=docling; NEED="from docling.datamodel.pipeline_options import OcrAutoOptions; from docling_core.types.doc import ImageRefMode"
[ "$(uname -s)" = Darwin ] && { PKG="docling[ocrmac]"; NEED="$NEED; import ocrmac"; }
# Import what parse.py uses, not just `docling`: an install missing any of it falls through to the venv.
has_docling() { "$1" -c "$NEED" >/dev/null 2>&1; }

if command -v python3 >/dev/null && has_docling python3; then command -v python3; exit 0; fi
if [ -x "$VENV/bin/python" ] && has_docling "$VENV/bin/python"; then echo "$VENV/bin/python"; exit 0; fi

echo "docling not found; installing into $VENV (first run only, takes a few minutes)" >&2
mkdir -p "$(dirname "$VENV")"
# docling pulls torch, whose wheels lag new Pythons; 3.12 is the safe pin.
if command -v uv >/dev/null; then
  uv venv -q --clear --python 3.12 "$VENV" >&2
  uv pip install -q --python "$VENV/bin/python" "$PKG" >&2
else
  PY=""
  for c in python3.12 python3.11 python3.13 python3.10; do command -v "$c" >/dev/null && { PY="$c"; break; }; done
  [ -n "$PY" ] || { echo "need uv, or Python 3.10-3.13 on PATH, to install docling" >&2; exit 1; }
  rm -rf "$VENV" && "$PY" -m venv "$VENV" >&2
  "$VENV/bin/pip" install -q "$PKG" >&2
fi
has_docling "$VENV/bin/python" || { echo "docling install finished but import still fails" >&2; exit 1; }
echo "$VENV/bin/python"
