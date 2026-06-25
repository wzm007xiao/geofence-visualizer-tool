#!/bin/bash
set -e

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if command -v python3 >/dev/null 2>&1; then
  python3 start-geofence-visualizer.py
elif command -v python >/dev/null 2>&1; then
  python start-geofence-visualizer.py
else
  echo "Python was not found."
  echo "Please install Python 3.9 or later:"
  echo "https://www.python.org/downloads/"
  exit 1
fi
