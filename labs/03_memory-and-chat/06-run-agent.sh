#!/usr/bin/env bash
# Use the existing Lab 02 Python environment and pass through CLI arguments.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
PYTHON="$PROJECT_DIR/../02_add-tool-calling/.venv/bin/python"
[[ -x "$PYTHON" ]] || { echo "Run make setup in Lab 03 first." >&2; exit 1; }
exec "$PYTHON" "$PROJECT_DIR/app.py" "$@"
