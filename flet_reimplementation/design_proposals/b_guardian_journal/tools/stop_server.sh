#!/bin/sh
# Stop the prototype server: only the process that listens on port 8602.
PID=$(netstat -ano | grep "LISTENING" | grep ":8602 " | awk '{print $NF}' | head -1)
if [ -n "$PID" ]; then
    taskkill //PID "$PID" //F
else
    echo "no server on port 8602"
fi
