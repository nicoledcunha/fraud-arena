#!/usr/bin/env bash
# Usage: bash run.sh [app|test|experiment]
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=""
for p in python3 python py; do  # pick the first one that actually runs
  if "$p" -c "" >/dev/null 2>&1; then PYTHON=$p; break; fi
done
[ -n "$PYTHON" ] || { echo "Python not found"; exit 1; }
[ -d .venv ] || "$PYTHON" -m venv .venv
if [ -f .venv/bin/activate ]; then source .venv/bin/activate; else source .venv/Scripts/activate; fi  # Scripts: Git Bash on Windows
python -m pip install -q -r requirements.txt

case "${1:-app}" in
  app) echo "Open http://127.0.0.1:5000"; python app.py ;;
  test) python -m pytest -q ;;
  experiment) python experiment.py ;;
  *) echo "Usage: bash run.sh [app|test|experiment]"; exit 1 ;;
esac
