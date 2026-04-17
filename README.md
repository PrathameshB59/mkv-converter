# MKV Converter - Local Standalone

Convert any video/audio file to MKV format. Runs entirely on your local machine.
**Zero installation needed** — the launcher downloads everything automatically on first run.

---

## One-Click Launch

### Windows
1. Unzip this folder anywhere
2. Double-click **`MKV-Converter.bat`**
3. First run: automatically downloads portable Python + FFmpeg (~115 MB total, one-time)
4. Browser opens to http://localhost:8001 — start converting!

### macOS
1. Unzip this folder anywhere
2. Double-click **`MKV-Converter-Mac.command`**
   - If blocked: Right-click > Open > Open
   - Or in Terminal: `chmod +x MKV-Converter-Mac.command && ./MKV-Converter-Mac.command`
3. First run: installs FFmpeg via Homebrew if needed
4. Browser opens to http://localhost:8001

### Linux
1. Unzip this folder anywhere
2. Open Terminal in this folder
3. Run: `chmod +x MKV-Converter-Linux.sh && ./MKV-Converter-Linux.sh`
4. First run: installs FFmpeg via your package manager if needed
5. Browser opens to http://localhost:8001

---

## What Gets Auto-Installed (First Run Only)

| Component | Windows | macOS | Linux |
|-----------|---------|-------|-------|
| Python | Portable (downloaded into folder) | System python3 or brew | System python3 or apt/dnf |
| FFmpeg | Downloaded into folder (~90 MB) | `brew install ffmpeg` | `apt/dnf install ffmpeg` |
| Pip deps | FastAPI + uvicorn (~5 MB) | Same | Same |

**Windows users:** Everything stays inside the folder. Nothing is installed system-wide.
**Mac/Linux users:** FFmpeg is installed via your package manager (requires password once).

---

## Features

- Drag & drop or click to upload video/audio files
- Batch conversion (multiple files at once) with "Convert All" button
- Quality presets: Low (fast), Medium (balanced), High (best quality)
- Audio bitrate: 128k / 192k / 256k / 320k
- Audio track selection for multi-track files
- Subtitle include/exclude
- Real-time progress bar
- Retry failed conversions
- Remove files from queue

## Supported Formats

**Video:** MP4, AVI, MOV, WMV, FLV, WebM, MTS, M4V, 3GP, OGV, MPEG, TS, and more
**Audio:** MP3, WAV, FLAC, AAC, OGG, WMA, M4A, and more

## How to Stop

Press `Ctrl+C` in the terminal/command prompt window.

## Troubleshooting

**Windows: "Windows protected your PC" popup**
Click "More info" > "Run anyway". This is normal for unsigned scripts.

**macOS: "Cannot be opened because it is from an unidentified developer"**
Right-click the file > Open > Open. Or: System Preferences > Security > Allow.

**Port 8001 already in use**
Another app is using port 8001. Close it, or edit `server.py` line `port=8001` to another port.

**Conversion fails or is slow**
- Make sure FFmpeg is installed (the launcher checks this)
- Large files take time — use "Low" quality preset for faster conversion
- Check the terminal window for error messages
