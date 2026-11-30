#!/bin/bash
# Stops the Workout Tracker Flask app started by start.sh (anything listening on its port).
PORT=5055

PIDS=$(/usr/sbin/lsof -tiTCP:$PORT -sTCP:LISTEN)
if [ -z "$PIDS" ]; then
  echo "Workout Tracker wasn't running."
  exit 0
fi

kill $PIDS 2>/dev/null
for i in $(seq 1 20); do
  /usr/sbin/lsof -tiTCP:$PORT -sTCP:LISTEN >/dev/null || { echo "Workout Tracker stopped."; exit 0; }
  sleep 0.25
done

# Still up after 5 seconds: force it.
kill -9 $(/usr/sbin/lsof -tiTCP:$PORT -sTCP:LISTEN) 2>/dev/null
sleep 0.5
if /usr/sbin/lsof -tiTCP:$PORT -sTCP:LISTEN >/dev/null; then
  echo "Couldn't stop Workout Tracker." >&2
  exit 1
fi
echo "Workout Tracker stopped."
