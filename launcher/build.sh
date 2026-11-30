#!/bin/bash
# Builds "Workout Tracker.app" on the Desktop, pointing at this checkout.
# Usage: launcher/build.sh [output-dir]   (default: ~/Desktop)
# Re-run it if you move the project folder.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
PROJECT="$(cd "$HERE/.." && pwd)"
OUT_DIR="${1:-$HOME/Desktop}"
APP="$OUT_DIR/Workout Tracker.app"

if [ ! -x "$PROJECT/venv/bin/python" ]; then
  echo "Creating virtualenv and installing requirements..."
  python3 -m venv "$PROJECT/venv"
  "$PROJECT/venv/bin/pip" install -q -r "$PROJECT/requirements.txt"
fi

# Build in a temp dir first: an iCloud-synced Desktop adds file-provider
# attributes that make osacompile's code signing fail.
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
BUILD="$TMP/Workout Tracker.app"
osacompile -o "$BUILD" "$HERE/launcher.applescript" 2>/dev/null
sed "s|__PROJECT__|$PROJECT|" "$HERE/launch.sh" > "$BUILD/Contents/Resources/launch.sh"
chmod +x "$BUILD/Contents/Resources/launch.sh"
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$BUILD/Contents/Info.plist"
codesign --force --deep -s - "$BUILD" 2>/dev/null

mkdir -p "$OUT_DIR"
rm -rf "$APP"
mv "$BUILD" "$APP"

echo "Built: $APP"
echo "Double-click it to start the app and open http://127.0.0.1:5055 in Chrome."
echo "macOS may ask once to allow access to the folder the project is in; click Allow."
