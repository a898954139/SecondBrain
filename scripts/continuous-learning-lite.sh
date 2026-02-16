#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MEMORY_DIR="$ROOT_DIR/.project-memory"
OBS_FILE="$MEMORY_DIR/observations.jsonl"
INSTINCTS_FILE="$MEMORY_DIR/instincts.md"

mkdir -p "$MEMORY_DIR"
touch "$OBS_FILE"
touch "$INSTINCTS_FILE"

timestamp() {
  date -u +"%Y-%m-%dT%H:%M:%SZ"
}

usage() {
  cat <<EOF
Usage:
  $0 correction "<message>"
  $0 pattern "<trigger>" "<action>"
  $0 status
  $0 suggest
EOF
}

add_correction() {
  local msg="$1"
  printf '{"ts":"%s","type":"correction","message":"%s"}\n' "$(timestamp)" "${msg//\"/\\\"}" >> "$OBS_FILE"
  echo "Recorded correction."
}

add_pattern() {
  local trigger="$1"
  local action="$2"
  printf '{"ts":"%s","type":"pattern","trigger":"%s","action":"%s"}\n' \
    "$(timestamp)" "${trigger//\"/\\\"}" "${action//\"/\\\"}" >> "$OBS_FILE"
  echo "Recorded pattern."
}

status() {
  local total corrections patterns
  total="$(wc -l < "$OBS_FILE" | tr -d ' ')"
  corrections="$(grep -c '"type":"correction"' "$OBS_FILE" || true)"
  patterns="$(grep -c '"type":"pattern"' "$OBS_FILE" || true)"
  echo "Observations: $total"
  echo "Corrections: $corrections"
  echo "Patterns: $patterns"
}

suggest() {
  echo "Policy update candidates (frequency >= 2):"
  awk -F'"' '
    /"type":"pattern"/ {
      trigger=""; action="";
      for (i=1; i<=NF; i++) {
        if ($i=="trigger") trigger=$(i+2);
        if ($i=="action") action=$(i+2);
      }
      if (trigger!="" && action!="") {
        key=trigger " => " action;
        count[key]++;
      }
    }
    END {
      found=0;
      for (k in count) {
        if (count[k] >= 2) {
          printf "- %s (seen %d times)\n", k, count[k];
          found=1;
        }
      }
      if (found==0) {
        print "- None yet (need repeated patterns).";
      }
    }
  ' "$OBS_FILE"
}

cmd="${1:-}"

case "$cmd" in
  correction)
    [[ $# -ge 2 ]] || { usage; exit 1; }
    add_correction "$2"
    ;;
  pattern)
    [[ $# -ge 3 ]] || { usage; exit 1; }
    add_pattern "$2" "$3"
    ;;
  status)
    status
    ;;
  suggest)
    suggest
    ;;
  *)
    usage
    exit 1
    ;;
esac
