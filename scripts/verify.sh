#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
MODE="${1:-full}"

if [[ ! -d "$BACKEND_DIR" ]]; then
  echo "backend directory not found: $BACKEND_DIR"
  exit 1
fi

run() {
  echo ""
  echo "==> $*"
  "$@"
}

run "$ROOT_DIR/scripts/check-compat.sh"

if [[ -x "$BACKEND_DIR/.venv/bin/python" ]]; then
  PYTHON_BIN="$BACKEND_DIR/.venv/bin/python"
else
  PYTHON_BIN="${PYTHON:-python3}"
fi

cd "$BACKEND_DIR"

run "$PYTHON_BIN" -m ruff check app tests
run "$PYTHON_BIN" -m mypy app

if [[ "$MODE" == "full" ]]; then
  run "$PYTHON_BIN" -m pytest --cov=app --cov-report=term-missing --cov-fail-under=80 tests
  run "$ROOT_DIR/scripts/e2e-prototype-smoke.sh"
fi

if "$PYTHON_BIN" -m pip show bandit >/dev/null 2>&1; then
  if [[ "$MODE" == "full" ]]; then
    run "$PYTHON_BIN" -m bandit -r app -q
  fi
else
  echo ""
  echo "==> bandit not installed; skipping security scan"
fi

echo ""
echo "Verification succeeded (mode: $MODE)"
