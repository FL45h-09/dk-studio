# Phase 0 setup for Windows (PowerShell). Run from the repo root.
$ErrorActionPreference = "Stop"

Write-Host "Checking FFmpeg..."
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
        Write-Host "FFmpeg installed. Open a NEW terminal so PATH updates, then re-run this script."
        exit 0
    } else {
        Write-Host "winget not found. Install FFmpeg manually from https://www.gyan.dev/ffmpeg/builds/ and add it to PATH."
        exit 1
    }
}

Write-Host "Creating virtual environment..."
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "Installing Chromium for overlay rendering (one-time, ~150 MB)..."
.\.venv\Scripts\python.exe -m playwright install chromium

Write-Host "Creating folders..."
New-Item -ItemType Directory -Force library\footage, library\music, library\sfx, library\cache, jobs, brands\tue\fonts | Out-Null

Write-Host "Generating placeholder sound effects..."
.\.venv\Scripts\python.exe cli.py sfx-bootstrap

Write-Host "Done. Activate with: .\.venv\Scripts\Activate.ps1  then run: python cli.py doctor"
