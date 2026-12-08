#!/bin/bash
# Contrôles communs au poste de développement et à la CI.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
PYTHON=${PYTHON:-python3}
python_checks() {
  "$PYTHON" -m ruff check collector.py discover.py scripts tests
  "$PYTHON" -m ruff format --check collector.py discover.py scripts tests
  "$PYTHON" -m unittest discover -s tests -p 'test_*.py'
  "$PYTHON" scripts/prepare_assets.py --check
}
case "${1:-all}" in
  python) python_checks ;;
  web) npm run check ;;
  all) python_checks; npm run check ;;
  *) printf 'Usage : %s [all|python|web]\n' "$0" >&2; exit 2 ;;
esac
