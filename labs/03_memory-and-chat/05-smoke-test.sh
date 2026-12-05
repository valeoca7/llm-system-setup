#!/usr/bin/env bash
# Verify local behavior, with an optional real Ollama round trip.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="$PROJECT_DIR/../02_add-tool-calling/.venv/bin/python"
[[ -x "$PYTHON" ]] || { echo "Run make setup in Lab 03 first." >&2; exit 1; }
case "${1:-}" in
  ""|--live) ;;
  *) echo "Usage: $0 [--live]" >&2; exit 2 ;;
esac

cd "$PROJECT_DIR"
"$PYTHON" -m unittest discover -s tests -v
if [[ "${1:-}" == "--live" ]]; then
  "$PYTHON" -u tests/live_smoke.py
fi
