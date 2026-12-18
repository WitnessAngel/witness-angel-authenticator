#!/bin/sh
# Restart the prototype server on port 8601 (kills only the process listening on that port).
cd "$(dirname "$0")/.."
PY=../../.venv/Scripts/python.exe
for p in $(netstat -ano | grep LISTENING | grep ":8601 " | awk '{print $NF}' | sort -u); do taskkill //PID $p //F >/dev/null 2>&1; done
sleep 1
(timeout 3000 $PY app.py > tools/_server.log 2>&1 &)
for i in 1 2 3 4 5 6 7 8 9 10; do sleep 1; if netstat -ano | grep LISTENING | grep -q ":8601 "; then echo "server up"; exit 0; fi; done
echo "server did not start"; tail -20 tools/_server.log; exit 1
