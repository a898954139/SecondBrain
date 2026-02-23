#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
PYTHON_BIN="$BACKEND_DIR/.venv/bin/python"
PORT="${E2E_PORT:-18080}"
HOST="127.0.0.1"
BASE_URL="http://${HOST}:${PORT}"
LOG_FILE="$(mktemp -t secondbrain-e2e-log.XXXXXX)"

if [[ ! -x "$PYTHON_BIN" ]]; then
  echo "ERROR: Python venv not found at $PYTHON_BIN"
  exit 1
fi

cleanup() {
  if [[ -n "${SERVER_PID:-}" ]] && kill -0 "$SERVER_PID" >/dev/null 2>&1; then
    kill "$SERVER_PID" >/dev/null 2>&1 || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  rm -f "$LOG_FILE"
}
trap cleanup EXIT

cd "$BACKEND_DIR"
"$PYTHON_BIN" -m uvicorn app.main:app --host "$HOST" --port "$PORT" >"$LOG_FILE" 2>&1 &
SERVER_PID=$!

for _ in $(seq 1 50); do
  if curl -fsS "$BASE_URL/health" >/dev/null 2>&1; then
    break
  fi
  sleep 0.2
done

if ! curl -fsS "$BASE_URL/health" >/dev/null 2>&1; then
  echo "ERROR: backend did not start for e2e smoke test"
  echo "---- uvicorn log ----"
  cat "$LOG_FILE"
  exit 1
fi

"$PYTHON_BIN" - <<PY
import httpx

base = "${BASE_URL}"
with httpx.Client(timeout=10.0) as c:
    # Home prototype page should be served as HTML.
    page = c.get(f"{base}/prototype")
    assert page.status_code == 200, page.status_code
    assert "text/html" in page.headers.get("content-type", ""), page.headers.get("content-type")
    assert "Second Brain | 首頁" in page.text
    assert "詢問與學習" in page.text

    # Import page should be independently routable.
    import_page = c.get(f"{base}/prototype/import")
    assert import_page.status_code == 200, import_page.status_code
    assert "Second Brain | Import" in import_page.text

    # Search endpoint must always return JSON (no raw Internal Server Error text).
    resp = c.get(f"{base}/api/v1/search", params={"q": "SQLite tokenizer", "limit": 5})
    assert resp.status_code == 200, resp.status_code
    assert "application/json" in resp.headers.get("content-type", ""), resp.headers.get("content-type")
    body = resp.json()
    assert "items" in body and "total" in body and "query" in body

    ask = c.post(
        f"{base}/api/v1/ask",
        json={"query": "hello", "limit": 3, "auto_learn": False},
    )
    assert ask.status_code == 200, ask.status_code
    assert "application/json" in ask.headers.get("content-type", ""), ask.headers.get("content-type")
    ask_body = ask.json()
    assert "answer" in ask_body and "sources" in ask_body and "used_web" in ask_body
    assert "intent" in ask_body and "retry_count" in ask_body
PY

echo "Prototype e2e smoke passed."
