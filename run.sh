#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Install dependencies if needed
if ! python3 -c "import flask_socketio" 2>/dev/null; then
    echo "[*] Installing Python dependencies..."
    pip3 install -r requirements.txt
fi

# Check aircrack-ng
if ! command -v aircrack-ng &>/dev/null; then
    echo "[!] aircrack-ng not found. Install with:"
    echo "    sudo apt install aircrack-ng"
    exit 1
fi

echo "[*] Starting WiFi Cracker..."
sudo python3 app.py
