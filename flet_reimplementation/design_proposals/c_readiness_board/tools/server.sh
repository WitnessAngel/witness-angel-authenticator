#!/bin/sh
# Start / stop the prototype web server on port 8603 (Git Bash on Windows).
#   tools/server.sh start   -> serves for at most 50 minutes, without opening a browser window
#   tools/server.sh stop    -> stops the process listening on 8603 (only that one)
cd "$(dirname "$0")/.." || exit 1
PYTHON=../../.venv/Scripts/python.exe

stop() {
    PID=$(netstat -ano | grep -E ":8603[[:space:]].*LISTENING" | awk '{print $NF}' | head -1)
    if [ -n "$PID" ]; then
        taskkill //PID "$PID" //F > /dev/null 2>&1
        echo "stopped $PID"
    fi
}

case "$1" in
    start)
        stop
        mkdir -p tmp
        (FLET_FORCE_WEB_SERVER=1 timeout 3000 "$PYTHON" app.py > tmp/server.log 2>&1 &)
        sleep 5
        netstat -ano | grep -E ":8603[[:space:]].*LISTENING" | head -1
        ;;
    stop)
        stop
        ;;
    *)
        echo "usage: $0 start|stop"
        ;;
esac
