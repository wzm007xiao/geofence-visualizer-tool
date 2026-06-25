#!/bin/bash
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
bash start-macos.sh
echo
echo "Keep this window open while using the tool. Closing it stops the service."
read -n 1 -s -r -p "Press any key to exit..."
