#!/bin/bash
# Builds "Start Workout Tracker.app" and "Stop Workout Tracker.app" on the
# Desktop, pointing at this checkout.
# Usage: launcher/build.sh [output-dir]   (default: ~/Desktop)
# Re-run it if you move the project folder.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
PROJECT="$(cd "$HERE/.." && pwd)"
OUT_DIR="${1:-$HOME/Desktop}"

if [ ! -x "$PROJECT/venv/bin/python" ]; then
  echo "Creating virtualenv and installing requirements..."
  python3 -m venv "$PROJECT/venv"
  "$PROJECT/venv/bin/pip" install -q -r "$PROJECT/requirements.txt"
fi

# Build in a temp dir first: an iCloud-synced Desktop adds file-provider
# attributes that make osacompile's code signing fail.
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

build_app() {  # build_app <app name> <script>
  local name="$1" script="$2" build="$TMP/$1.app"
  osacompile -o "$build" "$HERE/launcher.applescript" 2>/dev/null
  sed "s|__PROJECT__|$PROJECT|" "$HERE/$script" > "$build/Contents/Resources/run.sh"
  chmod +x "$build/Contents/Resources/run.sh"
  /usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$build/Contents/Info.plist"
  codesign --force --deep -s - "$build" 2>/dev/null
  mkdir -p "$OUT_DIR"
  rm -rf "$OUT_DIR/$name.app"
  mv "$build" "$OUT_DIR/$name.app"
  echo "Built: $OUT_DIR/$name.app"
}

build_app "Start Workout Tracker" start.sh
build_app "Stop Workout Tracker" stop.sh
rm -rf "$OUT_DIR/Workout Tracker.app"   # older single-launcher name

echo "Start opens http://127.0.0.1:5055 in Chrome (starting the app if needed); Stop shuts it down."
echo "macOS may ask once to allow access to the folder the project is in; click Allow."
