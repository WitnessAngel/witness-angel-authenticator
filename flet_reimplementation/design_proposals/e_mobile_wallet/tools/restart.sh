#!/bin/sh
# (Re)start the prototype server of this folder only (port 8605) in the background, without opening a browser tab.
# It stops by itself after 30 minutes. Log: ${TMPDIR:-/tmp}/e_mobile_wallet_server.log
cd "$(dirname "$0")/.."
PID=$(netstat -ano | grep -E ":8605 .*LISTENING" | head -1 | awk '{print $NF}')
[ -n "$PID" ] && taskkill //PID "$PID" //F > /dev/null 2>&1
sleep 1
(FLET_FORCE_WEB_SERVER=1 timeout 1800 ../../.venv/Scripts/python.exe -B app.py > "${TMPDIR:-/tmp}/e_mobile_wallet_server.log" 2>&1 &)
sleep 6
netstat -ano | grep -E ":8605 .*LISTENING" | head -1
