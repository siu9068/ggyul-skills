#!/usr/bin/env bash
# Builds the docling-parse sample documents and their answer key (truth.json) into <out>.
# Usage: bash build.sh <out>    Needs: uv, Google Chrome, macOS fonts (Apple SD Gothic Neo).
set -euo pipefail
OUT="${1:?usage: build.sh <out>}"
mkdir -p "$OUT"
uv run -q --no-project --with pillow --with python-docx --with python-pptx --with openpyxl --with pypdfium2 \
  python3 -I "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/build.py" "$(cd "$OUT" && pwd)"
