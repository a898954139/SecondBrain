#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
PYTHON_BIN="$BACKEND_DIR/.venv/bin/python"

echo "==> Compatibility precheck"

if [[ ! -x "$PYTHON_BIN" ]]; then
  echo "ERROR: backend virtualenv not found at $PYTHON_BIN"
  echo "Create it with:"
  echo "  cd $BACKEND_DIR && python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt"
  exit 1
fi

"$PYTHON_BIN" - <<'PY'
import sqlite3
import sys

required = ["sqlalchemy", "fastapi", "pydantic", "aiosqlite", "httpx", "ollama"]
missing = []
for mod in required:
    try:
        __import__(mod)
    except Exception:
        missing.append(mod)

if sys.version_info < (3, 11):
    print(f"ERROR: Python >=3.11 required, found {sys.version.split()[0]}")
    raise SystemExit(1)

if missing:
    print("ERROR: Missing Python modules:", ", ".join(missing))
    print("Install with: backend/.venv/bin/python -m pip install -r backend/requirements.txt")
    raise SystemExit(1)

conn = sqlite3.connect(":memory:")
try:
    conn.execute("CREATE VIRTUAL TABLE temp_fts USING fts5(content)")
except Exception:
    print("ERROR: SQLite FTS5 is not available in this Python build.")
    raise SystemExit(1)
finally:
    conn.close()

print("Python import + SQLite FTS5 checks passed.")
PY

echo "IDE hint: set interpreter to $PYTHON_BIN"
echo "Compatibility precheck passed."
