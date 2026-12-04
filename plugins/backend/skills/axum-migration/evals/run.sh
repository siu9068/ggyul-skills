#!/usr/bin/env bash
# Routing eval for axum-migration. Reuses axum-bootstrap's harness so all three axum skills are
# scored in the same sandboxes (empty dir + seeded axum project) against the same installed
# competitors. Flags pass through: [--keep] [--only N] [--runs R] [--jobs J].
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET=axum-migration QUERIES="$HERE/trigger-eval.json" \
  exec bash "$HERE/../../axum-bootstrap/evals/run.sh" "$@"
