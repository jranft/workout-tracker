#!/bin/bash
# Starts the Workout Tracker Flask app (if not already running) and opens it in Chrome.
# build.sh copies this into "Start Workout Tracker.app" (as run.sh) and replaces __PROJECT__ with the repo path.
PROJECT="__PROJECT__"
PORT=5055   # 5000 is taken by macOS AirPlay Receiver
URL="http://127.0.0.1:$PORT"
LOG="$HOME/Library/Logs/workout-tracker.log"

if ! /usr/bin/curl -s -o /dev/null "$URL"; then
  cd "$PROJECT" || { echo "Project folder not found: $PROJECT" >&2; exit 1; }
  PORT=$PORT nohup "$PROJECT/venv/bin/python" app.py >>"$LOG" 2>&1 &
  for i in $(seq 1 40); do
    /usr/bin/curl -s -o /dev/null "$URL" && break
    sleep 0.25
  done
  if ! /usr/bin/curl -s -o /dev/null "$URL"; then
    echo "Workout Tracker did not start. See $LOG for details." >&2
    exit 1
  fi
fi

if [ -d "/Applications/Google Chrome.app" ] || [ -d "$HOME/Applications/Google Chrome.app" ]; then
  /usr/bin/open -a "Google Chrome" "$URL"
else
  /usr/bin/open "$URL"
fi
