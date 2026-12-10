<#
.SYNOPSIS
    One-command Quick Demo Launcher for GeoTraceAI (Windows PowerShell).
.DESCRIPTION
    Prepares backend venv & database migrations if needed, installs frontend deps if needed,
    launches FastAPI (port 8000) and Vite (port 5173), and opens the app in your browser.
#>
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "=== GeoTraceAI: An Intelligent AI System Using OSINT Tools for Image Geolocation and Deepfake Detection ===" -ForegroundColor Magenta

# 1. Copy .env.example -> .env if missing
if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
    Copy-Item ".env.example" ".env"
    Write-Host "[+] Created .env from .env.example (DEMO_MODE=true)" -ForegroundColor Green
}

# 2. Backend venv & migrations
$VenvPython = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "[*] Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv "backend\.venv"
    & $VenvPython -m pip install -r "backend\requirements.txt"
}

Write-Host "[*] Applying database migrations (alembic upgrade head)..." -ForegroundColor Yellow
Push-Location (Join-Path $Root "backend")
& $VenvPython -m alembic upgrade head
Pop-Location

# 3. Frontend dependencies
if (-not (Test-Path "frontend\node_modules")) {
    Write-Host "[*] Installing frontend npm packages..." -ForegroundColor Yellow
    Push-Location (Join-Path $Root "frontend")
    npm install
    Pop-Location
}

# 4. Launch Backend & Frontend in dedicated PowerShell windows
Write-Host "[*] Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\backend'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

Write-Host "[*] Starting Vite frontend on http://127.0.0.1:5173 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\frontend'; npm run dev -- --host 127.0.0.1 --port 5173"

# 5. Wait briefly and open browser
Start-Sleep -Seconds 3
Write-Host "[+] Opening http://127.0.0.1:5173/ in your browser..." -ForegroundColor Green
Start-Process "http://127.0.0.1:5173/"
