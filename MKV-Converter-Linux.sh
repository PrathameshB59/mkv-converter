#!/bin/bash
# MKV Converter — One-Click Launcher for Linux
# No installation needed. Run this script, everything is automatic.

set -e
BASE="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo " ============================================="
echo "  MKV CONVERTER - One-Click Launcher (Linux)"
echo " ============================================="
echo ""

# ---- Step 1: Ensure Python3 ----
if ! command -v python3 &>/dev/null; then
    echo "[1/3] Python3 not found. Installing..."
    if command -v apt &>/dev/null; then
        sudo apt update && sudo apt install -y python3 python3-pip
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y python3 python3-pip
    elif command -v pacman &>/dev/null; then
        sudo pacman -S --noconfirm python python-pip
    else
        echo "Please install python3 manually for your distribution."
        exit 1
    fi
fi
echo "[OK] Python3 found: $(python3 --version)"

# ---- Step 2: Ensure FFmpeg ----
if ! command -v ffmpeg &>/dev/null; then
    echo "[2/3] FFmpeg not found. Installing..."
    if command -v apt &>/dev/null; then
        sudo apt install -y ffmpeg
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y ffmpeg
    elif command -v pacman &>/dev/null; then
        sudo pacman -S --noconfirm ffmpeg
    else
        echo "Please install ffmpeg manually for your distribution."
        exit 1
    fi
fi
echo "[OK] FFmpeg found."

# ---- Step 3: Install Python deps ----
if [ ! -f "$BASE/.deps_installed" ]; then
    echo "[3/3] Installing Python dependencies (one-time)..."
    python3 -m pip install -r "$BASE/requirements.txt" --quiet 2>/dev/null || \
    python3 -m pip install -r "$BASE/requirements.txt" --quiet --user 2>/dev/null || \
    python3 -m pip install -r "$BASE/requirements.txt" --quiet --break-system-packages 2>/dev/null
    touch "$BASE/.deps_installed"
    echo "[OK] Dependencies installed."
else
    echo "[OK] Dependencies already installed."
fi

# ---- Step 4: Launch ----
echo ""
echo " ============================================="
echo "  Starting MKV Converter..."
echo "  Opening http://localhost:8001 in browser"
echo " ============================================="
echo ""
echo " Press Ctrl+C to stop the server."
echo ""

# Open browser after delay
(sleep 2 && xdg-open "http://localhost:8001" 2>/dev/null) &

python3 "$BASE/server.py"
