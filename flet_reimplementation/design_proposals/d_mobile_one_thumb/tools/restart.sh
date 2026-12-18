#!/usr/bin/env bash
# Stop the prototype server listening on port 8604 (only that one), then start it again in the background,
# for at most 50 minutes, without opening a browser window. `tools/restart.sh stop` only stops it.
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${PORT:-8604}"
LOG="${TMPDIR:-/tmp}/one_thumb_server.log"
for pid in $(netstat -ano | grep -E "[:.]$PORT\s.*LISTENING" | awk '{print $NF}' | sort -u); do
  taskkill //F //PID "$pid" > /dev/null 2>&1 && echo "stopped $pid"
done
if [ "$1" != "stop" ]; then
  (cd "$HERE" && PORT="$PORT" FLET_FORCE_WEB_SERVER=1 timeout 3000 ../../.venv/Scripts/python.exe app.py > "$LOG" 2>&1 &)
  sleep 5
  echo "started on http://127.0.0.1:$PORT/ (log: $LOG)"
fi
