#!/bin/bash
# Double-click launcher for Habit Tracker (macOS).
cd "$(dirname "$0")"
PORT="${PORT:-4321}"

if ! command -v node >/dev/null 2>&1; then
  echo "Node.js is required. Install it from https://nodejs.org and try again."
  read -n 1 -s -r -p "Press any key to close..."
  exit 1
fi

# Reuse an already-running server instead of failing on a busy port.
if lsof -i ":$PORT" >/dev/null 2>&1; then
  echo "Habit Tracker is already running — opening browser."
else
  node server.js &
  SERVER_PID=$!
  sleep 1
fi

open "http://localhost:$PORT"

if [ -n "$SERVER_PID" ]; then
  echo "Habit Tracker running (pid $SERVER_PID). Close this window or press Ctrl+C to stop."
  wait $SERVER_PID
fi
