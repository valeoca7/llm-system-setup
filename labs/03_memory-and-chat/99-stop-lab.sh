#!/usr/bin/env bash
# Stop this checkout's Lab 03 agent launched by 06-run-agent.sh.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
AGENT_PATH="$PROJECT_DIR/app.py"
processes="$(ps -ww -axo pid=,args=)"
found=0

while read -r pid command; do
  if [[ "$command" == *" $AGENT_PATH" || "$command" == *" $AGENT_PATH "* ]]; then
    executable="${command%%" $AGENT_PATH"*}"
    [[ "${executable##*/}" =~ ^[Pp]ython([0-9.]+)?$ ]] || continue
    if ! kill -TERM "$pid" 2>/dev/null; then
      if kill -0 "$pid" 2>/dev/null; then
        echo "Could not stop Lab 03 agent process $pid." >&2
        exit 1
      fi
      continue
    fi
    echo "Stopped Lab 03 agent process $pid."
    found=1
  fi
done <<< "$processes"

if [[ "$found" -eq 0 ]]; then
  echo "No running Lab 03 agent process found."
fi
