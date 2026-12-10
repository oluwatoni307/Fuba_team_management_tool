#!/usr/bin/env bash
# One command that runs every automated check. Run from backend/:  bash scripts/check.sh
# Add --mutations to also break the code on purpose and confirm the tests notice (about 1 minute).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/export_vocab.py
python3 -m ruff check .
python3 -m mypy
python3 -m pytest -q
(cd ../frontend && npm run --silent check)
if [ "${1:-}" = "--mutations" ]; then python3 scripts/mutation_check.py; fi
echo "ALL CHECKS PASSED"
