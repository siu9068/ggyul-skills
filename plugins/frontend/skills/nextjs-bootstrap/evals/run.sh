#!/usr/bin/env bash
# Routing eval for nextjs-bootstrap: the shared runner with this skill's rows.
# Usage:  bash evals/run.sh [--only "3 9"] [--jobs N] [--keep]
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
QUERIES="$HERE/trigger-eval.json" exec bash "$HERE/../../../../backend/skills/fastapi-bootstrap/evals/run.sh" "$@"
