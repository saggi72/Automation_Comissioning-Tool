# AFET build script (PowerShell)
# Usage: powershell -ExecutionPolicy Bypass -File scripts/build.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "== AFET build ==" -ForegroundColor Cyan

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    throw "Virtual environment not found at .venv - create it first."
}

Write-Host "1/4 Generating icon..." -ForegroundColor Yellow
& ".venv\Scripts\python.exe" "scripts\make_icon.py"
if ($LASTEXITCODE -ne 0) { throw "Icon generation failed - build aborted." }

Write-Host "2/4 Running tests..." -ForegroundColor Yellow
& ".venv\Scripts\python.exe" -m pytest tests/ -q
if ($LASTEXITCODE -ne 0) { throw "Tests failed - build aborted." }

Write-Host "3/4 Building with PyInstaller..." -ForegroundColor Yellow
& ".venv\Scripts\pyinstaller.exe" --noconfirm --clean afet.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

Write-Host "4/4 Verifying build output..." -ForegroundColor Yellow
if (-not (Test-Path "dist\AFET\AFET.exe")) { throw "Build output missing: dist\AFET\AFET.exe" }

Write-Host "Build complete: dist\AFET\AFET.exe" -ForegroundColor Green
