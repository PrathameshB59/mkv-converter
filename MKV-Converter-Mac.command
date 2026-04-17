#!/bin/bash
# MKV Converter — One-Click Launcher for macOS
# No installation needed. Run this script, everything is automatic.

set -e
BASE="$(cd "$(dirname "$0")" && pwd)"
PYTHON_DIR="$BASE/.python"
FFMPEG_DIR="$BASE/.ffmpeg"

echo ""
echo " ============================================="
echo "  MKV CONVERTER - One-Click Launcher (macOS)"
echo " ============================================="
echo ""

# ---- Step 1: Ensure Python3 ----
if command -v python3 &>/dev/null; then
    PY=python3
elif [ -f "$PYTHON_DIR/bin/python3" ]; then
    PY="$PYTHON_DIR/bin/python3"
else
    echo "[1/3] Python3 not found. Installing..."
    if command -v brew &>/dev/null; then
        brew install python3
        PY=python3
    else
        echo ""
        echo "Please install Python3 first:"
        echo "  Option 1: Install Homebrew, then 'brew install python3'"
        echo "  Option 2: Download from https://www.python.org/downloads/"
        exit 1
    fi
fi
echo "[OK] Python3 found: $($PY --version)"

# ---- Step 2: Ensure FFmpeg ----
if command -v ffmpeg &>/dev/null; then
    echo "[OK] FFmpeg found."
elif [ -f "$FFMPEG_DIR/ffmpeg" ]; then
    export PATH="$FFMPEG_DIR:$PATH"
    echo "[OK] FFmpeg found (local)."
else
    echo "[2/3] FFmpeg not found. Installing..."
    if command -v brew &>/dev/null; then
        brew install ffmpeg
        echo "[OK] FFmpeg installed via Homebrew."
    else
        echo ""
        echo "Please install FFmpeg:"
        echo "  brew install ffmpeg"
        echo "  Or download from https://ffmpeg.org/download.html"
        exit 1
    fi
fi

# ---- Step 3: Install Python deps ----
if [ ! -f "$BASE/.deps_installed" ]; then
    echo "[3/3] Installing Python dependencies (one-time)..."
    $PY -m pip install -r "$BASE/requirements.txt" --quiet 2>/dev/null || \
    $PY -m pip install -r "$BASE/requirements.txt" --quiet --user 2>/dev/null || \
    $PY -m pip install -r "$BASE/requirements.txt" --quiet --break-system-packages 2>/dev/null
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
(sleep 2 && open "http://localhost:8001" 2>/dev/null) &

$PY "$BASE/server.py"
