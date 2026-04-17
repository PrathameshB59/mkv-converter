@echo off
title MKV Converter
setlocal enabledelayedexpansion

echo.
echo  =============================================
echo   MKV CONVERTER - One-Click Launcher
echo  =============================================
echo.

set "BASE=%~dp0"
set "PYTHON_DIR=%BASE%python"
set "FFMPEG_DIR=%BASE%ffmpeg"
set "PYTHON_EXE=%PYTHON_DIR%\python.exe"
set "FFMPEG_EXE=%FFMPEG_DIR%\ffmpeg.exe"
set "PIP_EXE=%PYTHON_DIR%\Scripts\pip.exe"
set "DEPS_INSTALLED=%BASE%.deps_installed"

:: ============================================
:: STEP 1: Check / Download Portable Python
:: ============================================
if exist "%PYTHON_EXE%" goto :python_ok

echo [1/3] Downloading portable Python (one-time, ~25 MB)...
if not exist "%PYTHON_DIR%" mkdir "%PYTHON_DIR%"

powershell -ExecutionPolicy Bypass -Command ^
  "$ProgressPreference='SilentlyContinue'; " ^
  "try { " ^
  "  Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip' -OutFile '%PYTHON_DIR%\python.zip'; " ^
  "  Expand-Archive -Path '%PYTHON_DIR%\python.zip' -DestinationPath '%PYTHON_DIR%' -Force; " ^
  "  Remove-Item '%PYTHON_DIR%\python.zip' -Force " ^
  "} catch { " ^
  "  Write-Host '[ERROR] Download failed. Check your internet connection.'; " ^
  "  exit 1 " ^
  "}"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python download failed.
    echo Please check your internet connection and try again.
    pause
    exit /b 1
)

:: Enable pip in embedded Python
echo import site >> "%PYTHON_DIR%\python311._pth"

:: Download get-pip.py
powershell -ExecutionPolicy Bypass -Command ^
  "$ProgressPreference='SilentlyContinue'; " ^
  "Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile '%PYTHON_DIR%\get-pip.py'"

"%PYTHON_EXE%" "%PYTHON_DIR%\get-pip.py" --quiet 2>nul

echo [OK] Portable Python installed.

:python_ok

:: ============================================
:: STEP 2: Check / Download FFmpeg
:: ============================================
if exist "%FFMPEG_EXE%" goto :ffmpeg_ok

:: Also check system PATH
where ffmpeg >nul 2>&1
if %errorlevel% equ 0 goto :ffmpeg_ok

echo [2/3] Downloading FFmpeg (one-time, ~90 MB)...
if not exist "%FFMPEG_DIR%" mkdir "%FFMPEG_DIR%"

powershell -ExecutionPolicy Bypass -Command ^
  "$ProgressPreference='SilentlyContinue'; " ^
  "try { " ^
  "  Invoke-WebRequest -Uri 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip' -OutFile '%FFMPEG_DIR%\ffmpeg.zip'; " ^
  "  Expand-Archive -Path '%FFMPEG_DIR%\ffmpeg.zip' -DestinationPath '%FFMPEG_DIR%\temp' -Force; " ^
  "  Get-ChildItem '%FFMPEG_DIR%\temp\ffmpeg-*\bin\*' | Copy-Item -Destination '%FFMPEG_DIR%\' -Force; " ^
  "  Remove-Item '%FFMPEG_DIR%\temp' -Recurse -Force; " ^
  "  Remove-Item '%FFMPEG_DIR%\ffmpeg.zip' -Force " ^
  "} catch { " ^
  "  Write-Host '[ERROR] FFmpeg download failed.'; " ^
  "  exit 1 " ^
  "}"

if not exist "%FFMPEG_EXE%" (
    echo [ERROR] FFmpeg download failed.
    echo Download manually from https://ffmpeg.org/download.html
    echo Place ffmpeg.exe and ffprobe.exe in the 'ffmpeg' folder.
    pause
    exit /b 1
)

echo [OK] FFmpeg installed.

:ffmpeg_ok

:: ============================================
:: STEP 3: Install Python dependencies
:: ============================================
if exist "%DEPS_INSTALLED%" goto :deps_ok

echo [3/3] Installing dependencies (one-time)...
"%PYTHON_EXE%" -m pip install -r "%BASE%requirements.txt" --quiet 2>nul
echo. > "%DEPS_INSTALLED%"
echo [OK] Dependencies installed.

:deps_ok

:: ============================================
:: STEP 4: Launch server + open browser
:: ============================================
set "PATH=%FFMPEG_DIR%;%PYTHON_DIR%;%PYTHON_DIR%\Scripts;%PATH%"

echo.
echo  =============================================
echo   Starting MKV Converter...
echo   Opening http://localhost:8001 in browser
echo  =============================================
echo.
echo  Press Ctrl+C to stop the server.
echo.

:: Open browser after 2 seconds
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:8001"

:: Start server
"%PYTHON_EXE%" "%BASE%server.py"
